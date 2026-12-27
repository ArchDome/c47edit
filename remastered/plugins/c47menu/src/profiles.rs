//! c47menu: player profiles (feature `profiles`, ini [Profiles] Enabled=1, default off; tasks/notes/profiles.md,
//! research: tasks/notes/re-profiles.md on branch re-objectives).
//!
//! C47 already has profiles (Hitman.sav, encrypted): the profile list is the laptop state StateLoadGame (vtable
//! 0x0feb7b94; commands 0x2711 OK -> vfunc 0xbc = 0xfd3c870, 0x2713 New -> StateNewGame, 0x2714 Delete -> the stock
//! "Confirm" box, 0x2715 confirmed -> vfunc 0xc8 = 0xfd3c9e0 deletes the selected profile, name at +0xda). Picking or
//! creating one sets the string `strCurrentProfile` in the global store (ZSysInterface+0x59 vfunc 0x2c; read with
//! store vfunc 0xc4(name, 0) = exists, 0xb0(name, 2) = char*).
//!
//! Here:
//!   - profile key = that name, sanitised to a folder name (letters, digits, - _; others -> _, max 32; a changed name
//!     gets ~xxxx = 4 hex of its FNV hash, so two names never share a folder). Data: <game>\C47Saves\<key>\.
//!   - first menu start of a session ([Profiles] PickAtStart=1): sStateOverride = [Profiles] ListState (default
//!     StateLoadGame) before the main menu's laptop starts (0xfd2dcb0 switches to it and deletes it), so the profile
//!     list comes first. Esc from it = the normal main menu.
//!   - the stock confirmed delete (slot +0xc8 wrapped): the profile's folder is renamed <key>.deleted[-n] (never
//!     removed).
//!   - first pick with no C47Saves\profiles.ini yet: the flat old saves (C47Saves\m*.*) MOVE into that profile.
//!   - saves.rs (saves session's file) calls `pf_append_dir` in sv_path to put saves in the profile folder (the change
//!     is listed in profiles.md; not made here: saves.rs is locked).
//!   - a mission ended well (rating.rs rt_screen_begin): best time / best rating per mission and difficulty in
//!     times.ini, the time trophy tier in trophies.ini (thresholds: c47menu.ini [ProfileTrophies] <tag>_<diff> or
//!     <tag> = gold,silver,bronze seconds); drawn on the rating screen (rt_panel -> pf_panel).
//!     Silent / Badass Assassin earned: progress.ini [<tag>] SA_<diff> / BA_<diff> = 1, write-once (meta progression).
//!   - flags for challenges / achievements: `pf_flag` / `pf_has_flag` (flags.ini), for the code that awards them.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_LIST: usize = 0x0feb_7b94;          // StateLoadGame (the profile list)
const SLOT_DELETE: usize = 0xc8;
const DELETE_FN: usize = 0x0fd3_c9e0;
const SEL_NAME: usize = 0xda;                // the list's selected name (char*), as the Delete command reads it

pub(crate) static PF_ON: AtomicUsize = AtomicUsize::new(0);
static PF_PICK: AtomicUsize = AtomicUsize::new(1);
static PF_ASKED: AtomicUsize = AtomicUsize::new(0);         // sStateOverride written this session
static PF_FRAMES: AtomicUsize = AtomicUsize::new(0);
static PF_PINNED: AtomicUsize = AtomicUsize::new(0);        // a test picked a profile (c47menu_profile_pick): keep it
static PF_DBG: AtomicUsize = AtomicUsize::new(0);           // tests: picks | deletes << 8 | migrated files << 16 | asked << 31
static mut PF_LIST: [u8; 32] = [0; 32];
static mut PF_NAME: [u8; 64] = [0; 64];                     // the engine's profile name ("" = none yet)
static mut PF_KEY: [u8; 40] = [0; 40];                      // its folder name
/// The main menu's save list before any profile was picked this session: the last session's (profiles.ini [Last] Key).
/// Only the saves' folder (pf_append_dir) and the menu route's row use it; a pick clears it.
static mut PF_MENU_KEY: [u8; 40] = [0; 40];
static mut PF_ORIG_DELETE: usize = 0;
static mut PF_BASE: usize = 0;
// the last finished mission, for the rating screen
static mut PF_LAST: Last = Last { shown: false, time_ms: 0, best_ms: 0, record: false, tier: 0, limit_s: [0; 3], sa_n: 0, sa_first: false };
struct Last { shown: bool, time_ms: u32, best_ms: u32, record: bool, tier: usize, limit_s: [u32; 3], sa_n: u32, sa_first: bool }
/// Silent Assassin progress (owner idea 2026-12-12): the campaign missions; a mission counts once any difficulty's
/// BestRating_<d> in times.ini is 0 (Silent Assassin). The first SA ever shows a congratulations tip on the rating
/// screen; every mission SA = flag AllSilentAssassin (the exclusive weapon unlock reads it; weapon not chosen yet).
const MISSIONS: [&[u8]; 12] = [b"C1_1", b"C1_2", b"C1_3", b"C1_4", b"C2_1", b"C2_2", b"C3_1", b"C4_1", b"C4_2", b"C4_3", b"C5_1", b"C5_2"];

type FnModName = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
type FnPath = unsafe extern "system" fn(*const u8, usize) -> i32;
type FnMove = unsafe extern "system" fn(*const u8, *const u8) -> i32;
type FnAttr = unsafe extern "system" fn(*const u8) -> u32;
type FnFindFirst = unsafe extern "system" fn(*const u8, *mut u8) -> isize;
type FnFindNext = unsafe extern "system" fn(isize, *mut u8) -> i32;
type FnFindClose = unsafe extern "system" fn(isize) -> i32;
type FnWriteIni = unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32;
unsafe fn k32(n: &[u8]) -> usize { export(module(b"kernel32.dll"), n) }

/// Small NUL-terminated string builder (paths, ini values).
pub(crate) struct Buf { pub(crate) b: [u8; 300], pub(crate) n: usize }
impl Buf {
    pub(crate) fn new() -> Buf { Buf { b: [0; 300], n: 0 } }
    pub(crate) fn s(&mut self, x: &[u8]) -> &mut Buf { for &c in x { if c == 0 { break; } if self.n < 298 { self.b[self.n] = c; self.n += 1; } } self.b[self.n] = 0; self }
    pub(crate) fn u(&mut self, v: u32) -> &mut Buf {
        let mut t = [0u8; 10]; let mut k = 0; let mut u = v;
        if u == 0 { t[0] = b'0'; k = 1; }
        while u > 0 { t[k] = b'0' + (u % 10) as u8; u /= 10; k += 1; }
        while k > 0 { k -= 1; let c = [t[k]]; self.s(&c); }
        self
    }
    pub(crate) fn p(&self) -> *const u8 { self.b.as_ptr() }
}
fn cstr(b: &[u8]) -> &[u8] { &b[..b.iter().position(|&c| c == 0).unwrap_or(b.len())] }

/// Folder name for a profile name (see the module doc).
pub(crate) fn pf_key_for(name: &[u8], out: &mut [u8; 40]) {
    *out = [0; 40];
    let mut n = 0; let mut changed = false; let mut h: u32 = 0x811c_9dc5;
    for &c in cstr(name) {
        h = (h ^ c as u32).wrapping_mul(0x0100_0193);
        if n >= 32 { changed = true; continue; }
        let ok = c.is_ascii_alphanumeric() || c == b'-' || c == b'_';
        out[n] = if ok { c } else { changed = true; b'_' }; n += 1;
    }
    if n == 0 { out[..7].copy_from_slice(b"profile"); n = 7; changed = true; }
    if changed {
        out[n] = b'~'; n += 1;
        for i in 0..4 { let d = ((h >> (12 - 4 * i)) & 0xf) as u8; out[n] = if d < 10 { b'0' + d } else { b'a' + d - 10 }; n += 1; }
    }
}

/// <game folder>\C47Saves into `b` (no trailing backslash). false = no path.
unsafe fn saves_root(b: &mut Buf) -> bool {
    let f = k32(b"GetModuleFileNameA");
    if f == 0 { return false; }
    let f: FnModName = core::mem::transmute(f);
    let mut t = [0u8; 300];
    let n = f(0, t.as_mut_ptr(), 240) as usize;
    if n == 0 || n >= 240 { return false; }
    let mut cut = 0; let mut i = n;
    while i > 0 { i -= 1; if t[i] == b'\\' || t[i] == b'/' { cut = i + 1; break; } }
    if cut == 0 { return false; }
    b.n = 0; b.s(&t[..cut]).s(b"C47Saves");
    true
}
unsafe fn mkdir(p: &Buf) { let md = k32(b"CreateDirectoryA"); if md != 0 { let md: FnPath = core::mem::transmute(md); md(p.p(), 0); } }
unsafe fn exists(p: &Buf) -> bool { let a = k32(b"GetFileAttributesA"); if a == 0 { return false; } let a: FnAttr = core::mem::transmute(a); a(p.p()) != 0xffff_ffff }

/// The current profile's folder (<game>\C47Saves\<key>) into `b`; false = profiles off / none picked yet.
pub(crate) unsafe fn pf_dir(b: &mut Buf, mk: bool) -> bool {
    if PF_ON.load(SeqCst) == 0 || PF_KEY[0] == 0 || !saves_root(b) { return false; }
    if mk { mkdir(b); }
    b.s(b"\\").s(&*core::ptr::addr_of!(PF_KEY));
    if mk { mkdir(b); }
    true
}

/// For saves.rs sv_path: right after it appended "C47Saves" at out[..k], append "\<key>" (creating the folder when
/// `mk`) and return the new length; unchanged when profiles are off or no profile is picked yet.
pub(crate) unsafe fn pf_append_dir(out: &mut [u8; 300], k: usize, mk: bool) -> usize {
    if PF_ON.load(SeqCst) == 0 { return k; }
    let key = cstr(if PF_KEY[0] != 0 { &*core::ptr::addr_of!(PF_KEY) } else { &*core::ptr::addr_of!(PF_MENU_KEY) });
    if key.is_empty() { return k; }                                  // none picked yet, no last one: the flat folder
    if k + 2 + key.len() >= 250 { return k; }
    if mk { out[k] = 0; let b = Buf { b: *out, n: k }; mkdir(&b); }
    let mut n = k;
    out[n] = b'\\'; n += 1;
    for &c in key { out[n] = c; n += 1; }
    if mk { out[n] = 0; let b = Buf { b: *out, n }; mkdir(&b); }
    n
}

// ---------------------------------------------------------------- ini files in the profile folder
unsafe fn file(name: &[u8], b: &mut Buf) -> bool { if !pf_dir(b, true) { return false; } b.s(b"\\").s(name); true }
unsafe fn ini_get(fname: &[u8], sect: &[u8], key: &[u8], def: u32) -> u32 {
    let mut p = Buf::new();
    if !file(fname, &mut p) { return def; }
    let g = k32(b"GetPrivateProfileIntA");
    if g == 0 { return def; }
    let g: FnGetPrivateProfileIntA = core::mem::transmute(g);
    let (mut s, mut k) = (Buf::new(), Buf::new()); s.s(sect); k.s(key);
    g(s.p(), k.p(), def as i32, p.p())
}
unsafe fn ini_put(fname: &[u8], sect: &[u8], key: &[u8], val: &Buf) {
    let mut p = Buf::new();
    if !file(fname, &mut p) { return; }
    let w = k32(b"WritePrivateProfileStringA");
    if w == 0 { return; }
    let w: FnWriteIni = core::mem::transmute(w);
    let (mut s, mut k) = (Buf::new(), Buf::new()); s.s(sect); k.s(key);
    w(s.p(), k.p(), val.p(), p.p());
}

/// Other modules (notoriety.rs): an ini value in the current profile's folder (def when no profile).
pub(crate) unsafe fn pf_ini_get(fname: &[u8], sect: &[u8], key: &[u8], def: u32) -> u32 { ini_get(fname, sect, key, def) }
pub(crate) unsafe fn pf_ini_put(fname: &[u8], sect: &[u8], key: &[u8], val: &Buf) { ini_put(fname, sect, key, val) }
/// armory.rs: the current profile's name as the engine gave it (empty = profiles off / none picked yet).
pub(crate) unsafe fn pf_current_name() -> [u8; 64] { if PF_ON.load(SeqCst) == 0 || PF_KEY[0] == 0 { [0; 64] } else { PF_NAME } }
/// saves.rs sv_open_all (the main menu's Load game): no profile picked yet this session -> the last one's saves
/// (12-25: the list was empty after every start of the game until a profile was picked).
pub(crate) unsafe fn pf_menu_open() {
    if PF_ON.load(SeqCst) == 0 || PF_KEY[0] != 0 { return; }
    let mut root = Buf::new();
    let g = k32(b"GetPrivateProfileStringA");
    if g == 0 || !saves_root(&mut root) { return; }
    let g: FnGetPrivateProfileStringA = core::mem::transmute(g);
    let mut pi = Buf::new(); pi.s(&root.b[..root.n]).s(b"\\profiles.ini");
    let mut v = [0u8; 40];
    g(b"Last\0".as_ptr(), b"Key\0".as_ptr(), b"\0".as_ptr(), v.as_mut_ptr(), 39, pi.p());
    // a folder name as pf_key_for makes them, and it is there (a deleted profile's was renamed)
    if v[0] == 0 || !cstr(&v).iter().all(|c| c.is_ascii_alphanumeric() || matches!(c, b'-' | b'_' | b'~')) { return; }
    let mut d = Buf::new(); d.s(&root.b[..root.n]).s(b"\\").s(&v);
    if exists(&d) { PF_MENU_KEY = v; }
}
/// checkpoint.rs (a load from the main menu): is `name` (a row of the stock list) the profile whose saves are listed?
pub(crate) unsafe fn pf_is_current(name: &[u8; 64]) -> bool {
    if name[0] == 0 { return false; }
    let mut key = [0u8; 40]; pf_key_for(name, &mut key);
    key == if PF_KEY[0] != 0 { PF_KEY } else { PF_MENU_KEY }
}
/// A hash of the current profile key (0 = profiles off / none picked) - for caches keyed by profile.
pub(crate) unsafe fn pf_key_hash() -> usize {
    if PF_ON.load(SeqCst) == 0 || PF_KEY[0] == 0 { return 0; }
    let mut h: u32 = 0x811c_9dc5;
    for &c in cstr(&*core::ptr::addr_of!(PF_KEY)) { h = (h ^ c as u32).wrapping_mul(0x0100_0193); }
    (h as usize & 0x0fff_ffff) | 1
}

/// Challenge / achievement flags of the current profile (flags.ini [Flags] <name>=1). false when no profile.
pub(crate) unsafe fn pf_flag(name: &[u8]) -> bool {
    if PF_KEY[0] == 0 { return false; }
    let mut v = Buf::new(); v.s(b"1"); ini_put(b"flags.ini\0", b"Flags\0", name, &v); true
}
pub(crate) unsafe fn pf_has_flag(name: &[u8]) -> bool { ini_get(b"flags.ini\0", b"Flags\0", name, 0) != 0 }

// ---------------------------------------------------------------- picking
/// Game thread (SwapBuffers hook), every frame.
pub(crate) unsafe fn pf_frame() {
    if PF_ON.load(SeqCst) == 0 { return; }
    let fr = PF_FRAMES.fetch_add(1, SeqCst);
    if fr % 30 != 0 { return; }
    let Some(nv) = &NAV else { return };
    let mgr = msg_mgr(nv);
    if mgr == 0 { return; }
    let g: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x2c));
    let st = g(mgr);
    if !ok(st, 8) || !ok(u32at(st), 0xc8) { return; }
    // the list first, once per session, before the menu's laptop starts (it consumes sStateOverride)
    if PF_PICK.load(SeqCst) != 0 && PF_ASKED.swap(1, SeqCst) == 0 && PF_LIST[0] != 0 {
        let set: unsafe extern "thiscall" fn(usize, *const u8, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(st) + 0x44));
        set(st, b"sStateOverride\0".as_ptr(), core::ptr::addr_of!(PF_LIST) as *const u8, 0xd);
        PF_DBG.fetch_or(1 << 31, SeqCst);
    }
    let has: unsafe extern "thiscall" fn(usize, *const u8, u32) -> u8 = core::mem::transmute(u32at(u32at(st) + 0xc4));
    if has(st, b"strCurrentProfile\0".as_ptr(), 0) == 0 { return; }
    let get: unsafe extern "thiscall" fn(usize, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(st) + 0xb0));
    let s = get(st, b"strCurrentProfile\0".as_ptr(), 2);
    if !ok(s, 1) { return; }
    let mut nm = [0u8; 64]; let mut n = 0;
    while n < 63 && ok(s + n, 1) && *((s + n) as *const u8) != 0 { nm[n] = *((s + n) as *const u8); n += 1; }
    if n == 0 || nm == PF_NAME || PF_PINNED.load(SeqCst) != 0 { return; }
    pf_pick(&nm);
}

/// A profile became current (also a test export path).
unsafe fn pf_pick(nm: &[u8; 64]) {
    PF_NAME = *nm;
    let mut key = [0u8; 40]; pf_key_for(nm, &mut key);
    PF_KEY = key; PF_MENU_KEY = [0; 40];
    PF_DBG.fetch_add(1, SeqCst);
    let mut root = Buf::new();
    if !saves_root(&mut root) { return; }
    mkdir(&root);
    let mut pi = Buf::new(); pi.s(&root.b[..root.n]).s(b"\\profiles.ini");
    let first = !exists(&pi);
    let mut d = Buf::new(); pf_dir(&mut d, true);
    if first { migrate(&root, &d); }
    let w = k32(b"WritePrivateProfileStringA");
    if w != 0 {
        let w: FnWriteIni = core::mem::transmute(w);
        let mut v = Buf::new(); v.s(&key);
        w(b"Last\0".as_ptr(), b"Key\0".as_ptr(), v.p(), pi.p());
        let mut v = Buf::new(); v.s(nm);
        ini_put(b"profile.ini\0", b"Profile\0", b"Name\0", &v);
    }
}

/// First use: the flat saves (C47Saves\m*.*) move into the first profile's folder.
unsafe fn migrate(root: &Buf, dir: &Buf) {
    let (ff, fnx, fc, mv) = (k32(b"FindFirstFileA"), k32(b"FindNextFileA"), k32(b"FindClose"), k32(b"MoveFileA"));
    if ff == 0 || fnx == 0 || fc == 0 || mv == 0 { return; }
    let (ff, fnx, fc, mv): (FnFindFirst, FnFindNext, FnFindClose, FnMove) =
        (core::mem::transmute(ff), core::mem::transmute(fnx), core::mem::transmute(fc), core::mem::transmute(mv));
    let mut pat = Buf::new(); pat.s(&root.b[..root.n]).s(b"\\m*.*");
    let mut fd = [0u8; 320];                                     // WIN32_FIND_DATAA: attributes +0, name +44
    let h = ff(pat.p(), fd.as_mut_ptr());
    if h == -1 { return; }
    loop {
        let attr = u32::from_le_bytes([fd[0], fd[1], fd[2], fd[3]]);
        let name = cstr(&fd[44..304]);
        if attr & 0x10 == 0 && !name.is_empty() {
            let (mut a, mut b) = (Buf::new(), Buf::new());
            a.s(&root.b[..root.n]).s(b"\\").s(name); b.s(&dir.b[..dir.n]).s(b"\\").s(name);
            if mv(a.p(), b.p()) != 0 { PF_DBG.fetch_add(1 << 16, SeqCst); }
        }
        if fnx(h, fd.as_mut_ptr()) == 0 { break; }
    }
    fc(h);
}

/// The stock confirmed delete: rename that profile's folder to <key>.deleted[-n] (data kept), then delete as stock.
unsafe extern "thiscall" fn pf_delete(this: usize) {
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(PF_ORIG_DELETE);
    let mut nm = [0u8; 64];
    if ok(this, SEL_NAME + 4) {
        let s = u32at(this + SEL_NAME);
        let mut n = 0;
        while ok(s, 1) && n < 63 && ok(s + n, 1) && *((s + n) as *const u8) != 0 { nm[n] = *((s + n) as *const u8); n += 1; }
    }
    orig(this);
    if nm[0] == 0 { return; }
    let mut key = [0u8; 40]; pf_key_for(&nm, &mut key);
    let mut root = Buf::new();
    if !saves_root(&mut root) { return; }
    let mut from = Buf::new(); from.s(&root.b[..root.n]).s(b"\\").s(&key);
    if !exists(&from) { return; }
    let mv = k32(b"MoveFileA");
    if mv == 0 { return; }
    let mv: FnMove = core::mem::transmute(mv);
    for i in 0..100u32 {
        let mut to = Buf::new(); to.s(&from.b[..from.n]).s(b".deleted");
        if i > 0 { to.s(b"-").u(i); }
        if exists(&to) { continue; }
        if mv(from.p(), to.p()) != 0 { PF_DBG.fetch_add(1 << 8, SeqCst); }
        break;
    }
    if key == PF_MENU_KEY { PF_MENU_KEY = [0; 40]; }
    if nm == PF_NAME { PF_NAME = [0; 64]; PF_KEY = [0; 40]; }
}

// ---------------------------------------------------------------- best times + time trophies
const TIERS: [&[u8]; 4] = [b"\0", b"Gold\0", b"Silver\0", b"Bronze\0"];

/// rating.rs, a mission ended well (stats frozen): record the time; remember what to show on the screen.
pub(crate) unsafe fn pf_mission_done(tag: &[u8], time_s: f32, rating: usize, badass: bool) {
    PF_LAST.shown = false;
    if PF_ON.load(SeqCst) == 0 || PF_KEY[0] == 0 || tag.is_empty() || tag[0] == 0 || !(time_s > 0.0) { return; }
    let diff = (c47menu_sv_state() >> 12) & 0xf;
    let ms = (time_s * 1000.0) as u32;
    let mut sect = Buf::new(); sect.s(tag);
    let mut kb = Buf::new(); kb.s(b"BestMs_").u(diff as u32);
    let best = ini_get(b"times.ini\0", &sect.b, &kb.b, 0);
    let record = best == 0 || ms < best;
    if record { let mut v = Buf::new(); v.u(ms); ini_put(b"times.ini\0", &sect.b, &kb.b, &v); }
    let mut kr = Buf::new(); kr.s(b"BestRating_").u(diff as u32);
    let br = ini_get(b"times.ini\0", &sect.b, &kr.b, 99);
    if (rating as u32) < br { let mut v = Buf::new(); v.u(rating as u32); ini_put(b"times.ini\0", &sect.b, &kr.b, &v); }
    // progress.ini (PROPOSAL_META_PROGRESSION phase 1): Silent / Badass Assassin earned on this mission + difficulty,
    // write-once (a worse rerun or a reloaded save never takes one back); the mission list markers read it
    let one = { let mut v = Buf::new(); v.u(1); v };
    if rating == 0 { let mut k = Buf::new(); k.s(b"SA_").u(diff as u32); ini_put(b"progress.ini\0", &sect.b, &k.b, &one); }
    if badass { let mut k = Buf::new(); k.s(b"BA_").u(diff as u32); ini_put(b"progress.ini\0", &sect.b, &k.b, &one); }
    let mut kn = Buf::new(); kn.s(b"Runs_").u(diff as u32);
    let runs = ini_get(b"times.ini\0", &sect.b, &kn.b, 0);
    let mut v = Buf::new(); v.u(runs + 1); ini_put(b"times.ini\0", &sect.b, &kn.b, &v);
    // trophy: [ProfileTrophies] <tag>_<diff> = gold,silver,bronze seconds, else <tag>
    let lim = limits(tag, diff);
    let mut tier = 0;
    for i in 0..3 { if lim[i] > 0 && ms <= lim[i] * 1000 { tier = i + 1; break; } }
    if tier != 0 {
        let mut kt = Buf::new(); kt.s(b"Tier_").u(diff as u32);
        let had = ini_get(b"trophies.ini\0", &sect.b, &kt.b, 0) as usize;
        if had == 0 || tier < had { let mut v = Buf::new(); v.u(tier as u32); ini_put(b"trophies.ini\0", &sect.b, &kt.b, &v); }
    }
    let (mut sa_n, mut sa_first) = (0u32, false);
    if rating == 0 {                                                  // this mission: Silent Assassin
        sa_n = sa_count();
        if !pf_has_flag(b"FirstSilentAssassin\0") { pf_flag(b"FirstSilentAssassin\0"); sa_first = true; }
        if sa_n as usize >= MISSIONS.len() { pf_flag(b"AllSilentAssassin\0"); }
    }
    PF_LAST = Last { shown: true, time_ms: ms, best_ms: if record { ms } else { best }, record, tier, limit_s: lim, sa_n, sa_first };
}

/// How many campaign missions have a Silent Assassin best rating (any difficulty) in this profile.
unsafe fn sa_count() -> u32 {
    let mut n = 0;
    for m in MISSIONS.iter() {
        let mut sect = Buf::new(); sect.s(m);
        for d in 0..3u32 {
            let mut k = Buf::new(); k.s(b"BestRating_").u(d);
            if ini_get(b"times.ini\0", &sect.b, &k.b, 99) == 0 { n += 1; break; }
        }
    }
    n
}

/// Trophy thresholds in seconds (gold, silver, bronze; 0 = none) from c47menu.ini [ProfileTrophies].
unsafe fn limits(tag: &[u8], diff: usize) -> [u32; 3] {
    let gps = k32(b"GetPrivateProfileStringA");
    let mut out = [0u32; 3];
    if gps == 0 { return out; }
    let gps: FnGetPrivateProfileStringA = core::mem::transmute(gps);
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let mut v = [0u8; 64];
    let mut k = Buf::new(); k.s(tag).s(b"_").u(diff as u32);
    let mut n = gps(b"ProfileTrophies\0".as_ptr(), k.p(), b"\0".as_ptr(), v.as_mut_ptr(), 63, ini);
    if n == 0 { let mut k = Buf::new(); k.s(tag); n = gps(b"ProfileTrophies\0".as_ptr(), k.p(), b"\0".as_ptr(), v.as_mut_ptr(), 63, ini); }
    let mut i = 0; let mut cur = 0u32; let mut any = false;
    for &c in &v[..n as usize] {
        if c.is_ascii_digit() { cur = cur.saturating_mul(10).saturating_add((c - b'0') as u32); any = true; }
        else if c == b',' { if i < 3 { out[i] = cur; } i += 1; cur = 0; any = false; }
    }
    if any && i < 3 { out[i] = cur; }
    out
}

fn mmss(b: &mut Buf, ms: u32) { let s = ms / 1000; b.u(s / 60).s(b":"); if s % 60 < 10 { b.s(b"0"); } b.u(s % 60); }

/// rating.rs rt_panel: how many lines pf_panel will draw (the same conditions as there).
pub(crate) unsafe fn pf_lines() -> usize {
    let l = &*core::ptr::addr_of!(PF_LAST);
    if PF_ON.load(SeqCst) == 0 || !l.shown { return 0; }
    let sa = if l.sa_n == 0 { 0 } else if sa_tip(l) { 2 } else { 1 };
    sa + 1 + l.limit_s.iter().any(|&x| x > 0) as usize + (AIR_THIS.load(SeqCst) != 0) as usize
}
/// the first Silent Assassin ever (and not all of them at once): the congratulations line
fn sa_tip(l: &Last) -> bool { l.sa_first && l.sa_n < MISSIONS.len() as u32 }

/// rating.rs rt_panel: the profile lines under the statistics, from line `k` on (end_rows.rs has the places; pf_lines counts them).
pub(crate) unsafe fn pf_panel(g: &Gl, hdc: usize, ch: f32, e: &crate::rating::end_rows::EndRows, k: &mut usize) {
    let l = &*core::ptr::addr_of!(PF_LAST);
    if PF_ON.load(SeqCst) == 0 || !l.shown { return; }
    let white = (0.92, 0.92, 0.88);
    let gold = (0.98, 0.82, 0.30);
    let mut line = |b: &Buf, col: (f32, f32, f32)| { crate::sa_font::sf_draw(g, hdc, &b.b, None, ch * e.foot(*k), col, 0.85, crate::sa_font::SHADOW | crate::sa_font::TIGHT); *k += 1; };
    if l.sa_n > 0 {                                                     // Silent Assassin progress
        let total = MISSIONS.len() as u32;
        let mut c = Buf::new();
        if l.sa_n >= total {
            c.s(b"Silent Assassin on all ").u(total).s(b" missions!");
        } else if sa_tip(l) {
            let mut a = Buf::new(); a.s(b"Congratulations! Your first Silent Assassin.");
            line(&a, gold);
            c.s(b"SA every mission for an exclusive weapon: ").u(l.sa_n).s(b"/").u(total);
        } else {
            c.s(b"Silent Assassin missions: ").u(l.sa_n).s(b"/").u(total);
        }
        line(&c, if l.sa_first { white } else { gold });
    }
    let mut a = Buf::new();                                             // (0.85 and three spaces: at 0.9 with five it ran out of the panel on 4:3)
    a.s(b"Profile: ").s(&*core::ptr::addr_of!(PF_NAME)).s(b"   Best: "); mmss(&mut a, l.best_ms);
    if l.record { a.s(b"  NEW RECORD"); }
    line(&a, white);
    if l.limit_s.iter().any(|&x| x > 0) {
        let mut b = Buf::new();
        if l.tier != 0 { b.s(b"Time trophy: ").s(TIERS[l.tier]); } else { b.s(b"No time trophy"); }
        let next = if l.tier == 0 { 3 } else { l.tier - 1 };          // the next better tier's limit
        if next >= 1 && l.limit_s[next - 1] > 0 { b.s(b"   (").s(TIERS[next]).s(b" under "); mmss(&mut b, l.limit_s[next - 1] * 1000); b.s(b")"); }
        let col = match l.tier { 1 => gold, 2 => (0.80, 0.82, 0.86), 3 => (0.80, 0.55, 0.32), _ => white };
        line(&b, col);
    }
    if AIR_THIS.load(SeqCst) != 0 {                                    // trophy_air.rs: a weapon taken midair this mission
        let mut a = Buf::new(); a.s(b"Trophy: Midair Grab");
        line(&a, gold);
    }
}

/// Test export: picks | deletes << 8 | migrated files << 16 | list asked << 31; `out` (64 bytes) gets the key.
#[no_mangle]
pub extern "system" fn c47menu_profile(out: *mut u8) -> usize {
    unsafe { if !out.is_null() { for i in 0..40 { *out.add(i) = PF_KEY[i]; } } }
    PF_DBG.load(SeqCst) | PF_ON.load(SeqCst) << 30
}
/// Test export: make `name` current as if picked in the list (headless tests without the menu). It stays current: the
/// engine's strCurrentProfile (the headless copy's own player, set on the way into a mission) no longer replaces it.
#[no_mangle]
pub extern "system" fn c47menu_profile_pick(name: *const u8) -> usize {
    unsafe {
        if PF_ON.load(SeqCst) == 0 || name.is_null() { return 0; }
        let mut nm = [0u8; 64]; let mut n = 0;
        while n < 63 && *name.add(n) != 0 { nm[n] = *name.add(n); n += 1; }
        PF_PINNED.store(1, SeqCst); pf_pick(&nm); 1
    }
}
/// Test export: the last mission's record (time ms; tier << 28 | record << 31 in the second call with i = 1;
/// i = 2: Silent Assassin missions | first SA ever << 8).
#[no_mangle]
pub extern "system" fn c47menu_profile_last(i: usize) -> usize {
    unsafe { let l = &*core::ptr::addr_of!(PF_LAST); if i == 0 { l.time_ms as usize } else if i == 2 { l.sa_n as usize | (l.sa_first as usize) << 8 } else { l.best_ms as usize & 0x0fff_ffff | l.tier << 28 | (l.record as usize) << 31 } }
}

/// At start: ini [Profiles]; wrap the list's confirmed delete (checked against this game version).
pub(crate) unsafe fn pf_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let gpi = k32(b"GetPrivateProfileIntA");
    let gps = k32(b"GetPrivateProfileStringA");
    if gpi == 0 || gps == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Profiles\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) == 0 { return; }
    PF_PICK.store((f(b"Profiles\0".as_ptr(), b"PickAtStart\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
    let s: FnGetPrivateProfileStringA = core::mem::transmute(gps);
    let buf = &mut *core::ptr::addr_of_mut!(PF_LIST);
    s(b"Profiles\0".as_ptr(), b"ListState\0".as_ptr(), b"StateLoadGame\0".as_ptr(), buf.as_mut_ptr(), 31, ini);
    PF_BASE = dlc;
    let slot = rb(VT_LIST + SLOT_DELETE, PREF_BASE, dlc) as *mut u8;
    if (slot as *const u32).read_unaligned() as usize == rb(DELETE_FN, PREF_BASE, dlc) {
        PF_ORIG_DELETE = rb(DELETE_FN, PREF_BASE, dlc);
        write(slot, &(pf_delete as usize as u32).to_le_bytes(), vprot, fic);
    }
    PF_ON.store(1, SeqCst);
}
