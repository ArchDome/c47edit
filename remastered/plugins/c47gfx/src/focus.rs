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
    if r == 0 { return (core::mem::transmute::<usize, FnU32Arg>(O_CC))(0); }
    if gate(3, in_front()) { (core::mem::transmute::<usize, FnU32Arg>(O_CC))(r) } else { 1 }
}
unsafe extern "system" fn g_scp(x: i32, y: i32) -> i32 {
    if gate(4, in_front()) { (core::mem::transmute::<usize, FnSetCursorPos>(O_SCP))(x, y) } else { 1 }
}

/// Input messages that must not reach the game while it is behind another program (releases are not in here).
fn is_press(m: u32) -> bool {
    matches!(m, 0x0100 | 0x0102 | 0x0104 | 0x0106                  // WM_(SYS)KEYDOWN, WM_(SYS)CHAR
        | 0x0200 | 0x0201 | 0x0203 | 0x0204 | 0x0206 | 0x0207 | 0x0209 // mouse move, button downs / double clicks
        | 0x020A | 0x020B | 0x020D | 0x020E)                         // wheel, X buttons, horizontal wheel
}

unsafe extern "system" fn g_getmsg(m: *mut u32, h: usize, a: u32, b: u32) -> i32 {
    let r = (core::mem::transmute::<usize, FnGetMessageA>(O_GM))(m, h, a, b);
    if r <= 0 || m.is_null() { return r; }
    let msg = *m.add(1);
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
    let mut old = 0u32;
    let vp = VPROT.unwrap();
    if vp(slot as *mut u8, 4, 0x04, &mut old) == 0 { return false; }
    (slot as *mut u32).write_unaligned(new as u32);
    vp(slot as *mut u8, 4, old, &mut old);
    true
}

unsafe fn gate_render(base: usize) -> bool {
    let mut ok = true;
    ok &= gate_slot(iat_slot(base, b"SetForegroundWindow"), core::ptr::addr_of_mut!(O_SFW), g_sfw as usize);
    ok &= gate_slot(iat_slot(base, b"SetFocus"), core::ptr::addr_of_mut!(O_SF), g_sf as usize);
    ok &= gate_slot(iat_slot(base, b"SetCapture"), core::ptr::addr_of_mut!(O_SC), g_sc as usize);
    ok &= gate_slot(iat_slot(base, b"ClipCursor"), core::ptr::addr_of_mut!(O_CC), g_cc as usize);
    ok &= gate_slot(iat_slot(base, b"SetCursorPos"), core::ptr::addr_of_mut!(O_SCP), g_scp as usize);
    ok
}

const SYS_PREF: usize = 0x0ffa_0000;
/// System.dll: the GetMessageA filter and (RunInBackground) the frame-while-unfocused patch. Bits 2, 4.
unsafe fn install_system(s: usize) -> usize {
    let mut bits = 0;
    if gate_slot(rl(0x0ffd_31f4, SYS_PREF, s), core::ptr::addr_of_mut!(O_GM), g_getmsg as usize) { bits |= 2; }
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
            crate::sway::SWAY.store((gp(b"Window\0".as_ptr(), b"ScreenSway\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
            crate::sway::STRENGTH.store((gp(b"Window\0".as_ptr(), b"SwayStrength\0".as_ptr(), 50, ini) as usize).min(100), SeqCst);
            CON_SCALE.store((gp(b"Window\0".as_ptr(), b"ConsoleScale\0".as_ptr(), 0, ini) as usize).min(8), SeqCst);
        }
    }
    if env_is(b"C47GFX_FOCUS_FIX\0", b'0') { FIX.store(0, SeqCst); }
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
        if !sys_done { let s = module(b"system.dll"); if s != 0 { FSTATE.fetch_or(install_system(s), SeqCst); sys_done = true; } }
        for name in [&b"renderopengl.dll"[..], b"renderd3d.dll", b"render3dfx.dll"] {
            let r = module(name);
            if r != 0 && gate_render(r) { FSTATE.fetch_or(1, SeqCst); }
        }
        console_font();
        if !sway_done { let d = module(b"hitmandlc.dlc"); if d != 0 { crate::sway::sway_install(d); sway_done = true; } }
        crate::sway::sway_tick();
        crate::post::tick();                              // post-processing pass hook (post.rs)
        crate::pixfmt::tick();                            // better pixel format (pixfmt.rs)
        crate::texrep::tick();                            // texture replacement hook (texrep.rs)
        crate::glcount::tick();                           // GL call counting probe (glcount.rs)
        let front = in_front();
        if front { EVER_FG.store(1, SeqCst); }
        if WAS_FG.swap(front as usize, SeqCst) == 1 && !front { switched_away(); }
        sleep(10);
    }
}

// ---------------------------------------------------------------- console text size (playtest 004: bigger at high res)
// The console (and the debug text overlay) is RenderOpenGL's own 5x6-pixel "MiniFont" (glyphs 0xfba64f4, one
// 128x256 texture), drawn in real screen pixels by 0xfb75300 (device vtable +0x54; overlay +0x4c = 0xfb74eb0) - a
// fixed size, tiny at 1440p. The device keeps the scale at +0xf3 (float, default 1.0, set in its constructor
// 0xfb954bd) and the glyph size at +0x123 / +0x127 (= 5 s / 6 s); its setter 0xfb97740 (vtable +0xbc, the console
// variable r_font_size) also frees the text grid at +0x5c, rebuilt at the next print (0xfb97640). Device =
// [[RenderOpenGL 0xfba7274] + 0x74]; real height = device +0x87. Once per device (a driver / size change makes a new
// one) the scale becomes the whole number max(1, height / 480) (ini [Window] ConsoleScale: 0 = that, 1 = stock, n = n).
// Only ever RAISED, from this thread, by writing the three floats: a bigger glyph needs fewer grid cells than the
// existing grid holds, so no buffer changes size (making it smaller needs the setter on the game thread).
const RGL_PREF: usize = 0x0fb7_0000;
pub(crate) static CON_SCALE: AtomicUsize = AtomicUsize::new(0);   // ini ConsoleScale
static CON_DEV: AtomicUsize = AtomicUsize::new(0);
static CON_SET: AtomicUsize = AtomicUsize::new(0);                // test export: scale written (0 = none)
unsafe fn console_font() {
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
