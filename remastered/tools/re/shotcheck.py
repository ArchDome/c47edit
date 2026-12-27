"""Capture sanity for every screenshot helper (headless.Game.shot, hclib / h2lib / bmlib shot): a blank picture must
never pass silently (tasks/notes/qa-research.md #2 / #7, policy 4 in tasks/REVIEW_PLAN.md).

check(img, prev=None, blank_ok=False, expect_change=False, what="shot") -> img
  - smaller than 8x8                                  -> BlankShot
  - one flat colour (every channel's max - min <= 2,  -> BlankShot, unless blank_ok=True (a test that WANTS a black
    e.g. the all-black PrintWindow of a hidden desktop)  curtain / fade frame says so)
  - byte-identical to `prev` (the same helper's last   -> img.info["same_as_previous"] = True and one "SHOT SAME" line;
    picture)                                             BlankShot only with expect_change=True (a static menu or a
                                                         paused scene legitimately repeats)
The error text starts with "BLANK SHOT", which run_all's log guard also turns into FAIL(log) if a test caught it.
"""

class BlankShot(RuntimeError):
    """The capture is empty / one colour (or unchanged where a change was promised)."""

FLAT = 2            # max - min per channel at or under this = one colour (JPEG-free captures: real frames are far above)

def flat(img):
    """True when the picture is one colour (within FLAT grey levels per channel)."""
    ext = img.convert("RGB").getextrema()
    return all(hi - lo <= FLAT for lo, hi in ext)

def check(img, prev=None, blank_ok=False, expect_change=False, what="shot"):
    w, h = img.size
    if w < 8 or h < 8:
        raise BlankShot("BLANK SHOT: %s is %dx%d" % (what, w, h))
    if not blank_ok and flat(img):
        c = img.convert("RGB").getpixel((0, 0))
        raise BlankShot("BLANK SHOT: %s is one colour %s at %dx%d (pass blank_ok=True if a black / flat frame is the "
                        "point)" % (what, tuple(c), w, h))
    if prev is not None and prev.size == img.size and prev.tobytes() == img.tobytes():
        img.info["same_as_previous"] = True
        if expect_change:
            raise BlankShot("BLANK SHOT: %s is identical to the previous one (expect_change=True)" % what)
        print("SHOT SAME: %s is identical to the previous picture" % what, flush=True)
    return img
