//! c47menu: HUD on / off (F4) and the centre dot (owner's playtest 005 / 015 notes).
//!
//! The game's own HUD is always up (the old auto-hide mode is gone for good: owner, playtest 015). HUDToggleKey (F4)
//! hides / shows the whole HUD for this session; CenterDot=0 hides the small centre dot.
//!
//! The stock HUD is the ZWindows tree IngameDisplay/NEWWeaponDisplay (tools/scratch/hud_tree_probe.py): health,
//! armor, the ACTION panel, item + ammo, compass, item list. Hiding it with the window's own vfunc 0x214 does not
//! stick (the game shows parts again every frame; scratch/hud_hide_probe.py), so F4 moves it far off screen (+8 = x
//! relative to the parent) and puts it back where it was: the game's own show / hide logic is never touched. The dot
//! is the 3D object CrossHair (MainSetup's scene global; its picture child changes with the weapon): CenterDot=0 (or
//! F4) hides it with vfunc 0x214(1) on the game thread whenever the game shows it.
//! ini c47menu.ini [HUD] HUDToggleKey=115 (VK, 0 = off), CenterDot=1 (0 = off).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static HUD_DOT: AtomicUsize = AtomicUsize::new(1);      // 1 centre dot shown, 0 hidden
pub(crate) static HUD_OFF: AtomicUsize = AtomicUsize::new(0);      // 1 = the whole HUD hidden (HUDToggleKey, F4)
pub(crate) static HUD_KEY: AtomicUsize = AtomicUsize::new(0x73);   // [HUD] HUDToggleKey (VK; 0 = off)

const OFF: f32 = 20000.0;                                           // how far off screen the hidden HUD goes
static mut WIN: usize = 0;                                          // NEWWeaponDisplay (the whole HUD: F4)
static mut WIN_VT: usize = 0;
static mut ORIG_X: f32 = 0.0;
static mut MOVED: bool = false;
static mut XH: [usize; 2] = [0; 2];                                 // CrossHair objects (3D)
static mut XH_VT: [usize; 2] = [0; 2];
static mut XH_HID: [bool; 2] = [false; 2];                          // hidden by us (shown again if CenterDot goes back to 1)

static HUD_CUI: AtomicUsize = AtomicUsize::new(0);
static HUD_SCAN_AT: AtomicUsize = AtomicUsize::new(0);              // GetTickCount | 1 of the next scan (0 = none due)
static HUD_AT: AtomicUsize = AtomicUsize::new(0);
static DOT_POST_AT: AtomicUsize = AtomicUsize::new(0);
static HUD_DBG: AtomicUsize = AtomicUsize::new(0);                  // test export (c47menu_hud)
static HUD_SCANS: AtomicUsize = AtomicUsize::new(0);
static DOT_HIDES: AtomicUsize = AtomicUsize::new(0);

/// Window hook, key down (first press) in a mission: HUDToggleKey (F4) hides / shows the whole HUD (owner,
/// playtest 015): NEWWeaponDisplay (health, armor, ACTION panel, item + ammo, compass, item list) and the centre
/// dot; the mod's own HUD reads HUD_OFF too (rating.rs SA circle, meter.rs suspicion meter, firemode.rs label). For this session only; every start begins with the HUD shown. True = taken.
pub(crate) fn hud_key(wp: usize) -> bool {
    let k = HUD_KEY.load(SeqCst);
    if k == 0 || wp != k { return false; }
    HUD_OFF.fetch_xor(1, SeqCst);
    HUD_FAST.store(1, SeqCst);
    true
}
static HUD_FAST: AtomicUsize = AtomicUsize::new(0);                // F4 pressed: scan without the new-mission wait
/// Test export: whole HUD hidden by F4 (bit 0) | NEWWeaponDisplay moved off screen (bit 1); `set` 0/1 sets it.
#[no_mangle]
pub extern "system" fn c47menu_hud_off(set: usize) -> usize {
    if set <= 1 { HUD_OFF.store(set, SeqCst); }
    HUD_OFF.load(SeqCst) | (unsafe { MOVED } as usize) << 1
}

pub(crate) fn hud_init(dot: u32, key: u32) {
    HUD_KEY.store(key as usize & 0xff, SeqCst);
    HUD_DOT.store((dot != 0) as usize, SeqCst);
}

unsafe fn name_is(p: usize, want: &[u8]) -> bool {
    let nm = u32at(p + 0x34);
    ok(nm, want.len()) && core::slice::from_raw_parts(nm as *const u8, want.len()) == want
}

/// One pass over the object table: NEWWeaponDisplay (inside a ZWindows tree - the level's IngameDisplayItems
/// template has the same names) and the CrossHair objects. True = the HUD window was found.
unsafe fn scan(nv: &Nav) -> bool {
    HUD_SCANS.fetch_add(1, SeqCst);
    let mut w = 0usize;
    let mut xh = [0usize; 2];
    for_objects(nv, &mut |p| {
        let par = u32at(p + 0x44);
        if par == 0 || !ok(par, 0x48) { return; }
        if w == 0 && name_is(p, b"NEWWeaponDisplay\0") && name_is(par, b"IngameDisplay\0") && ancestry(nv, p).2 != 0 { w = p; }
        if name_is(p, b"CrossHair\0") && name_is(par, b"AllLevels/MainSetup.zip\0") {
            if xh[0] == 0 { xh[0] = p; } else if xh[1] == 0 { xh[1] = p; }
        }
    });
    WIN = w; WIN_VT = if w != 0 { u32at(w) } else { 0 };
    // the HUD this moved off screen before its pointers were dropped (a pause, see hud_drop): put back later
    let x = if w != 0 { f32at(w + 8) } else { 0.0 };
    if w != 0 && x < -OFF * 0.5 { MOVED = true; ORIG_X = x + OFF; } else { MOVED = false; }
    for i in 0..2 { XH[i] = xh[i]; XH_VT[i] = if xh[i] != 0 { u32at(xh[i]) } else { 0 }; }
    // a dot this hid before its pointers were dropped (Antigravity review: CenterDot Off -> On in the in-mission
    // Options never showed it again): a hidden one found now is ours, so CenterDot=1 shows it (hud_frame)
    if (xh[0] != 0 || xh[1] != 0) && DOT_RECOVER.swap(0, SeqCst) != 0 {
        for i in 0..2 { if xh[i] != 0 && u32at(xh[i] + 0x3c) & SHOWN == 0 { XH_HID[i] = true; } }
    }
    w != 0
}

unsafe fn valid() -> bool { WIN != 0 && ok(WIN, 0x48) && u32at(WIN) == WIN_VT }

/// The HUD shown (put back) or hidden (moved off screen).
unsafe fn place(show: bool) {
    if !valid() { return; }
    let xp = (WIN + 8) as *mut f32;
    let x = xp.read_unaligned();
    if show {
        if MOVED { xp.write_unaligned(ORIG_X); MOVED = false; }
    } else if !MOVED {
        ORIG_X = x; xp.write_unaligned(x - OFF); MOVED = true;
    } else if x != ORIG_X - OFF {                                   // the game placed it again meanwhile
        ORIG_X = x; xp.write_unaligned(x - OFF);
    }
}

/// Forget every cached object pointer (touch nothing): the mission is going away or not running. The next running
/// frame looks again (scan), and a HUD found off screen is taken as ours.
unsafe fn hud_drop() {
    if MOVED { HUD_RECOVER.store(1, SeqCst); }                       // HUD left off screen: a scan must find it
    if XH_HID[0] || XH_HID[1] { HUD_RECOVER.store(1, SeqCst); DOT_RECOVER.store(1, SeqCst); }   // the dot too
    WIN = 0;
    XH = [0; 2]; XH_HID = [false; 2];
    HUD_CUI.store(0, SeqCst); HUD_SCAN_AT.store(0, SeqCst);
}
static HUD_RECOVER: AtomicUsize = AtomicUsize::new(0);              // pointers dropped with the HUD off screen
static DOT_RECOVER: AtomicUsize = AtomicUsize::new(0);              // ... with the dot hidden by us
static HUD_LAST_F: AtomicUsize = AtomicUsize::new(0);              // CUI frame count at the last frame we ran
static HUD_F_AT: AtomicUsize = AtomicUsize::new(0);

/// GAME thread, every SwapBuffers (overlay.rs ov_swap). Saves / checkpoint loads crashed with the boxes moved from
/// the worker thread (main, 2026-12-01: test_checkpoint / test_saves - the level freed under a write). Now every
/// object access is on the game thread, only in frames the mission's CUI was updated in (its objects alive), never
/// while a restart / checkpoint / save load of ours runs.
pub(crate) unsafe fn hud_frame() {
    let off = HUD_OFF.load(SeqCst) == 1;
    let dot = if off { 0 } else { HUD_DOT.load(SeqCst) };          // F4: the centre dot goes with the HUD
    if !off && dot == 1 && !MOVED && !(XH_HID[0] || XH_HID[1]) && HUD_RECOVER.load(SeqCst) == 0 { return; }
    let Some(t) = TICKS else { return };
    let now = t();
    if RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 { hud_drop(); return; }
    let f = CUI_FRAMES.load(SeqCst);
    if f == HUD_LAST_F.load(SeqCst) {                               // no mission frame since the last swap
        if now.wrapping_sub(HUD_F_AT.load(SeqCst) as u32) > 300 && HUD_CUI.load(SeqCst) != 0 { hud_drop(); }
        return;
    }
    HUD_LAST_F.store(f, SeqCst); HUD_F_AT.store(now as usize, SeqCst);
    if now.wrapping_sub(HUD_AT.load(SeqCst) as u32) < 30 { return; }
    HUD_AT.store(now as usize, SeqCst);
    let Some(nv) = &NAV else { return };
    let cui = CUI_PTR.load(SeqCst);
    if cui == 0 { return; }
    if cui != HUD_CUI.load(SeqCst) {                                // a new mission: look again (the old objects are gone)
        HUD_CUI.store(cui, SeqCst);
        WIN = 0; MOVED = false;
        if XH_HID[0] || XH_HID[1] { DOT_RECOVER.store(1, SeqCst); }  // (the same objects may come back: see scan)
        XH = [0; 2]; XH_HID = [false; 2];
        // a new mission: the HUD is built a moment after the CUI; back from a pause (HUD left off screen): look soon.
        // F4 in a running mission (HUD_FAST): look now - nothing tracked the mission before, so the first F4 came
        // here and waited the new-mission 500 ms (wall clock): under load the dot was still up a second later
        // (ship runs of test_hud_toggle)
        let wait = if HUD_FAST.swap(0, SeqCst) != 0 { 0 } else if HUD_RECOVER.load(SeqCst) != 0 { 100 } else { 500 };
        HUD_SCAN_AT.store(now.wrapping_add(wait) as usize | 1, SeqCst);
        HUD_DBG.store(0, SeqCst);
        return;
    }
    let due = HUD_SCAN_AT.load(SeqCst);
    if due != 0 {
        if (now.wrapping_sub(due as u32) as i32) < 0 { return; }
        // found: done; else again in 0.5 s (the HUD is built a moment after the CUI)
        let found = scan(nv);
        HUD_RECOVER.store(0, SeqCst);                               // (scan took an off-screen HUD as ours)
        HUD_SCAN_AT.store(if found { 0 } else { now.wrapping_add(500) as usize | 1 }, SeqCst);
    }
    if WIN != 0 && !valid() { HUD_SCAN_AT.store(now as usize | 1, SeqCst); return; }   // freed: look again
    place(!off);                                                    // F4: everything under NEWWeaponDisplay
    // the centre dot
    let mut dot_up = false;
    for i in 0..2 {
        let x = XH[i];
        if x != 0 && ok(x, 0x48) && u32at(x) == XH_VT[i] && u32at(x + 0x3c) & SHOWN != 0 { dot_up = true; }
    }
    if dot == 0 && dot_up && now.wrapping_sub(DOT_POST_AT.load(SeqCst) as u32) > 100 {
        DOT_POST_AT.store(now as usize, SeqCst); hud_dot_hide();    // (game thread already)
    } else if dot == 1 && (XH_HID[0] || XH_HID[1]) && now.wrapping_sub(DOT_POST_AT.load(SeqCst) as u32) > 100 {
        DOT_POST_AT.store(now as usize, SeqCst); hud_dot_show();    // CenterDot back on: show what we hid
    }
    let found = (WIN != 0) as usize + (0..2).filter(|&i| XH[i] != 0).count();
    HUD_DBG.store(found | (!off as usize) << 8 | (dot_up as usize) << 10 | (MOVED as usize) << 11, SeqCst);
}

/// Game thread (WM_CK 7): hide the shown CrossHair object(s).
pub(crate) unsafe fn hud_dot_hide() {
    if (HUD_DOT.load(SeqCst) != 0 && HUD_OFF.load(SeqCst) == 0) || NAV.is_none() { return; }
    for i in 0..2 {
        let x = XH[i];
        if x == 0 || !ok(x, 0x48) || u32at(x) != XH_VT[i] || u32at(x + 0x3c) & SHOWN == 0 { continue; }
        let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(x) + 0x214));
        f(x, 1); XH_HID[i] = true;
        DOT_HIDES.fetch_add(1, SeqCst);
    }
}

/// Game thread (WM_CK 8): CenterDot is on again - show the CrossHair object(s) this hid.
pub(crate) unsafe fn hud_dot_show() {
    if HUD_DOT.load(SeqCst) == 0 || HUD_OFF.load(SeqCst) != 0 || NAV.is_none() { return; }
    for i in 0..2 {
        let x = XH[i];
        if !XH_HID[i] { continue; }
        XH_HID[i] = false;
        if x == 0 || !ok(x, 0x48) || u32at(x) != XH_VT[i] { continue; }
        let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(x) + 0x214));
        f(x, 0);
    }
}

/// Test export: HUD window + dots found (low byte) | HUD on (not F4) << 8 | dot up << 10
/// | NEWWeaponDisplay moved off << 11 | scans << 16 | dot hides << 24 (updated only while F4 / CenterDot=0 is in use).
#[no_mangle]
pub extern "system" fn c47menu_hud() -> usize {
    HUD_DBG.load(SeqCst) | (HUD_SCANS.load(SeqCst) & 0xff) << 16 | (DOT_HIDES.load(SeqCst) & 0xff) << 24
}
/// Test export: dot recovery pending | ours hidden (2 bits) << 1 | found (2 bits) << 3 | shown (2 bits) << 5.
#[no_mangle]
pub extern "system" fn c47menu_hud_dot() -> usize {
    unsafe {
        let s = |i: usize| XH[i] != 0 && ok(XH[i], 0x48) && u32at(XH[i] + 0x3c) & SHOWN != 0;
        DOT_RECOVER.load(SeqCst) | (XH_HID[0] as usize) << 1 | (XH_HID[1] as usize) << 2 | ((XH[0] != 0) as usize) << 3
            | ((XH[1] != 0) as usize) << 4 | (s(0) as usize) << 5 | (s(1) as usize) << 6
    }
}
/// Test export: CenterDot (0/1) set live, as the options page does; returns it.
#[no_mangle]
pub extern "system" fn c47menu_hud_set(dot: usize) -> usize {
    HUD_DOT.store(dot & 1, SeqCst);
    HUD_DOT.load(SeqCst)
}
