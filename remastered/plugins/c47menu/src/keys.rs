//! c47menu: extra gameplay keys (playtest 004, session movement): B drags / drops a nearby body, F is a second
//! bullet-time key, Tab is the dual-wield modifier (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// DragKey (c47menu.ini [Menu], default 66 = B): a press in a mission asks c47turn (which runs on the game thread, in
// 47's input handler) to drag the nearest dead body in reach, or to drop the one he drags - c47turn reads the press
// counter from the export below (c47turn Drag section has the engine side). The key never reaches the game: in the
// stock Hitman.cfg B is also ShowLaptop (F1 still opens the laptop). The controller's laptop button (pad_game.rs
// posts VK 'B' with F1's scan code 0x3b) is left alone.
// BulletTimeKey (default 70 = F): passed on to the game as Scroll Lock (VK_SCROLL, scan code 0x46) = the engine's own
// "SlowMotion" action (HitmanDlc default key table: SlowMotion = VK_SCROLL; its handler 0xfd06e3e toggles the time
// scale at ZSysInterface +0x398d between 1.0 and 0.1). F's own default action is the cheat-only "BackToLife".
// DualKey (default 9 = Tab): C47's dual wield is the item menu's "MultipleSelection" action (hold it and pick two
// pistols; CUI inventory 0xfcf568d) whose default key is VK_CONTROL - the same key as hold-to-crouch (CrouchKey).
// Tab is passed on to the game as Ctrl (VK 0x11, scan code 0x1d). (Repointing the default table entry's key string,
// HitmanDlc 0xfee2f19, does nothing: the input manager parses the table into its own copies while HitmanDlc loads.)
// Tab has no other use in play (its default action OverviewFollowNxt is a debug-overview key; ShowMap is M).
pub(crate) static DRAG_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static BT_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static DUAL_KEY: AtomicUsize = AtomicUsize::new(0);
/// Exported for c47turn and tests: [0] drag key presses (c47turn acts on each change), [1] bullet-time key presses
/// passed on as Scroll Lock, [2] dual key presses passed on as Ctrl.
#[no_mangle]
pub static mut c47menu_keys: [u32; 4] = [0; 4];

/// Window hook: Some(result) = the message was handled here.
pub(crate) unsafe fn keys_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if msg == 0x0204 || msg == 0x0205 { return drag_rmb(msg); }
    if !matches!(msg, 0x0100 | 0x0101 | 0x0104 | 0x0105) { return None; }
    if CONSOLE.load(SeqCst) != 0 || wp == 0 { return None; }
    crate::knives::kn_key(msg, wp, lp);                                 // the knife throw key (knives.rs): seen, never eaten
    crate::coin::co_key(msg, wp, lp);                                   // the coin key (coin.rs): seen, never eaten
    if lp & crate::pad_game::PAD_TAG != 0 { return None; }               // the pad's own keys (pad_game.rs): as they are
    if let Some(r) = crate::throw_any::ta_key(msg, wp, lp) { return Some(r); }   // hold G = throw (throw_any.rs)
    // a key bound by its left / right form (L Alt ... from the options page; Alt comes as WM_SYSKEYDOWN): as its
    // plain key message from here on (Antigravity review: such a binding showed but never fired)
    let (dk0, bk0, wk0) = (DRAG_KEY.load(SeqCst), BT_KEY.load(SeqCst), DUAL_KEY.load(SeqCst));
    let nv = crate::window::norm_vk(wp, lp);
    let wp = if nv != wp && (nv == dk0 || nv == bk0 || nv == wk0) { nv } else { wp };
    if msg >= 0x0104 && wp != dk0 && wp != bk0 && wp != wk0 { return None; }
    let msg = msg & !4;                                                 // WM_SYSKEYDOWN / UP -> WM_KEYDOWN / UP
    let (dk, bk, wk) = (DRAG_KEY.load(SeqCst), BT_KEY.load(SeqCst), DUAL_KEY.load(SeqCst));
    // playtest 006: "Ctrl held still multi-selects items; only Tab should". The real Ctrl key (the stock
    // MultipleSelection key, also the mod's CrouchKey - crouch.rs has seen it above) never reaches the game while a
    // DualKey is set; the DualKey's own Ctrl goes straight to the game's window procedure (pass below), not through here.
    // c47menu_keys[3] = that Ctrl is held: c47hud's Ctrl + '=' / '-' (HUD size) reads it, as it never sees the key.
    if wp == 0x11 && wk != 0 && wk != 0x11 {
        *(core::ptr::addr_of_mut!(c47menu_keys) as *mut u32).add(3) = (msg == 0x0100) as u32;
        // Options > Mouse & Keyboard: the stock key capture must see it (Antigravity 12-25: Right Ctrl could not be
        // bound; the capture skips Left Ctrl's scan code 0x1d itself, HitmanDlc 0x0fd28d50)
        if crate::OP_SCREEN.load(SeqCst) == 3 { return None; }
        return Some(0);
    }
    if wp != dk && wp != bk && wp != wk { return None; }
    let k = core::ptr::addr_of_mut!(c47menu_keys) as *mut u32;
    let pass = |vk: usize, scan: isize| (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, vk, (lp & !(0x1ff << 16)) | (scan << 16));
    if wp == wk {                                                       // in the item menu too (that is where it counts)
        if laptop_up() { return None; }
        if msg == 0x0100 && lp & (1 << 30) == 0 { *k.add(2) = (*k.add(2)).wrapping_add(1); }
        return Some(pass(0x11, 0x1d));
    }
    let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
    if menu || laptop_up() { return None; }
    if wp == dk {
        if (lp >> 16) & 0xff == 0x3b { return None; }                  // the pad's laptop button (F1's scan code)
        if msg == 0x0100 && lp & (1 << 30) == 0 { *k = (*k).wrapping_add(1); }
        return Some(0);
    }
    if msg == 0x0100 && lp & (1 << 30) == 0 { *k.add(1) = (*k.add(1)).wrapping_add(1); }
    Some(pass(0x91, 0x46))                                              // bullet time = Scroll Lock
}

// Playtest 006 (owner: "bodies should be droppable with right mouse again"; reverts playtest 005's "B only"): while 47
// drags a body (hero +0x3034 & 0x600000, the state c47turn's drag toggle tests) the right mouse button drops it - it
// counts as a DragKey press (c47menu_keys[0], c47turn toggles the drag) and does not open the context menu; its up is
// eaten too when its down was. Outside dragging the right button is the stock one. DragKey set (0 = stock right click).
static RMB_EATEN: AtomicUsize = AtomicUsize::new(0);
static RMB_COUNT: AtomicUsize = AtomicUsize::new(0);           // test export: right-button downs eaten while dragging
unsafe fn drag_rmb(msg: u32) -> Option<isize> {
    if msg == 0x0205 { return if RMB_EATEN.swap(0, SeqCst) != 0 { Some(0) } else { None }; }
    if DRAG_KEY.load(SeqCst) == 0 || CONSOLE.load(SeqCst) != 0 { return None; }
    let Some(nv) = &NAV else { return None };
    if pointer(nv).is_some() || laptop_up() { return None; }
    let hp = hero(nv);
    if hp == 0 || !ok(hp, 0x3040) || u32at(hp + 0x3034) & 0x60_0000 == 0 { return None; }
    RMB_EATEN.store(1, SeqCst); RMB_COUNT.fetch_add(1, SeqCst);
    let k = core::ptr::addr_of_mut!(c47menu_keys) as *mut u32;
    *k = (*k).wrapping_add(1);                                          // = a DragKey press: let go of the body
    Some(0)
}
/// Test export: right-button downs that dropped the dragged body.
#[no_mangle]
pub extern "system" fn c47menu_drag_rmb() -> usize { RMB_COUNT.load(SeqCst) }
