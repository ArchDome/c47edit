//! c47menu: the death jingle (owner's "Full Death Jingle", 2026-12-02). The game's own death has no music of its own
//! (the cut track was never found), so when 47's health reaches 0 this plays <game folder>\Sounds\DeathJingle.wav
//! through winmm's PlaySoundA (async, its own mixer voice). It plays on over the mission-failed laptop (death.rs, Q50: that
//! page comes 4 s after the death and 47's object is gone with the level) and stops when a mission has a living 47 again, or
//! at once when a restart or a load starts (Restart mission, Load save, a respawn). Not for the plugin's own restart / checkpoint load (they kill 47 on purpose: the
//! curtain), and only for a death seen live - a hero that is already dead when first seen (a level load) stays quiet.
//! ini [Menu] DeathJingle=1 (0 = off); no file = silence.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

type FnPlaySoundA = unsafe extern "system" fn(*const u8, usize, u32) -> i32;
type FnGetModuleFileNameA3 = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
const SND_ASYNC: u32 = 0x1; const SND_NODEFAULT: u32 = 0x2; const SND_FILENAME: u32 = 0x20000;
static mut DJ_PLAY: Option<FnPlaySoundA> = None;
static mut DJ_PATH: [u8; 300] = [0; 300];
pub(crate) static DJ_ON: AtomicUsize = AtomicUsize::new(0);
static DJ_HERO: AtomicUsize = AtomicUsize::new(0);                  // the hero object being watched
pub(crate) static DJ_ALIVE: AtomicUsize = AtomicUsize::new(0);                 // seen alive (health > 0) since it appeared
pub(crate) static DJ_PLAYING: AtomicUsize = AtomicUsize::new(0);   // (firemode.rs: no click over the jingle)
static DJ_NEXT: AtomicUsize = AtomicUsize::new(0);
static DJ_STARTS: AtomicUsize = AtomicUsize::new(0);                // tests: jingles started

pub(crate) unsafe fn dj_init(on: bool, k: *const u8) {
    if !on { return; }
    let g = export(k, b"GetModuleFileNameA");
    if g == 0 { return; }
    let g: FnGetModuleFileNameA3 = core::mem::transmute(g);
    let out = &mut *core::ptr::addr_of_mut!(DJ_PATH);
    let n = g(0, out.as_mut_ptr(), 260) as usize;
    if n == 0 || n >= 260 { return; }
    let mut cut = 0; let mut i = n;
    while i > 0 { i -= 1; if out[i] == b'\\' || out[i] == b'/' { cut = i + 1; break; } }
    if cut == 0 { return; }
    for (j, c) in b"Sounds\\DeathJingle.wav\0".iter().enumerate() { out[cut + j] = *c; }
    let mut m = module(b"winmm.dll");
    if m.is_null() {
        let ll = export(k, b"LoadLibraryA");
        if ll == 0 { return; }
        let ll: FnLoadLibraryA = core::mem::transmute(ll);
        m = ll(b"winmm.dll\0".as_ptr());
    }
    let p = export(m, b"PlaySoundA");
    if p == 0 { return; }
    DJ_PLAY = Some(core::mem::transmute(p));
    DJ_ON.store(1, SeqCst);
}

// Playtest 022 build (test_death_music): the jingle started 6-9 s after the death instead of at once - PlaySoundA with a
// file name reads it at that moment, and a freshly installed file on a busy PC (first open: scanned / cold disk) took
// seconds. It is read into memory once 47 is first alive (DJ_MEM) and played from there (SND_MEMORY); the file name
// only if that read failed.
const SND_MEMORY: u32 = 0x4;
static mut DJ_MEM: *const u8 = core::ptr::null();
static DJ_READ: AtomicUsize = AtomicUsize::new(0);                 // 1 = read tried
unsafe fn dj_read() {
    if DJ_READ.swap(1, SeqCst) != 0 { return; }
    let k = module(b"kernel32.dll");
    let (cf, rf, gs, ch, va) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"GetFileSize"), export(k, b"CloseHandle"), export(k, b"VirtualAlloc"));
    if cf == 0 || rf == 0 || gs == 0 || ch == 0 || va == 0 { return; }
    let cf: FnCreateFileA2 = core::mem::transmute(cf); let rf: FnReadFile2 = core::mem::transmute(rf);
    let gs: FnGetFileSize = core::mem::transmute(gs); let ch: FnClose = core::mem::transmute(ch); let va: FnVirtualAlloc = core::mem::transmute(va);
    let h = cf(core::ptr::addr_of!(DJ_PATH) as *const u8, 0x8000_0000, 1, 0, 3, 0x80, 0);
    if h == -1 { return; }
    let n = gs(h, core::ptr::null_mut()) as usize;
    if n < 64 || n > 64 << 20 { ch(h); return; }
    let buf = va(core::ptr::null_mut(), n, 0x3000, 0x04);
    if buf.is_null() { ch(h); return; }
    let mut got = 0u32;
    let ok_ = rf(h, buf, n as u32, &mut got, 0) != 0 && got as usize == n;
    ch(h);
    if ok_ && core::slice::from_raw_parts(buf, 4) == b"RIFF" { DJ_MEM = buf; }
}

unsafe fn dj_stop() {
    // (the load curtain's track on the same voice has already replaced the jingle: leave that one alone)
    if DJ_PLAYING.swap(0, SeqCst) != 0 && !crate::loadscreen::ls_track_playsound() { if let Some(p) = DJ_PLAY { p(core::ptr::null(), 0, 0); } }
    unduck();
}

// Playtest 030: "jingle started" logged at all 3 deaths, heard once. PlaySoundA is its own winmm voice, outside the
// game's DirectSound buffers - the "only 8 channels" (Hitman.cfg <Sound NumBuffers>) do not apply to it - so the jingle
// did play; with the music back on (MusicVol 100) and a firefight going it was drowned out. While it plays the game's
// own sound is ducked by DUCK_MB (dsmute.rs: every game buffer at its volume + DUCK_MB), lifted when the jingle's length
// has passed or it stops.
const DUCK_MB: i32 = -1500;                                          // -15 dB
static DJ_DUCK_UNTIL: AtomicUsize = AtomicUsize::new(0);             // tick | 1 the duck ends (0 = none)
unsafe fn unduck() { if DJ_DUCK_UNTIL.swap(0, SeqCst) != 0 { crate::dsmute::ds_duck(false, DUCK_MB); } }
/// The jingle's length in ms from the WAV in memory (fmt byte rate, data size); 12 s when unknown.
unsafe fn wav_ms() -> u32 {
    let m = DJ_MEM;
    if m.is_null() { return 12_000; }
    let rd = |o: usize| u32::from_le_bytes([*m.add(o), *m.add(o + 1), *m.add(o + 2), *m.add(o + 3)]);
    let total = rd(4) as usize + 8;
    let (mut o, mut rate, mut data) = (12usize, 0u32, 0u32);
    while o + 8 <= total.min(64 << 20) {
        let (id, sz) = (core::slice::from_raw_parts(m.add(o), 4), rd(o + 4));
        if id == b"fmt " && sz >= 12 { rate = rd(o + 16); }
        if id == b"data" { data = sz; break; }
        o += 8 + sz as usize + (sz as usize & 1);
    }
    if rate == 0 || data == 0 { 12_000 } else { ((data as u64) * 1000 / rate as u64).min(120_000) as u32 }
}

/// Worker, ~5x a second.
pub(crate) unsafe fn dj_tick(now: u32) {
    if DJ_ON.load(SeqCst) == 0 { return; }
    if now.wrapping_sub(DJ_NEXT.load(SeqCst) as u32) >= 0x8000_0000 { return; }
    DJ_NEXT.store(now.wrapping_add(200) as usize, SeqCst);
    let nv = match &NAV { Some(n) => n, None => { dj_stop(); return; } };
    let du = DJ_DUCK_UNTIL.load(SeqCst);
    if du != 0 && now.wrapping_sub(du as u32) < 0x8000_0000 { unduck(); }
    if DJ_PLAYING.load(SeqCst) != 0 && (RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0) { dj_stop(); }
    let mut h = DJ_HERO.load(SeqCst);
    if h == 0 || !ok(h, 0x3030) || u32at(h) != rl(nv, VT_PLAYER) {
        let n = hero(nv);
        // the level is gone or another one is up. The jingle plays on: the mission-failed laptop has no 47 (until 12-24 it
        // was cut here, 4 s after the death); the next living 47 stops it below.
        if n != h { DJ_ALIVE.store(0, SeqCst); }
        h = n; DJ_HERO.store(h, SeqCst);
    }
    if h == 0 || !ok(h, 0x3030) { return; }
    let hp = ((h + 0x3024) as *const i32).read_unaligned();
    if hp > 0 {
        DJ_ALIVE.store(1, SeqCst);
        dj_read();                                                         // (once: the file into memory before any death)
        dj_stop();                                                         // alive again (a load in the same level)
    } else if DJ_ALIVE.swap(0, SeqCst) != 0 {
        if RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 {         // our own restart / checkpoint load
            crate::playtest::pt_event(b"jingle", b"death: no jingle (the mod's own restart / checkpoint load)"); return;
        }
        if let Some(p) = DJ_PLAY {
            let mem = DJ_MEM;
            let r = if !mem.is_null() { p(mem, 0, SND_ASYNC | SND_NODEFAULT | SND_MEMORY) }
                    else { p(core::ptr::addr_of!(DJ_PATH) as *const u8, 0, SND_ASYNC | SND_NODEFAULT | SND_FILENAME) };
            // playtest log (owner 2026-12-14: the jingle never played for them, it does in every test)
            crate::playtest::pt_event(b"jingle", if r == 0 { &b"death: PlaySound FAILED"[..] }
                                      else if mem.is_null() { b"death: jingle started (from the file)" } else { b"death: jingle started (from memory)" });
            if r != 0 {
                DJ_PLAYING.store(1, SeqCst); DJ_STARTS.fetch_add(1, SeqCst);
                crate::dsmute::ds_duck(true, DUCK_MB);
                DJ_DUCK_UNTIL.store(now.wrapping_add(wav_ms()) as usize | 1, SeqCst);
            }
        }
    }
}

/// Test export: jingles started | playing << 8 | read into memory << 16.
#[no_mangle]
pub extern "system" fn c47menu_death_music() -> usize {
    DJ_STARTS.load(SeqCst) & 0xff | (DJ_PLAYING.load(SeqCst) & 1) << 8 | (unsafe { !DJ_MEM.is_null() } as usize) << 16
}
