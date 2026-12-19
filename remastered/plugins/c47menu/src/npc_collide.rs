//! c47menu: guards and NPCs no longer walk into solid scenery (feature `npc_collision`, ini [Npc] Collide=1;
//! tasks/notes/npc-collision.md).
//!
//! The engine's NPC movement (path grid + root motion, or a straight RunToAbsolute) has no world collision at all: a
//! guard walks through a pillar or tree trunk that stops 47. This module gives each living NPC the hero's own
//! "can he stand here" test: scene vfunc 0x3d8(matrix[9], pos[3], extents[3], 1, mask 0x200000, 1) -> an iterator
//! (vfunc 0x14 = anything hit) released with scene vfunc 0x3dc (the call 0x0fde7a00 / 0x0fde56c0 / 0x0fde5d30 make).
//! Game thread, every frame (overlay.rs ov_swap -> nc_frame):
//!   - the character list is refreshed every 30 frames (the object table scan is the costly part);
//!   - per NPC the last position that was FREE is kept. A move from free into blocked is undone: first the sliding
//!     moves (x only, then z only, keeping the free one), else the last free position. Written as a delta into the
//!     NPC's group position (+8..+0x10 of [tlo+0x44]) so the path / animation drivers go on from the corrected spot.
//!   - left alone: anyone inside geometry when first seen (until he is free), bodies (+0x76e), steps over TeleportCm
//!     in one frame (spawns, scripted entries through invisible walls, elevators), NPCs farther than FarCm from 47.
//! Test export c47menu_npc = [checks, blocked frames, pushed back, slid, teleports seen, avg cycles per frame, frames,
//! tracked now]; c47menu_npc_probe(float[6] x y z hx hy hz) = 1 when the box hits something.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const MAXN: usize = 128;
static NC_ON: AtomicUsize = AtomicUsize::new(0);
static NC_FRAMES: AtomicUsize = AtomicUsize::new(0);
struct Cfg { hx: f32, hy: f32, hz: f32, y0: f32, tele: f32, far: f32 }
static mut CFG: Cfg = Cfg { hx: 25.0, hy: 50.0, hz: 25.0, y0: 60.0, tele: 150.0, far: 6000.0 };
#[derive(Clone, Copy)]
struct Npc { tlo: usize, free: [f32; 3], seen: bool, side: f32, held: usize }
static mut NPCS: [Npc; MAXN] = [Npc { tlo: 0, free: [0.0; 3], seen: false, side: 1.0, held: 0 }; MAXN];
static mut NN: usize = 0;
static mut CYC: u64 = 0;

#[no_mangle]
pub static mut c47menu_npc: [i32; 16] = [0; 16];
unsafe fn dbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_npc) as *mut i32).add(i) }
unsafe fn bump(i: usize) { *dbg(i) += 1; }

unsafe fn scene(nv: &Nav) -> usize {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x60) { return 0; }
    let x = u32at(si + 0x59);
    if !ok(x, 0x110) { return 0; }
    let s = u32at(x + 0x10a);
    if s < 0x10000 || !ok(s, 8) { 0 } else { s }
}

/// 1 when the box (half extents h, centre p, no rotation) hits solid scenery of class 0x200000.
unsafe fn hit(sc: usize, p: [f32; 3], h: [f32; 3]) -> bool {
    let m: [f32; 9] = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0];
    let q: unsafe extern "thiscall" fn(usize, *const f32, *const f32, *const f32, i32, u32, i32) -> usize =
        core::mem::transmute(u32at(u32at(sc) + 0x3d8));
    let it = q(sc, m.as_ptr(), p.as_ptr(), h.as_ptr(), 1, 0x200000, 1);
    if it == 0 { return false; }
    let any: unsafe extern "thiscall" fn(usize) -> i32 = core::mem::transmute(u32at(u32at(it) + 0x14));
    let r = any(it) & 0xff != 0;
    let rel: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(sc) + 0x3dc));
    rel(sc, it);
    r
}
unsafe fn blocked(sc: usize, c: &Cfg, p: [f32; 3]) -> bool {
    hit(sc, [p[0], p[1] + c.y0, p[2]], [c.hx, c.hy, c.hz])
}

/// Is the straight move a -> b free all the way? Samples at most 8 cm apart: a step bigger than a pole's inside (the box
/// is narrower than a 50 cm pole) would otherwise jump over its faces (seen: a 41 cm step in one frame).
unsafe fn seg_free(sc: usize, c: &Cfg, a: [f32; 3], b: [f32; 3]) -> bool {
    let d = sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]) + (b[2] - a[2]) * (b[2] - a[2]));
    let n = (d / 8.0) as usize + 1;
    for k in 1..=n.min(30) {
        let f = k as f32 / n as f32;
        if blocked(sc, c, [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f]) { return false; }
    }
    true
}

/// World position of a character (vfunc 0x190 = the SetAbsolutePosition native's read; saves.rs).
unsafe fn wpos(t: usize) -> Option<[f32; 3]> {
    let mut m = [0u8; 52]; let mut q = [0f32; 4];
    let get: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) = core::mem::transmute(u32at(u32at(t) + 0x190));
    get(t, m.as_mut_ptr(), q.as_mut_ptr());
    if q[..3].iter().all(|v| v.is_finite() && v.abs() < 1.0e7) { Some([q[0], q[1], q[2]]) } else { None }
}
/// Move him by a world delta: his group's own position (+8..+0x10) takes the same delta (parents here are unrotated).
unsafe fn shift(t: usize, d: [f32; 3]) {
    let g = u32at(t + 0x44);
    if !ok(g, 0x14) { return; }
    for i in 0..3 { ((g + 8 + 4 * i) as *mut f32).write_unaligned(f32at(g + 8 + 4 * i) + d[i]); }
}

unsafe fn live(nv: &Nav, t: usize) -> bool {
    u32at(t) == rl(nv, VT_TLO) && ok(t, 0xa48) && *((t + 0x76e) as *const u8) == 0 && ok(u32at(t + 0x44), 0x40)
}

unsafe fn refresh(nv: &Nav) {
    let vt = rl(nv, VT_TLO);
    let old = NPCS;
    let mut n = 0usize;
    for_objects(nv, &mut |t| {
        if n >= MAXN || u32at(t) != vt || !live(nv, t) { return; }
        let mut e = Npc { tlo: t, free: [0.0; 3], seen: false, side: if (t >> 4) & 1 == 0 { 1.0 } else { -1.0 }, held: 0 };
        for k in 0..MAXN { if old[k].tlo == t { e = old[k]; break; } }
        NPCS[n] = e; n += 1;
    });
    NN = n;
}

pub(crate) unsafe fn nc_frame() {
    if NC_ON.load(SeqCst) == 0 { return; }
    let Some(nv) = &NAV else { return };
    let h = hero(nv);
    if h == 0 || !ok(h, 0x8f4) { NN = 0; return; }
    let t0 = core::arch::x86::_rdtsc();
    let fr = NC_FRAMES.fetch_add(1, SeqCst);
    if fr % 30 == 0 { refresh(nv); }
    let sc = scene(nv);
    if sc == 0 { return; }
    let c = &*core::ptr::addr_of!(CFG);
    let hp = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
    *dbg(7) = NN as i32;
    for i in 0..NN {
        let e = &mut (*core::ptr::addr_of_mut!(NPCS))[i];
        if !live(nv, e.tlo) { e.seen = false; continue; }
        let Some(p) = wpos(e.tlo) else { continue };
        let (dx, dz) = (p[0] - hp[0], p[2] - hp[2]);
        if dx * dx + dz * dz > c.far * c.far { e.seen = false; continue; }
        if e.seen {
            let (mx, my, mz) = (p[0] - e.free[0], p[1] - e.free[1], p[2] - e.free[2]);
            let d2 = mx * mx + my * my + mz * mz;
            if d2 < 0.01 { continue; }                                   // not moving
            // a TELEPORT is a sideways jump (xz only): a drop off a ledge (dy 80 + dx 135 in one frame) is a move and must still be
            // checked. A jump that lands INSIDE geometry shortly after we held him back (< 2 s) is the engine's own anti-stuck snap
            // forward (C1_4: held at a pole, then 146-166 cm in one frame, through it; 3 of 3 runs with 47 teleported nearby, which
            // only shifted the timing): treat it as a move, not a teleport, so it is undone like any other.
            if mx * mx + mz * mz > c.tele * c.tele {
                let snap = e.held != 0 && fr.wrapping_sub(e.held) < 60 && mx * mx + mz * mz < 400.0 * 400.0 && blocked(sc, c, p);
                if !snap { e.free = p; bump(4); if blocked(sc, c, p) { e.seen = false; } continue; }
            }
        }
        bump(0);
        if !e.seen {
            if !blocked(sc, c, p) { e.free = p; e.seen = true; }       // first sight: free = tracked, inside geometry = left alone
            continue;
        }
        if seg_free(sc, c, e.free, p) { e.free = p; continue; }
        bump(1);
        let f = e.free;
        let ax = [p[0], p[1], f[2]]; let az = [f[0], p[1], p[2]];       // slide: keep the x move / the z move
        let (mx, mz) = ((p[0] - f[0]).abs(), (p[2] - f[2]).abs());
        let order = if mx >= mz { [ax, az] } else { [az, ax] };
        let mut to = f;
        let mut slid = false;
        for cand in order {
            if (cand[0] - f[0]).abs() + (cand[2] - f[2]).abs() > 0.01 && seg_free(sc, c, f, cand) { to = cand; slid = true; break; }
        }
        if !slid {                                                      // a dead-on push into a flat face (no sideways part to slide
            let (vx, vz) = (p[0] - f[0], p[2] - f[2]);                  // along): step sideways instead, round it, either side
            let l = sqrt(vx * vx + vz * vz);
            if l > 0.01 {
                for k in 0..2 {
                    let s = if k == 0 { e.side } else { -e.side };
                    let cand = [f[0] - vz / l * l * s, p[1], f[2] + vx / l * l * s];
                    if seg_free(sc, c, f, cand) { to = cand; e.side = s; bump(3); break; }
                }
            }
        }
        shift(e.tlo, [to[0] - p[0], to[1] - p[1], to[2] - p[2]]);
        e.free = to; e.held = fr.max(1);
        if slid { bump(3); } else { bump(2); }
    }
    CYC += core::arch::x86::_rdtsc().wrapping_sub(t0);
    *dbg(6) = (fr + 1) as i32;
    *dbg(5) = (CYC / (fr as u64 + 1)) as i32;
}

pub(crate) unsafe fn nc_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let g = |key: &[u8], def: i32| f(b"Npc\0".as_ptr(), key.as_ptr(), def, ini) as i32;
    if g(b"Collide\0", 0) == 0 { return; }
    CFG = Cfg { hx: g(b"HalfX\0", 25) as f32, hy: g(b"HalfY\0", 50) as f32, hz: g(b"HalfZ\0", 25) as f32,
                y0: g(b"BoxY\0", 60) as f32, tele: g(b"TeleportCm\0", 150) as f32, far: g(b"FarCm\0", 6000) as f32 };
    NC_ON.store(1, SeqCst);
}

/// Tests: the box probe (float[6]: x y z, half extents) -> 1 hit, 0 free, 2 no scene.
#[no_mangle]
pub extern "system" fn c47menu_npc_probe(a: *const f32) -> u32 {
    unsafe {
        let Some(nv) = &NAV else { return 2 };
        let sc = scene(nv);
        if sc == 0 || a.is_null() { return 2; }
        hit(sc, [*a, *a.add(1), *a.add(2)], [*a.add(3), *a.add(4), *a.add(5)]) as u32
    }
}
