//! c47menu: the suspicion meter on screen (suspicion.rs keeps the values; drawn from overlay.rs ov_swap, OpenGL).
//! A half disc with a point at the top of the screen; the point aims at the top watcher (0 = straight ahead of 47,
//! + = to his right, clockwise on screen); white -> yellow with s; full: flashes for 1 s, then solid yellow while
//! that watcher stays alerted (spec 7: yellow only). A small glyph inside shows the reason (zone: a door, weapon: a
//! pistol, body: a lying figure, action: a chevron, disguise: a mask). Hidden on Professional or SuspicionMeter=0.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

/// For tests: [0] frames drawn, [1] needle degrees (signed, + = right of ahead), [2] fill x1000, [3] reason,
/// [4] frames hidden by the settings, [5] full-flash frames
#[no_mangle]
pub static mut c47menu_meter: [i32; 8] = [0; 8];
unsafe fn mdbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_meter) as *mut i32).add(i) }
type FnGlBegin = unsafe extern "system" fn(u32);
type FnGlV2 = unsafe extern "system" fn(f32, f32);
type FnGlBlend = unsafe extern "system" fn(u32, u32);
type FnGlWidth = unsafe extern "system" fn(f32);
static mut MG: [usize; 6] = [0; 6];                    // glBegin glEnd glVertex2f glEnable glBlendFunc glLineWidth
static mut FULL_SINCE: f32 = -1.0;
/// Which way is right: +1 if a watcher on 47's right gives a positive needle (checked by test_suspicion's needle
/// case, which steps 47 sideways with the "right" key to find his right).
pub(crate) const SUS_SIDE: f32 = 1.0;

pub(crate) fn atan2(y: f32, x: f32) -> f32 {
    // no libm: octant reduction + a rational fit (~0.005 rad)
    if x == 0.0 && y == 0.0 { return 0.0; }
    let (ax, ay) = (if x < 0.0 { -x } else { x }, if y < 0.0 { -y } else { y });
    let (a, swap) = if ax > ay { (ay / ax, false) } else { (ax / ay, true) };
    let mut r = a * (0.9724 - 0.1919 * a * a);
    if swap { r = core::f32::consts::FRAC_PI_2 - r; }
    if x < 0.0 { r = core::f32::consts::PI - r; }
    if y < 0.0 { -r } else { r }
}
pub(crate) fn sincos(a: f32) -> (f32, f32) {
    let tau = 2.0 * core::f32::consts::PI;
    let mut x = a;                                                       // (no fmodf in no_std)
    for _ in 0..8 { if x > core::f32::consts::PI { x -= tau; } else if x < -core::f32::consts::PI { x += tau; } else { break; } }
    let x2 = x * x;
    let s = x * (1.0 - x2 / 6.0 * (1.0 - x2 / 20.0 * (1.0 - x2 / 42.0 * (1.0 - x2 / 72.0))));
    let c = 1.0 - x2 / 2.0 * (1.0 - x2 / 12.0 * (1.0 - x2 / 30.0 * (1.0 - x2 / 56.0)));
    (s, c)
}

/// Degrees from straight ahead of 47 to `wp` (+ = to his right).
pub(crate) unsafe fn sus_bearing(hero: usize, wp: [f32; 3]) -> f32 {
    // forward of a placed matrix (rows (c,0,s),(0,1,0),(-s,0,c)) is world angle 180 + yaw in x/z = -row0
    let (m0, m2) = (f32at(hero + 0x8c4), f32at(hero + 0x8cc));
    let (dx, dz) = (wp[0] - f32at(hero + 0x8e8), wp[2] - f32at(hero + 0x8f0));
    let fwd = atan2(-m2, -m0);
    let tgt = atan2(dz, dx);
    let mut d = (tgt - fwd) * 57.29578;
    while d > 180.0 { d -= 360.0; }
    while d < -180.0 { d += 360.0; }
    d * SUS_SIDE
}

/// Game thread, every frame (ov_swap): decay, then draw the meter.
pub(crate) unsafe fn sus_draw(g: &Gl, hdc: usize) {
    if SUS_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let now = sus_now(nv);
    sus_decay(now);
    let (s, wp, reason, full) = match sus_top() { Some(t) => t, None => { FULL_SINCE = -1.0; return; } };
    let hero = sus_hero_ptr(nv);
    if hero == 0 { return; }
    let needle = sus_bearing(hero, wp);
    *mdbg(1) = needle as i32; *mdbg(2) = (s * 1000.0) as i32; *mdbg(3) = reason as i32;
    if SUS_METER.load(SeqCst) == 0 || SUS_DIFF.load(SeqCst) == 2 { *mdbg(4) += 1; return; }
    if MG[0] == 0 {
        let gl = module(b"opengl32.dll");
        let names: [&[u8]; 6] = [b"glBegin", b"glEnd", b"glVertex2f", b"glEnable", b"glBlendFunc", b"glLineWidth"];
        for i in 0..6 { MG[i] = export(gl, names[i]); }
        if MG.iter().any(|&f| f == 0) { MG[0] = 0; return; }
    }
    let begin: FnGlBegin = core::mem::transmute(MG[0]);
    let end: FnGl0 = core::mem::transmute(MG[1]);
    let v: FnGlV2 = core::mem::transmute(MG[2]);
    let enable: FnGl1 = core::mem::transmute(MG[3]);
    let blend: FnGlBlend = core::mem::transmute(MG[4]);
    let width: FnGlWidth = core::mem::transmute(MG[5]);
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    let rad = ch / 16.0;
    let (cx, cy) = (cw / 2.0, ch - ch / 10.0 - rad);
    if full { if FULL_SINCE < 0.0 { FULL_SINCE = now; } } else { FULL_SINCE = -1.0; }
    if full && now - FULL_SINCE < 1.0 {                                  // full: flash for 1 s (8 Hz), then solid
        *mdbg(5) += 1;
        if ((now - FULL_SINCE) * 8.0) as i32 % 2 == 1 { return; }
    }
    (g.push_attrib)(0x000f_ffff);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, r[2], r[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2); blend(0x0302, 0x0303);                               // GL_BLEND, src alpha / 1 - src alpha
    // the shape in its own frame (point = +y), turned clockwise by the needle angle
    let (sn, cs) = sincos(-needle / 57.29578);
    let pt = |x: f32, y: f32| (cx + x * cs - y * sn, cy + x * sn + y * cs);
    let k = if full { 1.0 } else { s };
    let (cr, cg, cb) = (1.0, 1.0 - 0.15 * k, 1.0 - 0.95 * k);            // white -> yellow
    let shape = |alpha: f32| {
        (g.color)(cr, cg, cb, alpha);
        begin(6);                                                         // GL_TRIANGLE_FAN from the centre
        let (x, y) = pt(0.0, 0.0); v(x, y);
        for i in 0..=16 {                                                 // the flat half disc (below the centre)
            let (s1, c1) = sincos(core::f32::consts::PI * (1.0 + i as f32 / 16.0));
            let (x, y) = pt(-rad * c1, rad * 0.6 * s1); v(x, y);
        }
        let (x, y) = pt(rad, 0.0); v(x, y);
        let (x, y) = pt(0.0, rad * 1.5); v(x, y);                         // the point
        let (x, y) = pt(-rad, 0.0); v(x, y);
        end();
    };
    shape(0.20);
    if k > 0.0 { shape(0.25 + 0.65 * k); }
    (g.color)(0.1, 0.1, 0.1, 0.85);
    width((rad / 10.0).max(1.0));
    let q = rad * 0.35;
    let line = |x0: f32, y0: f32, x1: f32, y1: f32| { begin(1); v(cx + x0, cy + y0); v(cx + x1, cy + y1); end(); };
    match reason {
        R_ZONE => { line(-q * 0.6, -q, -q * 0.6, q); line(-q * 0.6, q, q * 0.6, q); line(q * 0.6, q, q * 0.6, -q); }
        R_WEAPON => { line(-q, q * 0.4, q, q * 0.4); line(-q, q * 0.4, -q, -q * 0.2); line(q * 0.2, q * 0.4, q * 0.2, -q * 0.8); }
        R_BODY => { line(-q, -q * 0.3, q, -q * 0.3); line(q * 0.7, -q * 0.3, q * 0.7, q * 0.1); }
        R_ACTION => { line(-q, -q * 0.5, 0.0, q * 0.5); line(0.0, q * 0.5, q, -q * 0.5); }
        R_DISGUISE => {
            for i in 0..8 {
                let (s0, c0) = sincos(i as f32 * 0.785); let (s1, c1) = sincos((i + 1) as f32 * 0.785);
                line(q * c0, q * s0, q * c1, q * s1);
            }
        }
        _ => {}
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
    *mdbg(0) += 1;
}
