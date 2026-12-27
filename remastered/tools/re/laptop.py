"""Open the in-mission laptop in a headless test game.

Three things kept the harness from it (tasks/notes/minigun-jade-1224.md):
  - HitmanDlc's level control only allows the laptop when the game was started through the menu (Intro): its flag
    +0x1d1 is set from the start scene's name, and its getter (HitmanDlc 0x0fd06460) answers 0 in a game started
    straight into a level;
  - the laptop scene's path is relative to the start level's folder, so "C1_Hongkong\\C1_2_Laptop" is looked for in
    <game>/C1_HongKong/C1_HongKong/;
  - pushing the scene stops lockstep frames: use a real-time game (lock=False).

    laptop.prepare("C1_HongKong/C1_2.zip")            # before headless.Game(..., lock=False)
    laptop.allow(g)                                   # after the level load
    g.press("i")                                      # or any key that is ShowLaptop
"""
import os, shutil
import headless

GETTER = 0x0fd06460 - 0x0fcc0000
STOCK = bytes.fromhex("8a81d1010000c3")               # mov al, [ecx+0x1d1] ; ret

def prepare(level):
    """Copy the level's laptop scene to where a game started straight into the level looks for it."""
    folder, name = level.replace("\\", "/").split("/")
    name = name[:-4] + "_Laptop.zip"
    src = os.path.join(headless.GAME, folder, name)
    dst = os.path.join(headless.GAME, folder, folder, name)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    return dst

def allow(g):
    """The level control answers "laptop allowed", as in a game started from the menu."""
    a = g.p.modules()["hitmandlc.dlc"] + GETTER
    old = g.p.read(a, len(STOCK))
    if old != STOCK: raise RuntimeError("laptop getter: unexpected bytes " + old.hex())
    g.patch_memory(a, b"\xb0\x01\xc3")                # mov al, 1 ; ret
