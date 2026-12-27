//! c47menu: "Load game" on the main menu (Q52, tasks/notes/saves-menu.md). A native ZBUTTON (native_rows.rs builder:
//! the game's own object, font and hover colours; the arrows / D-pad (menu.rs) and Enter / A walk it like the stock
//! buttons) in the StateIntro window, made whenever that page starts or comes back (native_ui.rs' StartState /
//! Activate hooks call `sm_build`). Its click opens the save screen in its all-missions mode (saves.rs).
//!
//! The click: Intro's button handler (Intro vtable 0xfeb5044 +0x94 = 0xfd214b0, thiscall(this, button, arg), ret 8 -
//! disassembled; it switches on the button's command id (vfunc 0x4c4): 1 Quit (its Confirm box), 2 Options, 3 Start
//! game (-> StateLoadGame), 4 / 5 the Confirm box's answers, 6 Credits) is wrapped: our id -> sm_open, else the stock
//! handler. The engine does route our button's click there (probe 12-22: a click on it -> one handler call with our
//! button), so no hit test of our own is needed (unlike the Sound page, native_rows.rs). Enter / A on it (menu.rs
//! posts the same click) take the same way.
//!
//! The route back into a mission (checkpoint.rs menu_route) recognises the main menu by its 4 stock buttons: it skips
//! buttons with our command id (SM_ID).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_INTRO: usize = 0x0feb_5044;
const INTRO_BTN_FN: usize = 0x0fd2_14b0;
const SLOT_BUTTONS: usize = 0x94;
const VT_BUTTON: usize = 0x0feb_8be8;
const VT_STATEWIN: usize = 0x0feb_41c8;
/// Our button's command id ("LG"); the stock ones are 1..6.
pub(crate) const SM_ID: usize = 0x4c47;
static SM_ON: AtomicUsize = AtomicUsize::new(0);
static SM_ORIG: AtomicUsize = AtomicUsize::new(0);
static SM_BTN: AtomicUsize = AtomicUsize::new(0);              // the button in the shown StateIntro (0 = none)
static SM_DBG: AtomicUsize = AtomicUsize::new(0);              // tests: built | our clicks << 8 | handler calls << 24
static SM_OPENS: AtomicUsize = AtomicUsize::new(0);            // tests: times the list was asked to open

fn name_is(nm: usize, s: &[u8]) -> bool {
    unsafe { ok(nm, s.len()) && core::slice::from_raw_parts(nm as *const u8, s.len()) == s }
}

/// Test export: built | our clicks << 8 | handler calls << 24; `out` (4 u32): the button, list opens, the hook in
/// (1/0) | why no button << 4, the StateIntro window last seen.
#[no_mangle]
pub extern "system" fn c47menu_sm_state(out: *mut u32) -> usize {
    unsafe {
        if !out.is_null() {
            *out = SM_BTN.load(SeqCst) as u32; *out.add(1) = SM_OPENS.load(SeqCst) as u32;
            *out.add(2) = (SM_ON.load(SeqCst) | SM_WHY.load(SeqCst) << 4) as u32; *out.add(3) = SM_WIN.load(SeqCst) as u32;
        }
    }
    SM_DBG.load(SeqCst)
}

/// Where the button goes, in the page's 640x480 layout (scratch/main_menu_buttons.py, 12-22: the stock bottom row is
/// Credits id 6 at x 285, Start game id 3 at 361, Options id 2 at 466, Quit id 1 at 548, all at y 400): one line ABOVE
/// "Start game", left-aligned with it. Not in the row: menu.rs' first arrow press goes to the button nearest the pointer
/// (it starts at 0, 0: Credits), then Right walks the row - "Right x3, Enter" = Options (tests, and every player used to
/// it). Left of Credits it was the nearest and took the first press (test_native_version_text failed, probe 12-22).
/// From here Up on Start game reaches it, Down goes back.
/// (x, y) for ours, or None when the stock buttons aren't the 4 this build expects.
unsafe fn place(nv: &Nav, win: usize) -> Option<(f32, f32)> {
    let vt = rl(nv, VT_BUTTON);
    let (mut start, mut n) = (None, 0usize);
    for_objects(nv, &mut |b| {
        if u32at(b) != vt || !ok(b, 0xb8) || u32at(b + 0x44) != win || u32at(b + 0xb4) as usize == SM_ID { return; }
        n += 1;
        if u32at(b + 0xb4) == 3 { start = Some((f32at(b + 8), f32at(b + 0xc))); }
    });
    if n != 4 { SM_WHY.store(2 | n << 8, SeqCst); return None; }
    start.map(|(x, y)| (x, y - LINE))
}
const LINE: f32 = 22.0;                                         // one menu line up (the row's buttons are 15-19 high)
static SM_WIN: AtomicUsize = AtomicUsize::new(0);              // tests: the StateIntro window last seen
static SM_WHY: AtomicUsize = AtomicUsize::new(0);              // tests: why no button (1 window, 2 stock buttons | n << 8, 3 builder, 4 no Start game)

/// native_ui.rs (game thread): the main menu page started or came back - make our button in it (once per window).
/// At StartState the stock buttons are not in the window yet (probe 12-22: 0 of 4), so a failed build is tried again
/// from sm_frame for a few seconds.
pub(crate) unsafe fn sm_build(state: usize) {
    if SM_ON.load(SeqCst) == 0 { return; }
    SM_PEND.store(state, SeqCst); SM_TRIES.store(0, SeqCst);
    if sm_try(state) { SM_PEND.store(0, SeqCst); }
}
static SM_PEND: AtomicUsize = AtomicUsize::new(0);             // the Intro state whose button is still to make
static SM_TRIES: AtomicUsize = AtomicUsize::new(0);
/// overlay.rs SwapBuffers (game thread), every frame: a pending build again every 10th frame, for up to ~10 s.
pub(crate) unsafe fn sm_frame() {
    sm_record();                                                  // a load's scene record when due
    let st = SM_PEND.load(SeqCst);
    if st == 0 { return; }
    let n = SM_TRIES.fetch_add(1, SeqCst);
    if n > 600 { SM_PEND.store(0, SeqCst); return; }
    if n % 10 == 9 && sm_try(st) { SM_PEND.store(0, SeqCst); }
}
/// true = done (made, or ours already there).
unsafe fn sm_try(state: usize) -> bool {
    let Some(nv) = &NAV else { return false };
    if !ok(state + 8, 4) { return false; }
    let win = u32at(state + 8);
    if win == 0 || !ok(win, 0x48) || u32at(win) != rl(nv, VT_STATEWIN) || !name_is(u32at(win + 0x34), b"StateIntro\0") { SM_WHY.store(1, SeqCst); return false; }
    SM_WIN.store(win, SeqCst);
    let (tmpl, font, ours) = nr_scan(nv, win, SM_ID);
    if ours != 0 { SM_BTN.store(ours, SeqCst); return true; }
    let Some((cx, cy)) = place(nv, win) else { if SM_WHY.load(SeqCst) == 0 { SM_WHY.store(4, SeqCst); } return false };
    let (b, _) = nr_row(nv, win, tmpl, font, b"RRLoadGame\0", SM_ID, b"Load game\0".as_ptr(), b"\0".as_ptr(), cx, cy, cx);
    if b == 0 { SM_WHY.store(3 | ((tmpl != 0) as usize) << 8 | ((font != 0) as usize) << 9, SeqCst); return true; }
    SM_BTN.store(b, SeqCst); SM_DBG.fetch_add(1, SeqCst); SM_WHY.store(0, SeqCst);
    true
}

unsafe extern "thiscall" fn sm_button(this: usize, b: usize, arg: usize) {
    SM_DBG.fetch_add(1 << 24, SeqCst);
    if b != 0 && b == SM_BTN.load(SeqCst) && ok(b, 0xb8) && u32at(b + 0xb4) as usize == SM_ID {
        SM_DBG.fetch_add(1 << 8, SeqCst);
        sm_open();
        return;
    }
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) = core::mem::transmute(SM_ORIG.load(SeqCst));
    orig(this, b, arg)
}

/// Open the save list (all missions) over the main menu.
unsafe fn sm_open() {
    SM_OPENS.fetch_add(1, SeqCst);
    crate::saves::sv_open_all();
}

/// At start (needs NAV; after nv_init): ini [Saves] MainMenuLoad=1 (default on); hook Intro's button handler (checked
/// against this game version first).
pub(crate) unsafe fn sm_init(dlc: usize, vprot: FnVirtualProtect, fic: usize, on: bool) {
    if !on || NAV.is_none() { return; }
    let site = rb(VT_INTRO + SLOT_BUTTONS, PREF_BASE, dlc);
    let o = (site as *const u32).read_unaligned() as usize;
    if o != rb(INTRO_BTN_FN, PREF_BASE, dlc) { return; }        // unknown version (or hooked already)
    SM_ORIG.store(o, SeqCst);
    if write(site as *mut u8, &(sm_button as usize as u32).to_le_bytes(), vprot, fic) { SM_ON.store(1, SeqCst); }
}

// ---------------------------------------------------------------- which mission a save belongs to
// Save files are named by a fingerprint of the level (saves.rs sv_path: m<hex>_<slot>.sav), which says nothing about
// the mission. Each save also writes levels.ini next to it ([Levels] m<hex>=C1_4), so the main menu's list can name
// the mission and the load knows which level-list row to start.
/// The level list's order (checkpoint.rs LEVEL_ROWS) with the mission titles (tasks/notes/walkthroughs.md).
pub(crate) const MISSIONS: [(&[u8], &[u8]); 13] = [
    (b"C0_1", b"Training"), (b"C1_1", b"Kowloon Triads in Gang War"), (b"C1_2", b"Ambush at the Wang Fou Restaurant"),
    (b"C1_3", b"The Massacre at Cheung Chau Fish Restaurant"), (b"C1_4", b"The Lee Hong Assassination"),
    (b"C4_1", b"Find the U'wa Tribe"), (b"C4_2", b"The Jungle God"), (b"C4_3", b"Say Hello to My Little Friend"),
    (b"C3_1", b"Traditions of the Trade"), (b"C2_1", b"Gunrunner's Paradise"), (b"C2_2", b"Plutonium Runs Loose"),
    (b"C5_1", b"The Setup"), (b"C5_2", b"Meet Your Brother")];
type FnWritePrivateProfileStringA = unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32;

/// The mission being played (MISSIONS index), from the loaded level's zip names as checkpoint.rs level_row does.
pub(crate) unsafe fn sm_mission_now(nv: &Nav) -> Option<usize> {
    let mut lvl = [0u8; 24]; let mut have = false;
    for_objects(nv, &mut |p| {
        if have { return; }
        let nm = u32at(p + 0x34);
        if nm > 0x10000 && nm < 0x7fff_0000 && crate::playtest::level_from(nm, &mut lvl) { have = true; }
    });
    // C4_1's scene names go on with '_' ("C4_1_River.zip"): level_from finds none there (12-25)
    if !have { if let Some(l) = crate::playtest::level_from_scene() { lvl = l; have = true; } }
    if !have { return None; }
    let n = lvl.iter().position(|&c| c == 0).unwrap_or(24);
    MISSIONS.iter().position(|m| m.0 == &lvl[..n])
}

/// `sav`: a save's path (0-terminated). -> <its folder>\levels.ini (0-terminated) and the key "m<hex>".
unsafe fn index_paths(sav: &[u8; 300], level: u32, ini: &mut [u8; 300], key: &mut [u8; 12]) -> bool {
    let n = sav.iter().position(|&c| c == 0).unwrap_or(0);
    let Some(cut) = sav[..n].iter().rposition(|&c| c == b'\\' || c == b'/') else { return false };
    let name = b"levels.ini\0";
    if cut + 1 + name.len() > 300 { return false; }
    ini[..cut + 1].copy_from_slice(&sav[..cut + 1]); ini[cut + 1..cut + 1 + name.len()].copy_from_slice(name);
    key[0] = b'm';
    for i in 0..8 { let d = ((level >> (28 - 4 * i)) & 0xf) as u8; key[1 + i] = if d < 10 { b'0' + d } else { b'a' + d - 10 }; }
    key[9] = 0;
    true
}

/// saves.rs, a fresh mission start (game thread): remember which mission fingerprint `level` is (levels.ini only;
/// a save written goes through sm_note_level, which also writes the run and the sidecar).
pub(crate) unsafe fn sm_note_mission(nv: &Nav, level: u32, sav: &[u8; 300]) {
    let Some(m) = sm_mission_now(nv) else { return };
    let (mut ini, mut key) = ([0u8; 300], [0u8; 12]);
    if !index_paths(sav, level, &mut ini, &mut key) { return; }
    let w = export(module(b"kernel32.dll"), b"WritePrivateProfileStringA");
    if w == 0 { return; }
    let w: FnWritePrivateProfileStringA = core::mem::transmute(w);
    let mut val = [0u8; 8]; val[..4].copy_from_slice(MISSIONS[m].0);
    // unchanged: no write (every mission start calls this)
    let g = export(module(b"kernel32.dll"), b"GetPrivateProfileStringA");
    if g != 0 {
        let g: FnGetPrivateProfileStringA = core::mem::transmute(g);
        let mut v = [0u8; 16];
        let n = g(b"Levels\0".as_ptr(), key.as_ptr(), b"\0".as_ptr(), v.as_mut_ptr(), 15, ini.as_ptr()) as usize;
        if &v[..n.min(15)] == MISSIONS[m].0 { return; }
    }
    w(b"Levels\0".as_ptr(), key.as_ptr(), val.as_ptr(), ini.as_ptr());
}

/// The mission (MISSIONS index) of fingerprint `level`, from levels.ini next to the save `sav`. None = not known.
pub(crate) unsafe fn sm_mission_of(level: u32, sav: &[u8; 300]) -> Option<usize> {
    let (mut ini, mut key) = ([0u8; 300], [0u8; 12]);
    if !index_paths(sav, level, &mut ini, &mut key) { return None; }
    let g = export(module(b"kernel32.dll"), b"GetPrivateProfileStringA");
    if g == 0 { return None; }
    let g: FnGetPrivateProfileStringA = core::mem::transmute(g);
    let mut v = [0u8; 16];
    let n = g(b"Levels\0".as_ptr(), key.as_ptr(), b"\0".as_ptr(), v.as_mut_ptr(), 15, ini.as_ptr()) as usize;
    MISSIONS.iter().position(|m| m.0 == &v[..n.min(15)])
}
/// checkpoint.rs: a main-menu load of fingerprint `level` reached another mission than levels.ini named: the name is
/// wrong - removed (the list shows the save as unknown until its mission is played again and sm_note_mission runs).
pub(crate) unsafe fn sm_forget_level(level: u32, sav: &[u8; 300]) {
    let (mut ini, mut key) = ([0u8; 300], [0u8; 12]);
    if !index_paths(sav, level, &mut ini, &mut key) { return; }
    let w = export(module(b"kernel32.dll"), b"WritePrivateProfileStringA");
    if w == 0 { return; }
    let w: FnWritePrivateProfileStringA = core::mem::transmute(w);
    w(b"Levels\0".as_ptr(), key.as_ptr(), core::ptr::null(), ini.as_ptr());     // a null value deletes the key
}

/// Every file in the folder of `any` (a path in it, 0-terminated) matching `pattern` (e.g. "m*_*.sav"): f(name).
type FnFindFirst = unsafe extern "system" fn(*const u8, *mut u8) -> isize;
type FnFindNext = unsafe extern "system" fn(isize, *mut u8) -> i32;
type FnFindClose = unsafe extern "system" fn(isize) -> i32;
pub(crate) unsafe fn sm_each_file(any: &[u8; 300], pattern: &[u8], f: &mut dyn FnMut(&[u8])) {
    let n = any.iter().position(|&c| c == 0).unwrap_or(0);
    let Some(cut) = any[..n].iter().rposition(|&c| c == b'\\' || c == b'/') else { return };
    if cut + 1 + pattern.len() + 1 > 300 { return; }
    let mut q = [0u8; 300];
    q[..cut + 1].copy_from_slice(&any[..cut + 1]); q[cut + 1..cut + 1 + pattern.len()].copy_from_slice(pattern);
    let k = module(b"kernel32.dll");
    let (ff, fnx, fc) = (export(k, b"FindFirstFileA"), export(k, b"FindNextFileA"), export(k, b"FindClose"));
    if ff == 0 || fnx == 0 || fc == 0 { return; }
    let (ff, fnx, fc): (FnFindFirst, FnFindNext, FnFindClose) = (core::mem::transmute(ff), core::mem::transmute(fnx), core::mem::transmute(fc));
    let mut fd = [0u8; 320];                                    // WIN32_FIND_DATAA: cFileName at +44 (260 bytes)
    let h = ff(q.as_ptr(), fd.as_mut_ptr());
    if h == -1 { return; }
    loop {
        let name = &fd[44..304];
        let len = name.iter().position(|&c| c == 0).unwrap_or(0);
        if fd[0] & 0x10 == 0 { f(&name[..len]); }               // not a directory
        if fnx(h, fd.as_mut_ptr()) == 0 { break; }
    }
    fc(h);
}

// ---------------------------------------------------------------- the save browser (owner 12-23, tasks/notes/saves-menu.md)
// Playthroughs: one run of a mission from its fresh start (or a restart) on; a load continues the loaded save's run.
// Its id = its start, seconds since 2020-01-01 local time. Each save's run goes into levels.ini [Runs] <file stem>=id.
// Sidecar <save>.json beside every save: kind, mission, difficulty, run, and playtest.rs's snapshot JSON of the moment.
// Nothing is deleted or overwritten: a delete, an overwrite and the autosave move the old files into archive\.
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnWriteFile = unsafe extern "system" fn(isize, *const u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;
type FnMoveFileA = unsafe extern "system" fn(*const u8, *const u8) -> i32;
type FnCreateDirectoryA = unsafe extern "system" fn(*const u8, usize) -> i32;
type FnGetFileAttributesA = unsafe extern "system" fn(*const u8) -> u32;
type FnLocalTime16 = unsafe extern "system" fn(*mut u16);

static SM_RUN: AtomicUsize = AtomicUsize::new(0);              // the playthrough being played (0 = none yet)
static SM_SIDECARS: AtomicUsize = AtomicUsize::new(0);         // tests: sidecars written | archived files << 16

unsafe fn k32(n: &[u8]) -> usize { export(module(b"kernel32.dll"), n) }

/// Days from 1970-01-01 (Howard Hinnant's days_from_civil / civil_from_days).
fn days_from(y: i32, m: u32, d: u32) -> i32 {
    let y = if m <= 2 { y - 1 } else { y };
    let era = (if y >= 0 { y } else { y - 399 }) / 400;
    let yoe = (y - era * 400) as u32;
    let doy = (153 * ((m + 9) % 12) + 2) / 5 + d - 1;
    let doe = yoe * 365 + yoe / 4 - yoe / 100 + doy;
    era * 146097 + doe as i32 - 719468
}
fn civil(z: i32) -> (i32, u32, u32) {
    let z = z + 719468;
    let era = (if z >= 0 { z } else { z - 146096 }) / 146097;
    let doe = (z - era * 146097) as u32;
    let yoe = (doe - doe / 1460 + doe / 36524 - doe / 146096) / 365;
    let doy = doe - (365 * yoe + yoe / 4 - yoe / 100);
    let mp = (5 * doy + 2) / 153;
    let d = doy - (153 * mp + 2) / 5 + 1;
    let m = if mp < 10 { mp + 3 } else { mp - 9 };
    (yoe as i32 + era * 400 + (m <= 2) as i32, m, d)
}
const EPOCH_2020: i32 = 18262;                                  // days_from(2020, 1, 1)
unsafe fn local_now() -> [u16; 8] {
    let mut t = [0u16; 8];
    let f = k32(b"GetLocalTime");
    if f != 0 { let f: FnLocalTime16 = core::mem::transmute(f); f(t.as_mut_ptr()); }
    t
}
/// A SYSTEMTIME as a run id (seconds since 2020-01-01; never 0).
pub(crate) fn run_id(t: &[u16; 8]) -> u32 {
    let d = days_from(t[0] as i32, t[1] as u32, t[3] as u32) - EPOCH_2020;
    (d.max(0) as u32 * 86400 + t[4] as u32 * 3600 + t[5] as u32 * 60 + t[6] as u32).max(1)
}
/// A run id back as [year, month, day, hour, minute].
pub(crate) fn run_time(id: u32) -> [u32; 5] {
    let (y, m, d) = civil(EPOCH_2020 + (id / 86400) as i32);
    let s = id % 86400;
    [y as u32, m, d, s / 3600, s / 60 % 60]
}
/// saves.rs: a fresh 47 that no load or respawn made (the mission started or restarted): a new playthrough.
pub(crate) unsafe fn sm_run_new() { SM_RUN.store(run_id(&local_now()) as usize, SeqCst); }
/// saves.rs: a load of `sav` started: the game goes on in that save's playthrough (an older save without one: a new one).
pub(crate) unsafe fn sm_loaded(sav: &[u8; 300]) {
    *core::ptr::addr_of_mut!(SM_LOADED) = *sav;
    let r = sm_run_of(sav);
    SM_RUN.store(if r != 0 { r as usize } else { run_id(&local_now()) as usize }, SeqCst);
}

/// `sav` (0-terminated path) -> the file `name` (0-terminated) in the same folder.
fn beside(sav: &[u8; 300], name: &[u8]) -> Option<[u8; 300]> {
    let n = sav.iter().position(|&c| c == 0)?;
    let cut = sav[..n].iter().rposition(|&c| c == b'\\' || c == b'/')?;
    if cut + 1 + name.len() > 300 { return None; }
    let mut p = [0u8; 300];
    p[..cut + 1].copy_from_slice(&sav[..cut + 1]); p[cut + 1..cut + 1 + name.len()].copy_from_slice(name);
    Some(p)
}
/// The file name of `sav` without its extension, 0-terminated ("m7e3d9a38_03").
fn stem(sav: &[u8; 300]) -> Option<([u8; 64], usize)> {
    let n = sav.iter().position(|&c| c == 0)?;
    let from = sav[..n].iter().rposition(|&c| c == b'\\' || c == b'/').map_or(0, |c| c + 1);
    let to = sav[from..n].iter().rposition(|&c| c == b'.').map_or(n, |d| from + d);
    if to - from >= 63 { return None; }
    let mut k = [0u8; 64]; k[..to - from].copy_from_slice(&sav[from..to]);
    Some((k, to - from))
}
/// The same path with another extension (`ext` without the dot).
fn with_ext(sav: &[u8; 300], ext: &[u8]) -> Option<[u8; 300]> {
    let n = sav.iter().position(|&c| c == 0)?;
    let dot = sav[..n].iter().rposition(|&c| c == b'.')?;
    if dot + 1 + ext.len() + 1 > 300 { return None; }
    let mut p = *sav;
    p[dot + 1..dot + 1 + ext.len()].copy_from_slice(ext); p[dot + 1 + ext.len()] = 0;
    for c in p[dot + 2 + ext.len()..].iter_mut() { *c = 0; }
    Some(p)
}
/// The playthrough of save `sav` (levels.ini [Runs]); 0 = not known (a save from before 12-23).
pub(crate) unsafe fn sm_run_of(sav: &[u8; 300]) -> u32 {
    let (Some(ini), Some((key, _))) = (beside(sav, b"levels.ini\0"), stem(sav)) else { return 0 };
    let g = k32(b"GetPrivateProfileIntA");
    if g == 0 { return 0; }
    let g: FnGetPrivateProfileIntA = core::mem::transmute(g);
    g(b"Runs\0".as_ptr(), key.as_ptr(), 0, ini.as_ptr())
}

/// A small text buffer for the sidecar's own part.
struct J { b: [u8; 1024], n: usize }
impl J {
    fn s(&mut self, t: &[u8]) -> &mut Self { for &c in t { if self.n < self.b.len() { self.b[self.n] = c; self.n += 1; } } self }
    fn esc(&mut self, t: &[u8]) -> &mut Self { for &c in t { if c == b'"' || c == b'\\' { self.s(b"\\"); } if c >= 0x20 { self.s(&[c]); } } self }
    fn num(&mut self, v: u32, w: usize) -> &mut Self {
        let mut d = [0u8; 10]; let mut k = 0; let mut v = v;
        loop { d[k] = b'0' + (v % 10) as u8; k += 1; v /= 10; if v == 0 { break; } }
        while k < w { d[k] = b'0'; k += 1; }
        while k > 0 { k -= 1; let c = d[k]; self.s(&[c]); }
        self
    }
    fn when(&mut self, t: [u32; 5]) -> &mut Self {
        self.num(t[0], 4).s(b"-").num(t[1], 2).s(b"-").num(t[2], 2).s(b" ").num(t[3], 2).s(b":").num(t[4], 2)
    }
}
unsafe fn write_parts(path: &[u8; 300], parts: &[&[u8]]) -> bool {
    let (c, w, x) = (k32(b"CreateFileA"), k32(b"WriteFile"), k32(b"CloseHandle"));
    if c == 0 || w == 0 || x == 0 { return false; }
    let (c, w, x): (FnCreateFileA, FnWriteFile, FnCloseHandle) = (core::mem::transmute(c), core::mem::transmute(w), core::mem::transmute(x));
    let h = c(path.as_ptr(), 0x4000_0000, 0, 0, 2, 0x80, 0);    // GENERIC_WRITE, CREATE_ALWAYS
    if h == -1 { return false; }
    let mut good = true;
    for p in parts { let mut done = 0u32; if !p.is_empty() && (w(h, p.as_ptr(), p.len() as u32, &mut done, 0) == 0 || done as usize != p.len()) { good = false; } }
    x(h);
    good
}

/// saves.rs, right after save `sav` was written (game thread, in its mission): levels.ini (its mission, its
/// playthrough) and the sidecar JSON. `slot`, `used` (Head.used: bit 16 = a quicksave), `diff`: the save's.
pub(crate) unsafe fn sm_note_level(nv: &Nav, level: u32, sav: &[u8; 300], slot: u32, used: u32, diff: u32) {
    let m = sm_mission_now(nv);
    let (mut ini, mut key) = ([0u8; 300], [0u8; 12]);
    if !index_paths(sav, level, &mut ini, &mut key) { return; }
    let w = export(module(b"kernel32.dll"), b"WritePrivateProfileStringA");
    if w == 0 { return; }
    let w: FnWritePrivateProfileStringA = core::mem::transmute(w);
    if let Some(m) = m {
        let mut val = [0u8; 8]; val[..4].copy_from_slice(MISSIONS[m].0);
        w(b"Levels\0".as_ptr(), key.as_ptr(), val.as_ptr(), ini.as_ptr());
    }
    if SM_RUN.load(SeqCst) == 0 { sm_run_new(); }
    let run = SM_RUN.load(SeqCst) as u32;
    let Some((sk, sn)) = stem(sav) else { return };
    let mut rv = J { b: [0; 1024], n: 0 }; rv.num(run, 1).s(b"\0");
    w(b"Runs\0".as_ptr(), sk.as_ptr(), rv.b.as_ptr(), ini.as_ptr());
    // the sidecar
    let Some(jp) = with_ext(sav, b"json") else { return };
    let mut j = J { b: [0; 1024], n: 0 };
    let t = local_now();
    j.s(b"{\"save\":{\"file\":\"").esc(&sk[..sn]).s(b".sav\",\"mission\":\"");
    if let Some(m) = m { j.s(MISSIONS[m].0).s(b"\",\"title\":\"").esc(MISSIONS[m].1); } else { j.s(b"\",\"title\":\""); }
    j.s(b"\",\"slot\":").num(slot, 1).s(b",\"kind\":\"")
        .s(if slot == 0 { &b"autosave"[..] } else if slot == 99 || used & 0x1_0000 != 0 { b"quicksave" } else { b"save" })
        .s(b"\",\"difficulty\":\"").s(match diff { 0 => &b"Easy"[..], 1 => b"Normal", _ => b"Professional" })
        .s(b"\",\"saves_used\":").num(used & 0xffff, 1)
        .s(b",\"playthrough\":").num(run, 1).s(b",\"playthrough_start\":\"").when(run_time(run))
        .s(b"\",\"saved_at\":\"").when([t[0] as u32, t[1] as u32, t[3] as u32, t[4] as u32, t[5] as u32]).s(b":").num(t[6] as u32, 2)
        .s(b"\",\"level_print\":").num(level, 1).s(b"},\"state\":");
    let st = crate::playtest::pt_state_json(nv);
    let st = if st.last() == Some(&b'\n') { &st[..st.len() - 1] } else { st };
    if write_parts(&jp, &[&j.b[..j.n], if st.is_empty() { &b"null"[..] } else { st }, b"}\n"]) { SM_SIDECARS.fetch_add(1, SeqCst); }
}

/// saves.rs, before a save file is written over and before a delete: the save's files (.sav, .bmp, .json) move to
/// <its folder>\archive\<stem>_<yyyymmdd-hhmmss>.<ext> (the owner, 12-23: saves are permanent debug records).
/// Nothing there = nothing done.
pub(crate) unsafe fn sm_archive(sav: &[u8; 300]) { archive(sav, false) }
/// The same as a copy, the save stays where it is: before a new save replaces it (saves.rs: the rename may fail).
pub(crate) unsafe fn sm_archive_copy(sav: &[u8; 300]) { archive(sav, true) }
unsafe fn archive(sav: &[u8; 300], copy: bool) {
    let (ga, mv, md, cp) = (k32(b"GetFileAttributesA"), k32(b"MoveFileA"), k32(b"CreateDirectoryA"), k32(b"CopyFileA"));
    if ga == 0 || mv == 0 || md == 0 || cp == 0 { return; }
    let (ga, mv, md, cp): (FnGetFileAttributesA, FnMoveFileA, FnCreateDirectoryA, FnCopyFileA) = (core::mem::transmute(ga), core::mem::transmute(mv), core::mem::transmute(md), core::mem::transmute(cp));
    if ga(sav.as_ptr()) == u32::MAX { return; }
    let (Some(dir), Some((sk, sn))) = (beside(sav, b"archive\0"), stem(sav)) else { return };
    md(dir.as_ptr(), 0);
    let t = local_now();
    for ext in [&b"sav"[..], b"bmp", b"json"] {
        let Some(from) = with_ext(sav, ext) else { continue };
        if ga(from.as_ptr()) == u32::MAX { continue; }
        let mut name = J { b: [0; 1024], n: 0 };
        name.s(b"archive\\").s(&sk[..sn]).s(b"_").num(t[0] as u32, 4).num(t[1] as u32, 2).num(t[3] as u32, 2).s(b"-")
            .num(t[4] as u32, 2).num(t[5] as u32, 2).num(t[6] as u32, 2).s(b".").s(ext).s(b"\0");
        let Some(to) = beside(sav, &name.b[..name.n]) else { continue };
        if (if copy { cp(from.as_ptr(), to.as_ptr(), 0) } else { mv(from.as_ptr(), to.as_ptr()) }) != 0 { SM_SIDECARS.fetch_add(1 << 16, SeqCst); }
    }
}
/// Tests: [sidecars written | archived files << 16, the playthrough now].
#[no_mangle]
pub extern "system" fn c47menu_sm_saves(out: *mut u32) -> usize {
    if !out.is_null() { unsafe { *out = SM_RUN.load(SeqCst) as u32; } }
    SM_SIDECARS.load(SeqCst)
}

// ---------------------------------------------------------------- scenarios (owner 12-23: "set up some cool scenarios for me to test")
// <game>\C47Saves\Scenarios\<name>.sav + .bmp + .json ({"mission": "C1_2", "question": "Does the guard at the gate turn
// when you load this?"}), shared by every profile; tools/make_scenario.py puts them there. The browser lists them under
// "Scenarios" with the question as the label; loading one copies it into a free slot of its mission (then a normal load).
pub(crate) const SCN_MAX: usize = 24;
pub(crate) const SCN_MI: u8 = 0xfe;                                 // the browser's "mission" of the scenarios row
static mut SCN_NAME: [[u8; 48]; SCN_MAX] = [[0; 48]; SCN_MAX];   // file stem, 0-terminated
static mut SCN_Q: [[u8; 112]; SCN_MAX] = [[0; 112]; SCN_MAX];    // the question
static mut SCN_M: [u8; SCN_MAX] = [0xff; SCN_MAX];               // its mission (MISSIONS index)
static mut SCN_N: usize = 0;
type FnModName = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
type FnReadFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCopyFileA = unsafe extern "system" fn(*const u8, *const u8, i32) -> i32;
type FnSetFilePointer = unsafe extern "system" fn(isize, i32, *mut i32, u32) -> u32;

/// <game>\C47Saves\Scenarios\<name> (0-terminated `name`).
unsafe fn scn_dir_file(name: &[u8]) -> Option<[u8; 300]> {
    let f = k32(b"GetModuleFileNameA");
    if f == 0 { return None; }
    let f: FnModName = core::mem::transmute(f);
    let mut p = [0u8; 300];
    let n = f(0, p.as_mut_ptr(), 240) as usize;
    if n == 0 || n >= 240 { return None; }
    let cut = p[..n].iter().rposition(|&c| c == b'\\' || c == b'/')? + 1;
    let sub = b"C47Saves\\Scenarios\\";
    if cut + sub.len() + name.len() > 300 { return None; }
    p[cut..cut + sub.len()].copy_from_slice(sub); p[cut + sub.len()..cut + sub.len() + name.len()].copy_from_slice(name);
    for c in p[cut + sub.len() + name.len()..].iter_mut() { *c = 0; }
    Some(p)
}
/// Scenario `i`'s file with extension `ext` (0-terminated path).
pub(crate) unsafe fn sm_scenario_path(i: usize, ext: &[u8]) -> Option<[u8; 300]> {
    if i >= SCN_N { return None; }
    let nm = &(*core::ptr::addr_of!(SCN_NAME))[i];
    let k = nm.iter().position(|&c| c == 0)?;
    let mut f = [0u8; 64];
    if k + 1 + ext.len() + 1 > 64 { return None; }
    f[..k].copy_from_slice(&nm[..k]); f[k] = b'.'; f[k + 1..k + 1 + ext.len()].copy_from_slice(ext);
    scn_dir_file(&f[..k + 2 + ext.len()])
}
/// A JSON string value of `key` in `j` (the first one; enough for the small scenario file).
fn json_str<'a>(j: &'a [u8], key: &[u8]) -> Option<&'a [u8]> {
    let mut i = 0;
    while i + key.len() + 2 < j.len() {
        if j[i] == b'"' && &j[i + 1..i + 1 + key.len()] == key && j[i + 1 + key.len()] == b'"' {
            let mut k = i + 2 + key.len();
            while k < j.len() && (j[k] == b' ' || j[k] == b':' || j[k] == b'\t') { k += 1; }
            if k >= j.len() || j[k] != b'"' { return None; }
            let from = k + 1;
            let mut e = from;
            while e < j.len() && j[e] != b'"' { if j[e] == b'\\' { e += 1; } e += 1; }
            return Some(&j[from..e.min(j.len())]);
        }
        i += 1;
    }
    None
}
unsafe fn read_small(path: &[u8; 300], out: &mut [u8]) -> usize {
    let (c, r, x) = (k32(b"CreateFileA"), k32(b"ReadFile"), k32(b"CloseHandle"));
    if c == 0 || r == 0 || x == 0 { return 0; }
    let (c, r, x): (FnCreateFileA, FnReadFile, FnCloseHandle) = (core::mem::transmute(c), core::mem::transmute(r), core::mem::transmute(x));
    let h = c(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);    // GENERIC_READ, share read, OPEN_EXISTING
    if h == -1 { return 0; }
    let mut done = 0u32;
    let ok = r(h, out.as_mut_ptr(), out.len() as u32, &mut done, 0) != 0;
    x(h);
    if ok { done as usize } else { 0 }
}
/// saves.rs sv_list_all: find the scenarios again; f(index, its .sav path) for each.
pub(crate) unsafe fn sm_scenarios(f: &mut dyn FnMut(usize, &[u8; 300])) {
    SCN_N = 0;
    let Some(any) = scn_dir_file(b"x\0") else { return };
    let names = &mut *core::ptr::addr_of_mut!(SCN_NAME);
    let mut n = 0usize;
    sm_each_file(&any, b"*.sav\0", &mut |name: &[u8]| {
        if n >= SCN_MAX || name.len() < 5 || name.len() - 4 >= 48 { return; }
        names[n] = [0; 48]; names[n][..name.len() - 4].copy_from_slice(&name[..name.len() - 4]);
        n += 1;
    });
    SCN_N = n;
    let (qs, ms) = (&mut *core::ptr::addr_of_mut!(SCN_Q), &mut *core::ptr::addr_of_mut!(SCN_M));
    let mut buf = [0u8; 4096];
    for i in 0..n {
        qs[i] = [0; 112]; ms[i] = 0xff;
        if let Some(jp) = sm_scenario_path(i, b"json") {
            let k = read_small(&jp, &mut buf);
            if let Some(q) = json_str(&buf[..k], b"question") { let m = q.len().min(111); qs[i][..m].copy_from_slice(&q[..m]); }
            if let Some(m) = json_str(&buf[..k], b"mission") { ms[i] = MISSIONS.iter().position(|x| x.0 == m).map_or(0xff, |p| p as u8); }
        }
        if qs[i][0] == 0 { let nm = &names[i]; let k = nm.iter().position(|&c| c == 0).unwrap_or(0).min(111); qs[i][..k].copy_from_slice(&nm[..k]); }
        if let Some(sp) = sm_scenario_path(i, b"sav") { f(i, &sp); }
    }
}
/// Scenario `i`'s label (its question) and mission.
pub(crate) unsafe fn sm_scenario(i: usize) -> (&'static [u8], u8) {
    if i >= SCN_N { return (b"?", 0xff); }
    let q = &(*core::ptr::addr_of!(SCN_Q))[i];
    (&q[..q.iter().position(|&c| c == 0).unwrap_or(q.len())], (*core::ptr::addr_of!(SCN_M))[i])
}
/// saves.rs: copy scenario `i` into the player's save `dst` (a free slot of its mission; .sav .bmp .json), the copy's
/// Head.slot set to `slot`, and index it (levels.ini: its mission; a new playthrough). true = copied.
pub(crate) unsafe fn sm_scenario_install(i: usize, dst: &[u8; 300], level: u32, slot: u32) -> bool {
    let (cp, c, sp, w, x) = (k32(b"CopyFileA"), k32(b"CreateFileA"), k32(b"SetFilePointer"), k32(b"WriteFile"), k32(b"CloseHandle"));
    if cp == 0 || c == 0 || sp == 0 || w == 0 || x == 0 { return false; }
    let cp: FnCopyFileA = core::mem::transmute(cp);
    let Some(src) = sm_scenario_path(i, b"sav") else { return false };
    if cp(src.as_ptr(), dst.as_ptr(), 1) == 0 { return false; }
    for ext in [&b"bmp"[..], b"json"] {
        if let (Some(s), Some(d)) = (sm_scenario_path(i, ext), with_ext(dst, ext)) { cp(s.as_ptr(), d.as_ptr(), 1); }
    }
    // Head.slot (offset 20) = the new slot: the list and the load check it
    let (c, sp, w, x): (FnCreateFileA, FnSetFilePointer, FnWriteFile, FnCloseHandle) = (core::mem::transmute(c), core::mem::transmute(sp), core::mem::transmute(w), core::mem::transmute(x));
    let h = c(dst.as_ptr(), 0x4000_0000, 0, 0, 3, 0x80, 0);    // GENERIC_WRITE, OPEN_EXISTING
    if h == -1 { return false; }
    let mut done = 0u32;
    let ok = sp(h, 20, core::ptr::null_mut(), 0) == 20 && w(h, slot.to_le_bytes().as_ptr(), 4, &mut done, 0) != 0 && done == 4;
    x(h);
    let (mut ini, mut key) = ([0u8; 300], [0u8; 12]);
    let m = sm_scenario(i).1;
    let wp = k32(b"WritePrivateProfileStringA");
    if ok && wp != 0 && index_paths(dst, level, &mut ini, &mut key) {
        let wp: FnWritePrivateProfileStringA = core::mem::transmute(wp);
        if (m as usize) < MISSIONS.len() { let mut v = [0u8; 8]; v[..4].copy_from_slice(MISSIONS[m as usize].0); wp(b"Levels\0".as_ptr(), key.as_ptr(), v.as_ptr(), ini.as_ptr()); }
        if let Some((sk, _)) = stem(dst) {
            let mut rv = J { b: [0; 1024], n: 0 }; rv.num(run_id(&local_now()), 1).s(b"\0");
            wp(b"Runs\0".as_ptr(), sk.as_ptr(), rv.b.as_ptr(), ini.as_ptr());
        }
    }
    ok
}

// ---------------------------------------------------------------- F12 (owner 12-23: "I can send you this save")
static SM_SNAP_SAVES: AtomicUsize = AtomicUsize::new(0);        // tests: snapshots that took a save along
/// playtest.rs, an F12 snapshot written (`snap_json`: its .json path, 0-terminated): the newest save of this profile
/// (by file time) goes along as <snapshot>_save.sav / .bmp / .json, so a playtest's Feedback folder carries it.
pub(crate) unsafe fn sm_snapshot_save(snap_json: &[u8]) {
    let mut any = [0u8; 300];
    if !crate::saves::sv_any_path(&mut any) { return; }
    let Some(dir_end) = any.iter().position(|&c| c == 0).and_then(|n| any[..n].iter().rposition(|&c| c == b'\\' || c == b'/')) else { return };
    // the newest m*_*.sav: FindFirstFile's ftLastWriteTime (WIN32_FIND_DATAA +20)
    let mut q = any; let pat = b"m*_*.sav\0";
    if dir_end + 1 + pat.len() > 300 { return; }
    q[dir_end + 1..dir_end + 1 + pat.len()].copy_from_slice(pat);
    let k = module(b"kernel32.dll");
    let (ff, fnx, fc, cp) = (export(k, b"FindFirstFileA"), export(k, b"FindNextFileA"), export(k, b"FindClose"), export(k, b"CopyFileA"));
    if ff == 0 || fnx == 0 || fc == 0 || cp == 0 { return; }
    let (ff, fnx, fc): (FnFindFirst, FnFindNext, FnFindClose) = (core::mem::transmute(ff), core::mem::transmute(fnx), core::mem::transmute(fc));
    let cp: FnCopyFileA = core::mem::transmute(cp);
    let mut fd = [0u8; 320];
    let h = ff(q.as_ptr(), fd.as_mut_ptr());
    if h == -1 { return; }
    let (mut best, mut best_t) = ([0u8; 64], 0u64);
    loop {
        let t = u64::from_le_bytes([fd[20], fd[21], fd[22], fd[23], fd[24], fd[25], fd[26], fd[27]]);
        let name = &fd[44..304];
        let len = name.iter().position(|&c| c == 0).unwrap_or(0);
        if fd[0] & 0x10 == 0 && len < 60 && t > best_t { best_t = t; best = [0; 64]; best[..len].copy_from_slice(&name[..len]); }
        if fnx(h, fd.as_mut_ptr()) == 0 { break; }
    }
    fc(h);
    if best_t == 0 { return; }
    let bl = best.iter().position(|&c| c == 0).unwrap_or(0);
    let Some(src) = beside(&any, &best[..bl + 1]) else { return };
    // <snapshot without .json>_save.<ext>
    let sn = snap_json.iter().position(|&c| c == 0).unwrap_or(snap_json.len());
    if sn < 5 || sn + 6 + 5 > 300 { return; }
    let stem_end = sn - 5;                                            // ".json"
    let mut copied = false;
    for ext in [&b"sav"[..], b"bmp", b"json"] {
        let Some(from) = with_ext(&src, ext) else { continue };
        let mut to = [0u8; 300];
        to[..stem_end].copy_from_slice(&snap_json[..stem_end]);
        let tail = b"_save.";
        to[stem_end..stem_end + tail.len()].copy_from_slice(tail);
        to[stem_end + tail.len()..stem_end + tail.len() + ext.len()].copy_from_slice(ext);
        if cp(from.as_ptr(), to.as_ptr(), 0) != 0 && ext == b"sav" { copied = true; }
    }
    if copied { SM_SNAP_SAVES.fetch_add(1, SeqCst); }
}
#[no_mangle]
pub extern "system" fn c47menu_sm_snap_saves() -> usize { SM_SNAP_SAVES.load(SeqCst) }

// ---------------------------------------------------------------- after a load (owner 12-23: "a guard turns around and looks
// at me ... sometimes it does happen, sometimes it doesn't"): 2 s after a load is done the scene as playtest.rs sees it
// (characters within 30 m: position, script state) goes to <save folder>\loads\<save>_<yyyymmdd-hhmmss>.json, to set
// against the save's own sidecar (the scene when it was saved). Playtest mode only (it has the snapshot JSON).
static mut SM_LOADED: [u8; 300] = [0; 300];                      // the save being loaded
static SM_REC_AT: AtomicUsize = AtomicUsize::new(0);           // when to write the record (tick ms | 1; 0 none)
static SM_RECORDS: AtomicUsize = AtomicUsize::new(0);          // tests: load records written
fn ticks() -> u32 { unsafe { match TICKS { Some(t) => t(), None => 0 } } }
/// saves.rs: a load is done (47 placed): the record in 2 s.
pub(crate) fn sm_load_done() { SM_REC_AT.store(ticks().wrapping_add(2000) as usize | 1, SeqCst); }
unsafe fn sm_record() {
    let at = SM_REC_AT.load(SeqCst);
    if at == 0 || (ticks().wrapping_sub(at as u32) as i32) < 0 { return; }
    SM_REC_AT.store(0, SeqCst);
    let nv = match &NAV { Some(n) => n, None => return };
    let st = crate::playtest::pt_state_json(nv);
    if st.is_empty() { return; }
    let sav = &*core::ptr::addr_of!(SM_LOADED);
    let (Some(dir), Some((sk, sn))) = (beside(sav, b"loads\0"), stem(sav)) else { return };
    let md = k32(b"CreateDirectoryA");
    if md == 0 { return; }
    let md: FnCreateDirectoryA = core::mem::transmute(md);
    md(dir.as_ptr(), 0);
    let t = local_now();
    let mut name = J { b: [0; 1024], n: 0 };
    name.s(b"loads\\").s(&sk[..sn]).s(b"_").num(t[0] as u32, 4).num(t[1] as u32, 2).num(t[3] as u32, 2).s(b"-")
        .num(t[4] as u32, 2).num(t[5] as u32, 2).num(t[6] as u32, 2).s(b".json\0");
    let Some(path) = beside(sav, &name.b[..name.n]) else { return };
    let mut j = J { b: [0; 1024], n: 0 };
    j.s(b"{\"load\":{\"save\":\"").esc(&sk[..sn]).s(b".sav\",\"seconds_after_load\":2,\"playthrough\":").num(SM_RUN.load(SeqCst) as u32, 1)
        .s(b"},\"state\":");
    let st = if st.last() == Some(&b'\n') { &st[..st.len() - 1] } else { st };
    if write_parts(&path, &[&j.b[..j.n], st, b"}\n"]) { SM_RECORDS.fetch_add(1, SeqCst); }
}
#[no_mangle]
pub extern "system" fn c47menu_sm_records() -> usize { SM_RECORDS.load(SeqCst) }

/// Disk use of this profile's saves (its folder, archive\, loads\), MB - the browser shows it once it is big.
pub(crate) unsafe fn sm_disk_mb() -> u32 {
    let mut any = [0u8; 300];
    if !crate::saves::sv_any_path(&mut any) { return 0; }
    let k = module(b"kernel32.dll");
    let (ff, fnx, fc) = (export(k, b"FindFirstFileA"), export(k, b"FindNextFileA"), export(k, b"FindClose"));
    if ff == 0 || fnx == 0 || fc == 0 { return 0; }
    let (ff, fnx, fc): (FnFindFirst, FnFindNext, FnFindClose) = (core::mem::transmute(ff), core::mem::transmute(fnx), core::mem::transmute(fc));
    let mut total = 0u64;
    for sub in [&b"*\0"[..], b"archive\\*\0", b"loads\\*\0"] {
        let Some(q) = beside(&any, sub) else { continue };
        let mut fd = [0u8; 320];
        let h = ff(q.as_ptr(), fd.as_mut_ptr());
        if h == -1 { continue; }
        loop {
            if fd[0] & 0x10 == 0 {                                  // nFileSizeHigh +28, nFileSizeLow +32
                total += (u32::from_le_bytes([fd[28], fd[29], fd[30], fd[31]]) as u64) << 32
                    | u32::from_le_bytes([fd[32], fd[33], fd[34], fd[35]]) as u64;
            }
            if fnx(h, fd.as_mut_ptr()) == 0 { break; }
        }
        fc(h);
    }
    (total >> 20) as u32
}
