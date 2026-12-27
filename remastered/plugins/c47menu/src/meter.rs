//! c47menu: the suspicion meter on screen (suspicion.rs keeps the values; drawn from overlay.rs ov_swap, OpenGL).
//! Owner 2026-12-14: a bar at the bottom left (right of the SA circle) + a warning triangle (playtest 030: vertical,
//! beside the slow-mo bar - hud_bar_slot); the bearing below is kept for tests only. (Was: a half disc at the top whose point aimed at the top watcher (0 = straight ahead of 47,
//! + = to his right, clockwise on screen); white -> yellow with s; full: flashes for 1 s, then solid yellow while
//! that watcher stays alerted (spec 7: yellow only). A small glyph inside shows the reason (zone: a door, weapon: a
//! pistol, body: a lying figure, action: a chevron, disguise: a mask). Hidden on Professional or SuspicionMeter=0.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

/// For tests: [0] frames drawn, [1] needle degrees (signed, + = right of ahead), [2] fill x1000, [3] reason,
/// [4] frames hidden by the settings, [5] full-flash frames, [6] direction arrows drawn last frame
#[no_mangle]
pub static mut c47menu_meter: [i32; 8] = [0; 8];
unsafe fn mdbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_meter) as *mut i32).add(i) }
/// For tests (Q47): the arrows drawn last frame - [0] count, then per arrow i (up to 8): [1 + 3i] the watcher's
/// track-link object, [2 + 3i] the arrow's angle in degrees x 10 (0 = up, + = clockwise / right), [3 + 3i] his fill x1000;
/// [31] the frame's pixel ratio across / up of a camera-space unit x 10000 (playtest.rs pt_px_ratio)
#[no_mangle]
pub static mut c47menu_arrows: [i32; 32] = [0; 32];
type FnGlBegin = unsafe extern "system" fn(u32);
type FnGlV2 = unsafe extern "system" fn(f32, f32);
type FnGlBlend = unsafe extern "system" fn(u32, u32);
type FnGlWidth = unsafe extern "system" fn(f32);
static mut MG: [usize; 6] = [0; 6];                    // glBegin glEnd glVertex2f glEnable glBlendFunc glLineWidth
static mut FULL_SINCE: f32 = -1.0;
/// Which way is right: +1 if a watcher on 47's right gives a positive needle. The game's world is mirrored (det -1), so
/// counter-clockwise in atan2(z, x) is 47's LEFT: owner playtest 039/040 saw every arrow on the wrong side with +1.
pub(crate) const SUS_SIDE: f32 = -1.0;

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

/// The bottom-left HUD bars (playtest 030: the slow-mo and suspicion bars overlapped; both vertical now, side by side):
/// slot 0 = suspicion, 1 = slow-mo. Window pixels, y down: (x0, y0 top, x1, y1 bottom). Right of the SA circle
/// (rating.rs rt_circle: centre ch/14 from the left and bottom edges, radius ch/48 -> its right edge at 0.092 ch);
/// bottoms level with the circle's; `size` scales the height only, so the two never move into each other.
pub(crate) fn hud_bar_slot(ch: f32, slot: usize, size: f32) -> (f32, f32, f32, f32) {
    let (w, gap) = (ch * 0.03, ch * 0.022);
    let x0 = ch * 0.125 + slot as f32 * (w + gap);
    let y1 = ch - ch * 0.05;
    (x0, y1 - ch * 0.26 * size, x0 + w, y1)
}
/// For tests: the last drawn boxes (window px, y down): 0 suspicion bar, 1 its warning triangle, 2 the slow-mo bar,
/// 3 its "SLOW-MO" label (estimated as ov_draw_pos sizes it), 4 the debug stats column (rating.rs rt_mini).
static mut BAR_RECTS: [[f32; 4]; 5] = [[0.0; 4]; 5];
pub(crate) fn hud_bar_note(i: usize, r: [f32; 4]) { unsafe { if i < 5 { (*core::ptr::addr_of_mut!(BAR_RECTS))[i] = r; } } }
/// Test export: copies the 4 boxes (16 floats) to `out`.
#[no_mangle]
pub extern "system" fn c47menu_hud_bar_rects(out: *mut f32) -> usize {
    unsafe { if !out.is_null() { core::ptr::copy_nonoverlapping(core::ptr::addr_of!(BAR_RECTS) as *const f32, out, 20); } }
    5
}
/// Test switch: draw the suspicion meter at 60 % even with nobody noticing 47 (screenshots of both bars at once).
pub(crate) static SUS_PREVIEW: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_sus_preview(on: usize) -> usize { SUS_PREVIEW.swap(on, SeqCst) }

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
    sp_tick(nv, now);                                                    // spotting.rs: camo / blending in
    sp_draw(g, hdc);
    let preview = SUS_PREVIEW.load(SeqCst) != 0;
    let (s, wp, reason, full) = match sus_top() {
        Some(t) => t,
        None if preview => (0.6, [0.0; 3], 0, false),
        None => { FULL_SINCE = -1.0; return; }
    };
    let hero = sus_hero_ptr(nv);
    if hero == 0 { return; }
    let needle = if preview { 0.0 } else { sus_bearing(hero, wp) };
    *mdbg(1) = needle as i32; *mdbg(2) = (s * 1000.0) as i32; *mdbg(3) = reason as i32;
    if SUS_METER.load(SeqCst) == 0 || SUS_DIFF.load(SeqCst) == 2 { *mdbg(4) += 1; return; }
    if HUD_OFF.load(SeqCst) == 1 { *mdbg(4) += 1; return; }          // F4: HUD off (the meter keeps counting above)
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
    let tune = dt();                                                     // detection.rs: size / place / flash ([Detection])
    let rad = ch / 16.0 * tune.meter_size;
    let (cx, cy) = (cw / 2.0, ch - ch * tune.meter_top - rad);
    if full { if FULL_SINCE < 0.0 { FULL_SINCE = now; } } else { FULL_SINCE = -1.0; }
    if full && now - FULL_SINCE < tune.meter_flash {                                  // full: flash for 1 s (8 Hz), then solid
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
    // owner (FIXES "REMOVE ... the directional suspicion ARROW"): a bar at the bottom left that fills as 47 is
    // noticed and glows red, full = spotted; a warning triangle beside it while anyone is noticing him
    let _ = (cx, cy);
    let k = if full { 1.0 } else { s };
    // playtest 030: vertical, beside the slow-mo bar (hud_bar_slot), filling bottom up; GL y is up here
    let (sx0, sy0, sx1, sy1) = hud_bar_slot(ch, 0, tune.meter_size);
    let (bx, by, bw, bh) = (sx0, ch - sy1, sx1 - sx0, sy1 - sy0);       // left, bottom, width, height (GL)
    let quad = |x0: f32, y0: f32, x1: f32, y1: f32| { begin(7); v(x0, y0); v(x1, y0); v(x1, y1); v(x0, y1); end(); };
    let (cr, cg, cb) = (1.0, 1.0 - 0.8 * k, 1.0 - 0.9 * k);              // white -> red
    if full {                                                            // the glow: a soft red margin
        (g.color)(1.0, 0.1, 0.05, 0.35);
        let m = bw * 0.3;
        quad(bx - m, by - m, bx + bw + m, by + bh + m);
    }
    (g.color)(0.0, 0.0, 0.0, 0.55); quad(bx, by, bx + bw, by + bh);       // the empty bar
    (g.color)(cr, cg, cb, 0.9); quad(bx, by, bx + bw, by + bh * k.clamp(0.0, 1.0));
    (g.color)(1.0, 1.0, 1.0, 0.6); width(1.0);                            // its frame
    begin(2); v(bx, by); v(bx + bw, by); v(bx + bw, by + bh); v(bx, by + bh); end();
    // the warning triangle with "!", above the bar
    let t = bw * 1.6; let (tx, ty) = (bx + bw * 0.5, by + bh + bw * 0.5 + t * 0.45);
    (g.color)(cr, cg, cb, 0.95);
    begin(4); v(tx - t * 0.55, ty - t * 0.45); v(tx + t * 0.55, ty - t * 0.45); v(tx, ty + t * 0.55); end();
    (g.color)(0.1, 0.1, 0.1, 0.9);
    quad(tx - t * 0.06, ty - t * 0.05, tx + t * 0.06, ty + t * 0.32);
    quad(tx - t * 0.06, ty - t * 0.3, tx + t * 0.06, ty - t * 0.18);
    let m = if full { bw * 0.3 } else { 0.0 };
    hud_bar_note(0, [bx - m, sy0 - m, bx + bw + m, sy1 + m]);
    hud_bar_note(1, [tx - t * 0.55, ch - (ty + t * 0.55), tx + t * 0.55, ch - (ty - t * 0.45)]);
    let _ = reason;
    // playtest 038 owner: "add back in detection arrows ... know who's detecting me from what direction". One arrow per
    // watcher noticing 47, on a ring around the screen centre, white -> red with that watcher's own fill.
    // [Menu] DetectionArrows=0 hides them. Q47 (playtest 041): "not quite pointing exactly at the person ... pointing to the
    // character relative to the screen position" - each arrow points where he is ON SCREEN (playtest.rs pt_screen_dir:
    // the camera's view, not 47's facing, which drifted whenever the camera wasn't straight behind him; behind the
    // camera it shows his side). "Once detection happens, these arrows should go away too, unless it's a new person
    // that hasn't spotted 47 yet": a watcher whose meter is full (he spotted 47) has none.
    // DetectionArrows=2: the playtest 038 arrows (by 47's facing, full watchers too); 3: the first Q47 arrows (a watcher
    // behind the camera not folded into the bottom half) - both for tests (mutate.py) only.
    let old = SUS_ARROWS.load(SeqCst) == 2;
    let fold = SUS_ARROWS.load(SeqCst) != 3;
    let mut shown = 0;
    let arr = core::ptr::addr_of_mut!(c47menu_arrows) as *mut i32;
    if SUS_ARROWS.load(SeqCst) != 0 && !preview {
        let ring = ch * 0.22 * tune.meter_size.max(0.5);
        let a = ch * 0.03;
        let (ccx, ccy) = (cw / 2.0, ch / 2.0);
        for x in (*core::ptr::addr_of!(WATCH)).iter() {
            if x.tlo == 0 || x.s <= 0.001 || (x.full && !old) { continue; }
            // aim at his chest (pos = his feet), as the player sees him
            let ang = match pt_screen_dir([x.pos[0], x.pos[1] + 120.0, x.pos[2]], cw, ch, fold) {
                Some((dx, dy)) if !old && (dx != 0.0 || dy != 0.0) => atan2(dx, dy) * 57.29578,
                _ => sus_bearing(hero, x.pos),
            };
            *arr.add(1 + 3 * shown as usize) = x.tlo as i32; *arr.add(2 + 3 * shown as usize) = (ang * 10.0) as i32;
            *arr.add(3 + 3 * shown as usize) = (x.s * 1000.0) as i32;
            let (sn, cs) = sincos(-ang / 57.29578);
            let pt = |px: f32, py: f32| (ccx + px * cs - py * sn, ccy + px * sn + py * cs);
            let k = if x.full { 1.0 } else { x.s.clamp(0.0, 1.0) };
            (g.color)(1.0, 1.0 - 0.85 * k, 1.0 - 0.95 * k, 0.35 + 0.6 * k);
            begin(4);                                                    // a chevron-like wedge: tip out, base in
            let (x0, y0) = pt(0.0, ring + a * 1.2); v(x0, y0);
            let (x1, y1) = pt(-a, ring); v(x1, y1);
            let (x2, y2) = pt(a, ring); v(x2, y2);
            end();
            shown += 1;
            if shown >= 8 { break; }
        }
    }
    *mdbg(6) = shown; *arr = shown; *arr.add(31) = (pt_px_ratio(cw, ch) * 10000.0) as i32;
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
    *mdbg(0) += 1;
}

/// Test export: forces the engine debug var (the debug stats column, rating.rs rt_mini) on (1) / off (0).
#[no_mangle]
pub extern "system" fn c47menu_rt_debug(on: usize) -> usize {
    unsafe { let v = ip_debug_var(); if v == 0 { return 0; } (v as *mut f32).write_unaligned(on as f32); 1 }
}
