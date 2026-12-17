//! c47menu: a brief focus loss (a screenshot tool) does not pause the game.
//!
//! Playtest 006: "a Windows screenshot (Win+Shift+S / PrtScn) shows the pause menu" - the screenshot overlay takes the
//! foreground, the game window gets its deactivation messages and the game opens its menu. Here the game's window
//! procedure does not see WM_ACTIVATEAPP(0) / WM_ACTIVATE(WA_INACTIVE) / WM_KILLFOCUS at once (the mod's own key
//! releases on a focus loss still run first, window.rs): they are held. If the game is back in front within
//! FocusGraceMs (default 1500), they are dropped, and so is the matching activation (the game never knew). While a
//! screenshot tool is in front (Snipping Tool / its overlay, ShareX, Greenshot, Lightshot) they wait up to 60 s;
//! otherwise the worker hands them to the game after the grace time, as before. [Menu] FocusGraceMs=0 = off.
//!
//! Playtest 013 ("Windows key / Alt-Tab: I can't regain control of my mouse"), focus_log.txt: every time the game was
//! told it lost the focus (the held messages delivered after the grace time, or straight away), the window was
//! activated AGAIN inside its own thread while the other program stayed in front - WM_ACTIVATEAPP(1, lParam 0),
//! WM_WINDOWPOSCHANGED with WS_EX_TOPMOST set, WM_ACTIVATE(1), WM_SETFOCUS, all with fg_is_game=NO (a background,
//! thread-local activation: Windows also raises the window to the top of the z-order). RenderOpenGL's window procedure
//! (0xfb9a050) runs its activate handler (vtable +0x1a0 = 0xfb99de0) on WM_ACTIVATEAPP(1) and WM_SETFOCUS: SetFocus,
//! the clip flag on (+299, ClipCursor through vtable +0x58) and SetCursor(NULL) - the pointer vanished, and its
//! WM_SETCURSOR handler (vtable +0x19c, 0xfb99ea0) returns TRUE without setting one in fullscreen, so it stayed
//! invisible over the game window, which covered the monitor above the program the player switched to. Now:
//! activation messages that arrive while a window of another process is in front are not given to the game (it stays
//! "inactive", the pointer and clip stay free); the worker hands it the activation (WM_ACTIVATEAPP / WM_ACTIVATE /
//! WM_SETFOCUS) once the game really is in front (a click on it brings only WM_NCACTIVATE(1): the window was already
//! its thread's active one). While away, WM_SETCURSOR over the game shows the normal arrow. The z-order / topmost half
//! is c47gfx focus.rs (keep_behind).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) const WM_FH: u32 = 0x8000 + 0x0c4a;                     // WM_APP + x: deliver the held deactivation
const MAX_HOLD_MS: u32 = 60_000;
const RETURN_MS: u32 = 500;                                         // activation messages after a drop: swallowed this long

pub(crate) static FH_GRACE: AtomicUsize = AtomicUsize::new(0);
static FH_STATE: AtomicUsize = AtomicUsize::new(0);                 // 0 idle, 1 holding, 2 delivering (worker posted)
static FH_AT: AtomicUsize = AtomicUsize::new(0);                    // GetTickCount of the first held message
static FH_RET_AT: AtomicUsize = AtomicUsize::new(0);                // a drop: swallow activations until then (| 1)
static FH_N: AtomicUsize = AtomicUsize::new(0);
static mut FH_MSG: [(u32, usize, isize); 4] = [(0, 0, 0); 4];
static FH_HELD: AtomicUsize = AtomicUsize::new(0);                  // test counters: held | dropped << 8 | delivered << 16
static FH_SEEN: AtomicUsize = AtomicUsize::new(0);                  // the game HAS been told it lost the focus (playtest 007)
static FH_PASS: AtomicUsize = AtomicUsize::new(0);                  // test counters: nested deactivations passed | activations passed << 8
static FH_SHOT: AtomicUsize = AtomicUsize::new(0);                  // a screenshot tool was seen in front (test / debug)
pub(crate) const WM_FH_ACT: u32 = 0x8000 + 0x0c4b;                  // WM_APP + x: the game is in front again - hand it the activation
static BG_PEND: AtomicUsize = AtomicUsize::new(0);                  // an activation was kept from the game while it was behind (owed)
static BG_SWALLOWED: AtomicUsize = AtomicUsize::new(0);             // test counters: background activations kept | handed over << 8 | arrows << 16
static FIX_CUR: AtomicUsize = AtomicUsize::new(0);                  // the arrow may be showing over the game: hide it on the next WM_SETCURSOR in front
static FIX_N: AtomicUsize = AtomicUsize::new(0);                    // test counter: pointers hidden again on return
static BG_FORCE: AtomicUsize = AtomicUsize::new(0);                 // 0 ask Windows, 1 in front, 2 behind (C47GFX_ASSUME_FOCUS=1 -> 1; test export)
type FnLoadCursorA = unsafe extern "system" fn(usize, usize) -> usize;
type FnSetCursor = unsafe extern "system" fn(usize) -> usize;
type FnGetEnvA = unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32;
static mut CUR: Option<(FnLoadCursorA, FnSetCursor)> = None;

type FnGetFg = unsafe extern "system" fn() -> usize;
type FnThreadPid = unsafe extern "system" fn(usize, *mut u32) -> u32;
type FnPid = unsafe extern "system" fn() -> u32;
type FnOpenProcess = unsafe extern "system" fn(u32, i32, u32) -> usize;
type FnQueryName = unsafe extern "system" fn(usize, u32, *mut u8, *mut u32) -> i32;
type FnClose = unsafe extern "system" fn(usize) -> i32;
static mut API: Option<(FnGetFg, FnThreadPid, FnPid, FnOpenProcess, FnQueryName, FnClose)> = None;
static mut POST: Option<FnPostMessageA> = None;
static mut LAST_FG: usize = 0;
static mut LAST_FG_SHOT: bool = false;

pub(crate) unsafe fn fh_init(grace: u32) {
    let (u, k) = (module(b"user32.dll"), module(b"kernel32.dll"));
    let f = [export(u, b"GetForegroundWindow"), export(u, b"GetWindowThreadProcessId"), export(k, b"GetCurrentProcessId"),
             export(k, b"OpenProcess"), export(k, b"QueryFullProcessImageNameA"), export(k, b"CloseHandle"), export(u, b"PostMessageA")];
    if f.iter().any(|&a| a == 0) { return; }
    API = Some((core::mem::transmute(f[0]), core::mem::transmute(f[1]), core::mem::transmute(f[2]),
                core::mem::transmute(f[3]), core::mem::transmute(f[4]), core::mem::transmute(f[5])));
    POST = Some(core::mem::transmute(f[6]));
    let (lc, sc) = (export(u, b"LoadCursorA"), export(u, b"SetCursor"));
    if lc != 0 && sc != 0 { CUR = Some((core::mem::transmute(lc), core::mem::transmute(sc))); }
    // test games run on a hidden desktop and are never in front: posted test messages must still reach them
    let ge = export(k, b"GetEnvironmentVariableA");
    let mut b = [0u8; 4];
    if ge != 0 && (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_ASSUME_FOCUS\0".as_ptr(), b.as_mut_ptr(), 4) > 0 && b[0] == b'1' {
        BG_FORCE.store(1, SeqCst);
    }
    if grace == 0 { return; }
    FH_GRACE.store(grace.min(MAX_HOLD_MS) as usize, SeqCst);
}

/// Is a window of this process in front? (test-forcible; no API = yes)
unsafe fn bg_front() -> bool {
    match BG_FORCE.load(SeqCst) { 1 => return true, 2 => return false, _ => {} }
    let Some(api) = &*core::ptr::addr_of!(API) else { return true };
    let fg = (api.0)();
    if fg == 0 { return false; }
    let mut pid = 0u32; (api.1)(fg, &mut pid);
    pid == (api.2)()
}

/// Game thread, before the hold logic: activations while another program is in front stay away from the game (playtest
/// 013, see the top of the file); the owed activation is handed over by WM_FH_ACT. Some = handled here.
unsafe fn bg_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if API.is_none() { return None; }
    if msg == WM_FH_ACT {
        if BG_PEND.load(SeqCst) != 0 && bg_front() {
            BG_PEND.store(0, SeqCst);
            FIX_CUR.store(1, SeqCst);
            BG_SWALLOWED.fetch_add(0x100, SeqCst);
            // through the hold rules like real ones (an activation while a deactivation is still held drops both)
            for (m, w) in [(0x001Cu32, 1usize), (0x0006, 1), (0x0007, 0)] {
                if fh_hold(h, m, w, 0).is_none() { (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, m, w, 0); }
            }
        }
        return Some(0);
    }
    if activation(msg, wp) && !bg_front() {
        BG_PEND.store(1, SeqCst);
        BG_SWALLOWED.fetch_add(1, SeqCst);
        return Some(0);
    }
    if msg == 0x0086 && wp != 0 && BG_PEND.load(SeqCst) != 0 {       // WM_NCACTIVATE(1): back in front - the worker would also see it
        if let Some(p) = POST { p(h, WM_FH_ACT, 0, 0); }
        return None;
    }
    if msg == 0x0020 && !bg_front() {                                // WM_SETCURSOR while away: the normal arrow, not the game's none
        if let Some((lc, sc)) = CUR { sc(lc(0, 32512)); BG_SWALLOWED.fetch_add(0x1_0000, SeqCst); FIX_CUR.store(1, SeqCst); return Some(1); }
    }
    // Playtest 031 ("after Alt-Tab my cursor stays visible, stuck in the middle"): the other program's arrow (or ours,
    // set while away) is still the current cursor on return, and the game's WM_SETCURSOR returns TRUE without setting one,
    // so it never went away. Back in front, over the client area, not the cinematic cursor: hide it again, once.
    if msg == 0x0020 && FIX_CUR.load(SeqCst) != 0 && (lp & 0xffff) == 1 && bg_front() && !crate::cursor_aim::ca_active() {
        if let Some((_, sc)) = CUR { FIX_CUR.store(0, SeqCst); FIX_N.fetch_add(1, SeqCst); sc(0); return Some(1); }
    }
    let _ = lp;
    None
}

fn deactivation(msg: u32, wp: usize) -> bool {
    match msg { 0x001C => wp == 0, 0x0006 => wp & 0xffff == 0, 0x0008 => true, _ => false }
}
fn activation(msg: u32, wp: usize) -> bool {
    match msg { 0x001C => wp != 0, 0x0006 => wp & 0xffff != 0, 0x0007 => true, _ => false }
}

/// Game thread, the window hook (last, before the game's own procedure): Some = handled here.
pub(crate) unsafe fn fh_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if let Some(r) = bg_msg(h, msg, wp, lp) { return Some(r); }
    fh_hold(h, msg, wp, lp)
}

unsafe fn fh_hold(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if FH_GRACE.load(SeqCst) == 0 { return None; }
    let now = match TICKS { Some(t) => t(), None => return None };
    if msg == WM_FH {                                               // the worker: the focus stayed away - deliver
        if FH_STATE.swap(0, SeqCst) != 0 {
            let n = FH_N.swap(0, SeqCst).min(4);
            FH_SEEN.store(1, SeqCst);                                 // from here on the game must get the way back, whatever it does meanwhile
            for i in 0..n { let (m, w, l) = (*core::ptr::addr_of!(FH_MSG))[i]; (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, m, w, l); }
            FH_HELD.fetch_add(0x1_0000, SeqCst);
        }
        return Some(0);
    }
    if deactivation(msg, wp) {
        // Playtest 007 (alt-tab: busy cursor, nothing clickable): the game's own handling of the first deactivation (the
        // fullscreen window minimising, the display mode changing) sends more of them from inside it. They were held again,
        // and the real activation on the way back was then dropped as "back in time" - the game never woke up. Once it
        // knows, everything goes straight through.
        if FH_SEEN.load(SeqCst) != 0 { FH_PASS.fetch_add(1, SeqCst); return None; }
        if FH_STATE.load(SeqCst) == 0 { FH_STATE.store(1, SeqCst); FH_AT.store(now as usize, SeqCst); FH_N.store(0, SeqCst); FH_HELD.fetch_add(1, SeqCst); }
        let n = FH_N.load(SeqCst);
        if n < 4 { (*core::ptr::addr_of_mut!(FH_MSG))[n] = (msg, wp, lp); FH_N.store(n + 1, SeqCst); }
        return Some(0);
    }
    if activation(msg, wp) {
        if FH_SEEN.swap(0, SeqCst) != 0 {                           // it was told: it must be told it is back
            FH_STATE.store(0, SeqCst); FH_N.store(0, SeqCst); FH_RET_AT.store(0, SeqCst);
            FH_PASS.fetch_add(0x100, SeqCst);
            return None;
        }
        // (state 2 = the worker has posted the delivery but it has not run yet: the same as holding - drop both)
        if FH_STATE.load(SeqCst) != 0 {                             // back in time: the game never knew
            FH_STATE.store(0, SeqCst); FH_N.store(0, SeqCst);
            FH_RET_AT.store(now.wrapping_add(RETURN_MS) as usize | 1, SeqCst);
            FIX_CUR.store(1, SeqCst);                                 // the other program had the pointer meanwhile
            FH_HELD.fetch_add(0x100, SeqCst);
            return Some(0);
        }
        let r = FH_RET_AT.load(SeqCst);
        if r != 0 && (now.wrapping_sub(r as u32) as i32) < 0 { return Some(0); }
        FH_RET_AT.store(0, SeqCst);
    }
    None
}

/// Is a screenshot tool's window in front? (cached per foreground window)
unsafe fn shot_tool(fg: usize, api: &(FnGetFg, FnThreadPid, FnPid, FnOpenProcess, FnQueryName, FnClose)) -> bool {
    if fg == LAST_FG { return LAST_FG_SHOT; }
    LAST_FG = fg; LAST_FG_SHOT = false;
    let mut pid = 0u32; (api.1)(fg, &mut pid);
    let p = (api.3)(0x1000, 0, pid);                               // PROCESS_QUERY_LIMITED_INFORMATION
    if p == 0 { return false; }
    let mut buf = [0u8; 260]; let mut n = 260u32;
    let ok = (api.4)(p, 0, buf.as_mut_ptr(), &mut n) != 0;
    (api.5)(p);
    if !ok { return false; }
    let name = &buf[..n as usize];
    let base = match name.iter().rposition(|&c| c == b'\\') { Some(i) => &name[i + 1..], None => name };
    let is = |s: &[u8]| base.len() == s.len() && base.iter().zip(s).all(|(a, b)| a.to_ascii_lowercase() == *b);
    LAST_FG_SHOT = is(b"screenclippinghost.exe") || is(b"snippingtool.exe") || is(b"sharex.exe") || is(b"greenshot.exe")
        || is(b"lightshot.exe") || is(b"screensketch.exe");
    if LAST_FG_SHOT { FH_SHOT.fetch_add(1, SeqCst); }
    LAST_FG_SHOT
}

/// Worker, every ~10 ms: deliver the held deactivation once the focus has been away too long.
pub(crate) unsafe fn fh_tick(h: usize, now: u32) {
    if h != 0 && BG_PEND.load(SeqCst) != 0 && bg_front() {           // in front again with an activation owed: hand it over
        if let Some(p) = POST { p(h, WM_FH_ACT, 0, 0); }
    }
    if FH_STATE.load(SeqCst) != 1 || h == 0 { return; }
    let Some(api) = &*core::ptr::addr_of!(API) else { return };
    let away = now.wrapping_sub(FH_AT.load(SeqCst) as u32);
    let fg = (api.0)();
    let mut pid = 0u32; if fg != 0 { (api.1)(fg, &mut pid); }
    if pid == (api.2)() && fg != 0 { return; }                     // ours again: the activation messages settle it
    let wait = if fg != 0 && shot_tool(fg, api) { MAX_HOLD_MS } else { FH_GRACE.load(SeqCst) as u32 };
    if away >= wait {
        FH_STATE.store(2, SeqCst);
        if let Some(p) = POST { p(h, WM_FH, 0, 0); }
    }
}

/// Test export: focus losses held | dropped (back in time) << 8 | delivered << 16 | screenshot tool seen << 24.
#[no_mangle]
pub extern "system" fn c47menu_focus() -> usize {
    (FH_HELD.load(SeqCst) & 0xff_ffff) | (FH_SHOT.load(SeqCst) & 0xff) << 24
}

/// Test export: activations kept from the game while another program was in front | handed over on return << 8 |
/// arrow cursors set while away << 16 | an activation is owed now << 24.
#[no_mangle]
pub extern "system" fn c47menu_focus_bg() -> usize {
    (BG_SWALLOWED.load(SeqCst) & 0xff_ffff) | (BG_PEND.load(SeqCst) & 1) << 24
}
/// Test export: treat the game as in front (1), behind (2) or ask Windows (0) for the background-activation rule.
/// Returns the previous value.
#[no_mangle]
pub extern "system" fn c47menu_focus_bg_force(v: usize) -> usize { BG_FORCE.swap(v, SeqCst) }

/// Test export: deactivations passed straight to the game (it already knew) | activations passed << 8 | the game is
/// told-inactive now << 16.
#[no_mangle]
pub extern "system" fn c47menu_focus_pass() -> usize {
    (FH_PASS.load(SeqCst) & 0xffff) | (FH_SEEN.load(SeqCst) & 1) << 16
}

/// Test export: pointers hidden again on returning to the game (playtest 031) | a hide is owed << 8.
#[no_mangle]
pub extern "system" fn c47menu_focus_cur() -> usize { (FIX_N.load(SeqCst) & 0xff) | (FIX_CUR.load(SeqCst) & 1) << 8 }
