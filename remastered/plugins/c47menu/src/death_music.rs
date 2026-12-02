//! c47menu: the death jingle (owner's "Full Death Jingle", 2026-12-02). The game's own death has no music of its own
//! (the cut track was never found), so when 47's health reaches 0 this plays <game folder>\Sounds\DeathJingle.wav
//! through winmm's PlaySoundA (async, its own mixer voice) and stops it when the mission is left (47's object gone) or
//! 47 is alive again (a load). Not for the plugin's own restart / checkpoint load (they kill 47 on purpose: the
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
static DJ_ON: AtomicUsize = AtomicUsize::new(0);
static DJ_HERO: AtomicUsize = AtomicUsize::new(0);                  // the hero object being watched
static DJ_ALIVE: AtomicUsize = AtomicUsize::new(0);                 // seen alive (health > 0) since it appeared
static DJ_PLAYING: AtomicUsize = AtomicUsize::new(0);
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

unsafe fn dj_stop() {
    if DJ_PLAYING.swap(0, SeqCst) != 0 { if let Some(p) = DJ_PLAY { p(core::ptr::null(), 0, 0); } }
}

/// Worker, ~5x a second.
pub(crate) unsafe fn dj_tick(now: u32) {
    if DJ_ON.load(SeqCst) == 0 { return; }
    if now.wrapping_sub(DJ_NEXT.load(SeqCst) as u32) >= 0x8000_0000 { return; }
    DJ_NEXT.store(now.wrapping_add(200) as usize, SeqCst);
    let nv = match &NAV { Some(n) => n, None => { dj_stop(); return; } };
    let mut h = DJ_HERO.load(SeqCst);
    if h == 0 || !ok(h, 0x3030) || u32at(h) != rl(nv, VT_PLAYER) {
        let n = hero(nv);
        if n != h { dj_stop(); DJ_ALIVE.store(0, SeqCst); }                 // another mission / a load: the jingle ends
        h = n; DJ_HERO.store(h, SeqCst);
    }
    if h == 0 || !ok(h, 0x3030) { dj_stop(); return; }
    let hp = ((h + 0x3024) as *const i32).read_unaligned();
    if hp > 0 {
        DJ_ALIVE.store(1, SeqCst);
        dj_stop();                                                         // alive again (a load in the same level)
    } else if DJ_ALIVE.swap(0, SeqCst) != 0 {
        if RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 { return; }   // our own restart / checkpoint load
        if let Some(p) = DJ_PLAY {
            if p(core::ptr::addr_of!(DJ_PATH) as *const u8, 0, SND_ASYNC | SND_NODEFAULT | SND_FILENAME) != 0 {
                DJ_PLAYING.store(1, SeqCst); DJ_STARTS.fetch_add(1, SeqCst);
            }
        }
    }
}

/// Test export: jingles started | playing << 8.
#[no_mangle]
pub extern "system" fn c47menu_death_music() -> usize {
    DJ_STARTS.load(SeqCst) & 0xff | (DJ_PLAYING.load(SeqCst) & 1) << 8
}
