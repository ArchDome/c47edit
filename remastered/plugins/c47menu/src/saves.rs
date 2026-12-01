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
const VERSION: u32 = 1;
const MAX_SLOTS: usize = 100;
const MAX_LIVE: usize = 160;
const TW: usize = 160;
const TH: usize = 90;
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
pub(crate) struct Live { name: [u8; 48], pos: [f32; 3], mtx: [u8; 36] }

static mut SV_CK: Ck = Ck { valid: false, pos: [0.0; 3], mtx: [0; 36], hp: 0, ar: 0, dress: [0; 48], n: 0,
    dead: [const { Dead { name: [0; 48], pos: [0.0; 3], mtx: [0; 36] } }; MAX_DEAD],
    ni: usize::MAX, items: [const { Item { tmpl: [0; 48], ammo: 0 } }; MAX_ITEMS] };
static mut SV_LIVE: [Live; MAX_LIVE] = [const { Live { name: [0; 48], pos: [0.0; 3], mtx: [0; 36] } }; MAX_LIVE];
static mut SV_HEAD: Head = HEAD0;
static mut SHOT: [u8; TW * TH * 3] = [0; TW * TH * 3];      // last mission frame, RGB, bottom row first (GL order)
static mut VIEW: [u8; TW * TH * 3] = [0; TW * TH * 3];      // the selected save's thumbnail
static mut BMP: [u8; 54 + TW * TH * 3] = [0; 54 + TW * TH * 3];
static mut ROW: [u8; 3 * 8192] = [0; 3 * 8192];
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
static SV_LOADING: AtomicUsize = AtomicUsize::new(0);      // 1 restart asked, 2 checkpoint replay running, 3 living due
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
fn say(id: usize) { SV_MSG.store(id, SeqCst); SV_MSG_UNTIL.store(now().wrapping_add(2000) as usize, SeqCst); }
fn msg_text(id: usize) -> &'static [u8] {
    match id {
        MSG_SAVED => b"Game saved\0", MSG_FULL => b"All save slots are full - overwrite or delete one\0",
        MSG_NONE_LEFT => b"No saves left in this mission\0", MSG_PRO => b"Professional: no saves\0",
        MSG_LOADING => b"Loading the save\0", MSG_AGAIN_OW => b"Press again to overwrite this save\0",
        MSG_AGAIN_DEL => b"Press again to delete this save\0", MSG_DELETED => b"Save deleted\0",
        MSG_FAILED => b"That save could not be loaded\0", MSG_AUTO => b"Autosaved\0", MSG_LOADED => b"Save loaded\0",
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
    h.magic == MAGIC && h.ver == VERSION && h.level == level && h.ck_size as usize == core::mem::size_of::<Ck>()
        && h.live_size as usize == core::mem::size_of::<[Live; MAX_LIVE]>() && h.nl as usize <= MAX_LIVE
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

unsafe fn free_slot() -> Option<usize> {
    let list = &*core::ptr::addr_of!(LIST);
    (1..MAX_SLOTS).find(|&s| !list[..LIST_N].iter().any(|h| h.slot as usize == s))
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
    if !file_io(&path, false, &[(b.as_mut_ptr(), b.len())]) || b[0] != b'B' || b[18] as usize != TW { return; }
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
        nl += 1;
    });
    let level = level_print(nv) as u32;
    let used = if slot == 0 { SV_USED.load(SeqCst) } else { SV_USED.load(SeqCst) + 1 };
    let h = &mut *core::ptr::addr_of_mut!(SV_HEAD);
    *h = HEAD0;
    h.magic = MAGIC; h.ver = VERSION; h.level = level; h.diff = SV_DIFF.load(SeqCst) as u32; h.used = used as u32;
    h.slot = slot as u32; h.ck_size = core::mem::size_of::<Ck>() as u32;
    h.live_size = core::mem::size_of::<[Live; MAX_LIVE]>() as u32; h.nl = nl as u32;
    let lt = k32(b"GetLocalTime");
    if lt != 0 { let lt: FnLocalTime = core::mem::transmute(lt); lt(&mut h.time); }
    let mut path = [0u8; 300];
    if sv_path(&mut path, level, slot, b"sav", true) == 0 { return false; }
    let written = file_io(&path, true, &[(h as *mut Head as *mut u8, core::mem::size_of::<Head>()),
        (ck as *mut Ck as *mut u8, core::mem::size_of::<Ck>()), (live.as_mut_ptr() as *mut u8, core::mem::size_of::<[Live; MAX_LIVE]>())]);
    if !written { return false; }
    if sv_path(&mut path, level, slot, b"bmp", false) != 0 { bmp_write(&path); }
    SV_USED.store(used, SeqCst);
    SV_DBG.fetch_add(1, SeqCst);
    true
}

/// Read `slot` of this mission and start loading it (the checkpoint route). true = started.
unsafe fn sv_load(hwnd: usize, slot: usize) -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let level = level_print(nv) as u32;
    let mut path = [0u8; 300];
    if sv_path(&mut path, level, slot, b"sav", false) == 0 { SV_ERR.store(2, SeqCst); return false; }
    let h = &mut *core::ptr::addr_of_mut!(SV_HEAD);
    let ck = &mut *core::ptr::addr_of_mut!(SV_CK);
    let live = &mut *core::ptr::addr_of_mut!(SV_LIVE);
    *h = HEAD0;
    if !file_io(&path, false, &[(h as *mut Head as *mut u8, core::mem::size_of::<Head>())]) || !head_ok(h, level) { SV_ERR.store(3 | (level as usize & !0xff), SeqCst); return false; }
    if !file_io(&path, false, &[(h as *mut Head as *mut u8, core::mem::size_of::<Head>()),
        (ck as *mut Ck as *mut u8, core::mem::size_of::<Ck>()), (live.as_mut_ptr() as *mut u8, core::mem::size_of::<[Live; MAX_LIVE]>())]) { SV_ERR.store(4, SeqCst); return false; }
    if !ck.valid || ck.n > MAX_DEAD || (ck.ni != usize::MAX && ck.ni > MAX_ITEMS) { SV_ERR.store(5, SeqCst); return false; }
    // the slot becomes the in-memory checkpoint (a later respawn goes back here); c47_checkpoint.bin is not touched
    core::ptr::copy_nonoverlapping(ck as *const Ck, core::ptr::addr_of_mut!(CK), 1);
    CK_LEVEL.store(level as usize, SeqCst);
    SV_LOAD_USED.store(h.used as usize, SeqCst);
    SV_LOADING.store(1, SeqCst); SV_LOAD_AT.store(now().wrapping_add(15_000) as usize, SeqCst);
    if !ck_load(hwnd) { SV_LOADING.store(0, SeqCst); SV_ERR.store(6 | (RS_STATE.load(SeqCst) << 4), SeqCst); return false; }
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
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 0 { return; }
        let nm = group_name(t);
        if let Some(i) = (0..nl).find(|&i| same_name(nm, &live[i].name)) { place(t, &live[i].mtx, &live[i].pos); placed += 1; }
    });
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
    if SV_UP.load(SeqCst) == 0 { return false; }
    let sel = SV_SEL.load(SeqCst);
    match a {
        Action::Up => { if sel > 0 { select(sel - 1); } }
        Action::Down => { select(sel + 1); }
        Action::PagePrev => { select(sel.saturating_sub(ROWS)); }
        Action::PageNext => { select(sel + ROWS); }
        Action::Left | Action::Right => {
            if row_save(sel).is_some() {
                let ow = can_save() && row_save(sel).map_or(false, |hd| hd.slot != 0);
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
                    match free_slot() {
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
                        if hd.slot != 0 && can_save() && sv_save(hd.slot as usize) { say(MSG_SAVED); } else { say(MSG_NONE_LEFT); }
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
        SV_LOADING.store(0, SeqCst); sv_place_living();
    } else if wp == 3 {
        let nv = match &NAV { Some(n) => n, None => return };
        if SV_UP.load(SeqCst) == 0 && pointer(nv).is_none() && !laptop_up() && sv_save(0) { say(MSG_AUTO); }
    } else if wp == 4 {
        let _ = h;
        open_screen();
    }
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
        if h != SV_HERO.swap(h, SeqCst) && h != 0 && SV_LOADING.load(SeqCst) == 0 && CK_PHASE.load(SeqCst) == 0 && SV_PEND.load(SeqCst) == 0 {
            SV_USED.store(0, SeqCst);
            SV_AUTO_AT.store(t.wrapping_add(SV_AUTO_MS.load(SeqCst) as u32) as usize, SeqCst);
        }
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
struct Gx { read: FnReadPixels, read_buf: FnGl1, draw: FnDrawPixels, zoom: FnGl2f, rect: FnRectf, enable: FnGl1, blend: FnBlend }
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
        GX = Some(Gx { read: core::mem::transmute(f[0]), read_buf: core::mem::transmute(f[1]), draw: core::mem::transmute(f[2]),
            zoom: core::mem::transmute(f[3]), rect: core::mem::transmute(f[4]), enable: core::mem::transmute(f[5]),
            blend: core::mem::transmute(f[6]) });
    }
    (*core::ptr::addr_of!(GX)).as_ref()
}

/// The back buffer (the frame about to be shown) sampled down into SHOT.
unsafe fn shoot(g: &Gl, x: &Gx, cw: i32, ch: i32) {
    let w = cw.min(8192);
    let s = &mut *core::ptr::addr_of_mut!(SHOT);
    let row = &mut *core::ptr::addr_of_mut!(ROW);
    (g.push_cattrib)(1);                                         // GL_CLIENT_PIXEL_STORE_BIT
    for (p, v) in [(0x0d05u32, 1i32), (0x0d02, 0), (0x0d03, 0), (0x0d04, 0)] { (g.pixel_store)(p, v); }   // PACK_*
    (g.push_attrib)(0x20);                                       // GL_PIXEL_MODE_BIT (the read buffer)
    (x.read_buf)(0x0405);                                        // GL_BACK
    for ty in 0..TH {
        let sy = ((2 * ty + 1) as i32 * ch) / (2 * TH as i32);
        (x.read)(0, sy, w, 1, 0x1907, 0x1401, row.as_mut_ptr());  // GL_RGB, GL_UNSIGNED_BYTE
        for tx in 0..TW {
            let sx = (((2 * tx + 1) as i32 * w) / (2 * TW as i32)) as usize;
            let (d, o) = (3 * (ty * TW + tx), 3 * sx);
            s[d] = row[o]; s[d + 1] = row[o + 1]; s[d + 2] = row[o + 2];
        }
    }
    (g.pop_attrib)();
    (g.pop_cattrib)();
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
                if hd.slot == 0 { tx.s(b"Autosave   "); } else { tx.s(b"Save ").num(hd.slot as usize, 2).s(b"   "); }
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
    (g.raster)(px, py);
    (x.zoom)(zw, zw);
    (x.draw)(TW as i32, TH as i32, 0x1907, 0x1401, core::ptr::addr_of!(VIEW) as *const u8);
    (x.zoom)(1.0, 1.0);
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
    let x = match gx() { Some(x) => x, None => return };
    let mut rc = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut rc) == 0 || rc[2] < 64 || rc[3] < 48 { return; }
    let t = now();
    let want = SV_SHOT_NOW.load(SeqCst);
    if want != 0 {
        shoot(g, x, rc[2], rc[3]);
        SV_SHOT_AT.store(t as usize, SeqCst); SV_SHOT_NOW.store(0, SeqCst);
        if want == 2 { if let Some(nv) = &NAV { if let Some(p) = nv.post { p(SV_HWND.load(SeqCst), WM_SV, 4, 0); } } }
    } else if SV_UP.load(SeqCst) == 0 && t.wrapping_sub(SV_SHOT_AT.load(SeqCst) as u32) >= SV_THUMB_MS.load(SeqCst) as u32 {
        SV_SHOT_AT.store(t as usize, SeqCst);
        let in_mission = SV_HERO.load(SeqCst) != 0 && CK_PHASE.load(SeqCst) == 0 && RS_STATE.load(SeqCst) == 0
            && SV_LOADING.load(SeqCst) == 0 && !laptop_up() && match &NAV { Some(nv) => pointer(nv).is_none(), None => false };
        if in_mission { shoot(g, x, rc[2], rc[3]); }
    }
    if SV_UP.load(SeqCst) != 0 { draw_screen(g, x, hdc, rc[2], rc[3]); return; }
    let id = SV_MSG.load(SeqCst);
    if id != 0 {
        if due(SV_MSG_UNTIL.load(SeqCst), t) { SV_MSG.store(0, SeqCst); } else { ov_draw(g, hdc, msg_text(id)); }
    }
}
