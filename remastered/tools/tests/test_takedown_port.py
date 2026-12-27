"""Static test (no game run): the Contracts takedown port (tools/anm_takedown_port.py; feature takedown_anims).

For C1_1 and C5_1 of the clean install: --check-only with every pair (syringe, wire, knife, cleaver) -> the original
animation data is preserved byte for byte and every original clip decodes the same; each new clip has unit
quaternions, the expected frame count, every source frame within 1 deg of Contracts, no root jump > 15 cm.
Expected frames: RR_Kill_Syringe 90 (0-56 + 248-280, 6-frame blend), RR_Die_Syringe 65 (0-64).
Needs the owner's Hitman: Contracts (other ioi games/Hitman Contracts); without it the test prints SKIP and passes.
"""
import os, sys, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, TOOLS)
import anm_takedown_port as P
import re

# The port tool's own check (anm_takedown_port.verify: fid < 1.0 and jump < 15.0) is repeated here on its printed
# per-clip numbers, so this test holds the limits its docstring promises even if the tool's check changes.
MAX_FIDELITY_DEG = 1.0      # every source frame within 1 deg of Contracts
MAX_ROOT_STEP_CM = 15.0     # no root jump > 15 cm between two frames
MUTATE = [("const", "MAX_ROOT_STEP_CM", 6.0), ("const", "MAX_FIDELITY_DEG", 0.9)]   # just under the measured 6.2 cm / 0.96 deg (2026-12-20)
ROW = re.compile(r"^(RR_\S+)\s.*?fidelity ([\d.]+) deg\s+max root step ([\d.]+) cm")

def main():
    if not os.path.exists(P.CONTRACTS):
        print("SKIP: no Hitman Contracts at %s" % P.CONTRACTS); print("PASS"); sys.exit(0)
    fresh = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
    ok = True
    for rel in ("C1_HongKong/C1_1.zip", "C5_Sanitarium/C5_1.zip"):
        r = subprocess.run([sys.executable, os.path.join(TOOLS, "anm_takedown_port.py"), os.path.join(fresh, rel),
                            os.path.join(TOOLS, "_tmp_takedown", "check.zip"), "--check-only", "--game", fresh,
                            "--pairs", "syringe,wire,knife,cleaver"], capture_output=True, text=True)
        out = r.stdout + r.stderr
        lines = [l for l in out.splitlines() if l.startswith("RR_") or "ALL CHECKS" in l or "preserved" in l]
        print(rel); [print("   " + l) for l in lines]
        frames = {l.split()[0]: int(l.split()[3]) for l in lines if l.startswith("RR_") and len(l.split()) > 3 and l.split()[3].isdigit()}
        rows = [m.groups() for m in map(ROW.match, lines) if m]
        bad = [(n, float(f), float(j)) for n, f, j in rows if not (float(f) < MAX_FIDELITY_DEG and float(j) < MAX_ROOT_STEP_CM)]
        print("   max fidelity %.2f deg (limit %.1f), max root step %.1f cm (limit %.1f), over: %s" % (
              max([float(f) for _, f, _ in rows] or [0]), MAX_FIDELITY_DEG, max([float(j) for _, _, j in rows] or [0]),
              MAX_ROOT_STEP_CM, bad))
        good = len(rows) == 20 and not bad and r.returncode == 0 and "ALL CHECKS: PASS" in out and frames.get("RR_Kill_Syringe") == 90 \
            and frames.get("RR_Die_Syringe") == 65 and len(frames) == 20
        print("   ->", "ok" if good else "FAIL (%d clips)" % len(frames))
        ok &= good
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
