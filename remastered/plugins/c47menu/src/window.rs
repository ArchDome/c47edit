//! c47menu: the game-window hook: every key / mouse message (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

pub(crate) static SHIFT_DOWN: AtomicUsize = AtomicUsize::new(0);
/// [Menu] NoAltBeep (1 = on): Alt + a letter never reaches DefWindowProc's menu keys (sys_menu_msg).
pub(crate) static NO_ALT_BEEP: AtomicUsize = AtomicUsize::new(1);
/// For tests: [0] WM_SYSCHAR swallowed, [1] SC_KEYMENU (with a key) swallowed, [2] SC_KEYMENU passed on (to the game's
/// proc -> DefWindowProc), [3] WM_SYSCHAR passed on, [4] SC_CLOSE passed on, [5] WM_SYSKEYDOWN Enter / F4 passed on
#[no_mangle]
pub static mut c47menu_sysmenu: [u32; 6] = [0; 6];

/// Alt + a letter (Jump / bullet time sit on Left Alt; account 3 in the owner's 042 focus_log, 12:26:18 Alt+S): the
/// message loop's TranslateMessage makes WM_SYSCHAR, DefWindowProc turns it into WM_SYSCOMMAND SC_KEYMENU with the key in
/// lParam, and with no menu bar to match Windows beeps - the owner's "random sounds". Both are swallowed (front end
/// too: the game has no menu anywhere); WM_SYSKEYDOWN goes on as before, so Alt+F4 (SC_CLOSE) and Alt+Enter work;
/// Alt+Space (SC_KEYMENU ' ') still opens the window's system menu.
unsafe fn sys_menu_msg(msg: u32, wp: usize, lp: isize) -> Option<isize> {
    let d = core::ptr::addr_of_mut!(c47menu_sysmenu) as *mut u32;
    let on = NO_ALT_BEEP.load(SeqCst) != 0;
    match msg {
        0x0106 => {                                                      // WM_SYSCHAR
            if on && wp != 0x20 { *d.add(0) += 1; return Some(0); }
            *d.add(3) += 1;
        }
        0x0112 => match wp & 0xfff0 {                                    // WM_SYSCOMMAND
            0xf100 if lp != 0 && lp != 0x20 => {                         // SC_KEYMENU from a key (0 = F10 / Alt alone)
                if on { *d.add(1) += 1; return Some(0); }
                *d.add(2) += 1;
            }
            0xf060 => *d.add(4) += 1,                                    // SC_CLOSE (Alt+F4)
            _ => {}
        },
        0x0104 if wp == 0x0d || wp == 0x73 => *d.add(5) += 1,            // Alt+Enter / Alt+F4 key-downs
        _ => {}
    }
    None
}

/// A key message's VK with Shift / Ctrl / Alt told apart left and right (VK_LSHIFT 0xa0 .. VK_RMENU 0xa5): Alt comes
/// as WM_SYSKEYDOWN with VK_MENU, the right one with the extended bit; right Shift has scan code 0x36.
pub(crate) fn norm_vk(wp: usize, lp: isize) -> usize {
    let ext = lp & (1 << 24) != 0;
    match wp {
        0x10 => if (lp >> 16) & 0xff == 0x36 { 0xa1 } else { 0xa0 },
        0x11 => if ext { 0xa3 } else { 0xa2 },
        0x12 => if ext { 0xa5 } else { 0xa4 },
        _ => wp,
    }
}

/// A screen that takes the next key as a binding or as typed text is up: the Options pages (Mouse & Keyboard with
/// the stock key capture and the mod's rows, Sound, Graphics), the save screen, the new-game screen. The mod's own hot
/// keys (P readout, F7 / F8 grade, the typed cheats) leave their keys alone there (Antigravity 12-25: they were taken
/// first, so P / F7 / F8 / any letter could not be bound).
pub(crate) unsafe fn keys_screen_up() -> bool {
    OP_SCREEN.load(SeqCst) != 0 || crate::saves::sv_up() || crate::newgame::ng_up()
}

/// A key message for a rebindable key: the key itself, or its left / right form (L Alt etc.: the options page stores
/// those, and Alt comes as WM_SYSKEYDOWN - Antigravity review: such a binding showed but never fired).
pub(crate) fn key_hit(bound: usize, msg: u32, wp: usize, lp: isize) -> bool {
    bound != 0 && matches!(msg, 0x0100 | 0x0101 | 0x0104 | 0x0105) && (wp == bound || norm_vk(wp, lp) == bound)
}

pub(crate) unsafe extern "system" fn menu_proc(h: usize, msg: u32, wp: usize, lp: isize) -> isize {
    if let Some(r) = crate::load_lock::lk_msg(h, msg, wp, lp) { return r; }   // a load runs: the player's input waits (load_lock.rs)
    if msg == WM_PAD { pad_message(h, wp); return 0; }          // controller actions (input.rs, posted by the worker)
    if msg == WM_CK { ck_message(wp); return 0; }               // checkpoint replay (checkpoint.rs, from the worker)
    if msg == WM_SV { sv_message(h, wp); return 0; }            // discrete saves (saves.rs, from the worker)
    if let Some(r) = crate::dual_buy::db_msg(h, msg, wp, lp) { return r; }
    if let Some(r) = crate::ammo_fill::af_msg(h, msg, wp, lp) { return r; }   // the shop's [FILL] (ammo_fill.rs)   // the shop's 2x box + its hand-over (dual_buy.rs)
    pt_focus(h, msg, wp, lp);                                   // focus diagnostics: Feedbackocus_log.txt (playtest.rs)
    dev_msg(msg, lp);                                           // last device: keyboard / mouse (pad_game.rs)
    if let Some(r) = sys_menu_msg(msg, wp, lp) { return r; }    // Alt + a letter: no menu-key beep
    // playtest 006: Shift+Esc = the stock key table's "QuitLevel" (HitmanDlc 0xfee5068: VK_ESCAPE+VK_SHIFT) restarted the
    // level. Esc never reaches the game while Shift is held (QuickRestartKey, F11, restarts on purpose).
    if msg == 0x0100 || msg == 0x0104 || msg == 0x0201 { cs_press(); }                  // "Esc to skip" (skip_hint.rs)
    if (msg == 0x0100 && lp & crate::pad_game::PAD_TAG == 0) || msg == 0x0201 { PAD_USED.store(0, SeqCst); }   // keyboard / mouse again
    if let Some(r) = crate::laptop::lsp_msg(msg, wp, lp) { return r; }   // briefing laptop: Space starts, Esc does nothing (laptop.rs LaptopSpace)
    if let Some(r) = caps_msg(h, msg, wp, lp) { return r; }              // Caps Lock = run (caps_run.rs)
    if crate::cheats::ch_msg(msg, wp, lp) { return 0; }                  // typed cheats: letters in the mission's laptop / menus (cheats.rs)
    if CONSOLE.load(SeqCst) == 0 {
        if let Some(nlp) = map_redirect(msg, lp) { return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, nlp); }   // lappage.rs
    }
    if (msg == 0x0100 || msg == 0x0101) && wp == 0x10 { SHIFT_DOWN.store((msg == 0x0100) as usize, SeqCst); }
    if msg == 0x0008 || (msg == 0x001C && wp == 0) {
        SHIFT_DOWN.store(0, SeqCst);
        *(core::ptr::addr_of_mut!(crate::keys::c47menu_keys) as *mut u32).add(3) = 0;   // the held Ctrl (keys.rs)
    }
    if (msg == 0x0100 || msg == 0x0101) && wp == 0x1b && SHIFT_DOWN.load(SeqCst) != 0 { return 0; }
    if pt_msg(h, msg, wp, lp) { return 0; }
    if msg == 0x0100 && lp & (1 << 30) == 0 && CONSOLE.load(SeqCst) == 0 && !keys_screen_up() && crate::modern::grade_key(wp) { return 0; }   // F7 / F8: colour grade (modern.rs)
    if (msg == 0x0100 || msg == 0x0101) && wp != 0 && CONSOLE.load(SeqCst) == 0 && !keys_screen_up() && !module(b"c47gfx.asi").is_null()
        && (wp == crate::modern::GRADE_KEY.load(SeqCst) || wp == crate::modern::GRADE_STR_KEY.load(SeqCst)) { return 0; }   // their repeats and key-ups                          // playtest debug keys: F12 snapshot, Ctrl+Shift+F12 overlay (playtest.rs)
    if crate::perf::po_key(msg, wp, lp) { return 0; }          // P: performance readout (perf.rs)
    if crate::draw_dist::dd_key(msg, wp, lp) { return 0; }     // [ and ]: draw distance (draw_dist.rs)
    if sv_key(h, msg, wp, lp) { return 0; }                     // the save / load screen (saves.rs)
    if let Some(r) = dh_msg(h, msg, wp, lp) { return r; }       // mission failed: waiting for Accept (death.rs)
    if let Some(r) = op_msg(h, msg, wp, lp) { return r; }       // Options screens: the mod's rows (options.rs)
    if let Some(r) = ng_msg(h, msg, wp, lp) { return r; }       // new-game screen: Tab / click = Permadeath (newgame.rs)
    if (msg == 0x020B || msg == 0x020C) && mouse_turn(h, msg, wp) { return 1; }   // Mouse 4 / 5 turn (mouse_turn.rs)
    if msg == 0x0008 || (msg == 0x001C && wp == 0) { mouse_turn_release(h); hc_reset(); tank_release(); crate::throw_any::ta_focus_lost(); crate::coin::co_focus_lost(); }
    // checkpoint keys (F5 save / F9 load) - in a mission only (no menu pointer, laptop down, console closed)
    if msg == 0x0100 && lp & (1 << 30) == 0 && CONSOLE.load(SeqCst) == 0 {
        let (sk, lk) = (CK_SAVE_KEY.load(SeqCst), CK_LOAD_KEY.load(SeqCst));
        if (sk != 0 && wp == sk) || (lk != 0 && wp == lk) {
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if !menu && !laptop_up() {
                if wp == sk { if ck_save() { toast(TOAST_CK_SAVED); } }
                else if !ck_available() { toast(TOAST_CK_NONE); }
                else { ck_load(h); }
                return 0;
            }
        }
    }
    // hold-to-crouch (crouch.rs): key down in a mission engages, key up / focus loss releases
    let ckey = CROUCH_KEY.load(SeqCst);
    if ckey != 0 {
        if msg == 0x0008 || (msg == 0x001C && wp == 0) { if CROUCH_TOGGLE.load(SeqCst) == 0 { crouch_set(false); } }      // WM_KILLFOCUS / deactivated (toggle: stays)
        if (msg == 0x0100 || msg == 0x0101) && wp == ckey && CONSOLE.load(SeqCst) == 0 {
            let tog = CROUCH_TOGGLE.load(SeqCst) != 0;            // CrouchToggle: a press flips crouch, the key-up is ignored
            if msg == 0x0101 { if !tog { crouch_set(false); } }
            else if lp & (1 << 30) == 0 {
                let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
                if tog && CROUCH_ON.load(SeqCst) != 0 { if crouch_stale() { crouch_set(false); crouch_set(true); } else { crouch_set(false); } }
                else if !menu && !laptop_up() { crouch_set(true); }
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
    if let Some(r) = crate::keyhole::kh_msg(h, msg, wp, lp) { return r; }   // keyhole peek: key, mouse look, exit (keyhole.rs)
    if let Some(r) = ca_msg(h, msg, lp) { return r; }          // cinematic mode with a free cursor (cursor_aim.rs)
    if let Some(r) = crate::jump::jp_msg(msg, wp, lp) { return r; }   // Jump key (jump.rs)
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
    if msg == 0x0105 && key_hit(rk, msg, wp, lp) { return 0; }
    if (msg == 0x0100 || msg == 0x0104) && key_hit(rk, msg, wp, lp) && lp & (1 << 30) == 0 && RS_STATE.load(SeqCst) == 0 {   // F10: restart
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if !menu && !laptop_up() {
            if let Some(t) = TICKS {
                let now = t();
                let armed = RS_ARMED.load(SeqCst);
                if armed != 0 && now.wrapping_sub(armed as u32) < 2500 {
                    RS_ARMED.store(0, SeqCst);
                    if crate::restart::ql_start(h, false) { toast(TOAST_RS_GO); }   // the game's own Shift+Esc restart (restart.rs)
                    else if rs_kill() {
                        toast(TOAST_RS_GO);
                        RS_HWND.store(h, SeqCst); RS_AT.store(now.wrapping_add(2500) as usize, SeqCst);
                        RS_UNTIL.store(now.wrapping_add(60_000) as usize, SeqCst); RS_STATE.store(1, SeqCst);
                    }
                } else { RS_ARMED.store(now.max(1) as usize, SeqCst); toast(TOAST_RS_ARM); }
            }
            return 0;
        }
    }
    if msg == 0x0100 && lp & (1 << 30) == 0 && CONSOLE.load(SeqCst) == 0
        && match &NAV { Some(nv) => pointer(nv).is_none(), None => false } && !laptop_up() && (cam_key(h, wp) || hud_key(wp)) { return 0; }   // camera.rs, hud_hide.rs (F4)
    // the camera keys' repeats and key-ups (F1 is also the stock laptop key: none of it may reach the game)
    // (CameraHooks=0: the camera keys are 0, F4 and I stay ours)
    if (msg == 0x0100 || msg == 0x0101) && CONSOLE.load(SeqCst) == 0 && lp & PAD_TAG == 0
        && (msg == 0x0101 || lp & (1 << 30) != 0)
        && [FP_KEY.load(SeqCst), CAM_MODE_KEY.load(SeqCst), CAM_DIST_KEY.load(SeqCst), SHOULDER_KEY.load(SeqCst), INV_KEY.load(SeqCst), CAM_FREE_KEY.load(SeqCst), HUD_KEY.load(SeqCst)].contains(&wp)
        && match &NAV { Some(nv) => pointer(nv).is_none(), None => false } && !laptop_up() { return 0; }
    if let Some(r) = tank_msg(h, msg, lp) { return r; }           // cinematic mode: A / D turn 47 (camera.rs)
    // TakeClothesKey (T) with a context menu under the crosshair = take clothes (ctx_hold.rs); otherwise the key goes
    // on (T is also the fast forward key by default: it then holds fast forward as before)
    let tk = TAKE_KEY.load(SeqCst);
    if key_hit(tk, msg, wp, lp) && CONSOLE.load(SeqCst) == 0 {
        if (msg == 0x0100 || msg == 0x0104) && lp & (1 << 30) == 0 {
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if !menu && !laptop_up() && hc_take(h) { TAKE_EAT_UP.store(1, SeqCst); return 0; }
        }
        if (msg == 0x0101 || msg == 0x0105) && TAKE_EAT_UP.swap(0, SeqCst) != 0 { return 0; }
        if TAKE_EAT_UP.load(SeqCst) != 0 && (msg == 0x0100 || msg == 0x0104) { return 0; }   // its repeats while held
    }
    if FF_ON.load(SeqCst) == 1 {                                     // fast forward key (held)
        if msg == 0x0008 || (msg == 0x001C && wp == 0) { ff_set(false); }   // WM_KILLFOCUS / deactivated
        let ffk = FF_KEY.load(SeqCst);                               // the middle mouse button (4) by default (12-23; was Left Alt)
        if ffk == 0x04 && (msg == 0x0207 || msg == 0x0208) && CONSOLE.load(SeqCst) == 0 {   // WM_MBUTTONDOWN / UP
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if msg == 0x0208 { ff_set(false); return 0; }
            if menu || laptop_up() { ff_set(false); } else { ff_set(true); }
            return 0;
        }
        if matches!(msg, 0x0100 | 0x0101 | 0x0104 | 0x0105) && (wp == ffk || norm_vk(wp, lp) == ffk) && CONSOLE.load(SeqCst) == 0 {
            if msg == 0x0101 || msg == 0x0105 { ff_set(false); return 0; }   // (an Alt key-up never opens the window menu)
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if menu || laptop_up() { ff_set(false); }
            else if lp & (1 << 30) == 0 { ff_set(true); }
            return 0;
        }
    }
    if msg == 0x020A && laptop_up() { map_wheel_diag(); }           // playtest log: a wheel notch on the laptop (laptop.rs)
    if msg == 0x020A && CONSOLE.load(SeqCst) == 0 && map_up() {     // mouse wheel on the laptop map: zoom (before the scope wheel: its game-time
        // "recent" stands still while the laptop pauses the game)
        let delta = ((wp >> 16) & 0xffff) as u16 as i16;
        if delta != 0 { map_zoom_step(if delta > 0 { -1 } else { 1 }); }
        return 0;
    }
    if msg == 0x020A && CONSOLE.load(SeqCst) == 0 && scope_wheel(((wp >> 16) & 0xffff) as u16 as i16) { return 0; }   // scope zoom (camera.rs)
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
    if (msg == 0x0100 || msg == 0x0101) && QI_READY.load(SeqCst) == 1 && CONSOLE.load(SeqCst) == 0 && holster_hit(lp) {
        // the holster key (Q) = the item menu's Holster row, nothing dropped (items.rs holster_init)
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if !menu && !laptop_up() {
            if msg == 0x0100 && lp & (1 << 30) == 0 && QI_SLOT.load(SeqCst) == 0 {
                if W_STATE.load(SeqCst) == 2 && W_PEND.load(SeqCst) == 0 { wheel_reset(); }
                if W_STATE.load(SeqCst) == 0 && W_PEND.load(SeqCst) == 0 && crate::fp_hands::FH_DIRECT {
                    crate::fp_hands::FH_DIRECT_REQ.store(1, SeqCst);       // fp_hands.rs: the engine's Holster, no menu
                } else if W_STATE.load(SeqCst) == 0 && W_PEND.load(SeqCst) == 0 {
                    QI_HWND.store(h, SeqCst); QI_PHASE.store(0, SeqCst);
                    if let Some(t) = TICKS { QI_AT.store(t() as usize, SeqCst); }
                    QI_SLOT.store(QI_HOLSTER + 1, SeqCst);
                }
            }
            return 0;
        }
    }
    if matches!(msg, 0x0100 | 0x0101 | 0x0104 | 0x0105) && QI_READY.load(SeqCst) == 1 {    // quick item keys (never reach the game)
        if let Some(slot) = (0..QI_SLOTS).find(|&i| key_hit(QI_KEY[i], msg, wp, lp)) {
            if msg == 0x0101 || msg == 0x0105 { return 0; }
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
            if menu || laptop_up() { return (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp); }
            // playtest 005: after a wheel scroll the wheel stays in state 2 (menu open, idle) until the menu closes, and the
            // old test (W_STATE == 0) dropped every number key meanwhile. Idle wheel = hand the open menu to the key.
            if lp & (1 << 30) == 0 && QI_SLOT.load(SeqCst) == 0 && W_STATE.load(SeqCst) == 2 && W_PEND.load(SeqCst) == 0 { wheel_reset(); }
            if lp & (1 << 30) == 0 && QI_SLOT.load(SeqCst) == 0 && W_STATE.load(SeqCst) == 0 && W_PEND.load(SeqCst) == 0 {
                if qi_owns(slot) == Some(false) { QI_NONE_DBG.fetch_add(1, SeqCst); return 0; }   // nothing of that kind: nothing happens
                QI_HWND.store(h, SeqCst); QI_PHASE.store(0, SeqCst);
                if let Some(t) = TICKS { QI_AT.store(t() as usize, SeqCst); }
                QI_SLOT.store(slot + 1, SeqCst);
            }
            return 0;
        }
    }
    // menu / laptop keys -> input actions (input.rs): arrows + Enter (MenuKeys), laptop Esc / Backspace (LaptopKeys)
    if (msg == 0x0100 || msg == 0x0101) && key_message(h, msg, wp, lp) { return 0; }
    // a focus loss reaches the game only if it lasts (a screenshot tool: focus_hold.rs); the mod's own releases above ran
    if pt_block(msg, wp) { return 0; }                              // debug views on: the engine's own debug keys stay off (playtest.rs)
    if let Some(r) = fh_msg(h, msg, wp, lp) { return r; }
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
