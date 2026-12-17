//! c47menu: fight / low-health music (feature `fight_music`, default OFF until the owner has heard it).
//! Tested 2026-12-03 (tests/test_fight_music.py, C1_2 headless): silent at full health, loops once health drops below
//! LowHealth %, stops StopSecs (wall clock) after healing.
//! The unused DirectMusic segment Music/Romania/Mellow Fighting.sgt has no name reference in HitmanDlc, so the game can
//! never pick it. The real route (register it under a free mood id with the music object's vfunc 0x10c, then send
//! MSG_CHANGEMUSIC) needs live RE of the mood stack (tasks/notes/fight-music.md). This prototype takes the cheap route
//! the death jingle proved: a pre-rendered WAV (music-preview/Romania/Mellow Fighting.wav -> <game>\Sounds\FightMusic.wav,
//! copied by build_mod) looped through winmm's PlaySoundA while
//!   - 47's health is below LowHealth percent of the most he had this life, or
//!   - he was hit (health went down) within HitSecs seconds (0 = off: low health only);
//! it stops StopSecs after neither holds, when 47 dies (the death jingle takes the voice), the mission is left or a load
//! makes him well again. PlaySoundA has one voice per process: the fire-mode click skips while it plays (firemode.rs),
//! and the death jingle simply replaces it. It plays over the level's own DirectMusic track (no ducking: needs the
//! music object - see the notes). ini [FightMusic] Enabled=0|1, LowHealth=35, HitSecs=0, StopSecs=4.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

type FnPlaySoundA = unsafe extern "system" fn(*const u8, usize, u32) -> i32;
type FnGetModuleFileNameA4 = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
const SND_ASYNC: u32 = 0x1; const SND_NODEFAULT: u32 = 0x2; const SND_LOOP: u32 = 0x8; const SND_FILENAME: u32 = 0x20000;
static mut FT_PLAY: Option<FnPlaySoundA> = None;
static mut FT_PATH: [u8; 300] = [0; 300];
static FT_ON: AtomicUsize = AtomicUsize::new(0);
static FT_LOW_PCT: AtomicUsize = AtomicUsize::new(35);
static FT_HIT_MS: AtomicUsize = AtomicUsize::new(0);
static FT_STOP_MS: AtomicUsize = AtomicUsize::new(4000);
static FT_HERO: AtomicUsize = AtomicUsize::new(0);
static FT_MAXHP: AtomicUsize = AtomicUsize::new(0);                 // most health seen this life
static FT_LASTHP: AtomicUsize = AtomicUsize::new(0);
static FT_HIT_AT: AtomicUsize = AtomicUsize::new(0);                // tick of the last hit (0 = none)
static FT_CALM_AT: AtomicUsize = AtomicUsize::new(0);               // tick the trigger last held
static FT_FAILED: AtomicUsize = AtomicUsize::new(0);                // PlaySoundA refused (no file): no retry this life
pub(crate) static FT_PLAYING: AtomicUsize = AtomicUsize::new(0);   // (firemode.rs: no click over the music)
static FT_NEXT: AtomicUsize = AtomicUsize::new(0);
static FT_STARTS: AtomicUsize = AtomicUsize::new(0);                // tests: loops started

/// Start-up (worker). `low` / `hit_s` / `stop_s` from [FightMusic]; `k` = kernel32.
pub(crate) unsafe fn ft_init(on: bool, low: u32, hit_s: u32, stop_s: u32, k: *const u8) {
    if !on || k.is_null() { return; }
    let g = export(k, b"GetModuleFileNameA");
    if g == 0 { return; }
    let g: FnGetModuleFileNameA4 = core::mem::transmute(g);
    let out = &mut *core::ptr::addr_of_mut!(FT_PATH);
    let n = g(0, out.as_mut_ptr(), 260) as usize;
    if n == 0 || n >= 260 { return; }
    let mut cut = 0; let mut i = n;
    while i > 0 { i -= 1; if out[i] == b'\\' || out[i] == b'/' { cut = i + 1; break; } }
    if cut == 0 { return; }
    for (j, c) in b"Sounds\\FightMusic.wav\0".iter().enumerate() { out[cut + j] = *c; }
    let mut m = module(b"winmm.dll");
    if m.is_null() {
        let ll = export(k, b"LoadLibraryA");
        if ll == 0 { return; }
        let ll: FnLoadLibraryA = core::mem::transmute(ll);
        m = ll(b"winmm.dll\0".as_ptr());
    }
    let p = export(m, b"PlaySoundA");
    if p == 0 { return; }
    FT_PLAY = Some(core::mem::transmute(p));
    FT_LOW_PCT.store(low.min(100) as usize, SeqCst);
    FT_HIT_MS.store(hit_s.min(600) as usize * 1000, SeqCst);
    FT_STOP_MS.store(stop_s.min(600) as usize * 1000, SeqCst);
    FT_ON.store(1, SeqCst);
}

unsafe fn ft_stop() {
    if FT_PLAYING.swap(0, SeqCst) != 0 {
        // the death jingle may have taken the voice meanwhile: only stop what is ours
        if DJ_PLAYING.load(SeqCst) == 0 { if let Some(p) = FT_PLAY { p(core::ptr::null(), 0, 0); } }
    }
}

fn ft_new_life() {
    FT_MAXHP.store(0, SeqCst); FT_LASTHP.store(0, SeqCst); FT_HIT_AT.store(0, SeqCst);
    FT_CALM_AT.store(0, SeqCst); FT_FAILED.store(0, SeqCst);
}

/// Worker, ~5x a second (after dj_tick).
pub(crate) unsafe fn ft_tick(now: u32) {
    if FT_ON.load(SeqCst) == 0 { return; }
    if now.wrapping_sub(FT_NEXT.load(SeqCst) as u32) >= 0x8000_0000 { return; }
    FT_NEXT.store(now.wrapping_add(200) as usize, SeqCst);
    let nv = match &NAV { Some(n) => n, None => { ft_stop(); return; } };
    let mut h = FT_HERO.load(SeqCst);
    if h == 0 || !ok(h, 0x3030) || u32at(h) != rl(nv, VT_PLAYER) {
        let n = hero(nv);
        if n != h { ft_stop(); ft_new_life(); }                             // another mission / a load
        h = n; FT_HERO.store(h, SeqCst);
    }
    if h == 0 || !ok(h, 0x3030) { ft_stop(); return; }
    if RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 { ft_stop(); return; }   // our own restart / checkpoint load
    let hp = ((h + 0x3024) as *const i32).read_unaligned();
    if hp <= 0 { ft_stop(); ft_new_life(); return; }    // dead: the death jingle's turn (dj_tick ran first and replaced ours)
    let hp = hp as usize;
    let last = FT_LASTHP.swap(hp, SeqCst);
    if hp > FT_MAXHP.load(SeqCst) { FT_MAXHP.store(hp, SeqCst); }
    if last != 0 && hp < last { FT_HIT_AT.store(now.max(1) as usize, SeqCst); }
    let max = FT_MAXHP.load(SeqCst);
    let low = max > 0 && hp * 100 < max * FT_LOW_PCT.load(SeqCst);
    let hit_ms = FT_HIT_MS.load(SeqCst); let hit_at = FT_HIT_AT.load(SeqCst);
    let fight = hit_ms != 0 && hit_at != 0 && now.wrapping_sub(hit_at as u32) < hit_ms as u32;
    if low || fight {
        FT_CALM_AT.store(now.max(1) as usize, SeqCst);
        if FT_PLAYING.load(SeqCst) == 0 && FT_FAILED.load(SeqCst) == 0 && DJ_PLAYING.load(SeqCst) == 0 {
            if let Some(p) = FT_PLAY {
                if p(core::ptr::addr_of!(FT_PATH) as *const u8, 0, SND_ASYNC | SND_NODEFAULT | SND_LOOP | SND_FILENAME) != 0 {
                    FT_PLAYING.store(1, SeqCst); FT_STARTS.fetch_add(1, SeqCst);
                } else {
                    FT_FAILED.store(1, SeqCst);
                }
            }
        }
    } else if FT_PLAYING.load(SeqCst) != 0 {
        let calm = FT_CALM_AT.load(SeqCst);
        if calm == 0 || now.wrapping_sub(calm as u32) >= FT_STOP_MS.load(SeqCst) as u32 { ft_stop(); }
    }
}

/// Test export: loops started | playing << 8 | enabled << 9.
#[no_mangle]
pub extern "system" fn c47menu_fight_music() -> usize {
    FT_STARTS.load(SeqCst) & 0xff | (FT_PLAYING.load(SeqCst) & 1) << 8 | (FT_ON.load(SeqCst) & 1) << 9
}
