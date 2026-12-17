"""Remastered and Restored: the main menu's attract-mode demos (switch `attract_demos`).

The engine still has the attract mode (HitmanDlc `_ZGEOM_DemoMode` 0x0fcc26d0, FUN_0fcc3090; the main menu scene
Intro.zip carries the object `DemoModeControl`, class ZGEOM_DemoMode): when the menu sits idle it loads a level and
plays back a recorded demo, one playlist entry after the other (options-store ints lDemomodeActive,
lDemomodeCounter = next entry, wraps at 10; lOnlyDemoLevels = 1 swaps in a short list). Recording: input context
`DemomodeControls` - RecordDemo1-9 = Shift + digit, PlayDemo1-9 = digit (HitmanDlc strings). The game shipped no
recordings, so the menu never starts a demo.

Playlist (level zip -> recording, game-folder relative; lOnlyDemoLevels = 0):
"""
import os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "mod", "assets", "demos")     # our own recordings (not game data; gitignored)

# the playlist's (level, recording) pairs, in HitmanDlc's string order (FUN_0fcc3090; game-folder relative)
PAIRS = [("C0_Training/C0_1.zip", "C0_Training/Demo1.rec"), ("C1_HongKong/C1_1.zip", "C1_HongKong/Demo1.rec"),
         ("C1_HongKong/C1_4.zip", "C1_HongKong/Demo4.rec"), ("C2_RotterdamHarbor/C2_1.zip", "C2_RotterdamHarbor/Demo1.rec"),
         ("C2_RotterdamHarbor/C2_2.zip", "C2_RotterdamHarbor/Demo2.rec"), ("C3_BudapestHotel/C3_1.zip", "C3_BudapestHotel/Demo1.rec"),
         ("C3_BudapestHotel/C3_1_Laptop.zip", "C3_BudapestHotel/Demo2.rec"),
         ("C4_ColombianRainForest/C4_1.zip", "C4_ColombianRainForest/Demo1.rec"), ("C5_Sanitarium/C5_1.zip", "C5_Sanitarium/Demo1.rec")]
PLAYLIST = [r for _, r in PAIRS]
__doc__ += "".join("  %s -> %s\n" % pr for pr in PAIRS) + """
Shipping: put the recordings made in game at mod/assets/demos/<same path> (e.g. mod/assets/demos/C0_Training/Demo1.rec);
build_mod copies every one that exists to the release. None there = nothing changes (the menu stays as it was).
How to record (needs the game - see tasks/notes/re-cutcontent.md "Attract-mode demos"): in the level, Shift+<n> starts
recording Demo<n> (the number the playlist wants for that level), play, then <n> alone stops / plays it back (the exact stop key is not confirmed); the .rec appears in the game folder's <level dir>.
"""

def available():
    return [p for p in PLAYLIST if os.path.isfile(os.path.join(SRC, p))]

def ship(release, log=print):
    """Copy the recordings that exist into the release. Returns how many."""
    n = 0
    for p in available():
        dst = os.path.join(release, p); os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(os.path.join(SRC, p), dst); n += 1
    if n: log("attract demos: %d recording(s) (%s)" % (n, ", ".join(available())))
    return n
