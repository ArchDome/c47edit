"""Ghidra (J:\\Tools\\ghidra_12.2, JDK J:\\Tools\\jdk-25; settings/cache/temp redirected to J:\\Tools\\ghidra_home in
support/launch.properties - nothing on C:) for the game's DLLs: headless import + auto-analysis into the project
J:\\Tools\\ghidra_projects\\C47, then ExportDecomp.java (J:\\Tools\\ghidra_scripts) writes every function's decompiled C
to J:\\Tools\\ghidra_projects\\decomp\\<dll>.c - grep it by address ("// ==== 0fddf6f0") or name.
Input: the clean GOG install's binaries (never the modded ones). Output stays OUT of the repo: it is derived from the
game's code and must never be uploaded.

python re/ghidra_setup.py [dll ...]      default: the engine DLLs below, one after another (~minutes each)
python re/ghidra_setup.py --export-only HitmanDlc.dlc     re-export after renaming things in the project
python re/ghidra_setup.py --export-only --vtables HitmanDlc.dlc   + create functions Ghidra missed (vtable-only)
"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
GHIDRA = r"J:\Tools\ghidra_12.2"
PROJ_DIR, PROJ = r"J:\Tools\ghidra_projects", "C47"
SCRIPTS = os.path.join(HERE, "ghidra_scripts")      # ours (versioned): ExportDecomp.java, CreateVtableFunctions.java
OUT = r"J:\Tools\ghidra_projects\decomp"
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
DEFAULT = ["HitmanDlc.dlc", "system.dll", "EngineData.dll", "RenderOpenGL.dll", "GSC.dll", "Globals.dll", "Locale.dll",
           "hitman.exe"]

def run(dll, export_only=False):
    head = os.path.join(GHIDRA, "support", "analyzeHeadless.bat")
    env = dict(os.environ, TEMP=r"J:\Tools\ghidra_home\temp", TMP=r"J:\Tools\ghidra_home\temp", JAVA_HOME=r"J:\Tools\jdk-25")
    env["PATH"] = r"J:\Tools\jdk-25\bin;" + env.get("PATH", "")      # the launcher looks for java before its override
    if export_only:
        cmd = [head, PROJ_DIR, PROJ, "-process", dll, "-noanalysis", "-scriptPath", SCRIPTS]
        if "--vtables" in sys.argv: cmd += ["-postScript", "CreateVtableFunctions.java"]   # functions only reached via vtables
        cmd += ["-postScript", "ExportDecomp.java", OUT]
    else:
        src = os.path.join(FRESH, dll)
        if not os.path.exists(src): print("missing", src); return False
        cmd = [head, PROJ_DIR, PROJ, "-import", src, "-overwrite", "-scriptPath", SCRIPTS,
               "-postScript", "ExportDecomp.java", OUT]
    t0 = time.time()
    log = os.path.join(PROJ_DIR, "log_%s.txt" % os.path.basename(dll))   # dll may be a full path (other titles' dumps)
    with open(log, "w", encoding="utf-8", errors="replace") as f:
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, env=env)
    tail = [l.strip() for l in open(log, encoding="utf-8", errors="replace") if "ExportDecomp:" in l or "ERROR" in l][-3:]
    print("%-18s exit %d in %.0f s  %s" % (dll, r.returncode, time.time() - t0, " | ".join(tail)), flush=True)
    return r.returncode == 0

def main():
    os.makedirs(PROJ_DIR, exist_ok=True); os.makedirs(OUT, exist_ok=True)
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    for dll in args or DEFAULT: run(dll, "--export-only" in sys.argv)

if __name__ == "__main__":
    main()
