//! c47menu: a patrol guard who stops walking his round is missed (feature `patrol_checkin`, ini [Alert] PatrolMissS,
//! 0 = off, the default; needs alert_levels; tasks/notes/notoriety.md "Rank 8b").
//!
//! C47's patrols are single guards on waypoint loops (AllLevels/Std/PatrolGuard.sdl and the per-level patrol scripts
//! that extend it); there is no "my patrol group" in the scripts. So instead of a leader counting heads: every
//! character whose script has a state named "*.Patrol" is remembered while he is alive (his script VM, track-link
//! object +0xa43, keeps its state table at +0x5d / +0x65; saves.rs reads the same table). When one is dead (or put to
//! sleep by the syringe: the engine treats that as dead) for PatrolMissS game seconds, his round is missed: the alert
//! level goes to 1 (alert.rs) once per guard, with the toast "A patrol guard missed his round". Found bodies raise
//! the level on their own (alert.rs); this catches the hidden ones.
//! Test export: c47menu_patrol = [patrol guards tracked, of them dead, rounds missed, game second of the last miss,
//! scans].
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const MAXP: usize = 64;
const DEAD_FLAG: usize = 0x76e;                        // track-link object: 1 = dead (sedative.rs uses the same)
static mut PC_T: [usize; MAXP] = [0; MAXP];            // track-link objects of patrol guards seen alive this mission
static mut PC_DEAD_AT: [i32; MAXP] = [0; MAXP];        // game second he was first seen dead (0 = alive)
static mut PC_DONE: [bool; MAXP] = [false; MAXP];      // his miss was reported
static mut PC_N: usize = 0;
static PC_CUI: AtomicUsize = AtomicUsize::new(0);
static PC_MISS_S: AtomicUsize = AtomicUsize::new(0);   // [Alert] PatrolMissS (0 = off)
static PC_CALLS: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub static mut c47menu_patrol: [i32; 5] = [0; 5];
unsafe fn dbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_patrol) as *mut i32).add(i) }

/// alert.rs al_init: [Alert] PatrolMissS.
pub(crate) fn pc_set(miss_s: i32) { PC_MISS_S.store(miss_s.max(0) as usize, SeqCst); }

/// Does the character's script have a state whose name ends in ".Patrol"?
unsafe fn is_patrol(t: usize) -> bool {
    let vm = u32at(t + 0xa43);
    if !ok(vm, 0xfa) { return false; }
    let tab = u32at(vm + 0x5d); let n = u32at(vm + 0x65);
    if n == 0 || n > 512 || !ok(tab, 4 * n) { return false; }
    const SUF: &[u8] = b".Patrol";
    for i in 0..n {
        let rec = u32at(tab + 4 * i);
        if !ok(rec, 12) { continue; }
        let s = u32at(rec + 8);
        if !ok(s, 1) { continue; }
        let mut len = 0; while len < 96 && ok(s + len, 1) && *((s + len) as *const u8) != 0 { len += 1; }
        if len >= SUF.len() && len < 96 && core::slice::from_raw_parts((s + len - SUF.len()) as *const u8, SUF.len()) == SUF { return true; }
    }
    false
}

/// alert.rs al_frame (game thread, every 15th frame): returns how many patrol guards just missed their round.
pub(crate) unsafe fn pc_frame(nv: &Nav, now: i32) -> usize {
    let miss = PC_MISS_S.load(SeqCst) as i32;
    if miss <= 0 { return 0; }
    if PC_CALLS.fetch_add(1, SeqCst) % 4 != 0 { return 0; }       // about once a second
    let cui = CUI_PTR.load(SeqCst);
    if cui != 0 && PC_CUI.swap(cui, SeqCst) != cui {              // a new mission: forget the last one's guards
        PC_N = 0; *dbg(0) = 0; *dbg(1) = 0; *dbg(2) = 0; *dbg(3) = 0;
    }
    *dbg(4) += 1;
    let vt = rl(nv, VT_TLO);
    let ts = &mut *core::ptr::addr_of_mut!(PC_T);
    let dead_at = &mut *core::ptr::addr_of_mut!(PC_DEAD_AT);
    let done = &mut *core::ptr::addr_of_mut!(PC_DONE);
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0x900) { return; }
        let dead = *((t + DEAD_FLAG) as *const u8) == 1;
        if let Some(i) = ts[..PC_N].iter().position(|&x| x == t) {
            if dead && dead_at[i] == 0 { dead_at[i] = now.max(1); }
        } else if !dead && PC_N < MAXP && is_patrol(t) {
            ts[PC_N] = t; dead_at[PC_N] = 0; done[PC_N] = false; PC_N += 1;
        }
    });
    let mut out = 0;
    let mut ndead = 0;
    for i in 0..PC_N {
        if dead_at[i] == 0 { continue; }
        ndead += 1;
        if !done[i] && now - dead_at[i] >= miss { done[i] = true; out += 1; *dbg(2) += 1; *dbg(3) = now; }
    }
    *dbg(0) = PC_N as i32; *dbg(1) = ndead;
    out
}
