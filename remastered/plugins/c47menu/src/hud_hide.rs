//! c47menu: HUD auto-hide (owner's playtest 005 notes; tasks/SPEC_OPTIONS_AND_HUD.md section 4).
//!
//! By default nothing is on screen in a mission but the small centre dot (which can be turned off too). The health
//! box shows while 47 is hurt or in a fight (he or anyone else fired) and stays CombatHoldMs after the last of it;
//! the weapon box (the item in hand + the ammo) shows while the item menu is open and WeaponHoldMs after 47 changes
//! the item in hand or fires. A guard in a fight without shots (attacking / chasing 47) counts as a fight too. The ACTION panel, the compass, the item menu, subtitles and the suspicion meter are
//! left to the game / their own switches.
//!
//! The stock HUD is the ZWindows tree IngameDisplay/NEWWeaponDisplay (tools/scratch/hud_tree_probe.py):
//! ActionGroup/{HitmanLogo, Health, Armor} = the health box (ActionGroup/InformationDisplay = the ACTION panel,
//! kept), ActiveGroup (the item's name) + AmmoDisplay = the weapon box. Hiding them with the windows' own vfunc 0x214
//! does not stick (the game shows AmmoDisplay again every frame; scratch/hud_hide_probe.py), so a hidden box is moved
//! far off screen (+8 = x relative to the parent) and put back where it was: the game's own show / hide logic is
//! never touched. The dot is the 3D object CrossHair (MainSetup's scene global; its picture child changes with the
//! weapon): CenterDot=0 hides it with vfunc 0x214(1) on the game thread whenever the game shows it (WM_CK 7).
//! Shots: the FirstShotAccurate hook (shot.rs) counts every shot and 47's own; 47's health = hero +0x3024, the item
//! in hand = hero +0x4c. ini c47menu.ini [HUD] HUDMode=1 (0 = the stock HUD), CenterDot=1 (0 = off),
//! CombatHoldMs=6000, WeaponHoldMs=3000.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static HUD_MODE: AtomicUsize = AtomicUsize::new(0);     // 0 stock, 1 auto-hide
pub(crate) static HUD_DOT: AtomicUsize = AtomicUsize::new(1);      // 1 centre dot shown, 0 hidden
static HOLD_HEALTH: AtomicUsize = AtomicUsize::new(6000);
static HOLD_WEAPON: AtomicUsize = AtomicUsize::new(3000);

const NW: usize = 5;                                                // HitmanLogo, Health, Armor | ActiveGroup, AmmoDisplay
const WIN_NAMES: [(&[u8], &[u8]); NW] = [(b"HitmanLogo\0", b"ActionGroup\0"), (b"Health\0", b"ActionGroup\0"),
    (b"Armor\0", b"ActionGroup\0"), (b"ActiveGroup\0", b"NEWWeaponDisplay\0"), (b"AmmoDisplay\0", b"NEWWeaponDisplay\0")];
const OFF: f32 = 20000.0;                                           // how far off screen a hidden box goes
static mut WIN: [usize; NW] = [0; NW];
static mut WIN_VT: [usize; NW] = [0; NW];
static mut ORIG_X: [f32; NW] = [0.0; NW];
static mut MOVED: [bool; NW] = [false; NW];
static mut XH: [usize; 2] = [0; 2];                                 // CrossHair objects (3D)
static mut XH_VT: [usize; 2] = [0; 2];
static mut XH_HID: [bool; 2] = [false; 2];                          // hidden by us (shown again if CenterDot goes back to 1)
static mut HERO: usize = 0;
static mut HERO_VTX: usize = 0;

static HUD_CUI: AtomicUsize = AtomicUsize::new(0);
static HUD_SCAN_AT: AtomicUsize = AtomicUsize::new(0);              // GetTickCount | 1 of the next scan (0 = none due)
static HUD_AT: AtomicUsize = AtomicUsize::new(0);
static mut LAST_HP: i32 = 0;
static mut LAST_AR: i32 = 0;
static mut LAST_ITEM: usize = 0;
static mut LAST_ANY: usize = 0;
static mut LAST_HERO_SHOTS: usize = 0;
static mut HEALTH_UNTIL: u32 = 0;
static mut WEAPON_UNTIL: u32 = 0;
static DOT_POST_AT: AtomicUsize = AtomicUsize::new(0);
static HUD_DBG: AtomicUsize = AtomicUsize::new(0);                  // test export (c47menu_hud)
static HUD_SCANS: AtomicUsize = AtomicUsize::new(0);
static DOT_HIDES: AtomicUsize = AtomicUsize::new(0);

// A guard in a fight without shots (chasing / closing in on 47): the script native Ctrl.AttackingTarget, called all
// through Guard.sdl's AttackTarget states (and its QueryAttackTarget event), is the thunk HitmanDlc 0xfd93a40
// `mov eax,[ecx] ; jmp [eax+0x3b4]` (registered at 0xfd91418: push sig, push "AttackingTarget", push 0xfd93a40;
// scratch/attacking_native_probe.py). The thunk is detoured to count the calls (8 bytes, int3 padding behind).
const AT_SITE: usize = 0x0fd9_3a40;
const AT_ORIG: [u8; 8] = [0x8b, 0x01, 0xff, 0xa0, 0xb4, 0x03, 0x00, 0x00];
pub(crate) static ATTACKS: AtomicUsize = AtomicUsize::new(0);
static mut LAST_ATTACKS: usize = 0;

pub(crate) unsafe fn hud_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = rb(AT_SITE, PREF_BASE, dlc);
    if !same(site as *const u8, &AT_ORIG) { return false; }
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0xff, 0x05]); c.u32(ATTACKS.as_ptr() as usize);          // inc dword [ATTACKS]
    c.put(&AT_ORIG);                                                  // mov eax,[ecx] ; jmp [eax+0x3b4]
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let mut j = [0xe9, 0, 0, 0, 0, 0x90, 0x90, 0x90];
    j[1..5].copy_from_slice(&((mem as i32) - (site as i32 + 5)).to_le_bytes());
    write(site as *mut u8, &j, vprot, fic)
}
/// Test export: Ctrl.AttackingTarget calls so far.
#[no_mangle]
pub extern "system" fn c47menu_attacks() -> usize { ATTACKS.load(SeqCst) }

pub(crate) fn hud_init(mode: u32, dot: u32, hold_health: u32, hold_weapon: u32) {
    HUD_MODE.store(if mode == 1 { 1 } else { 0 }, SeqCst);
    HUD_DOT.store((dot != 0) as usize, SeqCst);
    if hold_health > 0 && hold_health < 600_000 { HOLD_HEALTH.store(hold_health as usize, SeqCst); }
    if hold_weapon > 0 && hold_weapon < 600_000 { HOLD_WEAPON.store(hold_weapon as usize, SeqCst); }
}

unsafe fn name_is(p: usize, want: &[u8]) -> bool {
    let nm = u32at(p + 0x34);
    ok(nm, want.len()) && core::slice::from_raw_parts(nm as *const u8, want.len()) == want
}

/// One pass over the object table: the HUD boxes (inside a ZWindows tree - the level's IngameDisplayItems template
/// has the same names), the CrossHair objects and 47.
unsafe fn scan(nv: &Nav) -> bool {
    HUD_SCANS.fetch_add(1, SeqCst);
    let pv = rl(nv, VT_PLAYER);
    let mut w = [0usize; NW];
    let mut xh = [0usize; 2];
    let mut hero = 0usize;
    for_objects(nv, &mut |p| {
        let vt = u32at(p);
        if vt == pv { if hero == 0 { hero = p; } return; }
        let par = u32at(p + 0x44);
        if par == 0 || !ok(par, 0x48) { return; }
        for (i, (n, pn)) in WIN_NAMES.iter().enumerate() {
            if w[i] == 0 && name_is(p, n) && name_is(par, pn) && ancestry(nv, p).2 != 0 { w[i] = p; }
        }
        if name_is(p, b"CrossHair\0") && name_is(par, b"AllLevels/MainSetup.zip\0") {
            if xh[0] == 0 { xh[0] = p; } else if xh[1] == 0 { xh[1] = p; }
        }
    });
    for i in 0..NW {
        WIN[i] = w[i]; WIN_VT[i] = if w[i] != 0 { u32at(w[i]) } else { 0 };
        // a box this moved off screen before its pointers were dropped (a pause, see hud_drop): put back later
        let x = if w[i] != 0 { f32at(w[i] + 8) } else { 0.0 };
        if w[i] != 0 && x < -OFF * 0.5 { MOVED[i] = true; ORIG_X[i] = x + OFF; } else { MOVED[i] = false; }
    }
    for i in 0..2 { XH[i] = xh[i]; XH_VT[i] = if xh[i] != 0 { u32at(xh[i]) } else { 0 }; }
    // a dot this hid before its pointers were dropped (Antigravity review: CenterDot Off -> On in the in-mission
    // Options never showed it again): a hidden one found now is ours, so CenterDot=1 shows it (hud_frame)
    if (xh[0] != 0 || xh[1] != 0) && DOT_RECOVER.swap(0, SeqCst) != 0 {
        for i in 0..2 { if xh[i] != 0 && u32at(xh[i] + 0x3c) & SHOWN == 0 { XH_HID[i] = true; } }
    }
    HERO = hero; HERO_VTX = pv;
    if hero != 0 && ok(hero, 0x3030) {
        LAST_HP = ((hero + 0x3024) as *const i32).read_unaligned();
        LAST_AR = ((hero + 0x3028) as *const i32).read_unaligned();
        LAST_ITEM = u32at(hero + 0x4c);
    }
    LAST_ANY = SHOT_ANY.load(SeqCst); LAST_HERO_SHOTS = SHOT_HERO.load(SeqCst); LAST_ATTACKS = ATTACKS.load(SeqCst);
    HEALTH_UNTIL = 0; WEAPON_UNTIL = 0;
    w[1] != 0 && w[3] != 0 && w[4] != 0 && hero != 0
}

unsafe fn valid(i: usize) -> bool { WIN[i] != 0 && ok(WIN[i], 0x48) && u32at(WIN[i]) == WIN_VT[i] }

/// Box i shown (put back) or hidden (moved off screen).
unsafe fn place(i: usize, show: bool) {
    if !valid(i) { return; }
    let xp = (WIN[i] + 8) as *mut f32;
    let x = xp.read_unaligned();
    if show {
        if MOVED[i] { xp.write_unaligned(ORIG_X[i]); MOVED[i] = false; }
    } else if !MOVED[i] {
        ORIG_X[i] = x; xp.write_unaligned(x - OFF); MOVED[i] = true;
    } else if x != ORIG_X[i] - OFF {                                // the game placed it again meanwhile
        ORIG_X[i] = x; xp.write_unaligned(x - OFF);
    }
}

/// Forget every cached object pointer (touch nothing): the mission is going away or not running. The next running
/// frame looks again (scan), and a box found off screen is taken as ours.
unsafe fn hud_drop() {
    if (0..NW).any(|i| MOVED[i]) { HUD_RECOVER.store(1, SeqCst); }   // boxes left off screen: a scan must find them
    if XH_HID[0] || XH_HID[1] { HUD_RECOVER.store(1, SeqCst); DOT_RECOVER.store(1, SeqCst); }   // the dot too
    for i in 0..NW { WIN[i] = 0; }
    XH = [0; 2]; XH_HID = [false; 2]; HERO = 0;
    HUD_CUI.store(0, SeqCst); HUD_SCAN_AT.store(0, SeqCst);
}
static HUD_RECOVER: AtomicUsize = AtomicUsize::new(0);              // pointers dropped with boxes off screen
static DOT_RECOVER: AtomicUsize = AtomicUsize::new(0);              // ... with the dot hidden by us
static HUD_LAST_F: AtomicUsize = AtomicUsize::new(0);              // CUI frame count at the last frame we ran
static HUD_F_AT: AtomicUsize = AtomicUsize::new(0);

/// GAME thread, every SwapBuffers (overlay.rs ov_swap). Saves / checkpoint loads crashed with the boxes moved from
/// the worker thread (main, 2026-12-01: test_checkpoint / test_saves - the level freed under a write). Now every
/// object access is on the game thread, only in frames the mission's CUI was updated in (its objects alive), never
/// while a restart / checkpoint / save load of ours runs.
pub(crate) unsafe fn hud_frame() {
    let mode = HUD_MODE.load(SeqCst);
    let dot = HUD_DOT.load(SeqCst);
    if mode == 0 && dot == 1 && !(0..NW).any(|i| MOVED[i]) && !(XH_HID[0] || XH_HID[1])
        && HUD_RECOVER.load(SeqCst) == 0 { return; }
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
        for i in 0..NW { WIN[i] = 0; MOVED[i] = false; }
        if XH_HID[0] || XH_HID[1] { DOT_RECOVER.store(1, SeqCst); }  // (the same objects may come back: see scan)
        XH = [0; 2]; XH_HID = [false; 2]; HERO = 0;
        // a new mission: the HUD is built a moment after the CUI; back from a pause (boxes left off screen): look soon
        let wait = if HUD_RECOVER.load(SeqCst) != 0 { 100 } else { 500 };
        HUD_SCAN_AT.store(now.wrapping_add(wait) as usize | 1, SeqCst);
        HUD_DBG.store(0, SeqCst);
        return;
    }
    let due = HUD_SCAN_AT.load(SeqCst);
    if due != 0 {
        if (now.wrapping_sub(due as u32) as i32) < 0 { return; }
        // all found: done; else again in 0.5 s (the HUD is built a moment after the CUI)
        let all = scan(nv);
        HUD_RECOVER.store(0, SeqCst);                               // (scan took any off-screen box as ours)
        HUD_SCAN_AT.store(if all { 0 } else { now.wrapping_add(500) as usize | 1 }, SeqCst);
    }
    if (0..NW).any(|i| WIN[i] != 0 && !valid(i)) { HUD_SCAN_AT.store(now as usize | 1, SeqCst); return; }   // freed: look again
    // what happened since the last tick
    let hero = HERO;
    if hero != 0 && ok(hero, 0x3030) && u32at(hero) == HERO_VTX {
        let hp = ((hero + 0x3024) as *const i32).read_unaligned();
        let ar = ((hero + 0x3028) as *const i32).read_unaligned();
        if hp < LAST_HP || ar < LAST_AR { HEALTH_UNTIL = now.wrapping_add(HOLD_HEALTH.load(SeqCst) as u32) | 1; }
        LAST_HP = hp; LAST_AR = ar;
        let it = u32at(hero + 0x4c);
        if it != LAST_ITEM { WEAPON_UNTIL = now.wrapping_add(HOLD_WEAPON.load(SeqCst) as u32) | 1; LAST_ITEM = it; }
    }
    let (any, mine) = (SHOT_ANY.load(SeqCst), SHOT_HERO.load(SeqCst));
    if any != LAST_ANY { HEALTH_UNTIL = now.wrapping_add(HOLD_HEALTH.load(SeqCst) as u32) | 1; LAST_ANY = any; }
    let at = ATTACKS.load(SeqCst);                                  // a guard attacking (chasing / closing in)
    if at != LAST_ATTACKS { HEALTH_UNTIL = now.wrapping_add(HOLD_HEALTH.load(SeqCst) as u32) | 1; LAST_ATTACKS = at; }
    if mine != LAST_HERO_SHOTS { WEAPON_UNTIL = now.wrapping_add(HOLD_WEAPON.load(SeqCst) as u32) | 1; LAST_HERO_SHOTS = mine; }
    let list = qi_list(nv);
    if list != 0 && u32at(list + 0x3c) & SHOWN != 0 { WEAPON_UNTIL = now.wrapping_add(HOLD_WEAPON.load(SeqCst) as u32) | 1; }
    let live = |t: u32| t != 0 && (t.wrapping_sub(now) as i32) > 0;
    let show_health = mode == 0 || live(HEALTH_UNTIL);
    let show_weapon = mode == 0 || live(WEAPON_UNTIL);
    for i in 0..NW { place(i, if i < 3 { show_health } else { show_weapon }); }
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
    let found = (0..NW).filter(|&i| WIN[i] != 0).count() + (0..2).filter(|&i| XH[i] != 0).count();
    HUD_DBG.store(found | (show_health as usize) << 8 | (show_weapon as usize) << 9 | (dot_up as usize) << 10
                  | (MOVED[1] as usize) << 11 | (MOVED[4] as usize) << 12, SeqCst);
}

/// Game thread (WM_CK 7): hide the shown CrossHair object(s).
pub(crate) unsafe fn hud_dot_hide() {
    if HUD_DOT.load(SeqCst) != 0 || NAV.is_none() { return; }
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
    if HUD_DOT.load(SeqCst) == 0 || NAV.is_none() { return; }
    for i in 0..2 {
        let x = XH[i];
        if !XH_HID[i] { continue; }
        XH_HID[i] = false;
        if x == 0 || !ok(x, 0x48) || u32at(x) != XH_VT[i] { continue; }
        let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(x) + 0x214));
        f(x, 0);
    }
}

/// Test export: boxes + dots found (low byte) | health shown << 8 | weapon shown << 9 | dot up << 10
/// | Health moved off << 11 | AmmoDisplay moved off << 12 | scans << 16 | dot hides << 24.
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
/// Test / options: HUDMode (0 stock, 1 auto-hide) | CenterDot << 8 (the options page sets them live).
#[no_mangle]
pub extern "system" fn c47menu_hud_set(mode: usize, dot: usize) -> usize {
    HUD_MODE.store(mode & 1, SeqCst); HUD_DOT.store(dot & 1, SeqCst);
    HUD_MODE.load(SeqCst) | HUD_DOT.load(SeqCst) << 8
}
