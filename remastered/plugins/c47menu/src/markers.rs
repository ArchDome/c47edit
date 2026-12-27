//! c47menu: Silent / Badass Assassin markers in the level list (PROPOSAL_META_PROGRESSION phase 2; needs `profiles`).
//!
//! On the stock level list (StateSelectLevel: 12+ row buttons left of x 300 in the 640x480 layout) two small icons
//! sit in the white margin left of each mission's name (layout x 13 and 29): a red ring with a cross mark (Silent Assassin) and a pistol
//! silhouette (Badass Assassin). Earned on any difficulty (progress.ini [<tag>] SA_<d> / BA_<d>, profiles.rs) = in
//! colour, else a light grey. The pointer over an icon shows "Silent Assassin - Professional (highest rating)" (the
//! highest difficulty it was earned on) or "... - not earned yet" beside it. Shapes drawn by the mod (GL), no art.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

/// The level list's order (the game's mission order; checkpoint.rs LEVEL_ROWS).
const ROWS: [&[u8]; 13] = [b"C0_1", b"C1_1", b"C1_2", b"C1_3", b"C1_4", b"C4_1", b"C4_2", b"C4_3", b"C3_1", b"C2_1",
    b"C2_2", b"C5_1", b"C5_2"];
const DIFF: [&[u8]; 3] = [b"Easy\0", b"Normal\0", b"Professional\0"];
static mut EARNED: [[i8; 2]; 13] = [[-1; 2]; 13];    // per row: SA, BA = the highest difficulty earned (-1 none)
static mut READ_AT: u32 = 0;
type FnGlBegin = unsafe extern "system" fn(u32);
type FnGlV2 = unsafe extern "system" fn(f32, f32);
type FnGlBlend = unsafe extern "system" fn(u32, u32);
static mut MG: [usize; 5] = [0; 5];
/// For tests: [0] frames drawn, [1] rows found, [2] SA rows lit, [3] BA rows lit, [4] hover: row + 1 | kind << 8,
/// [5] frames the shop page was seen (no markers there)
#[no_mangle]
pub static mut c47menu_markers: [u32; 8] = [0; 8];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_markers) as *mut u32).add(i) }

/// The row buttons' centres (layout units), top to bottom; 0 = not the level list.
unsafe fn rows(nv: &Nav, out: &mut [(f32, f32); 16]) -> usize {
    let vt = rl(nv, VT_BUTTON);
    let mut n = 0usize;
    let mut shop = false;
    for_objects(nv, &mut |b| {
        if u32at(b) != vt || u32at(b + 0x3c) as usize & SHOWN == 0 { return; }
        // The laptop shop (StateEquipment) has the same layout: a column of row checkboxes ("Checkbutton_<item>",
        // dual_buy.rs) left of x 300. Playtest 030: the markers were drawn there and vanished once the list scrolled
        // (fewer than 12 rows left in the band). The markers are per mission, so never on that page.
        let nm = u32at(b + 0x34);
        if ok(nm, 12) && core::slice::from_raw_parts(nm as *const u8, 12) == b"Checkbutton_" { shop = true; }
        if n >= 16 { return; }
        let (ox, oy, _) = ancestry(nv, b);
        let (x, y) = (f32at(b + 8) + ox + f32at(b + 0x20), f32at(b + 0xc) + oy + f32at(b + 0x24));
        if x < 300.0 && y > 150.0 && y < 430.0 { out[n] = (x, y); n += 1; }   // (the last row: y ~404)
    });
    if shop { *dbg(5) += 1; return 0; }
    if n < 12 { return 0; }
    let r = &mut out[..n];
    r.sort_unstable_by(|a, b| a.1.partial_cmp(&b.1).unwrap_or(core::cmp::Ordering::Equal));
    n
}

/// Read progress.ini again (at most once a second).
unsafe fn refresh(now: u32) {
    if READ_AT != 0 && now.wrapping_sub(READ_AT) < 1000 { return; }
    READ_AT = now.max(1);
    let e = &mut *core::ptr::addr_of_mut!(EARNED);
    for (i, tag) in ROWS.iter().enumerate() {
        let mut sect = Buf::new(); sect.s(tag);
        for (j, kind) in [b"SA_", b"BA_"].iter().enumerate() {
            e[i][j] = -1;
            for d in 0..3u32 {
                let mut k = Buf::new(); k.s(*kind).u(d);
                if pf_ini_get(b"progress.ini\0", &sect.b, &k.b, 0) != 0 { e[i][j] = d as i8; }
            }
        }
    }
}

static MK_CF: AtomicUsize = AtomicUsize::new(0);   // CUI_FRAMES at the last mk_draw
/// Overlay (SwapBuffers): the markers while the level list is up and a profile is picked.
pub(crate) unsafe fn mk_draw(g: &Gl, hdc: usize) {
    if PF_ON.load(SeqCst) == 0 || pf_current_name()[0] == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    // a3-frame: mission frames being drawn (items.rs CUI_FRAMES moved since the last call) = no level list: no row scan
    // of the whole object table each frame in a mission
    let cf = CUI_FRAMES.load(SeqCst);
    if MK_CF.swap(cf, SeqCst) != cf { return; }
    let mut rw = [(0f32, 0f32); 16];
    let n = rows(nv, &mut rw);
    *dbg(1) = n as u32;
    if n == 0 { return; }
    let now = match TICKS { Some(t) => t(), None => 0 };
    refresh(now);
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 320 || r[3] < 240 { return; }
    if MG[0] == 0 {
        let gl = module(b"opengl32.dll");
        let names: [&[u8]; 5] = [b"glBegin", b"glEnd", b"glVertex2f", b"glBlendFunc", b"glEnable"];
        for i in 0..5 { MG[i] = export(gl, names[i]); }
        if MG.iter().any(|&f| f == 0) { MG[0] = 0; return; }
    }
    let begin: FnGlBegin = core::mem::transmute(MG[0]);
    let end: FnGl0 = core::mem::transmute(MG[1]);
    let v: FnGlV2 = core::mem::transmute(MG[2]);
    let blend: FnGlBlend = core::mem::transmute(MG[3]);
    let enable: FnGl1 = core::mem::transmute(MG[4]);
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    let s = if cw / 640.0 < ch / 480.0 { cw / 640.0 } else { ch / 480.0 };
    let (ox, oy) = ((cw - 640.0 * s) * 0.5, (ch - 480.0 * s) * 0.5);
    let sx = |x: f32| ox + x * s;
    let sy = |y: f32| ch - (oy + y * s);                                 // layout y down -> GL y up
    (g.push_attrib)(0x000f_ffff);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, r[2], r[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2); blend(0x0302, 0x0303);
    let e = &*core::ptr::addr_of!(EARNED);
    let (mut lit_sa, mut lit_ba) = (0u32, 0u32);
    let grey = (0.80, 0.80, 0.80, 0.9);
    for i in 0..n.min(13) {
        let cy = rw[i].1;
        // Silent Assassin: a red ring with a cross mark (the game's emblem red), at layout x 14
        let (x0, y0, rad) = (sx(13.0), sy(cy), 6.5 * s);
        let c = if e[i][0] >= 0 { lit_sa += 1; (0.70, 0.08, 0.06, 0.95) } else { grey };
        (g.color)(c.0, c.1, c.2, c.3);
        begin(8);                                                        // GL_QUAD_STRIP ring
        for k in 0..=24 {
            let (sn, cs) = sincos(k as f32 * 6.2831853 / 24.0);
            v(x0 + cs * rad, y0 + sn * rad); v(x0 + cs * rad * 0.62, y0 + sn * rad * 0.62);
        }
        end();
        let t = rad * 0.16;
        begin(7); v(x0 - t, y0 - rad * 0.5); v(x0 + t, y0 - rad * 0.5); v(x0 + t, y0 + rad * 0.5); v(x0 - t, y0 + rad * 0.5); end();
        begin(7); v(x0 - rad * 0.5, y0 - t); v(x0 + rad * 0.5, y0 - t); v(x0 + rad * 0.5, y0 + t); v(x0 - rad * 0.5, y0 + t); end();
        // Badass Assassin: a pistol (slide, barrel to the right, grip down-left), silver / dark, at layout x 28
        let (px, py, u) = (sx(29.0), sy(cy), s * 1.15);
        let c = if e[i][1] >= 0 { lit_ba += 1; (0.42, 0.44, 0.48, 0.95) } else { grey };
        (g.color)(c.0, c.1, c.2, c.3);
        begin(7); v(px - 6.0 * u, py + 1.0 * u); v(px + 7.0 * u, py + 1.0 * u); v(px + 7.0 * u, py + 3.5 * u); v(px - 6.0 * u, py + 3.5 * u); end();
        begin(7); v(px - 6.0 * u, py + 1.2 * u); v(px - 2.5 * u, py + 1.2 * u); v(px - 3.5 * u, py - 4.5 * u); v(px - 6.8 * u, py - 4.5 * u); end();
        begin(4); v(px - 2.5 * u, py + 1.0 * u); v(px - 0.5 * u, py + 1.0 * u); v(px - 2.2 * u, py - 1.2 * u); end();   // trigger guard
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
    *dbg(0) += 1; *dbg(2) = lit_sa; *dbg(3) = lit_ba;
    // the pointer over an icon: its label beside it
    *dbg(4) = 0;
    if let Some((_, mx, my, _)) = pointer(nv) {
        for i in 0..n.min(13) {
            let cy = rw[i].1;
            if (my - cy).abs() > 7.0 { continue; }
            let kind = if (mx - 13.0).abs() <= 7.0 { 0 } else if (mx - 29.0).abs() <= 8.0 { 1 } else { continue };
            *dbg(4) = (i as u32 + 1) | (kind as u32) << 8;
            let mut t = Buf::new();
            t.s(if kind == 0 { b"Silent Assassin - " } else { b"Badass Assassin - " });
            let d = e[i][kind];
            if d < 0 { t.s(b"not earned yet"); } else { t.s(&DIFF[d as usize][..DIFF[d as usize].len() - 1]); if d == 2 { t.s(b" (highest rating)"); } }
            t.s(b"\0");
            let fh = { let f = (r[3] / 24) as f32; if f < 14.0 { 14.0 } else { f } };
            ov_draw_pos(g, hdc, &t.b, Some(sx(40.0)), Some(oy + (cy + 14.0) * s), (0.15, 0.15, 0.15), 10.0 * s / fh);
            break;
        }
    }
}

#[no_mangle]
pub extern "system" fn c47menu_markers_reread() -> u32 { unsafe { READ_AT = 0; } 1 }
