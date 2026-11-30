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
const DRESS_PATH: usize = 0x0fee_4f04;                 // "AllLevels/HitmanDress.zip\HitmanDress"
const MSG_CHANGED_CLOTHES: usize = 0x0fee_4eec;        // "Hitman_ChangedClothes"
const MSG_SRC_FILE: usize = 0x0fee_543c;               // the source-file string the level start passes with it
pub(crate) const WM_CK: u32 = 0x8000 + 0x0c48;          // WM_APP + x: wParam 1 = replay 47 + kills, 2 = place bodies

pub(crate) struct Dead { pub(crate) name: [u8; 48], pub(crate) pos: [f32; 3], pub(crate) mtx: [u8; 36] }
pub(crate) struct Ck {
    pub(crate) valid: bool, pub(crate) pos: [f32; 3], pub(crate) mtx: [u8; 36], pub(crate) hp: i32, pub(crate) ar: i32,
    pub(crate) dress: [u8; 48],                        // 47's outfit (vfunc 0x508: "Hero" = his own suit)
    pub(crate) n: usize, pub(crate) dead: [Dead; MAX_DEAD],
}
pub(crate) static mut CK: Ck = Ck { valid: false, pos: [0.0; 3], mtx: [0; 36], hp: 0, ar: 0, dress: [0; 48], n: 0,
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

// ---- the checkpoint file: <game>\c47_checkpoint.bin, so a checkpoint survives quitting the game.
// Stamped with a fingerprint of the level (FNV-1a over every character's group name, order-independent: XOR of the
// per-name hashes) - F8 only loads a file that belongs to the mission being played.
const CK_MAGIC: u32 = 0x4b43_3437;                     // "47CK"
pub(crate) static CK_LEVEL: AtomicUsize = AtomicUsize::new(0);   // fingerprint the checkpoint in memory belongs to
pub(crate) static CK_PRINT_HERE: AtomicUsize = AtomicUsize::new(0);
/// For tests: (fingerprint of the checkpoint in memory, fingerprint of the level at the last F8).
#[no_mangle]
pub extern "system" fn c47menu_ck_prints() -> u64 { ((CK_LEVEL.load(SeqCst) as u64) << 32) | CK_PRINT_HERE.load(SeqCst) as u64 }
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnRWFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;

unsafe fn level_print(nv: &Nav) -> usize {
    let vt = rl(nv, VT_TLO);
    let mut acc: u32 = 0;
    for_objects(nv, &mut |t| {
        if u32at(t) != vt { return; }
        let nm = group_name(t);
        if !ok(nm, 1) { return; }
        let mut h: u32 = 0x811c_9dc5; let mut i = 0;
        while i < 64 { let c = *((nm + i) as *const u8); if c == 0 { break; } h = (h ^ c as u32).wrapping_mul(0x0100_0193); i += 1; }
        acc ^= h;
    });
    acc as usize
}

type FnGetModuleFileNameA2 = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
unsafe fn ck_path(out: &mut [u8; 300]) -> bool {
    // <folder of hitman.exe>\c47_checkpoint.bin (GetModuleFileNameA(NULL) = the game's own exe)
    let f = export(module(b"kernel32.dll"), b"GetModuleFileNameA");
    if f == 0 { return false; }
    let f: FnGetModuleFileNameA2 = core::mem::transmute(f);
    let n = f(0, out.as_mut_ptr(), 260) as usize;
    if n == 0 || n >= 260 { return false; }
    let mut cut = 0; let mut i = n;
    while i > 0 { i -= 1; if out[i] == b'\\' || out[i] == b'/' { cut = i + 1; break; } }
    if cut == 0 { return false; }
    for (j, c) in b"c47_checkpoint.bin\0".iter().enumerate() { out[cut + j] = *c; }
    true
}

unsafe fn ck_file(write: bool) -> bool {
    let k = module(b"kernel32.dll");
    let (cf, rw, ch) = (export(k, b"CreateFileA"), export(k, if write { &b"WriteFile"[..] } else { &b"ReadFile"[..] }), export(k, b"CloseHandle"));
    if cf == 0 || rw == 0 || ch == 0 { return false; }
    let mut path = [0u8; 300];
    if !ck_path(&mut path) { return false; }
    let cf: FnCreateFileA = core::mem::transmute(cf); let rw: FnRWFile = core::mem::transmute(rw);
    let ch: FnCloseHandle = core::mem::transmute(ch);
    let hf = if write { cf(path.as_ptr(), 0x4000_0000, 0, 0, 2, 0x80, 0) } else { cf(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0) };
    if hf == -1 { return false; }
    let ck = core::ptr::addr_of_mut!(CK) as *mut u8;
    let size = core::mem::size_of::<Ck>() as u32;
    let mut head = [CK_MAGIC, CK_LEVEL.load(SeqCst) as u32, size];
    let mut done = 0u32;
    let ok_ = if write {
        rw(hf, head.as_mut_ptr() as *mut u8, 12, &mut done, 0) != 0 && done == 12 && rw(hf, ck, size, &mut done, 0) != 0 && done == size
    } else {
        let mut tmp = [0u32; 3];
        let good = rw(hf, tmp.as_mut_ptr() as *mut u8, 12, &mut done, 0) != 0 && done == 12 && tmp[0] == CK_MAGIC && tmp[2] == size;
        good && { CK_LEVEL.store(tmp[1] as usize, SeqCst); rw(hf, ck, size, &mut done, 0) != 0 && done == size }
    };
    ch(hf);
    ok_
}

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
    ck.dress = [0; 48];
    let get: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(h) + 0x508));
    let d = get(h);
    if ok(d, 1) { for i in 0..47 { let c = *((d + i) as *const u8); ck.dress[i] = c; if c == 0 { break; } } }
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
    CK_LEVEL.store(level_print(nv), SeqCst);
    ck_file(true);                                    // also on disk: survives quitting the game
    CK_DBG.fetch_add(1, SeqCst);
    true
}

/// Game thread: is there a checkpoint for THIS mission (in memory, else from the file)?
pub(crate) unsafe fn ck_available() -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let here = level_print(nv);
    if (*core::ptr::addr_of!(CK)).valid && CK_LEVEL.load(SeqCst) == here { return true; }
    let read = ck_file(false);
    CK_DBG.fetch_or(if read { 1 << 24 } else { 1 << 26 }, SeqCst);             // for tests: file read / not read
    if read && CK_LEVEL.load(SeqCst) == here { CK_DBG.fetch_or(1 << 25, SeqCst); }
    CK_PRINT_HERE.store(here, SeqCst);
    let ok_ = read && (*core::ptr::addr_of!(CK)).valid && CK_LEVEL.load(SeqCst) == here
        && (*core::ptr::addr_of!(CK)).n <= MAX_DEAD;
    if !ok_ { (*core::ptr::addr_of_mut!(CK)).valid = false; }
    ok_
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
            // a disguise: what the level start does with strHitmanDress (HitmanDlc 0xfd06840) - vfunc 0x504(dress,
            // "AllLevels/HitmanDress.zip\HitmanDress"), then the "Hitman_ChangedClothes" message for the scripts
            if ck.dress[0] != 0 && &ck.dress[..5] != b"Hero\0" {
                let set: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u32 = core::mem::transmute(u32at(u32at(h) + 0x504));
                if set(h, ck.dress.as_ptr(), rl(nv, DRESS_PATH)) != 0 {
                    let si = u32at(nv.sysi_var);
                    let mgr = if ok(si, 0x60) { u32at(si + 0x59) } else { 0 };
                    if ok(mgr, 4) {
                        let msg: unsafe extern "thiscall" fn(usize, usize, usize, u32, u32, u32) -> usize =
                            core::mem::transmute(u32at(u32at(mgr) + 0xf8));
                        let id = msg(mgr, rl(nv, MSG_CHANGED_CLOTHES), rl(nv, MSG_SRC_FILE), 0x29f, 0, 0);
                        let send: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(h) + 0x268));
                        send(h, id);
                    }
                }
            }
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
