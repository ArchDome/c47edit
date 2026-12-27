"""Make a git worktree of this project ready to build and test on its own (see AGENTS.md, "Parallel work").

    git worktree add ..\\C47-wt\\<name> -b <name>        (from the main checkout J:\\GameDev\\C47)
    cd ..\\C47-wt\\<name>  ;  python tools\\worktree_setup.py

Links (directory junctions, read-only use) the big inputs git doesn't hold - the clean GOG install,
mod/handmade and the audio tool's sounds (death jingle) - from the main checkout, copies the built settings window
(mod/assets/launcher/C47Settings.exe, the TEST install's Setup.exe), then builds this worktree's own plugins (mod/assets/plugins) and test install
(build/Hitman Codename 47 TEST) so its headless tests never touch the main checkout's files.
--no-build: links only.
"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
LINKS = ["Hitman Codename 47 GOG FRESH", os.path.join("mod", "handmade"),
         os.path.join("editors", "HitmanAudioTool_v1.0.1")]   # rr_voice's sounds: Cool Sounds/Full Death Jingle.wav (death_jingle)
COPIES = [os.path.join("mod", "assets", "launcher", "C47Settings.exe")]   # gitignored build output: settings_launcher's Setup.exe

def main_checkout():
    common = subprocess.run(["git", "-C", C47, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                            capture_output=True, text=True, check=True).stdout.strip()
    return os.path.dirname(os.path.normpath(common))

def main():
    main_dir = main_checkout()
    if os.path.normcase(os.path.normpath(main_dir)) == os.path.normcase(os.path.normpath(C47)):
        sys.exit("this is the main checkout - run me inside a worktree")
    for rel in LINKS:
        dst, src = os.path.join(C47, rel), os.path.join(main_dir, rel)
        if os.path.exists(dst): print("ok    ", rel); continue
        if not os.path.exists(src): sys.exit("missing in the main checkout: " + src)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        subprocess.run(["cmd", "/c", "mklink", "/J", dst, src], check=True, capture_output=True)
        print("linked", rel, "->", src)
    for rel in COPIES:                               # copied, not linked: a worktree may rebuild it (build_launcher.py)
        dst, src = os.path.join(C47, rel), os.path.join(main_dir, rel)
        if os.path.exists(dst): print("ok    ", rel); continue
        if not os.path.exists(src): print("absent", rel, "(not built in the main checkout)"); continue
        os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
        print("copied", rel)
    if "--no-build" in sys.argv: return
    # build_mod imports c47_to_glb from "mind palace/tools" next to the MAIN checkout; a worktree under
    # .claude/worktrees has no such sibling, so put the main checkout's one on PYTHONPATH (2026-12-21)
    env = dict(os.environ)
    mp = os.path.join(os.path.dirname(main_dir), "mind palace", "tools")
    if os.path.isdir(mp): env["PYTHONPATH"] = os.pathsep.join(p for p in (mp, env.get("PYTHONPATH")) if p)
    for step in (["build_plugins.py"], ["build_mod.py"]):
        print("==", " ".join(step), flush=True)
        r = subprocess.run([sys.executable] + step, cwd=HERE, env=env)
        if r.returncode: sys.exit("%s failed" % step[0])
    print("worktree ready:", C47)

if __name__ == "__main__":
    main()
