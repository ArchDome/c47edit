"""Static test (no game, ~10 s): unit tests of the plugins' pure helper files, compiled on their own with the host
rustc (`rustc --test`; the plugins themselves are no_std i686 DLLs and have no test harness).

Files (each a module with no crate imports, included by its plugin with #[path]; its #[cfg(test)] tests run here):
  plugins/c47menu/src/tt_format.rs   the load screen turntable's .c47tt frame runs (bughunt-gfx #6): a truncated literal
                                     run is refused (frame_ok) and never read past (decode_frame); a frame ends at its own
                                     length, not at a bigger buffer's end; plus every frame of the test install's
                                     LoadScreen\\*.c47tt walks cleanly (env C47TT_FILES)
  plugins/c47gfx/src/texpath.rs      c47gfx's texture folder join (bughunt-gfx #9): a TextureFolder longer than 259 bytes
                                     with the plugin folder is refused (None), not written past the 300-byte buffer
  plugins/c47gfx/src/winrect.rs      borderless window placement (rect_for): centred, odd gaps round to the top left, a
                                     window bigger than the monitor keeps its corner (each axis on its own), negative
                                     monitor origins (a screen left of / above the primary), an empty monitor rect
  plugins/c47hud/src/scale.rs        c47hud.ini [HUD] Scale read / written: auto / empty = 0, a comma as the decimal
                                     point, a second point ignored, junk after the NUL ignored; "x.yy" rounding, negative
                                     and NaN written as 0.00; every 0.25 step from 1.00 to 9.75 reads back the same
  plugins/c47turn/src/angle.rs       wrap_pi (in range unchanged, just past +-pi, many turns, the short way round between
                                     headings, NaN passes through) and the libm-free sin_cos (within 2e-5 of the library
                                     over -pi..pi, odd / even, exact points)
  plugins/c47menu/src/pad_btns.rs    c47menu.ini [ControllerMap] button names: case-blind exact names, Back / View /
                                     Select one bit, lists split on , space +, None / - = unbound, nothing usable = keep
                                     the default; the page text: table order, cleared and NUL-terminated within 32 bytes
                                     with every button bound, unknown bits only = empty, and it reads back the same mask
  plugins/c47menu/src/ls_pure.rs     laptop.rs (LaptopSpace): on the briefing laptop Space starts once (repeats / release eaten),
                                     Esc eaten unless it is the plugin's own press, off the briefing / switched off / console
                                     open nothing changes; a held Space stays masked until let go; a laptop click's up waits
                                     for 2 laptop frames (ls_pure.rs MIN_MS / CAP_MS)
  plugins/c47menu/src/sv_pure.rs     saves.rs: a wait's time-out read signed (an F9 stamped after the worker's tick read
                                     was "over 8 s old" at once: "That save could not be loaded")
  plugins/c47menu/src/dual_pure.rs   the laptop shop's [2x] box: clear of every pistol's name and the ammo column on any
                                     screen shape (the old fixed screen x was only right on 4:3), long names shortened
                                     with "..", and the money: 2x on / off, ticked or not, too dear, the ammo kept
  plugins/c47menu/src/coin_pure.rs   coin.rs: a load / restart / level change is a new mission copy also with 47 at the old
                                     address, a later clock or under a second later (the pause hub is not); a press made
                                     or let go in a menu or by a dead 47 is forgotten; press length -> range
  plugins/c47menu/src/wall_math.rs   blood stains on walls: sizes (head > body > arm, strong gun > pistol, near > far),
                                     axes and corners flat on the surface and never mirrored, no NaN
  plugins/c47menu/src/ft_pure.rs     footstep_turn.rs: a guard's hold is taken off only on the man it was put on (another one at the
                                     same address after a load is left alone; a stale entry of the same man is freed); the
                                     turn speed for both sneak speeds
  plugins/c47menu/src/ww_pure.rs     wheel.rs: the wheel's slow motion handed back - still ours = restored, under a
                                     screen's freeze (F6's save screen, 0.0001) owed until the close writes ours back,
                                     someone else's scale (bullet time, fast forward, a load's 1.0) left alone
  plugins/c47menu/src/scene_ref.rs   which scene ints hold an object's number (never written back by a load), by name
  plugins/c47menu/src/dr_pure.rs     dual_reload.rs: an item is a gun only if its type is a weapon group with a magazine;
                                     any other class (the suitcase) is never asked for a magazine (it ended the game)
  plugins/c47menu/src/end_rows.rs    MISSION COMPLETE: no two rows of the panel touch with 0 to 6 lines under the statistics
                                     (profiles, trophies, unlocked weapons), all inside the panel; the old places fail
  plugins/c47menu/src/mission_key_pure.rs  another copy of the mission by its clock; 47's own laptop (its scene starts the clock again) is none
  plugins/c47menu/src/dd_pure.rs     draw_dist.rs: the steps of [ and ], 100 % = the level's own range bit for bit, never
                                     multiplied twice, held repeats wait, the line on screen
  plugins/common/clock.rs            the mission's clock through the Esc pause hub (a3-clock): held from a hub / menu
                                     load until the mission runs frames again (also a load seen before the drop, a hub
                                     open longer than the mission), a real load / a new mission's laptop still drops,
                                     no scene hook = the raw clock; scene names with / without a folder
Build output and rustc's temp files go to tools/test-results/plugin_units (J:, never C:).  exit 0 = every unit test passes
"""
import glob, os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
OUT = os.path.join(TOOLS, "test-results", "plugin_units")
FILES = [os.path.join(C47, "plugins", "c47menu", "src", "tt_format.rs"),
         os.path.join(C47, "plugins", "c47gfx", "src", "texpath.rs"),
         os.path.join(C47, "plugins", "c47gfx", "src", "winrect.rs"),
         os.path.join(C47, "plugins", "c47hud", "src", "scale.rs"),
         os.path.join(C47, "plugins", "c47turn", "src", "angle.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "pad_btns.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "sv_pure.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "dual_pure.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "coin_pure.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "wall_math.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "ft_pure.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "dr_sea.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "ww_pure.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "scene_ref.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "dr_pure.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "end_rows.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "ls_pure.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "mission_key_pure.rs"),
         os.path.join(C47, "plugins", "c47menu", "src", "dd_pure.rs"),
         os.path.join(C47, "plugins", "common", "clock.rs")]
GAME = os.environ.get("C47_GAME", os.path.join(C47, "build", "Hitman Codename 47 TEST"))

def rustc():
    r = shutil.which("rustc") or os.path.join(os.path.expanduser("~"), ".cargo", "bin", "rustc.exe")
    if not os.path.exists(r):              # the laptop (run_all's second machine) has no Rust toolchain: not run there
        print("SKIP: rustc not found on this machine (rustup, see plugins/README.md)"); sys.exit(0)
    return r

def main():
    os.makedirs(OUT, exist_ok=True)
    env = dict(os.environ, TMP=OUT, TEMP=OUT)            # rustc / the linker write temp files: keep them on J:
    tts = sorted(glob.glob(os.path.join(GAME, "LoadScreen", "*.c47tt")))
    env["C47TT_FILES"] = ";".join(tts)
    res = {}
    for src in FILES:
        name = os.path.splitext(os.path.basename(src))[0]
        exe = os.path.join(OUT, name + "_test.exe")
        b = subprocess.run([rustc(), "--edition", "2021", "--test", "-O", src, "-o", exe], capture_output=True, text=True, env=env)
        if b.returncode:
            print("%s: build failed\n%s" % (name, b.stderr[-1500:])); res[name] = False; continue
        r = subprocess.run([exe, "--nocapture", "--test-threads", "1"], capture_output=True, text=True, env=env)
        lines = [l for l in r.stdout.splitlines() if l.startswith(("test ", "test result")) or "frames ok" in l or "panicked" in l]
        print("%s:\n  %s" % (name, "\n  ".join(lines)))
        if r.returncode: print(r.stdout[-1500:])
        res[name] = r.returncode == 0
    print("turntable files checked: %d (%s)" % (len(tts), ", ".join(os.path.basename(t) for t in tts) or "none"))
    res["a shipped .c47tt checked"] = len(tts) > 0
    for k, v in res.items(): print("%-28s %s" % (k, "ok" if v else "FAIL"))
    ok = all(res.values())
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
