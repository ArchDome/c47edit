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
        good = r.returncode == 0 and "ALL CHECKS: PASS" in out and frames.get("RR_Kill_Syringe") == 90 \
            and frames.get("RR_Die_Syringe") == 65 and len(frames) == 20
        print("   ->", "ok" if good else "FAIL (%d clips)" % len(frames))
        ok &= good
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
