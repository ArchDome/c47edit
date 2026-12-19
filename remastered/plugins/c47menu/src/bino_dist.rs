//! c47menu: binoculars distance readout (owner, playtest 038: "keep the haze; distance in metres").
//! While the binoculars are up (camera.rs SC_BINO_SEEN, a ScopeCamera frame in the last 300 ms) a scene ray is cast from
//! the camera along its view direction (the same scene vfunc 0x3c0 as first_person.rs fp_clamp_ray / lean.rs) and the
//! distance to the first hit is drawn in metres ("42 m", "--" when nothing is hit within 300 m) just right of and below
//! the centre, small, in the HUD's pale green. The haze is the stock overlay and is not touched. Game units are cm.
//! ini [Menu] BinoDistance=1.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static BD_ON: AtomicUsize = AtomicUsize::new(1);
static mut BD_RAY: [u8; 0x100] = [0; 0x100];
const REACH: f32 = 30000.0;                                // 300 m
const START: f32 = 40.0;                                   // past 47's own head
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
    let mut t = [0u8; 16]; let mut n = 0;
    match dist {
        Some(d) => {
            let m = (d / 100.0 + 0.5) as u32;
            let mut dg = [0u8; 8]; let mut k = 0; let mut u = m;
            if u == 0 { dg[0] = b'0'; k = 1; }
            while u > 0 && k < 8 { dg[k] = b'0' + (u % 10) as u8; u /= 10; k += 1; }
            while k > 0 { k -= 1; t[n] = dg[k]; n += 1; }
            t[n] = b' '; t[n + 1] = b'm';
        }
        None => { t[0] = b'-'; t[1] = b'-'; }
    }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    ov_draw_pos(g, hdc, &t, Some(r[2] as f32 * 0.515), Some(r[3] as f32 * 0.58), crate::slowmo::HUD_TEXT, 0.8);
}
