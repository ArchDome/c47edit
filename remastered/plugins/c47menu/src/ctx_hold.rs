//! c47menu: hold the action key (E) to open the context menu; W / S scroll it (playtest 004).
//!
//! The stock context menu (CUI +0xc = CrossHairSelection, vtable 0xfeb1f94; items.rs) opens with the action
//! ActivateContext = the RIGHT mouse button (action table 0xfee2e2c), lists what can be done with the thing under the
//! crosshair ([cs+0x15] = count, [cs+0x69] must be 0, byte [cs+4] = open), steps with the wheel (SelectPrev1/Next1:
//! MW_UP / MW_DOWN) and chooses with Select = the LEFT mouse button. E (DoAction) runs the HUD's default action
//! (the "ACTION" panel). Measured (scratch/ctx_probe2.py, C1_2, 47 facing a fresh body, view tilted onto it): count 2,
//! a posted right click opens "Pick up UZI / Take clothes / Cancel".
//! Here, in a mission with a context menu available under the crosshair:
//!   E down      held back; released within HoldMs (200) = a tap: E is passed on (the default action, as before);
//!               still held after HoldMs = the game's own right click is posted (the menu opens)
//!   E up        with the menu open: the game's own left click (chooses the highlighted entry)
//!   W / S       while the menu is open (opened either way): one wheel notch up / down each press and key repeat
//!               (the game's own scroll path) - they don't reach the game, so 47 doesn't walk; a key-up whose key-down
//!               did reach the game still passes (no stuck walk)
//! The right mouse button keeps working as before. Keys are scan codes from Hitman.cfg (DoAction, WalkForward,
//! WalkBackWard; the last mapping counts, mouse_turn.rs). ini [Menu] HoldContext=1, HoldContextMs=200.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static HC_ON: AtomicUsize = AtomicUsize::new(0);
static HC_MS: AtomicUsize = AtomicUsize::new(200);
static HC_E: AtomicUsize = AtomicUsize::new(0x12);
static HC_W: AtomicUsize = AtomicUsize::new(0x11);
static HC_S: AtomicUsize = AtomicUsize::new(0x1f);
static HC_STATE: AtomicUsize = AtomicUsize::new(0);      // 0 idle, 1 E held (waiting), 2 right button down (ours),
                                                         // 3 menu opened by E, 4 left button down (choosing)
static HC_T0: AtomicUsize = AtomicUsize::new(0);
static HC_HWND: AtomicUsize = AtomicUsize::new(0);
static HC_ELP: AtomicUsize = AtomicUsize::new(0);        // lParam / wParam of the held-back E down
static HC_EWP: AtomicUsize = AtomicUsize::new(0);
static HC_PASS: AtomicUsize = AtomicUsize::new(0);       // E messages of ours to let through
static HC_DOWN: AtomicUsize = AtomicUsize::new(0);       // bits 1 W, 2 S: key-down reached the game
static HC_COUNT: AtomicUsize = AtomicUsize::new(0);      // test export: opens | taps << 8 | steps << 16 | picks << 24

/// Worker, at start.
pub(crate) unsafe fn hc_init(on: bool, ms: i32) {
    if !on { return; }
    for (a, s) in [(&b"\"DoAction\""[..], &HC_E), (b"\"WalkForward\"", &HC_W), (b"\"WalkBackWard\"", &HC_S)] {
        let sc = cfg_scan(a);
        if sc > 0 { s.store(sc, SeqCst); }
    }
    HC_MS.store(if ms > 0 && ms < 2000 { ms as usize } else { 200 }, SeqCst);
    HC_ON.store(1, SeqCst);
}

/// A context menu could open now: something under the crosshair with entries, and it is not open yet.
unsafe fn available() -> bool {
    let cui = CUI_PTR.load(SeqCst);
    let Some(nv) = &NAV else { return false };
    let Some(bad) = nv.bad else { return false };
    if cui < 0x10000 || bad(cui as *const u8, 0x20) != 0 { return false; }
    let cs = u32at(cui + 0xc);
    if cs < 0x10000 || bad(cs as *const u8, 0x80) != 0 { return false; }
    (u32at(cs + 0x15) as i32) > 0 && u32at(cs + 0x69) == 0 && *((cs + 4) as *const u8) == 0
}

fn scan(lp: isize) -> usize { ((lp as usize >> 16) & 0xff) | if (lp as usize >> 24) & 1 != 0 { 0x100 } else { 0 } }

/// Post one mouse button message at the window centre. A button must stay down for a frame or two: down and up in
/// the same frame open nothing (measured: down + up posted together = no menu; 3 frames apart = open).
unsafe fn button(h: usize, msg: u32, wp: usize) {
    let Some(nv) = &NAV else { return };
    let (Some(post), Some(rect)) = (nv.post, nv.rect) else { return };
    let mut r = [0i32; 4]; rect(h, &mut r);
    let c = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
    post(h, msg, wp, c);
}
static HC_F: AtomicUsize = AtomicUsize::new(0);          // CUI frame count when the posted button went down
static HC_PICK: AtomicUsize = AtomicUsize::new(0);       // E released while the right button is still down: choose next

/// Window hook, WM_KEYDOWN / WM_KEYUP in a mission (no menu pointer, laptop down, console closed). True = taken.
pub(crate) unsafe fn hc_key(h: usize, msg: u32, wp: usize, lp: isize) -> bool {
    if HC_ON.load(SeqCst) == 0 { return false; }
    let sc = scan(lp);
    let down = msg == 0x0100;
    let repeat = lp & (1 << 30) != 0;
    if sc == HC_E.load(SeqCst) {
        if HC_PASS.load(SeqCst) > 0 { HC_PASS.fetch_sub(1, SeqCst); return false; }      // our own tap
        let st = HC_STATE.load(SeqCst);
        if down {
            if st != 0 { return true; }                                                  // held: repeats
            if repeat || !available() { return false; }
            HC_STATE.store(1, SeqCst); HC_HWND.store(h, SeqCst);
            HC_ELP.store(lp as usize, SeqCst); HC_EWP.store(wp, SeqCst);
            if let Some(t) = TICKS { HC_T0.store(t() as usize, SeqCst); }
            return true;
        }
        match st {
            1 => {                                                                       // a tap: pass E on
                HC_STATE.store(0, SeqCst);
                if let Some(nv) = &NAV { if let Some(post) = nv.post {
                    HC_PASS.store(2, SeqCst);
                    post(h, 0x0100, HC_EWP.load(SeqCst), HC_ELP.load(SeqCst) as isize);
                    post(h, 0x0101, wp, lp);
                } }
                HC_COUNT.fetch_add(1 << 8, SeqCst);
                true
            }
            2 => { HC_PICK.store(1, SeqCst); true }                                       // choose once it is open
            3 => {                                                                       // choose
                if ctx_menu_open() {
                    button(h, 0x0201, 1); HC_F.store(CUI_FRAMES.load(SeqCst), SeqCst);
                    HC_STATE.store(4, SeqCst); HC_COUNT.fetch_add(1 << 24, SeqCst);
                } else { HC_STATE.store(0, SeqCst); }
                true
            }
            4 => true,
            _ => false,
        }
    } else if sc == HC_W.load(SeqCst) || sc == HC_S.load(SeqCst) {
        let bit = if sc == HC_W.load(SeqCst) { 1 } else { 2 };
        if down {
            if ctx_menu_open() {
                if let Some(nv) = &NAV { if let Some(post) = nv.post {
                    let delta: isize = if bit == 1 { 120 } else { -120 };             // W = up = previous entry
                    post(h, 0x020A, ((delta as usize & 0xffff) << 16) as usize, 0);
                } }
                HC_COUNT.fetch_add(1 << 16, SeqCst);
                return true;
            }
            HC_DOWN.fetch_or(bit, SeqCst);
            false
        } else {
            if HC_DOWN.fetch_and(!bit, SeqCst) & bit != 0 { return false; }             // its down reached the game
            ctx_menu_open()                                                               // else: ours, swallow
        }
    } else { false }
}

/// Worker tick: E held long enough -> open the menu (the game's own right click).
pub(crate) unsafe fn hc_tick(now: u32) {
    let h = HC_HWND.load(SeqCst);
    let frames = CUI_FRAMES.load(SeqCst).wrapping_sub(HC_F.load(SeqCst));
    match HC_STATE.load(SeqCst) {
        1 => {
            if now.wrapping_sub(HC_T0.load(SeqCst) as u32) < HC_MS.load(SeqCst) as u32 { return; }
            if !available() { HC_STATE.store(0, SeqCst); return; }
            HC_PICK.store(0, SeqCst);
            button(h, 0x0204, 2); HC_F.store(CUI_FRAMES.load(SeqCst), SeqCst);
            HC_STATE.store(2, SeqCst); HC_COUNT.fetch_add(1, SeqCst);
        }
        2 if frames >= 2 => {                                     // right button up: the menu is open
            button(h, 0x0205, 0);
            HC_STATE.store(3, SeqCst);
            if HC_PICK.swap(0, SeqCst) == 1 {                    // E already released: choose at once
                HC_F.store(CUI_FRAMES.load(SeqCst), SeqCst);
                button(h, 0x0201, 1); HC_STATE.store(4, SeqCst); HC_COUNT.fetch_add(1 << 24, SeqCst);
            }
        }
        4 if frames >= 2 => { button(h, 0x0202, 0); HC_STATE.store(0, SeqCst); }
        _ => {}
    }
}

/// Focus lost: forget a held E.
pub(crate) unsafe fn hc_reset() { HC_STATE.store(0, SeqCst); HC_DOWN.store(0, SeqCst); }

/// Test export: opens | taps << 8 | W/S steps << 16 | picks << 24 (each mod 256).
#[no_mangle]
pub extern "system" fn c47menu_hold_ctx() -> usize { HC_COUNT.load(SeqCst) }
