//! c47menu: a brief focus loss (a screenshot tool) does not pause the game.
//!
//! Playtest 006: "a Windows screenshot (Win+Shift+S / PrtScn) shows the pause menu" - the screenshot overlay takes the
//! foreground, the game window gets its deactivation messages and the game opens its menu. Here the game's window
//! procedure does not see WM_ACTIVATEAPP(0) / WM_ACTIVATE(WA_INACTIVE) / WM_KILLFOCUS at once (the mod's own key
//! releases on a focus loss still run first, window.rs): they are held. If the game is back in front within
//! FocusGraceMs (default 1500), they are dropped, and so is the matching activation (the game never knew). While a
//! screenshot tool is in front (Snipping Tool / its overlay, ShareX, Greenshot, Lightshot) they wait up to 60 s;
//! otherwise the worker hands them to the game after the grace time, as before. [Menu] FocusGraceMs=0 = off.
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
static FH_SHOT: AtomicUsize = AtomicUsize::new(0);                  // a screenshot tool was seen in front (test / debug)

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
    if grace == 0 { return; }
    let (u, k) = (module(b"user32.dll"), module(b"kernel32.dll"));
    let f = [export(u, b"GetForegroundWindow"), export(u, b"GetWindowThreadProcessId"), export(k, b"GetCurrentProcessId"),
             export(k, b"OpenProcess"), export(k, b"QueryFullProcessImageNameA"), export(k, b"CloseHandle"), export(u, b"PostMessageA")];
    if f.iter().any(|&a| a == 0) { return; }
    API = Some((core::mem::transmute(f[0]), core::mem::transmute(f[1]), core::mem::transmute(f[2]),
                core::mem::transmute(f[3]), core::mem::transmute(f[4]), core::mem::transmute(f[5])));
    POST = Some(core::mem::transmute(f[6]));
    FH_GRACE.store(grace.min(MAX_HOLD_MS) as usize, SeqCst);
}

fn deactivation(msg: u32, wp: usize) -> bool {
    match msg { 0x001C => wp == 0, 0x0006 => wp & 0xffff == 0, 0x0008 => true, _ => false }
}
fn activation(msg: u32, wp: usize) -> bool {
    match msg { 0x001C => wp != 0, 0x0006 => wp & 0xffff != 0, 0x0007 => true, _ => false }
}

/// Game thread, the window hook (last, before the game's own procedure): Some = handled here.
pub(crate) unsafe fn fh_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if FH_GRACE.load(SeqCst) == 0 { return None; }
    let now = match TICKS { Some(t) => t(), None => return None };
    if msg == WM_FH {                                               // the worker: the focus stayed away - deliver
        if FH_STATE.swap(0, SeqCst) != 0 {
            let n = FH_N.swap(0, SeqCst).min(4);
            for i in 0..n { let (m, w, l) = (*core::ptr::addr_of!(FH_MSG))[i]; (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, m, w, l); }
            FH_HELD.fetch_add(0x1_0000, SeqCst);
        }
        return Some(0);
    }
    if deactivation(msg, wp) {
        if FH_STATE.load(SeqCst) == 0 { FH_STATE.store(1, SeqCst); FH_AT.store(now as usize, SeqCst); FH_N.store(0, SeqCst); FH_HELD.fetch_add(1, SeqCst); }
        let n = FH_N.load(SeqCst);
        if n < 4 { (*core::ptr::addr_of_mut!(FH_MSG))[n] = (msg, wp, lp); FH_N.store(n + 1, SeqCst); }
        return Some(0);
    }
    if activation(msg, wp) {
        if FH_STATE.load(SeqCst) == 1 {                             // back in time: the game never knew
            FH_STATE.store(0, SeqCst); FH_N.store(0, SeqCst);
            FH_RET_AT.store(now.wrapping_add(RETURN_MS) as usize | 1, SeqCst);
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
