//! c47menu: the in-mission laptop reopens on the page you left it on (owner, 2026-12-02; ini [Menu] LaptopRemember=1).
//!
//! The laptop's start (HitmanDlc 0x0fd2dcb0) reads the GLOBAL store's string `sStateOverride` (store vfunc 0xb0(name, 2)),
//! looks that state up by name (laptop vfunc 0x494), switches to it (vfunc 0x4a0) and deletes the value (vfunc
//! 0xc0(name, 0)). LevelControl uses it for ShowStatus (= "StateDebriefingBase", 0x0fd06e00: store vfunc 0x44(name,
//! value, 0xd), 3 stack args - checked in the disassembly). So: while the in-mission laptop is up, the worker notes the
//! shown page (a shown object whose name starts with "State", not StateExit); when it closes, the game thread (the
//! SwapBuffers hook) writes that name as sStateOverride; the next open starts there. A new mission (new CUI) deletes
//! it again. "In-mission" = the mission's CUI was updating within 1.5 s before the laptop came up (the briefing laptop
//! before a mission is left alone). OpenGL only (the write runs in the SwapBuffers hook).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static LP_ON: AtomicUsize = AtomicUsize::new(0);
static LP_AT: AtomicUsize = AtomicUsize::new(0);
static LP_WAS_UP: AtomicUsize = AtomicUsize::new(0);
static LP_IN_MISSION: AtomicUsize = AtomicUsize::new(0);
static LP_HAVE: AtomicUsize = AtomicUsize::new(0);
static LP_SET: AtomicUsize = AtomicUsize::new(0);           // 1 = write sStateOverride on the game thread
static LP_CLEAR: AtomicUsize = AtomicUsize::new(0);         // 1 = delete it
static LP_CUI: AtomicUsize = AtomicUsize::new(0);
static LP_CUI_FR: AtomicUsize = AtomicUsize::new(0);
static LP_CUI_AT: AtomicUsize = AtomicUsize::new(0);        // when CUI_FRAMES last moved
static LP_WRITES: AtomicUsize = AtomicUsize::new(0);        // tests: overrides written | cleared << 16
static mut LP_NAME: [u8; 48] = [0; 48];

pub(crate) fn lp_init(on: bool) { LP_ON.store(on as usize, SeqCst); }
/// Test export: the remembered page name copied to `out` (48 bytes); returns its length | writes << 8.
#[no_mangle]
pub extern "system" fn c47menu_laptop_page(out: *mut u8) -> usize {
    unsafe {
        let n = (*core::ptr::addr_of!(LP_NAME)).iter().position(|&c| c == 0).unwrap_or(48);
        if !out.is_null() { for i in 0..48 { *out.add(i) = LP_NAME[i]; } }
        n | (LP_WRITES.load(SeqCst) & 0xffffff) << 8
    }
}

/// Worker, every tick.
pub(crate) unsafe fn lp_tick(now: u32) {
    if LP_ON.load(SeqCst) == 0 { return; }
    let fr = CUI_FRAMES.load(SeqCst);
    if fr != LP_CUI_FR.swap(fr, SeqCst) { LP_CUI_AT.store(now as usize, SeqCst); }
    let cui = CUI_PTR.load(SeqCst);
    if cui != 0 && LP_CUI.swap(cui, SeqCst) != cui {             // a new mission: forget the page
        LP_HAVE.store(0, SeqCst); LP_SET.store(0, SeqCst); LP_CLEAR.store(1, SeqCst);
    }
    if now.wrapping_sub(LP_AT.load(SeqCst) as u32) < 150 { return; }
    LP_AT.store(now as usize, SeqCst);
    let up = laptop_up();
    let was = LP_WAS_UP.swap(up as usize, SeqCst) != 0;
    if up && !was { LP_IN_MISSION.store((now.wrapping_sub(LP_CUI_AT.load(SeqCst) as u32) < 1500 && cui != 0) as usize, SeqCst); }
    if up && LP_IN_MISSION.load(SeqCst) != 0 {
        let Some(nv) = &NAV else { return };
        let mut best = [0u8; 48]; let mut bn = 0;
        for_objects(nv, &mut |o| {
            if bn != 0 || !ok(o, 0x48) || u32at(o + 0x3c) & SHOWN == 0 { return; }
            let nm = u32at(o + 0x34);
            if !ok(nm, 6) || core::slice::from_raw_parts(nm as *const u8, 5) != b"State" { return; }
            let mut n = 0; while n < 47 && ok(nm + n, 1) && *((nm + n) as *const u8) != 0 { n += 1; }
            let s = core::slice::from_raw_parts(nm as *const u8, n);
            if s == b"StateExit" || n < 6 { return; }
            best[..n].copy_from_slice(s); bn = n;
        });
        if bn != 0 { LP_NAME = best; LP_HAVE.store(1, SeqCst); }
    }
    if was && !up && LP_IN_MISSION.load(SeqCst) != 0 && LP_HAVE.load(SeqCst) != 0 { LP_SET.store(1, SeqCst); }
}

/// SwapBuffers hook (game thread): write / delete sStateOverride in the global store.
pub(crate) unsafe fn lp_frame() {
    if LP_ON.load(SeqCst) == 0 || (LP_SET.load(SeqCst) == 0 && LP_CLEAR.load(SeqCst) == 0) { return; }
    let Some(nv) = &NAV else { return };
    let mgr = msg_mgr(nv);
    if mgr == 0 { return; }
    let g: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x2c));
    let st = g(mgr);
    if !ok(st, 8) { return; }
    if LP_CLEAR.swap(0, SeqCst) != 0 {
        let del: unsafe extern "thiscall" fn(usize, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(st) + 0xc0));
        del(st, b"sStateOverride\0".as_ptr(), 0);
        LP_WRITES.fetch_add(1 << 16, SeqCst);
    }
    if LP_SET.swap(0, SeqCst) != 0 {
        let set: unsafe extern "thiscall" fn(usize, *const u8, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(st) + 0x44));
        set(st, b"sStateOverride\0".as_ptr(), core::ptr::addr_of!(LP_NAME) as *const u8, 0xd);
        LP_WRITES.fetch_add(1, SeqCst);
    }
}
