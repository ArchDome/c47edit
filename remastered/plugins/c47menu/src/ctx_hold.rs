//! c47menu: hold the action key (E) to open the context menu (playtest 004); the wheel scrolls it (playtest 005: not W / S).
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
//!   wheel       scrolls the open menu (the game's own path; items.rs passes the wheel on while it is open). W / S
//!               scrolled it too until playtest 005 ("the wheel only"): they walk again.
//! The right mouse button keeps working as before. Keys are scan codes from Hitman.cfg (DoAction; the last mapping counts, mouse_turn.rs). ini [Menu] HoldContext=1, HoldContextMs=200.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static HC_ON: AtomicUsize = AtomicUsize::new(0);
static HC_MS: AtomicUsize = AtomicUsize::new(200);
static HC_E: AtomicUsize = AtomicUsize::new(0x12);
static HC_STATE: AtomicUsize = AtomicUsize::new(0);      // 0 idle, 1 E held (waiting), 2 right button down (ours),
                                                         // 3 menu opened by E, 4 left button down (choosing),
                                                         // 5 a tap's E down passed on (its up pending)
static HC_T0: AtomicUsize = AtomicUsize::new(0);
static HC_HWND: AtomicUsize = AtomicUsize::new(0);
static HC_ELP: AtomicUsize = AtomicUsize::new(0);        // lParam / wParam of the held-back E down
static HC_EWP: AtomicUsize = AtomicUsize::new(0);
// our own posted E down / up carry this reserved lParam bit (25): hc_key lets them through. (Review 2026-12-01: a
// count of "ours to pass" could stay up when a menu opened before they arrived - hc_key is not called then.)
const HC_TAG: isize = 1 << 25;
static HC_COUNT: AtomicUsize = AtomicUsize::new(0);      // test export: opens | taps << 8 | steps << 16 | picks << 24

/// Worker, at start.
pub(crate) unsafe fn hc_init(on: bool, ms: i32) {
    if !on { return; }
    let sc = cfg_scan(b"\"DoAction\"");
    if sc > 0 { HC_E.store(sc, SeqCst); }
    HC_MS.store(if ms > 0 && ms < 2000 { ms as usize } else { 200 }, SeqCst);
    HC_ON.store(1, SeqCst);
}
/// mouse_turn.rs cfg_reload (a rebind on the stock key list): the Use key again.
pub(crate) unsafe fn hc_rescan() {
    if HC_ON.load(SeqCst) == 0 { return; }
    let sc = cfg_scan(b"\"DoAction\"");
    if sc > 0 { HC_E.store(sc, SeqCst); }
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
static HC_PICK: AtomicUsize = AtomicUsize::new(0);
static HC_UPLP: AtomicUsize = AtomicUsize::new(0);        // the tap's E up, posted by hc_tick
static HC_UPWP: AtomicUsize = AtomicUsize::new(0);       // E released while the right button is still down: choose next

/// Window hook, WM_KEYDOWN / WM_KEYUP in a mission (no menu pointer, laptop down, console closed). True = taken.
pub(crate) unsafe fn hc_key(h: usize, msg: u32, wp: usize, lp: isize) -> bool {
    if HC_ON.load(SeqCst) == 0 { return false; }
    let sc = scan(lp);
    let down = msg == 0x0100;
    let repeat = lp & (1 << 30) != 0;
    if sc == HC_E.load(SeqCst) {
        if lp & HC_TAG != 0 { return false; }                                           // our own tap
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
                // playtest 005 "tap E = the default action": down and up posted together reach the game in one frame,
                // and like the mouse buttons (button() below) a key down + up within one frame does nothing. Post the
                // down now and the up 2 frames later (hc_tick, state 5).
                HC_STATE.store(0, SeqCst);
                if let Some(nv) = &NAV { if let Some(post) = nv.post {
                    post(h, 0x0100, HC_EWP.load(SeqCst), HC_ELP.load(SeqCst) as isize | HC_TAG);
                    HC_UPLP.store(lp as usize, SeqCst); HC_UPWP.store(wp, SeqCst);
                    HC_F.store(CUI_FRAMES.load(SeqCst), SeqCst);
                    if let Some(t) = TICKS { HC_T0.store(t() as usize, SeqCst); }
                    HC_STATE.store(5, SeqCst);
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
    } else { false }   // W / S no longer scroll the open menu (playtest 005: the wheel only) - they walk as usual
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
        // the tap's E up: 2 frames on (or 150 ms, if the CUI stopped counting frames)
        5 if frames >= 2 || now.wrapping_sub(HC_T0.load(SeqCst) as u32) >= 150 => {
            if let Some(nv) = &NAV { if let Some(post) = nv.post {
                post(h, 0x0101, HC_UPWP.load(SeqCst), HC_UPLP.load(SeqCst) as isize | HC_TAG);
            } }
            HC_STATE.store(0, SeqCst);
        }
        6 | 7 => hc_take_tick(h, frames, now),
        _ => {}
    }
}

// ---------------------------------------------------------------- T = take clothes (playtest 005)
// T (the fast-forward key, FastForwardKey) pressed with a context menu under the crosshair: open it (the game's own
// right click), step it with the wheel until the highlighted entry reads "Take clothes" and choose it (left click).
// No such entry within the menu's length: step on to "Cancel" and choose that (the menu closes, nothing done).
// Elsewhere T still holds fast forward (window.rs). States 6 right button down, 7 stepping.
static HC_TSTEPS: AtomicUsize = AtomicUsize::new(0);
static HC_TAKES: AtomicUsize = AtomicUsize::new(0);      // test export: takes chosen | tries << 8 | cancels << 16

pub(crate) static TAKE_KEY: AtomicUsize = AtomicUsize::new(0);    // ini [Menu] TakeClothesKey (84 = T; 0 = off)
pub(crate) static TAKE_EAT_UP: AtomicUsize = AtomicUsize::new(0);  // its key-up (and repeats) after a take started
/// Window hook, TakeClothesKey down (not a repeat) in a mission. true = a take started (no fast forward).
pub(crate) unsafe fn hc_take(h: usize) -> bool {
    if HC_ON.load(SeqCst) == 0 || HC_STATE.load(SeqCst) != 0 || !available() { return false; }
    HC_HWND.store(h, SeqCst); HC_TSTEPS.store(0, SeqCst);
    button(h, 0x0204, 2); HC_F.store(CUI_FRAMES.load(SeqCst), SeqCst);
    if let Some(t) = TICKS { HC_T0.store(t() as usize, SeqCst); }
    HC_STATE.store(6, SeqCst); HC_TAKES.fetch_add(1 << 8, SeqCst);
    true
}

/// The context menu's entry count (CrossHairSelection +0x15; 0 = unknown).
unsafe fn hc_count() -> usize {
    let cui = CUI_PTR.load(SeqCst);
    let Some(nv) = &NAV else { return 0 };
    let Some(bad) = nv.bad else { return 0 };
    if cui < 0x10000 || bad(cui as *const u8, 0x20) != 0 { return 0; }
    let cs = u32at(cui + 0xc);
    if cs < 0x10000 || bad(cs as *const u8, 0x20) != 0 { return 0; }
    let n = ((cs + 0x15) as *const i32).read_unaligned();
    if n > 0 { n as usize } else { 0 }
}

/// The highlighted entry's text starts with `p` (ASCII, any case).
unsafe fn hc_text_is(p: &[u8]) -> bool {
    let cui = CUI_PTR.load(SeqCst);
    let Some(nv) = &NAV else { return false };
    let Some(bad) = nv.bad else { return false };
    if cui < 0x10000 || bad(cui as *const u8, 0x20) != 0 { return false; }
    let cs = u32at(cui + 0xc);
    if cs < 0x10000 || bad(cs as *const u8, 0x20) != 0 { return false; }
    let t = ((cs + 5) as *const u32).read_unaligned() as usize;
    if t < 0x10000 || bad(t as *const u8, p.len()) != 0 { return false; }
    let b = core::slice::from_raw_parts(t as *const u8, p.len());
    b.iter().zip(p).all(|(a, c)| a.to_ascii_lowercase() == c.to_ascii_lowercase())
}

unsafe fn hc_take_tick(h: usize, frames: usize, now: u32) {
    match HC_STATE.load(SeqCst) {
        6 if frames >= 2 => { button(h, 0x0205, 0); HC_F.store(CUI_FRAMES.load(SeqCst), SeqCst); HC_STATE.store(7, SeqCst); }
        7 if frames >= 2 || now.wrapping_sub(HC_T0.load(SeqCst) as u32) >= 60 => {
            if let Some(t) = TICKS { HC_T0.store(t() as usize, SeqCst); }
            if !ctx_menu_open() {                                       // not open (yet): give it a few frames
                if HC_TSTEPS.fetch_add(1, SeqCst) > 20 { HC_STATE.store(0, SeqCst); }
                HC_F.store(CUI_FRAMES.load(SeqCst), SeqCst); return;
            }
            let n = HC_TSTEPS.fetch_add(1, SeqCst);
            // review 2026-12-01: T at a door / switch menu stepped 13 notches before Cancel. Cancel now goes as soon as it is
            // highlighted after the menu's own entry count of steps (CrossHairSelection +0x15), so a menu without
            // "Take clothes" just closes again
            let count = hc_count().clamp(1, 12);
            let found = hc_text_is(b"Take clothes");
            let cancel = n >= count && hc_text_is(b"Cancel");
            if found || cancel {
                button(h, 0x0201, 1); HC_F.store(CUI_FRAMES.load(SeqCst), SeqCst);
                HC_STATE.store(4, SeqCst);                              // hc_tick releases the button
                HC_TAKES.fetch_add(if found { 1 } else { 1 << 16 }, SeqCst);
                return;
            }
            if n > count + 3 { HC_STATE.store(0, SeqCst); return; }    // give up (the menu stays open)
            if let Some(nv) = &NAV { if let Some(post) = nv.post {
                post(h, 0x020A, ((-120isize as usize) & 0xffff) << 16, 0);   // one notch down (the game steps it)
            } }
            HC_F.store(CUI_FRAMES.load(SeqCst), SeqCst);
        }
        _ => {}
    }
}

/// Test export: takes chosen | T tries << 8 | cancels << 16.
#[no_mangle]
pub extern "system" fn c47menu_take() -> usize { HC_TAKES.load(SeqCst) }

/// Focus lost: forget a held E.
pub(crate) unsafe fn hc_reset() {
    if HC_STATE.swap(0, SeqCst) == 5 {                       // a tap's up still pending: send it (no stuck E)
        if let Some(nv) = &NAV { if let Some(post) = nv.post {
            post(HC_HWND.load(SeqCst), 0x0101, HC_UPWP.load(SeqCst), HC_UPLP.load(SeqCst) as isize);
        } }
    }
}

/// Test export: opens | taps << 8 | W/S steps << 16 | picks << 24 (each mod 256).
#[no_mangle]
pub extern "system" fn c47menu_hold_ctx() -> usize { HC_COUNT.load(SeqCst) }
