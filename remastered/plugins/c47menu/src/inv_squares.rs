//! c47menu: a small numbered square left of each item-menu row (playtest 004, Half-Life 2 style): the row's quick key.
//!
//! The item menu is HitmanDlc's ZWindows list "InventoryList" (vtable 0xfeb41c8); its rows are ZBUTTON children
//! (vtable 0xfeb8be8, [+0x44] = the list, [+0x3c] & 0x100000 = shown, name at +0x34; items.rs qi_rows). A window's
//! +8 / +0xc is its top-left relative to its parent (summed up the parents: menu.rs ancestry), +0x20 / +0x24 its HALF
//! width / height, all in the layout space ZSysInterface +0x19 / +0x1d (y down). The engine has no draw call a plugin
//! could use there, so the squares are drawn in the overlay's SwapBuffers hook (overlay.rs; OpenGL renderer only):
//! the worker reads the shown rows every ~40 ms (sq_tick) and the hook draws from that cache. The number is the first
//! quick-key slot whose names match the row (items.rs qi_rank; "?" = the misc slot 0); no slot (holster, cancel) = no
//! square. ini [Menu] KeySquares=1 (0 = off).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static SQ_ON: AtomicUsize = AtomicUsize::new(0);
const MAXSQ: usize = 40;
// (left x, top y, height, digit) in layout units; SQ_N rows valid; SQ_W / SQ_H = layout size
pub(crate) static mut SQ: [(f32, f32, f32, u8); MAXSQ] = [(0.0, 0.0, 0.0, 0); MAXSQ];
pub(crate) static SQ_N: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut SQ_W: f32 = 640.0;
pub(crate) static mut SQ_H: f32 = 480.0;
static SQ_AT: AtomicUsize = AtomicUsize::new(0);
static SQ_DRAWN: AtomicUsize = AtomicUsize::new(0);          // test export: squares drawn in the last frame | digits
static mut SQ_DIGITS: u32 = 0;                               // bit d = digit d drawn

/// Worker, every tick: refresh the row cache while the item menu is shown.
pub(crate) unsafe fn sq_tick(now: u32) {
    if SQ_ON.load(SeqCst) == 0 { return; }
    if now.wrapping_sub(SQ_AT.load(SeqCst) as u32) < 40 { return; }
    SQ_AT.store(now as usize, SeqCst);
    let Some(nv) = &NAV else { return };
    let list = qi_list(nv);
    if list == 0 || u32at(list + 0x3c) & SHOWN == 0 { SQ_N.store(0, SeqCst); return; }
    let si = u32at(nv.sysi_var);
    if ok(si, 0x30) {
        let (w, h) = (u32at(si + 0x19) as i32 as f32, u32at(si + 0x1d) as i32 as f32);
        if w >= 320.0 && h >= 200.0 { SQ_W = w; SQ_H = h; }
    }
    let vt = rl(nv, VT_BUTTON);
    let mut n = 0usize;
    for_objects(nv, &mut |b| {
        if n >= MAXSQ || u32at(b) != vt || u32at(b + 0x44) != list || u32at(b + 0x3c) & SHOWN == 0 { return; }
        let nm = u32at(b + 0x34);
        if !ok(nm, 1) { return; }
        let Some(slot) = (0..QI_SLOTS).find(|&s| QI_KEY[s] != 0 && qi_rank(s, nm).is_some()) else { return };
        let k = QI_KEY[slot];
        if !(0x30..=0x39).contains(&k) { return; }
        let (ox, oy, _) = ancestry(nv, b);
        SQ[n] = (f32at(b + 8) + ox, f32at(b + 0xc) + oy, 2.0 * f32at(b + 0x24), (k - 0x30) as u8);
        n += 1;
    });
    SQ_N.store(n, SeqCst);
}

type FnRectf = unsafe extern "system" fn(f32, f32, f32, f32);
static mut RECTF: usize = 0;
static mut SQ_LISTS: u32 = 0;
static mut SQ_CTX: usize = 0;
static mut SQ_FH: i32 = 0;
static mut SQ_FONT: usize = 0;

/// SwapBuffers hook (game thread, the game's GL context): draw the cached squares.
pub(crate) unsafe fn sq_draw(g: &Gl, hdc: usize) {
    let n = SQ_N.load(SeqCst);
    if n == 0 || laptop_up() { SQ_DRAWN.store(0, SeqCst); return; }      // (owner's ideas inbox 2026-12-03: never over the laptop)
    if RECTF == 0 { RECTF = export(module(b"opengl32.dll"), b"glRectf"); if RECTF == 0 { return; } }
    let rect: FnRectf = core::mem::transmute(RECTF);
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    let (kx, ky) = (cw / SQ_W, ch / SQ_H);
    // playtest 005: 0.9 x the row's height was too large and the squares overlapped (rows are taller than their
    // spacing). Size from the smallest gap between row tops instead, at 55 %, and never above 4 % of the screen.
    let mut pitch = SQ[0].2 * ky;                                 // row height in pixels
    for i in 0..n.min(MAXSQ) { for j in 0..i {
        let d = (SQ[i].1 - SQ[j].1).abs() * ky;
        if d > 2.0 && d < pitch { pitch = d; }
    } }
    let side = (pitch * 0.55).min(ch * 0.04).max(8.0);
    let fh = (side * 0.85) as i32;
    let ctx = (g.get_ctx)();
    if ctx == 0 { return; }
    if ctx != SQ_CTX || fh != SQ_FH || SQ_LISTS == 0 {            // digit font lists '0'..'9' for this size
        if SQ_LISTS != 0 && ctx == SQ_CTX { (g.delete_lists)(SQ_LISTS, 10); }
        if SQ_FONT != 0 { (g.delete_obj)(SQ_FONT); }
        SQ_FONT = (g.create_font)(-fh, 0, 0, 0, 700, 0, 0, 0, 0, 0, 0, 4, 0, b"Arial\0".as_ptr());
        SQ_LISTS = (g.gen_lists)(10);
        SQ_CTX = ctx; SQ_FH = fh;
        if SQ_FONT == 0 || SQ_LISTS == 0 { return; }
        (g.push_cattrib)(1);
        for (p, v) in [(0x0cf5u32, 4i32), (0x0cf2, 0), (0x0cf3, 0), (0x0cf4, 0), (0x0cf1, 0), (0x0cf0, 0)] { (g.pixel_store)(p, v); }
        let old = (g.select)(hdc, SQ_FONT);
        let made = (g.use_font)(hdc, 0x30, 10, SQ_LISTS);
        (g.select)(hdc, old);
        (g.pop_cattrib)();
        if made == 0 { (g.delete_lists)(SQ_LISTS, 10); SQ_LISTS = 0; return; }
    }
    (g.push_attrib)(0x000f_ffff);
    (g.push_cattrib)(1);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, ch as f64, 0.0, -1.0, 1.0);          // y down, like the layout
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, r[2], r[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0be2, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    let mut digits = 0u32;
    for i in 0..n.min(MAXSQ) {
        let (lx, ty, h, d) = SQ[i];
        let (x1, y0) = (lx * kx - side * 0.35, ty * ky + (h * ky - side) * 0.5);   // square ends just left of the row
        let x0 = x1 - side;
        (g.color)(0.55, 0.78, 0.55, 1.0); rect(x0, y0, x1, y0 + side);              // frame
        let b = (side / 10.0).max(1.0);
        (g.color)(0.04, 0.09, 0.05, 1.0); rect(x0 + b, y0 + b, x1 - b, y0 + side - b); // inside
        (g.list_base)(SQ_LISTS - 0x30);
        let c = [0x30 + d];
        (g.color)(0.80, 0.95, 0.80, 1.0);
        (g.raster)(x0 + side * 0.26, y0 + side * 0.84);
        (g.call_lists)(1, 0x1401, c.as_ptr());
        digits |= 1 << d;
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)();
    (g.pop_attrib)();
    SQ_DIGITS = digits;
    SQ_DRAWN.store(n | ((digits as usize) << 8), SeqCst);
}

/// Test export: squares drawn in the last frame (low byte) | digits drawn as bits from bit 8 (bit 8 + d = digit d).
#[no_mangle]
pub extern "system" fn c47menu_squares() -> usize { SQ_DRAWN.load(SeqCst) }
/// Test export: the cached square i as (x << 16 | y) in layout units and the digit (low byte of the high call).
#[no_mangle]
pub extern "system" fn c47menu_square(i: usize) -> usize {
    unsafe { if i >= SQ_N.load(SeqCst) { return 0; } let (x, y, _, d) = SQ[i];
             ((x as usize & 0x7fff) << 16) | ((y as usize & 0xfff) << 4) | (d as usize & 0xf) }
}
