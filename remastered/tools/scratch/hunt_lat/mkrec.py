"""Builds a RECORDING c47menu.asi (no effect on the run): python mkrec.py <npc_collide.rs> <out.asi>. Every frame of every moving NPC
goes into c47menu_npc_rec: [count, then 8 x f32: ms, tlo (bits), engine x y z, free x y z]. walls_rec.py reads it. The source is put back."""
import os, shutil, subprocess, sys
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))); P = os.path.join(R, "plugins", "c47menu", "src", "npc_collide.rs")
keep = open(P, "rb").read(); s = open(sys.argv[1], encoding="utf8", newline="").read().replace("\r\n", "\n")
def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:70]); s = s.replace(a, b)
rep("unsafe fn scene(nv", "#[no_mangle]\npub static mut c47menu_npc_rec: [u32; 1 + 8 * 200000] = [0; 1 + 8 * 200000];\n"
    "unsafe fn rec(ms: usize, t: usize, a: [f32; 3], f: [f32; 3]) {\n    let r = core::ptr::addr_of_mut!(c47menu_npc_rec) as *mut u32; let n = *r as usize; if n >= 200000 { return; }\n"
    "    let v = [ms as u32, t as u32, a[0].to_bits(), a[1].to_bits(), a[2].to_bits(), f[0].to_bits(), f[1].to_bits(), f[2].to_bits()];\n"
    "    for i in 0..8 { *r.add(1 + n * 8 + i) = v[i]; }\n    *r = n as u32 + 1;\n}\n\nunsafe fn scene(nv")
rep("        let at = p;  ", "        if e.seen && ((p[0] - e.free[0]).abs() + (p[2] - e.free[2]).abs() > 0.5 || e.chase) { rec(now, e.tlo, p, e.free); }\n        let at = p;  ")
try:
    open(P, "w", encoding="utf8", newline="").write(s)
    r = subprocess.run([sys.executable, os.path.join(R, "tools", "build_plugins.py")], capture_output=True, text=True)
    if r.returncode: print((r.stdout + r.stderr)[-3000:]); sys.exit(1)
    shutil.copy2(os.path.join(R, "mod", "assets", "plugins", "c47menu.asi"), sys.argv[2]); print("built", sys.argv[2])
finally: open(P, "wb").write(keep)
