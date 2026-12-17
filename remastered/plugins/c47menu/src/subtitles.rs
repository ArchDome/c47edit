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
static SUB_DBG: AtomicUsize = AtomicUsize::new(0);      // for tests: lines taken off | lines held up again << 16
// Playtest 016 (owner): "subtitles disappear too quickly - the C1_4 bartender's line only flashed". A line whose window
// is taken off before it could be read (the dialog runner moves on early: an OK / skip event, an interrupting sound,
// a script's RemoveText) is put up again until its reading time - about the voice line's length, ~14 characters a
// second + 0.6 s, 1.5 .. 12 s - has passed since it first showed; a new line replaces it as always.
static LINE_KEY: AtomicUsize = AtomicUsize::new(0);     // the line seen up last
static LINE_AT: AtomicUsize = AtomicUsize::new(0);      // GetTickCount | 1 when it first showed
static LINE_MS: AtomicUsize = AtomicUsize::new(0);      // its reading time
static HOLD: AtomicUsize = AtomicUsize::new(0);         // 1 = this line was put up again (once per line), 2 = taken off
pub(crate) const WM_CK_SUBHOLD: usize = 13;             // checkpoint.rs ck_message -> sub_hold
fn read_ms(len: usize) -> u32 { ((len as u32).saturating_mul(1000) / 14 + 600).clamp(1500, 12_000) }
#[no_mangle]
pub extern "system" fn c47menu_subtitles() -> usize { SUB_DBG.load(SeqCst) }
/// Test export: the line's reading time (ms) for a text of `len` characters.
#[no_mangle]
pub extern "system" fn c47menu_sub_read_ms(len: usize) -> usize { read_ms(len) as usize }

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
    if w == 0 { SUB_SINCE.store(0, SeqCst); return; }
    if u32at(w + 0x3c) & SHOWN == 0 {
        SUB_SINCE.store(0, SeqCst);
        // taken off early: the same line (same text buffer) within its reading time -> up again (once)
        let (lk, at) = (LINE_KEY.load(SeqCst), LINE_AT.load(SeqCst));
        if SUBS_ON.load(SeqCst) != 0 && lk != 0 && key(w) == lk && at != 0 && HOLD.load(SeqCst) == 0
            && now.wrapping_sub(at as u32) < LINE_MS.load(SeqCst) as u32 {
            HOLD.store(1, SeqCst);
            (nv.post.unwrap())(h, WM_CK, WM_CK_SUBHOLD, 0);
        }
        return;
    }
    let k = key(w);
    if k != LINE_KEY.load(SeqCst) {                       // a new line: remember when and how long
        LINE_KEY.store(k, SeqCst); LINE_AT.store(now as usize | 1, SeqCst);
        LINE_MS.store(read_ms(u32at(w + 0x7c)) as usize, SeqCst); HOLD.store(0, SeqCst);
    } else if HOLD.load(SeqCst) == 1 && now.wrapping_sub(LINE_AT.load(SeqCst) as u32) >= LINE_MS.load(SeqCst) as u32 {
        HOLD.store(2, SeqCst);                            // held long enough: off again (sub_hide checks the key)
        SUB_KEY.store(k, SeqCst);
        (nv.post.unwrap())(h, WM_CK, 3, 0);
        return;
    }
    if SUBS_ON.load(SeqCst) == 0 { SUB_KEY.store(k, SeqCst); (nv.post.unwrap())(h, WM_CK, 3, 0); return; }   // subtitles off
    let since = SUB_SINCE.load(SeqCst);
    if since == 0 || k != SUB_KEY.load(SeqCst) { SUB_KEY.store(k, SeqCst); SUB_SINCE.store(now as usize | 1, SeqCst); return; }
    if now.wrapping_sub(since as u32) > STALE_MS {
        SUB_SINCE.store(0, SeqCst);
        (nv.post.unwrap())(h, WM_CK, 3, 0);              // (window.rs hands WM_CK to checkpoint.rs)
    }
}

/// Game thread (WM_CK 13): put the line that was taken off too early up again (still the same text).
pub(crate) unsafe fn sub_hold() {
    let nv = match &NAV { Some(n) => n, None => return };
    let w = SUB_WIN.load(SeqCst);
    if w == 0 || !ok(w, 0x90) || u32at(w) != rl(nv, VT_SUBTITLES) || u32at(w + 0x3c) & SHOWN != 0 { return; }
    if key(w) != LINE_KEY.load(SeqCst) || SUBS_ON.load(SeqCst) == 0 { return; }
    let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(w) + 0x214));
    f(w, 0);
    SUB_DBG.fetch_add(1 << 16, SeqCst);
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
