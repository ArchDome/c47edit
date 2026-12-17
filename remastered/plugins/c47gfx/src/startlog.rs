//! c47gfx: start-up stage log (coordinator, after the playtest 016/017 first-launch crashes, which left no crash file).
//! <game>\Feedback\startup_<hhmmss>.txt, one line per stage: "<ms since the worker started> <stage>". The file is
//! opened, appended and closed for every line, so a crash keeps all lines written before it. Only when the Feedback
//! folder exists (playtest builds; c47menu makes it), so players' installs get no file. c47gfx's worker is the first
//! plugin code that runs (ASI loader order), so this sees the earliest stages.
#![allow(dead_code)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

type FnCreateFile = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnWrite = unsafe extern "system" fn(isize, *const u8, u32, *mut u32, usize) -> i32;
type FnClose = unsafe extern "system" fn(isize) -> i32;
type FnTicks = unsafe extern "system" fn() -> u32;
type FnLocalTime = unsafe extern "system" fn(*mut u16);

static ON: AtomicUsize = AtomicUsize::new(0);                 // 1 = path ready, 2 = off (no Feedback folder / no API)
static T0: AtomicUsize = AtomicUsize::new(0);
static ONCE: AtomicUsize = AtomicUsize::new(0);               // stage bits already logged (stage_once)
static mut PATH: [u8; 300] = [0; 300];
static mut F: [usize; 4] = [0; 4];                            // CreateFileA, WriteFile, CloseHandle, GetTickCount

/// Worker start (after api()): find the exe folder, name the file. Returns false = no log.
pub(crate) unsafe fn init() -> bool {
    if ON.load(SeqCst) != 0 { return ON.load(SeqCst) == 1; }
    ON.store(2, SeqCst);
    let k = module(b"kernel32.dll");
    let f = [export(k, b"CreateFileA"), export(k, b"WriteFile"), export(k, b"CloseHandle"), export(k, b"GetTickCount")];
    let lt = export(k, b"GetLocalTime");
    if f.iter().any(|&x| x == 0) || lt == 0 || GMFN.is_none() { return false; }
    F = f;
    T0.store((core::mem::transmute::<usize, FnTicks>(f[3]))() as usize, SeqCst);
    let p = &mut *core::ptr::addr_of_mut!(PATH);
    let n = (GMFN.unwrap())(0, p.as_mut_ptr(), 200) as usize;
    let mut i = n; while i > 0 && p[i - 1] != b'\\' && p[i - 1] != b'/' { i -= 1; }
    if i == 0 { return false; }
    let mut st = [0u16; 8];
    (core::mem::transmute::<usize, FnLocalTime>(lt))(st.as_mut_ptr());
    let mut w = i;
    for &c in b"Feedback\\startup_" { p[w] = c; w += 1; }
    for v in [st[4], st[5], st[6]] { p[w] = b'0' + (v / 10 % 10) as u8; p[w + 1] = b'0' + (v % 10) as u8; w += 2; }
    for &c in b".txt\0" { p[w] = c; w += 1; }
    ON.store(1, SeqCst);
    true
}

/// Append "<ms> <text> <value as hex>" (value printed when `v` is Some).
pub(crate) unsafe fn stage(text: &[u8], v: Option<usize>) {
    if ON.load(SeqCst) != 1 { return; }
    let mut b = [0u8; 120]; let mut n = 0;
    let ms = ((core::mem::transmute::<usize, FnTicks>(F[3]))() as usize).wrapping_sub(T0.load(SeqCst));
    let mut d = [0u8; 10]; let mut k = 0; let mut x = ms;
    loop { d[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 { break; } }
    while k > 0 { k -= 1; b[n] = d[k]; n += 1; }
    b[n] = b' '; n += 1;
    for &c in text.iter().take(80) { if c == 0 { break; } b[n] = c; n += 1; }
    if let Some(v) = v {
        for &c in b" 0x" { b[n] = c; n += 1; }
        for s in (0..8).rev() { let h = (v >> (s * 4)) & 0xf; b[n] = if h < 10 { b'0' + h as u8 } else { b'a' + h as u8 - 10 }; n += 1; }
    }
    b[n] = b'\r'; b[n + 1] = b'\n'; n += 2;
    // FILE_APPEND_DATA, share read/write, OPEN_ALWAYS (fails when the Feedback folder is missing -> log off)
    let h = (core::mem::transmute::<usize, FnCreateFile>(F[0]))(core::ptr::addr_of!(PATH) as *const u8, 4, 3, 0, 4, 0x80, 0);
    if h == -1 { ON.store(2, SeqCst); return; }
    let mut wr = 0u32;
    (core::mem::transmute::<usize, FnWrite>(F[1]))(h, b.as_ptr(), n as u32, &mut wr, 0);
    (core::mem::transmute::<usize, FnClose>(F[2]))(h);
}

/// stage() only the first time `bit` is seen (polled stages: first frame, window in front).
pub(crate) unsafe fn stage_once(bit: usize, text: &[u8], v: Option<usize>) {
    if ONCE.fetch_or(bit, SeqCst) & bit == 0 { stage(text, v); }
}

/// Test export: 1 = logging to a file, 2 = off, 0 = not started.
#[no_mangle]
pub extern "system" fn c47gfx_startlog() -> usize { ON.load(SeqCst) }
