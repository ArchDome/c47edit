//! c47menu: PLAYTEST DEBUG MODE (ini [Menu] PlaytestDebug=1; the installer switch `playtest_debug`; make_playtest turns it on).
//! The owner's notes come with data, so nobody has to ask what happened:
//!   F12 (SnapshotKey)       <game>\Feedback\NNN_<level>_<hhmmss>.png + .json: the frame as the player sees it (read from the GL
//!                           back buffer at SwapBuffers, after the mod's HUD, before this file's toast; [Menu] SnapshotHud=0:
//!                           before any plugin overlay, the game's alone); with a menu / the laptop up the last menu-free frame, at most
//!                           8 s old, is used - a menu opened just before F12 does not end up in it; older than that,
//!                           the screen as it is now, e.g. the debrief laptop) and the state: level, game time, wall
//!                           clock, build (BUILD.txt), 47 (position, facing, health, armour, outfit, item in hand, inventory,
//!                           camera mode), every character within 30 m (name, position, distance, dead), the last 30 s of
//!                           events, the active mod switches (the ini files). "Snapshot N saved" on screen.
//!   session_<date>.jsonl    a light log next to them: 47's position every second, level loads, 47's deaths and hits,
//!                           characters dying, dialogue lines (the SubTitles window text), mod key presses, crashes (an
//!                           unhandled-exception filter, chained). Rotates at ~20 MB (session_<date>.jsonl.1).
//!   Ctrl+Shift+F12 (OverlayKey) debug overlay: every character's name and state above its head, 47's coordinates in a corner.
//!                           World to screen uses the first glFrustum and the first modelview glMultMatrixf the game makes
//!                           each frame (IAT hooks in RenderOpenGL.dll): its camera.
//! Everything runs on the game thread inside the overlay's SwapBuffers hook (overlay.rs calls pt_swap / pt_draw), so reading the
//! engine's objects and sending 47 the inventory message is safe. OpenGL renderer only. Off = nothing is touched.
//! Not available (offsets unknown, see tasks/notes/graphics.md): per-character alertness / script state / weapon, alarms,
//! whether a dialogue line had sound.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

#[path = "data_trap.rs"]
mod data_trap;                                                     // who overwrites HitmanDlc's data ([Menu] DataTrap)
pub(crate) use data_trap::{trap_healed, trap_tick};
#[path = "data_heal.rs"]
mod data_heal;                                                     // puts the crash's known spots back ([Menu] DataHeal)
pub(crate) use data_heal::heal_tick;

type FnCreate = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnWrite = unsafe extern "system" fn(isize, *const u8, u32, *mut u32, usize) -> i32;
type FnRead = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnClose = unsafe extern "system" fn(isize) -> i32;
type FnMkdir = unsafe extern "system" fn(*const u8, usize) -> i32;
type FnLocalTime = unsafe extern "system" fn(*mut u16);
type FnSeek = unsafe extern "system" fn(isize, i32, *mut i32, u32) -> u32;
type FnFSize = unsafe extern "system" fn(isize, *mut u32) -> u32;
type FnMove = unsafe extern "system" fn(*const u8, *const u8, u32) -> i32;
type FnFindFirst = unsafe extern "system" fn(*const u8, *mut u8) -> isize;
type FnGlReadPixels = unsafe extern "system" fn(i32, i32, i32, i32, u32, u32, *mut u8);
type FnGlGetI = unsafe extern "system" fn(u32, *mut i32);
type FnSetUef = unsafe extern "system" fn(usize) -> usize;
type FnFrustum = unsafe extern "system" fn(f64, f64, f64, f64, f64, f64);

struct Api {
    create: FnCreate, write: FnWrite, read: FnRead, close: FnClose, mkdir: FnMkdir, ltime: FnLocalTime, seek: FnSeek, fsize: FnFSize,
    mv: FnMove, find_first: FnFindFirst, find_close: FnClose, valloc: FnVirtualAlloc, read_pixels: FnGlReadPixels,
    read_buf: FnGl1, get_i: FnGlGetI,
}
static mut API: Option<Api> = None;

pub(crate) static PT_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static PT_KEY: AtomicUsize = AtomicUsize::new(0x7b);
/// The snapshot key (keys_page.rs).
pub(crate) fn pt_bound_key() -> usize { PT_KEY.load(SeqCst) }               // F12
static PT_OVERLAY: AtomicUsize = AtomicUsize::new(0);
static PT_CTRL: AtomicUsize = AtomicUsize::new(0);
static PT_SHIFT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static PT_OVL_KEY: AtomicUsize = AtomicUsize::new(0x7b);   // [Menu] OverlayKey (default F12), used with Ctrl+Shift
pub(crate) fn pt_overlay_key() -> usize { PT_OVL_KEY.load(SeqCst) }
static PT_REQ: AtomicUsize = AtomicUsize::new(0);
static PT_N: AtomicUsize = AtomicUsize::new(0);                    // last snapshot number
static PT_TOAST_AT: AtomicUsize = AtomicUsize::new(0);             // GetTickCount | 1 of the "saved" message
static PT_TOAST_N: AtomicUsize = AtomicUsize::new(0);
static PT_HOOKED: AtomicUsize = AtomicUsize::new(0);               // bit 0 glFrustum, bit 1 glMultMatrixf
static PT_LOCK: AtomicUsize = AtomicUsize::new(0);
/// For tests: [0] snapshots saved, [1] last failure (0 none), [2] clean-frame grabs, [3] log lines, [4] overlay frames,
/// [5] events, [6] hooks (bit 0 frustum, bit 1 multiply), [7] hero screen x*10 (-1 = off screen), [8] hero screen y*10,
/// [9] last PNG bytes, [10] characters found, [11] 1 = a frustum / view were seen, [12] snapshot key, [13] crashes logged,
/// [14] glFrustum calls, [15] INPUT: nonzero = act as if a menu were up (tests)
#[no_mangle]
pub static mut c47menu_pt: [i32; 16] = [0; 16];
unsafe fn dbg(i: usize, v: i32) { (core::ptr::addr_of_mut!(c47menu_pt) as *mut i32).add(i).write(v); }
unsafe fn dbg_add(i: usize, v: i32) { let p = (core::ptr::addr_of_mut!(c47menu_pt) as *mut i32).add(i); p.write(p.read() + v); }

static mut DIR: [u8; 300] = [0; 300];                              // "<game folder>\Feedback\" (zero-terminated)
static mut DIRN: usize = 0;
static mut GAME_DIR: [u8; 300] = [0; 300];
static mut GAME_DIRN: usize = 0;
static mut BUILD: [u8; 96] = [0; 96];
static mut LOGH: isize = -1;
static mut LOG_BYTES: usize = 0;
static mut LOG_NAME: [u8; 320] = [0; 320];
static mut CRC_T: [u32; 256] = [0; 256];

// ---------------------------------------------------------------- small helpers
fn cstr_len(b: &[u8]) -> usize { b.iter().position(|&c| c == 0).unwrap_or(b.len()) }
unsafe fn now_ms() -> u32 { match TICKS { Some(t) => t(), None => 0 } }
unsafe fn local_time() -> [u16; 8] {
    let mut t = [0u16; 8];
    if let Some(a) = &API { (a.ltime)(t.as_mut_ptr()); }
    t
}

struct Buf<const N: usize> { b: [u8; N], n: usize }
impl<const N: usize> Buf<N> {
    const fn new() -> Self { Buf { b: [0; N], n: 0 } }
    fn s(&mut self, x: &[u8]) { for &c in x { if self.n + 1 < N { self.b[self.n] = c; self.n += 1; } } }
    fn int(&mut self, v: i64) {
        let mut t = [0u8; 24]; let mut k = 0; let neg = v < 0; let mut u = if neg { (-(v as i128)) as u64 } else { v as u64 };
        if u == 0 { t[0] = b'0'; k = 1; }
        while u > 0 { t[k] = b'0' + (u % 10) as u8; u /= 10; k += 1; }
        if neg { self.s(b"-"); }
        while k > 0 { k -= 1; self.s(&t[k..k + 1]); }
    }
    fn f1(&mut self, v: f32) {                                      // one decimal
        if !(v > -1.0e9 && v < 1.0e9) { self.s(b"0"); return; }
        let x = if v < 0.0 { (v * 10.0 - 0.5) as i64 } else { (v * 10.0 + 0.5) as i64 };
        if x < 0 && x > -10 { self.s(b"-"); self.int(0); } else { self.int(x / 10); }
        self.s(b"."); self.int((x % 10).abs());
    }
    fn pad2(&mut self, v: u16) { self.s(&[b'0' + (v / 10 % 10) as u8, b'0' + (v % 10) as u8]); }
    /// JSON string content (no quotes) from bytes: printable ASCII only, quote and backslash escaped.
    fn esc(&mut self, x: &[u8]) { for &c in x { if c == b'"' || c == b'\\' { self.s(b"\\"); self.s(&[c]); } else if c >= 32 && c < 127 { self.s(&[c]); } else if c != 0 { self.s(b"?"); } } }
    /// A game C string (max `max` bytes) as JSON string content.
    unsafe fn gstr(&mut self, p: usize, max: usize) {
        if p == 0 || !ok(p, 1) { return; }
        for i in 0..max { let c = *((p + i) as *const u8); if c == 0 { break; } self.esc(&[c]); }
    }
}

unsafe fn lock() { let mut n = 0; while PT_LOCK.swap(1, SeqCst) != 0 { n += 1; if n > 200_000 { break; } } }
unsafe fn unlock() { PT_LOCK.store(0, SeqCst); }

unsafe fn path_in(dir: &[u8], dn: usize, name: &[u8]) -> [u8; 320] {
    let mut p = [0u8; 320];
    let n = dn.min(280);
    p[..n].copy_from_slice(&dir[..n]);
    let m = cstr_len(name).min(300 - n);
    p[n..n + m].copy_from_slice(&name[..m]);
    p
}
unsafe fn feedback(name: &[u8]) -> [u8; 320] { path_in(&*core::ptr::addr_of!(DIR), DIRN, name) }

/// Whole-file write (create / truncate). False on failure.
unsafe fn write_all(path: &[u8], data: &[u8]) -> bool {
    let a = match &API { Some(a) => a, None => return false };
    let h = (a.create)(path.as_ptr(), 0x4000_0000, 1, 0, 2, 0x80, 0);
    if h == -1 { return false; }
    let mut done = 0u32; let mut good = true; let mut off = 0;
    while off < data.len() {
        let n = (data.len() - off).min(1 << 20);
        if (a.write)(h, data.as_ptr().add(off), n as u32, &mut done, 0) == 0 || done as usize != n { good = false; break; }
        off += n;
    }
    (a.close)(h);
    good
}
/// Up to `out.len()` bytes of a file, 0 if missing.
unsafe fn read_file(path: &[u8], out: &mut [u8]) -> usize {
    let a = match &API { Some(a) => a, None => return 0 };
    let h = (a.create)(path.as_ptr(), 0x8000_0000, 3, 0, 3, 0x80, 0);
    if h == -1 { return 0; }
    let mut done = 0u32;
    let r = (a.read)(h, out.as_mut_ptr(), out.len() as u32, &mut done, 0);
    (a.close)(h);
    if r == 0 { 0 } else { done as usize }
}

// ---------------------------------------------------------------- events + the session log
#[derive(Clone, Copy)]
struct Ev { at: u32, gt: f32, kind: [u8; 12], text: [u8; 96] }
const NEV: usize = 128;
static mut EVS: [Ev; NEV] = [Ev { at: 0, gt: 0.0, kind: [0; 12], text: [0; 96] }; NEV];
static EV_N: AtomicUsize = AtomicUsize::new(0);
static mut LEVEL: [u8; 24] = [0; 24];

unsafe fn game_time() -> f32 {
    let nv = match &NAV { Some(n) => n, None => return 0.0 };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37d0) { return 0.0; }
    ((si + 0x37c5) as *const f64).read_unaligned() as f32
}
// Time since the game process started (owner, playtest 018: "a timer that starts silently as soon as the game opens",
// to say when something was noticed). kernel32 GetProcessTimes(GetCurrentProcess()) creation time vs
// GetSystemTimeAsFileTime (both 100 ns FILETIMEs), so it counts from the launch, not from when the plugin loaded;
// fallback: GetTickCount since pt_init. Shown on the Ctrl+Shift+F12 overlay, "up" in every session log line, "since_launch"
// in the F12 snapshot JSON.
static mut UP_T0: u64 = 0;                                          // process creation (FILETIME), 0 = not read
static mut UP_TICK0: u32 = 0;
unsafe fn up_init() {
    UP_TICK0 = now_ms();
    let k = module(b"kernel32.dll");
    let (gpt, gcp) = (export(k, b"GetProcessTimes"), export(k, b"GetCurrentProcess"));
    if gpt == 0 || gcp == 0 { return; }
    let gcp: unsafe extern "system" fn() -> isize = core::mem::transmute(gcp);
    let gpt: unsafe extern "system" fn(isize, *mut u64, *mut u64, *mut u64, *mut u64) -> i32 = core::mem::transmute(gpt);
    let (mut c, mut e, mut kt, mut ut) = (0u64, 0u64, 0u64, 0u64);
    if gpt(gcp(), &mut c, &mut e, &mut kt, &mut ut) != 0 { UP_T0 = c; }
}
/// Whole seconds since the game process started.
pub(crate) unsafe fn up_secs() -> u32 {
    if UP_T0 != 0 {
        let f = export(module(b"kernel32.dll"), b"GetSystemTimeAsFileTime");
        if f != 0 {
            let f: unsafe extern "system" fn(*mut u64) = core::mem::transmute(f);
            let mut now = 0u64; f(&mut now);
            if now > UP_T0 { return ((now - UP_T0) / 10_000_000) as u32; }
        }
    }
    now_ms().wrapping_sub(UP_TICK0) / 1000
}
/// "HH:MM:SS" since the launch.
fn up_str<const N: usize>(b: &mut Buf<N>, s: u32) {
    let h = s / 3600; if h < 10 { b.s(b"0"); } b.int(h as i64); b.s(b":"); b.pad2((s / 60 % 60) as u16); b.s(b":"); b.pad2((s % 60) as u16);
}
/// Tests: seconds since the launch.
#[no_mangle]
pub extern "system" fn c47menu_pt_uptime() -> u32 { unsafe { up_secs() } }
unsafe fn level_str() -> &'static [u8] { let l = &*core::ptr::addr_of!(LEVEL); &l[..cstr_len(l)] }

unsafe fn log_open() -> bool {
    if LOGH != -1 { return true; }
    let a = match &API { Some(a) => a, None => return false };
    if DIRN == 0 { return false; }
    let t = local_time();
    let mut n: Buf<64> = Buf::new();
    n.s(b"session_"); n.int(t[0] as i64); n.s(b"-"); n.pad2(t[1]); n.s(b"-"); n.pad2(t[3]); n.s(b".jsonl");
    LOG_NAME = feedback(&n.b);
    let h = (a.create)(core::ptr::addr_of!(LOG_NAME) as *const u8, 0x4000_0000, 1, 0, 4, 0x80, 0);   // OPEN_ALWAYS
    if h == -1 { return false; }
    let mut hi = 0i32;
    let end = (a.seek)(h, 0, &mut hi, 2);
    LOG_BYTES = end as usize;
    LOGH = h;
    true
}
unsafe fn log_write(line: &[u8]) {
    let a = match &API { Some(a) => a, None => return };
    if !log_open() { return; }
    if LOG_BYTES > 20 * 1024 * 1024 {                                   // rotate
        (a.close)(LOGH); LOGH = -1;
        let mut old = *core::ptr::addr_of!(LOG_NAME);
        let n = cstr_len(&old);
        if n + 3 < 320 { old[n] = b'.'; old[n + 1] = b'1'; old[n + 2] = 0; }
        (a.mv)(core::ptr::addr_of!(LOG_NAME) as *const u8, old.as_ptr(), 1);
        if !log_open() { return; }
    }
    let mut done = 0u32;
    (a.write)(LOGH, line.as_ptr(), line.len() as u32, &mut done, 0);
    LOG_BYTES += done as usize;
    dbg_add(3, 1);
}
unsafe fn stamp(b: &mut Buf<512>) {
    let t = local_time();
    b.s(b"{\"t\":\""); b.pad2(t[4]); b.s(b":"); b.pad2(t[5]); b.s(b":"); b.pad2(t[6]);
    b.s(b"\",\"up\":\""); up_str(b, up_secs());
    b.s(b"\",\"gt\":"); b.f1(game_time()); b.s(b",\"lvl\":\""); b.esc(level_str()); b.s(b"\"");
}

/// Clean-exit marker (playtest 038: the menu's Quit ends the process with ExitProcess, no WM_CLOSE, so the companion read
/// it as a crash). Called from DllMain DLL_PROCESS_DETACH with lpReserved != 0 (process exit): the loader runs it for
/// ExitProcess only; a crash (TerminateProcess after the unhandled exception) and a killed process never get here.
/// One session-log line {"e":"exit"}; kernel32 file calls only (no allocation, no locks beyond ours).
pub(crate) unsafe fn pt_exit() { pt_event(b"exit", b"clean exit (ExitProcess)"); }

/// A named event: into the ring (snapshots show the last 30 s) and the session log.
pub(crate) unsafe fn pt_event(kind: &[u8], text: &[u8]) {
    if PT_ON.load(SeqCst) == 0 { return; }
    lock();
    let i = EV_N.fetch_add(1, SeqCst) % NEV;
    let e = &mut (*core::ptr::addr_of_mut!(EVS))[i];
    e.at = now_ms(); e.gt = game_time(); e.kind = [0; 12]; e.text = [0; 96];
    for (j, &c) in kind.iter().take(11).enumerate() { e.kind[j] = c; }
    for (j, &c) in text.iter().take(95).enumerate() { e.text[j] = c; }
    let mut b: Buf<512> = Buf::new();
    stamp(&mut b);
    b.s(b",\"e\":\""); b.esc(kind); b.s(b"\",\"d\":\""); b.esc(&text[..cstr_len(text)]); b.s(b"\"}\n");
    log_write(&b.b[..b.n]);
    unlock();
    dbg_add(5, 1);
}
unsafe fn cat(parts: &[&[u8]]) -> Buf<96> { let mut b: Buf<96> = Buf::new(); for p in parts { b.s(p); } b }

// ---------------------------------------------------------------- crashes: an unhandled-exception filter, chained
static mut PREV_UEF: usize = 0;
unsafe fn module_of(addr: usize, name: &mut Buf<48>) -> usize {
    let ldr = rd32(peb().add(0x0C)) as *const u8;
    let head = ldr.add(0x0C);
    let mut e = rd32(head) as *const u8;
    while e != head {
        let base = rd32(e.add(0x18)) as usize; let size = rd32(e.add(0x20)) as usize;
        if addr >= base && addr < base + size {
            let len = rd16(e.add(0x2C)) as usize / 2; let buf = rd32(e.add(0x30)) as *const u16;
            for i in 0..len.min(40) { name.s(&[*buf.add(i) as u8]); }
            return addr - base;
        }
        e = rd32(e) as *const u8;
    }
    0
}
unsafe fn hex(b: &mut Buf<96>, v: usize) { b.s(b"0x"); for i in (0..8).rev() { let d = ((v >> (4 * i)) & 15) as u8; b.s(&[if d < 10 { b'0' + d } else { b'a' + d - 10 }]); } }
/// The crash report as a text file, Feedback\crash_<hhmmss>.txt (owner's ideas inbox 2026-12-03): the exception, where
/// (module + offset), the registers, the return addresses found on the stack, and the last events of the session log.
/// Everything is built in static buffers - a stack overflow (0xc00000fd) leaves a few KB of stack, no more.
static mut CR_TXT: Buf<4096> = Buf::new();
static mut CR_PATH: [u8; 320] = [0; 320];
unsafe fn hex8(b: &mut Buf<4096>, v: usize) { b.s(b"0x"); for i in (0..8).rev() { let d = ((v >> (4 * i)) & 15) as u8; b.s(&[if d < 10 { b'0' + d } else { b'a' + d - 10 }]); } }
unsafe fn where_str(b: &mut Buf<4096>, addr: usize) {
    let mut m: Buf<48> = Buf::new();
    let off = module_of(addr, &mut m);
    if m.n > 0 { b.s(&m.b[..m.n]); b.s(b"+"); hex8(b, off); } else { hex8(b, addr); }
}
unsafe fn in_module(addr: usize) -> bool { let mut m: Buf<48> = Buf::new(); module_of(addr, &mut m); m.n > 0 }
// The Jade Figurine crash (042, 030: HitmanDlc+0x1c1238) means that one of three spots in HitmanDlc's data was overwritten; the
// registers and the stack are the same for all (tasks/notes/minigun-jade-1224.md). The report prints them: rva, name, clean bytes.
// The type table's row holds two: its letter (0x23c4a7) and its letter count (0x23c4a8).
const DLC_STAMP: usize = 0x3a27_b1fa;                                   // HitmanDlc.dlc's link time in its PE header
pub(crate) const CR_SPOTS: [(usize, &[u8], &[u8]); 2] = [
    (0x22_074c, b"the string rItem", b"rItem\0\0\0"),
    (0x23_c4a4, b"type table, row r", &[0x20, 0x20, 0x20, 0x72, 1, 0, 0, 0, 5, 0, 0, 0, 4, 0, 0, 0, 4, 0, 0, 0]),
];
/// VirtualQuery before each read (no page is touched to find out), and only in the HitmanDlc the addresses belong to.
unsafe fn cr_spots(r: &mut Buf<4096>) {
    let base = module(b"hitmandlc.dlc") as usize;
    if base == 0 || !vq_readable(base) { return; }
    let pe = base + u32at(base + 0x3c);
    if !vq_readable(pe) || !vq_readable(pe + 11) || u32at(pe + 8) != DLC_STAMP { r.s(b"HitmanDlc data: another version, not read\n"); return; }
    r.s(b"HitmanDlc data (tasks/notes/minigun-jade-1224.md):\n");
    for (rva, name, clean) in CR_SPOTS.iter() {
        let a = base + rva;
        r.s(b"  +"); hex8(r, *rva); r.s(b" "); r.s(name); r.s(b": ");
        if !vq_readable(a) || !vq_readable(a + clean.len() - 1) { r.s(b"not readable\n"); continue; }
        let mut buf = [0u8; 20];
        let v = &mut buf[..clean.len()];
        for i in 0..v.len() { v[i] = ((a + i) as *const u8).read_volatile(); }
        for &c in v.iter() { for d in [c >> 4, c & 15] { r.s(&[if d < 10 { b'0' + d } else { b'a' + d - 10 }]); } r.s(b" "); }
        r.s(b"|"); for &c in v.iter() { r.s(&[if c >= 32 && c < 127 { c } else { b'.' }]); }
        r.s(if *v == **clean { b"| as shipped\n" } else { b"| CHANGED\n" });
    }
}
pub(crate) unsafe fn pt_crash_report(info: usize) {
    if info == 0 { return; }
    let rec = u32at(info); let ctx = u32at(info + 4);
    if rec == 0 { return; }
    let (code, addr) = (u32at(rec), u32at(rec + 12));
    let mut m: Buf<48> = Buf::new();
    let off = module_of(addr, &mut m);
    let mut t: Buf<96> = Buf::new();
    t.s(b"code "); hex(&mut t, code); t.s(b" at "); if m.n > 0 { t.s(&m.b[..m.n]); t.s(b"+"); hex(&mut t, off); } else { hex(&mut t, addr); }
    pt_event(b"crash", &t.b[..t.n]);
    dbg_add(13, 1);
    // the text report
    let r = &mut *core::ptr::addr_of_mut!(CR_TXT);
    r.n = 0;
    r.s(b"CRASH exception "); hex8(r, code as usize); r.s(b" at "); where_str(r, addr); r.s(b" ("); hex8(r, addr); r.s(b")\n");
    r.s(b"level "); r.s(level_str()); r.s(b", game time "); r.f1(game_time()); r.s(b" s\n");
    if code == 0xC000_00FD { r.s(b"STACK OVERFLOW (endless recursion); the stack refs below are the top of the stack at the fault\n"); }
    let esp = if ok(ctx, 0xcc) { u32at(ctx + 0xC4) } else { 0 };
    if ok(ctx, 0xcc) {
        r.s(b"regs eip "); hex8(r, u32at(ctx + 0xB8)); r.s(b" esp "); hex8(r, esp); r.s(b" ebp "); hex8(r, u32at(ctx + 0xB4));
        r.s(b"\n     eax "); hex8(r, u32at(ctx + 0xB0)); r.s(b" ebx "); hex8(r, u32at(ctx + 0xA4)); r.s(b" ecx "); hex8(r, u32at(ctx + 0xAC));
        r.s(b" edx "); hex8(r, u32at(ctx + 0xA8)); r.s(b"\n     esi "); hex8(r, u32at(ctx + 0xA0)); r.s(b" edi "); hex8(r, u32at(ctx + 0x9C)); r.s(b"\n");
    }
    cr_spots(r);
    data_trap::trap_report(r);
    if esp != 0 {
        r.s(b"stack refs (return addresses in loaded modules, nearest first):\n");
        let mut found = 0;
        for i in 0..1024usize {
            let a = esp + 4 * i;
            if !ok(a, 4) { break; }
            let v = u32at(a);
            if v > 0x10000 && in_module(v) { r.s(b"  "); where_str(r, v); r.s(b"\n"); found += 1; if found >= 24 { break; } }
        }
    }
    r.s(b"last events (oldest first; the session log has the rest):\n");
    let n = EV_N.load(SeqCst);
    let from = if n > 40 { n - 40 } else { 0 };
    for k in from..n {
        let e = &(*core::ptr::addr_of!(EVS))[k % NEV];
        r.s(b"  gt "); r.f1(e.gt); r.s(b" "); r.s(&e.kind[..cstr_len(&e.kind)]); r.s(b": ");
        let tx = &e.text[..cstr_len(&e.text)]; for &c in tx { if c >= 32 && c < 127 { r.s(&[c]); } }
        r.s(b"\n");
    }
    if DIRN == 0 { return; }
    let tm = local_time();
    let mut nm: Buf<64> = Buf::new();
    nm.s(b"crash_"); nm.pad2(tm[4]); nm.pad2(tm[5]); nm.pad2(tm[6]); nm.s(b".txt");
    CR_PATH = feedback(&nm.b);
    write_all(&*core::ptr::addr_of!(CR_PATH), &r.b[..r.n]);
}
/// A text report Feedback\<prefix><hhmmss>.txt (saves.rs: load_diff_). false = no Feedback folder / write failed.
pub(crate) unsafe fn pt_write_report(prefix: &[u8], data: &[u8]) -> bool {
    if DIRN == 0 { return false; }
    let tm = local_time();
    let mut nm: Buf<64> = Buf::new();
    nm.s(prefix); nm.pad2(tm[4]); nm.pad2(tm[5]); nm.pad2(tm[6]); nm.s(b".txt");
    let p = feedback(&nm.b);
    write_all(&p, data)
}
unsafe extern "system" fn pt_uef(info: usize) -> usize {
    pt_crash_report(info);
    if PREV_UEF != 0 { let f: FnSetUef = core::mem::transmute(PREV_UEF); return f(info); }
    0                                                               // EXCEPTION_CONTINUE_SEARCH
}

/// Test export: run the crash report on a made-up exception (code 0xe0c47001, "at" this function, esp = here) - the
/// harmless fault of tools/tests/test_crash_report.py. The file name is copied to `out` (320 bytes); returns the crash
/// events logged so far.
#[no_mangle]
pub extern "system" fn c47menu_pt_fake_crash(out: *mut u8) -> usize {
    unsafe {
        let mut ctx = [0u32; 0x2d0 / 4];
        let probe = 0u32;
        ctx[0xC4 / 4] = core::ptr::addr_of!(probe) as u32;
        ctx[0xB8 / 4] = c47menu_pt_fake_crash as usize as u32;
        let mut rec = [0u32; 20];
        rec[0] = 0xe0c4_7001; rec[3] = c47menu_pt_fake_crash as usize as u32;
        let info = [rec.as_ptr() as u32, ctx.as_ptr() as u32];
        pt_crash_report(info.as_ptr() as usize);
        if !out.is_null() { let p = &*core::ptr::addr_of!(CR_PATH); for i in 0..320 { *out.add(i) = p[i]; } }
        (core::ptr::addr_of!(c47menu_pt) as *const i32).add(13).read() as usize
    }
}

// ---------------------------------------------------------------- scanning the engine's objects (game thread, once a second)
const VT_SUBTITLES: usize = 0x0feb_a088;
#[derive(Clone, Copy)]
struct Ch { tlo: usize, name: usize, pos: [f32; 3], dead: bool, state: [u8; 40] }
const MAXCH: usize = 160;
static mut CHS: [Ch; MAXCH] = [Ch { tlo: 0, name: 0, pos: [0.0; 3], dead: false, state: [0; 40] }; MAXCH];
static mut NCH: usize = 0;
static mut HERO: usize = 0;
static mut SUBS: usize = 0;
static mut LAST_HP: i32 = 0;
static mut LAST_SUB_KEY: usize = 0;
static mut LAST_SCAN: u32 = 0;
static mut LVL_TRY: u32 = 0; static mut LVL_SCANS: u32 = 0;   // tries without a name since this 47 (rating.rs name_scan_due)
static mut LAST_POS: u32 = 0;
static mut LAST_GRAB: u32 = 0;

static mut BASELINE: bool = true;
static PT_REBASES: AtomicUsize = AtomicUsize::new(0);
/// Tests: baselines asked for by a load (pt_rebase).
#[no_mangle]
pub extern "system" fn c47menu_pt_rebases() -> usize { PT_REBASES.load(SeqCst) }
/// Game thread (checkpoint.rs after a load's replay, saves.rs after its restore): the load has just set the world - the
/// saved dead killed again, 47's health written, the living put in their saved states. Those are not events of the
/// play: the log took them for new kills, a hit on 47 and state changes (the fresh 47's own baseline is a scan or
/// more before the replay). The next scan only notes what is there; 47's health is read afresh.
/// ini [Saves] LogRebase=0 = as before (MUTATE; read by saves.rs sv_init).
pub(crate) static PT_REBASE_ON: AtomicUsize = AtomicUsize::new(1);
pub(crate) unsafe fn pt_rebase() {
    if PT_REBASE_ON.load(SeqCst) == 0 { return; }
    BASELINE = true; LAST_HP = i32::MIN; PT_REBASES.fetch_add(1, SeqCst);
}

pub(crate) unsafe fn level_from(nm: usize, out: &mut [u8; 24]) -> bool {
    // "<Dir>/C1_2-Facade.zip" -> "C1_2" (not AllLevels / CutScenes, which have no mission code)
    if !ok(nm, 40) { return false; }
    let mut i = 0usize;
    while i < 40 && *((nm + i) as *const u8) != b'/' { if *((nm + i) as *const u8) == 0 { return false; } i += 1; }
    let s = nm + i + 1;
    let c = |k: usize| *((s + k) as *const u8);
    if !(c(0) == b'C' && c(1).is_ascii_digit() && c(2) == b'_' && c(3).is_ascii_digit()) { return false; }
    let mut n = 4;
    while n < 6 && c(n).is_ascii_alphanumeric() { n += 1; }
    if c(n) != b'-' && c(n) != b'.' { return false; }
    *out = [0; 24];
    for k in 0..n { out[k] = c(k); }
    true
}

/// "c2_rotterdamharbor\c2_2_pre" (airport.rs: the last level scene pushed) -> "C2_2". None: no scene yet / no mission code.
pub(crate) unsafe fn level_from_scene() -> Option<[u8; 24]> {
    let mut nm = [0u8; 64];
    let n = crate::airport::am_level_scene(&mut nm);
    let mut st = 0; for i in 0..n { if nm[i] == b'\\' || nm[i] == b'/' { st = i + 1; } }
    let c = |k: usize| if st + k < n { nm[st + k] } else { 0 };
    if !(c(0) == b'c' && c(1).is_ascii_digit() && c(2) == b'_' && c(3).is_ascii_digit()) { return None; }
    let mut k = 4; while k < 6 && c(k).is_ascii_alphanumeric() { k += 1; }
    if c(k) != b'_' && c(k) != b'-' && c(k) != b'.' && c(k) != 0 { return None; }
    let mut out = [0u8; 24];
    for i in 0..k { out[i] = c(i).to_ascii_uppercase(); }
    Some(out)
}

unsafe fn scan(nv: &Nav) {
    let vt_tlo = rl(nv, VT_TLO); let vt_pl = rl(nv, VT_PLAYER); let vt_sub = rl(nv, VT_SUBTITLES);
    let (mut hero, mut subs) = (0usize, 0usize);
    let mut lvl = [0u8; 24]; let mut have_lvl = false;
    let mut cur = [Ch { tlo: 0, name: 0, pos: [0.0; 3], dead: false, state: [0; 40] }; MAXCH]; let mut n = 0usize;
    for_objects(nv, &mut |p| {
        let vt = u32at(p);
        if vt == vt_tlo {
            if n < MAXCH && ok(p, 0x900) {
                let g = u32at(p + 0x44);
                if ok(g, 0x14) {
                    // his world spot: the group's +8 is his spot inside his parent group (C1_4's men under CenterRoom)
                    let pos = crate::sedative::world_spot(p).unwrap_or([0.0; 3]);
                    cur[n] = Ch { tlo: p, name: u32at(g + 0x34), pos, dead: *((p + 0x76e) as *const u8) != 0, state: [0; 40] };
                    if let Some(st) = script_state(p) { let k = st.len().min(39); cur[n].state[..k].copy_from_slice(&st[..k]); }
                    n += 1;
                }
            }
        } else if vt == vt_pl { if hero == 0 { hero = p; } }
        else if vt == vt_sub { if subs == 0 { let nm = u32at(p + 0x34); if ok(nm, 10) && core::slice::from_raw_parts(nm as *const u8, 10) == b"SubTitles\0" { subs = p; } } }
    });
    // the level name: only when it is not known yet or 47's object is new (every probe of a bad pointer is a first-chance exception:
    // slow under a debugger, so never scan all objects' names every second)
    // The level scene the engine pushed last is the truth (playtest 030: the object scan below labelled a loaded C2_2 as C2_1 -
    // it takes the first object whose name looks like a level zip, and a stale one from the old load / mission list matched)
    if hero != 0 { if let Some(l) = level_from_scene() { lvl = l; have_lvl = true; } }
    if !have_lvl && hero != 0 && (hero != HERO || level_str().is_empty()) && now_ms().wrapping_sub(LVL_TRY) >= 3000 {
        LVL_TRY = now_ms();
        if hero != HERO { LVL_SCANS = 0; }
        let due = crate::rating::name_scan_due(LVL_SCANS); LVL_SCANS += 1;
        if due { for_objects(nv, &mut |p| { if !have_lvl { let nm = u32at(p + 0x34); if nm > 0x10000 && nm < 0x7fff_0000 && level_from(nm, &mut lvl) { have_lvl = true; } } }); }
    }
    // level load: the level name or 47's object changed -> a new baseline (no kill events for what is already dead)
    let changed = (have_lvl && lvl != *core::ptr::addr_of!(LEVEL)) || (hero != 0 && hero != HERO);
    if have_lvl { LEVEL = lvl; }
    // no 47 (front end, briefing laptop, a load in progress): no level - snapshots, log lines and crash reports there
    // were labelled with the last mission played (a3-hunt 12-24). The next level / load sets it again (and logs "level").
    else if hero == 0 { LEVEL = [0; 24]; }
    if hero != HERO { HERO = hero; if hero != 0 { LAST_HP = i32::MIN; } }
    SUBS = subs;
    if changed && hero != 0 { BASELINE = true; let mut t: Buf<96> = Buf::new(); t.s(level_str()); pt_event(b"level", &t.b[..t.n]); }
    // characters that were alive and are dead now
    let old = &*core::ptr::addr_of!(CHS); let old_n = NCH;
    if !BASELINE && hero != 0 {
        let hp = [f32at(hero + 0x8e8), f32at(hero + 0x8e8 + 4), f32at(hero + 0x8e8 + 8)];
        for i in 0..n {
            if !cur[i].dead { continue; }
            if let Some(j) = (0..old_n).find(|&j| old[j].tlo == cur[i].tlo) {
                if !old[j].dead {
                    let d = dist(hp, cur[i].pos) / 100.0;
                    let mut b: Buf<96> = Buf::new(); b.gstr(cur[i].name, 40); b.s(b" died, "); b.f1(d); b.s(b" m from 47");
                    pt_event(b"kill", &b.b[..b.n]);
                }
            }
        }
    }
    if !BASELINE && hero != 0 {
        let hp = [f32at(hero + 0x8e8), f32at(hero + 0x8e8 + 4), f32at(hero + 0x8e8 + 8)];
        for i in 0..n {
            let (a, b) = (&cur[i].state, cur[i].state);
            let _ = a;
            if b[0] == 0 { continue; }
            if let Some(j) = (0..old_n).find(|&j| old[j].tlo == cur[i].tlo) {
                if old[j].state != b && dist(hp, cur[i].pos) < 4000.0 {
                    let mut t: Buf<96> = Buf::new();
                    t.gstr(cur[i].name, 36); t.s(b": "); t.s(last_seg(&old[j].state)); t.s(b" > "); t.s(last_seg(&b));
                    let full = &b[..cstr_len(&b)];
                    let alert = contains(full, b"Alert") || contains(full, b"Attack") || contains(full, b"Hunt") || contains(full, b"Alarm");
                    pt_event(if alert { b"alert" } else { b"state" }, &t.b[..t.n]);
                    dbg2_add(4, 1);
                }
            }
        }
    }
    scene_poll(nv);
    if hero != 0 { BASELINE = false; }
    CHS = cur; NCH = n;
    dbg(10, n as i32);
}
fn dist(a: [f32; 3], b: [f32; 3]) -> f32 { let (x, y, z) = (a[0] - b[0], a[1] - b[1], a[2] - b[2]); sqrt_f(x * x + y * y + z * z) }

/// The cached 47 (scan(), once a second) if he still is one, else 0. A mission's end frees him between two scans and his
/// memory stays readable: playtest 042 logged "47 died, health -4142893". Read HERO's fields only through this.
unsafe fn hero_live() -> usize {
    match &NAV { Some(nv) if HERO != 0 && ok(HERO, 0x3040) && u32at(HERO) == rl(nv, VT_PLAYER) => HERO, _ => 0 }
}
unsafe fn hero_hp() -> Option<(i32, i32)> {
    let h = hero_live();
    if h == 0 { return None; }
    Some((((h + 0x3024) as *const i32).read_unaligned(), ((h + 0x3028) as *const i32).read_unaligned()))
}
/// Test export: make `p` the cached 47 until the next scan, a second from now (a freed 47: test_death_log.py).
#[no_mangle]
pub unsafe extern "system" fn c47menu_pt_test_hero(p: usize) -> usize { LAST_SCAN = now_ms(); LAST_POS = 0; LAST_HP = 150; HERO = p; 1 }

/// SubTitles window: a new text pointer / length = a new dialogue line.
unsafe fn poll_dialogue() {
    let w = SUBS;
    // the same once-a-second cache as HERO: still the window, not what took its memory
    let ours = match &NAV { Some(nv) => w != 0 && ok(w, 0x90) && u32at(w) == rl(nv, VT_SUBTITLES), None => false };
    if !ours || u32at(w + 0x3c) & SHOWN == 0 { LAST_SUB_KEY = 0; return; }
    let key = u32at(w + 0x80) ^ (u32at(w + 0x7c) << 24);
    if key == LAST_SUB_KEY { return; }
    LAST_SUB_KEY = key;
    let (p, len) = (u32at(w + 0x80), u32at(w + 0x7c));
    if len == 0 || len > 400 || !ok(p, len * 2) { return; }
    let wide = *((p + 1) as *const u8) == 0 && len > 1;                // UTF-16 text
    let mut t = [0u8; 96]; let mut k = 0;
    for i in 0..len.min(95) { let c = if wide { *((p + 2 * i) as *const u8) } else { *((p + i) as *const u8) }; if c == 0 { break; } t[k] = c; k += 1; }
    pt_event(b"dialogue", &t[..k]);
}

// ---------------------------------------------------------------- frame grab + PNG
const JB: usize = 192 * 1024;                                         // the snapshot JSON (was 120 KB)
static mut FRAME: *mut u8 = core::ptr::null_mut();
static mut FRAME_CAP: usize = 0;
static mut FRAME_W: i32 = 0;
static mut FRAME_H: i32 = 0;
static mut FRAME_AT: u32 = 0;
static mut FRAME_VALID: bool = false;
static mut PNG_BYTES: usize = 0;

unsafe fn grab(g: &Gl, hdc: usize) -> bool {
    let a = match &API { Some(a) => a, None => return false };
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 16 || r[3] < 16 || r[2] > 8192 || r[3] > 8192 { return false; }
    let (cw, ch) = (r[2], r[3]);
    if !frame_room(cw, ch) { return false; }
    let mut rb = 0i32;
    (a.get_i)(0x0c02, &mut rb);                                          // GL_READ_BUFFER
    (g.push_cattrib)(1);
    (g.pixel_store)(0x0d05, 1);                                          // GL_PACK_ALIGNMENT
    (a.read_buf)(0x0405);                                                // GL_BACK
    (a.read_pixels)(0, 0, cw, ch, 0x1907, 0x1401, FRAME);                // GL_RGB, GL_UNSIGNED_BYTE
    (a.read_buf)(rb as u32);
    (g.pop_cattrib)();
    FRAME_W = cw; FRAME_H = ch; FRAME_AT = now_ms(); FRAME_VALID = true;
    dbg_add(2, 1); PB_GRABS.fetch_add(1 << 16, SeqCst);
    true
}

unsafe fn frame_room(cw: i32, ch: i32) -> bool {
    let a = match &API { Some(a) => a, None => return false };
    let need = (cw * ch * 3) as usize + 65536;                          // slack: never let a driver write past the end
    if need > FRAME_CAP {
        FRAME = (a.valloc)(core::ptr::null_mut(), need, 0x3000, 0x04);
        FRAME_CAP = if FRAME.is_null() { 0 } else { need };
        if FRAME.is_null() { return false; }
    }
    true
}

// ---------------------------------------------------------------- the periodic grab, off the game thread (J26)
// The "last clean frame" (kept for an F12 over a menu) was a glReadPixels of the whole back buffer on the game thread
// every 2 s: it waits for the GPU to finish the frame and converts it to RGB (2560x1440 = 11 MB), a hitch every 2 s
// for anyone playing with PlaytestDebug=1 (playtest 042: 219 hitches, "aim judder"). Now the read goes into a pixel pack
// buffer (GL 1.5 / 2.1: the driver copies it in the background, glReadPixels returns at once), two frames later the
// buffer is mapped and a one-shot thread converts it into FRAME (BGRA -> RGB), and the frame after that it is unmapped.
// Without PBOs (no entry points): the old synchronous grab.
type FnGlGenBuffers = unsafe extern "system" fn(i32, *mut u32);
type FnGlBindBuffer = unsafe extern "system" fn(u32, u32);
type FnGlBufferData = unsafe extern "system" fn(u32, isize, *const u8, u32);
type FnGlMapBuffer = unsafe extern "system" fn(u32, u32) -> *mut u8;
type FnGlUnmapBuffer = unsafe extern "system" fn(u32) -> u8;
const PACK_BUF: u32 = 0x88eb;                                          // GL_PIXEL_PACK_BUFFER
struct Pbo { gen: FnGlGenBuffers, bind: FnGlBindBuffer, data: FnGlBufferData, map: FnGlMapBuffer, unmap: FnGlUnmapBuffer }
static mut PBO: Option<Pbo> = None;
static mut PBO_CTX: usize = 0;                                         // the context PBO / PBO_ID belong to (0 = none yet)
static mut PBO_ID: u32 = 0;
static mut PBO_CAP: usize = 0;
static PB_STATE: AtomicUsize = AtomicUsize::new(0);                    // 0 idle, 1 read issued, 2 mapped + copying, 3 copied
static PB_GRABS: AtomicUsize = AtomicUsize::new(0);                    // tests: grabs through the PBO | sync grabs << 16
static mut PB_FRAMES: u32 = 0;
static mut PB_AT: u32 = 0;
static mut PB_W: i32 = 0;
static mut PB_H: i32 = 0;
static mut PB_SRC: *const u8 = core::ptr::null();
unsafe fn pbo_ready(g: &Gl) -> bool {
    let ctx = (g.get_ctx)();
    if ctx == 0 { return false; }
    if PBO_CTX != ctx {                                                // first use, or a new context (its buffers are its own)
        PBO_CTX = ctx; PBO = None; PBO_ID = 0; PBO_CAP = 0;
        let gpa = export(module(b"opengl32.dll"), b"wglGetProcAddress");
        if gpa == 0 { return false; }
        let gpa: unsafe extern "system" fn(*const u8) -> usize = core::mem::transmute(gpa);
        let f = |a: &[u8], b: &[u8]| { let x = gpa(a.as_ptr()); if x > 3 && x != usize::MAX { x } else { let y = gpa(b.as_ptr()); if y > 3 && y != usize::MAX { y } else { 0 } } };
        let (ge, bi, da, ma, un) = (f(b"glGenBuffers\0", b"glGenBuffersARB\0"), f(b"glBindBuffer\0", b"glBindBufferARB\0"),
            f(b"glBufferData\0", b"glBufferDataARB\0"), f(b"glMapBuffer\0", b"glMapBufferARB\0"), f(b"glUnmapBuffer\0", b"glUnmapBufferARB\0"));
        if [ge, bi, da, ma, un].iter().any(|&x| x == 0) { return false; }
        PBO = Some(Pbo { gen: core::mem::transmute(ge), bind: core::mem::transmute(bi), data: core::mem::transmute(da),
                         map: core::mem::transmute(ma), unmap: core::mem::transmute(un) });
        let mut id = 0u32;
        (PBO.as_ref().unwrap().gen)(1, &mut id);
        PBO_ID = id;
    }
    PBO.is_some() && PBO_ID != 0
}
unsafe extern "system" fn pb_copy(_: *mut u8) -> u32 {
    let (w, h) = (PB_W as usize, PB_H as usize);
    let (s, d) = (PB_SRC, FRAME);
    for i in 0..w * h { *d.add(3 * i) = *s.add(4 * i + 2); *d.add(3 * i + 1) = *s.add(4 * i + 1); *d.add(3 * i + 2) = *s.add(4 * i); }
    PB_STATE.store(3, SeqCst);
    0
}
/// Game thread, every frame: moves a PBO grab along (read -> map + copy thread -> unmap). `issue`: start one if idle.
unsafe fn pb_step(g: &Gl, hdc: usize, issue: bool) -> bool {
    let st = PB_STATE.load(SeqCst);
    if st == 0 && !issue { return true; }
    let Some(a) = &API else { return false };
    if st == 3 {
        if let Some(p) = &PBO { if PBO_CTX == (g.get_ctx)() { (p.bind)(PACK_BUF, PBO_ID); (p.unmap)(PACK_BUF); (p.bind)(PACK_BUF, 0); } }
        FRAME_W = PB_W; FRAME_H = PB_H; FRAME_AT = PB_AT; FRAME_VALID = true;
        dbg_add(2, 1); PB_GRABS.fetch_add(1, SeqCst);
        PB_STATE.store(0, SeqCst);
        return true;
    }
    if st == 2 { return true; }                                        // the thread is copying
    if !pbo_ready(g) { PB_STATE.store(0, SeqCst); return false; }
    let p = PBO.as_ref().unwrap();
    if st == 1 {
        PB_FRAMES += 1;
        if PB_FRAMES < 2 { return true; }
        (p.bind)(PACK_BUF, PBO_ID);
        let m = (p.map)(PACK_BUF, 0x88b8);                             // GL_READ_ONLY
        (p.bind)(PACK_BUF, 0);
        if m.is_null() || !frame_room(PB_W, PB_H) {
            if !m.is_null() { (p.bind)(PACK_BUF, PBO_ID); (p.unmap)(PACK_BUF); (p.bind)(PACK_BUF, 0); }
            PB_STATE.store(0, SeqCst); return false;
        }
        PB_SRC = m; PB_STATE.store(2, SeqCst);
        if !spawn(pb_copy) { pb_copy(core::ptr::null_mut()); }
        return true;
    }
    // st == 0, issue
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 16 || r[3] < 16 || r[2] > 8192 || r[3] > 8192 { return false; }
    let need = (r[2] * r[3] * 4) as usize;
    (p.bind)(PACK_BUF, PBO_ID);
    if need > PBO_CAP { (p.data)(PACK_BUF, need as isize, core::ptr::null(), 0x88e1); PBO_CAP = need; }   // GL_STREAM_READ
    let mut rb = 0i32;
    (a.get_i)(0x0c02, &mut rb);                                          // GL_READ_BUFFER
    (g.push_cattrib)(1);
    (g.pixel_store)(0x0d05, 4);                                          // GL_PACK_ALIGNMENT (rows of 4-byte pixels)
    (a.read_buf)(0x0405);                                                // GL_BACK
    (a.read_pixels)(0, 0, r[2], r[3], 0x80e1, 0x1401, core::ptr::null_mut());   // GL_BGRA, GL_UNSIGNED_BYTE -> the PBO
    (a.read_buf)(rb as u32);
    (g.pop_cattrib)();
    (p.bind)(PACK_BUF, 0);
    PB_W = r[2]; PB_H = r[3]; PB_AT = now_ms(); PB_FRAMES = 0;
    PB_STATE.store(1, SeqCst);
    true
}
/// A one-shot thread running `f`; its handle is closed at once (the thread runs on: a grab every 2 s used to leak one
/// handle each). false: no thread (the caller runs `f` itself).
unsafe fn spawn(f: unsafe extern "system" fn(*mut u8) -> u32) -> bool {
    let k = module(b"kernel32.dll");
    let (ct, ch) = (export(k, b"CreateThread"), export(k, b"CloseHandle"));
    if ct == 0 { return false; }
    let c: FnCreateThread = core::mem::transmute(ct);
    let h = c(core::ptr::null_mut(), 0, f, core::ptr::null_mut(), 0, core::ptr::null_mut());
    if h.is_null() { return false; }
    if ch != 0 { let c: FnClose = core::mem::transmute(ch); c(h as isize); }
    true
}
/// A copy still running is waited for (Sleep(1), at most `ms`). false: it still runs.
unsafe fn pb_wait(ms: u32) -> bool {
    let sl = export(module(b"kernel32.dll"), b"Sleep");
    let t0 = now_ms();
    while PB_STATE.load(SeqCst) == 2 && now_ms().wrapping_sub(t0) < ms {
        if sl != 0 { let s: unsafe extern "system" fn(u32) = core::mem::transmute(sl); s(1); } else { core::hint::spin_loop(); }
    }
    PB_STATE.load(SeqCst) != 2
}
static mut REAL_DELCTX: usize = 0;
/// RenderOpenGL.dll's wglDeleteContext (a display mode change): the context takes the mapped pixel buffer with it, so a
/// copy thread still reading it gets its few ms to finish first (plugin audit 12-24). A read not mapped yet is dropped, and
/// the buffer is forgotten here: a new context can get the old one's handle value, which pbo_ready would take for it.
unsafe extern "system" fn pt_delete_ctx(ctx: usize) -> i32 {
    pb_wait(2000);
    if ctx != 0 && ctx == PBO_CTX {
        let _ = PB_STATE.compare_exchange(1, 0, SeqCst, SeqCst);
        PBO_CTX = 0; PBO = None; PBO_ID = 0; PBO_CAP = 0;
    }
    let real: unsafe extern "system" fn(usize) -> i32 = core::mem::transmute(REAL_DELCTX);
    real(ctx)
}
unsafe extern "system" fn pb_slow(_: *mut u8) -> u32 {
    let sl = export(module(b"kernel32.dll"), b"Sleep");
    if sl != 0 { let s: unsafe extern "system" fn(u32) = core::mem::transmute(sl); s(500); }
    PB_STATE.store(3, SeqCst); 0
}
/// Test export: k = 1 starts a stand-in copy that takes 500 ms (only when no grab is under way); the state of the grab
/// (PB_STATE) either way (test_snapshot_ctx.py).
#[no_mangle]
pub unsafe extern "system" fn c47menu_pt_test_copy(k: usize) -> usize {
    if k == 1 && PB_STATE.compare_exchange(0, 2, SeqCst, SeqCst).is_ok() && !spawn(pb_slow) { PB_STATE.store(0, SeqCst); }
    PB_STATE.load(SeqCst)
}
/// Before anything else uses FRAME (an F12): a PBO grab still in flight is finished or dropped (read issued, not yet
/// mapped), so FRAME is not written behind the snapshot's back. A copy still running is waited for (Sleep(1), at most
/// 100 ms); if it is still running after that, false: the caller leaves FRAME alone and tries again next frame.
unsafe fn pb_settle(g: &Gl, hdc: usize) -> bool {
    pb_wait(100);
    match PB_STATE.load(SeqCst) {
        2 => false,
        3 => { pb_step(g, hdc, false); true }
        1 => { PB_STATE.store(0, SeqCst); true }
        _ => true,
    }
}
/// Test export: periodic grabs through the PBO | synchronous grabs << 16 (snapshots, or no PBO).
#[no_mangle]
pub extern "system" fn c47menu_pt_grabs() -> usize { PB_GRABS.load(SeqCst) }

unsafe fn crc_init() {
    for n in 0..256u32 { let mut c = n; for _ in 0..8 { c = if c & 1 != 0 { 0xedb8_8320 ^ (c >> 1) } else { c >> 1 }; } CRC_T[n as usize] = c; }
}
fn crc_up(mut c: u32, d: &[u8]) -> u32 { unsafe { for &b in d { c = *(core::ptr::addr_of!(CRC_T) as *const u32).add(((c ^ b as u32) & 0xff) as usize) ^ (c >> 8); } } c }

/// The frame (bottom-up RGB rows) as an uncompressed (stored deflate) PNG, streamed to the file.
unsafe fn write_png(path: &[u8], src: *const u8, w: usize, h: usize) -> bool {
    let a = match &API { Some(a) => a, None => return false };
    if src.is_null() || w == 0 || h == 0 { return false; }
    let stride = 1 + 3 * w;
    let raw_len = stride * h;
    let nblocks = (raw_len + 65534) / 65535;
    let idat_len = 2 + nblocks * 5 + raw_len + 4;
    let f = (a.create)(path.as_ptr(), 0x4000_0000, 1, 0, 2, 0x80, 0);
    if f == -1 { return false; }
    let mut done = 0u32; let mut good = true;
    let mut put = |d: &[u8]| { if good && ((a.write)(f, d.as_ptr(), d.len() as u32, &mut done, 0) == 0 || done as usize != d.len()) { good = false; } };
    put(&[0x89, b'P', b'N', b'G', 13, 10, 26, 10]);
    let mut ihdr = [0u8; 13];
    ihdr[0..4].copy_from_slice(&(w as u32).to_be_bytes()); ihdr[4..8].copy_from_slice(&(h as u32).to_be_bytes());
    ihdr[8] = 8; ihdr[9] = 2;                                            // 8 bit, truecolour
    put(&13u32.to_be_bytes()); put(b"IHDR"); put(&ihdr);
    put(&(!crc_up(crc_up(0xffff_ffff, b"IHDR"), &ihdr)).to_be_bytes());
    put(&(idat_len as u32).to_be_bytes()); put(b"IDAT");
    let mut crc = crc_up(0xffff_ffff, b"IDAT");
    let (mut s1, mut s2) = (1u32, 0u32);
    let zh = [0x78u8, 0x01]; put(&zh); crc = crc_up(crc, &zh);
    let mut stage = [0u8; 4096];
    let mut off = 0usize;
    while off < raw_len {
        let n = (raw_len - off).min(65535);
        let fin = (off + n >= raw_len) as u8;
        let hd = [fin, (n & 0xff) as u8, (n >> 8) as u8, (!n & 0xff) as u8, ((!n >> 8) & 0xff) as u8];
        put(&hd); crc = crc_up(crc, &hd);
        let mut i = off;
        while i < off + n {
            let m = (off + n - i).min(stage.len());
            for k in 0..m {
                let idx = i + k; let (row, col) = (idx / stride, idx % stride);
                let b = if col == 0 { 0 } else { *src.add((h - 1 - row) * 3 * w + col - 1) };
                stage[k] = b; s1 = (s1 + b as u32) % 65521; s2 = (s2 + s1) % 65521;
            }
            put(&stage[..m]); crc = crc_up(crc, &stage[..m]);
            i += m;
        }
        off += n;
    }
    let ad = ((s2 << 16) | s1).to_be_bytes(); put(&ad); crc = crc_up(crc, &ad);
    put(&(!crc).to_be_bytes());
    put(&0u32.to_be_bytes()); put(b"IEND"); put(&0xae42_6082u32.to_be_bytes());
    (a.close)(f);
    PNG_BYTES = 8 + 25 + 12 + idat_len + 12;
    dbg(9, PNG_BYTES as i32);
    good
}

// ---------------------------------------------------------------- projection (the game's camera, seen through GL)
static mut FR: [f64; 6] = [0.0; 6];              // first glFrustum of the frame: l r b t n f
static mut VW: [i32; 4] = [0; 4];                // the viewport then
static mut FR_NEW: bool = false;
static mut FR_USE: [f64; 6] = [0.0; 6];
static mut VW_USE: [i32; 4] = [0; 4];
static mut HAVE_CAM: bool = false;
static mut REAL_FRUSTUM: usize = 0;

unsafe extern "system" fn pt_frustum(l: f64, r: f64, b: f64, t: f64, n: f64, f: f64) {
    let real: FnFrustum = core::mem::transmute(REAL_FRUSTUM);
    real(l, r, b, t, n, f);
    dbg_add(14, 1);
    if !FR_NEW {
        FR_NEW = true; FR = [l, r, b, t, n, f];
        if let Some(a) = &API { (a.get_i)(0x0ba2, core::ptr::addr_of_mut!(VW) as *mut i32); }   // GL_VIEWPORT
    }
}
unsafe fn hook_iat(base: *const u8, func: &[u8], new: usize, real: &mut usize) -> bool {
    let slot = iat_slot(base, b"opengl32.dll", func);
    if slot == 0 { return false; }
    let p = slot as *mut usize;
    if p.read() == new { return true; }
    *real = p.read();
    crate::vprot::write_slot(p, new)
}
/// Worker: once RenderOpenGL.dll is loaded, redirect its glFrustum and wglDeleteContext imports.
pub(crate) unsafe fn pt_hooks_install() -> bool {
    if PT_ON.load(SeqCst) == 0 { return true; }
    let rgl = module(b"renderopengl.dll");
    if rgl.is_null() || API.is_none() { return false; }
    let mut bits = PT_HOOKED.load(SeqCst);
    if bits & 1 == 0 && hook_iat(rgl, b"glFrustum", pt_frustum as usize, &mut *core::ptr::addr_of_mut!(REAL_FRUSTUM)) { bits |= 1; }
    hook_iat(rgl, b"wglDeleteContext", pt_delete_ctx as usize, &mut *core::ptr::addr_of_mut!(REAL_DELCTX));
    PT_HOOKED.store(bits, SeqCst);
    dbg(6, bits as i32);
    bits == 1
}

/// World point -> pixel (x right, y down) in the 3D viewport; None behind the camera. The camera = the view the game's
/// camera update gives its set call (first_person.rs fp_record -> c47menu_fpview: 3x3 rows forward / up / right, position)
/// and the first glFrustum of the frame (symmetric: -r, r, -t, t, near, far).
unsafe fn project(p: [f32; 3]) -> Option<(f32, f32)> {
    let v = &*core::ptr::addr_of!(c47menu_fpview);
    if !HAVE_CAM || v[12] == 0.0 { return None; }
    let f = &*core::ptr::addr_of!(FR_USE);
    let d = [p[0] - v[9], p[1] - v[10], p[2] - v[11]];
    let zf = v[0] * d[0] + v[1] * d[1] + v[2] * d[2];
    let yu = v[3] * d[0] + v[4] * d[1] + v[5] * d[2];
    let xr = v[6] * d[0] + v[7] * d[1] + v[8] * d[2];
    if zf < f[4] as f32 { return None; }
    let (r, t, n) = (f[1] as f32, f[3] as f32, f[4] as f32);
    let nx = n * xr / (zf * r);
    let ny = n * yu / (zf * t);
    let w = &*core::ptr::addr_of!(VW_USE);
    Some((w[0] as f32 + (nx + 1.0) * 0.5 * w[2] as f32, (w[1] + w[3]) as f32 - (ny + 1.0) * 0.5 * w[3] as f32))
}

/// Which way a world point lies on screen from the 3D view's centre (x right, y UP; to scale, not in pixels), at any depth: the
/// projection of `project` without the divide by depth, so a point behind the camera still gives its side (left /
/// right / below) instead of the mirrored one. None: no camera yet. meter.rs aims the detection arrows by it (Q47).
/// Behind the camera (forward . d <= 0) it points into the bottom half: down by how far behind plus how far off the
/// camera's level, never up - "up" means ahead (Q47b: a standing guard behind a crouched 47, one uphill or on a
/// balcony behind him, or the camera pitched up gave yu > 0 and an arrow pointing up, as if he were in front).
/// `fold` = false: the first Q47 version (no fold) - [Menu] DetectionArrows=3, for mutate.py only.
pub(crate) unsafe fn pt_screen_dir(p: [f32; 3], vw: f32, vh: f32, fold: bool) -> Option<(f32, f32)> {
    let v = &*core::ptr::addr_of!(c47menu_fpview);
    if v[12] == 0.0 { return None; }
    let d = [p[0] - v[9], p[1] - v[10], p[2] - v[11]];
    let zf = v[0] * d[0] + v[1] * d[1] + v[2] * d[2];
    let yu = v[3] * d[0] + v[4] * d[1] + v[5] * d[2];
    let xr = v[6] * d[0] + v[7] * d[1] + v[8] * d[2];
    let dy = if fold && zf <= 0.0 { -(yu.abs() - zf) } else { yu };
    Some((xr * pt_px_ratio(vw, vh), dy))
}
/// How many times more screen pixels a camera-space unit across gives than one up: (vw / r) / (vh / t) from the frame's
/// glFrustum, 1 (square) without one.
pub(crate) unsafe fn pt_px_ratio(vw: f32, vh: f32) -> f32 {
    let f = &*core::ptr::addr_of!(FR_USE);
    if HAVE_CAM && f[1] > 0.0 && f[3] > 0.0 && vh > 0.0 { (vw / f[1] as f32) / (vh / f[3] as f32) } else { 1.0 }
}

// ---------------------------------------------------------------- snapshot content
fn atan2_deg(y: f32, x: f32) -> f32 {
    let (ax, ay) = (if x < 0.0 { -x } else { x }, if y < 0.0 { -y } else { y });
    if ax == 0.0 && ay == 0.0 { return 0.0; }
    let (mn, mx) = (if ax < ay { ax } else { ay }, if ax < ay { ay } else { ax });
    let a = mn / mx; let s = a * a;
    let mut r = ((-0.0464964749 * s + 0.15931422) * s - 0.327622764) * s * a + a;   // atan(a), a in 0..1
    if ay > ax { r = 1.570_796_3 - r; }
    if x < 0.0 { r = 3.141_592_7 - r; }
    if y < 0.0 { r = -r; }
    r * 57.295_78
}

unsafe fn held_item(nv: &Nav, h: usize) -> usize {
    let w = u32at(h + 0x4c);
    if !ok(w, 0x74) { return 0; }
    obj_name(u32at(w + 0x70))
}

// The whole ini (playtest 042: the first 6144 bytes of the 60 KB c47menu.ini are comments only, so the F12 json
// listed none of its settings).
static mut INI_BUF: [u8; 128 * 1024] = [0; 128 * 1024];
unsafe fn ini_lines(path: &[u8], j: &mut Buf<{ JB }>) {
    let f = &mut *core::ptr::addr_of_mut!(INI_BUF);
    let n = read_file(path, f);
    let mut start = 0usize; let mut first = true;
    for i in 0..=n {
        if i == n || f[i] == b'\n' {
            let mut line = &f[start..i];
            while let Some(&c) = line.last() { if c == b'\r' || c == b' ' { line = &line[..line.len() - 1]; } else { break; } }
            if !line.is_empty() && line[0] != b';' {
                if !first { j.s(b","); } first = false;
                j.s(b"\""); j.esc(line); j.s(b"\"");
            }
            start = i + 1;
        }
    }
}

// ---------------------------------------------------------------- look / eye smoothness (owner 2026-12-02: "first person is very jittery")
// Every camera set (the final view the game gets) is one entry: game time (ms), the view's yaw / pitch (deg) and the eye's ground position.
// The snapshot prints the last 2 s as per-frame deltas, so one F12 during a walk or a turn shows whether the view moved evenly:
// "look_last_2s": {frames, fps, dt_ms {min,max}, max_dyaw_cdeg / max_dpitch_cdeg (1/100 deg), max_eye_step_cm, per-frame
// [dt_ms, dyaw_cdeg, dpitch_cdeg, eye_step_cm]}. Frame times that vary (dt_ms) with yaw per frame that does not follow them = jitter.
const NLK: usize = 512;
static mut LK_T: [u32; NLK] = [0; NLK];
static mut LK_V: [[f32; 4]; NLK] = [[0.0; 4]; NLK];                  // yaw, pitch, eye x, eye z
static LK_N: AtomicUsize = AtomicUsize::new(0);
pub(crate) unsafe fn pt_look(m: *const f32, pos: *const f32) {
    if PT_ON.load(SeqCst) == 0 { return; }
    let t = match crate::lean::lean_ms() { Some(t) => t, None => return };
    let n = LK_N.load(SeqCst);
    if n > 0 && LK_T[(n - 1) % NLK] == t { return; }                 // the same frame twice (fp_record + fp_clamp)
    let (fx, fy, fz) = (*m, *m.add(1), *m.add(2));
    let yaw = atan2_deg(fz, fx); let pitch = atan2_deg(fy, sqrt_f(fx * fx + fz * fz));
    LK_T[n % NLK] = t; LK_V[n % NLK] = [yaw, pitch, *pos, *pos.add(2)];
    LK_N.store(n + 1, SeqCst);
}
unsafe fn look_json(j: &mut Buf<{ JB }>) {
    let total = LK_N.load(SeqCst);
    let last = if total > 0 { LK_T[(total - 1) % NLK] } else { 0 };
    let mut from = total.saturating_sub(NLK);
    while from < total && last.wrapping_sub(LK_T[from % NLK]) > 2000 { from += 1; }
    j.s(b",\"look_last_2s\":{\"frames\":"); j.int((total - from) as i64);
    let (mut dmin, mut dmax, mut ymax, mut pmax, mut emax) = (1_000_000u32, 0u32, 0.0f32, 0.0f32, 0.0f32);
    for k in from + 1..total {
        let (a, b) = (k - 1, k);
        let dt = LK_T[b % NLK].wrapping_sub(LK_T[a % NLK]);
        let mut dy = LK_V[b % NLK][0] - LK_V[a % NLK][0]; if dy > 180.0 { dy -= 360.0; } if dy < -180.0 { dy += 360.0; }
        let dp = LK_V[b % NLK][1] - LK_V[a % NLK][1];
        let (ex, ez) = (LK_V[b % NLK][2] - LK_V[a % NLK][2], LK_V[b % NLK][3] - LK_V[a % NLK][3]);
        let es = sqrt_f(ex * ex + ez * ez);
        if dt < dmin { dmin = dt; } if dt > dmax { dmax = dt; }
        let (ay, ap) = (if dy < 0.0 { -dy } else { dy }, if dp < 0.0 { -dp } else { dp });
        if ay > ymax { ymax = ay; } if ap > pmax { pmax = ap; } if es > emax { emax = es; }
    }
    if total - from > 1 {
        let span = last.wrapping_sub(LK_T[from % NLK]).max(1);
        j.s(b",\"fps\":"); j.int(((total - from - 1) as u32 * 1000 / span) as i64);
        j.s(b",\"dt_ms_min\":"); j.int(dmin as i64); j.s(b",\"dt_ms_max\":"); j.int(dmax as i64);
        j.s(b",\"max_dyaw_cdeg\":"); j.int((ymax * 100.0) as i64); j.s(b",\"max_dpitch_cdeg\":"); j.int((pmax * 100.0) as i64);
        j.s(b",\"max_eye_step_cm\":"); j.f1(emax);
    }
    j.s(b",\"per_frame\":[");
    for k in from + 1..total {
        let (a, b) = (k - 1, k);
        let dt = LK_T[b % NLK].wrapping_sub(LK_T[a % NLK]);
        let mut dy = LK_V[b % NLK][0] - LK_V[a % NLK][0]; if dy > 180.0 { dy -= 360.0; } if dy < -180.0 { dy += 360.0; }
        let dp = LK_V[b % NLK][1] - LK_V[a % NLK][1];
        let (ex, ez) = (LK_V[b % NLK][2] - LK_V[a % NLK][2], LK_V[b % NLK][3] - LK_V[a % NLK][3]);
        if k > from + 1 { j.s(b","); }
        j.s(b"["); j.int(dt as i64); j.s(b","); j.int((dy * 100.0) as i64); j.s(b","); j.int((dp * 100.0) as i64); j.s(b","); j.int((sqrt_f(ex * ex + ez * ez) * 10.0) as i64); j.s(b"]");
    }
    j.s(b"]}");
}
unsafe fn build_json(nv: &Nav, frame_name: &[u8], menu: bool, frame_age: u32, snap: usize) -> usize {
    let j = &mut *core::ptr::addr_of_mut!(JBUF);
    j.n = 0;
    let t = local_time();
    j.s(b"{\"snapshot\":"); j.int(snap as i64);
    j.s(b",\"frame\":\""); j.esc(frame_name); j.s(b"\"");
    j.s(b",\"build\":\""); { let bb = &*core::ptr::addr_of!(BUILD); j.esc(&bb[..cstr_len(bb)]); } j.s(b"\"");
    j.s(b",\"level\":\""); j.esc(level_str()); j.s(b"\"");
    j.s(b",\"wall_clock\":\""); j.int(t[0] as i64); j.s(b"-"); j.pad2(t[1]); j.s(b"-"); j.pad2(t[3]); j.s(b" "); j.pad2(t[4]); j.s(b":"); j.pad2(t[5]); j.s(b":"); j.pad2(t[6]); j.s(b"\"");
    j.s(b",\"since_launch\":\""); up_str(j, up_secs()); j.s(b"\"");
    j.s(b",\"game_time_s\":"); j.f1(game_time());
    j.s(b",\"menu_or_laptop_up\":"); j.s(if menu { b"true" } else { b"false" });
    j.s(b",\"frame_age_ms\":"); j.int(frame_age as i64);
    j.s(b",\"pad\":[");                                            // input.rs pad_diag: the controller as the worker saw it
    for (k, v) in crate::input::pad_diag().iter().enumerate() { if k != 0 { j.s(b","); } j.int(*v); }
    j.s(b"]");
    let h = hero_live();                                            // fresh: snapshot() scans first; the outfit is a virtual call
    j.s(b",\"hero\":{");
    let mut hp = [0.0f32; 3];
    if h != 0 && ok(h, 0x3040) {
        hp = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
        let yaw = atan2_deg(f32at(h + 0x8c4 + 8), f32at(h + 0x8c4));
        j.s(b"\"pos\":["); j.f1(hp[0]); j.s(b","); j.f1(hp[1]); j.s(b","); j.f1(hp[2]); j.s(b"],\"yaw_deg\":"); j.f1(yaw);
        j.s(b",\"health\":"); j.int(((h + 0x3024) as *const i32).read_unaligned() as i64);
        j.s(b",\"armour\":"); j.int(((h + 0x3028) as *const i32).read_unaligned() as i64);
        j.s(b",\"outfit\":\"");
        let is: unsafe extern "thiscall" fn(usize, u32) -> u8 = core::mem::transmute(u32at(u32at(h) + 0x324));
        if is(h, 0x200006) != 0 {
            let d: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(h) + 0x508));
            j.gstr(d(h), 64);
        }
        j.s(b"\",\"in_hand\":\""); j.gstr(held_item(nv, h), 48);
        j.s(b"\",\"inventory\":[");
        let mut ws = [0usize; crate::checkpoint::INV_MAX];
        let n = inventory(nv, h, &mut ws);
        for i in 0..n { if i > 0 { j.s(b","); } j.s(b"\""); j.gstr(obj_name(u32at(ws[i] + 0x70)), 48); j.s(b"\""); }
        j.s(b"]");
        // hold-G throw counters (throw_any.rs ta_snapshot: taps, throws, refused, held ms, presses, drop fails, why, ...)
        let mut tc = [0u32; 16];
        if crate::throw_any::ta_snapshot(&mut tc) {
            j.s(b",\"throw_g\":[");
            for i in 0..16 { if i > 0 { j.s(b","); } j.int(tc[i] as i32 as i64); }
            j.s(b"]");
        }
    } else { j.s(b"\"found\":false"); }
    let cm = FP_ON.load(SeqCst);
    let unlocked = (*core::ptr::addr_of!(c47menu_cam))[0] != 0;
    j.s(b",\"camera\":\"");
    j.s(match cm { 1 => &b"over the shoulder"[..], 2 => b"first person", _ => if unlocked { b"classic, unlocked" } else { b"classic" } });
    j.s(b"\"},\"characters_within_30m\":[");
    let mut first = true;
    for i in 0..NCH {
        let c = (*core::ptr::addr_of!(CHS))[i];
        let d = dist(hp, c.pos);
        if h == 0 || d > 3000.0 { continue; }
        if !first { j.s(b","); } first = false;
        j.s(b"{\"name\":\""); j.gstr(c.name, 40); j.s(b"\",\"pos\":["); j.f1(c.pos[0]); j.s(b","); j.f1(c.pos[1]); j.s(b","); j.f1(c.pos[2]);
        j.s(b"],\"dist_m\":"); j.f1(d / 100.0); j.s(b",\"state\":\""); j.s(if c.dead { b"dead" } else { b"alive" }); j.s(b"\",\"script_state\":\""); j.esc(&c.state[..cstr_len(&c.state)]); j.s(b"\"}");
    }
    j.s(b"],\"events_last_30s\":[");
    let (now, total) = (now_ms(), EV_N.load(SeqCst));
    let mut first = true;
    let from = if total > NEV { total - NEV } else { 0 };
    for k in from..total {
        let e = (*core::ptr::addr_of!(EVS))[k % NEV];
        let ago = (now.wrapping_sub(e.at) as i32).max(0) as u32;   // logged by another thread after `now` was read: 0, not 49 days
        if ago > 30_000 { continue; }
        if !first { j.s(b","); } first = false;
        j.s(b"{\"ago_s\":"); j.f1(ago as f32 / 1000.0); j.s(b",\"game_time_s\":"); j.f1(e.gt);
        j.s(b",\"kind\":\""); j.esc(&e.kind[..cstr_len(&e.kind)]); j.s(b"\",\"text\":\""); j.esc(&e.text[..cstr_len(&e.text)]); j.s(b"\"}");
    }
    j.s(b"],\"script_log_last_30s\":[");
    let total = SCR_N.load(SeqCst);
    let mut first = true;
    for k in (if total > NSCR { total - NSCR } else { 0 })..total {
        let e = (*core::ptr::addr_of!(SCR))[k % NSCR];
        let ago = (now.wrapping_sub(e.at) as i32).max(0) as u32;   // logged by another thread after `now` was read: 0, not 49 days
        if ago > 30_000 { continue; }
        if !first { j.s(b","); } first = false;
        j.s(b"{\"ago_s\":"); j.f1(ago as f32 / 1000.0); j.s(b",\"text\":\""); j.esc(&e.text[..cstr_len(&e.text)]); j.s(b"\"}");
    }
    j.s(b"]"); look_json(j);
    j.s(b",\"mods\":{\"c47menu_state\":"); j.int(STATE as i64);
    j.s(b",\"c47menu_ini\":["); ini_lines(&*core::ptr::addr_of!(INI), j);
    j.s(b"],\"c47gfx_ini\":[");
    let mut gp = [0u8; 320]; let ip = &*core::ptr::addr_of!(INI);
    let n = cstr_len(ip).min(300);
    gp[..n].copy_from_slice(&ip[..n]);
    let mut cut = n; while cut > 0 && gp[cut - 1] != b'\\' { cut -= 1; }
    for (k, c) in b"c47gfx.ini\0".iter().enumerate() { gp[cut + k] = *c; }
    ini_lines(&gp, j);
    j.s(b"]}}\n");
    j.n
}
static mut JBUF: Buf<{ JB }> = Buf::new();
/// saves_menu.rs (the save browser's sidecar <save>.json, 12-23): this snapshot JSON of the moment (no frame); empty
/// when playtest mode is off. Game thread.
pub(crate) unsafe fn pt_state_json(nv: &Nav) -> &'static [u8] {
    if (*core::ptr::addr_of!(API)).is_none() { return &[]; }
    // an F12 snapshot's writer thread is still writing JBUF: nothing (the sidecar's state is null), not a torn JSON
    if SNAP_BUSY.load(SeqCst) != 0 { return &[]; }
    scan(nv);                                                     // the characters as they are now (as snapshot does)
    let n = build_json(nv, b"", false, 0, 0); &(&*core::ptr::addr_of!(JBUF)).b[..n]
}

unsafe fn snapshot(nv: &Nav, g: &Gl, hdc: usize, menu: bool) {
    if SNAP_BUSY.swap(1, SeqCst) != 0 { dbg(1, 4); pt_event(b"error", b"snapshot refused: the last one is still being written"); return; }
    let t0 = now_ms();
    let n = PT_N.load(SeqCst) + 1;
    scan(nv);
    // with a menu up the last clean frame is used, but only while it is recent: a debrief laptop / long menu otherwise
    // showed a minutes-old game frame (owner, playtest 031: 47's death instead of the debrief) -> grab what is on screen
    let stale = now_ms().wrapping_sub(FRAME_AT) > 8000;
    if !menu || !FRAME_VALID || stale { if !grab(g, hdc) { dbg(1, 1); SNAP_BUSY.store(0, SeqCst); return; } }
    let age = now_ms().wrapping_sub(FRAME_AT);
    let t = local_time();
    let mut nm: Buf<96> = Buf::new();
    if n < 100 { nm.s(b"0"); } if n < 10 { nm.s(b"0"); }
    nm.int(n as i64); nm.s(b"_");
    let lv = level_str(); if lv.is_empty() { nm.s(b"menu"); } else { nm.s(lv); }
    nm.s(b"_"); nm.pad2(t[4]); nm.pad2(t[5]); nm.pad2(t[6]);
    let mut png: Buf<112> = Buf::new(); png.s(&nm.b[..nm.n]); png.s(b".png");
    let mut jn: Buf<112> = Buf::new(); jn.s(&nm.b[..nm.n]); jn.s(b".json");
    // The game thread only copies the frame and builds the JSON (game state is read here); the PNG (11 MB at
    // 2560x1440, stored, CRC + Adler over every byte) and the files are written by a one-shot thread. Playtest 042:
    // written here they froze the game thread for the whole write, and the sound looped its old buffers ("a deep roar").
    let a = match &API { Some(a) => a, None => { SNAP_BUSY.store(0, SeqCst); return } };
    let need = (FRAME_W * FRAME_H * 3) as usize;
    if need > SNAP_CAP {
        SNAP = (a.valloc)(core::ptr::null_mut(), need + 65536, 0x3000, 0x04);
        SNAP_CAP = if SNAP.is_null() { 0 } else { need + 65536 };
        if SNAP.is_null() { dbg(1, 2); pt_event(b"error", b"snapshot: no memory for the frame copy"); SNAP_BUSY.store(0, SeqCst); return; }
    }
    core::ptr::copy_nonoverlapping(FRAME, SNAP, need);
    SNAP_W = FRAME_W as usize; SNAP_H = FRAME_H as usize;
    SNAP_JLEN = build_json(nv, &png.b[..png.n], menu, age, n);
    SNAP_PNG = feedback(&png.b); SNAP_JSON = feedback(&jn.b);
    SNAP_NM = [0; 96]; SNAP_NM[..nm.n.min(96)].copy_from_slice(&nm.b[..nm.n.min(96)]); SNAP_NML = nm.n.min(96);
    SNAP_NUM = n;
    if !spawn(snap_writer) { snap_writer(core::ptr::null_mut()); }  // no thread: write here, as before
    SNAP_GAME_MS.store(now_ms().wrapping_sub(t0) as usize, SeqCst);
}

// The snapshot being written (one at a time: an F12 while one is still being written is refused, not queued).
static SNAP_BUSY: AtomicUsize = AtomicUsize::new(0);
static SNAP_GAME_MS: AtomicUsize = AtomicUsize::new(0);           // tests: game-thread ms of the last snapshot
static mut SNAP: *mut u8 = core::ptr::null_mut();
static mut SNAP_CAP: usize = 0;
static mut SNAP_W: usize = 0;
static mut SNAP_H: usize = 0;
static mut SNAP_JLEN: usize = 0;
static mut SNAP_PNG: [u8; 320] = [0; 320];
static mut SNAP_JSON: [u8; 320] = [0; 320];
static mut SNAP_NM: [u8; 96] = [0; 96];
static mut SNAP_NML: usize = 0;
static mut SNAP_NUM: usize = 0;
unsafe extern "system" fn snap_writer(_: *mut u8) -> u32 {
    let ok_png = write_png(&*core::ptr::addr_of!(SNAP_PNG), SNAP, SNAP_W, SNAP_H);
    let ok_json = write_all(&*core::ptr::addr_of!(SNAP_JSON), &(&*core::ptr::addr_of!(JBUF)).b[..SNAP_JLEN]);
    if !ok_png || !ok_json { dbg(1, if ok_png { 3 } else { 2 }); pt_event(b"error", b"snapshot files not written"); SNAP_BUSY.store(0, SeqCst); return 0; }
    let n = SNAP_NUM;
    PT_N.store(n, SeqCst); dbg(0, n as i32); dbg(1, 0);
    crate::saves_menu::sm_snapshot_save(&*core::ptr::addr_of!(SNAP_JSON));        // the newest save along (<snapshot>_save.*; save browser 12-23)
    PT_TOAST_N.store(n, SeqCst); PT_TOAST_AT.store(now_ms() as usize | 1, SeqCst);
    pt_event(b"snapshot", &(&*core::ptr::addr_of!(SNAP_NM))[..SNAP_NML]);
    SNAP_BUSY.store(0, SeqCst);
    0
}
/// Test export: game-thread ms the last F12 snapshot took (the copy + the JSON; the files are written elsewhere) |
/// a snapshot still being written << 31.
#[no_mangle]
pub extern "system" fn c47menu_pt_snap_ms() -> usize { SNAP_GAME_MS.load(SeqCst) | SNAP_BUSY.load(SeqCst) << 31 }

// ---------------------------------------------------------------- called from overlay.rs (game thread)
/// SwapBuffers hook, first thing: polling, this frame's camera, the menu test. The grab / F12 snapshot is pt_grab, after the
/// HUD (with SnapshotHud=0 here, while the frame is the game's alone).
pub(crate) unsafe fn pt_swap(g: &Gl, hdc: usize) {
    if PT_ON.load(SeqCst) == 0 || API.is_none() { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    // this frame's camera, as the game's renders left it
    if FR_NEW { FR_USE = FR; VW_USE = VW; HAVE_CAM = true; dbg(11, 1); }
    FR_NEW = false;
    let now = now_ms();
    // a menu is up: the menu pointer is shown or the laptop (tests set c47menu_pt[15] to say so: headless has no mouse pointer)
    let menu = pointer(nv).is_some() || laptop_up() || (core::ptr::addr_of!(c47menu_pt) as *const i32).add(15).read_volatile() != 0;
    if now.wrapping_sub(LAST_SCAN) >= 1000 || LAST_SCAN == 0 { LAST_SCAN = now; scan(nv); }
    poll_dialogue();
    if let Some((hp, _)) = hero_hp() {
        if LAST_HP != i32::MIN && hp < LAST_HP {
            let mut b: Buf<96> = Buf::new(); b.s(if hp <= 0 { b"47 died, health " } else { b"47 hit, health " }); b.int(hp as i64); b.s(b" (was "); b.int(LAST_HP as i64); b.s(b")");
            if hp <= 0 {     // the death jingle's state (death_music.rs): set up, 47 seen alive since he appeared
                b.s(b" jingle on "); b.int(crate::death_music::DJ_ON.load(SeqCst) as i64);
                b.s(b" armed "); b.int(crate::death_music::DJ_ALIVE.load(SeqCst) as i64);
            }
            pt_event(if hp <= 0 { b"death" } else { b"hit" }, &b.b[..b.n]);
        }
        LAST_HP = hp;
    }
    let h = hero_live();
    if now.wrapping_sub(LAST_POS) >= 1000 && h != 0 {
        LAST_POS = now;
        let mut b: Buf<512> = Buf::new();
        stamp(&mut b);
        b.s(b",\"e\":\"pos\",\"x\":"); b.f1(f32at(h + 0x8e8)); b.s(b",\"y\":"); b.f1(f32at(h + 0x8ec)); b.s(b",\"z\":"); b.f1(f32at(h + 0x8f0));
        if let Some((hp, ar)) = hero_hp() { b.s(b",\"hp\":"); b.int(hp as i64); b.s(b",\"armour\":"); b.int(ar as i64); }
        if menu { b.s(b",\"menu\":true"); }
        b.s(b"}\n");
        lock(); log_write(&b.b[..b.n]); unlock();
    }
    PT_MENU = menu;
    if PT_HUD.load(SeqCst) == 0 { frame_grab(nv, g, hdc, menu, false); }       // SnapshotHud=0: the clean game frame, as before
}

/// The periodic frame grab and an F12 request. With a menu up no periodic grab (the menu would end up in the "last clean
/// frame"); nor under a curtain (load screen / checkpoint, nothing of the game to keep), but F12 then saves that screen.
unsafe fn frame_grab(nv: &Nav, g: &Gl, hdc: usize, menu: bool, curtain: bool) {
    let now = now_ms();
    let due = !menu && !curtain && now.wrapping_sub(LAST_GRAB) >= 2000 && PT_REQ.load(SeqCst) == 0;
    if due { LAST_GRAB = now; }
    if !pb_step(g, hdc, due) && due { grab(g, hdc); }                   // no PBO: the old synchronous grab
    if PT_REQ.swap(0, SeqCst) != 0 {
        if pb_settle(g, hdc) { snapshot(nv, g, hdc, menu); } else { PT_REQ.store(1, SeqCst); }   // copy still running: next frame
    }
}

/// SwapBuffers hook, after the mod's HUD (meter, arrows, SA circle, markers, ...) and before pt_draw's own toast / overlay:
/// owner, playtest 041 "my screenshots aren't capturing any of the new HUD" - the snapshot is the picture they see.
/// `curtain`: the load-screen / checkpoint curtain is up instead of the HUD (overlay.rs).
pub(crate) unsafe fn pt_grab(g: &Gl, hdc: usize, curtain: bool) {
    if PT_ON.load(SeqCst) == 0 || API.is_none() || PT_HUD.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    frame_grab(nv, g, hdc, PT_MENU, curtain);
}
static mut PT_MENU: bool = false;                                  // pt_swap's menu test, for pt_grab later in the same frame
/// [Menu] SnapshotHud (default 1): snapshots show the mod's HUD; 0 = the game's frame alone (grabbed before any overlay).
pub(crate) static PT_HUD: AtomicUsize = AtomicUsize::new(1);
#[no_mangle]
pub extern "system" fn c47menu_pt_hud() -> usize { PT_HUD.load(SeqCst) }

unsafe fn text_ensure(g: &Gl, hdc: usize, fh: i32) -> bool {
    let ctx = (g.get_ctx)();
    if ctx == 0 { return false; }
    if ctx == PT_CTX && fh == PT_FH && PT_LISTS != 0 { return true; }
    if PT_LISTS != 0 && ctx == PT_CTX { (g.delete_lists)(PT_LISTS, 96); }
    if PT_FONT != 0 { (g.delete_obj)(PT_FONT); }
    PT_FONT = (g.create_font)(-fh, 0, 0, 0, 700, 0, 0, 0, 0, 0, 0, 4, 0, b"Arial\0".as_ptr());
    PT_LISTS = (g.gen_lists)(96);
    PT_CTX = ctx; PT_FH = fh;
    if PT_FONT == 0 || PT_LISTS == 0 { return false; }
    (g.push_cattrib)(1);
    for (p, v) in [(0x0cf5u32, 4i32), (0x0cf2, 0), (0x0cf3, 0), (0x0cf4, 0), (0x0cf1, 0), (0x0cf0, 0)] { (g.pixel_store)(p, v); }
    let old = (g.select)(hdc, PT_FONT);
    let made = (g.use_font)(hdc, 32, 96, PT_LISTS);
    (g.select)(hdc, old);
    (g.pop_cattrib)();
    if made == 0 { (g.delete_lists)(PT_LISTS, 96); PT_LISTS = 0; return false; }
    true
}
static mut PT_CTX: usize = 0;
static mut PT_FH: i32 = 0;
static mut PT_FONT: usize = 0;
static mut PT_LISTS: u32 = 0;

/// Text at pixel (x from the left, y from the top = the baseline); x < 0 centres it. Needs the GL state set by pt_draw.
unsafe fn text_at(g: &Gl, hdc: usize, cw: i32, ch: i32, x: f32, y: f32, text: &[u8], rgb: (f32, f32, f32)) {
    let n = cstr_len(text);
    if n == 0 { return; }
    let mut x = x;
    if x < 0.0 {
        let mut ext = [0i32; 2];
        let old = (g.select)(hdc, PT_FONT); (g.extent)(hdc, text.as_ptr(), n as i32, &mut ext); (g.select)(hdc, old);
        x = ((cw - ext[0]) / 2) as f32;
    }
    let by = ch as f32 - y;
    (g.list_base)(PT_LISTS - 32);
    (g.color)(0.0, 0.0, 0.0, 1.0); (g.raster)(x + 1.0, by - 1.0); (g.call_lists)(n as i32, 0x1401, text.as_ptr());
    (g.color)(rgb.0, rgb.1, rgb.2, 1.0); (g.raster)(x, by); (g.call_lists)(n as i32, 0x1401, text.as_ptr());
}

/// SwapBuffers hook, after the other overlays: "Snapshot N saved" and the Ctrl+Shift+F12 overlay.
pub(crate) unsafe fn pt_draw(g: &Gl, hdc: usize) {
    if PT_ON.load(SeqCst) == 0 || API.is_none() { return; }
    let toast_at = PT_TOAST_AT.load(SeqCst) as u32;
    let toast = toast_at != 0 && now_ms().wrapping_sub(toast_at) < 3000;
    let overlay = PT_OVERLAY.load(SeqCst) != 0;
    let menu_open = DBG_MENU.load(SeqCst) != 0;
    if !toast && !overlay && !menu_open { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2], r[3]);
    let fh = if ch / 40 < 14 { 14 } else { ch / 40 };
    if !text_ensure(g, hdc, fh) { return; }
    (g.push_attrib)(0x000f_ffff); (g.push_cattrib)(1);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)(); (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, cw, ch);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0be2, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    if toast {
        let mut b: Buf<64> = Buf::new(); b.s(b"Snapshot "); b.int(PT_TOAST_N.load(SeqCst) as i64); b.s(b" saved");
        text_at(g, hdc, cw, ch, -1.0, (ch / 8) as f32, &b.b, (0.6, 1.0, 0.6));
    }
    if menu_open {
        let line = fh as f32 * 1.3;
        text_at(g, hdc, cw, ch, 8.0, ch as f32 * 0.35, b"Debug views (press the number, Esc closes)\0", (1.0, 1.0, 0.5));
        let mask = DBG_MASK.load(SeqCst);
        for (i, v) in VIEWS.iter().enumerate() {
            let mut b: Buf<64> = Buf::new();
            b.int(i as i64 + 1); b.s(if mask & (1 << i) != 0 { b"  [x] " } else { b"  [ ] " }); b.s(v.0);
            text_at(g, hdc, cw, ch, 8.0, ch as f32 * 0.35 + line * (i as f32 + 1.0), &b.b, if mask & (1 << i) != 0 { (0.6, 1.0, 0.6) } else { (0.9, 0.9, 0.9) });
        }
    }
    if overlay {
        let line = fh as f32 * 1.2;
        let mut bu: Buf<48> = Buf::new(); bu.s(b"since launch "); up_str(&mut bu, up_secs());
        text_at(g, hdc, cw, ch, 8.0, line * 3.0, &bu.b, (1.0, 1.0, 0.5));
        let h = hero_live();
        if h != 0 {
            let mut b: Buf<128> = Buf::new();
            b.s(b"47  x "); b.f1(f32at(h + 0x8e8)); b.s(b"  y "); b.f1(f32at(h + 0x8ec)); b.s(b"  z "); b.f1(f32at(h + 0x8f0));
            text_at(g, hdc, cw, ch, 8.0, line, &b.b, (1.0, 1.0, 0.5));
            let mut b2: Buf<128> = Buf::new(); b2.s(level_str());
            if let Some((hp, ar)) = hero_hp() { b2.s(b"  health "); b2.int(hp as i64); b2.s(b"  armour "); b2.int(ar as i64); }
            text_at(g, hdc, cw, ch, 8.0, line * 2.0, &b2.b, (1.0, 1.0, 0.5));
        }
        let hp = if h != 0 { [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)] } else { [0.0; 3] };
        let vp = &*core::ptr::addr_of!(VW_USE);
        for i in 0..NCH {
            let c = (*core::ptr::addr_of!(CHS))[i];
            let d = dist(hp, c.pos);
            if d > 6000.0 { continue; }
            let head = [c.pos[0], c.pos[1] + 190.0, c.pos[2]];
            if let Some((sx, sy)) = project(head) {
                if sx < 0.0 || sy < 0.0 || sx > cw as f32 || sy > ch as f32 { continue; }
                let mut b: Buf<96> = Buf::new();
                b.gstr(c.name, 40); b.s(if c.dead { b" [dead] " } else { b" " }); b.s(last_seg(&c.state)); b.s(b" "); b.f1(d / 100.0); b.s(b"m");
                text_at(g, hdc, cw, ch, sx - 3.0 * b.n as f32, sy, &b.b, if c.dead { (1.0, 0.4, 0.4) } else { (0.7, 1.0, 1.0) });
            }
        }
        if h != 0 { if let Some((sx, sy)) = project([hp[0], hp[1] + 170.0, hp[2]]) { dbg(7, (sx * 10.0) as i32); dbg(8, (sy * 10.0) as i32); } else { dbg(7, -1); dbg(8, -1); } }
        let _ = vp;
        dbg_add(4, 1);
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)(); (g.pop_attrib)();
}

// ---------------------------------------------------------------- keys (window hook, game thread)
/// F12 = snapshot, Ctrl+Shift+OverlayKey (F12; owner 038: Ctrl+F12 was hit by accident) = overlay; Ctrl+F12 alone does nothing; mod key presses go to the log. True = the key is ours (not passed on).
pub(crate) unsafe fn pt_msg(h: usize, msg: u32, wp: usize, lp: isize) -> bool {
    if PT_ON.load(SeqCst) == 0 { return false; }
    if dbg_menu_msg(h, msg, wp, lp) { return true; }
    if (msg == 0x0100 || msg == 0x0101) && wp == 0x11 { PT_CTRL.store((msg == 0x0100) as usize, SeqCst); }
    if (msg == 0x0100 || msg == 0x0101) && wp == 0x10 { PT_SHIFT.store((msg == 0x0100) as usize, SeqCst); }
    if msg == 0x0008 || (msg == 0x001C && wp == 0) { PT_CTRL.store(0, SeqCst); PT_SHIFT.store(0, SeqCst); }
    let ovl = PT_OVL_KEY.load(SeqCst);
    if ovl != 0 && wp == ovl && PT_CTRL.load(SeqCst) != 0 && PT_SHIFT.load(SeqCst) != 0
        && (msg == 0x0100 || msg == 0x0101 || msg == 0x0104 || msg == 0x0105) {
        if msg == 0x0100 && lp & (1 << 30) == 0 { PT_OVERLAY.fetch_xor(1, SeqCst); pt_event(b"key", b"debug overlay toggled"); }
        return true;
    }
    let key = PT_KEY.load(SeqCst);
    if key != 0 && wp == key && (msg == 0x0100 || msg == 0x0101 || msg == 0x0104 || msg == 0x0105) {
        if msg == 0x0100 && lp & (1 << 30) == 0 {
            if PT_CTRL.load(SeqCst) == 0 { PT_REQ.store(1, SeqCst); }       // Ctrl + the snapshot key: nothing (a stray Ctrl+F12)
        }
        return true;
    }
    if msg == 0x0100 && lp & (1 << 30) == 0 && is_mod_key(wp) {
        let mut b: Buf<96> = Buf::new(); b.s(b"vk "); b.int(wp as i64);
        if wp >= 0x70 && wp <= 0x87 { b.s(b" (F"); b.int(wp as i64 - 0x6f); b.s(b")"); } else if wp >= 0x30 && wp <= 0x5a { b.s(b" ("); b.s(&[wp as u8]); b.s(b")"); }
        pt_event(b"key", &b.b[..b.n]);
    }
    false
}
unsafe fn is_mod_key(wp: usize) -> bool {
    let fixed = [CK_SAVE_KEY.load(SeqCst), CK_LOAD_KEY.load(SeqCst), RS_KEY.load(SeqCst), DRAG_KEY.load(SeqCst), TAKE_KEY.load(SeqCst),
                 BT_KEY.load(SeqCst), DUAL_KEY.load(SeqCst), FF_KEY.load(SeqCst), CROUCH_KEY.load(SeqCst), CAM_MODE_KEY.load(SeqCst),
                 CAM_DIST_KEY.load(SeqCst), 0x56, 0x75 /* F6 save screen */];
    if fixed.iter().any(|&k| k != 0 && k == wp) { return true; }
    (*core::ptr::addr_of!(QI_KEY)).iter().any(|&k| k != 0 && k == wp)
}

// ---------------------------------------------------------------- set-up (worker thread)
/// Tests: ask for a snapshot as the key does.
#[no_mangle]
pub extern "system" fn c47menu_pt_snap() -> i32 { PT_REQ.store(1, SeqCst); 1 }
/// Tests: toggle the overlay.
#[no_mangle]
pub extern "system" fn c47menu_pt_overlay(on: i32) -> i32 { PT_OVERLAY.store(on as usize, SeqCst); on }

unsafe fn gdir(out: &mut [u8; 300]) -> usize {
    let k = module(b"kernel32.dll");
    let f = export(k, b"GetModuleFileNameA");
    if f == 0 { return 0; }
    let f: FnGetModuleFileNameA2 = core::mem::transmute(f);
    let n = f(0, out.as_mut_ptr(), 260) as usize;
    if n == 0 || n >= 260 { return 0; }
    let mut i = n; while i > 0 { i -= 1; if out[i] == b'\\' || out[i] == b'/' { return i + 1; } }
    0
}
type FnGetModuleFileNameA2 = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;

/// ini [Menu] PlaytestDebug (default 0), SnapshotKey (default 0x7b = F12; 0 = no key), OverlayKey (default F12, with Ctrl+Shift; 0 = no overlay key).
pub(crate) unsafe fn pt_init(want: bool, key: usize) -> bool {
    if !want { return false; }
    up_init();
    let k = module(b"kernel32.dll"); let gl = module(b"opengl32.dll");
    let e = |m: *const u8, n: &[u8]| export(m, n);
    let (cr, wr, rd, cl, mk, lt, sk, fs, mv, ff, fc, va, rp, rbuf, gi, uef) =
        (e(k, b"CreateFileA"), e(k, b"WriteFile"), e(k, b"ReadFile"), e(k, b"CloseHandle"), e(k, b"CreateDirectoryA"), e(k, b"GetLocalTime"),
         e(k, b"SetFilePointer"), e(k, b"GetFileSize"), e(k, b"MoveFileExA"), e(k, b"FindFirstFileA"), e(k, b"FindClose"),
         e(k, b"VirtualAlloc"), e(gl, b"glReadPixels"), e(gl, b"glReadBuffer"), e(gl, b"glGetIntegerv"), e(k, b"SetUnhandledExceptionFilter"));
    if [cr, wr, rd, cl, mk, lt, sk, fs, mv, ff, fc, va, rp, rbuf, gi, uef].iter().any(|&x| x == 0) { return false; }
    API = Some(Api { create: core::mem::transmute(cr), write: core::mem::transmute(wr), read: core::mem::transmute(rd), close: core::mem::transmute(cl),
        mkdir: core::mem::transmute(mk), ltime: core::mem::transmute(lt), seek: core::mem::transmute(sk), fsize: core::mem::transmute(fs),
        mv: core::mem::transmute(mv), find_first: core::mem::transmute(ff), find_close: core::mem::transmute(fc), valloc: core::mem::transmute(va),
        read_pixels: core::mem::transmute(rp), read_buf: core::mem::transmute(rbuf), get_i: core::mem::transmute(gi) });
    let mut gd = [0u8; 300];
    let n = gdir(&mut gd);
    if n == 0 { API = None; return false; }
    GAME_DIR = gd; GAME_DIRN = n;
    let mut d = [0u8; 300];
    d[..n].copy_from_slice(&gd[..n]);
    for (i, c) in b"Feedback\\\0".iter().enumerate() { d[n + i] = *c; }
    DIR = d; DIRN = n + 9;
    if let Some(a) = &API { (a.mkdir)(core::ptr::addr_of!(DIR) as *const u8, 0); }
    // build commit: BUILD.txt next to hitman.exe, first word + the rest of the first line
    let bp = path_in(&gd, n, b"BUILD.txt\0");
    let mut bf = [0u8; 90];
    let bn = read_file(&bp, &mut bf);
    let mut m = 0; while m < bn && bf[m] != b'\r' && bf[m] != b'\n' { m += 1; }
    if m == 0 { for (i, c) in b"unknown (no BUILD.txt)".iter().enumerate() { BUILD[i] = *c; } } else { BUILD[..m].copy_from_slice(&bf[..m]); }
    crc_init();
    // next snapshot number: after the highest NNN_*.json already there
    let mut next = 1usize;
    loop {
        let mut pat: Buf<24> = Buf::new();
        if next < 100 { pat.s(b"0"); } if next < 10 { pat.s(b"0"); } pat.int(next as i64); pat.s(b"_*.json");
        let p = feedback(&pat.b);
        let mut fd = [0u8; 400];
        if let Some(a) = &API {
            let h = (a.find_first)(p.as_ptr(), fd.as_mut_ptr());
            if h == -1 { break; }
            (a.find_close)(h);
        }
        next += 1;
        if next > 9999 { break; }
    }
    PT_N.store(next - 1, SeqCst); dbg(0, 0);
    PT_KEY.store(key, SeqCst); dbg(12, key as i32);
    let gpi = e(k, b"GetPrivateProfileIntA");
    if gpi != 0 {
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        PT_HUD.store((f(b"Menu\0".as_ptr(), b"SnapshotHud\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0) as usize, SeqCst);
    }
    // crashes: chain the unhandled-exception filter
    let set: FnSetUef = core::mem::transmute(uef);
    PREV_UEF = set(pt_uef as usize);
    PT_ON.store(1, SeqCst);
    true
}

// ---------------------------------------------------------------- script prints / engine log (ZSysCom::LogMessage)
// System.print (script) writes "[%5.2f] : text" through ZSysCom::LogMessage when sysinterface+0x398a is set (ScriptDebugPrint);
// the log goes to a "viewer" window (syscom+0x1F, once syscom+0x12 is 1) by WM_COPYDATA - tools/re/HEADLESS.md, as headless does.
// The gate also wants the float sysinterface+0xa75 (= the console variable ip_debug = the engine's debug KEYS) non-zero, which
// would switch those keys on (F12 kills the NPC at the crosshair...): so the two gates in system.dll (0xffa47de, 0xffa4993:
// `cmp [esi+0x38f1],0 ; jne pass` before the float test) are made unconditional (`jne` -> `jmp`), bytes checked first.
const NSCR: usize = 64;
static mut SCR: [Ev; NSCR] = [Ev { at: 0, gt: 0.0, kind: [0; 12], text: [0; 96] }; NSCR];
static SCR_N: AtomicUsize = AtomicUsize::new(0);
static LOG_HWND: AtomicUsize = AtomicUsize::new(0);
static LOG_STATE: AtomicUsize = AtomicUsize::new(0);        // 1 thread started, 2 gates patched + viewer set
/// For tests: [0] script / log lines captured, [1] log state, [2] debug view mask, [3] sysinterface+0xa75 bits, [4] script state
/// changes logged, [5] scene value changes logged, [6] debug menu open, [7] debug keys forced
#[no_mangle]
pub static mut c47menu_pt2: [i32; 8] = [0; 8];
unsafe fn dbg2(i: usize, v: i32) { (core::ptr::addr_of_mut!(c47menu_pt2) as *mut i32).add(i).write(v); }
unsafe fn dbg2_add(i: usize, v: i32) { let p = (core::ptr::addr_of_mut!(c47menu_pt2) as *mut i32).add(i); p.write(p.read() + v); }

fn contains(h: &[u8], n: &[u8]) -> bool { h.len() >= n.len() && (0..=h.len() - n.len()).any(|i| &h[i..i + n.len()] == n) }
fn last_seg(s: &[u8]) -> &[u8] {
    let n = cstr_len(s); let s = &s[..n];
    match s.iter().rposition(|&c| c == b'.') { Some(i) => &s[i + 1..], None => s }
}

unsafe fn pt_script(text: &[u8]) {
    let mut t = text;
    while let Some(&c) = t.last() { if c == b'\n' || c == b'\r' || c == 0 { t = &t[..t.len() - 1]; } else { break; } }
    if t.is_empty() { return; }
    lock();
    let i = SCR_N.fetch_add(1, SeqCst) % NSCR;
    let e = &mut (*core::ptr::addr_of_mut!(SCR))[i];
    e.at = now_ms(); e.gt = game_time(); e.kind = [0; 12]; e.text = [0; 96];
    for (j, &c) in t.iter().take(95).enumerate() { e.text[j] = c; }
    let mut b: Buf<512> = Buf::new();
    stamp(&mut b);
    b.s(b",\"e\":\"script\",\"d\":\""); b.esc(&t[..t.len().min(300)]); b.s(b"\"}\n");
    log_write(&b.b[..b.n]);
    unlock();
    dbg2_add(0, 1);
}

unsafe extern "system" fn log_proc(h: usize, msg: u32, wp: usize, lp: isize) -> isize {
    if msg == 0x004a && lp != 0 {                                    // WM_COPYDATA: dwData, cbData, lpData
        let (n, p) = (u32at(lp as usize + 4), u32at(lp as usize + 8));
        if n > 0 && n < 4096 && ok(p, n) { pt_script(core::slice::from_raw_parts(p as *const u8, n)); }
        return 1;
    }
    let u = module(b"user32.dll");
    let f: unsafe extern "system" fn(usize, u32, usize, isize) -> isize = core::mem::transmute(export(u, b"DefWindowProcA"));
    f(h, msg, wp, lp)
}
unsafe extern "system" fn log_thread(_: *mut u8) -> u32 {
    let u = module(b"user32.dll");
    let reg: unsafe extern "system" fn(*const u32) -> u16 = core::mem::transmute(export(u, b"RegisterClassA"));
    let create: unsafe extern "system" fn(u32, *const u8, *const u8, u32, i32, i32, i32, i32, isize, usize, usize, usize) -> usize = core::mem::transmute(export(u, b"CreateWindowExA"));
    let get: unsafe extern "system" fn(*mut u32, usize, u32, u32) -> i32 = core::mem::transmute(export(u, b"GetMessageA"));
    let disp: unsafe extern "system" fn(*const u32) -> isize = core::mem::transmute(export(u, b"DispatchMessageA"));
    let cls = b"C47DebugLog\0";
    let wc: [u32; 10] = [0, log_proc as usize as u32, 0, 0, 0, 0, 0, 0, 0, cls.as_ptr() as u32];
    reg(wc.as_ptr());
    let w = create(0, cls.as_ptr(), cls.as_ptr(), 0, 0, 0, 0, 0, -3, 0, 0, 0);     // HWND_MESSAGE
    if w == 0 { return 1; }
    LOG_HWND.store(w, SeqCst);
    let mut m = [0u32; 8];
    while get(m.as_mut_ptr(), 0, 0, 0) > 0 { disp(m.as_ptr()); }
    0
}
/// Worker, until true: start the listener window, patch the two gates, point the engine's log at the window.
unsafe fn pt_log_install() -> bool {
    let st = LOG_STATE.load(SeqCst);
    dbg2(1, st as i32 + 10 * (LOG_HWND.load(SeqCst) != 0) as i32);
    if st >= 2 { return true; }
    let k = module(b"kernel32.dll");
    if st == 0 {
        let ct: FnCreateThread = core::mem::transmute(export(k, b"CreateThread"));
        ct(core::ptr::null_mut(), 0, log_thread, core::ptr::null_mut(), 0, core::ptr::null_mut());
        LOG_STATE.store(1, SeqCst);
        return false;
    }
    let hw = LOG_HWND.load(SeqCst);
    let sys = module(b"system.dll") as usize;
    let nv = match &NAV { Some(n) => n, None => return false };
    let sc_var = export(module(b"globals.dll"), b"?g_pSysCom@@3PAVZSysCom@@A");
    if hw == 0 || sys == 0 || sc_var == 0 { dbg2(1, 100 + (hw != 0) as i32 + 2 * (sys != 0) as i32 + 4 * (sc_var != 0) as i32); return false; }
    let sc = u32at(sc_var); let si = u32at(nv.sysi_var);
    if !ok(sc, 0x30) || !ok(si, 0x3990) { dbg2(1, 200 + ok(sc, 0x30) as i32); return false; }
    for va in [0x0ffa_47deusize, 0x0ffa_4993] {
        let a = sys + (va - 0x0ffa_0000);
        let want = [0x84u8, 0xc9, 0x75, 0x17, 0xd9, 0x80, 0x75, 0x0a];
        if !ok(a - 2, 10) || (0..8).any(|i| *((a - 2 + i) as *const u8) != want[i]) { LOG_STATE.store(3, SeqCst); return true; }   // another build: leave it
    }
    for va in [0x0ffa_47deusize, 0x0ffa_4993] {
        let a = (sys + (va - 0x0ffa_0000)) as *mut u8;
        crate::vprot::write_nofault(a, &[0xeb]);
    }
    ((sc + 0x1f) as *mut u32).write_unaligned(hw as u32);
    *((sc + 0x12) as *mut u8) = 1;
    *((si + 0x398a) as *mut u8) = 1;
    LOG_STATE.store(2, SeqCst);
    dbg2(1, 2);
    true
}

// scene values (script variables of the level: alarm flags, counters...): changes into the log
const NSC: usize = 160;
static mut SC_NAME: [[u8; 32]; NSC] = [[0; 32]; NSC];
static mut SC_VAL: [u32; NSC] = [0; NSC];
static mut SC_KIND: [u32; NSC] = [0; NSC];
static mut SC_N: usize = 0;
unsafe fn scene_poll(nv: &Nav) {
    let mut cur_n = 0usize;
    let mut cn = [[0u8; 32]; NSC]; let mut cv = [0u32; NSC]; let mut ck = [0u32; NSC];
    scene_walk(nv, &mut |name, kind, v| {
        if cur_n < NSC { let k = name.len().min(31); cn[cur_n][..k].copy_from_slice(&name[..k]); cv[cur_n] = v; ck[cur_n] = kind; cur_n += 1; }
    });
    let mut emitted = 0;
    if !BASELINE {
        for i in 0..cur_n {
            let Some(j) = (0..SC_N).find(|&j| SC_NAME[j] == cn[i]) else {
                if emitted < 6 { scene_event(&cn[i], None, cv[i], ck[i]); emitted += 1; }
                continue;
            };
            if SC_VAL[j] != cv[i] && emitted < 6 { scene_event(&cn[i], Some(SC_VAL[j]), cv[i], ck[i]); emitted += 1; }
        }
    }
    SC_NAME = cn; SC_VAL = cv; SC_KIND = ck; SC_N = cur_n;
}
unsafe fn scene_event(name: &[u8; 32], old: Option<u32>, new: u32, kind: u32) {
    let mut b: Buf<96> = Buf::new();
    b.s(&name[..cstr_len(name)]); b.s(b": ");
    let put = |b: &mut Buf<96>, v: u32| if kind == 2 { b.f1(f32::from_bits(v)) } else { b.int(v as i32 as i64) };
    match old { Some(o) => { put(&mut b, o); b.s(b" > "); } None => b.s(b"new ") }
    put(&mut b, new);
    pt_event(b"scene", &b.b[..b.n]);
    dbg2_add(5, 1);
}

// ---------------------------------------------------------------- debug views menu (Ctrl+F11)
// The engine's debug views are keys that only work with ip_debug (sysinterface+0xa75) on (tools/CONSOLE.md). The menu sends
// the engine its key (WM_KEYDOWN / UP straight to the game's own window procedure, so no mod key sees it), with a075 on and the
// shift / ctrl state forced through system.dll's GetAsyncKeyState import. While any view is on, a075 stays on and the engine's
// debug keys (T, Y, F, Tab, F11, F12...) are swallowed after the mod's own handlers, so they never clash.
static DBG_MENU: AtomicUsize = AtomicUsize::new(0);
static DBG_MASK: AtomicUsize = AtomicUsize::new(0);
static FORCE_KEYS: AtomicUsize = AtomicUsize::new(0);          // bit 0 Shift, bit 1 Ctrl held for the engine
static mut REAL_ASYNC: usize = 0;
const VIEWS: [(&[u8], usize, u8); 8] = [(b"Wireframe (T)", 0x54, 0), (b"Draw through walls (Y)", 0x59, 0), (b"Sound audible ranges (Shift+F3)", 0x72, 1),
    (b"Pathfinding nodes (F11)", 0x7a, 0), (b"Door portals (Shift+F5)", 0x74, 1), (b"Camera positions (Shift+F7)", 0x76, 1),
    (b"Collision volume (Shift+F9)", 0x78, 1), (b"Light info (Shift+F6)", 0x75, 1)];

unsafe extern "system" fn async_key(vk: i32) -> i16 {
    let f = FORCE_KEYS.load(SeqCst);
    if (f & 1 != 0 && (vk == 0x10 || vk == 0xa0 || vk == 0xa1)) || (f & 2 != 0 && (vk == 0x11 || vk == 0xa2 || vk == 0xa3)) { return 0x8000u16 as i16; }
    let real: unsafe extern "system" fn(i32) -> i16 = core::mem::transmute(REAL_ASYNC);
    real(vk)
}
pub(crate) fn pt_async_is(v: usize) -> bool { v == async_key as usize }
/// Worker: system.dll's GetAsyncKeyState import -> async_key.
pub(crate) unsafe fn pt_async_install() -> bool {
    let sys = module(b"system.dll");
    if sys.is_null() { return false; }
    let slot = iat_slot(sys, b"user32.dll", b"GetAsyncKeyState");
    if slot == 0 { return false; }
    let p = slot as *mut usize;
    if p.read() == async_key as usize { return true; }
    REAL_ASYNC = p.read();
    crate::vprot::write_slot(p, async_key as usize)
}
pub(crate) unsafe fn ip_debug_var() -> usize {
    let nv = match &NAV { Some(n) => n, None => return 0 };
    let si = u32at(nv.sysi_var);
    if ok(si, 0xa80) { si + 0xa75 } else { 0 }
}
unsafe fn toggle_view(h: usize, i: usize) {
    let var = ip_debug_var();
    if var == 0 || i >= VIEWS.len() { return; }
    let (_, vk, mods) = VIEWS[i];
    (var as *mut f32).write_unaligned(1.0);
    FORCE_KEYS.store(if mods & 1 != 0 { 1 } else { 0 } | if mods & 2 != 0 { 2 } else { 0 }, SeqCst);
    let sc = match vk { 0x54 => 0x14u32, 0x59 => 0x15, 0x72 => 0x3d, 0x7a => 0x57, 0x74 => 0x3f, 0x76 => 0x41, 0x78 => 0x43, _ => 0x40 };
    if let Some(call) = CALL_PROC {
        call(OLD_PROC.load(SeqCst), h, 0x0100, vk, (1 | (sc << 16)) as isize);
        call(OLD_PROC.load(SeqCst), h, 0x0101, vk, (1 | (sc << 16) | (3 << 30)) as isize);
    }
    FORCE_KEYS.store(0, SeqCst);
    let m = DBG_MASK.load(SeqCst) ^ (1 << i);
    DBG_MASK.store(m, SeqCst);
    if m == 0 { (var as *mut f32).write_unaligned(0.0); }
    dbg2(2, m as i32); dbg2(3, (var as *const u32).read_unaligned() as i32); dbg2(7, 1);
    let mut b: Buf<96> = Buf::new(); b.s(VIEWS[i].0); b.s(if m & (1 << i) != 0 { b" on" } else { b" off" });
    pt_event(b"debugview", &b.b[..b.n]);
}
unsafe fn dbg_menu_msg(h: usize, msg: u32, wp: usize, lp: isize) -> bool {
    if msg != 0x0100 { return DBG_MENU.load(SeqCst) != 0 && (msg == 0x0101) && (wp == 0x1b || (wp >= 0x31 && wp <= 0x38)); }
    if lp & (1 << 30) != 0 { return DBG_MENU.load(SeqCst) != 0 && (wp == 0x1b || (wp >= 0x31 && wp <= 0x38)); }
    if wp == 0x7a && PT_CTRL.load(SeqCst) != 0 {                                      // Ctrl+F11
        let on = DBG_MENU.fetch_xor(1, SeqCst) ^ 1; dbg2(6, on as i32); return true;
    }
    if DBG_MENU.load(SeqCst) == 0 { return false; }
    if wp == 0x1b { DBG_MENU.store(0, SeqCst); dbg2(6, 0); return true; }
    if wp >= 0x31 && wp <= 0x38 { toggle_view(h, wp - 0x31); return true; }
    false
}
/// After every mod handler: with debug views on, the engine's debug-mode keys are not passed to the game.
pub(crate) unsafe fn pt_block(msg: u32, wp: usize) -> bool {
    if PT_ON.load(SeqCst) == 0 || DBG_MASK.load(SeqCst) == 0 { return false; }
    if !matches!(msg, 0x0100 | 0x0101 | 0x0104 | 0x0105) { return false; }
    matches!(wp, 0x46 | 0x48 | 0x49 | 0x4a | 0x4b | 0x4f | 0x54 | 0x59 | 0x30 | 0x09 | 0x70..=0x7b)
}

/// Worker tick (until true): the engine log capture and the GetAsyncKeyState override (system.dll is up by then).
// ---------------------------------------------------------------- the game's music moods (playtest 042, J26a)
// "There are times in the game where I just hear the main menu theme playing": every song change the engine asks of
// its music player ([sysi+0x38f5] -> +0x1c; vfunc 0x104(mood): 5 = Main2.sgt, the menu theme, in set 1 = the
// menus; HitmanDlc 0x0fd07950 registers each region's moods - China: 1 Stealth, 2 Fight, 3 Scary, 6 InsideHQ,
// 7 Movie1, 8 Movie2) goes into the session log as a "music" event with the level. The player exists only with
// Sound.dll (never in headless tests without sound): the worker retries until it is there.
static MUS_ORIG: AtomicUsize = AtomicUsize::new(0);
static MUS_SLOT: AtomicUsize = AtomicUsize::new(0);
static MUS_LAST: AtomicUsize = AtomicUsize::new(usize::MAX);
static MUS_N: AtomicUsize = AtomicUsize::new(0);              // tests: mood calls seen
unsafe extern "thiscall" fn mus_mood(this: usize, mood: u32) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, u32) -> usize = core::mem::transmute(MUS_ORIG.load(SeqCst));
    MUS_N.fetch_add(1, SeqCst);
    if MUS_LAST.swap(mood as usize, SeqCst) != mood as usize {
        let mut b: Buf<64> = Buf::new(); b.s(b"mood "); b.int(mood as i64);
        if mood == 5 { b.s(b" (Main2: the menu theme)"); }
        pt_event(b"music", &b.b[..b.n]);
    }
    orig(this, mood)
}
/// Worker: put the mood hook on the music player's vtable once the player exists (true = done or not wanted).
pub(crate) unsafe fn pt_music_install(vprot: FnVirtualProtect) -> bool {
    if PT_ON.load(SeqCst) == 0 || MUS_SLOT.load(SeqCst) != 0 { return true; }
    let Some(nv) = &NAV else { return false };
    let iat = rl(nv, SYS_IAT);
    if !ok(iat, 4) || !ok(u32at(iat), 4) { return false; }
    let si = u32at(u32at(iat));
    if !ok(si, 0x38fc) { return false; }
    let snd = u32at(si + 0x38f5);
    if !ok(snd, 0x20) { return false; }
    let mp = u32at(snd + 0x1c);
    if !ok(mp, 4) || !ok(u32at(mp), 0x108) { return false; }
    let slot = u32at(mp) + 0x104;
    let cur = u32at(slot);
    if cur == mus_mood as usize || !ok(cur, 1) { return false; }
    MUS_ORIG.store(cur, SeqCst);
    if !write(slot as *mut u8, &(mus_mood as usize as u32).to_le_bytes(), vprot, 0) { MUS_ORIG.store(0, SeqCst); return false; }
    MUS_SLOT.store(slot, SeqCst);
    true
}
/// Test export: music mood calls seen | the hook in << 31.
#[no_mangle]
pub extern "system" fn c47menu_pt_music() -> usize { MUS_N.load(SeqCst) & 0x7fff_ffff | ((MUS_SLOT.load(SeqCst) != 0) as usize) << 31 }

pub(crate) unsafe fn pt_late_install() -> bool {
    let a = pt_log_install(); let b = pt_async_install();
    a && b
}

// ---------------------------------------------------------------- focus diagnostics (playtest 010: alt-tab, no mouse)
// Feedback\focus_log.txt: one line per focus / window / display message the game window gets, with the state a failed
// alt-tab needs: the foreground window (ours?), the OS cursor (GetCursorInfo flags), the clip rectangle (GetClipCursor),
// the window's style and rectangle, the renderer's clip flag, whether a menu pointer / laptop / mission is up, and the
// input seen since the last activation. Only with PlaytestDebug on; ONE alt-tab by the owner shows the state.
static FL_MOUSE: AtomicUsize = AtomicUsize::new(0);                 // mouse messages since the last activation
static FL_CLICK: AtomicUsize = AtomicUsize::new(0);
static FL_KEYS: AtomicUsize = AtomicUsize::new(0);
static FL_LINES: AtomicUsize = AtomicUsize::new(0);
type FnFlFg = unsafe extern "system" fn() -> usize;
type FnFlPid = unsafe extern "system" fn(usize, *mut u32) -> u32;
type FnFlCursor = unsafe extern "system" fn(*mut u32) -> i32;
type FnFlRect = unsafe extern "system" fn(*mut i32) -> i32;
type FnFlWRect = unsafe extern "system" fn(usize, *mut i32) -> i32;
type FnFlLong = unsafe extern "system" fn(usize, i32) -> i32;
type FnFlMyPid = unsafe extern "system" fn() -> u32;

fn fl_name(msg: u32) -> &'static [u8] {
    match msg {
        0x0006 => b"WM_ACTIVATE", 0x001C => b"WM_ACTIVATEAPP", 0x0008 => b"WM_KILLFOCUS", 0x0007 => b"WM_SETFOCUS",
        0x0086 => b"WM_NCACTIVATE", 0x007E => b"WM_DISPLAYCHANGE", 0x0005 => b"WM_SIZE", 0x0047 => b"WM_WINDOWPOSCHANGED",
        0x0215 => b"WM_CAPTURECHANGED", 0x0112 => b"WM_SYSCOMMAND", 0x0104 => b"WM_SYSKEYDOWN", 0x0105 => b"WM_SYSKEYUP",
        0x0010 => b"WM_CLOSE", 0x0024 => b"WM_GETMINMAXINFO", 0x0002 => b"WM_DESTROY", 0x0201 => b"first WM_LBUTTONDOWN",
        0x0200 => b"first WM_MOUSEMOVE", _ => b"",
    }
}
/// Game thread, top of the window hook: log the message (and count the input that follows an activation).
pub(crate) unsafe fn pt_focus(h: usize, msg: u32, wp: usize, lp: isize) {
    if PT_ON.load(SeqCst) == 0 || API.is_none() || DIRN == 0 { return; }
    if msg == 0x0200 || msg == 0x0201 {
        FL_MOUSE.fetch_add(1, SeqCst);
        if msg == 0x0201 { FL_CLICK.fetch_add(1, SeqCst); }
        // only the first move / click after an activation (or after start) is a line of its own
        let first = if msg == 0x0200 { FL_MOUSE.load(SeqCst) == 1 } else { FL_CLICK.load(SeqCst) == 1 };
        if !first { return; }
    } else if msg == 0x0100 {
        if FL_KEYS.fetch_add(1, SeqCst) != 0 { return; }
    } else if msg == 0x0104 || msg == 0x0105 {
        // Alt+Tab, Alt+Esc, Alt+F4, the Windows key... every system key is logged (rare)
    } else if fl_name(msg).is_empty() { return; }
    if msg == 0x0006 || msg == 0x001C || msg == 0x0007 { FL_MOUSE.store(0, SeqCst); FL_CLICK.store(0, SeqCst); FL_KEYS.store(0, SeqCst); }
    let (u, k) = (module(b"user32.dll"), module(b"kernel32.dll"));
    let f = [export(u, b"GetForegroundWindow"), export(u, b"GetWindowThreadProcessId"), export(u, b"GetCursorInfo"),
             export(u, b"GetClipCursor"), export(u, b"GetWindowRect"), export(u, b"GetWindowLongA"), export(k, b"GetCurrentProcessId"),
             export(u, b"GetCapture"), export(u, b"GetFocus")];
    if f.iter().any(|&a| a == 0) { return; }
    let fg = core::mem::transmute::<usize, FnFlFg>(f[0])();
    let mut pid = 0u32; core::mem::transmute::<usize, FnFlPid>(f[1])(fg, &mut pid);
    let mine = pid == core::mem::transmute::<usize, FnFlMyPid>(f[6])();
    let mut ci = [0u32; 6]; ci[0] = 20;   // sizeof(CURSORINFO) on 32-bit = 20 (24 made it fail: 'HIDDEN handle=0' in playtest 013)
    // (the call sat inside the comment above from 3ba83a77 to a3-hunt 12-24: every focus_log line said cursor=HIDDEN handle=0)
    core::mem::transmute::<usize, FnFlCursor>(f[2])(ci.as_mut_ptr());
    let mut clip = [0i32; 4]; core::mem::transmute::<usize, FnFlRect>(f[3])(clip.as_mut_ptr());
    let mut wr = [0i32; 4]; core::mem::transmute::<usize, FnFlWRect>(f[4])(h, wr.as_mut_ptr());
    let style = core::mem::transmute::<usize, FnFlLong>(f[5])(h, -16) as u32;
    let exs = core::mem::transmute::<usize, FnFlLong>(f[5])(h, -20) as u32;
    let cap = core::mem::transmute::<usize, FnFlFg>(f[7])();
    let foc = core::mem::transmute::<usize, FnFlFg>(f[8])();
    // the renderer's clip flag: device (RenderOpenGL 0xfba7274 -> +0x74) byte +299 (c47gfx focus.rs notes)
    let mut rflag: i32 = -1;
    let rg = module(b"renderopengl.dll");
    if !rg.is_null() {
        let cell = rb(0x0fba_7274, 0x0fb7_0000, rg as usize);
        let top = u32at(cell);
        if ok(top, 0x78) { let dev = u32at(top + 0x74); if ok(dev, 0x130) { rflag = *((dev + 299) as *const u8) as i32; } }
    }
    let (menu, lap) = match &NAV { Some(nv) => (pointer(nv).is_some(), laptop_up()), None => (false, false) };
    let mut b: Buf<640> = Buf::new();
    let t = local_time();
    b.pad2(t[4]); b.s(b":"); b.pad2(t[5]); b.s(b":"); b.pad2(t[6]); b.s(b"."); b.int((t[7] / 100) as i64); b.int((t[7] / 10 % 10) as i64); b.int((t[7] % 10) as i64);
    b.s(b" "); let n = fl_name(msg);
    if n.is_empty() { b.s(b"msg 0x"); b.int(msg as i64); } else { b.s(n); }
    b.s(b" wp="); b.int(wp as i64); b.s(b" lp="); b.int(lp as i64);
    b.s(b" | fg_is_game="); b.s(if mine { b"yes" } else { b"NO" });
    b.s(b" focus="); b.s(if foc == h { b"game" } else if foc == 0 { b"none" } else { b"other" });
    b.s(b" capture="); b.s(if cap == h { b"game" } else if cap == 0 { b"none" } else { b"other" });
    b.s(b" cursor="); b.s(if ci[1] & 1 != 0 { b"shown" } else { b"HIDDEN" }); b.s(b" handle="); b.int(ci[2] as i64);
    b.s(b" at=("); b.int(ci[3] as i32 as i64); b.s(b","); b.int(ci[4] as i32 as i64); b.s(b")");
    b.s(b" clip=("); b.int(clip[0] as i64); b.s(b","); b.int(clip[1] as i64); b.s(b","); b.int(clip[2] as i64); b.s(b","); b.int(clip[3] as i64); b.s(b")");
    b.s(b" win=("); b.int(wr[0] as i64); b.s(b","); b.int(wr[1] as i64); b.s(b","); b.int(wr[2] as i64); b.s(b","); b.int(wr[3] as i64); b.s(b")");
    b.s(b" style="); b.int(style as i64); b.s(b" exstyle="); b.int(exs as i64);
    b.s(b" renderer_clip_flag="); b.int(rflag as i64);
    b.s(b" menu_pointer="); b.s(if menu { b"yes" } else { b"no" }); b.s(b" laptop="); b.s(if lap { b"yes" } else { b"no" });
    b.s(b" mouse_msgs_since_activation="); b.int(FL_MOUSE.load(SeqCst) as i64);
    b.s(b" clicks="); b.int(FL_CLICK.load(SeqCst) as i64);
    b.s(b" cui_frames="); b.int(CUI_FRAMES.load(SeqCst) as i64);
    b.s(b"\r\n");
    // append (open / seek end / write / close: a few lines per alt-tab)
    let a = match &API { Some(a) => a, None => return };
    let path = feedback(b"focus_log.txt\0");
    let hf = (a.create)(path.as_ptr(), 0x4000_0000, 1, 0, 4, 0x80, 0);
    if hf == -1 { return; }
    let mut hi = 0i32; (a.seek)(hf, 0, &mut hi, 2);
    let mut done = 0u32; (a.write)(hf, b.b.as_ptr(), b.n as u32, &mut done, 0);
    (a.close)(hf);
    FL_LINES.fetch_add(1, SeqCst);
}
/// Test export: focus log lines written.
#[no_mangle]
pub extern "system" fn c47menu_focus_log() -> usize { FL_LINES.load(SeqCst) }
