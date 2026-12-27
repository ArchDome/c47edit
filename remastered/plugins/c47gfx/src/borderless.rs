//! c47gfx: BORDERLESS WINDOW display mode (owner, playtest 010: alt-tab never gave the mouse back in the stock exclusive
//! fullscreen mode; "proper borderless window support"). c47gfx.ini [Window] DisplayMode=0 (default: the game's own
//! mode, nothing here runs) or 1 = borderless window.
//!
//! Stock fullscreen (RenderOpenGL 0xfb9b8..): ChangeDisplaySettingsA(mode, CDS_FULLSCREEN) switches the monitor to the game's
//! resolution, then the window (a WS_POPUP, topmost) is moved to (0, 0, W, H). Alt-tab then changes display modes twice.
//! Borderless: the ChangeDisplaySettingsA(mode) call is answered DISP_CHANGE_SUCCESSFUL without doing anything (the desktop
//! keeps its resolution; the restore call with NULL still passes), and the watcher puts the window - still W x H, a
//! popup, so the engine's own client / clip / cursor maths (all ClientToScreen based) stay right - in the middle of the
//! monitor it is on, not topmost (so alt-tab and the taskbar behave like any window). When the monitor is bigger than
//! the window a black backdrop window (a STATIC "black rectangle", no input) covers the rest of the monitor behind it:
//! the 4:3 pillarbox. Wider-than-monitor windows stay at the monitor's top left.
//! Windowed (the engine's own `Window` line in Hitman.ini) is untouched: its window is not a popup.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static MODE: AtomicUsize = AtomicUsize::new(0);        // 1 = borderless
static SWITCHES_SKIPPED: AtomicUsize = AtomicUsize::new(0);
static PLACED: AtomicUsize = AtomicUsize::new(0);                 // times the window was moved into place
static BACKDROP: AtomicUsize = AtomicUsize::new(0);

type FnGetRect = unsafe extern "system" fn(usize, *mut i32) -> i32;
type FnMonFromWin = unsafe extern "system" fn(usize, u32) -> usize;
type FnMonInfo = unsafe extern "system" fn(usize, *mut u32) -> i32;
type FnSetPos = unsafe extern "system" fn(usize, isize, i32, i32, i32, i32, u32) -> i32;
type FnGetLong = unsafe extern "system" fn(usize, i32) -> i32;
type FnCreateWin = unsafe extern "system" fn(u32, *const u8, *const u8, u32, i32, i32, i32, i32, usize, usize, usize, usize) -> usize;

#[path = "winrect.rs"] mod winrect;                     // rect_for, pure (unit-tested: tools/tests/test_plugin_units.py)
pub(crate) use winrect::rect_for;

/// Gate for ChangeDisplaySettingsA: true = skip the switch (answer success).
pub(crate) fn skip_switch(devmode: usize) -> bool {
    if MODE.load(SeqCst) == 0 || devmode == 0 { return false; }
    SWITCHES_SKIPPED.fetch_add(1, SeqCst);
    true
}

/// The switch to fullscreen failed for good (focus.rs g_cds, [Window] FullscreenFallback=1): borderless for this run only -
/// the ini keeps DisplayMode=0, so the next start tries fullscreen again. The engine is told the switch worked; tick()
/// places the window from now on.
pub(crate) unsafe fn start_for_this_run() {
    MODE.store(1, SeqCst);
    SWITCHES_SKIPPED.fetch_add(1, SeqCst);
    crate::startlog::stage(b"fullscreen failed: borderless window for this run", None);
}

/// Watcher, every ~10 ms: keep the game window where borderless wants it.
pub(crate) unsafe fn tick() {
    if MODE.load(SeqCst) == 0 { return; }
    let u = module(b"user32.dll");
    let w = crate::game_window(u);
    if w == 0 { return; }
    let (gwr, mfw, gmi, sp, gl) = (export(u, b"GetWindowRect"), export(u, b"MonitorFromWindow"), export(u, b"GetMonitorInfoA"),
                                   export(u, b"SetWindowPos"), export(u, b"GetWindowLongA"));
    if gwr == 0 || mfw == 0 || gmi == 0 || sp == 0 || gl == 0 { return; }
    // only the popup the fullscreen path makes (WS_POPUP, no caption): a windowed game is left alone
    let getlong = core::mem::transmute::<usize, FnGetLong>(gl);
    let style = getlong(w, -16) as u32;
    if style & 0x8000_0000 == 0 || style & 0x00c0_0000 != 0 { return; }
    // minimised (WS_MINIMIZE): its rectangle is the ~160x28 icon at -32000, which would read as "smaller than the
    // monitor" - the icon moved to the centre and the full-monitor black backdrop shown over the desktop (a3-hunt 12-24)
    if style & 0x2000_0000 != 0 { backdrop(u, [0; 4], w, false); return; }
    let mut r = [0i32; 4];
    (core::mem::transmute::<usize, FnGetRect>(gwr))(w, r.as_mut_ptr());
    let (ww, wh) = (r[2] - r[0], r[3] - r[1]);
    if ww <= 0 || wh <= 0 { return; }
    let mon = (core::mem::transmute::<usize, FnMonFromWin>(mfw))(w, 2);
    let mut mi = [0u32; 10]; mi[0] = 40;
    if mon == 0 || (core::mem::transmute::<usize, FnMonInfo>(gmi))(mon, mi.as_mut_ptr()) == 0 { return; }
    let m = [mi[1] as i32, mi[2] as i32, mi[3] as i32, mi[4] as i32];
    let want = rect_for(m, ww, wh);
    // playtest 013: HWND_NOTOPMOST puts the window at the top of the non-topmost ones - above the program the player
    // switched to. While another program is in front the topmost / z-order is focus.rs keep_behind's job; here only
    // the position (SWP_NOZORDER).
    let front = crate::focus::in_front();
    if want != r || (front && getlong(w, -20) & 0x8 != 0) {
        // in front: HWND_NOTOPMOST (-2), SWP_NOSIZE | SWP_NOACTIVATE; behind: also SWP_NOZORDER
        let (after, fl) = if front { (-2, 0x1 | 0x10) } else { (0, 0x1 | 0x10 | 0x4) };
        (core::mem::transmute::<usize, FnSetPos>(sp))(w, after, want[0], want[1], 0, 0, fl);
        PLACED.fetch_add(1, SeqCst);
    }
    backdrop(u, m, w, ww < m[2] - m[0] || wh < m[3] - m[1]);
}

/// The backdrop's own thread: it owns the window, so it must pump its messages (paint, system broadcasts) - a window
/// of the 10 ms watcher thread would never repaint and could stall broadcasts.
unsafe extern "system" fn backdrop_thread(_: *mut u8) -> u32 {
    let u = module(b"user32.dll");
    let (cw, gm, dm) = (export(u, b"CreateWindowExA"), export(u, b"GetMessageA"), export(u, b"DispatchMessageA"));
    if cw == 0 || gm == 0 || dm == 0 { return 0; }
    // WS_POPUP | SS_BLACKRECT (4), hidden until placed; WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW (kept out of alt-tab)
    let b = (core::mem::transmute::<usize, FnCreateWin>(cw))(0x0800_0080, b"STATIC\0".as_ptr(), b"\0".as_ptr(), 0x8000_0004,
                                                             0, 0, 1, 1, 0, 0, 0, 0);
    BACKDROP.store(b, SeqCst);
    if b == 0 { return 0; }
    let mut msg = [0u32; 8];
    while (core::mem::transmute::<usize, unsafe extern "system" fn(*mut u32, usize, u32, u32) -> i32>(gm))(msg.as_mut_ptr(), 0, 0, 0) > 0 {
        (core::mem::transmute::<usize, unsafe extern "system" fn(*const u32) -> isize>(dm))(msg.as_ptr());
    }
    0
}
static BD_STARTED: AtomicUsize = AtomicUsize::new(0);

/// The black pillarbox behind the game window (created once, on its own thread; moved over the monitor; hidden when not needed).
unsafe fn backdrop(u: usize, m: [i32; 4], game: usize, need: bool) {
    let sp = export(u, b"SetWindowPos");
    let b = BACKDROP.load(SeqCst);
    if !need {
        // SWP_HIDEWINDOW | NOMOVE | NOSIZE | NOZORDER | NOACTIVATE
        if b != 0 && sp != 0 { (core::mem::transmute::<usize, FnSetPos>(sp))(b, 0, 0, 0, 0, 0, 0x80 | 0x1 | 0x2 | 0x4 | 0x10); }
        return;
    }
    if b == 0 {
        if BD_STARTED.swap(1, SeqCst) == 0 {
            let ct = export(module(b"kernel32.dll"), b"CreateThread");
            if ct != 0 {
                let ct: FnCreateThread = core::mem::transmute(ct);
                ct(core::ptr::null_mut(), 0, backdrop_thread, core::ptr::null_mut(), 0, core::ptr::null_mut());
            }
        }
        return;                                           // placed on a later tick, once its thread made the window
    }
    if sp != 0 {
        // behind the game window: SetWindowPos(backdrop, game, monitor rect, NOACTIVATE | SHOWWINDOW)
        (core::mem::transmute::<usize, FnSetPos>(sp))(b, game as isize, m[0], m[1], m[2] - m[0], m[3] - m[1], 0x10 | 0x40);
    }
}

/// Test export: the centred rectangle for a monitor (mw x mh at 0, 0) and a window (w x h): x | y << 16 (each 16 bits).
#[no_mangle]
pub extern "system" fn c47gfx_bl_rect(mw: i32, mh: i32, w: i32, h: i32) -> usize {
    let r = rect_for([0, 0, mw, mh], w, h);
    (r[0] as u16 as usize) | (r[1] as u16 as usize) << 16
}
/// Test export: borderless on (bit 0) | display-mode switches skipped << 8 | window placements << 16 | backdrop up << 24.
#[no_mangle]
pub extern "system" fn c47gfx_bl_state() -> usize {
    MODE.load(SeqCst) | (SWITCHES_SKIPPED.load(SeqCst) & 0xff) << 8 | (PLACED.load(SeqCst) & 0xff) << 16
        | ((BACKDROP.load(SeqCst) != 0) as usize) << 24
}
