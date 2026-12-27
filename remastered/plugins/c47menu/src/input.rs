//! c47menu: input ACTIONS - what menus react to, whatever the source (keyboard, controller; see lib.rs for the
//! feature list and AGENTS.md "Input: build for controllers").
//!
//! Menus never look at keys: a source maps its keys / buttons onto an `Action` and calls `do_action` (press, with
//! `repeat` for auto-repeat) and `end_action` (release); both return true when the action was used (the source then
//! eats its key). Everything runs on the GAME thread (the window procedure): the keyboard source is the window hook
//! itself (window.rs), the controller source is polled by the worker thread and posts its presses / releases to the
//! game window as a private message (WM_PAD), which the window hook hands to `pad_message`.
//!
//! What each action does now (stage 1, menus + laptop only):
//!   Up/Down/Left/Right  MenuKeys: move the pointer to the nearest shown button that way (menu.rs nav_step); Left /
//!                       Right on a selected slider knob drag it; the release ends the drag / nudges the pointer.
//!   Accept              MenuKeys: click the button the directions picked (button down on press, up on release);
//!                       otherwise the key passes on (keyboard) / the pad sends the game's Enter.
//!   Back                laptop: click the on-screen back button (laptop.rs laptop_back, LaptopKeys' Backspace);
//!                       elsewhere / without one the game's back key (Esc).
//!   Menu                laptop: click the power button (laptop_power, LaptopKeys' Esc); elsewhere the game's Esc.
//!   PageNext/PagePrev   the game's PageDown / PageUp (on the laptop map page these are its zoom out / in keys).
//! Keyboard mapping (unchanged behaviour): arrows -> directions, Enter -> Accept while MenuKeys is on; on the laptop
//! Esc -> Menu and Backspace -> Back.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

#[derive(Clone, Copy, PartialEq, Eq)]
#[repr(u8)]
pub(crate) enum Action { Up = 0, Down, Left, Right, Accept, Back, PageNext, PagePrev, Menu }
pub(crate) const ACTIONS: [Action; 9] = [Action::Up, Action::Down, Action::Left, Action::Right, Action::Accept,
    Action::Back, Action::PageNext, Action::PagePrev, Action::Menu];
impl Action {
    pub(crate) fn dir(self) -> Option<(f32, f32)> {
        match self { Action::Up => Some((0.0, -1.0)), Action::Down => Some((0.0, 1.0)),
                     Action::Left => Some((-1.0, 0.0)), Action::Right => Some((1.0, 0.0)), _ => None }
    }
}

/// Is MenuKeys (the pointer navigation) on? (NAV exists only as a lookup for other features otherwise.)
pub(crate) unsafe fn menu_keys_on() -> bool { NAV.is_some() && NAV_LOOKUP_ONLY.load(SeqCst) == 0 }

/// A key message straight to the game (original window procedure), e.g. Back = Esc (scan 0x01).
pub(crate) unsafe fn game_key(h: usize, vk: usize, scan: isize, down: bool, repeat: bool) {
    let lp = 1 | (scan << 16) | if down { if repeat { 1 << 30 } else { 0 } } else { 3 << 30 };
    (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, if down { 0x0100 } else { 0x0101 }, vk, lp);
}

/// Press (or auto-repeat) an action. true = used.
pub(crate) unsafe fn do_action(h: usize, a: Action, repeat: bool) -> bool {
    if sv_action(h, a, repeat) { return true; }                 // saves.rs: the save / load screen is up
    // mission failed: go on (death.rs) - unless a menu is up over it (Accept then clicks the menu's button)
    if a == Action::Accept && !repeat && !matches!(&NAV, Some(nv) if pointer(nv).is_some()) && dh_release() { return true; }
    if let Some(r) = crate::native_keys::nk_action(h, a, repeat) { return r; }   // Mouse & Keyboard: arrows walk the key list (native_keys.rs)
    if op_action(a, repeat) { return true; }                            // Options screens: the mod's rows (options.rs)
    if ng_action(a, repeat) { return true; }                            // new-game screen: Permadeath (newgame.rs)
    if laptop_action(h, a, repeat) { return true; }             // laptop.rs: back / power buttons
    if let Some((dx, dy)) = a.dir() {
        return menu_keys_on() && nav_step(h, dx, dy, repeat);
    }
    match a {
        Action::Accept => {
            if menu_keys_on() && !repeat && nav_click(h) { EAT_ENTER_UP.store(1, SeqCst); return true; }
            false
        }
        Action::Back => { game_key(h, 0x1B, 0x01, true, repeat); true }
        Action::Menu => { game_key(h, 0x1B, 0x01, true, repeat); true }
        Action::PageNext => { game_key(h, 0x22, 0x151, true, repeat); true }
        Action::PagePrev => { game_key(h, 0x21, 0x149, true, repeat); true }
        _ => false,
    }
}

/// Release an action. true = used.
pub(crate) unsafe fn end_action(h: usize, a: Action) -> bool {
    if sv_end_action(h, a) { return true; }
    if laptop_end_action(h, a) { return true; }
    if a.dir().is_some() {
        if !menu_keys_on() { return false; }
        if SLIDE_ROOT.load(SeqCst) != 0 {                       // end a slider drag ~60 ms later
            if let Some(t) = TICKS { SLIDE_UP_AT.store(t().wrapping_add(60) as usize, SeqCst); }
            return true;
        }
        nav_settle();
        return false;
    }
    match a {
        Action::Accept => {
            if EAT_ENTER_UP.swap(0, SeqCst) != 0 {
                if let Some(nv) = &NAV { (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize); }
                return true;
            }
            false
        }
        Action::Back => { game_key(h, 0x1B, 0x01, false, false); true }
        Action::Menu => { game_key(h, 0x1B, 0x01, false, false); true }
        Action::PageNext => { game_key(h, 0x22, 0x151, false, false); true }
        Action::PagePrev => { game_key(h, 0x21, 0x149, false, false); true }
        _ => false,
    }
}

// ---------------------------------------------------------------- keyboard source
/// The keyboard's mapping onto actions (None = not an action key here: the key goes to the game as before).
pub(crate) unsafe fn key_action(vk: usize) -> Option<Action> {
    if menu_keys_on() {
        match vk { 0x25 => return Some(Action::Left), 0x26 => return Some(Action::Up), 0x27 => return Some(Action::Right),
                   0x28 => return Some(Action::Down), 0x0D => return Some(Action::Accept), _ => {} }
    }
    if laptop_up() {                                            // LaptopKeys: Esc = power, Backspace = back a page
        match vk { 0x1B => return Some(Action::Menu), 0x08 => return Some(Action::Back), _ => {} }
    }
    None
}

/// WM_KEYDOWN / WM_KEYUP from the window hook. true = eaten.
pub(crate) unsafe fn key_message(h: usize, msg: u32, wp: usize, lp: isize) -> bool {
    let a = match key_action(wp) { Some(a) => a, None => return false };
    if msg == 0x0100 { do_action(h, a, lp & (1 << 30) != 0) } else { end_action(h, a) }
}

// ---------------------------------------------------------------- controller source (XInput)
// XInputGetState(index, &XINPUT_STATE) from xinput1_4.dll (Windows 8+) or xinput9_1_0.dll (Vista+), both part of
// Windows; resolved at runtime (the plugin has no import table). XINPUT_STATE = dwPacketNumber, then XINPUT_GAMEPAD
// { WORD wButtons; BYTE bLeftTrigger, bRightTrigger; SHORT sThumbLX, sThumbLY, sThumbRX, sThumbRY } (16 bytes).
// Polled by the worker every ~10 ms; a pad that isn't connected is retried once a second (XInputGetState on an empty
// slot is slow). Stage 1: only while a menu pointer is shown or the laptop is up - gameplay never sees the pad.
pub(crate) const WM_PAD: u32 = 0x8000 + 0x0c47;                 // WM_APP + x; wParam = action | 0x100 repeat | 0x200 release
pub(crate) type FnXInputGetState = unsafe extern "system" fn(u32, *mut [u8; 16]) -> u32;
pub(crate) static mut XGET: Option<FnXInputGetState> = None;
pub(crate) static PAD_ON: AtomicUsize = AtomicUsize::new(0);
/// 1 = the controller was used last (a button or stick), 0 = keyboard / mouse: on-screen prompts name its buttons.
pub(crate) static PAD_USED: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut PAD_MAP: [u16; 9] = [0x1, 0x2, 0x4, 0x8, 0x1000, 0x2000, 0x200, 0x100, 0x10];
pub(crate) static mut PAD_STICK: bool = true;
pub(crate) static mut PAD_DEAD: i32 = 8000;
pub(crate) static mut PAD_DELAY: u32 = 400;
pub(crate) static mut PAD_RATE: u32 = 120;
// worker-side state
pub(crate) static mut PAD_HELD: u16 = 0;                         // actions active at the last poll (bit = Action)
pub(crate) static mut PAD_POSTED: u16 = 0;                       // of them, the presses sent to the game
pub(crate) static mut PAD_NEXT: [u32; 4] = [0; 4];               // next auto-repeat per direction
pub(crate) static mut PAD_RETRY_AT: u32 = 0;
// fake pad for tests (c47menu_fake_pad): fed through the same poll path as XInput
pub(crate) static FAKE_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static FAKE_BTN: AtomicUsize = AtomicUsize::new(0);
pub(crate) static FAKE_LX: AtomicIsize = AtomicIsize::new(0);
pub(crate) static FAKE_LY: AtomicIsize = AtomicIsize::new(0);
/// For tests: bit 0 controller source on, bit 1 XInput found, bit 2 a real pad answered the last poll,
/// bits 8-31 = number of actions sent to the game.
pub(crate) static PAD_DBG: AtomicUsize = AtomicUsize::new(0);
// game-thread side: an Accept that found no picked button went to the game as Enter (its release follows)
pub(crate) static PAD_ENTER: AtomicUsize = AtomicUsize::new(0);

/// Tests: pretend controller 0 has these XInput buttons / left stick (-32768..32767); buttons = 0xffffffff turns
/// the fake off again (back to the real pad).
#[no_mangle]
pub extern "system" fn c47menu_fake_pad(buttons: u32, lx: i32, ly: i32) -> u32 {
    if buttons == 0xffff_ffff { FAKE_ON.store(0, SeqCst); return 0; }
    FAKE_BTN.store(buttons as usize & 0xffff, SeqCst);
    FAKE_LX.store(lx as isize, SeqCst); FAKE_LY.store(ly as isize, SeqCst);
    FAKE_ON.store(1, SeqCst);
    1
}
#[no_mangle]
pub extern "system" fn c47menu_paddbg() -> usize { PAD_DBG.load(SeqCst) }

/// XInput button names for the ini ([Controller] Up=DpadUp, Accept=A, ...; several = comma-separated).
pub(crate) fn pad_button(name: &[u8]) -> u16 {
    const NAMES: [(&[u8], u16); 16] = [(b"dpadup", 0x1), (b"dpaddown", 0x2), (b"dpadleft", 0x4), (b"dpadright", 0x8),
        (b"start", 0x10), (b"view", 0x20), (b"select", 0x20), (b"ls", 0x40), (b"rs", 0x80), (b"lb", 0x100),
        (b"rb", 0x200), (b"a", 0x1000), (b"b", 0x2000), (b"x", 0x4000), (b"y", 0x8000), (b"back", 0x20)];
    for (n, bit) in NAMES.iter() {
        if n.len() == name.len() && n.iter().zip(name).all(|(a, b)| *a == b.to_ascii_lowercase()) { return *bit; }
    }
    0
}

pub(crate) fn parse_buttons(s: &[u8]) -> u16 {
    let mut m = 0u16;
    for tok in s.split(|&c| c == b',' || c == b' ' || c == b'+') { if !tok.is_empty() { m |= pad_button(tok); } }
    m
}

/// 1 = the pad drives the menus and the laptop ([Controller] Enabled=1 and MenuKeys on). 0 with PAD_ON = the pad
/// plays missions only ([Controller] Gameplay=1): pad_tick posts no menu presses.
pub(crate) static PAD_MENUS: AtomicUsize = AtomicUsize::new(0);

/// The menu pointer lookup (NAV) without MenuKeys, as lib.rs sets it up for the other features: the gameplay stage
/// posts its key messages through it and reads the engine's mouse accumulators (pad_game.rs).
unsafe fn nav_lookup(k: *const u8, dlc: usize) {
    let g = module(b"globals.dll"); let user = module(b"user32.dll");
    let (si, sm, bad) = (export(g, b"?g_pSysInterface@@3PAVZSysInterface@@A"),
                         export(g, b"?g_pSysMem@@3PAVZSysMem@@A"), export(k, b"IsBadReadPtr"));
    let (post, rect) = (export(user, b"PostMessageA"), export(user, b"GetClientRect"));
    let vt_ok = [VT_POINTER, VT_WINDOWS, VT_BUTTON].iter().all(|&v| {
        let e = rd32(rb(v, PREF_BASE, dlc) as *const u8) as usize; e > dlc && e < dlc + 0x300000 });
    if si != 0 && sm != 0 && bad != 0 && post != 0 && rect != 0 && vt_ok { NAV_LOOKUP_ONLY.store(1, SeqCst);
        NAV = Some(Nav { dlc, sysi_var: si, sysmem_var: sm, bad: Some(core::mem::transmute(bad)),
                         post: Some(core::mem::transmute(post)), rect: Some(core::mem::transmute(rect)),
                         tx: 0.0, ty: 0.0, valid: false, k: (0.0, 0.0) }); }
}

/// Worker, once at start: read [Controller], load XInput. Menus need Enabled=1 and MenuKeys; missions need only
/// Gameplay=1 (a3-camkeys: "Controller in missions" did nothing without "Controller in menus").
pub(crate) unsafe fn pad_init(k: *const u8, gpi: usize, gps: usize, dlc: usize) {
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let int = |key: &[u8], def: i32| -> i32 {
        if gpi == 0 { return def; }
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        f(b"Controller\0".as_ptr(), key.as_ptr(), def, ini) as i32
    };
    let menus = int(b"Enabled\0", 1) != 0 && menu_keys_on();
    if !menus && int(b"Gameplay\0", 1) == 0 { return; }
    if NAV.is_none() { nav_lookup(k, dlc); }
    if NAV.is_none() { return; }                                     // (another game version)
    PAD_MENUS.store(menus as usize, SeqCst);
    PAD_STICK = int(b"Stick\0", 1) != 0;
    PAD_DEAD = int(b"DeadZone\0", 8000).clamp(1000, 30000);
    PAD_DELAY = int(b"RepeatDelay\0", 400).clamp(100, 2000) as u32;
    PAD_RATE = int(b"RepeatRate\0", 120).clamp(30, 1000) as u32;
    if gps != 0 {
        let f: FnGetPrivateProfileStringA = core::mem::transmute(gps);
        const KEYS: [&[u8]; 9] = [b"Up\0", b"Down\0", b"Left\0", b"Right\0", b"Accept\0", b"Back\0", b"PageNext\0",
                                  b"PagePrev\0", b"Menu\0"];
        for i in 0..9 {
            let mut buf = [0u8; 64];
            let n = f(b"Controller\0".as_ptr(), KEYS[i].as_ptr(), b"?\0".as_ptr(), buf.as_mut_ptr(), 64, ini) as usize;
            if n == 1 && buf[0] == b'?' { continue; }               // key missing: default
            PAD_MAP[i] = parse_buttons(&buf[..n]);
        }
    }
    let ll = export(k, b"LoadLibraryA");
    if ll != 0 {
        let load: FnLoadLibraryA = core::mem::transmute(ll);
        for dll in [&b"xinput1_4.dll\0"[..], &b"xinput9_1_0.dll\0"[..]] {
            let m = load(dll.as_ptr());
            let f = export(m, b"XInputGetState");
            if f != 0 { XGET = Some(core::mem::transmute(f)); PAD_DBG.fetch_or(2, SeqCst); break; }
        }
    }
    padg_init(k, &int, gps);                                         // stage 2: the pad in missions (pad_game.rs)
    PAD_ON.store(1, SeqCst); PAD_DBG.fetch_or(1, SeqCst);
}

/// Controller 0 now: (buttons, left stick x, y), None = no pad.
pub(crate) unsafe fn pad_read(now: u32) -> Option<(u16, i32, i32)> {
    if FAKE_ON.load(SeqCst) != 0 {
        PAD_RX = FAKE_RX.load(SeqCst) as i32; PAD_RY = FAKE_RY.load(SeqCst) as i32;
        let t = FAKE_TRIG.load(SeqCst); PAD_LT = (t & 0xff) as u8; PAD_RT = (t >> 8) as u8;
        return Some((FAKE_BTN.load(SeqCst) as u16, FAKE_LX.load(SeqCst) as i32, FAKE_LY.load(SeqCst) as i32));
    }
    let get = XGET?;
    if PAD_RETRY_AT != 0 && now.wrapping_sub(PAD_RETRY_AT) >= 0x8000_0000 { return None; }
    let mut s = [0u8; 16];
    if get(0, &mut s) != 0 { PAD_RETRY_AT = now.wrapping_add(1000) | 1; PAD_DBG.fetch_and(!4, SeqCst); return None; }
    PAD_RETRY_AT = 0; PAD_DBG.fetch_or(4, SeqCst);
    let b = u16::from_le_bytes([s[4], s[5]]);
    let lx = i16::from_le_bytes([s[8], s[9]]) as i32;
    let ly = i16::from_le_bytes([s[10], s[11]]) as i32;
    PAD_LT = s[6]; PAD_RT = s[7];                                    // the rest for the gameplay stage (pad_game.rs)
    PAD_RX = i16::from_le_bytes([s[12], s[13]]) as i32; PAD_RY = i16::from_le_bytes([s[14], s[15]]) as i32;
    Some((b, lx, ly))
}

/// Is a menu pointer shown? For the worker's every-tick check: its own scan at most every 100 ms, WITHOUT pointer()'s
/// "no pointer" cache - that cache, set here during a screen change, made the game thread drop the next pad press
/// as "not in a menu" for 300 ms (B in Options did nothing).
static MENU_SEEN: AtomicUsize = AtomicUsize::new(1);
static MENU_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) unsafe fn menu_up_worker(now: u32) -> bool {
    let nv = match &NAV { Some(n) => n, None => return true };
    let c = PTR_CACHE.load(SeqCst);
    if c != 0 && ok(c, 0x48) && u32at(c) == rl(nv, VT_POINTER) && u32at(c + 0x3c) & SHOWN != 0 { return true; }
    if now.wrapping_sub(MENU_AT.load(SeqCst) as u32) < 100 { return MENU_SEEN.load(SeqCst) != 0; }
    let up = pointer_scan(nv, rl(nv, VT_POINTER)).is_some();
    MENU_SEEN.store(up as usize, SeqCst); MENU_AT.store(now as usize, SeqCst);
    up
}

/// F12 snapshot (playtest.rs, owner 2026-12-16 "left stick still doesn't let me move"; not reproduced headless): the
/// pad's state as the worker last saw it: [source on, debug bits (PAD_DBG), gameplay stage on, worker's "menu up",
/// gameplay controls held, menu actions posted, left stick x, y, buttons].
static PAD_LAST: [AtomicIsize; 4] = [const { AtomicIsize::new(0) }; 4];   // lx, ly, buttons, in_menu
pub(crate) unsafe fn pad_diag() -> [i64; 9] {
    [PAD_ON.load(SeqCst) as i64, PAD_DBG.load(SeqCst) as i64, PADG_ON.load(SeqCst) as i64, PAD_LAST[3].load(SeqCst) as i64,
     PADG_HELD as i64, PAD_POSTED as i64, PAD_LAST[0].load(SeqCst) as i64, PAD_LAST[1].load(SeqCst) as i64,
     PAD_LAST[2].load(SeqCst) as i64]
}

/// Worker, every ~10 ms: turn the pad's state into action presses / repeats / releases for the game window.
static NO_PAD_TICKS: AtomicUsize = AtomicUsize::new(0);   // pad_read gave None this many ticks running
pub(crate) unsafe fn pad_tick(h: usize, now: u32) {
    if PAD_ON.load(SeqCst) == 0 || h == 0 { return; }
    let (b, lx, ly) = match pad_read(now) {
        Some(v) => { NO_PAD_TICKS.store(0, SeqCst); v }
        None => {
            padg_release(h);
            // a3-frame: no pad (and no fake one) for a second tick running, nothing posted or held, no capture page:
            // nothing to do, so no menu_up_worker (a full object-table scan every 100 ms in every mission without a pad).
            // The first pad-less tick still runs below: it releases what a pad pulled out mid-press had sent.
            if NO_PAD_TICKS.fetch_add(1, SeqCst) >= 1 && PAD_POSTED == 0 && PAD_HELD == 0 && PADG_CAP.load(SeqCst) == 0 {
                for i in 0..3 { PAD_LAST[i].store(0, SeqCst); }
                return;
            }
            (0, 0, 0)
        }
    };
    PAD_LAST[0].store(lx as isize, SeqCst); PAD_LAST[1].store(ly as isize, SeqCst); PAD_LAST[2].store(b as isize, SeqCst);
    if b != 0 || lx.abs() > PAD_DEAD || ly.abs() > PAD_DEAD || PAD_RX.abs() > PAD_DEAD || PAD_RY.abs() > PAD_DEAD
        || PAD_LT > 100 || PAD_RT > 100 { note_pad(now); PAD_USED.store(1, SeqCst); }      // last device = the pad (pad_game.rs)
    if b != 0 { cs_press(); }
    // no menu pointer and no laptop = a mission: the gameplay stage drives the game (pad_game.rs); the menu
    // actions below only run with a menu up (their presses were only ever sent then)
    let in_menu = laptop_up() || sv_up() || menu_up_worker(now);    // sv_up: the save screen (saves.rs)
    PAD_LAST[3].store(in_menu as isize, SeqCst);
    if !in_menu && PADG_ON.load(SeqCst) != 0 && PAD_POSTED == 0 {
        padg_tick(h, b, lx, ly);
        // buttons held now must not count as menu presses when a menu comes up (e.g. Start = Esc opens the options);
        // nothing held = a clean slate, so the first menu press after a screen change still registers
        PAD_HELD = if b != 0 || lx.abs() > PAD_DEAD || ly.abs() > PAD_DEAD { 0xffff } else { 0 };
        return;
    }
    if in_menu { padg_release(h); }
    let menus = PAD_MENUS.load(SeqCst) != 0;                     // 0: Controller in missions only (Enabled=0 / MenuKeys=0)
    if in_menu && menus {                                        // laptop map: right stick pans, triggers zoom (laptop.rs)
        let live = PAD_DBG.load(SeqCst) & 4 != 0 || FAKE_ON.load(SeqCst) != 0;   // no pad now: its last values are stale
        if live { map_pad(lx, ly, PAD_RX, PAD_RY, PAD_LT, PAD_RT, PAD_DEAD); } else { map_pad(0, 0, 0, 0, 0, 0, PAD_DEAD); }
    }
    if PADG_CAP.load(SeqCst) != 0 {
        // the "Controller buttons" page waits for a button (pad_game.rs padg_capture): no menu actions meanwhile;
        // presses already sent get their release (the A that started the capture), and buttons still held when it
        // ends must not count as new presses (PAD_HELD = all, like the gameplay branch above)
        padg_capture(btn_word(b));
        if PAD_POSTED != 0 {
            if let Some(nv) = &NAV {
                let post = nv.post.unwrap();
                for i in 0..9 { if PAD_POSTED & (1 << i) != 0 { post(h, WM_PAD, i | 0x200, 0); } }
            }
            PAD_POSTED = 0;
        }
        PAD_HELD = 0xffff;
        return;
    }
    if !menus { PAD_HELD = 0; return; }                          // missions only: no menu presses (PAD_POSTED stays 0)
    let mut act = 0u16;
    for i in 0..9 { if PAD_MAP[i] != 0 && b & PAD_MAP[i] != 0 { act |= 1 << i; } }
    if PAD_STICK && !map_up() {                                  // left stick: its dominant axis past the dead zone (the map pans with it)
        let (ax, ay) = (lx.abs(), ly.abs());
        if ax > PAD_DEAD && ax >= ay { act |= 1 << if lx < 0 { Action::Left as u8 } else { Action::Right as u8 }; }
        else if ay > PAD_DEAD { act |= 1 << if ly > 0 { Action::Up as u8 } else { Action::Down as u8 }; }
    }
    // one direction at a time (key-like): keep a held one, else the first newly pressed
    let dirs = act & 0xf;
    if dirs.count_ones() > 1 {
        let keep = PAD_HELD & dirs;
        let one = if keep != 0 { keep & keep.wrapping_neg() } else { dirs & dirs.wrapping_neg() };
        act = (act & !0xf) | one;
    }
    let post = match &NAV { Some(nv) => nv.post.unwrap(), None => return };
    let send = |i: usize, flags: usize| {
        post(h, WM_PAD, i | flags, 0);
        PAD_DBG.fetch_add(1 << 8, SeqCst);
    };
    let prev = PAD_HELD;
    let pressed = act & !prev;
    let mut menu: Option<bool> = None;                           // looked up only when something is pressed
    for i in 0..9 {
        let bit = 1u16 << i;
        if pressed & bit != 0 {
            let m = *menu.get_or_insert_with(|| laptop_up() || match &NAV { Some(nv) => pointer(nv).is_some(), None => false });
            if m {
                send(i, 0); PAD_POSTED |= bit;
                if i < 4 { PAD_NEXT[i] = now.wrapping_add(PAD_DELAY); }
            }
        } else if act & bit != 0 && PAD_POSTED & bit != 0 && i < 4 && now.wrapping_sub(PAD_NEXT[i]) < 0x8000_0000 {
            send(i, 0x100);                                      // key-style auto-repeat
            PAD_NEXT[i] = now.wrapping_add(PAD_RATE);
        } else if act & bit == 0 && PAD_POSTED & bit != 0 {
            send(i, 0x200); PAD_POSTED &= !bit;
        }
    }
    PAD_HELD = act;
}

/// Game thread: a WM_PAD message (from pad_tick). Always eaten.
pub(crate) unsafe fn pad_message(h: usize, wp: usize) {
    if wp & crate::pad_game::PAD_CAM != 0 { cam_pad(wp & 0xff); return; }   // the pad's camera buttons (camera.rs)
    let i = wp & 0xff;
    if i >= 9 || CONSOLE.load(SeqCst) == 1 { return; }
    let a = ACTIONS[i];
    if wp & 0x200 != 0 {
        if !end_action(h, a) && a == Action::Accept && PAD_ENTER.swap(0, SeqCst) != 0 {
            game_key(h, 0x0D, 0x1C, false, false);
        }
        return;
    }
    // presses only while a menu is up (the worker checked when it sent; check again, a frame may have passed)
    let menu = laptop_up() || sv_up() || match &NAV { Some(nv) => pointer(nv).is_some(), None => false };
    if !menu { return; }
    let repeat = wp & 0x100 != 0;
    if !do_action(h, a, repeat) && a == Action::Accept && !repeat {
        // A without a fresh choice by the directions: the game's own Enter, exactly like the keyboard (e.g. the
        // level list: the first Enter clicks the picked row, the second one is the game's Enter = start it)
        game_key(h, 0x0D, 0x1C, true, false);
        PAD_ENTER.store(1, SeqCst);
    }
}
