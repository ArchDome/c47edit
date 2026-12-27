//! c47menu: Caps Lock toggles run (owner's ideas inbox 2026-12-03). The key press is taken (it never reaches the game) and
//! the game's Run key (the scan code of Hitman.cfg's Run action; vk Shift, as the pad posts it) is held down / let go in
//! its place. While it is latched the real Run key's release is swallowed so a Shift tap cannot cancel it. In a mission
//! only (no menu pointer, laptop down, console closed); a focus loss releases it.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

static CR_SC: AtomicUsize = AtomicUsize::new(0);           // Run's scan code (0 = not read yet)
static CR_ON: AtomicUsize = AtomicUsize::new(0);           // latched
static CR_POSTS: AtomicUsize = AtomicUsize::new(0);        // tests: toggles | ...

unsafe fn run_key(h: usize, down: bool) {
    let sc = CR_SC.load(SeqCst) as isize;
    if let Some(nv) = &NAV {
        let lp = 1 | (sc << 16) | if down { 0 } else { 3 << 30 } | crate::pad_game::PAD_TAG;
        (nv.post.unwrap())(h, if down { 0x0100 } else { 0x0101 }, 0x10, lp);
    }
}

/// mouse_turn.rs cfg_reload (a rebind on the stock key list): caps_msg reads Run's key again.
pub(crate) fn caps_rescan() { CR_SC.store(0, SeqCst); }

/// Window hook (game thread): Some = handled here.
pub(crate) unsafe fn caps_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if CR_SC.load(SeqCst) == 0 {
        let s = cfg_scan(b"\"Run\"");
        CR_SC.store(if s > 0 && s < 256 { s } else { 42 }, SeqCst);
    }
    if msg == 0x0008 || (msg == 0x001C && wp == 0) {                     // focus lost: let go
        if CR_ON.swap(0, SeqCst) != 0 { run_key(h, false); }
        return None;
    }
    if !matches!(msg, 0x0100 | 0x0101) { return None; }
    if wp == 0x14 {                                                      // Caps Lock
        if CONSOLE.load(SeqCst) != 0 { return None; }
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if menu || laptop_up() { return None; }
        if msg == 0x0100 && lp & (1 << 30) == 0 {
            let on = CR_ON.load(SeqCst) == 0;
            CR_ON.store(on as usize, SeqCst);
            CR_POSTS.fetch_add(1, SeqCst);
            run_key(h, on);
        }
        return Some(0);
    }
    // a real Run key release while latched must not cancel it (its press / repeats are harmless)
    if msg == 0x0101 && CR_ON.load(SeqCst) != 0 && lp & crate::pad_game::PAD_TAG == 0 && ((lp >> 16) & 0xff) as usize == CR_SC.load(SeqCst) { return Some(0); }
    None
}

/// Test export: toggles taken | latched << 16.
#[no_mangle]
pub extern "system" fn c47menu_caps_run() -> usize { CR_POSTS.load(SeqCst) & 0xffff | CR_ON.load(SeqCst) << 16 }
