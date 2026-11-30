//! c47menu: the game-window hook: every key / mouse message (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

pub(crate) unsafe extern "system" fn menu_proc(h: usize, msg: u32, wp: usize, lp: isize) -> isize {
    if msg == 0x0100 && lp & (1 << 30) == 0 {
        if (lp >> 16) & 0xff == 0x29 { CONSOLE.fetch_xor(1, SeqCst); }
        else if wp == 0x1B && CONSOLE.load(SeqCst) == 1 {
            CONSOLE.store(0, SeqCst);
            return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp);
        }
    }
    if (msg == 0x0100 || msg == 0x0101) && CONSOLE.load(SeqCst) == 1 {
        return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp);
    }
    if msg == 0x0200 && FP_ON.load(SeqCst) == 2 {          // mouse move in first person: let the game take it,
        let r = (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp);   // then update the pitch at once
        pitch_tick();                                      // (game thread: always current for the next frame)
        return r;
    }
    let rk = RS_KEY.load(SeqCst);
    if msg == 0x0100 && rk != 0 && wp == rk && lp & (1 << 30) == 0 && RS_STATE.load(SeqCst) == 0 {   // F9: restart
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if !menu && !laptop_up() {
            if let Some(t) = TICKS {
                let now = t();
                let armed = RS_ARMED.load(SeqCst);
                if armed != 0 && now.wrapping_sub(armed as u32) < 2500 {
                    RS_ARMED.store(0, SeqCst);
                    if rs_kill() {
                        toast(TOAST_RS_GO);
                        RS_HWND.store(h, SeqCst); RS_AT.store(now.wrapping_add(2500) as usize, SeqCst);
                        RS_UNTIL.store(now.wrapping_add(60_000) as usize, SeqCst); RS_STATE.store(1, SeqCst);
                    }
                } else { RS_ARMED.store(now as usize | 1, SeqCst); toast(TOAST_RS_ARM); }
            }
            return 0;
        }
    }
    if msg == 0x0100 && wp == 0x56 && lp & (1 << 30) == 0 && FP_READY.load(SeqCst) == 1 {   // V: next view
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => false };
        if !menu {
            let cur = FP_ON.load(SeqCst);
            let next = match cur { 0 => if SHOULDER { 1 } else { 2 }, 1 => 2, _ => 0 };
            fp_set(next); toast(TOAST_VIEW0 + next); return 0;
        }
    }
    if FF_ON.load(SeqCst) == 1 {                                     // fast forward key (held)
        if msg == 0x0008 || (msg == 0x001C && wp == 0) { ff_set(false); }   // WM_KILLFOCUS / deactivated
        if (msg == 0x0100 || msg == 0x0101) && wp == FF_KEY.load(SeqCst) && CONSOLE.load(SeqCst) == 0 {
            if msg == 0x0101 { ff_set(false); return 0; }
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if menu || laptop_up() { ff_set(false); }
            else if lp & (1 << 30) == 0 { ff_set(true); }
            return 0;
        }
    }
    if msg == 0x020A && WHEEL_ON.load(SeqCst) == 1 && CONSOLE.load(SeqCst) == 0 {   // mouse wheel: cycle items
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if !menu && !laptop_up() && QI_SLOT.load(SeqCst) == 0 {
            let delta = ((wp >> 16) & 0xffff) as u16 as i16;
            if delta != 0 {
                W_HWND.store(h, SeqCst);
                if let Some(t) = TICKS { W_LAST.store(t() as usize, SeqCst); }
                W_PEND.fetch_add(if delta < 0 { 1 } else { -1 }, SeqCst);
                return 0;
            }
        }
    }
    if (msg == 0x0100 || msg == 0x0101) && QI_READY.load(SeqCst) == 1 {    // quick item keys (never reach the game)
        if let Some(slot) = (0..QI_SLOTS).find(|&i| QI_KEY[i] != 0 && QI_KEY[i] == wp) {
            if msg == 0x0101 { return 0; }
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if menu || laptop_up() { return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp); }
            if lp & (1 << 30) == 0 && QI_SLOT.load(SeqCst) == 0 && W_STATE.load(SeqCst) == 0 && W_PEND.load(SeqCst) == 0 {
                QI_HWND.store(h, SeqCst); QI_PHASE.store(0, SeqCst);
                if let Some(t) = TICKS { QI_AT.store(t() as usize, SeqCst); }
                QI_SLOT.store(slot + 1, SeqCst);
            }
            return 0;
        }
    }
    if NAV.is_some() && NAV_LOOKUP_ONLY.load(SeqCst) == 0 && (msg == 0x0100 || msg == 0x0101) {
        let dir = match wp { 0x25 => Some((-1.0, 0.0)), 0x26 => Some((0.0, -1.0)), 0x27 => Some((1.0, 0.0)),
                             0x28 => Some((0.0, 1.0)), _ => None };
        if let Some((dx, dy)) = dir {
            if msg == 0x0100 { if nav_step(h, dx, dy, lp & (1 << 30) != 0) { return 0; } }
            else if SLIDE_ROOT.load(SeqCst) != 0 {
                if let Some(t) = TICKS { SLIDE_UP_AT.store(t().wrapping_add(60) as usize, SeqCst); }
                return 0;
            }
            else { nav_settle(); }
        }
        if wp == 0x0D {
            if msg == 0x0100 && lp & (1 << 30) == 0 && nav_click(h) { EAT_ENTER_UP.store(1, SeqCst); return 0; }
            if msg == 0x0101 && EAT_ENTER_UP.swap(0, SeqCst) != 0 {
                if let Some(nv) = &NAV { (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize); }
                return 0;
            }
        }
    }
    if (msg == 0x0100 || msg == 0x0101) && laptop_up() {         // WM_KEYDOWN / WM_KEYUP
        if wp == 0x1B {                                          // Esc: the power button
            if msg == 0x0100 && lp & (1 << 30) == 0 { *DATA.add(1) = 1; }
            return 0;
        }
        if wp == 0x08 {                                          // Backspace: the game's back key (Esc, scan 0x01)
            let lp2 = (lp & !0x01FF_0000) | (0x01 << 16);
            return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, 0x1B, lp2);
        }
    }
    (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp)
}

pub(crate) struct Win {
    pub(crate) enum_windows: FnEnumWindows, pub(crate) thread_pid: FnGetWindowThreadProcessId, pub(crate) class_name: FnGetClassNameA,
    pub(crate) set_long: FnSetWindowLongA, pub(crate) get_long: FnGetWindowLongA, pub(crate) call_proc: FnCallWindowProcA, pub(crate) is_window: FnIsWindow,
    pub(crate) pid: FnGetCurrentProcessId,
}

pub(crate) unsafe fn win_api(k: *const u8) -> Option<Win> {
    let ll = export(k, b"LoadLibraryA"); let gpid = export(k, b"GetCurrentProcessId");
    if ll == 0 || gpid == 0 { return None; }
    let load: FnLoadLibraryA = core::mem::transmute(ll);
    let user = load(b"user32.dll\0".as_ptr());
    let u = |n: &[u8]| export(user, n);
    let fs = [u(b"EnumWindows"), u(b"GetWindowThreadProcessId"), u(b"GetClassNameA"), u(b"SetWindowLongA"),
              u(b"GetWindowLongA"), u(b"CallWindowProcA"), u(b"IsWindow")];
    if !fs.iter().all(|&a| a != 0) { return None; }
    Some(Win { enum_windows: core::mem::transmute(fs[0]), thread_pid: core::mem::transmute(fs[1]),
               class_name: core::mem::transmute(fs[2]), set_long: core::mem::transmute(fs[3]),
               get_long: core::mem::transmute(fs[4]), call_proc: core::mem::transmute(fs[5]),
               is_window: core::mem::transmute(fs[6]), pid: core::mem::transmute(gpid) })
}

/// Subclass the game window once it exists (and again if it is recreated). Returns true while hooked.
pub(crate) unsafe fn hook_window(w: &Win, hooked: &mut usize) -> bool {
    if *hooked != 0 && (w.is_window)(*hooked) != 0 { return true; }
    FIND_PID = (w.pid)(); FIND_TP = Some(w.thread_pid); FIND_CN = Some(w.class_name); CALL_PROC = Some(w.call_proc);
    FOUND.store(0, SeqCst);
    (w.enum_windows)(find_cb, 0);
    let h = FOUND.load(SeqCst);
    if h == 0 { *hooked = 0; return false; }
    let cur = (w.get_long)(h, -4);                                  // GWL_WNDPROC
    if cur == 0 { return false; }
    OLD_PROC.store(cur, SeqCst);                                     // before the switch: no message sees 0
    let old = (w.set_long)(h, -4, menu_proc as usize as isize);
    if old == 0 { return false; }
    OLD_PROC.store(old, SeqCst);
    *hooked = h;
    true
}
