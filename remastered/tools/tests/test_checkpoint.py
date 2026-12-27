"""Automated headless test: F5 quicksave, F9 load (c47menu saves.rs quicksave slot 99 since 2026-12-02 - the one save
system; was checkpoint.rs's checkpoint lite. With [Saves] Enabled=0 the old checkpoint route still runs).

Real route (menu -> level list -> C1_2 -> laptop -> power), twice:
  game 1: 47 is moved 3 m, the 2 nearest NPCs are killed (Die native), health set to 90, 47 dressed as a Red Dragon (vfunc 0x504) -> F5. Then 47 is moved
          elsewhere -> F9: the plugin restarts the mission (death screen -> briefing laptop -> OK), the test starts it
          from the laptop (Esc = power) and the plugin replays the checkpoint.
  game 2: a NEW game process, no F5 at all -> F9: the quicksave comes from <game>\\C47Saves\\m<level>_99.sav (same level
          fingerprint) and is replayed the same way.
Expected each time: 47 within 50 cm of the saved spot with health 90, still in the Red Dragon outfit, both NPCs dead again, bodies within 50 cm,
and his items as saved (game 1 adds an Uzi, removes the car bomb and sets the Hardballer reserve to 37 before F5).
The death screen and the briefing laptop stay hidden behind the plugin's black curtain (no text since 2026-12-15)
(playtest 004): 6 s after F9 and when the laptop is up the curtain is drawn (its frame counter grows; screenshots
- mean brightness, 8.7 when they catch it - are printed only: the harness can re-wrap SwapBuffers in front of
c47menu after a slow shot and then reads the frame before the curtain), the mission after the
load > 20 (measured 8.7 / 8.7 / 61.1).
`--stock`: without the plugin (expected to FAIL).
"""
import glob, os, sys, time, struct, re
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless
import numpy as np

RUN_ALONE = True      # real menu route + wall-clock plugin logic
MUTATE = [("feature_off", "saves"), ("ini", "c47menu", "Menu", "CheckpointLoadKey", "0")]   # saves off: the old checkpoint route still answers F5 / F9; LoadKey=0: no quicksave keys at all (lib.rs needs both keys)
ASI = os.path.join(os.path.dirname(TOOLS), "mod", "assets", "plugins", "c47menu.asi")
headless.Game.KEYS["f5"] = (0x74, 0x3F); headless.Game.KEYS["f9"] = (0x78, 0x43)   # load: F9 since playtest 004 (was F8)
DIE = 0xfe009c0
saved_inv = None

def chars(g):
    out = {}
    for t in g.characters():
        if t == g.hero(): continue
        try: out[g.p.cstr(g.p.u32(g.p.u32(t + 0x44) + 0x34), 60)] = t
        except OSError: pass
    return out

def wait_ready(g, stock, limit=90.0):
    """The mission is really up: briefing laptop gone, a living 47, the level's characters there. to_mission's fixed
    waits ran short under the ship's load (2026-12-09: game 2's F9 came before that and did nothing - a fresh start)."""
    # ask the c47menu the game really loaded: tests that run a plugin copy (test_saves_load_theme.plugin_copy) don't have
    # ASI, and asking it threw every time - the wait then ran its full 90 s (found by run_all's log guard, 2026-12-20)
    menu = next((p for p in (getattr(g, "plugins", None) or ()) if "c47menu" in os.path.basename(str(p)).lower()), ASI)
    t0 = time.time()
    while time.time() - t0 < limit:
        try:
            up = 0 if stock else g.plugin_call(menu, "c47menu_laptop_up", ()) & 1
            g._hero = 0; h = g.hero()
            if not up and h and struct.unpack("<i", g.p.read(h + 0x3024, 4))[0] > 0 and chars(g): return time.time() - t0
        except (OSError, Exception): pass
        run(g, 1.0)
    print("   mission not up after %.0f s" % limit); return limit

def wait_limo(g, limit=150.0, arrive=20.0):
    """C1_2's limo window: F5 / F6 saves are refused (scene_busy) while any living character is in C1_2_BlueBase.sLeaveCar
    (about 30 s, but over 37 s under load). Waits up to `arrive` s for it to start (under load the passengers came after
    the test's first look), then until no one is in it; returns the seconds waited."""
    t0 = time.time()
    def waiting():
        for t in chars(g).values():
            try:
                vm = g.p.u32(t + 0xa43)
                if vm and g.p.cstr(g.p.u32(vm + 0xb9), 96).endswith("sLeaveCar"): return True
            except OSError: pass
        return False
    while time.time() - t0 < arrive and not waiting(): run(g, 1.0)
    while time.time() - t0 < limit and waiting(): run(g, 3.0)
    return time.time() - t0

def keep_alive(g, hp=150, every=0.05):
    """Tests that must judge a save / load, not 47's death: a daemon thread tops a LIVING 47 up to `hp` every `every` s
    ("god 1" / "invisible 1" do not stop C1_4's guards; top-ups between test steps missed bursts in the busy ship).
    Uses only the hero address the test last looked up (g._hero) and plain memory reads / writes. Returns a stop()."""
    import threading
    # Only while g._hero still holds a player object: during a load it is the OLD 47, freed with the level, and a
    # write there corrupted the game's heap (soak bug D, 2026-12-09: crashes in system.dll's free).
    stop = threading.Event(); vt = [0]
    def loop():
        while not stop.is_set():
            try:
                h = getattr(g, "_hero", 0)
                if h and not vt[0]: vt[0] = g.p.modules()["hitmandlc.dlc"] + g.HERO_VTABLE
                if h and g.p.u32(h) == vt[0]:
                    v = struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]
                    if 0 < v < hp: g.p.write(h + 0x3024, struct.pack("<i", hp))
            except Exception: pass
            stop.wait(every)
    threading.Thread(target=loop, daemon=True).start()
    return stop.set

def run(g, secs):
    end = time.time() + secs
    while time.time() < end: g.step(1); time.sleep(0.02)

def move(g, obj, pos):
    """Put a character at pos, facing as before. Only 47's facing is at +0x8c4; on a living man those bytes are something else, often not a number,
    and his place became NaN for good (test_saves_waiters, 2026-12-25): his is asked for as saves.rs does, vfunc 0x190(matrix, position)."""
    if obj == g.hero() or g.p.read(obj + 0x76e, 1)[0]: m = g.p.read(obj + 0x8c4, 36)          # 47, or a dead body: as ever
    else: a = g.remote.alloc(bytes(52)); g.remote.call(g.p.u32(g.p.u32(obj) + 0x190), (a, g.remote.alloc(bytes(16))), this=obj); m = g.p.read(a, 36)
    bm = g.remote.alloc(m + bytes(16)); bp = g.remote.alloc(struct.pack("<3f", *pos) + bytes(4))
    g.remote.call(g.p.u32(g.p.u32(obj) + 0x5a0), (bm, bp), this=obj)

def dress(g):
    h = g.hero(); r = g.remote.call(g.p.u32(g.p.u32(h) + 0x508), (), this=h)
    return g.p.cstr(r, 80) if r else None

# 47's inventory through the engine's item messages (checkpoint.rs; scratch/inv_getlist.py, inv_add.py)
def _vf(g, o, off): return g.p.u32(g.p.u32(o) + off)
def _name(g, o): return g.p.cstr(g.p.u32(o + 0x34), 48)
def _rb(g): return g.p.modules()["hitmandlc.dlc"] - 0x0fcc0000
def _msg(g, name):
    mgr = g.p.u32(g.sysinterface() + 0x59)
    return g.remote.call(_vf(g, mgr, 0xf8), (g.remote.alloc(name.encode() + b"\0"), 0x0fedfc98 + _rb(g), 1), this=mgr)
# children that are not the item's model: the state groups (PullWeapon while a gun is drawn, HolsterWeapon while it is put
# away: the engine puts a group FIRST in the list) and the muzzle boxes. The stock kinds' state groups, 12-25;
# not in it: LAMP_OFF (Button_01) and Group (Compass), which those items show at rest (tasks/notes/draw-tests.md).
PARTS = re.compile(r"(?:HolsterWeapon|PullWeapon|SwingWeapon|Swing|Use|UseWire|ActivateGroup|VacuumSound|PosBox_.*"
                   r"|.*_Empty|.*_Reload(?:ClipIn|ClipOut|Chamber)(?:#\d+)?)$", re.I)
def item_model(g, w):
    """The item's model child (state groups and muzzle boxes passed over); its first child if there is
    nothing else, 0 if it has none. Memory reads only."""
    first = c = g.p.u32(w + 0x70)
    for _ in range(32):
        if not c: break
        if not PARTS.match(_name(g, c)): return c
        c = g.p.u32(c + 0x48)
    return first
def list_refs(g, lst):
    """The refs in an engine list object: a chain of blocks of 32 ([+0] previous, [+4] next, [+8] count, [+0xc] refs).
    Until 12-25 only the first block was read: 47's items past the 32nd were missing."""
    out = []; d = g.p.u32(lst + 4)
    while d and len(out) < 512:
        out += [g.p.u32(d + 12 + 4 * i) for i in range(g.p.u32(d + 8))]; d = g.p.u32(d + 4)
    return out
def inventory(g):
    """[(wrapper, model name, reserve ammo)]; a wrapper with no model (seen after giveall / a removal: [w+0x70] = 0) is left
    out. Every block of the list (list_refs: past the 32nd item too), the model past state groups (item_model)."""
    h = g.hero(); lst = g.remote.alloc(bytes(1024))
    g.remote.call(0x0fe7e8f0 + _rb(g), (), this=lst)
    g.remote.call(_vf(g, h, 0x268), (_msg(g, "MSG_GETINVENTORYLIST"), lst, 0), this=h)
    out = []
    for r in list_refs(g, lst):
        w = g.obj(r)
        m = item_model(g, w) if w else 0
        if m: out.append((w, _name(g, m), g.remote.call(_vf(g, h, 0x7d8), (w,), this=h)))
    return out
def give(g, template):
    mgr = g.p.u32(g.sysinterface() + 0x59); db = g.remote.call(_vf(g, mgr, 0x30), (), this=mgr)
    out = g.remote.alloc(bytes(4)); g.remote.call(_vf(g, db, 0x9c), (g.remote.alloc(b"Items_Group\0"), out), this=db)
    grp = g.obj(g.p.u32(out)); t = g.remote.call(_vf(g, grp, 0x3fc), (g.remote.alloc(template.encode() + b"\0"), 0), this=grp)
    h = g.hero(); g.remote.call(_vf(g, h, 0x268), (_msg(g, "MSG_ADDITEMTOINVENTORY"), g.p.u32(t - 4), 0), this=h)
def take(g, wrapper):
    h = g.hero(); g.remote.call(_vf(g, h, 0x268), (_msg(g, "MSG_REMOVEITEMFROMINVENTORY"), g.p.u32(wrapper - 4), 0), this=h)
def set_reserve(g, wrapper, n):
    h = g.hero(); g.remote.call(_vf(g, h, 0x7dc), (wrapper, n), this=h)

def to_mission(g):
    g.capture_log()
    for s in g.MENU_TO_LEVEL_LIST.split(","):
        if s.startswith("w"): g.advance(float(s[1:]))
        else: g.press(s); g.advance(0.4)
    for k in ("arrowdown", "arrowdown", "arrowdown", "enter", "enter"): g.press(k); g.advance(0.6)
    g.advance(4); g.briefing_power(); g.advance(10)

def power_briefing(g):
    """A load's fresh level shows its briefing laptop: the plugin powers it itself ([Saves] AutoBriefing=1).
    Press Esc only if it is still up after 5 s (no "Pop Scene" logged since) - an Esc after it went down opened
    the Options screen in the mission and the replay waited behind it (2026-12-03). True = the test pressed."""
    for _ in range(10):
        g.advance(0.5)
        if any("Execute Pop Scene" in l for l in g.take_log()): g.advance(1); return False
    g.press("esc"); g.advance(1); return True

def load_and_check(g, saved, save_pos, stock, tag):
    run(g, 1.0)                                              # "laptop up" is wall-clock (400 ms): let it lapse
    loads_before = 0 if stock else (g.plugin_call(ASI, "c47menu_checkpoint") >> 8) & 0xff
    g.take_log(); g.press("f9")
    seen = []; dark = []; drawn = []; t8 = time.time(); said = False
    for _ in range(240):                                     # death screen ~20 s, briefing laptop, OK -> level reload
        run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
        if not stock and not said and time.time() - t8 > 1.5:  # why an F9 did nothing (sv_f5: 1 key, 2 menu/laptop, 3 busy, 4 no 47)
            said = True; c = lambda n: g.plugin_call(ASI, n, ())
            f5 = c("c47menu_sv_f5")
            print("   F9: sv_f5 %s, sv_msg %#x, sv_err %#x, sv_blocked %s, save files %s" % (f5, c("c47menu_sv_msg"),
                  c("c47menu_sv_err"), c("c47menu_sv_blocked"), [os.path.relpath(f, headless.GAME) for f in
                  glob.glob(os.path.join(headless.GAME, "C47Saves", "**", "*.sav"), recursive=True)]))
            if f5 in (2, 4, 14, 24):                         # not taken (a menu / the laptop up, no living 47): once more
                print("   F9 not taken (sv_f5 %s): pressed again" % f5); g.press("f9"); t8 = time.time()
        if not dark and time.time() - t8 > 6:                # the death screen is up: the curtain must cover it
            c0 = (0 if stock else g.plugin_call(ASI, "c47menu_ck_curtain")); run(g, 0.5); drawn.append((0 if stock else g.plugin_call(ASI, "c47menu_ck_curtain")) - c0)
            dark.append(float(np.asarray(g.shot(blank_ok=True).convert("L")).mean()))   # a black curtain is the point
        if any("Prescene push C1_HongKong" in l for l in seen) and any(l.rstrip().endswith("C1_2_Laptop") for l in seen[-3:]):
            c0 = (0 if stock else g.plugin_call(ASI, "c47menu_ck_curtain")); run(g, 0.5); drawn.append((0 if stock else g.plugin_call(ASI, "c47menu_ck_curtain")) - c0)                  # the briefing laptop: covered too
            dark.append(float(np.asarray(g.shot(blank_ok=True).convert("L")).mean()))   # a black curtain is the point
            break
    power_briefing(g)               # the briefing laptop's power button starts the mission
    # wait for the plugin to report the replay finished (loads counter up, phase back to idle) - a fixed 4 s was too
    # short under load (2026-11-30: the check ran before the replay, reading an empty inventory)
    run(g, 4.0); end = time.time() + 60
    while not stock and time.time() < end:
        d = g.plugin_call(ASI, "c47menu_checkpoint")
        if ((d >> 8) & 0xff) > loads_before and (d >> 28) == 0: break
        run(g, 0.5)
    run(g, 0.5)
    g._hero = 0                                               # the restart made a new 47: don't trust the cached one
    h2 = g.hero(); p = np.array(g.hero_pos()); hp2 = struct.unpack("<i", g.p.read(h2 + 0x3024, 4))[0]
    cs2 = chars(g); res = {}
    for nm, sp in saved.items():
        t = cs2.get(nm)
        res[nm] = (bool(t and g.p.read(t + 0x76e, 1)[0]), round(float(np.linalg.norm(np.array(g.char_pos(t)) - sp))) if t else None)
    dist = float(np.linalg.norm(p - save_pos)); dr = dress(g)
    dbg = 0 if stock else g.plugin_call(ASI, "c47menu_checkpoint")
    items_dbg = 0 if stock else g.plugin_call(ASI, "c47menu_ck_items")
    inv = sorted((m, a) for _, m, a in inventory(g))
    print("%s: 47 %.0f cm from the saved spot, health %d (saved 90), wearing %r; NPCs %s; plugin %#x" % (tag, dist, hp2, dr, res, dbg))
    print("   items %s (saved %s); plugin items %#x" % (inv, saved_inv, items_dbg))
    after = float(np.asarray(g.shot().convert("L")).mean())
    curtain = 0 if stock else g.plugin_call(ASI, "c47menu_ck_curtain")
    print("   curtain: %d frames; brightness death screen / laptop %s, after the load %.1f (black < 12, mission > 20)"
          % (curtain, ["%.1f" % d for d in dark], after))
    print("   curtain frames drawn in 0.5 s on the death screen / laptop: %s (the screenshots only see the curtain when"
          " the harness's SwapBuffers wrapper sits behind c47menu's - it re-wraps in front after a slow shot)" % drawn)
    # QuitLevel load (2026-12-09): no death screen any more - the briefing laptop's sample alone
    return (curtain > 0 and len(drawn) >= 1 and min(drawn) > 0 and after > 20 and dist < 50 and hp2 == 90 and dr == "RedDragonMember" and all(d and (x is not None and x < 50) for d, x in res.values())
            and inv == saved_inv)

def main():
    stock = "--stock" in sys.argv
    plugins = [] if stock else [ASI]
    ck_file = os.path.join(headless.GAME, "c47_checkpoint.bin")
    if os.path.exists(ck_file): os.remove(ck_file)
    saves = os.path.join(headless.GAME, "C47Saves")           # F5 / F9 = the save system's quicksave (m<level>_99.sav)
    import shutil; shutil.rmtree(saves, ignore_errors=True)
    ok1 = ok2 = False
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins)
    try:
        to_mission(g); wait_ready(g, stock)
        wait_limo(g)          # C1_2's limo arrival: saves are refused while passengers wait in sLeaveCar (9b041ef)
        if not stock: g.plugin_call(ASI, "c47menu_sv_set_difficulty", (1,))   # Normal: the fresh profile is Professional (no saves)
        h = g.hero(); p0 = np.array(g.hero_pos())
        move(g, h, p0 + np.array([300.0, 10.0, 150.0])); g.advance(1.0)
        hp = np.array(g.hero_pos())
        near = sorted(chars(g).items(), key=lambda kv: np.linalg.norm(np.array(g.char_pos(kv[1])) - hp))[:2]
        die = g.p.modules()["hitmandlc.dlc"] + (DIE - 0x0fcc0000)
        for nm, t in near: g.remote.call(die, (), this=t)
        g.advance(4)
        g.p.write(h + 0x3024, struct.pack("<i", 90))
        path = g.p.modules()["hitmandlc.dlc"] + (0x0fee4f04 - 0x0fcc0000)        # the dress path the level start uses
        g.remote.call(g.p.u32(g.p.u32(h) + 0x504), (g.remote.alloc(b"RedDragonMember\0"), path), this=h); g.advance(1)
        saved = {nm: np.array(g.char_pos(t)) for nm, t in near}
        # items: + an Uzi, - the car bomb, Hardballer reserve 37 (the restart gives back the laptop loadout)
        inv0 = inventory(g); print("   loadout:", [(m, a) for _, m, a in inv0])
        give(g, "SubUzi"); g.advance(0.5)
        for w, m, a in inventory(g):
            if m == "BombCar": take(g, w)
            if m == "Hardballer": set_reserve(g, w, 37)
        g.advance(0.5)
        global saved_inv
        saved_inv = sorted((m, a) for _, m, a in inventory(g))
        save_pos = np.array(g.hero_pos())
        g.press("f5"); run(g, 0.5)
        if not stock:
            c = lambda n: g.plugin_call(ASI, n, ())
            print("   F5: sv_f5 %s, sv_msg %#x, sv_blocked %s, hp %s" % (c("c47menu_sv_f5"), c("c47menu_sv_msg"), c("c47menu_sv_blocked"),
                  struct.unpack("<i", g.p.read(h + 0x3024, 4))[0]))
        move(g, h, save_pos + np.array([-600.0, 10.0, 0.0])); g.advance(1.0)
        ok1 = load_and_check(g, saved, save_pos, stock, "same game, F9")
    finally:
        g.close()
    print("quicksave written:", glob.glob(os.path.join(saves, "**", "m*_[0-9][0-9].sav"), recursive=True) != [])
    g = headless.Game(None, lock=True, timeout=120, own_profile=True, plugins=plugins)
    try:
        to_mission(g); wait_ready(g, stock)
        wait_limo(g)          # C1_2's limo arrival: saves are refused while passengers wait in sLeaveCar (9b041ef)
        if not stock: g.plugin_call(ASI, "c47menu_sv_set_difficulty", (1,))   # Normal: the fresh profile is Professional (no saves)
        ok2 = load_and_check(g, saved, save_pos, stock, "new game, F9 from the file")
    finally:
        g.close()
        if os.path.exists(ck_file): os.remove(ck_file)
        shutil.rmtree(saves, ignore_errors=True)
    ok = ok1 and ok2
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
