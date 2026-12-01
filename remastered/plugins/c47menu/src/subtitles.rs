//! c47menu: stale-subtitle safety net (playtest 004: 'the trespass subtitle "leave immediately" never went away').
//! Scripts show a line with Dialog.ShowText and take it off with Dialog.RemoveText (gsc.dll: MSG_WRITESUBTITLE(0) to
//! the HUD's IngameDisplay, whose handler 0xfd13d00 -> vfunc 0x64 0xfd147b0 hides the "SubTitles" text window with
//! its vfunc 0x214(1)). A script whose state is switched between the two (a guard cut off mid-line) never sends the
//! RemoveText, and the line stays up for good. The level scripts now clear their own lines (rr_trespass.py
//! RRStopSaying); this catches every other case: the same text up for STALE_MS = gone (no voice line runs that long -
//! each new line, cutscene ones too, writes new text). Found with tools/scratch/osd_subtitle_probe.py: SubTitles =
//! vtable 0feba088, shown = +0x3c & 0x100000, text buffer +0x80 (new pointer per line), +0x7c its length.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_SUBTITLES: usize = 0x0feb_a088;
const STALE_MS: u32 = 15_000;
pub(crate) static SUBS_ON: AtomicUsize = AtomicUsize::new(1);   // ini Subtitles=0 hides every line
static SUB_WIN: AtomicUsize = AtomicUsize::new(0);
static SUB_KEY: AtomicUsize = AtomicUsize::new(0);
static SUB_SINCE: AtomicUsize = AtomicUsize::new(0);    // GetTickCount | 1 when this text was first seen up
static SUB_SCAN_AT: AtomicUsize = AtomicUsize::new(0);
static SUB_DBG: AtomicUsize = AtomicUsize::new(0);      // for tests: lines taken off
#[no_mangle]
pub extern "system" fn c47menu_subtitles() -> usize { SUB_DBG.load(SeqCst) }

unsafe fn sub_window(nv: &Nav, now: u32) -> usize {
    let vt = rl(nv, VT_SUBTITLES);
    let w = SUB_WIN.load(SeqCst);
    if w != 0 && ok(w, 0x90) && u32at(w) == vt { return w; }
    if now.wrapping_sub(SUB_SCAN_AT.load(SeqCst) as u32) < 2000 { return 0; }   // the object table scan is not free
    SUB_SCAN_AT.store(now as usize, SeqCst);
    let mut hit = 0;
    for_objects(nv, &mut |p| {
        if hit != 0 || u32at(p) != vt { return; }
        let nm = u32at(p + 0x34);
        if ok(nm, 10) && core::slice::from_raw_parts(nm as *const u8, 10) == b"SubTitles\0" { hit = p; }
    });
    SUB_WIN.store(hit, SeqCst);
    hit
}
unsafe fn key(w: usize) -> usize { u32at(w + 0x80) ^ (u32at(w + 0x7c) << 24) }

/// Worker, every tick: the same line up for STALE_MS -> have the game thread take it off (WM_CK 3).
pub(crate) unsafe fn sub_tick(h: usize, now: u32) {
    if h == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let w = sub_window(nv, now);
    if w == 0 || u32at(w + 0x3c) & SHOWN == 0 { SUB_SINCE.store(0, SeqCst); return; }
    let k = key(w);
    if SUBS_ON.load(SeqCst) == 0 { SUB_KEY.store(k, SeqCst); (nv.post.unwrap())(h, WM_CK, 3, 0); return; }   // subtitles off
    let since = SUB_SINCE.load(SeqCst);
    if since == 0 || k != SUB_KEY.load(SeqCst) { SUB_KEY.store(k, SeqCst); SUB_SINCE.store(now as usize | 1, SeqCst); return; }
    if now.wrapping_sub(since as u32) > STALE_MS {
        SUB_SINCE.store(0, SeqCst);
        (nv.post.unwrap())(h, WM_CK, 3, 0);              // (window.rs hands WM_CK to checkpoint.rs)
    }
}

/// Game thread (WM_CK 3): hide the SubTitles window if the stale line is still the one up.
pub(crate) unsafe fn sub_hide() {
    let k = SUB_KEY.load(SeqCst);
    let nv = match &NAV { Some(n) => n, None => return };
    let w = SUB_WIN.load(SeqCst);
    if w == 0 || !ok(w, 0x90) || u32at(w) != rl(nv, VT_SUBTITLES) || u32at(w + 0x3c) & SHOWN == 0 || key(w) != k { return; }
    // vfunc 0x214(hide): HitmanDlc 0fd62fb0, `ret 4` (tests/test_signatures.py)
    let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(w) + 0x214));
    f(w, 1);
    SUB_DBG.fetch_add(1, SeqCst);
}
