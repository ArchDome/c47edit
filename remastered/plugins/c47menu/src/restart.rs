//! c47menu: QuickRestart (F9 twice) (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- QuickRestart: F9 twice = restart the mission
// The game's own route, nothing forced: 47 dies the way a fatal hit ends him (the bullet-hit handler, HitmanDlc
// 0xfddf965: health 0, then this->vfunc 0x920(1)); the death screen pops the mission and pushes its briefing laptop
// (Enter skips the wait); on the laptop the power button (Esc, LaptopKeys) asks to restart and Enter = OK, which
// reloads the level from scratch (StatePreScene). The worker presses those keys. Calling the scene switch directly
// ([sysi+0x59]->vfunc 0x88) mid-frame ends the process (tools/scratch/restart_probe.py) - this is why.
// This is also the "load" half of the planned checkpoints (tasks/FIXES.md, In-mission save / load).
pub(crate) const VT_PLAYER: usize = 0x0fec_9eb4;
pub(crate) static RS_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static RS_ARMED: AtomicUsize = AtomicUsize::new(0);               // GetTickCount of the first press (0 = not armed)
/// Test export: the restart key's first press is armed (1) or not (0).
#[no_mangle]
pub extern "system" fn c47menu_rs_armed() -> usize { (RS_ARMED.load(SeqCst) != 0) as usize }
pub(crate) static RS_STATE: AtomicUsize = AtomicUsize::new(0);               // 0 idle, 1 dying, 2 laptop: power pressed, 3 OK pressed
pub(crate) static RS_AT: AtomicUsize = AtomicUsize::new(0);                  // next action due (GetTickCount)
pub(crate) static RS_UNTIL: AtomicUsize = AtomicUsize::new(0);               // give up then
pub(crate) static RS_HWND: AtomicUsize = AtomicUsize::new(0);
pub(crate) const TOAST_RS_ARM: usize = 5;
pub(crate) const TOAST_RS_GO: usize = 6;

// hero() is called from ~80 places, many every frame; the full object-table scan (0x40000 slots) cost ~4 ms a frame
// in C4_1's big jungle (40% of the game thread: 165 -> ~95 fps on the PC, 60 -> 50 on the laptop; tasks/notes/
// perf-c4-1.md). So the last live 47 is reused for up to 500 ms while it still is one; a dead or gone one never is.
static HERO_PTR: AtomicUsize = AtomicUsize::new(0);
static HERO_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) unsafe fn hero(nv: &Nav) -> usize {
    let vt = rl(nv, VT_PLAYER);
    let now = match TICKS { Some(t) => t() as usize, None => 0 };
    let c = HERO_PTR.load(SeqCst);
    if c != 0 && now != 0 && now.wrapping_sub(HERO_AT.load(SeqCst)) < 500 && ok(c, 0x3030) && u32at(c) == vt
        && ((c + 0x3024) as *const i32).read_unaligned() > 0 { return c; }
    let h = hero_scan(nv, vt);
    let live = h != 0 && ok(h, 0x3030) && ((h + 0x3024) as *const i32).read_unaligned() > 0;
    HERO_PTR.store(if live { h } else { 0 }, SeqCst); HERO_AT.store(now, SeqCst);
    h
}
unsafe fn hero_scan(nv: &Nav, vt: usize) -> usize {
    // a restart can leave the old copy's dead 47 in the object table (C4_3: F5 / F9 were ignored for good, the first
    // match being the dead one): the one with health wins, else the first
    let (mut out, mut alive) = (0usize, 0usize);
    for_objects(nv, &mut |p| {
        if u32at(p) != vt { return; }
        if out == 0 { out = p; }
        if alive == 0 && ok(p, 0x3030) && ((p + 0x3024) as *const i32).read_unaligned() > 0 { alive = p; }
    });
    if alive != 0 { alive } else { out }
}

/// Game thread (window hook): end 47 the way a fatal hit does. true = done.
pub(crate) unsafe fn rs_kill() -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3030) { return false; }
    if ((h + 0x3024) as *const i32).read_unaligned() <= 0 { return false; }       // already dead
    ((h + 0x3024) as *mut i32).write_unaligned(0);
    let f: unsafe extern "thiscall" fn(usize, i32) = core::mem::transmute(u32at(u32at(h) + 0x920));
    f(h, 1);
    true
}

/// The shown button named `name` (the laptop's power button, the restart OK), if one is up.
pub(crate) unsafe fn button_named(nv: &Nav, name: &[u8]) -> Option<usize> {
    let vt = rl(nv, VT_BUTTON);
    let mut hit = None;
    for_objects(nv, &mut |b| {
        if hit.is_some() || u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }
        let nm = u32at(b + 0x34);
        if ok(nm, name.len() + 1) && core::slice::from_raw_parts(nm as *const u8, name.len()) == name
            && *((nm + name.len()) as *const u8) == 0 { hit = Some(b); }
    });
    hit
}
/// Any button of a menu is shown.
pub(crate) unsafe fn any_button(nv: &Nav) -> bool {
    let vt = rl(nv, VT_BUTTON); let mut hit = false;
    for_objects(nv, &mut |b| { if !hit && u32at(b) == vt && u32at(b + 0x3c) & SHOWN != 0 { hit = true; } });
    hit
}
pub(crate) unsafe fn button_shown(nv: &Nav, name: &[u8]) -> bool { button_named(nv, name).is_some() }
/// A briefing laptop is up: its power and menu buttons are shown. laptop.rs laptop_up() watches the laptop being
/// DRAWN, which a load's black curtain can stop (playtest 020 timing: laptop_up stayed 0 while it was up).
pub(crate) unsafe fn laptop_buttons(nv: &Nav) -> bool { button_shown(nv, b"ButtonPower") && button_shown(nv, b"ButtonMenu") }
/// Test export: the names of the buttons shown now, ';'-separated into `out` (`cap` bytes); returns the count.
#[no_mangle]
pub extern "system" fn c47menu_shown_buttons(out: *mut u8, cap: usize) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        if out.is_null() || cap < 2 { return 0; }
        let vt = rl(nv, VT_BUTTON);
        let (mut k, mut n) = (0usize, 0usize);
        for_objects(nv, &mut |b| {
            if u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }
            let nm = u32at(b + 0x34);
            let mut i = 0;
            while ok(nm + i, 1) && *((nm + i) as *const u8) != 0 && i < 40 && k + 2 < cap { *out.add(k) = *((nm + i) as *const u8); k += 1; i += 1; }
            if k + 2 < cap { *out.add(k) = b';'; k += 1; }
            n += 1;
        });
        *out.add(k) = 0;
        n
    }
}

/// A key press on the load route (the death screen's Enter, the laptops' Esc): down now, up ~150 ms later, and the key
/// reads down to the game's polls meanwhile (load_lock.rs lk_press) - the laptops poll it; a posted down + up alone was
/// seen only by luck. A press while the last one is still held is dropped (the callers repeat).
pub(crate) unsafe fn rs_press(h: usize, vk: usize, sc: isize) {
    crate::load_lock::lk_press(h, vk, sc);
}

pub(crate) static RS_DBG: AtomicUsize = AtomicUsize::new(0);
static RS_SEEN: AtomicUsize = AtomicUsize::new(0);                           // when the laptop's power button showed (min 1; 0 = not yet)
/// For tests: state | power button seen (bit 8) | OK seen (bit 9) | ticks run (bits 16+).
#[no_mangle]
pub extern "system" fn c47menu_rs() -> usize { RS_DBG.load(SeqCst) | RS_STATE.load(SeqCst) }
static RS_SKIPS: AtomicUsize = AtomicUsize::new(0);
/// OK clicks repeated because the "restart?" box was still up RS_OK_CHECK_MS after the click (tests: all restarts).
static RS_RECLICKS: AtomicUsize = AtomicUsize::new(0);
static RS_RECLICK_N: AtomicUsize = AtomicUsize::new(0);     // this restart's
const RS_OK_CHECK_MS: u32 = 1500;
const RS_RECLICK_MAX: usize = 30;
static RS_DOWN_AT: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_rs_reclicks() -> usize { RS_RECLICKS.load(SeqCst) }
/// For tests: death-screen Enter presses.
#[no_mangle]
pub extern "system" fn c47menu_rs_skips() -> usize { RS_SKIPS.load(SeqCst) }

/// Worker side (every ~10 ms): press through the death screen and the laptop's restart.
pub(crate) unsafe fn rs_tick(now: u32) {
    let st = RS_STATE.load(SeqCst);
    if st == 0 { return; }
    let due = |at: usize| now.wrapping_sub(at as u32) < 0x8000_0000;
    if due(RS_UNTIL.load(SeqCst)) { RS_STATE.store(0, SeqCst); return; }
    if !due(RS_AT.load(SeqCst)) { return; }
    let nv = match &NAV { Some(n) => n, None => { RS_STATE.store(0, SeqCst); return } };
    let h = RS_HWND.load(SeqCst);
    RS_DBG.fetch_add(1 << 16, SeqCst);
    match st {
        1 => {                                       // death screen: skip it until the briefing laptop is up
            RS_RECLICK_N.store(0, SeqCst);
            crate::skip_hint::cs_skip_release(h);
            if button_shown(nv, b"ButtonOk") {       // a skip press already landed on the laptop: its "restart?" box is up
                RS_SEEN.store(0, SeqCst); RS_STATE.store(2, SeqCst); RS_AT.store(now as usize, SeqCst);
            } else if button_shown(nv, b"ButtonPower") {
                RS_DBG.fetch_or(1 << 8, SeqCst);
                // playtest 020 timing: a press right as the laptop came up was lost (the box came ~6 s later) - wait
                // 800 ms after its power button shows
                let seen = RS_SEEN.load(SeqCst);
                if seen == 0 { RS_SEEN.store(now.max(1) as usize, SeqCst); RS_AT.store(now.wrapping_add(800) as usize, SeqCst); return; }
                rs_press(h, 0x1b, 0x01);             // power (LaptopKeys: Esc) -> "restart?" box
                RS_SEEN.store(0, SeqCst); RS_STATE.store(2, SeqCst); RS_AT.store(now.wrapping_add(1200) as usize, SeqCst);
            } else {
                // the death is a ~19 s camera cut-sequence on the body: posted keys do not skip it (playtest 020: 46
                // skip presses, no effect) - death.rs dh_frame cuts it 0.5 s after 47 died; Enter as before
                RS_SEEN.store(0, SeqCst);
                rs_press(h, 0x0d, 0x1c); RS_SKIPS.fetch_add(1, SeqCst);
                RS_AT.store(now.wrapping_add(1500) as usize, SeqCst);
            }
        }
        2 => {                                       // OK: the laptop polls the real keyboard, so click it (like MenuKeys)
            let b = button_named(nv, b"ButtonOk");
            let p = pointer(nv);
            if let (Some(b), Some((_, px, py, root))) = (b, p) {
                RS_DBG.fetch_or(1 << 9, SeqCst);
                let (ox, oy, _) = ancestry(nv, b);
                let (bx, by) = (f32at(b + 8) + ox + f32at(b + 0x20), f32at(b + 0xc) + oy + f32at(b + 0x24));
                if let Some(nvm) = &mut NAV { put_cursor(nvm, root, px, py, bx, by); nvm.valid = false; }
                RS_STATE.store(3, SeqCst); RS_AT.store(now.wrapping_add(500) as usize, SeqCst);
            } else { RS_AT.store(now.wrapping_add(300) as usize, SeqCst); }
        }
        3 => {                                       // button down (window centre = no cursor movement), then up
            let c = click_lparam(nv, h, 0.0, 0.0);
            crate::load_lock::lk_click_down(h, c);
            RS_DOWN_AT.store(now as usize, SeqCst);
            RS_STATE.store(4, SeqCst); RS_AT.store(now.wrapping_add(250) as usize, SeqCst);
        }
        4 => {
            // the up only once the game thread has pumped the down (test_saves_respawn: right after the death laptop
            // came up the game's frames were long - its "restart?" box took ~6 s to follow the power press - and a
            // down + up 250 ms apart by the clock came through in ONE pump: the laptop's poll never saw the button
            // down and the OK click was lost, up to ~15 s of clicks in a row). At most 3 s.
            if !crate::load_lock::lk_click_pumped() && now.wrapping_sub(RS_DOWN_AT.load(SeqCst) as u32) < 3000 {
                RS_AT.store(now.wrapping_add(50) as usize, SeqCst); return;
            }
            let c = click_lparam(nv, h, 0.0, 0.0);
            crate::load_lock::lk_post(h, 0x0202, 0, c);
            RS_STATE.store(5, SeqCst); RS_AT.store(now.wrapping_add(RS_OK_CHECK_MS) as usize, SeqCst);
        }
        5 => {
            // the click is checked: test_saves_respawn (2 of 6 runs) - the OK click on the death laptop's "restart?" box
            // was lost (state 4), the box stayed up, and this went idle as if the restart had started: the load's phase 2
            // then pressed power at the box for 120 s, no restart. OK still shown = click it again.
            if button_shown(nv, b"ButtonOk") && RS_RECLICK_N.load(SeqCst) < RS_RECLICK_MAX {
                RS_RECLICKS.fetch_add(1, SeqCst); RS_RECLICK_N.fetch_add(1, SeqCst);
                RS_STATE.store(2, SeqCst); RS_AT.store(now as usize, SeqCst);
            } else { RS_STATE.store(0, SeqCst); }
        }
        _ => RS_STATE.store(0, SeqCst),
    }
}

// ---- QuitLevel: the game's own instant restart (owner, 2026-12-09: "in the vanilla game, there's a hotkey that instantly
// restarts the mission. So we should be doing that call and not killing the player manually"). HitmanDlc's LevelControl
// action "QuitLevel" = Shift+Esc (tasks/notes/re-quick-restart.md) pops the mission and pushes <level>_Pre, which reloads
// it and lands on the briefing laptop: no death, no death screen, no "restart?" box. Its key table is fed by window
// messages, so the keys go straight to the ORIGINAL window proc on the game thread (window.rs swallows the player's
// Shift+Esc; the input lock (load_lock.rs) sits in front of that and never sees these). The ups follow once the old 47
// is gone (or after QL_UP_MS); if he is still there after QL_FALLBACK_MS (a level with no _Pre entry), the old kill +
// death screen route runs. [Saves] QuitLevelRestart=0 = the old route always.
pub(crate) static QL_ON: AtomicUsize = AtomicUsize::new(1);
static QL_AT: AtomicUsize = AtomicUsize::new(0);           // tick (min 1) when the keys went down (0 = none running)
static QL_HERO: AtomicUsize = AtomicUsize::new(0);         // 47 then
static QL_UP: AtomicUsize = AtomicUsize::new(0);           // the ups were sent (1) / posted (2)
static QL_LOAD: AtomicUsize = AtomicUsize::new(0);         // 1 = a load's (checkpoint.rs phases run on), 0 = QuickRestart
static QL_STATS: AtomicUsize = AtomicUsize::new(0);        // tests: started | gone << 8 | fallbacks << 16 | ms to gone (last) << 20 (capped)
const QL_UP_MS: u32 = 1000;
const QL_FALLBACK_MS: u32 = 5000;
pub(crate) const WM_CK_QL_UP: usize = 20;
pub(crate) const WM_CK_QL_FALL: usize = 21;
#[no_mangle]
pub extern "system" fn c47menu_ql_stats() -> usize { QL_STATS.load(SeqCst) }
#[no_mangle]
pub extern "system" fn c47menu_ql_set(on: usize) -> usize { QL_ON.swap(on, SeqCst) }
// Test hook (Q55, test_quick_restart): 1 = ql_start takes an EVEN tick and the worker's check runs in that same tick
// (ql_tick right after the stamp), the case where a `now | 1` stamp read one ms in the future (u32::MAX elapsed) and
// went straight to WM_CK_QL_FALL, the slow kill restart, about every second F9 / F11; 2 = the same with the pre-Q55
// `now | 1` stamp (tests/mutate.py only: the test must go red). 0 = off (always, outside tests).
static QL_SAME_TICK: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_ql_same_tick(mode: usize) -> usize { QL_SAME_TICK.swap(mode, SeqCst) }

unsafe fn ql_keys(h: usize, down: bool) {
    let call = match crate::laptop::CALL_PROC { Some(c) => c, None => return };
    let old = crate::laptop::OLD_PROC.load(SeqCst);
    if old == 0 { return; }
    let (sh, esc) = (1isize | 0x2a << 16, 1isize | 0x01 << 16);
    if down {
        call(old, h, 0x0100, 0x10, sh);
        call(old, h, 0x0100, 0x1b, esc);
    } else {
        let up = (3isize << 30) as i32 as isize;                // previous state down, transition up
        call(old, h, 0x0101, 0x1b, esc | up);
        call(old, h, 0x0101, 0x10, sh | up);
    }
}

/// Game thread: start the QuitLevel restart. false = not possible here (off, no 47, one already running): use the kill.
pub(crate) unsafe fn ql_start(h: usize, load: bool) -> bool {
    if QL_ON.load(SeqCst) == 0 || QL_AT.load(SeqCst) != 0 { return false; }
    let nv = match &NAV { Some(n) => n, None => return false };
    let hr = hero(nv);
    if hr == 0 || !ok(hr, 0x3030) || ((hr + 0x3024) as *const i32).read_unaligned() <= 0 { return false; }
    let now = match TICKS { Some(t) => t(), None => return false };
    if crate::laptop::CALL_PROC.is_none() || crate::laptop::OLD_PROC.load(SeqCst) == 0 { return false; }
    QL_HERO.store(hr, SeqCst); QL_UP.store(0, SeqCst); QL_LOAD.store(load as usize, SeqCst);
    RS_HWND.store(h, SeqCst);
    crate::saves::db_forget();                                   // the next copy of the level has its own
    let same = QL_SAME_TICK.load(SeqCst);
    let now = if same != 0 { (now & !1).max(2) } else { now };
    // not now | 1: for an even now that is one ms AHEAD, so a ql_tick in the same tick read u32::MAX ms (Q55)
    QL_AT.store(if same == 2 { now as usize + 1 } else { now.max(1) as usize }, SeqCst);   // (+ 1: the old | 1 of this even now)
    QL_STATS.fetch_add(1, SeqCst);
    ql_keys(h, true);
    if same != 0 { ql_tick(now); }                              // the worker's check, same tick (test hook above)
    true
}

/// Game thread (checkpoint.rs ck_message): WM_CK_QL_UP / WM_CK_QL_FALL.
pub(crate) unsafe fn ql_message(h: usize, wp: usize) {
    if QL_UP.swap(1, SeqCst) != 1 { ql_keys(h, false); }
    if wp != WM_CK_QL_FALL { return; }
    QL_AT.store(0, SeqCst);
    // the reload may just be late (a slow frame): 47 already gone = it worked, the load's phases go on
    let nv = match &NAV { Some(n) => n, None => return };
    let hr = hero(nv);
    if hr != QL_HERO.load(SeqCst) || hr == 0 { QL_STATS.fetch_add(1 << 8, SeqCst); return; }
    QL_STATS.fetch_add(1 << 16, SeqCst);
    // the old route: 47 dies, restart.rs presses through the death screen and the laptop's restart box
    if !rs_kill() { return; }                                   // (dead already: the death route runs by itself; phase 2 waits)
    let now = match TICKS { Some(t) => t(), None => return };
    RS_HWND.store(h, SeqCst); RS_AT.store(now.wrapping_add(2500) as usize, SeqCst);
    if QL_LOAD.load(SeqCst) != 0 {
        RS_UNTIL.store(now.wrapping_add(RS_BUDGET_MS) as usize, SeqCst); RS_STATE.store(1, SeqCst);
        CK_PHASE.store(1, SeqCst); CK_RUN_SINCE.store(0, SeqCst);
    } else {
        RS_UNTIL.store(now.wrapping_add(60_000) as usize, SeqCst); RS_STATE.store(1, SeqCst);
    }
}

/// Worker tick: send the ups once the old 47 is gone; fall back to the kill when nothing happened.
pub(crate) unsafe fn ql_tick(now: u32) {
    let at = QL_AT.load(SeqCst);
    if at == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => { QL_AT.store(0, SeqCst); return } };
    let h = RS_HWND.load(SeqCst);
    let el = now.wrapping_sub(at as u32);
    let hr = hero(nv);
    let gone = hr != QL_HERO.load(SeqCst) || hr == 0 || !ok(hr, 0x3030) || ((hr + 0x3024) as *const i32).read_unaligned() <= 0;
    if gone {
        if QL_UP.load(SeqCst) == 0 { QL_UP.store(2, SeqCst); (nv.post.unwrap())(h, WM_CK, WM_CK_QL_UP, 0); }
        let ms = (el.min(4095) as usize) << 20;
        QL_STATS.store((QL_STATS.load(SeqCst) & 0xffff_f) + (1 << 8) | ms, SeqCst);
        QL_AT.store(0, SeqCst);
        return;
    }
    if el > QL_FALLBACK_MS { QL_AT.store(0, SeqCst); QL_UP.store(2, SeqCst); (nv.post.unwrap())(h, WM_CK, WM_CK_QL_FALL, 0); return; }
    if el > QL_UP_MS && QL_UP.load(SeqCst) == 0 { QL_UP.store(2, SeqCst); (nv.post.unwrap())(h, WM_CK, WM_CK_QL_UP, 0); }
}
