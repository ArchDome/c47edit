"""Remastered and Restored: time trophies per mission (profiles.rs; feature `profiles`).

Data, not code: build_mod.py writes it into c47menu.ini as [ProfileTrophies] <level tag> = gold,silver,bronze in
SECONDS (mission time as the rating screen shows it; a finish at or under a limit earns that tier). A line
<tag>_<difficulty> (0 Easy, 1 Normal, 2 Professional) overrides <tag> for that difficulty. 0 = no trophy for that tier.

The numbers below are FIRST GUESSES (not timed in play), for the owner to tune after speedrunning each mission:
roughly gold = a planned direct route, silver = a clean careful run, bronze = finishing at a steady pace.
"""
LIMITS = {
    "C1_1": (240, 420, 720),
    "C1_2": (300, 540, 900),
    "C1_3": (300, 540, 900),
    "C1_4": (420, 720, 1200),
    "C2_1": (360, 600, 1020),
    "C2_2": (300, 540, 900),
    "C3_1": (420, 720, 1200),
    "C4_1": (240, 420, 720),
    "C4_2": (300, 540, 900),
    "C4_3": (360, 600, 1020),
    "C5_1": (300, 540, 900),
    "C5_2": (420, 720, 1200),
}
OVERRIDES = {}   # e.g. "C1_1_2": (300, 480, 780) - Professional only

def ini_text():
    out = ["[ProfileTrophies]",
           "; <level> = gold,silver,bronze seconds (<level>_<difficulty 0/1/2> overrides); tools/profile_trophies.py"]
    for k, v in list(LIMITS.items()) + list(OVERRIDES.items()):
        out.append("%s=%d,%d,%d" % ((k,) + tuple(v)))
    return "\n".join(out) + "\n"

if __name__ == "__main__":
    print(ini_text(), end="")
