//! c47menu: Checkpoint lite (tasks/FIXES.md "In-mission save / load", milestones c/d; prototype scratch/save_proto.py).
//!   F5 (CheckpointSaveKey) in a mission: remember 47 (position, facing, health, armour) and every dead character
//!       (its unique group name - the parent of its track-link object - plus body position and facing).
//!   F8 (CheckpointLoadKey): restart the mission the game's own way (QuickRestart's route: death screen -> briefing
//!       laptop -> power -> OK); once the mission runs again (the briefing laptop closed, no menu up for 1 s) the
//!       checkpoint is replayed on the game thread: 47 placed (vfunc 0x5a0(matrix, pos)) + health/armour, every dead
//!       one killed again (the scripts' Die native 0xfe009c0) and its body put back (vfunc 0x5a0) half a second later.
//! Also restored: 47's items (the laptop loadout the restart gives him is made the saved set) and each item's
//! reserve ammo (2026-11-30). Kept in memory and in <game>\c47_checkpoint.bin. Not restored (yet): clip ammo (full),
//! items with no template in the level's Items_Group, living NPCs' positions and routines, doors, alarms, scene values.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

pub(crate) const VT_TLO: usize = 0x0fec_a998;                     // characters' track-link objects (headless TLO_VTABLE)
const DIE_NATIVE: usize = 0x0fe0_09c0;                 // thiscall, no args (scripts' Die)
pub(crate) const MAX_DEAD: usize = 64;
const DRESS_PATH: usize = 0x0fee_4f04;                 // "AllLevels/HitmanDress.zip\HitmanDress"
const MSG_CHANGED_CLOTHES: usize = 0x0fee_4eec;        // "Hitman_ChangedClothes"
const MSG_SRC_FILE: usize = 0x0fee_543c;               // the source-file string the level start passes with it
pub(crate) const WM_CK: u32 = 0x8000 + 0x0c48;          // WM_APP + x: wParam 1 = replay 47 + kills, 2 = place bodies

// 47's inventory (2026-11-30, scratch/inv_getlist.py + inv_add.py): the engine's own item messages, sent to 47 with
// hero vfunc 0x268(id, param) - ids from the message manager [sysi+0x59] vfunc 0xf8(name, file, line):
//   MSG_GETINVENTORYLIST(&list): list = 28-byte growable array (init HitmanDlc 0xfe7e8f0, fastcall; its own inline
//     storage follows the header); list+4 -> [?, ?, count, refs...] = 47's 'Item' wrappers (as Doors.cpp asks)
//   MSG_ADDITEMTOINVENTORY(template ref): what the level start does with the laptop loadout - template = child of
//     the "Items_Group" object ([sysi+0x59] vfunc 0x30 -> vfunc 0x9c(name, &ref)), by name via its vfunc 0x3fc
//   MSG_REMOVEITEMFROMINVENTORY(wrapper ref); a ref sits 4 bytes before its object
// A wrapper's first child (+0x70) is the item's model ("Uzi"); its template is the Items_Group child that has a child
// of that name ("SubUzi"). Reserve ammo per wrapper: hero vfunc 0x7d8(w) / 0x7dc(w, n). Clip ammo is not kept.
const LIST_INIT: usize = 0x0fe7_e8f0;
// Playtest 018 ("died with a knife in hand, the knife was gone after the respawn"): 24 dropped every item past the 24th
// - and picked-up items are at the end of 47's list (test_saves_many_items: 27 items -> M16, Deagle, kitchen knife lost).
// 64 = what inventory() reads. Ck is written raw: saves / c47_checkpoint.bin from older builds fail their size check
// (head_ok / ck_file: not loaded, never misread).
pub(crate) const MAX_ITEMS: usize = 64;
pub(crate) const INV_MAX: usize = 128;                             // 47's items read at once (giveall = 65); a save keeps MAX_ITEMS (its file format)
pub(crate) struct Item { pub(crate) tmpl: [u8; 48], pub(crate) ammo: i32 }
pub(crate) struct Dead { pub(crate) name: [u8; 48], pub(crate) pos: [f32; 3], pub(crate) mtx: [u8; 36] }
/// Dead.name[STRIPPED_AT] = 1: 47 had taken this body's clothes (see ck_capture).
pub(crate) const STRIPPED_AT: usize = 47;
static CK_NUDE: AtomicUsize = AtomicUsize::new(0);
/// Tests: stripped bodies saved | stripped again by the last load << 16.
#[no_mangle]
pub extern "system" fn c47menu_ck_nude() -> usize { CK_NUDE.load(SeqCst) }
pub(crate) struct Ck {
    pub(crate) valid: bool, pub(crate) pos: [f32; 3], pub(crate) mtx: [u8; 36], pub(crate) hp: i32, pub(crate) ar: i32,
    pub(crate) dress: [u8; 48],                        // 47's outfit (vfunc 0x508: "Hero" = his own suit)
    pub(crate) n: usize, pub(crate) dead: [Dead; MAX_DEAD],
    pub(crate) ni: usize, pub(crate) items: [Item; MAX_ITEMS],   // ni = usize::MAX: inventory not read (keep loadout)
}
pub(crate) static mut CK: Ck = Ck { valid: false, pos: [0.0; 3], mtx: [0; 36], hp: 0, ar: 0, dress: [0; 48], n: 0,
    dead: [const { Dead { name: [0; 48], pos: [0.0; 3], mtx: [0; 36] } }; MAX_DEAD],
    ni: usize::MAX, items: [const { Item { tmpl: [0; 48], ammo: 0 } }; MAX_ITEMS] };
pub(crate) static CK_SAVE_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_LOAD_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_PHASE: AtomicUsize = AtomicUsize::new(0);  // 0 idle, 1 restarting, 2 waiting for the mission,
                                                                // 3 replayed 47 + kills (bodies due), 4 done
pub(crate) static CK_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_OLD_HERO: AtomicUsize = AtomicUsize::new(0);
/// soak bug A (2026-12-09): the fresh mission's 47 can be built at the SAME address as the old one (the heap reuses
/// the block; in the soak from the 3rd-4th load of a session on, and then every load). Phases 1 / 2 / 5 waited for a
/// 47 at another address, never saw one, gave up after 120 s, and the load ended at a fresh mission start (start
/// items, start spot, the dead alive). 1 = the old 47 has been seen gone or dead since this load started: from then
/// on a living 47 at the old address is the new one.
static CK_HERO_GONE: AtomicUsize = AtomicUsize::new(0);
static CK_REUSE: AtomicUsize = AtomicUsize::new(0);
/// Tests: loads whose new 47 had the old 47's address.
#[no_mangle]
pub extern "system" fn c47menu_ck_reuse() -> usize { CK_REUSE.load(SeqCst) }
static CK_WHY: AtomicUsize = AtomicUsize::new(0);
/// Tests (soak bug A): why phase 2 of the last load waited - every reason seen (1 no 47, 2 47 at the old address and
/// not seen gone, 4 no health block, 8 dead, 16 laptop up, 32 menu up, 64 cutscene, 128 steady for 1 s of wall time but
/// not yet for 1 s of game time and 10 mission frames) | the last one << 8 | waiting ticks << 16.
#[no_mangle]
pub extern "system" fn c47menu_ck_why() -> usize { CK_WHY.load(SeqCst) }
/// `hr` is the restarted mission's 47 (not the one the load started with).
/// Messy soak C5_1 (seed 47 step 21, 2026-12-20): a QuitLevel load read "no 47" for a moment while the OLD level was
/// still up (ck_why 0x..0103: reasons 1 and 2), took the old 47 that came back at the same address for the fresh one,
/// and replayed onto the old level 6 s after F9 - the fresh mission then ran with nothing restored (47 at the start,
/// the bodies in Being.Respawn, the living at their start spots). A 47 at the old address counts as the fresh one only
/// once a scene has been pushed since the load started (airport.rs am_seq; every restart route pushes the mission).
static CK_SEQ0: AtomicUsize = AtomicUsize::new(0);
static CK_SAME_WAIT: AtomicUsize = AtomicUsize::new(0);
/// Tests: times phase 1 / 2 saw the old 47's address back with no scene pushed yet (not taken as the fresh 47).
#[no_mangle]
pub extern "system" fn c47menu_ck_same_wait() -> usize { CK_SAME_WAIT.load(SeqCst) }
unsafe fn new_hero(hr: usize) -> bool {
    if hr == 0 { return false; }
    if hr != CK_OLD_HERO.load(SeqCst) { return true; }
    if CK_HERO_GONE.load(SeqCst) == 0 { return false; }
    if crate::airport::am_hooked() && crate::airport::am_seq() == CK_SEQ0.load(SeqCst) { CK_SAME_WAIT.fetch_add(1, SeqCst); return false; }
    true
}
static CK_STEP1: AtomicUsize = AtomicUsize::new(0);             // this load's step 1 (WM_CK 1) is done
pub(crate) static CK_DEFER: AtomicUsize = AtomicUsize::new(0);  // for tests: replay steps put off (hero_ids_ok)
#[no_mangle]
pub extern "system" fn c47menu_ck_defer() -> usize { CK_DEFER.load(SeqCst) }
// ---- how the last replay ended (saves-fail, 2026-12-22; code review of the saves, findings 1 + 3). CK_PHASE goes to 0
// both when step 2 finished and on every give-up (phase 2's 120 s, the menu route's timeout / "screen does not react",
// !ck.valid), and saves.rs used to restore the living, doors, items and scene values over the fresh mission start after
// a give-up too (soak C5_1: 47 at the start with the start loadout, the dead alive, objectives from the save).
// CK_END tells them apart: 0 running, 1 step 2 finished, else why it gave up (CK_END_*). saves.rs restores only on 1.
pub(crate) static CK_END: AtomicUsize = AtomicUsize::new(0);
pub(crate) const CK_END_DONE: usize = 1;
const CK_END_WAIT: usize = 2;          // phase 2: no running mission with a new 47 in 120 s
const CK_END_ROUTE: usize = 3;         // phase 5: the menu route timed out
const CK_END_SCREEN: usize = 4;        // phase 5: a menu screen did not react to 4 clicks
const CK_END_INVALID: usize = 5;       // the checkpoint went invalid under the replay
const CK_END_CAP: usize = 6;           // step 2 not done within CK_S2_CAP of step 1's post (deferred / phase 4 stuck)
pub(crate) const CK_END_ABORT: usize = 7;   // saves.rs gave the whole load up (its budget)
const CK_END_TEST: usize = 8;          // tests: SV_SKIP 1024 (the give-up forced)
pub(crate) const CK_END_LEVEL: usize = 9;   // a main-menu load reached another mission than the one it went for
/// Tests: how the last replay ended (0 running / none, 1 done, 2.. gave up: see CK_END_*).
#[no_mangle]
pub extern "system" fn c47menu_ck_end() -> usize { CK_END.load(SeqCst) }
fn ck_give_up(why: usize) { CK_END.store(why, SeqCst); CK_STEP1.store(0, SeqCst); CK_S2_AT.store(0, SeqCst); CK_PHASE.store(0, SeqCst); }
/// saves.rs: the load ran out of its budget - end the replay where it stands (the curtain, F5 / F9 and the lock wait on
/// CK_PHASE). A pending WM_CK 2 then finds CK_STEP1 0 and does nothing.
pub(crate) fn ck_abort() { if CK_PHASE.load(SeqCst) != 0 { ck_give_up(CK_END_ABORT); } }
/// Finding 3: step 2 had no time limit. Its "not 47's scene" deferral re-armed phase 3 every 500 ms for ever, and a
/// step-1 deferral landing between phase 3's read and its store of 4 left phase 4 set with nothing to end it: the
/// curtain and the load music for good, F5 / F9 "busy". The time WM_CK 1 was last posted (max 1: Q55; 0 = none this load):
/// phases 3 / 4 that outlast CK_S2_CAP from it give up. ini [Saves] ReplayCapMs (default 30000; 0 = no cap, the
/// MUTATE switch of test_saves_load_fail). Step 1 + step 2 take ~0.5 s and a frame.
static CK_S2_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_S2_CAP: AtomicUsize = AtomicUsize::new(30_000);
pub(crate) static CK_RUN_SINCE: AtomicUsize = AtomicUsize::new(0);
// The steady window's start in game terms: engine game time (ms) and mission frames (items.rs CUI_FRAMES) when it began.
static CK_RUN_GT: AtomicUsize = AtomicUsize::new(0);
static CK_RUN_FR: AtomicUsize = AtomicUsize::new(0);
/// Phase 2's "alive and steady" must hold for this much of the level's own running - game time AND mission frames, not
/// only wall time (see the phase-2 comment). 1 s of game time; 10 frames = 1 s for a player at 10 fps.
const CK_RUN_GAME_MS: u32 = 1000;
const CK_RUN_FRAMES: usize = 10;
static CK_RUN_SLOW: AtomicUsize = AtomicUsize::new(0);
/// Tests: loads whose steady window outlasted its 1 s of wall time waiting for the level's own frames / game time.
#[no_mangle]
pub extern "system" fn c47menu_ck_run_slow() -> usize { CK_RUN_SLOW.load(SeqCst) }
// ---- load trace (tests / research): what phases 1-2 saw and when - wall ms since the load started, the engine's game
// time, mission frames (items.rs CUI_FRAMES: CUI updates = frames of a running mission) and the scene-push count
// (airport.rs am_seq). 32 records of 6 u32: code, wall ms, game ms, frames, scene seq, extra. Codes: 1 load start,
// 2 phase-2 wait reason changed (extra = reason), 3 steady window started (extra = 47), 4 replay posted (extra =
// frames in the window << 16 | game ms in it), 5 scene pushed (extra = seq), 6 cutscene seen (extra = must-finish),
// 7 replay step 1 ran on the game thread (extra = 47), 8 the replay gave up (extra = the phase it was in).
const TR_N: usize = 32;
static mut CK_TR: [[u32; 6]; TR_N] = [[0; 6]; TR_N];
static CK_TR_N: AtomicUsize = AtomicUsize::new(0);
static CK_TR_SEQ: AtomicUsize = AtomicUsize::new(0);
static CK_TR_WHY: AtomicUsize = AtomicUsize::new(0);
static CK_TR_CS: AtomicUsize = AtomicUsize::new(0);
pub(crate) unsafe fn ck_trace(code: u32, extra: u32) {
    let n = CK_TR_N.load(SeqCst);
    if n >= TR_N { return; }
    let wall = match TICKS { Some(t) => t().wrapping_sub(CK_LOAD_AT.load(SeqCst) as u32), None => 0 };
    let gt = (crate::saves::engine_time() * 1000.0) as u32;
    (*core::ptr::addr_of_mut!(CK_TR))[n] = [code, wall, gt, crate::items::CUI_FRAMES.load(SeqCst) as u32, crate::airport::am_seq() as u32, extra];
    CK_TR_N.store(n + 1, SeqCst);
}
unsafe fn ck_trace_reset() { CK_TR_N.store(0, SeqCst); CK_TR_SEQ.store(crate::airport::am_seq(), SeqCst); CK_TR_WHY.store(0, SeqCst); CK_TR_CS.store(0, SeqCst); }
/// Tests: the last load's trace (see ck_trace) into buf (u32 records); returns the record count.
#[no_mangle]
pub unsafe extern "system" fn c47menu_ck_trace(buf: *mut u32, max: usize) -> usize {
    let n = CK_TR_N.load(SeqCst).min(max);
    let t = &*core::ptr::addr_of!(CK_TR);
    for i in 0..n { for k in 0..6 { *buf.add(i * 6 + k) = t[i][k]; } }
    n
}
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

pub(crate) unsafe fn level_print(nv: &Nav) -> usize {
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

pub(crate) unsafe fn group_name(tlo: usize) -> usize { if tlo < 0x10000 { return 0; } let p = u32at(tlo + 0x44); if ok(p, 0x40) { u32at(p + 0x34) } else { 0 } }
pub(crate) unsafe fn same_name(a: usize, b: &[u8; 48]) -> bool {
    if !ok(a, 1) { return false; }
    for i in 0..48 { let c = *((a + i) as *const u8); if c != b[i] { return false; } if c == 0 { return true; } }
    false
}

// ---------------------------------------------------------------- characters that share a group name
// A level may give several characters one group name - C4_1's 23 "ColumbianSoldier_01" (the vehicle crew; 2026-12-11).
// Bodies used to be matched by name alone, so a load killed and stacked every one of them at the single saved body
// spot. A saved body now also keeps WHICH of them it was: its place among the characters of that name in the object
// table's order (the order a fresh copy of the level builds them in; saves.rs matches the living the same way).
// Stored after the name's NUL (no format change): name[ORD_AT] = ORD_MARK, name[ORD_AT + 1] = the ordinal - only for
// names of up to 44 characters (name[46] / [47] stay as before: the length test, STRIPPED_AT). A save without it (an
// older file, a longer name) is matched to the NEAREST living character of that name - one body, one character.
const ORD_AT: usize = 45;
const ORD_MARK: u8 = 0xa7;
fn name_len(n: &[u8; 48]) -> usize { n.iter().position(|&c| c == 0).unwrap_or(48) }
pub(crate) fn ord_set(n: &mut [u8; 48], ord: usize) { if name_len(n) <= 44 && ord < 255 { n[ORD_AT] = ORD_MARK; n[ORD_AT + 1] = ord as u8; } }
pub(crate) fn ord_get(n: &[u8; 48]) -> Option<usize> { if name_len(n) <= 44 && n[ORD_AT] == ORD_MARK { Some(n[ORD_AT + 1] as usize) } else { None } }
pub(crate) const MAX_CHARS: usize = 1024;
static mut CHR_T: [usize; MAX_CHARS] = [0; MAX_CHARS];
/// Every character's track-link object, in the object table's order (one shared buffer: valid until the next call).
pub(crate) unsafe fn chars_list(nv: &Nav) -> &'static [usize] {
    let vt = rl(nv, VT_TLO);
    let l = &mut *core::ptr::addr_of_mut!(CHR_T); let mut n = 0usize;
    for_objects(nv, &mut |t| { if n < MAX_CHARS && u32at(t) == vt && ok(t, 0x900) { l[n] = t; n += 1; } });
    &(&*core::ptr::addr_of!(CHR_T))[..n]
}
/// t's place among the characters of its group name (0 = the first in the list).
pub(crate) unsafe fn ordinal(list: &[usize], t: usize) -> Option<usize> {
    let nm = group_name(t);
    if !ok(nm, 1) { return None; }
    let mut k = 0usize;
    for &u in list { if u == t { return Some(k); } if cstr_eq(group_name(u), nm) { k += 1; } }
    None
}
/// A character's world spot the way saves take it (vfunc 0x190(&matrix, &pos)).
unsafe fn own_spot(t: usize) -> [f32; 3] {
    let mut m = [0u8; 52]; let mut q = [0f32; 4];
    let get: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) = core::mem::transmute(u32at(u32at(t) + 0x190));
    get(t, m.as_mut_ptr(), q.as_mut_ptr());
    [q[0], q[1], q[2]]
}
/// The character a saved body belongs to: its name and saved ordinal; without one (or that one taken / dead) the
/// living character of that name nearest the saved spot. `used`: already given a body. 0 = none.
pub(crate) unsafe fn body_target(list: &[usize], name: &[u8; 48], pos: &[f32; 3], used: &[usize]) -> usize {
    let mut cand = [0usize; 256]; let mut n = 0usize;
    for &u in list { if n < cand.len() && same_name(group_name(u), name) { cand[n] = u; n += 1; } }
    let free = |t: usize| !used.contains(&t) && *((t + 0x76e) as *const u8) == 0;
    if let Some(o) = ord_get(name) { if o < n && free(cand[o]) { return cand[o]; } }
    let (mut best, mut bd) = (0usize, f32::MAX);
    for &t in &cand[..n] {
        if !free(t) { continue; }
        let p = own_spot(t); let (x, y, z) = (p[0] - pos[0], p[1] - pos[1], p[2] - pos[2]);
        let d = x * x + y * y + z * z;
        if best == 0 || d < bd { best = t; bd = d; }
    }
    best
}
/// The load's body -> character map (index = the save's dead list), set in step 1, used by step 2 and the report.
pub(crate) static mut CK_BODY: [usize; MAX_DEAD] = [0; MAX_DEAD];
static CK_SHARED: AtomicUsize = AtomicUsize::new(0);
/// Test export: bodies saved with an ordinal | bodies whose name is shared in the level now << 8 | bodies the last
/// load gave a character << 16 (one each) | characters it killed << 24.
#[no_mangle]
pub extern "system" fn c47menu_ck_shared() -> usize { CK_SHARED.load(SeqCst) }

pub(crate) unsafe fn cstr_eq(a: usize, b: usize) -> bool {
    if !ok(a, 1) || !ok(b, 1) { return false; }
    for i in 0..64 { let (x, y) = (*((a + i) as *const u8), *((b + i) as *const u8)); if x != y { return false; } if x == 0 { return true; } }
    false
}
pub(crate) unsafe fn obj_name(o: usize) -> usize { if ok(o, 0x74) { u32at(o + 0x34) } else { 0 } }
/// Object pointer for a ref (index in the low 18 bits, generation above; headless.obj), 0 if stale.
pub(crate) unsafe fn obj_of(nv: &Nav, r: usize) -> usize {
    let sm = u32at(nv.sysmem_var);
    if r == 0 || !ok(sm, 0x20) { return 0; }
    let (gen, tab, i) = (u32at(sm + 0x9), u32at(sm + 0xd), r & 0x3ffff);
    if !ok(gen, 0x40000 * 4) || !ok(tab, 0x40000 * 4) || u32at(gen + 4 * i) != r >> 18 { return 0; }
    u32at(tab + 4 * i)
}
pub(crate) unsafe fn msg_mgr(nv: &Nav) -> usize { let si = u32at(nv.sysi_var); if ok(si, 0x60) { let m = u32at(si + 0x59); if ok(m, 4) { return m; } } 0 }
/// Message id for a NUL-terminated name (message manager vfunc 0xf8(name, file, line), ret 0xc).
pub(crate) unsafe fn msg_id(nv: &Nav, name: &[u8]) -> usize {
    let mgr = msg_mgr(nv);
    if mgr == 0 { return 0; }
    let f: unsafe extern "thiscall" fn(usize, *const u8, usize, u32) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0xf8));
    f(mgr, name.as_ptr(), rl(nv, MSG_SRC_FILE), 0)
}
/// Hero vfunc 0x268(id, param, param2) (HitmanDlc 0fd64810, `ret 0xc`): hand 47 a message. The engine's own
/// callers push the two params before asking 0xf8 for the id (the "0, 0" in the decompile).
/// Is the engine's message table the one 47 was made with? 47 keeps the ids he registered for his item messages
/// (MSG_PUSHBUTTON at +0x2f8, then MSG_DROPITEM .. MSG_RELOADWEAPON; HitmanDlc 0xfda5e80). While a load's restart
/// is between scenes (the briefing laptop / the Pre scene coming up, a busy PC) msg_id answers from another table:
/// the replay's MSG_REMOVEITEMFROMINVENTORY reached 47 as MSG_PUSHBUTTON with a bare ref for its parameter block
/// and ended the game (HitmanDlc 0xfda5254; test_saves_alert, 3 games at once, 2026-12-02). No message to 47 then.
/// Also: 47's skeleton block [h+0x1f6] must exist. Playtest 007 (C1_4, every load): the replay moved 47 (place ->
/// vfunc 0x5a0) right after the mission started, before the level had given him his skeleton data; the IK matrix
/// update then read through the null block (HitmanDlc 0xfdb4b3e, FUN_0fdb4b30 `[this+0x1f6]`) and ended the game.
pub(crate) unsafe fn hero_ids_ok(nv: &Nav, h: usize) -> bool {
    if h == 0 || !ok(h, 0x3030) { return false; }
    if !ok(u32at(h + 0x1f6), 0x20) { return false; }
    let id = msg_id(nv, b"MSG_PUSHBUTTON\0");
    id != 0 && id == u32at(h + 0x2f8)
}
pub(crate) unsafe fn send_hero(h: usize, id: usize, param: usize) {
    if id == 0 { return; }
    let f: unsafe extern "thiscall" fn(usize, usize, usize, usize) = core::mem::transmute(u32at(u32at(h) + 0x268));
    f(h, id, param, 0);
}
/// 47's inventory wrappers into `out`; returns how many (0 also when the read was refused: inventory_read tells).
pub(crate) unsafe fn inventory(nv: &Nav, h: usize, out: &mut [usize]) -> usize { inventory_read(nv, h, out).unwrap_or(0) }
/// The restart crash (12-26, lead: round 2 2 in 24 restarts after an F9, 044 too; hitmandlc+0xdf50c): between the scenes of
/// a restart msg_id answers from another table, and 47 took MSG_GETINVENTORYLIST for MSG_PUSHBUTTON (his +0x2f8): he asked
/// our list object for "rItem" (its vfunc 0x9c wrote into the read-only text: a first-chance fault), got 0, and queued action
/// 0x400 with no object (hero vfunc 0x5d4(0)); his queue runner (vfunc 0x5b8) then called 0xfd9f500(0). So no message to
/// 47 unless his ids are this table's (hero_ids_ok): None = refused, not "he carries nothing" - the callers that act on the
/// list (ck_capture, ck_items, the world-item steps) stop and try again later. ini [Saves] InventoryIds=1 (0 = as before:
/// MUTATE).
pub(crate) static INV_IDS_ON: AtomicUsize = AtomicUsize::new(1);
static INV_REFUSED: AtomicUsize = AtomicUsize::new(0);
/// Tests: inventory reads with 47's ids not this message table's (refused; under MUTATE sent all the same, still counted).
#[no_mangle]
pub extern "system" fn c47menu_inv_refused() -> usize { INV_REFUSED.load(SeqCst) }
// A save from the save screen over the pause menu (12-26, test_saves_menu_stats): the menu's scene is on top, so msg_id
// answers from ITS table for as long as it is open, and the refusal above meant no save there at all. The id of
// MSG_GETINVENTORYLIST is noted in play, from 47's own table (saves.rs db_note), and used while sv_save works over a menu.
static LIST_HERO: AtomicUsize = AtomicUsize::new(0);           // the 47 it was noted with (0 = none)
static LIST_PUSH: AtomicUsize = AtomicUsize::new(0);           // his own MSG_PUSHBUTTON then (+0x2f8)
static LIST_DB: AtomicUsize = AtomicUsize::new(0);             // the mission's scene db then
static LIST_ID: AtomicUsize = AtomicUsize::new(0);
/// Game thread, the mission on top: note the id. A load, a restart or no 47: ids_forget.
pub(crate) unsafe fn ids_note(nv: &Nav, h: usize, db: usize) {
    if !ok(h, 0x3030) || (LIST_HERO.load(SeqCst) == h && LIST_PUSH.load(SeqCst) == u32at(h + 0x2f8) && LIST_DB.load(SeqCst) == db) { return; }
    if items_group(nv) == 0 || !hero_ids_ok(nv, h) { return; }   // (no items: not a mission's scene)
    LIST_DB.store(db, SeqCst);
    LIST_ID.store(msg_id(nv, b"MSG_GETINVENTORYLIST\0"), SeqCst);
    LIST_PUSH.store(u32at(h + 0x2f8), SeqCst); LIST_HERO.store(h, SeqCst);
}
pub(crate) fn ids_forget() { LIST_HERO.store(0, SeqCst); LIST_ID.store(0, SeqCst); }
/// The noted id for this same 47 while sv_save works over a menu, else 0.
unsafe fn list_id_noted(h: usize) -> usize {
    if !crate::saves::over_menu() || h == 0 || h != LIST_HERO.load(SeqCst) || !ok(h, 0x3030) || !ok(u32at(h + 0x1f6), 0x20) { return 0; }
    if u32at(h + 0x2f8) != LIST_PUSH.load(SeqCst) { return 0; }
    let id = LIST_ID.load(SeqCst);
    // never one of the item messages he acts on (the restart crash itself; death.rs has the same net)
    if (h + 0x2f8..h + 0x330).step_by(4).any(|a| u32at(a) == id) { return 0; }
    id
}
/// No message to 47 now (counted).
pub(crate) unsafe fn inventory_refused(nv: &Nav, h: usize) -> bool {
    if hero_ids_ok(nv, h) || list_id_noted(h) != 0 { return false; }
    INV_REFUSED.fetch_add(1, SeqCst);
    INV_IDS_ON.load(SeqCst) != 0
}
pub(crate) unsafe fn inventory_read(nv: &Nav, h: usize, out: &mut [usize]) -> Option<usize> {
    if inventory_refused(nv, h) { return None; }
    let mut lst = [0u32; 256];                                   // header + the list's inline storage
    let init: unsafe extern "fastcall" fn(*mut u32) = core::mem::transmute(rl(nv, LIST_INIT));
    init(lst.as_mut_ptr());
    let id = match list_id_noted(h) { 0 => msg_id(nv, b"MSG_GETINVENTORYLIST\0"), id => id };
    send_hero(h, id, lst.as_mut_ptr() as usize);
    // The list is a chain of blocks of 32 ([+0] previous, [+4] next, [+8] count, [+0xc] the refs; add = 0xfe7e130): the
    // first lies in the list object itself, the next ones on the heap. Only the first was read until 12-25: with more than
    // 32 items (giveall) the rest were never seen - not saved, and a gun a load gave 47 to put on the floor was never
    // found and so never dropped (test_saves_dead_gun --giveall).
    let mut d = lst[1] as usize; let mut k = 0; let mut blocks = 0;
    while ok(d, 12) && blocks < 16 {
        let n = u32at(d + 8).min(64);
        if ok(d, 12 + 4 * n) { for i in 0..n { let w = obj_of(nv, u32at(d + 12 + 4 * i)); if ok(w, 0x74) && k < out.len() { out[k] = w; k += 1; } } }
        d = u32at(d + 4); blocks += 1;
    }
    if blocks > 1 && ok(lst[0] as usize, 4) {
        // the heap blocks: the list's destructor frees them (it skips the one inside the object; flag 0 = not the object itself)
        let dtor: unsafe extern "thiscall" fn(*mut u32, u32) = core::mem::transmute(u32at(lst[0] as usize));
        dtor(lst.as_mut_ptr(), 0);
    }
    Some(k)
}
/// The "Items_Group" object (item templates), 0 if the level has none.
pub(crate) unsafe fn items_group(nv: &Nav) -> usize {
    let db = crate::saves::scene_db(nv);                          // the top scene's (or the mission's, sv_save over a menu)
    if !ok(db, 4) { return 0; }
    let mut r: u32 = 0;
    let find: unsafe extern "thiscall" fn(usize, *const u8, *mut u32) -> usize = core::mem::transmute(u32at(u32at(db) + 0x9c));
    find(db, b"Items_Group\0".as_ptr(), &mut r);
    let g = obj_of(nv, r as usize);
    if ok(g, 0x74) { g } else { 0 }
}
/// The template (Items_Group child) whose children include the wrapper's model (+0x70).
pub(crate) unsafe fn template_of(grp: usize, w: usize) -> usize {
    let model = obj_name(u32at(w + 0x70));
    if model == 0 { return 0; }
    let mut t = u32at(grp + 0x70); let mut guard = 0;
    while ok(t, 0x74) && guard < 256 {
        let mut c = u32at(t + 0x70); let mut g2 = 0;
        while ok(c, 0x74) && g2 < 256 { if cstr_eq(obj_name(c), model) { return t; } c = u32at(c + 0x48); g2 += 1; }
        t = u32at(t + 0x48); guard += 1;
    }
    0
}
unsafe fn reserve(h: usize, w: usize) -> i32 {
    let f: unsafe extern "thiscall" fn(usize, usize) -> i32 = core::mem::transmute(u32at(u32at(h) + 0x7d8)); f(h, w)
}

pub(crate) static CK_ITEMS_DBG: AtomicUsize = AtomicUsize::new(0);  // for tests: saved items | added << 8 | removed << 16 | level items taken << 24 (then: ammo set << 24)
#[no_mangle]
pub extern "system" fn c47menu_ck_items() -> usize { CK_ITEMS_DBG.load(SeqCst) }
/// Tests: the template name of the in-memory checkpoint's item i (0 = none) into buf[..48].
#[no_mangle]
pub unsafe extern "system" fn c47menu_ck_item_name(i: usize, buf: *mut u8) -> usize {
    let ck = &*core::ptr::addr_of!(CK);
    if ck.ni == usize::MAX || i >= ck.ni.min(MAX_ITEMS) { return 0; }
    core::ptr::copy_nonoverlapping(ck.items[i].tmpl.as_ptr(), buf, 48); 1
}

/// Load step 1: make 47's items the saved ones - remove what the restart gave him that he didn't have, add what's
/// missing from its template. Items with no template in this level's Items_Group are left alone.
pub(crate) unsafe fn ck_items(nv: &Nav, h: usize, ck: &Ck) {
    let ni = ck.ni.min(MAX_ITEMS);
    let grp = items_group(nv);
    if grp == 0 { return; }
    let mut ws = [0usize; INV_MAX];
    let n = match inventory_read(nv, h, &mut ws) { Some(n) => n, None => return };   // (behind hero_ids_ok already: the net)
    let mut have = [false; MAX_ITEMS];
    let (mut added, mut removed) = (0usize, 0usize);
    let rm = msg_id(nv, b"MSG_REMOVEITEMFROMINVENTORY\0");
    for &w in ws[..n].iter() {
        let tn = obj_name(template_of(grp, w));
        if tn == 0 { continue; }
        match (0..ni).find(|&i| !have[i] && same_name(tn, &ck.items[i].tmpl)) {
            Some(i) => have[i] = true,
            None => { if ok(w - 4, 4) { let r = u32at(w - 4); if r != 0 { send_hero(h, rm, r); removed += 1; } } }
        }
    }
    let add = msg_id(nv, b"MSG_ADDITEMTOINVENTORY\0");
    let find: unsafe extern "thiscall" fn(usize, *const u8, usize) -> usize = core::mem::transmute(u32at(u32at(grp) + 0x3fc));
    let mut orig = [0usize; 8];
    for i in 0..ni {
        if have[i] || ck.items[i].tmpl[0] == 0 { continue; }
        let r = crate::saves::sv_level_instance(nv, h, grp, &ck.items[i].tmpl, &mut orig);   // the level's own (C1_4 jade, poison)
        if r != 0 { send_hero(h, add, r); added += 1; continue; }
        let t = find(grp, ck.items[i].tmpl.as_ptr(), 0);
        if ok(t - 4, 8) { let r = u32at(t - 4); if r != 0 { send_hero(h, add, r); added += 1; } }
    }
    let taken = crate::saves::sv_take_level_items(nv, h, ck);   // unique level items no template makes (SoupBowl)
    CK_ITEMS_DBG.store(ni | (added << 8) | (removed << 16) | (taken.min(0xff) << 24), SeqCst);
}

/// A second look a moment after the load's item steps: only REMOVE what 47 holds that the save did not (the start loadout's removal
/// message can lose a race with the world-item drop; test_saves_double_load C1_4 cycle 2). Adds nothing - the first pass and the
/// world-item steps own that (a level instance such as the R93 must not be made twice). What the player picked up since the
/// load (saves.rs sv_picked) is his to keep.
pub(crate) unsafe fn ck_items_trim(nv: &Nav, h: usize, ck: &Ck) {
    let ni = ck.ni.min(MAX_ITEMS);
    let grp = items_group(nv);
    if grp == 0 || ck.ni == usize::MAX { return; }
    let mut ws = [0usize; INV_MAX];
    let n = inventory(nv, h, &mut ws);
    let mut have = [false; MAX_ITEMS];
    let rm = msg_id(nv, b"MSG_REMOVEITEMFROMINVENTORY\0");
    for &w in ws[..n].iter() {
        let tn = obj_name(template_of(grp, w));
        if tn == 0 || (ok(w - 4, 4) && crate::saves::sv_picked(u32at(w - 4))) { continue; }
        match (0..ni).find(|&i| !have[i] && same_name(tn, &ck.items[i].tmpl)) {
            Some(i) => have[i] = true,
            None => { if ok(w - 4, 4) { let r = u32at(w - 4); if r != 0 { send_hero(h, rm, r); } } }
        }
    }
}

// saves-solid (test_saves_ammo): a gun's reserve is not in the gun but in its ammo item (AmmoSMG, AmmoRifle556,
// AmmoRifle762, AmmoShotgun, AmmoSniperRifle ...), and those all share ONE Items_Group template, "Ammonition" (its
// children are the ammo models). A save keeps template names, so the load's adds of "Ammonition" made nothing and
// every SMG / rifle / shotgun / sniper came back with 0 reserve (setting it does nothing without the pool); pistols
// kept theirs (PistolAmmo is in the laptop loadout). Probe (tools/scratch/ammo_pool_probe.py): MSG_ADDITEMTOINVENTORY
// with the ref of the ammo MODEL (an "Ammonition" child), not the template, makes the pool again (not listed as an
// item; the gun's reserve then takes its number). The save does not say which pool a gun uses: try each child until
// the gun's reserve sticks. Later saves read the reserve through the gun, so nothing else changes.
static CK_POOLS: AtomicUsize = AtomicUsize::new(0);           // tests: pools made | guns still wrong << 16
/// Test export: ammo pools a load made again | guns whose reserve still did not stick << 16.
#[no_mangle]
pub extern "system" fn c47menu_ck_pools() -> usize { CK_POOLS.load(SeqCst) }
unsafe fn ammo_pool(nv: &Nav, h: usize, grp: usize, w: usize, want: i32, put: unsafe extern "thiscall" fn(usize, usize, i32)) {
    let find: unsafe extern "thiscall" fn(usize, *const u8, usize) -> usize = core::mem::transmute(u32at(u32at(grp) + 0x3fc));
    let t = find(grp, b"Ammonition\0".as_ptr(), 0);
    let add = msg_id(nv, b"MSG_ADDITEMTOINVENTORY\0");
    if !ok(t, 0x74) || add == 0 { CK_POOLS.fetch_add(1 << 16, SeqCst); return; }
    let mut c = u32at(t + 0x70); let mut guard = 0;
    while ok(c, 0x74) && guard < 32 {
        let r = if ok(c - 4, 4) { u32at(c - 4) } else { 0 };
        if r != 0 {
            send_hero(h, add, r);
            put(h, w, want);
            if reserve(h, w) == want { CK_POOLS.fetch_add(1, SeqCst); return; }
        }
        c = u32at(c + 0x48); guard += 1;
    }
    CK_POOLS.fetch_add(1 << 16, SeqCst);
}

/// Load step 2 (half a second later): each item's reserve ammo as saved.
unsafe fn ck_ammo(nv: &Nav, h: usize, ck: &Ck) {
    let ni = ck.ni.min(MAX_ITEMS);
    let grp = items_group(nv);
    if grp == 0 { return; }
    let mut ws = [0usize; INV_MAX];
    let n = inventory(nv, h, &mut ws);
    let mut used = [false; MAX_ITEMS]; let mut set = 0usize;
    let put: unsafe extern "thiscall" fn(usize, usize, i32) = core::mem::transmute(u32at(u32at(h) + 0x7dc));
    for &w in ws[..n].iter() {
        let tn = obj_name(template_of(grp, w));
        if tn == 0 { continue; }
        if let Some(i) = (0..ni).find(|&i| !used[i] && same_name(tn, &ck.items[i].tmpl)) {
            used[i] = true;
            let want = ck.items[i].ammo;
            if reserve(h, w) != want { put(h, w, want); }
            if want > 0 && reserve(h, w) != want { ammo_pool(nv, h, grp, w, want, put); }
            set += 1;
        }
    }
    CK_ITEMS_DBG.fetch_or(set << 24, SeqCst);
}

/// Game thread (window hook): F5 in a mission.
pub(crate) unsafe fn ck_save() -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    if !ck_capture(nv, &mut *core::ptr::addr_of_mut!(CK)) { return false; }
    CK_LEVEL.store(level_print(nv), SeqCst);
    ck_file(true);                                    // also on disk: survives quitting the game
    CK_DBG.fetch_add(1, SeqCst);
    true
}

/// The floor a load would find under `p`, asked the way 47's placement asks (vfunc 0x5a0 = HitmanDlc 0xfde1b10: a ray
/// 400 cm straight down through his own vfunc 0x91c). None = no floor there; the load then keeps the height as it is.
unsafe fn load_floor(h: usize, p: [f32; 3]) -> Option<f32> {
    let mut r = [0u32; 0x40];                                     // the engine's ray is 0x4c bytes
    let b = r.as_mut_ptr() as *mut u8;
    for i in 0..3 { (b.add(4 * i) as *mut f32).write_unaligned(p[i]); }
    (b.add(0x10) as *mut f32).write_unaligned(-400.0);
    (b.add(0x38) as *mut f64).write_unaligned(1.0);
    let cast: unsafe extern "thiscall" fn(usize, *mut u8) -> u32 = core::mem::transmute(u32at(u32at(h) + 0x91c));
    if cast(h, b) & 0xff == 0 { return None; }
    let y = (b.add(0x30) as *const f32).read_unaligned();
    if y.is_finite() { Some(y) } else { None }
}
/// 47's +0x8e8 runs up to 67 cm ahead of his body while he walks, at his body's height. Going up open stairs it lies
/// under the next steps, and the load put him on the floor below them (C3_1's stairwell: 3.3 m down, 5 of 5;
/// tasks/notes/stairs-save.md). Where that floor is more than FLOOR_CM under the one at his feet, his body's own x / z is
/// the place to save. No floor found = as before: the load then keeps his height (C1_4, Lee Hong's stairs: right).
/// None = the point is good, as nearly always.
const FLOOR_CM: f32 = 100.0;
unsafe fn body_instead(h: usize, p: &[f32; 3]) -> Option<[f32; 2]> {
    let vt = u32at(h);
    if !ok(vt, 0x920) || !p.iter().all(|v| v.is_finite() && v.abs() < 1.0e7) { return None; }
    let as_is: unsafe extern "thiscall" fn(usize) -> u32 = core::mem::transmute(u32at(vt + 0x5ac));
    if as_is(h) & 0xff != 0 { return None; }                      // the placement asks for no floor then
    let q = own_spot(h);
    let (dx, dz) = (q[0] - p[0], q[2] - p[2]);
    if !(dx * dx + dz * dz < 150.0 * 150.0) { return None; }      // (also NaN) not his body's place
    let there = load_floor(h, *p)?;
    let feet = load_floor(h, [q[0], p[1], q[2]])?;
    if feet - there > FLOOR_CM { Some([q[0], q[2]]) } else { None }
}
/// C4_1 (12-26): from the start until 47 takes his first step his +0x8e8 stays 0 0 0 while his body (vfunc 0x190) stands
/// by the river (-14449 303 15222); an F5 there saved 0 0 0 and the load put him in the world's middle (F9 and the main
/// menu's Load game alike; tools/test-results probe c4save, C2_1 right). Where +0x8e8 lies more than AWAY_CM from his
/// body (across the ground), his body's place is saved: its x / z, BODY_Y under its point (that point is 100 cm over
/// +0x8e8's: C4_1 257 / 157 walking, C2_1 114 / 14). None = the point is good, as nearly always.
const AWAY_CM: f32 = 150.0;
const BODY_Y: f32 = 100.0;
unsafe fn feet_instead(h: usize, p: &[f32; 3]) -> Option<[f32; 3]> {
    if !ok(u32at(h), 0x194) { return None; }
    let q = own_spot(h);
    if !q.iter().all(|v| v.is_finite() && v.abs() < 1.0e7) { return None; }
    let (dx, dz) = (q[0] - p[0], q[2] - p[2]);
    if dx * dx + dz * dz < AWAY_CM * AWAY_CM { return None; }      // (NaN in p: his body's place)
    Some([q[0], q[1] - BODY_Y, q[2]])
}
static CK_FEET_USED: AtomicUsize = AtomicUsize::new(0);
/// Tests: saves that took his body's place because +0x8e8 was far from it (C4_1's start), in all.
#[no_mangle]
pub extern "system" fn c47menu_ck_feet_used() -> usize { CK_FEET_USED.load(SeqCst) }
static CK_BODY_USED: AtomicUsize = AtomicUsize::new(0);
/// Tests: saves that took his body's place instead of the point ahead of him, in all.
#[no_mangle]
pub extern "system" fn c47menu_ck_body_used() -> usize { CK_BODY_USED.load(SeqCst) }

/// The checkpoint record of the mission now into `ck` (no file, no counters; saves.rs uses it for its slots).
pub(crate) unsafe fn ck_capture(nv: &Nav, ck: &mut Ck) -> bool {
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3030) || ((h + 0x3024) as *const i32).read_unaligned() <= 0 { return false; }
    // between a restart's scenes: no save without 47's items, and nothing written into `ck` (the old checkpoint stays)
    if items_group(nv) != 0 && inventory_refused(nv, h) { return false; }
    for i in 0..3 { ck.pos[i] = f32at(h + 0x8e8 + 4 * i); }
    if let Some(q) = feet_instead(h, &ck.pos) { ck.pos = q; CK_FEET_USED.fetch_add(1, SeqCst); }
    if let Some([x, z]) = body_instead(h, &ck.pos) { ck.pos[0] = x; ck.pos[2] = z; CK_BODY_USED.fetch_add(1, SeqCst); }
    for i in 0..36 { ck.mtx[i] = *((h + 0x8c4 + i) as *const u8); }
    ck.hp = ((h + 0x3024) as *const i32).read_unaligned(); ck.ar = ((h + 0x3028) as *const i32).read_unaligned();
    ck.dress = [0; 48];
    let get: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(h) + 0x508));
    let d = get(h);
    if ok(d, 1) { for i in 0..47 { let c = *((d + i) as *const u8); ck.dress[i] = c; if c == 0 { break; } } }
    // inventory: each item's template name + reserve ammo (an empty / failed read keeps the laptop loadout on F8)
    ck.ni = usize::MAX;
    let grp = items_group(nv);
    let mut ws = [0usize; INV_MAX];
    let nw = if grp != 0 { inventory(nv, h, &mut ws) } else { 0 };
    if nw > 0 {
        ck.ni = 0;
        for &w in ws[..nw].iter() {
            if ck.ni >= MAX_ITEMS { break; }
            let tn = obj_name(template_of(grp, w));
            if !ok(tn, 1) { continue; }
            let it = &mut ck.items[ck.ni];
            it.tmpl = [0; 48];
            for i in 0..47 { let c = *((tn + i) as *const u8); it.tmpl[i] = c; if c == 0 { break; } }
            it.ammo = reserve(h, w); ck.ni += 1;
        }
    }
    CK_ITEMS_DBG.store(if ck.ni == usize::MAX { 0xff } else { ck.ni }, SeqCst);
    ck.n = 0;
    let list = chars_list(nv);
    let (mut with_ord, mut shared) = (0usize, 0usize);
    for &t in list {
        if ck.n >= MAX_DEAD || *((t + 0x76e) as *const u8) == 0 { continue; }
        let nm = group_name(t); let par = u32at(t + 0x44);
        if nm == 0 || !ok(par, 0x20) { continue; }
        let d = &mut ck.dead[ck.n];
        d.name = [0; 48];
        for i in 0..47 { let c = *((nm + i) as *const u8); d.name[i] = c; if c == 0 { break; } }
        // owner, 2026-12-09: a body whose clothes 47 took (its dress "Nude", the engine's MSG_ChangeNude) is kept
        // stripped - marked in the name's last byte (names end at 46 chars; same_name stops at the NUL), so the save
        // format does not change. Old saves read 0 there: dressed, as before.
        if d.name[46] == 0 && dress_is(t, b"Nude\0") { d.name[STRIPPED_AT] = 1; }
        // which of the characters of this name it was (see ORD_AT)
        if let Some(o) = ordinal(list, t) { ord_set(&mut d.name, o); if ord_get(&d.name).is_some() { with_ord += 1; } }
        if list.iter().filter(|&&u| u != t && cstr_eq(group_name(u), nm)).count() > 0 { shared += 1; }
        // the body's spot the way its placement (vfunc 0x5a0, place) takes it: vfunc 0x190(&matrix, &pos), as saves.rs
        // reads the living. It used to be the group's +8 - its position in its PARENT group: right only under a
        // parent at the origin. C1_4's AsianBodyguard_sf_strg_HallRoomCorr4 lies under CenterRoom (2000, 550, 800):
        // saved at (401, -540, 145), placed there in world space after a load, 5.5 m under any floor - its post-load
        // ragdoll found no faces and fell (saves-solid.md). Fallback (a non-finite answer): the old fields.
        let mut m = [0u8; 52]; let mut q = [0f32; 4];
        let get: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) = core::mem::transmute(u32at(u32at(t) + 0x190));
        get(t, m.as_mut_ptr(), q.as_mut_ptr());
        let mut mm = [0u8; 36]; mm.copy_from_slice(&m[..36]);
        if q[..3].iter().all(|v| v.is_finite() && v.abs() < 1.0e7) && mtx_ok(&mm) {
            for i in 0..3 { d.pos[i] = q[i]; }
            d.mtx = mm;
            CK_WORLD.fetch_add(1, SeqCst);
        } else {
            for i in 0..3 { d.pos[i] = f32at(par + 8 + 4 * i); }
            for i in 0..36 { d.mtx[i] = *((t + 0x8c4 + i) as *const u8); }
        }
        ck.n += 1;
    }
    CK_SHARED.store(with_ord.min(0xff) | shared.min(0xff) << 8, SeqCst);
    CK_NUDE.store((CK_NUDE.load(SeqCst) & !0xffff) | (0..ck.n).filter(|&i| ck.dead[i].name[STRIPPED_AT] == 1).count().min(0xffff), SeqCst);
    ck.valid = true;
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
/// A saved 3x3 orientation (36 bytes from +0x8c4) a placement can use: finite, every row of length 0.5 .. 2.
pub(crate) fn mtx_ok(mtx: &[u8; 36]) -> bool {
    let f = |i: usize| f32::from_le_bytes([mtx[4 * i], mtx[4 * i + 1], mtx[4 * i + 2], mtx[4 * i + 3]]);
    (0..3).all(|r| {
        let (a, b, c) = (f(3 * r), f(3 * r + 1), f(3 * r + 2));
        let l = a * a + b * b + c * c;
        a.is_finite() && b.is_finite() && c.is_finite() && l > 0.25 && l < 4.0
    })
}
static CK_BAD_MTX: AtomicUsize = AtomicUsize::new(0);
/// Tests: placements whose saved matrix was no rotation (the object's own kept) | whose position was not finite
/// (skipped) << 16.
#[no_mangle]
pub extern "system" fn c47menu_ck_bad_place() -> usize { CK_BAD_MTX.load(SeqCst) }
/// Owner, playtest 009 (C1_4, gun kills): bodies were GONE after a load. The snapshot listed them at x / z NaN
/// ("0" in its JSON): a shot body is a ragdoll, its track-link object's +0x8c4 matrix is no rotation, and placing
/// it with that matrix (vfunc 0x5a0) gave NaN coordinates - then the next save kept the NaN. A placement now keeps
/// the object's own orientation when the saved one is no rotation, and never writes a non-finite position.
static CK_WORLD: AtomicUsize = AtomicUsize::new(0);
/// Tests: bodies captured with their world spot (vfunc 0x190), in all.
#[no_mangle]
pub extern "system" fn c47menu_ck_world() -> usize { CK_WORLD.load(SeqCst) }
pub(crate) unsafe fn place(obj: usize, mtx: &[u8; 36], pos: &[f32; 3]) {
    if !pos.iter().all(|v| v.is_finite() && v.abs() < 1.0e7) { CK_BAD_MTX.fetch_add(1 << 16, SeqCst); return; }
    let mut own = [0u8; 36];
    let mtx = if mtx_ok(mtx) { mtx } else {
        CK_BAD_MTX.fetch_add(1, SeqCst);
        if !ok(obj + 0x8c4, 36) { return; }
        for i in 0..36 { own[i] = *((obj + 0x8c4 + i) as *const u8); }
        if !mtx_ok(&own) { own = [0; 36]; for (i, v) in [1.0f32, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0].iter().enumerate() { own[4 * i..4 * i + 4].copy_from_slice(&v.to_le_bytes()); } }
        &own
    };
    let mut m = [0u8; 52]; m[..36].copy_from_slice(mtx);
    let p = [pos[0], pos[1], pos[2], 0.0f32];
    let f: unsafe extern "thiscall" fn(usize, *const u8, *const f32) = core::mem::transmute(u32at(u32at(obj) + 0x5a0));
    f(obj, m.as_ptr(), p.as_ptr());
}

/// Game thread: F8 - start the restart (QuickRestart's state machine) with a replay pending.
pub(crate) unsafe fn ck_load(h: usize) -> bool { ck_start(h, true) }
/// `kill` false: 47 is already dead (saves.rs respawn from the death screen; the caller then lets the held failed
/// end run, which brings up the briefing laptop the restart presses through).
pub(crate) unsafe fn ck_start(h: usize, kill: bool) -> bool {
    if !(*core::ptr::addr_of!(CK)).valid || RS_STATE.load(SeqCst) != 0 { return false; }
    let nv = match &NAV { Some(n) => n, None => return false };
    let old = hero(nv);
    // owner, 2026-12-09: the game's own Shift+Esc restart (restart.rs ql_start) - no death screen; the kill if not possible
    crate::loadscreen::ls_load_start();                           // which level's loading screen the curtain shows
    let ql = kill && crate::restart::ql_start(h, true);
    if kill && !ql && !rs_kill() { return false; }
    let now = match TICKS { Some(t) => t(), None => return false };
    CK_OLD_HERO.store(old, SeqCst); CK_HERO_GONE.store(0, SeqCst); CK_WHY.store(0, SeqCst); CK_OPT_ESC.store(0, SeqCst); CK_OPT_AT.store(0, SeqCst);
    CK_MENU_LOAD.store(0, SeqCst);
    CK_SEQ0.store(crate::airport::am_seq(), SeqCst);
    CK_ROW.store(level_row(nv), SeqCst); CK_MR_N.store(0, SeqCst);
    RS_HWND.store(h, SeqCst); RS_AT.store(now.wrapping_add(2500) as usize, SeqCst);
    // the restart route may take long: C1_4 on a busy PC needed 40 s of death screen, then the laptop (playtest 007)
    RS_UNTIL.store(now.wrapping_add(RS_BUDGET_MS) as usize, SeqCst); RS_STATE.store(if ql { 0 } else { 1 }, SeqCst);
    CK_QL_PRE0.store(if ql { crate::airport::am_pre_count() | 1 << 31 } else { 0 }, SeqCst);
    CK_END.store(0, SeqCst); CK_S2_AT.store(0, SeqCst);
    CK_PHASE.store(1, SeqCst); CK_RUN_SINCE.store(0, SeqCst); CK_LOAD_AT.store((now as usize).max(1), SeqCst); CK_STEP1.store(0, SeqCst);
    ck_trace_reset(); ck_trace(1, 0);
    true
}
/// saves.rs, the main menu's "Load game" (Q52): a load that starts in the main menu - straight into the menu route
/// (phase 5: Start game -> the profile -> level-list row `row` (LEVEL_ROWS index + 1) -> Ok), then the replay as for any
/// load. No 47 to end, no restart.
pub(crate) unsafe fn ck_menu_start(h: usize, row: usize) -> bool {
    if !(*core::ptr::addr_of!(CK)).valid || RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || row == 0 || row > LEVEL_ROWS.len() { return false; }
    let now = match TICKS { Some(t) => t(), None => return false };
    crate::loadscreen::ls_load_start();
    CK_OLD_HERO.store(0, SeqCst); CK_HERO_GONE.store(1, SeqCst); CK_WHY.store(0, SeqCst); CK_OPT_ESC.store(0, SeqCst); CK_OPT_AT.store(0, SeqCst);
    CK_SEQ0.store(crate::airport::am_seq(), SeqCst); CK_QL_PRE0.store(0, SeqCst);
    // tests (SV_SKIP 2048): the route clicks the row below the save's - a route that went wrong (test_saves_main_menu_load_guard)
    let click = if crate::saves::SV_SKIP.load(SeqCst) & 2048 != 0 && row < LEVEL_ROWS.len() { row + 1 } else { row };
    CK_ROW.store(click, SeqCst); CK_MR_N.store(0, SeqCst); CK_MR_STEP.store(0, SeqCst); RS_HWND.store(h, SeqCst);
    CK_MR_AT.store(now.wrapping_add(500) as usize, SeqCst); CK_AT.store(now.wrapping_add(RS_BUDGET_MS) as usize, SeqCst);
    CK_END.store(0, SeqCst); CK_S2_AT.store(0, SeqCst); CK_MENU_ROUTES.fetch_add(1, SeqCst); CK_MENU_LOAD.store(row, SeqCst); CK_NAME_WRONG.store(0, SeqCst);
    CK_PHASE.store(5, SeqCst); CK_RUN_SINCE.store(0, SeqCst); CK_LOAD_AT.store((now as usize).max(1), SeqCst); CK_STEP1.store(0, SeqCst);
    ck_trace_reset(); ck_trace(1, 2);
    true
}
/// A QuitLevel load (bit 31) and the count of _Pre scenes pushed when it started. Playtest 022 checks (test_throw_repeat,
/// C1_2): 47 died right as F9 went in - the game took its death route (pop, then the level's _Laptop: no _Pre), QuitLevel
/// counted his going as done, and phase 2's briefing presses only toggled the death laptop's "restart?" box: no 47 for
/// 130 s. A laptop with no _Pre pushed since = the death laptop: restart.rs's route (power, OK) takes it.
static CK_QL_PRE0: AtomicUsize = AtomicUsize::new(0);
static CK_QL_DEATH: AtomicUsize = AtomicUsize::new(0);
/// Tests: QuitLevel loads that turned out to be the death route.
#[no_mangle]
pub extern "system" fn c47menu_ck_ql_death() -> usize { CK_QL_DEATH.load(SeqCst) }

// C0_1 (training) cannot be restarted: 47's death there leads nowhere (no death screen, no laptop, no menu - the level ignores it).
// A load there is SOFT: no kill, no restart; the replay (47's spot / health / items / the saved bodies) and the restore run on the
// running level (phase 2 sees 47 alive with no old hero to compare). Characters killed after the save stay dead.
pub(crate) unsafe fn ck_soft_ok() -> bool { match &NAV { Some(nv) => level_row(nv) == 1 && hero(nv) != 0, None => false } }
pub(crate) unsafe fn ck_soft_start(h: usize) -> bool {
    if !(*core::ptr::addr_of!(CK)).valid || RS_STATE.load(SeqCst) != 0 { return false; }
    let now = match TICKS { Some(t) => t(), None => return false };
    crate::loadscreen::ls_load_start();
    CK_OLD_HERO.store(0, SeqCst); CK_HERO_GONE.store(0, SeqCst); CK_ROW.store(1, SeqCst); CK_OPT_ESC.store(0, SeqCst); CK_OPT_AT.store(0, SeqCst); CK_MR_N.store(0, SeqCst); RS_HWND.store(h, SeqCst);
    CK_MENU_LOAD.store(0, SeqCst);
    CK_AT.store(now.wrapping_add(120_000) as usize, SeqCst); CK_RS2_SINCE.store(0, SeqCst);
    CK_END.store(0, SeqCst); CK_S2_AT.store(0, SeqCst);
    CK_PHASE.store(2, SeqCst); CK_RUN_SINCE.store(0, SeqCst); CK_LOAD_AT.store((now as usize).max(1), SeqCst); CK_STEP1.store(0, SeqCst);
    ck_trace_reset(); ck_trace(1, 1);
    true
}

// ---- the curtain (playtest 004: "loading a checkpoint must skip the death screen - confusing"): the load still goes
// the game's own way (47 dies -> death screen -> briefing laptop -> OK -> fresh level, see restart.rs: switching the
// scene directly ends the process), but from F8 until the replay is done (phases 1-3, at most CURTAIN_MS) every frame
// is cleared to black (the level's loading picture once seen; no text: owner, 2026-12-15), drawn in the overlay's SwapBuffers hook (overlay.rs).
pub(crate) static CK_LOAD_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_CURTAIN_FRAMES: AtomicUsize = AtomicUsize::new(0);    // for tests
const CURTAIN_MS: u32 = 200_000;
/// How long a load's restart route (death screen, laptop, OK) may take before it gives up (was 60 s: too short in C1_4).
pub(crate) const RS_BUDGET_MS: u32 = 180_000;
static CK_RS2_SINCE: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_AUTO_BRIEF: AtomicUsize = AtomicUsize::new(1);   // [Saves] AutoBriefing
static CK_BRIEF_AT: AtomicUsize = AtomicUsize::new(0);
static CK_BRIEFS: AtomicUsize = AtomicUsize::new(0);
/// Test export: briefing-laptop power presses made by loads.
#[no_mangle]
pub extern "system" fn c47menu_ck_briefs() -> usize { CK_BRIEFS.load(SeqCst) }
static CK_CUT_AT: AtomicUsize = AtomicUsize::new(0);           // next skip press allowed (ticks)
static CK_OPT_AT: AtomicUsize = AtomicUsize::new(0);           // phase 2: a stray Options screen first seen (max 1: Q55) / last Esc
static CK_OPT_ESC: AtomicUsize = AtomicUsize::new(0);          // this load's Escs at it
static CK_OPT_ESCS: AtomicUsize = AtomicUsize::new(0);
/// Tests: Escs phase 2 pressed at a stray Options screen (all loads).
#[no_mangle]
pub extern "system" fn c47menu_ck_opt_esc() -> usize { CK_OPT_ESCS.load(SeqCst) }
static CK_CUTSKIP: AtomicUsize = AtomicUsize::new(0);
/// Test export: skip presses a load made for a skippable cutscene in the fresh mission (C5_1's intro).
#[no_mangle]
pub extern "system" fn c47menu_ck_cutskip() -> usize { CK_CUTSKIP.load(SeqCst) }
static CK_REPOWER: AtomicUsize = AtomicUsize::new(0);
/// Test export: power presses repeated because the laptop's "restart?" box did not open | restarts that went
/// straight into the mission with no box (C5_1) << 16.
#[no_mangle]
pub extern "system" fn c47menu_ck_repower() -> usize { CK_REPOWER.load(SeqCst) }
static mut GL_CLEAR: usize = 0;
static mut GL_CLEAR_COLOR: usize = 0;
#[no_mangle]
pub extern "system" fn c47menu_ck_curtain() -> usize { CK_CURTAIN_FRAMES.load(SeqCst) }
static CK_NO_CURTAIN: AtomicUsize = AtomicUsize::new(0);
/// Tests: 1 = no checkpoint curtain (screenshots of the restart route). Returns the previous value.
#[no_mangle]
pub extern "system" fn c47menu_ck_no_curtain(on: usize) -> usize { CK_NO_CURTAIN.swap(on, SeqCst) }
/// Tests / research: the shown buttons (menu items, level-list rows, laptop buttons) as "name x y" lines into
/// buf[..len] (screen layout units, the button's centre). Returns the number of buttons.
#[no_mangle]
pub unsafe extern "system" fn c47menu_ck_buttons(buf: *mut u8, len: usize) -> usize {
    let nv = match &NAV { Some(n) => n, None => return 0 };
    let vt = rl(nv, VT_BUTTON);
    let (mut n, mut w) = (0usize, 0usize);
    for_objects(nv, &mut |b| {
        if u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }
        n += 1;
        let nm = u32at(b + 0x34);
        let (ox, oy, _) = ancestry(nv, b);
        let (x, y) = ((f32at(b + 8) + ox + f32at(b + 0x20)) as i32, (f32at(b + 0xc) + oy + f32at(b + 0x24)) as i32);
        let mut put = |c: u8| { if w + 1 < len { *buf.add(w) = c; w += 1; } };
        if ok(nm, 1) { for i in 0..48 { let c = *((nm + i) as *const u8); if c == 0 { break; } put(c); } }
        for v in [x, y] {
            put(b' ');
            let mut s = [0u8; 12]; let mut k = 0; let neg = v < 0; let mut u = v.unsigned_abs();
            loop { s[k] = b'0' + (u % 10) as u8; k += 1; u /= 10; if u == 0 { break; } }
            if neg { put(b'-'); }
            while k > 0 { k -= 1; put(s[k]); }
        }
        put(b'\n');
    });
    if len > 0 { *buf.add(w.min(len - 1)) = 0; }
    n
}

/// SwapBuffers hook (render thread = game thread): true = the curtain was drawn (no other message this frame).
pub(crate) unsafe fn ck_curtain(g: &Gl, hdc: usize) -> bool {
    let ph = CK_PHASE.load(SeqCst);
    if ph == 0 || ph == 4 || CK_NO_CURTAIN.load(SeqCst) != 0 { return false; }   // 5: the menu route
    let now = match TICKS { Some(t) => t(), None => return false };
    let at = CK_LOAD_AT.load(SeqCst);
    if at == 0 || crate::saves::el(now, at as u32, 5) > CURTAIN_MS { return false; }
    if crate::loadscreen::ls_pre(g, hdc, !crate::loadscreen::ls_active()) { return false; }   // the level's own loading screen (loadscreen.rs)
    if GL_CLEAR == 0 || GL_CLEAR_COLOR == 0 {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return false; }
        GL_CLEAR = export(gl, b"glClear"); GL_CLEAR_COLOR = export(gl, b"glClearColor");
        if GL_CLEAR == 0 || GL_CLEAR_COLOR == 0 { return false; }
    }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 { return false; }
    let clear: FnGl1 = core::mem::transmute(GL_CLEAR);
    let color: FnGl4f = core::mem::transmute(GL_CLEAR_COLOR);
    (g.push_attrib)(0x000f_ffff);                                  // GL_ALL_ATTRIB_BITS (clear colour, scissor, ...)
    (g.disable)(0x0c11);                                           // GL_SCISSOR_TEST
    (g.viewport)(0, 0, r[2], r[3]);
    color(0.0, 0.0, 0.0, 1.0);
    clear(0x4000 | 0x100);                                         // colour + depth
    (g.pop_attrib)();
    crate::loadscreen::ls_backdrop(g, r[2], r[3]);                 // the level's loading screen once seen (else black)
    CK_CURTAIN_FRAMES.fetch_add(1, SeqCst);
    true
}

// ---------------------------------------------------------------- tests: 47's health after the replay wrote it (Q18)
// playthrough_messy C1_4 step 24 saw 47's health lower than saved after a load. Was it the load, or the game (guards
// still shooting)? The replay notes the value it wrote and 47; the worker then watches his health for 5 s: the first
// change (ms after the write, new value), the lowest value and how many changes, for 20 s; also the highest value, the
// last one, whether hero() stopped being that 47, and the first 8 changes (ms << 16 | value). Read by c47menu_ck_hp.
static HP_H: AtomicUsize = AtomicUsize::new(0);
static HP_AT: AtomicUsize = AtomicUsize::new(0);                   // tick of the write (max 1: Q55), 0 = not watching
static HP_W: [AtomicUsize; 16] = [const { AtomicUsize::new(0) }; 16]; // written, first change ms, its value, lowest, changes,
                                                                       // highest, last, hero() changed (1) | its health << 8, 8 x change
static HP_LAST: AtomicUsize = AtomicUsize::new(0);
unsafe fn hp_watch_start(h: usize, hp: i32) {
    let t = match TICKS { Some(t) => t(), None => return };
    HP_H.store(h, SeqCst); HP_LAST.store(hp as u32 as usize, SeqCst);
    HP_W[0].store(hp as u32 as usize, SeqCst); HP_W[1].store(0, SeqCst); HP_W[2].store(0, SeqCst);
    HP_W[3].store(hp as u32 as usize, SeqCst); HP_W[4].store(0, SeqCst);
    HP_W[5].store(hp as u32 as usize, SeqCst); HP_W[6].store(hp as u32 as usize, SeqCst);
    for k in 7..16 { HP_W[k].store(0, SeqCst); }
    HP_AT.store((t as usize).max(1), SeqCst);
}
unsafe fn hp_watch(now: u32) {
    let at = HP_AT.load(SeqCst);
    if at == 0 { return; }
    let dt = crate::saves::el(now, at as u32, 6);
    if dt > 20000 { HP_AT.store(0, SeqCst); return; }
    let h = HP_H.load(SeqCst);
    if h == 0 || !ok(h, 0x3030) { return; }
    if HP_W[7].load(SeqCst) == 0 {
        if let Some(nv) = &NAV {
            let h2 = hero(nv);
            if h2 != 0 && h2 != h && ok(h2, 0x3030) { HP_W[7].store(1 | (((h2 + 0x3024) as *const i32).read_unaligned() as u32 as usize & 0xffff) << 8, SeqCst); }
        }
    }
    let hp = ((h + 0x3024) as *const i32).read_unaligned();
    if hp as u32 as usize == HP_LAST.load(SeqCst) { return; }
    HP_LAST.store(hp as u32 as usize, SeqCst); HP_W[6].store(hp as u32 as usize, SeqCst);
    let n = HP_W[4].fetch_add(1, SeqCst);
    if n == 0 { HP_W[1].store(dt as usize, SeqCst); HP_W[2].store(hp as u32 as usize, SeqCst); }
    if n < 8 { HP_W[8 + n].store((dt as usize).min(0xffff) << 16 | (hp as u32 as usize & 0xffff), SeqCst); }
    if hp < HP_W[3].load(SeqCst) as u32 as i32 { HP_W[3].store(hp as u32 as usize, SeqCst); }
    if hp > HP_W[5].load(SeqCst) as u32 as i32 { HP_W[5].store(hp as u32 as usize, SeqCst); }
}
/// Tests: k = 0 the health the last replay wrote, 1 ms after it to the first change, 2 that value, 3 the lowest in
/// 20 s, 4 how many changes, 5 the highest, 6 the last, 7 hero() another 47 (1 | his health << 8), 8-15 the first 8
/// changes (ms << 16 | value) (values as i32 bits).
#[no_mangle]
pub extern "system" fn c47menu_ck_hp(k: usize) -> usize { if k < 16 { HP_W[k].load(SeqCst) } else { 0 } }

/// Worker, every tick: after the restart, wait until the mission runs, then have the game thread replay.
pub(crate) unsafe fn ck_tick(now: u32) {
    hp_watch(now);
    let ph = CK_PHASE.load(SeqCst);
    // step 2 (phases 3 / 4) has CK_S2_CAP from the last WM_CK 1 post, then the replay gives up (finding 3)
    if ph == 3 || ph == 4 {
        let (at, cap) = (CK_S2_AT.load(SeqCst), CK_S2_CAP.load(SeqCst));
        if at != 0 && cap != 0 && crate::saves::el(now, at as u32, 7) > cap as u32 { ck_trace(8, ph as u32); ck_give_up(CK_END_CAP); return; }
    }
    if ph == 0 || ph == 4 { return; }
    let nv = match &NAV { Some(n) => n, None => { ck_give_up(CK_END_INVALID); return } };
    let h = RS_HWND.load(SeqCst);
    if CK_HERO_GONE.load(SeqCst) == 0 {
        let old = CK_OLD_HERO.load(SeqCst);
        let hr = hero(nv);
        if hr != old || (hr != 0 && (!ok(hr, 0x3030) || ((hr + 0x3024) as *const i32).read_unaligned() <= 0)) { CK_HERO_GONE.store(1, SeqCst); }
    }
    let sq = crate::airport::am_seq();
    if sq != CK_TR_SEQ.swap(sq, SeqCst) { ck_trace(5, sq as u32); }
    match ph {
        1 => {
            let rs = RS_STATE.load(SeqCst);
            // C0_1 / C5_2 have no laptop: the death screen goes back to the main menu, where restart.rs's Enter
            // presses do nothing - the load goes back in through the menus itself (phase 5)
            if rs == 1 && CK_ROW.load(SeqCst) != 0 && menu_screen(nv).0 == 1 {
                RS_STATE.store(0, SeqCst); CK_PHASE.store(5, SeqCst); CK_MR_STEP.store(0, SeqCst);
                CK_MR_AT.store(now.wrapping_add(500) as usize, SeqCst); CK_AT.store(now.wrapping_add(RS_BUDGET_MS) as usize, SeqCst);
                CK_MENU_ROUTES.fetch_add(1, SeqCst);
                return;
            }
            if rs == 0 { CK_PHASE.store(2, SeqCst); CK_AT.store(now.wrapping_add(120_000) as usize, SeqCst); CK_RS2_SINCE.store(0, SeqCst); }
            else if rs == 2 && !button_shown(nv, b"ButtonOk") {
                // saves-solid / C5_1: the power press went straight into the fresh mission with no "restart?" box
                // (the laptop shown was already the new briefing one). restart.rs then waited for an OK that never
                // came, the presses below landed in the running mission, and the replay never ran (stall at
                // restart 0x..0102, or a crash). A new, living 47 with no laptop / menu up = restarted: go on.
                let hr = hero(nv);
                if new_hero(hr) && ok(hr, 0x3030)
                    && ((hr + 0x3024) as *const i32).read_unaligned() > 0 && !laptop_up() && !menu_up_worker(now) {
                    if hr == CK_OLD_HERO.load(SeqCst) { CK_REUSE.fetch_add(1, SeqCst); }
                    RS_STATE.store(0, SeqCst); CK_RS2_SINCE.store(0, SeqCst); CK_REPOWER.fetch_add(1 << 16, SeqCst);
                    CK_PHASE.store(2, SeqCst); CK_AT.store(now.wrapping_add(120_000) as usize, SeqCst);
                    return;
                }
                if !laptop_buttons(nv) { CK_RS2_SINCE.store(0, SeqCst); return; }   // never press power into a mission
                // playtest 007 / C1_4: the restart's power press came while the laptop was still coming up, so no
                // "restart?" box opened and restart.rs waited for its OK until it gave up. Press power again after
                // 1.5 s (was 4 s; playtest 020 load speed).
                let since = CK_RS2_SINCE.load(SeqCst);
                if since == 0 { CK_RS2_SINCE.store((now as usize).max(1), SeqCst); }
                else if crate::saves::el(now, since as u32, 8) > 1500 {
                    rs_press(h, 0x1b, 0x01); CK_RS2_SINCE.store((now as usize).max(1), SeqCst); CK_REPOWER.fetch_add(1, SeqCst);
                }
            } else { CK_RS2_SINCE.store(0, SeqCst); }
        }
        2 => {
            if now.wrapping_sub(CK_AT.load(SeqCst) as u32) < 0x8000_0000 { ck_give_up(CK_END_WAIT); return; }   // gave up
            // playtest 007 "no menuing through the laptop screens after a load": the fresh level's briefing laptop
            // is powered by the load itself ([Saves] AutoBriefing=1; again every 1.5 s while it stays up). Seen by its
            // buttons: laptop_up() missed it under the curtain and the load waited for the player (playtest 020).
            let q = CK_QL_PRE0.load(SeqCst);
            if q >> 31 != 0 && laptop_buttons(nv) && crate::airport::am_hooked() && crate::airport::am_pre_count() == q & 0x7fff_ffff {
                CK_QL_PRE0.store(0, SeqCst); CK_QL_DEATH.fetch_add(1, SeqCst);
                RS_HWND.store(h, SeqCst); RS_AT.store(now as usize, SeqCst);
                RS_UNTIL.store(now.wrapping_add(RS_BUDGET_MS) as usize, SeqCst); RS_STATE.store(1, SeqCst);
                CK_PHASE.store(1, SeqCst); CK_RUN_SINCE.store(0, SeqCst); CK_BRIEF_AT.store(0, SeqCst);
                return;
            }
            if CK_AUTO_BRIEF.load(SeqCst) != 0 && laptop_buttons(nv) {
                let at = CK_BRIEF_AT.load(SeqCst);
                if at == 0 { CK_BRIEF_AT.store(now.wrapping_sub(700) as usize | 1, SeqCst); }    // first press 800 ms after it shows
                else if crate::saves::el(now, at as u32, 9) > 1500 {
                    rs_press(h, 0x1b, 0x01); CK_BRIEF_AT.store((now as usize).max(1), SeqCst); CK_BRIEFS.fetch_add(1, SeqCst);   // (was now + 1500: wrapped - pressed every tick)
                }
            } else { CK_BRIEF_AT.store(0, SeqCst); }
            // saves-solid / C5_1: the fresh mission's intro cutscene played over the load (input blocked, and it could
            // move people after the replay). A skippable one is skipped (DropCutSequence, every 1 s) and the replay waits
            // for it to end; a must-finish one (C1_2's arrival ...) is left as before.
            crate::skip_hint::cs_skip_release(h);
            let cut_at = CK_CUT_AT.load(SeqCst);
            if cut_at == 0 || now.wrapping_sub(cut_at as u32) < 0x8000_0000 {
                let (_, skipped) = crate::skip_hint::cs_skip_for_load(h);
                if skipped { CK_CUT_AT.store(now.wrapping_add(1000) as usize | 1, SeqCst); CK_CUTSKIP.fetch_add(1, SeqCst); CK_RUN_SINCE.store(0, SeqCst); return; }
            } else if crate::skip_hint::cs_playing() { CK_RUN_SINCE.store(0, SeqCst); why(64); return; }   // just pressed: let it end
            if crate::skip_hint::cs_playing() && CK_TR_CS.swap(1, SeqCst) == 0 { ck_trace(6, 0); }
            let hr = hero(nv);
            let why_ = if hr == 0 { 1 } else if !new_hero(hr) { 2 } else if !ok(hr, 0x3030) { 4 }
                else if ((hr + 0x3024) as *const i32).read_unaligned() <= 0 { 8 } else if laptop_up() { 16 } else if menu_up_worker(now) { 32 } else { 0 };
            if why_ != CK_TR_WHY.swap(why_, SeqCst) { ck_trace(2, why_ as u32); }
            if why_ != 0 {
                CK_RUN_SINCE.store(0, SeqCst); why(why_);
                // soak C5_1 (test_playthrough_messy seed 47, step 21): one of the briefing presses above landed just
                // after the laptop had gone, in the fresh mission, where Esc opens the Options screen. This phase then
                // waited behind it (menu up), WM_CK 1 was put off (not 47's scene: CK_AT = 60 s), the phase gave up and
                // the load restored the living with NO replay: 47 at the mission start without his inventory, the dead
                // alive again. A menu with the new 47 alive behind it and no laptop = that screen: Esc closes it (every
                // 1.6 s, 3 times per load at most).
                if why_ == 32 && !laptop_buttons(nv) && CK_OPT_ESC.load(SeqCst) < 3 {
                    let at = CK_OPT_AT.load(SeqCst);
                    if at == 0 { CK_OPT_AT.store((now as usize).max(1), SeqCst); }
                    else if crate::saves::el(now, at as u32, 10) > 1600 {
                        rs_press(h, 0x1b, 0x01); CK_OPT_AT.store((now as usize).max(1), SeqCst);
                        CK_OPT_ESC.fetch_add(1, SeqCst); CK_OPT_ESCS.fetch_add(1, SeqCst);
                    }
                } else { CK_OPT_AT.store(0, SeqCst); }
                return;
            }
            // 47 alive and steady for 1 s - of the LEVEL's running, not only of wall time. Soak C5_1 step 21 (2 of 7
            // runs, 2026-12-21): the fresh level's 47 is up while its first frame has not run yet - game time 0, the
            // mission frame count still the old level's - then the briefing laptop comes. When the laptop came later
            // than 1 s of wall time, the replay ran in that gap: 47 placed and the dead killed before the level's start
            // ran, which then put 47 back at the start and the dead SWAT men back up (Being.Respawn). The load trace
            // (c47menu_ck_trace) showed it: a window opened at game 0 with no frames in it. Now the window needs 1 s of
            // game time and 10 mission frames as well; game time going back (a new level's clock) restarts it. In a
            // lockstep test the wall second is the short one; for a player at 10 fps the 10 frames are.
            let gt = (crate::saves::engine_time() * 1000.0) as u32;
            let fr = crate::items::CUI_FRAMES.load(SeqCst);
            let since = CK_RUN_SINCE.load(SeqCst);
            if since == 0 || gt < CK_RUN_GT.load(SeqCst) as u32 & 0x7fff_ffff {
                CK_RUN_SINCE.store((now as usize).max(1), SeqCst); CK_RUN_GT.store(gt as usize, SeqCst); CK_RUN_FR.store(fr, SeqCst);
                ck_trace(3, hr as u32); return;
            }
            if crate::saves::el(now, since as u32, 11) < 1000 { return; }
            let (dg, df) = (gt.wrapping_sub(CK_RUN_GT.load(SeqCst) as u32 & 0x7fff_ffff), fr.wrapping_sub(CK_RUN_FR.load(SeqCst)));
            if dg < CK_RUN_GAME_MS || df < CK_RUN_FRAMES {
                if CK_RUN_GT.fetch_or(1 << 31, SeqCst) >> 31 == 0 { ck_trace(2, 128); CK_RUN_SLOW.fetch_add(1, SeqCst); }
                why(128); return;
            }
            // tests (SV_SKIP 1024): the replay gives up here, as phase 2's 120 s cap would (test_saves_load_fail)
            if crate::saves::SV_SKIP.load(SeqCst) & 1024 != 0 { ck_trace(8, 2); ck_give_up(CK_END_TEST); return; }
            // review 12-23: a main-menu load replays only in the mission its route went for (levels.ini's name for the
            // save). Another one (a row clicked wrong) -> no replay there: CK_END_LEVEL
            let want = CK_MENU_LOAD.swap(0, SeqCst);
            if want != 0 {
                let print = level_print(nv);
                CK_PRINT_HERE.store(print, SeqCst);
                if level_row(nv) != want {
                    CK_NAME_WRONG.store((print == CK_LEVEL.load(SeqCst)) as usize, SeqCst);
                    ck_trace(8, 3); ck_give_up(CK_END_LEVEL); return;
                }
            }
            if hr == CK_OLD_HERO.load(SeqCst) { CK_REUSE.fetch_add(1, SeqCst); }
            ck_trace(4, (df.min(0xffff) << 16) as u32 | dg.min(0xffff));
            // the phase first, then the post: the game thread's step-1 deferral (3 -> 2) must not be overwritten by 3
            CK_S2_AT.store((now as usize).max(1), SeqCst); CK_AT.store(now.wrapping_add(500) as usize, SeqCst); CK_PHASE.store(3, SeqCst);
            (nv.post.unwrap())(h, WM_CK, 1, 0);
        }
        3 => {
            crate::skip_hint::cs_skip_release(h);
            if now.wrapping_sub(CK_AT.load(SeqCst) as u32) < 0x8000_0000 {
                // 3 -> 4 only if still 3, and before the post: a step-1 deferral on the game thread (CK_PHASE 2) between
                // this tick's read and the store used to be overwritten by 4, and nothing ever left phase 4 (finding 3;
                // CK_S2_CAP is the net); a step-2 deferral (4 -> 3) could likewise come before the 4
                if CK_PHASE.compare_exchange(3, 4, SeqCst, SeqCst).is_ok() { (nv.post.unwrap())(h, WM_CK, 2, 0); }
            }
        }
        5 => menu_route(nv, h, now),
        _ => {}
    }
}

fn why(r: usize) {
    let w = CK_WHY.load(SeqCst);
    CK_WHY.store((w & 0xff | r) | r << 8 | ((w >> 16).saturating_add(1) & 0xffff) << 16, SeqCst);
}

/// 47 wears `want` (a NUL-terminated outfit name) now (vfunc 0x508).
pub(crate) unsafe fn dress_is(h: usize, want: &[u8]) -> bool {
    let get: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(h) + 0x508));
    let d = get(h);
    let n = want.iter().position(|&c| c == 0).unwrap_or(want.len());
    ok(d, n + 1) && core::slice::from_raw_parts(d as *const u8, n) == &want[..n] && *((d + n) as *const u8) == 0
}

// ---- the dead after a load (playtest 019: "dead guards come back in a living state and play other animations";
// F12 002 listed the two dead lobby guards in C1_4_PatrolBodyGuard.Patrol / C1_4_BodyGuardGuard.Guard).
// A real death runs being.sdl's Killed -> CheckBecomeRagDoll -> Dead -> SleepForEver (the session log of the same
// playtest: "SlowApproachAiming > SleepForever" at the kill). The load's re-kill used the scripts' Die native
// (0xfe009c0: bookkeeping 0xfe00690 + a death clip, dead flag +0x76e) - no ragdoll, and the script stayed in the
// fresh level's state: its patrol / guard routine kept giving the body animations and walks.
// Now: step 1 kills as before at the placed spot, clears the script's path and puts it in Being.SleepForEver, the
// state every real death ends in (it swallows all events). Optional (off, LAY_RAGDOLL): step 2 adds a ragdoll: BecomeRagDoll (0xfe009f0,
// thiscall(tlo, float hit[6] = position, push), ret 4; the shot death, no bookkeeping for the dead) with no push.
// ragdoll_pose.rs's saved pose (SavesRagdollPose=1) still comes first. Tests: SV_SKIP bit 512 = the old Die only.
const BECOME_RAGDOLL: usize = 0x0fe0_09f0;
static CK_LAID: AtomicUsize = AtomicUsize::new(0);           // tests: ragdolls made | script states set << 16
#[no_mangle]
pub extern "system" fn c47menu_ck_laid() -> usize { CK_LAID.load(SeqCst) }
static mut LAY: [usize; MAX_DEAD] = [0; MAX_DEAD];          // step 1's re-killed bodies that still want their ragdoll (step 2)
static LAY_N: AtomicUsize = AtomicUsize::new(0);
/// The ragdoll for the re-killed bodies, LAY_RAGDOLL ms after step 2 (0 = none: the Die pose only, which 47 can grab
/// but not move; test_saves_drag sets 3000). Default OFF since the playtest 020 ship: test_saves_uzis lost the game
/// ~5 s after a load while C1_4's roof bodies' ragdolls fell, and 47's Uzi left his hand when the ragdolls formed. Right at the placement / at step 2 it tore (test_saves_dead: the basement body fell
/// through the world, a lobby body slid 2.3 m) with the death clip still playing. Tests: c47menu_ck_lay_ragdoll(ms).
static LAY_RAGDOLL: AtomicUsize = AtomicUsize::new(0);
static LAY_AT: AtomicUsize = AtomicUsize::new(0);              // tick when the ragdolls are due (0 = none pending)
pub(crate) const WM_CK_LAY: usize = 14;
#[no_mangle]
pub extern "system" fn c47menu_ck_lay_ragdoll(ms: usize) -> usize { LAY_RAGDOLL.swap(ms, SeqCst) }
/// Worker tick (from ragdoll_pose.rs rg_tick): post WM_CK_LAY when the delayed ragdolls are due.
pub(crate) unsafe fn lay_tick(t: u32) {
    let at = LAY_AT.load(SeqCst);
    if at == 0 || t.wrapping_sub(at as u32) >= 0x8000_0000 { return; }
    LAY_AT.store(0, SeqCst);
    let nv = match &NAV { Some(n) => n, None => return };
    if let (Some(post), h) = (nv.post, RS_HWND.load(SeqCst)) { if h != 0 { post(h, WM_CK, WM_CK_LAY, 0); } }
}
unsafe fn lay_dead(nv: &Nav, t: usize, ord: Option<usize>) {
    let die: unsafe extern "thiscall" fn(usize) = core::mem::transmute(rl(nv, DIE_NATIVE));
    if rg_kill(nv, t, ord) { if crate::saves::SV_SKIP.load(SeqCst) & 512 != 0 { return; } }
    else {
        die(t);
        if crate::saves::SV_SKIP.load(SeqCst) & 512 != 0 { return; }
        let k = LAY_N.load(SeqCst);
        if k < MAX_DEAD { (*core::ptr::addr_of_mut!(LAY))[k] = t; LAY_N.store(k + 1, SeqCst); }
    }
    crate::saves::remove_path(t);
    if sleeper_state(t) { return; }
    if set_state(t, b"Being.SleepForEver", true, b"") || set_state(t, b".SleepForEver", false, b"Being") { CK_LAID.fetch_add(1 << 16, SeqCst); }
}
/// A syringe sleeper (sedative.rs knows him by name once the load gave the list back) is put in rr_sleep's state
/// RRSedated, not SleepForEver: SleepForEver's handler swallows every event, so 47's finishing shot never reached the
/// script after a load (2026-12-09, test_syringe_sleep_saves) - and a sedated TARGET could then never be finished.
/// RRSedated takes the hit when the plugin sets RR_SedFinish (sedative.rs sd_hit does for a sleeper known by name).
/// Called from lay_dead and again from saves.rs after the sedated names are restored (whichever runs later).
pub(crate) unsafe fn sleeper_state(t: usize) -> bool {
    if !crate::sedative::sd_is_sedated_name(group_name(t)) { return false; }
    if crate::saves::set_state(t, b"Being.RRSedated", true, b"") { CK_SLEEP.fetch_add(1, SeqCst); return true; }
    false
}
pub(crate) static CK_SLEEP: AtomicUsize = AtomicUsize::new(0);
/// Tests: sleepers put back in RRSedated by loads.
#[no_mangle]
pub extern "system" fn c47menu_ck_sleepers() -> usize { CK_SLEEP.load(SeqCst) }
/// Step 2 (after the body corrections): the ragdoll for each body step 1 killed with Die. BecomeRagDoll skips the
/// death bookkeeping for the dead (+0x76e set), adds the routine and builds the particles from the skeleton as the
/// death clip left it, at the body spot. No push.
static LAY_STAGE: AtomicUsize = AtomicUsize::new(0);           // 0 = lift next, 1 = ragdolls next, 2 = the check next
static LAY_LIFT: AtomicUsize = AtomicUsize::new(0);            // cm the Die-pose body is raised first (0 = not)
static mut LAY_POS: [[f32; 3]; MAX_DEAD] = [[0.0; 3]; MAX_DEAD];
const RESURRECT: usize = 0x0fe0_0bf0;                          // ResurrectFromRagDoll native: thiscall, no args (MSG_Resurrect, +0x76e = 0, ragdoll off)
const LAY_DROP: f32 = 100.0;                                   // cm under its spot = falling through
static mut LAY_WORLD: [[f32; 3]; MAX_DEAD] = [[0.0; 3]; MAX_DEAD];   // each body's world spot at stage 1 (the fallback's place)
static LAY_DRAGGED: AtomicUsize = AtomicUsize::new(0);         // 47 dragged during this load's checks
const LAY_LAST: usize = 7;                                     // stages 2..6: the check once a second; 7: the last, 4 s later
#[no_mangle]
pub extern "system" fn c47menu_ck_lay_lift(cm: usize) -> usize { LAY_LIFT.swap(cm, SeqCst) }
/// Game thread (WM_CK_LAY), in stages: (optional: raise each body LAY_LIFT cm, 300 ms) - BecomeRagDoll, no push, no
/// velocity (ragdoll_pose.rs rg_still) - then once a second for 6 s the check: a body more than LAY_DROP under its spot (or not finite)
/// is falling through the world. Seen only at C1_4's basement body (HallRoomCorr4, y -540; test_saves_drag): there a
/// post-load ragdoll always fell (58-120 m), whether made at once, after 0.5 s / 3 s, lifted 40 cm or with no
/// velocity, while a ragdoll made there before the save lay fine. Cause open. Such a body gets the Die pose back:
/// ResurrectFromRagDoll, placed at its spot again, Die - it lies still but can't be dragged. CK_LAID bits 8-15 count them.
/// At the first check a ragdoll lying more than 30 cm (sideways) off the saved spot is moved back (bits 24-31); at the
/// last one (4 s after the others) one more than 1 m off gets the Die pose there (counted with the fallen, bits 8-15).
pub(crate) unsafe fn lay_ragdolls() {
    let nv = match &NAV { Some(n) => n, None => return };
    let k = LAY_N.load(SeqCst).min(MAX_DEAD);
    let vt = rl(nv, VT_TLO);
    let lift = LAY_LIFT.load(SeqCst) as f32;
    let mut stage = LAY_STAGE.load(SeqCst);
    if stage == 0 && lift <= 0.0 { stage = 1; }
    let become_: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(rl(nv, BECOME_RAGDOLL));
    let die: unsafe extern "thiscall" fn(usize) = core::mem::transmute(rl(nv, DIE_NATIVE));
    let res: unsafe extern "thiscall" fn(usize) = core::mem::transmute(rl(nv, RESURRECT));
    let spots = &mut *core::ptr::addr_of_mut!(LAY_POS);
    let hr = hero(nv);
    let dragging = ok(hr, 0x3038) && u32at(hr + 0x3034) & 0x200000 != 0;
    if dragging || stage <= 1 { LAY_DRAGGED.store(dragging as usize, SeqCst); }
    for i in 0..k {
        let t = (*core::ptr::addr_of!(LAY))[i];
        if !ok(t, 0x900) || u32at(t) != vt { continue; }
        let par = u32at(t + 0x44);
        if !ok(par, 0x14) { continue; }
        let p = [f32at(par + 8), f32at(par + 12), f32at(par + 16)];
        match stage {
            0 => { if p.iter().all(|v| v.is_finite()) { spots[i] = p; place(t, &[0; 36], &[p[0], p[1] + lift, p[2]]); } }   // no rotation given: its own
            1 => {
                if !p.iter().all(|v| v.is_finite()) { continue; }
                if lift <= 0.0 { spots[i] = p; }
                // the hit point in world space (vfunc 0x190: the group's +8 is in its parent's space - see ck_capture)
                let mut m = [0u8; 52]; let mut w = [0f32; 4];
                let get: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) = core::mem::transmute(u32at(u32at(t) + 0x190));
                get(t, m.as_mut_ptr(), w.as_mut_ptr());
                if !w[..3].iter().all(|v| v.is_finite()) { w = [p[0], p[1], p[2], 0.0]; }
                let hit: [f32; 6] = [w[0], w[1] + 30.0, w[2], 0.0, 0.0, 0.0];
                (*core::ptr::addr_of_mut!(LAY_WORLD))[i] = [w[0], w[1], w[2]];
                become_(t, hit.as_ptr());
                crate::ragdoll_pose::rg_still(t, w[1]);               // no velocity from where the skeleton last animated
                CK_LAID.fetch_add(1, SeqCst);
            }
            _ => {
                let s0 = spots[i];
                if s0[1] == f32::MAX { continue; }                     // given the Die pose back already
                if p.iter().all(|v| v.is_finite()) && p[1] > s0[1] - LAY_DROP {
                    let (dx, dz) = (s0[0] - p[0], s0[2] - p[2]);
                    let off2 = dx * dx + dz * dz;
                    // the first check: the ragdoll lies where the Die pose put it, about a body length from the saved
                    // root (1.9 m in test_saves_dead) - moved back by that, sideways only. Only once: shifting it at
                    // every check woke C1_4's roof bodies (GuardQ16 / Q17, y 800) each time, they bounced (up to 61 cm
                    // up) and two fell to the ground below after the checks ended (test_saves_uzis, saves-fix020).
                    if stage == 2 && off2 > 30.0 * 30.0 && !dragging && crate::ragdoll_pose::rg_shift(t, [dx, 0.0, dz]) { CK_LAID.fetch_add(1 << 24, SeqCst); }
                    // the last check (~4 s after the others): one that still slid more than 1 m off its spot (94 cm
                    // seen in test_saves_drag) gets the Die pose there, unless 47 dragged during the checks
                    if !(stage == LAY_LAST && off2 > 100.0 * 100.0 && LAY_DRAGGED.load(SeqCst) == 0) { continue; }
                }
                res(t);
                place(t, &[0; 36], &(*core::ptr::addr_of!(LAY_WORLD))[i]);   // place takes WORLD space (s0 is in the parent's)
                die(t);
                spots[i][1] = f32::MAX;
                CK_LAID.fetch_add(1 << 8, SeqCst);
            }
        }
    }
    if stage < LAY_LAST {
        LAY_STAGE.store(stage + 1, SeqCst);
        if let Some(t) = TICKS { LAY_AT.store((t().wrapping_add(if stage == 0 { 300 } else if stage + 1 == LAY_LAST { 4000 } else { 1000 }) | 1) as usize, SeqCst); }
    } else { LAY_STAGE.store(0, SeqCst); LAY_N.store(0, SeqCst); }
}

// ---- the item in 47's hand (playtest 019; before: never saved, so a load gave whatever the restart / item steps
// left in it). A save keeps it as an index into the checkpoint's items (saves.rs tail.spare[5]): HELD_TAG | index + 1,
// HELD_TAG alone = empty hands, 0 = not known (an older save: hands left alone).
// Taking it out: hero vfunc 0x5c8(item ref) (0xfda42e0, thiscall, ret 4) - what MSG_USEITEM (the item menu's pick,
// ZIK item handler 0xfda51c0, lItemType != 2) ends in. It queues the put-away / take-out actions (vfunc 0x5b0); with
// the item already in hand it puts it away, which is how an unsaved item in hand is holstered.
pub(crate) const HELD_TAG: u32 = 0x484c_0000;                // "HL"
const HERO_USE_ITEM: usize = 0x5c8;
static CK_HELD: AtomicUsize = AtomicUsize::new(0);           // tests: last restore: 1 as saved already, 2 put away, 3 taken out, 4 not found
#[no_mangle]
pub extern "system" fn c47menu_ck_held() -> usize { CK_HELD.load(SeqCst) }
pub(crate) fn held_result() -> usize { CK_HELD.load(SeqCst) }
/// The item wrapper in 47's hand (0 = none). Usually hero +0x4c; in C5_1 that slot holds an "OutLine" object from the
/// level start and the item in hand is a child of the "Hero" group (OutLine's parent; inventory items hang under ROOT):
/// the soak (test_playthrough_messy, 2026-12-12) saw a held syringe come back in the inventory after every load.
pub(crate) unsafe fn held_wrapper(grp: usize, h: usize) -> usize {
    if !ok(h, 0x50) { return 0; }
    let w = u32at(h + 0x4c);
    if !ok(w, 0x74) { return 0; }
    if u32at(w + 0x70) != 0 && template_of(grp, w) != 0 { return w; }
    let par = u32at(w + 0x44);
    if !ok(par, 0x74) { return 0; }
    let mut c = u32at(par + 0x70); let mut n = 0;
    while ok(c, 0x74) && n < 16 {
        if c != w && u32at(c + 0x70) != 0 && template_of(grp, c) != 0 { return c; }
        c = u32at(c + 0x48); n += 1;
    }
    0
}
pub(crate) unsafe fn held_capture(nv: &Nav, ck: &Ck) -> u32 {
    let h = hero(nv);
    let grp = items_group(nv);
    if h == 0 || grp == 0 || ck.ni == usize::MAX || !ok(h, 0x50) { return 0; }
    let w = held_wrapper(grp, h);
    if !ok(w, 0x74) { return HELD_TAG; }
    let tn = obj_name(template_of(grp, w));
    if tn == 0 { return 0; }
    match (0..ck.ni.min(MAX_ITEMS)).find(|&i| same_name(tn, &ck.items[i].tmpl)) { Some(i) => HELD_TAG | (i as u32 + 1), None => HELD_TAG }
}
pub(crate) unsafe fn held_restore(nv: &Nav, h: usize, ck: &Ck, v: u32) {
    if v & 0xffff_0000 != HELD_TAG || !ok(h, 0x50) { return; }
    let idx = (v & 0xffff) as usize;
    let grp = items_group(nv);
    if grp == 0 { return; }
    let use_: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(h) + HERO_USE_ITEM));
    let cur = held_wrapper(grp, h);
    let cur_tn = if ok(cur, 0x74) { obj_name(template_of(grp, cur)) } else { 0 };
    let mut ws = [0usize; INV_MAX];
    let n = inventory(nv, h, &mut ws);
    let r = if idx == 0 || idx > ck.ni.min(MAX_ITEMS) {
        // empty hands at the save: put away whatever he holds
        if ok(cur, 0x74) && ok(cur - 4, 4) && u32at(cur - 4) != 0 { use_(h, u32at(cur - 4)); 2 } else { 1 }
    } else {
        let want = &ck.items[idx - 1].tmpl;
        if cur_tn != 0 && same_name(cur_tn, want) { 1 }
        else {
            match ws[..n].iter().find(|&&w| same_name(obj_name(template_of(grp, w)), want)) {
                Some(&w) if ok(w - 4, 4) && u32at(w - 4) != 0 => { use_(h, u32at(w - 4)); 3 }
                _ => 4,
            }
        }
    };
    CK_HELD.store(r, SeqCst);
}

/// Game thread: WM_CK from the worker. 1 = 47 + kills, 2 = put the bodies back.
pub(crate) unsafe fn ck_message(wp: usize) {
    if wp == 3 { sub_hide(); return; }                          // subtitles.rs: a stale line
    if wp == WM_CK_SUBHOLD { sub_hold(); return; }             // subtitles.rs: a line taken off too early
    if wp == 5 { drown_now(); return; }
    if wp == 6 { map_hand_click(); return; }                    // laptop.rs: the map's pan hand                         // drown.rs: 47 in a fall out of the world
    if wp == 7 { hud_dot_hide(); return; }                      // hud_hide.rs: CenterDot=0
    if wp == 8 { hud_dot_show(); return; }                      // hud_hide.rs: CenterDot back on
    if wp == WM_CK_RG { rg_check(); return; }
    if wp == WM_CK_LAY { lay_ragdolls(); return; }               // the delayed ragdolls of a load's bodies
    if wp == crate::restart::WM_CK_QL_UP || wp == crate::restart::WM_CK_QL_FALL { crate::restart::ql_message(RS_HWND.load(SeqCst), wp); return; }
    if wp == WM_CK_PD { pd_message(); return; }                 // pause_diff.rs: the pause menu's difficulty row                   // ragdoll_pose.rs: a restored pose that went bad
    let nv = match &NAV { Some(n) => n, None => return };
    let ck = &*core::ptr::addr_of!(CK);
    if CK_PHASE.load(SeqCst) == 0 { return; }                    // a step that comes after the replay gave up (CK_END)
    if !ck.valid { ck_give_up(CK_END_INVALID); return; }         // (phase 4 would otherwise stay set)
    let vt = rl(nv, VT_TLO);
    if wp == 1 {
        let h = hero(nv);
        ck_trace(7, h as u32);
        // not 47's scene yet (hero_ids_ok): back to waiting for the running mission (a minute more at most)
        if h != 0 && !hero_ids_ok(nv, h) {
            if let Some(t) = TICKS { CK_AT.store(t().wrapping_add(60_000) as usize, SeqCst); }
            CK_STEP1.store(0, SeqCst); CK_RUN_SINCE.store(0, SeqCst); let _ = CK_PHASE.fetch_update(SeqCst, SeqCst, |p| if p == 3 || p == 4 { Some(2) } else { None }); CK_DEFER.fetch_add(1, SeqCst);   // (3 or 4: never back from a give-up)
            return;
        }
        CK_STEP1.store(1, SeqCst);
        let sk = crate::saves::SV_SKIP.load(SeqCst);
        if h != 0 && ok(h, 0x3030) && sk & 32 == 0 {
            if sk & 256 == 0 { place(h, &ck.mtx, &ck.pos); }     // (tests: bit 256 = not 47's placement)
            ((h + 0x3024) as *mut i32).write_unaligned(ck.hp); ((h + 0x3028) as *mut i32).write_unaligned(ck.ar);
            hp_watch_start(h, ck.hp);
            // a disguise: what the level start does with strHitmanDress (HitmanDlc 0xfd06840) - vfunc 0x504(dress,
            // "AllLevels/HitmanDress.zip\HitmanDress"), then the "Hitman_ChangedClothes" message for the scripts
            // ... only when he wears something else now (playtest 007: C1_4 starts 47 in a level outfit, which the
            // dress call re-applied from HitmanDress.zip - his skeleton data went null and the next frame crashed)
            if ck.dress[0] != 0 && &ck.dress[..5] != b"Hero\0" && !dress_is(h, &ck.dress) {
                let set: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u32 = core::mem::transmute(u32at(u32at(h) + 0x504));
                if set(h, ck.dress.as_ptr(), rl(nv, DRESS_PATH)) != 0 {
                    // (signatures checked 2026-11-30 by their `ret n`: see msg_id / send_hero; the old call here
                // passed 0xf8 five arguments and 0x268 one, leaving the stack off by 4)
                let name = rl(nv, MSG_CHANGED_CLOTHES) as *const u8;
                send_hero(h, msg_id(nv, core::slice::from_raw_parts(name, 22)), 0);
                }
            }
            if ck.ni != usize::MAX && sk & 128 == 0 { ck_items(nv, h, ck); }   // (tests: bit 128 = not the items)
        }
        let mut killed = 0usize;
        LAY_N.store(0, SeqCst);
        // each saved body -> ONE character of its name (body_target: its ordinal, else the nearest; see ORD_AT)
        let list = chars_list(nv);
        let body = &mut *core::ptr::addr_of_mut!(CK_BODY);
        *body = [0; MAX_DEAD];
        let mut mapped = 0usize;
        for i in 0..ck.n.min(MAX_DEAD) {
            let d = &ck.dead[i];
            let t = body_target(list, &d.name, &d.pos, &body[..i]);
            if t == 0 { continue; }
            body[i] = t; mapped += 1;
            // to the saved body spot FIRST, then the death: the ragdoll forms where the body belongs. Placing it after
            // the death (step 2 alone, as before) moved a ragdoll that had formed at the fresh level's spot - on C1_4's
            // roof its bones tore and the body went to NaN 5-15 s later: "bodies GONE after a load" (owner, playtest
            // 009; test_saves_bodies)
            place(t, &d.mtx, &d.pos); lay_dead(nv, t, ordinal(list, t)); killed += 1;
        }
        CK_SHARED.store((CK_SHARED.load(SeqCst) & 0xffff) | mapped.min(0xff) << 16 | killed.min(0xff) << 24, SeqCst);
        CK_DBG.fetch_add((1 << 8) | (killed << 16), SeqCst);
        crate::playtest::pt_rebase();                              // the session log: these are no new kills / hits
    } else if wp == 2 {
        if CK_STEP1.load(SeqCst) == 0 { return; }                  // a step 2 posted before step 1 was put off
        let h = hero(nv);
        // tests (SV_SKIP 512): step 2 put off for ever, as when 47's scene never comes back (test_saves_load_fail)
        if (h != 0 && !hero_ids_ok(nv, h)) || crate::saves::SV_SKIP.load(SeqCst) & 512 != 0 {   // not 47's scene: again in half a second
            if let Some(t) = TICKS { CK_AT.store(t().wrapping_add(500) as usize, SeqCst); let _ = CK_PHASE.compare_exchange(4, 3, SeqCst, SeqCst); }   // (not after a give-up: 0 stays)
            CK_DEFER.fetch_add(1 << 8, SeqCst);
            return;
        }
        CK_STEP1.store(0, SeqCst);
        if crate::saves::SV_SKIP.load(SeqCst) & 64 != 0 { CK_S2_AT.store(0, SeqCst); CK_END.store(CK_END_DONE, SeqCst); CK_PHASE.store(0, SeqCst); return; }
        if ck.ni != usize::MAX && h != 0 && ok(h, 0x3030) { ck_ammo(nv, h, ck); }
        let body = &*core::ptr::addr_of!(CK_BODY);
        for i in 0..ck.n.min(MAX_DEAD) {
            let t = body[i];
            if t == 0 || !ok(t, 0x900) || u32at(t) != vt { continue; }   // ok() first: kept since step 1
            // only a body that is more than 1 m off (it fell / slid): a ragdoll moved far tears (see step 1)
            // (both in the world: the group's +8 is his spot in his room, so in a room off the origin every body counted as fallen)
            let p = ck.dead[i].pos;
            let far = match crate::sedative::world_spot(t) { Some(w) => { let (x, y, z) = (w[0] - p[0], w[1] - p[1], w[2] - p[2]); !(x * x + y * y + z * z < 100.0 * 100.0) } None => true };
            if far { place(t, &ck.dead[i].mtx, &p); }
        }
        // stripped bodies: the engine's own MSG_ChangeNude to the body (TLO vfunc 0x268(id, 0, 0); its handler
        // HitmanDlc ~0fdf34d0 dresses it "Nude", takes its TakeClothes entry away, +0xc2 = 0) - before the saved poses
        let nude = msg_id(nv, b"MSG_ChangeNude\0");
        let mut stripped = 0usize;
        if nude != 0 && h != 0 {
            for i in 0..ck.n.min(MAX_DEAD) {
                let t = body[i];
                if t == 0 || !ok(t, 0x900) || u32at(t) != vt || *((t + 0x76e) as *const u8) == 0 || u32at(t + 0x85d) != nude { continue; }
                if ck.dead[i].name[STRIPPED_AT] == 1 && !dress_is(t, b"Nude\0") {
                    let f: unsafe extern "thiscall" fn(usize, usize, usize, usize) = core::mem::transmute(u32at(u32at(t) + 0x268));
                    f(t, nude, 0, 0);
                    if dress_is(t, b"Nude\0") { stripped += 1; }
                }
            }
        }
        CK_NUDE.store((CK_NUDE.load(SeqCst) & 0xffff) | (stripped.min(0xffff) << 16), SeqCst);
        let ms = LAY_RAGDOLL.load(SeqCst);
        if ms != 0 && LAY_N.load(SeqCst) != 0 { LAY_STAGE.store(0, SeqCst); if let Some(t) = TICKS { LAY_AT.store((t().wrapping_add(ms as u32) | 1) as usize, SeqCst); } } else { LAY_N.store(0, SeqCst); }
        rg_restore(nv);                                          // ragdoll_pose.rs: the saved poses on the re-killed bodies
        crate::playtest::pt_rebase();
        CK_S2_AT.store(0, SeqCst); CK_END.store(CK_END_DONE, SeqCst);   // (before the phase: saves.rs reads CK_END once it sees 0)
        CK_PHASE.store(0, SeqCst);
    }
}

// ---- the menu route (2026-12-03, test_saves_all_levels): a load in a mission without a briefing laptop (C0_1, C5_2)
// restarts the game's way too, but the death screen goes back to the main menu. From there the load clicks
// Start game -> the profile -> the mission's row in the level list -> Ok, then phase 2 waits for the fresh 47 as
// after a laptop restart. Menu items are all named "Button": the screens are told apart by their buttons' places
// (640x480 layout: main menu 4 in a row at y ~408; profile 5, one row at y < 300; level list 13 rows at x < 300).
const VT_CHAROBJ: usize = 0x0feb_4b48;
static CK_ROW: AtomicUsize = AtomicUsize::new(0);          // the mission's row in the level list + 1 (0 = unknown)
static CK_MR_AT: AtomicUsize = AtomicUsize::new(0);
static CK_MR_STEP: AtomicUsize = AtomicUsize::new(0);      // 0 cursor to the target, 1 button down, 2 button up
static CK_MR_N: AtomicUsize = AtomicUsize::new(0);         // screen kind << 8 | clicks made on it
static CK_MENU_ROUTES: AtomicUsize = AtomicUsize::new(0);
/// The load in progress came through the menu route (ck_menu_start): the level-list row it went for (LEVEL_ROWS index
/// + 1, the save's mission by levels.ini), checked against the mission reached before the replay. By mission, not by
/// fingerprint: a mission's fingerprint changes as it runs (041: two C1_4 saves, same build and difficulty, two prints).
static CK_MENU_LOAD: AtomicUsize = AtomicUsize::new(0);
/// A CK_END_LEVEL refusal where the reached mission's fingerprint IS the save's: levels.ini named the wrong mission
/// (saves.rs then forgets the name). 0 = the route went wrong; the name stays.
pub(crate) static CK_NAME_WRONG: AtomicUsize = AtomicUsize::new(0);
static CK_MR_CLICKS: AtomicUsize = AtomicUsize::new(0);
/// Tests: loads that went back in through the menus | clicks made << 8 | the mission's row + 1 << 16.
#[no_mangle]
pub extern "system" fn c47menu_ck_menu_route() -> usize {
    CK_MENU_ROUTES.load(SeqCst) & 0xff | (CK_MR_CLICKS.load(SeqCst) & 0xff) << 8 | (CK_ROW.load(SeqCst) & 0xff) << 16
}
/// The level list's order (the game's mission order).
const LEVEL_ROWS: [&[u8]; 13] = [b"C0_1", b"C1_1", b"C1_2", b"C1_3", b"C1_4", b"C4_1", b"C4_2", b"C4_3", b"C3_1", b"C2_1",
    b"C2_2", b"C5_1", b"C5_2"];
unsafe fn level_row(nv: &Nav) -> usize {
    let mut lvl = [0u8; 24]; let mut have = false;
    for_objects(nv, &mut |p| {
        if have { return; }
        let nm = u32at(p + 0x34);
        if nm > 0x10000 && nm < 0x7fff_0000 && crate::playtest::level_from(nm, &mut lvl) { have = true; }
    });
    // C4_1's scene names go on with '_' ("C4_1_River.zip"): level_from finds none there (12-25)
    if !have { if let Some(l) = crate::playtest::level_from_scene() { lvl = l; have = true; } }
    if !have { return 0; }
    let n = lvl.iter().position(|&c| c == 0).unwrap_or(24);
    LEVEL_ROWS.iter().position(|r| *r == &lvl[..n]).map(|i| i + 1).unwrap_or(0)
}
/// A stock menu button's text (its ZCHAROBJ child, +0x44 = parent; +0x10b = char*). false = none.
unsafe fn button_text(nv: &Nav, btn: usize, out: &mut [u8; 64]) -> bool {
    let vt = rl(nv, VT_CHAROBJ);
    let mut got = false;
    for_objects(nv, &mut |t| {
        if got || u32at(t) != vt || !ok(t, 0x10f) || u32at(t + 0x44) != btn { return; }
        let s = u32at(t + 0x10b);
        let mut n = 0;
        while n < 63 && ok(s + n, 1) && *((s + n) as *const u8) != 0 { out[n] = *((s + n) as *const u8); n += 1; }
        got = n > 0;
    });
    got
}
/// The menu screen up: (kind: 0 none / other, 1 main menu, 2 profile, 3 level list; target x, y in layout units).
/// The target is the button the route clicks next on it (CK_MR_N counts the clicks made on this screen).
unsafe fn menu_screen(nv: &Nav) -> (usize, f32, f32) {
    let vt = rl(nv, VT_BUTTON);
    let mut bs = [(0f32, 0f32); 32]; let mut n = 0usize;
    let mut objs = [0usize; 32];
    for_objects(nv, &mut |b| {
        if n >= 32 || u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }
        if u32at(b + 0xb4) as usize == crate::saves_menu::SM_ID { return; }   // the main menu's Load game (saves_menu.rs): not a stock button
        let (ox, oy, _) = ancestry(nv, b);
        bs[n] = (f32at(b + 8) + ox + f32at(b + 0x20), f32at(b + 0xc) + oy + f32at(b + 0x24)); objs[n] = b; n += 1;
    });
    let bs = &mut bs[..n];
    let bottom = bs.iter().filter(|b| b.1 > 395.0).count();
    // a list row: left of x 300 (the bottom buttons are right of it: Credits 313, Cancel / Ok 531+), y 150..420 - the
    // level list's last row (C5_2, centre y ~401) is below 395: it was never a row, a C5_2 load clicked Ok (12-23)
    let is_row = |b: &(f32, f32)| b.0 < 300.0 && b.1 > 150.0 && b.1 < 420.0;
    let rows = bs.iter().filter(|b| is_row(b)).count();
    let ok_b = bs.iter().filter(|b| b.1 > 395.0).fold((0f32, 0f32), |m, b| if b.0 > m.0 { *b } else { m });
    // clicks made on THIS screen: menu_route resets CK_MR_N for a new screen only after this call, so the count of
    // the screen before must not count here (12-23: it did - the profile screen and the level list each got their Ok
    // first, the list's Ok started its highlighted mission = the profile's current one, whatever row the save wanted)
    let clicks_on = |kind: usize| { let m = CK_MR_N.load(SeqCst); if m >> 8 == kind { m & 0xff } else { 0 } };
    if n == 4 && bottom == 4 {
        bs.sort_unstable_by(|a, b| a.0.partial_cmp(&b.0).unwrap_or(core::cmp::Ordering::Equal));
        return (1, bs[1].0, bs[1].1);                                  // Credits, Start game, Options, Quit game
    }
    // the profile list: Delete, New, Cancel, Ok and one row per profile (12-25: two profiles were "no known screen",
    // the load waited until it gave up). The row: the profile whose saves are listed, by name - not simply the first
    if rows >= 1 && rows < 12 && bottom == 4 && n == rows + 4 {
        if clicks_on(2) == 0 {
            let mut hit = None; let mut first: Option<(f32, f32)> = None;
            for (i, b) in bs.iter().enumerate() {
                if !is_row(b) { continue; }
                if first.map_or(true, |f| b.1 < f.1) { first = Some(*b); }
                let mut nm = [0u8; 64];
                if button_text(nv, objs[i], &mut nm) && crate::profiles::pf_is_current(&nm) { hit = Some(*b); }
            }
            // several profiles and none picked yet: no guess, only Ok (the list's own choice; if it has none the route
            // ends after 4 clicks and the player is on this page)
            if let Some(r) = hit.or(if rows == 1 { first } else { None }) { return (2, r.0, r.1); }
        }
        return (2, ok_b.0, ok_b.1);                                    // the profile, then Ok (the rightmost)
    }
    if rows >= 12 {
        let row = CK_ROW.load(SeqCst);
        if clicks_on(3) == 0 && row != 0 {
            let mut r = [(0f32, 0f32); 32]; let mut k = 0;
            for b in bs.iter() { if is_row(b) { r[k] = *b; k += 1; } }
            let r = &mut r[..k];
            r.sort_unstable_by(|a, b| a.1.partial_cmp(&b.1).unwrap_or(core::cmp::Ordering::Equal));
            if row - 1 < k { return (3, r[row - 1].0, r[row - 1].1); }
        }
        return (3, ok_b.0, ok_b.1);                                    // the mission's row, then Ok
    }
    (0, 0.0, 0.0)
}
/// Worker, phase 5: one step of the menu route every few hundred ms.
unsafe fn menu_route(nv: &Nav, h: usize, now: u32) {
    if now.wrapping_sub(CK_AT.load(SeqCst) as u32) < 0x8000_0000 { ck_give_up(CK_END_ROUTE); return; }   // gave up
    if now.wrapping_sub(CK_MR_AT.load(SeqCst) as u32) >= 0x8000_0000 { return; }
    let step = CK_MR_STEP.load(SeqCst);
    if step == 1 || step == 2 {                                        // the click, as restart.rs clicks its OK
        let c = click_lparam(nv, h, 0.0, 0.0);
        crate::load_lock::lk_post(h, if step == 1 { 0x0201 } else { 0x0202 }, if step == 1 { 1 } else { 0 }, c);
        if step == 2 { CK_MR_CLICKS.fetch_add(1, SeqCst); CK_MR_N.fetch_add(1, SeqCst); }
        CK_MR_STEP.store(if step == 1 { 2 } else { 0 }, SeqCst);
        CK_MR_AT.store(now.wrapping_add(if step == 1 { 250 } else { 1200 }) as usize, SeqCst);
        return;
    }
    // the fresh mission is coming: phase 2 waits for its 47 (and powers a briefing laptop, if any)
    let hr = hero(nv);
    if new_hero(hr) && ok(hr, 0x3030) && ((hr + 0x3024) as *const i32).read_unaligned() > 0 {
        CK_PHASE.store(2, SeqCst); CK_AT.store(now.wrapping_add(120_000) as usize, SeqCst); CK_RUN_SINCE.store(0, SeqCst);
        return;
    }
    let (kind, x, y) = menu_screen(nv);
    if kind == 0 { CK_MR_AT.store(now.wrapping_add(400) as usize, SeqCst); return; }   // between screens / loading
    if CK_MR_N.load(SeqCst) >> 8 != kind { CK_MR_N.store(kind << 8, SeqCst); }       // a new screen: no clicks on it yet
    if CK_MR_N.load(SeqCst) & 0xff >= 4 { ck_give_up(CK_END_SCREEN); return; }      // the screen does not react
    match pointer(nv) {
        Some((_, px, py, root)) => {
            if let Some(nvm) = &mut *core::ptr::addr_of_mut!(NAV) { put_cursor(nvm, root, px, py, x, y); nvm.valid = false; }
            CK_MR_STEP.store(1, SeqCst); CK_MR_AT.store(now.wrapping_add(500) as usize, SeqCst);
        }
        None => { CK_MR_AT.store(now.wrapping_add(300) as usize, SeqCst); }
    }
}
