//! c47menu: respawns per mission by difficulty (tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md section 8: Easy 10, Normal 3,
//! Professional 0; respawns are not saves).
//!
//! The engine has the respawn already, unused by the shipped game: LevelControl keeps total / left at +0x3d0 / +0x3d4
//! (HitmanDlc 0xfd04fb6: the level property lNumberRestarts; 0xfd05ab5: a message; -1 when nothing sets them - a
//! direct test load - and 0 on the real menu route). When 47 dies with left != 0 the death handler (0xfd05860) shows
//! "Press space to continue this mission (left/total)" (locale AllLevels/Actions "Continue" + "%s (%d/%d)") and the
//! LevelControl action "Continue" (its own action table at 0xfee5120: VK_SPACE) decrements left, ends the death
//! cut-sequence and sends HITMAN_RESPAWN: 47 stands up again at full health (`scratch/respawn_probe.py`: back at the
//! level start, health 100, walks). With left == 0 the mission fails as before (death.rs then waits for Accept).
//! Here: the LevelControl event handler (0xfd05ae0 = the one with the death code above; vtable 0xfeb2f38 slot +0x1c,
//! thiscall + 1 argument, ret 4; `scratch/lc_find2.py`: the live object, -1 / -1 on a direct load) records the
//! LevelControl; the first time a new one is seen (a mission start or restart), the counts are written: the
//! difficulty of the profile's current savegame (the game's own way, e.g. 0xfd02673: a profile object 0x21 bytes,
//! ctor 0xfd246b0, vfunc 0x58 = load Hitman.sav, vfunc 0x40 = the current record, +0x14 = Difficulty: 0 Easy,
//! 1 Normal, 2 Hard = Professional) -> ini [Menu] RespawnsEasy (10) / RespawnsNormal (3) / RespawnsPro (0).
//! Respawns=1 to use it; default 0 = the game's own values (KNOWN BUG below: a death after a respawn on the real
//! menu route is never handled by the engine).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, AtomicIsize, Ordering::SeqCst};

const VT_MISSION: usize = 0x0feb_22cc;                 // the object TerminateLevel runs on at a failed end
const LC_EVENT: usize = 0x0fd0_5ae0;                  // LevelControl (vtable 0xfeb2f38) event handler, slot +0x1c
const PROFILE_CTOR: usize = 0x0fd2_46b0;
const VT_LO: usize = 0x0feb_0000;
const VT_HI: usize = 0x0feb_8000;
pub(crate) static RP_COUNTS: [AtomicIsize; 3] = [AtomicIsize::new(RP_UNLIMITED as isize), AtomicIsize::new(5), AtomicIsize::new(0)];
/// Easy's "unlimited" respawns (spec 2026-12-01): a count no mission uses up.
pub(crate) const RP_UNLIMITED: i32 = 9999;
pub(crate) static RP_LC: AtomicUsize = AtomicUsize::new(0);         // the LevelControl seen last
static RP_SLOTS: AtomicUsize = AtomicUsize::new(0);
static RP_SET: AtomicUsize = AtomicUsize::new(0);                   // tests: missions given counts
static RP_DIFF: AtomicIsize = AtomicIsize::new(-1);                 // tests: difficulty read (-1 = unread)
static mut RP_ORIG: usize = 0;
static mut RP_ORIG2: usize = 0;
static mut RP_VT_MISSION: usize = 0;
pub(crate) static RP_MISSION: AtomicUsize = AtomicUsize::new(0);    // the mission object (TerminateLevel's `this`)
const MISSION_EVENT: usize = 0x0fd0_6840;               // its event handler (thiscall + 1, ret 4; 12 vtable slots)

unsafe extern "thiscall" fn rp_event2(this: usize, ev: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(RP_ORIG2);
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
static RP_APPLY: AtomicUsize = AtomicUsize::new(0);                 // write the respawn counts (ini Respawns)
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
    if RP_LC.swap(this, SeqCst) != this && ok(this, 0x3d8) && RP_APPLY.load(SeqCst) == 1 {
        if let Some(nv) = &NAV {
            let d = difficulty(nv.dlc).unwrap_or(1);
            RP_DIFF.store(d, SeqCst);
            let n = RP_COUNTS[d.clamp(0, 2) as usize].load(SeqCst) as i32;
            ((this + 0x3d0) as *mut i32).write_unaligned(n);
            ((this + 0x3d4) as *mut i32).write_unaligned(n);
            RP_SET.fetch_add(1, SeqCst);
        }
    }
    orig(this, ev)
}

/// Point every vtable slot holding the LevelControl event handler at the hook. ini Respawns + the three counts.
pub(crate) unsafe fn rp_init(on: bool, counts: [i32; 3], sync: bool, dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    // the hooks go in when either part is wanted: the counts (Respawns, off by default) or the difficulty sync
    if !on && !sync { return; }
    RP_APPLY.store(on as usize, SeqCst); RP_SYNC.store(sync as usize, SeqCst);
    // a negative count (ini -1) = unlimited: the engine's counter starts at RP_UNLIMITED and is never shown
    for i in 0..3 { RP_COUNTS[i].store(if counts[i] < 0 { RP_UNLIMITED } else { counts[i] } as isize, SeqCst); }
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

/// Respawns left in the running mission (None = no mission seen / not set).
pub(crate) unsafe fn rp_left() -> Option<i32> {
    let lc = RP_LC.load(SeqCst);
    if lc == 0 || RP_SET.load(SeqCst) == 0 || !ok(lc, 0x3d8) { return None; }
    Some(((lc + 0x3d4) as *const i32).read_unaligned())
}

// ---- the death screen with respawns left: our own line (the engine's subtitle does not show on the real menu route:
// test_respawns' screenshot), and Accept = the game's Space (its "Continue" action is VK_SPACE only)
static RP_HERO: AtomicUsize = AtomicUsize::new(0);
static RP_DEAD: AtomicUsize = AtomicUsize::new(0);                  // 47 is dead with respawns left (worker, ~5x a second)
static RP_NEXT: AtomicUsize = AtomicUsize::new(0);
static mut RP_TEXT: [u8; 64] = [0; 64];
static RP_SPACE: AtomicUsize = AtomicUsize::new(0);                 // our Space is down (released with the key)

/// Worker: is 47 dead with a respawn on offer?
pub(crate) unsafe fn rp_tick(now: u32) {
    if RP_SET.load(SeqCst) == 0 { RP_DEAD.store(0, SeqCst); return; }
    if now.wrapping_sub(RP_NEXT.load(SeqCst) as u32) >= 0x8000_0000 { return; }
    RP_NEXT.store(now.wrapping_add(200) as usize, SeqCst);
    let nv = match &NAV { Some(n) => n, None => return };
    let mut h = RP_HERO.load(SeqCst);
    if h == 0 || !ok(h, 0x3030) || u32at(h) != rl(nv, VT_PLAYER) { h = hero(nv); RP_HERO.store(h, SeqCst); }
    let dead = h != 0 && ok(h, 0x3030) && ((h + 0x3024) as *const i32).read_unaligned() <= 0;
    let left = rp_left().unwrap_or(0);
    let lc = RP_LC.load(SeqCst);
    let dying = lc != 0 && ok(lc, 0x40c) && *((lc + 0x408) as *const u8) != 0;     // the engine runs its death sequence
    RP_DEAD.store((dead && dying && left > 0 && DH_HELD.load(SeqCst) == 0) as usize, SeqCst);
    RP_DBG.store(dead as usize | (dying as usize) << 1 | ((RP_DEAD_SINCE.load(SeqCst) != 0) as usize) << 2, SeqCst);
    // KNOWN BUG (2026-12-01): after a respawn on the real menu route the engine ignores the next death (no
    // cut-sequence, +0x408 stays 0: `scratch/respawn_diff.py --route`) - 47 lies dead for good, and calling
    // TerminateLevel on the mission object (vtable 0xfeb22cc, `scratch/term_this.py`) from here ends the process.
    // Counted for tests (dbg bit 2); the feature is off by default (ini Respawns=0) until this is solved.
    if dead && !dying && DH_HELD.load(SeqCst) == 0 { RP_DEAD_SINCE.store(1, SeqCst); } else { RP_DEAD_SINCE.store(0, SeqCst); }
}
static RP_DEAD_SINCE: AtomicUsize = AtomicUsize::new(0);
static mut RP_DEAD_T: f64 = 0.0;
static RP_DBG: AtomicUsize = AtomicUsize::new(0);
/// Test export: 47 dead | engine death sequence << 1 | fallback timer running << 2 | fallbacks << 8 | missions set << 16.
#[no_mangle]
pub extern "system" fn c47menu_respawn_dbg() -> usize { RP_DBG.load(SeqCst) | (RP_FALLBACKS.load(SeqCst) & 0xff) << 8 | (RP_SET.load(SeqCst) & 0xff) << 16 }
static RP_FALLBACKS: AtomicUsize = AtomicUsize::new(0);

/// The line drawn on the death screen while a respawn is on offer.
pub(crate) unsafe fn rp_text() -> Option<&'static [u8]> {
    if RP_DEAD.load(SeqCst) == 0 { return None; }
    let left = rp_left()?;
    let t = &mut *core::ptr::addr_of_mut!(RP_TEXT);
    let mut n = 0;
    let mut put = |s: &[u8], t: &mut [u8; 64]| { for &c in s { if n < 62 { t[n] = c; n += 1; } } };
    if left >= RP_UNLIMITED - 1000 {
        put(b"Press Space to continue", t);
        t[n] = 0;
        return Some(&t[..n + 1]);
    }
    put(b"Press Space to continue - ", t);
    let mut d = [0u8; 4]; let mut k = 0; let mut v = left.max(0) as u32;
    loop { d[k] = b'0' + (v % 10) as u8; k += 1; v /= 10; if v == 0 || k == 4 { break; } }
    while k > 0 { k -= 1; put(&d[k..k + 1], t); }
    put(if left == 1 { b" respawn left" } else { b" respawns left" }, t);
    t[n] = 0;
    Some(&t[..n + 1])
}

/// Window hook: while a respawn is on offer, Enter / E / the left click (the pad's A / RT) = the game's Space.
pub(crate) unsafe fn rp_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    // Space follows the player's own key: down with it, up with it (a Space held on for many frames through the
    // respawn left the engine unable to start the next death's cut-sequence)
    let up = match msg { 0x0101 => matches!(wp, 0x0D | 0x45), 0x0202 => true, _ => false };
    if up && RP_SPACE.swap(0, SeqCst) != 0 {
        if let Some(nv) = &NAV { (nv.post.unwrap())(h, 0x0101, 0x20, 1 | (0x39 << 16) | (3 << 30)); }
        return Some(0);
    }
    if RP_DEAD.load(SeqCst) == 0 { return None; }
    let go = match msg { 0x0100 => lp & (1 << 30) == 0 && matches!(wp, 0x0D | 0x45), 0x0201 => true, _ => false };
    if go {
        if let Some(nv) = &NAV { (nv.post.unwrap())(h, 0x0100, 0x20, 1 | (0x39 << 16)); }
        RP_SPACE.store(1, SeqCst);
        return Some(0);
    }
    None
}

/// Test export: slots hooked | missions set << 8 | (difficulty + 1) << 16 | (left + 1) << 24 (left from the last
/// LevelControl, 0 = none).
#[no_mangle]
pub extern "system" fn c47menu_respawn() -> usize {
    let left = unsafe { rp_left() }.map(|l| (l + 1).clamp(0, 255) as usize).unwrap_or(0);
    RP_SLOTS.load(SeqCst) & 0xff | (RP_SET.load(SeqCst) & 0xff) << 8 | (((RP_DIFF.load(SeqCst) + 1) as usize) & 0xff) << 16 | left << 24
}

/// Test export: the LevelControl seen by the event hook.
#[no_mangle]
pub extern "system" fn c47menu_lc() -> usize { RP_LC.load(SeqCst) }
