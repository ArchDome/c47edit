//! c47menu: the LOADING CURTAIN for loads (owner's playtest 007 note: "Load must be seamless: no menuing through the laptop
//! screens after a load, no flash of the level start. During the save/load loading screen: mute laptop sounds and music,
//! play a mellow track, spinning Silverballer symbol bottom right"). Feature `load_screen`, ini [Menu] LoadScreen=0 (off by
//! default until the saves session has wired it and it is tested). The saves session calls around a load:
//!   ls_show()   - the curtain goes up: from the next frame every frame is black with a spinning pistol silhouette bottom
//!                 right (no text: owner, 2026-12-15); the game's sound is muted and a mellow track loops;
//!   ls_hide()   - the curtain comes down: sound back, track stopped;
//!   ls_active() - is it up?
//! Drawn from ov_swap before everything else (overlay.rs); with it up nothing else draws (no laptop page, no level start).
//! Sound: the track is <game>\Sounds\LoadScreen.wav (ini [Menu] LoadScreenTrack= another path, absolute or relative to the game
//! folder; e.g. the owner's rendered "Mellow Fighting" in music-preview\Romania), played by winmm's PlaySoundA in a loop
//! (own mixer voice). The game's own sound (laptop effects, DirectMusic) is muted through OpenAL's listener gain when the
//! DSOAL layer (dsoal-aldrv.dll, the eax_reverb feature) is loaded - without it the stock DirectSound path has no master
//! volume we can reach, and the curtain is silent-less (laptop sounds keep playing; the track plays on top).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

type FnPlaySoundA = unsafe extern "system" fn(*const u8, usize, u32) -> i32;
type FnGetModuleFileNameA4 = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
type FnAlListenerf = unsafe extern "C" fn(i32, f32);
type FnAlGetListenerf = unsafe extern "C" fn(i32, *mut f32);
const SND_ASYNC: u32 = 0x1; const SND_NODEFAULT: u32 = 0x2; const SND_LOOP: u32 = 0x8; const SND_FILENAME: u32 = 0x20000;
const AL_GAIN: i32 = 0x100A;

pub(crate) static LS_ON: AtomicUsize = AtomicUsize::new(0);          // feature on
/// [Menu] LoadScreenMute (default 1): the curtain mutes the game's sound (dsmute.rs: the DirectSound buffers; and OpenAL's
/// listener gain, which reaches nothing of the game's: see dsmute.rs). 0 = the game's sound plays on under the curtain.
/// Also test_saves_load_theme's sabotage for its mute checks (Q5).
pub(crate) static LS_MUTE_ON: AtomicUsize = AtomicUsize::new(1);
static LS_UP: AtomicUsize = AtomicUsize::new(0);                       // the curtain is up
static LS_FRAMES: AtomicUsize = AtomicUsize::new(0);                   // tests: curtain frames drawn
static LS_SHOWS: AtomicUsize = AtomicUsize::new(0);                    // tests: ls_show calls | ls_hide calls << 8
static LS_MUTED: AtomicUsize = AtomicUsize::new(0);                    // tests: 1 = the listener gain was set to 0
static LS_TRACK: AtomicUsize = AtomicUsize::new(0);                    // tests: 1 = the track was started
static LS_LEAK: AtomicUsize = AtomicUsize::new(0);                     // tests: frames swapped during a save load / restart with the curtain NOT up
static LS_MUTES: AtomicUsize = AtomicUsize::new(0);                    // tests: times the gain was set to 0
static LS_TRACKS: AtomicUsize = AtomicUsize::new(0);                   // tests: times the track was started
static mut LS_PLAY: Option<FnPlaySoundA> = None;
static mut LS_PATH: [u8; 300] = [0; 300];
static mut LS_SET: Option<FnAlListenerf> = None;
static mut LS_GET: Option<FnAlGetListenerf> = None;
static mut LS_GAIN: f32 = 1.0;
static mut LS_T0: u32 = 0;

/// Worker, at start: [Menu] LoadScreen / LoadScreenTrack; winmm and OpenAL entry points.
pub(crate) unsafe fn ls_init(on: bool, k: *const u8, track: &[u8]) {
    if !on { return; }
    LS_ON.store(1, SeqCst);
    let g = export(k, b"GetModuleFileNameA");
    if g != 0 {
        let g: FnGetModuleFileNameA4 = core::mem::transmute(g);
        let out = &mut *core::ptr::addr_of_mut!(LS_PATH);
        let n = g(0, out.as_mut_ptr(), 260) as usize;
        if n > 0 && n < 260 {
            let mut cut = 0; let mut i = n;
            while i > 0 { i -= 1; if out[i] == b'\\' || out[i] == b'/' { cut = i + 1; break; } }
            let abs = track.len() > 2 && (track[1] == b':' || track[0] == b'\\');
            let rel: &[u8] = if track.is_empty() { b"Sounds\\LoadScreen.wav" } else { track };
            if abs { out[..rel.len().min(299)].copy_from_slice(&rel[..rel.len().min(299)]); out[rel.len().min(299)] = 0; }
            else if cut > 0 && cut + rel.len() < 299 { out[cut..cut + rel.len()].copy_from_slice(rel); out[cut + rel.len()] = 0; }
        }
    }
    let mut m = module(b"winmm.dll");
    if m.is_null() {
        let ll = export(k, b"LoadLibraryA");
        if ll != 0 { let ll: FnLoadLibraryA = core::mem::transmute(ll); m = ll(b"winmm.dll\0".as_ptr()); }
    }
    if !m.is_null() { let p = export(m, b"PlaySoundA"); if p != 0 { LS_PLAY = Some(core::mem::transmute(p)); } }
}

/// OpenAL (the DSOAL layer's driver) if it is loaded in this process; else none.
unsafe fn al_find() -> bool {
    if LS_SET.is_some() { return true; }
    for name in [&b"dsoal-aldrv.dll"[..], b"OpenAL32.dll", b"soft_oal.dll"] {
        let m = module(name);
        if m.is_null() { continue; }
        let (s, g) = (export(m, b"alListenerf"), export(m, b"alGetListenerf"));
        if s != 0 && g != 0 { LS_SET = Some(core::mem::transmute(s)); LS_GET = Some(core::mem::transmute(g)); return true; }
    }
    false
}

/// The curtain goes up (game or worker thread): black frames, sound muted, the track loops.
pub fn ls_show() {
    unsafe {
        if LS_ON.load(SeqCst) == 0 || LS_UP.swap(1, SeqCst) != 0 { return; }
        LS_SHOWS.fetch_add(1, SeqCst);
        LS_T0 = match TICKS { Some(t) => t(), None => 0 };
        LS_BAR_T0.store(0, SeqCst);
        if LS_MUTE_ON.load(SeqCst) != 0 && al_find() {
            // (still muted from a load whose fade runs: LS_GAIN already holds the game's own gain)
            if LS_MUTED.load(SeqCst) == 0 { let mut v = 1.0f32; (LS_GET.unwrap())(AL_GAIN, &mut v); LS_GAIN = v; }
            (LS_SET.unwrap())(AL_GAIN, 0.0);
            LS_MUTED.store(1, SeqCst); LS_MUTES.fetch_add(1, SeqCst);
        }
        if LS_MUTE_ON.load(SeqCst) != 0 { ds_mute(true); }          // the game's DirectSound buffers (dsmute.rs)
        tt_pick();                                                  // the spinning object for this load (turntable.rs)
        // the track (owner, 2026-12-10: the main menu theme, fading out as play starts): own waveOut stream (st_*) so it can
        // fade; PlaySoundA (no volume) only if the stream cannot start
        LS_FADE_AT.store(0, SeqCst);
        if st_start() { LS_TRACK.store(1, SeqCst); LS_TRACKS.fetch_add(1, SeqCst); }
        else if let Some(p) = LS_PLAY {
            if LS_PATH[0] != 0 && p(core::ptr::addr_of!(LS_PATH) as *const u8, 0, SND_ASYNC | SND_NODEFAULT | SND_LOOP | SND_FILENAME) != 0 {
                LS_TRACK.store(2, SeqCst); LS_TRACKS.fetch_add(1, SeqCst);
            }
        }
        // playtest 042 ("I just hear the main menu theme playing"): the session log says when this theme starts / stops
        crate::playtest::pt_event(b"music", match LS_TRACK.load(SeqCst) { 1 => &b"load theme on (curtain up, stream)"[..],
            2 => &b"load theme on (curtain up, PlaySound)"[..], _ => &b"curtain up, no load theme"[..] });
    }
}

/// The curtain comes down: sound back, the track stopped.
pub fn ls_hide() {
    unsafe {
        if LS_UP.swap(0, SeqCst) == 0 { return; }
        LS_SHOWS.fetch_add(1 << 8, SeqCst);
        crate::playtest::pt_event(b"music", match LS_TRACK.load(SeqCst) { 1 => &b"load theme fading out (curtain down)"[..],
            2 => &b"load theme stopped (curtain down)"[..], _ => &b"curtain down"[..] });
        if LS_MUTE_ON.load(SeqCst) != 0 { ds_mute(false); }
        match LS_TRACK.swap(0, SeqCst) {
            1 if ST_RUN.load(SeqCst) != 0 => {
                // as play starts: the theme fades out over FADE_MS while the game's sound fades back in (the stream thread)
                let now = match TICKS { Some(t) => t(), None => 0 };
                LS_FADE_AT.store(now as usize | 1, SeqCst);
                return;
            }
            2 => { if let Some(p) = LS_PLAY { p(core::ptr::null(), 0, SND_ASYNC | SND_NODEFAULT); } }
            _ => {}
        }
        if LS_MUTED.swap(0, SeqCst) != 0 { if let Some(s) = LS_SET { s(AL_GAIN, LS_GAIN); } }
    }
}

pub fn ls_active() -> bool { LS_UP.load(SeqCst) != 0 }
/// The curtain's track plays through PlaySoundA (its stream could not start): that voice is not the jingle's any more.
pub(crate) fn ls_track_playsound() -> bool { LS_TRACK.load(SeqCst) == 2 }

// ---- the track's stream: the whole .wav (PCM 16-bit) read once into memory, looped through waveOut by a thread of its own
// (the worker can stall on game calls; a gap would click), with a gain per block. Fading: gain 1 -> 0 over FADE_MS from
// LS_FADE_AT, the game's listener gain back from 0 to what it was over the same time, then the device closes.
const FADE_MS: u32 = 2000;
const NBUF: usize = 4;
const BUF_FRAMES: usize = 4096;                                     // ~93 ms at 44.1 kHz
static LS_FADE_AT: AtomicUsize = AtomicUsize::new(0);               // tick | 1 the fade began (0 = playing at full volume)
static ST_RUN: AtomicUsize = AtomicUsize::new(0);                   // the stream thread runs
static ST_FADE_LEN: AtomicUsize = AtomicUsize::new(0);              // tests: ms from the last fade's start (ls_hide) to the stream's end
static ST_DBG: AtomicUsize = AtomicUsize::new(0);                   // tests: blocks written | fades done << 16 | load error << 24
static mut ST_PCM: *const i16 = core::ptr::null();
static mut ST_FRAMES: usize = 0;
static mut ST_FMT: [u16; 9] = [0; 9];                               // WAVEFORMATEX: tag, channels, rate (2), bytes/s (2), align, bits, cbSize 0
#[repr(C)] struct WaveHdr { data: *mut u8, len: u32, rec: u32, user: usize, flags: u32, loops: u32, next: usize, res: usize }
type FnWoOpen = unsafe extern "system" fn(*mut usize, u32, *const u16, usize, usize, u32) -> u32;
type FnWoHdr = unsafe extern "system" fn(usize, *mut WaveHdr, u32) -> u32;
type FnWo1 = unsafe extern "system" fn(usize) -> u32;
pub(crate) type FnCreateFileA2 = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
pub(crate) type FnReadFile2 = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
pub(crate) type FnGetFileSize = unsafe extern "system" fn(isize, *mut u32) -> u32;
pub(crate) type FnClose = unsafe extern "system" fn(isize) -> i32;

/// The .wav into memory (once). false = no file / not 16-bit PCM.
unsafe fn st_load() -> bool {
    if !ST_PCM.is_null() { return true; }
    let k = module(b"kernel32.dll");
    let (cf, rf, gs, ch, va) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"GetFileSize"), export(k, b"CloseHandle"), export(k, b"VirtualAlloc"));
    if cf == 0 || rf == 0 || gs == 0 || ch == 0 || va == 0 || LS_PATH[0] == 0 { ST_DBG.store(1 << 24, SeqCst); return false; }
    let cf: FnCreateFileA2 = core::mem::transmute(cf); let rf: FnReadFile2 = core::mem::transmute(rf);
    let gs: FnGetFileSize = core::mem::transmute(gs); let ch: FnClose = core::mem::transmute(ch); let va: FnVirtualAlloc = core::mem::transmute(va);
    let h = cf(core::ptr::addr_of!(LS_PATH) as *const u8, 0x8000_0000, 1, 0, 3, 0x80, 0);
    if h == -1 { ST_DBG.store(2 << 24, SeqCst); return false; }
    let n = gs(h, core::ptr::null_mut()) as usize;
    if n < 64 || n > 200 << 20 { ch(h); ST_DBG.store(3 << 24, SeqCst); return false; }
    let buf = va(core::ptr::null_mut(), n, 0x3000, 0x04);
    if buf.is_null() { ch(h); ST_DBG.store(4 << 24, SeqCst); return false; }
    let mut got = 0u32;
    let read_ok = rf(h, buf, n as u32, &mut got, 0) != 0 && got as usize == n;
    ch(h);
    if !read_ok { ST_DBG.store(5 << 24, SeqCst); return false; }
    let b = core::slice::from_raw_parts(buf, n);
    let u32le = |i: usize| u32::from_le_bytes([b[i], b[i + 1], b[i + 2], b[i + 3]]) as usize;
    if &b[0..4] != b"RIFF" || &b[8..12] != b"WAVE" { ST_DBG.store(6 << 24, SeqCst); return false; }
    let (mut i, mut fmt_ok, mut data) = (12usize, false, (0usize, 0usize));
    while i + 8 <= n {
        let (id, len) = (&b[i..i + 4], u32le(i + 4));
        if id == b"fmt " && len >= 16 && i + 8 + 16 <= n {
            let f = &mut *core::ptr::addr_of_mut!(ST_FMT);
            for k in 0..8 { f[k] = u16::from_le_bytes([b[i + 8 + 2 * k], b[i + 9 + 2 * k]]); }
            f[8] = 0;
            fmt_ok = f[0] == 1 && f[7] == 16 && (f[1] == 1 || f[1] == 2);
        } else if id == b"data" { data = (i + 8, len.min(n - (i + 8))); break; }
        i += 8 + len + (len & 1);
    }
    let align = ST_FMT[6] as usize;
    if !fmt_ok || align == 0 || data.1 < align * BUF_FRAMES { ST_DBG.store(7 << 24, SeqCst); return false; }
    ST_FRAMES = data.1 / align;
    ST_PCM = buf.add(data.0) as *const i16;
    true
}

/// Start the stream thread (or keep the running one: a new load while the last one fades = full volume again).
unsafe fn st_start() -> bool {
    if ST_RUN.load(SeqCst) != 0 { return true; }
    if !st_load() { return false; }
    let ct = export(module(b"kernel32.dll"), b"CreateThread");
    if ct == 0 { return false; }
    ST_RUN.store(1, SeqCst);
    let ct: FnCreateThread = core::mem::transmute(ct);
    let th = ct(core::ptr::null_mut(), 0, st_thread, core::ptr::null_mut(), 0, core::ptr::null_mut());
    if th.is_null() { ST_RUN.store(0, SeqCst); return false; }
    true
}

unsafe extern "system" fn st_thread(_: *mut u8) -> u32 {
    let mut m = module(b"winmm.dll");
    if m.is_null() {
        let ll = export(module(b"kernel32.dll"), b"LoadLibraryA");
        if ll != 0 { let ll: FnLoadLibraryA = core::mem::transmute(ll); m = ll(b"winmm.dll\0".as_ptr()); }
    }
    let sl = export(module(b"kernel32.dll"), b"Sleep");
    let f = |n: &[u8]| if m.is_null() { 0 } else { export(m, n) };
    let (op, pr, wr, up, rs, cl) = (f(b"waveOutOpen"), f(b"waveOutPrepareHeader"), f(b"waveOutWrite"), f(b"waveOutUnprepareHeader"), f(b"waveOutReset"), f(b"waveOutClose"));
    if op == 0 || pr == 0 || wr == 0 || up == 0 || rs == 0 || cl == 0 || sl == 0 { ST_RUN.store(0, SeqCst); ST_DBG.fetch_or(9 << 24, SeqCst); return 1; }
    let (op, pr, wr, up): (FnWoOpen, FnWoHdr, FnWoHdr, FnWoHdr) = (core::mem::transmute(op), core::mem::transmute(pr), core::mem::transmute(wr), core::mem::transmute(up));
    let (rs, cl): (FnWo1, FnWo1) = (core::mem::transmute(rs), core::mem::transmute(cl));
    let sleep: FnSleep = core::mem::transmute(sl);
    let mut dev = 0usize;
    if op(&mut dev, 0xffff_ffff, core::ptr::addr_of!(ST_FMT) as *const u16, 0, 0, 0) != 0 { ST_RUN.store(0, SeqCst); ST_DBG.fetch_or(8 << 24, SeqCst); return 1; }
    let ch = ST_FMT[1] as usize;
    let mut bufs = [[0i16; BUF_FRAMES * 2]; NBUF];
    let mut hdr: [WaveHdr; NBUF] = core::mem::zeroed();
    for i in 0..NBUF { hdr[i].flags = 1; }                           // WHDR_DONE: free to fill
    let mut prepared = [false; NBUF];
    let mut pos = 0usize;
    let mut game_gain = false;
    loop {
        let now = match TICKS { Some(t) => t(), None => 0 };
        let fa = LS_FADE_AT.load(SeqCst);
        // (signed: fa is ls_hide's tick | 1, so in the same GetTickCount tick - or with `now` read just before the hide -
        // now - fa is negative; unsigned it wrapped to ~4e9, min() made it FADE_MS and the theme stopped dead with no
        // fade, about every second load. Found by test_saves_load_theme's fade length, Q5 2026-12-22)
        let el = if fa == 0 { 0 } else { (now.wrapping_sub(fa as u32) as i32).max(0) as u32 }.min(FADE_MS);
        let g = if fa == 0 { 1.0f32 } else { 1.0 - el as f32 / FADE_MS as f32 };
        if fa != 0 && LS_MUTED.load(SeqCst) != 0 {                  // the game's sound back in over the same time
            if let Some(s) = LS_SET { s(AL_GAIN, LS_GAIN * (1.0 - g)); game_gain = true; }
        }
        if fa != 0 && el >= FADE_MS { ST_FADE_LEN.store(now.wrapping_sub(fa as u32) as usize, SeqCst); break; }
        for i in 0..NBUF {
            if hdr[i].flags & 1 == 0 { continue; }
            if prepared[i] { up(dev, &mut hdr[i], 32); prepared[i] = false; }
            let out = &mut bufs[i];
            let gg = g * g;                                           // (squared: an even-sounding fade)
            for fr in 0..BUF_FRAMES {
                for c in 0..ch { out[fr * ch + c] = ((*ST_PCM.add(pos * ch + c)) as f32 * gg) as i16; }
                pos += 1; if pos >= ST_FRAMES { pos = 0; }
            }
            hdr[i] = WaveHdr { data: out.as_mut_ptr() as *mut u8, len: (BUF_FRAMES * ch * 2) as u32, rec: 0, user: 0, flags: 0, loops: 0, next: 0, res: 0 };
            if pr(dev, &mut hdr[i], 32) == 0 { prepared[i] = true; wr(dev, &mut hdr[i], 32); ST_DBG.fetch_add(1, SeqCst); }
            else { hdr[i].flags = 1; }
        }
        sleep(10);
    }
    rs(dev);
    for i in 0..NBUF { if prepared[i] { up(dev, &mut hdr[i], 32); } }
    cl(dev);
    if LS_MUTED.swap(0, SeqCst) != 0 || game_gain { if let Some(s) = LS_SET { s(AL_GAIN, LS_GAIN); } }
    LS_FADE_AT.store(0, SeqCst);
    ST_DBG.fetch_add(1 << 16, SeqCst);
    ST_RUN.store(0, SeqCst);
    0
}
/// Tests: how long the last fade-out ran, in ms of real time (ls_hide's fade start to the stream's end; 0 = none yet). The
/// test's own clock can't see it: its samples around the curtain's end can be seconds apart (sound=True, Q5).
#[no_mangle] pub extern "system" fn c47menu_ls_fade_ms() -> usize { ST_FADE_LEN.load(SeqCst) }
/// Tests: stream blocks written (low 16 bits) | fades done << 16 | load error << 24 (1 no API / path, 2 no file, 3 size, 4 alloc,
/// 5 read, 6 not RIFF, 7 not 16-bit PCM, 8 no device, 9 no winmm) | running << 31.
#[no_mangle] pub extern "system" fn c47menu_ls_stream() -> usize { (ST_DBG.load(SeqCst) & 0x7fff_ffff) | ST_RUN.load(SeqCst) << 31 }

/// Test exports.
#[no_mangle] pub extern "system" fn c47menu_ls_show() -> usize { ls_show(); ls_active() as usize }
#[no_mangle] pub extern "system" fn c47menu_ls_hide() -> usize { ls_hide(); ls_active() as usize }
/// active | frames drawn << 8 | muted << 28 | track started << 29 | shows (low byte of the call counts) << 16 .. (8 bits)
/// Tests: frames that went out during a load / restart without the curtain.
#[no_mangle] pub extern "system" fn c47menu_ls_tracks() -> usize { LS_TRACKS.load(SeqCst) }
#[no_mangle] pub extern "system" fn c47menu_ls_mutes() -> usize { LS_MUTES.load(SeqCst) }
#[no_mangle] pub extern "system" fn c47menu_ls_leak() -> usize { LS_LEAK.load(SeqCst) }
/// Tests: OpenAL's listener gain x 1000 right now (0xffff = no OpenAL / DSOAL layer in this process).
#[no_mangle] pub extern "system" fn c47menu_ls_gain() -> usize {
    unsafe { if !al_find() { return 0xffff; } let mut v = -1.0f32; (LS_GET.unwrap())(AL_GAIN, &mut v); (v * 1000.0 + 0.5) as usize }
}
#[no_mangle] pub extern "system" fn c47menu_ls() -> usize {
    ls_active() as usize | (LS_FRAMES.load(SeqCst) & 0xffff) << 8 | (LS_SHOWS.load(SeqCst) & 0xff) << 24
        | (LS_MUTED.load(SeqCst) & 1) << 22 | (LS_TRACK.load(SeqCst) & 1) << 23
}

fn sin_a(a: f32) -> f32 {
    let mut x = a; while x > 3.14159265 { x -= 6.2831853; } while x < -3.14159265 { x += 6.2831853; }
    let x2 = x * x;
    x * (1.0 - x2 / 6.0 * (1.0 - x2 / 20.0 * (1.0 - x2 / 42.0 * (1.0 - x2 / 72.0))))
}

static mut GLF: [usize; 7] = [0; 7];             // glClear glClearColor glBegin glEnd glVertex2f glEnable glBlendFunc

/// SwapBuffers hook (game thread): true = the curtain was drawn (nothing else draws this frame).
// ---- the game's own loading screen as the curtain (owner, 2026-12-10: "make the save load look more official and smooth ...
// take advantage of actually loading screens we already have"). A load restarts the level through its <level>_Pre scene
// (QuitLevel, restart.rs): that scene IS the level's loading screen (C1_2: "Ambush at the Wang Fou Restaurant" art), up for
// ~0.6 s. Its frames go out as the game draws them (no curtain) and each is read back (glReadPixels, before any overlay);
// the rest of the load (the fresh level, its briefing laptop, the replay) shows the last one instead of black. A later load
// in the same level has it from its first frame. Black only before the first _Pre frame of a level (or another window size).
static LS_PRE_SEQ: AtomicUsize = AtomicUsize::new(0);               // curtain down: the push it read back after << 4 | frames read
static LS_PRE: AtomicUsize = AtomicUsize::new(0);                   // tests: _Pre frames seen | captured << 16
static LS_ART: AtomicUsize = AtomicUsize::new(0);                   // tests: curtain frames drawn with the art
static mut CAP: *mut u8 = core::ptr::null_mut();
static mut CAP_SZ: usize = 0;
static mut CAP_W: i32 = 0;
static mut CAP_H: i32 = 0;
// the game's red loading bar (owner, playtest 022: "use the game's own red loading bar"): the _Pre screen draws it along the
// bottom edge, rgb (127, 0, 0), 1/240 of the height, from the left. After _Pre the curtain shows the captured frame and goes
// on drawing the bar from where the capture had it (LS_BAR0, per mille) towards full, a little slower the longer it takes.
pub(crate) static LS_BAR_ON: AtomicUsize = AtomicUsize::new(1);      // [Menu] LoadBar
static LS_BAR0: AtomicUsize = AtomicUsize::new(0);
static LS_BAR_T0: AtomicUsize = AtomicUsize::new(0);                 // first curtain frame with the art (ticks | 1)
static LS_BAR_NOW: AtomicUsize = AtomicUsize::new(0);                // tests: the bar drawn last (per mille) | frames << 16
const BAR_MS: f32 = 3000.0;
static mut CAP_NAME: [u8; 64] = [0; 64];                            // the _Pre scene it came from (lower case)
static mut LOAD_NAME: [u8; 64] = [0; 64];                           // the mission scene the load started in (lower case) + "_pre"
static mut GLX: [usize; 2] = [0; 2];                                // glReadPixels, glDrawPixels
/// The current scene's name, lower case (e.g. "c1_hongkong\c1_2_pre"): the last one the engine pushed (airport.rs's
/// hook). Not the scene object's name getter (vfunc 0x84): called from SwapBuffers during the switch it ended the process.
unsafe fn scene_name(out: &mut [u8; 64]) -> usize { crate::airport::am_scene(out) }
fn ends_pre(s: &[u8], n: usize) -> bool { n > 4 && &s[n - 4..n] == b"_pre" }
/// Game thread, at a load's start (saves.rs / checkpoint.rs): which level's loading screen this load will show.
pub(crate) unsafe fn ls_load_start() {
    let mut nm = [0u8; 64];
    // the last LEVEL scene (playtest 030: a load from the pause menu's save screen started with "OptionsScreen" as the
    // last scene pushed -> no art for the whole curtain: black + the spinning pistol only)
    let n = crate::airport::am_level_scene(&mut nm);
    let l = &mut *core::ptr::addr_of_mut!(LOAD_NAME);
    *l = [0; 64];
    if n == 0 || n + 4 >= 64 { return; }
    let n = if n > 7 && &nm[n - 7..n] == b"_laptop" { n - 7 } else { n };   // (after a death: the level's laptop scene)
    if ends_pre(&nm, n) { l[..n].copy_from_slice(&nm[..n]); } else { l[..n].copy_from_slice(&nm[..n]); l[n..n + 4].copy_from_slice(b"_pre"); }
}
unsafe fn gl_x() -> bool {
    if GLX[0] != 0 { return true; }
    let gl = module(b"opengl32.dll");
    if gl.is_null() { return false; }
    let (r, d) = (export(gl, b"glReadPixels"), export(gl, b"glDrawPixels"));
    if r == 0 || d == 0 { return false; }
    GLX = [r, d];
    true
}
/// SwapBuffers (game thread), any load curtain: in a _Pre scene = the game's loading screen is this frame - read it back
/// (once per frame: `grab`) and tell the curtain to stay down.
pub(crate) unsafe fn ls_pre(g: &Gl, hdc: usize, grab: bool) -> bool {
    let mode = LS_ART_MODE.load(SeqCst);
    if mode == 0 { return false; }
    let mut nm = [0u8; 64];
    let n = scene_name(&mut nm);
    if !ends_pre(&nm, n) { return false; }
    if !grab { return true; }
    LS_PRE.fetch_add(1, SeqCst);
    if mode == 1 { return true; }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 || !gl_x() { return true; }
    let need = (r[2] as usize) * (r[3] as usize) * 3;
    if CAP_SZ < need {
        let va = export(module(b"kernel32.dll"), b"VirtualAlloc");
        if va == 0 { return true; }
        let va: FnVirtualAlloc = core::mem::transmute(va);
        let p = va(core::ptr::null_mut(), need, 0x3000, 0x04);       // (an old smaller buffer stays: a few MB, once per size)
        if p.is_null() { return true; }
        CAP = p; CAP_SZ = need;
    }
    let rd: unsafe extern "system" fn(i32, i32, i32, i32, u32, u32, *mut u8) = core::mem::transmute(GLX[0]);
    (g.push_cattrib)(0x0000_0001);                                   // GL_CLIENT_PIXEL_STORE_BIT
    (g.pixel_store)(0x0d05, 1);                                      // GL_PACK_ALIGNMENT
    rd(0, 0, r[2], r[3], 0x1907, 0x1401, CAP);                       // GL_RGB, GL_UNSIGNED_BYTE (the back buffer: what goes out now)
    (g.pop_cattrib)();
    CAP_W = r[2]; CAP_H = r[3];
    // the bar in the captured frame: the red run from the left on the bottom row (row 0 of the read-back)
    let mut x = 0usize;
    while x < r[2] as usize { let p = CAP.add(x * 3); if *p > 100 && *p.add(1) < 40 && *p.add(2) < 40 { x += 1; } else { break; } }
    LS_BAR0.store(x * 1000 / r[2] as usize, SeqCst); LS_BAR_T0.store(0, SeqCst);
    (*core::ptr::addr_of_mut!(CAP_NAME)).copy_from_slice(&nm);
    LS_PRE.fetch_add(1 << 16, SeqCst);
    true
}
/// The curtain's background: the captured loading screen of this load's level, if there is one at this window size.
pub(crate) unsafe fn ls_backdrop(g: &Gl, w: i32, h: i32) -> bool {
    if LS_ART_MODE.load(SeqCst) < 3 { return false; }
    if CAP.is_null() || CAP_W != w || CAP_H != h || !gl_x() { return false; }
    let (c, l) = (&*core::ptr::addr_of!(CAP_NAME), &*core::ptr::addr_of!(LOAD_NAME));
    if c[0] == 0 || c != l { return false; }
    let dp: unsafe extern "system" fn(i32, i32, u32, u32, *const u8) = core::mem::transmute(GLX[1]);
    (g.push_attrib)(0x000f_ffff);
    (g.push_cattrib)(0x0000_0001);
    for cap in [0x0c11u32, 0x0de1, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0b44, 0x0b90, 0x0de0, 0x0be2] { (g.disable)(cap); }
    (g.viewport)(0, 0, w, h);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.pixel_store)(0x0cf5, 1);                                      // GL_UNPACK_ALIGNMENT
    (g.color)(1.0, 1.0, 1.0, 1.0);
    (g.raster)(-1.0, -1.0);
    dp(w, h, 0x1907, 0x1401, CAP);
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)();
    (g.pop_attrib)();
    LS_ART.fetch_add(1, SeqCst);
    true
}
/// Tests: the curtain's red bar - last drawn (per mille) | frames drawn << 16; and the captured frame's bar (per mille).
#[no_mangle] pub extern "system" fn c47menu_ls_bar() -> usize { LS_BAR_NOW.load(SeqCst) }
#[no_mangle] pub extern "system" fn c47menu_ls_bar0() -> usize { LS_BAR0.load(SeqCst) }
/// Tests: _Pre frames seen | captured << 16 (16 bits each, wrapping) - and curtain frames drawn with the art.
#[no_mangle] pub extern "system" fn c47menu_ls_pre() -> usize { (LS_PRE.load(SeqCst) & 0xffff) | (LS_PRE.load(SeqCst) >> 16 & 0xffff) << 16 }
#[no_mangle] pub extern "system" fn c47menu_ls_art() -> usize { LS_ART.load(SeqCst) }
/// Tests: 0 off, 1 scene name only, 2 + read back, 3 + draw (default).
static LS_ART_MODE: AtomicUsize = AtomicUsize::new(3);
#[no_mangle] pub extern "system" fn c47menu_ls_art_mode(m: usize) -> usize { LS_ART_MODE.swap(m, SeqCst) }
/// Tests: the current scene name's length | its last three characters << 8.
#[no_mangle] pub unsafe extern "system" fn c47menu_ls_scene() -> usize {
    let mut nm = [0u8; 64];
    let n = scene_name(&mut nm);
    let mut v = n & 0xff;
    for i in 0..3 { if n > i { v |= (nm[n - 1 - i] as usize) << (8 + 8 * i); } }
    v
}

pub(crate) unsafe fn ls_draw(g: &Gl, hdc: usize) -> bool {
    if LS_UP.load(SeqCst) == 0 {
        if LS_ON.load(SeqCst) != 0 && (SV_LOADING.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0) { LS_LEAK.fetch_add(1, SeqCst); }
        // the level's own start goes through its _Pre scene too: read that loading screen back now, so the FIRST load in
        // this level has its art from the curtain's first frame (playtest 030: the first load showed black + the pistol,
        // the next one the splash; the _Pre scene is up ~0.1 s and a busy load could draw no frame of it)
        // Only the first frames after each scene push: the last pushed scene can keep its "_pre" name long after the
        // _Pre scene is gone, and a read-back on every frame of play broke the respawn from the death screen
        // (test_saves_respawn: the briefing laptop was never pressed through).
        if LS_ON.load(SeqCst) != 0 && CK_PHASE.load(SeqCst) == 0 {
            let seq = crate::airport::am_seq() & 0x0fff_ffff;
            let st = LS_PRE_SEQ.load(SeqCst);
            let k = if st >> 4 == seq { st & 0xf } else { 0 };
            if k < 3 && ls_pre(g, hdc, true) { LS_PRE_SEQ.store(seq << 4 | (k + 1), SeqCst); }
        }
        return false;
    }
    if ls_pre(g, hdc, true) { return false; }                       // the game's own loading screen goes out (ck_curtain stays down too)
    if GLF[0] == 0 {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return false; }
        let n: [&[u8]; 7] = [b"glClear", b"glClearColor", b"glBegin", b"glEnd", b"glVertex2f", b"glEnable", b"glBlendFunc"];
        for i in 0..7 { GLF[i] = export(gl, n[i]); }
        if GLF.iter().any(|&f| f == 0) { GLF[0] = 0; return false; }
    }
    let clear: FnGl1 = core::mem::transmute(GLF[0]);
    let color: FnGl4f = core::mem::transmute(GLF[1]);
    let begin: FnGl1 = core::mem::transmute(GLF[2]);
    let end: FnGl0 = core::mem::transmute(GLF[3]);
    let v: unsafe extern "system" fn(f32, f32) = core::mem::transmute(GLF[4]);
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return false; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    (g.push_attrib)(0x000f_ffff);
    (g.disable)(0x0c11);                                            // GL_SCISSOR_TEST
    (g.viewport)(0, 0, r[2], r[3]);
    color(0.0, 0.0, 0.0, 1.0);
    clear(0x4000 | 0x100);
    let art = ls_backdrop(g, r[2], r[3]);                           // the level's loading screen, once seen (else black)
    // the spinning pistol (a Silverballer in profile, as polygons), bottom right: turns about its centre once in 2.4 s
    let now = match TICKS { Some(t) => t(), None => 0 };
    let ang = (now.wrapping_sub(LS_T0) % 2400) as f32 / 2400.0 * 6.2831853;
    let (sn, cs) = (sin_a(ang), sin_a(ang + 1.5707963));
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);          // y up: bottom right = (cw - m, m)
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0b44, 0x0b90, 0x0de0] { (g.disable)(cap); }
    let s = ch / 14.0;                                              // the pistol is ~2 s wide, 1.3 s high in its own units
    let (cx, cy) = (cw - s * 2.8 - ch * crate::turntable::SHIFT, s * 2.2);
    // parts in the pistol's own frame (x right, y up, units of s / 2): slide + barrel, frame, grip, trigger guard
    let parts: [[(f32, f32); 4]; 5] = [
        [(-2.0, 0.55), (1.8, 0.55), (1.8, 0.05), (-2.0, 0.05)],     // slide / barrel
        [(-1.6, 0.05), (1.0, 0.05), (1.0, -0.25), (-1.6, -0.25)],   // frame
        [(-1.6, -0.25), (-0.9, -0.25), (-1.2, -1.45), (-1.9, -1.45)],   // grip
        [(-0.5, -0.25), (0.1, -0.25), (0.1, -0.6), (-0.5, -0.6)],   // trigger guard
        [(1.8, 0.62), (1.95, 0.62), (1.95, 0.55), (1.8, 0.55)],     // front sight
    ];
    if !tt_draw(g, cw, ch, now.wrapping_sub(LS_T0)) {               // the pre-rendered turntable (turntable.rs), else the polygon pistol
        color(0.82, 0.84, 0.88, 1.0);
        begin(7);                                                   // GL_QUADS
        for q in parts.iter() { for &(px, py) in q.iter() { let (x, y) = (px * s * 0.5, py * s * 0.5); v(cx + x * cs - y * sn, cy + x * sn + y * cs); } }
        end();
    }
    if art && LS_BAR_ON.load(SeqCst) != 0 {
        // the game's bar, going on from the capture's: f0 + (1 - f0) * t / (t + BAR_MS) - never quite full until play starts
        let mut t0 = LS_BAR_T0.load(SeqCst);
        if t0 == 0 { t0 = now.max(1) as usize; LS_BAR_T0.store(t0, SeqCst); }
        let t = now.wrapping_sub(t0 as u32) as f32;
        let f0 = LS_BAR0.load(SeqCst) as f32 / 1000.0;
        let f = f0 + (1.0 - f0) * (t / (t + BAR_MS));
        let bh = { let b = (ch / 240.0 + 0.5) as i32; if b < 2 { 2.0 } else { b as f32 } };
        (g.color)(127.0 / 255.0, 0.0, 0.0, 1.0);                     // (glColor - `color` here is glClearColor)
        begin(7);
        v(0.0, 0.0); v(cw * f, 0.0); v(cw * f, bh); v(0.0, bh);
        end();
        LS_BAR_NOW.store((f * 1000.0) as usize | (LS_BAR_NOW.load(SeqCst) >> 16).wrapping_add(1) << 16, SeqCst);
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
    LS_FRAMES.fetch_add(1, SeqCst);
    true
}
