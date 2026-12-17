//! c47gfx: stencil shadow volumes for the CPU-lit polygons (characters and vertex-lit props), P3 of re-lighting.md; design and risks in
//! tasks/notes/graphics-research.md section 15. Default OFF ([Light] ShadowVolume=1 / feature stencil_shadows, env C47GFX_STENCIL=1; 2 = debug
//! wireframe of the captured triangles + volumes, no stencil). Needs a stencil buffer (BetterDepth=1: pixfmt.rs gives 24 + 8): without one it
//! does nothing.
//!
//! Capture (rast.rs wrappers of the colour keys without lightmap bits): the polygon's vertex positions (vertex scratch buffer, stride 0x3c, +0 xyz)
//! are fanned into triangles together with the modelview + projection matrices and the viewport current at that moment (a new batch whenever they
//! change), so the volumes can be replayed through exactly the transform the engine used, whichever space the positions are in (world / eye / model).
//! Draw (post.rs BeginView hook, before the HUD view and before the post pass: the scene and its depth are complete): per batch the silhouette edges
//! against a fixed light direction (straight down by default; C47GFX_STENCIL_DIR 0..3 = -y +y -z +z, C47GFX_STENCIL_LEN = extrusion length, default
//! 300) are extruded into quads; z-pass counting (front faces incr, back faces decr, depth test LESS, colour / depth writes off), then one full-screen
//! quad darkens every pixel with a non-zero count by ALPHA % (default 45); the stencil is cleared again. C47GFX_STENCIL_KEY=<decimal key> restricts
//! the capture to one rasteriser key (investigation).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const MAX_TRIS: usize = 24000;
const MAX_BATCH: usize = 192;
const MAX_EDGES: usize = 3 * 6000;
static mut TRIS: [[f32; 9]; MAX_TRIS] = [[0.0; 9]; MAX_TRIS];
static NT: AtomicUsize = AtomicUsize::new(0);
#[derive(Clone, Copy)]
struct Batch { mv: [f32; 16], pr: [f32; 16], vp: [f32; 4], first: usize }
static mut BATCH: [Batch; MAX_BATCH] = [Batch { mv: [0.0; 16], pr: [0.0; 16], vp: [0.0; 4], first: 0 }; MAX_BATCH];
static NB: AtomicUsize = AtomicUsize::new(0);
static MODE: AtomicUsize = AtomicUsize::new(0);        // 0 off, 1 stencil, 2 wireframe debug
static DIR: AtomicUsize = AtomicUsize::new(0);
static LEN: AtomicUsize = AtomicUsize::new(300);
static ALPHA: AtomicUsize = AtomicUsize::new(45);
static EXT: AtomicUsize = AtomicUsize::new(100);       // max extent of a polygon (per axis, world units ~cm) to count as a caster: characters / props are small, building faces are not
static TRIONLY: AtomicUsize = AtomicUsize::new(1);    // only 3-vertex polygons are casters (characters are triangle meshes; window frames, signs and sheets are quads)
static KEYSEL: AtomicUsize = AtomicUsize::new(0);
static BITS: AtomicUsize = AtomicUsize::new(99);       // stencil bits of the current context, 99 = not asked yet
static DRAWN: AtomicUsize = AtomicUsize::new(0);
static LASTTRIS: AtomicUsize = AtomicUsize::new(0);
static LASTQUADS: AtomicUsize = AtomicUsize::new(0);
static NLIGHT: AtomicUsize = AtomicUsize::new(0);
static mut LIGHTS: [[f32; 4]; 256] = [[0.0; 4]; 256];     // world x y z, range (positions as the captured vertices: the harness flips z)
const MAX_SEG: usize = 96;
static LASTSEG: AtomicUsize = AtomicUsize::new(0);
static LASTLIT: AtomicUsize = AtomicUsize::new(0);
static LASTNB: AtomicUsize = AtomicUsize::new(0);
static mut DBG: [f32; 28] = [0.0; 28];   // debug: modelview of the first batch (16), centroid of all captured triangles (3), batch count
static OVER: AtomicUsize = AtomicUsize::new(0);
static mut GL: [usize; 32] = [0; 32];

const NAMES: [&[u8]; 27] = [b"glGetFloatv\0", b"glGetIntegerv\0", b"glPushAttrib\0", b"glPopAttrib\0", b"glEnable\0", b"glDisable\0", b"glColorMask\0",
    b"glDepthMask\0", b"glDepthFunc\0", b"glStencilFunc\0", b"glStencilOp\0", b"glClear\0", b"glClearStencil\0", b"glCullFace\0", b"glBegin\0", b"glEnd\0",
    b"glVertex3f\0", b"glMatrixMode\0", b"glLoadMatrixf\0", b"glLoadIdentity\0", b"glPushMatrix\0", b"glPopMatrix\0", b"glViewport\0", b"glBlendFunc\0",
    b"glColor4f\0", b"glPolygonMode\0", b"glLineWidth\0"];
const GETF: usize = 0; const GETI: usize = 1; const PUSHA: usize = 2; const POPA: usize = 3; const EN: usize = 4; const DIS: usize = 5; const CMASK: usize = 6;
const DMASK: usize = 7; const DFUNC: usize = 8; const SFUNC: usize = 9; const SOP: usize = 10; const CLEAR: usize = 11; const CSTENCIL: usize = 12; const CULL: usize = 13;
const BEGIN: usize = 14; const END: usize = 15; const V3: usize = 16; const MMODE: usize = 17; const LOADM: usize = 18; const LOADI: usize = 19; const PUSHM: usize = 20;
const POPM: usize = 21; const VPORT: usize = 22; const BLEND: usize = 23; const COL4: usize = 24; const POLYM: usize = 25; const LINEW: usize = 26;

type F2 = unsafe extern "system" fn(u32, *mut f32);
type I2 = unsafe extern "system" fn(u32, *mut i32);
type U1 = unsafe extern "system" fn(u32);
type U2 = unsafe extern "system" fn(u32, u32);
type U3 = unsafe extern "system" fn(u32, u32, u32);
type B4 = unsafe extern "system" fn(u8, u8, u8, u8);
type V0 = unsafe extern "system" fn();
type V3f = unsafe extern "system" fn(f32, f32, f32);
type LM = unsafe extern "system" fn(*const f32);
type VP = unsafe extern "system" fn(i32, i32, i32, i32);
type C4 = unsafe extern "system" fn(f32, f32, f32, f32);
type LW = unsafe extern "system" fn(f32);
unsafe fn gl(i: usize) -> usize { core::ptr::addr_of!(GL).cast::<usize>().add(i).read() }
unsafe fn f1(i: usize, a: u32) { core::mem::transmute::<usize, U1>(gl(i))(a) }
unsafe fn f2(i: usize, a: u32, b: u32) { core::mem::transmute::<usize, U2>(gl(i))(a, b) }
unsafe fn f3(i: usize, a: u32, b: u32, c: u32) { core::mem::transmute::<usize, U3>(gl(i))(a, b, c) }
unsafe fn f0(i: usize) { core::mem::transmute::<usize, V0>(gl(i))() }

pub(crate) fn on() -> bool { MODE.load(SeqCst) != 0 }
pub(crate) fn key_ok(key: u32) -> bool { let k = KEYSEL.load(SeqCst); k == 0 || k == key as usize }

pub(crate) unsafe fn setup(mode: usize, alpha: usize) {
    MODE.store(mode.min(2), SeqCst);
    if alpha > 0 { ALPHA.store(alpha.min(100), SeqCst); }
    let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
    if ge == 0 { return; }
    let num = |name: &[u8]| -> Option<usize> {
        let mut b = [0u8; 12];
        let n = (core::mem::transmute::<usize, FnGetEnvA>(ge))(name.as_ptr(), b.as_mut_ptr(), 12) as usize;
        if n == 0 || n >= 12 { return None; }
        let mut v = 0usize; for i in 0..n { if b[i].is_ascii_digit() { v = v * 10 + (b[i] - b'0') as usize; } }
        Some(v)
    };
    if let Some(v) = num(b"C47GFX_STENCIL\0") { MODE.store(v.min(2), SeqCst); }
    if let Some(v) = num(b"C47GFX_STENCIL_DIR\0") { DIR.store(v.min(7), SeqCst); }
    if let Some(v) = num(b"C47GFX_STENCIL_LEN\0") { LEN.store(v.clamp(10, 5000), SeqCst); }
    if let Some(v) = num(b"C47GFX_STENCIL_ALPHA\0") { ALPHA.store(v.clamp(5, 100), SeqCst); }
    if let Some(v) = num(b"C47GFX_STENCIL_KEY\0") { KEYSEL.store(v, SeqCst); }
}

unsafe fn load() -> bool {
    if gl(0) != 0 { return true; }
    let m = module(b"opengl32.dll");
    if m == 0 { return false; }
    let t = core::ptr::addr_of_mut!(GL).cast::<usize>();
    for (i, n) in NAMES.iter().enumerate() { let f = export(m, n); if f == 0 { return false; } *t.add(i) = f; }
    true
}

/// Start of a 3D view: forget last frame's triangles.
pub(crate) fn new_frame() { NT.store(0, SeqCst); NB.store(0, SeqCst); }

/// One polygon of a CPU-lit key (record `rec`: +4 vertex count, vertices in the scratch buffer `vb`, stride 0x3c, position first).
pub(crate) unsafe fn capture(rec: usize, vb: usize) {
    if MODE.load(SeqCst) == 0 || BITS.load(SeqCst) == 0 { return; }
    let cnt = u32at(rec + 4) as usize;
    if vb < 0x10000 || cnt < 3 || cnt > 16 || (cnt != 3 && TRIONLY.load(SeqCst) != 0) { return; }
    if !load() { return; }
    let ext = EXT.load(SeqCst) as f32;
    let (mut lo, mut hi) = ([f32::MAX; 3], [f32::MIN; 3]);
    for i in 0..cnt {
        let a = vb + 0x3c * i;
        for k in 0..3 { let v = *((a + 4 * k) as *const f32); if !v.is_finite() { return; } if v < lo[k] { lo[k] = v; } if v > hi[k] { hi[k] = v; } }
    }
    if hi[0] - lo[0] > ext || hi[1] - lo[1] > ext || hi[2] - lo[2] > ext { return; }
    let nt = NT.load(SeqCst);
    if nt + cnt - 2 > MAX_TRIS { OVER.fetch_add(1, SeqCst); return; }
    let nb = NB.load(SeqCst);
    let mut mv = [0f32; 16]; let mut pr = [0f32; 16]; let mut vp = [0f32; 4];
    let getf = core::mem::transmute::<usize, F2>(gl(GETF));
    getf(0x0ba6, mv.as_mut_ptr()); getf(0x0ba7, pr.as_mut_ptr()); getf(0x0ba2, vp.as_mut_ptr());
    let bt = &mut *core::ptr::addr_of_mut!(BATCH);
    if nb == 0 || bt[nb - 1].mv != mv || bt[nb - 1].pr != pr || bt[nb - 1].vp != vp {
        if nb >= MAX_BATCH { OVER.fetch_add(1, SeqCst); return; }
        bt[nb] = Batch { mv, pr, vp, first: nt }; NB.store(nb + 1, SeqCst);
    }
    let tris = &mut *core::ptr::addr_of_mut!(TRIS);
    let p = |i: usize| -> [f32; 3] { let a = vb + 0x3c * i; [*(a as *const f32), *((a + 4) as *const f32), *((a + 8) as *const f32)] };
    let p0 = p(0); let mut n = nt;
    for i in 1..cnt - 1 {
        let (a, b) = (p(i), p(i + 1));
        if !(p0[0].is_finite() && a[0].is_finite() && b[0].is_finite()) { continue; }
        tris[n] = [p0[0], p0[1], p0[2], a[0], a[1], a[2], b[0], b[1], b[2]]; n += 1;
    }
    NT.store(n, SeqCst);
}

fn sub(a: [f32; 3], b: [f32; 3]) -> [f32; 3] { [a[0] - b[0], a[1] - b[1], a[2] - b[2]] }
fn cross(a: [f32; 3], b: [f32; 3]) -> [f32; 3] { [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]] }
fn dot(a: [f32; 3], b: [f32; 3]) -> f32 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] }
trait Sq { fn sqrt_(self) -> f32; }
impl Sq for f32 { fn sqrt_(self) -> f32 { if self <= 0.0 { return 1.0; } let mut x = self; let mut i = x.to_bits(); i = 0x1fbd_1df5 + (i >> 1); x = f32::from_bits(i); for _ in 0..4 { x = 0.5 * (x + self / x); } x } }
fn fl(x: f32) -> i32 { let t = x as i32; if (t as f32) > x { t - 1 } else { t } }
fn q(v: [f32; 3]) -> [i32; 3] { [fl(v[0] * 0.5 + 0.5), fl(v[1] * 0.5 + 0.5), fl(v[2] * 0.5 + 0.5)] }   // 2-unit grid

#[derive(Clone, Copy)]
struct E { k0: [i32; 3], k1: [i32; 3], a: [f32; 3], b: [f32; 3], t: usize, lit: bool }
static mut EDGES: [E; MAX_EDGES] = [E { k0: [0; 3], k1: [0; 3], a: [0.0; 3], b: [0.0; 3], t: 0, lit: false }; MAX_EDGES];

/// Silhouette quads of the triangles first..last (one batch) against the light travelling along `l`. An edge shared by a lit and an unlit
/// triangle, or used once by a lit one, is silhouette. `quad` gets 4 points, wound so the quad's normal points away from the lit triangle.
unsafe fn silhouette(first: usize, last: usize, l: [f32; 3], len: f32, mut quad: impl FnMut([[f32; 3]; 4])) -> usize {
    let tris = &*core::ptr::addr_of!(TRIS);
    let edges = &mut *core::ptr::addr_of_mut!(EDGES);
    let mut ne = 0usize; let mut quads = 0usize;
    for t in first..last.min(MAX_TRIS) {
        if ne + 3 > MAX_EDGES { break; }
        let v = &tris[t];
        let (a, b, c) = ([v[0], v[1], v[2]], [v[3], v[4], v[5]], [v[6], v[7], v[8]]);
        let n = cross(sub(b, a), sub(c, a));
        let lit = dot(n, [-l[0], -l[1], -l[2]]) > 0.0;
        for (p0, p1) in [(a, b), (b, c), (c, a)] {
            let (k0, k1) = (q(p0), q(p1));
            if k0 == k1 { continue; }
            let (lo, hi, pa, pb) = if k0 <= k1 { (k0, k1, p0, p1) } else { (k1, k0, p1, p0) };
            edges[ne] = E { k0: lo, k1: hi, a: pa, b: pb, t, lit }; ne += 1;
        }
    }
    edges[..ne].sort_unstable_by(|x, y| (x.k0, x.k1).cmp(&(y.k0, y.k1)));
    let mut i = 0usize;
    while i < ne {
        let mut j = i + 1;
        while j < ne && edges[j].k0 == edges[i].k0 && edges[j].k1 == edges[i].k1 { j += 1; }
        let cnt = j - i;
        let sil = cnt == 1 || (cnt == 2 && edges[i].lit != edges[i + 1].lit);
        if sil {
            let e = if cnt == 2 { if edges[i].lit { edges[i] } else { edges[i + 1] } } else { edges[i] };
            if cnt == 2 || e.lit {
                let (a, b) = (e.a, e.b);
                let mut n = cross(sub(b, a), l);
                let tv = &tris[e.t];
                let cen = [(tv[0] + tv[3] + tv[6]) / 3.0, (tv[1] + tv[4] + tv[7]) / 3.0, (tv[2] + tv[5] + tv[8]) / 3.0];
                let mid = [(a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5, (a[2] + b[2]) * 0.5];
                if dot(n, sub(cen, mid)) > 0.0 { n = [-n[0], -n[1], -n[2]]; }
                let a2 = [a[0] + l[0] * len, a[1] + l[1] * len, a[2] + l[2] * len];
                let b2 = [b[0] + l[0] * len, b[1] + l[1] * len, b[2] + l[2] * len];
                let qn = cross(sub(b, a), sub(a2, a));
                if dot(qn, n) >= 0.0 { quad([a, b, b2, a2]); } else { quad([b, a, a2, b2]); }
                quads += 1;
            }
        }
        i = j;
    }
    quads
}

unsafe fn set_matrices(b: &Batch) {
    f1(MMODE, 0x1701); core::mem::transmute::<usize, LM>(gl(LOADM))(b.pr.as_ptr());
    f1(MMODE, 0x1700); core::mem::transmute::<usize, LM>(gl(LOADM))(b.mv.as_ptr());
    core::mem::transmute::<usize, VP>(gl(VPORT))(b.vp[0] as i32, b.vp[1] as i32, b.vp[2] as i32, b.vp[3] as i32);
}

/// Draw the volumes of this frame (first no-depth top-level view after a 3D view): stencil count + darken, or the debug wireframe.
pub(crate) unsafe fn draw() {
    let mode = MODE.load(SeqCst);
    let (nt, nb) = (NT.load(SeqCst), NB.load(SeqCst));
    if mode == 0 || nt == 0 || nb == 0 || !load() { return; }
    if BITS.load(SeqCst) == 99 {
        let mut s = 0i32;
        core::mem::transmute::<usize, I2>(gl(GETI))(0x0d57, &mut s);
        BITS.store(s.max(0) as usize, SeqCst);
    }
    if mode == 1 && BITS.load(SeqCst) == 0 { NT.store(0, SeqCst); NB.store(0, SeqCst); return; }
    let l = match DIR.load(SeqCst) { 0 => [0.0, -1.0, 0.0], 1 => [0.0, 1.0, 0.0], 2 => [0.0, 0.0, -1.0], 3 => [0.0, 0.0, 1.0],
        4 => [0.7, -1.0, 0.0], 5 => [-0.7, -1.0, 0.0], 6 => [0.0, -1.0, 0.7], _ => [0.0, -1.0, -0.7] };
    let len = LEN.load(SeqCst) as f32;
    let bt = &*core::ptr::addr_of!(BATCH);
    let tris = &*core::ptr::addr_of!(TRIS);
    // per-character groups: consecutive triangles whose centroid stays within 220 units of the group's first one; each group gets its own light
    // direction: away from the nearest level light (c47gfx_stencil_set), else the fixed direction
    let mut seg = [(0usize, 0usize, [0.0f32; 3]); MAX_SEG]; let mut nseg = 0usize; let mut lit = 0usize;
    let nl = NLIGHT.load(SeqCst).min(256);
    {
        let cen = |t: usize| -> [f32; 3] { let v = &tris[t]; [(v[0] + v[3] + v[6]) / 3.0, (v[1] + v[4] + v[7]) / 3.0, (v[2] + v[5] + v[8]) / 3.0] };
        let mut t0 = 0usize;
        while t0 < nt && nseg < MAX_SEG {
            let c0 = cen(t0); let mut t1 = t0 + 1; let mut sum = c0;
            while t1 < nt { let c = cen(t1); let d = sub(c, c0); if dot(d, d) > 220.0 * 220.0 { break; } for k in 0..3 { sum[k] += c[k]; } t1 += 1; }
            let (mut lo, mut hi) = ([f32::MAX; 3], [f32::MIN; 3]);
            for t in t0..t1 { for v in 0..3 { for k in 0..3 { let x = tris[t][3 * v + k]; if x < lo[k] { lo[k] = x; } if x > hi[k] { hi[k] = x; } } } }
            if t1 - t0 < 30 || hi[0] - lo[0] > 300.0 || hi[1] - lo[1] > 300.0 || hi[2] - lo[2] > 300.0 { t0 = t1; continue; }   // not a character: stray wall / frame triangles
            let n = (t1 - t0) as f32; let mid = [sum[0] / n, sum[1] / n, sum[2] / n];
            let mut ld = l;
            if nl > 0 {
                let ls = &*core::ptr::addr_of!(LIGHTS);
                let (mut best, mut bd) = (usize::MAX, f32::MAX);
                for i in 0..nl { let d = sub(mid, [ls[i][0], ls[i][1], ls[i][2]]); let q = dot(d, d); if q < bd { bd = q; best = i; } }
                if best != usize::MAX && bd > 1.0 {
                    let d = sub(mid, [ls[best][0], ls[best][1], ls[best][2]]); let r = 1.0 / dot(d, d).sqrt_();
                    ld = [d[0] * r, d[1] * r, d[2] * r]; lit += 1;
                }
            }
            seg[nseg] = (t0, t1, ld); nseg += 1; t0 = t1;
        }
    }
    LASTSEG.store(nseg, SeqCst); LASTLIT.store(lit, SeqCst);
    f1(PUSHA, 0x000f_ffff);                                                    // GL_ALL_ATTRIB_BITS (also saves both matrix modes' current mode)
    f1(MMODE, 0x1701); f0(PUSHM); f1(MMODE, 0x1700); f0(PUSHM);
    for d in [0x0b50u32, 0x0bd0, 0x0b60, 0x0de1, 0x0b44, 0x0be2, 0x0c11, 0x0b90] { f1(DIS, d); }   // lighting fog tex2d cull blend scissor stencil (0xb50 lighting, 0xbd0 dither skipped by design)
    f1(EN, 0x0b71); f1(DFUNC, 0x0201); f1(DMASK, 0);                           // depth test LESS, no depth writes
    if mode == 1 {
        core::mem::transmute::<usize, B4>(gl(CMASK))(0, 0, 0, 0);
        f1(EN, 0x0b90); f1(CSTENCIL, 0); f1(CLEAR, 0x0400);
        f3(SFUNC, 0x0207, 0, 0xff);                                            // ALWAYS
    } else {
        f1(DIS, 0x0b71);                                                       // wireframe: always visible
        f2(POLYM, 0x0408, 0x1b01);
        core::mem::transmute::<usize, LW>(gl(LINEW))(1.0);
    }
    let v3 = core::mem::transmute::<usize, V3f>(gl(V3));
    let col = core::mem::transmute::<usize, C4>(gl(COL4));
    let mut quads_total = 0usize;
    for pass in 0..(if mode == 1 { 2 } else { 1 }) {
        if mode == 1 {
            f1(EN, 0x0b44);
            f1(CULL, if pass == 0 { 0x0405 } else { 0x0404 });                 // pass 0: front faces (cull back) INCR_WRAP; pass 1: back faces DECR_WRAP
            f3(SOP, 0x1e00, 0x1e00, if pass == 0 { 0x8507 } else { 0x8508 });
        }
        for b in 0..nb {
            let first = bt[b].first.min(MAX_TRIS); let last = (if b + 1 < nb { bt[b + 1].first } else { nt }).min(MAX_TRIS);
            set_matrices(&bt[b]);
            if mode == 2 { col(1.0, 0.2, 0.2, 1.0); }
            f1(BEGIN, 0x0007);
            let mut quads_b = 0usize;
            for sg in 0..nseg {
                let (a, z, ld) = seg[sg];
                if a < first || a >= last { continue; }
                quads_b += silhouette(a, z.min(last), ld, len, |qd| { for p in qd { v3(p[0], p[1], p[2]); } });
            }
            f0(END);
            if pass == 0 { quads_total += quads_b; }
            if mode == 2 {
                col(1.0, 1.0, 1.0, 1.0);
                f1(BEGIN, 0x0004);
                for t in first..last { for k in 0..3 { v3(tris[t][3 * k], tris[t][3 * k + 1], tris[t][3 * k + 2]); } }
                f0(END);
            }
        }
    }
    if mode == 1 {
        f1(DIS, 0x0b44); f1(DIS, 0x0b71);
        core::mem::transmute::<usize, B4>(gl(CMASK))(1, 1, 1, 1);
        f3(SFUNC, 0x0205, 0, 0xff);                                            // NOTEQUAL 0
        f3(SOP, 0x1e00, 0x1e00, 0x1e00);
        f1(EN, 0x0be2); f2(BLEND, 0x0302, 0x0303);
        f1(MMODE, 0x1701); f0(LOADI); f1(MMODE, 0x1700); f0(LOADI);
        core::mem::transmute::<usize, VP>(gl(VPORT))(bt[0].vp[0] as i32, bt[0].vp[1] as i32, bt[0].vp[2] as i32, bt[0].vp[3] as i32);
        col(0.0, 0.0, 0.0, ALPHA.load(SeqCst) as f32 / 100.0);
        f1(BEGIN, 0x0007); v3(-1.0, -1.0, 0.0); v3(1.0, -1.0, 0.0); v3(1.0, 1.0, 0.0); v3(-1.0, 1.0, 0.0); f0(END);
        f1(CSTENCIL, 0); f1(CLEAR, 0x0400);                                    // stencil back to zero for the next user
    }
    f1(MMODE, 0x1700); f0(POPM); f1(MMODE, 0x1701); f0(POPM);
    f0(POPA);
    DRAWN.fetch_add(1, SeqCst);
    LASTTRIS.store(nt, SeqCst); LASTQUADS.store(quads_total, SeqCst); LASTNB.store(nb, SeqCst);
    let dbg = &mut *core::ptr::addr_of_mut!(DBG);
    dbg[..16].copy_from_slice(&bt[0].mv);
    let mut c = [0f32; 3]; for t in 0..nt { for k in 0..3 { c[k] += (tris[t][k] + tris[t][3 + k] + tris[t][6 + k]) / 3.0; } }
    for k in 0..3 { dbg[16 + k] = c[k] / nt as f32; dbg[20 + k] = f32::MAX; dbg[24 + k] = f32::MIN; }
    for t in 0..nt { for v in 0..3 { for k in 0..3 { let x = tris[t][3 * v + k]; if x < dbg[20 + k] { dbg[20 + k] = x; } if x > dbg[24 + k] { dbg[24 + k] = x; } } } }
    NT.store(0, SeqCst); NB.store(0, SeqCst);
}

/// Test export: 0 mode, 1 stencil bits (99 = not asked), 2 frames drawn, 3 triangles last frame, 4 silhouette quads last frame, 5 batches now,
/// 6 triangles dropped (buffer full).
#[no_mangle]
pub extern "system" fn c47gfx_stencil(i: usize) -> usize {
    if i == 8 { return LASTSEG.load(SeqCst); } if i == 9 { return LASTLIT.load(SeqCst); }
    if i >= 100 && i < 128 { let v = unsafe { (*core::ptr::addr_of!(DBG))[i - 100] }; return (v * 1000.0) as i32 as usize; }
    match i { 7 => LASTNB.load(SeqCst), 0 => MODE.load(SeqCst), 1 => BITS.load(SeqCst), 2 => DRAWN.load(SeqCst), 3 => LASTTRIS.load(SeqCst), 4 => LASTQUADS.load(SeqCst),
              5 => NB.load(SeqCst), 6 => OVER.load(SeqCst), _ => 0 }
}

/// Harness / config feed of the level's casting lights: i = light * 4 + k (k 0..2 position, 3 range), v = f32 bits; i = 100000: light count.
#[no_mangle]
pub extern "system" fn c47gfx_stencil_set(i: usize, v: usize) -> usize {
    if i == 100000 { NLIGHT.store(v.min(256), SeqCst); return 1; }
    if i >= 1024 { return 0; }
    unsafe { (*core::ptr::addr_of_mut!(LIGHTS))[i / 4][i % 4] = f32::from_bits(v as u32); }
    1
}
