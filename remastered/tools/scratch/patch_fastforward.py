"""Scratch: c47menu FastForward - hold a key to run the mission faster (the user's 'Phantom Pain cigar' idea)."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugins", "c47menu", "src", "lib.rs")
s = open(p, encoding="utf-8").read()
BS = chr(92)

def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new)

anchor = "// ---------------------------------------------------------------- WheelItems: the mouse wheel cycles items"
rep(anchor, """// ---------------------------------------------------------------- FastForward: hold a key to speed time up
// Like Phantom Pain's cigar: while the key is held in a mission, the game runs FF_SPEED times faster (the engine scales
// every frame's time step by the float at ZSysInterface +0x398d, normally 1.0; one step is capped at 0.1 s, so very
// low frame rates get less). Released, focus lost, or a menu / laptop / console comes up -> normal speed again.
// Only ever writes 1.0 back, and only if it set the speed itself.
static FF_ON: AtomicUsize = AtomicUsize::new(0);
static FF_KEY: AtomicUsize = AtomicUsize::new(0);
static FF_ACTIVE: AtomicUsize = AtomicUsize::new(0);
static mut FF_SPEED: f32 = 4.0;

unsafe fn ff_set(active: bool) {
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3991) { return; }
    let f = (si + 0x398d) as *mut f32;
    if active {
        if FF_ACTIVE.load(SeqCst) == 0 && f.read_unaligned() == 1.0 { f.write_unaligned(FF_SPEED); FF_ACTIVE.store(1, SeqCst); }
    } else if FF_ACTIVE.swap(0, SeqCst) != 0 {
        f.write_unaligned(1.0);
    }
}

""" + anchor)

rep("""    if msg == 0x020A && WHEEL_ON.load(SeqCst) == 1 && CONSOLE.load(SeqCst) == 0 {   // mouse wheel: cycle items""",
"""    if FF_ON.load(SeqCst) == 1 {                                     // fast forward key (held)
        if msg == 0x0008 || (msg == 0x001C && wp == 0) { ff_set(false); }   // WM_KILLFOCUS / deactivated
        if (msg == 0x0100 || msg == 0x0101) && wp == FF_KEY.load(SeqCst) && CONSOLE.load(SeqCst) == 0 {
            if msg == 0x0101 { ff_set(false); return 0; }
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if menu || laptop_up() { ff_set(false); }
            else if lp & (1 << 30) == 0 { ff_set(true); }
            return 0;
        }
    }
    if msg == 0x020A && WHEEL_ON.load(SeqCst) == 1 && CONSOLE.load(SeqCst) == 0 {   // mouse wheel: cycle items""")

rep("            if gpi(b\"Menu" + BS + "0\".as_ptr(), b\"WheelItems" + BS + "0\".as_ptr(), 1, ini) != 0 { WHEEL_ON.store(1, SeqCst); state |= 128; }\n",
    "            if gpi(b\"Menu" + BS + "0\".as_ptr(), b\"WheelItems" + BS + "0\".as_ptr(), 1, ini) != 0 { WHEEL_ON.store(1, SeqCst); state |= 128; }\n"
    "            let ffk = gpi(b\"Menu" + BS + "0\".as_ptr(), b\"FastForwardKey" + BS + "0\".as_ptr(), 0x54, ini) as usize & 0xff;   // T\n"
    "            let ffs = gpi(b\"Menu" + BS + "0\".as_ptr(), b\"FastForwardSpeed" + BS + "0\".as_ptr(), 4, ini);\n"
    "            if ffk != 0 && ffs > 1 { FF_KEY.store(ffk, SeqCst); FF_SPEED = (if ffs > 8 { 8 } else { ffs }) as f32; FF_ON.store(1, SeqCst); state |= 256; }\n")
# a menu coming up while the key is held: the worker drops back to normal speed
rep("        if let Some(t) = TICKS { slide_tick(t()); qi_tick(t()); wheel_tick(t()); }",
    "        if let Some(t) = TICKS { slide_tick(t()); qi_tick(t()); wheel_tick(t()); }\n"
    "        if FF_ACTIVE.load(SeqCst) != 0 && n % 10 == 0 {\n"
    "            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => false };\n"
    "            if menu || laptop_up() || CONSOLE.load(SeqCst) != 0 { ff_set(false); }\n"
    "        }")
open(p, "w", encoding="utf-8").write(s)
print("ok", s.count(chr(0)))
