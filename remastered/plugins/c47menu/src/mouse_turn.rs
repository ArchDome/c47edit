//! c47menu: Mouse 4 / Mouse 5 turn 47 left / right (playtest 004: "frees 1 and 2 for weapon hotkeys").
//!
//! While a side button is held in a mission, the window hook posts the game's own TurnLeft / TurnRight key
//! (key down on press, key up on release) - so it turns exactly like the key, at the same speed. The key is read
//! from Hitman.cfg (game folder): the LAST `<Mapping Action="TurnLeft">` / `"TurnRight"` scan code - an action may be
//! listed several times and only the last one counts (measured: this install lists 75 / 77 (keypad 4 / 6) first and
//! 2 / 3 (keys 1 / 2) later; posting 77 turns nothing, 3 turns 47 like the key, scratch/claude_keyprobe.py);
//! none found -> 75 / 77. ini [Menu] MouseTurn=1 (0 = off). Menus and the laptop get the buttons untouched.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static MT_ON: AtomicUsize = AtomicUsize::new(0);
static MT_SC: [AtomicUsize; 2] = [AtomicUsize::new(75), AtomicUsize::new(77)];   // left, right
static MT_HELD: AtomicUsize = AtomicUsize::new(0);                               // bits 1 left, 2 right
static MT_POSTS: AtomicUsize = AtomicUsize::new(0);
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnReadFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;
type FnMapVk = unsafe extern "system" fn(u32, u32) -> u32;
static mut MAPVK: Option<FnMapVk> = None;
static mut CFG: [u8; 16384] = [0; 16384];

/// The last scan code listed for `action` (e.g. b"\"TurnLeft\"") in the cfg text, or 0.
fn scan_for(t: &[u8], action: &[u8]) -> usize {
    let mut i = 0; let mut last = 0;
    while i + action.len() <= t.len() {
        if &t[i..i + action.len()] == action {
            let key = b"SCode=\"";
            let mut j = i + action.len();
            while j + key.len() < t.len() && j < i + 200 {
                if &t[j..j + key.len()] == key {
                    let mut k = j + key.len(); let mut v = 0usize;
                    while k < t.len() && t[k].is_ascii_digit() { v = v * 10 + (t[k] - b'0') as usize; k += 1; }
                    last = v; break;
                }
                j += 1;
            }
        }
        i += 1;
    }
    last
}

static CFG_N: AtomicUsize = AtomicUsize::new(usize::MAX);     // bytes of Hitman.cfg read (MAX = not read yet)

/// The last scan code Hitman.cfg (game folder) maps to `action` (e.g. b"\"DoAction\""), 0 = none / no file.
/// Read once (worker), again after a rebind (cfg_reload); shared with ctx_hold.rs and the other readers.
pub(crate) unsafe fn cfg_scan(action: &[u8]) -> usize {
    if CFG_N.load(SeqCst) == usize::MAX { cfg_read(); }
    let n = CFG_N.load(SeqCst);
    let all: &[u8; 16384] = &*core::ptr::addr_of!(CFG);
    let sc = scan_for(&all[..n], action);
    if sc < 0x200 { sc } else { 0 }
}

/// native_keys.rs nk_apply (Ok on the stock key list has just saved Hitman.cfg): read the file again, then the
/// features keyed to stock actions take the new keys without a restart (bughunt-menus.md 4: they kept the keys of the
/// session's start - hold-E on the old Use key, Mouse 4 / 5 posting the old turn codes, the map redirect).
pub(crate) unsafe fn cfg_reload() {
    cfg_read();
    if MT_ON.load(SeqCst) != 0 { mt_scans(); }
    crate::camera::tank_init();
    crate::ctx_hold::hc_rescan();
    crate::items::holster_rescan();
    crate::caps_run::caps_rescan();
    crate::lappage::mr_rescan();
    crate::skip_hint::cs_key_init();
}

unsafe fn cfg_read() {
    let k = module(b"kernel32.dll");
    let (cf, rf, ch) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"CloseHandle"));
    let mut n = 0u32;
    if cf != 0 && rf != 0 && ch != 0 {
        let h = (core::mem::transmute::<usize, FnCreateFileA>(cf))(b"Hitman.cfg\0".as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);
        if h != -1 {
            let buf = &mut *core::ptr::addr_of_mut!(CFG);
            (core::mem::transmute::<usize, FnReadFile>(rf))(h, buf.as_mut_ptr(), buf.len() as u32 - 1, &mut n, 0);
            (core::mem::transmute::<usize, FnCloseHandle>(ch))(h);
        }
    }
    CFG_N.store(n as usize, SeqCst);
}

/// Worker, at start. `on` = ini MouseTurn.
pub(crate) unsafe fn mt_init(on: bool, user: *const u8) {
    if !on { return; }
    let mv = export(user, b"MapVirtualKeyA");
    if mv != 0 { MAPVK = Some(core::mem::transmute(mv)); }
    for (i, a) in [&b"\"TurnLeft\""[..], b"\"TurnRight\""].iter().enumerate() {
        let sc = cfg_scan(a);
        if sc > 0 { MT_SC[i].store(sc, SeqCst); }
    }
    MT_ON.store(1, SeqCst);
}

/// The game's TurnLeft (0) / TurnRight (1) key, down or up (also the cinematic mode's tank controls, camera.rs).
pub(crate) unsafe fn turn_key(h: usize, side: usize, down: bool) { post_key(h, side, down); }
pub(crate) unsafe fn mt_scans() {
    for (i, a) in [&b"\"TurnLeft\""[..], b"\"TurnRight\""].iter().enumerate() {
        let sc = cfg_scan(a);
        if sc > 0 { MT_SC[i].store(sc, SeqCst); }
    }
}
unsafe fn post_key(h: usize, side: usize, down: bool) {
    let Some(nv) = &NAV else { return };
    let Some(post) = nv.post else { return };
    let sc = MT_SC[side].load(SeqCst);
    // virtual key 0: the game binds by scan code (measured: vk 0 + scan 3 turns 47 like the key), and no plugin key
    // handler (quick keys 1-6/0 match by virtual key - in this install TurnLeft/Right ARE keys 1/2) takes it
    let _ = MAPVK;
    let vk = 0usize;
    let mut lp = 1 | ((sc & 0xff) << 16) | if sc & 0x100 != 0 { 1 << 24 } else { 0 };
    if !down { lp |= 3 << 30; }
    post(h, if down { 0x0100 } else { 0x0101 }, vk, lp as i32 as isize);
    MT_POSTS.fetch_add(1, SeqCst);
}

/// Window hook: WM_XBUTTONDOWN / WM_XBUTTONUP. True = taken (the window procedure must return TRUE for these).
pub(crate) unsafe fn mouse_turn(h: usize, msg: u32, wp: usize) -> bool {
    if MT_ON.load(SeqCst) == 0 { return false; }
    let side = match (wp >> 16) & 0xffff { 1 => 0usize, 2 => 1, _ => return false };   // XBUTTON1 = Mouse 4 = left
    let bit = 1usize << side;
    if msg == 0x020C {                                               // release: always let go of what we pressed
        if MT_HELD.fetch_and(!bit, SeqCst) & bit != 0 { post_key(h, side, false); return true; }
        return false;
    }
    let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
    if menu || laptop_up() || CONSOLE.load(SeqCst) != 0 { return false; }
    if MT_HELD.fetch_or(bit, SeqCst) & bit == 0 { post_key(h, side, true); }
    true
}

/// Window hook: focus lost - release a held side button's key.
pub(crate) unsafe fn mouse_turn_release(h: usize) {
    for side in 0..2 {
        let bit = 1usize << side;
        if MT_HELD.fetch_and(!bit, SeqCst) & bit != 0 { post_key(h, side, false); }
    }
}

/// Test export: (left scan code << 16 | right scan code), and the keys posted so far in bits 32+ (low word only here).
#[no_mangle]
pub extern "system" fn c47menu_mouse_turn() -> usize {
    (MT_SC[0].load(SeqCst) << 20) | (MT_SC[1].load(SeqCst) << 8) | (MT_POSTS.load(SeqCst) & 0xff) | (MT_ON.load(SeqCst) << 31)
}
