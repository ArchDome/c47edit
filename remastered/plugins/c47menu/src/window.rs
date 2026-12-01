//! c47menu: the game-window hook: every key / mouse message (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

pub(crate) unsafe extern "system" fn menu_proc(h: usize, msg: u32, wp: usize, lp: isize) -> isize {
    if msg == WM_PAD { pad_message(h, wp); return 0; }          // controller actions (input.rs, posted by the worker)
    if msg == WM_CK { ck_message(wp); return 0; }               // checkpoint replay (checkpoint.rs, from the worker)
    if msg == WM_SV { sv_message(h, wp); return 0; }            // discrete saves (saves.rs, from the worker)
    if sv_key(h, msg, wp, lp) { return 0; }                     // the save / load screen (saves.rs)
    if let Some(r) = dh_msg(h, msg, wp, lp) { return r; }       // mission failed: waiting for Accept (death.rs)
    if let Some(r) = rp_msg(h, msg, wp, lp) { return r; }       // dead, respawn on offer: Accept = Space (respawn.rs)
    if let Some(r) = ng_msg(h, msg, wp, lp) { return r; }       // new-game screen: Tab / click = Permadeath (newgame.rs)
    if (msg == 0x020B || msg == 0x020C) && mouse_turn(h, msg, wp) { return 1; }   // Mouse 4 / 5 turn (mouse_turn.rs)
    if msg == 0x0008 || (msg == 0x001C && wp == 0) { mouse_turn_release(h); hc_reset(); }
    // checkpoint keys (F5 save / F9 load) - in a mission only (no menu pointer, laptop down, console closed)
    if msg == 0x0100 && lp & (1 << 30) == 0 && CONSOLE.load(SeqCst) == 0 {
        let (sk, lk) = (CK_SAVE_KEY.load(SeqCst), CK_LOAD_KEY.load(SeqCst));
        if (sk != 0 && wp == sk) || (lk != 0 && wp == lk) {
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if !menu && !laptop_up() {
                if wp == sk { if ck_save() { toast(TOAST_CK_SAVED); } }
                else if !ck_available() { toast(TOAST_CK_NONE); }
                else if ck_load(h) { toast(TOAST_CK_LOADING); }
                return 0;
            }
        }
    }
    // hold-to-crouch (crouch.rs): key down in a mission engages, key up / focus loss releases
    let ckey = CROUCH_KEY.load(SeqCst);
    if ckey != 0 {
        if msg == 0x0008 || (msg == 0x001C && wp == 0) { crouch_set(false); }      // WM_KILLFOCUS / deactivated
        if (msg == 0x0100 || msg == 0x0101) && wp == ckey && CONSOLE.load(SeqCst) == 0 {
            if msg == 0x0101 { crouch_set(false); }
            else if lp & (1 << 30) == 0 {
                let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
                if !menu && !laptop_up() { crouch_set(true); }
            }
        }
    }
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
    if let Some(r) = keys_msg(h, msg, wp, lp) { return r; }        // B drag / F bullet time (keys.rs)
    if msg == 0x0200 && FP_ON.load(SeqCst) == 2 {          // mouse move in first person: let the game take it,
        let before = fp_mouse_before();                    // (turn speed: camera.rs)
        let r = (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp);   // then update the pitch at once
        fp_mouse_after(before);
        pitch_tick();                                      // (game thread: always current for the next frame)
        return r;
    }
    let rk = RS_KEY.load(SeqCst);
    // F10 (the default since playtest 004) comes as WM_SYSKEYDOWN / WM_SYSKEYUP: its key-up would put the window into
    // menu mode (DefWindowProc SC_KEYMENU - the game loop stalls), so the restart key's key-up never reaches it
    if msg == 0x0105 && rk != 0 && wp == rk { return 0; }
    if (msg == 0x0100 || msg == 0x0104) && rk != 0 && wp == rk && lp & (1 << 30) == 0 && RS_STATE.load(SeqCst) == 0 {   // F10: restart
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
    if msg == 0x0100 && lp & (1 << 30) == 0 && FP_READY.load(SeqCst) == 1 && CONSOLE.load(SeqCst) == 0
        && match &NAV { Some(nv) => pointer(nv).is_none(), None => false } && !laptop_up() && cam_key(wp) { return 0; }   // camera.rs
    if msg == 0x0100 && wp == 0x56 && lp & (1 << 30) == 0 && FP_READY.load(SeqCst) == 1 {   // V: next view
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => false };
        if !menu {
            let cur = FP_ON.load(SeqCst);
            let next = match cur { 0 => if SHOULDER { 1 } else { 2 }, 1 => 2, _ => 0 };
            fp_set(next); if next != 2 { toast(TOAST_VIEW0 + next); } return 0;   // no "First person" text (playtest 005)
        }
    }
    if FF_ON.load(SeqCst) == 1 {                                     // fast forward key (held)
        if msg == 0x0008 || (msg == 0x001C && wp == 0) { ff_set(false); }   // WM_KILLFOCUS / deactivated
        if (msg == 0x0100 || msg == 0x0101) && wp == FF_KEY.load(SeqCst) && CONSOLE.load(SeqCst) == 0 {
            if msg == 0x0101 { ff_set(false); return 0; }
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if menu || laptop_up() { ff_set(false); }
            else if lp & (1 << 30) == 0 && !hc_take(h) { ff_set(true); }   // T at a context menu = take clothes (ctx_hold.rs)
            return 0;
        }
    }
    if msg == 0x020A && CONSOLE.load(SeqCst) == 0 && scope_wheel(((wp >> 16) & 0xffff) as u16 as i16) { return 0; }   // scope zoom (camera.rs)
    if msg == 0x020A && CONSOLE.load(SeqCst) == 0 && map_up() {     // mouse wheel on the laptop map: zoom
        let delta = ((wp >> 16) & 0xffff) as u16 as i16;
        if delta != 0 { map_zoom_step(if delta > 0 { -1 } else { 1 }); }
        return 0;
    }
    if msg == 0x020A && ctx_menu_open() {                            // the context menu steps itself (items.rs)
        return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp);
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
    if (msg == 0x0100 || msg == 0x0101) && HC_ON.load(SeqCst) == 1 && CONSOLE.load(SeqCst) == 0 {   // hold E (ctx_hold.rs)
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if !menu && !laptop_up() && hc_key(h, msg, wp, lp) { return 0; }
    }
    if (msg == 0x0100 || msg == 0x0101) && QI_READY.load(SeqCst) == 1 {    // quick item keys (never reach the game)
        if let Some(slot) = (0..QI_SLOTS).find(|&i| QI_KEY[i] != 0 && QI_KEY[i] == wp) {
            if msg == 0x0101 { return 0; }
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if menu || laptop_up() { return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp); }
            // playtest 005: after a wheel scroll the wheel stays in state 2 (menu open, idle) until the menu closes, and the
            // old test (W_STATE == 0) dropped every number key meanwhile. Idle wheel = hand the open menu to the key.
            if lp & (1 << 30) == 0 && QI_SLOT.load(SeqCst) == 0 && W_STATE.load(SeqCst) == 2 && W_PEND.load(SeqCst) == 0 { wheel_reset(); }
            if lp & (1 << 30) == 0 && QI_SLOT.load(SeqCst) == 0 && W_STATE.load(SeqCst) == 0 && W_PEND.load(SeqCst) == 0 {
                QI_HWND.store(h, SeqCst); QI_PHASE.store(0, SeqCst);
                if let Some(t) = TICKS { QI_AT.store(t() as usize, SeqCst); }
                QI_SLOT.store(slot + 1, SeqCst);
            }
            return 0;
        }
    }
    // menu / laptop keys -> input actions (input.rs): arrows + Enter (MenuKeys), laptop Esc / Backspace (LaptopKeys)
    if (msg == 0x0100 || msg == 0x0101) && key_message(h, msg, wp, lp) { return 0; }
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
