//! c47gfx: the game window stops grabbing Windows focus and the mouse; optionally it keeps running in the background.
//!
//! Playtest 004: "the game pulls focus back, you can't click your browser". What RenderOpenGL does (decompiled,
//! addresses at its preferred base 0x0fb70000):
//!   0xfb99b10 (mouse move)   while its clip flag (+299) is on, EVERY mouse move re-centres the real cursor with
//!                            SetCursorPos - also while another program is in front and the cursor merely crosses the
//!                            game window (it gets WM_MOUSEMOVE without focus), so the cursor is caught in the middle
//!                            of the game window;
//!   0xfb99de0 (activate)     SetFocus(window) + clip on (vfunc 0x58 -> 0xfb9b640 = ClipCursor(client rect));
//!   0xfb9b4f0 (button down)  SetCapture(window) (released at button up, 0xfb9b580);
//!   0xfb9bb.. (window setup) SetCursorPos(centre) + SetForegroundWindow(window) (start, every mode change);
//!   nothing releases the clip when the window is deactivated (0xfb9b640(0) only at shutdown, 0xfb988b0).
//! The test harness (tools/re/headless.py) has always stubbed exactly these imports; this is the player's version:
//! RenderOpenGL's (and RenderD3D's / Render3DFX's) import slots for SetForegroundWindow, SetFocus, SetCapture,
//! ClipCursor and SetCursorPos point at gates that call through only while a window of THIS process is the foreground
//! window (SetForegroundWindow also before the game was ever in front: the first start; ClipCursor(NULL) always). A
//! watcher thread releases the clip (ClipCursor(NULL)) the moment another program comes to the front, and posts key /
//! button releases for whatever was held, so nothing stays pressed.
//!
//! Input while unfocused: System.dll's message pump (0xffb5fd0 area: PeekMessageA NOREMOVE, then GetMessageA ->
//! TranslateMessage -> DispatchMessageA; the only pump, import slot 0xffd31f4) gets a GetMessageA wrapper: while the
//! game is not in front, key presses, characters, mouse moves, button presses and wheel turns become WM_NULL (key and
//! button RELEASES still pass). Windows sends mouse moves / wheel turns to the window under the cursor even when it
//! is inactive - stock that turned 47 or scrolled the item wheel while you used another program.
//!
//! RunInBackground: System.dll's frame function 0xffae110 runs a frame only while sysinterface+0x3991 (focus count)
//! is non-zero; otherwise it waits for a message (PeekMessageA / WaitMessage) and returns - the window keeps showing
//! the last frame. With RunInBackground=1 that wait (10 bytes at 0xffae130, `push 0` x4 + lea) becomes
//! `push ms; call [Sleep]; jmp 0xffae159` (the frame): the game keeps simulating and drawing while unfocused, at most
//! about BackgroundFps frames a second (Sleep(1000 / fps) per frame) so a game in the background doesn't eat a CPU
//! core and the GPU. The harness's own patch is the plain `jne` -> `jmp` at 0xffae12e (no sleep).
//!
//! Settings: c47gfx.ini next to the plugin, [Window] FocusFix=1, RunInBackground=1, BackgroundFps=30, ConsoleScale=0,
//! FullscreenFallback=0 (g_cds: 1 = borderless for this run when Windows refuses fullscreen),
//! ScreenSway=1, SwayStrength=50 (sway.rs) (missing = these).
//! Env (tests): C47GFX_ASSUME_FOCUS=1 (set by the harness for every test game: posted test input must reach a game on
//! the hidden desktop, which is never in front) = treat the game as always in front; C47GFX_FOCUS_FIX=0 = gates off
//! (calls still counted: the test's expected-FAIL run).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

type FnGetFg = unsafe extern "system" fn() -> usize;
type FnThreadPid = unsafe extern "system" fn(usize, *mut u32) -> u32;
type FnU32Arg = unsafe extern "system" fn(usize) -> usize;
type FnSetCursorPos = unsafe extern "system" fn(i32, i32) -> i32;
type FnGetMessageA = unsafe extern "system" fn(*mut u32, usize, u32, u32) -> i32;
type FnPostMessageA = unsafe extern "system" fn(usize, u32, usize, isize) -> i32;

static mut GET_FG: Option<FnGetFg> = None;
static mut THREAD_PID: Option<FnThreadPid> = None;
static mut CLIP_REAL: usize = 0;                      // user32 ClipCursor (the release; the harness no-ops it)
static mut POST: Option<FnPostMessageA> = None;
static mut MY_PID: u32 = 0;

pub(crate) static FIX: AtomicUsize = AtomicUsize::new(1);
pub(crate) static BG: AtomicUsize = AtomicUsize::new(1);
pub(crate) static BG_FPS: AtomicUsize = AtomicUsize::new(30);
static FORCE: AtomicUsize = AtomicUsize::new(0);       // 0 ask Windows, 1 in front, 2 behind (harness / test export)
static EVER_FG: AtomicUsize = AtomicUsize::new(0);
static WAS_FG: AtomicUsize = AtomicUsize::new(0);
static FSTATE: AtomicUsize = AtomicUsize::new(0);      // bits: 1 render gates, 2 message filter, 4 background patch

// gate counters, index: 0 SetForegroundWindow, 1 SetFocus, 2 SetCapture, 3 ClipCursor(rect), 4 SetCursorPos
static PASSED: [AtomicUsize; 5] = [AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0)];
static BLOCKED: [AtomicUsize; 5] = [AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0)];
static RELEASES: AtomicUsize = AtomicUsize::new(0);    // ClipCursor(NULL) on switching away
static DROPPED: AtomicUsize = AtomicUsize::new(0);     // input messages turned into WM_NULL
static UPS: AtomicUsize = AtomicUsize::new(0);         // key / button releases posted on switching away

static mut O_SFW: usize = 0;
static mut O_SF: usize = 0;
static mut O_SC: usize = 0;
static mut O_CC: usize = 0;
static mut O_SCP: usize = 0;
static mut O_GM: usize = 0;
static mut O_CDS: usize = 0;
// the clip the engine asked for (ClipCursor(rect) from its activation handler 0xfb9b640) and whether it still wants it:
// the watcher puts it back when the game comes to the front again (nothing else does; the clip was released on the way out)
static CLIP_WANT: AtomicUsize = AtomicUsize::new(0);
static CLIP_REAPPLIED: AtomicUsize = AtomicUsize::new(0);

// what the game was told is held (from the messages that reached it): vk -> lParam of its key-down (0 = up)
static mut KEYS: [u32; 256] = [0; 256];
static mut BTN: u32 = 0;                                // bits 1 left, 2 right, 4 middle, 8 x1, 16 x2
static mut BTN_LP: isize = 0;
static mut GAME_HWND: usize = 0;

/// Is a window of this process the foreground window?
pub(crate) unsafe fn in_front() -> bool {
    match FORCE.load(SeqCst) { 1 => return true, 2 => return false, _ => {} }
    let (Some(gf), Some(tp)) = (GET_FG, THREAD_PID) else { return true };
    let fg = gf();
    if fg == 0 { return false; }
    let mut pid = 0u32; tp(fg, &mut pid);
    pid == MY_PID
}

unsafe fn gate(i: usize, allowed: bool) -> bool {
    if FIX.load(SeqCst) == 0 || allowed { PASSED[i].fetch_add(1, SeqCst); true } else { BLOCKED[i].fetch_add(1, SeqCst); false }
}

unsafe extern "system" fn g_sfw(h: usize) -> usize {
    if gate(0, in_front() || EVER_FG.load(SeqCst) == 0) { (core::mem::transmute::<usize, FnU32Arg>(O_SFW))(h) } else { 0 }
}
unsafe extern "system" fn g_sf(h: usize) -> usize {
    if gate(1, in_front()) { (core::mem::transmute::<usize, FnU32Arg>(O_SF))(h) } else { 0 }
}
unsafe extern "system" fn g_sc(h: usize) -> usize {
    if gate(2, in_front()) { (core::mem::transmute::<usize, FnU32Arg>(O_SC))(h) } else { 0 }
}
unsafe extern "system" fn g_cc(r: usize) -> usize {
    if r == 0 { CLIP_WANT.store(0, SeqCst); return (core::mem::transmute::<usize, FnU32Arg>(O_CC))(0); }
    CLIP_WANT.store(1, SeqCst);                           // wanted, whether or not it is applied right now (not in front)
    if gate(3, in_front()) { (core::mem::transmute::<usize, FnU32Arg>(O_CC))(r) } else { 1 }
}
/// ChangeDisplaySettingsA gate: borderless mode never switches the display mode (borderless.rs).
/// A failed switch TO fullscreen is retried for up to ~3 s (owner, playtest 030: "Unable to switch to fullscreen"
/// at start, the second start worked; RenderOpenGL 0xfb720b0 throws after two immediate tries).
/// It came back in playtest 042 with the retries in, so (12-24): every switch is written to the start-up record
/// (startlog.rs): size, depth, Windows' answer (0 ok, -1 failed, -2 = BADMODE: no such mode), retries; a wrong size is
/// put right first (real_size below: a cause the retries can never cure); and [Window] FullscreenFallback=1 (default 0:
/// the owner has not decided) starts borderless for this run when the last retry failed too.
pub(crate) static CDS_RETRIES: AtomicUsize = AtomicUsize::new(0);
static FALLBACK: AtomicUsize = AtomicUsize::new(0);     // ini [Window] FullscreenFallback
static READY: AtomicUsize = AtomicUsize::new(0);        // the ini has been read (setup)
unsafe extern "system" fn g_cds(dm: usize, fl: u32) -> usize {
    if let Some(sleep) = crate::SLEEP {                   // gated before the ini was read (early): wait for DisplayMode
        let mut n = 0;
        while READY.load(SeqCst) == 0 && n < 3000 { sleep(1); n += 1; }
    }
    let wrong = if dm != 0 { real_size(dm) } else { None };
    if crate::borderless::skip_switch(dm) { return 0; }   // DISP_CHANGE_SUCCESSFUL
    let f = core::mem::transmute::<usize, unsafe extern "system" fn(usize, u32) -> usize>(O_CDS);
    let first = f(dm, fl);
    if dm == 0 { return first; }                          // back to the desktop's own mode
    let (mut r, mut n) = (first, 0);
    if fl & 4 != 0 {                                      // CDS_FULLSCREEN with a mode
        if let Some(sleep) = crate::SLEEP {
            while r != 0 && n < 12 { sleep(250); r = f(dm, fl); n += 1; CDS_RETRIES.fetch_add(1, SeqCst); }
        }
    }
    log_switch(dm, wrong, first as i32, r as i32, n);
    if r != 0 && fl & 4 != 0 && FALLBACK.load(SeqCst) != 0 { crate::borderless::start_for_this_run(); return 0; }
    r
}

/// The size the engine asks for can be the HUD's: RenderOpenGL's window setup (0xfb9b8d0) writes the real size to
/// sysinterface +0x19 / +0x1d and copies it to +0x21 / +0x25 (0xfb9ba29), then moves the window and reads +0x1d / +0x19
/// AGAIN (0xfb9bbb9) for the device's size (vfunc 0xa8 = 0xfb971e0: device +0x83 / +0x87), which is the mode asked for
/// (0xfb728f3). c47hud's thread looks every ~1 ms and, once +0x19 / +0x1d equal the copy, replaces them by its HUD layout
/// size (2560x1440 -> 853x480). If that lands while the window is being moved, Windows is asked for 853x480: BADMODE, "Unable
/// to switch to fullscreen", however often it is retried - and the next start is lucky again.
/// This runs on the engine's thread right after both reads: the copy is the real size, so the mode and the device get it.
/// The mode block is part of the device (+0x976). Returns the wrong size that was asked for.
unsafe fn real_size(dm: usize) -> Option<(i32, i32)> {
    let g = module(b"renderopengl.dll");
    if g == 0 || dm < 0x10976 { return None; }
    let p = u32at(rl(0x0fb9_f028, RGL_PREF, g));          // &g_pSysInterface (RenderOpenGL's import)
    if p < 0x0040_0000 || !ok(p, 4) { return None; }
    let si = u32at(p);
    let dev = dm - 0x976;
    if !ok(si, 0x29) || !ok(dev + 0x83, 8) || !ok(dm, 156) { return None; }
    let real = (i32at(si + 0x21), i32at(si + 0x25));
    let asked = (i32at(dm + 108), i32at(dm + 112));       // DEVMODEA dmPelsWidth, dmPelsHeight
    if env_is(b"C47GFX_SIZEFIX\0", b'0') { return None; }  // tests/mutate.py: the size is not put right
    if asked == real || real.0 < 320 || real.1 < 200 || real.0 > 16384 || real.1 > 16384 { return None; }
    if (i32at(dev + 0x83), i32at(dev + 0x87)) != asked { return None; }        // not the device this code knows
    put32(dev + 0x83, real.0); put32(dev + 0x87, real.1);
    put32(dm + 108, real.0); put32(dm + 112, real.1);
    Some(asked)
}

/// The start-up record's line for a mode switch; after a failure also the desktop's mode and whether Windows lists the size.
unsafe fn log_switch(dm: usize, wrong: Option<(i32, i32)>, first: i32, code: i32, retries: usize) {
    if !crate::startlog::on() { return; }
    let size = |l: &mut crate::startlog::Line, p: usize| {
        l.dec(u32at(p + 108)); l.s(b"x"); l.dec(u32at(p + 112)); l.s(b" "); l.dec(u32at(p + 104)); l.s(b" bpp ");
        l.dec(u32at(p + 120)); l.s(b" Hz");
    };
    let mut l = crate::startlog::Line::new(); crate::startlog::head(&mut l);
    l.s(b"display mode "); size(&mut l, dm);
    if u32at(dm + 40) & 0x40_0000 == 0 { l.s(b" (not asked for)"); }        // dmFields: DM_DISPLAYFREQUENCY
    l.s(b": code "); l.int(code); l.s(b" after "); l.dec(retries); l.s(b" retries");
    if first != 0 { l.s(b", first code "); l.int(first); }
    if let Some((w, h)) = wrong { l.s(b"; the game asked for "); l.int(w); l.s(b"x"); l.int(h); l.s(b" (HUD layout size), put right"); }
    crate::startlog::emit(&mut l);
    if code == 0 { return; }
    let Some(en) = crate::ENUM_DS else { return };
    let mut b = [0u8; 220];
    let read = |b: &mut [u8; 220], i: u32| { (b.as_mut_ptr().add(36) as *mut u16).write_unaligned(156); en(core::ptr::null(), i, b.as_mut_ptr()) != 0 };
    let mut l = crate::startlog::Line::new(); crate::startlog::head(&mut l);
    l.s(b"display mode failed: the desktop is at ");
    if read(&mut b, 0xffff_ffff) { size(&mut l, b.as_ptr() as usize); } else { l.s(b"(no answer)"); }
    let (mut i, mut listed) = (0u32, false);
    while i < 2000 && !listed && read(&mut b, i) {
        let p = b.as_ptr() as usize;
        listed = u32at(p + 108) == u32at(dm + 108) && u32at(p + 112) == u32at(dm + 112);
        i += 1;
    }
    l.s(if listed { b", Windows lists the size asked for" } else { b", Windows does NOT list the size asked for" });
    crate::startlog::emit(&mut l);
}

/// Worker, before any file is read: the mode switch gate goes in as soon as the renderer is there. The engine opens its
/// window ~100 ms after the plugins are loaded; reading the inis first (slow in a new folder) could miss the switch.
pub(crate) unsafe fn early() {
    let r = module(b"renderopengl.dll");
    if r != 0 { gate_slot(iat_slot(r, b"ChangeDisplaySettingsA"), core::ptr::addr_of_mut!(O_CDS), g_cds as usize); }
}
type FnClientToScreen = unsafe extern "system" fn(usize, *mut i32) -> i32;
type FnGetClientRect = unsafe extern "system" fn(usize, *mut i32) -> i32;
/// Back in front: ClipCursor(the game window's client rectangle in screen coordinates) again if the engine wants the
/// clip (what its own 0xfb9b640 does). Returns true if applied.
pub(crate) unsafe fn reclip() -> bool {
    if FIX.load(SeqCst) == 0 || CLIP_WANT.load(SeqCst) == 0 || CLIP_REAL == 0 { return false; }
    let u = module(b"user32.dll");
    let w = crate::game_window(u);
    let (gcr, cts) = (export(u, b"GetClientRect"), export(u, b"ClientToScreen"));
    if w == 0 || gcr == 0 || cts == 0 { return false; }
    let mut r = [0i32; 4];
    (core::mem::transmute::<usize, FnGetClientRect>(gcr))(w, r.as_mut_ptr());
    let ct = core::mem::transmute::<usize, FnClientToScreen>(cts);
    ct(w, r.as_mut_ptr()); ct(w, r.as_mut_ptr().add(2));
    if r[2] <= r[0] || r[3] <= r[1] { return false; }
    (core::mem::transmute::<usize, FnU32Arg>(CLIP_REAL))(r.as_ptr() as usize);
    CLIP_REAPPLIED.fetch_add(1, SeqCst);
    true
}
/// Test export: ClipCursor re-applied on regaining the front (count) | the engine wants a clip << 8.
#[no_mangle]
pub extern "system" fn c47gfx_clip_state() -> usize { CLIP_REAPPLIED.load(SeqCst) | CLIP_WANT.load(SeqCst) << 8 }
unsafe extern "system" fn g_scp(x: i32, y: i32) -> i32 {
    if gate(4, in_front()) { (core::mem::transmute::<usize, FnSetCursorPos>(O_SCP))(x, y) } else { 1 }
}

/// Input messages that must not reach the game while it is behind another program (releases are not in here).
fn is_press(m: u32) -> bool {
    matches!(m, 0x0100 | 0x0102 | 0x0104 | 0x0106                  // WM_(SYS)KEYDOWN, WM_(SYS)CHAR
        | 0x0200 | 0x0201 | 0x0203 | 0x0204 | 0x0206 | 0x0207 | 0x0209 // mouse move, button downs / double clicks
        | 0x020A | 0x020B | 0x020D | 0x020E)                         // wheel, X buttons, horizontal wheel
}

static mut O_DW: usize = 0;
static mut O_PQ: usize = 0;
unsafe extern "system" fn g_destroy(h: usize) -> i32 {
    let mark = 0usize;
    crate::startlog::note_call(b"DestroyWindow (System.dll), hwnd", h, core::ptr::addr_of!(mark) as usize);
    (core::mem::transmute::<usize, unsafe extern "system" fn(usize) -> i32>(O_DW))(h)
}
unsafe extern "system" fn g_postquit(code: i32) {
    let mark = 0usize;
    crate::startlog::note_call(b"PostQuitMessage (System.dll's WM_DESTROY or the quit command),", code as usize, core::ptr::addr_of!(mark) as usize);
    (core::mem::transmute::<usize, unsafe extern "system" fn(i32)>(O_PQ))(code)
}

unsafe extern "system" fn g_getmsg(m: *mut u32, h: usize, a: u32, b: u32) -> i32 {
    let r = (core::mem::transmute::<usize, FnGetMessageA>(O_GM))(m, h, a, b);
    // startup-death-1224: the start-up record names what ends the game through its own main loop
    if r == 0 { crate::startlog::note_msg(b"WM_QUIT taken from the queue by System.dll's pump, exit code", if m.is_null() { 0 } else { *m.add(2) as usize }); }
    if r <= 0 || m.is_null() { return r; }
    let msg = *m.add(1);
    if msg == 0x0010 { crate::startlog::note_msg(b"WM_CLOSE posted to the game window, hwnd", *m as usize); }
    if msg == 0x0112 && *m.add(2) & 0xfff0 == 0xf060 { crate::startlog::note_msg(b"WM_SYSCOMMAND SC_CLOSE posted (Alt+F4 / close box), hwnd", *m as usize); }
    if FIX.load(SeqCst) != 0 && is_press(msg) && !in_front() {
        *m.add(1) = 0;                                    // WM_NULL: dispatched to nobody's harm
        DROPPED.fetch_add(1, SeqCst);
        return r;
    }
    let (hw, wp, lp) = (*m as usize, *m.add(2) as usize, *m.add(3) as isize);
    match msg {
        0x0100 | 0x0104 => { KEYS[wp & 0xff] = (lp as u32) | 1; GAME_HWND = hw; }
        0x0101 | 0x0105 => { KEYS[wp & 0xff] = 0; }
        0x0201 | 0x0204 | 0x0207 | 0x020B => {
            BTN |= match msg { 0x0201 => 1, 0x0204 => 2, 0x0207 => 4, _ => if (wp >> 16) & 0xffff == 1 { 8 } else { 16 } };
            BTN_LP = lp; GAME_HWND = hw;
        }
        0x0202 => BTN &= !1, 0x0205 => BTN &= !2, 0x0208 => BTN &= !4,
        0x020C => BTN &= if (wp >> 16) & 0xffff == 1 { !8 } else { !16 },
        _ => {}
    }
    r
}

/// Switched away: free the cursor, and let go of everything the game thinks is held.
unsafe fn switched_away() {
    if FIX.load(SeqCst) == 0 { return; }
    if CLIP_REAL != 0 { (core::mem::transmute::<usize, FnU32Arg>(CLIP_REAL))(0); RELEASES.fetch_add(1, SeqCst); }
    let Some(post) = POST else { return };
    let hw = GAME_HWND;
    if hw == 0 { return; }
    for vk in 0..256usize {
        let lp = KEYS[vk];
        if lp == 0 { continue; }
        KEYS[vk] = 0;
        let up = (lp & 0x00ff_0000) | 0xC000_0001;           // same scan code, previous state down, transition up
        post(hw, 0x0101, vk, up as i32 as isize); UPS.fetch_add(1, SeqCst);
    }
    for (bit, msg, wp) in [(1u32, 0x0202u32, 0usize), (2, 0x0205, 0), (4, 0x0208, 0), (8, 0x020C, 1 << 16), (16, 0x020C, 2 << 16)] {
        if BTN & bit != 0 { BTN &= !bit; post(hw, msg, wp, BTN_LP); UPS.fetch_add(1, SeqCst); }
    }
}

/// The import slot of `func` (from user32.dll) in the module at `base`, or 0.
unsafe fn iat_slot(base: usize, func: &[u8]) -> usize {
    let b = base as *const u8;
    let pe = b.add(rd32(b.add(0x3C)) as usize);
    let imp = rd32(pe.add(0x80)) as usize;
    if imp == 0 { return 0; }
    let mut d = b.add(imp);
    while rd32(d.add(12)) != 0 {
        let dll = b.add(rd32(d.add(12)) as usize);
        let mut is_user = true;
        for (i, c) in b"user32.dll".iter().enumerate() { if (*dll.add(i)).to_ascii_lowercase() != *c { is_user = false; break; } }
        if is_user && *dll.add(10) == 0 {
            let names = rd32(d) as usize; let slots = rd32(d.add(16)) as usize;
            let mut i = 0usize;
            loop {
                let n = rd32(b.add(if names != 0 { names } else { slots } + 4 * i)) as usize;
                if n == 0 { break; }
                if n & 0x8000_0000 == 0 {
                    let s = b.add(n + 2);
                    let mut eq = true;
                    for (j, c) in func.iter().enumerate() { if *s.add(j) != *c { eq = false; break; } }
                    if eq && *s.add(func.len()) == 0 { return base + slots + 4 * i; }
                }
                i += 1;
            }
        }
        d = d.add(20);
    }
    0
}

/// Point an import slot at `new` (keeping what it held as the function to call through). True if it is ours.
unsafe fn gate_slot(slot: usize, keep: *mut usize, new: usize) -> bool {
    if slot == 0 { return false; }
    let cur = u32at(slot);
    if cur == new { return true; }
    if cur == 0 { return false; }
    *keep = cur;                                          // user32's function (or the test harness's stub)
    if VPROT.is_none() { return false; }
    crate::vprot::write_slot(slot as *mut usize, new)            // startup-death-1224: can't fault if the page is taken back (vprot.rs write_slot)
}

unsafe fn gate_render(base: usize) -> bool {
    let mut ok = true;
    ok &= gate_slot(iat_slot(base, b"SetForegroundWindow"), core::ptr::addr_of_mut!(O_SFW), g_sfw as usize);
    ok &= gate_slot(iat_slot(base, b"SetFocus"), core::ptr::addr_of_mut!(O_SF), g_sf as usize);
    ok &= gate_slot(iat_slot(base, b"SetCapture"), core::ptr::addr_of_mut!(O_SC), g_sc as usize);
    ok &= gate_slot(iat_slot(base, b"ClipCursor"), core::ptr::addr_of_mut!(O_CC), g_cc as usize);
    ok &= gate_slot(iat_slot(base, b"SetCursorPos"), core::ptr::addr_of_mut!(O_SCP), g_scp as usize);
    gate_slot(iat_slot(base, b"ChangeDisplaySettingsA"), core::ptr::addr_of_mut!(O_CDS), g_cds as usize);   // (borderless.rs; optional)
    ok
}

const SYS_PREF: usize = 0x0ffa_0000;
/// System.dll: the GetMessageA filter and (RunInBackground) the frame-while-unfocused patch. Bits 2, 4.
unsafe fn install_system(s: usize) -> usize {
    let mut bits = 0;
    if gate_slot(rl(0x0ffd_31f4, SYS_PREF, s), core::ptr::addr_of_mut!(O_GM), g_getmsg as usize) { bits |= 2; }
    // record only (pass-through): who destroys the game window and who posts WM_QUIT (startlog::note_call)
    gate_slot(iat_slot(s, b"DestroyWindow"), core::ptr::addr_of_mut!(O_DW), g_destroy as usize);
    gate_slot(iat_slot(s, b"PostQuitMessage"), core::ptr::addr_of_mut!(O_PQ), g_postquit as usize);
    if BG.load(SeqCst) != 0 {
        let fps = BG_FPS.load(SeqCst);
        let ms = if fps == 0 { 0 } else { (1000 / fps).min(127) } as u8;
        let sleep_slot = rl(0x0ffd_310c, SYS_PREF, s);    // System.dll's own Sleep import
        let mut new = [0x6au8, ms, 0xff, 0x15, 0, 0, 0, 0, 0xeb, 0x1f];   // push ms; call [Sleep]; jmp 0xffae159
        new[4..8].copy_from_slice(&le(sleep_slot));
        if patch(rl(0x0ffa_e130, SYS_PREF, s), &[0x6a, 0x00, 0x6a, 0x00, 0x6a, 0x00, 0x6a, 0x00, 0x8d, 0x45], &new) {
            bits |= 4;
        }
    }
    bits
}

/// A decimal environment variable (tests); None = unset or not a number.
unsafe fn env_num(name: &[u8]) -> Option<usize> {
    let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
    if ge == 0 { return None; }
    let mut b = [0u8; 8];
    let n = (core::mem::transmute::<usize, FnGetEnvA>(ge))(name.as_ptr(), b.as_mut_ptr(), 8) as usize;
    if n == 0 || n > 7 { return None; }
    let mut v = 0usize;
    for &c in &b[..n] { if !c.is_ascii_digit() { return None; } v = v * 10 + (c - b'0') as usize; }
    Some(v)
}

unsafe fn env_is(name: &[u8], val: u8) -> bool {
    let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
    let mut b = [0u8; 8];
    ge != 0 && (core::mem::transmute::<usize, FnGetEnvA>(ge))(name.as_ptr(), b.as_mut_ptr(), 8) > 0 && b[0] == val
}

/// Read the settings (c47gfx.ini [Window]) and resolve the user32 calls. Called by the worker before anything else.
pub(crate) unsafe fn setup(ini: *const u8) {
    if let Some(gp) = GPPI {                              // a missing file or key gives the default
        if *ini != 0 {
            FIX.store((gp(b"Window\0".as_ptr(), b"FocusFix\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
            BG.store((gp(b"Window\0".as_ptr(), b"RunInBackground\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
            BG_FPS.store(gp(b"Window\0".as_ptr(), b"BackgroundFps\0".as_ptr(), 30, ini) as usize, SeqCst);
            crate::borderless::MODE.store((gp(b"Window\0".as_ptr(), b"DisplayMode\0".as_ptr(), 0, ini) == 1) as usize, SeqCst);
            FALLBACK.store((gp(b"Window\0".as_ptr(), b"FullscreenFallback\0".as_ptr(), 0, ini) == 1) as usize, SeqCst);
            crate::sway::SWAY.store((gp(b"Window\0".as_ptr(), b"ScreenSway\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
            crate::sway::STRENGTH.store((gp(b"Window\0".as_ptr(), b"SwayStrength\0".as_ptr(), 50, ini) as usize).min(100), SeqCst);
            crate::cloud::PCT.store((gp(b"Render\0".as_ptr(), b"CloudSpeed\0".as_ptr(), 50, ini) as usize).min(100), SeqCst);
            CON_SCALE.store((gp(b"Window\0".as_ptr(), b"ConsoleScale\0".as_ptr(), 0, ini) as usize).min(8), SeqCst);
        }
    }
    READY.store(1, SeqCst);                               // g_cds may answer now
    if env_is(b"C47GFX_FOCUS_FIX\0", b'0') { FIX.store(0, SeqCst); }
    if let Some(v) = env_num(b"C47GFX_CLOUD_PCT\0") { crate::cloud::PCT.store(v.min(100), SeqCst); }  // test: CloudSpeed
    if env_is(b"C47GFX_SWAY\0", b'0') { crate::sway::SWAY.store(0, SeqCst); }       // test: ScreenSway=0
    if let Some(v) = env_num(b"C47GFX_SWAY_PCT\0") { crate::sway::STRENGTH.store(v.min(100), SeqCst); }  // test: SwayStrength
    if env_is(b"C47GFX_ASSUME_FOCUS\0", b'1') { FORCE.store(1, SeqCst); }
    let k = module(b"kernel32.dll");
    let ll = export(k, b"LoadLibraryA"); let gp = export(k, b"GetCurrentProcessId");
    if ll == 0 || gp == 0 { return; }
    let u = (core::mem::transmute::<usize, FnLoadLibraryA>(ll))(b"user32.dll\0".as_ptr());
    let (gf, tp, cc, pm) = (export(u, b"GetForegroundWindow"), export(u, b"GetWindowThreadProcessId"),
                            export(u, b"ClipCursor"), export(u, b"PostMessageA"));
    if gf == 0 || tp == 0 { return; }
    MY_PID = (core::mem::transmute::<usize, FnU32>(gp))();
    GET_FG = Some(core::mem::transmute(gf)); THREAD_PID = Some(core::mem::transmute(tp));
    CLIP_REAL = cc; if pm != 0 { POST = Some(core::mem::transmute(pm)); }
}

/// Watcher (own thread): gate every render DLL as it appears (again after a driver / size reload), hook System.dll
/// once, and notice switching away (10 ms).
pub(crate) unsafe extern "system" fn watcher(_: *mut u8) -> u32 {
    let sleep = SLEEP.unwrap();
    let mut sys_done = false; let mut sway_done = false;
    loop {
        if !sys_done { let s = module(b"system.dll"); if s != 0 { FSTATE.fetch_or(install_system(s), SeqCst); sys_done = true; crate::startlog::stage(b"system.dll patches done, focus state", Some(FSTATE.load(SeqCst))); } }
        for name in [&b"renderopengl.dll"[..], b"renderd3d.dll", b"render3dfx.dll"] {
            let r = module(name);
            if r != 0 && gate_render(r) { FSTATE.fetch_or(1, SeqCst); }
        }
        if CON_SCALE.load(SeqCst) != 1 { crate::post::want_hook(); }   // console text size: post.rs begin_view calls console_font
        if !sway_done { let d = module(b"hitmandlc.dlc"); if d != 0 { crate::sway::sway_install(d); crate::cloud::cloud_install(d); sway_done = true; } }
        crate::sway::sway_tick();
        crate::post::tick();                              // post-processing pass hook (post.rs)
        crate::pixfmt::tick();                            // better pixel format (pixfmt.rs)
        crate::texrep::tick();                            // texture replacement hook (texrep.rs)
        crate::glcount::tick();                           // GL call counting probe (glcount.rs)
        crate::rast::tick();                              // rasteriser lookup-array wrappers (rast.rs)
        if crate::post::c47gfx_post_count(1) > 0 { crate::startlog::stage_once(1, b"first frame (post pass ran)", None); }
        let front = in_front();
        if front { crate::startlog::stage_once(2, b"game window in front", None); }
        if front { EVER_FG.store(1, SeqCst); }
        let was = WAS_FG.swap(front as usize, SeqCst);
        if was == 1 && !front { switched_away(); }
        if was == 0 && front && EVER_FG.load(SeqCst) != 0 { reclip(); give_back_topmost(); }   // back in front: the clip the engine still wants
        if !front && EVER_FG.load(SeqCst) != 0 { keep_behind(); }                  // another program in front: not on top of it
        crate::borderless::tick();
        sleep(10);
    }
}

// ---------------------------------------------------------------- the window stays behind the program in front
// Playtest 013 ("Windows key / Alt-Tab: I can't regain control of my mouse"), Feedbackocus_log.txt: after every
// switch away the game window was activated again inside its own thread (c47menu focus_hold.rs) - Windows raises such a
// window to the top of the z-order - and it had WS_EX_TOPMOST again (the engine's fullscreen window style is
// WS_EX_TOPMOST, 0xfb9b8d0: SetWindowLongA(GWL_EXSTYLE, 8)). borderless.rs then took the topmost away with
// HWND_NOTOPMOST, which puts a window at the top of the non-topmost windows: either way the game covered its monitor
// above the program the player had switched to. While another program is in front, the watcher now keeps the game
// window non-topmost and BEHIND the foreground window (asynchronous SetWindowPos: the game thread may be busy); a
// stock fullscreen window gets its topmost back when the game is in front again.
static BEHIND: AtomicUsize = AtomicUsize::new(0);       // times the window was put back behind the program in front
static TOP_DROPPED: AtomicUsize = AtomicUsize::new(0);  // WS_EX_TOPMOST taken away while behind (given back on return)
static TOP_BACK: AtomicUsize = AtomicUsize::new(0);     // times it was given back
type FnGetWindow = unsafe extern "system" fn(usize, u32) -> usize;
type FnGetLong = unsafe extern "system" fn(usize, i32) -> i32;
type FnSetPos = unsafe extern "system" fn(usize, isize, i32, i32, i32, i32, u32) -> i32;
const SWP_KEEP: u32 = 0x1 | 0x2 | 0x10 | 0x200 | 0x4000;  // NOMOVE | NOSIZE | NOACTIVATE | NOOWNERZORDER | ASYNCWINDOWPOS

/// Is window `w` above window `fg` in the z-order (somewhere in front of it)?
unsafe fn above(gw: FnGetWindow, w: usize, fg: usize) -> bool {
    let mut h = gw(fg, 3);                                // GW_HWNDPREV
    let mut n = 0;
    while h != 0 && n < 4096 { if h == w { return true; } h = gw(h, 3); n += 1; }
    false
}

/// Watcher, while another program is in front: the game window is neither topmost nor above that program.
unsafe fn keep_behind() {
    if FIX.load(SeqCst) == 0 { return; }
    let Some(gf) = GET_FG else { return };
    let u = module(b"user32.dll");
    let (gw, gl, sp) = (export(u, b"GetWindow"), export(u, b"GetWindowLongA"), export(u, b"SetWindowPos"));
    let fg = gf();
    if gw == 0 || gl == 0 || sp == 0 { return; }
    let w = crate::game_window(u);
    if w == 0 || w == fg { return; }
    let getlong = core::mem::transmute::<usize, FnGetLong>(gl);
    let setpos = core::mem::transmute::<usize, FnSetPos>(sp);
    let top = getlong(w, -20) & 8 != 0;
    let up = fg != 0 && above(core::mem::transmute(gw), w, fg);
    if !top && !up { return; }
    if top { setpos(w, -2, 0, 0, 0, 0, SWP_KEEP); TOP_DROPPED.store(1, SeqCst); }   // HWND_NOTOPMOST first
    // then right behind the program in front (unless that one is topmost itself: then it is above us already)
    if fg != 0 && getlong(fg, -20) & 8 == 0 { setpos(w, fg as isize, 0, 0, 0, 0, SWP_KEEP); }
    BEHIND.fetch_add(1, SeqCst);
}

/// Watcher, the game is in front again: a stock fullscreen window that had WS_EX_TOPMOST gets it back.
unsafe fn give_back_topmost() {
    if TOP_DROPPED.swap(0, SeqCst) == 0 || crate::borderless::MODE.load(SeqCst) != 0 { return; }
    let u = module(b"user32.dll");
    let sp = export(u, b"SetWindowPos");
    let w = crate::game_window(u);
    if w == 0 || sp == 0 { return; }
    (core::mem::transmute::<usize, FnSetPos>(sp))(w, -1, 0, 0, 0, 0, SWP_KEEP);       // HWND_TOPMOST
    TOP_BACK.fetch_add(1, SeqCst);
}

/// Test export: times the window was put behind the program in front | topmost taken away (pending) << 16 |
/// topmost given back << 24.
#[no_mangle]
pub extern "system" fn c47gfx_zorder_state() -> usize {
    (BEHIND.load(SeqCst) & 0xffff) | (TOP_DROPPED.load(SeqCst) & 1) << 16 | (TOP_BACK.load(SeqCst) & 0xff) << 24
}

// ---------------------------------------------------------------- console text size (playtest 004: bigger at high res)
// The console (and the debug text overlay) is RenderOpenGL's own 5x6-pixel "MiniFont" (glyphs 0xfba64f4, one
// 128x256 texture), drawn in real screen pixels by 0xfb75300 (device vtable +0x54; overlay +0x4c = 0xfb74eb0) - a
// fixed size, tiny at 1440p. The device keeps the scale at +0xf3 (float, default 1.0, set in its constructor
// 0xfb954bd) and the glyph size at +0x123 / +0x127 (= 5 s / 6 s); its setter 0xfb97740 (vtable +0xbc, the console
// variable r_font_size) also frees the text grid at +0x5c, rebuilt at the next print (0xfb97640). Device =
// [[RenderOpenGL 0xfba7274] + 0x74]; real height = device +0x87. Once per device (a driver / size change makes a new
// one) the scale becomes the whole number max(1, height / 480) (ini [Window] ConsoleScale: 0 = that, 1 = stock, n = n).
// Only ever RAISED, from the render thread, by writing the three floats: a bigger glyph needs fewer grid cells than the
// existing grid holds, so no buffer changes size (making it smaller needs the setter on the game thread).
const RGL_PREF: usize = 0x0fb7_0000;
pub(crate) static CON_SCALE: AtomicUsize = AtomicUsize::new(0);   // ini ConsoleScale
static CON_DEV: AtomicUsize = AtomicUsize::new(0);
static CON_SET: AtomicUsize = AtomicUsize::new(0);                // test export: scale written (0 = none)
/// Render thread only (post.rs begin_view, top-level views): a size / driver change frees the old device, so the
/// watcher thread must not read or write it (the rast.rs crash, 2026-12-12).
pub(crate) unsafe fn console_font() {
    let g = module(b"renderopengl.dll");
    if g == 0 { return; }
    let cell = rl(0x0fba_7274, RGL_PREF, g);
    let top = u32at(cell);
    if !ok(top, 0x78) { return; }
    let dev = u32at(top + 0x74);
    if dev == CON_DEV.load(SeqCst) || !ok(dev, 0x130) { return; }
    let h = i32at(dev + 0x87);
    if h < 200 || h > 10000 { return; }                              // not set up yet
    CON_DEV.store(dev, SeqCst);
    let want = match CON_SCALE.load(SeqCst) { 0 => (h / 480).max(1), n => n as i32 };
    let cur = f32::from_bits(u32at(dev + 0xf3) as u32);
    if !(cur >= 1.0 && cur < 16.0) || want as f32 <= cur { return; }
    let s = want as f32;
    put32(dev + 0x123, (5.0 * s).to_bits() as i32); put32(dev + 0x127, (6.0 * s).to_bits() as i32);
    put32(dev + 0xf3, s.to_bits() as i32);
    CON_SET.store(want as usize, SeqCst);
}
/// Test export: console font scale written by c47gfx (0 = none) | device << 8 is not given (see CON_DEV).
#[no_mangle]
pub extern "system" fn c47gfx_console_scale() -> usize { CON_SET.load(SeqCst) }

/// Test export: bits 1 render gates in, 2 message filter in, 4 background patch in, 8 focus fix on, 16 assumed /
/// forced in front, 32 run in background on.
#[no_mangle]
pub extern "system" fn c47gfx_focus_state() -> usize {
    FSTATE.load(SeqCst) | (FIX.load(SeqCst) << 3) | if FORCE.load(SeqCst) == 1 { 16 } else { 0 } | (BG.load(SeqCst) << 5)
}
/// Test export: pretend the game is in front (1), behind (2), or ask Windows (0). Returns the previous value.
#[no_mangle]
pub extern "system" fn c47gfx_focus_force(v: usize) -> usize { FORCE.swap(v, SeqCst) }
/// Test export: counter `i`: 0..4 calls passed (SetForegroundWindow, SetFocus, SetCapture, ClipCursor(rect),
/// SetCursorPos), 5..9 the same blocked, 10 clip releases, 11 input messages dropped, 12 releases posted.
#[no_mangle]
pub extern "system" fn c47gfx_focus_count(i: usize) -> usize {
    match i { 0..=4 => PASSED[i].load(SeqCst), 5..=9 => BLOCKED[i - 5].load(SeqCst), 10 => RELEASES.load(SeqCst),
              11 => DROPPED.load(SeqCst), 12 => UPS.load(SeqCst), _ => 0 }
}
