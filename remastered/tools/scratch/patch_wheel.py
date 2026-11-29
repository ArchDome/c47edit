"""Scratch: c47menu - mouse wheel cycles items (WheelItems). See the comments inserted into lib.rs."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugins", "c47menu", "src", "lib.rs")
s = open(p, encoding="utf-8").read()
BS = chr(92)

def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new)

# 1. state + worker tick, right before the FirstPerson section
anchor = "// ---------------------------------------------------------------- FirstPerson: V toggles a first-person camera"
rep(anchor, """// ---------------------------------------------------------------- WheelItems: the mouse wheel cycles items
// The game ignores WM_MOUSEWHEEL. In a mission the wheel now steps through the item menu like modern Hitman: the first
// notch opens it (PageDown - the bar starts on the item in hand) and every notch steps one row (down = PageDown =
// next, up = PageUp); 0.7 s after the last notch a left click takes the highlighted item. The game's own keys do
// all the work (posted to the window by the worker, one press per ~50 ms). Not while a quick key runs.
static WHEEL_ON: AtomicUsize = AtomicUsize::new(0);
static W_PEND: AtomicIsize = AtomicIsize::new(0);                 // notches not stepped yet (+ = down / next)
static W_LAST: AtomicUsize = AtomicUsize::new(0);                 // last notch (GetTickCount)
static W_STATE: AtomicUsize = AtomicUsize::new(0);                // 0 idle, 1 opening, 2 open, 3 key down, 4 click down
static W_AT: AtomicUsize = AtomicUsize::new(0);
static W_UNTIL: AtomicUsize = AtomicUsize::new(0);
static W_DIR: AtomicUsize = AtomicUsize::new(0);
static W_HWND: AtomicUsize = AtomicUsize::new(0);
const WHEEL_TAKE_MS: u32 = 700;

unsafe fn wheel_reset() { W_STATE.store(0, SeqCst); W_PEND.store(0, SeqCst); }

unsafe fn wheel_tick(now: u32) {
    let st = W_STATE.load(SeqCst);
    if st == 0 && W_PEND.load(SeqCst) == 0 { return; }
    let due = |at: usize| now.wrapping_sub(at as u32) < 0x8000_0000;
    if !due(W_AT.load(SeqCst)) { return; }
    let nv = match &NAV { Some(n) => n, None => { wheel_reset(); return } };
    let h = W_HWND.load(SeqCst);
    let list = qi_list(nv);
    let open = list != 0 && u32at(list + 0x3c) & SHOWN != 0;
    match st {
        0 => {
            W_UNTIL.store(now.wrapping_add(3000) as usize, SeqCst);
            if open { W_STATE.store(2, SeqCst); return; }
            qi_key(h, 0x22, false); W_STATE.store(1, SeqCst); W_AT.store(now.wrapping_add(40) as usize, SeqCst);
        }
        1 => { qi_key(h, 0x22, true); W_STATE.store(2, SeqCst); W_AT.store(now.wrapping_add(30) as usize, SeqCst); }
        2 => {
            if !open {                                           // not open (yet), or closed by the player
                if due(W_UNTIL.load(SeqCst)) || W_PEND.load(SeqCst) == 0 { wheel_reset(); }
                W_AT.store(now.wrapping_add(10) as usize, SeqCst); return;
            }
            W_UNTIL.store(now.wrapping_add(3000) as usize, SeqCst);
            let p = W_PEND.load(SeqCst);
            if p != 0 {
                let vk = if p > 0 { 0x22 } else { 0x21 };
                W_PEND.fetch_sub(if p > 0 { 1 } else { -1 }, SeqCst);
                qi_key(h, vk, false); W_DIR.store(vk, SeqCst);
                W_STATE.store(3, SeqCst); W_AT.store(now.wrapping_add(25) as usize, SeqCst); return;
            }
            if now.wrapping_sub(W_LAST.load(SeqCst) as u32) >= WHEEL_TAKE_MS {   // quiet: take the highlighted item
                let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
                let c = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
                (nv.post.unwrap())(h, 0x0201, 1, c); CLICK_AT.store(c as usize, SeqCst);
                W_STATE.store(4, SeqCst); W_AT.store(now.wrapping_add(50) as usize, SeqCst);
            } else { W_AT.store(now.wrapping_add(20) as usize, SeqCst); }
        }
        3 => { qi_key(h, W_DIR.load(SeqCst), true); W_STATE.store(2, SeqCst); W_AT.store(now.wrapping_add(25) as usize, SeqCst); }
        _ => {
            (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize);
            wheel_reset();
        }
    }
}

""" + anchor)

# 2. window hook: WM_MOUSEWHEEL
rep("""    if (msg == 0x0100 || msg == 0x0101) && QI_READY.load(SeqCst) == 1 {    // quick item keys (never reach the game)""",
"""    if msg == 0x020A && WHEEL_ON.load(SeqCst) == 1 && CONSOLE.load(SeqCst) == 0 {   // mouse wheel: cycle items
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if !menu && !laptop_up() && QI_SLOT.load(SeqCst) == 0 {
            let delta = ((wp >> 16) & 0xffff) as u16 as i16;
            if delta != 0 {
                W_HWND.store(h, SeqCst);
                if let Some(t) = TICKS { W_LAST.store(t() as usize, SeqCst); }
                W_PEND.fetch_add(if delta < 0 { 1 } else { -1 }, SeqCst);
                return 0;
            }
        }
    }
    if (msg == 0x0100 || msg == 0x0101) && QI_READY.load(SeqCst) == 1 {    // quick item keys (never reach the game)""")

# 3. quick keys wait while the wheel works
rep("""            if lp & (1 << 30) == 0 && QI_SLOT.load(SeqCst) == 0 {""",
    """            if lp & (1 << 30) == 0 && QI_SLOT.load(SeqCst) == 0 && W_STATE.load(SeqCst) == 0 && W_PEND.load(SeqCst) == 0 {""")

# 4. worker tick + setup (ini WheelItems, needs the quick-items lookups)
rep("        if let Some(t) = TICKS { slide_tick(t()); qi_tick(t()); }",
    "        if let Some(t) = TICKS { slide_tick(t()); qi_tick(t()); wheel_tick(t()); }")
rep("            QI_READY.store(1, SeqCst); state |= 32;\n",
    "            QI_READY.store(1, SeqCst); state |= 32;\n"
    "            if gpi(b\"Menu" + BS + "0\".as_ptr(), b\"WheelItems" + BS + "0\".as_ptr(), 1, ini) != 0 { WHEEL_ON.store(1, SeqCst); state |= 128; }\n")
open(p, "w", encoding="utf-8").write(s)
print("ok", s.count(chr(0)))
