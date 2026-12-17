//! c47menu: LaptopKeys - the laptop's per-frame stub and 'laptop is up' (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

/// Laptop stub (data block d = [last tick, power requested, &GetTickCount]):
///   push esi ; mov esi,ecx
///   mov eax,[SYS_IAT] ; mov eax,[eax] ; mov ecx,[eax+0x59] ; mov eax,[ecx] ; call [eax+0x120]  ; scene count
///   cmp eax,1 ; jle skip                                                     ; main menu: leave it alone
///   call [d+8] ; mov [d],eax                                                 ; laptop active now
///   cmp dword [d+4],0 ; je skip ; mov dword [d+4],0
///   mov ecx,[esi+0x16] ; mov eax,[ecx] ; push "StateExit" ; call [eax+0x49c] ; = the power button
/// skip: mov eax,[esi+0x3e] ; jmp LAP_FUNC+6
pub(crate) unsafe fn build_laptop(mem: *mut u8, dlc: usize) -> usize {
    let r = |va: usize| rb(va, PREF_BASE, dlc);
    let d = mem as usize;
    let code_at = d + 16;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x56, 0x8b, 0xf1]);
    c.put(&[0xa1]); c.u32(r(SYS_IAT));
    c.put(&[0x8b, 0x00, 0x8b, 0x48, 0x59, 0x8b, 0x01, 0xff, 0x90, 0x20, 0x01, 0x00, 0x00]);
    c.put(&[0x83, 0xf8, 0x01, 0x7e, 0x00]); let j1 = c.n;
    c.put(&[0xff, 0x15]); c.u32(d + 8);
    c.put(&[0xa3]); c.u32(d);
    c.put(&[0x83, 0x3d]); c.u32(d + 4); c.put(&[0x00]);
    c.put(&[0x74, 0x00]); let j2 = c.n;
    c.put(&[0xc7, 0x05]); c.u32(d + 4); c.u32(0);
    c.put(&[0x8b, 0x4e, 0x16, 0x8b, 0x01, 0x68]); c.u32(r(STATE_EXIT));
    c.put(&[0xff, 0x90, 0x9c, 0x04, 0x00, 0x00]);
    c.b[j1 - 1] = (c.n - j1) as u8; c.b[j2 - 1] = (c.n - j2) as u8;
    c.put(&[0x8b, 0x46, 0x3e, 0xe9]);
    let at = code_at + c.n; c.u32(0);
    let v = (r(LAP_FUNC) + 6) as i32 - (at + 4) as i32;
    c.b[c.n - 4..c.n].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(16 + i) = c.b[i]; }
    code_at
}

// ---------------------------------------------------------------- window hook (keys reach the game as messages)
pub(crate) static OLD_PROC: AtomicIsize = AtomicIsize::new(0);
pub(crate) static FOUND: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut CALL_PROC: Option<FnCallWindowProcA> = None;
pub(crate) static mut FIND_PID: u32 = 0;
pub(crate) static mut FIND_TP: Option<FnGetWindowThreadProcessId> = None;
pub(crate) static mut FIND_CN: Option<FnGetClassNameA> = None;

pub(crate) unsafe extern "system" fn find_cb(h: usize, _: isize) -> i32 {
    let mut pid = 0u32;
    (FIND_TP.unwrap())(h, &mut pid);
    if pid != FIND_PID { return 1; }
    let mut cls = [0u8; 64];
    (FIND_CN.unwrap())(h, cls.as_mut_ptr(), 64);
    if cls.starts_with(b"ZSystemClass") { FOUND.store(h, SeqCst); return 0; }
    1
}

pub(crate) unsafe fn laptop_up() -> bool {
    if DATA.is_null() { return false; }
    let t = match TICKS { Some(f) => f(), None => return false };
    let last = *DATA;
    last != 0 && t.wrapping_sub(last) < ACTIVE_MS
}
/// Test export: the laptop is up (1) | its map page is up << 1.
#[no_mangle]
pub extern "system" fn c47menu_laptop_up() -> usize { unsafe { laptop_up() as usize | (map_up() as usize) << 1 } }

// ---------------------------------------------------------------- laptop buttons: Backspace / Esc click the real ones
// The stock laptop back key (Esc, handled at 0xfd229c0) calls the state's [vtable+0xc0] directly: no click sound.
// The on-screen buttons (StateBackgroundBase/ButtonBack, StateMain/ButtonPower) play their click sounds, so the
// keys put the menu cursor on the button and click it (window centre, like QuickRestart's OK in restart.rs).
// Both are plain functions so the controller action layer can call them too (game thread: the window hook).
pub(crate) static LAP_CLK_STATE: AtomicUsize = AtomicUsize::new(0);   // 0 idle, 1 button down due, 2 button up due
pub(crate) static LAP_CLK_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static LAP_CLK_HWND: AtomicUsize = AtomicUsize::new(0);
pub(crate) static LAP_CLICKS: AtomicUsize = AtomicUsize::new(0);    // finished clicks: back (low 16 bits), power (high)
pub(crate) static LAP_CLK_POWER: AtomicUsize = AtomicUsize::new(0);
/// For tests: clicks the laptop keys made on the real buttons (back count | power count << 16).
#[no_mangle]
pub extern "system" fn c47menu_lap() -> usize { LAP_CLICKS.load(SeqCst) }

/// Put the cursor on the shown button `name` and queue its click (worker: lap_tick). false = no such button.
pub(crate) unsafe fn lap_click_start(h: usize, name: &[u8]) -> bool {
    if LAP_CLK_STATE.load(SeqCst) != 0 { return true; }                // one click at a time
    let t = match TICKS { Some(t) => t, None => return false };
    let (b, px, py, root) = match &NAV {
        Some(nv) => match (button_named(nv, name), pointer(nv)) {
            (Some(b), Some((_, px, py, root))) => (b, px, py, root),
            _ => return false,
        },
        None => return false,
    };
    if let Some(nvm) = &mut NAV {
        let (ox, oy, _) = ancestry(nvm, b);
        let (bx, by) = (f32at(b + 8) + ox + f32at(b + 0x20), f32at(b + 0xc) + oy + f32at(b + 0x24));
        put_cursor(nvm, root, px, py, bx, by); nvm.valid = false;
    }
    LAP_CLK_HWND.store(h, SeqCst);
    LAP_CLK_POWER.store((name == b"ButtonPower") as usize, SeqCst);
    LAP_CLK_AT.store(t().wrapping_add(30) as usize, SeqCst);
    LAP_CLK_STATE.store(1, SeqCst);
    true
}

/// Worker side (every ~10 ms): button down, then up 30 ms later.
pub(crate) unsafe fn lap_tick(now: u32) {
    let st = LAP_CLK_STATE.load(SeqCst);
    if st == 0 || now.wrapping_sub(LAP_CLK_AT.load(SeqCst) as u32) >= 0x8000_0000 { return; }
    let nv = match &NAV { Some(n) => n, None => { LAP_CLK_STATE.store(0, SeqCst); return } };
    let h = LAP_CLK_HWND.load(SeqCst);
    let c = click_lparam(nv, h, 0.0, 0.0);
    if st == 1 {
        crate::load_lock::lk_post(h, 0x0201, 1, c);
        LAP_CLK_AT.store(now.wrapping_add(30) as usize, SeqCst);
        LAP_CLK_STATE.store(2, SeqCst);
    } else {
        crate::load_lock::lk_post(h, 0x0202, 0, c);
        LAP_CLICKS.fetch_add(if LAP_CLK_POWER.load(SeqCst) != 0 { 1 << 16 } else { 1 }, SeqCst);
        LAP_CLK_STATE.store(0, SeqCst);
    }
}

/// input.rs hook (first in do_action): the laptop's share of the actions. Back = click ButtonBack (without one: not
/// handled, input.rs sends the game's Esc), Menu = click ButtonPower. true = handled.
pub(crate) static LAP_ACT: AtomicUsize = AtomicUsize::new(0);         // bit 0: Back handled, bit 1: Menu (eat releases)
pub(crate) unsafe fn laptop_action(h: usize, a: Action, repeat: bool) -> bool {
    if !laptop_up() { return false; }
    match a {
        Action::Back => {
            if repeat { return LAP_ACT.load(SeqCst) & 1 != 0; }
            if laptop_back(h) { LAP_ACT.fetch_or(1, SeqCst); return true; }
            false
        }
        Action::Menu => { if !repeat { laptop_power(h); } LAP_ACT.fetch_or(2, SeqCst); true }
        _ => false,
    }
}
/// input.rs hook (first in end_action): eat the releases of what laptop_action handled.
pub(crate) unsafe fn laptop_end_action(_h: usize, a: Action) -> bool {
    let bit = match a { Action::Back => 1, Action::Menu => 2, _ => return false };
    LAP_ACT.fetch_and(!bit, SeqCst) & bit != 0
}

/// Laptop "back": click ButtonBack. false = no back button shown (the caller can fall back to the game's Esc).
pub(crate) unsafe fn laptop_back(h: usize) -> bool { lap_click_start(h, b"ButtonBack") }

/// Laptop "power": click ButtonPower; without one, ask the stub for the power action (StateExit) directly.
pub(crate) unsafe fn laptop_power(h: usize) {
    if !lap_click_start(h, b"ButtonPower") && !DATA.is_null() { *DATA.add(1) = 1; }
}

// ---------------------------------------------------------------- map screen: mouse-wheel zoom
// StateLocation (vtable 0x0feb7798) +0x8c = Update 0x0fd37320 (fastcall this; runs every frame while the map page is
// up): reads the zoom / pan keys (bits of [this+0x9e] set by KeyDown 0x0fd38410: PageUp 0x10 / PageDown 0x20 = zoom
// -/+2000 per second, arrows = pan) and calls 0x0fd37d40 (thiscall: double* pan_xy, double zoom_delta; ret 0xc), which
// does camera distance [this+0xa3] *= 1 + zoom_delta * 0.00025, clamped to 1200..[this+0xab] (MaxZoomOut, 10000 on
// C1_2; the page opens fully zoomed out). Measured: tools/scratch/probe_map_screen.py (PageUp held 20 frames 9999 -> 7245).
// Our Update hook marks the map as up and applies the wheel notches queued by the window hook (600 per notch =
// x1.15, like 0.3 s of the zoom key).
pub(crate) const VT_LOCATION: usize = 0x0feb_7798;
pub(crate) const LOC_UPDATE: usize = 0x0fd3_7320;
pub(crate) const LOC_ZOOM: usize = 0x0fd3_7d40;
pub(crate) const MAP_STEP: f64 = 600.0;
// zooming out one notch is the exact inverse of zooming in one (factor 1 + 600 * 0.00025 = 0.85 in, 1 / 0.85 out), so
// one notch back and one forward at the same mouse spot returns to the start view (playtest 005)
pub(crate) const MAP_STEP_OUT: f64 = (1.0 / 0.85 - 1.0) / 0.00025;
// [0] last map frame (GetTickCount), [1] queued notches (i32, + = out), [2] &GetTickCount, [3] LOC_ZOOM,
// [4..8] pan (0.0, 0.0), [8..10] MAP_STEP, [10] the StateLocation (last map frame), [12..14] MAP_STEP_OUT
pub(crate) static mut MAP_DATA: *mut u32 = core::ptr::null_mut();
/// For tests: the map hook's data block (0 = not hooked).
#[no_mangle]
pub extern "system" fn c47menu_map() -> usize { unsafe { MAP_DATA as usize } }

pub(crate) unsafe fn build_map_zoom(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, gtc: usize) -> bool {
    let r = |va: usize| rb(va, PREF_BASE, dlc);
    let slot = (r(VT_LOCATION) + 0x8c) as *mut u8;
    let orig = r(LOC_UPDATE);
    if (slot as *const u32).read_unaligned() as usize != orig { return false; }
    let m = mem as usize;
    let d = mem as *mut u32;
    *d = 0; *d.add(1) = 0; *d.add(2) = gtc as u32; *d.add(3) = r(LOC_ZOOM) as u32;
    (mem.add(16) as *mut f64).write_unaligned(0.0);
    (mem.add(24) as *mut f64).write_unaligned(0.0);
    (mem.add(32) as *mut f64).write_unaligned(MAP_STEP);
    (mem.add(48) as *mut f64).write_unaligned(MAP_STEP_OUT);
    let code_at = m + 64;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x56, 0x57, 0x8b, 0xf1]);                                   // push esi ; push edi ; mov esi, ecx
    c.put(&[0x89, 0x35]); c.u32(m + 40);                                // mov [m+40], esi (the StateLocation)
    c.put(&[0xff, 0x15]); c.u32(m + 8);                                 // call [GetTickCount]
    c.put(&[0xa3]); c.u32(m);                                           // mov [m], eax
    c.put(&[0xb8]); c.u32(map_hand_tick as usize); c.put(&[0xff, 0xd0]);   // mov eax, map_hand_tick ; call eax (esi / edi are kept)
    c.put(&[0x31, 0xc0, 0x87, 0x05]); c.u32(m + 4);                     // xor eax, eax ; xchg eax, [m+4]
    c.put(&[0x89, 0xc7]);                                               // mov edi, eax (queued notches, + = out)
    // one notch per LOC_ZOOM call (the zoom is geometric: a call with 2 notches' delta would be linear)
    let l_loop = c.n;
    c.put(&[0x85, 0xff, 0x74, 0x00]); let j_skip = c.n;                 // loop: test edi, edi ; je skip
    c.put(&[0x7c, 0x00]); let j_neg = c.n;                              // jl neg
    c.put(&[0xba]); c.u32(m + 48);                                      // mov edx, &MAP_STEP_OUT
    c.put(&[0xb8, 1, 0, 0, 0, 0x4f, 0xeb, 0x00]); let j_go = c.n;       // mov eax, 1 ; dec edi ; jmp go
    c.b[j_neg - 1] = (c.n - j_neg) as u8;
    c.put(&[0xba]); c.u32(m + 32);                                      // neg: mov edx, &MAP_STEP (in)
    c.put(&[0xb8, 0xff, 0xff, 0xff, 0xff, 0x47]);                       // mov eax, -1 ; inc edi
    c.b[j_go - 1] = (c.n - j_go) as u8;
    c.put(&[0x50, 0xdb, 0x04, 0x24, 0xdc, 0x0a]);                       // go: push eax ; fild dword [esp] ; fmul qword [edx]
    c.put(&[0x83, 0xec, 0x04, 0xdd, 0x1c, 0x24]);                       // sub esp, 4 ; fstp qword [esp]
    c.put(&[0x68]); c.u32(m + 16);                                      // push &pan
    c.put(&[0x8b, 0xce, 0xff, 0x15]); c.u32(m + 12);                    // mov ecx, esi ; call [LOC_ZOOM] (ret 0xc)
    c.put(&[0xeb, 0x00]); c.b[c.n - 1] = (l_loop as isize - c.n as isize) as i8 as u8;   // jmp loop
    c.b[j_skip - 1] = (c.n - j_skip) as u8;
    c.put(&[0x8b, 0xce, 0x5f, 0x5e, 0xe9]);                             // skip: mov ecx, esi ; pop edi ; pop esi ; jmp Update
    let at = code_at + c.n; c.u32(0);
    let rel = orig as i32 - (at + 4) as i32;
    c.b[c.n - 4..c.n].copy_from_slice(&rel.to_le_bytes());
    for i in 0..c.n { *mem.add(64 + i) = c.b[i]; }
    MAP_DATA = d;
    write(slot, &(code_at as u32).to_le_bytes(), vprot, 0)
}

/// The laptop's map screen has drawn a frame lately.
pub(crate) unsafe fn map_up() -> bool {
    if MAP_DATA.is_null() || !laptop_up() { return false; }
    let t = match TICKS { Some(f) => f(), None => return false };
    let last = *MAP_DATA;
    last != 0 && t.wrapping_sub(last) < ACTIVE_MS
}

// Where the zoom heads (playtest 003: "into a corner" with the widescreen fix). 0x0fd37d40 keeps the map point under
// (double [this+0xaf], double [this+0xb7]) still while the distance changes: x = (ax - ((W - 640) / 2 + 140)) / 458
// - 0.5, y = -((ay - (H - ((H - 480) / 2 + 135))) / 277) - 0.5 (W, H = ZSysInterface +0x19 / +0x1d; the map viewport
// is 458 x 277 at (140, 135) of the centred 640x480 page; constants 0x0feb6d38/40/48/50; ay counts from the BOTTOM).
// Only the engine's own drag-zoom (mode 2 of the map's input, 0xfd38180) fills that point from the cursor; on the
// wheel path it held leftovers (read 1.4e-312 / 3.9e233 on C1_2, tools/scratch/probe_map_anchor.py), so the view was
// pushed until the pan clamp stopped it = a corner. Now each wheel notch first writes the mouse pointer's position
// (layout units = the same W x H space), kept inside the map viewport; no pointer -> the viewport centre.
// Playtest 004: "zooming in follows the mouse, zooming out goes the opposite way" - a still point under the cursor
// makes the view move TOWARDS the cursor when zooming in but AWAY from it when zooming out. Zooming out now holds
// the point mirrored through the viewport centre still, so the view moves towards the cursor both ways.
pub(crate) unsafe fn map_anchor(_out: bool) {
    let this = *MAP_DATA.add(10) as usize;
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    if !ok(this, 0xc0) || !ok(si, 0x30) { return; }
    let (w, h) = (u32at(si + 0x19) as i32 as f64, u32at(si + 0x1d) as i32 as f64);
    if w < 320.0 || h < 200.0 { return; }
    let (x0, y0) = ((w - 640.0) / 2.0 + 140.0, (h - 480.0) / 2.0 + 135.0);
    let (mut px, mut py) = (x0 + 229.0, y0 + 138.5);
    if let Some((_, x, y, _)) = pointer(nv) { px = x as f64; py = y as f64; }
    let cl = |v: f64, a: f64, b: f64| if v < a { a } else if v > b { b } else { v };
    px = cl(px, x0, x0 + 458.0); py = cl(py, y0, y0 + 277.0);
    ((this + 0xaf) as *mut f64).write_unaligned(px);
    ((this + 0xb7) as *mut f64).write_unaligned(h - py);
    MAP_ANCHOR.store(((px as usize & 0xffff) << 16) | (py as usize & 0xffff), SeqCst);
}
/// The zoom anchor = the map viewport's centre (layout units; see map_anchor).
unsafe fn map_anchor_centre(this: usize) {
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x30) { return; }
    let (w, h) = (u32at(si + 0x19) as i32 as f64, u32at(si + 0x1d) as i32 as f64);
    if w < 320.0 || h < 200.0 { return; }
    let (px, py) = ((w - 640.0) / 2.0 + 140.0 + 229.0, (h - 480.0) / 2.0 + 135.0 + 138.5);
    ((this + 0xaf) as *mut f64).write_unaligned(px);
    ((this + 0xb7) as *mut f64).write_unaligned(h - py);
    MAP_ANCHOR.store(((px as usize & 0xffff) << 16) | (py as usize & 0xffff), SeqCst);
}
/// For tests: the last zoom anchor written (x << 16 | y, layout units, y from the top).
pub(crate) static MAP_ANCHOR: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_map_anchor() -> usize { MAP_ANCHOR.load(SeqCst) }

// The map's two tools: hand (button id 0x65, input mode [this+0x46] = 1: drag pans) and zoom (id 0x66, mode 2); a fresh
// page has neither (mode 0) so a drag does nothing until one is clicked (playtest 005: "select the hand by default").
// FUN_0fd38550(this, button) is the buttons' handler (HitmanDlc 0xfd38550): it highlights the button and sets the mode.
// Game thread, every map frame (called from the map's Update stub, so it runs whatever the renderer or the overlay is
// doing, and a quick Backspace -> Map is caught too): if no tool is picked (mode byte 0) click the hand once, at most
// every 250 ms while its button isn't there yet.
static MAP_HAND_AT: AtomicUsize = AtomicUsize::new(0);
/// For tests: 1 = the hand was picked for this page, 3 = no hand button found yet.
pub(crate) static MAP_HAND_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_map_hand() -> usize { MAP_HAND_DBG.load(SeqCst) }
static MAP_HAND_WANT: AtomicUsize = AtomicUsize::new(0);
/// No tool picked: the mode byte is neither hand (1) nor zoom (2). Playtest 022 log: a later opening of the map page
/// found leftovers there (190, 100, 255 - not 0), so the old "mode == 0" test never picked the hand and pan was off.
unsafe fn no_tool(this: usize) -> bool { let m = *((this + 0x46) as *const u8); m != 1 && m != 2 }
/// From the map's Update stub (inside the page's own update: it only asks, the click happens outside it).
pub(crate) unsafe extern "C" fn map_hand_tick() {
    if MAP_DATA.is_null() { return; }
    let this = *MAP_DATA.add(10) as usize;
    // Playtest 022: the zoom KEYS (PageUp / PageDown, the pad's triggers) zoomed into the bottom-left corner: the
    // engine's zoom holds the point (double [this+0xaf], [this+0xb7]) still, and only the wheel path (map_anchor) and
    // the engine's drag-zoom write it. While a zoom key bit is set (and no wheel notch is queued) it is the viewport
    // centre, so the keys / triggers zoom around the middle of the view.
    if ok(this, 0xc0) && *((this + 0x9e) as *const u8) & 0x30 != 0 && *MAP_DATA.add(1) == 0 { map_anchor_centre(this); }
    if !ok(this, 0xd0) || !no_tool(this) { return; }
    let now = match TICKS { Some(f) => f(), None => return };
    if now.wrapping_sub(MAP_HAND_AT.load(SeqCst) as u32) < 250 { return; }
    MAP_HAND_AT.store(now as usize, SeqCst);
    MAP_HAND_WANT.store(1, SeqCst);
}
// Playtest log (PlaytestDebug=1 only; playtest 021: "pan isn't highlighted, the wheel doesn't zoom - all three ways
// to the map", not reproducible in the harness): one "map" event 1 s after the map page comes up (tool mode, the
// hand pick's result, the hook), the first 3 wheel notches per laptop opening (did the map hook see the page?), and
// a laptop that has been up 2 s while the map hook has never run.
static MD_UP: AtomicUsize = AtomicUsize::new(0);         // map_up() last tick
static MD_AT: AtomicUsize = AtomicUsize::new(0);         // tick the page came up (0 = reported)
static MD_WHEEL: AtomicUsize = AtomicUsize::new(0);      // wheel notches logged this laptop opening
static MD_LAP: AtomicUsize = AtomicUsize::new(0);        // laptop up since (tick), 1 = reported
fn md_num(b: &mut [u8; 96], n: &mut usize, v: usize) {
    let mut d = [0u8; 10]; let mut k = 0; let mut x = v;
    loop { d[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 || k == 10 { break; } }
    while k > 0 { k -= 1; if *n < 94 { b[*n] = d[k]; *n += 1; } }
}
fn md_put(b: &mut [u8; 96], n: &mut usize, s: &[u8]) { for &c in s { if *n < 94 { b[*n] = c; *n += 1; } } }
unsafe fn md_state(b: &mut [u8; 96], n: &mut usize) {
    let this = if MAP_DATA.is_null() { 0 } else { *MAP_DATA.add(10) as usize };
    md_put(b, n, b"tool mode "); md_num(b, n, if ok(this, 0xd0) { *((this + 0x46) as *const u8) as usize } else { 99 });
    md_put(b, n, b", hand "); md_num(b, n, MAP_HAND_DBG.load(SeqCst));
    md_put(b, n, b", hook "); md_num(b, n, (!MAP_DATA.is_null()) as usize);
    md_put(b, n, b", map up "); md_num(b, n, map_up() as usize);
}
unsafe fn map_diag(now: u32) {
    let up = map_up() as usize;
    if MD_UP.swap(up, SeqCst) != up && up == 1 { MD_AT.store(now.max(1) as usize, SeqCst); }
    let at = MD_AT.load(SeqCst) as u32;
    if at != 0 && now.wrapping_sub(at) > 1000 {
        MD_AT.store(0, SeqCst);
        let (mut b, mut n) = ([0u8; 96], 0usize);
        md_put(&mut b, &mut n, b"map page up 1 s: "); md_state(&mut b, &mut n);
        crate::playtest::pt_event(b"map", &b[..n]);
    }
    if !laptop_up() { MD_LAP.store(0, SeqCst); MD_WHEEL.store(0, SeqCst); return; }
    let l = MD_LAP.load(SeqCst);
    if l == 0 { MD_LAP.store(now.max(2) as usize, SeqCst); }
    else if l != 1 && now.wrapping_sub(l as u32) > 2000 {
        MD_LAP.store(1, SeqCst);
        let last = if MAP_DATA.is_null() { 0 } else { *MAP_DATA };
        if last == 0 { crate::playtest::pt_event(b"map", if MAP_DATA.is_null() { b"laptop up 2 s: no map hook" } else { b"laptop up 2 s: map hook installed, map page not drawn yet" }); }
    }
}
/// Window hook: a wheel notch while the laptop is up (playtest log).
pub(crate) unsafe fn map_wheel_diag() {
    if MD_WHEEL.fetch_add(1, SeqCst) >= 3 { return; }
    let (mut b, mut n) = ([0u8; 96], 0usize);
    md_put(&mut b, &mut n, b"wheel on the laptop: "); md_state(&mut b, &mut n);
    crate::playtest::pt_event(b"map", &b[..n]);
}
/// Worker, every tick: a wanted click goes to the game thread (window hook, WM_CK 6).
pub(crate) unsafe fn map_hand_pump(h: usize) {
    if let Some(t) = TICKS { map_diag(t()); }
    if h == 0 || MAP_HAND_WANT.swap(0, SeqCst) == 0 { return; }
    if let Some(nv) = &NAV { (nv.post.unwrap())(h, WM_CK, 6, 0); }
}
/// Game thread (WM_CK 6): click the hand button if no tool is picked.
pub(crate) unsafe fn map_hand_click() {
    if MAP_DATA.is_null() { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let this = *MAP_DATA.add(10) as usize;
    if !ok(this, 0xd0) || !no_tool(this) { return; }
    let mut hit = 0usize;
    let vt = rl(nv, VT_BUTTON);
    for_objects(nv, &mut |p| {
        if hit != 0 || u32at(p) != vt || u32at(p + 0x3c) & SHOWN == 0 { return; }
        let id: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(p) + 0x4c4));
        if id(p) == 0x65 { hit = p; }
    });
    if hit == 0 { MAP_HAND_DBG.store(3, SeqCst); return; }
    let f: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(rl(nv, 0x0fd3_8550));
    f(this, hit);
    MAP_HAND_DBG.store(1, SeqCst);
}

// ---------------------------------------------------------------- the map with a controller (owner, playtest 021)
// "right stick pans, triggers zoom, with clear glyphs next to those buttons on the laptop". The map page's own keys:
// KeyDown 0x0fd38410 sets bits of [StateLocation+0x9e] for VK 0x21..0x28 (jump table 0x0fd38460): Up 1, Down 2,
// Left 4, Right 8, PageUp 0x10 (zoom in), PageDown 0x20 (zoom out); Update pans / zooms at the keys' own speed while
// a bit is set. The worker sets those bits from the right stick (past the dead zone) and the triggers (RT in, LT out)
// and clears only the bits it set, so the keyboard keeps working alongside. Left stick + A still move / click the
// pointer (the hand and zoom buttons work as before).
static MP_OURS: AtomicUsize = AtomicUsize::new(0);        // bits of [this+0x9e] set by the pad
static MP_THIS: AtomicUsize = AtomicUsize::new(0);        // the StateLocation they were set on
/// For tests: the bits the pad holds now | the map's whole key byte << 8.
pub(crate) static MP_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_map_pad() -> usize { MP_DBG.load(SeqCst) }
/// Worker (input.rs pad_tick, a menu up): either stick / triggers -> the map's pan / zoom keys. Playtest 022: the
/// LEFT stick pans too (it moved the menu pointer only; on the map page input.rs keeps it from the menu actions).
pub(crate) unsafe fn map_pad(lx: i32, ly: i32, rx0: i32, ry0: i32, lt: u8, rt: u8, dead: i32) {
    let this = if MAP_DATA.is_null() { 0 } else { *MAP_DATA.add(10) as usize };
    let up = map_up() && ok(this, 0xd0);
    let mut want = 0usize;
    // the stronger stick wins per axis
    let rx = if lx.abs() > rx0.abs() { lx } else { rx0 };
    let ry = if ly.abs() > ry0.abs() { ly } else { ry0 };
    if up {
        if ry > dead { want |= 1; } else if ry < -dead { want |= 2; }
        if rx < -dead { want |= 4; } else if rx > dead { want |= 8; }
        if rt > 60 { want |= 0x10; } else if lt > 60 { want |= 0x20; }
    }
    let ours = MP_OURS.load(SeqCst);
    let was = MP_THIS.load(SeqCst);
    if ours != 0 && was != 0 && was != this && ok(was, 0xd0) {      // another page object: let go of the old one
        let p = (was + 0x9e) as *mut u8; *p &= !(ours as u8);
    }
    if !up { MP_OURS.store(0, SeqCst); MP_THIS.store(0, SeqCst); MP_DBG.store(0, SeqCst); return; }
    let p = (this + 0x9e) as *mut u8;
    let cur = *p as usize;
    let new = (cur & !(if was == this { ours } else { 0 })) | want;
    if new != cur { *p = new as u8; }
    MP_OURS.store(want, SeqCst); MP_THIS.store(this, SeqCst);
    MP_DBG.store(want | (new & 0xff) << 8, SeqCst);
}
/// A controller is there (or a test's fake pad).
unsafe fn pad_here() -> bool { PAD_DBG.load(SeqCst) & 4 != 0 || FAKE_ON.load(SeqCst) != 0 }
/// Overlay (SwapBuffers): with a pad, the map page labels its two tool buttons with the pad's controls - the right
/// stick next to the hand (pan), the triggers next to the magnifier (zoom), in the laptop's green, right-aligned in
/// the frame left of the buttons (laptop page 640x480: hand at x 107..137, y 68..100; zoom below at y 102..134).
pub(crate) static MP_DRAWN: AtomicUsize = AtomicUsize::new(0);   // frames the labels were drawn (tests)
pub(crate) unsafe fn map_pad_draw(g: &Gl, hdc: usize) {
    if !pad_here() || !map_up() { return; }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 320 || r[3] < 240 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    let s = if cw / 640.0 < ch / 480.0 { cw / 640.0 } else { ch / 480.0 };
    let (ox, oy) = ((cw - 640.0 * s) * 0.5, (ch - 480.0 * s) * 0.5);
    let fh = { let f = (r[3] / 24) as f32; if f < 14.0 { 14.0 } else { f } };
    let scale = 11.0 * s / fh;                                        // ~11 px of the 480-line page
    let ps = GLYPH_STYLE.load(SeqCst) == 1;
    let pan: &[u8] = if ps { b"Sticks\0" } else { b"LS RS\0" };      // either stick pans (playtest 022)
    let zoom: &[u8] = if ps { b"L2 R2\0" } else { b"LT RT\0" };
    let col = (0.62, 0.95, 0.62);
    let cwid = 11.0 * s * 0.62;                                       // Arial bold caps: ~0.62 em per letter
    for (t, cy) in [(pan, 84.0f32), (zoom, 118.0)] {
        let n = t.len() as f32 - 1.0;
        let x = ox + 104.0 * s - n * cwid;
        ov_draw_pos(g, hdc, t, Some(x), Some(oy + (cy + 4.0) * s), col, scale);
    }
    MP_DRAWN.fetch_add(1, SeqCst);
}
#[no_mangle]
pub extern "system" fn c47menu_map_pad_drawn() -> usize { MP_DRAWN.load(SeqCst) }

/// Queue map zoom steps (+ = out, - = in; applied on the map's next frame). false = the map is not up.
pub(crate) unsafe fn map_zoom_step(steps: i32) -> bool {
    if !map_up() { return false; }
    map_anchor(steps > 0);
    // the stub takes the count with xchg (game thread); callers may be the window hook or the worker
    let q = &*(MAP_DATA.add(1) as *const core::sync::atomic::AtomicI32);
    let _ = q.fetch_update(SeqCst, SeqCst, |v| Some((v + steps).clamp(-4, 4)));   // at most x0.4 / x1.6 a frame
    true
}
