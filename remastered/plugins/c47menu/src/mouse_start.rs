//! c47menu: the menu pointer starts on the button you most likely want (owner, playtest 030): over "Start game" when
//! the main menu comes up, over "Ok" when the profile box (StateLoadGame) opens. Only the GAME's cursor moves (the
//! ZWindows root's cursor doubles, menu.rs put_cursor); the desktop mouse is never touched. [Menu] PointerStart=1
//! (default on; 0 = off).
//!
//! Worker tick, while a menu pointer is shown, every 150 ms: one pass over the object table finds the state windows
//! StateIntro (the main menu page; its ZBUTTON command id 3 = Start game, native_ui.rs) and StateLoadGame (the
//! profile box) and whether each is shown. When one of them becomes shown (or a new scene's window appears) the
//! pointer goes to its button once. StateLoadGame's Ok: the ZBUTTON in that window whose ZTEXT label reads "Ok"
//! (any case), so a localised build without that text just leaves the pointer where it is.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_STATEWIN: usize = 0x0feb_41c8;
const VT_CHAROBJ: usize = 0x0feb_4b48;
const START_ID: usize = 3;

pub(crate) static MS_ON: AtomicUsize = AtomicUsize::new(1);
static MS_AT: AtomicUsize = AtomicUsize::new(0);
static MS_INTRO: AtomicUsize = AtomicUsize::new(0);      // the shown StateIntro window at the last look (0 = none)
static MS_LOAD: AtomicUsize = AtomicUsize::new(0);       // the shown StateLoadGame window at the last look
static MS_LIST: AtomicUsize = AtomicUsize::new(0);       // the shown StateSelectLevel window at the last look
/// The cursor before our first move (root, x, y as f64 bits) and where we last put it: the level list gets the old
/// place back if the pointer was not moved since (keyboard flow; the arrow keys then start where they always did -
/// test_checkpoint.to_mission's "3 x Down" picks the same mission as before this feature).
static mut MS_ORIG: (usize, f64, f64) = (0, 0.0, 0.0);
static mut MS_PUT: (f64, f64) = (0.0, 0.0);
/// The pointer (layout units) before our first move: the arrow keys start from there while the pointer sits unmoved
/// where we put it (ms_arrow_from), so keyboard / pad flows pick the same buttons as before this feature (the
/// tests' "3 x Right, Enter" = Options on the main menu, the pause menu's Options > Graphics).
static mut MS_ORIG_P: (f32, f32) = (0.0, 0.0);
/// tests: pointer placed on Start game (count) | on Ok << 8 | Ok not found << 16 | given back on the level list << 24
static MS_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_pointer_start() -> usize { MS_DBG.load(SeqCst) }

fn name_is(nm: usize, s: &[u8]) -> bool {
    unsafe { ok(nm, s.len()) && core::slice::from_raw_parts(nm as *const u8, s.len()) == s }
}

/// `o` lies (at any depth) inside window `win`.
unsafe fn inside(mut o: usize, win: usize) -> bool {
    for _ in 0..12 {
        let p = u32at(o + 0x44);
        if p == 0 || !ok(p, 0x48) { return false; }
        if p == win { return true; }
        o = p;
    }
    false
}

/// The pointer onto the centre of button `b`: cursor = layout units x k (k learned from the live pointer as
/// put_cursor does; with the pointer still in the corner, client pixels / logical screen, ZSysInterface +0x19/+0x1d).
unsafe fn put_on(nv: &mut Nav, hwnd: usize, b: usize, px: f32, py: f32, root: usize) {
    let (ox, oy, r) = ancestry(nv, b);
    if r != root { return; }
    let (hx, hy) = (f32at(b + 0x20), f32at(b + 0x24));
    let (tx, ty) = (f32at(b + 8) + ox + hx, f32at(b + 0xc) + oy + hy);
    if !(px > 8.0 && py > 8.0) && hwnd != 0 {
        let si = u32at(nv.sysi_var);
        let mut rc = [0i32; 4];
        if ok(si, 0x30) && (nv.rect.unwrap())(hwnd, &mut rc) != 0 {
            let lw = ((si + 0x19) as *const i32).read_unaligned() as f64;
            let lh = ((si + 0x1d) as *const i32).read_unaligned() as f64;
            if lw >= 320.0 && lh >= 240.0 && rc[2] > 0 && rc[3] > 0 { nv.k = (rc[2] as f64 / lw, rc[3] as f64 / lh); }
        }
    }
    let (cx, cy) = ((root + 0xd6) as *mut f64, (root + 0xde) as *mut f64);
    if MS_ORIG.0 != root { MS_ORIG = (root, cx.read_unaligned(), cy.read_unaligned()); MS_ORIG_P = (px, py); }
    put_cursor(nv, root, px, py, tx, ty);
    MS_PUT = (cx.read_unaligned(), cy.read_unaligned());
    nv.valid = false;                                    // not an arrow-key pick: Enter keeps its own meaning
}

/// Arrow-key start point (menu.rs nav_step): the pointer's place before we moved it, while it still sits where we
/// put it (cursor within 1 px of MS_PUT) under the same menu root; None once the mouse or an arrow step moved it.
pub(crate) unsafe fn ms_arrow_from(root: usize) -> Option<(f32, f32)> {
    if MS_ON.load(SeqCst) == 0 || MS_ORIG.0 == 0 || MS_ORIG.0 != root { return None; }
    let (cx, cy) = ((root + 0xd6) as *const f64, (root + 0xde) as *const f64);
    let (dx, dy) = (cx.read_unaligned() - MS_PUT.0, cy.read_unaligned() - MS_PUT.1);
    if dx * dx + dy * dy < 1.0 { Some(MS_ORIG_P) } else { None }
}

pub(crate) unsafe fn ms_tick(hwnd: usize, now: u32) {
    if MS_ON.load(SeqCst) == 0 { return; }
    if now.wrapping_sub(MS_AT.load(SeqCst) as u32) < 150 { return; }
    MS_AT.store(now as usize, SeqCst);
    let Some(nv) = (&mut *core::ptr::addr_of_mut!(NAV)).as_mut() else { return };
    let Some((_, px, py, root)) = pointer(nv) else {
        MS_INTRO.store(0, SeqCst); MS_LOAD.store(0, SeqCst); MS_LIST.store(0, SeqCst); MS_ORIG.0 = 0; return
    };
    let (vt_win, vt_btn, vt_char) = (rl(nv, VT_STATEWIN), rl(nv, VT_BUTTON), rl(nv, VT_CHAROBJ));
    let (mut intro, mut load, mut list) = (0usize, 0usize, 0usize);
    for_objects(nv, &mut |o| {
        if u32at(o) != vt_win || u32at(o + 0x3c) & SHOWN == 0 { return; }
        let nm = u32at(o + 0x34);
        if name_is(nm, b"StateIntro\0") { intro = o; } else if name_is(nm, b"StateLoadGame\0") { load = o; }
        else if name_is(nm, b"StateSelectLevel\0") { list = o; }
    });
    let (was_intro, was_load) = (MS_INTRO.swap(intro, SeqCst), MS_LOAD.swap(load, SeqCst));
    if list != 0 && list != MS_LIST.swap(list, SeqCst) && load == 0 && MS_ORIG.0 == root {
        let (cx, cy) = ((root + 0xd6) as *mut f64, (root + 0xde) as *mut f64);
        let (dx, dy) = (cx.read_unaligned() - MS_PUT.0, cy.read_unaligned() - MS_PUT.1);
        if dx * dx + dy * dy < 1.0 { cx.write_unaligned(MS_ORIG.1); cy.write_unaligned(MS_ORIG.2); MS_DBG.fetch_add(1 << 24, SeqCst); }
        MS_ORIG.0 = 0;
        return;
    }
    if list == 0 { MS_LIST.store(0, SeqCst); }
    if load != 0 && load != was_load {
        // the profile box opened: its Ok button (by label)
        let mut btns = [0usize; 24]; let mut n = 0usize;
        for_objects(nv, &mut |o| {
            if n < 24 && u32at(o) == vt_btn && u32at(o + 0x3c) & SHOWN != 0 && inside(o, load) { btns[n] = o; n += 1; }
        });
        let mut okb = 0usize;
        for_objects(nv, &mut |o| {
            if okb != 0 || u32at(o) != vt_char || !ok(o, 0x217) { return; }
            let p = u32at(o + 0x44);
            if !btns[..n].contains(&p) { return; }
            let t = u32at(o + 0x10b);
            if !ok(t, 3) { return; }
            let s = core::slice::from_raw_parts(t as *const u8, 3);
            if (s[0] | 0x20) == b'o' && (s[1] | 0x20) == b'k' && s[2] == 0 { okb = p; }
        });
        if okb != 0 { put_on(nv, hwnd, okb, px, py, root); MS_DBG.fetch_add(1 << 8, SeqCst); }
        else { MS_DBG.fetch_add(1 << 16, SeqCst); }
        return;
    }
    if intro != 0 && intro != was_intro && load == 0 {
        let mut sb = 0usize;
        for_objects(nv, &mut |o| {
            if sb == 0 && u32at(o) == vt_btn && ok(o, 0xb8) && u32at(o + 0xb4) == START_ID && u32at(o + 0x44) == intro { sb = o; }
        });
        if sb != 0 { put_on(nv, hwnd, sb, px, py, root); MS_DBG.fetch_add(1, SeqCst); }
    }
}
