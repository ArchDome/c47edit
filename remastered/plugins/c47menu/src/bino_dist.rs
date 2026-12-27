//! c47menu: binoculars distance readout (owner, playtest 038: "keep the haze; distance in metres").
//! While the binoculars are up (camera.rs SC_BINO_SEEN, a ScopeCamera frame in the last 300 ms) a scene ray is cast from
//! the camera along its view direction (the same scene vfunc 0x3c0 as first_person.rs fp_clamp_ray / lean.rs) and the
//! distance to the first hit is kept for tests (c47menu_bino_dist). On screen only a small "m" is added right of the
//! stock overlay's own distance number (owner after 039: no second number). The haze is not touched. Game units are cm.
//! ini [Menu] BinoDistance=0 (default off since playtest 041, Q31: the owner found the "m" misplaced - it sits at a
//! fixed spot (BD_X / BD_Y) while the stock number's width and the haze view vary - and asked to disable it; 1 = on).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static BD_ON: AtomicUsize = AtomicUsize::new(0);
static mut BD_RAY: [u8; 0x100] = [0; 0x100];
const REACH: f32 = 30000.0;                                // 300 m
const START: f32 = 40.0;                                   // past 47's own head
const BD_X: f32 = 0.687;                                   // the unit's left edge / baseline (fractions of the window)
const BD_Y: f32 = 0.331;
/// Tests: [0] distance in cm of the last readout (f32 bits; -1 = nothing hit), [1] readouts drawn.
#[no_mangle]
pub static mut c47menu_bino_dist: [u32; 2] = [0; 2];

/// Distance (cm) from the camera along its view to the first thing the ray meets; None = nothing / no scene.
unsafe fn bd_measure() -> Option<f32> {
    // the ScopeCamera (c47menu_cam[8]) hands its render camera the view every frame (vfunc 0x160); the render camera
    // object cb keeps the position at cb+8 and a pointer at cb+4 to the 3x3 matrix (row 0 forward; found with a probe,
    // the ScopeCamera's own +0x59 matrix is only the base without the mouse look)
    let cam = *crate::camera::cam_slot(8) as usize;
    if !ok(cam, 0xb0) { return None; }
    let cb = u32at(cam + 8);
    if !ok(cb, 0x20) { return None; }
    let mp = u32at(cb + 4);
    if !ok(mp, 0x24) { return None; }
    let (m, pp) = (mp as *const f32, (cb + 8) as *const f32);
    let v = [*m, *m.add(1), *m.add(2), *pp, *pp.add(1), *pp.add(2)];
    let l = sqrt_f(v[0] * v[0] + v[1] * v[1] + v[2] * v[2]);
    if !(l > 0.5) { return None; }
    let d = [v[0] / l, v[1] / l, v[2] / l];
    let nv = match &NAV { Some(n) => n, None => return None };
    let iat = rl(nv, SYS_IAT);
    if !ok(iat, 4) { return None; }
    let si = u32at(u32at(iat));
    if !ok(si, 0x60) { return None; }
    let x = u32at(si + 0x59);
    if !ok(x, 0x110) { return None; }
    let scene = u32at(x + 0x10a);
    if !ok(scene, 4) || !ok(u32at(scene), 0x3c4) { return None; }
    let r = core::ptr::addr_of_mut!(BD_RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    let p0 = [v[3] + d[0] * START, v[4] + d[1] * START, v[5] + d[2] * START];
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(p0[i]);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(d[i] * REACH);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 = core::mem::transmute(u32at(u32at(scene) + 0x3c0));
    if cast(scene, r, FP_MASK, -1) & 0xff == 0 { return None; }
    let h = [(r.add(0x2c) as *const f32).read_unaligned(), (r.add(0x30) as *const f32).read_unaligned(),
             (r.add(0x34) as *const f32).read_unaligned()];
    let dd = [h[0] - v[3], h[1] - v[4], h[2] - v[5]];
    Some(sqrt_f(dd[0] * dd[0] + dd[1] * dd[1] + dd[2] * dd[2]))
}

/// Every frame (game thread, SwapBuffers): the readout while the binoculars are up.
pub(crate) unsafe fn bd_draw(g: &Gl, hdc: usize) {
    if BD_ON.load(SeqCst) == 0 || !crate::camera::bino_up() { return; }
    if let Some(nv) = &NAV { if pointer(nv).is_some() { return; } }      // a menu / the laptop is up (paused): no readout
    let dist = bd_measure();
    c47menu_bino_dist[0] = match dist { Some(d) => d.to_bits(), None => (-1.0f32).to_bits() };
    c47menu_bino_dist[1] = c47menu_bino_dist[1].wrapping_add(1);
    // owner after 039: no second number - the stock overlay already prints the distance in metres top right of the
    // centre ("DIST." over a boxed "013.0"); only add the unit: a small "m" just right of that number, in its green.
    // Measured on 640x480 frames: the number ends at x 0.68, its baseline is y 0.331 (the overlay scales with the window).
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    bd_unit(g, r[2], r[3]);
}

static mut BD_GL: [usize; 6] = [0; 6];                     // glBegin glEnd glVertex2f glLineWidth glEnable glBlendFunc
/// The "m": drawn with lines (owner after 039: dim and thin, not a bold Arial glyph; QC 041: slightly larger and thicker
/// with a faded outline, closer to the rest of the on-screen text). ~1.7 px strokes over two dark see-through passes.
unsafe fn bd_unit(g: &Gl, cw: i32, ch: i32) {
    if BD_GL[0] == 0 {
        let gl = module(b"opengl32.dll");
        let names: [&[u8]; 6] = [b"glBegin", b"glEnd", b"glVertex2f", b"glLineWidth", b"glEnable", b"glBlendFunc"];
        for i in 0..6 { BD_GL[i] = export(gl, names[i]); }
        if BD_GL.iter().any(|&f| f == 0) { BD_GL[0] = 0; return; }
    }
    let begin: unsafe extern "system" fn(u32) = core::mem::transmute(BD_GL[0]);
    let end: unsafe extern "system" fn() = core::mem::transmute(BD_GL[1]);
    let v: unsafe extern "system" fn(f32, f32) = core::mem::transmute(BD_GL[2]);
    let lw: unsafe extern "system" fn(f32) = core::mem::transmute(BD_GL[3]);
    let enable: unsafe extern "system" fn(u32) = core::mem::transmute(BD_GL[4]);
    let blend: unsafe extern "system" fn(u32, u32) = core::mem::transmute(BD_GL[5]);
    let (fw, fh) = (cw as f32, ch as f32);
    let (x0, y0) = (fw * BD_X, fh - fh * BD_Y);              // GL y up: the baseline
    // owner (QC 041): slightly larger and thicker, closer to the rest of the on-screen text, with a faded outline
    let (w, h) = (fh * 0.0145, fh * 0.0118);
    (g.push_attrib)(0x000f_ffff);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, fw as f64, 0.0, fh as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2); blend(0x0302, 0x0303);                  // GL_BLEND, src alpha / 1 - src alpha
    enable(0x0b20);                                         // GL_LINE_SMOOTH: soft stroke edges like the stock glyphs
    let s = if fh / 600.0 > 1.0 { fh / 600.0 } else { 1.0 };
    let p = |px: f32, py: f32| v(x0 + px * w, y0 + py * h);
    let glyph = || {
        begin(1); p(0.0, 0.0); p(0.0, 1.0); end();          // GL_LINES: the stem
        for k in 0..2 {                                     // GL_LINE_STRIP: two arches
            let a = k as f32 * 0.5;
            begin(3); p(a, 0.75); p(a + 0.25, 1.0); p(a + 0.5, 0.75); p(a + 0.5, 0.0); end();
        }
    };
    // faded outline: two wider, darker, see-through passes under the stroke
    lw(s * 4.2); (g.color)(0.0, 0.06, 0.0, 0.18); glyph();
    lw(s * 3.0); (g.color)(0.0, 0.08, 0.0, 0.35); glyph();
    lw(s * 1.7); (g.color)(0.42, 0.66, 0.42, 0.85); glyph();
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
}
