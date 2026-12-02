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
pub(crate) fn dh_forget() { rt_screen_end(); if DH_HELD.swap(0, SeqCst) != 0 { DH_FORGOT.fetch_add(1, SeqCst); } }

fn dh_hold_now(this: usize) {
    DH_CUI.store(CUI_PTR.load(SeqCst), SeqCst);
    if DH_HELD.swap(this, SeqCst) == 0 { DH_HOLDS.fetch_add(1, SeqCst); }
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

unsafe extern "thiscall" fn dh_terminate(this: usize) {
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(DH_ORIG);
    let failed = ok(this, 0x1d4) && *((this + 0x1d0) as *const u8) == 0 && ((this + 0x144) as *const i32).read_unaligned() < 4;
    let ours = RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0;      // QuickRestart / checkpoint load
    // a mission ending WELL waits too while the rating screen is up (rating.rs: stats frozen, Enter goes on)
    if DH_ON.load(SeqCst) == 1 && !ours && (failed || (DH_HELD.load(SeqCst) == 0 && rt_screen_begin())) { dh_hold_now(this); return; }
    if DH_HELD.load(SeqCst) != this { dh_forget(); }                // another end runs: an older hold is stale
    orig(this)
}

/// Test helper (rating.rs): end a mission "well" through the hook with a fake LevelControl (state done, no vtable:
/// the release then finds it is not a live object and forgets it instead of calling the original).
pub(crate) unsafe fn dh_fake_success_end() -> usize {
    static mut FAKE: [u32; 0x80] = [0; 0x80];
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
pub(crate) unsafe fn dh_hold(lc: usize) { dh_hold_now(lc); }

/// Game thread: the player chose to go on - the held end runs now. true = there was one.
pub(crate) unsafe fn dh_release() -> bool {
    let this = DH_HELD.swap(0, SeqCst);
    if this == 0 { return false; }
    rt_screen_end();
    if CUI_PTR.load(SeqCst) != DH_CUI.load(SeqCst) || !still_ours(this) { DH_FORGOT.fetch_add(1, SeqCst); return true; }
    DH_RELEASES.fetch_add(1, SeqCst);
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(DH_ORIG);
    orig(this);
    true
}

/// Window hook: while a failed end waits, Enter / Space / E / the left click = Accept (keys go no further).
pub(crate) unsafe fn dh_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if DH_HELD.load(SeqCst) == 0 { return None; }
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
    if DH_HELD.load(SeqCst) == 0 || rt_showing() { return None; }
    if let Some(t) = unsafe { sv_death_text() } { return Some(t); }  // saves.rs: respawn = load the newest save
    if unsafe { rp_left() } == Some(0) {
        return Some(unsafe { press_text(0, b"No respawns left - mission failed. Press Enter (or click) to continue\0",
                                        b"No respawns left - mission failed. Press ", b" to continue") });
    }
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
