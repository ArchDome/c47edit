"""Static test (no game, seconds): a preset brings the owner's own files the packaged installer does not have.

fight_music's track (music-preview -> Sounds/FightMusic.wav) and the upscaled textures with the playtest's own switches
(c47_tex_options), through playtest_preset.own_sounds / own_textures, which make_playtest.new and "Apply preset.bat" call.
On stand-in files in test-results; c47_tex_options.fill is replaced by a recorder.
  1. fight_music on: the track is copied; off: no file.   2. the preset playtest023 has it on, and the owner's texture picks
  (fine_dirt, smooth_signs) are on in its switches just as in mod/features.ini.
  3. textures: an empty folder is filled; in a full one only the pictures of a changed switch move, both ways, also when a preset
     without upscaled textures was applied in between; the player's own picture stays; a change that fails is a message, not an end,
     and is tried again; "Apply preset.bat" (apply) has written settings and state before it touches a picture.
  4. the preset's own c47gfx keys (presets/graphics.ini, written after the install) do not set ShadowVolume=0 over stencil_shadows.
`--stock`: the two steps do nothing (as before 2026-12-25): must FAIL."""
import os, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS); sys.path.insert(0, TOOLS)
import playtest_preset as P, c47_tex_options as T
RUN_ALONE = False
STOCK = "--stock" in sys.argv
MUTATE = [("const", "STOCK", True)]

def put(p, text="x"):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").write(text)

def main():
    base = open(os.path.join(C47, "mod", "features.ini"), encoding="utf-8").read(); pr = P.load("playtest023"); on = P.features_text(base, pr)
    if STOCK: P.own_sounds = P.own_textures = lambda *a, **k: None
    work = os.path.join(TOOLS, "test-results", "preset_own_files"); shutil.rmtree(work, ignore_errors=True)
    root, game, off = os.path.join(work, "root"), os.path.join(work, "game"), os.path.join(work, "off"); calls = []; checks = {}
    keep = P.C47, T.OPTIONS, T.files
    try:
        put(os.path.join(root, "music-preview", "Romania", "Mellow Fighting.wav"), "track"); [put(os.path.join(root, "mod", "assets", "textures", n + ".png"), "pack " + n) for n in "ABCDE"]
        tex = os.path.join(game, "scripts", pr["inis"]["c47gfx.ini"]["Render"].get("TextureFolder", "textures"))
        look = lambda: {n: open(os.path.join(tex, n + ".png")).read() if os.path.exists(os.path.join(tex, n + ".png")) else None for n in "ABCDE"}
        FILES = {"fine_dirt": ["A"], "smooth_signs": ["B", "C"], "sharp_theatre_walls": ["D", "E"]}; bad = []
        def option(k):
            def f(folder):
                calls.append(k)
                if k in bad: raise RuntimeError("no upscaler here")
                for n in FILES[k]:
                    if n == "C": os.remove(os.path.join(folder, "C.png"))          # smooth_signs' "original": no file
                    else: put(os.path.join(folder, n + ".png"), k)
                return FILES[k]
            return f
        P.C47 = root; T.OPTIONS = {k: option(k) for k in FILES}; T.files = lambda k: FILES[k]
        P.own_sounds(game, on); P.own_sounds(off, base)
        checks["fight_music on: the track is there"] = os.path.exists(os.path.join(game, "Sounds", "FightMusic.wav"))
        checks["fight_music off: no file"] = not os.path.exists(os.path.join(off, "Sounds"))
        a, b = P.switches(base), P.switches(on)
        checks["the owner's texture picks are on in both"] = all(a.get(k) and b.get(k) for k in ("fine_dirt", "smooth_signs"))
        P.own_textures(game, pr, on); full = {"A": "fine_dirt", "B": "smooth_signs", "C": None, "D": "sharp_theatre_walls", "E": "sharp_theatre_walls"} if not STOCK else {}
        checks["an empty folder is filled"] = not STOCK and look() == full
        P.own_textures(game, pr, on); P.own_textures(game, pr, on, on); checks["a full one is left alone"] = len(calls) == 3 and look() == full
        st = P.read_state(game); st["features"] = "a text a preset without textures left"; os.makedirs(game, exist_ok=True); P.write_state(game, st)
        put(os.path.join(tex, "E.png"), "the player's"); walls = P.set_keys(on, "levels", {"sharp_theatre_walls": "no"})
        P.own_textures(game, pr, walls, walls)               # `before` lies, as after playtest023 -> none -> fewer_extras
        checks["a changed switch: its pictures only"] = look() == dict(full, D="pack D", E="the player's") and len(calls) == 3
        put(os.path.join(tex, "E.png"), "pack E"); bad.append("sharp_theatre_walls"); lock, T.U.LOCK = T.U.LOCK, os.path.join(work, "lock")
        P.own_textures(game, pr, on, strict=False); same = look() == dict(full, D="pack D", E="pack E") and len(calls) == 4
        put(T.U.LOCK); bad.clear(); P.own_textures(game, pr, on, strict=False); busy = len(calls) == 4 and look()["D"] == "pack D"   # a build runs: not even tried
        os.remove(T.U.LOCK); T.U.LOCK = lock; P.own_textures(game, pr, on, strict=not os.path.exists(lock))
        checks["a failure or a build: the old ones stay"] = same and busy and not STOCK
        checks["and the next Apply tries again"] = os.path.exists(lock) or look() == full
        signs = P.set_keys(on, "graphics", {"smooth_signs": "no"}); P.own_textures(game, pr, signs)
        checks["a taken away picture comes back"] = look().get("C") == "pack C"
        src = open(P.__file__, encoding="utf-8").read(); src = src[src.index("def apply("):src.index("def main(")]
        checks["apply: settings and state first"] = 0 < src.index("set_plugin_keys(") < src.index("write_state(game, st)") < src.index("own_textures(")
        light = pr["inis"]["c47gfx.ini"].get("Light", {})
        # playtest023 has it off since 12-25 (dark bands on 47's head): then nothing to turn off; on, no plugin key may undo it
        checks["no plugin key turns stencil_shadows off again"] = (not b.get("stencil_shadows") or light.get("ShadowVolume", "1") != "0") and not STOCK
    finally:
        P.C47, T.OPTIONS, T.files = keep; shutil.rmtree(work, ignore_errors=True)
    for k, v in checks.items(): print("%-45s %s" % (k, "ok" if v else "FAIL"))
    ok = all(checks.values()); print("RESULT", "PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
