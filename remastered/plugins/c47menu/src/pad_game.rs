//! c47menu: controller in missions (stage 2 of "Input actions + controller support", tasks/FIXES.md).
//! While no menu pointer is shown and the laptop is down, controller 0 plays the game:
//!   left stick = walk (WalkForward / WalkBackWard / WalkLeft / WalkRight; pushed past RunAt = + Run, so the sprint
//!   modifier makes 47 run that way), right stick = look (added to the engine's mouse accumulators, ZSysInterface
//!   +0xa95 x / +0xa99 y - where the renderer puts mouse movement - so turning, the cameras and first-person pitch
//!   all follow), RT = fire (left mouse button at the window centre = no cursor move), LT = Sneak (held),
//!   A = DoAction, X = ReloadWeapon, Y = EmptyHands, B = DropItemInHand, LB / RB = previous / next item (the
//!   mouse-wheel item stepping), D-pad left / up / right = quick keys 1 / 2 / 5 (melee, pistols, assault rifles:
//!   the item menu opens on that item, RT / the click takes it), D-pad down = ShowMap,
//!   R3 = camera view (V), Start = Esc, Back = ShowLaptop.
//! Keys go to the game as key messages with the scan codes of the PLAYER'S OWN Hitman.cfg (first key of each
//! action), so custom controls keep working; posted from the worker, they pass through the window hook first
//! (quick keys, V, sprint). [Controller] Gameplay=0 turns this stage off.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

pub(crate) static PADG_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut PADG_LOOK: f32 = 50.0;          // mouse units per 10 ms at full right-stick deflection (~160 deg/s)
pub(crate) static mut PADG_RUN_AT: i32 = 29000;       // left stick beyond this = run
pub(crate) static mut PADG_RUMBLE: bool = true;
pub(crate) static mut PADG_HELD: u32 = 0;             // logical controls held at the last poll (bit = PG_*)
// full pad state of the last poll (pad_read fills it)
pub(crate) static mut PAD_RX: i32 = 0;
pub(crate) static mut PAD_RY: i32 = 0;
pub(crate) static mut PAD_LT: u8 = 0;
pub(crate) static mut PAD_RT: u8 = 0;
pub(crate) static FAKE_RX: AtomicIsize = AtomicIsize::new(0);
pub(crate) static FAKE_RY: AtomicIsize = AtomicIsize::new(0);
pub(crate) static FAKE_TRIG: AtomicUsize = AtomicUsize::new(0);  // lt | rt << 8

/// For tests: the right stick and triggers of the fake pad (see c47menu_fake_pad); returns the gameplay
/// controls held at the last poll.
#[no_mangle]
pub extern "system" fn c47menu_fake_pad2(rx: i32, ry: i32, lt: u32, rt: u32) -> u32 {
    FAKE_RX.store(rx as isize, SeqCst); FAKE_RY.store(ry as isize, SeqCst);
    FAKE_TRIG.store(((lt & 0xff) | ((rt & 0xff) << 8)) as usize, SeqCst);
    unsafe { PADG_HELD }
}

// game actions (Hitman.cfg names) and their scan codes, read once from the player's Hitman.cfg
const NAMES: [&[u8]; 14] = [b"WalkForward", b"WalkBackWard", b"WalkLeft", b"WalkRight", b"Run", b"Sneak", b"DoAction",
    b"ReloadWeapon", b"EmptyHands", b"DropItemInHand", b"ShowMap", b"ShowLaptop", b"FireWeapon", b"ToggleWeaponMode"];
const FWD: usize = 0; const BACK: usize = 1; const LEFT: usize = 2; const RIGHT: usize = 3; const RUN: usize = 4;
const SNEAK: usize = 5; const ACT: usize = 6; const RELOAD: usize = 7; const HOLSTER: usize = 8; const DROP: usize = 9;
const MAP: usize = 10; const LAPTOP: usize = 11;
// defaults = the stock GOG Hitman.cfg (scan codes) if the player's file can't be read
pub(crate) static mut SCAN: [u16; 14] = [17, 31, 30, 32, 42, 57, 18, 19, 16, 34, 15, 59, 0, 45];

type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnReadFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;

/// First keyboard scan code (< 256, i.e. not an extended/mouse code) of each action in <game>\Hitman.cfg.
unsafe fn read_cfg(k: *const u8) {
    let (cf, rf, ch) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"CloseHandle"));
    if cf == 0 || rf == 0 || ch == 0 { return; }
    // <game>\scripts\c47menu.ini -> <game>\Hitman.cfg
    let mut path = [0u8; 300];
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let mut n = 0; while n < 299 && *ini.add(n) != 0 { path[n] = *ini.add(n); n += 1; }
    let mut cut = 0; let mut seen = 0;
    let mut i = n; while i > 0 { i -= 1; if path[i] == b'\\' || path[i] == b'/' { seen += 1; if seen == 2 { cut = i + 1; break; } } }
    if cut == 0 { return; }
    for (j, c) in b"Hitman.cfg\0".iter().enumerate() { path[cut + j] = *c; }
    let cf: FnCreateFileA = core::mem::transmute(cf); let rf: FnReadFile = core::mem::transmute(rf);
    let ch: FnCloseHandle = core::mem::transmute(ch);
    let hf = cf(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);
    if hf == -1 { return; }
    let mut buf = [0u8; 8192]; let mut got = 0u32;
    let ok = rf(hf, buf.as_mut_ptr(), 8191, &mut got, 0); ch(hf);
    if ok == 0 { return; }
    let text = &buf[..got as usize];
    let mut found = [false; 14];
    let mut p = 0;
    let find = |hay: &[u8], needle: &[u8], from: usize| -> Option<usize> {
        if needle.len() > hay.len() { return None; }
        (from..=hay.len() - needle.len()).find(|&i| &hay[i..i + needle.len()] == needle)
    };
    while let Some(m) = find(text, b"<Mapping Action=\"", p) {
        let a0 = m + 17; let a1 = match find(text, b"\"", a0) { Some(x) => x, None => break };
        let end = find(text, b"</Mapping>", a1).unwrap_or(text.len());
        let name = &text[a0..a1];
        if let Some(idx) = NAMES.iter().position(|nm| *nm == name) {
            let mut q = a1;
            while let Some(s) = find(text, b"SCode=\"", q) {
                if s > end { break; }
                let mut v = 0u32; let mut i = s + 7;
                while i < text.len() && text[i].is_ascii_digit() { v = v * 10 + (text[i] - b'0') as u32; i += 1; }
                if !found[idx] && v > 0 && v < 256 { SCAN[idx] = v as u16; found[idx] = true; }
                q = i;
            }
        }
        p = end;
    }
}

pub(crate) unsafe fn padg_init(k: *const u8, int: &dyn Fn(&[u8], i32) -> i32) {
    if int(b"Gameplay\0", 1) == 0 { return; }
    PADG_LOOK = int(b"LookSpeed\0", 50) as f32;
    PADG_RUN_AT = int(b"RunAt\0", 29000);
    PADG_RUMBLE = int(b"Rumble\0", 1) != 0;
    if PADG_RUMBLE {                                  // the same XInput DLL the reader came from
        for dll in [&b"xinput1_4.dll\0"[..], &b"xinput9_1_0.dll\0"[..]] {
            let m = module(&dll[..dll.len() - 1]);
            let f = export(m, b"XInputSetState");
            if f != 0 { XSET = Some(core::mem::transmute(f)); break; }
        }
    }
    read_cfg(k);
    PADG_ON.store(1, SeqCst);
}

// logical controls (bits of PADG_HELD)
const PG_FWD: u32 = 1; const PG_BACK: u32 = 2; const PG_LEFT: u32 = 4; const PG_RIGHT: u32 = 8; const PG_RUN: u32 = 0x10;
const PG_SNEAK: u32 = 0x20; const PG_FIRE: u32 = 0x40; const PG_ACT: u32 = 0x80; const PG_RELOAD: u32 = 0x100;
const PG_HOLSTER: u32 = 0x200; const PG_DROP: u32 = 0x400; const PG_Q3: u32 = 0x800; const PG_Q4: u32 = 0x1000;
const PG_Q6: u32 = 0x2000; const PG_MAP: u32 = 0x4000; const PG_VIEW: u32 = 0x8000; const PG_ESC: u32 = 0x1_0000;
const PG_LAPTOP: u32 = 0x2_0000; const PG_PREV: u32 = 0x4_0000; const PG_NEXT: u32 = 0x8_0000;

/// Worker side, every ~10 ms, when no menu / laptop is up: pad state -> key messages + look.
pub(crate) unsafe fn padg_tick(h: usize, b: u16, lx: i32, ly: i32) {
    if PADG_ON.load(SeqCst) == 0 || CONSOLE.load(SeqCst) != 0 { padg_release(h); return; }
    let dead = PAD_DEAD;
    let mut c = 0u32;
    if ly > dead { c |= PG_FWD; } else if ly < -dead { c |= PG_BACK; }
    if lx < -dead { c |= PG_LEFT; } else if lx > dead { c |= PG_RIGHT; }
    if c & 0xf != 0 && (lx.abs() > PADG_RUN_AT || ly.abs() > PADG_RUN_AT) { c |= PG_RUN; }
    if PAD_LT > 100 { c |= PG_SNEAK; }
    if PAD_RT > 100 { c |= PG_FIRE; }
    let map: [(u16, u32); 14] = [(0x1000, PG_ACT), (0x4000, PG_RELOAD), (0x8000, PG_HOLSTER), (0x2000, PG_DROP),
        (0x4, PG_Q3), (0x1, PG_Q4), (0x8, PG_Q6), (0x2, PG_MAP), (0x80, PG_VIEW), (0x10, PG_ESC), (0x20, PG_LAPTOP),
        (0x100, PG_PREV), (0x200, PG_NEXT), (0, 0)];
    for (btn, bit) in map.iter() { if *btn != 0 && b & *btn != 0 { c |= *bit; } }
    let prev = PADG_HELD;
    let post = match &NAV { Some(nv) => nv.post.unwrap(), None => return };
    let key = |scan: u16, vk: usize, down: bool| {
        let lp = 1 | ((scan as isize) << 16) | if down { 0 } else { 3 << 30 };
        post(h, if down { 0x0100 } else { 0x0101 }, vk, lp);
    };
    let held_keys: [(u32, usize, usize); 6] = [(PG_FWD, FWD, 0x57), (PG_BACK, BACK, 0x53), (PG_LEFT, LEFT, 0x41),
        (PG_RIGHT, RIGHT, 0x44), (PG_RUN, RUN, 0x10), (PG_SNEAK, SNEAK, 0x20)];
    for (bit, idx, vk) in held_keys.iter() {
        if c & bit != 0 && prev & bit == 0 { key(SCAN[*idx], *vk, true); }
        if c & bit == 0 && prev & bit != 0 { key(SCAN[*idx], *vk, false); }
    }
    // taps: press on the button's edge, release right after
    let taps: [(u32, u16, usize); 10] = [(PG_ACT, SCAN[ACT], 0x45), (PG_RELOAD, SCAN[RELOAD], 0x52),
        (PG_HOLSTER, SCAN[HOLSTER], 0x51), (PG_DROP, SCAN[DROP], 0x47), (PG_Q3, 0x02, 0x31), (PG_Q4, 0x03, 0x32),
        (PG_Q6, 0x06, 0x35), (PG_MAP, SCAN[MAP], 0x09), (PG_VIEW, 0x2f, 0x56), (PG_LAPTOP, SCAN[LAPTOP], 0x42)];
    for (bit, scan, vk) in taps.iter() {
        if c & bit != 0 && prev & bit == 0 { key(*scan, *vk, true); key(*scan, *vk, false); }
    }
    if c & PG_ESC != 0 && prev & PG_ESC == 0 { key(0x01, 0x1b, true); key(0x01, 0x1b, false); }
    if c & PG_FIRE != 0 && prev & PG_FIRE == 0 {
        post(h, 0x0201, 1, click_lparam(match &NAV { Some(nv) => nv, None => return }, h, 0.0, 0.0));
        if PADG_RUMBLE { if let Some(t) = TICKS { rumble_start(t()); } }
    }
    if c & PG_FIRE == 0 && prev & PG_FIRE != 0 {
        post(h, 0x0202, 0, click_lparam(match &NAV { Some(nv) => nv, None => return }, h, 0.0, 0.0));
    }
    // LB / RB: one item step per press, through the mouse-wheel item stepping (items.rs)
    for (bit, d) in [(PG_PREV, -1isize), (PG_NEXT, 1isize)] {
        if c & bit != 0 && prev & bit == 0 && WHEEL_ON.load(SeqCst) != 0 {
            W_HWND.store(h, SeqCst);
            if let Some(t) = TICKS { W_LAST.store(t() as usize, SeqCst); }
            W_PEND.fetch_add(d, SeqCst);
        }
    }
    PADG_HELD = c;
    // right stick -> the engine's mouse accumulators (what mouse movement adds to)
    let (rx, ry) = (PAD_RX, PAD_RY);
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    if (rx.abs() > dead || ry.abs() > dead) && ok(si, 0xaa0) {
        let s = |v: i32| { let a = (v.abs() - dead) as f32 / (32767 - dead) as f32; let a = if a > 1.0 { 1.0 } else { a };
                           (if v < 0 { -a } else { a }) * a * PADG_LOOK };       // squared response: fine aim near centre
        let (fx, fy) = ((si + 0xa95) as *mut f32, (si + 0xa99) as *mut f32);
        fx.write_unaligned(fx.read_unaligned() + s(rx));
        fy.write_unaligned(fy.read_unaligned() - s(ry));
    }
}

// rumble: a short buzz on every shot (RT), stopped by the worker ~RUMBLE_MS later ([Controller] Rumble=0 = off)
pub(crate) type FnXInputSetState = unsafe extern "system" fn(u32, *const [u16; 2]) -> u32;
pub(crate) static mut XSET: Option<FnXInputSetState> = None;
pub(crate) static RUMBLE_UNTIL: AtomicUsize = AtomicUsize::new(0);    // GetTickCount when to stop (0 = off)
pub(crate) static RUMBLES: AtomicUsize = AtomicUsize::new(0);         // for tests: buzzes started
const RUMBLE_MS: u32 = 120;
#[no_mangle]
pub extern "system" fn c47menu_rumbles() -> usize { RUMBLES.load(SeqCst) }

unsafe fn rumble(on: bool) {
    if let Some(set) = XSET { let v: [u16; 2] = if on { [22000, 30000] } else { [0, 0] }; set(0, &v); }
}
unsafe fn rumble_start(now: u32) {
    if XSET.is_none() && FAKE_ON.load(SeqCst) == 0 { return; }
    rumble(true); RUMBLES.fetch_add(1, SeqCst);
    RUMBLE_UNTIL.store(now.wrapping_add(RUMBLE_MS) as usize | 1, SeqCst);
}
/// Worker, every tick: stop a buzz that has run its time.
pub(crate) unsafe fn rumble_tick(now: u32) {
    let u = RUMBLE_UNTIL.load(SeqCst);
    if u != 0 && now.wrapping_sub(u as u32) < 0x8000_0000 { rumble(false); RUMBLE_UNTIL.store(0, SeqCst); }
}

/// Menu / laptop came up (or the pad went away): let go of every held game key.
pub(crate) unsafe fn padg_release(h: usize) {
    if PADG_HELD == 0 { return; }
    let post = match &NAV { Some(nv) => nv.post.unwrap(), None => { PADG_HELD = 0; return } };
    let held_keys: [(u32, usize, usize); 6] = [(PG_FWD, FWD, 0x57), (PG_BACK, BACK, 0x53), (PG_LEFT, LEFT, 0x41),
        (PG_RIGHT, RIGHT, 0x44), (PG_RUN, RUN, 0x10), (PG_SNEAK, SNEAK, 0x20)];
    for (bit, idx, vk) in held_keys.iter() {
        if PADG_HELD & bit != 0 { post(h, 0x0101, *vk, 1 | ((SCAN[*idx] as isize) << 16) | (3 << 30)); }
    }
    if PADG_HELD & PG_FIRE != 0 {
        if let Some(nv) = &NAV { post(h, 0x0202, 0, click_lparam(nv, h, 0.0, 0.0)); }
    }
    PADG_HELD = 0;
}
