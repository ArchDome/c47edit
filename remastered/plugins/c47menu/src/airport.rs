//! c47menu: the airport mission's scene names (tasks/notes/airport-mission.md, section 9b).
//!
//! The game reaches a mission only through hard-coded names (HitmanDlc, static): the briefing laptop writes a
//! pre-scene name ("C3_BudapestHotel\C3_1_Pre", FUN_0fd25a80 maps the level code) into the global store's
//! strPreScene; StatePreScene (FUN_0fd3b600) compares it with the 13 *_Pre names and loads the mission with
//! [[SysInterface]+0x59] vfunc 0x88(name, 0, 0) (thiscall, ecx = that object, 3 stack args: the call site
//! 0xfd3b7f2..f7 pushes 0, 0, name); an unknown name loads nothing ("Invalid prescene"). Each LevelControl class also
//! hard-codes its laptop scene (C3_1's: "C3_BudapestHotel\C3_1_Laptop"), loaded after a failed end.
//!
//! So the airport, a reworked copy of C3_1 (tools/c47ed.py, mod/levels/airport.json), borrows C3_1's route: while
//! "airport mode" is on, every scene load through vfunc 0x88 named exactly C3_BudapestHotel\C3_1, ...\C3_1_Laptop or
//! ...\C3_1_Pre (any case) loads ...\Airport, ...\Airport_Laptop or ...\Airport_Pre instead - only if that zip exists
//! (else the C3_1 one loads, nothing breaks). Loading any other mission's scene (C<n>_..) or the main menu ("Intro")
//! turns the mode off. We only rewrite the ENGINE's own calls: calling vfunc 0x88 ourselves mid-frame ends the process
//! (restart.rs).
//!
//! Verified in game (tests/test_airport_scenes.py, menu -> Budapest -> briefing -> mission): the engine pushes only
//! "..._Pre" and then the mission by name; the briefing laptop comes from inside the _Pre scene (so the airport's
//! briefing = its own Airport_Pre data), and "..._Laptop" is loaded by name only after a death / failed end.
//!
//! Interface for the mission-list row (ui-native): `am_set(true)` (or the export `c47menu_airport_set(1)`), then start
//! C3_1 the normal way (its row / profile level): the C3_1 briefing route loads the airport's scenes.
//! ini [Menu] AirportMission=0 (off by default: no hook at all); AirportMissionActive=0 (1 = mode on from the start;
//! tests).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const SLOT: usize = 0x88;                                          // vfunc: load a scene by name
static AM_ON: AtomicUsize = AtomicUsize::new(0);                   // 1 = feature on (ini)
static AM_HOOK: AtomicUsize = AtomicUsize::new(0);                 // 1 = the slot hook wanted (airport, or loadscreen.rs's scene names)
static AM_ACTIVE: AtomicUsize = AtomicUsize::new(0);               // 1 = airport mode
static AM_HOOKED: AtomicUsize = AtomicUsize::new(0);               // the slot address patched (0 = not yet)
static AM_ORIG: AtomicUsize = AtomicUsize::new(0);
static AM_REWRITES: AtomicUsize = AtomicUsize::new(0);             // tests: names rewritten
static AM_LOADS: AtomicUsize = AtomicUsize::new(0);                // tests: scene loads seen
static AM_MISSING: AtomicUsize = AtomicUsize::new(0);              // tests: rewrite skipped, zip missing
static AM_SYSI: AtomicUsize = AtomicUsize::new(0);                 // &g_pSysInterface
static mut AM_VPROT: Option<FnVirtualProtect> = None;
static mut AM_FIC: usize = 0;
static mut AM_GFA: usize = 0;                                      // GetFileAttributesA
static mut AM_BUF: [u8; 300] = [0; 300];                           // the rewritten name (the engine copies it)
static mut AM_LAST: [u8; 64] = [0; 64];                            // tests: last scene name seen
static mut AM_LEVEL: [u8; 64] = [0; 64];                           // last LEVEL scene pushed ("C1_HongKong\C1_4_Laptop": has a folder)

const FROM: &[u8] = b"c3_budapesthotel\\c3_1";
const TO: &[u8] = b"C3_BudapestHotel\\Airport";
const SUFFIXES: [&[u8]; 3] = [b"", b"_laptop", b"_pre"];
const SUFFIXES_OUT: [&[u8]; 3] = [b"", b"_Laptop", b"_Pre"];

unsafe fn cstr<'a>(p: *const u8, max: usize) -> &'a [u8] {
    let mut n = 0; while n < max && *p.add(n) != 0 { n += 1; }
    core::slice::from_raw_parts(p, n)
}
fn eq_ci(a: &[u8], b: &[u8]) -> bool { a.len() == b.len() && a.iter().zip(b).all(|(x, y)| x.to_ascii_lowercase() == *y) }

/// The rewritten name for `name`, or None (not ours / mode off / zip missing). Also: other missions or the main menu
/// switch the mode off.
unsafe fn rewrite(name: &[u8]) -> Option<*const u8> {
    if AM_ACTIVE.load(SeqCst) == 0 || AM_ON.load(SeqCst) == 0 { return None; }
    for (i, suf) in SUFFIXES.iter().enumerate() {
        if name.len() == FROM.len() + suf.len() && eq_ci(&name[..FROM.len()], FROM) && eq_ci(&name[FROM.len()..], suf) {
            let out = core::ptr::addr_of_mut!(AM_BUF) as *mut u8;
            let mut n = 0;
            for &c in TO.iter().chain(SUFFIXES_OUT[i].iter()) { *out.add(n) = c; n += 1; }
            // the engine loads "<name>.zip" from the game folder: only rewrite when it is there
            for &c in b".zip\0" { *out.add(n) = c; n += 1; }
            let there = AM_GFA != 0 && {
                let f: unsafe extern "system" fn(*const u8) -> u32 = core::mem::transmute(AM_GFA);
                f(out) != 0xFFFF_FFFF
            };
            *out.add(n - 5) = 0;                                       // drop ".zip" again
            if !there { AM_MISSING.fetch_add(1, SeqCst); return None; }
            return Some(out as *const u8);
        }
    }
    // another mission (C<digit>_...) or the main menu: airport mode ends
    let other_mission = name.len() > 3 && (name[0] == b'C' || name[0] == b'c') && name[1].is_ascii_digit() && name[2] == b'_';
    if other_mission || eq_ci(name, b"intro") { AM_ACTIVE.store(0, SeqCst); }
    None
}

unsafe extern "thiscall" fn am_load(this: usize, name: *const u8, a: u32, b: u32) -> u32 {
    let orig: unsafe extern "thiscall" fn(usize, *const u8, u32, u32) -> u32 = core::mem::transmute(AM_ORIG.load(SeqCst));
    if name.is_null() { return orig(this, name, a, b); }
    let s = cstr(name, 260);
    AM_LOADS.fetch_add(1, SeqCst);
    let last = core::ptr::addr_of_mut!(AM_LAST) as *mut u8;
    let n = if s.len() < 63 { s.len() } else { 63 };
    for i in 0..n { *last.add(i) = s[i]; } *last.add(n) = 0;
    crate::laptop::lsp_scene_pushed(s);                     // LaptopSpace: a level's own scene = its mission not started
    // loadscreen.rs: the level a load restarts. Menu scenes (OptionsScreen, Intro.zip) have no folder: a load from the
    // pause menu's save screen named "optionsscreen_pre" as its level and showed no loading art (playtest 030)
    if s.iter().any(|&c| c == b'\\' || c == b'/') {
        let lv = core::ptr::addr_of_mut!(AM_LEVEL) as *mut u8;
        for i in 0..n { *lv.add(i) = s[i]; } *lv.add(n) = 0;
        AM_LSEQ.fetch_add(1, SeqCst);
    }
    AM_SEQ.fetch_add(1, SeqCst);
    if s.len() > 4 && eq_ci(&s[s.len() - 4..], b"_pre") { AM_PRES.fetch_add(1, SeqCst); }
    match rewrite(s) {
        Some(p) => { AM_REWRITES.fetch_add(1, SeqCst); orig(this, p, a, b) }
        None => orig(this, name, a, b),
    }
}

/// ini AirportMission / AirportMissionActive. The hook goes in later (am_tick): the scene object exists only once the
/// engine runs.
pub(crate) unsafe fn am_init(on: bool, active: bool, hook: bool, vprot: FnVirtualProtect, fic: usize) {
    if !on && !hook { return; }
    AM_HOOK.store(1, SeqCst);
    if on { AM_ON.store(1, SeqCst); }
    if on && active { AM_ACTIVE.store(1, SeqCst); }
    AM_VPROT = Some(vprot); AM_FIC = fic;
    AM_GFA = export(module(b"kernel32.dll"), b"GetFileAttributesA");
    AM_SYSI.store(export(module(b"globals.dll"), b"?g_pSysInterface@@3PAVZSysInterface@@A"), SeqCst);
    // The worker's tick loop starts too late (first test: the briefing laptop was already loaded, unrewritten): a
    // small thread of our own polls every 5 ms until the hook is in (up to ~2 minutes), am_tick stays as a fallback.
    let k = module(b"kernel32.dll");
    let ct = export(k, b"CreateThread");
    AM_SLEEP = export(k, b"Sleep");
    if ct != 0 && AM_SLEEP != 0 {
        let f: FnCreateThread = core::mem::transmute(ct);
        f(core::ptr::null_mut(), 0, am_thread, core::ptr::null_mut(), 0, core::ptr::null_mut());
    }
}
static mut AM_SLEEP: usize = 0;

unsafe extern "system" fn am_thread(_: *mut u8) -> u32 {
    let sleep: FnSleep = core::mem::transmute(AM_SLEEP);
    for _ in 0..24_000 {
        am_tick();
        if AM_HOOKED.load(SeqCst) != 0 { return 0; }
        sleep(5);
    }
    1
}

/// Worker: patch vfunc 0x88 of [[SysInterface]+0x59] once it exists (and again if a new object with another vtable
/// shows up).
pub(crate) unsafe fn am_tick() {
    if AM_HOOK.load(SeqCst) == 0 { return; }
    let var = AM_SYSI.load(SeqCst); if var == 0 || !ok(var, 4) { return; }
    let si = u32at(var); if si == 0 || !ok(si, 0x60) { return; }
    let m = u32at(si + 0x59); if m == 0 || !ok(m, 4) { return; }
    let vt = u32at(m); if vt == 0 || !ok(vt, SLOT + 4) { return; }
    let slot = vt + SLOT;
    if AM_HOOKED.load(SeqCst) == slot { return; }
    let cur = u32at(slot);
    if cur == am_load as usize { AM_HOOKED.store(slot, SeqCst); return; }
    if cur == 0 { return; }
    let Some(vprot) = AM_VPROT else { return };
    AM_ORIG.store(cur, SeqCst);
    if write(slot as *mut u8, &(am_load as usize as u32).to_le_bytes(), vprot, AM_FIC) { AM_HOOKED.store(slot, SeqCst); }
}

/// The name of the scene the engine pushed last (loadscreen.rs: "c1_hongkong\c1_2_pre" while the level's loading screen
/// is up), lower case; 0 = none seen (or the hook not in). Reading our own copy: calling the scene object's name getter
/// from SwapBuffers mid-switch ended the process.
static AM_SEQ: AtomicUsize = AtomicUsize::new(0);
static AM_PRES: AtomicUsize = AtomicUsize::new(0);
/// _Pre scenes pushed so far (checkpoint.rs: a QuitLevel load that never pushed one went the death route).
pub(crate) fn am_pre_count() -> usize { AM_PRES.load(SeqCst) & 0x7fff_ffff }
static AM_LSEQ: AtomicUsize = AtomicUsize::new(0);
/// Level scenes (a name with a folder: a mission, its _Pre / laptop) pushed so far - every start, restart and load of a
/// mission pushes some; the pause hub / Options / the main menu do not. bomb_save.rs / save_state.rs: a new copy of the
/// level, even when its 47 got the old one's address (their per-copy pointers and state are dropped then).
pub(crate) fn am_level_seq() -> usize { AM_LSEQ.load(SeqCst) }
/// Scenes pushed so far (loadscreen.rs: a read-back once per push).
pub(crate) fn am_seq() -> usize { AM_SEQ.load(SeqCst) }
pub(crate) fn am_hooked() -> bool { AM_HOOKED.load(SeqCst) != 0 }
/// The last scene loaded has a folder (a mission / its laptop), not the pause hub / the main menu (common/clock.rs).
pub(crate) fn am_last_level() -> bool { unsafe { crate::clock::has_folder(&*core::ptr::addr_of!(AM_LAST)) } }
/// The last level scene pushed (a name with a folder; menu scenes skipped), lower case; 0 = none yet.
pub(crate) unsafe fn am_level_scene(out: &mut [u8; 64]) -> usize {
    let last = &*core::ptr::addr_of!(AM_LEVEL);
    let mut n = 0;
    while n < 63 && last[n] != 0 { out[n] = last[n].to_ascii_lowercase(); n += 1; }
    out[n] = 0;
    n
}
pub(crate) unsafe fn am_scene(out: &mut [u8; 64]) -> usize {
    let last = &*core::ptr::addr_of!(AM_LAST);
    let mut n = 0;
    while n < 63 && last[n] != 0 { out[n] = last[n].to_ascii_lowercase(); n += 1; }
    out[n] = 0;
    n
}

/// The mission-list row: airport mode on / off (on = the next C3_1 start loads the airport's scenes).
pub(crate) fn am_set(on: bool) { AM_ACTIVE.store(on as usize, SeqCst); }
pub(crate) fn am_active() -> bool { AM_ACTIVE.load(SeqCst) != 0 }

/// Export for other plugins / tests: 1 = airport mode on, 0 = off. Returns the old state.
#[no_mangle]
pub extern "system" fn c47menu_airport_set(on: usize) -> usize { AM_ACTIVE.swap((on != 0) as usize, SeqCst) }

/// Test export: bit 0 feature on | bit 1 hooked | bit 2 airport mode | rewrites << 8 (8 bits) | missing << 16 (8 bits)
/// | scene loads seen << 24 (8 bits).
#[no_mangle]
pub extern "system" fn c47menu_airport() -> usize {
    AM_ON.load(SeqCst) | ((AM_HOOKED.load(SeqCst) != 0) as usize) << 1 | AM_ACTIVE.load(SeqCst) << 2
        | (AM_REWRITES.load(SeqCst) & 0xff) << 8 | (AM_MISSING.load(SeqCst) & 0xff) << 16 | (AM_LOADS.load(SeqCst) & 0xff) << 24
}

/// Test export: the last scene name the engine loaded (address of a 64-byte buffer in this plugin).
#[no_mangle]
pub extern "system" fn c47menu_airport_last() -> usize { core::ptr::addr_of!(AM_LAST) as usize }
