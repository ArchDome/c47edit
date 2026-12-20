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
const BAND: usize = 64;                                     // source rows read per glReadPixels (was one call per thumbnail row: 216)
static mut ROW: [u8; BAND * 4 * 8192] = [0; BAND * 4 * 8192];   // BGRA rows
// playtest 006 "screenshots capture the pause menu": the menu check (menu.rs pointer) is cached for up to 300 ms in a
// mission, so a periodic shot could land on the first frames of the Esc menu. Periodic shots go to SHOT_NEW and become
// the thumbnail (SHOT) only if the next periodic check (ThumbEveryMs later) still finds the mission with no menu.
static mut SHOT_NEW: [u8; TW * TH * 3] = [0; TW * TH * 3];
static SV_PENDING: AtomicUsize = AtomicUsize::new(0);
static mut LIST: [Head; MAX_SLOTS] = [HEAD0; MAX_SLOTS];
static mut LIST_N: usize = 0;

// settings (worker, once)
pub(crate) static SV_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static SV_KEY: AtomicUsize = AtomicUsize::new(0x75);
/// The save / load screen key (keys_page.rs).
pub(crate) fn sv_bound_key() -> usize { SV_KEY.load(SeqCst) }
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
pub(crate) static SV_PEND: AtomicUsize = AtomicUsize::new(0);         // slot + 1: load once the pause menu has closed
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
pub(crate) fn sv_hwnd() -> usize { SV_HWND.load(SeqCst) }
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
static SV_MENU_ESC: AtomicUsize = AtomicUsize::new(0);           // this load's Escs at a stray Options screen
static SV_MENU_ESCS: AtomicUsize = AtomicUsize::new(0);
/// Tests: Escs a load pressed at a stray Options screen while it waited for 47's scene (sv_message).
#[no_mangle]
pub extern "system" fn c47menu_sv_menu_esc() -> usize { SV_MENU_ESCS.load(SeqCst) }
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
    SV_INTS.store((int(b"IntMembers\0", 1) != 0) as usize, SeqCst);
    CK_AUTO_BRIEF.store((int(b"AutoBriefing\0", 1) != 0) as usize, SeqCst);
    crate::restart::QL_ON.store((int(b"QuitLevelRestart\0", 1) != 0) as usize, SeqCst);   // restart.rs: the game's Shift+Esc restart
    crate::load_lock::LK_ON.store((int(b"InputLock\0", 1) != 0) as usize, SeqCst);   // load_lock.rs
    RG_ON.store((int(b"SavesRagdollPose\0", 1) != 0) as usize, SeqCst);   // ragdoll_pose.rs (on by default since saves-solid)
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
const MSG_QUICK: usize = 12; const MSG_NO_QUICK: usize = 13; const MSG_RESPAWN: usize = 14; const MSG_NOT_NOW: usize = 15;
const MSG_FALLING: usize = 16; const MSG_LOAD_NOT_YET: usize = 17; const MSG_ELEVATOR: usize = 18;
// MSG_LOADING / MSG_LOADED have no text (owner, 2026-12-15: "hide the text that displays save loaded and loading"):
// they are still set, so tests can read "a load started / is done" through c47menu_sv_msg, but nothing is drawn.
fn say(id: usize) { SV_MSG.store(id, SeqCst); SV_MSG_UNTIL.store(now().wrapping_add(2000) as usize, SeqCst); }
/// Tests: the last message shown (MSG_*) | times a key F5 / F9 was refused while busy << 8.
#[no_mangle]
pub extern "system" fn c47menu_sv_msg() -> usize { SV_MSG.load(SeqCst) & 0xff | (SV_KEY_BUSY.load(SeqCst) & 0xffff) << 8 }
static SV_KEY_BUSY: AtomicUsize = AtomicUsize::new(0);
fn msg_text(id: usize) -> &'static [u8] {
    match id {
        MSG_SAVED => b"Game saved\0", MSG_FULL => b"All save slots are full - overwrite or delete one\0",
        MSG_NONE_LEFT => b"No saves left in this mission\0", MSG_PRO => b"Professional: no saves\0",
        MSG_AGAIN_OW => b"Press again to overwrite this save\0",
        MSG_AGAIN_DEL => b"Press again to delete this save\0", MSG_DELETED => b"Save deleted\0",
        MSG_FAILED => b"That save could not be loaded\0", MSG_AUTO => b"Autosaved\0",
        MSG_QUICK => b"Quicksaved\0", MSG_NO_QUICK => b"No quicksave in this mission\0", MSG_RESPAWN => b"Respawning\0",
        MSG_NOT_NOW => b"Cannot save now\0", MSG_FALLING => b"Can't save while falling - try again on solid ground\0",
        MSG_LOAD_NOT_YET => b"Can't load yet - try again in a moment\0",
        MSG_ELEVATOR => b"Can't save while the elevator is moving\0",
        _ => b"\0",                                                 // MSG_LOADING, MSG_LOADED: nothing drawn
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

/// <game folder>\C47Saves\[<profile key>\] (+ m<level>_<slot>.<ext>); `mk` creates the folder(s). Returns the length.
/// Every save file (list, thumbnails, quicksave, autosave, respawn's newest save, delete) goes through here, so with
/// profiles on (profiles.rs) each profile has its own saves; profiles off or none picked yet = the flat folder.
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
    k = pf_append_dir(out, k, mk);     // profiles.rs: C47Saves\<profile key> (unchanged when profiles are off)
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
// Owner decision 2026-12-03 (saves-design-v2.md section 6): no saving during a dialog or a cut sequence. F5 / the
// screen's save show "Cannot save now" and save nothing, an autosave skips. A save then never holds a mid-dialog or
// mid-sequence state. Busy = any living character (47 too) whose script state is a dialog or a cut-sequence state.
static SV_BLOCKED: AtomicUsize = AtomicUsize::new(0);              // saves refused as busy (tests)
static SV_BLOCK_NOW: AtomicUsize = AtomicUsize::new(0);            // the last sv_save was refused as busy
#[no_mangle]
pub extern "system" fn c47menu_sv_blocked() -> usize { SV_BLOCKED.load(SeqCst) }
pub(crate) unsafe fn scene_busy(nv: &Nav) -> bool {
    let vt = rl(nv, VT_TLO);
    let mut busy = false;
    for_objects(nv, &mut |t| {
        if busy || u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 0 { return; }
        if let Some(s) = script_state(t) {
            let has = |p: &[u8]| s.windows(p.len()).any(|w| w == p);
            if has(b".WaitOnDialog") || has(b".WaitForDialog") { return; }          // C5_1's patients idle there for the whole mission: a passive wait, not a scene
            if has(b"Dialog") || has(b"CutSeq") || has(b"Cutscene") || has(b"CutScene") || has(b"sLeaveCar") { busy = true; }   // sLeaveCar: C1_2 passengers wait for the arrival sequence; a load there never ends it
        }
    });
    busy
}
// Owner 2026-12-09 ("edge cases a quick in-game action resolves: refuse the save and say why"): no save while 47 is
// falling. A save mid-fall over a pit put him back in the air on every load / respawn - dead each time (soak bug C's
// tail). The worker samples his height every tick (sv_fall_tick): falling = coming down faster than FALL_CMS on
// average over the last FALL_MS. Running down C1_4's Triad HQ stairs (test_saves_falling) peaks at 650 cm/s over
// 100 ms - his height snaps step by step - but stays near 450 over 250 ms; a free fall passes 600 / 250 ms ~0.75 s in,
// ~2.7 m down (a shorter drop is harmless to save: a load puts him back above the same floor),
// and it lasts until his height holds still (5 cm) for 200 ms - landed - or no fast drop came for 1.5 s (a moving
// floor's jitter never keeps saves off). A refused autosave tries again every second.
const FALL_CMS: f32 = 600.0;
const FALL_MS: u32 = 250;
static SV_FALLING: AtomicUsize = AtomicUsize::new(0);              // 1 = 47 is falling now (worker)
static SV_FALLS: AtomicUsize = AtomicUsize::new(0);                // saves refused for it (tests)
static mut FALL_Y: [(u32, f32); 128] = [(0, 0.0); 128];
static mut FALL_N: usize = 0;
static mut FALL_HERO: usize = 0;
static mut FALL_STILL_AT: u32 = 0;
static mut FALL_FAST_AT: u32 = 0;
/// Tests: 47 falling now (1) | saves refused for falling << 8.
#[no_mangle]
pub extern "system" fn c47menu_sv_falling() -> usize { SV_FALLING.load(SeqCst) | (SV_FALLS.load(SeqCst) & 0xffff) << 8 }
unsafe fn sv_fall_tick(nv: &Nav, wall: u32) {
    // game time (System.GetTime, sysinterface+0x37c5, ms): the drop speed as physics sees it. Wall time read a fall
    // as slow whenever frames took long (playtest 022 checks: the lockstep test game under more plugins - never flagged)
    let si = u32at(nv.sysi_var);
    let gt = if ok(si, 0x37d0) { ((si + 0x37c5) as *const f64).read_unaligned() } else { -1.0 };
    let t = if gt.is_finite() && gt > 0.0 { (gt * 1000.0) as u64 as u32 } else { wall };
    let h = SV_HERO.load(SeqCst);
    if h == 0 || !ok(h + 0x8e8, 12) || h != FALL_HERO { FALL_HERO = h; FALL_N = 0; SV_FALLING.store(0, SeqCst); return; }
    let y = f32at(h + 0x8ec);
    if !y.is_finite() { return; }
    let r = &mut *core::ptr::addr_of_mut!(FALL_Y);
    r[FALL_N % 128] = (t, y); FALL_N += 1;
    // the sample FALL_MS back
    let n = FALL_N.min(128);
    let mut back: Option<(u32, f32)> = None;
    for k in 1..n {
        let (tk, yk) = r[(FALL_N - 1 - k) % 128];
        if t.wrapping_sub(tk) >= FALL_MS { back = Some((tk, yk)); break; }
    }
    if let Some((tk, yk)) = back {
        let dt = t.wrapping_sub(tk).max(1) as f32 / 1000.0;
        if dt < 1.0 && (yk - y) / dt > FALL_CMS { SV_FALLING.store(1, SeqCst); FALL_STILL_AT = 0; FALL_FAST_AT = t; return; }
    }
    if SV_FALLING.load(SeqCst) != 0 {
        let prev = r[(FALL_N + 126) % 128].1;                        // the sample before this one
        if (prev - y).abs() > 5.0 || FALL_STILL_AT == 0 { FALL_STILL_AT = t | 1; }
        else if t.wrapping_sub(FALL_STILL_AT) >= 200 { SV_FALLING.store(0, SeqCst); FALL_STILL_AT = 0; }
        if t.wrapping_sub(FALL_FAST_AT) >= 1500 { SV_FALLING.store(0, SeqCst); FALL_STILL_AT = 0; }
    }
}
/// The message for a refused save: why, if known.
fn block_msg(other: usize) -> usize {
    match SV_BLOCK_NOW.load(SeqCst) { 0 => other, 2 => MSG_FALLING, 3 => MSG_ELEVATOR, _ => MSG_NOT_NOW }
}
unsafe fn sv_save(slot: usize) -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    // over the pause menu: the mission's own scene db (see SV_DB), not the menu scene's
    let db = SV_DB.load(SeqCst);
    let h = hero(nv);
    let over = db != 0 && h != 0 && h == SV_DB_HERO.load(SeqCst) && pointer(nv).is_some() && scene_db(nv) != db;
    if over { SV_DB_OVR.store(db, SeqCst); SV_DB_USED.fetch_add(1, SeqCst); }
    let r = sv_save_now(nv, slot);
    SV_DB_OVR.store(0, SeqCst);
    r
}
unsafe fn sv_save_now(nv: &Nav, slot: usize) -> bool {
    SV_BLOCK_NOW.store(0, SeqCst);
    if SV_FALLING.load(SeqCst) != 0 { SV_BLOCK_NOW.store(2, SeqCst); SV_FALLS.fetch_add(1, SeqCst); return false; }
    // elevator.rs (feature elevator_body_ride): no save while a car moves - a body or character saved mid-shaft is
    // restored in the shaft, the car at its stop
    if crate::elevator::el_moving() { SV_BLOCK_NOW.store(3, SeqCst); crate::elevator::el_refused(); return false; }
    if scene_busy(nv) { SV_BLOCK_NOW.store(1, SeqCst); SV_BLOCKED.fetch_add(1, SeqCst); return false; }
    let ck = &mut *core::ptr::addr_of_mut!(SV_CK);
    if !ck_capture(nv, ck) { SV_DBG.fetch_add(1 << 24, SeqCst); return false; }
    rg_capture(nv);                                               // ragdoll_pose.rs: resting bodies' particles (off: none)
    let live = &mut *core::ptr::addr_of_mut!(SV_LIVE);
    let mut nl = 0usize;
    let vt = rl(nv, VT_TLO);
    for_objects(nv, &mut |t| {
        if nl >= MAX_LIVE || u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 0 { return; }
        let nm = group_name(t); let par = u32at(t + 0x44);
        if !ok(nm, 1) || !ok(par, 0x20) || !has_skeleton(t) || same_name(nm, &HERO48) { return; }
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
    let extra = &mut *core::ptr::addr_of_mut!(SV_EXTRA);
    extra_capture(extra);
    tail.spare[0] = EXTRA_MAGIC; tail.spare[1] = core::mem::size_of::<Extra>() as u32;
    tail.spare[2] = lc_capture();
    tail.spare[5] = crate::checkpoint::held_capture(nv, ck);       // the item in 47's hand (playtest 019: a phantom Uzi)
    let rgs = &mut *core::ptr::addr_of_mut!(RG_SAVE);
    let with_rg = rgs.n != 0;
    if with_rg { tail.spare[3] = RG_MAGIC; tail.spare[4] = rg_size() as u32; }   // the poses follow Extra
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
        (tail as *mut Tail as *mut u8, core::mem::size_of::<Tail>()), (mems.as_mut_ptr() as *mut u8, core::mem::size_of::<[Mem; MAX_LIVE]>()),
        (extra as *mut Extra as *mut u8, core::mem::size_of::<Extra>()),
        (rgs as *mut Poses as *mut u8, if with_rg { rg_size() } else { 0 })]);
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
    let extra = &mut *core::ptr::addr_of_mut!(SV_EXTRA);
    *extra = EXTRA0;
    if tail.spare[0] == EXTRA_MAGIC && tail.spare[1] as usize == core::mem::size_of::<Extra>() {
        // blown outfits + sedated characters (after the members; a file without them = both lists empty)
        let okx = file_io(&path, false, &[(h as *mut Head as *mut u8, core::mem::size_of::<Head>()),
            (ck as *mut Ck as *mut u8, core::mem::size_of::<Ck>()), (live.as_mut_ptr() as *mut u8, core::mem::size_of::<[Live; MAX_LIVE]>()),
            (doors.as_mut_ptr() as *mut u8, core::mem::size_of::<[Door; MAX_DOORS]>()),
            (witems.as_mut_ptr() as *mut u8, core::mem::size_of::<[WItem; MAX_WITEMS]>()),
            (scene.as_mut_ptr() as *mut u8, core::mem::size_of::<[SceneVal; MAX_SCENE]>()),
            (tail as *mut Tail as *mut u8, core::mem::size_of::<Tail>()), (mems.as_mut_ptr() as *mut u8, core::mem::size_of::<[Mem; MAX_LIVE]>()),
            (extra as *mut Extra as *mut u8, core::mem::size_of::<Extra>())]);
        if !okx || extra.nblown as usize > XB || extra.nsed as usize > XS { *extra = EXTRA0; }
    }
    // ragdoll_pose.rs: the bodies' particles after Extra (a file without them, or the feature off: none)
    let rgl = &mut *core::ptr::addr_of_mut!(RG_LOAD);
    rgl.n = 0; RG_PENDING.store(0, SeqCst);
    if RG_ON.load(SeqCst) != 0 && tail.spare[0] == EXTRA_MAGIC && tail.spare[3] == RG_MAGIC && tail.spare[4] as usize == rg_size() {
        let okr = file_io(&path, false, &[(h as *mut Head as *mut u8, core::mem::size_of::<Head>()),
            (ck as *mut Ck as *mut u8, core::mem::size_of::<Ck>()), (live.as_mut_ptr() as *mut u8, core::mem::size_of::<[Live; MAX_LIVE]>()),
            (doors.as_mut_ptr() as *mut u8, core::mem::size_of::<[Door; MAX_DOORS]>()),
            (witems.as_mut_ptr() as *mut u8, core::mem::size_of::<[WItem; MAX_WITEMS]>()),
            (scene.as_mut_ptr() as *mut u8, core::mem::size_of::<[SceneVal; MAX_SCENE]>()),
            (tail as *mut Tail as *mut u8, core::mem::size_of::<Tail>()), (mems.as_mut_ptr() as *mut u8, core::mem::size_of::<[Mem; MAX_LIVE]>()),
            (extra as *mut Extra as *mut u8, core::mem::size_of::<Extra>()), (rgl as *mut Poses as *mut u8, rg_size())]);
        if okr && rgl.n as usize <= MAX_DEAD { RG_PENDING.store(1, SeqCst); } else { rgl.n = 0; }
    }
    if !ck.valid || ck.n > MAX_DEAD || (ck.ni != usize::MAX && ck.ni > MAX_ITEMS) { SV_ERR.store(5, SeqCst); return false; }
    // the slot becomes the in-memory checkpoint (a later respawn goes back here); c47_checkpoint.bin is not touched
    core::ptr::copy_nonoverlapping(ck as *const Ck, core::ptr::addr_of_mut!(CK), 1);
    CK_LEVEL.store(level as usize, SeqCst);
    SV_LOAD_USED.store(h.used as usize, SeqCst);
    SV_LOADING.store(1, SeqCst); SV_LOAD_AT.store(now().wrapping_add(15_000) as usize, SeqCst);
    LC_OLD.store(LC_PTR.load(SeqCst), SeqCst); LC_FRESH.store(0, SeqCst);
    if !(if !dead && crate::checkpoint::ck_soft_ok() { crate::checkpoint::ck_soft_start(hwnd) } else { ck_start(hwnd, !dead) }) { SV_LOADING.store(0, SeqCst); SV_ERR.store(6 | (RS_STATE.load(SeqCst) << 4), SeqCst); return false; }
    ls_show();                                                    // loadscreen.rs: the curtain until the restore is done (sv_tick)
    true
}

/// After the checkpoint replay: the living characters where they stood.
/// A character that has its skeleton block (`[t+0x1f6]`, read by the IK matrix update HitmanDlc FUN_0fdb4b30). C1_4
/// has a track-link object "Hero" (not 47) without one: a load moved it (vfunc 0x5a0), the next IK update read
/// through the null block and the game ended - every load in C1_4 (playtest 007: "loading after killing Lei Ling
/// crashed"). Such objects are neither saved nor placed.
const HERO48: [u8; 48] = { let mut b = [0u8; 48]; b[0] = b'H'; b[1] = b'e'; b[2] = b'r'; b[3] = b'o'; b };
pub(crate) unsafe fn has_skeleton(t: usize) -> bool { ok(u32at(t + 0x1f6), 0x20) }
pub(crate) static SV_NOSKEL: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_sv_noskel() -> usize { SV_NOSKEL.load(SeqCst) }
/// Tests (bisecting a load): steps sv_place_living / the replay leave out - 1 place the living, 2 their states +
/// members, 4 doors, 8 world items, 16 scene values, 32 the replay's 47 place + kills + items, 64 ammo + bodies,
/// 128 47's items only, 256 47's placement only.
pub(crate) static SV_SKIP: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_sv_skip(mask: usize) -> usize { SV_SKIP.swap(mask, SeqCst) }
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
    SC_BASE_AT.store(0, SeqCst); scene_baseline();                // this copy of the level, before the states / saved values touch it
    let sk = SV_SKIP.load(SeqCst);
    chr_list(nv);
    (*core::ptr::addr_of_mut!(PW_END)).iter_mut().for_each(|e| *e = [0.0; 5]);
    (*core::ptr::addr_of_mut!(PW_WHY)).iter_mut().for_each(|e| *e = 0);
    (*core::ptr::addr_of_mut!(PW_VERD)).iter_mut().for_each(|e| *e = 0);
    let cur = &mut *core::ptr::addr_of_mut!(SV_CAP_TLO);
    for j in 0..nl { cur[j] = 0; }
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0x900) { return; }
        let nm = group_name(t);
        if let Some(j) = (0..nl).find(|&j| cur[j] == 0 && same_name(nm, &live[j].name)) { cur[j] = t; }
    });
    if tail.time >= 0.0 && SV_TIME_ON.load(SeqCst) != 0 && time_hook() { SV_TOFS = tail.time - engine_time(); }   // the scripts' clock as at the save
    extra_restore(&*core::ptr::addr_of!(SV_EXTRA));
    // the sedated names are back now: a sleeper the replay already laid in SleepForEver goes to RRSedated (checkpoint.rs)
    for_objects(nv, &mut |t| {
        if u32at(t) == vt && ok(t, 0x900) && *((t + 0x76e) as *const u8) != 0 { crate::checkpoint::sleeper_state(t); }
    });
    lc_restore(tail.spare[2]);
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 0 { return; }
        let nm = group_name(t);
        if let Some(i) = (0..nl).find(|&i| same_name(nm, &live[i].name)) {
            if !has_skeleton(t) { SV_NOSKEL.fetch_add(1, SeqCst); return; }
            if i < MAX_LIVE { (*core::ptr::addr_of_mut!(PW_DELTA))[i] = d3(&own_pos(t), &live[i].pos); }   // how far the load moves him: a post's guard stays (sweep: not a walker)
            pw_fresh(t, i);                                   // the walk the fresh level's script waits on, before the placement cancels it
            if sk & 1 == 0 { place(t, &live[i].mtx, &live[i].pos); } placed += 1;
            if sk & 2 != 0 { return; }
            // members back (floats, refs to characters), then the alertness mapped as before (restore_state);
            // ini ExactStates (default on): the exact saved state instead, with the members it runs on
            let mem = i < tail.nmem as usize && SV_MEM_ON.load(SeqCst) != 0 && mem_restore(t, &mems[i]);
            // playtest 007 (C1_4): the exact state ran only when the members came back too - Lei Ling's block didn't
            // (over MEM_MAX then), so she got the old alert-only mapping = nothing, and the Madam / Lei chain started
            // over. Now the exact state (through the entry-replay guard) whatever the members did.
            if !mem { SV_MEM_FAIL.fetch_add(1, SeqCst); }
            let done = if SV_EXACT.load(SeqCst) != 0 { exact_state(t, &guard_state(&live[i].state)) } else { restore_state(t, &live[i].state) };
            if done { SV_STATES.fetch_add(1, SeqCst); }
        }
    });
    if sk & 4 == 0 { door_restore(nv, &*core::ptr::addr_of!(SV_DOORS), (h.spare[0] as usize).min(MAX_DOORS)); }
    if sk & 8 == 0 { witems_restore(nv, &*core::ptr::addr_of!(SV_ITEMS), (h.spare[2] as usize).min(MAX_WITEMS)); }
    if sk & 16 == 0 { scene_restore(nv, &*core::ptr::addr_of!(SV_SCENE), (h.spare[4] as usize).min(MAX_SCENE)); }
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
/// Tests: quickloads started by F9 | of them while the input lock was on << 8 | scan codes summed << 16.
static SV_F9_N: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_sv_f9_n() -> usize { SV_F9_N.load(SeqCst) }
pub(crate) fn sv_gaks_is(v: usize) -> bool { v == sv_gaks as usize }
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
/// The pause menu's "Save / Load" row (pause_diff.rs): the save screen over the menu, as F6 there. true = handled.
pub(crate) unsafe fn sv_menu_open() -> bool {
    if SV_ON.load(SeqCst) == 0 { return false; }
    let nv = match &NAV { Some(n) => n, None => return false };
    if laptop_up() || CK_PHASE.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 { return true; }
    if SV_DIFF.load(SeqCst) == 2 { say(MSG_PRO); return true; }
    let hr = hero(nv);
    if hr == 0 || !ok(hr, 0x3030) || ((hr + 0x3024) as *const i32).read_unaligned() <= 0 { return true; }
    open_screen();
    true
}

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
                            else { say(block_msg(MSG_FAILED)); }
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
                        if hd.slot != 0 && hd.slot as usize != QUICK && can_save() && sv_save(hd.slot as usize) { say(MSG_SAVED); }
                        else { say(block_msg(MSG_NONE_LEFT)); }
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
    // dead, the failed end held (death.rs): Backspace, or the pad's Drop button (its tap posts G, PAD_TAG) = give up
    // (the game's own "mission failed")
    if down && !repeat && (wp == 0x08 || (wp == 0x47 && lp & PAD_TAG != 0)) && DH_HELD.load(SeqCst) != 0 && respawns_left() > 0
        && match &NAV { Some(nv) => pointer(nv).is_none(), None => false } { dh_release(); return true; }
    // F5 / F9 (CheckpointSaveKey / CheckpointLoadKey): this system's quicksave slot - same file format, the full
    // restore; the old checkpoint-by-replay (checkpoint.rs ck_save / c47_checkpoint.bin) only runs with saves off
    let (qs, ql) = (CK_SAVE_KEY.load(SeqCst), CK_LOAD_KEY.load(SeqCst));
    if down && wp != 0 && (wp == qs || wp == ql) {
        let nv = match &NAV { Some(n) => n, None => return false };
        SV_F5.store(1, SeqCst);
        if pointer(nv).is_some() || laptop_up() {
            // F9 over the briefing laptop or a menu in the mission: the key still goes to it, but say why no load
            // (owner 2026-12-09) - not over the front-end menus (no 47 yet: nothing to load into)
            if wp == ql && !repeat && (laptop_up() || SV_HERO.load(SeqCst) != 0) { say(MSG_LOAD_NOT_YET); }
            SV_F5.store(2, SeqCst); return false;
        }
        if repeat { return true; }
        if CK_PHASE.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 || SV_PEND.load(SeqCst) != 0 { SV_KEY_BUSY.fetch_add(1, SeqCst); SV_F5.store(3, SeqCst); return true; }
        let hr = hero(nv);
        if hr == 0 || !ok(hr, 0x3030) || ((hr + 0x3024) as *const i32).read_unaligned() <= 0 {   // dead: no F5 / F9
            let f = if hr == 0 { 4 } else if !ok(hr, 0x3030) { 14 } else { 24 };
            if wp == ql && f != 24 { say(MSG_LOAD_NOT_YET); }     // no 47 yet (the level still starting); dead: the respawn as before
            SV_F5.store(f, SeqCst); return true;
        }
        SV_HWND.store(h, SeqCst);
        if wp == qs {
            if SV_DIFF.load(SeqCst) == 2 { say(MSG_PRO); }             // Professional: no saves, F5 does nothing
            else if !can_save() { say(MSG_NONE_LEFT); }                // a quicksave counts against Normal's 5
            else { SV_F5.store(5, SeqCst); SV_SHOT_NOW.store(3, SeqCst); }                     // thumbnail first (sv_swap), then WM_SV 7
        } else if slot_head(level_print(nv) as u32, QUICK).is_some() {
            SV_PEND.store(QUICK + 1, SeqCst); SV_PEND_AT.store(now() as usize, SeqCst); say(MSG_LOADING);
            SV_F9_N.fetch_add(1 | (crate::load_lock::lk_locked() as usize) << 8 | ((lp as usize >> 16 & 0xff) << 16), SeqCst);   // tests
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
        crate::load_lock::lk_bridge(false);                          // SV_LOADING (or the failure) took over
    } else if wp == 2 {
        // its item messages to 47 only in 47's own scene (checkpoint.rs hero_ids_ok): else the worker posts this
        // again in 400 ms, for up to ~25 s (then the load says it failed rather than end the game)
        let hr = match &NAV { Some(nv) => { let hr = hero(nv); if hr != 0 && !hero_ids_ok(nv, hr) { hr } else { 0 } }, None => 0 };
        if hr != 0 {
            let n = SV_DEFER.fetch_add(1, SeqCst) + 1;
            crate::checkpoint::CK_DEFER.fetch_add(1 << 16, SeqCst);
            // soak 2026-12-12 (C5_1, F9 NOT DONE, sv_err 9): one of the load's own briefing Escs (checkpoint.rs, every
            // 1.5 s while the laptop's buttons show) landed after the laptop had gone - in the fresh mission, where Esc
            // opens the game's Options screen. 47's scene never came back and the load failed after ~25 s. A menu
            // pointer up with no laptop now = that screen: Esc closes it (every 1.6 s, 3 times at most).
            if n == 1 { SV_MENU_ESC.store(0, SeqCst); }
            if n % 4 == 2 && SV_MENU_ESC.load(SeqCst) < 3 && !crate::laptop::laptop_up()
                && match &NAV { Some(nv) => pointer(nv).is_some() && !crate::restart::laptop_buttons(nv), None => false } {
                SV_MENU_ESC.fetch_add(1, SeqCst); SV_MENU_ESCS.fetch_add(1, SeqCst);
                crate::restart::rs_press(h, 0x1b, 0x01);
            }
            if n < 60 { SV_LOADING.store(3, SeqCst); SV_LOAD_AT.store(now().wrapping_add(400) as usize, SeqCst); }
            else { SV_LOADING.store(0, SeqCst); SV_ERR.store(9, SeqCst); say(MSG_FAILED); }
            return;
        }
        SV_DEFER.store(0, SeqCst); SV_MENU_ESC.store(0, SeqCst);
        SV_LOADING.store(0, SeqCst); sv_place_living();
        SV_DIFF_AT.store(now().wrapping_add(8_000) as usize | 1, SeqCst);       // the load-diff report 8 s later
        SV_PW_AT.store(now().wrapping_add(2_500) as usize | 1, SeqCst);
        SV_ITEMS_AT.store(now().wrapping_add(1_500) as usize | 1, SeqCst);                   // 47's inventory checked once more (a race with the world drop)
        SV_HELD_TRY.store(0, SeqCst);
        PK_ROUND.store(0, SeqCst); PK_N = 0; SV_PK_AT.store(now().wrapping_add(2_500) as usize | 1, SeqCst);
    } else if wp == 3 {
        let nv = match &NAV { Some(n) => n, None => return };
        if SV_UP.load(SeqCst) == 0 && pointer(nv).is_none() && !laptop_up() {
            if sv_save(0) { say(MSG_AUTO); }
            else if matches!(SV_BLOCK_NOW.load(SeqCst), 2 | 3) { SV_AUTO_AT.store(now().wrapping_add(1_000) as usize, SeqCst); }   // falling / a car moving: again in a second
        }
    } else if wp == 4 {
        let _ = h;
        open_screen();
    } else if wp == 6 {
        scene_baseline();
    } else if wp == 8 {
        load_diff_report();
    } else if wp == 12 {
        pw_sweep();
    } else if wp == 11 {
        pw_restore();
    } else if wp == 10 {
        // after a load's item steps (47's start items removed by message, world items dropped / picked): the inventory is the saved one again
        if let Some(nv) = &NAV { let h = hero(nv); let ck = &*core::ptr::addr_of!(SV_CK); if h != 0 && ok(h, 0x3030) && ck.valid { crate::checkpoint::ck_items_trim(nv, h, ck); crate::checkpoint::held_restore(nv, h, ck, (*core::ptr::addr_of!(SV_TAIL)).spare[5]); } }
        // the saved held item not in the inventory yet (test_saves_held under a busy machine: the fibre wire came
        // back after this check, 47 stayed empty-handed): look again every second, 8 times
        if crate::checkpoint::held_result() == 4 && SV_HELD_TRY.fetch_add(1, SeqCst) < 8 {
            SV_ITEMS_AT.store(now().wrapping_add(1_000) as usize | 1, SeqCst);
        }
    } else if wp == 9 {
        patrol_kick();
    } else if wp == 7 {                                              // F5, the thumbnail taken
        SV_F5.store(6, SeqCst);
        let nv = match &NAV { Some(n) => n, None => return };
        if SV_UP.load(SeqCst) == 0 && pointer(nv).is_none() && !laptop_up() && can_save() {
            if sv_save(QUICK) { say(MSG_QUICK); } else { say(block_msg(MSG_FAILED)); }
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
static SV_NO_SAVE_ENDS: AtomicUsize = AtomicUsize::new(0);      // tests: Enters with no save | saves that failed to start << 8
/// Tests: death-screen Enters that took the plain end because there was no save | a save failed to start << 8.
#[no_mangle]
pub extern "system" fn c47menu_sv_no_save_ends() -> usize { SV_NO_SAVE_ENDS.load(SeqCst) }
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
        // the pad: Accept = the Action button (it posts E, which death.rs takes), give up = the Drop button (sv_key)
        let (acc, back): (&[u8], &[u8]) = if pad { (pad_btn(C_ACTION, b"Enter"), pad_btn(C_DROP, b"Backspace")) }
                                          else { (b"Enter", b"Backspace") };
        let mut t = Txt::new();
        if SV_DIFF.load(SeqCst) == 2 { t.s(b"MISSION FAILED|").s(acc).s(b" = continue"); }
        else if left == 0 { t.s(b"NO RESPAWNS LEFT - MISSION FAILED|").s(acc).s(b" = continue"); }
        else if slot == 0 { t.s(b"MISSION FAILED - no save in this mission yet|").s(acc).s(b" = continue"); }   // sv_respawn: the plain end
        else {
            t.s(acc).s(b" = respawn at ").s(match slot { 1 => &b"the autosave"[..], s if s == QUICK + 1 => b"the quicksave", _ => b"the latest save" });
            if left != usize::MAX { t.s(b" (").num(left, 1).s(b" left)"); }
            t.s(b"|").s(back).s(b" = give up");
        }
        let d = &mut *(if pad { core::ptr::addr_of_mut!(SV_DEATH_PAD) } else { core::ptr::addr_of_mut!(SV_DEATH_TXT) });
        d[..t.n].copy_from_slice(&t.b[..t.n]); d[t.n] = 0;
    }
}

/// Control c's (first) button in the chosen picture style; `kbd` when it has none (the keyboard's word then).
const C_DROP: usize = 5;                                         // pad_game.rs CTRLS: "Drop"
unsafe fn pad_btn(c: usize, kbd: &'static [u8]) -> &'static [u8] {
    let m = (*core::ptr::addr_of!(PADG_MAP))[c];
    let n = if m == 0 { &b""[..] } else { btn_short(m & m.wrapping_neg(), GLYPH_STYLE.load(SeqCst)) };
    if n.is_empty() { kbd } else { n }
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

/// Respawn: start loading the newest save, then let the held end run. false = nothing started (the plain release
/// follows: the game's own failed end, its mission status on the briefing laptop, where the mission can be restarted).
/// Playtest 030 ("death -> Enter with no save yet: loaded forever, and a second main-menu theme"): with no save this
/// used to restart the mission under the curtain (restart.rs pressing through the laptop it brings up); that press
/// never came (log 20:19:22 death, 20:20:02 Enter: "Push Scene C1_4_Laptop", then nothing until the game was killed
/// at 20:24) and the curtain with its theme stayed over the laptop's own music. No save (or one that fails to start)
/// now = the plain end, no curtain, nothing loaded.
unsafe fn sv_respawn(h: usize) -> bool {
    if SV_DEATH_FOR.load(SeqCst) != DH_HELD.load(SeqCst) || RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 { return false; }
    let slot = SV_DEATH_SLOT.load(SeqCst);
    if slot == 0 { SV_NO_SAVE_ENDS.fetch_add(1, SeqCst); return false; }
    SV_HWND.store(h, SeqCst);
    let from_save = sv_load_as(h, slot - 1, true);
    if !from_save { SV_NO_SAVE_ENDS.fetch_add(1 << 8, SeqCst); return false; }
    SV_KEEP.store(1, SeqCst);
    ls_show();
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
    // the loading curtain (loadscreen.rs) comes down once the restart, the replay and the restore are all done -
    // after sv_place_living, or when any of them gave up (a load error) - 300 ms later (the restored frame)
    if ls_active() {
        let idle = SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0 && SV_PEND.load(SeqCst) == 0;
        let at = SV_LS_IDLE.load(SeqCst);
        if !idle { SV_LS_IDLE.store(0, SeqCst); }
        else if at == 0 { SV_LS_IDLE.store(t as usize | 1, SeqCst); }
        else if t.wrapping_sub(at as u32) >= 300 { SV_LS_IDLE.store(0, SeqCst); ls_hide(); }
    }
    let nv = match &NAV { Some(n) => n, None => return };
    let post = match nv.post { Some(p) => p, None => return };
    sv_fall_tick(nv, t);
    let hw = SV_HWND.load(SeqCst);
    let pend = SV_PEND.load(SeqCst);
    if pend != 0 && hw != 0 {
        // the mission runs again (time back to normal) for a moment before 47 is ended for the restart
        if !menu_up_worker(t) && !laptop_up() {
            let since = SV_RUN_SINCE.load(SeqCst);
            if since == 0 { SV_RUN_SINCE.store(t as usize | 1, SeqCst); }
            else if t.wrapping_sub(since as u32) >= 600 {
                crate::load_lock::lk_bridge(true);                       // the input lock spans the hand-over to the game thread
                SV_PEND.store(0, SeqCst); SV_RUN_SINCE.store(0, SeqCst); post(hw, WM_SV, 0x100 | (pend - 1), 0);
            }
        } else { SV_RUN_SINCE.store(0, SeqCst); }
        if SV_PEND.load(SeqCst) != 0 && t.wrapping_sub(SV_PEND_AT.load(SeqCst) as u32) > 8000 {
            SV_PEND.store(0, SeqCst); SV_ERR.store(1, SeqCst); say(MSG_FAILED);
        }
    }
    match SV_LOADING.load(SeqCst) {
        1 => { if CK_PHASE.load(SeqCst) != 0 { SV_LOADING.store(2, SeqCst); SV_LOAD_AT.store(t.wrapping_add(RS_BUDGET_MS + 60_000) as usize, SeqCst); }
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
        // a dead 47 counts as none: the restarted mission's 47 can have the dead one's address (soak bug A), and
        // would then never look new
        let h = hero(nv);
        let h = if h != 0 && ok(h, 0x3030) && ((h + 0x3024) as *const i32).read_unaligned() > 0 { h } else { 0 };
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
    let da = SV_DIFF_AT.load(SeqCst);
    if da != 0 && due(da, t) && hw != 0 && SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0 {
        SV_DIFF_AT.store(0, SeqCst); post(hw, WM_SV, 8, 0);
    }
    let pa = SV_PW_AT.load(SeqCst);
    if pa != 0 && due(pa, t) && hw != 0 && SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0 {
        SV_PW_AT.store(0, SeqCst); post(hw, WM_SV, 11, 0);
    }
    let pb = SV_PW2_AT.load(SeqCst);
    if pb != 0 && due(pb, t) && hw != 0 && SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0 {
        SV_PW2_AT.store(0, SeqCst); post(hw, WM_SV, 12, 0);
    }
    let ia = SV_ITEMS_AT.load(SeqCst);
    if ia != 0 && due(ia, t) && hw != 0 && SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0 {
        SV_ITEMS_AT.store(0, SeqCst); post(hw, WM_SV, 10, 0);
    }
    let pk = SV_PK_AT.load(SeqCst);
    if pk != 0 && due(pk, t) && hw != 0 && SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0 {
        SV_PK_AT.store(0, SeqCst); post(hw, WM_SV, 9, 0);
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
    let (mut b0, mut bn) = (-1i32, 0i32);   // the band of source rows in ROW
    for ty in 0..TH {
        let (y0, y1) = ((ty as i32 * ch) / TH as i32, (((ty + 1) as i32 * ch) / TH as i32).max((ty as i32 * ch) / TH as i32 + 1));
        let span = (y1 - y0) as usize;
        let k = span.min(ROWS_MAX);
        let sy = y0 + ((span - k) / 2) as i32;
        // GL_BGRA (the driver's own layout: a plain copy; GL_RGB was converted on the CPU, +6-10 ms every ThumbEveryMs,
        // 2026-12-14 hitch probe)
        if sy < b0 || sy + k as i32 > b0 + bn {
            b0 = sy; bn = (ch - sy).min(BAND as i32).max(k as i32);
            (x.read)(0, b0, w, bn, 0x80e1, 0x1401, row.as_mut_ptr());
        }
        let rb = (sy - b0) as usize;
        for tx in 0..TW {
            let (x0, x1) = (tx * wu / TW, ((tx + 1) * wu / TW).max(tx * wu / TW + 1));
            let cspan = x1 - x0; let kc = cspan.min(4);
            let mut acc = [0u32; 3]; let mut n = 0u32;
            for r in 0..k {
                for c in 0..kc {
                    let o = 4 * ((rb + r) * wu + x0 + (2 * c + 1) * cspan / (2 * kc));
                    acc[0] += row[o + 2] as u32; acc[1] += row[o + 1] as u32; acc[2] += row[o] as u32; n += 1;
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
    if id != 0 && msg_text(id)[0] != 0 && !due(SV_MSG_UNTIL.load(SeqCst), now()) {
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
    if let Some(nv) = &NAV { db_note(nv); }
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
        if due(SV_MSG_UNTIL.load(SeqCst), t) { SV_MSG.store(0, SeqCst); } else if msg_text(id)[0] != 0 { ov_draw(g, hdc, msg_text(id)); }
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
static SV_REENTER: AtomicUsize = AtomicUsize::new(0);           // states re-entered after a placement (tests)
#[no_mangle]
pub extern "system" fn c47menu_sv_reenter() -> usize { SV_REENTER.load(SeqCst) }
static SV_STATE_SUFFIX: AtomicUsize = AtomicUsize::new(0);         // exact states found by their name only (tests)
#[no_mangle]
pub extern "system" fn c47menu_sv_state_suffix() -> usize { SV_STATE_SUFFIX.load(SeqCst) }
/// Members not written back on the last loads (block missing / of another size) - tests.
static SV_MEM_FAIL: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_sv_mem_fail() -> usize { SV_MEM_FAIL.load(SeqCst) }
/// Entry-replay guard (tasks/notes/re-saves-engine.md section 3): a state whose entry code sends messages, plays a
/// cut sequence or pushes music would do that again when a load switches to it. Restore its safe neighbour instead.
///   *.Dialog / *.DialogRun (mid-conversation: its lines can't resume) -> *.DialogEnd, which applies the talk's
///     result from the restored ints (Lei Ling: iDialogState -> the escort that follows)
///   C1_4_Madame.DialogEnd -> Idle (it sends Lei Ling "GoToRoom" again and walks to her room); IdleOriginal -> Idle
///     (Idle sets her Talk offer from bDialogMode, then IdleOriginal)
///   C1_4_Lei.CutSeq_Ladder -> WaitForCustomers (what the sequence ends in); PlayCutSeq_GoodBye -> DoNothing
fn guard_state(saved: &[u8; 64]) -> [u8; 64] {
    let n = saved.iter().position(|&c| c == 0).unwrap_or(64);
    let s = &saved[..n];
    let mut out = *saved;
    let mut put = |v: &[u8]| { out = [0; 64]; let k = v.len().min(63); out[..k].copy_from_slice(&v[..k]); };
    // the Madam: her own Idle state re-applies her Talk offer from bDialogMode (EnableDialog / DisableDialog, the
    // engine action a memory write can't restore), then goes on to IdleOriginal
    const MAP: [(&[u8], &[u8]); 4] = [(b"C1_4_Madame.DialogEnd", b"C1_4_Madame.Idle"), (b"C1_4_Madame.IdleOriginal", b"C1_4_Madame.Idle"),
        (b"C1_4_Lei.CutSeq_Ladder", b"C1_4_Lei.WaitForCustomers"), (b"C1_4_Lei.PlayCutSeq_GoodBye", b"C1_4_Lei.DoNothing")];
    if let Some((_, to)) = MAP.iter().find(|(from, _)| *from == s) { put(to); return out; }
    // patrol chains (C4_1: officer + following soldiers wait for each other after a load; test_saves_motion_a2):
    // restart the group as a unit. Officer -> Initialization (SetLeader to his follower, then Patrol, which sends
    // WalkToWayPoint down the chain); soldier mid-walk / mid-wait -> WaitForLeader (tells his leader "finished walking to leader", which restarts the leader's Patrol).
    if let Some(dot) = s.iter().rposition(|&c| c == b'.') {
        let (class, st) = (&s[..dot], &s[dot + 1..]);
        let has = |k: &[u8]| class.windows(k.len()).any(|w| w == k);
        let mut v = [0u8; 64];
        if has(b"PatrolOfficer") && (st == b"Patrol" || st == b"WaitForFollower" || st == b"Search") {
            let to = b"Initialization"; v[..dot + 1].copy_from_slice(&s[..dot + 1]); v[dot + 1..dot + 1 + to.len()].copy_from_slice(to);
            if dot + 1 + to.len() < 64 { put(&v[..dot + 1 + to.len()]); return out; }
        }
        if (has(b"PatrolSoldier") || has(b"PlaneSoldier")) && (st == b"WalkToWayPoint" || st == b"WalkToLeader" || st == b"WaitForFollower") {
            let to = b"WaitForLeader"; v[..dot + 1].copy_from_slice(&s[..dot + 1]); v[dot + 1..dot + 1 + to.len()].copy_from_slice(to);
            if dot + 1 + to.len() < 64 { put(&v[..dot + 1 + to.len()]); return out; }
        }
    }
    for tail in [&b".DialogRun"[..], b".Dialog"] {
        if s.len() > tail.len() && s.ends_with(tail) {
            let mut v = [0u8; 64]; let base = s.len() - tail.len();
            v[..base].copy_from_slice(&s[..base]); v[base..base + 10].copy_from_slice(b".DialogEnd");
            put(&v[..base + 10]); return out;
        }
    }
    out
}
/// The script's StopPath (being.sdl): TrackLinkObj.RemovePath = the native 0xfdfe810, character vfunc 0x880(1).
/// A load's placement (vfunc 0x5a0) leaves the path the fresh level's state started half done: a state re-entered
/// after it (C1_4_Waiter.DoWork: WalkToRefLocation + wait for OBS_PATHFINISHED) got no movement (test_saves_c1_4:
/// the chef, both waiters, the herbalist stood still after a load). Clearing it first lets the new walk start.
pub(crate) unsafe fn remove_path(t: usize) {
    if !ok(t, 4) || !ok(u32at(t), 0x884) { return; }
    let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(t) + 0x880));
    f(t, 1);
}
unsafe fn exact_state(t: usize, saved: &[u8; 64]) -> bool {
    let n = saved.iter().position(|&c| c == 0).unwrap_or(64);
    let s = &saved[..n];
    if s.is_empty() { return false; }
    // already in it (a patrol / walk routine the level starts with): switch to it again all the same - placing the
    // character (vfunc 0x5a0) stops the engine's path movement the state started, and every walker stood still after
    // a load (owner, playtest 009: the Madam and a patrol guard; test_saves_c1_4: all 21 walkers, and none when the
    // placement is skipped). Re-entering the state runs its movement commands again from the restored spot.
    // C1_2's passengers (LimoDriver, the guards, the negotiator) are still in sLeaveCar: waiting for the arrival cut sequence
    // the restarted level plays again. Leave the fresh wait alone: entering it again later than the sequence's end event loses it.
    if s == b"C1_2_BlueBase.sLeaveCar" && script_state(t) == Some(s) { return true; }
    remove_path(t);
    if script_state(t) == Some(s) { SV_REENTER.fetch_add(1, SeqCst); set_state(t, s, true, b""); return true; }
    if set_state(t, s, true, b"") { return true; }
    // an override can be listed under its base class (Lei Ling's "Being.DialogRun"): the same state name, any
    // class, this script's own class first
    if let Some(dot) = s.iter().rposition(|&c| c == b'.') {
        if set_state(t, &s[dot..], false, &s[..dot]) { SV_STATE_SUFFIX.fetch_add(1, SeqCst); return true; }
    }
    restore_state(t, saved)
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

/// The level's world items: (wrapper, template name, parent) into `out`. Returns how many.
/// Messy soak (C1_4 seed 47, 2026-12-20): the first MAX_WITEMS Item wrappers of the object table were taken as
/// candidates BEFORE the level-group test - C1_4 has far more wrappers than that (every guard's gun, 47's ~26 items),
/// so which lying items a save / load saw depended on the table order: a load left a lying AK47 the save had not seen
/// (26 -> 27), or missed saved ones. Now every wrapper is tested (characters' groups collected once, a level_parent
/// test per wrapper would scan the table again) and only the level's own items count against MAX_WITEMS.
static mut WI_GROUPS: [usize; 1024] = [0; 1024];
static SV_WI_OVER: AtomicUsize = AtomicUsize::new(0);              // tests: world items past MAX_WITEMS (last scan)
#[no_mangle]
pub extern "system" fn c47menu_sv_items_over() -> usize { SV_WI_OVER.load(SeqCst) }
unsafe fn witems_now(nv: &Nav, out: &mut [(usize, usize, usize); MAX_WITEMS]) -> usize {
    let grp = items_group(nv);
    if grp == 0 { return 0; }
    let vt = rl(nv, VT_ITEM); let vtl = rl(nv, VT_TLO);
    let h = hero(nv); let hg = if ok(h, 0x48) { u32at(h + 0x44) } else { 0 };
    let gs = &mut *core::ptr::addr_of_mut!(WI_GROUPS); let mut ng = 0usize;
    for_objects(nv, &mut |t| { if ng < gs.len() && u32at(t) == vtl && ok(t, 0x48) { gs[ng] = u32at(t + 0x44); ng += 1; } });
    let gs = &gs[..ng];
    let (mut n, mut over) = (0usize, 0usize);
    for_objects(nv, &mut |w| {
        if u32at(w) != vt || !ok(w, 0x74) { return; }
        if u32at(w + 0x3c) & 0x400 != 0 { return; }                // hidden: no world item (see wi_hide)
        let par = u32at(w + 0x44);
        // a level group: not ROOT, not 47's, not a character's (level_parent's rule)
        if !ok(par, 0x38) || par == hg || gs.contains(&par) { return; }
        match cstr_at(u32at(par + 0x34), 48) { Some(nm) if nm != b"ROOT" && nm != b"Hero" => {}, _ => return }
        let tn = obj_name(template_of(grp, w));
        if !ok(tn, 1) { return; }
        if n >= MAX_WITEMS { over += 1; return; }
        out[n] = (w, tn, par); n += 1;
    });
    SV_WI_OVER.store(over, SeqCst);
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
pub(crate) unsafe fn hero_item_msg(nv: &Nav, h: usize, msg: &[u8], r: usize) -> bool {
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
/// Take a world item out of play: item flag 0x400 = hidden (the level's own hidden items carry it: not drawn, no
/// pickup offer; sv_level_instance shows one by clearing it). A hidden item is no world item for saves (witems_now).
unsafe fn wi_hide(w: usize) {
    if ok(w, 0x40) { *((w + 0x3c) as *mut u32) |= 0x400; }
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
        // an unmatched one of its kind (a re-killed guard's gun that fell elsewhere) is hidden, and the saved one is
        // made from the template. Playtest 019 (F12 002: an Uzi in 47's hand that was in no inventory): this used to
        // be MSG_PICKUPITEM, then "drop 47's last one of that template" at once - but a pickup lands a moment later,
        // so nothing was dropped, the gun landed in his HAND, and ck_items_trim then took it out of the inventory only.
        if let Some(i) = (0..n).find(|&i| !cur_used[i] && name_is(now[i].1, &saved[j].tmpl)) {
            cur_used[i] = true;
            wi_hide(now[i].0);
            moved += 1;
        }
        {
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
        ds_expect_silent(w, saved[j].world);                       // drop_spot.rs: it lands at the saved spot, no drop sound
        hero_item_msg(nv, h, b"MSG_DROPITEM\0", u32at(w - 4));
    }
    // 3. a current one nothing saved matches (47 had picked it up, or a re-killed guard dropped it): hidden. It was
    //    picked up by 47 and taken out of his inventory again, but the pickup lands a moment after the removal, so the
    //    item ended in his hand and outside his inventory (playtest 019's phantom Uzi). Hidden level items (flag
    //    0x400: C1_4's SuperBowl, the jade until its safe opens) are not listed by witems_now at all.
    for i in 0..n {
        if cur_used[i] { continue; }
        wi_hide(now[i].0);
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

// Playtest 030 (C1_4, "all the stats reset after a load"): the message manager's vfunc 0x30 answers the TOP scene's
// db. The pause menu is a pushed scene (EngineData "Execute Push Scene OptionsScreen"), so a save made from the pause
// menu's Save / Load row walked the OptionsScreen's store: the owner's m8ceb25a8_01.sav (saved 19:45:19, Options
// pushed 19:44:38 - 19:45:22) holds 0 scene values and 0 world items, and the load then reset every RR_St* stat to
// its level-start value. sv_swap remembers the mission's db while the mission is in play (it holds Items_Group;
// the menu's does not), and sv_save reads that one while a menu is up over the same 47.
static SV_DB: AtomicUsize = AtomicUsize::new(0);                // the mission's db, last seen in play (sv_swap)
static SV_DB_HERO: AtomicUsize = AtomicUsize::new(0);           // the 47 it was seen with
static SV_DB_OVR: AtomicUsize = AtomicUsize::new(0);            // sv_save over a menu: scene_db answers this one
static SV_DB_USED: AtomicUsize = AtomicUsize::new(0);           // tests: saves that read the remembered db
#[no_mangle]
pub extern "system" fn c47menu_sv_db_used() -> usize { SV_DB_USED.load(SeqCst) }
/// The scene db (scene store + object lookup by name) the scripts' Com.Set/GetScene* use: the top scene's.
pub(crate) unsafe fn scene_db(nv: &Nav) -> usize {
    let o = SV_DB_OVR.load(SeqCst);
    if o != 0 { return o; }
    let mgr = msg_mgr(nv);
    if mgr == 0 { return 0; }
    let f: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x30));
    f(mgr)
}
/// Game thread, every frame (sv_swap): remember the mission's db while it is the top scene.
unsafe fn db_note(nv: &Nav) {
    let hs = SV_HERO.load(SeqCst);
    if hs == 0 || SV_LOADING.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 { SV_DB.store(0, SeqCst); return; }
    if laptop_up() || SV_UP.load(SeqCst) != 0 { return; }
    let db = scene_db(nv);
    if !ok(db, 8) { return; }
    if db == SV_DB.load(SeqCst) && hs == SV_DB_HERO.load(SeqCst) { return; }
    if crate::checkpoint::items_group(nv) == 0 { return; }         // not a mission scene (the pause menu's)
    SV_DB.store(db, SeqCst); SV_DB_HERO.store(hs, SeqCst);
}
pub(crate) unsafe fn scene_store(nv: &Nav) -> usize {
    let st = scene_db(nv);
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
    // two passes: the mission stats (RR_St*, ours: never an engine ref) first and always, so a long mission with
    // more than MAX_SCENE changed values still keeps them; then the rest that changed since the baseline
    for stats in [true, false] {
        scene_walk(nv, &mut |name, kind, v| {
            if n >= MAX_SCENE || name.starts_with(b"RR_St") != stats { return; }
            let nm = name48(name);
            let same = !stats && (0..nb).any(|i| base[i].name == nm && base[i].kind == kind && base[i].val == v);
            if !same { out[n] = SceneVal { name: nm, kind, val: v }; n += 1; }
        });
    }
    SV_SC_DBG.store((SV_SC_DBG.load(SeqCst) & 0xfff) | n.min(0xfff) << 12, SeqCst);
    n
}
/// Load (after the replay, game thread): the saved values back through the store's own setters.
/// A scene int that holds an object ref, not a value: the engine's own tables (`lPoolRefTab`, `lGlobalStatusReftab`,
/// any name with "RefTab", or an l<..>Ref<..> name) or a value naming an object of the fresh level. A reload gives
/// objects new generations, so writing the saved ref back named another object: HitmanDlc 0xfdf6c50 (a death, via
/// the Die native 0xfe009c0) used the stale lPoolRefTab and the game ended - a kill after a load
/// (test_saves_c1_4, 2 of 3 runs; account 2's batch: hitmandlc+0x136da0).
static SV_SC_REFS: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_sv_scene_refs() -> usize { SV_SC_REFS.load(SeqCst) }
unsafe fn engine_ref(nv: &Nav, name: &[u8; 48], v: u32) -> bool {
    let n = name.iter().position(|&c| c == 0).unwrap_or(48);
    let nm = &name[..n];
    let has = |pat: &[u8]| nm.windows(pat.len()).any(|w| w.eq_ignore_ascii_case(pat));
    if has(b"reftab") || (nm.len() > 1 && nm[0] == b'l' && has(b"ref")) { return true; }
    v >= 0x4_0000 && v < 0x0400_0000 && obj_of(nv, v as usize) != 0
}
unsafe fn scene_restore(nv: &Nav, saved: &[SceneVal; MAX_SCENE], n: usize) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, u32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    let set_f: unsafe extern "thiscall" fn(usize, *const u8, f32, u32) = core::mem::transmute(u32at(u32at(st) + 0x64));
    let mut k = 0usize;
    // The stats the scripts count (RR_St*, e.g. the alarm a guard's state re-entry raises during this load): a stat the
    // save did not hold goes back to its level-start value (0 when the store had no entry yet). Done first, so the
    // saved values then land on top.
    {
        let base = &*core::ptr::addr_of!(SC_BASE);
        let nb = SC_BASE_N.load(SeqCst).min(MAX_BASE);
        let mut reset = [([0u8; 48], 0u32); 24]; let mut nr = 0usize;
        scene_walk(nv, &mut |name, kind, v| {
            if kind != 1 || !name.starts_with(b"RR_St") || nr >= reset.len() { return; }
            let nm = name48(name);
            if saved[..n].iter().any(|sv| sv.name == nm) { return; }
            let bv = (0..nb).find(|&i| base[i].name == nm && base[i].kind == 1).map(|i| base[i].val).unwrap_or(0);
            if bv != v { reset[nr] = (nm, bv); nr += 1; }
        });
        for i in 0..nr { set_i(st, reset[i].0.as_ptr(), reset[i].1, 2); }
    }
    for sv in saved[..n].iter() {
        if sv.name[0] == 0 { continue; }
        if sv.kind == 1 && engine_ref(nv, &sv.name, sv.val) { SV_SC_REFS.fetch_add(1, SeqCst); continue; }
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
const MEM_MAX: usize = 4096;                                       // was 2048: civilians' blocks (Neutral) can be bigger
#[repr(C)]
pub(crate) struct Mem { n: u32, b: [u8; MEM_MAX] }
#[repr(C)]
pub(crate) struct Tail { time: f64, nmem: u32, mem_size: u32, spare: [u32; 8] }   // spare[0..2] = EXTRA_MAGIC, size: Extra follows

// ---------------------------------------------------------------- blown outfits (alert.rs) + sedated characters (sedative.rs)
// Both lists are plugin memory of the mission, kept by name: a save writes them after the members (flagged in the
// tail's spare words, so a v6 file without them still loads); a load sets them again at sv_place_living - by then the
// level is the new one, so neither module's "new mission" check clears them afterwards. Each only while its feature
// is on ([Alert] Enabled / [Syringe] Enabled); off = nothing saved, nothing touched.
const EXTRA_MAGIC: u32 = 0x5845_3734;                      // "47EX"
const XB: usize = 8;                                       // alert.rs MAXB
const XS: usize = 64;                                      // sedative.rs MAXS
#[repr(C)]
pub(crate) struct Extra { nblown: u32, nsed: u32, blown: [[u8; 32]; XB], sed: [[u8; 48]; XS] }
const EXTRA0: Extra = Extra { nblown: 0, nsed: 0, blown: [[0; 32]; XB], sed: [[0; 48]; XS] };
static mut SV_EXTRA: Extra = EXTRA0;
unsafe fn extra_capture(x: &mut Extra) {
    *x = EXTRA0;
    if AL_ON.load(SeqCst) != 0 {
        while (x.nblown as usize) < XB && c47menu_alert_blown(x.nblown as usize, x.blown[x.nblown as usize].as_mut_ptr()) != 0 {
            x.blown[x.nblown as usize][31] = 0; x.nblown += 1;
        }
    }
    if SD_ON.load(SeqCst) != 0 {
        while (x.nsed as usize) < XS && c47menu_sedated_name(x.nsed as usize, x.sed[x.nsed as usize].as_mut_ptr()) != 0 {
            x.sed[x.nsed as usize][47] = 0; x.nsed += 1;
        }
    }
}
unsafe fn extra_restore(x: &Extra) {
    if AL_ON.load(SeqCst) != 0 {
        c47menu_alert_blown_restore(core::ptr::null());
        for i in 0..(x.nblown as usize).min(XB) { c47menu_alert_blown_restore(x.blown[i].as_ptr()); }
    }
    if SD_ON.load(SeqCst) != 0 {
        c47menu_sedate_restore(core::ptr::null());
        for i in 0..(x.nsed as usize).min(XS) { if x.sed[i][0] != 0 { c47menu_sedate_restore(x.sed[i].as_ptr()); } }
    }
}
/// Test export: blown outfits | sedated characters << 8 in the last save written or load read.
#[no_mangle]
pub extern "system" fn c47menu_sv_extra() -> usize { unsafe { let x = &*core::ptr::addr_of!(SV_EXTRA); x.nblown as usize | (x.nsed as usize) << 8 } }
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
static SV_LS_IDLE: AtomicUsize = AtomicUsize::new(0);             // the load went idle at (GetTickCount | 1)
static SV_INTS: AtomicUsize = AtomicUsize::new(1);                // [Saves] IntMembers: small int members too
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
        // + small ints (playtest 007, C1_4: Lei Ling's iPositionState 2 = "in her room", bDialogMode, the guards'
        // enum / bool words): both the saved and the fresh value in -1..0x100. The climbing words (+0xd8, +0x500 ...:
        // ~0x130 3 s in, thousands later) and handles are never that small (tools/scratch/int_members_probe.py).
        let small = |v: usize| v <= 0x100 || v == 0xffff_ffff;
        let good = (fl(sv) && (fl(cur) || cur == 0) && !ptrish(sv) && !ptrish(cur)) || (sv == 0 && fl(cur) && !ptrish(cur))
            || (chr(sv) && (cur == 0 || chr(cur))) || (sv == 0 && chr(cur))
            || (SV_INTS.load(SeqCst) != 0 && small(sv) && small(cur));
        if !good { sk += 1; continue; }
        p.write_unaligned(sv as u32); wr += 1;
    }
    SV_MEM_DBG.fetch_add(1 + ((wr / 16).min(0xffff) << 8), SeqCst); SV_MEM_SKIP.fetch_add(sk, SeqCst);
    true
}

// ---------------------------------------------------------------- C1_4's LevelControl flags (2026-12-03, walkthrough-c1_4.md)
// The level's C++ message handler (HitmanDlc 0x0fcfa190, slot +0x24 of the C1_4 LevelControl's vtable 0x0feb249c)
// keeps two bytes no script holds:
// - +0x1d9: 47 picked up the BottleFoodpoison (dropping it clears it);
// - +0x1d8: the other condition (a message from +0x1da's object).
// While both are set, every message it handles enables the AllLevels/Actions/PoisonFood action on the bowl. A load's
// replay gives the poison back by MSG_ADDITEMTOINVENTORY, which never sets +0x1d9 (tools/scratch/c1_4_poisonflag_probe.py),
// so a save made with the poison in hand could not poison the soup after the load. The slot is hooked:
// - it remembers the LevelControl, so a save can read the two flags (tail.spare[2]);
// - after a load, the next message to the FRESH LevelControl first gets the flags back, then the game's own code
//   enables the action. Nothing is written to a LevelControl from before the restart.
const LC_SLOT: usize = 0x0feb_24c0;
const LC_HANDLER: usize = 0x0fcf_a190;
const LC_VT_C1_4: usize = 0x0feb_249c;
const LC_TAG: u32 = 0x4c43_0000;                           // "LC" << 16 | valid << 8 | +0x1d8 | +0x1d9 << 1
static LC_PTR: AtomicUsize = AtomicUsize::new(0);
static LC_CALLS: AtomicUsize = AtomicUsize::new(0);
static LC_PEND: AtomicUsize = AtomicUsize::new(0);         // flags to put back (LC_TAG form), 0 = none
static LC_SET: AtomicUsize = AtomicUsize::new(0);          // tests: flags put back (times)
static LC_OLD: AtomicUsize = AtomicUsize::new(0);          // the LevelControl when the load started
static LC_FRESH: AtomicUsize = AtomicUsize::new(0);        // a LevelControl the hook saw after that, not the old one
static mut LC_ORIG: usize = 0;
static mut LC_DLC: usize = 0;
unsafe extern "thiscall" fn lc_handler(this: usize, msg: usize) -> u32 {
    LC_PTR.store(this, SeqCst); LC_CALLS.fetch_add(1, SeqCst);
    if this != LC_OLD.load(SeqCst) { LC_FRESH.store(this, SeqCst); }
    let pend = LC_PEND.swap(0, SeqCst);
    if pend != 0 && ok(this, 0x210) && u32at(this) == rb(LC_VT_C1_4, PREF_BASE, LC_DLC) {
        *((this + 0x1d8) as *mut u8) = (pend & 1) as u8;
        *((this + 0x1d9) as *mut u8) = (pend >> 1 & 1) as u8;
        LC_SET.fetch_add(1, SeqCst);
    }
    let orig: unsafe extern "thiscall" fn(usize, usize) -> u32 = core::mem::transmute(LC_ORIG);
    orig(this, msg)
}
/// Start: hook the C1_4 LevelControl's message handler (only if the slot holds this game version's function).
pub(crate) unsafe fn sv_lc_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let slot = rb(LC_SLOT, PREF_BASE, dlc);
    let orig = rb(LC_HANDLER, PREF_BASE, dlc);
    if u32at(slot) != orig { return; }
    LC_ORIG = orig; LC_DLC = dlc;
    write(slot as *mut u8, &(lc_handler as usize as u32).to_le_bytes(), vprot, fic);
}
unsafe fn lc_live() -> usize {
    let lc = LC_PTR.load(SeqCst);
    if LC_ORIG != 0 && lc != 0 && ok(lc, 0x210) && u32at(lc) == rb(LC_VT_C1_4, PREF_BASE, LC_DLC) { lc } else { 0 }
}
unsafe fn lc_capture() -> u32 {
    let lc = lc_live();
    if lc == 0 { return 0; }
    LC_TAG | 0x100 | *((lc + 0x1d8) as *const u8) as u32 & 1 | (*((lc + 0x1d9) as *const u8) as u32 & 1) << 1
}
/// Game thread, sv_place_living: the flags back. On the fresh LevelControl at once if the hook has seen it (a new
/// object since the load started), with the handler's own EnableAction when both are set (messages to it are rare
/// after a load: none in 37 s in test_saves_c1_4_flags); else on its next message (lc_handler).
unsafe fn lc_restore(v: u32) {
    LC_PEND.store(0, SeqCst);
    if !(LC_ORIG != 0 && v & 0xffff_0000 == LC_TAG && v & 0x100 != 0 && v & 3 != 0) { return; }
    let lc = LC_FRESH.load(SeqCst);
    if lc == 0 || lc != LC_PTR.load(SeqCst) || lc_live() == 0 { LC_PEND.store(v as usize, SeqCst); return; }
    *((lc + 0x1d8) as *mut u8) = (v & 1) as u8;
    *((lc + 0x1d9) as *mut u8) = (v >> 1 & 1) as u8;
    LC_SET.fetch_add(1, SeqCst);
    if v & 3 == 3 { lc_enable_poison(lc); }
}
/// What the handler does with both flags set (HitmanDlc 0xfcfa454..0xfcfa479): id = msg manager 0xf8("EnableAction",
/// file, line); [lc+8]->0x26c([lc+0x1ee] = the bowl, id, "AllLevels/Actions/PoisonFood").
unsafe fn lc_enable_poison(lc: usize) {
    let nv = match &NAV { Some(n) => n, None => return };
    let id = crate::checkpoint::msg_id(nv, b"EnableAction\0");
    let o = u32at(lc + 8); let bowl = u32at(lc + 0x1ee);
    if id == 0 || !ok(o, 4) || !ok(u32at(o), 0x270) || bowl == 0 { return; }
    let f: unsafe extern "thiscall" fn(usize, usize, usize, usize) -> usize = core::mem::transmute(u32at(u32at(o) + 0x26c));
    f(o, bowl, id, rb(LC_POISON_ACTION, PREF_BASE, LC_DLC));
    LC_ENABLED.fetch_add(1, SeqCst);
}
const LC_POISON_ACTION: usize = 0x0fee_416c;                // "AllLevels/Actions/PoisonFood"
static LC_ENABLED: AtomicUsize = AtomicUsize::new(0);
/// Tests: handler calls (low 16 bits) | flags of the live C1_4 LevelControl << 16 (+0x1d8, +0x1d9 << 1) | pending << 20
/// | PoisonFood enabled by a load (times, 2 bits) << 22 | times put back << 24.
#[no_mangle]
pub extern "system" fn c47menu_sv_lc() -> usize {
    unsafe {
        let lc = lc_live();
        let f = if lc != 0 { (*((lc + 0x1d8) as *const u8) as usize & 1) | (*((lc + 0x1d9) as *const u8) as usize & 1) << 1 } else { 0 };
        LC_CALLS.load(SeqCst) & 0xffff | f << 16 | (LC_PEND.load(SeqCst) & 3) << 20 | (LC_ENABLED.load(SeqCst) & 3) << 22
            | (LC_SET.load(SeqCst) & 0xff) << 24
    }
}
/// Tests: set the live C1_4 LevelControl's two flags (bit 0 = +0x1d8, bit 1 = +0x1d9). Returns 1 if there is one.
#[no_mangle]
pub extern "system" fn c47menu_sv_lc_set(f: usize) -> usize {
    unsafe {
        let lc = lc_live();
        if lc == 0 { return 0; }
        *((lc + 0x1d8) as *mut u8) = (f & 1) as u8; *((lc + 0x1d9) as *mut u8) = (f >> 1 & 1) as u8;
        1
    }
}

// ---------------------------------------------------------------- unique level items (2026-12-03, test_saves_poison_dinner)
// The replay gives 47's saved items back from their templates (checkpoint.rs ck_items: MSG_ADDITEMTOINVENTORY). Some
// level items cannot be made that way: C1_4's SoupBowl (its template has flag 0x10000000; the add lands nowhere -
// "1 added", inventory without it). The level has its own instance (the hidden 'SuperBowl' world item the chef hands
// over, Item.SetOwner + AttachRHand), and so do the jade in its safe, the combination, the poison. For each saved
// item still missing after the template adds, 47 picks up the level's own instance of that kind (MSG_PICKUPITEM -
// the engine's pickup, so the level's own handlers see it). Its item then is the one the level's scripts hold a ref to
// (Tzun's cut takes refSuperBowl from 47's hand), and a taken jade no longer waits in the safe.
/// The level's own HIDDEN instance of a saved item (ref), 0 if none: C1_4's FigureJade (in its safe until it opens),
/// BottleFoodPoison (the herbalist's until he puts it on the table), SoupBowl (the chef's). 2026-12-03
/// (tools/scratch/c1_4_progress_probe.py): the replay gave 47 template copies of these, and the level's originals
/// stayed hidden where the fresh level had them. But the level's scripts hold refs to the originals (the herbalist
/// takes refFigureJade from 47; Tzun's cut takes refSuperBowl), so a copy stays in 47's hands. ck_items now gives
/// 47 the original when there is one: shown, then MSG_ADDITEMTOINVENTORY with its own ref, as the scripts' SetOwner does.
pub(crate) unsafe fn sv_level_instance(nv: &Nav, h: usize, grp: usize, tmpl: &[u8; 48], used: &mut [usize; 8]) -> usize {
    let vt = rl(nv, VT_ITEM);
    let hg = if ok(h, 0x48) { u32at(h + 0x44) } else { 0 };
    let mut r = 0usize;
    for_objects(nv, &mut |w| {
        if r != 0 || u32at(w) != vt || !ok(w, 0x74) || !ok(w - 4, 4) || u32at(w + 0x44) == hg { return; }
        if u32at(w + 0x3c) & 0x400 == 0 { return; }
        let ref_ = u32at(w - 4);
        if ref_ == 0 || used.contains(&ref_) { return; }
        if !same_name(obj_name(template_of(grp, w)), tmpl) { return; }
        let tp = template_of(grp, w);
        if ok(tp, 0x40) && u32at(tp + 0x3c) & 0x1000_0000 != 0 { return; }   // no add for it (SoupBowl): sv_take_level_items picks it up
        *((w + 0x3c) as *mut u32) &= !0x400;
        r = ref_;
    });
    if r != 0 { if let Some(s) = used.iter_mut().find(|s| **s == 0) { *s = r; } SV_LEVEL_ORIG.fetch_add(1, SeqCst); }
    r
}
static SV_LEVEL_ORIG: AtomicUsize = AtomicUsize::new(0);
/// Tests: saved items a load gave back as the level's own (hidden) instance, in all.
#[no_mangle]
pub extern "system" fn c47menu_sv_level_orig() -> usize { SV_LEVEL_ORIG.load(SeqCst) }
pub(crate) unsafe fn sv_take_level_items(nv: &Nav, h: usize, ck: &Ck) -> usize {
    let ni = ck.ni.min(MAX_ITEMS);
    if ni == 0 || ni == usize::MAX { return 0; }
    let grp = items_group(nv);
    if grp == 0 { return 0; }
    let mut ws = [0usize; 64];
    let n = inventory(nv, h, &mut ws);
    let mut have = [false; MAX_ITEMS];
    for &w in ws[..n].iter() {
        let tn = obj_name(template_of(grp, w));
        if tn == 0 { continue; }
        if let Some(i) = (0..ni).find(|&i| !have[i] && same_name(tn, &ck.items[i].tmpl)) { have[i] = true; }
    }
    let missing = (0..ni).filter(|&i| !have[i] && ck.items[i].tmpl[0] != 0).count();
    SV_LEVEL_DBG.store(n | missing << 8, SeqCst);
    if missing == 0 { return 0; }
    let vt = rl(nv, VT_ITEM);
    let hg = if ok(h, 0x48) { u32at(h + 0x44) } else { 0 };
    let mut cand = [0usize; 64]; let mut nc = 0;
    for_objects(nv, &mut |w| {
        if nc < 64 && u32at(w) == vt && ok(w, 0x74) && ok(w - 4, 4) && u32at(w + 0x44) != hg { cand[nc] = w; nc += 1; }
    });
    SV_LEVEL_DBG.fetch_or(nc << 16, SeqCst);
    let mut used = [false; 64]; let mut taken = 0;
    for i in 0..ni {
        if have[i] || ck.items[i].tmpl[0] == 0 { continue; }
        let k = match (0..nc).find(|&k| !used[k] && same_name(obj_name(template_of(grp, cand[k])), &ck.items[i].tmpl)) { Some(k) => k, None => continue };
        used[k] = true;
        if hero_item_msg(nv, h, b"MSG_PICKUPITEM\0", u32at(cand[k] - 4)) { taken += 1; SV_LEVEL_TAKEN.fetch_add(1, SeqCst); }
    }
    taken
}
static SV_LEVEL_TAKEN: AtomicUsize = AtomicUsize::new(0);
static SV_LEVEL_DBG: AtomicUsize = AtomicUsize::new(0);    // tests: inventory after the adds | missing << 8 | item wrappers << 16
#[no_mangle]
pub extern "system" fn c47menu_sv_level_dbg() -> usize { SV_LEVEL_DBG.load(SeqCst) }
/// Tests: level items a load took for 47 (no template could make them), in all.
#[no_mangle]
pub extern "system" fn c47menu_sv_level_items() -> usize { SV_LEVEL_TAKEN.load(SeqCst) }

// ---------------------------------------------------------------- the post-load diff report (coordinator / owner 2026-12-03)
// 8 s after every load (game thread, WM_SV 8): the save that was loaded (SV_CK = 47 + the dead, SV_LIVE = the living)
// against the level now, every difference written to Feedback\load_diff_<hhmmss>.txt (playtest.rs; without a Feedback
// folder C47Saves\m<level>_98.diff.txt), so a broken load
// describes itself. Positions are group positions (what the save keeps); a living character's state may have moved on
// in 8 s (patrols), so state lines are marked as such.
static SV_DIFF_AT: AtomicUsize = AtomicUsize::new(0);
static SV_DIFF_N: AtomicUsize = AtomicUsize::new(0);              // differences in the last report | reports << 16
#[no_mangle]
pub extern "system" fn c47menu_sv_load_diff() -> usize { SV_DIFF_N.load(SeqCst) }
static mut RPT: [u8; 16384] = [0; 16384];
static mut RPT_N: usize = 0;
unsafe fn rs(x: &[u8]) { let b = &mut *core::ptr::addr_of_mut!(RPT); for &c in x { if c == 0 { break; } if RPT_N < b.len() - 1 { b[RPT_N] = c; RPT_N += 1; } } }
unsafe fn rint(v: i64) {
    if v < 0 { rs(b"-"); }
    let mut d = [0u8; 20]; let mut k = 0; let mut x = v.unsigned_abs();
    loop { d[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 { break; } }
    while k > 0 { k -= 1; rs(&[d[k]]); }
}
unsafe fn rpos(p: &[f32; 3]) {
    rs(b"(");
    for i in 0..3 { if i > 0 { rs(b", "); } if p[i].is_finite() { rint(p[i] as i64); } else { rs(b"NaN"); } }
    rs(b")");
}
fn d3(a: &[f32; 3], b: &[f32; 3]) -> f32 { let (x, y, z) = (a[0] - b[0], a[1] - b[1], a[2] - b[2]); libm_sqrt(x * x + y * y + z * z) }
unsafe fn tlo_named(nv: &Nav, name: &[u8; 48]) -> usize {
    let vt = rl(nv, VT_TLO); let mut r = 0usize;
    for_objects(nv, &mut |t| { if r == 0 && u32at(t) == vt && ok(t, 0x900) && same_name(group_name(t), name) { r = t; } });
    r
}
/// A character's own position, read the way sv_save stores it (vfunc 0x190); the group's (+0x44) can lie in another frame.
unsafe fn own_pos(t: usize) -> [f32; 3] {
    let mut m = [0u8; 52]; let mut q = [0f32; 4];
    let get: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) = core::mem::transmute(u32at(u32at(t) + 0x190));
    get(t, m.as_mut_ptr(), q.as_mut_ptr());
    [q[0], q[1], q[2]]
}
unsafe fn group_pos(t: usize) -> [f32; 3] { let g = u32at(t + 0x44); if ok(g, 0x14) { pos3(g + 8) } else { [f32::NAN; 3] } }
unsafe fn load_diff_report() {
    let nv = match &NAV { Some(n) => n, None => return };
    let ck = &*core::ptr::addr_of!(SV_CK);
    let hd = &*core::ptr::addr_of!(SV_HEAD);
    let live = &*core::ptr::addr_of!(SV_LIVE);
    if !ck.valid { return; }
    RPT_N = 0; let mut n = 0usize;
    rs(b"Load diff: the save that was loaded vs the level 8 s after the load (positions in cm)\r\n");
    let h = hero(nv);
    if h != 0 && ok(h, 0x3040) {
        let p = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
        let d = d3(&p, &ck.pos);
        if !(d < 150.0) { rs(b"47: "); rint(d as i64); rs(b" cm from his saved spot "); rpos(&ck.pos); rs(b", now "); rpos(&p); rs(b"\r\n"); n += 1; }
        let hp = ((h + 0x3024) as *const i32).read_unaligned();
        if hp != ck.hp { rs(b"47: health "); rint(hp as i64); rs(b", saved "); rint(ck.hp as i64); rs(b"\r\n"); n += 1; }
        if ck.dress[0] != 0 && !crate::checkpoint::dress_is(h, &ck.dress) { rs(b"47: outfit not the saved "); rs(&ck.dress); rs(b"\r\n"); n += 1; }
        let grp = items_group(nv);
        if grp != 0 && ck.ni != usize::MAX {
            let mut ws = [0usize; 64];
            let k = inventory(nv, h, &mut ws);
            let mut used = [false; 64];
            for i in 0..ck.ni.min(MAX_ITEMS) {
                match (0..k).find(|&x| !used[x] && same_name(obj_name(template_of(grp, ws[x])), &ck.items[i].tmpl)) {
                    Some(x) => used[x] = true,
                    None => { rs(b"47: missing item "); rs(&ck.items[i].tmpl); rs(b"\r\n"); n += 1; }
                }
            }
            for x in 0..k { if !used[x] && cstr_at(obj_name(template_of(grp, ws[x])), 48).is_some() { rs(b"47: extra item "); if let Some(s) = cstr_at(obj_name(template_of(grp, ws[x])), 48) { rs(s); } rs(b"\r\n"); n += 1; } }
        }
    } else { rs(b"47: not found\r\n"); n += 1; }
    for i in 0..ck.n.min(MAX_DEAD) {
        let dd = &ck.dead[i];
        // the character the load gave this body (checkpoint.rs CK_BODY: names can be shared), else the first of the name
        let tb = (*core::ptr::addr_of!(crate::checkpoint::CK_BODY))[i];
        let t = if tb != 0 && ok(tb, 0x900) && same_name(group_name(tb), &dd.name) { tb } else { tlo_named(nv, &dd.name) };
        if t == 0 { rs(&dd.name); rs(b": dead at the save, not in the level now\r\n"); n += 1; continue; }
        if *((t + 0x76e) as *const u8) == 0 { rs(&dd.name); rs(b": dead at the save, ALIVE now\r\n"); n += 1; continue; }
        let p = group_pos(t);
        if !p.iter().all(|v| v.is_finite()) { rs(b"body of "); rs(&dd.name); rs(b": position not finite (GONE) "); rpos(&p); rs(b"\r\n"); n += 1; }
        else { let d = d3(&p, &dd.pos); if d > 150.0 { rs(b"body of "); rs(&dd.name); rs(b": "); rint(d as i64); rs(b" cm from where it lay "); rpos(&dd.pos); rs(b", now "); rpos(&p); rs(b"\r\n"); n += 1; } }
    }
    for i in 0..(hd.nl as usize).min(MAX_LIVE) {
        let lv = &live[i];
        let t = tlo_named(nv, &lv.name);
        if t == 0 { rs(&lv.name); rs(b": alive at the save, not in the level now\r\n"); n += 1; continue; }
        if *((t + 0x76e) as *const u8) != 0 { rs(&lv.name); rs(b": alive at the save, DEAD now\r\n"); n += 1; continue; }
        let p = own_pos(t);
        if !p.iter().all(|v| v.is_finite()) { rs(&lv.name); rs(b": position not finite "); rpos(&p); rs(b"\r\n"); n += 1; continue; }
        let d = d3(&p, &lv.pos);
        // 10 m: a walker covers 8-9 m in 8 s (playtest 019's load_diff_091522: all 18 listed at 5.5-9 m were patrols,
        // the chef, Zun on their routes - placed at the saved spot, then walking; nobody standing was off)
        if d > 1000.0 { rs(&lv.name); rs(b": "); rint(d as i64); rs(b" cm from the saved spot (8 s walking allowed: 10 m)\r\n"); n += 1; }
        let ns = lv.state.iter().position(|&c| c == 0).unwrap_or(64);
        if ns > 0 { if let Some(cur) = script_state(t) { if cur != &lv.state[..ns] {
            rs(&lv.name); rs(b": state "); rs(&lv.state[..ns]); rs(b" at the save, "); rs(cur); rs(b" now (may have moved on)\r\n");
        } } }
    }
    rs(b"differences (not counting state lines): "); rint(n as i64); rs(b"\r\n");
    let mut ok_w = crate::playtest::pt_write_report(b"load_diff_", &(&*core::ptr::addr_of!(RPT))[..RPT_N]);
    if !ok_w {                                     // no Feedback folder (playtest logging off): next to the saves
        let mut path = [0u8; 300];
        if sv_path(&mut path, level_print(nv) as u32, 98, b"diff.txt", true) != 0 {
            ok_w = file_io(&path, true, &[(core::ptr::addr_of_mut!(RPT) as *mut u8, RPT_N)]);
        }
    }
    SV_DIFF_N.store(n.min(0xffff) | ((SV_DIFF_N.load(SeqCst) >> 16) + ok_w as usize) << 16, SeqCst);
}


// ---------------------------------------------------------------- patrol watchdog after a load
// C4_1's patrol chains can deadlock (the officer's WaitForFollower loops for good while no soldier has died; a soldier's
// WalkToWayPoint waits while its leader is near). Every 4 s for 6 rounds after a load: a patrol character that has not
// moved 20 cm since the last round and sits in one of those waiting states gets the same restart guard_state gives at the load
// (officer -> Initialization, soldier -> WaitForLeader). Characters that really stand and wait lose nothing by it.
static SV_PK_AT: AtomicUsize = AtomicUsize::new(0);
static PK_ROUND: AtomicUsize = AtomicUsize::new(0);
static PK_KICKS: AtomicUsize = AtomicUsize::new(0);
static mut PK_T: [usize; 128] = [0; 128];
static mut PK_P: [[f32; 3]; 128] = [[0.0; 3]; 128];
static mut PK_N: usize = 0;
#[no_mangle]
pub extern "system" fn c47menu_sv_patrol_kicks() -> usize { PK_KICKS.load(SeqCst) }
unsafe fn patrol_kick() {
    let nv = match &NAV { Some(n) => n, None => return };
    let vt = rl(nv, VT_TLO);
    let (old_t, old_p, old_n) = (PK_T, PK_P, PK_N);
    PK_N = 0;
    let mut waiting = [false; 128];
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 0 || !has_skeleton(t) { return; }
        let st = match script_state(t) { Some(s) => s, None => return };
        let patrol = st.windows(13).any(|w| w == b"PatrolSoldier") || st.windows(13).any(|w| w == b"PatrolOfficer");
        let patrol = patrol || st.windows(12).any(|w| w == b"PlaneSoldier");
        if !patrol || PK_N >= 128 { return; }
        let p = group_pos(t);
        if !p.iter().all(|v| v.is_finite()) { return; }
        if let Some(j) = (0..old_n).find(|&j| old_t[j] == t) {
            if d3(&old_p[j], &p) < 20.0 {
                let mut buf = [0u8; 64]; let k = st.len().min(63); buf[..k].copy_from_slice(&st[..k]);
                let g = guard_state(&buf);
                if g != buf {
                    let n = g.iter().position(|&c| c == 0).unwrap_or(64);
                    if set_state(t, &g[..n], true, b"") { PK_KICKS.fetch_add(1, SeqCst); }
                } else if st.ends_with(b".WaitForLeader") && PK_N < 128 { waiting[PK_N] = true; }
            }
        }
        PK_T[PK_N] = t; PK_P[PK_N] = p; PK_N += 1;
    });
    // a soldier standing in WaitForLeader (its walk command came and went before the load): its leader re-sends it by
    // entering WalkToWayPoint. The leader is not readable here, so the nearest other patrol character is kicked.
    for i in 0..PK_N {
        if !waiting[i] { continue; }
        let mut best = usize::MAX; let mut bd = 3000.0f32;
        for j in 0..PK_N { if j != i { let d = d3(&PK_P[i], &PK_P[j]); if d < bd { bd = d; best = j; } } }
        if best == usize::MAX { continue; }
        let t = PK_T[best];
        if let Some(st) = script_state(t) {
            if let Some(d) = st.iter().rposition(|&c| c == b'.') {
                if st.ends_with(b".WaitForLeader") || st.ends_with(b".WalkToWayPoint") {
                    let mut g = [0u8; 64]; let to = b"WalkToWayPoint";
                    if d + 1 + to.len() < 64 { g[..d + 1].copy_from_slice(&st[..d + 1]); g[d + 1..d + 1 + to.len()].copy_from_slice(to);
                        if set_state(t, &g[..d + 1 + to.len()], true, b"") { PK_KICKS.fetch_add(1, SeqCst); } }
                }
            }
        }
    }
    if PK_ROUND.fetch_add(1, SeqCst) < 6 { SV_PK_AT.store(now().wrapping_add(4_000) as usize | 1, SeqCst); }
}

static SV_ITEMS_AT: AtomicUsize = AtomicUsize::new(0);
static SV_HELD_TRY: AtomicUsize = AtomicUsize::new(0);           // held-item restore retries this load

static SV_F5: AtomicUsize = AtomicUsize::new(0);                   // tests: how far the last F5 got (1 key, 2 pointer / laptop, 3 busy, 4 dead / no hero, 5 thumbnail asked, 6 WM 7 reached)
#[no_mangle]
pub extern "system" fn c47menu_sv_f5() -> usize { SV_F5.load(SeqCst) }


// ---------------------------------------------------------------- walkers whose engine walk was cancelled by the load (re-h2-walkers.md)
// The fresh level's walker (placed by a load) has a path (TLO +0x8c5; +8 count, +0xc points of 16 bytes: arc length, x, y, z). The load's placement
// cancels the engine walk without telling a script that waits for OBS_PATHFINISHED (C1_4's waiters, the herbalist: they idle for ever).
// Read just BEFORE the placement (pw_fresh; nothing is saved in the file): the path END of the walk the script waits on and the gait (+0x8ee: 1 walk, 0xc run). 2.5 s after a load, a
// living walker with a skeleton, NO path now and a waiting observer (+0xa43) is sent to that end by the script native itself
// (WalkToAbsolute 0xfdfebd0 / RunToAbsolute 0xfdfee20, thiscall(tlo, &pos): gait, request, and on arrival OBS_PATHFINISHED to the waiter);
// standing within 50 cm already, he gets the result handler (+0x7db = 0, vfunc 0x884) instead. Never touches a character with a path.
static SV_PW_AT: AtomicUsize = AtomicUsize::new(0);
static mut PW_END: [[f32; 5]; MAX_LIVE] = [[0.0; 5]; MAX_LIVE];                  // x, y, z, 1 = had a path, gait
static PW_DBG: AtomicUsize = AtomicUsize::new(0);                                 // tests: saved paths | walks started << 8 | handlers fired << 16 | skipped << 24
#[no_mangle]
pub extern "system" fn c47menu_sv_pw() -> usize { PW_DBG.load(SeqCst) }
static mut PW_WHY: [u8; MAX_LIVE] = [0; MAX_LIVE];      // tests: why pw_fresh took no end (1 no +0x941, 2 no path, 3 no observer, 4 bad count, 5 taken)
#[no_mangle]
pub extern "system" fn c47menu_sv_pw_why(tlo: usize) -> usize {      // tests: slot | why << 8 | pw_restore's verdict << 16 for a character (0xffff = unknown)
    unsafe { let tl = &*core::ptr::addr_of!(SV_CAP_TLO); for i in 0..MAX_LIVE { if tl[i] == tlo && tlo != 0 {
        return i | (PW_WHY[i] as usize) << 8 | (PW_VERD[i] as usize) << 16; } } }
    0xffff
}
static mut PW_VERD: [u8; MAX_LIVE] = [0; MAX_LIVE];      // pw_restore: 1 dead / no skeleton, 2 has a path, 3 no observer, 4 walk, 5 handler
unsafe fn pw_fresh(t: usize, i: usize) {
    if i >= MAX_LIVE { return; }
    let e = &mut (*core::ptr::addr_of_mut!(PW_END))[i];
    *e = [0.0; 5];
    let path = u32at(t + 0x8c5);
    let why = &mut (*core::ptr::addr_of_mut!(PW_WHY))[i];
    *why = if u32at(t + 0x941) == 0 { 1 } else if path == 0 || !ok(path, 0x14) { 2 } else if u32at(t + 0xa43) == 0 { 3 } else { 4 };
    if *why != 4 { return; }
    let cnt = u32at(path + 8) as usize;
    if cnt == 0 || cnt > 4096 || !ok(path + 0xc, 16 * cnt) { return; }
    *why = 5;
    let last = path + 0xc + 16 * (cnt - 1);
    *e = [f32at(last + 4), f32at(last + 8), f32at(last + 12), 1.0, u32at(t + 0x8ee) as f32];
    // playtest 021 (C1_4): the chef's / waiters' paths gave ends of (0, 0, 0), (0, 0, 2), (2.9e26, 0, 0) - another layout read as
    // points - and the load sent the waiters there: out of the restaurant's front door to the street. A real path starts where he
    // stands (the walk just began, read before the placement): its first point within 10 m of him, every point a sane coordinate.
    let first = path + 0xc;
    let me = own_pos(t);
    let sane = |v: f32| v.is_finite() && v.abs() < 1e6;
    let real = sane(e[0]) && sane(e[1]) && sane(e[2]) && sane(f32at(first + 4)) && sane(f32at(first + 8)) && sane(f32at(first + 12))
        && d3(&me, &[f32at(first + 4), f32at(first + 8), f32at(first + 12)]) < 1000.0;
    if !real { for k in 0..16 { PW_RAW[i][k] = u32at(path + 4 * k) as u32; } *why = 6; *e = [0.0, 0.0, 0.0, 2.0, u32at(t + 0x8ee) as f32]; }   // a path of another layout (pointers, not points): the end is unknown, the walk is still owed
}

#[no_mangle]
pub extern "system" fn c47menu_sv_pw_end(slot: usize, k: usize) -> usize { if slot < MAX_LIVE && k < 5 { unsafe { PW_END[slot][k].to_bits() as usize } } else { 0 } }
static mut PW_RAW: [[u32; 16]; MAX_LIVE] = [[0; 16]; MAX_LIVE];      // tests: the unreadable end's raw words + the point count
#[no_mangle]
pub extern "system" fn c47menu_sv_pw_raw(slot: usize, k: usize) -> usize { if slot < MAX_LIVE && k < 16 { unsafe { PW_RAW[slot][k] as usize } } else { 0 } }
unsafe fn pw_restore() {
    let nv = match &NAV { Some(n) => n, None => return };
    let nl = (*core::ptr::addr_of!(SV_HEAD)).nl as usize;
    let cur = &*core::ptr::addr_of!(SV_CAP_TLO);
    let ends = &*core::ptr::addr_of!(PW_END);
    let vt = rl(nv, VT_TLO);
    let (mut had, mut walks, mut fired, mut skip) = (0usize, 0usize, 0usize, 0usize);
    for i in 0..nl.min(MAX_LIVE) {
        if ends[i][3] < 1.0 { continue; }
        had += 1;
        let t = cur[i];
        if t == 0 || !ok(t, 0xa50) || u32at(t) != vt || *((t + 0x76e) as *const u8) != 0 || u32at(t + 0x1f6) == 0 { PW_VERD[i] = 1; continue; }
        if u32at(t + 0x8c5) != 0 { PW_VERD[i] = 2; skip += 1; continue; }
        if u32at(t + 0xa43) == 0 { PW_VERD[i] = 3; skip += 1; continue; }
        let from = own_pos(t);
        let end = [ends[i][0], ends[i][1], ends[i][2]];
        if ends[i][3] == 1.0 && d3(&from, &end) > 50.0 {      // 2.0: end unknown (another path layout): the result handler lets the script go on to its next step
            let run = ends[i][4] as u32 == 0xc;
            let f: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(rl(nv, if run { 0x0fdf_ee20 } else { 0x0fdf_ebd0 }));
            f(t, end.as_ptr()); walks += 1; PW_VERD[i] = 4;
        } else {
            *((t + 0x7db) as *mut u32) = 0;
            let f: unsafe extern "thiscall" fn(usize) = core::mem::transmute(u32at(u32at(t) + 0x884));
            f(t); fired += 1; PW_VERD[i] = 5;
        }
    }
    PW_DBG.store(had.min(255) | walks.min(255) << 8 | fired.min(255) << 16 | skip.min(255) << 24, SeqCst);
    // the others: a character that waits for a walk's result (+0x7db) with no walk going (C1_4's bartender: his walk was cancelled before
    // the fresh level's script had started it, so nothing was read) - noted now, looked at again in 8 s (pw_sweep)
    let pos = &mut *core::ptr::addr_of_mut!(PW_POS);
    let mut any = false;
    for i in 0..nl.min(MAX_LIVE) {
        pos[i][3] = 0.0;
        let t = cur[i];
        if t == 0 || !ok(t, 0xa50) || u32at(t) != vt || *((t + 0x76e) as *const u8) != 0 || u32at(t + 0x1f6) == 0 { continue; }
        if pw_waits(t) { let p = own_pos(t); pos[i] = [p[0], p[1], p[2], 1.0]; any = true; }
    }
    if any { SV_PW2_AT.store(now().wrapping_add(8_000) as usize | 1, SeqCst); }
}
static mut PW_DELTA: [f32; MAX_LIVE] = [0.0; MAX_LIVE];
static SV_PW2_AT: AtomicUsize = AtomicUsize::new(0);
static mut PW_POS: [[f32; 4]; MAX_LIVE] = [[0.0; 4]; MAX_LIVE];
static PW_SWEPT: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_sv_pw_sweep() -> usize { PW_SWEPT.load(SeqCst) }
/// Waits for a walk's result (+0x7db == 1; 0xff = nothing pending, which every guard at his post and the Madam show in a no-load run) with no path going and a script observer, outside a dialog / cut sequence.
unsafe fn pw_waits(t: usize) -> bool {
    if *((t + 0x7db) as *const u8) != 1 || u32at(t + 0x8c5) != 0 || u32at(t + 0xa43) == 0 || u32at(t + 0x941) == 0 { return false; }
    match script_state(t) {
        Some(s) => !(s.windows(4).any(|w| w == b"Wait") || s.windows(6).any(|w| w == b"Dialog") || s.windows(6).any(|w| w == b"CutSeq") || s.windows(8).any(|w| w == b"Cutscene" || w == b"CutScene")),
        None => false,
    }
}
unsafe fn pw_sweep() {
    let nv = match &NAV { Some(n) => n, None => return };
    let nl = (*core::ptr::addr_of!(SV_HEAD)).nl as usize;
    let cur = &*core::ptr::addr_of!(SV_CAP_TLO);
    let pos = &*core::ptr::addr_of!(PW_POS);
    let vt = rl(nv, VT_TLO);
    let mut n = 0usize;
    for i in 0..nl.min(MAX_LIVE) {
        if pos[i][3] != 1.0 { continue; }
        let t = cur[i];
        if t == 0 || !ok(t, 0xa50) || u32at(t) != vt || *((t + 0x76e) as *const u8) != 0 || u32at(t + 0x1f6) == 0 { continue; }
        if !pw_waits(t) { continue; }
        let p = own_pos(t);
        if d3(&p, &[pos[i][0], pos[i][1], pos[i][2]]) > 30.0 { continue; }     // he moved: not stuck
        *((t + 0x7db) as *mut u8) = 0;
        let f: unsafe extern "thiscall" fn(usize) = core::mem::transmute(u32at(u32at(t) + 0x884));
        f(t); n += 1;
    }
    PW_SWEPT.fetch_add(n, SeqCst);
}
