//! c47menu: on-screen performance readout + per-second CSV log (owner 2026-12-20: "jitteriness in Find the Uwa Tribe;
//! track FPS, frame pacing and whatever characterises game feel, especially aiming; my older laptop must run it").
//!
//! [Menu] PerfOverlay=1 shows it (Options > Graphics > Post FX & camera: "Performance readout"); PerfOverlayKey
//! (default 80 = P; 0 = no key) toggles it in game (not while the console or the laptop is up). PerfLog=1 writes the
//! numbers once a second to <game>\Feedback\perf_<date>_<time>.csv also while the readout is hidden (it is always
//! written while the readout is shown).
//!
//! Timing: the top of the overlay's SwapBuffers hook (ov_swap, before any of our per-frame work) reads
//! RtlQueryPerformanceCounter - one frame = the time between two of those, the same point the headless harness
//! stamps (tools/re/headless.py frame_clock), so tools/tests/test_perf_overlay.py can compare the numbers 1:1.
//! Shown (top right, under the HUD's weapon box, in the HUD's own box / text look):
//!   FPS (frames / time over the last 0.5 s) and the mean frame time in ms;
//!   1% low (1000 / mean of the slowest 1% of the frames of the last ~5 s) and the worst frame of the last 5 s;
//!   hitches: frames longer than 2x the median frame of the previous 0.5 s, counted since the last load (a frame over
//!   1 s = a level load / restart / save load resets it);
//!   aim (while the camera turns): the camera's yaw change per frame and its judder = relative sd of the camera's
//!   turn speed per frame (deg/s) over the turning frames of the last 0.5 s. The camera heading is c47turn's
//!   c47turn_cam[7] (the camera heading CH it keeps every follow-camera frame; free look / unlocked / classic all
//!   write it). A steady mouse turn should move the camera the same deg/s every frame: judder near 0 %; a camera
//!   that updates in 30 Hz steps under a 165 Hz display shows ~30 % (stock C47's turn logic: tools/re/frame_pacing.py).
//!   Without c47turn the line is left out.
//!   A graph of the last 2.5 s: one bar per 25 ms of time, as tall as the longest frame in it (full height = 33 ms;
//!   the faint line = 16.7 ms, 60 fps); bars of hitch frames are drawn orange.
//! Cost: one QPC read + a few float ops per frame while hidden; drawing ~5 text lines + ~100 quads while shown
//! (measured in tests/test_perf_overlay.py: on vs off).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static PO_ON: AtomicUsize = AtomicUsize::new(0);         // the readout is shown
pub(crate) static PO_LOG: AtomicUsize = AtomicUsize::new(0);        // [Menu] PerfLog
pub(crate) static PO_KEY: AtomicUsize = AtomicUsize::new(0x50);     // [Menu] PerfOverlayKey (P)

type FnQpc = unsafe extern "system" fn(*mut i64) -> u8;
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnWriteFile = unsafe extern "system" fn(isize, *const u8, u32, *mut u32, usize) -> i32;
type FnMkdir = unsafe extern "system" fn(*const u8, usize) -> i32;
type FnModName = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
type FnLocalTime = unsafe extern "system" fn(*mut u16);

const RING: usize = 2048;                                          // frames kept (12 s at 165 fps)
static mut T: [f64; RING] = [0.0; RING];                           // present time (s) of frame k
static mut DT: [f32; RING] = [0.0; RING];                          // its frame time (ms)
static mut HITCH: [u8; RING] = [0; RING];
static mut N: usize = 0;                                           // frames recorded
static mut QPC: usize = 0;
static mut FREQ: f64 = 0.0;
static mut LAST: f64 = 0.0;
static mut INIT: u8 = 0;                                           // 0 not yet, 1 ready, 2 failed
// the shown numbers, made every 0.5 s
static mut WIN_T0: f64 = 0.0;
static mut WIN_K0: usize = 0;
static mut MED: f32 = 0.0;                                         // median frame (ms) of the last window
pub(crate) static mut SHOWN: [f32; 12] = [0.0; 12];                // fps, ms, low1, worst, median, hitches, aim step, judder, aim on, frames, loads, -
static mut HITCHES: u32 = 0;
static mut LOADS: u32 = 0;
// aim: c47turn's camera heading
static mut CAM: usize = 0;                                         // &c47turn_cam (0 = not looked up / none)
static mut CAM_TRY: u8 = 0;
static mut CH_PREV: f32 = 0.0;
static mut CH_HAVE: bool = false;
static mut MOVING_AGO: u32 = 99;                                   // frames since the camera last turned
static mut AIM_N: u32 = 0; static mut AIM_STEP: f32 = 0.0; static mut AIM_W: f64 = 0.0; static mut AIM_W2: f64 = 0.0;
static mut AIM_SHOWN_UNTIL: f64 = 0.0;
// CSV
static mut LOG_H: isize = -1;
static mut LOG_FAIL: bool = false;
static mut LOG_T: f64 = 0.0;
static mut LOG_K: usize = 0;
static mut LOG_HITCH0: u32 = 0;
static mut T_START: f64 = 0.0;
pub(crate) static PO_DRAWS: AtomicUsize = AtomicUsize::new(0);
static mut BOX: [f32; 6] = [0.0; 6];                               // last drawn box (window pixels) + window size, for tests

unsafe fn now() -> f64 {
    if QPC == 0 { return 0.0; }
    let mut q = 0i64; (core::mem::transmute::<usize, FnQpc>(QPC))(&mut q); q as f64 / FREQ
}

unsafe fn init() {
    INIT = 2;
    let nt = module(b"ntdll.dll");
    if nt.is_null() { return; }
    let (q, f) = (export(nt, b"RtlQueryPerformanceCounter"), export(nt, b"RtlQueryPerformanceFrequency"));
    if q == 0 || f == 0 { return; }
    let mut fr = 0i64; (core::mem::transmute::<usize, FnQpc>(f))(&mut fr);
    if fr <= 0 { return; }
    QPC = q; FREQ = fr as f64;
    let num = |key: &[u8]| -> Option<i32> {
        let mut b = [0u8; 12]; ini_str(b"Menu\0", key, &mut b);
        let n = b.iter().position(|&c| c == 0).unwrap_or(0);
        if n == 0 || !b[..n].iter().all(|c| c.is_ascii_digit()) { return None; }
        Some(b[..n].iter().fold(0i32, |a, &c| a.saturating_mul(10).saturating_add((c - b'0') as i32)))
    };
    if let Some(v) = num(b"PerfOverlay\0") { PO_ON.store((v != 0) as usize, SeqCst); }
    if let Some(v) = num(b"PerfLog\0") { PO_LOG.store((v != 0) as usize, SeqCst); }
    if let Some(v) = num(b"PerfOverlayKey\0") { PO_KEY.store(v as usize & 0xff, SeqCst); }
    LAST = now(); T_START = LAST; WIN_T0 = LAST; LOG_T = LAST;
    INIT = 1;
}

/// Window hook (game thread): the toggle key. true = taken (key-down, its repeats and key-up).
pub(crate) unsafe fn po_key(msg: u32, wp: usize, lp: isize) -> bool {
    let k = PO_KEY.load(SeqCst);
    if k == 0 || wp != k || !(msg == 0x0100 || msg == 0x0101) || CONSOLE.load(SeqCst) != 0 || laptop_up() { return false; }
    if crate::window::keys_screen_up() { return false; }            // a key being bound / a name typed: P is theirs
    if msg == 0x0100 && lp & (1 << 30) == 0 { PO_ON.fetch_xor(1, SeqCst); }
    true
}

/// Options row: set (live).
pub(crate) fn po_set(on: bool) { PO_ON.store(on as usize, SeqCst); }

/// Top of ov_swap (game thread, every presented frame): time the frame. Cheap while hidden.
pub(crate) unsafe fn po_frame() {
    if INIT == 0 { init(); }
    if INIT != 1 { return; }
    let t = now();
    let dt = ((t - LAST) * 1000.0) as f32; LAST = t;
    let i = N % RING;
    T[i] = t; DT[i] = dt;
    let hitch = MED > 0.0 && dt > 2.0 * MED && dt < 1000.0;
    HITCH[i] = hitch as u8;
    N += 1;
    if dt >= 1000.0 {                                              // a load: start over
        HITCHES = 0; LOADS += 1; MED = 0.0; WIN_T0 = t; WIN_K0 = N; CH_HAVE = false;
        AIM_N = 0; AIM_STEP = 0.0; AIM_W = 0.0; AIM_W2 = 0.0;
        return;
    }
    if hitch { HITCHES += 1; }
    aim_frame(dt);
    if t - WIN_T0 >= 0.5 { window(t); }
    let (on, log) = (PO_ON.load(SeqCst) != 0, PO_LOG.load(SeqCst) != 0);
    if (on || log) && t - LOG_T >= 1.0 { log_line(t); }
}

unsafe fn aim_frame(dt: f32) {
    if CAM == 0 {
        if CAM_TRY < 200 {                                          // c47turn loads with us; look it up a few times
            CAM_TRY += 1;
            let m = module(b"c47turn.asi");
            if !m.is_null() { CAM = export(m, b"c47turn_cam"); }
        }
        if CAM == 0 { return; }
    }
    let ch = f32::from_bits(((CAM as *const u32).add(7)).read_volatile());
    if !(ch > -1000.0 && ch < 1000.0) { return; }
    if !CH_HAVE { CH_PREV = ch; CH_HAVE = true; return; }
    let mut d = ch - CH_PREV; CH_PREV = ch;
    while d > 180.0 { d -= 360.0; } while d < -180.0 { d += 360.0; }
    let d = if d < 0.0 { -d } else { d };
    if d > 0.02 { MOVING_AGO = 0; } else if MOVING_AGO < 99 { MOVING_AGO += 1; }
    if d > 45.0 || dt <= 0.0 { return; }                            // a jump (teleport, view switch), not a turn
    if MOVING_AGO <= 2 {                                            // turning: the moving frames and the stalls inside a turn
        let w = d as f64 / (dt as f64 / 1000.0);
        AIM_N += 1; AIM_STEP += d; AIM_W += w; AIM_W2 += w * w;
    }
}

/// Every 0.5 s: the shown numbers.
unsafe fn window(t: f64) {
    let n = N - WIN_K0;
    let span = t - WIN_T0;
    if n == 0 || span <= 0.0 { WIN_T0 = t; WIN_K0 = N; return; }
    // median of the window's frames (insertion sort of at most 512)
    let mut s = [0f32; 512]; let m = n.min(512);
    for j in 0..m {
        let v = DT[(N - 1 - j) % RING];
        let mut k = j; while k > 0 && s[k - 1] > v { s[k] = s[k - 1]; k -= 1; } s[k] = v;
    }
    MED = s[m / 2];
    // the last 5 s: worst frame and the slowest 1%
    let mut worst = 0f32; let mut cnt = 0usize; let mut top = [0f32; 16];
    let k1 = |c: usize| (c / 100).max(1).min(16);
    let mut j = 0;
    while j < RING.min(N) {
        let i = (N - 1 - j) % RING;
        if t - T[i] > 5.0 || DT[i] >= 1000.0 { break; }
        let v = DT[i]; if v > worst { worst = v; }
        // keep the 16 largest (sorted descending)
        if v > top[15] { let mut k = 15; while k > 0 && top[k - 1] < v { top[k] = top[k - 1]; k -= 1; } top[k] = v; }
        cnt += 1; j += 1;
    }
    let w = k1(cnt); let mut sum = 0f32; for q in 0..w { sum += top[q]; }
    let low1 = if sum > 0.0 { 1000.0 * w as f32 / sum } else { 0.0 };
    let sh = &mut *core::ptr::addr_of_mut!(SHOWN);
    sh[0] = (n as f64 / span) as f32; sh[1] = (span * 1000.0 / n as f64) as f32; sh[2] = low1; sh[3] = worst; sh[4] = MED;
    sh[5] = HITCHES as f32; sh[9] = n as f32; sh[10] = LOADS as f32;
    if AIM_N >= 8 {
        let mean = AIM_W / AIM_N as f64;
        let var = (AIM_W2 / AIM_N as f64 - mean * mean).max(0.0);
        sh[6] = AIM_STEP / AIM_N as f32; sh[7] = if mean > 0.0 { (sqrt_f(var as f32) as f64 / mean * 100.0) as f32 } else { 0.0 };
        sh[8] = 1.0; AIM_SHOWN_UNTIL = t + 2.0;
    } else if t > AIM_SHOWN_UNTIL { sh[8] = 0.0; }
    AIM_N = 0; AIM_STEP = 0.0; AIM_W = 0.0; AIM_W2 = 0.0;
    WIN_T0 = t; WIN_K0 = N;
}

// ---------------------------------------------------------------- text helpers
// 128: a full CSV row with aim data runs to ~63 characters and grows with the session (time, hitch counts); 64 cut
// its end - "\r\n" too, gluing rows together (Antigravity 12-25)
const LINE: usize = 128;
struct Line { b: [u8; LINE], n: usize }
impl Line {
    fn new() -> Self { Line { b: [0; LINE], n: 0 } }
    fn s(&mut self, x: &[u8]) { for &c in x { if c == 0 { break; } if self.n + 1 < LINE { self.b[self.n] = c; self.n += 1; } } }
    fn int(&mut self, v: i64) {
        let mut t = [0u8; 20]; let mut k = 0; let mut u = if v < 0 { self.s(b"-"); (-v) as u64 } else { v as u64 };
        if u == 0 { t[0] = b'0'; k = 1; }
        while u > 0 { t[k] = b'0' + (u % 10) as u8; u /= 10; k += 1; }
        while k > 0 { k -= 1; let c = t[k]; self.s(&[c]); }
    }
    fn f(&mut self, v: f32, dec: u32) {                              // dec = 1, 2 or 3 decimals
        let dec = dec.clamp(1, 3);
        let m = 10i64.pow(dec);
        let x = (if v > 0.0 { v } else { 0.0 } * m as f32 + 0.5) as i64;
        self.int(x / m); self.s(b".");
        let r = x % m;
        let mut lead = m / 10; while lead > 1 && r < lead { self.s(b"0"); lead /= 10; }   // 0.005 -> "005"
        self.int(r);
    }
    fn z(&mut self) -> &[u8] { self.b[self.n] = 0; &self.b[..self.n + 1] }
}

/// ov_swap, with the other overlays (game thread): the readout, top right.
pub(crate) unsafe fn po_draw(g: &Gl, hdc: usize) {
    if INIT != 1 || PO_ON.load(SeqCst) == 0 { return; }
    let Some((cw, ch)) = win_size(g, hdc) else { return };
    let sh = &*core::ptr::addr_of!(SHOWN);
    let mut l1 = Line::new(); l1.s(b"FPS "); l1.int((sh[0] + 0.5) as i64); l1.s(b"   "); l1.f(sh[1], 1); l1.s(b" ms");
    let mut l2 = Line::new(); l2.s(b"1% low "); l2.int((sh[2] + 0.5) as i64); l2.s(b"   worst "); l2.f(sh[3], 1); l2.s(b" ms");
    let mut l3 = Line::new(); l3.s(b"Hitches "); l3.int(sh[5] as i64);
    let mut l4 = Line::new();
    let aim = CAM != 0;
    if aim {
        if sh[8] != 0.0 { l4.s(b"Aim "); l4.f(sh[6], 2); l4.s(b" deg/frame   judder "); l4.int((sh[7] + 0.5) as i64); l4.s(b"%"); }
        else { l4.s(b"Aim -"); }
    }
    // sizes as badass.rs' live box (ov_draw_pos font height = max(14, ch / 24) x scale; Arial bold ~0.56 per character)
    let fh = (ch / 24.0).max(14.0);
    let sc = 0.45; let hs = fh * sc;
    let chars = [l1.n, l2.n, l3.n, if aim { 25 } else { 0 }].iter().fold(0, |a, &b| if b > a { b } else { a });
    let pad = ch * 0.012;
    let tw = chars as f32 * hs * 0.56;
    let w = tw + 2.0 * pad;
    let x1 = cw - ch * 0.015; let x0 = x1 - w;
    let y0 = ch * 0.105;                                            // under the HUD's weapon box (top right, ~9.5% down)
    let lines = if aim { 4 } else { 3 };
    let gh = ch * 0.07;                                             // the graph
    let ytext = y0 + pad;
    let ygraph0 = ytext + lines as f32 * hs * 1.15 + pad * 0.5;
    let y1 = ygraph0 + gh + pad;
    // the graph: 100 columns x 25 ms = 2.5 s, newest at the right
    const COLS: usize = 100;
    let mut colv = [0f32; COLS]; let mut colh = [false; COLS];
    let tnow = LAST;
    let mut j = 0;
    while j < RING.min(N) {
        let i = (N - 1 - j) % RING;
        let age = tnow - T[i];
        if age >= 2.5 || DT[i] >= 1000.0 { break; }
        let c = COLS - 1 - ((age / 0.025) as usize).min(COLS - 1);
        if DT[i] > colv[c] { colv[c] = DT[i]; }
        if HITCH[i] != 0 { colh[c] = true; }
        j += 1;
    }
    let gx0 = x0 + pad; let gx1 = x1 - pad; let cwid = (gx1 - gx0) / COLS as f32;
    let gb = ygraph0 + gh;
    let mut rects = [(0f32, 0f32, 0f32, 0f32, (0f32, 0f32, 0f32, 0f32), false); COLS + 3];
    rects[0] = (x0, y0, x1, y1, HUD_FILL, true);
    rects[1] = (gx0, ygraph0, gx1, gb, (0.0, 0.0, 0.0, 0.35), false);
    let y60 = gb - gh * (16.7 / 33.3);
    rects[2] = (gx0, y60, gx1, y60 + (ch / 600.0).max(1.0), (HUD_TEXT.0, HUD_TEXT.1, HUD_TEXT.2, 0.25), false);
    let mut nr = 3;
    for c in 0..COLS {
        if colv[c] <= 0.0 { continue; }
        let h = gh * (colv[c] / 33.3).min(1.0);
        let col = if colh[c] { (1.0, 0.55, 0.15, 0.95) } else { (HUD_TEXT.0, HUD_TEXT.1, HUD_TEXT.2, 0.85) };
        rects[nr] = (gx0 + c as f32 * cwid, gb - h, gx0 + (c + 1) as f32 * cwid, gb, col, false); nr += 1;
    }
    hud_rects(g, hdc, &rects[..nr]);
    let tx = x0 + pad;
    let mut y = ytext + hs;
    for l in [&mut l1, &mut l2, &mut l3] { ov_draw_pos(g, hdc, l.z(), Some(tx), Some(y), HUD_TEXT, sc as f32); y += hs * 1.15; }
    if aim { ov_draw_pos(g, hdc, l4.z(), Some(tx), Some(y), HUD_TEXT, sc as f32); }
    BOX = [x0, y0, x1, y1, cw, ch];
    PO_DRAWS.fetch_add(1, SeqCst);
}

// ---------------------------------------------------------------- CSV, once a second
unsafe fn log_line(t: f64) {
    let frames = N - LOG_K;
    let span = t - LOG_T;
    let k0 = LOG_K; LOG_K = N; LOG_T = t;
    if LOG_FAIL || frames == 0 { return; }
    let k = module(b"kernel32.dll");
    if LOG_H == -1 {
        let (cr, mk, mn, lt) = (export(k, b"CreateFileA"), export(k, b"CreateDirectoryA"), export(k, b"GetModuleFileNameA"), export(k, b"GetLocalTime"));
        if cr == 0 || mk == 0 || mn == 0 || lt == 0 { LOG_FAIL = true; return; }
        let mut p = [0u8; 400];
        let n = (core::mem::transmute::<usize, FnModName>(mn))(0, p.as_mut_ptr(), 260) as usize;
        let mut d = n; while d > 0 && p[d - 1] != b'\\' && p[d - 1] != b'/' { d -= 1; }
        if d == 0 { LOG_FAIL = true; return; }
        let mut q = d;
        for &c in b"Feedback" { p[q] = c; q += 1; } p[q] = 0;
        (core::mem::transmute::<usize, FnMkdir>(mk))(p.as_ptr(), 0);
        let mut tm = [0u16; 8]; (core::mem::transmute::<usize, FnLocalTime>(lt))(tm.as_mut_ptr());
        let mut nm = Line::new(); nm.s(b"\\perf_");
        let two = |l: &mut Line, v: u16| { if v < 10 { l.s(b"0"); } l.int(v as i64); };
        nm.int(tm[0] as i64); two(&mut nm, tm[1]); two(&mut nm, tm[3]); nm.s(b"_"); two(&mut nm, tm[4]); two(&mut nm, tm[5]); two(&mut nm, tm[6]); nm.s(b".csv");
        for &c in &nm.b[..nm.n] { p[q] = c; q += 1; } p[q] = 0;
        // GENERIC_WRITE, FILE_SHARE_READ, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL
        LOG_H = (core::mem::transmute::<usize, FnCreateFileA>(cr))(p.as_ptr(), 0x4000_0000, 1, 0, 2, 0x80, 0);
        if LOG_H == -1 { LOG_FAIL = true; return; }
        write(b"time_s,fps,frame_ms,low1_fps,worst_ms,median_ms,hitches,hitches_this_s,aim_deg_per_frame,aim_judder_pct,frames,loads,overlay\r\n");
        LOG_HITCH0 = HITCHES;
    }
    // this second's own worst frame
    let mut worst = 0f32;
    for j in 0..frames.min(RING) { let v = DT[(k0 + j) % RING]; if v > worst && v < 1000.0 { worst = v; } }
    let sh = &*core::ptr::addr_of!(SHOWN);
    let mut l = Line::new();
    l.f((t - T_START) as f32, 1); l.s(b","); l.f((frames as f64 / span) as f32, 1); l.s(b","); l.f((span * 1000.0 / frames as f64) as f32, 2); l.s(b",");
    l.f(sh[2], 1); l.s(b","); l.f(worst, 2); l.s(b","); l.f(sh[4], 2); l.s(b","); l.int(HITCHES as i64); l.s(b",");
    l.int(HITCHES.wrapping_sub(LOG_HITCH0) as i64); l.s(b",");
    if sh[8] != 0.0 { l.f(sh[6], 3); l.s(b","); l.f(sh[7], 1); } else { l.s(b","); }
    l.s(b","); l.int(frames as i64); l.s(b","); l.int(LOADS as i64); l.s(b","); l.int(PO_ON.load(SeqCst) as i64); l.s(b"\r\n");
    LOG_HITCH0 = HITCHES;
    write(&l.b[..l.n]);
}
unsafe fn write(b: &[u8]) {
    let wf = export(module(b"kernel32.dll"), b"WriteFile");
    if wf == 0 || LOG_H == -1 { return; }
    let mut done = 0u32;
    (core::mem::transmute::<usize, FnWriteFile>(wf))(LOG_H, b.as_ptr(), b.len() as u32, &mut done, 0);
}

/// Test export: out (18 f32): [0..11] SHOWN, [12..15] the last drawn box (x0, y0, x1, y1), [16..17] the window size it
/// was drawn for. Returns frames timed |
/// readout on << 31. op 1 = toggle the readout, 2 = on, 3 = off (before reading).
#[no_mangle]
pub extern "system" fn c47menu_perf(op: usize, out: *mut f32) -> usize {
    unsafe {
        match op { 1 => { PO_ON.fetch_xor(1, SeqCst); } 2 => po_set(true), 3 => po_set(false), _ => {} }
        if !out.is_null() {
            let sh = &*core::ptr::addr_of!(SHOWN);
            for i in 0..12 { *out.add(i) = sh[i]; }
            for i in 0..6 { *out.add(12 + i) = BOX[i]; }
        }
        (N & 0x7fff_ffff) | (PO_ON.load(SeqCst) << 31)
    }
}
