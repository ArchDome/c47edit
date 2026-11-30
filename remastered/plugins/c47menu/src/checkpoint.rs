//! c47menu: Checkpoint lite (tasks/FIXES.md "In-mission save / load", milestones c/d; prototype scratch/save_proto.py).
//!   F5 (CheckpointSaveKey) in a mission: remember 47 (position, facing, health, armour) and every dead character
//!       (its unique group name - the parent of its track-link object - plus body position and facing).
//!   F8 (CheckpointLoadKey): restart the mission the game's own way (QuickRestart's route: death screen -> briefing
//!       laptop -> power -> OK); once the mission runs again (the briefing laptop closed, no menu up for 1 s) the
//!       checkpoint is replayed on the game thread: 47 placed (vfunc 0x5a0(matrix, pos)) + health/armour, every dead
//!       one killed again (the scripts' Die native 0xfe009c0) and its body put back (vfunc 0x5a0) half a second later.
//! Kept in memory for this game session. Not restored (yet): items / ammo (47 gets the laptop loadout), living NPCs'
//! positions and routines, doors, alarms, scene values.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

const VT_TLO: usize = 0x0fec_a998;                     // characters' track-link objects (headless TLO_VTABLE)
const DIE_NATIVE: usize = 0x0fe0_09c0;                 // thiscall, no args (scripts' Die)
const MAX_DEAD: usize = 64;
pub(crate) const WM_CK: u32 = 0x8000 + 0x0c48;          // WM_APP + x: wParam 1 = replay 47 + kills, 2 = place bodies

pub(crate) struct Dead { pub(crate) name: [u8; 48], pub(crate) pos: [f32; 3], pub(crate) mtx: [u8; 36] }
pub(crate) struct Ck {
    pub(crate) valid: bool, pub(crate) pos: [f32; 3], pub(crate) mtx: [u8; 36], pub(crate) hp: i32, pub(crate) ar: i32,
    pub(crate) n: usize, pub(crate) dead: [Dead; MAX_DEAD],
}
pub(crate) static mut CK: Ck = Ck { valid: false, pos: [0.0; 3], mtx: [0; 36], hp: 0, ar: 0, n: 0,
    dead: [const { Dead { name: [0; 48], pos: [0.0; 3], mtx: [0; 36] } }; MAX_DEAD] };
pub(crate) static CK_SAVE_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_LOAD_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_PHASE: AtomicUsize = AtomicUsize::new(0);  // 0 idle, 1 restarting, 2 waiting for the mission,
                                                                // 3 replayed 47 + kills (bodies due), 4 done
pub(crate) static CK_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_OLD_HERO: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_RUN_SINCE: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_DBG: AtomicUsize = AtomicUsize::new(0);    // for tests: saves | loads << 8 | dead restored << 16

#[no_mangle]
pub extern "system" fn c47menu_checkpoint() -> usize { CK_DBG.load(SeqCst) | (CK_PHASE.load(SeqCst) << 28) }

unsafe fn group_name(tlo: usize) -> usize { let p = u32at(tlo + 0x44); if ok(p, 0x40) { u32at(p + 0x34) } else { 0 } }
unsafe fn same_name(a: usize, b: &[u8; 48]) -> bool {
    if !ok(a, 1) { return false; }
    for i in 0..48 { let c = *((a + i) as *const u8); if c != b[i] { return false; } if c == 0 { return true; } }
    false
}

/// Game thread (window hook): F5 in a mission.
pub(crate) unsafe fn ck_save() -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3030) || ((h + 0x3024) as *const i32).read_unaligned() <= 0 { return false; }
    let ck = &mut *core::ptr::addr_of_mut!(CK);
    for i in 0..3 { ck.pos[i] = f32at(h + 0x8e8 + 4 * i); }
    for i in 0..36 { ck.mtx[i] = *((h + 0x8c4 + i) as *const u8); }
    ck.hp = ((h + 0x3024) as *const i32).read_unaligned(); ck.ar = ((h + 0x3028) as *const i32).read_unaligned();
    ck.n = 0;
    let vt = rl(nv, VT_TLO);
    for_objects(nv, &mut |t| {
        if ck.n >= MAX_DEAD || u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) == 0 { return; }
        let nm = group_name(t); let par = u32at(t + 0x44);
        if nm == 0 || !ok(par, 0x20) { return; }
        let d = &mut ck.dead[ck.n];
        d.name = [0; 48];
        for i in 0..47 { let c = *((nm + i) as *const u8); d.name[i] = c; if c == 0 { break; } }
        for i in 0..3 { d.pos[i] = f32at(par + 8 + 4 * i); }
        for i in 0..36 { d.mtx[i] = *((t + 0x8c4 + i) as *const u8); }
        ck.n += 1;
    });
    ck.valid = true;
    CK_DBG.fetch_add(1, SeqCst);
    true
}

/// vfunc 0x5a0(&matrix3x3 (+16 spare bytes), &pos (+4 spare)) - the scripts' SetAbsolutePosition / MoveHitman call.
unsafe fn place(obj: usize, mtx: &[u8; 36], pos: &[f32; 3]) {
    let mut m = [0u8; 52]; m[..36].copy_from_slice(mtx);
    let p = [pos[0], pos[1], pos[2], 0.0f32];
    let f: unsafe extern "thiscall" fn(usize, *const u8, *const f32) = core::mem::transmute(u32at(u32at(obj) + 0x5a0));
    f(obj, m.as_ptr(), p.as_ptr());
}

/// Game thread: F8 - start the restart (QuickRestart's state machine) with a replay pending.
pub(crate) unsafe fn ck_load(h: usize) -> bool {
    if !(*core::ptr::addr_of!(CK)).valid || RS_STATE.load(SeqCst) != 0 { return false; }
    let nv = match &NAV { Some(n) => n, None => return false };
    let old = hero(nv);
    if !rs_kill() { return false; }
    let now = match TICKS { Some(t) => t(), None => return false };
    CK_OLD_HERO.store(old, SeqCst);
    RS_HWND.store(h, SeqCst); RS_AT.store(now.wrapping_add(2500) as usize, SeqCst);
    RS_UNTIL.store(now.wrapping_add(60_000) as usize, SeqCst); RS_STATE.store(1, SeqCst);
    CK_PHASE.store(1, SeqCst); CK_RUN_SINCE.store(0, SeqCst);
    true
}

/// Worker, every tick: after the restart, wait until the mission runs, then have the game thread replay.
pub(crate) unsafe fn ck_tick(now: u32) {
    let ph = CK_PHASE.load(SeqCst);
    if ph == 0 || ph == 4 { return; }
    let nv = match &NAV { Some(n) => n, None => { CK_PHASE.store(0, SeqCst); return } };
    let h = RS_HWND.load(SeqCst);
    match ph {
        1 => { if RS_STATE.load(SeqCst) == 0 { CK_PHASE.store(2, SeqCst); CK_AT.store(now.wrapping_add(120_000) as usize, SeqCst); } }
        2 => {
            if now.wrapping_sub(CK_AT.load(SeqCst) as u32) < 0x8000_0000 { CK_PHASE.store(0, SeqCst); return; }   // gave up
            let hr = hero(nv);
            let running = hr != 0 && hr != CK_OLD_HERO.load(SeqCst) && ok(hr, 0x3030)
                && ((hr + 0x3024) as *const i32).read_unaligned() > 0 && !laptop_up() && !menu_up_worker(now);
            if !running { CK_RUN_SINCE.store(0, SeqCst); return; }
            let since = CK_RUN_SINCE.load(SeqCst);
            if since == 0 { CK_RUN_SINCE.store(now as usize | 1, SeqCst); return; }
            if now.wrapping_sub(since as u32) < 1000 { return; }
            (nv.post.unwrap())(h, WM_CK, 1, 0);
            CK_PHASE.store(3, SeqCst); CK_AT.store(now.wrapping_add(500) as usize, SeqCst);
        }
        3 => {
            if now.wrapping_sub(CK_AT.load(SeqCst) as u32) < 0x8000_0000 {
                (nv.post.unwrap())(h, WM_CK, 2, 0); CK_PHASE.store(4, SeqCst);
            }
        }
        _ => {}
    }
}

/// Game thread: WM_CK from the worker. 1 = 47 + kills, 2 = put the bodies back.
pub(crate) unsafe fn ck_message(wp: usize) {
    let nv = match &NAV { Some(n) => n, None => return };
    let ck = &*core::ptr::addr_of!(CK);
    if !ck.valid { return; }
    let vt = rl(nv, VT_TLO);
    if wp == 1 {
        let h = hero(nv);
        if h != 0 && ok(h, 0x3030) {
            place(h, &ck.mtx, &ck.pos);
            ((h + 0x3024) as *mut i32).write_unaligned(ck.hp); ((h + 0x3028) as *mut i32).write_unaligned(ck.ar);
        }
        let die: unsafe extern "thiscall" fn(usize) = core::mem::transmute(rl(nv, DIE_NATIVE));
        let mut killed = 0usize;
        for_objects(nv, &mut |t| {
            if u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 0 { return; }
            let nm = group_name(t);
            if (0..ck.n).any(|i| same_name(nm, &ck.dead[i].name)) { die(t); killed += 1; }
        });
        CK_DBG.fetch_add((1 << 8) | (killed << 16), SeqCst);
        toast(TOAST_CK_LOADED);
    } else if wp == 2 {
        for_objects(nv, &mut |t| {
            if u32at(t) != vt || !ok(t, 0x900) { return; }
            let nm = group_name(t);
            if let Some(i) = (0..ck.n).find(|&i| same_name(nm, &ck.dead[i].name)) { place(t, &ck.dead[i].mtx, &ck.dead[i].pos); }
        });
        CK_PHASE.store(0, SeqCst);
    }
}
