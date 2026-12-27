//! c47menu: mission failed waits for the player (playtest 004: "remove the countdown timer that auto-restarts the
//! mission"; tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md section 8).
//!
//! What the game does when 47 dies (`scratch/death_watch.py`, real route into C1_2, 47 ended like a fatal hit): a
//! camera cut-sequence on the body for ~19 s, then LevelControl's TerminateLevel (HitmanDlc 0xfd07030, virtual: slot
//! +0x230 of LevelControl's vtable 0xfeb2010, the same function in 10 vtable slots of its subclasses) logs
//! "Terminatelevel", pops the mission and pushes the briefing laptop's mission status - no input asked.
//! TerminateLevel itself tells success from failure: [this+0x1d0] != 0 -> status 6; [this+0x144] >= 4 = done, else
//! status 3 = failed.
//! Here every slot holding TerminateLevel points at `dh_terminate`: a FAILED end (not the plugin's own restart or
//! checkpoint load, which go the death route on purpose) is held - the body stays on screen with "Mission failed -
//! press Enter (or click) to continue" - until the Accept action (Enter / Space / E / the left click; the pad's A and
//! RT post E and the click), which calls the original on the game thread (the window hook). ini [Menu]
//! WaitAfterDeath=1 (0 = the game's own timer).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const TERMINATE: usize = 0x0fd0_7030;
const VT_LO: usize = 0x0feb_0000;                     // HitmanDlc's vtables (preferred addresses) - scanned for slots
const VT_HI: usize = 0x0feb_8000;
pub(crate) static DH_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static DH_HELD: AtomicUsize = AtomicUsize::new(0);      // the LevelControl whose failed end waits (0 = none)
static DH_SLOTS: AtomicUsize = AtomicUsize::new(0);                 // slots hooked
static DH_HOLDS: AtomicUsize = AtomicUsize::new(0);                 // tests: failed ends held
static DH_RELEASES: AtomicUsize = AtomicUsize::new(0);              // tests: released by the player
static mut DH_ORIG: usize = 0;
// Review (Antigravity, 2026-12-01): F9 / F6 load / F10 x2 / Esc -> exit while a failed end waits free that
// LevelControl but the hold stayed - "Mission failed" up in the next mission and the first Accept called the original
// on a dangling pointer. The hold now belongs to the mission it was made in (its CUI): a new CUI, a restart /
// checkpoint / save load starting, or another TerminateLevel forgets it; the release also checks the object first.
static DH_CUI: AtomicUsize = AtomicUsize::new(0);
static DH_FORGOT: AtomicUsize = AtomicUsize::new(0);                // tests: holds dropped with their mission

/// The held end's mission is gone (or going): drop the hold without running it.
pub(crate) fn dh_forget() { rt_screen_end(); unsafe { DH_KEPT = (0, 0); DH_SCENE = (0, 0); } if DH_HELD.swap(0, SeqCst) != 0 { DH_FORGOT.fetch_add(1, SeqCst); } }
/// A FAILED end waits (the death screen). saves.rs asks this, not DH_HELD: an end that is a success waits there too, for the rating screen, and
/// Enter on MISSION COMPLETE loaded the mission's newest save, the respawn of the death screen (Antigravity's review, 2026-12-25).
pub(crate) fn dh_failed_held() -> bool { DH_HELD.load(SeqCst) != 0 && DH_FAILED.load(SeqCst) != 0 }
/// The mission is won: MISSION COMPLETE is up. No save, no load, no save screen then.
pub(crate) fn dh_won() -> bool { DH_HELD.load(SeqCst) != 0 && DH_FAILED.load(SeqCst) == 0 }
/// Won, or the cut scene of leaving plays (47's health is not his own then: never into a save).
pub(crate) fn dh_leaving() -> bool { dh_won() || unsafe { DH_SCENE.0 != 0 } }

static DH_FAILED: AtomicUsize = AtomicUsize::new(0);               // the held end is a failed one (not the rating screen's)
// A mission that ended WELL is over: the world goes on behind the end screen, and at C1_4's boat a guard shot 47 dead while the screen
// was up - "Hitman died", state 3, and Enter led to "Failed" (c14-all, 2026-12-25). While such an end is held 47 keeps the health he
// ended with (dh_keep, every swap), and the state it ended with is put back before the end runs. Not when he was dead already as it began.
static mut DH_KEPT: (i32, i32) = (0, 0);                            // the LevelControl's +0x144 (4 and more = success); 47's health
// The same in the cut scene of leaving: the game has set the mission done (state 4 and more, C1_4 does it as he steps to the boat) and plays
// the scene, the player cannot do anything, the guards on the dock go on firing. Killed in it, the end was Failed or done by chance (which
// came first, the death's or the box's message). Not without a scene: some missions are done long before 47 leaves.
// One volley can take all he has between two pictures (health 36, seen in the same test), so he holds far more than that meanwhile.
const DH_PAD: i32 = 1500;
static mut DH_SCENE: (usize, i32) = (0, 0);                         // 47 and his health as such a scene began (0 = none plays)
unsafe fn dh_keep() {
    let nv = match &NAV { Some(n) => n, None => return };
    let h = sus_hero_ptr(nv);
    if h == 0 || !ok(h, 0x3030) { DH_SCENE = (0, 0); return; }
    // a restart or a load runs: it ends this 47 and gives the next one the health of the save
    if RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 { DH_SCENE = (0, 0); return; }
    let p = (h + 0x3024) as *mut i32; let v = p.read_unaligned();
    if DH_HELD.load(SeqCst) != 0 {
        DH_SCENE = (0, 0);
        if DH_FAILED.load(SeqCst) != 0 || DH_KEPT.1 <= 0 { return; }
    } else {
        let m = crate::respawn::RP_ANY_MISSION.load(SeqCst);
        let on = DH_ON.load(SeqCst) == 1 && m != 0 && still_ours(m) && ((m + 0x144) as *const i32).read_unaligned() >= 4 && crate::skip_hint::cs_playing();
        if !on {                                                     // the scene is over and no end came: his own health again
            if DH_SCENE.0 == h && v > 0 { p.write_unaligned(DH_SCENE.1); }
            DH_SCENE = (0, 0); return;
        }
        if DH_SCENE.0 != h { DH_SCENE = if v > 0 { (h, v) } else { (0, 0) }; }
        if DH_SCENE.0 == 0 { return; }
    }
    if v > 0 && v < DH_PAD { if v > DH_PAD / 2 { DH_SPARED.fetch_add((DH_PAD - v) as usize, SeqCst); } p.write_unaligned(DH_PAD); }
}
static DH_SPARED: AtomicUsize = AtomicUsize::new(0);               // tests: health given back behind end screens
static DH_END_STATE: AtomicUsize = AtomicUsize::new(0);            // tests: +0x144 of the held end that ran last
#[no_mangle]
pub extern "system" fn c47menu_end_spared() -> usize { DH_SPARED.load(SeqCst) }
#[no_mangle]
pub extern "system" fn c47menu_end_state() -> usize { DH_END_STATE.load(SeqCst) }
unsafe fn dh_put_state(this: usize) {
    if DH_FAILED.load(SeqCst) == 0 && ok(this, 0x1d4) && DH_KEPT.0 >= 4 && DH_KEPT.1 > 0 { ((this + 0x144) as *mut i32).write_unaligned(DH_KEPT.0); }
}
fn dh_hold_now(this: usize, failed: bool) {
    if !failed { unsafe {
        let hp = NAV.as_ref().map_or(0, |nv| { let h = sus_hero_ptr(nv); if h != 0 && ok(h, 0x3030) { if DH_SCENE.0 == h { DH_SCENE.1 } else { ((h + 0x3024) as *const i32).read_unaligned() } } else { 0 } });
        DH_KEPT = (((this + 0x144) as *const i32).read_unaligned(), hp);
    } }
    DH_CUI.store(CUI_PTR.load(SeqCst), SeqCst);
    DH_FAILED.store(failed as usize, SeqCst);
    if DH_HELD.swap(this, SeqCst) == 0 {
        DH_HOLDS.fetch_add(1, SeqCst);
        GO_HOLD_AT.store(go_now().max(1) as usize, SeqCst);  // not `| 1`: an even tick put the stamp 1 ms ahead (review 12-23)
    }
}

/// Worker, every tick: the mission the hold was made in is gone (another CUI runs) -> forget it.
pub(crate) fn dh_tick() {
    if DH_HELD.load(SeqCst) == 0 { return; }
    let c = CUI_PTR.load(SeqCst);
    if c != 0 && c != DH_CUI.load(SeqCst) { dh_forget(); }
}

/// Still a live LevelControl-like object: readable, its vtable one of HitmanDlc's (the subclasses hold TerminateLevel
/// in different slots, so not a slot check).
unsafe fn still_ours(this: usize) -> bool {
    if !ok(this, 0x1d4) || DH_DLC == 0 { return false; }
    let vt = u32at(this);
    vt >= rb(VT_LO, PREF_BASE, DH_DLC) && vt < rb(VT_HI, PREF_BASE, DH_DLC)
}
static mut DH_DLC: usize = 0;

/// A deadly fall (more than 5 m, the ground code 0xfdea66c), a script's kill message (LevelControl 0xfd05aa2) and a trap (0xfcc1d71) call the
/// engine's own "47 dies" (hero vfunc 0x920) and leave his health as it was: owner, playtest 044, C2_1 - dead on the ground with health 150. All
/// that asks "health <= 0" here (respawn offer, death camera, jingle, second wind, the log's "47 died") missed such a death. The engine's mark is
/// bit 0x10000000 of his state word +0x3034 (set at 0xfddb83e, its IsDead 0xfddb1b0, cleared by its own Continue): once it is up his health is
/// 0, as after a bullet. The engine reads his health in its damage code only, and that asks the mark first.
const DEAD_BIT: usize = 0x1000_0000;
static DH_ENGINE: AtomicUsize = AtomicUsize::new(0);               // tests: deaths seen by the mark alone
#[no_mangle]
pub extern "system" fn c47menu_death_by_mark() -> usize { DH_ENGINE.load(SeqCst) }
unsafe fn dh_engine_death() {
    let nv = match &NAV { Some(n) => n, None => return };
    let h = sus_hero_ptr(nv);
    if h == 0 || !ok(h, 0x3038) || u32at(h + 0x3034) & DEAD_BIT == 0 { return; }
    let p = (h + 0x3024) as *mut i32;
    if p.read_unaligned() > 0 { p.write_unaligned(0); DH_ENGINE.fetch_add(1, SeqCst); }
}
/// 47 is dead: his bar of Focus has no business in the death scene (rating.rs).
pub(crate) unsafe fn dh_dead_now() -> bool { hero_dead() }

/// 47 is there and dead.
unsafe fn hero_dead() -> bool {
    match &NAV { Some(nv) => { let h = sus_hero_ptr(nv); h != 0 && ok(h, 0x3030) && ((h + 0x3024) as *const i32).read_unaligned() <= 0 }, None => false }
}

unsafe extern "thiscall" fn dh_terminate(this: usize) {
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(DH_ORIG);
    let ours = RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0;      // QuickRestart / checkpoint load
    // a dead 47 wins nothing: shot in the last pictures before the scene of leaving, or his body falls into the box of the way out
    if DH_ON.load(SeqCst) == 1 && !ours && DH_HELD.load(SeqCst) == 0 && still_ours(this) && *((this + 0x1d0) as *const u8) == 0
        && ((this + 0x144) as *const i32).read_unaligned() >= 4 && hero_dead() {
        ((this + 0x144) as *mut i32).write_unaligned(3); DH_DEAD_WINS.fetch_add(1, SeqCst);
    }
    let failed = ok(this, 0x1d4) && *((this + 0x1d0) as *const u8) == 0 && ((this + 0x144) as *const i32).read_unaligned() < 4;
    // the same end once more while a good one is held (the engine's own, 19 s after a death during the end screen): the good one stands
    if DH_ON.load(SeqCst) == 1 && !ours && DH_HELD.load(SeqCst) == this && DH_FAILED.load(SeqCst) == 0 && DH_KEPT.1 > 0 { dh_put_state(this); return; }
    // The death scene has run out (~20 s) while a respawn was still offered on the body, and nobody pressed anything: the engine has put 47
    // under the world by then and its camera with him, so the offer stood over nothing for ever (owner, playtest 044, C1_4 with a save: he
    // fell until Alt+F4). As with Backspace: on to the failed page, whose "Load save" is the same save (owner, 041: "If you wait long enough
    // on the death cutscene ... it should take you to that laptop screen that says mission failed").
    if DH_ON.load(SeqCst) == 1 && !ours && failed && GO_ON.load(SeqCst) != 0 && DH_HELD.load(SeqCst) == this && DH_FAILED.load(SeqCst) != 0 && hero_dead() {
        DH_RAN_OUT.fetch_add(1, SeqCst); dh_release(); return;
    }
    // a mission ending WELL waits too while the rating screen is up (rating.rs: stats frozen, Enter goes on)
    if DH_ON.load(SeqCst) == 1 && !ours && (failed || (DH_HELD.load(SeqCst) == 0 && rt_screen_begin())) { dh_hold_now(this, failed); return; }
    if DH_HELD.load(SeqCst) != this || ours { dh_forget(); }        // another end runs, or a restart's / load's own: an older hold is stale
    // the test's fake LevelControl (dh_fake_success_end) is never handed to the engine: when nothing held it (the
    // rating off / RatingScreen=0 / a NoRating level / WaitAfterDeath=0) the real TerminateLevel ran on a zeroed
    // object with no vtable and the game died (tasks/notes/rating-off-crash.md). A real LevelControl is never FAKE.
    if this == fake_lc() || DH_ORIG == 0 { return; }
    orig(this)
}
static DH_RAN_OUT: AtomicUsize = AtomicUsize::new(0);             // tests: respawn offers ended by the end of the death scene
#[no_mangle]
pub extern "system" fn c47menu_death_ran_out() -> usize { DH_RAN_OUT.load(SeqCst) }
static DH_DEAD_WINS: AtomicUsize = AtomicUsize::new(0);           // tests: ends with the mission done and 47 dead, made failed ones
#[no_mangle]
pub extern "system" fn c47menu_dead_wins() -> usize { DH_DEAD_WINS.load(SeqCst) }
static mut FAKE: [u32; 0x80] = [0; 0x80];
fn fake_lc() -> usize { unsafe { core::ptr::addr_of!(FAKE) as usize } }

/// Test helper (rating.rs): end a mission "well" through the hook with a fake LevelControl (state done, no vtable:
/// the release then finds it is not a live object and forgets it instead of calling the original).
/// With no hold (the rating screen off) the fake end is dropped in dh_terminate - nothing happens.
pub(crate) unsafe fn dh_fake_success_end() -> usize {
    let f = core::ptr::addr_of_mut!(FAKE) as *mut u32;
    *f.add(0x144 / 4) = 4; *f.add(0x1d0 / 4) = 0; *f = 0;
    dh_terminate(f as usize);
    f as usize
}

/// Point every vtable slot that holds TerminateLevel at the hook. ini WaitAfterDeath.
pub(crate) unsafe fn dh_init(on: bool, dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    if !on { return; }
    let orig = rb(TERMINATE, PREF_BASE, dlc);
    if *(orig as *const u8) != 0x51 { return; }                        // push ecx: this game version's function
    DH_ORIG = orig; DH_DLC = dlc;
    let mut n = 0;
    let mut a = rb(VT_LO, PREF_BASE, dlc);
    while a < rb(VT_HI, PREF_BASE, dlc) {
        if (a as *const u32).read_unaligned() as usize == orig
            && write(a as *mut u8, &(dh_terminate as usize as u32).to_le_bytes(), vprot, fic) { n += 1; }
        a += 4;
    }
    DH_SLOTS.store(n, SeqCst);
    if n > 0 { DH_ON.store(1, SeqCst); }
}

/// Hold a failed end that the engine never started (respawn.rs: a death the engine ignored after a respawn).
pub(crate) unsafe fn dh_hold(lc: usize) { dh_hold_now(lc, true); }

/// Game thread: the player chose to go on - the held end runs now. true = there was one.
pub(crate) unsafe fn dh_release() -> bool {
    let this = DH_HELD.swap(0, SeqCst);
    if this == 0 { return false; }
    rt_screen_end(); DH_SCENE = (0, 0);
    if CUI_PTR.load(SeqCst) != DH_CUI.load(SeqCst) || !still_ours(this) { DH_FORGOT.fetch_add(1, SeqCst); return true; }
    DH_RELEASES.fetch_add(1, SeqCst);
    dh_put_state(this); DH_KEPT = (0, 0);
    DH_END_STATE.store(((this + 0x144) as *const i32).read_unaligned() as usize, SeqCst);
    // a failed end that no respawn / load follows (saves.rs sv_respawn starts its load first): the laptop it brings up
    // is the game-over screen (below)
    if DH_FAILED.load(SeqCst) != 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0 && SV_LOADING.load(SeqCst) == 0 { go_begin(); }
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(DH_ORIG);
    // The end stores 47's globals (its vfunc 0xc4, HitmanDlc 0xfd06470): it sends 47 "StoreHitmanGlobalValues" by the
    // id the scene manager gives that name now. In a mission started again from the death laptop's page that id was
    // sometimes one of the item message ids 47 keeps at [h+0x2f8 .. 0x32c] (MSG_PUSHBUTTON ..), and his item handler
    // (0xfda51c0) read a parameter block out of the empty parameter: crash at hitmandlc+0xe5254 (Q50 tests, 12-22/23;
    // also main's test_checkpoint 12-16). While the original runs, a slot holding that id is blanked, then put back.
    let mut saved = [(0usize, 0u32); 4]; let mut n = 0; let mut hero = 0usize;
    if let Some(nv) = &NAV {
        let h = sus_hero_ptr(nv);
        let sid = crate::checkpoint::msg_id(nv, b"StoreHitmanGlobalValues\0") as u32;
        if sid != 0 && h != 0 && ok(h + 0x2f8, 0x38) {
            for a in (h + 0x2f8..h + 0x330).step_by(4) {
                if n < saved.len() && (a as *const u32).read_unaligned() == sid { saved[n] = (a, sid); n += 1; (a as *mut u32).write_unaligned(0xffff_fffe); }
            }
            if n > 0 { GO_IDS.fetch_add(1, SeqCst); hero = h; }
        }
    }
    orig(this);
    // put the ids back only into the same 47: if the end freed or replaced him, the slots are someone else's memory now
    if n > 0 { if let Some(nv) = &NAV { if sus_hero_ptr(nv) == hero {
        // and only into a slot that still holds the blank (a new 47 at the same address would not)
        for &(a, v) in &saved[..n] { if ok(a, 4) && (a as *const u32).read_unaligned() == 0xffff_fffe { (a as *mut u32).write_unaligned(v); } }
    } } }
    true
}

// ---------------------------------------------------------------- shorter death camera (load-speed lane, 2026-12-08)
// The engine films the body ~19 s before TerminateLevel (playtest 019 log: death 09:14:37, Terminatelevel 09:14:57), and
// only then does the hold above show "press Enter to respawn". ini [Menu] DeathCamSecs (default 4; 0 = the game's own):
// after that much game time with 47 dead - or at once on Enter / Space / E / a click during the camera - the plugin runs
// the failed end itself through dh_terminate (game thread, ov_swap -> dh_frame), so the hold and its prompt come up
// then. The mission object is the one the mission event handler last ran on (respawn.rs RP_ANY_MISSION). When the
// engine's own TerminateLevel comes later it finds the same object held (dh_hold_now is idempotent).
pub(crate) static DH_CAM_SECS: AtomicUsize = AtomicUsize::new(0);
static DH_CUTS: AtomicUsize = AtomicUsize::new(0);                  // tests: death cameras cut short
// Playtest 043: "when 47 gets killed, with no saves in the mission, the death cutscene is skipped very quickly". The 4 s were
// chosen for the wait before a RESPAWN. A death that has none to offer (no save of the mission, none left, Professional)
// is a mission failed: it runs this long instead. ini [Menu] DeathCamNoSaveSecs (0 = the game's whole scene). Accept skips it as before.
pub(crate) static DH_CAM_NOSAVE: AtomicUsize = AtomicUsize::new(0);
static mut DH_NOSAVE: bool = false;                                 // the death being filmed offers no respawn
const LOAD_CAM_S: f32 = 0.5;                                        // a load's / QuickRestart's death camera (game s)
static mut DH_DEAD_HERO: usize = 0;                                 // the dead 47 being filmed (0 = none)
static mut DH_DEAD_T: f32 = 0.0;                                    // game time he was first seen dead
static mut DH_CUT_DONE: bool = false;
static mut DH_CUT_NOW: bool = false;                                // Accept pressed during the camera
// Playtest 042: two of the owner's deaths reached the laptop 0.2 s and 0.3 s after "Hitman died" - the click he was
// shooting with counted as Accept. Accept cuts the camera only CUT_GRACE_S after the death, and only as a fresh press: a
// button that was down at the death, or went down during the grace, counts again once it has been released.
const CUT_GRACE_S: f32 = 1.5;                                       // game s, the clock of DH_DEAD_T
static mut DH_DOWN: u32 = 0;                                        // Accept buttons down now (accept_bit)
static mut DH_STALE: u32 = 0;                                       // of those, the ones that do not count until released

/// The Accept buttons as bits: Enter, Space, E, the left mouse button. (bit, down); None = another message.
fn accept_bit(msg: u32, wp: usize) -> Option<(u32, bool)> {
    match msg {
        0x0100 | 0x0101 => { let b = match wp { 0x0D => 1, 0x20 => 2, 0x45 => 4, _ => return None }; Some((b, msg == 0x0100)) }
        0x0201 | 0x0202 => Some((8, msg == 0x0201)),
        _ => None,
    }
}

/// Game thread, every swap.
pub(crate) unsafe fn dh_frame() {
    go_frame();                                                     // game over: straight to the laptop (below)
    dh_engine_death();
    dh_keep();
    let secs = DH_CAM_SECS.load(SeqCst);
    // our own restart / load (restart.rs dying, state 1): the camera is cut after LOAD_CAM_S whatever DeathCamSecs
    // says (playtest 020 "load speed": hands off it filmed the body ~19 s - 48 s on the test PC - and posted keys do
    // not skip it; the owner's real Esc did). Its end goes straight on (dh_terminate: ours -> the original).
    let ours = RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0;
    if ours && RS_STATE.load(SeqCst) != 1 { DH_DEAD_HERO = 0; return; }
    if (secs == 0 && !ours) || DH_ON.load(SeqCst) != 1 || DH_HELD.load(SeqCst) != 0 { return; }
    let secs = if ours { LOAD_CAM_S } else { secs as f32 };
    let m = crate::respawn::RP_ANY_MISSION.load(SeqCst);
    if m == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let h = sus_hero_ptr(nv);
    if h == 0 || !ok(h, 0x3030) || ((h + 0x3024) as *const i32).read_unaligned() > 0 { DH_DEAD_HERO = 0; DH_CUT_NOW = false; return; }
    let now = sus_now(nv);
    if DH_DEAD_HERO != h { DH_DEAD_HERO = h; DH_DEAD_T = now; DH_CUT_DONE = false; DH_CUT_NOW = false; DH_STALE = DH_DOWN;
        DH_NOSAVE = !ours && GO_ON.load(SeqCst) != 0 && !crate::saves::sv_respawn_ahead(); return; }
    let secs = if DH_NOSAVE && !ours { match DH_CAM_NOSAVE.load(SeqCst) { 0 => f32::MAX, s => s as f32 } } else { secs };
    if DH_CUT_DONE || (!DH_CUT_NOW && !(now - DH_DEAD_T >= secs)) { return; }
    DH_CUT_DONE = true;
    // only a live mission object whose end would be a FAILED one (the same test dh_terminate makes)
    if !still_ours(m) || *((m + 0x1d0) as *const u8) != 0 || ((m + 0x144) as *const i32).read_unaligned() >= 4 { return; }
    DH_CUTS.fetch_add(1, SeqCst);
    dh_terminate(m);
}
/// Test export: death cameras cut short.
#[no_mangle]
pub extern "system" fn c47menu_death_cuts() -> usize { DH_CUTS.load(SeqCst) }

/// Window hook: while a failed end waits, Enter / Space / E / the left click = Accept (keys go no further).
pub(crate) unsafe fn dh_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    // which Accept buttons are down (a key-up lost to another window is made good by the focus loss)
    let mut stale = false;
    if msg == 0x0008 { DH_DOWN = 0; DH_STALE = 0; }
    if let Some((b, down)) = accept_bit(msg, wp) {
        if down { stale = DH_STALE & b != 0; DH_DOWN |= b; } else { DH_DOWN &= !b; DH_STALE &= !b; }
    }
    if let Some(r) = go_msg(h, msg, wp, lp) { return Some(r); }     // the laptop's game-over buttons (below)
    if DH_HELD.load(SeqCst) == 0 {
        // the death camera is running: Accept cuts it short (dh_frame ends the mission at the next swap)
        let accept = match msg { 0x0100 => lp & (1 << 30) == 0 && matches!(wp, 0x0D | 0x20 | 0x45), 0x0201 => true, _ => false };
        if accept && DH_DEAD_HERO != 0 && !DH_CUT_DONE && DH_CAM_SECS.load(SeqCst) != 0 {
            // a menu over it (Esc): the press is the menu's - game time stands still there, the grace would never end
            let nv = match &NAV { Some(n) => n, None => return None };
            if pointer(nv).is_some() { return None; }
            if !(sus_now(nv) - DH_DEAD_T >= CUT_GRACE_S) { if let Some((b, _)) = accept_bit(msg, wp) { DH_STALE |= b; } }
            else if !stale { DH_CUT_NOW = true; }
            return Some(0);
        }
        return None;
    }
    // a menu over the death screen (Esc -> Options: "Exit to main menu"): its clicks / Enter work the menu
    if let Some(nv) = &NAV { if pointer(nv).is_some() { return None; } }
    let accept = match msg {
        0x0100 => lp & (1 << 30) == 0 && matches!(wp, 0x0D | 0x20 | 0x45),
        0x0201 => true,
        _ => false,
    };
    if accept && do_action(h, Action::Accept, false) { return Some(0); }
    if matches!(msg, 0x0101 | 0x0202) && matches!(wp, 0x0D | 0x20 | 0x45 | 0) { return Some(0); }
    None
}

/// The message drawn while it waits.
pub(crate) fn dh_text() -> Option<&'static [u8]> {
    let t = dh_text_now();
    if t.is_some() { DH_TEXT_N.fetch_add(1, SeqCst); }
    t
}
static DH_TEXT_N: AtomicUsize = AtomicUsize::new(0);                // tests: frames a death-screen line was wanted
/// Test export: frames a death-screen line (the respawn offer, or the old "Mission failed - press Enter") was drawn.
#[no_mangle]
pub extern "system" fn c47menu_death_text_frames() -> usize { DH_TEXT_N.load(SeqCst) }
fn dh_text_now() -> Option<&'static [u8]> {
    if DH_HELD.load(SeqCst) == 0 || rt_showing() { return None; }
    // game over on (Q50): only a respawn offer is drawn over the body; every other failed end goes on to the laptop's
    // game-over screen at once (go_frame), with no white "Mission failed" line first
    if GO_ON.load(SeqCst) != 0 { return if unsafe { go_respawn_offered() } == Some(true) { unsafe { sv_death_text() } } else { None }; }
    if let Some(t) = unsafe { sv_death_text() } { return Some(t); }  // saves.rs: respawn = load the newest save
    Some(unsafe { press_text(1, b"Mission failed - press Enter (or click) to continue\0", b"Mission failed - press ", b" to continue") })
}

/// Test export: slots hooked | held now << 8 | holds << 16 | releases << 24.
#[no_mangle]
pub extern "system" fn c47menu_death() -> usize {
    DH_SLOTS.load(SeqCst) & 0xff | ((DH_HELD.load(SeqCst) != 0) as usize) << 8
        | (DH_HOLDS.load(SeqCst) & 0xff) << 16 | (DH_RELEASES.load(SeqCst) & 0xff) << 24
}

/// Test export: holds dropped with their mission (a reload / load while the wait was up).
#[no_mangle]
pub extern "system" fn c47menu_death_forgot() -> usize { DH_FORGOT.load(SeqCst) }
/// Test export: the object whose failed end is held (0 = none).
#[no_mangle]
pub extern "system" fn c47menu_death_this() -> usize { DH_HELD.load(SeqCst) }

// ---------------------------------------------------------------- game over (Q50; owner, playtest 041 evening)
// "If you wait long enough on the death cutscene, or just skip it, it should take you to that laptop screen that says
// mission failed ... On this screen the failure text should load in faster ... mimic the native hud and have two
// buttons to press near the bottom of the screen, load save and restart mission."
// A failed end that offers no respawn (Professional, none left, no save of this mission, saves off - or 47 still alive:
// C2_2's nuke, an objective lost) is not held on the body any more: go_frame lets it run at the next swap. The laptop
// it brings up (its mission status page) is the game-over screen:
// - faster: its intro (the triangle, 2.5 s), the objectives typing in and the Mercers count run at GO_SPEED x game time
//   (ZSysInterface +0x398d, the step scale ffwd.rs uses) until the page's own "Failed" text (ZCHAROBJ
//   MessageText_FAILED, BankGothic24, in the StateDebriefingBase window) is shown, then 1.0 again (probe_gameover2:
//   8.0 s -> 1.75 s of game time at x5);
// - two buttons on the page's bottom row, left of its arrow: "Load save" and "Restart mission". Their labels are the
//   game's own text objects (native_rows.rs nr_text: a ZCHAROBJ in that window, the "Failed" text's font and colour),
//   framed by a thin laptop-green box drawn here (go_draw); the selected one brighter. Keys: arrows / Tab choose, Enter /
//   Space / E press; the pointer selects and a click presses. "Load save" = the newest save of this mission (saves.rs,
//   the respawn's load route; greyed when there is none); "Restart mission" = restart.rs state 1 (it clicks the page's
//   arrow, ButtonOk, which on this page pushes <level>_Pre: a fresh start - probe_gameover2).
// A respawn offer keeps its death screen line; its "give up" ends here too. ini [Menu] GameOverScreen=1 (0 = the old
// hold with "Mission failed - press Enter").
pub(crate) static GO_ON: AtomicUsize = AtomicUsize::new(0);
static GO_STATE: AtomicUsize = AtomicUsize::new(0);    // 0 none, 1 failed end gone on: laptop due, 2 laptop up, 3 a button's route runs
static GO_AT: AtomicUsize = AtomicUsize::new(0);       // tick of the last state change
static GO_HOLD_AT: AtomicUsize = AtomicUsize::new(0);  // tick (max 1) the current hold was made
static GO_GONE_AT: AtomicUsize = AtomicUsize::new(0);  // tick (max 1) the laptop's buttons went missing (state 2); 0 = present
static GO_SEL: AtomicUsize = AtomicUsize::new(0);      // 0 Load save, 1 Restart mission
static GO_DIRECT: AtomicUsize = AtomicUsize::new(0);   // tests: failed ends sent straight on (no respawn offered)
static GO_SHOWN: AtomicUsize = AtomicUsize::new(0);    // tests: game-over screens whose buttons came up
static GO_FRAMES: AtomicUsize = AtomicUsize::new(0);   // tests: frames the buttons were drawn
static GO_PRESS: AtomicUsize = AtomicUsize::new(0);    // tests: loads started | restarts started << 8 | refused (no save) << 16
static GO_FAIL_MS: AtomicUsize = AtomicUsize::new(0);  // tests: ms from the laptop coming up to its "Failed" text (last screen)
static GO_FAST: AtomicUsize = AtomicUsize::new(0);     // the step scale is ours (GO_SPEED written)
static GO_SCAN_AT: AtomicUsize = AtomicUsize::new(0);
static mut GO_WIN: usize = 0;                          // the StateDebriefingBase window (0 = not found / not shown)
static mut GO_FAILED: usize = 0;                       // its MessageText_FAILED text
static mut GO_LBL: [usize; 2] = [0; 2];                // our labels (ZCHAROBJ) in GO_WIN
static mut GO_LBL_WIN: usize = 0;                      // the window they were made in
static mut GO_RECT: [[f32; 4]; 2] = [[0.0; 4]; 2];     // the buttons, layout units (x0 y0 x1 y1, y down; the window is at 0,0)
static mut GO_CLIENT: [[f32; 4]; 2] = [[0.0; 4]; 2];   // the same in client pixels (tests, last drawn)
const GO_DECIDE_MS: u32 = 1500;                        // no word from saves.rs about a respawn this long = none
// Playtest 043: at 6 x every line of the page came at once and a press could restart the mission before "Failed" was even
// written ("I want to make sure the player properly sees mission failed before the objectives screen pops up"). The original,
// timed (C1_2, 0.1 s steps): death scene 20 s, then the laptop: agency logo 0-2.5 s, "Mission Status" 2.5, first objective 4.0-4.5,
// second 4.5-5.0, the Mercers count 7.0-7.6, "Failed" 7.6-7.8. Now 2 x (ini [Menu] GameOverSpeed, percent), and the buttons, Enter
// and clicks wait until "Failed" has stood there GO_READ_MS.
pub(crate) static mut GO_SPEED: f32 = 2.0;
pub(crate) static mut GO_READ_MS: u32 = 1500;           // ini [Menu] GameOverReadMs
static GO_WRITTEN_AT: AtomicUsize = AtomicUsize::new(0);  // tick (max 1) "Failed" was written on this page; 0 = not yet
const GO_SPEED_MS: u32 = 15_000;                       // never faster for longer than this (laptop time)
static GO_IDS: AtomicUsize = AtomicUsize::new(0);       // tests: ends whose StoreHitmanGlobalValues id was one of 47's item ids
const GO_PAGE_S: f64 = 8.3;                             // game seconds the status page takes to write "Failed" (probe: 8.0 s after the push)
static mut GO_GT_LAST: f64 = -1.0;                      // game time last frame (sysinterface +0x37c5; a new scene restarts it)
static mut GO_GT_SUM: f64 = 0.0;                        // game seconds since the failed end went on
const VT_STATEWIN: usize = 0x0feb_41c8;
const VT_CHAROBJ: usize = 0x0feb_4b48;
const GO_TEXT: [&[u8]; 2] = [b"Load save\0", b"Restart mission\0"];
const GO_NAME: [&[u8]; 2] = [b"RRGameOverLoad\0", b"RRGameOverRestart\0"];
// the page's bottom row, left of its arrow (ButtonOk at 532..601 x 349..381): button centres (layout units)
const GO_CX: [f32; 2] = [215.0, 405.0];
const GO_CY: f32 = 365.0;
const GO_PAD: (f32, f32) = (12.0, 6.0);
const COL_NORMAL: u32 = 0x006e_aa6e;                   // the page's own text colour (MessageText_FAILED)
const COL_SELECTED: u32 = 0x00d8_ffc8;
const COL_GREY: u32 = 0x0040_5a40;

pub(crate) fn go_init(on: bool) { GO_ON.store(on as usize, SeqCst); }

fn go_now() -> u32 { unsafe { match TICKS { Some(t) => t(), None => 0 } } }
/// ms from the stamp `at` to `now`; a stamp ahead of now counts as 0 (signed difference, clamped), never as ~49 days.
fn go_since(now: u32, at: u32) -> u32 { (now.wrapping_sub(at) as i32).max(0) as u32 }
fn go_set(st: usize) {
    // a new state never keeps the last page's objects: the next game over's page is a new window (a restart or a load
    // frees this one), and a pointer kept from it would be a freed object
    unsafe { GO_WIN = 0; GO_FAILED = 0; GO_LBL = [0; 2]; GO_LBL_WIN = 0; }
    GO_WRITTEN_AT.store(0, SeqCst);
    GO_STATE.store(st, SeqCst); GO_AT.store(go_now() as usize, SeqCst); GO_GONE_AT.store(0, SeqCst);
}

/// dh_release: a failed end goes on with no load after it - its laptop is the game-over screen.
fn go_begin() { if GO_ON.load(SeqCst) != 0 { unsafe { GO_GT_LAST = -1.0; GO_GT_SUM = 0.0; } go_set(1); } }

/// Game seconds since go_begin, summed frame by frame (the laptop is a new scene: its clock starts again at 0).
unsafe fn go_page_time(nv: &Nav) -> f64 {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37d0) { return GO_GT_SUM; }
    let gt = ((si + 0x37c5) as *const f64).read_unaligned();
    if GO_GT_LAST >= 0.0 && gt >= GO_GT_LAST && gt - GO_GT_LAST < 1.0 { GO_GT_SUM += gt - GO_GT_LAST; }
    GO_GT_LAST = gt;
    GO_GT_SUM
}

/// The held failed end offers a respawn (saves.rs's line: Enter = respawn at the newest save). None = not known yet.
unsafe fn go_respawn_offered() -> Option<bool> {
    if DH_HELD.load(SeqCst) == 0 || DH_FAILED.load(SeqCst) == 0 { return Some(false); }
    // note the mission's newest save for "Load save" now: go_frame runs before overlay.rs's sv_swap, and an end with 47
    // alive is released below at once - sv_swap's death_prepare would then never see it held (review 12-23)
    crate::saves::sv_death_prepare();
    // 47 still alive: no death (C2_2's nuke went off, an objective lost) - nothing to respawn from
    if let Some(nv) = &NAV {
        let h = sus_hero_ptr(nv);
        if h != 0 && ok(h, 0x3030) && ((h + 0x3024) as *const i32).read_unaligned() > 0 { return Some(false); }
    }
    crate::saves::sv_respawn_offered()
}

unsafe fn name_is(o: usize, s: &[u8]) -> bool {
    let nm = u32at(o + 0x34);
    ok(nm, s.len() + 1) && core::slice::from_raw_parts(nm as *const u8, s.len()) == s && *((nm + s.len()) as *const u8) == 0
}
unsafe fn shown(o: usize) -> bool { o != 0 && ok(o, 0x48) && u32at(o + 0x3c) & SHOWN != 0 }

/// The step scale (ffwd.rs's float): GO_SPEED while the page builds up, 1.0 back only if it was ours.
unsafe fn go_speed(nv: &Nav, fast: bool) {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3991) { return; }
    let f = (si + 0x398d) as *mut f32;
    // (written again whenever the game has put it back to 1.0: after the whole death scene the page stayed at 1 x - the end of the
    // level resets it after our first write)
    if fast { if f.read_unaligned() == 1.0 { f.write_unaligned(GO_SPEED); GO_FAST.store(1, SeqCst); } }
    else if GO_FAST.swap(0, SeqCst) != 0 { f.write_unaligned(1.0); }
}

/// Find the status page's window and its "Failed" text (a full object scan: at most every 200 ms).
unsafe fn go_scan(nv: &Nav, now: u32) {
    // ok(): the page's objects may be freed (Esc / a button pressed, the 1.5 s GO_GONE_AT grace) - review 12-23
    let ok_now = GO_WIN != 0 && ok(GO_WIN, 0x48) && u32at(GO_WIN) == rl(nv, VT_STATEWIN) && name_is(GO_WIN, b"StateDebriefingBase")
        && GO_FAILED != 0 && ok(GO_FAILED, 0x48) && u32at(GO_FAILED) == rl(nv, VT_CHAROBJ) && name_is(GO_FAILED, b"MessageText_FAILED");
    if ok_now || now.wrapping_sub(GO_SCAN_AT.load(SeqCst) as u32) < 200 { return; }
    GO_SCAN_AT.store(now as usize, SeqCst);
    let (vw, vc) = (rl(nv, VT_STATEWIN), rl(nv, VT_CHAROBJ));
    let (mut w, mut f) = (0usize, 0usize);
    for_objects(nv, &mut |o| {
        let vt = u32at(o);
        if vt == vw && w == 0 && name_is(o, b"StateDebriefingBase") { w = o; }
        else if vt == vc && f == 0 && name_is(o, b"MessageText_FAILED") { f = o; }
    });
    GO_WIN = w; GO_FAILED = if f != 0 && u32at(f + 0x44) == w { f } else { 0 };
}

/// Our two labels in the page's window (made once per window), coloured by the selection; their boxes noted.
unsafe fn go_labels(nv: &Nav) {
    let win = GO_WIN;
    if GO_LBL_WIN != win {
        GO_LBL = [0; 2]; GO_LBL_WIN = win;
        let font = u32at(GO_FAILED + 0x20f);
        if !ok(font, 4) { return; }
        for i in 0..2 {
            let c = crate::native_rows::nr_text(nv, win, GO_NAME[i], GO_TEXT[i].as_ptr(), font, 0.0, 0.0);
            if c == 0 { continue; }
            // centred on GO_CX / GO_CY (a new text's position is its top left; its half size is known once it has text)
            let (hx, hy) = (f32at(c + 0x20), f32at(c + 0x24));
            let pos: [f32; 3] = [GO_CX[i] - hx, GO_CY - hy, 0.0];
            let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(u32at(u32at(c) + 0x14c));
            set_pos(c, pos.as_ptr());
            GO_LBL[i] = c;
        }
    }
    let has_save = crate::saves::sv_gameover_slot().is_some();
    let sel = GO_SEL.load(SeqCst).min(1);
    for i in 0..2 {
        let c = GO_LBL[i];
        if c == 0 || !ok(c, 0x217) || u32at(c) != rl(nv, VT_CHAROBJ) { continue; }
        let col = if i == 0 && !has_save { COL_GREY } else if i == sel { COL_SELECTED } else { COL_NORMAL };
        if u32at(c + 0xb7) as u32 & 0x00ff_ffff != col {
            let set_col: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(c) + 0x488));
            set_col(c, col);
        }
        let (x, y, hx, hy) = (f32at(c + 8), f32at(c + 0xc), f32at(c + 0x20), f32at(c + 0x24));
        (*core::ptr::addr_of_mut!(GO_RECT))[i] = [x - GO_PAD.0, y - GO_PAD.1, x + 2.0 * hx + GO_PAD.0, y + 2.0 * hy + GO_PAD.1];
    }
}

/// Game thread, every swap (dh_frame): send a failed end with no respawn on, and run the laptop's game-over page.
unsafe fn go_frame() {
    if GO_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    if DH_HELD.load(SeqCst) != 0 && DH_FAILED.load(SeqCst) != 0 {
        let held_ms = go_since(go_now(), GO_HOLD_AT.load(SeqCst) as u32);
        let on = match go_respawn_offered() { Some(r) => !r, None => held_ms > GO_DECIDE_MS };
        if on && RS_STATE.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 { GO_DIRECT.fetch_add(1, SeqCst); dh_release(); }
    }
    let st = GO_STATE.load(SeqCst);
    if st == 0 { go_speed(nv, false); return; }
    let now = go_now();
    let lap = crate::restart::laptop_buttons(nv);
    let since = now.wrapping_sub(GO_AT.load(SeqCst) as u32);
    match st {
        1 => {
            // the page builds up fast from the failed end on: the laptop's own intro (2.5 s) is part of the wait too
            go_speed(nv, go_page_time(nv) < GO_PAGE_S && since < GO_SPEED_MS);
            if lap { go_set(2); GO_SEL.store(if crate::saves::sv_gameover_slot().is_some() { 0 } else { 1 }, SeqCst); GO_FAIL_MS.store(0, SeqCst); GO_WIN = 0; GO_FAILED = 0; }
            else if since > 120_000 { go_set(0); }
        }
        2 => {
            if lap { GO_GONE_AT.store(0, SeqCst); }
            else { let g = GO_GONE_AT.load(SeqCst); if g == 0 { GO_GONE_AT.store(now.max(1) as usize, SeqCst); } else if go_since(now, g as u32) > 1500 { go_set(0); go_speed(nv, false); return; } }
            go_scan(nv, now);
            let up = shown(GO_WIN) && shown(GO_FAILED);
            // its "Failed" object is shown long before its text is written (after the objectives and the Mercers
            // count): fast until the page's own time for that has passed, not until the object shows
            let written = go_page_time(nv) >= GO_PAGE_S;
            go_speed(nv, !written && since < GO_SPEED_MS);
            if up {
                if written && GO_FAIL_MS.load(SeqCst) == 0 { GO_FAIL_MS.store(since.max(1) as usize, SeqCst); GO_SHOWN.fetch_add(1, SeqCst); }
                if written && GO_WRITTEN_AT.load(SeqCst) == 0 { GO_WRITTEN_AT.store(now.max(1) as usize, SeqCst); }
                if go_read(now) { go_labels(nv); }
            }
        }
        _ => {
            go_speed(nv, false);
            if since > 3000 && RS_STATE.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && SV_LOADING.load(SeqCst) == 0 { go_set(0); }
        }
    }
}

/// "Failed" has been on the page long enough to be read.
fn go_read(now: u32) -> bool { let t = GO_WRITTEN_AT.load(SeqCst); t != 0 && go_since(now, t as u32) >= unsafe { GO_READ_MS } }

/// The page is still coming / being written: Enter, Space, E and clicks wait (they went on to the laptop, whose arrow restarts
/// the mission). Never longer than GO_SPEED_MS after the last step, should the page not be found.
fn go_early() -> bool {
    let st = GO_STATE.load(SeqCst);
    (st == 1 || st == 2) && !go_read(go_now()) && go_since(go_now(), GO_AT.load(SeqCst) as u32) < GO_SPEED_MS
}

/// The buttons are up and usable now: the status page (its window and its "Failed" text) is shown.
unsafe fn go_up() -> bool {
    GO_STATE.load(SeqCst) == 2 && GO_LBL_WIN != 0 && GO_LBL_WIN == GO_WIN && shown(GO_WIN) && shown(GO_FAILED)
}

/// "Load save": the newest save of the mission, found at the death (no respawn used up).
// Not saves-menu's sv_open_load_list: it needs DH_HELD (dh_release has cleared it here) and spends a respawn, so it
// would refuse on this page every time (coordinator review 12-23, item 4).
unsafe fn go_load_save(h: usize) -> bool { crate::saves::sv_gameover_load(h) }

/// Press one of the buttons (game thread).
unsafe fn go_press(h: usize, which: usize) {
    let now = go_now();
    if which == 0 {
        if crate::saves::sv_gameover_slot().is_none() { GO_PRESS.fetch_add(1 << 16, SeqCst); return; }
        if go_load_save(h) { GO_PRESS.fetch_add(1, SeqCst); go_set(3); }
        else { GO_PRESS.fetch_add(1 << 16, SeqCst); }
        return;
    }
    // the laptop's own restart (restart.rs state 1: on this page it clicks the arrow, ButtonOk -> <level>_Pre)
    RS_HWND.store(h, SeqCst); RS_AT.store(now as usize, SeqCst);
    RS_UNTIL.store(now.wrapping_add(crate::checkpoint::RS_BUDGET_MS) as usize, SeqCst); RS_STATE.store(1, SeqCst);
    toast(crate::restart::TOAST_RS_GO);
    GO_PRESS.fetch_add(1 << 8, SeqCst);
    go_set(3);
}

/// Actions while the buttons are up (keyboard here, a controller later). true = used.
pub(crate) unsafe fn go_action(h: usize, a: Action, repeat: bool) -> bool {
    if !go_up() { return false; }
    match a {
        Action::Left | Action::Right | Action::Up | Action::Down => { if !repeat { GO_SEL.store(1 - GO_SEL.load(SeqCst).min(1), SeqCst); } true }
        Action::Accept => { if !repeat { go_press(h, GO_SEL.load(SeqCst).min(1)); } true }
        _ => false,
    }
}

/// The button under the game's pointer (layout units, the page's window at 0,0).
unsafe fn go_at_pointer() -> Option<usize> {
    let nv = match &NAV { Some(n) => n, None => return None };
    let (p, px, py, _) = pointer(nv)?;
    let (ox, oy, _) = ancestry(nv, p);
    let (x, y) = (px + ox, py + oy);
    let r = &*core::ptr::addr_of!(GO_RECT);
    (0..2).find(|&i| GO_LBL[i] != 0 && x >= r[i][0] && x <= r[i][2] && y >= r[i][1] && y <= r[i][3])
}

/// Window hook (dh_msg): the buttons' keys and clicks. Esc stays the laptop's.
unsafe fn go_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if !go_up() {
        if go_early() && (matches!(msg, 0x0100 | 0x0101) && matches!(wp, 0x0D | 0x20 | 0x45) || matches!(msg, 0x0201 | 0x0202)) { return Some(0); }
        return None;
    }
    let repeat = lp & (1 << 30) != 0;
    match msg {
        0x0100 => {
            let a = match wp { 0x25 => Action::Left, 0x27 => Action::Right, 0x26 => Action::Up, 0x28 => Action::Down, 0x09 => Action::Right,
                               0x0D | 0x20 | 0x45 => Action::Accept, _ => return None };
            go_action(h, a, repeat);
            Some(0)
        }
        0x0101 if matches!(wp, 0x25..=0x28 | 0x09 | 0x0D | 0x20 | 0x45) => Some(0),
        0x0201 | 0x0202 => {
            let i = go_at_pointer()?;
            if msg == 0x0201 { GO_SEL.store(i, SeqCst); go_press(h, i); }
            Some(0)
        }
        0x0200 => { if let Some(i) = go_at_pointer() { GO_SEL.store(i, SeqCst); } None }
        _ => None,
    }
}

// GL calls the overlay's Gl does not have
static mut GO_GL: [usize; 3] = [0; 3];                  // glRectf glBlendFunc glEnable
/// SwapBuffers (overlay.rs ov_swap): the buttons' frames - a thin laptop-green box round each label, the selected one
/// brighter with a faint fill (the labels themselves are the engine's text objects).
pub(crate) unsafe fn go_draw(g: &Gl, hdc: usize) {
    if !go_up() { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    if GO_GL[0] == 0 {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return; }
        GO_GL = [export(gl, b"glRectf"), export(gl, b"glBlendFunc"), export(gl, b"glEnable")];
        if GO_GL.iter().any(|&f| f == 0) { GO_GL[0] = 0; return; }
    }
    let rect: unsafe extern "system" fn(f32, f32, f32, f32) = core::mem::transmute(GO_GL[0]);
    let blend: unsafe extern "system" fn(u32, u32) = core::mem::transmute(GO_GL[1]);
    let enable: FnGl1 = core::mem::transmute(GO_GL[2]);
    let mut rc = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut rc) == 0 || rc[2] < 64 || rc[3] < 48 { return; }
    let (cw, ch) = (rc[2] as f32, rc[3] as f32);
    let si = u32at(nv.sysi_var);
    let (lw, lh) = if ok(si, 0x30) { (u32at(si + 0x19) as i32 as f32, u32at(si + 0x1d) as i32 as f32) } else { (640.0, 480.0) };
    let (lw, lh) = if lw >= 320.0 && lh >= 200.0 { (lw, lh) } else { (640.0, 480.0) };
    let (kx, ky) = (cw / lw, ch / lh);
    let (ox, oy, _) = ancestry(nv, GO_WIN);
    let (wx, wy) = (ox + f32at(GO_WIN + 8), oy + f32at(GO_WIN + 0xc));
    (g.push_attrib)(0x000f_ffff);
    (g.push_cattrib)(1);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, ch as f64, 0.0, -1.0, 1.0);             // y down
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, rc[2], rc[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2); blend(0x0302, 0x0303);
    let sel = GO_SEL.load(SeqCst).min(1);
    let has_save = crate::saves::sv_gameover_slot().is_some();
    let t = (ky * 1.0).max(1.0);                                       // line width: one layout unit
    for i in 0..2 {
        if GO_LBL[i] == 0 { continue; }
        let r = (*core::ptr::addr_of!(GO_RECT))[i];
        let (x0, y0, x1, y1) = ((r[0] + wx) * kx, (r[1] + wy) * ky, (r[2] + wx) * kx, (r[3] + wy) * ky);
        (*core::ptr::addr_of_mut!(GO_CLIENT))[i] = [x0, y0, x1, y1];
        let on = i == sel && !(i == 0 && !has_save);
        if on { (g.color)(0.25, 0.55, 0.25, 0.22); rect(x0, y0, x1, y1); }
        let (r_, g_, b_, a_) = if on { (0.62, 0.92, 0.55, 0.95) } else if i == 0 && !has_save { (0.22, 0.32, 0.22, 0.8) } else { (0.30, 0.52, 0.30, 0.85) };
        (g.color)(r_, g_, b_, a_);
        let t = if on { 2.0 * t } else { t };
        rect(x0, y0, x1, y0 + t); rect(x0, y1 - t, x1, y1); rect(x0, y0, x0 + t, y1); rect(x1 - t, y0, x1, y1);
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)();
    (g.pop_attrib)();
    GO_FRAMES.fetch_add(1, SeqCst);
}

/// Test export: state | selected << 4 | screens shown << 8 | failed ends sent straight on << 16 | frames drawn (capped) << 24.
#[no_mangle]
pub extern "system" fn c47menu_gameover() -> usize {
    GO_STATE.load(SeqCst) & 0xf | (GO_SEL.load(SeqCst) & 0xf) << 4 | (GO_SHOWN.load(SeqCst) & 0xff) << 8
        | (GO_DIRECT.load(SeqCst) & 0xff) << 16 | GO_FRAMES.load(SeqCst).min(0xff) << 24
}
/// Test export: released ends whose "StoreHitmanGlobalValues" id was one of 47's item message ids (dh_release blanked it).
#[no_mangle]
pub extern "system" fn c47menu_gameover_ids() -> usize { GO_IDS.load(SeqCst) }
/// Test export: loads started | restarts started << 8 | refused presses (no save) << 16.
#[no_mangle]
pub extern "system" fn c47menu_gameover_presses() -> usize { GO_PRESS.load(SeqCst) }
/// Test export: ms from the laptop coming up to its "Failed" text (the last screen; 0 = not yet).
#[no_mangle]
pub extern "system" fn c47menu_gameover_fail_ms() -> usize { GO_FAIL_MS.load(SeqCst) }
/// Test export: button i's box (k = 2 i: x0 | y0 << 16, k = 2 i + 1: x1 | y1 << 16) in layout units (the page's window
/// is at 0,0 of the 640x480 layout), as last laid out.
#[no_mangle]
pub extern "system" fn c47menu_gameover_rect(k: usize) -> usize {
    let r = unsafe { &*core::ptr::addr_of!(GO_RECT) };
    let (i, w) = ((k / 2).min(1), k % 2);
    let (a, b) = if w == 0 { (r[i][0], r[i][1]) } else { (r[i][2], r[i][3]) };
    (a.max(0.0) as usize & 0xffff) | (b.max(0.0) as usize & 0xffff) << 16
}
