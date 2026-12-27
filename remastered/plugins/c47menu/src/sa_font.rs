//! c47menu: the mission statistics' own font (owner 2026-12-10: New Rocker, slanted; tasks/notes/hud-design-020.md, SIL OFL 1.1).
//! Used by the rating's texts only (rating.rs: laptop list, pause menu, MISSION COMPLETE with profiles.rs / armory.rs /
//! notoriety.rs lines on it). Everything else keeps overlay.rs' Arial.
//! The glyphs are baked, slanted and smoothed (tools/sa_font_bake.py -> sa_font.bin, 4 bits of alpha per pixel) and drawn as
//! textured quads: GDI's glyph bitmaps (wglUseFontBitmaps) have no smoothing, which turns this face to jags.
//! Sizes and places are ov_draw_pos' own, so a caller can use either. ini [Menu] StatsFont=1 (0 = Arial as before).
//! Any trouble (no GL function, no texture) = ov_draw_pos draws the line instead.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

static BIN: &[u8] = include_bytes!("sa_font.bin");
const HEAD: usize = 12; const GLYPHS: usize = 96; const ENTRY: usize = 16;      // 32..126, then the red rule
const RULE: usize = 95;
const SIZE: f32 = 1.05;                                      // New Rocker's size beside Arial Bold's (mock_fonts.py)
pub(crate) const SHADOW: u32 = 1; pub(crate) const RED_RULE: u32 = 2;
/// The end screen's rows: this face reaches higher and lower than Arial, so smaller = no tail in the next row (end_rows.rs' test).
pub(crate) const TIGHT: u32 = 4;
pub(crate) static SF_ON: AtomicUsize = AtomicUsize::new(1);
static SF_DRAWN: AtomicUsize = AtomicUsize::new(0);          // tests: lines drawn in this font | lines handed to ov_draw_pos << 16

const LEVELS: usize = 4;                                     // the atlas and its halves: a 720p window draws at 0.4 of it
type F1 = unsafe extern "system" fn(u32);
type F0 = unsafe extern "system" fn();
type F2f = unsafe extern "system" fn(f32, f32);
type F2u = unsafe extern "system" fn(u32, u32);
type F3i = unsafe extern "system" fn(u32, u32, i32);
type FGen = unsafe extern "system" fn(i32, *mut u32);
type FIs = unsafe extern "system" fn(u32) -> u8;
type FLev = unsafe extern "system" fn(u32, i32, u32, *mut i32);
type FImg = unsafe extern "system" fn(u32, i32, i32, i32, i32, i32, u32, u32, *const u8);
#[derive(Clone, Copy)]
struct Fx { gen: FGen, bind: F2u, param: F3i, env: F3i, image: FImg, is: FIs, lev: FLev, begin: F1, end: F0, tc: F2f, vx: F2f, enable: F1, blend: F2u }
static mut FX: Option<Fx> = None;
static mut TEX: u32 = 0;
static mut TEX_CTX: usize = 0;
static mut BAD: bool = false;
const PIX_N: usize = 1024 * 512;
static mut PIX: [u8; PIX_N] = [0; PIX_N];                    // the atlas while it is uploaded (no heap in this crate)

fn u16_(o: usize) -> usize { BIN[o] as usize | (BIN[o + 1] as usize) << 8 }
/// (atlas x, y, w, h, left of the pen, top above the baseline, advance)
fn entry(i: usize) -> (f32, f32, f32, f32, f32, f32, f32) {
    let o = HEAD + i * ENTRY; let s = |k: usize| u16_(o + k) as u16 as i16 as f32;
    (u16_(o) as f32, u16_(o + 2) as f32, u16_(o + 4) as f32, u16_(o + 6) as f32, s(8), s(10),
     f32::from_le_bytes([BIN[o + 12], BIN[o + 13], BIN[o + 14], BIN[o + 15]]))
}
fn index(c: u8) -> usize { if (32..127).contains(&c) { c as usize - 32 } else { b'?' as usize - 32 } }
/// The line's width at the baked size.
fn width(t: &[u8]) -> f32 { t.iter().map(|&c| entry(index(c)).6).sum() }

unsafe fn fx() -> Option<Fx> {
    if (*core::ptr::addr_of!(FX)).is_none() {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return None; }
        let n: [&[u8]; 13] = [b"glGenTextures", b"glBindTexture", b"glTexParameteri", b"glTexEnvi", b"glTexImage2D", b"glIsTexture",
            b"glBegin", b"glEnd", b"glTexCoord2f", b"glVertex2f", b"glEnable", b"glBlendFunc", b"glGetTexLevelParameteriv"];
        let mut a = [0usize; 13];
        for i in 0..13 { a[i] = export(gl, n[i]); if a[i] == 0 { return None; } }
        FX = Some(Fx { gen: core::mem::transmute(a[0]), bind: core::mem::transmute(a[1]), param: core::mem::transmute(a[2]),
            env: core::mem::transmute(a[3]), image: core::mem::transmute(a[4]), is: core::mem::transmute(a[5]), lev: core::mem::transmute(a[12]),
            begin: core::mem::transmute(a[6]), end: core::mem::transmute(a[7]), tc: core::mem::transmute(a[8]),
            vx: core::mem::transmute(a[9]), enable: core::mem::transmute(a[10]), blend: core::mem::transmute(a[11]) });
    }
    *core::ptr::addr_of!(FX)
}
/// The atlas and its halves as alpha textures (inside pushed attributes; pixel store set to tight rows).
unsafe fn upload(f: &Fx, w: usize, h: usize) {
    let px = &BIN[HEAD + GLYPHS * ENTRY..];
    let a = &mut *core::ptr::addr_of_mut!(PIX);
    for i in 0..w * h { a[i] = (px[i / 2] >> (4 * (i & 1)) & 15) * 17; }
    let mut id = 0u32; (f.gen)(1, &mut id); TEX = id;
    (f.bind)(0x0de1, id);
    // MIN linear between the halves, MAG linear, clamped, LEVELS levels
    for (p, v) in [(0x2801u32, 0x2703i32), (0x2800, 0x2601), (0x2802, 0x812f), (0x2803, 0x812f), (0x813d, LEVELS as i32 - 1)] { (f.param)(0x0de1, p, v); }
    let (mut lw, mut lh) = (w, h);
    for l in 0..LEVELS {
        (f.image)(0x0de1, l as i32, 0x1906, lw as i32, lh as i32, 0, 0x1906, 0x1401, a.as_ptr());
        let (nw, nh) = (lw / 2, lh / 2);                      // halved in place: it writes behind what it still reads
        for y in 0..nh { for x in 0..nw {
            let o = 2 * y * lw + 2 * x;
            a[y * nw + x] = ((a[o] as u32 + a[o + 1] as u32 + a[o + lw] as u32 + a[o + lw + 1] as u32 + 2) / 4) as u8;
        } }
        lw = nw; lh = nh;
    }
}

/// A line of the statistics: as overlay.rs ov_draw_pos (x None = centred), in the statistics' font. `how`: SHADOW, RED_RULE under it, TIGHT.
pub(crate) unsafe fn sf_draw(g: &Gl, hdc: usize, text: &[u8], x: Option<f32>, y: f32, rgb: (f32, f32, f32), scale: f32, how: u32) {
    if SF_ON.load(SeqCst) != 0 && !BAD && draw(g, hdc, text, x, y, rgb, scale, how) { SF_DRAWN.fetch_add(1, SeqCst); return; }
    SF_DRAWN.fetch_add(1 << 16, SeqCst);
    ov_draw_pos(g, hdc, text, x, Some(y), rgb, scale);
}
unsafe fn draw(g: &Gl, hdc: usize, text: &[u8], x: Option<f32>, y: f32, rgb: (f32, f32, f32), scale: f32, how: u32) -> bool {
    let n = text.iter().position(|&c| c == 0).unwrap_or(text.len());
    if n == 0 { return true; }
    let text = &text[..n];
    let mut r = [0i32; 4];
    let win = (g.win_from_dc)(hdc);
    if win == 0 || (g.client_rect)(win, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return true; }
    let ctx = (g.get_ctx)();
    if ctx == 0 { return true; }
    let f = match fx() { Some(f) => f, None => { BAD = true; return false; } };
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    let (w, h, em) = (u16_(4), u16_(6), u16_(8) as f32);
    if w * h > PIX_N { BAD = true; return false; }
    let fh = (ch / 24.0).max(14.0) * scale;                    // ov_draw_pos' font height
    let k = fh * SIZE * if how & TIGHT != 0 { crate::rating::end_rows::ROCKER_TIGHT } else { 1.0 } / em;
    let wide = width(text) * k;
    let x = match x { Some(v) => v, None => (cw - wide) / 2.0 };
    let y = ch - y;                                          // GL y is up
    (g.push_attrib)(0x000f_ffff);                              // GL_ALL_ATTRIB_BITS
    (g.push_cattrib)(1);
    for (p, v) in [(0x0cf5u32, 1i32), (0x0cf2, 0), (0x0cf3, 0), (0x0cf4, 0), (0x0cf1, 0), (0x0cf0, 0)] { (g.pixel_store)(p, v); }
    (g.matrix_mode)(0x1702); (g.push_matrix)(); (g.load_identity)();        // (a texture matrix left by the engine)
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, r[2], r[3]);
    // texture, depth, light, fog, alpha test, cull, stencil, scissor, 1D texture off; texture coordinate generation S T R Q
    for cap in [0x0de0u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0b44, 0x0b90, 0x0c11, 0x0c60, 0x0c61, 0x0c62, 0x0c63] { (g.disable)(cap); }
    // a new context can get the old one's handle, and the engine our texture's number: so look at what the number holds
    let mut fmt = 0i32;
    if TEX != 0 && TEX_CTX == ctx && (f.is)(TEX) != 0 { (f.bind)(0x0de1, TEX); (f.lev)(0x0de1, 0, 0x1000, &mut fmt); if fmt != w as i32 { fmt = 0; } else { (f.lev)(0x0de1, 0, 0x1003, &mut fmt); } }
    if fmt != 0x1906 { TEX_CTX = ctx; upload(&f, w, h); }
    (f.bind)(0x0de1, TEX); (f.enable)(0x0de1); (f.env)(0x2300, 0x2200, 0x2100);          // MODULATE
    (f.enable)(0x0be2); (f.blend)(0x0302, 0x0303);
    let quad = |i: usize, px: f32, base: f32, kx: f32| {
        let (ax, ay, aw, ah, left, top, _) = entry(i);
        if aw == 0.0 { return; }
        // one atlas pixel more all round: the glyph's edge fades out inside the quad
        let (u0, v0, u1, v1) = ((ax - 1.0) / w as f32, (ay - 1.0) / h as f32, (ax + aw + 1.0) / w as f32, (ay + ah + 1.0) / h as f32);
        let (x0, x1) = (px + (left - 1.0) * kx, px + (left + aw + 1.0) * kx);
        let (y0, y1) = (base + (top + 1.0) * k, base + (top - ah - 1.0) * k);
        (f.tc)(u0, v0); (f.vx)(x0, y0); (f.tc)(u1, v0); (f.vx)(x1, y0); (f.tc)(u1, v1); (f.vx)(x1, y1); (f.tc)(u0, v1); (f.vx)(x0, y1);
    };
    let line = |dx: f32, dy: f32| { let mut p = x + dx; for &c in text { let i = index(c); quad(i, p, y + dy, k); p += entry(i).6 * k; } };
    if how & RED_RULE != 0 {
        (g.color)(0.77, 0.09, 0.08, 1.0);
        (f.begin)(7); quad(RULE, x, y - fh * 0.20, wide * 1.15 / entry(RULE).2); (f.end)();
    }
    (f.begin)(7);
    if how & SHADOW != 0 { let s = (fh / 14.0).max(1.0); (g.color)(0.0, 0.0, 0.0, 0.85); line(s, -s); line(s * 0.4, -s * 0.4); }
    (g.color)(rgb.0, rgb.1, rgb.2, 1.0); line(0.0, 0.0);
    (f.end)();
    (g.matrix_mode)(0x1702); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.pop_cattrib)();
    (g.pop_attrib)();
    OV_FRAMES.fetch_add(1, SeqCst);
    true
}
/// Tests: lines drawn in the statistics' font (low 16 bits, wraps) | handed to Arial << 16.
#[no_mangle]
pub extern "system" fn c47menu_sf_drawn() -> usize { SF_DRAWN.load(SeqCst) }
