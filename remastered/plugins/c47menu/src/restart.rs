//! c47menu: QuickRestart (F9 twice) (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- QuickRestart: F9 twice = restart the mission
// The game's own route, nothing forced: 47 dies the way a fatal hit ends him (the bullet-hit handler, HitmanDlc
// 0xfddf965: health 0, then this->vfunc 0x920(1)); the death screen pops the mission and pushes its briefing laptop
// (Enter skips the wait); on the laptop the power button (Esc, LaptopKeys) asks to restart and Enter = OK, which
// reloads the level from scratch (StatePreScene). The worker presses those keys. Calling the scene switch directly
// ([sysi+0x59]->vfunc 0x88) mid-frame ends the process (tools/scratch/restart_probe.py) - this is why.
// This is also the "load" half of the planned checkpoints (tasks/FIXES.md, In-mission save / load).
pub(crate) const VT_PLAYER: usize = 0x0fec_9eb4;
pub(crate) static RS_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static RS_ARMED: AtomicUsize = AtomicUsize::new(0);               // GetTickCount of the first press (0 = not armed)
/// Test export: the restart key's first press is armed (1) or not (0).
#[no_mangle]
pub extern "system" fn c47menu_rs_armed() -> usize { (RS_ARMED.load(SeqCst) != 0) as usize }
pub(crate) static RS_STATE: AtomicUsize = AtomicUsize::new(0);               // 0 idle, 1 dying, 2 laptop: power pressed, 3 OK pressed
pub(crate) static RS_AT: AtomicUsize = AtomicUsize::new(0);                  // next action due (GetTickCount)
pub(crate) static RS_UNTIL: AtomicUsize = AtomicUsize::new(0);               // give up then
pub(crate) static RS_HWND: AtomicUsize = AtomicUsize::new(0);
pub(crate) const TOAST_RS_ARM: usize = 5;
pub(crate) const TOAST_RS_GO: usize = 6;

pub(crate) unsafe fn hero(nv: &Nav) -> usize {
    let vt = rl(nv, VT_PLAYER);
    let mut out = 0;
    for_objects(nv, &mut |p| { if out == 0 && u32at(p) == vt { out = p; } });
    out
}

/// Game thread (window hook): end 47 the way a fatal hit does. true = done.
pub(crate) unsafe fn rs_kill() -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3030) { return false; }
    if ((h + 0x3024) as *const i32).read_unaligned() <= 0 { return false; }       // already dead
    ((h + 0x3024) as *mut i32).write_unaligned(0);
    let f: unsafe extern "thiscall" fn(usize, i32) = core::mem::transmute(u32at(u32at(h) + 0x920));
    f(h, 1);
    true
}

/// The shown button named `name` (the laptop's power button, the restart OK), if one is up.
pub(crate) unsafe fn button_named(nv: &Nav, name: &[u8]) -> Option<usize> {
    let vt = rl(nv, VT_BUTTON);
    let mut hit = None;
    for_objects(nv, &mut |b| {
        if hit.is_some() || u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }
        let nm = u32at(b + 0x34);
        if ok(nm, name.len() + 1) && core::slice::from_raw_parts(nm as *const u8, name.len()) == name
            && *((nm + name.len()) as *const u8) == 0 { hit = Some(b); }
    });
    hit
}
pub(crate) unsafe fn button_shown(nv: &Nav, name: &[u8]) -> bool { button_named(nv, name).is_some() }

pub(crate) unsafe fn rs_press(h: usize, vk: usize, sc: isize) {
    if let Some(nv) = &NAV {
        (nv.post.unwrap())(h, 0x0100, vk, 1 | (sc << 16));
        (nv.post.unwrap())(h, 0x0101, vk, 1 | (sc << 16) | (3 << 30));
    }
}

pub(crate) static RS_DBG: AtomicUsize = AtomicUsize::new(0);
/// For tests: state | power button seen (bit 8) | OK seen (bit 9) | ticks run (bits 16+).
#[no_mangle]
pub extern "system" fn c47menu_rs() -> usize { RS_DBG.load(SeqCst) | RS_STATE.load(SeqCst) }

/// Worker side (every ~10 ms): press through the death screen and the laptop's restart.
pub(crate) unsafe fn rs_tick(now: u32) {
    let st = RS_STATE.load(SeqCst);
    if st == 0 { return; }
    let due = |at: usize| now.wrapping_sub(at as u32) < 0x8000_0000;
    if due(RS_UNTIL.load(SeqCst)) { RS_STATE.store(0, SeqCst); return; }
    if !due(RS_AT.load(SeqCst)) { return; }
    let nv = match &NAV { Some(n) => n, None => { RS_STATE.store(0, SeqCst); return } };
    let h = RS_HWND.load(SeqCst);
    RS_DBG.fetch_add(1 << 16, SeqCst);
    match st {
        1 => {                                       // death screen: Enter until the briefing laptop is up
            if button_shown(nv, b"ButtonPower") {
                RS_DBG.fetch_or(1 << 8, SeqCst);
                rs_press(h, 0x1b, 0x01);             // power (LaptopKeys: Esc) -> "restart?" box
                RS_STATE.store(2, SeqCst); RS_AT.store(now.wrapping_add(1200) as usize, SeqCst);
            } else {
                rs_press(h, 0x0d, 0x1c);
                RS_AT.store(now.wrapping_add(1500) as usize, SeqCst);
            }
        }
        2 => {                                       // OK: the laptop polls the real keyboard, so click it (like MenuKeys)
            let b = button_named(nv, b"ButtonOk");
            let p = pointer(nv);
            if let (Some(b), Some((_, px, py, root))) = (b, p) {
                RS_DBG.fetch_or(1 << 9, SeqCst);
                let (ox, oy, _) = ancestry(nv, b);
                let (bx, by) = (f32at(b + 8) + ox + f32at(b + 0x20), f32at(b + 0xc) + oy + f32at(b + 0x24));
                if let Some(nvm) = &mut NAV { put_cursor(nvm, root, px, py, bx, by); nvm.valid = false; }
                RS_STATE.store(3, SeqCst); RS_AT.store(now.wrapping_add(500) as usize, SeqCst);
            } else { RS_AT.store(now.wrapping_add(300) as usize, SeqCst); }
        }
        3 => {                                       // button down (window centre = no cursor movement), then up
            let c = click_lparam(nv, h, 0.0, 0.0);
            (nv.post.unwrap())(h, 0x0201, 1, c);
            RS_STATE.store(4, SeqCst); RS_AT.store(now.wrapping_add(250) as usize, SeqCst);
        }
        4 => {
            let c = click_lparam(nv, h, 0.0, 0.0);
            (nv.post.unwrap())(h, 0x0202, 0, c);
            RS_STATE.store(0, SeqCst);
        }
        _ => RS_STATE.store(0, SeqCst),
    }
}
