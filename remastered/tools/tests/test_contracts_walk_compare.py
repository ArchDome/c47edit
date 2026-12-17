"""Side-by-side: C47's stock walk vs Hitman: Contracts' Walk_Forward (tools/anm_walk_port.py; features.ini
contracts_walk), including the transitions. Owner question: does the Contracts walk look better in C47?

Two games on the hidden desktop (C1_2, lockstep 30 fps, c47menu only for its far camera: V twice), the same scripted
sequence in each:
    idle 10 frames -> W (start) 20 -> walk 40 -> Shift alone (walk -> run; stock C47 runs on Shift alone, Shift + W
    walks: test_sprint_modifier) 40 -> W (run -> walk) 40 -> nothing (stop) 30 -> standing
    (idle_end) 600
Every frame: 47's pose array (bone positions, model space), his world matrix and position. Every 3rd frame a
screenshot. Out (tasks/notes/re-contracts-shots/, git-ignored):
    cmp_<phase>.png      - screenshots, stock row on top, Contracts row below, 6 frames a phase
    cmp_legs_<phase>.png - side-view leg stick figures from the pose array (the camera can't show feet well)
Printed per phase and variant:
    speed     horizontal cm/s over the phase
    slide     planted-toe world slide, median / p95 cm a frame (toe within 2 cm of its phase-lowest point)
    pop       transition jerk: max over leg joints and frames of |p[t+1] - 2 p[t] + p[t-1]| (model space, cm) -
              a blend that snaps shows as a spike; the steady walk sets the baseline
--level ZIP: the port side is that level, e.g. one the installer converted (walk_step with contracts_walk = yes:
the whole shipped set, walk + run + idles); also prints which Stand_* records 47's slots hold.
--run: the port also replaces Run (anm_walk_port --clips Walk_Forward,Run; section 6 of the note).
Needs the owner's Hitman: Contracts install (as test_contracts_walk); SKIP without it. Informational: exit 0 when both
games ran and the port's walk slot holds the converted clip."""
import math, os, shutil, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS); sys.path.insert(0, HERE)
import headless
import numpy as np
from anm_crouch_port import CONTRACTS
import test_contracts_walk as T

SHOTS = os.path.join(C47, "tasks", "notes", "re-contracts-shots")
SRC = os.path.join(C47, "mod", "assets", "plugins")
PLUG = os.path.join(TOOLS, "test-results", "walk_compare_plugins")
PHASES = [("idle", 10, ()), ("start", 20, ("forward",)), ("walk", 40, ("forward",)), ("to_run", 40, ("run",)),
          ("to_walk", 40, ("forward",)), ("stop", 30, ()), ("idle_end", 600, ())]   # idle_end: 20 s, Stand_Relaxed + fidgets

def stand_slots(g, h, span=0x3800):
    """Offsets in 47's struct holding a pointer to a set-0 record whose name contains "Stand_" (his idle / fidget
    slots: which record the "Stand_Rel*" / "Stand_Do_Nothing*" lookups gave him) -> {offset: name}."""
    raw = g.p.read(h, span); out = {}; seen = {}
    for off in range(0, span - 3):
        v = struct.unpack_from("<I", raw, off)[0]
        if v < 0x10000 or v > 0x7fff0000: continue
        if v not in seen:
            try:
                b = g.p.read(v, 40); nm = b.split(b"\0")[0]
                seen[v] = nm.decode("latin-1") if b"Stand_" in nm and nm.isascii() and len(nm) > 6 else None
            except OSError: seen[v] = None
        if seen[v]: out[off] = seen[v]
    return out
LEG = [2, 21, 22, 23, 24, 25, 26, 27, 28]           # pelvis, L thigh calf foot toe, R thigh calf foot toe

def run(variant):
    if variant == "stock":
        path, rel = headless.private_level("C1_HongKong")
        shutil.copy2(os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), path)
    elif variant == "installed":      # --level ZIP: a C1_2.zip the installer produced (walk_step, contracts_walk = yes)
        path, rel = headless.private_level("C1_HongKong")
        shutil.copy2(sys.argv[sys.argv.index("--level") + 1], path)
    elif variant == "port_run":       # Walk_Forward + Run (--run)
        def build(out):
            import subprocess
            src = os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip")
            r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_walk_port.py"), src, out, "--clips", "Walk_Forward,Run"],
                               capture_output=True, text=True)
            if r.returncode != 0 or not os.path.exists(out): raise RuntimeError("anm_walk_port failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
        path, rel = headless.cached_level("C1_HongKong", build, key=("contracts_walk_run", 1),
            depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_walk_port.py"),
                     os.path.join(TOOLS, "anm_crouch_port.py")])
    else:
        path, rel = headless.cached_level("C1_HongKong", T.build, key=("contracts_walk", 1),
            depends=[os.path.join(headless.GAME, "C1_HongKong", "C1_2.zip"), os.path.join(TOOLS, "anm_walk_port.py"),
                     os.path.join(TOOLS, "anm_crouch_port.py")])
    os.makedirs(PLUG, exist_ok=True)
    shutil.copy2(os.path.join(SRC, "c47menu.asi"), os.path.join(PLUG, "c47menu.asi"))
    with open(os.path.join(PLUG, "c47menu.ini"), "w") as f: f.write("[Menu]\nThirdPersonMode=1\n")
    g = headless.Game(rel.replace("\\", "/"), lock=True, cmds=["god 1", "invisible 1"], plugins=[os.path.join(PLUG, "c47menu.asi")])
    rows = []; shots = {}
    try:
        g.advance(2); g.press("esc"); g.advance(1)
        g.press("v"); g.advance(1.5); g.press("v"); g.advance(2.0)        # far camera (420 cm)
        h = g.hero(); slot = g.p.u32(h + 0x1cd1); slot_name = (g.p.cstr(slot, 40), g.p.u32(slot + 0x60))
        rs = g.p.u32(h + 0x1855)
        try: slot_name += (g.p.cstr(rs, 40), g.p.u32(rs + 0x60))       # run slot (re-animation.md): name, first frame
        except OSError: slot_name += ("?", -1)
        slot_name += (stand_slots(g, h),)
        held = set()
        for name, frames, keys in PHASES:
            for k in held - set(keys): g.key_up(k)
            for k in set(keys) - held: g.key_down(k)
            held = set(keys)
            for i in range(frames):
                g.step(1)
                skin = g.p.u32(h + 0x1f6); arr = g.p.u32(skin + 0x18); n = g.p.u32(skin)
                pose = np.array(struct.unpack("<%df" % (12 * n), g.p.read(arr, 0x30 * n))).reshape(n, 12)
                m = struct.unpack("<9f", g.p.read(h + 0x8c4, 36)); geo = struct.unpack("<3f", g.p.read(g.p.u32(h + 0x44) + 8, 12))
                rows.append((name, i, pose, m, geo))
                if i % (3 if frames <= 60 else 60) == 0:
                    p = os.path.join(PLUG, "%s_%s_%02d.png" % (variant, name, i)); g.shot(p); shots[(name, i)] = p
        for k in held: g.key_up(k)
    finally:
        g.close()
        try: os.remove(path)
        except OSError: pass
    return rows, shots, slot_name

def world(row, b):
    _, _, pose, m, geo = row; f = pose[b, :3]
    return np.array((geo[0] + f[2] * m[0] + f[0] * m[6], geo[2] + f[2] * m[2] + f[0] * m[8]))

def metrics(rows, phase):
    idx = [k for k, r in enumerate(rows) if r[0] == phase]
    R = [rows[k] for k in idx]
    a, b = np.array(R[0][4])[[0, 2]], np.array(R[-1][4])[[0, 2]]
    speed = float(np.linalg.norm(b - a)) / max(len(R) - 1, 1) * 30
    steps = []
    for toe in (24, 28):
        ys = [r[2][toe, 1] for r in R]; lo = min(ys)
        for i in range(1, len(R)):
            if ys[i] < lo + 2 and ys[i - 1] < lo + 2: steps.append(float(np.linalg.norm(world(R[i], toe) - world(R[i - 1], toe))))
    steps.sort()
    # jerk across the phase, including its first frame's neighbours (the transition itself)
    lo_k, hi_k = max(idx[0] - 1, 1), min(idx[-1] + 1, len(rows) - 2)
    pop = 0.0
    for k in range(lo_k, hi_k + 1):
        acc = rows[k + 1][2][LEG, :3] - 2 * rows[k][2][LEG, :3] + rows[k - 1][2][LEG, :3]
        pop = max(pop, float(np.max(np.linalg.norm(acc, axis=1))))
    med = steps[len(steps) // 2] if steps else float("nan"); p95 = steps[int(len(steps) * 0.95)] if steps else float("nan")
    return speed, med, p95, len(steps), pop

def sheets(res):
    from PIL import Image, ImageDraw
    for name, frames, _ in PHASES:
        picks = [i for i in range(0, frames, 3 if frames <= 60 else 60)]
        picks = picks[:: max(1, len(picks) // 6)][:6]
        W, H = 320, 240
        sheet = Image.new("RGB", (W * len(picks), H * 2 + 20), (255, 255, 255)); d = ImageDraw.Draw(sheet)
        for r, variant in enumerate(("stock", "port")):
            for c, i in enumerate(picks):
                p = res[variant][1].get((name, i))
                if p: sheet.paste(Image.open(p).convert("RGB").resize((W, H)), (c * W, 20 + r * H))
                d.text((c * W + 4, 22 + r * H), "%s %s f%d" % (variant, name, i), fill=(255, 255, 0))
        d.text((4, 4), "%s: top = C47 stock walk, bottom = Contracts walk (contracts_walk = yes)" % name, fill=(0, 0, 0))
        sheet.save(os.path.join(SHOTS, "cmp_%s.png" % name))
        # legs, side view (model z right, y up), every 3rd frame of the phase, both variants
        LW, LH, S = 110, 200, 1.3
        cols = list(range(0, frames, 3 if frames <= 60 else 60))[:10]
        legs = Image.new("RGB", (LW * len(cols), LH * 2 + 20), (250, 250, 250)); d = ImageDraw.Draw(legs)
        d.text((4, 4), "%s legs: top stock, bottom Contracts (blue L, red R)" % name, fill=(0, 0, 0))
        for r, variant in enumerate(("stock", "port")):
            rows = [x for x in res[variant][0] if x[0] == name]
            for c, i in enumerate(cols):
                pose = rows[i][2]; ox, oy = c * LW + LW // 2, 20 + r * LH + LH - 12
                d.line((ox - 50, oy, ox + 50, oy), fill=(160, 160, 160))
                for side, bones in (("L", [2, 21, 22, 23, 24]), ("R", [2, 25, 26, 27, 28])):
                    pts = [(ox + pose[b, 2] * S * 0.7, oy - (pose[b, 1] + 118) * S) for b in bones]
                    d.line(pts, fill=(200, 40, 40) if side == "R" else (40, 40, 200), width=3)
                d.text((c * LW + 3, 22 + r * LH), "f%d" % i, fill=(0, 0, 0))
        legs.save(os.path.join(SHOTS, "cmp_legs_%s.png" % name))

def main():
    if not os.path.exists(CONTRACTS):
        print("SKIP: no Hitman: Contracts install (%s)" % CONTRACTS); sys.exit(0)
    os.makedirs(SHOTS, exist_ok=True)
    alt = "port_run" if "--run" in sys.argv else "installed" if "--level" in sys.argv else "port"
    res = {v: run(v) for v in ("stock", alt)}
    res["port"] = res.pop(alt)
    sheets(res)
    print("walk slot: stock %r, port %r" % (res["stock"][2][:4], res["port"][2][:4]))
    print("Stand_* slots in 47's struct: stock %s | port %s" % (sorted(set(res["stock"][2][4].values())), sorted(set(res["port"][2][4].values()))))
    # idle: how much 47 moves standing (joint position spread over the phase, all bones, cm) and how far the two
    # variants' average standing poses are apart (largest joint)
    for ph in ("idle_end",):
        P_ = {v: np.array([r[2][:, :3] for r in res[v][0] if r[0] == ph]) for v in ("stock", "port")}
        spread = {v: float(np.max(np.linalg.norm(P_[v] - P_[v].mean(0), axis=2))) for v in P_}
        apart = np.linalg.norm(P_["stock"].mean(0) - P_["port"].mean(0), axis=1)
        print("%s: joint movement (max from the mean pose) stock %.1f / port %.1f cm; mean poses apart max %.1f cm (bone %d)"
              % (ph, spread["stock"], spread["port"], float(apart.max()), int(apart.argmax())))
    print("%-8s | %-34s | %-34s" % ("phase", "stock: speed slide(med/p95 n) pop", "port: speed slide(med/p95 n) pop"))
    for name, _, _ in PHASES:
        cells = []
        for v in ("stock", "port"):
            s, med, p95, n, pop = metrics(res[v][0], name)
            cells.append("%5.0f cm/s %5.2f/%5.2f n%-3d %5.2f" % (s, med, p95, n, pop))
        print("%-8s | %s | %s" % (name, cells[0], cells[1]))
    ok = res["port"][2][0] == "Walk_Forward" and res["port"][2][1] == 0
    if alt == "installed":            # the whole shipped set: no slot may hold a stock (C47_*) Stand record
        ok = ok and not any(n.startswith("C47_") for n in res["port"][2][4].values())
    print("sheets: %s" % os.path.join(SHOTS, "cmp_*.png"))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
