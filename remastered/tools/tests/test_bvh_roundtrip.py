"""Test: the Blender round trip of 47's clips (tools/anm_bvh.py -> .bvh -> tools/bvh_anm.py -> Pack.ANM) changes
nothing when nothing is edited - directly, and through Blender 5.2 (headless: import with the guide's settings, export
with the guide's settings; tasks/notes/animation-pipeline.md section 8).

python tools/tests/test_bvh_roundtrip.py [--level C1_HongKong/C1_4.zip] [--noblender] [--clips a,b]

For each clip (default: Walk_Forward, Stand_Relaxed, Run, Turn_90_Left, Walk_Right, Sneak_Forward): export it to BVH,
put the BVH back as the same clip (replace) and as OWN_<clip> (add), decode both and compare with the original, every
bone, every frame: rotations within MAX_DEG, positions (bone lengths, hips, root motion) within MAX_CM. With Blender
(J:/GameDev/Blender/blender.exe, -b --factory-startup): the BVH goes through Blender's import + export first.
No game is started. Files: tools/_tmp_bvh/roundtrip/ (git-ignored: game data). exit 0 = pass
"""
import math, os, subprocess, sys, zipfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
import anm_decode as A
import anm_expand as E
import anm_bvh as B
import bvh_anm as BA

MUTATE = [("const", "MAX_DEG", 0.0)]   # tests/mutate.py (batch 1 proofs: tasks/notes/test-audit-antigravity.md)
BLENDER = r"J:\GameDev\Blender\blender.exe"
MAX_DEG = 0.15         # key quantisation is ~0.01 deg; BVH text 4 decimals
MAX_CM = 0.05
OUT = os.path.join(TOOLS, "_tmp_bvh", "roundtrip")
CLIPS = ["Walk_Forward", "Stand_Relaxed", "Run", "Turn_90_Left", "Walk_Right", "Sneak_Forward"]

# Blender: the guide's settings. Import: Scale 0.01 (cm -> m), Forward -Z, Up Y, Update Scene FPS + Duration;
# export: Scale 100, Rotation Native (each bone keeps the BVH's ZXY), all frames of the scene.
BL_SCRIPT = r'''
import bpy, sys
src, dst = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.import_anim.bvh(filepath=src, global_scale=0.01, axis_forward="-Z", axis_up="Y",
                        update_scene_fps=True, update_scene_duration=True, rotate_mode="NATIVE")
ob = bpy.context.view_layer.objects.active
a, b = ob.animation_data.action.frame_range
print("RT scene", bpy.context.scene.frame_start, bpy.context.scene.frame_end, "action", a, b, "fps", bpy.context.scene.render.fps)
bpy.ops.export_anim.bvh(filepath=dst, global_scale=100.0, rotate_mode="NATIVE", frame_start=int(a), frame_end=int(b))
'''


def qd(a, b):
    na = math.sqrt(sum(x * x for x in a)); nb = math.sqrt(sum(x * x for x in b))
    d = abs(sum(x * y for x, y in zip(a, b))) / (na * nb)
    return 2 * math.degrees(math.atan2(math.sqrt(max(0.0, 1 - d * d)), d))   # (acos is coarse near 1)


def compare(a, b):
    """max rotation deg, max position cm over all bones / frames of two decoded clips {bone: (rots, poss)}."""
    dr = dp = 0.0
    for bone, (r0, p0) in a.items():
        r1, p1 = b[bone]
        if len(r0) != len(r1): return 999.0, 999.0
        dr = max(dr, max(qd(x, y) for x, y in zip(r0, r1)))
        dp = max(dp, max(max(abs(u - v) for u, v in zip(x, y)) for x, y in zip(p0, p1)))
    return dr, dp


def main():
    args = sys.argv[1:]
    level = args[args.index("--level") + 1] if "--level" in args else os.path.join(E.TEST_GAME, "C1_HongKong", "C1_4.zip")
    clips = args[args.index("--clips") + 1].split(",") if "--clips" in args else CLIPS
    blender = "--noblender" not in args and os.path.exists(BLENDER)
    os.makedirs(OUT, exist_ok=True)
    zin, full_m, rep_m, src = BA.load_pack(level, E.TEST_GAME)
    orig = A.Anm(src)
    ok = True
    script = os.path.join(OUT, "bl_roundtrip.py"); open(script, "w").write(BL_SCRIPT)
    for clip in clips:
        si, m = orig.find(clip, 0)
        _, _, tr0 = BA.clip_tracks(orig, si, m)
        path, nfr = B.export_tracks(tr0, clip, OUT)
        ways = [("direct", path)]
        if blender:
            bl = os.path.join(OUT, clip + "_blender.bvh")
            r = subprocess.run([BLENDER, "-b", "--factory-startup", "--python", script, "--", path, bl],
                               capture_output=True, text=True, timeout=300)
            print("   ", " ".join(l for l in r.stdout.splitlines() if l.startswith("RT ")))
            if not os.path.exists(bl):
                print("%s: Blender export failed:\n%s" % (clip, (r.stdout + r.stderr)[-1500:])); ok = False; continue
            ways.append(("Blender 5.2", bl))
        for way, bvh in ways:
            notes = []
            pack = BA.apply(src, [(clip, bvh, None), (clip, bvh, "OWN_" + clip)], log=notes.append)
            new = A.Anm(pack)
            res = []
            for nm in (clip, "OWN_" + clip):
                si2, m2 = new.find(nm, 0)
                _, _, tr1 = BA.clip_tracks(new, si2, m2)
                res.append(compare(tr0, tr1))
            good = all(dr <= MAX_DEG and dp <= MAX_CM for dr, dp in res)
            ok &= good
            print("%-14s %-11s %3d frames: replaced max %.3f deg %.3f cm | added max %.3f deg %.3f cm: %s%s" % (
                clip, way, nfr, res[0][0], res[0][1], res[1][0], res[1][1], "ok" if good else "DIFFERENT",
                ("  [" + "; ".join(n.strip() for n in notes if "replaced" not in n and "added" not in n) + "]")
                if any("replaced" not in n and "added" not in n for n in notes) else ""))
    print("PASS" if ok else "FAIL")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
