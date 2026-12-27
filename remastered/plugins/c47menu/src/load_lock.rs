//! c47menu: the player's game input is locked while a load runs (owner, playtest 020: "lock game input during a load
//! (no pause etc.); Windows key / Alt+Tab must still work" and "I don't want to mess up other inputs a player might want
//! to do like starting a recording with a F# key or adjusting volume"; then "I'd want to be able to start moving right
//! away once I load back in"). Plan: tasks/notes/saves-solid.md, Saves polish item 3.
//!
//! Only what the GAME reads, inside the game process (no OS-wide hook, RegisterHotKey or BlockInput; nothing another
//! program sees changes - the Windows key, Alt+Tab, volume keys and a recorder's F-key hotkeys are handled by Windows /
//! the shell / the recorder's own process before or outside our window):
//! - window messages: menu_proc calls lk_msg first. While locked it swallows key downs, characters, mouse moves,
//!   button downs, double clicks, the wheel and the pad's actions (WM_PAD, its releases pass). Key / button RELEASES
//!   pass (nothing sticks), and so do Alt combos (WM_SYSKEY* with Alt held: Alt+Tab, Alt+F4, Alt+Enter), WM_APPCOMMAND
//!   (media / volume keys), activation, focus and paint. The plugin's OWN posted keys and clicks on the load route
//!   (restart.rs, the cut-scene skip, AutoBriefing, the menu route, respawn) go through lk_post, which records each one;
//!   a recorded message passes once.
//! - polling: System.dll's GetAsyncKeyState / GetKeyboardState and RenderOpenGL's GetAsyncKeyState imports point at
//!   wrappers that, while locked, report every key / button as up - except one the plugin itself is holding down now
//!   (its recorded posts), so its own laptop presses still read as pressed. Unlocked = the real call, unchanged.
//! Locked = a load / QuickRestart / respawn is running (saves.rs SV_PEND / SV_LOADING, checkpoint.rs CK_PHASE,
//! restart.rs RS_STATE) - from F9 (or the save screen's Load, or the respawn) until the replay is done, which is when
//! 47 is the player's again; no tail. At most LK_CAP_MS per load, so a stuck load never keeps the player out.
//! On unlock, a key the player pressed during the lock and still holds (a movement key held through the load) gets its
//! key-down posted again at once, so he walks straight away. Not re-sent: Esc, Enter, Tab, Backspace, Pause, F-keys,
//! digits (one-shot actions, not held moves). ini [Saves] InputLock=1 (0 = off).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static LK_ON: AtomicUsize = AtomicUsize::new(1);
const LK_CAP_MS: u32 = 60_000;
static LK_LOCKED: AtomicUsize = AtomicUsize::new(0);
pub(crate) fn lk_locked() -> bool { LK_LOCKED.load(SeqCst) != 0 }
static LK_SINCE: AtomicUsize = AtomicUsize::new(0);         // tick the current load's lock began (| 1), 0 = no load
static LK_HWND: AtomicUsize = AtomicUsize::new(0);
static mut SWALLOWED: [isize; 256] = [0; 256];              // lParam of a swallowed key down, per VK (0 = none / released)
static mut OURS_DOWN: [u8; 256] = [0; 256];                 // the plugin holds this key / button down now (its own posts)

/// For tests: [0] messages swallowed, [1] Alt / app-command messages passed while locked, [2] the plugin's own posts
/// passed, [3] polls answered "up", [4] locks begun, [5] held keys re-sent on unlock, [6] import hooks (bits: 1 System
/// GetAsyncKeyState, 2 System GetKeyboardState, 4 RenderOpenGL GetAsyncKeyState), [7] locked now.
#[no_mangle]
pub static mut c47menu_lk: [u32; 8] = [0; 8];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_lk) as *mut u32).add(i) }

// ---- the plugin's own posts: a small ring of (msg, wParam, lParam, tick | 1); an entry passes once, within 5 s
const RING: usize = 32;
static R_MSG: [AtomicUsize; RING] = [const { AtomicUsize::new(0) }; RING];
static R_WP: [AtomicUsize; RING] = [const { AtomicUsize::new(0) }; RING];
static R_LP: [AtomicUsize; RING] = [const { AtomicUsize::new(0) }; RING];
static R_AT: [AtomicUsize; RING] = [const { AtomicUsize::new(0) }; RING];
static R_NEXT: AtomicUsize = AtomicUsize::new(0);

fn tick() -> u32 { unsafe { match TICKS { Some(t) => t(), None => 0 } } }

/// The plugin's own KEY posts: a count per key and message (down / up) still on their way. A key the player presses has
/// the very same lParam (repeat 1, scan code, no flags) and no bit of lParam can mark ours (the game reads the high ones:
/// a marked Esc never powered the laptop), so a down or up of that key passes while one of ours is due - if the player's
/// comes first, ours is then the one swallowed: the game gets exactly as many as the load sent. A ring of recorded posts
/// was outrun by the load's every-tick laptop presses. Mouse messages carry coordinates: recorded and matched exactly.
static OUT_KEY: [AtomicUsize; 512] = [const { AtomicUsize::new(0) }; 512];   // [vk] downs, [256 + vk] ups due
fn key_slot(msg: u32, wp: usize) -> Option<usize> {
    if wp >= 256 { return None; }
    match msg { 0x0100 => Some(wp), 0x0101 => Some(256 + wp), _ => None }
}

/// laptop.rs (LaptopSpace): is this key message one of the plugin's own (lk_press holding it, or a post still due)?
/// Only looks: the lock's own accounting (`ours`) is not touched.
pub(crate) fn lk_own_key(msg: u32, wp: usize) -> bool {
    if wp < 256 && unsafe { (*core::ptr::addr_of!(OURS_DOWN))[wp] } != 0 { return true; }
    key_slot(msg, wp).map_or(false, |k| OUT_KEY[k].load(SeqCst) != 0)
}

/// Post an input message for the game window that the lock must let through (the plugin's own load-route presses).
pub(crate) unsafe fn lk_post(h: usize, msg: u32, wp: usize, lp: isize) {
    if let Some(k) = key_slot(msg, wp) {
        OUT_KEY[k].fetch_add(1, SeqCst);                         // (no cap: a capped count dropped presses of a busy load)
        if let Some(nv) = &NAV { if let Some(p) = nv.post { p(h, msg, wp, lp); } }
        return;
    }
    // the plugin's own click: the button reads down to the game's polls from its down until the game thread has
    // pumped its up (a marker behind it) - the laptops / menus poll the mouse buttons, and a posted click alone never
    // showed in a poll (the restart box's OK stayed up: playtest 021 tests, test-harness "lost clicks")
    let btn = match msg { 0x0201 | 0x0202 => 0x01, 0x0204 | 0x0205 => 0x02, 0x0207 | 0x0208 => 0x04, _ => 0 };
    let down = matches!(msg, 0x0201 | 0x0204 | 0x0207);
    if btn != 0 && down { (*core::ptr::addr_of_mut!(OURS_DOWN))[btn] = 1; }
    let i = R_NEXT.fetch_add(1, SeqCst) % RING;
    R_AT[i].store(0, SeqCst);
    R_MSG[i].store(msg as usize, SeqCst); R_WP[i].store(wp, SeqCst); R_LP[i].store(lp as usize, SeqCst);
    R_AT[i].store(tick().max(1) as usize, SeqCst);
    if let Some(nv) = &NAV { if let Some(p) = nv.post {
        p(h, msg, wp, lp);
        if btn != 0 && !down { p(h, WM_LK_MARK, 0x100 | btn, 0); }    // lk_msg clears the button when this comes through
    } }
}
/// restart.rs's OK click: the left button down (lk_post), then a marker behind it - lk_click_pumped() = the game thread
/// has pumped the down, so an up posted now comes in a later pump (a down + up in one pump never shows in a poll).
static CLICK_PUMPED: AtomicUsize = AtomicUsize::new(0);
pub(crate) unsafe fn lk_click_down(h: usize, lp: isize) {
    CLICK_PUMPED.store(0, SeqCst);
    lk_post(h, 0x0201, 1, lp);
    if let Some(nv) = &NAV { if let Some(p) = nv.post { p(h, WM_LK_MARK, 0x200, 0); } }
}
pub(crate) fn lk_click_pumped() -> bool { CLICK_PUMPED.load(SeqCst) != 0 }
/// The message in hand is one of the plugin's own that `ours` just let through (it takes the count down, so lk_own_key
/// no longer knows it): the handlers after lk_msg ask here.
static NOW_OURS: AtomicUsize = AtomicUsize::new(0);
pub(crate) fn lk_ours_now(msg: u32, wp: usize) -> bool { NOW_OURS.load(SeqCst) != 0 || lk_own_key(msg, wp) }
fn ours(msg: u32, wp: usize, lp: isize) -> bool { let r = ours_of(msg, wp, lp); if r { NOW_OURS.store(1, SeqCst); } r }
fn ours_of(msg: u32, wp: usize, lp: isize) -> bool {
    if let Some(k) = key_slot(msg, wp) {
        let _ = lp;
        return OUT_KEY[k].fetch_update(SeqCst, SeqCst, |n| n.checked_sub(1)).is_ok();
    }
    let now = tick();
    for i in 0..RING {
        let at = R_AT[i].load(SeqCst);
        if at == 0 || crate::saves::el(now, at as u32, 12) > 5000 { continue; }   // (signed: the game thread reads it in the tick it was stamped)
        if R_MSG[i].load(SeqCst) == msg as usize && R_WP[i].load(SeqCst) == wp && R_LP[i].load(SeqCst) == lp as usize {
            R_AT[i].store(0, SeqCst);
            return true;
        }
    }
    false
}

/// saves.rs's worker clears SV_PEND and posts the load to the game thread, which only then sets SV_LOADING: this
/// flag (tick | 1) covers that hand-over, else the lock dropped for a moment there and a key went to the old level.
static LK_BRIDGE: AtomicUsize = AtomicUsize::new(0);
pub(crate) static LK_BRIDGE_SIGNED: AtomicUsize = AtomicUsize::new(1);
/// save_keys.rs: the hand-over between an F9 and its load's start is running.
pub(crate) fn lk_bridged() -> bool {
    let br = LK_BRIDGE.load(SeqCst);
    br != 0 && (tick().wrapping_sub(br as u32) as i32) < 3000
}
/// save_keys.rs: the player's keys are still being swallowed.
pub(crate) fn lk_holds() -> bool { LK_LOCKED.load(SeqCst) != 0 || unlock_pending() }
/// Tests (test_saves_key_words): one of the plugin's own key presses, as the restart sends them.
#[no_mangle]
pub extern "system" fn c47menu_lk_own_press(vk: usize) -> usize { unsafe { lk_press(crate::saves::sv_hwnd(), vk, 0x1c); } 1 }
/// Tests (test_saves_key_words): an unlock whose marker never comes (the post failed).
#[no_mangle]
pub extern "system" fn c47menu_lk_lost_marker() -> usize { UNLOCK_AT.store(tick() as usize, SeqCst); UNLOCK_DUE.store(1, SeqCst); 1 }
pub(crate) fn lk_bridge(on: bool) { LK_BRIDGE.store(if on { tick() as usize | 1 } else { 0 }, SeqCst); }

// ---- a held press of the plugin's own (restart.rs rs_press): down now; up once the game thread has pumped the down
// (a marker message posted behind it came through menu_proc) and PRESS_MS went by - so the key is down for at least
// one game frame (a wall-clock hold alone spanned no frame at all in lockstep tests, and the game saw down + up in one
// pump). Meanwhile the key reads down to the game's polls (OURS_DOWN).
const PRESS_MS: u32 = 150;
pub(crate) const WM_LK_MARK: u32 = 0x8000 + 0x0c4c;
static P_UP: AtomicUsize = AtomicUsize::new(0);              // vk | sc << 8 | 1 << 31 of the key held now, 0 = none
static P_AT: AtomicUsize = AtomicUsize::new(0);
static P_H: AtomicUsize = AtomicUsize::new(0);
static P_PUMPED: AtomicUsize = AtomicUsize::new(0);          // the marker behind the down came through
pub(crate) unsafe fn lk_press(h: usize, vk: usize, sc: isize) {
    if P_UP.load(SeqCst) != 0 { return; }                       // one at a time: the held one finishes first
    (*core::ptr::addr_of_mut!(OURS_DOWN))[vk & 0xff] = 1;
    P_PUMPED.store(0, SeqCst);
    P_H.store(h, SeqCst); P_AT.store(tick().wrapping_add(PRESS_MS) as usize, SeqCst);
    P_UP.store((vk & 0xff) | ((sc as usize) & 0xff) << 8 | 1 << 31, SeqCst);
    lk_post(h, 0x0100, vk, 1 | (sc << 16));
    if let Some(nv) = &NAV { if let Some(p) = nv.post { p(h, WM_LK_MARK, 0, 0); } }
}
unsafe fn press_release() {
    let k = P_UP.load(SeqCst);
    if k == 0 || P_PUMPED.load(SeqCst) == 0 { return; }
    if tick().wrapping_sub(P_AT.load(SeqCst) as u32) >= 0x8000_0000 { return; }   // not yet
    P_UP.store(0, SeqCst);
    (*core::ptr::addr_of_mut!(OURS_DOWN))[k & 0xff] = 0;
    lk_post(P_H.load(SeqCst), 0x0101, k & 0xff, (1 | ((k >> 8) & 0xff) << 16 | 3 << 30) as isize);
}

/// A load / restart / respawn is running (rating.rs: deaths then are not kills).
pub(crate) fn load_running() -> bool {
    let br = LK_BRIDGE.load(SeqCst);
    // Q20: br is tick | 1, one ahead of an even tick. Read back in that same tick (GetTickCount steps every ~16 ms, the
    // worker runs every ms or so) now - br is -1: unsigned that wrapped to 4e9, "not bridged", and the lock dropped
    // for a moment right after saves.rs set the bridge (test_saves_lock_bridge: drops in a held bridge). Signed: -1 is
    // inside the 3 s. saves.rs clears the bridge once SV_LOADING has taken over, so the lock has no 3 s tail.
    // ini [Saves] LockBridgeFix=0 = the old unsigned read (MUTATE).
    let d = tick().wrapping_sub(br as u32);
    let bridged = br != 0 && if LK_BRIDGE_SIGNED.load(SeqCst) != 0 { (d as i32) < 3000 } else { d < 3000 };
    bridged || SV_PEND.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0
}

/// Worker, every tick: lock / unlock; on unlock re-send the held keys.
/// The load route's laptop shows its Power / Menu buttons now (the death screen's or the fresh level's briefing): the
/// player's Esc there powers it, as the plugin's own press does - it passes the lock (a stuck briefing laptop waited
/// for the player's Esc before the lock, playtest 020 "untouched ~31 s, with Esc ~11 s"; locking it out would be worse).
static LK_ESC_OK: AtomicUsize = AtomicUsize::new(0);

pub(crate) unsafe fn lk_tick(now: u32) {
    press_release();
    let esc_ok = LK_LOCKED.load(SeqCst) != 0 && matches!(&NAV, Some(nv) if crate::restart::laptop_buttons(nv));
    LK_ESC_OK.store(esc_ok as usize, SeqCst);
    if LK_ON.load(SeqCst) == 0 { if LK_LOCKED.swap(0, SeqCst) != 0 { *dbg(7) = 0; } return; }
    let locked = if load_running() {
        let since = LK_SINCE.load(SeqCst);
        if since == 0 { LK_SINCE.store(now as usize | 1, SeqCst); *dbg(4) += 1; true }
        else { crate::saves::el(now, since as u32, 13) < LK_CAP_MS }
    } else { LK_SINCE.store(0, SeqCst); false };
    // Q58: the unlock's marker is due BEFORE the lock reads off (lk_msg swallows until the marker comes through)
    let marker = !locked && LK_LOCKED.load(SeqCst) != 0 && LK_UNLOCK_G.load(SeqCst) != 0;
    if marker { UNLOCK_AT.store(now as usize, SeqCst); UNLOCK_DUE.store(1, SeqCst); }
    let was = LK_LOCKED.swap(locked as usize, SeqCst) != 0;
    *dbg(7) = locked as u32;
    let su = LK_STRESS_UNTIL.load(SeqCst);                     // tests (c47menu_lk_bridge 4 / 5): the bridge re-set every pass
    if su != 0 {
        if was && !locked { LK_STRESS_DROPS.fetch_add(1, SeqCst); }
        if (now.wrapping_sub(su as u32) as i32) < 0 { lk_bridge(true); } else { LK_STRESS_UNTIL.store(0, SeqCst); lk_bridge(false); }
    }
    if was && !locked {
        // Q38 (Antigravity J7): the unlock's work runs on the GAME thread, in its message order (WM_LK_MARK 0x400, lk_msg).
        // Here on the worker, LK_LOCKED was already 0: a crouch the player pressed in that gap came through menu_proc,
        // then crouch_release (its "not held" read just before) posted a key-up that cancelled it; and SWALLOWED was
        // written by both threads. On the game thread every message the player's keys put in the queue before the
        // marker has been handled, and the release is direct (crouch_set), so a press after it simply crouches again.
        // ini [Saves] UnlockOnGameThread=0 = the old worker path (MUTATE). No window / poster known: the old path.
        let mut h = LK_HWND.load(SeqCst);
        if h == 0 { h = crate::saves::sv_hwnd(); }
        let post = match &NAV { Some(nv) => nv.post, None => None };
        match (post, h != 0 && marker) {
            (Some(p), true) => { p(h, WM_LK_MARK, 0x400, 0); }
            _ => { UNLOCK_DUE.store(0, SeqCst); resend_held(); crouch_release(false); }
        }
    }
}
static LK_STRESS_UNTIL: AtomicUsize = AtomicUsize::new(0);
static LK_STRESS_DROPS: AtomicUsize = AtomicUsize::new(0);
pub(crate) static LK_UNLOCK_G: AtomicUsize = AtomicUsize::new(1);
static UNLOCK_DUE: AtomicUsize = AtomicUsize::new(0);      // a 0x400 marker is on its way (only one acts)
static UNLOCK_AT: AtomicUsize = AtomicUsize::new(0);       // tick it was posted
/// Q58: what the player pressed DURING the load can still wait in the window's queue when the worker unlocks (the game
/// thread was busy putting the level back, or between two frames): it then reached the game - an F9 loaded once more,
/// an Esc opened the pause menu over the fresh mission (test_saves_input_lock 12-23). The marker is posted right at the
/// unlock, so a message pumped before it was posted before it: still swallowed. A marker that never comes (the post
/// failed: queue full) counts for 5 s at most. ini [Saves] UnlockSwallowQueue=0 = as before (MUTATE).
pub(crate) static LK_QUEUE_FIX: AtomicUsize = AtomicUsize::new(1);
fn unlock_pending() -> bool {
    UNLOCK_DUE.load(SeqCst) != 0 && LK_QUEUE_FIX.load(SeqCst) != 0
        && (tick().wrapping_sub(UNLOCK_AT.load(SeqCst) as u32) as i32) < 5000
}
/// Game thread: the unlock's marker came through (lk_msg). Still unlocked (no new load began in between): re-send the
/// held keys and release a crouch whose key went up during the lock.
unsafe fn unlock_on_game_thread() {
    if UNLOCK_DUE.swap(0, SeqCst) == 0 || LK_LOCKED.load(SeqCst) != 0 { return; }
    resend_held();
    crouch_release(true);
}

/// Tests (test_saves_lock_bridge part 2): ms to wait in crouch_release between its "key not held" read and the
/// release - a wide gap for the test's own Ctrl press (the race Q38 is about, made certain). 0 = none (always, in play).
static LK_RACE_MS: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_lk_race(ms: usize) -> usize { LK_RACE_MS.swap(ms.min(2000), SeqCst) }
unsafe fn race_gap() {
    let ms = LK_RACE_MS.load(SeqCst) as u32;
    if ms == 0 { return; }
    let sl = export(module(b"kernel32.dll"), b"Sleep");
    if sl != 0 { (core::mem::transmute::<usize, FnSleep>(sl))(ms); }
}

/// Unlock: hold-to-crouch (crouch.rs) still on but its key no longer held. The key's release came during the lock and
/// was swallowed (its auto-repeat downs were: SWALLOWED), so menu_proc never ran crouch_set(false) - CROUCH_ON stayed 1:
/// the AI read him as crouched (noise / suspicion / spotting) and the next press was refused as "already on"
/// (bughunt-menus #5). Post that key-up now, past the lock: the game thread then releases as for any key-up (the old
/// slots only if 47 and his set-up are the same, else just the flag). A key still held is re-sent by resend_held, and
/// crouch_set(true) drops a crouch left over from another set-up.
unsafe fn crouch_release(on_g: bool) {
    let ck = CROUCH_KEY.load(SeqCst);
    if LK_CROUCH_FIX.load(SeqCst) == 0 { return; }
    if ck == 0 || ck >= 256 || CROUCH_TOGGLE.load(SeqCst) != 0 || CROUCH_ON.load(SeqCst) == 0 || REAL_GAKS == 0 { return; }
    let gaks: unsafe extern "system" fn(i32) -> i16 = core::mem::transmute(REAL_GAKS);
    if (gaks(ck as i32) as u16) & 0x8000 != 0 { return; }            // still held: crouched on, as he should be
    race_gap();
    if on_g {
        // game thread (unlock_on_game_thread): release directly, as menu_proc does for the key-up - a press of the
        // player's that is still in the queue comes after this and crouches him again
        (*core::ptr::addr_of_mut!(SWALLOWED))[ck] = 0;
        if crate::crouch::crouch_set(false) { CROUCH_RELEASES.fetch_add(1, SeqCst); }
        return;
    }
    let mut h = LK_HWND.load(SeqCst);
    if h == 0 { h = crate::saves::sv_hwnd(); }
    let post = match &NAV { Some(nv) => nv.post, None => None };
    let (Some(p), true) = (post, h != 0) else { return };
    (*core::ptr::addr_of_mut!(SWALLOWED))[ck] = 0;                    // else lk_msg drops it as a swallowed down's release
    let sc = if MVK != 0 { (core::mem::transmute::<usize, unsafe extern "system" fn(u32, u32) -> u32>(MVK))(ck as u32, 0) } else { 0 };
    p(h, 0x0101, ck, (1 | (sc as isize & 0xff) << 16 | 3 << 30) as isize);
    CROUCH_RELEASES.fetch_add(1, SeqCst);
}
static CROUCH_RELEASES: AtomicUsize = AtomicUsize::new(0);
static LK_CROUCH_FIX: AtomicUsize = AtomicUsize::new(1);

/// Test export: 1 = hold the lock as a load's hand-over does (up to 3 s), 0 = let it go - lock / unlock without a load;
/// 2 / 3 = crouch_release off / on (the test's sabotage, tests/mutate.py); other = only read. Returns the crouch
/// key-ups crouch_release posted so far.
#[no_mangle]
pub extern "system" fn c47menu_lk_bridge(on: usize) -> usize {
    // (1: the real lk_bridge stamp, as saves.rs sets it - load_running reads it signed since Q20; crouch-fix stamped
    // it 2 ms back here to dodge the -1. 4: for 2 s the worker sets the bridge again at the end of every lk_tick, as
    // saves.rs's sv_tick does once (it runs after lk_tick), and counts the unlocks meanwhile; 5: that count, MAX while
    // it still runs - the test of Q20: before it a stamp read in its own even tick dropped the lock)
    match on {
        0 => lk_bridge(false),
        1 => lk_bridge(true),
        4 => { LK_STRESS_DROPS.store(0, SeqCst); lk_bridge(true); LK_STRESS_UNTIL.store(tick().wrapping_add(2000) as usize | 1, SeqCst); }
        5 => return if LK_STRESS_UNTIL.load(SeqCst) != 0 { usize::MAX } else { LK_STRESS_DROPS.load(SeqCst) },
        2 | 3 => LK_CROUCH_FIX.store(on - 2, SeqCst),
        _ => {}
    }
    CROUCH_RELEASES.load(SeqCst)
}

/// Unlock: every key the player holds now gets its key-down again, so he walks straight away. Not only keys swallowed
/// during the lock: the level the load builds starts with no key down, so a key pressed before the lock (or in a
/// moment it was off) is forgotten too. Not re-sent: one-shot keys (Esc, Enter, Tab, Backspace, Pause, F-keys, digits,
/// the save / load keys), mouse buttons, Alt / Win, the left / right copies of Shift / Ctrl, lock and media keys.
static mut MVK: usize = 0;                                     // user32 MapVirtualKeyA
unsafe fn resend_held() {
    let sw = &mut *core::ptr::addr_of_mut!(SWALLOWED);
    let mut h = LK_HWND.load(SeqCst);
    if h == 0 { h = crate::saves::sv_hwnd(); }
    let real = REAL_GAKS;
    let post = match &NAV { Some(nv) => nv.post, None => None };
    if MVK == 0 { MVK = export(module(b"user32.dll"), b"MapVirtualKeyA"); }
    for vk in 0x08..0xffusize {
        let lp = sw[vk];
        let skip = matches!(vk, 0x08 | 0x09 | 0x0d | 0x12 | 0x13 | 0x14 | 0x1b | 0x5b | 0x5c | 0x5d | 0x90 | 0x91)
            || (0x30..=0x39).contains(&vk) || (0x70..=0x87).contains(&vk) || (0xa0..=0xb7).contains(&vk)
            || vk == CK_SAVE_KEY.load(SeqCst) || vk == CK_LOAD_KEY.load(SeqCst);
        if skip || h == 0 || real == 0 { continue; }                   // (a held one-shot keeps its entry: its release is dropped)
        sw[vk] = 0;
        let gaks: unsafe extern "system" fn(i32) -> i16 = core::mem::transmute(real);
        if (gaks(vk as i32) as u16) & 0x8000 == 0 { continue; }        // not held (or let go during the load)
        let lp = if lp != 0 { lp & !(1 << 30) } else {
            let sc = if MVK != 0 { (core::mem::transmute::<usize, unsafe extern "system" fn(u32, u32) -> u32>(MVK))(vk as u32, 0) } else { 0 };
            if sc == 0 { continue; }
            let ext = matches!(vk, 0x21..=0x28 | 0x2d | 0x2e | 0x6f) as isize;   // page / arrow / insert / delete / numpad divide
            1 | (sc as isize & 0xff) << 16 | ext << 24
        };
        if let Some(p) = post { p(h, 0x0100, vk, lp); *dbg(5) += 1; }
    }
}

static BTN_SW: AtomicUsize = AtomicUsize::new(0);               // buttons whose down was swallowed: 1 L, 2 R, 4 M, 8 X
fn btn_bit(msg: u32) -> usize {
    match msg { 0x0201..=0x0203 => 1, 0x0204..=0x0206 => 2, 0x0207..=0x0209 => 4, _ => 8 }
}

/// Game thread, first thing in menu_proc. Some(r) = swallowed.
pub(crate) unsafe fn lk_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    NOW_OURS.store(0, SeqCst);
    if msg == WM_LK_MARK {
        if wp & 0x400 != 0 { unlock_on_game_thread(); return Some(0); }      // the unlock's work (lk_tick, Q38)
        if wp & 0x200 != 0 { CLICK_PUMPED.store(1, SeqCst); return Some(0); }
        if wp & 0x100 != 0 { (*core::ptr::addr_of_mut!(OURS_DOWN))[wp & 0xff] = 0; } else { P_PUMPED.store(1, SeqCst); }
        return Some(0);
    }
    if LK_LOCKED.load(SeqCst) == 0 && !unlock_pending() {
        // after the unlock: a release whose down the lock swallowed (and did not re-send) is dropped too
        if msg == 0x0100 && wp < 256 && lp & (1 << 30) == 0 { (*core::ptr::addr_of_mut!(SWALLOWED))[wp] = 0; }   // pressed anew
        if msg == 0x0101 && wp < 256 && (*core::ptr::addr_of!(SWALLOWED))[wp] != 0 { (*core::ptr::addr_of_mut!(SWALLOWED))[wp] = 0; return Some(0); }
        if matches!(msg, 0x0202 | 0x0205 | 0x0208 | 0x020C) && BTN_SW.fetch_and(!btn_bit(msg), SeqCst) & btn_bit(msg) != 0 { return Some(0); }
        return None;
    }
    LK_HWND.store(h, SeqCst);
    let mine = |_vk: usize, _down: bool| {};                    // (OURS_DOWN: lk_press / press_release own it)
    let alt = lp & (1 << 29) != 0;
    if wp == 0x1b && matches!(msg, 0x0100 | 0x0101) && LK_ESC_OK.load(SeqCst) != 0 {   // the laptop's power key
        if msg == 0x0101 { (*core::ptr::addr_of_mut!(SWALLOWED))[0x1b] = 0; }
        if ours(msg, wp, lp) { *dbg(2) += 1; }
        return None;
    }
    match msg {
        0x0100 => {                                             // WM_KEYDOWN
            if ours(msg, wp, lp) { mine(wp, true); *dbg(2) += 1; return None; }
            // an F5 / F9 is remembered, or passes if it is newer than the unlock (save_keys.rs)
            let at = if LK_LOCKED.load(SeqCst) == 0 { Some(UNLOCK_AT.load(SeqCst) as u32) } else { None };
            if crate::save_keys::kw_locked(h, wp, lp, at) { return None; }
            if wp < 256 { (*core::ptr::addr_of_mut!(SWALLOWED))[wp] = lp; }
        }
        0x0101 => {                                             // WM_KEYUP: passes, unless its down was swallowed
            if ours(msg, wp, lp) { mine(wp, false); *dbg(2) += 1; return None; }
            // the game never saw that key go down, so its release is not needed - and a laptop acts on Esc's release
            // (the player's Esc during a load powered nothing but stopped the load's own briefing press)
            if wp < 256 && (*core::ptr::addr_of!(SWALLOWED))[wp] != 0 { (*core::ptr::addr_of_mut!(SWALLOWED))[wp] = 0; }
            else { return None; }
        }
        0x0102 | 0x0103 => { if ours(msg, wp, lp) { *dbg(2) += 1; return None; } }   // WM_CHAR / WM_DEADCHAR
        0x0104 | 0x0105 | 0x0106 | 0x0107 => {                  // WM_SYSKEY* / WM_SYSCHAR: Alt combos pass
            if alt { *dbg(1) += 1; return None; }
            if ours(msg, wp, lp) { *dbg(2) += 1; return None; }
            // F10 alone: its key-up would put the window into menu mode - swallow both
        }
        0x0319 => { *dbg(1) += 1; return None; }               // WM_APPCOMMAND (media / volume)
        0x0200 | 0x020A | 0x020E => {}                          // mouse move, wheel, horizontal wheel
        0x0201 | 0x0203 | 0x0204 | 0x0206 | 0x0207 | 0x0209 | 0x020B | 0x020D => {   // button downs / double clicks
            if ours(msg, wp, lp) { if msg == 0x0201 { mine(1, true); } *dbg(2) += 1; return None; }
            BTN_SW.fetch_or(btn_bit(msg), SeqCst);
        }
        0x0202 | 0x0205 | 0x0208 | 0x020C => {                  // button ups pass, unless the down was swallowed
            if ours(msg, wp, lp) { if msg == 0x0202 { mine(1, false); } *dbg(2) += 1; return None; }
            if BTN_SW.fetch_and(!btn_bit(msg), SeqCst) & btn_bit(msg) == 0 { return None; }
        }
        m if m == WM_PAD => { if wp & 0x200 != 0 { return None; } }                   // the pad: its releases pass
        _ => return None,
    }
    *dbg(0) += 1;
    Some(0)
}

// ---- polling
// one "real" per import slot: the test harness points System.dll's GetAsyncKeyState at its own key table, RenderOpenGL's
// stays user32's
static mut REAL_GAKS: usize = 0;          // System.dll's slot before us
static mut REAL_GAKS_RGL: usize = 0;      // RenderOpenGL's
static mut REAL_GKS: usize = 0;
// saves.rs (sv_gaks, the save screen) and playtest.rs (async_key, the debug views) wrap the same system.dll slot. One
// installed after this one chains to lk_gaks, and lk_install then takes the slot back chaining to it: lk_gaks ->
// sv_gaks -> lk_gaks ... (a stack overflow at the first poll - test_saves / test_saves_respawn lost the game at the
// first load after the save screen had been open). Re-entered = the loop: answer from the first poll function seen.
static GAKS_DEPTH: AtomicUsize = AtomicUsize::new(0);
static mut ORIG_GAKS: usize = 0;             // the slot's value before any of the plugin's wrappers (user32 / the harness)
unsafe extern "system" fn lk_gaks(vk: i32) -> i16 {
    if GAKS_DEPTH.load(SeqCst) != 0 && ORIG_GAKS != 0 {
        let f: unsafe extern "system" fn(i32) -> i16 = core::mem::transmute(ORIG_GAKS);
        return f(vk);
    }
    GAKS_DEPTH.fetch_add(1, SeqCst);
    let r = gaks_via(REAL_GAKS, vk);
    GAKS_DEPTH.fetch_sub(1, SeqCst);
    r
}
unsafe extern "system" fn lk_gaks_rgl(vk: i32) -> i16 { gaks_via(REAL_GAKS_RGL, vk) }
unsafe fn gaks_via(real: usize, vk: i32) -> i16 {
    let real: unsafe extern "system" fn(i32) -> i16 = core::mem::transmute(real);
    let r = real(vk);
    // a key the plugin holds now (lk_press) reads down, locked or not: the laptops poll Esc / Enter, and a posted
    // key never shows in a poll - the load's own laptop presses were seen by luck only (playtest 020: "load speed:
    // untouched ~31 s, with Esc ~11 s")
    if (0..256).contains(&vk) && (*core::ptr::addr_of!(OURS_DOWN))[vk as usize] != 0 { return 0x8000u16 as i16; }
    // LaptopSpace: a Space that started the mission from the briefing reads up until it is let go (laptop.rs)
    if vk == 0x20 && !crate::laptop::lsp_poll_space(r as u16 & 0x8000 != 0) { return 0; }
    if LK_LOCKED.load(SeqCst) == 0 || (vk == 0x1b && LK_ESC_OK.load(SeqCst) != 0) { return r; }
    *dbg(3) += 1;
    0
}
unsafe extern "system" fn lk_gks(p: *mut u8) -> i32 {
    let real: unsafe extern "system" fn(*mut u8) -> i32 = core::mem::transmute(REAL_GKS);
    let r = real(p);
    if r == 0 || p.is_null() { return r; }
    let od = &*core::ptr::addr_of!(OURS_DOWN);
    if !crate::laptop::lsp_poll_space(*p.add(0x20) & 0x80 != 0) { *p.add(0x20) &= 0x7f; }   // LaptopSpace (laptop.rs)
    if LK_LOCKED.load(SeqCst) == 0 {                         // unlocked: the real state, plus the plugin's held key
        for i in 0..256 { if od[i] != 0 { *p.add(i) |= 0x80; } }
        return r;
    }
    *dbg(3) += 1;
    let esc = *p.add(0x1b);
    for i in 0..256 { let b = *p.add(i) & 0x01; *p.add(i) = b | if od[i] != 0 { 0x80 } else { 0 }; }   // toggles (Caps Lock) kept
    if LK_ESC_OK.load(SeqCst) != 0 { *p.add(0x1b) |= esc & 0x80; }
    r
}
unsafe fn hook(base: *const u8, func: &[u8], new: usize, real: *mut usize, vprot: FnVirtualProtect) -> bool {
    if base.is_null() { return false; }
    let slot = iat_slot(base, b"user32.dll", func);
    if slot == 0 { return false; }
    let p = slot as *mut usize;
    if p.read() == new { return true; }
    *real = p.read();                                       // (re)written by someone since: chain to that
    // startup-death-1224: can't fault if the loader / another patcher takes the page back (vprot.rs write_nofault)
    let _ = vprot;
    crate::vprot::write_slot(p, new)
}
/// Worker, every ~0.5 s: point the game's polling imports at the wrappers (RenderOpenGL loads late; a slot written
/// over by someone else since is taken back, chaining to what they put there).
pub(crate) unsafe fn lk_install(vprot: FnVirtualProtect) {
    // installed with the lock off too: unlocked the wrappers pass the real answer, plus the plugin's held key (lk_press)
    let sys = module(b"system.dll");
    let rgl = module(b"renderopengl.dll");
    let mut bits = 0;
    if ORIG_GAKS == 0 && !sys.is_null() {
        let slot = iat_slot(sys, b"user32.dll", b"GetAsyncKeyState");
        if slot != 0 {
            let v = (slot as *const usize).read();
            if v != lk_gaks as usize && !crate::saves::sv_gaks_is(v) && !crate::playtest::pt_async_is(v) { ORIG_GAKS = v; }
        }
    }
    if hook(sys, b"GetAsyncKeyState", lk_gaks as usize, core::ptr::addr_of_mut!(REAL_GAKS), vprot) { bits |= 1; }
    if hook(sys, b"GetKeyboardState", lk_gks as usize, core::ptr::addr_of_mut!(REAL_GKS), vprot) { bits |= 2; }
    if hook(rgl, b"GetAsyncKeyState", lk_gaks_rgl as usize, core::ptr::addr_of_mut!(REAL_GAKS_RGL), vprot) { bits |= 4; }
    *dbg(6) = bits;
}

/// Test export, one key: swallowed (1) | the real poll says held (2) | can post (4) | window known (8).
#[no_mangle]
pub extern "system" fn c47menu_lk_probe(vk: usize) -> usize {
    unsafe {
        let vk = vk & 0xff;
        let sw = (*core::ptr::addr_of!(SWALLOWED))[vk] != 0;
        let held = REAL_GAKS != 0 && {
            let gaks: unsafe extern "system" fn(i32) -> i16 = core::mem::transmute(REAL_GAKS);
            (gaks(vk as i32) as u16) & 0x8000 != 0
        };
        let post = matches!(&NAV, Some(nv) if nv.post.is_some());
        sw as usize | (held as usize) << 1 | (post as usize) << 2 | ((LK_HWND.load(SeqCst) != 0) as usize) << 3
    }
}

/// Test export: the lock on (1) / off (0) from now on, as [Saves] InputLock. Returns the previous setting.
#[no_mangle]
pub extern "system" fn c47menu_lk_set(on: usize) -> usize { LK_ON.swap((on != 0) as usize, SeqCst) }

/// Test export: locked now (1) | messages swallowed << 8.
#[no_mangle]
pub extern "system" fn c47menu_lk_state() -> usize { unsafe { *dbg(7) as usize | (*dbg(0) as usize) << 8 } }
