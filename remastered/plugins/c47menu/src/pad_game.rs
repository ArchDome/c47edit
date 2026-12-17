//! c47menu: controller in missions (stage 2 of "Input actions + controller support", tasks/FIXES.md).
//! While no menu pointer is shown and the laptop is down, controller 0 plays the game:
//!   left stick = walk (WalkForward / WalkBackWard / WalkLeft / WalkRight; pushed past RunAt = + Run, so the sprint
//!   modifier makes 47 run that way), right stick = look (added to the engine's mouse accumulators, ZSysInterface
//!   +0xa95 x / +0xa99 y - where the renderer puts mouse movement - so turning, the cameras and first-person pitch
//!   all follow), RT = fire (left mouse button at the window centre = no cursor move), LT = Sneak (held),
//!   A = DoAction, X = ReloadWeapon, Y = EmptyHands, B = DropItemInHand, LB / RB = previous / next item (the
//!   mouse-wheel item stepping), D-pad left / up / right = quick keys 1 / 2 / 5 (melee, pistols, assault rifles:
//!   the item menu opens on that item, RT / the click takes it), D-pad down = ShowMap,
//!   View / Select tap = next camera zoom (close, medium, far, first person, close ...), View hold (400 ms) = the
//!   unlocked camera on / off, R3 = camera side (left shoulder, right shoulder, centred), Start = Esc (pause).
//!   (owner 2026-12-16; the laptop button is unbound by default now: [ControllerMap] Laptop=...)
//! Keys go to the game as key messages with the scan codes of the PLAYER'S OWN Hitman.cfg (first key of each
//! action), so custom controls keep working; posted from the worker, they pass through the window hook first
//! (quick keys, V, sprint). [Controller] Gameplay=0 turns this stage off.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

pub(crate) static PADG_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut PADG_LOOK: f32 = 50.0;          // LookSpeed: 50 = LookTurnDps / LookPitchDps as given (25 half, 100 double)
pub(crate) static mut PADG_RUN_AT: i32 = 0;           // left stick beyond this = run (0 = never: RB runs; owner 2026-12-02)
pub(crate) static mut PADG_LT_HALF: u8 = 60;          // LT past this = Sneak (half press)
pub(crate) static mut PADG_LT_FULL: u8 = 230;         // LT past this = Crouch (full press; Sneak let go)
pub(crate) static mut PADG_HOLD_MS: u32 = 250;        // a button bound to both Holster and Wheel: shorter = holster tap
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
const NAMES: [&[u8]; 16] = [b"WalkForward", b"WalkBackWard", b"WalkLeft", b"WalkRight", b"Run", b"Sneak", b"DoAction",
    b"ReloadWeapon", b"EmptyHands", b"DropItemInHand", b"ShowMap", b"ShowLaptop", b"FireWeapon", b"ToggleWeaponMode",
    b"LeanOutLeft", b"LeanOutRight"];
const LEANL: usize = 14; const LEANR: usize = 15;
const FWD: usize = 0; const BACK: usize = 1; const LEFT: usize = 2; const RIGHT: usize = 3; const RUN: usize = 4;
const SNEAK: usize = 5; const ACT: usize = 6; const RELOAD: usize = 7; const HOLSTER: usize = 8; const DROP: usize = 9;
pub(crate) const MAP: usize = 10; pub(crate) const LAPTOP: usize = 11;
// defaults = the stock GOG Hitman.cfg (scan codes) if the player's file can't be read
pub(crate) static mut SCAN: [u16; 16] = [17, 31, 30, 32, 42, 57, 18, 19, 16, 34, 15, 59, 0, 45, 16, 18];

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
    let mut found = [false; 16];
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
            // a later <Mapping> of the same action REPLACES an earlier one: the engine uses the last (lean.rs found it
            // too). Owner, playtests 031 / 032 "the left stick doesn't let me move 47": the install's Hitman.cfg maps
            // every action twice, numpad first (WalkForward 76, Run 72) and WASD last, and this read took the FIRST - so
            // the pad pressed numpad 5 / 2 / 1 / 3, which the engine ignores (scratch scan_probe: a posted W with scan 17
            // walks 206 cm, scan 76 0 cm). Headless tests never saw it: their plugin sits outside the install, so the
            // cfg wasn't found and the WASD defaults were used. Now: the first keyboard key of the LAST mapping.
            let mut q = a1; let mut got = false;
            while let Some(s) = find(text, b"SCode=\"", q) {
                if s > end { break; }
                let mut v = 0u32; let mut i = s + 7;
                while i < text.len() && text[i].is_ascii_digit() { v = v * 10 + (text[i] - b'0') as u32; i += 1; }
                if !got && v > 0 && v < 256 { SCAN[idx] = v as u16; found[idx] = true; got = true; }
                q = i;
            }
        }
        p = end;
    }
}

pub(crate) unsafe fn padg_init(k: *const u8, int: &dyn Fn(&[u8], i32) -> i32, gps: usize) {
    ww_init(int(b"WeaponWheel\0", 0) != 0, int(b"WheelSlowMo\0", 25));   // weapon wheel (wheel.rs), before the map: its LB default
    padg_read_map(gps);                               // read even with Gameplay=0: the options page shows / edits it
    if int(b"Gameplay\0", 1) == 0 { return; }
    PADG_LOOK = int(b"LookSpeed\0", 50) as f32;
    PADG_TURN_DPS = int(b"LookTurnDps\0", 160).clamp(10, 1000) as f32;
    PADG_PITCH_DPS = int(b"LookPitchDps\0", 125).clamp(10, 1000) as f32;
    PADG_RDEAD = int(b"RightDeadZone\0", 9830).clamp(1000, 30000);
    PADG_CURVE = int(b"LookCurve\0", 2) >= 2;
    PADG_RUN_AT = int(b"RunAt\0", 0);
    PADG_LT_HALF = int(b"LTSneakAt\0", 60).clamp(1, 254) as u8;
    PADG_LT_FULL = int(b"LTCrouchAt\0", 230).clamp(PADG_LT_HALF as i32 + 1, 255) as u8;
    PADG_HOLD_MS = int(b"HoldMs\0", 250).clamp(50, 2000) as u32;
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
const PG_DRAG: u32 = 0x10_0000; const PG_TAKE: u32 = 0x20_0000; const PG_WHEEL: u32 = 0x40_0000;
const PG_RESTART: u32 = 0x80_0000; const PG_CROUCH: u32 = 0x100_0000; const PG_LEANL: u32 = 0x200_0000;
const PG_LEANR: u32 = 0x400_0000; const PG_MUP: u32 = 0x800_0000; const PG_MDOWN: u32 = 0x1000_0000;
const PG_SLOWMO: u32 = 0x2000_0000;              // Y (when no control uses it): bullet time = the engine's SlowMotion key (Scroll Lock)
const PG_CAMSIDE: u32 = 0x4000_0000;             // R3: camera side left / right / centred (camera.rs cam_pad)

// ---------------------------------------------------------------- [ControllerMap]: which button does what
// The buttons of the controls above come from c47menu.ini [ControllerMap] (re-controller.md stage 1): one line per
// control, e.g. `Fire=RT`, `Action=A`, `Quick1=DpadLeft`; several buttons = comma-separated, `None` = unbound. A
// missing line keeps the default, and the defaults are the table this file had before (same behaviour). Buttons are a
// 32-bit word: the XInput wButtons bits, plus LT = 0x1_0000 and RT = 0x2_0000 (a trigger past half-way counts as
// pressed, like the old fixed Sneak / Fire). The sticks stay walk / look (not bindable). The options page "Controller
// buttons" (options.rs) changes the map live and writes the ini.
pub(crate) const BTN_LT: u32 = 0x1_0000;
pub(crate) const BTN_RT: u32 = 0x2_0000;
pub(crate) const BTN_LT_FULL: u32 = 0x4_0000;          // LT pressed fully (PADG_LT_FULL); LT alone = between half and full
pub(crate) const NCTRL: usize = 26;
pub(crate) const C_HOLSTER: usize = 4; pub(crate) const C_MUP: usize = 23; pub(crate) const C_MDOWN: usize = 24;
pub(crate) const C_ACTION: usize = 2; pub(crate) const C_DRAG: usize = 15; pub(crate) const C_TAKE: usize = 16;
pub(crate) const C_PREV: usize = 6; pub(crate) const C_WHEEL: usize = 17; pub(crate) const C_RESTART: usize = 18;
/// (ini key / page label, logical control bit, default buttons)
pub(crate) const CTRLS: [(&[u8], &[u8], u32, u32); NCTRL] = [
    // defaults = the owner's mapping (2026-12-02; tasks/notes/re-controller.md table)
    (b"Fire\0", b"Fire\0", PG_FIRE, BTN_RT), (b"Sneak\0", b"Sneak (LT half)\0", PG_SNEAK, BTN_LT),
    (b"Action\0", b"Action\0", PG_ACT, 0x1000), (b"Reload\0", b"Reload\0", PG_RELOAD, 0x4000),
    (b"Holster\0", b"Holster (tap)\0", PG_HOLSTER, 0x100), (b"Drop\0", b"Drop item\0", PG_DROP, 0x2000),
    (b"PrevItem\0", b"Previous item\0", PG_PREV, 0), (b"NextItem\0", b"Next item\0", PG_NEXT, 0),
    (b"Quick1\0", b"Melee (key 1)\0", PG_Q3, 0), (b"Quick2\0", b"Pistols (key 2)\0", PG_Q4, 0),
    (b"Quick5\0", b"Rifles (key 5)\0", PG_Q6, 0), (b"Map\0", b"Map\0", PG_MAP, 0),
    // owner 2026-12-16: View / Select = the camera (tap: next zoom, then first person; hold: unlocked camera), so the
    // laptop has no button by default (it was View)
    (b"View\0", b"Camera (hold: unlock)\0", PG_VIEW, 0x20), (b"Menu\0", b"Menu (Esc)\0", PG_ESC, 0x10),
    (b"Laptop\0", b"Laptop\0", PG_LAPTOP, 0),
    // the mod's own keys (keys.rs DragKey, ctx_hold.rs TakeClothesKey): the pad sends their keyboard key (untagged, so
    // keys.rs / window.rs treat it like the keyboard). Drag defaults to the left stick click (unused before).
    (b"Drag\0", b"Drag body\0", PG_DRAG, 0x40), (b"TakeClothes\0", b"Take clothes\0", PG_TAKE, 0),
    // weapon wheel (wheel.rs; [Controller] WeaponWheel=1): hold = the ring. Default none, LB while the wheel is on
    (b"Wheel\0", b"Weapon wheel (hold)\0", PG_WHEEL, 0x100),
    // quick restart (restart.rs QuickRestartKey, press twice): the pad sends that key. Default none.
    (b"Restart\0", b"Restart mission\0", PG_RESTART, 0),
    // owner 2026-12-02: RB = run (held), LT full = crouch (the mod's CrouchKey, held), D-pad left / right = lean (lean.rs
    // Lean_Left / Lean_Right, held; the Hitman.cfg LeanOut keys when the lean feature is off), D-pad up / down = one step in the open context menu / the
    // item list (a mouse-wheel notch: ctx_hold.rs / items.rs route it)
    (b"Run\0", b"Run (hold)\0", PG_RUN, 0x200), (b"Crouch\0", b"Crouch (LT full)\0", PG_CROUCH, BTN_LT_FULL),
    (b"Lean_Left\0", b"Lean left\0", PG_LEANL, 0x4), (b"Lean_Right\0", b"Lean right\0", PG_LEANR, 0x8),
    (b"MenuUp\0", b"Menu / list up\0", PG_MUP, 0x1), (b"MenuDown\0", b"Menu / list down\0", PG_MDOWN, 0x2),
    // owner 2026-12-16: R3 = camera side, left shoulder -> right shoulder -> centred (camera.rs cam_pad)
    (b"CameraSide\0", b"Camera side\0", PG_CAMSIDE, 0x80),
];
pub(crate) static mut PADG_MAP: [u32; NCTRL] = [BTN_RT, BTN_LT, 0x1000, 0x4000, 0x100, 0x2000, 0, 0, 0,
    0, 0, 0, 0x20, 0x10, 0, 0x40, 0, 0x100, 0, 0x200, BTN_LT_FULL, 0x4, 0x8, 0x1, 0x2, 0x80];
/// Button names (ini + page). First name of a bit = what is written / shown.
pub(crate) const BTN_NAMES: [(&[u8], u32); 19] = [(b"A", 0x1000), (b"B", 0x2000), (b"X", 0x4000), (b"Y", 0x8000),
    (b"LB", 0x100), (b"RB", 0x200), (b"LT", BTN_LT), (b"LTFull", BTN_LT_FULL), (b"RT", BTN_RT), (b"Back", 0x20), (b"Start", 0x10),
    (b"LS", 0x40), (b"RS", 0x80), (b"DpadUp", 0x1), (b"DpadDown", 0x2), (b"DpadLeft", 0x4), (b"DpadRight", 0x8),
    (b"View", 0x20), (b"Select", 0x20)];
pub(crate) fn btn_bit(name: &[u8]) -> u32 {
    for (n, bit) in BTN_NAMES.iter() {
        if n.len() == name.len() && n.iter().zip(name).all(|(a, b)| a.to_ascii_lowercase() == b.to_ascii_lowercase()) { return *bit; }
    }
    0
}
/// "RT", "A,B" -> button word; Some(0) = "None"; None = nothing usable (keep the default).
pub(crate) fn parse_btns(s: &[u8]) -> Option<u32> {
    let mut m = 0u32; let mut any = false;
    for tok in s.split(|&c| c == b',' || c == b' ' || c == b'+') {
        if tok.is_empty() { continue; }
        if tok.eq_ignore_ascii_case(b"none") || tok == b"-" { any = true; continue; }
        let b = btn_bit(tok);
        if b != 0 { m |= b; any = true; }
    }
    if any { Some(m) } else { None }
}
/// Buttons -> "RT" / "A, B" / "None" (NUL-terminated in `out`); the length.
pub(crate) fn btn_text(mask: u32, out: &mut [u8; 32]) -> usize {
    *out = [0; 32];
    if mask == 0 { out[..4].copy_from_slice(b"None"); return 4; }
    let mut n = 0; let mut left = mask;
    for (name, bit) in BTN_NAMES.iter() {
        if left & bit == 0 { continue; }
        left &= !bit;
        if n != 0 && n + 2 < 31 { out[n] = b','; out[n + 1] = b' '; n += 2; }
        if n + name.len() < 31 { out[n..n + name.len()].copy_from_slice(name); n += name.len(); }
    }
    n
}
/// The pad's whole button word now: wButtons | RT (past half-way) | LT analog: past PADG_LT_FULL = LTFull only, past
/// PADG_LT_HALF = LT (so a half press sneaks and a full press crouches, never both).
pub(crate) unsafe fn btn_word(b: u16) -> u32 {
    let lt = if PAD_LT >= PADG_LT_FULL { BTN_LT_FULL } else if PAD_LT >= PADG_LT_HALF { BTN_LT } else { 0 };
    b as u32 | lt | if PAD_RT > 100 { BTN_RT } else { 0 }
}
/// Read [ControllerMap] (missing lines keep their defaults).
pub(crate) unsafe fn padg_read_map(gps: usize) {
    if gps == 0 { return; }
    let f: FnGetPrivateProfileStringA = core::mem::transmute(gps);
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let mut given = [false; NCTRL];
    for i in 0..NCTRL {
        let mut buf = [0u8; 64];
        let n = f(b"ControllerMap\0".as_ptr(), CTRLS[i].0.as_ptr(), b"?\0".as_ptr(), buf.as_mut_ptr(), 64, ini) as usize;
        if n == 1 && buf[0] == b'?' { continue; }
        if let Some(m) = parse_btns(&buf[..n.min(64)]) { PADG_MAP[i] = m; given[i] = true; }
    }
    let _ = given;
    PADG_MAP_GEN.fetch_add(1, SeqCst);
}
pub(crate) static PADG_MAP_GEN: AtomicUsize = AtomicUsize::new(0);
/// Test export: control i's buttons (the [ControllerMap] word); i >= NCTRL = the map generation (bumped by reads / edits).
#[no_mangle]
pub extern "system" fn c47menu_padmap(i: usize) -> u32 {
    unsafe { if i < NCTRL { PADG_MAP[i] } else { PADG_MAP_GEN.load(SeqCst) as u32 } }
}

// ---------------------------------------------------------------- last device (re-controller.md stage 3/4)
// Texts that name a key (hints.rs "Take clothes (T)", the death / rating "Press ... to continue" lines) name the pad's
// button instead while the pad was the last thing used. The pad counts on any button / stick past the dead zone /
// trigger (pad_tick); the keyboard / mouse on a key or button press or the wheel in the window hook (dev_msg) - but
// not within DEV_GRACE ms of pad input, because the pad itself posts keys and clicks (and the item menu's PageDown...).
pub(crate) static LAST_PAD: AtomicUsize = AtomicUsize::new(0);
static PAD_INPUT_AT: AtomicUsize = AtomicUsize::new(0);
const DEV_GRACE: u32 = 600;
unsafe fn set_dev(pad: bool) {
    if LAST_PAD.swap(pad as usize, SeqCst) != pad as usize { KH_GEN.fetch_add(1, SeqCst); }   // hints.rs rewrites its texts
}
/// Worker (pad_tick): this poll had pad input.
pub(crate) unsafe fn note_pad(now: u32) { PAD_INPUT_AT.store(now as usize | 1, SeqCst); set_dev(true); }
/// Window hook (menu_proc): keyboard / mouse input that wasn't posted by the pad.
pub(crate) unsafe fn dev_msg(msg: u32, lp: isize) {
    if !matches!(msg, 0x0100 | 0x0104 | 0x0201 | 0x0204 | 0x0207 | 0x020A) { return; }
    if LAST_PAD.load(SeqCst) == 0 { return; }
    if (msg == 0x0100 || msg == 0x0104) && lp & PAD_TAG != 0 { return; }
    let at = PAD_INPUT_AT.load(SeqCst) as u32;
    let now = match TICKS { Some(t) => t(), None => return };
    if at != 0 && now.wrapping_sub(at) < DEV_GRACE { return; }
    set_dev(false);
}
/// Test export: last device (1 = pad).
#[no_mangle]
pub extern "system" fn c47menu_lastpad() -> usize { LAST_PAD.load(SeqCst) }
/// A button's short name in the chosen picture style (options.rs GLYPH_STYLE: 0 Xbox, 1 PlayStation, 2 = Xbox names).
pub(crate) fn btn_short(bit: u32, style: usize) -> &'static [u8] {
    let ps = style == 1;
    match bit {
        0x1000 => if ps { b"Cross" } else { b"A" }, 0x2000 => if ps { b"Circle" } else { b"B" },
        0x4000 => if ps { b"Square" } else { b"X" }, 0x8000 => if ps { b"Triangle" } else { b"Y" },
        0x100 => if ps { b"L1" } else { b"LB" }, 0x200 => if ps { b"R1" } else { b"RB" },
        BTN_LT => if ps { b"L2" } else { b"LT" }, BTN_RT => if ps { b"R2" } else { b"RT" },
        BTN_LT_FULL => if ps { b"L2 (full)" } else { b"LT (full)" },
        0x20 => if ps { b"Share" } else { b"View" }, 0x10 => if ps { b"Options" } else { b"Menu" },
        0x40 => if ps { b"L3" } else { b"LS" }, 0x80 => if ps { b"R3" } else { b"RS" },
        0x1 => b"D-pad up", 0x2 => b"D-pad down", 0x4 => b"D-pad left", 0x8 => b"D-pad right",
        _ => b"",
    }
}
/// The short name of control c's (first) button, if the pad is the last device and the control has one.
pub(crate) unsafe fn pad_name_for(c: usize) -> Option<&'static [u8]> {
    if LAST_PAD.load(SeqCst) == 0 || c >= NCTRL { return None; }
    let m = PADG_MAP[c];
    if m == 0 { return None; }
    let n = btn_short(m & m.wrapping_neg(), GLYPH_STYLE.load(SeqCst));
    if n.is_empty() { None } else { Some(n) }
}
/// "Press Enter (or click) to continue" lines: with the pad last, "Press <Action button> to continue" (the death and
/// rating screens take the Action key, E, as Accept). `which` picks a static buffer per call site. NUL-terminated.
static mut PRESS_BUF: [[u8; 96]; 4] = [[0; 96]; 4];
pub(crate) unsafe fn press_text(which: usize, kbd: &'static [u8], head: &[u8], tail: &[u8]) -> &'static [u8] {
    press_text_for(which, C_ACTION, kbd, head, tail)
}
/// The same with control `c`'s button (e.g. C_RESTART for the restart toast).
pub(crate) unsafe fn press_text_for(which: usize, c: usize, kbd: &'static [u8], head: &[u8], tail: &[u8]) -> &'static [u8] {
    let Some(n) = pad_name_for(c) else { return kbd };
    let b = &mut *core::ptr::addr_of_mut!(PRESS_BUF[which & 3]);
    *b = [0; 96];
    let mut p = 0;
    for part in [head, n, tail] { let k = part.len().min(94 - p); b[p..p + k].copy_from_slice(&part[..k]); p += k; }
    &b[..p + 1]
}

// capture for the "Controller buttons" page: options.rs arms it (PADG_CAP = 1); the worker (pad_tick) waits until
// every button is up (2), then takes the next button pressed: PADG_CAP_RES = bit | 1 << 31. While armed the pad
// sends no menu actions (so A, B, Start can be bound like any button).
pub(crate) static PADG_CAP: AtomicUsize = AtomicUsize::new(0);
pub(crate) static PADG_CAP_RES: AtomicUsize = AtomicUsize::new(0);
/// Worker, every poll while PADG_CAP != 0. `w` = btn_word of this poll (0 = no pad).
pub(crate) unsafe fn padg_capture(w: u32) {
    match PADG_CAP.load(SeqCst) {
        1 => { if w == 0 { PADG_CAP.store(2, SeqCst); } }
        2 => if w != 0 {
            let bit = w & w.wrapping_neg();                           // one button: the lowest bit pressed
            PADG_CAP_RES.store(bit as usize | 1 << 31, SeqCst);
            PADG_CAP.store(3, SeqCst);                                // 3 = got it; options.rs takes it and resets to 0
        },
        _ => {}
    }
}

/// A reserved lParam bit on the key messages the pad posts: keys.rs passes them on untouched (Antigravity review: the
/// map's Tab became the DualKey's Ctrl, and Back's B - ShowLaptop's scan code - was taken as the Drag key).
pub(crate) const PAD_TAG: isize = 1 << 26;
/// The tapped buttons: (control, scan code, key). A tap's key-up follows TAP_MS later (down + up in one tick: the
/// game, which reads its keys once a frame, missed some).
unsafe fn taps() -> [(u32, u16, usize); 10] {
    [(PG_ACT, SCAN[ACT], 0x45), (PG_RELOAD, SCAN[RELOAD], 0x52),
     (PG_HOLSTER, SCAN[HOLSTER], 0x51), (PG_DROP, SCAN[DROP], 0x47), (PG_Q3, 0x02, 0x31), (PG_Q4, 0x03, 0x32),
     (PG_Q6, 0x06, 0x35), (PG_MAP, SCAN[MAP], 0x09), (PG_LAPTOP, SCAN[LAPTOP], 0x42),
     (PG_SLOWMO, 0x46, 0x91)]
}
const TAP_MS: u32 = 60;
static PADG_TAPS: AtomicUsize = AtomicUsize::new(0);
/// Test export: tap key-downs posted (low 16 bits) | key-ups sent later (high 16 bits).
#[no_mangle]
pub extern "system" fn c47menu_padg() -> usize { PADG_TAPS.load(SeqCst) }
static mut PADG_TAP_UP: u32 = 0;                     // taps whose key-up is due
static mut PADG_TAP_AT: u32 = 0;
unsafe fn tap_ups(h: usize, post: FnPostMessageA, all: bool) {
    if PADG_TAP_UP == 0 { return; }
    let now = match TICKS { Some(t) => t(), None => PADG_TAP_AT.wrapping_add(TAP_MS) };
    if !all && now.wrapping_sub(PADG_TAP_AT) < TAP_MS { return; }
    for (bit, scan, vk) in taps().iter() {
        if PADG_TAP_UP & bit != 0 {
            post(h, 0x0101, *vk, 1 | ((*scan as isize) << 16) | (3 << 30) | PAD_TAG);
            PADG_TAPS.fetch_add(0x1_0000, SeqCst);
        }
    }
    PADG_TAP_UP = 0;
}

/// Worker side, every ~10 ms, when no menu / laptop is up: pad state -> key messages + look.
pub(crate) unsafe fn padg_tick(h: usize, b: u16, lx: i32, ly: i32) {
    if PADG_ON.load(SeqCst) == 0 || CONSOLE.load(SeqCst) != 0 { padg_release(h); return; }
    let dead = PAD_DEAD;
    let mut c = stick_dirs(lx, ly, dead);                         // left stick: radial dead zone, 8 ways
    // RunAt 0 = the stick never runs (RB does; owner 2026-12-02). It used to be `> 0` = ALWAYS run while moving.
    if c & 0xf != 0 && PADG_RUN_AT > 0 && stick_len(lx, ly) > PADG_RUN_AT as f32 { c |= PG_RUN; }
    let w = btn_word(b);                                          // buttons + triggers -> controls ([ControllerMap])
    for i in 0..NCTRL { if PADG_MAP[i] != 0 && w & PADG_MAP[i] != 0 { c |= CTRLS[i].2; } }
    // playtest 007 inbox: Y toggles bullet time (the stock SlowMotion key) - unless the player bound Y to something
    if w & 0x8000 != 0 && !(0..NCTRL).any(|i| PADG_MAP[i] & 0x8000 != 0) { c |= PG_SLOWMO; }
    let now_t = match TICKS { Some(t) => t(), None => 0 };
    // a button bound to BOTH Holster and Wheel (default LB): tap (< HoldMs) = holster, hold = the wheel. Without the
    // wheel feature it is a plain holster button.
    let shared = PADG_MAP[C_HOLSTER] & PADG_MAP[C_WHEEL];
    let mut wheel_held = c & PG_WHEEL != 0;
    if shared != 0 && WW_ON.load(SeqCst) != 0 {
        let down = w & shared != 0;
        c &= !(PG_HOLSTER | PG_WHEEL);
        if w & (PADG_MAP[C_HOLSTER] & !shared) != 0 { c |= PG_HOLSTER; }   // other holster buttons work as before
        wheel_held = w & (PADG_MAP[C_WHEEL] & !shared) != 0;
        if down {
            if SH_DOWN_AT == 0 { SH_DOWN_AT = now_t | 1; }
            if now_t.wrapping_sub(SH_DOWN_AT) as i32 >= PADG_HOLD_MS as i32 { wheel_held = true; SH_WHEEL = true; }   // signed (see VIEW_DOWN_AT)
        } else if SH_DOWN_AT != 0 {
            if !SH_WHEEL { c |= PG_HOLSTER; }                         // a tap: holster (the tap logic posts it)
            SH_DOWN_AT = 0; SH_WHEEL = false;
        }
    }
    let prev = PADG_HELD;
    let post = match &NAV { Some(nv) => nv.post.unwrap(), None => return };
    let key = |scan: u16, vk: usize, down: bool| {
        let lp = 1 | ((scan as isize) << 16) | if down { 0 } else { 3 << 30 } | PAD_TAG;
        post(h, if down { 0x0100 } else { 0x0101 }, vk, lp);
    };
    let held_keys: [(u32, usize, usize); 6] = [(PG_FWD, FWD, 0x57), (PG_BACK, BACK, 0x53), (PG_LEFT, LEFT, 0x41),
        (PG_RIGHT, RIGHT, 0x44), (PG_RUN, RUN, 0x10), (PG_SNEAK, SNEAK, 0x20)];
    for (bit, idx, vk) in held_keys.iter() {
        if c & bit != 0 && prev & bit == 0 { key(SCAN[*idx], *vk, true); }
        if c & bit == 0 && prev & bit != 0 { key(SCAN[*idx], *vk, false); }
    }
    // taps: press on the button's edge, release TAP_MS later (tap_ups)
    tap_ups(h, post, false);
    for (bit, scan, vk) in taps().iter() {
        if c & bit != 0 && prev & bit == 0 && PADG_TAP_UP & bit == 0 {
            key(*scan, *vk, true); PADG_TAPS.fetch_add(1, SeqCst);
            PADG_TAP_UP |= bit; PADG_TAP_AT = match TICKS { Some(t) => t(), None => 0 };
        }
    }
    // Start = Esc as a HELD press (load_lock.rs lk_press: down, up once the game pumped it, and Esc reads down to the
    // game's GetAsyncKeyState polls meanwhile). The pause menu polls Esc: a posted Esc (tagged or not) never opened it
    // (owner 2026-12-16 "the pause button with the controller doesn't work"; test_pad_mission)
    if c & PG_ESC != 0 && prev & PG_ESC == 0 { crate::load_lock::lk_press(h, 0x1b, 0x01); }
    // Drag / Take clothes: the mod's keyboard keys, UNtagged (keys.rs / window.rs take them like a key press)
    for (bit, vk) in [(PG_DRAG, DRAG_KEY.load(SeqCst)), (PG_TAKE, TAKE_KEY.load(SeqCst)), (PG_RESTART, RS_KEY.load(SeqCst))] {
        if vk == 0 || vk > 0xff { continue; }
        if c & bit != 0 && prev & bit == 0 { post(h, 0x0100, vk, 1); }
        if c & bit == 0 && prev & bit != 0 { post(h, 0x0101, vk, 1 | (3 << 30)); }
    }
    if c & PG_FIRE != 0 && prev & PG_FIRE == 0 {
        post(h, 0x0201, 1, click_lparam(match &NAV { Some(nv) => nv, None => return }, h, 0.0, 0.0));
        if PADG_RUMBLE { if let Some(t) = TICKS { rumble_start(t()); } }
    }
    if c & PG_FIRE == 0 && prev & PG_FIRE != 0 {
        post(h, 0x0202, 0, click_lparam(match &NAV { Some(nv) => nv, None => return }, h, 0.0, 0.0));
    }
    // Crouch (the mod's CrouchKey, crouch.rs) and lean (Hitman.cfg keys): held while the button is held
    let ck = CROUCH_KEY.load(SeqCst);
    if ck != 0 && ck <= 0xff {
        if c & PG_CROUCH != 0 && prev & PG_CROUCH == 0 { post(h, 0x0100, ck, 1); }
        if c & PG_CROUCH == 0 && prev & PG_CROUCH != 0 { post(h, 0x0101, ck, 1 | (3 << 30)); }
    }
    // lean: lean.rs's Lean_Left / Lean_Right actions (re-weapons: they hold the player's own lean key and move the
    // first-person eye); with the lean feature off they refuse, and the Hitman.cfg key goes straight to the game
    for (i, (bit, idx, vk)) in [(PG_LEANL, LEANL, 0x51usize), (PG_LEANR, LEANR, 0x45usize)].iter().enumerate() {
        if c & bit != 0 && prev & bit == 0 && !lean_action(i, true) { key(SCAN[*idx], *vk, true); }
        if c & bit == 0 && prev & bit != 0 && !lean_action(i, false) { key(SCAN[*idx], *vk, false); }
    }
    // D-pad up / down: one mouse-wheel notch per press (the open context menu steps; else the item list - items.rs)
    for (bit, delta) in [(PG_MUP, 120isize), (PG_MDOWN, -120isize)] {
        if c & bit != 0 && prev & bit == 0 { post(h, 0x020A, ((delta as usize) & 0xffff) << 16, 0); }
    }
    // LB / RB: one item step per press, through the mouse-wheel item stepping (items.rs)
    for (bit, d) in [(PG_PREV, -1isize), (PG_NEXT, 1isize)] {
        if c & bit != 0 && prev & bit == 0 && WHEEL_ON.load(SeqCst) != 0 {
            W_HWND.store(h, SeqCst);
            if let Some(t) = TICKS { W_LAST.store(t() as usize, SeqCst); }
            W_PEND.fetch_add(d, SeqCst);
        }
    }
    // the camera (owner 2026-12-16): View tap = next zoom / first person, View held 400 ms = unlocked camera on / off,
    // CameraSide = the next side. Posted to the game thread (camera.rs cam_pad, through pad_message), like a key.
    let cam = |op: usize| { post(h, WM_PAD, PAD_CAM | op, 0); PADG_CAMS.fetch_add(1, SeqCst); };
    if c & PG_VIEW != 0 {
        if VIEW_DOWN_AT == 0 { VIEW_DOWN_AT = now_t | 1; VIEW_HELD = false; }
        // signed: VIEW_DOWN_AT is now | 1, one ms AHEAD of an even now (unsigned, that read as a 49-day hold)
        if !VIEW_HELD && now_t.wrapping_sub(VIEW_DOWN_AT) as i32 >= CAM_HOLD_MS as i32 { VIEW_HELD = true; cam(CAM_UNLOCK); }
    } else if VIEW_DOWN_AT != 0 {
        if !VIEW_HELD { cam(CAM_CYCLE); }
        VIEW_DOWN_AT = 0; VIEW_HELD = false;
    }
    if c & PG_CAMSIDE != 0 && prev & PG_CAMSIDE == 0 { cam(CAM_SIDE); }
    PADG_HELD = c;
    // weapon wheel (wheel.rs): held = the ring; while it is up the right stick points instead of turning 47
    if WW_ON.load(SeqCst) != 0 {
        if let Some(t) = TICKS { ww_input(h, wheel_held, PAD_RX, PAD_RY, t()); }
        if ww_active() { return; }
    }
    // right stick -> the engine's mouse accumulators (what mouse movement adds to)
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37e8) { return; }
    let speed = ((si + 0x37dd) as *const f64).read_unaligned() as f32;   // the menu's mouse speed (0.32 at 4)
    let (dx, dy) = look_counts(PAD_RX, PAD_RY, now_t, speed);
    if dx != 0.0 || dy != 0.0 {
        let (fx, fy) = ((si + 0xa95) as *mut f32, (si + 0xa99) as *mut f32);
        fx.write_unaligned(fx.read_unaligned() + dx);
        fy.write_unaligned(fy.read_unaligned() - dy);
    }
}

// ---------------------------------------------------------------- sticks (owner, playtest 032: "the dead zones for the
// controller sticks are really not working ... serious sensitivity with the camera y-axis")
// Before: the dead zone was per axis, and the right stick's look curve was (sign * a) * a with a = (|v| - dead) / range
// computed for BOTH axes as soon as EITHER was past the dead zone - an axis resting inside it gave a NEGATIVE a, and
// a * a is positive whatever the sign: turning left / right also pitched the view (the 0 axis alone: 0.104 x LookSpeed
// counts per tick = ~42 deg/s of first-person pitch at LookSpeed 50) and looking up / down also turned. And X and Y are
// different units: 47's turn is counts x mouse speed (sysinterface +0x37dd, 0.32 at the menu's 4) x 0.1 deg (camera.rs
// FP_TURN note: 0.032 deg per count), the first-person pitch PitchSpeed / 100 deg per count (first_person.rs PITCH_K,
// 0.08): the same counts pitched 2.5x faster than they turned. And the counts were per worker tick, not per second.
// Now: one radial dead zone, the rest rescaled to 0..1 and squared (fine aim near the centre), then degrees per second
// ([Controller] LookTurnDps / LookPitchDps at full deflection, x LookSpeed / 50) over the real time since the last tick,
// turned into counts per axis with that axis's own scale.
pub(crate) static mut PADG_TURN_DPS: f32 = 160.0;     // ini LookTurnDps: left / right at full deflection, LookSpeed 50
pub(crate) static mut PADG_PITCH_DPS: f32 = 125.0;    // ini LookPitchDps: up / down (first person; ~0.78 of the turn, like
                                                     // the Contracts / Hitman 2 community pad ports)
pub(crate) static mut PADG_RDEAD: i32 = 9830;         // ini RightDeadZone: 0.3 of full, Blood Money's own pad dead zone
pub(crate) static mut PADG_CURVE: bool = true;        // ini LookCurve: 2 = squared response (default), 1 = linear
static mut LOOK_AT: u32 = 0;                           // tick of the last look step (0 = none yet)
pub(crate) fn stick_len(x: i32, y: i32) -> f32 { crate::first_person::sqrt_f((x as f32) * (x as f32) + (y as f32) * (y as f32)) }
/// A stick past a RADIAL dead zone: (x, y) scaled so the length runs 0..1 from the dead zone's edge to full (and is
/// squared when `curve`); (0, 0) inside it.
pub(crate) fn stick_vec(x: i32, y: i32, dead: i32, curve: bool) -> (f32, f32) {
    let m = stick_len(x, y);
    let dead = dead.clamp(0, 30000) as f32;
    if m <= dead || m <= 0.0 { return (0.0, 0.0); }
    let mut a = (m - dead) / (32767.0 - dead);
    if a > 1.0 { a = 1.0; }
    if curve { a *= a; }
    (x as f32 * a / m, y as f32 * a / m)
}
/// The left stick as movement keys: nothing inside the radial dead zone, else the 8-way direction it points (a key per
/// axis whose share of the push is over sin 22.5 deg).
pub(crate) fn stick_dirs(x: i32, y: i32, dead: i32) -> u32 {
    let m = stick_len(x, y);
    if m <= dead.clamp(0, 30000) as f32 || m <= 0.0 { return 0; }
    let k = 0.3827 * m;
    let mut c = 0;
    if y as f32 > k { c |= PG_FWD; } else if (y as f32) < -k { c |= PG_BACK; }
    if (x as f32) < -k { c |= PG_LEFT; } else if x as f32 > k { c |= PG_RIGHT; }
    c
}
/// Right stick -> (x counts, y counts) to add to the mouse accumulators this tick (y: + = stick up).
pub(crate) unsafe fn look_counts(rx: i32, ry: i32, now: u32, speed: f32) -> (f32, f32) {
    let dt = if LOOK_AT == 0 || now == 0 { 10 } else { now.wrapping_sub(LOOK_AT).min(50) };   // ms; a stall never jumps the view
    LOOK_AT = now | 1;
    let (vx, vy) = stick_vec(rx, ry, PADG_RDEAD, PADG_CURVE);
    if vx == 0.0 && vy == 0.0 { return (0.0, 0.0); }
    let k = PADG_LOOK / 50.0 * dt as f32 / 1000.0;                 // LookSpeed 50 = the rates as given
    let deg_x = if speed > 0.001 { speed * 0.1 } else { 0.032 };   // deg per x count (47's turn)
    let deg_y = if crate::first_person::PITCH_K > 0.001 { crate::first_person::PITCH_K } else { 0.08 };
    (vx * PADG_TURN_DPS * k / deg_x, vy * PADG_PITCH_DPS * k / deg_y)
}
/// Test export: the look rate for a stick (rx, ry) at mouse speed 0.32, whole degrees per second (signed 16 bits each:
/// low = turn, high = pitch). Pure maths: game state untouched.
#[no_mangle]
pub extern "system" fn c47menu_pad_look(rx: i32, ry: i32) -> u32 {
    unsafe {
        let save = LOOK_AT; LOOK_AT = 0;
        let (cx, cy) = look_counts(rx, ry, 0, 0.32);              // 10 ms
        LOOK_AT = save;
        let degx = cx * 0.032 * 100.0; let degy = cy * crate::first_person::PITCH_K * 100.0;   // per second
        ((degx as i32 as i16 as u16) as u32) | (((degy as i32 as i16 as u16) as u32) << 16)
    }
}
/// Test export: the left stick's movement keys for (lx, ly) (PG_FWD 1, BACK 2, LEFT 4, RIGHT 8, RUN 0x10).
#[no_mangle]
pub extern "system" fn c47menu_pad_dirs(lx: i32, ly: i32) -> u32 {
    unsafe {
        let c = stick_dirs(lx, ly, PAD_DEAD);
        c | if c != 0 && PADG_RUN_AT > 0 && stick_len(lx, ly) > PADG_RUN_AT as f32 { PG_RUN } else { 0 }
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

/// WM_PAD wParam flag: a camera operation (low byte, camera.rs cam_pad) instead of a menu action.
pub(crate) const PAD_CAM: usize = 0x400;
const CAM_HOLD_MS: u32 = 400;                         // View held this long = unlocked camera (a tap is shorter)
pub(crate) const CAM_CYCLE: usize = 0; pub(crate) const CAM_UNLOCK: usize = 1; pub(crate) const CAM_SIDE: usize = 2;
static mut VIEW_DOWN_AT: u32 = 0;                    // the View (camera) button went down (0 = up)
static mut VIEW_HELD: bool = false;                  // ... and was held long enough: unlock toggled, no zoom on release
static PADG_CAMS: AtomicUsize = AtomicUsize::new(0);
/// Test export: camera operations posted by the pad (View tap / hold, CameraSide).
#[no_mangle]
pub extern "system" fn c47menu_padcam() -> usize { PADG_CAMS.load(SeqCst) }
static mut SH_DOWN_AT: u32 = 0;                      // the shared Holster / Wheel button went down (0 = up)
static mut SH_WHEEL: bool = false;                   // ... and has opened the wheel (no holster on release)
/// Menu / laptop came up (or the pad went away): let go of every held game key.
pub(crate) unsafe fn padg_release(h: usize) {
    if PADG_HELD == 0 && PADG_TAP_UP == 0 { return; }
    let post = match &NAV { Some(nv) => nv.post.unwrap(), None => { PADG_HELD = 0; PADG_TAP_UP = 0; return } };
    tap_ups(h, post, true);
    let held_keys: [(u32, usize, usize); 6] = [(PG_FWD, FWD, 0x57), (PG_BACK, BACK, 0x53), (PG_LEFT, LEFT, 0x41),
        (PG_RIGHT, RIGHT, 0x44), (PG_RUN, RUN, 0x10), (PG_SNEAK, SNEAK, 0x20)];
    for (bit, idx, vk) in held_keys.iter() {
        if PADG_HELD & bit != 0 { post(h, 0x0101, *vk, 1 | ((SCAN[*idx] as isize) << 16) | (3 << 30) | PAD_TAG); }
    }
    if PADG_HELD & PG_FIRE != 0 {
        if let Some(nv) = &NAV { post(h, 0x0202, 0, click_lparam(nv, h, 0.0, 0.0)); }
    }
    for (bit, vk) in [(PG_DRAG, DRAG_KEY.load(SeqCst)), (PG_TAKE, TAKE_KEY.load(SeqCst)), (PG_RESTART, RS_KEY.load(SeqCst)),
                      (PG_CROUCH, CROUCH_KEY.load(SeqCst))] {
        if PADG_HELD & bit != 0 && vk != 0 && vk <= 0xff { post(h, 0x0101, vk, 1 | (3 << 30)); }
    }
    lean_release();                                  // lean.rs: let go of a held Lean_Left / Lean_Right
    for (bit, idx, vk) in [(PG_LEANL, LEANL, 0x51usize), (PG_LEANR, LEANR, 0x45usize)] {
        if PADG_HELD & bit != 0 { post(h, 0x0101, vk, 1 | ((SCAN[idx] as isize) << 16) | (3 << 30) | PAD_TAG); }
    }
    VIEW_DOWN_AT = 0; VIEW_HELD = false;
    PADG_HELD = 0;
}
