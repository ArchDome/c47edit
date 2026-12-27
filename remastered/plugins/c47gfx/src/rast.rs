//! c47gfx: the renderer's polygon rasteriser table (tasks/notes/re-lighting.md on branch re-objectives; graphics-research.md section 12).
//!
//! RenderOpenGL draws most of the scene as immediate-mode polygons: one of 79 rasterisers per polygon, chosen by the face-flag key
//! (0x20 textured, 0x80 lightmapped, 0x100 per-vertex colour, 0x200 alpha test ...). The table {key, function} sits at 0x0fba2df8;
//! 0xfb828c0 copies it into a lookup array (power-of-two size, indexed by key, pointer at device + 0xa0a) and the per-polygon call at
//! 0xfb74480 is `call [array + key * 4]` with ecx = the polygon record, edx = "state already set" (all 79 end in a plain ret: fastcall,
//! no stack arguments). Polygon record: +4 vertex count, +8 packed ARGB (flat polygons: key 0x6 / 0x800), +0xc texture; the vertices are in
//! the scratch buffer whose pointer is at 0x0fbbd... [0xfbb2df8], stride 0x3c: +0x00 position, +0x10 UV0, +0x20 UV1, +0x28 RGB(A) floats.
//!
//! This module replaces entries of the lookup array with counting / remapping wrappers (a wrapper per key, one aligned store each; the
//! originals are called unchanged afterwards). Three independent, default-off features (ini [Light], env for tests):
//!  * P0 probe (Probe=1 / C47GFX_RASTPROBE=1): per key polygon and vertex counts, min / max / mean of the vertex colours of the colour
//!    keys, alpha min / max / mean of the flat keys 0x6 / 0x800. Read with c47gfx_rast(i) (tools/re/probe_rast.py).
//!  * P1 character light (CharLight=1|2|3 / C47GFX_CHARLIGHT=1): the CPU-lit polygons (colour keys without lightmap bits: characters,
//!    vertex-lit props) get their vertex colours remapped before drawing: soften toward the polygon's mean, saturation, ambient floor, gain.
//!    1 = soft, 2 = bright, 3 = custom from CharAmbient / CharGain / CharSoften / CharSaturation.
//!  * P2 shadow strength (ShadowSoft=1 / C47GFX_SHADOWSOFT=1, ShadowAlpha = percent): the character shadow polygons (key 0x2321: HitmanDlc
//!    0xfd8ec30 builds them from the caster's triangles projected away from each light by 0xfd8d260) get their vertex alpha (+0x34) scaled.
//!  * P3 alpha-tested depth ([Post] AlphaDepth=1 default / C47GFX_ALPHADEPTH): see ZW below.
//!  * P3b alpha-to-coverage for alpha-tested polygons with MSAA ([Post] AlphaCoverage=1 default / C47GFX_A2C): see A2C.
//! The array is found through the device pointer (captured by post.rs's BeginView hook, which rast asks for) and verified against the
//! table before anything is written; an unknown layout means nothing is touched.
use crate::*;
use core::sync::atomic::{AtomicUsize, AtomicI32, Ordering::SeqCst};

const RGL_PREF: usize = 0x0fb7_0000;
const TABLE: usize = 0x0fba_2df8;                    // 79 x {key u32, function u32}
const VBUF_PTR: usize = 0x0fbb_2df8;                 // pointer to the vertex scratch buffer (stride 0x3c)
const N: usize = 79;
const KEYS: [u32; N] = [0x8, 0x108, 0x10a, 0x808, 0x100, 0x1, 0x1000, 0x101, 0x20, 0x220, 0x227, 0x21, 0x1020, 0x1227, 0x120, 0x320, 0x327, 0x121, 0x1120, 0x1121, 0x1320, 0x1327, 0x80, 0x280, 0x81, 0x180, 0x380, 0x181, 0x1180, 0x281, 0xa0, 0x2a0, 0x2a7, 0xa1, 0x10a0, 0x1a0, 0x3a0, 0x3a7, 0x1a1, 0x11a0, 0x10a1, 0x12a0, 0x12a7, 0x11a1, 0x13a0, 0x10, 0x210, 0x310, 0x211, 0x11, 0x41, 0x2, 0x102, 0x12, 0xa2, 0x2a2, 0x22, 0x82, 0x122, 0x112, 0x1122, 0x10a2, 0x84, 0xa4, 0x1124, 0x10a4, 0x2101, 0x2321, 0x4a0, 0x34, 0x36, 0x920, 0x8a0, 0x6, 0x800, 0x231, 0x2b1, 0x331, 0x0];

// ---- shadow builder probe: count calls of HitmanDlc 0xfd8ec30 (builds the 0x2321 shadow polygons) with a 5-byte jump detour
static SHCALLS: AtomicUsize = AtomicUsize::new(0);
static SHPOLYS: AtomicUsize = AtomicUsize::new(0);
static SHINST: AtomicUsize = AtomicUsize::new(0);
static SHPROBE: AtomicUsize = AtomicUsize::new(0);
static mut TRAMP: [u8; 32] = [0; 32];

unsafe extern "C" fn sh_hook(p: usize) {
    SHCALLS.fetch_add(1, SeqCst);
    if p > 0x10000 { SHPOLYS.fetch_add(u32at(p), SeqCst); }
    let t: unsafe extern "C" fn(usize) = core::mem::transmute(core::ptr::addr_of!(TRAMP) as usize);
    t(p)
}

unsafe fn shprobe_install() {
    if SHPROBE.load(SeqCst) == 0 || SHINST.load(SeqCst) != 0 { return; }
    let d = module(b"hitmandlc.dlc"); if d == 0 { return; }
    let site = rl(0x0fd8_ec30, DLC_PREF, d);
    let want = [0x55u8, 0x8b, 0xec, 0xb8, 0xbc, 0x10, 0x00, 0x00];
    for i in 0..8 { if *((site + i) as *const u8) != want[i] { SHINST.store(2, SeqCst); return; } }
    let tr = core::ptr::addr_of_mut!(TRAMP) as usize;
    let mut old = 0u32;
    if VPROT.map_or(0, |vp| vp(tr as *mut u8, 32, 0x40, &mut old)) == 0 { SHINST.store(3, SeqCst); return; }
    for i in 0..8 { *((tr + i) as *mut u8) = want[i]; }
    *((tr + 8) as *mut u8) = 0xe9; put32(tr + 9, ((site + 8) as i64 - (tr + 13) as i64) as i32);
    let mut j = [0u8; 8]; j[0] = 0xe9;
    let rel = (sh_hook as usize as i64 - (site + 5) as i64) as i32; j[1..5].copy_from_slice(&rel.to_le_bytes()); j[5] = 0x90; j[6] = 0x90; j[7] = 0x90;
    if patch(site, &want, &j) { SHINST.store(1, SeqCst); } else { SHINST.store(4, SeqCst); }
}

static PROBE: AtomicUsize = AtomicUsize::new(0);
static CHAR: AtomicUsize = AtomicUsize::new(0);      // 0 off, 1 soft, 2 bright, 3 custom
static SHSOFT: AtomicUsize = AtomicUsize::new(0);
static DEV: AtomicUsize = AtomicUsize::new(0);
static STATUS: AtomicUsize = AtomicUsize::new(0);    // bit0 table matches, bit1 device seen, bit2 lookup array verified, bit3 wrappers in
static REINST: AtomicUsize = AtomicUsize::new(0);
static REMAPPED: AtomicUsize = AtomicUsize::new(0);
static SHALTERED: AtomicUsize = AtomicUsize::new(0);
static BASE: AtomicUsize = AtomicUsize::new(0);      // RenderOpenGL base the originals were read for
static ARRAY: AtomicUsize = AtomicUsize::new(0);
static CALLS: [AtomicUsize; N] = [const { AtomicUsize::new(0) }; N];
static VERTS: [AtomicUsize; N] = [const { AtomicUsize::new(0) }; N];
static VCOL: [AtomicUsize; N] = [const { AtomicUsize::new(0) }; N];       // vertices whose colour (or the polygon alpha) was sampled
static CMIN: [AtomicI32; N] = [const { AtomicI32::new(i32::MAX) }; N];
static CMAX: [AtomicI32; N] = [const { AtomicI32::new(i32::MIN) }; N];
static CSUM: [AtomicUsize; N] = [const { AtomicUsize::new(0) }; N];
static mut ORIG: [usize; N] = [0; N];
// custom / preset parameters (percent): ambient floor, gain, soften, saturation; shadow alpha percent
static CL: [AtomicUsize; 4] = [AtomicUsize::new(0), AtomicUsize::new(100), AtomicUsize::new(0), AtomicUsize::new(100)];
static SH_ALPHA: AtomicUsize = AtomicUsize::new(60);
// P3 alpha-tested depth ([Post] AlphaDepth, default 1): the engine draws some alpha-tested materials (C1_4's hanging cloth
// banners) with depth writes off, so a banner drawn later shows through a nearer one, and AO / depth haze (they read the depth
// buffer) shade them with the geometry behind (playtest 022: see-through banners). An alpha-tested polygon (key bit 0x200, not
// the 0x2000 shadows) drawn with depth writes off gets them on for its draw: the cut-out texels still fail the alpha test.
static ZW: AtomicUsize = AtomicUsize::new(0);
static ZW_N: AtomicUsize = AtomicUsize::new(0);
const ZWRITE_BYTE: usize = 0x0fbb_d5d8;             // RenderOpenGL's cached glDepthMask state (SetDepthWrite, device slot 0x120)
static mut DEPTHMASK: usize = 0;
fn zw_key(key: u32) -> bool { key & 0x200 != 0 && key & 0x2000 == 0 }
unsafe fn zw_draw(i: usize, rec: usize, flag: usize) -> bool {
    let b = BASE.load(SeqCst); if b == 0 || b == usize::MAX { return false; }
    if *(rl(ZWRITE_BYTE, RGL_PREF, b) as *const u8) != 0 { return false; }
    if DEPTHMASK == 0 { DEPTHMASK = export(module(b"opengl32.dll"), b"glDepthMask"); if DEPTHMASK == 0 { return false; } }
    let dm: unsafe extern "system" fn(u8) = core::mem::transmute(DEPTHMASK);
    dm(1); (core::mem::transmute::<usize, Raster>(ORIG[i]))(rec, flag); dm(0);
    ZW_N.fetch_add(1, SeqCst);
    true
}

// P3b alpha-to-coverage ([Post] AlphaCoverage=1 default / C47GFX_A2C; percent cut C47GFX_A2C_REF): with ScreenSway the
// camera moves by sub-pixel amounts all the time, so an alpha-tested texel on a leaf card's edge is cut in one frame and drawn
// in the next (playtest 022: C1_4's street trees flicker "even standing still"; AlphaDepth took ~2/3 of it: draw order).
// With multisampling live (pixfmt::ms_live: MSAA on, a 3D view) an alpha-tested polygon is drawn with
// GL_SAMPLE_ALPHA_TO_COVERAGE: a pixel whose filtered alpha is just over the cut gets only part of its samples, so the edges
// fade and move smoothly instead of flipping whole pixels. The cut stays the engine's GREATER 0.5 (A2C_REF %, test env
// C47GFX_A2C_REF): measured at the C1_4 tree (scratch/probe_banner_alpha.py EARLY=1, 8 frame pairs, pixels jumping > 30):
// no A2C 89, cut 50 % 7, cut 10 % 8 but a dark band by a pillar for a frame (a texture's faint fringe drawn), cut 30 % ~700 a
// frame elsewhere. Depth writes as AlphaDepth decides. GREATER 0.5 is set again after the draw.
static A2C: AtomicUsize = AtomicUsize::new(0);
static A2C_N: AtomicUsize = AtomicUsize::new(0);
static A2C_REF: AtomicUsize = AtomicUsize::new(50);
static mut GLEN: usize = 0;
static mut GLDIS: usize = 0;
static mut GLAF: usize = 0;
unsafe fn a2c_draw(i: usize, rec: usize, flag: usize) -> bool {
    if !crate::pixfmt::ms_live() { return false; }
    let b = BASE.load(SeqCst); if b == 0 || b == usize::MAX { return false; }
    if GLAF == 0 {
        let gl = module(b"opengl32.dll");
        GLEN = export(gl, b"glEnable"); GLDIS = export(gl, b"glDisable"); GLAF = export(gl, b"glAlphaFunc");
        if DEPTHMASK == 0 { DEPTHMASK = export(gl, b"glDepthMask"); }
        if GLEN == 0 || GLDIS == 0 || GLAF == 0 || DEPTHMASK == 0 { GLAF = 0; return false; }
    }
    let en: unsafe extern "system" fn(u32) = core::mem::transmute(GLEN);
    let dis: unsafe extern "system" fn(u32) = core::mem::transmute(GLDIS);
    let af: unsafe extern "system" fn(u32, f32) = core::mem::transmute(GLAF);
    let dm: unsafe extern "system" fn(u8) = core::mem::transmute(DEPTHMASK);
    let zw = ZW.load(SeqCst) != 0 && *(rl(ZWRITE_BYTE, RGL_PREF, b) as *const u8) == 0;
    en(0x809e);                                                     // GL_SAMPLE_ALPHA_TO_COVERAGE
    let r = A2C_REF.load(SeqCst);                                   // 50 = the engine's own cut: its alpha state untouched
    if r != 50 { af(0x204, r as f32 / 100.0); }                     // GL_GREATER
    if zw { dm(1); }
    (core::mem::transmute::<usize, Raster>(ORIG[i]))(rec, flag);
    if zw { dm(0); ZW_N.fetch_add(1, SeqCst); }
    if r != 50 { af(0x204, 0.5); }
    dis(0x809e);
    A2C_N.fetch_add(1, SeqCst);
    true
}

type Raster = unsafe extern "fastcall" fn(usize, usize);

fn vertex_colour_key(key: u32) -> bool { key & 0x100 != 0 }
/// CPU-lit characters / props: a vertex colour and no lightmap bits (0xC0), no wire / point (0x8) variants.
fn char_key(key: u32) -> bool { key & 0x100 != 0 && key & 0xC0 == 0 && key & 0x8 == 0 }
fn flat_key(key: u32) -> bool { key == 0x6 || key == 0x800 }
/// The projected character shadows: HitmanDlc 0xfd8ec30 builds polygons with flags 0x2321 (textured + per-vertex colour + alpha test / blend, shadow bit 0x2000),
/// a shadow texture and a per-vertex alpha = intensity x the caster's opacity; 0xfd8d260 projects the caster triangles away from each light.
fn shadow_key(key: u32) -> bool { key == 0x2321 }

pub(crate) unsafe fn vbuf() -> usize { let b = BASE.load(SeqCst); if b == 0 { 0 } else { u32at(rl(VBUF_PTR, RGL_PREF, b)) } }

unsafe fn sample(n: usize, key: u32, idx: usize, rec: usize) {
    let cnt = u32at(rec + 4) as usize;
    CALLS[idx].fetch_add(1, SeqCst); VERTS[idx].fetch_add(cnt.min(64), SeqCst);
    let mut add = |milli: i32| {
        VCOL[idx].fetch_add(1, SeqCst); CSUM[idx].fetch_add(milli.max(0) as usize, SeqCst);
        if milli < CMIN[idx].load(SeqCst) { CMIN[idx].store(milli, SeqCst); }
        if milli > CMAX[idx].load(SeqCst) { CMAX[idx].store(milli, SeqCst); }
    };
    let _ = n;
    if flat_key(key) { add((u32at(rec + 8) >> 24) as i32 * 1000); return; }       // alpha 0..255 (x1000)
    if shadow_key(key) {                                                          // the shadow polygons: vertex alpha 0..1 (x1000)
        let b = vbuf();
        if b < 0x10000 || cnt == 0 || cnt > 64 { return; }
        for i in 0..cnt { let a = *((b + 0x3c * i + 0x34) as *const f32); if a.is_finite() { add((a * 1000.0) as i32); } }
        return;
    }
    if vertex_colour_key(key) {
        let b = vbuf();
        if b < 0x10000 || cnt == 0 || cnt > 64 { return; }
        for i in 0..cnt {
            let p = (b + 0x3c * i + 0x28) as *const f32;
            let m = (*p + *p.add(1) + *p.add(2)) / 3.0;
            if m.is_finite() { add((m * 1000.0) as i32); }
        }
    }
}

/// P1: remap the vertex colours of the polygon in the scratch buffer (in place; the buffer is rebuilt for every polygon).
unsafe fn remap(rec: usize) {
    let cnt = u32at(rec + 4) as usize;
    let b = vbuf();
    if b < 0x10000 || cnt == 0 || cnt > 64 { return; }
    let (mut floor, mut gain, mut soft, mut sat) = match CHAR.load(SeqCst) {
        1 => (0.15f32, 1.0f32, 0.50f32, 1.0f32),
        2 => (0.30, 1.15, 0.30, 1.05),
        _ => (CL[0].load(SeqCst) as f32 / 100.0, CL[1].load(SeqCst) as f32 / 100.0, CL[2].load(SeqCst) as f32 / 100.0, CL[3].load(SeqCst) as f32 / 100.0),
    };
    floor = floor.clamp(0.0, 0.9); gain = gain.clamp(0.3, 3.0); soft = soft.clamp(0.0, 1.0); sat = sat.clamp(0.0, 2.0);
    let mut mean = [0.0f32; 3];
    for i in 0..cnt {
        let p = (b + 0x3c * i + 0x28) as *const f32;
        for c in 0..3 { let v = *p.add(c); if !v.is_finite() { return; } mean[c] += v / cnt as f32; }
    }
    for i in 0..cnt {
        let p = (b + 0x3c * i + 0x28) as *mut f32;
        let mut c = [*p, *p.add(1), *p.add(2)];
        for k in 0..3 { c[k] += (mean[k] - c[k]) * soft; }
        let l = 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2];
        for k in 0..3 {
            let v = l + (c[k] - l) * sat;
            let v = (floor + v * (1.0 - floor)) * gain;
            *p.add(k) = v.clamp(0.0, 1.0);
        }
    }
    REMAPPED.fetch_add(1, SeqCst);
}

/// P2: scale the vertex alpha (+0x34 of each vertex in the scratch buffer) of a shadow polygon to ShadowAlpha percent.
unsafe fn shadow_alpha(rec: usize) {
    let cnt = u32at(rec + 4) as usize;
    let b = vbuf();
    if b < 0x10000 || cnt == 0 || cnt > 64 { return; }
    let k = SH_ALPHA.load(SeqCst).min(100) as f32 / 100.0;
    for i in 0..cnt {
        let p = (b + 0x3c * i + 0x34) as *mut f32;
        let a = *p; if a.is_finite() { *p = (a * k).clamp(0.0, 1.0); }
    }
    SHALTERED.fetch_add(1, SeqCst);
}

unsafe extern "fastcall" fn w<const I: usize>(rec: usize, flag: usize) {
    let key = KEYS[I];
    if PROBE.load(SeqCst) != 0 { sample(I, key, I, rec); }
    if crate::stencil::on() && char_key(key) && crate::stencil::key_ok(key) { crate::stencil::capture(rec, vbuf()); }
    if CHAR.load(SeqCst) != 0 && char_key(key) { remap(rec); }
    if SHSOFT.load(SeqCst) != 0 && shadow_key(key) { shadow_alpha(rec); }
    if crate::smooth::on() && crate::smooth::take(I, key, char_key(key), rec, vbuf()) { return; }   // held for smoothing (smooth.rs)
    if A2C.load(SeqCst) != 0 && zw_key(key) && a2c_draw(I, rec, flag) { return; }
    if ZW.load(SeqCst) != 0 && zw_key(key) && zw_draw(I, rec, flag) { return; }
    (core::mem::transmute::<usize, Raster>(ORIG[I]))(rec, flag)
}

/// smooth.rs draws the polygons it held through the original rasteriser of their key.
pub(crate) unsafe fn call_orig(i: usize, rec: usize, flag: usize) { if i < N && ORIG[i] != 0 { (core::mem::transmute::<usize, Raster>(ORIG[i]))(rec, flag) } }

static WRAP: [Raster; N] = [w::<0>, w::<1>, w::<2>, w::<3>, w::<4>, w::<5>, w::<6>, w::<7>, w::<8>, w::<9>, w::<10>, w::<11>, w::<12>, w::<13>, w::<14>, w::<15>, w::<16>, w::<17>, w::<18>, w::<19>, w::<20>, w::<21>, w::<22>, w::<23>, w::<24>, w::<25>, w::<26>, w::<27>, w::<28>, w::<29>, w::<30>, w::<31>, w::<32>, w::<33>, w::<34>, w::<35>, w::<36>, w::<37>, w::<38>, w::<39>, w::<40>, w::<41>, w::<42>, w::<43>, w::<44>, w::<45>, w::<46>, w::<47>, w::<48>, w::<49>, w::<50>, w::<51>, w::<52>, w::<53>, w::<54>, w::<55>, w::<56>, w::<57>, w::<58>, w::<59>, w::<60>, w::<61>, w::<62>, w::<63>, w::<64>, w::<65>, w::<66>, w::<67>, w::<68>, w::<69>, w::<70>, w::<71>, w::<72>, w::<73>, w::<74>, w::<75>, w::<76>, w::<77>, w::<78>];

pub(crate) unsafe fn note_device(d: usize) { if d > 0x10000 { DEV.store(d, SeqCst); } }

unsafe fn env(ge: usize, name: &[u8]) -> Option<usize> {
    let mut b = [0u8; 8];
    let n = (core::mem::transmute::<usize, FnGetEnvA>(ge))(name.as_ptr(), b.as_mut_ptr(), 8) as usize;
    if n == 0 || n >= 8 { return None; }
    let mut v = 0usize; for i in 0..n { if b[i].is_ascii_digit() { v = v * 10 + (b[i] - b'0') as usize; } }
    Some(v)
}

pub(crate) unsafe fn setup(ini: *const u8) {
    let (mut smode, mut salpha) = (0usize, 0usize);
    if let Some(gp) = GPPI {
        if *ini != 0 {
            let s = b"Light\0".as_ptr();
            if gp(s, b"Probe\0".as_ptr(), 0, ini) != 0 { PROBE.store(1, SeqCst); }
            CHAR.store(gp(s, b"CharLight\0".as_ptr(), 0, ini).min(3) as usize, SeqCst);
            CL[0].store(gp(s, b"CharAmbient\0".as_ptr(), 0, ini).min(90) as usize, SeqCst);
            CL[1].store(gp(s, b"CharGain\0".as_ptr(), 100, ini).clamp(30, 300) as usize, SeqCst);
            CL[2].store(gp(s, b"CharSoften\0".as_ptr(), 0, ini).min(100) as usize, SeqCst);
            CL[3].store(gp(s, b"CharSaturation\0".as_ptr(), 100, ini).min(200) as usize, SeqCst);
            if gp(s, b"ShadowSoft\0".as_ptr(), 0, ini) != 0 { SHSOFT.store(1, SeqCst); }
            SH_ALPHA.store(gp(s, b"ShadowAlpha\0".as_ptr(), 60, ini).min(100) as usize, SeqCst);
            // [Light] ShadowVolume / ShadowVolumeAlpha (stencil.rs; build_mod.py writes them from feature stencil_shadows,
            // default 0 = off): never read until gfx-fix 2026-12-22 (bughunt-gfx #8), only env C47GFX_STENCIL worked. The env
            // variables still override (stencil::setup reads them after these). Alpha 0 = stencil.rs's own default (45).
            // (a negative value comes back as a huge u32: off / default, not the wireframe debug mode)
            smode = match gp(s, b"ShadowVolume\0".as_ptr(), 0, ini) { v @ 0..=2 => v as usize, _ => 0 };
            salpha = match gp(s, b"ShadowVolumeAlpha\0".as_ptr(), 0, ini) { v @ 0..=100 => v as usize, _ => 0 };
            smooth::set(gp(s, b"CharSmooth\0".as_ptr(), 0, ini) as usize);
            smooth::set_angle(gp(s, b"CharSmoothAngle\0".as_ptr(), 60, ini) as usize);
            if gp(b"Post\0".as_ptr(), b"AlphaDepth\0".as_ptr(), 1, ini) != 0 { ZW.store(1, SeqCst); }
            if gp(b"Post\0".as_ptr(), b"AlphaCoverage\0".as_ptr(), 1, ini) != 0 { A2C.store(1, SeqCst); }
        }
    }
    let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
    if ge != 0 {
        if env(ge, b"C47GFX_RASTPROBE\0").unwrap_or(0) != 0 { PROBE.store(1, SeqCst); }
        if let Some(v) = env(ge, b"C47GFX_CHARLIGHT\0") { CHAR.store(v.min(3), SeqCst); }
        if env(ge, b"C47GFX_SHADOWSOFT\0").unwrap_or(0) != 0 { SHSOFT.store(1, SeqCst); }
        if env(ge, b"C47GFX_SHPROBE\0").unwrap_or(0) != 0 { SHPROBE.store(1, SeqCst); }
        if let Some(v) = env(ge, b"C47GFX_CHARSMOOTH\0") { smooth::set(v); }
        if let Some(v) = env(ge, b"C47GFX_CHARSMOOTH_ANGLE\0") { smooth::set_angle(v); }
        if let Some(v) = env(ge, b"C47GFX_ALPHADEPTH\0") { ZW.store((v != 0) as usize, SeqCst); }
        if let Some(v) = env(ge, b"C47GFX_A2C\0") { A2C.store((v != 0) as usize, SeqCst); }
        if let Some(v) = env(ge, b"C47GFX_A2C_REF\0") { A2C_REF.store(v.min(50), SeqCst); }
    }
    stencil::setup(smode, salpha);
    if stencil::on() { pixfmt::want_depth(); }
    if wanted() { post::want_hook(); }                // the BeginView hook gives us the device pointer
}

fn wanted() -> bool { ZW.load(SeqCst) != 0 || A2C.load(SeqCst) != 0 || SHPROBE.load(SeqCst) != 0 || PROBE.load(SeqCst) != 0 || CHAR.load(SeqCst) != 0 || SHSOFT.load(SeqCst) != 0 || crate::stencil::on() || crate::smooth::on() }

/// Watcher tick: only the shadow-builder probe (a HitmanDlc detour, no device state).
pub(crate) unsafe fn tick() {
    if !wanted() { return; }
    shprobe_install();
}

/// Render thread, from post.rs begin_view (top-level views): read the table of the loaded RenderOpenGL, find the device's
/// lookup array, verify, and put the wrappers in. Re-run every frame: a device restart (resolution change) rebuilds the array.
/// Never from the watcher thread: during a restart the old device / array are freed under it (Options > Graphics Ok crashed
/// in the layout check below, test_graphics_resolution, 2026-12-12).
pub(crate) unsafe fn view_tick() {
    if !wanted() { return; }
    let b = module(b"renderopengl.dll");
    let dev = DEV.load(SeqCst);
    if b == 0 || dev == 0 { return; }
    if BASE.load(SeqCst) != b {
        let t = rl(TABLE, RGL_PREF, b);
        let mut ok = true;
        for i in 0..N { if u32at(t + 8 * i) != KEYS[i] as usize { ok = false; break; } ORIG[i] = u32at(t + 8 * i + 4); }
        if !ok { STATUS.store(0, SeqCst); BASE.store(usize::MAX, SeqCst); return; }      // unknown build: leave everything alone
        BASE.store(b, SeqCst); STATUS.fetch_or(1, SeqCst);
    }
    if BASE.load(SeqCst) != b { return; }
    STATUS.fetch_or(2, SeqCst);
    if !ok(dev + 0xa0a, 4) { return; }
    let arr = u32at(dev + 0xa00 + 0x0a);
    if arr < 0x10000 || !ok(arr, 4 * 0x2322) { return; }      // keys go up to 0x2321
    // the array must hold the table's functions (or our wrappers) at the key positions: else the layout is not what we think
    let mut seen = 0;
    for &i in &[8usize, 14, 30] {
        let cur = u32at(arr + 4 * KEYS[i] as usize);
        if cur == ORIG[i] || cur == WRAP[i] as usize { seen += 1; }
    }
    if seen != 3 { return; }
    STATUS.fetch_or(4, SeqCst);
    if ARRAY.swap(arr, SeqCst) != arr && ARRAY.load(SeqCst) != 0 { REINST.fetch_add(1, SeqCst); }
    for i in 0..N {
        let slot = arr + 4 * KEYS[i] as usize;
        let cur = u32at(slot);
        if cur == WRAP[i] as usize { continue; }
        if cur == ORIG[i] { (slot as *mut u32).write_volatile(WRAP[i] as usize as u32); }
    }
    STATUS.fetch_or(8, SeqCst);
}

/// Test export: 0..78 polygons per key (cumulative) | 100.. vertices | 200.. min | 300.. max | 400.. mean (x1000; alpha x1000 for the
/// flat keys) | 500.. the key | 910..919 smooth.rs stats | 900 lookup array | 901 re-installs | 902 remapped polygons | 903 shadow polygons altered | 904 status bits | 908 polygons drawn with depth writes by P3 | 909 P3 on.
#[no_mangle]
pub extern "system" fn c47gfx_rast(i: usize) -> usize {
    let k = i % 100;
    if i < 600 && k < N {
        return match i / 100 {
            0 => CALLS[k].load(SeqCst), 1 => VERTS[k].load(SeqCst),
            2 => { let v = CMIN[k].load(SeqCst); if v == i32::MAX { 0 } else { v.max(0) as usize } }
            3 => { let v = CMAX[k].load(SeqCst); if v == i32::MIN { 0 } else { v.max(0) as usize } }
            4 => { let c = VCOL[k].load(SeqCst); if c == 0 { 0 } else { CSUM[k].load(SeqCst) / c } }
            _ => KEYS[k] as usize };
    }
    match i { 900 => ARRAY.load(SeqCst), 901 => REINST.load(SeqCst), 902 => REMAPPED.load(SeqCst), 903 => SHALTERED.load(SeqCst), 904 => STATUS.load(SeqCst), 905 => SHCALLS.load(SeqCst), 906 => SHPOLYS.load(SeqCst), 907 => SHINST.load(SeqCst), 908 => ZW_N.load(SeqCst), 909 => ZW.load(SeqCst), 920 => A2C_N.load(SeqCst), 921 => A2C.load(SeqCst), 922 => crate::pixfmt::ms_live() as usize, 910..=919 => crate::smooth::ST[i - 910].load(SeqCst), _ => 0 }
}

/// Live switches (the options page): which = 0 probe, 1 character light preset (0 off, 1 soft, 2 bright, 3 custom), 2 shadow soften;
/// 3.. custom values ambient, gain, soften, saturation (percent), 7 shadow alpha percent. The first nonzero value asks for the hooks.
#[no_mangle]
pub extern "system" fn c47gfx_rast_set(which: usize, v: usize) -> usize {
    unsafe {
        match which {
            0 => PROBE.store((v != 0) as usize, SeqCst), 1 => CHAR.store(v.min(3), SeqCst), 2 => SHSOFT.store((v != 0) as usize, SeqCst),
            3..=6 => CL[which - 3].store(v, SeqCst), 7 => SH_ALPHA.store(v.min(100), SeqCst), 8 => crate::smooth::set(v), _ => return 0 }
        if wanted() { post::want_hook(); }
    }
    1
}
