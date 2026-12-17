//! c47gfx: smooth shading for the CPU-lit character polygons ([Light] CharSmooth=1 / env C47GFX_CHARSMOOTH=1; default OFF).
//! Findings and numbers: tasks/notes/char-poly.md.
//!
//! The engine lights characters per vertex on the CPU ("CalcLight", HitmanDlc 0xfd85fa0 -> geometry vfunc 0x38c) and sends each face to a
//! rasteriser (rast.rs: lookup array keyed by face flags; key 0x120 = 0xfb788a0: glColor3fv(+0x28) glTexCoord2fv(+0x10) glVertex3fv(+0) per
//! vertex of the scratch buffer, stride 0x3c; the record is read only at +4 vertex count and +0xc texture). If the per-vertex colour is computed
//! with the FACE normal, a vertex shared by several faces gets a different colour in each face and the head shows its facets.
//! This module turns that into smooth (Gouraud) shading without touching the engine's light code: rast.rs hands it the character polygons
//! instead of drawing them; it keeps them (record + vertices) until the view ends, then for every vertex averages the colours that the faces
//! meeting at the same position gave it, using only faces whose normal is within CharSmoothAngle (default 60 degrees) of this face's normal
//! (hard edges such as lapels, gun barrels and the jaw line stay sharp), and draws them through the original rasterisers. Diffuse light is
//! linear in the normal, so the average of the face-lit colours equals lighting with the averaged (smooth) normal up to the clamp at 1.0.
//! Draw order: the held polygons are opaque and depth-tested, so drawing them a little later is invisible, EXCEPT before a blended or
//! alpha-tested polygon: any key outside OPAQUE flushes first, as does a new BeginView, a modelview change, the present, or a full queue.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const MAXP: usize = 6000;                 // polygons held
const MAXV: usize = 20000;                // vertices held
const VS: usize = 0x3c;                   // scratch vertex stride
const RECB: usize = 0x20;                 // record bytes copied (the rasterisers read +4 and +0xc)
const HB: usize = 15;                     // hash bits
const HN: usize = 1 << HB;
const INC: usize = 10;                    // faces remembered per position

#[derive(Clone, Copy)]
struct Poly { idx: u16, cnt: u16, first: u32, n: [f32; 3], rec: [u8; RECB] }
#[derive(Clone, Copy)]
struct Slot { gen: u32, q: [i32; 3], k: u16, v: [u32; INC] }   // v = vertex indices (into VERTS) at this position

static ON: AtomicUsize = AtomicUsize::new(0);
static COS100: AtomicUsize = AtomicUsize::new(50);            // cos(CharSmoothAngle) x 100 (60 deg)
static NP: AtomicUsize = AtomicUsize::new(0);
static NV: AtomicUsize = AtomicUsize::new(0);
static mut POLYS: [Poly; MAXP] = [Poly { idx: 0, cnt: 0, first: 0, n: [0.0; 3], rec: [0; RECB] }; MAXP];
static mut VERTS: [[u8; VS]; MAXV] = [[0; VS]; MAXV];
static mut OUT: [[f32; 3]; MAXV] = [[0.0; 3]; MAXV];
static mut HASH: [Slot; HN] = [Slot { gen: 0, q: [0; 3], k: 0, v: [0; INC] }; HN];
static mut GEN: u32 = 1;
static mut MV: [f32; 16] = [0.0; 16];
static mut BUSY: bool = false;
// stats (c47gfx_rast 910..): polygons smoothed, flushes, vertices, vertices whose position had >1 distinct colour before (the facet evidence),
// vertices changed by > 1/255, sum of |change| x1000, positions shared by 2+ faces, flushes caused by a blended key, by a matrix change
pub(crate) static ST: [AtomicUsize; 10] = [const { AtomicUsize::new(0) }; 10];

pub(crate) fn on() -> bool { ON.load(SeqCst) != 0 }
pub(crate) fn set(v: usize) { ON.store((v != 0) as usize, SeqCst); }
pub(crate) fn set_angle(deg: usize) {
    // cos table every 10 degrees (no libm in this no_std crate)
    const C: [usize; 10] = [100, 98, 94, 87, 77, 64, 50, 34, 17, 0];
    COS100.store(C[(deg.min(90) + 5) / 10], SeqCst);
}

/// Keys whose polygons are opaque and depth-tested (drawing held character polygons after them changes nothing).
/// 0x200 = alpha test / blend family, 0x1000 / 0x2000 / 0x10 / 0x2 / 0x4 = blended or special: flush before those.
fn opaque(key: u32) -> bool { key & (0x200 | 0x1000 | 0x2000 | 0x10 | 0x2 | 0x4 | 0x400 | 0x800) == 0 && key != 0x6 }

type F2 = unsafe extern "system" fn(u32, *mut f32);
type I2 = unsafe extern "system" fn(u32, *mut i32);
type U1 = unsafe extern "system" fn(u32);
type V0 = unsafe extern "system" fn();
type LM = unsafe extern "system" fn(*const f32);
static mut GL: [usize; 6] = [0; 6];                        // glGetFloatv glGetIntegerv glMatrixMode glPushMatrix glPopMatrix glLoadMatrixf
static mut PR: [f32; 16] = [0.0; 16];
static mut HMV: [f32; 16] = [0.0; 16];                     // the matrices the held polygons were captured under
static mut HPR: [f32; 16] = [0.0; 16];
unsafe fn gl_ok() -> bool {
    if GL[5] != 0 { return true; }
    let m = module(b"opengl32.dll"); if m == 0 { return false; }
    let n: [&[u8]; 6] = [b"glGetFloatv", b"glGetIntegerv", b"glMatrixMode", b"glPushMatrix", b"glPopMatrix", b"glLoadMatrixf"];
    let mut t = [0usize; 6];
    for i in 0..6 { t[i] = export(m, n[i]); if t[i] == 0 { return false; } }
    GL = t; true
}
/// Reads the current modelview + projection; true if they differ from the held batch's.
unsafe fn matrices_changed() -> bool {
    let getf = core::mem::transmute::<usize, F2>(GL[0]);
    let mv = &mut *core::ptr::addr_of_mut!(MV); let pr = &mut *core::ptr::addr_of_mut!(PR);
    getf(0x0ba6, mv.as_mut_ptr()); getf(0x0ba7, pr.as_mut_ptr());
    *mv != *core::ptr::addr_of!(HMV) || *pr != *core::ptr::addr_of!(HPR)
}

/// Called by rast.rs for every polygon BEFORE it is drawn. Returns true when the polygon was taken (rast.rs must not draw it).
pub(crate) unsafe fn take(idx: usize, key: u32, is_char: bool, rec: usize, vb: usize) -> bool {
    if BUSY { return false; }                               // our own flush calling the rasterisers
    // blended / alpha-tested CPU-lit keys (0x1120, 0x320, ... e.g. the limo's tinted windows) are drawn in place: holding them changed what
    // shows through them (C3_1 limo, first prototype run)
    // only an unbroken run of opaque CPU-lit polygons is held: ANY other key flushes first. Holding across other keys (first prototype:
    // flush only before blended keys) broke scenes that rely on draw order: grey boxes in the C1_1 sky, the building behind the C3_1 limo
    // window showing through. So the polygons are only reordered among themselves.
    if !is_char || !opaque(key) {
        if NP.load(SeqCst) != 0 { ST[8].fetch_add(1, SeqCst); flush(); }
        return false;
    }
    let cnt = u32at(rec + 4) as usize;
    if vb < 0x10000 || cnt < 3 || cnt > 16 { return false; }
    if !gl_ok() { return false; }
    if matrices_changed() && NP.load(SeqCst) != 0 { ST[9].fetch_add(1, SeqCst); flush(); }
    if NP.load(SeqCst) == 0 { HMV = MV; HPR = PR; }
    if NP.load(SeqCst) >= MAXP || NV.load(SeqCst) + cnt > MAXV { flush(); }
    let (np, nv) = (NP.load(SeqCst), NV.load(SeqCst));
    let verts = &mut *core::ptr::addr_of_mut!(VERTS);
    for i in 0..cnt { core::ptr::copy_nonoverlapping((vb + VS * i) as *const u8, verts[nv + i].as_mut_ptr(), VS); }
    // face normal (Newell), unnormalised
    let p = |i: usize| -> [f32; 3] { let b = verts[nv + i].as_ptr() as *const f32; [*b, *b.add(1), *b.add(2)] };
    let mut n = [0f32; 3];
    for i in 0..cnt {
        let (a, b) = (p(i), p((i + 1) % cnt));
        n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1]);
    }
    let mut r = [0u8; RECB];
    core::ptr::copy_nonoverlapping(rec as *const u8, r.as_mut_ptr(), RECB);
    (*core::ptr::addr_of_mut!(POLYS))[np] = Poly { idx: idx as u16, cnt: cnt as u16, first: nv as u32, n, rec: r };
    NP.store(np + 1, SeqCst); NV.store(nv + cnt, SeqCst);
    true
}

fn q(v: f32) -> i32 { let x = v * 64.0; if x >= 0.0 { (x + 0.5) as i32 } else { (x - 0.5) as i32 } }   // 1/64 unit

unsafe fn col(v: usize) -> [f32; 3] { let b = (*core::ptr::addr_of!(VERTS))[v].as_ptr().add(0x28) as *const f32; [*b, *b.add(1), *b.add(2)] }

/// Smooth and draw everything held. Safe to call at any time (does nothing when empty).
pub(crate) unsafe fn flush() {
    let (np, nv) = (NP.load(SeqCst), NV.load(SeqCst));
    if np == 0 { return; }
    NP.store(0, SeqCst); NV.store(0, SeqCst);
    let polys = &*core::ptr::addr_of!(POLYS);
    let verts = &mut *core::ptr::addr_of_mut!(VERTS);
    let hash = &mut *core::ptr::addr_of_mut!(HASH);
    let out = &mut *core::ptr::addr_of_mut!(OUT);
    GEN = GEN.wrapping_add(1); if GEN == 0 { GEN = 1; }
    let g = GEN;
    // 1. positions -> slots; owner polygon of each vertex
    static mut OWNER: [u16; MAXV] = [0; MAXV];
    static mut SLOT: [u16; MAXV] = [0; MAXV];
    let owner = &mut *core::ptr::addr_of_mut!(OWNER);
    let slotof = &mut *core::ptr::addr_of_mut!(SLOT);
    for (pi, pl) in polys[..np].iter().enumerate() {
        for i in 0..pl.cnt as usize {
            let v = pl.first as usize + i;
            owner[v] = pi as u16;
            let b = verts[v].as_ptr() as *const f32;
            let k = [q(*b), q(*b.add(1)), q(*b.add(2))];
            let mut h = ((k[0] as u32).wrapping_mul(73856093) ^ (k[1] as u32).wrapping_mul(19349663) ^ (k[2] as u32).wrapping_mul(83492791)) as usize & (HN - 1);
            loop {
                let s = &mut hash[h];
                if s.gen != g { *s = Slot { gen: g, q: k, k: 0, v: [0; INC] }; }
                if s.q == k { if (s.k as usize) < INC { s.v[s.k as usize] = v as u32; s.k += 1; } break; }
                h = (h + 1) & (HN - 1);
            }
            slotof[v] = h as u16;
        }
    }
    // 2. per vertex: average the colours of the faces at this position within the crease angle
    let c100 = COS100.load(SeqCst) as f32 / 100.0; let c2 = c100 * c100;
    let (mut split, mut changed, mut dsum, mut shared) = (0usize, 0usize, 0f32, 0usize);
    for v in 0..nv {
        let s = &hash[slotof[v] as usize];
        let me = col(v);
        if s.k < 2 { out[v] = me; continue; }
        if s.v[0] as usize == v { shared += 1; }
        let n0 = polys[owner[v] as usize].n; let l0 = n0[0] * n0[0] + n0[1] * n0[1] + n0[2] * n0[2];
        let (mut acc, mut w, mut diff) = ([0f32; 3], 0f32, false);
        for j in 0..s.k as usize {
            let u = s.v[j] as usize;
            let n1 = polys[owner[u] as usize].n;
            let d = n0[0] * n1[0] + n0[1] * n1[1] + n0[2] * n1[2];
            let l1 = n1[0] * n1[0] + n1[1] * n1[1] + n1[2] * n1[2];
            let c = col(u);
            if (c[0] - me[0]).abs() + (c[1] - me[1]).abs() + (c[2] - me[2]).abs() > 1.5 / 255.0 { diff = true; }
            if u != v && !(d > 0.0 && d * d >= c2 * l0 * l1) { continue; }
            for k in 0..3 { acc[k] += c[k]; } w += 1.0;
        }
        if diff && s.v[0] as usize == v { split += 1; }
        let r = if w > 0.0 { [acc[0] / w, acc[1] / w, acc[2] / w] } else { me };
        let dd = (r[0] - me[0]).abs() + (r[1] - me[1]).abs() + (r[2] - me[2]).abs();
        if dd > 1.0 / 255.0 { changed += 1; dsum += dd; }
        out[v] = r;
    }
    for v in 0..nv { let b = verts[v].as_mut_ptr().add(0x28) as *mut f32; *b = out[v][0]; *b.add(1) = out[v][1]; *b.add(2) = out[v][2]; }
    ST[0].fetch_add(np, SeqCst); ST[1].fetch_add(1, SeqCst); ST[2].fetch_add(nv, SeqCst); ST[3].fetch_add(split, SeqCst);
    ST[4].fetch_add(changed, SeqCst); ST[5].fetch_add((dsum * 1000.0) as usize, SeqCst); ST[6].fetch_add(shared, SeqCst);
    // 3. draw through the original rasterisers, state re-applied (edx = 0) for each polygon
    let vb = crate::rast::vbuf();
    if vb < 0x10000 { return; }
    BUSY = true;
    // the held polygons were captured under HMV / HPR: draw them under the same matrices, then put the current ones back
    let mut mode = 0i32;
    (core::mem::transmute::<usize, I2>(GL[1]))(0x0ba0, &mut mode);
    let mm = core::mem::transmute::<usize, U1>(GL[2]); let push = core::mem::transmute::<usize, V0>(GL[3]);
    let pop = core::mem::transmute::<usize, V0>(GL[4]); let load = core::mem::transmute::<usize, LM>(GL[5]);
    mm(0x1701); push(); load(core::ptr::addr_of!(HPR).cast());
    mm(0x1700); push(); load(core::ptr::addr_of!(HMV).cast());
    for pl in polys[..np].iter() {
        for i in 0..pl.cnt as usize { core::ptr::copy_nonoverlapping(verts[pl.first as usize + i].as_ptr(), (vb + VS * i) as *mut u8, VS); }
        crate::rast::call_orig(pl.idx as usize, pl.rec.as_ptr() as usize, 0);
    }
    mm(0x1701); pop(); mm(0x1700); pop(); mm(mode as u32);
    BUSY = false;
}
