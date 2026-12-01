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

unsafe extern "thiscall" fn dh_terminate(this: usize) {
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(DH_ORIG);
    let failed = ok(this, 0x1d4) && *((this + 0x1d0) as *const u8) == 0 && ((this + 0x144) as *const i32).read_unaligned() < 4;
    let ours = RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0;      // QuickRestart / checkpoint load
    if DH_ON.load(SeqCst) == 1 && failed && !ours {
        if DH_HELD.swap(this, SeqCst) == 0 { DH_HOLDS.fetch_add(1, SeqCst); }
        return;
    }
    orig(this)
}

/// Point every vtable slot that holds TerminateLevel at the hook. ini WaitAfterDeath.
pub(crate) unsafe fn dh_init(on: bool, dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    if !on { return; }
    let orig = rb(TERMINATE, PREF_BASE, dlc);
    if *(orig as *const u8) != 0x51 { return; }                        // push ecx: this game version's function
    DH_ORIG = orig;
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
pub(crate) unsafe fn dh_hold(lc: usize) {
    if DH_HELD.swap(lc, SeqCst) == 0 { DH_HOLDS.fetch_add(1, SeqCst); }
}

/// Game thread: the player chose to go on - the held end runs now. true = there was one.
pub(crate) unsafe fn dh_release() -> bool {
    let this = DH_HELD.swap(0, SeqCst);
    if this == 0 { return false; }
    DH_RELEASES.fetch_add(1, SeqCst);
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(DH_ORIG);
    orig(this);
    true
}

/// Window hook: while a failed end waits, Enter / Space / E / the left click = Accept (keys go no further).
pub(crate) unsafe fn dh_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if DH_HELD.load(SeqCst) == 0 { return None; }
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
    if DH_HELD.load(SeqCst) == 0 { return None; }
    if unsafe { rp_left() } == Some(0) { return Some(b"No respawns left - mission failed. Press Enter (or click) to continue\0"); }
    Some(b"Mission failed - press Enter (or click) to continue\0")
}

/// Test export: slots hooked | held now << 8 | holds << 16 | releases << 24.
#[no_mangle]
pub extern "system" fn c47menu_death() -> usize {
    DH_SLOTS.load(SeqCst) & 0xff | ((DH_HELD.load(SeqCst) != 0) as usize) << 8
        | (DH_HOLDS.load(SeqCst) & 0xff) << 16 | (DH_RELEASES.load(SeqCst) & 0xff) << 24
}

/// Test export: the object whose failed end is held (0 = none).
#[no_mangle]
pub extern "system" fn c47menu_death_this() -> usize { DH_HELD.load(SeqCst) }
