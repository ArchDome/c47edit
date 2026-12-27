//! c47menu: the engine's own "continue this mission" respawn kept OFF, and the mission's difficulty from the profile.
//!
//! The engine has a respawn, unused by the shipped game: LevelControl keeps total / left at +0x3d0 / +0x3d4
//! (HitmanDlc 0xfd04fb6: the level property lNumberRestarts; 0xfd05ab5: a message; -1 when nothing sets them - a
//! direct test load - and 0 on the real menu route). When 47 dies with left != 0 the death handler (0xfd05860) shows
//! "Press space to continue this mission (left/total)" (locale AllLevels/Actions "Continue" + "%s (%d/%d)") and the
//! LevelControl action "Continue" (its own action table at 0xfee5120: VK_SPACE) decrements left and sends
//! HITMAN_RESPAWN (`scratch/respawn_probe.py`). The mod's respawn is loading the newest save instead (saves.rs, [Saves]
//! RespawnsNormal), so the engine's is switched off for good (owner, playtest 030: no Space checkpoint and no "Press
//! space to continue" text): the LevelControl event handler (0xfd05ae0; vtable 0xfeb2f38 slot +0x1c, thiscall + 1
//! argument, ret 4; `scratch/lc_find2.py`), its message handler (0xfd04ff0, slot +0x24) and its lNumberRestarts copy
//! (0xfd04f40, slot +0x2c) write total = left = 0 on every call (see rp_msg for why once per LevelControl was not
//! enough), so a death always ends in the mission-failed screen (death.rs).
//! Difficulty: the mission event handler reads the difficulty of the profile's current savegame (the game's own way,
//! e.g. 0xfd02673: a profile object 0x21 bytes, ctor 0xfd246b0, vfunc 0x58 = load Hitman.sav, vfunc 0x40 = the current
//! record, +0x14 = Difficulty: 0 Easy, 1 Normal, 2 Hard = Professional) for saves.rs / suspicion.rs
//! (ini [Menu] DifficultyFromProfile=1).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, AtomicIsize, Ordering::SeqCst};

const VT_MISSION: usize = 0x0feb_22cc;                 // the object TerminateLevel runs on at a failed end
const LC_EVENT: usize = 0x0fd0_5ae0;                  // LevelControl (vtable 0xfeb2f38) event handler, slot +0x1c
const PROFILE_CTOR: usize = 0x0fd2_46b0;
const VT_LO: usize = 0x0feb_0000;
const VT_HI: usize = 0x0feb_8000;
pub(crate) static RP_LC: AtomicUsize = AtomicUsize::new(0);         // the LevelControl seen last
/// ini [Menu] EngineRespawnOff (default 1): 0 leaves the hooks in but skips the 0 / 0 write, so the engine's own respawn
/// works again ("Press space to continue", Space stands 47 up). Only the tests' sabotage (tests/mutate.py, test_respawns).
pub(crate) static RP_ZERO_ON: AtomicUsize = AtomicUsize::new(1);
static RP_SLOTS: AtomicUsize = AtomicUsize::new(0);
static RP_SET: AtomicUsize = AtomicUsize::new(0);                   // tests: LevelControls given 0 / 0
pub(crate) static RP_DIFF: AtomicIsize = AtomicIsize::new(-1);                 // tests: difficulty read (-1 = unread)
static mut RP_ORIG: usize = 0;
static mut RP_ORIG2: usize = 0;
static mut RP_VT_MISSION: usize = 0;
pub(crate) static RP_MISSION: AtomicUsize = AtomicUsize::new(0);    // the mission object (TerminateLevel's `this`)
pub(crate) static RP_ANY_MISSION: AtomicUsize = AtomicUsize::new(0); // the last object the mission event handler ran on, any of its 12 vtables (death.rs dh_frame)
const MISSION_EVENT: usize = 0x0fd0_6840;               // its event handler (thiscall + 1, ret 4; 12 vtable slots)

unsafe extern "thiscall" fn rp_event2(this: usize, ev: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(RP_ORIG2);
    RP_ANY_MISSION.store(this, SeqCst);
    if u32at(this) == RP_VT_MISSION && RP_MISSION.swap(this, SeqCst) != this && RP_SYNC.load(SeqCst) == 1 {
        // a new mission: its difficulty is the profile's (saves.rs limits, suspicion.rs rate and meter)
        if let Some(nv) = &NAV {
            if let Some(d) = difficulty(nv.dlc) {
                // only when the profile's difficulty is new (first mission, another profile): a mission reloaded by
                // a save / checkpoint keeps what was set meanwhile (c47menu_sv_set_difficulty, tests)
                let d = d.clamp(0, 2) as usize;
                if RP_DIFF.swap(d as isize, SeqCst) != d as isize {
                    c47menu_sv_set_difficulty(d); SUS_DIFF.store(d, SeqCst); RP_SYNCED.fetch_add(1, SeqCst);
                }
            }
        }
    }
    orig(this, ev)
}
static RP_SYNC: AtomicUsize = AtomicUsize::new(0);                  // the mission's difficulty from the profile
static RP_SYNCED: AtomicUsize = AtomicUsize::new(0);                // tests: missions synced
/// Test export: missions whose difficulty came from the profile | that difficulty << 8 (0xff = none read).
#[no_mangle]
pub extern "system" fn c47menu_difficulty() -> usize { (RP_SYNCED.load(SeqCst) & 0xff) | ((RP_DIFF.load(SeqCst) as usize) & 0xff) << 8 }
static mut RP_PROFILE: [u8; 0x40] = [0; 0x40];                      // the profile object (game's size 0x21)

/// The current savegame's difficulty, read the game's way (game thread). None = no profile.
unsafe fn difficulty(dlc: usize) -> Option<isize> {
    let ctor: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(rb(PROFILE_CTOR, PREF_BASE, dlc));
    let p = core::ptr::addr_of_mut!(RP_PROFILE) as usize;
    for i in 0..0x40 { *((p + i) as *mut u8) = 0; }
    let o = ctor(p);
    if o == 0 { return None; }
    let vt = u32at(o);
    let load: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x58));
    let cur: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x40));
    load(o);
    let r = cur(o);
    if r == 0 || !ok(r, 0x18) { return None; }
    Some(((r + 0x14) as *const i32).read_unaligned() as isize)
}

unsafe extern "thiscall" fn rp_event(this: usize, ev: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(RP_ORIG);
    // No engine respawns, written on EVERY call (this is where Space's "Continue" takes one, during the death
    // sequence), not only on a new LevelControl (playtest 031, C1_4: "Press space to continue this mission (2/2)"
    // and Space worked). The laptop flow (0xfd30a70) sets the global property lNumberRestarts from a mission x
    // difficulty table (0xfd25e60, e.g. C1_4 Normal = 2) and the engine copies it into total / left mid-mission
    // (0xfd04f40, and a message in 0xfd04ff0); rp_msg / rp_restarts below zero those too.
    rp_zero(this);
    orig(this, ev)
}

/// total = left = 0 on a LevelControl (no engine respawns).
unsafe fn rp_zero(this: usize) {
    if ok(this, 0x3d8) {
        let new = RP_LC.swap(this, SeqCst) != this;       // seen even when switched off (tests read it: c47menu_lc)
        if RP_ZERO_ON.load(SeqCst) == 0 { return; }
        if new { RP_SET.fetch_add(1, SeqCst); }
        ((this + 0x3d0) as *mut i32).write_unaligned(0);
        ((this + 0x3d4) as *mut i32).write_unaligned(0);
    }
}
// The LevelControl's message handler (0xfd04ff0, vtable 0xfeb2f38 slot +0x24, thiscall + 1 message, ret 4) is where
// the death text is decided: on its "Hitman died" path it posts MSG_WRITESUBTITLE "Press space to continue this
// mission (%d/%d)" when left (+0x3d4) != 0; one of its messages also writes total = left = the message's value.
// rp_event (0xfd05ae0) only starts running once the death sequence is under way, too late for that text, so 0 / 0
// is written before and after every message as well. 0xfd04f40 (slot +0x2c, thiscall + 1, ret 4) copies the global
// property lNumberRestarts in: 0 / 0 after it.
const LC_MSG: usize = 0x0fd0_4ff0;
const LC_RESTARTS: usize = 0x0fd0_4f40;
static mut RP_ORIG_MSG: usize = 0;
static mut RP_ORIG_RST: usize = 0;
static RP_SLOTS2: AtomicUsize = AtomicUsize::new(0);                // tests: message slots | restarts slots << 8
unsafe extern "thiscall" fn rp_msg(this: usize, msg: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(RP_ORIG_MSG);
    rp_zero(this);
    let r = orig(this, msg);
    rp_zero(this);
    r
}
unsafe extern "thiscall" fn rp_restarts(this: usize, msg: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(RP_ORIG_RST);
    let r = orig(this, msg);
    rp_zero(this);
    r
}
/// Test export: LevelControl message-handler slots hooked | lNumberRestarts-copy slots hooked << 8 (1 | 1 << 8 = in).
#[no_mangle]
pub extern "system" fn c47menu_respawn_msg() -> usize { RP_SLOTS2.load(SeqCst) }

/// Point every vtable slot holding the LevelControl / mission event handlers at the hooks (always: the 0 / 0 write).
pub(crate) unsafe fn rp_init(sync: bool, dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    RP_SYNC.store(sync as usize, SeqCst);
    let orig = rb(LC_EVENT, PREF_BASE, dlc);
    let ctor = rb(PROFILE_CTOR, PREF_BASE, dlc);
    // this game version: the handler starts sub esp,0x34; the profile ctor exists
    if *(orig as *const u8) != 0x83 || *(ctor as *const u8) == 0 { return; }
    RP_ORIG = orig;
    let mut n = 0;
    let mut a = rb(VT_LO, PREF_BASE, dlc);
    while a < rb(VT_HI, PREF_BASE, dlc) {
        if (a as *const u32).read_unaligned() as usize == orig
            && write(a as *mut u8, &(rp_event as usize as u32).to_le_bytes(), vprot, fic) { n += 1; }
        a += 4;
    }
    RP_SLOTS.store(n, SeqCst);
    // the message handler (the death text) and the lNumberRestarts copy: 0 / 0 around them too (see rp_msg)
    let (m, r) = (rb(LC_MSG, PREF_BASE, dlc), rb(LC_RESTARTS, PREF_BASE, dlc));
    if *(m as *const u8) == 0x55 && *(r as *const u8) == 0x51 {      // push ebp / push ecx
        RP_ORIG_MSG = m; RP_ORIG_RST = r;
        let (mut nm, mut nr) = (0usize, 0usize);
        let mut a = rb(VT_LO, PREF_BASE, dlc);
        while a < rb(VT_HI, PREF_BASE, dlc) {
            let v = (a as *const u32).read_unaligned() as usize;
            if v == m && write(a as *mut u8, &(rp_msg as usize as u32).to_le_bytes(), vprot, fic) { nm += 1; }
            if v == r && write(a as *mut u8, &(rp_restarts as usize as u32).to_le_bytes(), vprot, fic) { nr += 1; }
            a += 4;
        }
        RP_SLOTS2.store(nm & 0xff | (nr & 0xff) << 8, SeqCst);
    }
    let orig2 = rb(MISSION_EVENT, PREF_BASE, dlc);
    if *(orig2 as *const u8) == 0xa1 {                                // mov eax,[g_pSysInterface]
        RP_ORIG2 = orig2; RP_VT_MISSION = rb(VT_MISSION, PREF_BASE, dlc);
        let mut a = rb(VT_LO, PREF_BASE, dlc);
        while a < rb(VT_HI, PREF_BASE, dlc) {
            if (a as *const u32).read_unaligned() as usize == orig2 { write(a as *mut u8, &(rp_event2 as usize as u32).to_le_bytes(), vprot, fic); }
            a += 4;
        }
    }
}

/// Change the difficulty mid-mission (pause menu, pause_diff.rs; game thread): saves.rs limits, suspicion.rs rate
/// and meter (notoriety's bucket too), and the profile's current
/// savegame record (+0x14, written back to Hitman.sav with the profile's own Save, vfunc 0x54 = 0x5c(1)) so the next mission
/// and the difficulty sync above keep it. Returns true when the profile was written.
pub(crate) unsafe fn rp_set_difficulty(d: usize) -> bool {
    let d = d.min(2);
    c47menu_sv_set_difficulty(d); SUS_DIFF.store(d, SeqCst); RP_DIFF.store(d as isize, SeqCst);
    let Some(nv) = &NAV else { return false };
    let ctor: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(rb(PROFILE_CTOR, PREF_BASE, nv.dlc));
    let p = core::ptr::addr_of_mut!(RP_PROFILE) as usize;
    for i in 0..0x40 { *((p + i) as *mut u8) = 0; }
    let o = ctor(p);
    if o == 0 { return false; }
    let vt = u32at(o);
    let load: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x58));
    let cur: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x40));
    let save: unsafe extern "thiscall" fn(usize) = core::mem::transmute(u32at(vt + 0x54));   // Save() = writer 0x5c(1)
    load(o);
    let r = cur(o);
    if r == 0 || !ok(r, 0x18) { return false; }
    ((r + 0x14) as *mut i32).write_unaligned(d as i32);
    save(o);
    true
}
/// Test export: the profile's current savegame difficulty read back from Hitman.sav the game's way (-1 = none).
#[no_mangle]
pub extern "system" fn c47menu_profile_difficulty() -> isize {
    unsafe { match &NAV { Some(nv) => difficulty(nv.dlc).unwrap_or(-1), None => -1 } }
}
/// The mission's difficulty now (0 Easy, 1 Normal, 2 Professional): what saves.rs uses.
pub(crate) fn rp_difficulty_now() -> usize { sv_difficulty() }   // (was a swap-and-restore: raced a test's c47menu_sv_set_difficulty)

/// Engine respawns left in the running mission (None = no mission seen; 0 once written).
unsafe fn rp_left() -> Option<i32> {
    let lc = RP_LC.load(SeqCst);
    if lc == 0 || RP_SET.load(SeqCst) == 0 || !ok(lc, 0x3d8) { return None; }
    Some(((lc + 0x3d4) as *const i32).read_unaligned())
}

/// Test export: slots hooked | LevelControls set to 0 / 0 << 8 | (difficulty + 1) << 16 | (left + 1) << 24 (left from
/// the last LevelControl, 0 = none).
#[no_mangle]
pub extern "system" fn c47menu_respawn() -> usize {
    let left = unsafe { rp_left() }.map(|l| (l + 1).clamp(0, 255) as usize).unwrap_or(0);
    RP_SLOTS.load(SeqCst) & 0xff | (RP_SET.load(SeqCst) & 0xff) << 8 | (((RP_DIFF.load(SeqCst) + 1) as usize) & 0xff) << 16 | left << 24
}

/// Test export: the LevelControl seen by the event hook.
#[no_mangle]
pub extern "system" fn c47menu_lc() -> usize { RP_LC.load(SeqCst) }
