//! c47menu: discrete saves (tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md section 8; findings in tasks/FIXES.md
//! "Discrete saves"). Separate from the respawn checkpoint (checkpoint.rs) - a save never touches it.
//!
//! A save = the checkpoint record of the moment (checkpoint.rs ck_capture: 47's spot / facing / health / armour /
//! outfit, items + reserve ammo, dead NPCs + their bodies) + every LIVING character's position and facing + a
//! thumbnail, in a numbered slot file of the mission: <game>\C47Saves\m<level fingerprint>_<slot>.sav (+ .bmp).
//! Slot 0 = the autosave (Easy), 1..99 = the player's saves. A load copies the slot into the in-memory checkpoint and
//! loads it the checkpoint's way (the game's own restart under the black curtain, then the replay - the engine has
//! no other way back into a mission, see FIXES.md), then puts the living characters where they stood.
//!
//! Limits per mission by difficulty (spec 8): Easy unlimited + an autosave every AutosaveMinutes, Normal 5 (an
//! overwrite counts too; loading a save goes back to that save's count, never lower than what this run used),
//! Professional none. Respawns don't count. The difficulty comes from c47menu.ini [Saves] Difficulty (0 Easy,
//! 1 Normal, 2 Professional) until the difficulty screen sets it with c47menu_sv_set_difficulty.
//!
//! The save / load screen: SaveMenuKey (F6) in a mission. It first grabs a thumbnail of the frame, then draws itself
//! over the mission (overlay SwapBuffers hook) with time frozen (the engine's time scale, see freeze) and the game's
//! key polling muted (sv_gaks). Input through ACTIONS (input.rs do_action -> sv_action; keyboard arrows / Enter / Esc /
//! Backspace / PageUp / PageDown map onto them here): Up / Down pick a row, Left / Right pick Load / Overwrite /
//! Delete on a save, Accept does it (overwrite and delete ask for a second Accept), Back / Menu close the screen.
//! Thumbnails: every ThumbEveryMs while the mission runs with no menu up, the GL back buffer at SwapBuffers is
//! sampled down to 160x90 (one glReadPixels per sampled row - no full-frame buffer).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

pub(crate) const WM_SV: u32 = 0x8000 + 0x0c49;          // WM_APP + x: wParam 0x100|slot load, 2 place living, 3 autosave, 4 open
const MAGIC: u32 = 0x5653_3734;                           // "47SV"
const VERSION: u32 = 6;                                    // 2: + each living character's script state, 3: + doors, 4: + world items, 5: + scene values,
                                                           // 6: + script members, script time (a v5 file still loads, without them)
const MAX_SLOTS: usize = 100;
const QUICK: usize = 99;                                   // F5 / F9's slot (owner 2026-12-01: one save system, F5/F9 = its quicksave)
const MAX_LIVE: usize = 160;
const TW: usize = 384;                                     // thumbnails (was 160 x 90, nearest pixel: "grainy", owner)
const TH: usize = 216;
const NORMAL_SAVES: usize = 5;
const ROWS: usize = 8;                                    // rows shown at once

#[repr(C)]
#[derive(Clone, Copy)]
pub(crate) struct Head {
    magic: u32, ver: u32, level: u32, diff: u32, used: u32, slot: u32, time: [u16; 8], ck_size: u32, live_size: u32,
    nl: u32, spare: [u32; 5],
}
const HEAD0: Head = Head { magic: 0, ver: 0, level: 0, diff: 0, used: 0, slot: 0, time: [0; 8], ck_size: 0, live_size: 0, nl: 0, spare: [0; 5] };
#[repr(C)]
pub(crate) struct Live { name: [u8; 48], pos: [f32; 3], mtx: [u8; 36], state: [u8; 64] }

static mut SV_CK: Ck = Ck { valid: false, pos: [0.0; 3], mtx: [0; 36], hp: 0, ar: 0, dress: [0; 48], n: 0,
    dead: [const { Dead { name: [0; 48], pos: [0.0; 3], mtx: [0; 36] } }; MAX_DEAD],
    ni: usize::MAX, items: [const { Item { tmpl: [0; 48], ammo: 0 } }; MAX_ITEMS] };
static mut SV_LIVE: [Live; MAX_LIVE] = [const { Live { name: [0; 48], pos: [0.0; 3], mtx: [0; 36], state: [0; 64] } }; MAX_LIVE];
static mut SV_HEAD: Head = HEAD0;
static mut SV_ITEMS: [WItem; MAX_WITEMS] = [const { WItem { tmpl: [0; 48], parent: [0; 48], local: [0.0; 3], world: [0.0; 3] } }; MAX_WITEMS];
static mut SV_SCENE: [SceneVal; MAX_SCENE] = [const { SceneVal { name: [0; 48], kind: 0, val: 0 } }; MAX_SCENE];
static mut SV_DOORS: [Door; MAX_DOORS] = [const { Door { name: [0; 48], pos: [0.0; 3], status: 0, locked: 0 } }; MAX_DOORS];
static mut SHOT: [u8; TW * TH * 3] = [0; TW * TH * 3];      // last mission frame, RGB, bottom row first (GL order)
static mut VIEW: [u8; TW * TH * 3] = [0; TW * TH * 3];      // the selected save's thumbnail
static mut BMP: [u8; 54 + TW * TH * 3] = [0; 54 + TW * TH * 3];
const ROWS_MAX: usize = 8;                                  // source rows averaged into one thumbnail row (at most)
static mut ROW: [u8; ROWS_MAX * 3 * 8192] = [0; ROWS_MAX * 3 * 8192];
// playtest 006 "screenshots capture the pause menu": the menu check (menu.rs pointer) is cached for up to 300 ms in a
// mission, so a periodic shot could land on the first frames of the Esc menu. Periodic shots go to SHOT_NEW and become
// the thumbnail (SHOT) only if the next periodic check (ThumbEveryMs later) still finds the mission with no menu.
static mut SHOT_NEW: [u8; TW * TH * 3] = [0; TW * TH * 3];
static SV_PENDING: AtomicUsize = AtomicUsize::new(0);
static mut LIST: [Head; MAX_SLOTS] = [HEAD0; MAX_SLOTS];
static mut LIST_N: usize = 0;

// settings (worker, once)
pub(crate) static SV_ON: AtomicUsize = AtomicUsize::new(0);
static SV_KEY: AtomicUsize = AtomicUsize::new(0x75);
static SV_DIFF: AtomicUsize = AtomicUsize::new(1);
static SV_AUTO_MS: AtomicUsize = AtomicUsize::new(300_000);
static SV_THUMB_MS: AtomicUsize = AtomicUsize::new(2000);
// state
static SV_UP: AtomicUsize = AtomicUsize::new(0);
static SV_SEL: AtomicUsize = AtomicUsize::new(0);
static SV_TOP: AtomicUsize = AtomicUsize::new(0);
static SV_OP: AtomicUsize = AtomicUsize::new(0);           // 0 load, 1 overwrite, 2 delete
static SV_CONFIRM: AtomicUsize = AtomicUsize::new(0);      // tick of the first Accept on overwrite / delete
static SV_EAT_UP: AtomicUsize = AtomicUsize::new(0);       // key whose key-up is eaten after the screen closed
static SV_USED: AtomicUsize = AtomicUsize::new(0);         // saves made in this run of the mission
static SV_MSG: AtomicUsize = AtomicUsize::new(0);
static SV_MSG_UNTIL: AtomicUsize = AtomicUsize::new(0);
static SV_PEND: AtomicUsize = AtomicUsize::new(0);         // slot + 1: load once the pause menu has closed
static SV_PEND_AT: AtomicUsize = AtomicUsize::new(0);
static SV_RUN_SINCE: AtomicUsize = AtomicUsize::new(0);
pub(crate) static SV_LOADING: AtomicUsize = AtomicUsize::new(0);      // 1 restart asked, 2 checkpoint replay running, 3 living due
static SV_LOAD_AT: AtomicUsize = AtomicUsize::new(0);
static SV_LOAD_USED: AtomicUsize = AtomicUsize::new(0);
static SV_HERO: AtomicUsize = AtomicUsize::new(0);
static SV_HERO_AT: AtomicUsize = AtomicUsize::new(0);
static SV_AUTO_AT: AtomicUsize = AtomicUsize::new(0);
static SV_SHOT_AT: AtomicUsize = AtomicUsize::new(0);
static SV_SHOT_OK: AtomicUsize = AtomicUsize::new(0);
static SV_SHOT_NOW: AtomicUsize = AtomicUsize::new(0);     // 1 = grab now, 2 = grab now, then open the screen
static SV_HWND: AtomicUsize = AtomicUsize::new(0);
// for tests
static SV_DBG: AtomicUsize = AtomicUsize::new(0);          // saves | loads << 8 | living placed << 16 | refused << 24
static SV_ERR: AtomicUsize = AtomicUsize::new(0);          // why the last load failed (tests)
static SV_DEFER: AtomicUsize = AtomicUsize::new(0);        // WM_SV 2 put off in a row (hero_ids_ok)
#[no_mangle]
pub extern "system" fn c47menu_sv_err() -> usize { SV_ERR.load(SeqCst) }
static SV_SHOTS: AtomicUsize = AtomicUsize::new(0);
static SV_FRAMES: AtomicUsize = AtomicUsize::new(0);       // frames the screen was drawn on

/// Tests: saves made | loads done << 8 | living characters placed by the last load << 16 | saves refused << 24.
#[no_mangle]
pub extern "system" fn c47menu_sv_dbg() -> usize { SV_DBG.load(SeqCst) }
/// Tests: screen up | a menu pointer shown << 1 | can save now << 3 | saves used this run << 4 | difficulty << 12 | rows listed << 16 | load phase << 28.
#[no_mangle]
pub extern "system" fn c47menu_sv_state() -> usize {
    SV_UP.load(SeqCst) | (unsafe { match &NAV { Some(nv) => pointer(nv).is_some(), None => false } } as usize) << 1 | (can_save() as usize) << 3 | (SV_USED.load(SeqCst) & 0xff) << 4 | (SV_DIFF.load(SeqCst) & 0xf) << 12
        | unsafe { LIST_N & 0xff } << 16 | (SV_LOADING.load(SeqCst) & 0xf) << 28
}
/// Tests: thumbnails grabbed | screen frames drawn << 16.
#[no_mangle]
pub extern "system" fn c47menu_sv_shots() -> usize { SV_SHOTS.load(SeqCst) & 0xffff | (SV_FRAMES.load(SeqCst) & 0xffff) << 16 }
/// The difficulty screen (and tests): 0 Easy, 1 Normal, 2 Professional. Returns the previous one.
#[no_mangle]
pub extern "system" fn c47menu_sv_set_difficulty(d: usize) -> usize { SV_DIFF.swap(d.min(2), SeqCst) }

/// Worker, once (needs NAV + the restart route): [Saves] in c47menu.ini.
pub(crate) unsafe fn sv_init(gpi: FnGetPrivateProfileIntA) {
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let int = |k: &[u8], d: i32| gpi(b"Saves\0".as_ptr(), k.as_ptr(), d, ini) as i32;
    if int(b"Enabled\0", 1) == 0 { return; }                     // a missing ini / key = on, like the others
    SV_KEY.store(int(b"SaveMenuKey\0", 0x75) as usize & 0xff, SeqCst);
    SV_DIFF.store(int(b"Difficulty\0", 1).clamp(0, 2) as usize, SeqCst);
    SV_AUTO_MS.store(int(b"AutosaveMinutes\0", 5).clamp(0, 120) as usize * 60_000, SeqCst);
    SV_THUMB_MS.store(int(b"ThumbEveryMs\0", 2000).clamp(250, 60_000) as usize, SeqCst);
    SV_RESP_N.store(int(b"RespawnsNormal\0", 5).clamp(0, 99) as usize, SeqCst);
    SV_MEM_ON.store((int(b"Members\0", 1) != 0) as usize, SeqCst);
    SV_TIME_ON.store((int(b"TimeRebase\0", 1) != 0) as usize, SeqCst);
    SV_EXACT.store((int(b"ExactStates\0", 1) != 0) as usize, SeqCst);
    SV_ON.store(1, SeqCst);
}

fn now() -> u32 { unsafe { match TICKS { Some(t) => t(), None => 0 } } }
fn due(at: usize, t: u32) -> bool { t.wrapping_sub(at as u32) < 0x8000_0000 }
fn can_save() -> bool {
    match SV_DIFF.load(SeqCst) { 0 => true, 1 => SV_USED.load(SeqCst) < NORMAL_SAVES, _ => false }
}
const MSG_SAVED: usize = 1; const MSG_FULL: usize = 2; const MSG_NONE_LEFT: usize = 3; const MSG_PRO: usize = 4;
const MSG_LOADING: usize = 5; const MSG_AGAIN_OW: usize = 6; const MSG_AGAIN_DEL: usize = 7; const MSG_DELETED: usize = 8;
const MSG_FAILED: usize = 9; const MSG_AUTO: usize = 10; const MSG_LOADED: usize = 11;
const MSG_QUICK: usize = 12; const MSG_NO_QUICK: usize = 13; const MSG_RESPAWN: usize = 14;
fn say(id: usize) { SV_MSG.store(id, SeqCst); SV_MSG_UNTIL.store(now().wrapping_add(2000) as usize, SeqCst); }
fn msg_text(id: usize) -> &'static [u8] {
    match id {
        MSG_SAVED => b"Game saved\0", MSG_FULL => b"All save slots are full - overwrite or delete one\0",
        MSG_NONE_LEFT => b"No saves left in this mission\0", MSG_PRO => b"Professional: no saves\0",
        MSG_LOADING => b"Loading the save\0", MSG_AGAIN_OW => b"Press again to overwrite this save\0",
        MSG_AGAIN_DEL => b"Press again to delete this save\0", MSG_DELETED => b"Save deleted\0",
        MSG_FAILED => b"That save could not be loaded\0", MSG_AUTO => b"Autosaved\0", MSG_LOADED => b"Save loaded\0",
        MSG_QUICK => b"Quicksaved\0", MSG_NO_QUICK => b"No quicksave in this mission\0", MSG_RESPAWN => b"Respawning\0",
        _ => b"\0",
    }
}

// ---------------------------------------------------------------- files
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnRWFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnHandle = unsafe extern "system" fn(isize) -> i32;
type FnPath = unsafe extern "system" fn(*const u8, usize) -> i32;
type FnDel = unsafe extern "system" fn(*const u8) -> i32;
type FnModName = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
type FnLocalTime = unsafe extern "system" fn(*mut [u16; 8]);
unsafe fn k32(n: &[u8]) -> usize { export(module(b"kernel32.dll"), n) }

fn hex8(out: &mut [u8], v: u32) { for i in 0..8 { let d = ((v >> (28 - 4 * i)) & 0xf) as u8; out[i] = if d < 10 { b'0' + d } else { b'a' + d - 10 }; } }

/// <game folder>\C47Saves\ (+ m<level>_<slot>.<ext>); `mk` creates the folder. Returns the length.
unsafe fn sv_path(out: &mut [u8; 300], level: u32, slot: usize, ext: &[u8], mk: bool) -> usize {
    let f = k32(b"GetModuleFileNameA");
    if f == 0 { return 0; }
    let f: FnModName = core::mem::transmute(f);
    let n = f(0, out.as_mut_ptr(), 240) as usize;
    if n == 0 || n >= 240 { return 0; }
    let mut cut = 0; let mut i = n;
    while i > 0 { i -= 1; if out[i] == b'\\' || out[i] == b'/' { cut = i + 1; break; } }
    if cut == 0 { return 0; }
    let mut k = cut;
    for &c in b"C47Saves" { out[k] = c; k += 1; }
    if mk {
        out[k] = 0;
        let md = k32(b"CreateDirectoryA");
        if md != 0 { let md: FnPath = core::mem::transmute(md); md(out.as_ptr(), 0); }
    }
    out[k] = b'\\'; k += 1;
    out[k] = b'm'; k += 1;
    hex8(&mut out[k..k + 8], level); k += 8;
    out[k] = b'_'; out[k + 1] = b'0' + (slot / 10 % 10) as u8; out[k + 2] = b'0' + (slot % 10) as u8; k += 3;
    out[k] = b'.'; k += 1;
    for &c in ext { out[k] = c; k += 1; }
    out[k] = 0;
    k
}

/// Write (or read) the parts in order; a read stops at the first part the file can't fill.
unsafe fn file_io(path: &[u8; 300], write: bool, parts: &[(*mut u8, usize)]) -> bool {
    let (cf, rw, ch) = (k32(b"CreateFileA"), k32(if write { &b"WriteFile"[..] } else { &b"ReadFile"[..] }), k32(b"CloseHandle"));
    if cf == 0 || rw == 0 || ch == 0 { return false; }
    let cf: FnCreateFileA = core::mem::transmute(cf); let rw: FnRWFile = core::mem::transmute(rw);
    let ch: FnHandle = core::mem::transmute(ch);
    let hf = if write { cf(path.as_ptr(), 0x4000_0000, 0, 0, 2, 0x80, 0) } else { cf(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0) };
    if hf == -1 { return false; }
    let mut good = true;
    for &(p, n) in parts {
        let mut done = 0u32;
        if rw(hf, p, n as u32, &mut done, 0) == 0 || done as usize != n { good = false; break; }
    }
    ch(hf);
    good
}

unsafe fn head_ok(h: &Head, level: u32) -> bool {
    h.magic == MAGIC && (h.ver == VERSION || h.ver == 5) && h.level == level && h.ck_size as usize == core::mem::size_of::<Ck>()
        && h.live_size as usize == core::mem::size_of::<[Live; MAX_LIVE]>() && h.nl as usize <= MAX_LIVE
        && h.spare[1] as usize == core::mem::size_of::<[Door; MAX_DOORS]>() && h.spare[0] as usize <= MAX_DOORS
        && h.spare[3] as usize == core::mem::size_of::<[WItem; MAX_WITEMS]>() && h.spare[2] as usize <= MAX_WITEMS
        && h.spare[4] as usize <= MAX_SCENE
}

/// This mission's saves of the current difficulty into LIST, newest first.
unsafe fn sv_list(level: u32) {
    let diff = SV_DIFF.load(SeqCst) as u32;
    let list = &mut *core::ptr::addr_of_mut!(LIST);
    let mut n = 0;
    let mut path = [0u8; 300];
    for slot in 0..MAX_SLOTS {
        if sv_path(&mut path, level, slot, b"sav", false) == 0 { break; }
        let mut h = HEAD0;
        if !file_io(&path, false, &[(&mut h as *mut Head as *mut u8, core::mem::size_of::<Head>())]) { continue; }
        if !head_ok(&h, level) || h.diff != diff || h.slot as usize != slot { continue; }
        list[n] = h; n += 1;
    }
    let key = |h: &Head| -> u64 {
        let t = &h.time;
        ((t[0] as u64) << 40) | ((t[1] as u64) << 36) | ((t[3] as u64) << 31) | ((t[4] as u64) << 26) | ((t[5] as u64) << 20)
            | ((t[6] as u64) << 14) | (t[7] as u64 & 0x3fff)
    };
    for i in 1..n {                                              // insertion sort, newest first
        let mut j = i;
        while j > 0 && key(&list[j - 1]) < key(&list[j]) { list.swap(j - 1, j); j -= 1; }
    }
    LIST_N = n;
}

/// A slot no file uses - of ANY difficulty: LIST only holds the current difficulty's saves, so a "+ New save" after
/// a difficulty change overwrote another difficulty's m<level>_<slot>.sav (Antigravity review 2026-12-01).
unsafe fn free_slot(level: u32) -> Option<usize> {
    let ga = k32(b"GetFileAttributesA");
    if ga == 0 { return None; }
    let ga: FnDel = core::mem::transmute(ga);                     // (const char*) -> u32; INVALID = 0xffffffff
    let mut path = [0u8; 300];
    (1..QUICK).find(|&s| sv_path(&mut path, level, s, b"sav", false) != 0 && ga(path.as_ptr()) as u32 == 0xffff_ffff)
}

/// The head of `slot` of this mission if it is a good save of the current difficulty.
unsafe fn slot_head(level: u32, slot: usize) -> Option<Head> {
    let mut path = [0u8; 300];
    if sv_path(&mut path, level, slot, b"sav", false) == 0 { return None; }
    let mut h = HEAD0;
    if !file_io(&path, false, &[(&mut h as *mut Head as *mut u8, core::mem::size_of::<Head>())]) { return None; }
    if head_ok(&h, level) && h.diff == SV_DIFF.load(SeqCst) as u32 && h.slot as usize == slot { Some(h) } else { None }
}

unsafe fn bmp_write(path: &[u8; 300]) -> bool {
    let b = &mut *core::ptr::addr_of_mut!(BMP);
    let size = (54 + TW * TH * 3) as u32;
    b[..54].fill(0);
    b[0] = b'B'; b[1] = b'M';
    b[2..6].copy_from_slice(&size.to_le_bytes()); b[10] = 54; b[14] = 40;
    b[18..22].copy_from_slice(&(TW as u32).to_le_bytes()); b[22..26].copy_from_slice(&(TH as u32).to_le_bytes());
    b[26] = 1; b[28] = 24;
    b[34..38].copy_from_slice(&((TW * TH * 3) as u32).to_le_bytes());
    let s = &*core::ptr::addr_of!(SHOT);
    for i in 0..TW * TH { b[54 + 3 * i] = s[3 * i + 2]; b[54 + 3 * i + 1] = s[3 * i + 1]; b[54 + 3 * i + 2] = s[3 * i]; }
    file_io(path, true, &[(b.as_mut_ptr(), size as usize)])
}

unsafe fn bmp_read(level: u32, slot: usize) {
    let v = &mut *core::ptr::addr_of_mut!(VIEW);
    v.fill(24);
    let mut path = [0u8; 300];
    if sv_path(&mut path, level, slot, b"bmp", false) == 0 { return; }
    let b = &mut *core::ptr::addr_of_mut!(BMP);
    if !file_io(&path, false, &[(b.as_mut_ptr(), b.len())]) || b[0] != b'B'
        || u32::from_le_bytes([b[18], b[19], b[20], b[21]]) as usize != TW { return; }   // (an older 160 x 90 one: grey)
    for i in 0..TW * TH { v[3 * i] = b[54 + 3 * i + 2]; v[3 * i + 1] = b[54 + 3 * i + 1]; v[3 * i + 2] = b[54 + 3 * i]; }
}

// ---------------------------------------------------------------- save / load (game thread)
/// Save into `slot` (0 = autosave). true = written.
unsafe fn sv_save(slot: usize) -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let ck = &mut *core::ptr::addr_of_mut!(SV_CK);
    if !ck_capture(nv, ck) { SV_DBG.fetch_add(1 << 24, SeqCst); return false; }
    let live = &mut *core::ptr::addr_of_mut!(SV_LIVE);
    let mut nl = 0usize;
    let vt = rl(nv, VT_TLO);
    for_objects(nv, &mut |t| {
        if nl >= MAX_LIVE || u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 0 { return; }
        let nm = group_name(t); let par = u32at(t + 0x44);
        if !ok(nm, 1) || !ok(par, 0x20) { return; }
        let l = &mut live[nl];
        l.name = [0; 48];
        for i in 0..47 { let c = *((nm + i) as *const u8); l.name[i] = c; if c == 0 { break; } }
        // the character's own matrix + position, the way the scripts' SetAbsolutePosition native (0xfdff020) reads
        // a reference object: vfunc 0x190(&matrix 3x3 (+16 spare), &pos (+4 spare)), ret 8 - the very pair its vfunc
        // 0x5a0 takes. (track-link +0x8c4, which bodies use, is garbage on the living: scratch/npc_matrix_probe.py.)
        let mut m = [0u8; 52]; let mut q = [0f32; 4];
        let get: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) = core::mem::transmute(u32at(u32at(t) + 0x190));
        get(t, m.as_mut_ptr(), q.as_mut_ptr());
        l.mtx.copy_from_slice(&m[..36]); l.pos.copy_from_slice(&q[..3]);
        let mf = |i: usize| f32::from_le_bytes([m[4 * i], m[4 * i + 1], m[4 * i + 2], m[4 * i + 3]]);
        if l.pos.iter().any(|v| !v.is_finite()) || (0..9).any(|i| !mf(i).is_finite()) { return; }   // never place at NaN
        l.state = [0; 64];
        if let Some(st) = script_state(t) { let n = st.len().min(63); l.state[..n].copy_from_slice(&st[..n]); }
        mem_capture(t, &mut (*core::ptr::addr_of_mut!(SV_MEM))[nl]);
        (*core::ptr::addr_of_mut!(SV_CAP_TLO))[nl] = t;
        nl += 1;
    });
    mem_tag_refs(nv, nl);
    let level = level_print(nv) as u32;
    let used = if slot == 0 { SV_USED.load(SeqCst) } else { SV_USED.load(SeqCst) + 1 };
    let h = &mut *core::ptr::addr_of_mut!(SV_HEAD);
    *h = HEAD0;
    h.magic = MAGIC; h.ver = VERSION; h.level = level; h.diff = SV_DIFF.load(SeqCst) as u32; h.used = used as u32;
    h.slot = slot as u32; h.ck_size = core::mem::size_of::<Ck>() as u32;
    h.live_size = core::mem::size_of::<[Live; MAX_LIVE]>() as u32; h.nl = nl as u32;
    let doors = &mut *core::ptr::addr_of_mut!(SV_DOORS);
    h.spare[0] = door_capture(nv, doors) as u32; h.spare[1] = core::mem::size_of::<[Door; MAX_DOORS]>() as u32;
    let witems = &mut *core::ptr::addr_of_mut!(SV_ITEMS);
    h.spare[2] = witems_capture(nv, witems) as u32; h.spare[3] = core::mem::size_of::<[WItem; MAX_WITEMS]>() as u32;
    let scene = &mut *core::ptr::addr_of_mut!(SV_SCENE);
    h.spare[4] = scene_capture(nv, scene) as u32;
    let tail = &mut *core::ptr::addr_of_mut!(SV_TAIL);
    *tail = Tail { time: script_time(), nmem: nl as u32, mem_size: core::mem::size_of::<Mem>() as u32, spare: [0; 8] };
    let mems = &mut *core::ptr::addr_of_mut!(SV_MEM);
    let lt = k32(b"GetLocalTime");
    if lt != 0 { let lt: FnLocalTime = core::mem::transmute(lt); lt(&mut h.time); }
    let mut path = [0u8; 300];
    if sv_path(&mut path, level, slot, b"sav", true) == 0 { return false; }
    let written = file_io(&path, true, &[(h as *mut Head as *mut u8, core::mem::size_of::<Head>()),
        (ck as *mut Ck as *mut u8, core::mem::size_of::<Ck>()), (live.as_mut_ptr() as *mut u8, core::mem::size_of::<[Live; MAX_LIVE]>()),
        (doors.as_mut_ptr() as *mut u8, core::mem::size_of::<[Door; MAX_DOORS]>()),
        (witems.as_mut_ptr() as *mut u8, core::mem::size_of::<[WItem; MAX_WITEMS]>()),
        (scene.as_mut_ptr() as *mut u8, core::mem::size_of::<[SceneVal; MAX_SCENE]>()),
        (tail as *mut Tail as *mut u8, core::mem::size_of::<Tail>()), (mems.as_mut_ptr() as *mut u8, core::mem::size_of::<[Mem; MAX_LIVE]>())]);
    if !written { return false; }
    if sv_path(&mut path, level, slot, b"bmp", false) != 0 { bmp_write(&path); }
    SV_USED.store(used, SeqCst);
    SV_DBG.fetch_add(1, SeqCst);
    true
}

/// Read `slot` of this mission and start loading it (the checkpoint route). true = started.
unsafe fn sv_load(hwnd: usize, slot: usize) -> bool { sv_load_as(hwnd, slot, false) }
/// `dead`: 47 is already dead (a respawn from the death screen) - the restart starts without ending him again.
unsafe fn sv_load_as(hwnd: usize, slot: usize, dead: bool) -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let level = level_print(nv) as u32;
    let mut path = [0u8; 300];
    if sv_path(&mut path, level, slot, b"sav", false) == 0 { SV_ERR.store(2, SeqCst); return false; }
    let h = &mut *core::ptr::addr_of_mut!(SV_HEAD);
    let ck = &mut *core::ptr::addr_of_mut!(SV_CK);
    let live = &mut *core::ptr::addr_of_mut!(SV_LIVE);
    *h = HEAD0;
    if !file_io(&path, false, &[(h as *mut Head as *mut u8, core::mem::size_of::<Head>())]) || !head_ok(h, level) { SV_ERR.store(3 | (level as usize & !0xff), SeqCst); return false; }
    let doors = &mut *core::ptr::addr_of_mut!(SV_DOORS);
    let witems = &mut *core::ptr::addr_of_mut!(SV_ITEMS);
    let scene = &mut *core::ptr::addr_of_mut!(SV_SCENE);
    if !file_io(&path, false, &[(h as *mut Head as *mut u8, core::mem::size_of::<Head>()),
        (ck as *mut Ck as *mut u8, core::mem::size_of::<Ck>()), (live.as_mut_ptr() as *mut u8, core::mem::size_of::<[Live; MAX_LIVE]>()),
        (doors.as_mut_ptr() as *mut u8, core::mem::size_of::<[Door; MAX_DOORS]>()),
        (witems.as_mut_ptr() as *mut u8, core::mem::size_of::<[WItem; MAX_WITEMS]>()),
        (scene.as_mut_ptr() as *mut u8, core::mem::size_of::<[SceneVal; MAX_SCENE]>())]) { SV_ERR.store(4, SeqCst); return false; }
    let tail = &mut *core::ptr::addr_of_mut!(SV_TAIL);
    let mems = &mut *core::ptr::addr_of_mut!(SV_MEM);
    *tail = Tail { time: -1.0, nmem: 0, mem_size: 0, spare: [0; 8] };
    for m in mems.iter_mut() { m.n = 0; }
    if h.ver >= 6 {
        // the same file again, through the tail (file_io reads the parts in order)
        let ok6 = file_io(&path, false, &[(h as *mut Head as *mut u8, core::mem::size_of::<Head>()),
            (ck as *mut Ck as *mut u8, core::mem::size_of::<Ck>()), (live.as_mut_ptr() as *mut u8, core::mem::size_of::<[Live; MAX_LIVE]>()),
            (doors.as_mut_ptr() as *mut u8, core::mem::size_of::<[Door; MAX_DOORS]>()),
            (witems.as_mut_ptr() as *mut u8, core::mem::size_of::<[WItem; MAX_WITEMS]>()),
            (scene.as_mut_ptr() as *mut u8, core::mem::size_of::<[SceneVal; MAX_SCENE]>()),
            (tail as *mut Tail as *mut u8, core::mem::size_of::<Tail>()), (mems.as_mut_ptr() as *mut u8, core::mem::size_of::<[Mem; MAX_LIVE]>())]);
        if !ok6 || tail.mem_size as usize != core::mem::size_of::<Mem>() || tail.nmem as usize > MAX_LIVE {
            *tail = Tail { time: -1.0, nmem: 0, mem_size: 0, spare: [0; 8] }; for m in mems.iter_mut() { m.n = 0; }
        }
    }
    if !ck.valid || ck.n > MAX_DEAD || (ck.ni != usize::MAX && ck.ni > MAX_ITEMS) { SV_ERR.store(5, SeqCst); return false; }
    // the slot becomes the in-memory checkpoint (a later respawn goes back here); c47_checkpoint.bin is not touched
    core::ptr::copy_nonoverlapping(ck as *const Ck, core::ptr::addr_of_mut!(CK), 1);
    CK_LEVEL.store(level as usize, SeqCst);
    SV_LOAD_USED.store(h.used as usize, SeqCst);
    SV_LOADING.store(1, SeqCst); SV_LOAD_AT.store(now().wrapping_add(15_000) as usize, SeqCst);
    if !ck_start(hwnd, !dead) { SV_LOADING.store(0, SeqCst); SV_ERR.store(6 | (RS_STATE.load(SeqCst) << 4), SeqCst); return false; }
    true
}

/// After the checkpoint replay: the living characters where they stood.
unsafe fn sv_place_living() {
    let nv = match &NAV { Some(n) => n, None => return };
    let h = &*core::ptr::addr_of!(SV_HEAD);
    let live = &*core::ptr::addr_of!(SV_LIVE);
    let nl = (h.nl as usize).min(MAX_LIVE);
    let vt = rl(nv, VT_TLO);
    let mut placed = 0usize;
    let tail = &*core::ptr::addr_of!(SV_TAIL);
    let mems = &*core::ptr::addr_of!(SV_MEM);
    SV_MEM_DBG.store(0, SeqCst); SV_MEM_SKIP.store(0, SeqCst);
    chr_list(nv);
    let cur = &mut *core::ptr::addr_of_mut!(SV_CAP_TLO);
    for j in 0..nl { cur[j] = 0; }
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0x900) { return; }
        let nm = group_name(t);
        if let Some(j) = (0..nl).find(|&j| cur[j] == 0 && same_name(nm, &live[j].name)) { cur[j] = t; }
    });
    if tail.time >= 0.0 && SV_TIME_ON.load(SeqCst) != 0 && time_hook() { SV_TOFS = tail.time - engine_time(); }   // the scripts' clock as at the save
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 0 { return; }
        let nm = group_name(t);
        if let Some(i) = (0..nl).find(|&i| same_name(nm, &live[i].name)) {
            place(t, &live[i].mtx, &live[i].pos); placed += 1;
            // members back (floats, refs to characters), then the alertness mapped as before (restore_state);
            // ini ExactStates (default on): the exact saved state instead, with the members it runs on
            let mem = i < tail.nmem as usize && SV_MEM_ON.load(SeqCst) != 0 && mem_restore(t, &mems[i]);
            let done = if mem && SV_EXACT.load(SeqCst) != 0 { exact_state(t, &live[i].state) } else { restore_state(t, &live[i].state) };
            if done { SV_STATES.fetch_add(1, SeqCst); }
        }
    });
    door_restore(nv, &*core::ptr::addr_of!(SV_DOORS), (h.spare[0] as usize).min(MAX_DOORS));
    witems_restore(nv, &*core::ptr::addr_of!(SV_ITEMS), (h.spare[2] as usize).min(MAX_WITEMS));
    SC_BASE_AT.store(0, SeqCst); scene_baseline();                // this copy of the level before the saved values
    scene_restore(nv, &*core::ptr::addr_of!(SV_SCENE), (h.spare[4] as usize).min(MAX_SCENE));
    let used = SV_USED.load(SeqCst).max(SV_LOAD_USED.load(SeqCst));
    SV_USED.store(used, SeqCst);
    SV_DBG.store((SV_DBG.load(SeqCst) & !(0xff << 16)) + (1 << 8) | (placed.min(255) << 16), SeqCst);
    say(MSG_LOADED);
}

// ---------------------------------------------------------------- the screen
unsafe fn rows() -> usize { (can_save() as usize) + LIST_N }
/// The save behind row `r` (None = the "New save" row).
unsafe fn row_save(r: usize) -> Option<Head> {
    let cs = can_save() as usize;
    if r < cs { None } else { let i = r - cs; if i < LIST_N { Some((*core::ptr::addr_of!(LIST))[i]) } else { None } }
}
unsafe fn select(r: usize) {
    let n = rows();
    let r = if n == 0 { 0 } else { r.min(n - 1) };
    SV_SEL.store(r, SeqCst); SV_OP.store(0, SeqCst); SV_CONFIRM.store(0, SeqCst);
    let top = SV_TOP.load(SeqCst);
    if r < top { SV_TOP.store(r, SeqCst); } else if r >= top + ROWS { SV_TOP.store(r + 1 - ROWS, SeqCst); }
    match row_save(r) { Some(h) => bmp_read(h.level, h.slot as usize), None => {
        let v = &mut *core::ptr::addr_of_mut!(VIEW);
        if SV_SHOT_OK.load(SeqCst) != 0 { v.copy_from_slice(&*core::ptr::addr_of!(SHOT)); } else { v.fill(24); }
    } }
}
// The pause menu underneath also POLLS keys (system.dll's key query = GetAsyncKeyState): eating the window messages
// was not enough - Down + Enter on the screen picked the menu's own entries and once quit the game ("Execute Pop
// Scene", then "At Exit"; tests). While the screen is up system.dll's GetAsyncKeyState import answers "not pressed";
// after it closes, every key the screen uses stays "not pressed" until it is really let go. Installed at the first
// open (after the headless harness has put its own key stub there - this one wraps whatever is in the slot).
type FnGaks = unsafe extern "system" fn(i32) -> i16;
static mut GAKS_REAL: usize = 0;
static SV_HELD: AtomicUsize = AtomicUsize::new(0);           // bit per screen key held at close (KEYS index)
const SV_KEYS: [i32; 10] = [0x0D, 0x1B, 0x08, 0x25, 0x26, 0x27, 0x28, 0x21, 0x22, 0x75];
unsafe extern "system" fn sv_gaks(vk: i32) -> i16 {
    let real: FnGaks = core::mem::transmute(GAKS_REAL);
    if SV_UP.load(SeqCst) != 0 { return 0; }
    let held = SV_HELD.load(SeqCst);
    if held != 0 {
        let k = SV_KEY.load(SeqCst) as i32;
        if let Some(i) = SV_KEYS.iter().position(|&x| x == vk || (x == 0x75 && vk == k)) {
            if held & (1 << i) != 0 {
                let r = real(vk);
                if r as u16 & 0x8000 != 0 { return 0; }
                SV_HELD.fetch_and(!(1 << i), SeqCst);
                return r & 0x7ffe;                               // no "pressed since the last call" either
            }
        }
    }
    real(vk)
}
#[no_mangle]
pub extern "system" fn c47menu_sv_gaks() -> usize { unsafe { GAKS_REAL } }
unsafe fn gaks_install() {
    if GAKS_REAL != 0 { return; }
    let sys = module(b"system.dll");
    if sys.is_null() { return; }
    let slot = iat_slot(sys, b"user32.dll", b"GetAsyncKeyState");
    let vp = k32(b"VirtualProtect");
    if slot == 0 || vp == 0 { return; }
    let vp: FnVirtualProtect = core::mem::transmute(vp);
    let p = slot as *mut usize;
    if p.read() == sv_gaks as usize { return; }
    let mut old = 0u32;
    if vp(p as *mut u8, 4, 0x04, &mut old) == 0 { return; }
    GAKS_REAL = p.read();
    p.write(sv_gaks as usize);
    vp(p as *mut u8, 4, old, &mut old);
}
// While the screen is up the game is frozen with the engine's time scale (ZSysInterface +0x398d, the float
// FastForward uses; 1.0 = normal): a tiny step, not 0 (frame code divides by the step). Opening the game's own pause
// menu underneath (an Esc) did not work: no menu pointer ever came up in a mission and a second Esc then quit the
// game ("Execute Pop Scene", "At Exit"; tests 2026-12-01).
const FROZEN: f32 = 0.0001;
static SV_FROZE: AtomicUsize = AtomicUsize::new(0);
static SV_PREV_SCALE: AtomicUsize = AtomicUsize::new(0);     // f32 bits of the scale before the freeze
unsafe fn scale_ptr() -> Option<*mut f32> {
    let nv = (*core::ptr::addr_of!(NAV)).as_ref()?;
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3991) { return None; }
    Some((si + 0x398d) as *mut f32)
}
unsafe fn freeze(on: bool) {
    let f = match scale_ptr() { Some(f) => f, None => return };
    if on {
        ff_set(false);                                           // fast forward back to 1.0 first
        // any running scale is frozen: 1.0, or 0.1 in bullet time (Scroll Lock / BulletTimeKey) - on close the same
        // value goes back, so bullet time carries on afterwards (review 2026-12-01: only 1.0 was frozen)
        let cur = f.read_unaligned();
        if SV_FROZE.load(SeqCst) == 0 && cur != FROZEN && cur > 0.0 {
            SV_PREV_SCALE.store(cur.to_bits() as usize, SeqCst);
            f.write_unaligned(FROZEN); SV_FROZE.store(1, SeqCst);
        }
    } else if SV_FROZE.swap(0, SeqCst) != 0 && f.read_unaligned() == FROZEN {
        f.write_unaligned(f32::from_bits(SV_PREV_SCALE.load(SeqCst) as u32));
    }
}
/// For the controller source (input.rs): menu actions go to the screen while it is up.
pub(crate) fn sv_up() -> bool { SV_UP.load(SeqCst) != 0 }
unsafe fn open_screen() {
    let nv = match &NAV { Some(n) => n, None => return };
    gaks_install();
    freeze(true);
    sv_list(level_print(nv) as u32);
    SV_TOP.store(0, SeqCst);
    select(0);
    SV_HELD.store(0, SeqCst);
    SV_UP.store(1, SeqCst);
}
unsafe fn close_screen() {
    // every screen key counts as held: the game sees none of them until each is up again (a key the screen
    // never saw pressed is up at the first query and unblocked then)
    SV_HELD.store((1 << SV_KEYS.len()) - 1, SeqCst);
    SV_UP.store(0, SeqCst); SV_CONFIRM.store(0, SeqCst);
    freeze(false);
}

/// Input action while the screen is up (input.rs do_action; keyboard via sv_key). true = used (always, while up).
pub(crate) unsafe fn sv_action(h: usize, a: Action, repeat: bool) -> bool {
    if SV_UP.load(SeqCst) == 0 { return death_action(h, a, repeat); }
    let sel = SV_SEL.load(SeqCst);
    match a {
        Action::Up => { if sel > 0 { select(sel - 1); } }
        Action::Down => { select(sel + 1); }
        Action::PagePrev => { select(sel.saturating_sub(ROWS)); }
        Action::PageNext => { select(sel + ROWS); }
        Action::Left | Action::Right => {
            if row_save(sel).is_some() {
                let ow = can_save() && row_save(sel).map_or(false, |hd| hd.slot != 0 && hd.slot as usize != QUICK);
                let ops: &[usize] = if ow { &[0, 1, 2] } else { &[0, 2] };
                let cur = ops.iter().position(|&o| o == SV_OP.load(SeqCst)).unwrap_or(0);
                let next = if a == Action::Right { (cur + 1) % ops.len() } else { (cur + ops.len() - 1) % ops.len() };
                SV_OP.store(ops[next], SeqCst); SV_CONFIRM.store(0, SeqCst);
            }
        }
        Action::Back | Action::Menu => { if !repeat { close_screen(); } }
        Action::Accept => {
            if repeat { return true; }
            let nv = match &NAV { Some(n) => n, None => return true };
            match row_save(sel) {
                None => {
                    if rows() == 0 { return true; }
                    match free_slot(level_print(nv) as u32) {
                        None => say(MSG_FULL),
                        Some(slot) => {
                            if sv_save(slot) { say(MSG_SAVED); sv_list(level_print(nv) as u32); select(if can_save() { 1 } else { 0 }); }
                            else { say(MSG_FAILED); }
                        }
                    }
                }
                Some(hd) => {
                    let op = SV_OP.load(SeqCst);
                    if op == 0 {
                        close_screen();
                        SV_PEND.store(hd.slot as usize + 1, SeqCst); SV_PEND_AT.store(now() as usize, SeqCst);
                        SV_HWND.store(h, SeqCst);
                        say(MSG_LOADING);
                        return true;
                    }
                    let c = SV_CONFIRM.load(SeqCst);
                    if c == 0 || now().wrapping_sub(c as u32) > 3000 {
                        SV_CONFIRM.store(now() as usize | 1, SeqCst); say(if op == 1 { MSG_AGAIN_OW } else { MSG_AGAIN_DEL });
                        return true;
                    }
                    SV_CONFIRM.store(0, SeqCst);
                    if op == 1 {
                        if hd.slot != 0 && hd.slot as usize != QUICK && can_save() && sv_save(hd.slot as usize) { say(MSG_SAVED); } else { say(MSG_NONE_LEFT); }
                    } else {
                        let mut path = [0u8; 300];
                        let del = k32(b"DeleteFileA");
                        if del != 0 {
                            let del: FnDel = core::mem::transmute(del);
                            if sv_path(&mut path, hd.level, hd.slot as usize, b"sav", false) != 0 { del(path.as_ptr()); }
                            if sv_path(&mut path, hd.level, hd.slot as usize, b"bmp", false) != 0 { del(path.as_ptr()); }
                        }
                        say(MSG_DELETED);
                    }
                    sv_list(level_print(nv) as u32); select(sel);
                }
            }
        }
    }
    true
}
pub(crate) unsafe fn sv_end_action(_h: usize, _a: Action) -> bool { SV_UP.load(SeqCst) != 0 }

/// Window hook, early (game thread): the screen key, and every key while the screen is up. true = eaten.
pub(crate) unsafe fn sv_key(h: usize, msg: u32, wp: usize, lp: isize) -> bool {
    if SV_HWND.load(SeqCst) == 0 && h != 0 { SV_HWND.store(h, SeqCst); }          // the game window (scene baseline posts)
    if SV_ON.load(SeqCst) == 0 || CONSOLE.load(SeqCst) != 0 { return false; }
    let down = msg == 0x0100 || msg == 0x0104;
    let up = msg == 0x0101 || msg == 0x0105;
    if !down && !up { return false; }
    if up && SV_EAT_UP.load(SeqCst) == wp && wp != 0 { SV_EAT_UP.store(0, SeqCst); return true; }
    let key = SV_KEY.load(SeqCst);
    let repeat = lp & (1 << 30) != 0;
    if SV_UP.load(SeqCst) != 0 {
        if down && wp == key { if !repeat { close_screen(); SV_EAT_UP.store(wp, SeqCst); } return true; }
        let a = match wp { 0x26 => Some(Action::Up), 0x28 => Some(Action::Down), 0x25 => Some(Action::Left),
            0x27 => Some(Action::Right), 0x0D => Some(Action::Accept), 0x1B | 0x08 => Some(Action::Back),
            0x21 => Some(Action::PagePrev), 0x22 => Some(Action::PageNext), _ => None };
        if let Some(a) = a { if down { sv_action(h, a, repeat); if SV_UP.load(SeqCst) == 0 { SV_EAT_UP.store(wp, SeqCst); } } }
        return true;                                              // nothing reaches the menu underneath
    }
    // dead, the failed end held (death.rs): Backspace = give up (the game's own "mission failed")
    if down && !repeat && wp == 0x08 && DH_HELD.load(SeqCst) != 0 && respawns_left() > 0
        && match &NAV { Some(nv) => pointer(nv).is_none(), None => false } { dh_release(); return true; }
    // F5 / F9 (CheckpointSaveKey / CheckpointLoadKey): this system's quicksave slot - same file format, the full
    // restore; the old checkpoint-by-replay (checkpoint.rs ck_save / c47_checkpoint.bin) only runs with saves off
    let (qs, ql) = (CK_SAVE_KEY.load(SeqCst), CK_LOAD_KEY.load(SeqCst));
    if down && wp != 0 && (wp == qs || wp == ql) {
        let nv = match &NAV { Some(n) => n, None => return false };
        if pointer(nv).is_some() || laptop_up() { return false; }
        if repeat { return true; }
        if CK_PHASE.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 || SV_PEND.load(SeqCst) != 0 { return true; }
        let hr = hero(nv);
        if hr == 0 || !ok(hr, 0x3030) || ((hr + 0x3024) as *const i32).read_unaligned() <= 0 { return true; }   // dead: no F5 / F9
        SV_HWND.store(h, SeqCst);
        if wp == qs {
            if SV_DIFF.load(SeqCst) == 2 { say(MSG_PRO); }             // Professional: no saves, F5 does nothing
            else if !can_save() { say(MSG_NONE_LEFT); }                // a quicksave counts against Normal's 5
            else { SV_SHOT_NOW.store(3, SeqCst); }                     // thumbnail first (sv_swap), then WM_SV 7
        } else if slot_head(level_print(nv) as u32, QUICK).is_some() {
            SV_PEND.store(QUICK + 1, SeqCst); SV_PEND_AT.store(now() as usize, SeqCst); say(MSG_LOADING);
        } else { say(MSG_NO_QUICK); }
        return true;
    }
    if !down || wp != key || key == 0 { return false; }
    if repeat { return true; }
    let nv = match &NAV { Some(n) => n, None => return false };
    if laptop_up() || CK_PHASE.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 { return true; }
    if SV_DIFF.load(SeqCst) == 2 { say(MSG_PRO); return true; }
    let hr = hero(nv);
    if hr == 0 || !ok(hr, 0x3030) || ((hr + 0x3024) as *const i32).read_unaligned() <= 0 { return true; }
    SV_HWND.store(h, SeqCst);
    if pointer(nv).is_some() { open_screen(); }                    // over a menu: no fresh thumbnail
    else { SV_SHOT_NOW.store(2, SeqCst); }                         // in the mission: thumbnail first (sv_swap), then open
    true
}

/// Game thread: WM_SV.
pub(crate) unsafe fn sv_message(h: usize, wp: usize) {
    if wp & 0x100 != 0 {
        SV_ERR.store(0x80, SeqCst);
        if !sv_load(h, wp & 0xff) { say(MSG_FAILED); }
    } else if wp == 2 {
        // its item messages to 47 only in 47's own scene (checkpoint.rs hero_ids_ok): else the worker posts this
        // again in 400 ms, for up to ~25 s (then the load says it failed rather than end the game)
        let hr = match &NAV { Some(nv) => { let hr = hero(nv); if hr != 0 && !hero_ids_ok(nv, hr) { hr } else { 0 } }, None => 0 };
        if hr != 0 {
            let n = SV_DEFER.fetch_add(1, SeqCst) + 1;
            crate::checkpoint::CK_DEFER.fetch_add(1 << 16, SeqCst);
            if n < 60 { SV_LOADING.store(3, SeqCst); SV_LOAD_AT.store(now().wrapping_add(400) as usize, SeqCst); }
            else { SV_LOADING.store(0, SeqCst); SV_ERR.store(9, SeqCst); say(MSG_FAILED); }
            return;
        }
        SV_DEFER.store(0, SeqCst);
        SV_LOADING.store(0, SeqCst); sv_place_living();
    } else if wp == 3 {
        let nv = match &NAV { Some(n) => n, None => return };
        if SV_UP.load(SeqCst) == 0 && pointer(nv).is_none() && !laptop_up() && sv_save(0) { say(MSG_AUTO); }
    } else if wp == 4 {
        let _ = h;
        open_screen();
    } else if wp == 6 {
        scene_baseline();
    } else if wp == 7 {                                              // F5, the thumbnail taken
        let nv = match &NAV { Some(n) => n, None => return };
        if SV_UP.load(SeqCst) == 0 && pointer(nv).is_none() && !laptop_up() && can_save() {
            if sv_save(QUICK) { say(MSG_QUICK); } else { say(MSG_FAILED); }
        }
    }
}

// ---------------------------------------------------------------- respawn = load the newest save (owner 2026-12-01)
// Dead with the failed end held (death.rs): Enter / A loads the newest save of this mission and difficulty
// (manual, quick or autosave; the mission start if there is none) - Easy unlimited, Normal RespawnsNormal (5),
// Professional none. A respawn doesn't use up a save (the load keeps the larger of the two save counts) and the
// respawn count survives its own load / restart; a fresh start of the mission resets it. Backspace / B = give up.
// (respawn.rs's engine respawn - LevelControl's own "Continue" - stays off: its known bug, ini [Menu] Respawns=0.)
static SV_RESP_N: AtomicUsize = AtomicUsize::new(5);
static SV_RESP_USED: AtomicUsize = AtomicUsize::new(0);
static SV_KEEP: AtomicUsize = AtomicUsize::new(0);              // the next new 47 is a respawn's: keep the counts
static SV_DEATH_FOR: AtomicUsize = AtomicUsize::new(0);         // the hold the line below was made for
static SV_DEATH_SLOT: AtomicUsize = AtomicUsize::new(0);        // slot + 1 of the newest save (0 = none: mission start)
static SV_RESPAWNS: AtomicUsize = AtomicUsize::new(0);          // tests: respawns started | from a save << 8 | slot << 16
static mut SV_DEATH_TXT: [u8; 120] = [0; 120];
static mut SV_DEATH_PAD: [u8; 120] = [0; 120];                  // the same with the controller's buttons
#[no_mangle]
pub extern "system" fn c47menu_sv_respawns() -> usize { SV_RESPAWNS.load(SeqCst) | (SV_RESP_USED.load(SeqCst) & 0xff) << 24 }

/// Respawns left in this run of the mission (usize::MAX = unlimited).
fn respawns_left() -> usize {
    match SV_DIFF.load(SeqCst) { 0 => usize::MAX, 1 => SV_RESP_N.load(SeqCst).saturating_sub(SV_RESP_USED.load(SeqCst)), _ => 0 }
}

/// SwapBuffers (game thread): once per held failed end, find the newest save and make the death screen's line.
unsafe fn death_prepare() {
    let held = DH_HELD.load(SeqCst);
    if held == 0 { SV_DEATH_FOR.store(0, SeqCst); return; }
    if SV_DEATH_FOR.swap(held, SeqCst) == held { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    sv_list(level_print(nv) as u32);                             // newest first; the screen isn't up while dead
    let slot = if LIST_N > 0 { (*core::ptr::addr_of!(LIST))[0].slot as usize + 1 } else { 0 };
    SV_DEATH_SLOT.store(slot, SeqCst);
    // playtest 006: big outlined lines (overlay.rs ov_draw_prompt, '|' = next line); keys, then the controller's buttons
    let left = respawns_left();
    for pad in [false, true] {
        let (acc, back): (&[u8], &[u8]) = if pad { (b"A", b"B") } else { (b"Enter", b"Backspace") };
        let mut t = Txt::new();
        if SV_DIFF.load(SeqCst) == 2 { t.s(b"MISSION FAILED|").s(acc).s(b" = continue"); }
        else if left == 0 { t.s(b"NO RESPAWNS LEFT - MISSION FAILED|").s(acc).s(b" = continue"); }
        else {
            t.s(acc).s(b" = respawn at ").s(match slot { 0 => &b"the mission start"[..], 1 => b"the autosave", s if s == QUICK + 1 => b"the quicksave", _ => b"the latest save" });
            if left != usize::MAX { t.s(b" (").num(left, 1).s(b" left)"); }
            t.s(b"|").s(back).s(b" = give up");
        }
        let d = &mut *(if pad { core::ptr::addr_of_mut!(SV_DEATH_PAD) } else { core::ptr::addr_of_mut!(SV_DEATH_TXT) });
        d[..t.n].copy_from_slice(&t.b[..t.n]); d[t.n] = 0;
    }
}

/// death.rs dh_text: the line while a failed end waits (None = saves off).
pub(crate) unsafe fn sv_death_text() -> Option<&'static [u8]> {
    if SV_ON.load(SeqCst) == 0 || DH_HELD.load(SeqCst) == 0 || SV_DEATH_FOR.load(SeqCst) != DH_HELD.load(SeqCst) { return None; }
    let d = &*if PAD_USED.load(SeqCst) != 0 { core::ptr::addr_of!(SV_DEATH_PAD) } else { core::ptr::addr_of!(SV_DEATH_TXT) };
    let n = d.iter().position(|&c| c == 0).unwrap_or(0);
    if n == 0 { None } else { Some(&d[..n + 1]) }
}

/// Input while dead with the failed end held (screen down). true = used.
unsafe fn death_action(h: usize, a: Action, repeat: bool) -> bool {
    if repeat || SV_ON.load(SeqCst) == 0 || DH_HELD.load(SeqCst) == 0 || respawns_left() == 0 { return false; }
    if match &NAV { Some(nv) => pointer(nv).is_some(), None => true } { return false; }
    match a {
        Action::Back => { dh_release(); true }
        Action::Accept => sv_respawn(h),
        _ => false,
    }
}

/// Respawn: start loading the newest save (or restart the mission), then let the held end run - the restart presses
/// through the briefing laptop it brings up. false = nothing started (the plain release follows).
unsafe fn sv_respawn(h: usize) -> bool {
    if SV_DEATH_FOR.load(SeqCst) != DH_HELD.load(SeqCst) || RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 { return false; }
    let slot = SV_DEATH_SLOT.load(SeqCst);
    SV_HWND.store(h, SeqCst);
    let from_save = slot != 0 && sv_load_as(h, slot - 1, true);
    if !from_save {                                              // the mission start: the restart route, 47 already dead
        let t = now();
        RS_HWND.store(h, SeqCst); RS_AT.store(t.wrapping_add(2500) as usize, SeqCst);
        RS_UNTIL.store(t.wrapping_add(60_000) as usize, SeqCst); RS_STATE.store(1, SeqCst);
    }
    SV_KEEP.store(1, SeqCst);
    SV_RESP_USED.fetch_add(1, SeqCst);
    SV_RESPAWNS.store((SV_RESPAWNS.load(SeqCst) & 0xff).wrapping_add(1) & 0xff | (from_save as usize) << 8
        | (if from_save { slot - 1 } else { 0xff }) << 16, SeqCst);
    say(MSG_RESPAWN);
    dh_release();
    true
}

/// Worker, every tick.
pub(crate) unsafe fn sv_tick(t: u32) {
    if SV_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let post = match nv.post { Some(p) => p, None => return };
    let hw = SV_HWND.load(SeqCst);
    let pend = SV_PEND.load(SeqCst);
    if pend != 0 && hw != 0 {
        // the mission runs again (time back to normal) for a moment before 47 is ended for the restart
        if !menu_up_worker(t) && !laptop_up() {
            let since = SV_RUN_SINCE.load(SeqCst);
            if since == 0 { SV_RUN_SINCE.store(t as usize | 1, SeqCst); }
            else if t.wrapping_sub(since as u32) >= 600 { SV_PEND.store(0, SeqCst); SV_RUN_SINCE.store(0, SeqCst); post(hw, WM_SV, 0x100 | (pend - 1), 0); }
        } else { SV_RUN_SINCE.store(0, SeqCst); }
        if SV_PEND.load(SeqCst) != 0 && t.wrapping_sub(SV_PEND_AT.load(SeqCst) as u32) > 8000 {
            SV_PEND.store(0, SeqCst); SV_ERR.store(1, SeqCst); say(MSG_FAILED);
        }
    }
    match SV_LOADING.load(SeqCst) {
        1 => { if CK_PHASE.load(SeqCst) != 0 { SV_LOADING.store(2, SeqCst); SV_LOAD_AT.store(t.wrapping_add(60_000) as usize, SeqCst); }
               else if due(SV_LOAD_AT.load(SeqCst), t) { SV_LOADING.store(0, SeqCst); } }
        2 => { if CK_PHASE.load(SeqCst) == 0 { SV_LOADING.store(3, SeqCst); SV_LOAD_AT.store(t.wrapping_add(400) as usize, SeqCst); }
               else if due(SV_LOAD_AT.load(SeqCst), t) { SV_LOADING.store(0, SeqCst); SV_ERR.store(7, SeqCst); } }
        3 => { if due(SV_LOAD_AT.load(SeqCst), t) && hw != 0 { SV_LOADING.store(4, SeqCst); SV_LOAD_AT.store(t.wrapping_add(5_000) as usize, SeqCst); post(hw, WM_SV, 2, 0); } }
        4 => { if due(SV_LOAD_AT.load(SeqCst), t) { SV_LOADING.store(0, SeqCst); SV_ERR.store(8, SeqCst); } }
        _ => {}
    }
    // a new 47 that no load / respawn made = the mission started fresh: the save count starts again
    if t.wrapping_sub(SV_HERO_AT.load(SeqCst) as u32) >= 1000 {
        SV_HERO_AT.store(t as usize, SeqCst);
        let h = hero(nv);
        let old = SV_HERO.load(SeqCst);
        // a fresh start of the mission: the scene baseline once 47 has been in play a moment (a load takes its
        // own baseline just before it sets the saved values, sv_place_living)
        if h != old && h != 0 && SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && SV_PEND.load(SeqCst) == 0 {
            SC_BASE_AT.store(t.wrapping_add(2000) as usize | 1, SeqCst);
        }
        if h != SV_HERO.swap(h, SeqCst) && h != 0 {
            let keep = SV_KEEP.swap(0, SeqCst) != 0;                 // a respawn's 47 (its load or restart)
            if SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && SV_PEND.load(SeqCst) == 0 {
                if !keep { SV_USED.store(0, SeqCst); SV_RESP_USED.store(0, SeqCst); }
                time_reset();                                        // a fresh copy of the level: its own clock
                SV_AUTO_AT.store(t.wrapping_add(SV_AUTO_MS.load(SeqCst) as u32) as usize, SeqCst);
            }
        }
    }
    let ba = SC_BASE_AT.load(SeqCst);
    if ba != 0 && due(ba, t) && hw != 0 && !laptop_up() && !menu_up_worker(t) && SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 {
        SC_BASE_AT.store(0, SeqCst); post(hw, WM_SV, 6, 0);
    }
    let am = SV_AUTO_MS.load(SeqCst);
    if SV_DIFF.load(SeqCst) == 0 && am != 0 && hw != 0 && SV_HERO.load(SeqCst) != 0 && due(SV_AUTO_AT.load(SeqCst), t)
        && SV_UP.load(SeqCst) == 0 && SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0
        && !laptop_up() && !menu_up_worker(t) {
        SV_AUTO_AT.store(t.wrapping_add(am as u32) as usize, SeqCst);
        post(hw, WM_SV, 3, 0);
    }
}

// ---------------------------------------------------------------- drawing (SwapBuffers, game thread)
type FnReadPixels = unsafe extern "system" fn(i32, i32, i32, i32, u32, u32, *mut u8);
type FnDrawPixels = unsafe extern "system" fn(i32, i32, u32, u32, *const u8);
type FnRectf = unsafe extern "system" fn(f32, f32, f32, f32);
type FnBlend = unsafe extern "system" fn(u32, u32);
type FnGenTex = unsafe extern "system" fn(i32, *mut u32);
type FnBindTex = unsafe extern "system" fn(u32, u32);
type FnTexParam = unsafe extern "system" fn(u32, u32, i32);
type FnTexImage = unsafe extern "system" fn(u32, i32, i32, i32, i32, i32, u32, u32, *const u8);
type FnTexSub = unsafe extern "system" fn(u32, i32, i32, i32, i32, i32, u32, u32, *const u8);
struct Gx { read: FnReadPixels, read_buf: FnGl1, draw: FnDrawPixels, zoom: FnGl2f, rect: FnRectf, enable: FnGl1, blend: FnBlend,
    tex: Option<(FnGenTex, FnBindTex, FnTexParam, FnTexImage, FnTexSub, FnGl1, FnGl0, FnGl2f, FnGl2f)> }   // + begin, end, texcoord, vertex
static mut SV_TEX: u32 = 0;
static mut SV_TEX_CTX: usize = 0;
const TEX_W: usize = 512;                                   // power of two (GL 1.1) holding the TW x TH thumbnail
const TEX_H: usize = 256;
static mut GX: Option<Gx> = None;
static mut SV_CTX: usize = 0;
static mut SV_FH: i32 = 0;
static mut SV_FONT: usize = 0;
static mut SV_LISTS: u32 = 0;

unsafe fn gx() -> Option<&'static Gx> {
    if GX.is_none() {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return None; }
        let f = [export(gl, b"glReadPixels"), export(gl, b"glReadBuffer"), export(gl, b"glDrawPixels"),
                 export(gl, b"glPixelZoom"), export(gl, b"glRectf"), export(gl, b"glEnable"), export(gl, b"glBlendFunc")];
        if f.iter().any(|&a| a == 0) { return None; }
        let t = [export(gl, b"glGenTextures"), export(gl, b"glBindTexture"), export(gl, b"glTexParameteri"),
                 export(gl, b"glTexImage2D"), export(gl, b"glTexSubImage2D"), export(gl, b"glBegin"), export(gl, b"glEnd"),
                 export(gl, b"glTexCoord2f"), export(gl, b"glVertex2f")];
        let tex = if t.iter().any(|&a| a == 0) { None } else {
            Some((core::mem::transmute(t[0]), core::mem::transmute(t[1]), core::mem::transmute(t[2]), core::mem::transmute(t[3]),
                  core::mem::transmute(t[4]), core::mem::transmute(t[5]), core::mem::transmute(t[6]), core::mem::transmute(t[7]),
                  core::mem::transmute(t[8])))
        };
        GX = Some(Gx { read: core::mem::transmute(f[0]), read_buf: core::mem::transmute(f[1]), draw: core::mem::transmute(f[2]),
            zoom: core::mem::transmute(f[3]), rect: core::mem::transmute(f[4]), enable: core::mem::transmute(f[5]),
            blend: core::mem::transmute(f[6]), tex });
    }
    (*core::ptr::addr_of!(GX)).as_ref()
}

/// The back buffer (the frame about to be shown) sampled down into SHOT.
unsafe fn shoot(g: &Gl, x: &Gx, cw: i32, ch: i32, pending: bool) {
    let w = cw.min(8192);
    let s = if pending { &mut *core::ptr::addr_of_mut!(SHOT_NEW) } else { &mut *core::ptr::addr_of_mut!(SHOT) };
    let row = &mut *core::ptr::addr_of_mut!(ROW);
    (g.push_cattrib)(1);                                         // GL_CLIENT_PIXEL_STORE_BIT
    for (p, v) in [(0x0d05u32, 1i32), (0x0d02, 0), (0x0d03, 0), (0x0d04, 0)] { (g.pixel_store)(p, v); }   // PACK_*
    (g.push_attrib)(0x20);                                       // GL_PIXEL_MODE_BIT (the read buffer)
    (x.read_buf)(0x0405);                                        // GL_BACK
    // box filter (was one pixel per thumbnail pixel: "grainy", owner 2026-12-01): each thumbnail row = the average of
    // the source rows it covers (at most ROWS_MAX, the middle ones; one read per thumbnail row), each pixel = up to
    // 4 columns of its span
    let wu = w as usize;
    for ty in 0..TH {
        let (y0, y1) = ((ty as i32 * ch) / TH as i32, (((ty + 1) as i32 * ch) / TH as i32).max((ty as i32 * ch) / TH as i32 + 1));
        let span = (y1 - y0) as usize;
        let k = span.min(ROWS_MAX);
        let sy = y0 + ((span - k) / 2) as i32;
        (x.read)(0, sy, w, k as i32, 0x1907, 0x1401, row.as_mut_ptr());   // GL_RGB, GL_UNSIGNED_BYTE, PACK_ALIGNMENT 1
        for tx in 0..TW {
            let (x0, x1) = (tx * wu / TW, ((tx + 1) * wu / TW).max(tx * wu / TW + 1));
            let cspan = x1 - x0; let kc = cspan.min(4);
            let mut acc = [0u32; 3]; let mut n = 0u32;
            for r in 0..k {
                for c in 0..kc {
                    let o = 3 * (r * wu + x0 + (2 * c + 1) * cspan / (2 * kc));
                    acc[0] += row[o] as u32; acc[1] += row[o + 1] as u32; acc[2] += row[o + 2] as u32; n += 1;
                }
            }
            let d = 3 * (ty * TW + tx);
            for i in 0..3 { s[d + i] = ((acc[i] + n / 2) / n.max(1)) as u8; }
        }
    }
    (g.pop_attrib)();
    (g.pop_cattrib)();
    if pending { SV_PENDING.store(1, SeqCst); return; }
    SV_PENDING.store(0, SeqCst);
    SV_SHOT_OK.store(1, SeqCst);
    SV_SHOTS.fetch_add(1, SeqCst);
}

unsafe fn font(g: &Gl, hdc: usize, fh: i32) -> bool {
    let ctx = (g.get_ctx)();
    if ctx == 0 { return false; }
    if ctx == SV_CTX && fh == SV_FH && SV_LISTS != 0 { return true; }
    if SV_LISTS != 0 && ctx == SV_CTX { (g.delete_lists)(SV_LISTS, 96); }
    if SV_FONT != 0 { (g.delete_obj)(SV_FONT); }
    SV_FONT = (g.create_font)(-fh, 0, 0, 0, 600, 0, 0, 0, 0, 0, 0, 4, 0, b"Arial\0".as_ptr());
    SV_LISTS = (g.gen_lists)(96);
    SV_CTX = ctx; SV_FH = fh;
    if SV_FONT == 0 || SV_LISTS == 0 { SV_LISTS = 0; return false; }
    (g.push_cattrib)(1);
    for (p, v) in [(0x0cf5u32, 4i32), (0x0cf2, 0), (0x0cf3, 0), (0x0cf4, 0), (0x0cf1, 0), (0x0cf0, 0)] { (g.pixel_store)(p, v); }
    let old = (g.select)(hdc, SV_FONT);
    let made = (g.use_font)(hdc, 32, 96, SV_LISTS);
    (g.select)(hdc, old);
    (g.pop_cattrib)();
    if made == 0 { (g.delete_lists)(SV_LISTS, 96); SV_LISTS = 0; return false; }
    true
}

/// A short text line for the screen.
struct Txt { b: [u8; 120], n: usize }
impl Txt {
    fn new() -> Txt { Txt { b: [0; 120], n: 0 } }
    fn s(&mut self, x: &[u8]) -> &mut Txt { for &c in x { if c == 0 { break; } if self.n < 119 { self.b[self.n] = c; self.n += 1; } } self }
    fn num(&mut self, v: usize, width: usize) -> &mut Txt {
        let mut d = [0u8; 10]; let mut k = 0; let mut x = v;
        loop { d[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 || k == 10 { break; } }
        while k < width { d[k] = b'0'; k += 1; }
        while k > 0 { k -= 1; self.s(&[d[k]]); }
        self
    }
}
unsafe fn text(g: &Gl, x: f32, y: f32, t: &Txt, c: (f32, f32, f32)) {
    if t.n == 0 { return; }
    (g.color)(0.0, 0.0, 0.0, 1.0); (g.raster)(x + 1.0, y - 1.0); (g.call_lists)(t.n as i32, 0x1401, t.b.as_ptr());
    (g.color)(c.0, c.1, c.2, 1.0); (g.raster)(x, y); (g.call_lists)(t.n as i32, 0x1401, t.b.as_ptr());
}
fn time_txt(t: &mut Txt, tm: &[u16; 8]) {
    t.num(tm[0] as usize, 4).s(b"-").num(tm[1] as usize, 2).s(b"-").num(tm[3] as usize, 2).s(b"  ")
        .num(tm[4] as usize, 2).s(b":").num(tm[5] as usize, 2);
}

unsafe fn draw_screen(g: &Gl, x: &Gx, hdc: usize, cw: i32, ch: i32) {
    let fh = (ch / 28).max(12);
    if !font(g, hdc, fh) { return; }
    let (w, hh) = (cw as f32, ch as f32);
    let lh = fh as f32 * 1.6;
    (g.push_attrib)(0x000f_ffff);
    (g.push_cattrib)(1);
    for (p, v) in [(0x0cf5u32, 1i32), (0x0cf2, 0), (0x0cf3, 0), (0x0cf4, 0)] { (g.pixel_store)(p, v); }   // UNPACK_*
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, w as f64, 0.0, hh as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, cw, ch);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    (x.enable)(0x0be2); (x.blend)(0x0302, 0x0303);               // GL_BLEND, SRC_ALPHA / ONE_MINUS_SRC_ALPHA
    let (l, r, b, t) = (w * 0.06, w * 0.94, hh * 0.08, hh * 0.92);
    (g.color)(0.02, 0.02, 0.03, 0.88); (x.rect)(l, b, r, t);
    (g.color)(0.55, 0.08, 0.08, 1.0); (x.rect)(l, t - 3.0, r, t);
    (g.list_base)(SV_LISTS - 32);
    let white = (0.92, 0.92, 0.88); let grey = (0.6, 0.6, 0.58); let red = (0.95, 0.35, 0.3);
    let diff = SV_DIFF.load(SeqCst);
    let mut tt = Txt::new();
    tt.s(b"SAVE / LOAD    ");
    match diff {
        0 => { tt.s(b"Easy: unlimited saves + autosave"); }
        1 => { let left = NORMAL_SAVES.saturating_sub(SV_USED.load(SeqCst)); tt.s(b"Normal: ").num(left, 1).s(b" of 5 saves left in this mission"); }
        _ => { tt.s(b"Professional: no saves"); }
    }
    text(g, l + lh * 0.6, t - lh * 1.1, &tt, white);
    let n = rows();
    let (sel, top, op) = (SV_SEL.load(SeqCst), SV_TOP.load(SeqCst), SV_OP.load(SeqCst));
    let lx = l + lh * 0.6; let rx = w * 0.56;
    let mut y = t - lh * 2.6;
    if n == 0 { let mut e = Txt::new(); e.s(b"No saves in this mission yet"); text(g, lx, y, &e, grey); }
    for r in top..(top + ROWS).min(n) {
        if r == sel { (g.color)(0.55, 0.08, 0.08, 0.6); (x.rect)(lx - lh * 0.3, y - lh * 0.35, rx - lh * 0.4, y + lh * 0.75); }
        let mut tx = Txt::new();
        match row_save(r) {
            None => { tx.s(b"+ New save"); }
            Some(hd) => {
                if hd.slot == 0 { tx.s(b"Autosave   "); } else if hd.slot as usize == QUICK { tx.s(b"Quicksave   "); }
                else { tx.s(b"Save ").num(hd.slot as usize, 2).s(b"   "); }
                time_txt(&mut tx, &hd.time);
                if r == sel {
                    tx.s(match op { 0 => &b"     < Load >"[..], 1 => b"     < Overwrite >", _ => b"     < Delete >" });
                }
            }
        }
        text(g, lx, y, &tx, if r == sel { white } else { grey });
        y -= lh;
    }
    if top + ROWS < n { let mut m = Txt::new(); m.s(b"..."); text(g, lx, y, &m, grey); }
    // thumbnail of the picked row
    let zw = (r - rx - lh) / TW as f32;
    let (px, py) = (rx, t - lh * 2.0 - zw * TH as f32);
    (g.color)(1.0, 1.0, 1.0, 1.0);
    let view = core::ptr::addr_of!(VIEW) as *const u8;
    match &x.tex {
        // a texture, drawn with linear filtering (a pixel zoom repeats pixels: blocky when scaled up)
        Some((gen, bind, param, image, sub, begin, end, tc, vx)) => {
            let ctx = (g.get_ctx)();
            if SV_TEX == 0 || SV_TEX_CTX != ctx {
                let mut id = 0u32; gen(1, &mut id); SV_TEX = id; SV_TEX_CTX = ctx;
                bind(0x0de1, id);
                image(0x0de1, 0, 0x1907, TEX_W as i32, TEX_H as i32, 0, 0x1907, 0x1401, core::ptr::null());   // RGB, storage only
                for (p, v) in [(0x2801u32, 0x2601i32), (0x2800, 0x2601), (0x2802, 0x812f), (0x2803, 0x812f)] { param(0x0de1, p, v); }
            }
            bind(0x0de1, SV_TEX);
            for (p, v) in [(0x2801u32, 0x2601i32), (0x2800, 0x2601)] { param(0x0de1, p, v); }      // MIN / MAG: LINEAR
            sub(0x0de1, 0, 0, 0, TW as i32, TH as i32, 0x1907, 0x1401, view);
            (x.enable)(0x0de1);
            let (u, v) = (TW as f32 / TEX_W as f32, TH as f32 / TEX_H as f32);
            let (qw, qh) = (zw * TW as f32, zw * TH as f32);
            begin(7);                                            // GL_QUADS; row 0 = the bottom (GL order)
            tc(0.0, 0.0); vx(px, py); tc(u, 0.0); vx(px + qw, py); tc(u, v); vx(px + qw, py + qh); tc(0.0, v); vx(px, py + qh);
            end();
            (g.disable)(0x0de1);
        }
        None => {
            (g.raster)(px, py);
            (x.zoom)(zw, zw);
            (x.draw)(TW as i32, TH as i32, 0x1907, 0x1401, view);
            (x.zoom)(1.0, 1.0);
        }
    }
    let mut hint = Txt::new();
    hint.s(b"Up/Down pick   Left/Right: load, overwrite, delete   Enter: do it   Esc: back");
    text(g, lx, b + lh * 0.6, &hint, grey);
    let id = SV_MSG.load(SeqCst);
    if id != 0 && !due(SV_MSG_UNTIL.load(SeqCst), now()) {
        let mut m = Txt::new(); m.s(msg_text(id)); text(g, rx, py - lh * 1.2, &m, red);
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)();
    (g.pop_attrib)();
    SV_FRAMES.fetch_add(1, SeqCst);
}

/// overlay.rs SwapBuffers hook (not under the checkpoint curtain): thumbnails, the screen, its messages.
pub(crate) unsafe fn sv_swap(g: &Gl, hdc: usize) {
    if SV_ON.load(SeqCst) == 0 { return; }
    death_prepare();
    let x = match gx() { Some(x) => x, None => return };
    let mut rc = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut rc) == 0 || rc[2] < 64 || rc[3] < 48 { return; }
    let t = now();
    let want = SV_SHOT_NOW.load(SeqCst);
    if want != 0 {
        shoot(g, x, rc[2], rc[3], false);
        SV_SHOT_AT.store(t as usize, SeqCst); SV_SHOT_NOW.store(0, SeqCst);
        if want >= 2 { if let Some(nv) = &NAV { if let Some(p) = nv.post { p(SV_HWND.load(SeqCst), WM_SV, if want == 2 { 4 } else { 7 }, 0); } } }
    } else if SV_UP.load(SeqCst) == 0 && t.wrapping_sub(SV_SHOT_AT.load(SeqCst) as u32) >= SV_THUMB_MS.load(SeqCst) as u32 {
        SV_SHOT_AT.store(t as usize, SeqCst);
        let in_mission = SV_HERO.load(SeqCst) != 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0
            && SV_LOADING.load(SeqCst) == 0 && !laptop_up() && match &NAV { Some(nv) => pointer(nv).is_none(), None => false };
        if in_mission {
            if SV_PENDING.load(SeqCst) != 0 {                       // the last one was still in the mission: keep it
                *core::ptr::addr_of_mut!(SHOT) = *core::ptr::addr_of!(SHOT_NEW);
                SV_SHOT_OK.store(1, SeqCst); SV_SHOTS.fetch_add(1, SeqCst);
            }
            shoot(g, x, rc[2], rc[3], true);
        } else { SV_PENDING.store(0, SeqCst); }                     // a menu came up: that shot may show it
    }
    if SV_UP.load(SeqCst) != 0 { draw_screen(g, x, hdc, rc[2], rc[3]); return; }
    let id = SV_MSG.load(SeqCst);
    if id != 0 {
        if due(SV_MSG_UNTIL.load(SeqCst), t) { SV_MSG.store(0, SeqCst); } else { ov_draw(g, hdc, msg_text(id)); }
    }
}

// ---------------------------------------------------------------- script states (full save step 2: guard alertness)
// A character's script runs in gsc.dll's VM; its handle is the track-link object's +0xa43 and IS the VM object:
// +0xb9 = the current state's full name ("Guard.Guard", "Guard.Alert.HuntTarget", ...), +0x5d / +0x65 = the
// table of its script's states (record: +0 id = code offset, +8 name), and gsc 0xfc1c55e (thiscall(vm, id), ret 4)
// is the VM's switchState (it defers the switch itself if the VM is running). tools/scratch/gsc_state_probe.py.
// Member variables (iRefTarget, last shot / body positions) are an unnamed data block after compiling, so a state
// that needs them is not restored as is: a guard that was fighting or hunting 47 goes to Alert.Attacked (Guard.sdl:
// alert vis range, weapon drawn; attacks 47 at once if he sees him armed, else turns and looks round), one that was
// investigating (ApproachCrimeScene / DeadBody, HeardCreepySound, StandDown, ...) to Alert.StandDown (weapon out,
// tense for 5 s, then back to his routine), GuardAlert stays GuardAlert. Routine states are left alone: the fresh
// level starts every routine from its beginning, which is what a calm guard does anyway.
const GSC_PREF: usize = 0x0fbf_0000;
const GSC_SWITCH: usize = 0x0fc1_c55e;
static SV_STATES: AtomicUsize = AtomicUsize::new(0);            // states restored by loads (tests)
#[no_mangle]
pub extern "system" fn c47menu_sv_states() -> usize { SV_STATES.load(SeqCst) }

/// The character's current script state name (without the 0), if it has a script.
pub(crate) unsafe fn script_state(t: usize) -> Option<&'static [u8]> {
    let vm = u32at(t + 0xa43);
    if !ok(vm, 0xfa) { return None; }
    let s = u32at(vm + 0xb9);
    cstr_at(s, 96)
}
unsafe fn cstr_at(s: usize, max: usize) -> Option<&'static [u8]> {
    if !ok(s, 1) { return None; }
    let mut n = 0; while n < max && ok(s + n, 1) && *((s + n) as *const u8) != 0 { n += 1; }
    if n == 0 || n >= max { return None; }
    Some(core::slice::from_raw_parts(s as *const u8, n))
}
/// Switch the character's script to the state whose full name is `name` (exact) or ends with `name` (the one in
/// the class `prefer` if there are several). Game thread. true = switched.
pub(crate) unsafe fn set_state(t: usize, name: &[u8], exact: bool, prefer: &[u8]) -> bool {
    let vm = u32at(t + 0xa43);
    if !ok(vm, 0xfa) || name.is_empty() { return false; }
    let tab = u32at(vm + 0x5d); let n = u32at(vm + 0x65);
    if n == 0 || n > 512 || !ok(tab, 4 * n) { return false; }
    let mut id = None;
    for i in 0..n {
        let rec = u32at(tab + 4 * i);
        if !ok(rec, 12) { continue; }
        let nm = match cstr_at(u32at(rec + 8), 96) { Some(x) => x, None => continue };
        let hit = if exact { nm == name } else { nm.ends_with(name) };
        if hit && (id.is_none() || (!prefer.is_empty() && nm.starts_with(prefer))) { id = Some(u32at(rec)); }
    }
    let id = match id { Some(i) => i, None => return false };
    let gsc = module(b"gsc.dll");
    if gsc.is_null() { return false; }
    let f = rb(GSC_SWITCH, GSC_PREF, gsc as usize);
    if *(f as *const u8) != 0x55 { return false; }                    // push ebp: this gsc.dll's function
    let sw: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(f);
    sw(vm, id);
    true
}
/// After a load's placement: the saved state's alertness back (see above). true = a state was set.
unsafe fn restore_state(t: usize, saved: &[u8; 64]) -> bool {
    let n = saved.iter().position(|&c| c == 0).unwrap_or(64);
    let s = &saved[..n];
    if s.is_empty() { return false; }
    let has = |p: &[u8]| s.windows(p.len()).any(|w| w == p);
    let want: &[u8] = if has(b".AttackTarget") || s.ends_with(b".HuntTarget") || s.ends_with(b".SlowApproachAiming")
        || s.ends_with(b".PersueRunningSuspect") || s.ends_with(b".Alert.Attacked") { b".Alert.Attacked" }
        else if has(b".Alert.") { b".Alert.StandDown" }
        else if s.ends_with(b".GuardAlert") { b".GuardAlert" }
        else { return false };
    if let Some(cur) = script_state(t) { if cur.ends_with(want) { return true; } }
    let class = &s[..s.iter().position(|&c| c == b'.').unwrap_or(s.len())];
    set_state(t, want, false, class)
}
/// With the members back: the exact saved state (left alone if the script is in it already). true = in it.
unsafe fn exact_state(t: usize, saved: &[u8; 64]) -> bool {
    let n = saved.iter().position(|&c| c == 0).unwrap_or(64);
    let s = &saved[..n];
    if s.is_empty() { return false; }
    if script_state(t) == Some(s) { return true; }
    set_state(t, s, true, b"") || restore_state(t, saved)
}
/// Tests (game thread, e.g. headless game_thread_call): switch character `t` to the state named by the 0-terminated
/// string at `name` (exact full name). 1 = switched.
#[no_mangle]
pub extern "system" fn c47menu_sv_set_state(t: usize, name: usize) -> usize {
    unsafe { match cstr_at(name, 96) { Some(nm) => set_state(t, nm, true, b"") as usize, None => 0 } }
}

// ---------------------------------------------------------------- doors (full save step 3)
// Doors.cpp (HitmanDlc): a door is an object of one of three classes (vtables 0xfeb0320 / 0xfeb0370 / 0xfeb0450,
// message handler 0xfcc68e0 in slot 0x2c) hanging off its geometry - not in ZSysMem's object table, so they are
// found by scanning the game's private heap for those vtables (tools/scratch/door_probe.py: C1_2 has 3, C1_4 ~40).
// Fields: +0x7d status (0 / 1 = open / opening - what IsOpen reports, 2 / 3 = closing / closed), +0x1d locked,
// +0x81 key name, +0x91 its geometry (name +0x34, local position +8). Opening / closing = what the engine's own
// ForceOpen71 / ForceClose71 messages do: door vfunc 0x30 / 0x34 (thiscall, the opener: the door's geometry when no
// character asks). A door is told apart from its namesakes by name + local position, then by heap order.
const MAX_DOORS: usize = 128;
const DOOR_VTS: [usize; 3] = [0x0feb_0320, 0x0feb_0370, 0x0feb_0450];
#[repr(C)]
pub(crate) struct Door { name: [u8; 48], pos: [f32; 3], status: u32, locked: u32 }
static mut DOOR_FOUND: [usize; MAX_DOORS] = [0; MAX_DOORS];
static mut SCAN: [u32; 0x4000] = [0; 0x4000];                     // 64 KB read buffer
static SV_DOOR_DBG: AtomicUsize = AtomicUsize::new(0);            // tests: found | opened << 8 | closed << 16 | locks set << 24
#[repr(C)]
struct Mbi { base: usize, alloc_base: usize, alloc_prot: u32, size: usize, state: u32, prot: u32, kind: u32 }
type FnVQ = unsafe extern "system" fn(usize, *mut Mbi, usize) -> usize;
type FnRPM = unsafe extern "system" fn(isize, usize, *mut u8, usize, *mut usize) -> i32;
#[no_mangle]
pub extern "system" fn c47menu_sv_doors() -> usize { SV_DOOR_DBG.load(SeqCst) }

/// The level's doors, in heap order, into DOOR_FOUND. Game thread. Returns how many.
unsafe fn doors_scan(nv: &Nav) -> usize {
    let (vq, rpm) = (k32(b"VirtualQuery"), k32(b"ReadProcessMemory"));
    if vq == 0 || rpm == 0 { return 0; }
    let vq: FnVQ = core::mem::transmute(vq); let rpm: FnRPM = core::mem::transmute(rpm);
    let vts = [rb(DOOR_VTS[0], PREF_BASE, nv.dlc) as u32, rb(DOOR_VTS[1], PREF_BASE, nv.dlc) as u32, rb(DOOR_VTS[2], PREF_BASE, nv.dlc) as u32];
    let found = &mut *core::ptr::addr_of_mut!(DOOR_FOUND);
    let buf = &mut *core::ptr::addr_of_mut!(SCAN);
    let mut n = 0usize;
    let mut a = 0x10000usize;
    let mut m = Mbi { base: 0, alloc_base: 0, alloc_prot: 0, size: 0, state: 0, prot: 0, kind: 0 };
    while a < 0x7fff_0000 && n < MAX_DOORS {
        if vq(a, &mut m, core::mem::size_of::<Mbi>()) == 0 { break; }
        let (base, size) = (m.base, m.size);
        if size == 0 { break; }
        // committed, private, read-write (where the engine's heaps live; not images, not our own statics)
        if m.state == 0x1000 && m.kind == 0x20000 && m.prot == 0x04 {
            let mut off = 0usize;
            while off < size && n < MAX_DOORS {
                let len = (size - off).min(0x10000);
                let mut got = 0usize;
                if rpm(-1, base + off, buf.as_mut_ptr() as *mut u8, len, &mut got) != 0 {
                    for i in 0..got / 4 {
                        let v = buf[i];
                        if v != vts[0] && v != vts[1] && v != vts[2] { continue; }
                        let d = base + off + 4 * i;
                        if !ok(d, 0x95) || u32at(d + 0x7d) > 3 { continue; }
                        let geo = u32at(d + 0x91);
                        if !ok(geo, 0x38) || cstr_at(u32at(geo + 0x34), 48).is_none() { continue; }
                        if n < MAX_DOORS { found[n] = d; n += 1; }
                    }
                }
                off += len;
            }
        }
        a = base + size;
    }
    n
}
unsafe fn door_key(d: usize) -> ([u8; 48], [f32; 3]) {
    let geo = u32at(d + 0x91);
    let mut name = [0u8; 48];
    if let Some(nm) = cstr_at(u32at(geo + 0x34), 48) { let k = nm.len().min(47); name[..k].copy_from_slice(&nm[..k]); }
    (name, [f32at(geo + 8), f32at(geo + 12), f32at(geo + 16)])
}
/// Save: every door's key, status and lock. Returns how many.
unsafe fn door_capture(nv: &Nav, out: &mut [Door; MAX_DOORS]) -> usize {
    let n = doors_scan(nv);
    let found = &*core::ptr::addr_of!(DOOR_FOUND);
    for i in 0..n {
        let d = found[i]; let (name, pos) = door_key(d);
        out[i] = Door { name, pos, status: u32at(d + 0x7d) as u32, locked: *((d + 0x1d) as *const u8) as u32 };
    }
    n
}
/// Load (after the replay, game thread): each saved door open / closed and locked as it was.
unsafe fn door_restore(nv: &Nav, saved: &[Door; MAX_DOORS], ns: usize) {
    let n = doors_scan(nv);
    let found = &*core::ptr::addr_of!(DOOR_FOUND);
    let mut used = [false; MAX_DOORS];
    let (mut opened, mut closed, mut locks) = (0usize, 0usize, 0usize);
    for i in 0..n {
        let d = found[i]; let (name, pos) = door_key(d);
        let near = |a: &[f32; 3], b: &[f32; 3]| (0..3).all(|k| (a[k] - b[k]).abs() < 1.0);
        let j = match (0..ns).find(|&j| !used[j] && saved[j].name == name && near(&saved[j].pos, &pos)) { Some(j) => j, None => continue };
        used[j] = true;
        let sd = &saved[j];
        let open_now = u32at(d + 0x7d) <= 1; let open_then = sd.status <= 1;
        let geo = u32at(d + 0x91);
        if open_then != open_now {
            let f: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(d) + if open_then { 0x30 } else { 0x34 }));
            f(d, geo);
            if open_then { opened += 1; } else { closed += 1; }
        }
        let lk = (sd.locked != 0) as u8;
        if *((d + 0x1d) as *const u8) != lk { *((d + 0x1d) as *mut u8) = lk; locks += 1; }
    }
    SV_DOOR_DBG.store(n.min(255) | opened.min(255) << 8 | closed.min(255) << 16 | locks.min(255) << 24, SeqCst);
}
/// Tests: scan now; the door at index i (heap order): its address (0 = none).
#[no_mangle]
pub extern "system" fn c47menu_sv_door(i: usize) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        let n = doors_scan(nv);
        if i < n { (*core::ptr::addr_of!(DOOR_FOUND))[i] } else { 0 }
    }
}

// ---------------------------------------------------------------- world items (full save step 4)
// An item lying in the level is an 'Item' wrapper (class 0xfec78fc) parented (+0x44) to a level group; one in 47's
// inventory hangs under ROOT, one in a character's hand under that character (tools/scratch/world_items_probe.py).
// The engine moves items between world and 47 at once with his own messages (scratch/item_msg_probe.py):
// MSG_PICKUPITEM / MSG_DROPITEM via hero vfunc 0x268(id, &params, 0), params = the engine's named-parameter block
// (ctor 0xfe80250, int param 0xfe80610(name, value), dtor 0xfe803f0) with rItem = the wrapper's ref - what CUI's
// drop does. A save lists the world items (template name, parent, local + world position). After a load's replay
// (game thread, with the living): items where they were stay; for a saved item that is missing, 47 takes an
// unmatched current one of its kind (e.g. a dead guard's gun that fell where the replay killed him) or gets the
// template, and drops it; a current item nothing saved matches (47 had picked it up before the save) is picked up
// and taken out of his inventory again (his inventory is the saved one already).
// KNOWN LIMIT: a dropped item lands at 47's feet (where the load put him), not at its saved spot. Its position
// belongs to its physics: writing +8 (falling or at rest), the item's own setter vfunc 0x160 and dropping while 47
// stands at the spot (a drop takes ~3 s and needs 47 idle; tried 2026-12-01, test_saves_items) did not move it.
const MAX_WITEMS: usize = 96;
const VT_ITEM: usize = 0x0fec_78fc;
const PB_NEW: usize = 0x0fe8_0250;
const PB_INT: usize = 0x0fe8_0610;
const PB_FREE: usize = 0x0fe8_03f0;
const WI_NEAR: f32 = 100.0;                                        // cm: "the same item where it was"
#[repr(C)]
pub(crate) struct WItem { tmpl: [u8; 48], parent: [u8; 48], local: [f32; 3], world: [f32; 3] }
static SV_WI_DBG: AtomicUsize = AtomicUsize::new(0);              // tests: kept | moved << 8 | made << 16 | taken << 24
#[no_mangle]
pub extern "system" fn c47menu_sv_items() -> usize { SV_WI_DBG.load(SeqCst) }

/// Is `par` a level group (not ROOT, not 47, not a character)?
unsafe fn level_parent(nv: &Nav, par: usize, hero_grp: usize) -> bool {
    if !ok(par, 0x38) || par == hero_grp { return false; }
    let nm = match cstr_at(u32at(par + 0x34), 48) { Some(n) => n, None => return false };
    if nm == b"ROOT" || nm == b"Hero" { return false; }
    let vt = rl(nv, VT_TLO); let mut ch = false;
    for_objects(nv, &mut |t| { if !ch && u32at(t) == vt && ok(t, 0x48) && u32at(t + 0x44) == par { ch = true; } });
    !ch
}
/// The level's world items: (wrapper, template name, parent) into `out`. Returns how many.
unsafe fn witems_now(nv: &Nav, out: &mut [(usize, usize, usize); MAX_WITEMS]) -> usize {
    let grp = items_group(nv);
    if grp == 0 { return 0; }
    let vt = rl(nv, VT_ITEM);
    let h = hero(nv); let hg = if ok(h, 0x48) { u32at(h + 0x44) } else { 0 };
    let mut cand = [(0usize, 0usize); MAX_WITEMS]; let mut nc = 0;
    for_objects(nv, &mut |w| {
        if nc >= MAX_WITEMS || u32at(w) != vt || !ok(w, 0x74) { return; }
        let par = u32at(w + 0x44);
        if ok(par, 0x38) { cand[nc] = (w, par); nc += 1; }
    });
    let mut n = 0;
    for &(w, par) in cand[..nc].iter() {
        if !level_parent(nv, par, hg) { continue; }
        let t = template_of(grp, w);
        let tn = obj_name(t);
        if !ok(tn, 1) { continue; }
        out[n] = (w, tn, par); n += 1;
    }
    n
}
unsafe fn copy_name(dst: &mut [u8; 48], src: usize) {
    *dst = [0; 48];
    if let Some(s) = cstr_at(src, 48) { let k = s.len().min(47); dst[..k].copy_from_slice(&s[..k]); }
}
unsafe fn pos3(a: usize) -> [f32; 3] { [f32at(a), f32at(a + 4), f32at(a + 8)] }
fn dist(a: &[f32; 3], b: &[f32; 3]) -> f32 { let (x, y, z) = (a[0] - b[0], a[1] - b[1], a[2] - b[2]); libm_sqrt(x * x + y * y + z * z) }
fn libm_sqrt(v: f32) -> f32 { if v <= 0.0 { return 0.0; } let mut x = v; for _ in 0..20 { x = 0.5 * (x + v / x); } x }
unsafe fn witems_capture(nv: &Nav, out: &mut [WItem; MAX_WITEMS]) -> usize {
    let mut now = [(0usize, 0usize, 0usize); MAX_WITEMS];
    let n = witems_now(nv, &mut now);
    for i in 0..n {
        let (w, tn, par) = now[i];
        let it = &mut out[i];
        copy_name(&mut it.tmpl, tn); copy_name(&mut it.parent, u32at(par + 0x34));
        it.local = pos3(w + 8);
        let pp = pos3(par + 8); it.world = [pp[0] + it.local[0], pp[1] + it.local[1], pp[2] + it.local[2]];
    }
    n
}
/// hero vfunc 0x268(msg, &{rItem = r}, 0) - MSG_PICKUPITEM / MSG_DROPITEM.
unsafe fn hero_item_msg(nv: &Nav, h: usize, msg: &[u8], r: usize) -> bool {
    let id = msg_id(nv, msg);
    if id == 0 || r == 0 { return false; }
    let mut pb = [0u32; 64];
    let new: unsafe extern "thiscall" fn(*mut u32) = core::mem::transmute(rl(nv, PB_NEW));
    let set: unsafe extern "thiscall" fn(*mut u32, *const u8, usize) = core::mem::transmute(rl(nv, PB_INT));
    let free: unsafe extern "thiscall" fn(*mut u32) = core::mem::transmute(rl(nv, PB_FREE));
    new(pb.as_mut_ptr());
    set(pb.as_mut_ptr(), b"rItem\0".as_ptr(), r);
    let f: unsafe extern "thiscall" fn(usize, usize, *mut u32, usize) = core::mem::transmute(u32at(u32at(h) + 0x268));
    f(h, id, pb.as_mut_ptr(), 0);
    free(pb.as_mut_ptr());
    true
}
/// Put wrapper `w` at the saved world spot (local position under its current parent).
unsafe fn witems_restore(nv: &Nav, saved: &[WItem; MAX_WITEMS], ns: usize) {
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3030) { return; }
    let grp = items_group(nv);
    if grp == 0 { return; }
    let mut now = [(0usize, 0usize, 0usize); MAX_WITEMS];
    let n = witems_now(nv, &mut now);
    let name_is = |p: usize, b: &[u8; 48]| same_name(p, b);
    let wpos = |w: usize, par: usize| { let l = pos3(w + 8); let pp = pos3(par + 8); [pp[0] + l[0], pp[1] + l[1], pp[2] + l[2]] };
    let mut cur_used = [false; MAX_WITEMS]; let mut sav_done = [false; MAX_WITEMS];
    let (mut kept, mut moved, mut made, mut taken) = (0usize, 0usize, 0usize, 0usize);
    // 1. the same item where it was
    for j in 0..ns {
        if let Some(i) = (0..n).find(|&i| !cur_used[i] && name_is(now[i].1, &saved[j].tmpl) && dist(&wpos(now[i].0, now[i].2), &saved[j].world) < WI_NEAR) {
            cur_used[i] = true; sav_done[j] = true; kept += 1;
        }
    }
    // 2. a missing one: 47 takes an unmatched one of its kind (or gets the template) and drops it - it lands at his
    //    feet, where the load put him, not at its saved spot (see the note above)
    let add = msg_id(nv, b"MSG_ADDITEMTOINVENTORY\0");
    let find: unsafe extern "thiscall" fn(usize, *const u8, usize) -> usize = core::mem::transmute(u32at(u32at(grp) + 0x3fc));
    for j in 0..ns {
        if sav_done[j] { continue; }
        if let Some(i) = (0..n).find(|&i| !cur_used[i] && name_is(now[i].1, &saved[j].tmpl)) {
            cur_used[i] = true;
            let w = now[i].0;
            if !ok(w - 4, 4) || !hero_item_msg(nv, h, b"MSG_PICKUPITEM\0", u32at(w - 4)) { continue; }
            moved += 1;
        } else {
            let t = find(grp, saved[j].tmpl.as_ptr(), 0);
            if !ok(t - 4, 8) || add == 0 { continue; }
            send_hero(h, add, u32at(t - 4));
            made += 1;
        }
        // the wrapper to drop: 47's last item of that template
        let mut ws = [0usize; 64];
        let k = inventory(nv, h, &mut ws);
        let w = match (0..k).rev().find(|&i| name_is(obj_name(template_of(grp, ws[i])), &saved[j].tmpl)) { Some(i) => ws[i], None => continue };
        if !ok(w - 4, 4) { continue; }
        ds_expect(w, saved[j].world);                              // drop_spot.rs: it lands at the saved spot
        hero_item_msg(nv, h, b"MSG_DROPITEM\0", u32at(w - 4));
    }
    // 3. a current one nothing saved matches: 47 had picked it up - pick it up and take it out of his inventory
    let rm = msg_id(nv, b"MSG_REMOVEITEMFROMINVENTORY\0");
    for i in 0..n {
        if cur_used[i] { continue; }
        let (w, tn) = (now[i].0, now[i].1);
        if !ok(w - 4, 4) { continue; }
        let mut tname = [0u8; 48]; copy_name(&mut tname, tn);
        if !hero_item_msg(nv, h, b"MSG_PICKUPITEM\0", u32at(w - 4)) { continue; }
        // now he has one more of it than saved: take out the last one of that template (by its inventory wrapper)
        let mut ws = [0usize; 64];
        let k = inventory(nv, h, &mut ws);
        if let Some(x) = (0..k).rev().find(|&x| same_name(obj_name(template_of(grp, ws[x])), &tname)) {
            if ok(ws[x] - 4, 4) { send_hero(h, rm, u32at(ws[x] - 4)); }
        }
        taken += 1;
    }
    SV_WI_DBG.store(kept.min(255) | moved.min(255) << 8 | made.min(255) << 16 | taken.min(255) << 24, SeqCst);
}

// ---------------------------------------------------------------- scene values (full save step 5: mission state)
// The scripts' Com.Set/GetSceneInt / Float live in EngineData's scene store ([ZSysInterface+0x59] vfunc 0x30): a
// list at +4 (vfunc 0x3c(&iter) = begin, 0x44(&iter) = next entry, iter[0] == 0 = past the end; EngineData 0xff882b0)
// of entries [name length, type, size, name, value]. Types (EngineData at its preferred base): 0xff97b48 = int,
// 0xff97b5c = float, 0xff97b84 / 0xff97c74 = object refs, 0xff97b70 = double (camera settings). Setters as gsc's
// COM uses them: store vfunc 0x68(name, int, 2), 0x64(name, float, 3). Some "ints" hold engine pointers (e.g.
// lPoolRefTab), so a save keeps only the values that changed since this copy of the level started (a baseline is
// taken on the game thread whenever a new 47 appears) - what the mission scripts set (objectives, alarms, RR_*).
// tools/scratch/scene_store_probe.py (C1_4: 169 entries at the start).
const MAX_SCENE: usize = 128;
const MAX_BASE: usize = 512;
const ED_PREF: usize = 0x0ff6_0000;
const TY_INT: usize = 0x0ff9_7b48;
const TY_FLOAT: usize = 0x0ff9_7b5c;
#[repr(C)]
pub(crate) struct SceneVal { name: [u8; 48], kind: u32, val: u32 }   // kind 1 int, 2 float
static mut SC_BASE: [SceneVal; MAX_BASE] = [const { SceneVal { name: [0; 48], kind: 0, val: 0 } }; MAX_BASE];
static SC_BASE_N: AtomicUsize = AtomicUsize::new(0);
static SC_BASE_AT: AtomicUsize = AtomicUsize::new(0);
static SV_SC_DBG: AtomicUsize = AtomicUsize::new(0);              // tests: baseline n | saved << 12 | set << 24
#[no_mangle]
pub extern "system" fn c47menu_sv_scene() -> usize { SV_SC_DBG.load(SeqCst) }

pub(crate) unsafe fn scene_store(nv: &Nav) -> usize {
    let mgr = msg_mgr(nv);
    if mgr == 0 { return 0; }
    let f: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x30));
    let st = f(mgr);
    if ok(st, 8) { st } else { 0 }
}
/// Every int / float entry of the scene store: f(name, kind, value bits).
pub(crate) unsafe fn scene_walk(nv: &Nav, f: &mut dyn FnMut(&[u8], u32, u32)) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let lst = u32at(st + 4);
    if !ok(lst, 4) { return; }
    let ed = module(b"enginedata.dll");
    if ed.is_null() { return; }
    let (ti, tf) = (rb(TY_INT, ED_PREF, ed as usize), rb(TY_FLOAT, ED_PREF, ed as usize));
    let begin: unsafe extern "thiscall" fn(usize, *mut u32) = core::mem::transmute(u32at(u32at(lst) + 0x3c));
    let next: unsafe extern "thiscall" fn(usize, *mut u32) -> usize = core::mem::transmute(u32at(u32at(lst) + 0x44));
    let mut it = [0u32; 4];
    begin(lst, it.as_mut_ptr());
    for _ in 0..4096 {
        let e = next(lst, it.as_mut_ptr());
        if it[0] == 0 || !ok(e, 16) { break; }
        let (nl, ty, sz) = (u32at(e), u32at(e + 4), u32at(e + 8));
        if sz != 4 || nl < 2 || nl > 47 || (ty != ti && ty != tf) || !ok(e + 12, nl + 4) { continue; }
        let name = core::slice::from_raw_parts((e + 12) as *const u8, nl - 1);
        let v = u32at(e + 12 + nl) as u32;
        f(name, if ty == ti { 1 } else { 2 }, v);
    }
}
fn name48(n: &[u8]) -> [u8; 48] { let mut a = [0u8; 48]; let k = n.len().min(47); a[..k].copy_from_slice(&n[..k]); a }
/// WM_SV 6 (game thread): this copy of the level's starting scene values.
unsafe fn scene_baseline() {
    let nv = match &NAV { Some(n) => n, None => return };
    let base = &mut *core::ptr::addr_of_mut!(SC_BASE);
    let mut n = 0usize;
    scene_walk(nv, &mut |name, kind, v| { if n < MAX_BASE { base[n] = SceneVal { name: name48(name), kind, val: v }; n += 1; } });
    SC_BASE_N.store(n, SeqCst);
    SV_SC_DBG.store(n.min(0xfff), SeqCst);
}
/// Save: the values that differ from the baseline (or are new). Returns how many.
unsafe fn scene_capture(nv: &Nav, out: &mut [SceneVal; MAX_SCENE]) -> usize {
    let base = &*core::ptr::addr_of!(SC_BASE);
    let nb = SC_BASE_N.load(SeqCst).min(MAX_BASE);
    let mut n = 0usize;
    scene_walk(nv, &mut |name, kind, v| {
        if n >= MAX_SCENE { return; }
        let nm = name48(name);
        let same = (0..nb).any(|i| base[i].name == nm && base[i].kind == kind && base[i].val == v);
        if !same { out[n] = SceneVal { name: nm, kind, val: v }; n += 1; }
    });
    SV_SC_DBG.store((SV_SC_DBG.load(SeqCst) & 0xfff) | n.min(0xfff) << 12, SeqCst);
    n
}
/// Load (after the replay, game thread): the saved values back through the store's own setters.
unsafe fn scene_restore(nv: &Nav, saved: &[SceneVal; MAX_SCENE], n: usize) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, u32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    let set_f: unsafe extern "thiscall" fn(usize, *const u8, f32, u32) = core::mem::transmute(u32at(u32at(st) + 0x64));
    let mut k = 0usize;
    for sv in saved[..n].iter() {
        if sv.name[0] == 0 { continue; }
        if sv.kind == 1 { set_i(st, sv.name.as_ptr(), sv.val, 2); k += 1; }
        else if sv.kind == 2 { set_f(st, sv.name.as_ptr(), f32::from_bits(sv.val), 3); k += 1; }
    }
    SV_SC_DBG.store((SV_SC_DBG.load(SeqCst) & 0xff_ffff) | k.min(0xff) << 24, SeqCst);
}

// ---------------------------------------------------------------- script members + script time (full save, v6)
// A character's script member variables (iRefTarget, ShotInfo / DieInfo, tLastSuspectPos, timers, ...) are the gsc
// VM's data block: the buffer object at vm+0xdb (flag byte, begin +5, end +9 = vm+0xe0 / vm+0xe4), filled from the
// class's initial image (gsc 0xfc1c6e8); the interpreter addresses a member as block + operand (FUN_0fc16efe, ops
// 1 / 2 ...). String members are std::string objects inside it (16 bytes: ?, ptr, len, cap) whose offsets the VM
// lists at vm+0xc2 (array) / vm+0xca (count) - its destructor 0xfc1c769 frees them from there. Two fresh loads of
// C1_2 give the same bytes except the strings' heap pointers and a few other heap pointers
// (tools/scratch/gsc_members_probe.py), so refs (index | generation << 18, e.g. 0x00040470) are the same in a fresh
// copy of the level. A save keeps the block; a load writes back every word but the strings and anything that looks
// like a pointer (now or in the file), then switches the script to the exact saved state.
// Script time: System.GetTime (gsc 0xfbf6c50) = (float) the engine's double at [sysi+0x37c5]; a fresh level starts
// it again, so the times the scripts keep (members, scene floats) would lie in the future. GetTime is rerouted to
// add SV_TOFS = (script time at the save - engine time at the load); a fresh mission start sets it back to 0.
const MEM_MAX: usize = 2048;
#[repr(C)]
pub(crate) struct Mem { n: u32, b: [u8; MEM_MAX] }
#[repr(C)]
pub(crate) struct Tail { time: f64, nmem: u32, mem_size: u32, spare: [u32; 8] }
static mut SV_MEM: [Mem; MAX_LIVE] = [const { Mem { n: 0, b: [0; MEM_MAX] } }; MAX_LIVE];
static mut SV_TAIL: Tail = Tail { time: -1.0, nmem: 0, mem_size: 0, spare: [0; 8] };
static mut SV_TOFS: f64 = 0.0;
static SV_THOOK: AtomicUsize = AtomicUsize::new(0);
static SV_MEM_ON: AtomicUsize = AtomicUsize::new(1);               // ini [Saves] Members
static SV_TIME_ON: AtomicUsize = AtomicUsize::new(1);              // ini [Saves] TimeRebase
static SV_EXACT: AtomicUsize = AtomicUsize::new(1);                // ini [Saves] ExactStates              // 1 = GetTime rerouted
static SV_MEM_DBG: AtomicUsize = AtomicUsize::new(0);            // tests: characters restored | words written << 8 (/16)
static SV_MEM_SKIP: AtomicUsize = AtomicUsize::new(0);           // tests: words kept as they were (pointers)
const GSC_GETTIME: usize = 0x0fbf_6c50;
#[no_mangle]
pub extern "system" fn c47menu_sv_members() -> usize { SV_MEM_DBG.load(SeqCst) | (SV_MEM_SKIP.load(SeqCst) & 0xff) << 24 }
/// Tests: the script-time offset in ms (signed) | GetTime rerouted << 31.
#[no_mangle]
pub extern "system" fn c47menu_sv_tofs() -> usize { unsafe { ((SV_TOFS * 1000.0) as i32 as usize) & 0x7fff_ffff | SV_THOOK.load(SeqCst) << 31 } }

unsafe fn engine_time() -> f64 {
    let nv = match &NAV { Some(n) => n, None => return 0.0 };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37cd) { return 0.0; }
    ((si + 0x37c5) as *const f64).read_unaligned()
}
/// What the scripts' GetTime says now.
unsafe fn script_time() -> f64 { engine_time() + if SV_THOOK.load(SeqCst) != 0 { SV_TOFS } else { 0.0 } }
unsafe extern "C" fn sv_gettime() -> f32 { (engine_time() + SV_TOFS) as f32 }
/// Game thread: reroute gsc's GetTime native to sv_gettime (once). true = in place.
unsafe fn time_hook() -> bool {
    if SV_THOOK.load(SeqCst) != 0 { return true; }
    let gsc = module(b"gsc.dll");
    if gsc.is_null() { return false; }
    let f = rb(GSC_GETTIME, GSC_PREF, gsc as usize) as *mut u8;
    // push ebp; mov ebp,esp; push ecx; mov eax,[g_pSysInterface]: this gsc.dll's GetTime
    if !ok(f as usize, 8) || core::slice::from_raw_parts(f, 5) != [0x55, 0x8b, 0xec, 0x51, 0xa1] { return false; }
    let vp = k32(b"VirtualProtect");
    if vp == 0 { return false; }
    let rel = (sv_gettime as usize).wrapping_sub(f as usize + 5) as u32;
    let mut j = [0xe9u8, 0, 0, 0, 0]; j[1..].copy_from_slice(&rel.to_le_bytes());
    if !write(f, &j, core::mem::transmute(vp), k32(b"FlushInstructionCache")) { return false; }
    SV_THOOK.store(1, SeqCst);
    true
}
/// A fresh copy of the level from its start: script time = engine time again.
unsafe fn time_reset() { SV_TOFS = 0.0; }

/// The character's VM data block: (vm, begin, size).
unsafe fn mem_block(t: usize) -> Option<(usize, usize, usize)> {
    let vm = u32at(t + 0xa43);
    if !ok(vm, 0xe8) { return None; }
    let (b, e) = (u32at(vm + 0xe0), u32at(vm + 0xe4));
    if e <= b || e - b > MEM_MAX || (e - b) & 3 != 0 || !ok(b, e - b) { return None; }
    Some((vm, b, e - b))
}
unsafe fn mem_capture(t: usize, m: &mut Mem) {
    m.n = 0;
    if let Some((_, b, n)) = mem_block(t) { core::ptr::copy_nonoverlapping(b as *const u8, m.b.as_mut_ptr(), n); m.n = n as u32; }
}
// Refs to characters: an object's ref is generation << 18 | index, and a reload in the same process gives the
// objects new generations (a saved ref then names nothing - or something else). So a save replaces every member word
// that names a character with a tag - REF_TAG | kind << 16 | index into the save's character list (kind 0 its
// track-link object, 1 its group, 2 = 47) - a NaN pattern no script float has; a load turns it into the ref that
// character has now (found by name; its ref is the word before the object, checked with obj_of).
const REF_TAG: usize = 0x7fa0_0000;
static mut SV_CAP_TLO: [usize; MAX_LIVE] = [0; MAX_LIVE];          // save: the captured characters / load: them now
unsafe fn ref_of(nv: &Nav, o: usize) -> usize {
    if !ok(o.wrapping_sub(4), 8) { return 0; }
    let r = u32at(o - 4);
    if r != 0 && obj_of(nv, r) == o { r } else { 0 }
}
unsafe fn mem_tag_refs(nv: &Nav, nl: usize) {
    let tl = &*core::ptr::addr_of!(SV_CAP_TLO);
    let mems = &mut *core::ptr::addr_of_mut!(SV_MEM);
    let h = hero(nv);
    for i in 0..nl {
        let m = &mut mems[i];
        for k in 0..m.n as usize / 4 {
            let v = u32::from_le_bytes([m.b[4 * k], m.b[4 * k + 1], m.b[4 * k + 2], m.b[4 * k + 3]]) as usize;
            if v < 0x4_0000 || v >= 0x0400_0000 { continue; }
            let o = obj_of(nv, v);
            if o == 0 { continue; }
            let tag = if o == h { Some(2 << 16) }
                else if let Some(j) = (0..nl).find(|&j| tl[j] == o) { Some(j) }
                else if let Some(j) = (0..nl).find(|&j| u32at(tl[j] + 0x44) == o) { Some(1 << 16 | j) }
                else { None };
            if let Some(tg) = tag { m.b[4 * k..4 * k + 4].copy_from_slice(&((REF_TAG | tg) as u32).to_le_bytes()); }
        }
    }
}
/// A tag back to the ref the character has now (None = it isn't in the level now).
unsafe fn untag(v: usize) -> Option<usize> {
    let nv = (*core::ptr::addr_of!(NAV)).as_ref()?;
    let (kind, j) = ((v >> 16) & 0xf, v & 0xffff);
    let o = match kind {
        2 => hero(nv),
        0 | 1 => { if j >= MAX_LIVE { return None; } let t = (*core::ptr::addr_of!(SV_CAP_TLO))[j];
                   if t == 0 { return None; } if kind == 0 { t } else { u32at(t + 0x44) } }
        _ => return None,
    };
    let r = ref_of(nv, o);
    if r == 0 { None } else { Some(r) }
}
/// The characters' objects (track-link objects + their groups) of the level now - what a member ref may name.
static mut SV_CHR: [usize; 2 * MAX_LIVE + 2] = [0; 2 * MAX_LIVE + 2];
static mut SV_CHR_N: usize = 0;
unsafe fn chr_list(nv: &Nav) {
    let (vt, vp) = (rl(nv, VT_TLO), rl(nv, VT_PLAYER));
    let l = &mut *core::ptr::addr_of_mut!(SV_CHR); let mut n = 0;
    for_objects(nv, &mut |t| {
        if n + 2 > l.len() || (u32at(t) != vt && u32at(t) != vp) { return; }
        l[n] = t; n += 1;
        let g = u32at(t + 0x44); if ok(g, 0x40) { l[n] = g; n += 1; }
    });
    SV_CHR_N = n;
}
/// A value that is (or was, in an earlier run) an address: kept as the fresh level has it.
unsafe fn ptrish(v: usize) -> bool {
    if v < 0x0040_0000 || v >= 0x8000_0000 { return false; }            // refs, small ints, negative floats
    if ok(v, 4) { return true; }
    let f = f32::from_bits(v as u32).abs();
    !(f >= 1e-6 && f <= 1e7)                                          // 0x0f.. / 0x14.. heap: ~1e-26 as a float
}
/// Write the saved members back (not the strings, not pointers). true = done.
unsafe fn mem_restore(t: usize, m: &Mem) -> bool {
    let (vm, b, n) = match mem_block(t) { Some(x) => x, None => return false };
    if m.n as usize != n { return false; }                            // another class / script version
    let mut keep = [false; MEM_MAX / 4];
    let (sl, sn) = (u32at(vm + 0xc2), u32at(vm + 0xca));
    if sn > 0 && sn <= 256 && ok(sl, 4 * sn) {
        for i in 0..sn { let o = u32at(sl + 4 * i); for w in 0..4 { let k = o / 4 + w; if o & 3 == 0 && k < n / 4 { keep[k] = true; } } }
    }
    let (mut wr, mut sk) = (0usize, 0usize);
    for k in 0..n / 4 {
        if keep[k] { continue; }
        let p = (b + 4 * k) as *mut u32;
        let cur = p.read_unaligned() as usize;
        let sv = u32::from_le_bytes([m.b[4 * k], m.b[4 * k + 1], m.b[4 * k + 2], m.b[4 * k + 3]]) as usize;
        if cur == sv { continue; }
        // Only what is safe in a fresh copy of the level is written (tools/scratch/members_diff_probe.py):
        //   floats (positions, timers; 0 over a float) - and refs that name a CHARACTER there (iRefTarget & co).
        // Ints stay as the fresh level has them: some climb with time and differ per guard (+0xd4 / +0x410 / +0x2c4:
        // engine handles or sequence numbers), and refs to objects made during play (0x405bb -> 0x405bc) name
        // another object - or none - in the fresh level; copying either lost the game in test_saves (3 runs of 3).
        let fl = |v: usize| { let f = f32::from_bits(v as u32).abs(); f >= 1e-6 && f <= 1e7 };
        let chr = |v: usize| v >= 0x4_0000 && v < 0x0400_0000 && {
            let o = match &NAV { Some(nv) => obj_of(nv, v), None => 0 };
            o != 0 && (&*core::ptr::addr_of!(SV_CHR))[..SV_CHR_N].contains(&o)
        };
        let sv = if sv & 0xfff0_0000 == REF_TAG { match untag(sv) { Some(r) => r, None => { sk += 1; continue; } } } else { sv };
        if cur == sv { continue; }
        let good = (fl(sv) && (fl(cur) || cur == 0) && !ptrish(sv) && !ptrish(cur)) || (sv == 0 && fl(cur) && !ptrish(cur))
            || (chr(sv) && (cur == 0 || chr(cur))) || (sv == 0 && chr(cur));
        if !good { sk += 1; continue; }
        p.write_unaligned(sv as u32); wr += 1;
    }
    SV_MEM_DBG.fetch_add(1 + ((wr / 16).min(0xffff) << 8), SeqCst); SV_MEM_SKIP.fetch_add(sk, SeqCst);
    true
}
