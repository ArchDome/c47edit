//! c47turn: FOOT STANCE on stairs and kerbs (owner playtest 020, F12 001-008: "the feet bias toward staying together, one
//! leg angled unnaturally to stay next to the other"; F12 005, one foot a step up and both planted, is the good case).
//! c47turn.ini [Move] FootStance (missing = 0: WORK IN PROGRESS, see tasks/notes/movement-020.md item 2).
//!
//! How the engine places 47's feet (HitmanDlc, decompile + tools/re/foot_probe.py): each foot is an IK link object
//! (hero+0x2ea9 left, +0x2ead right; link vtable 0xfec9874). Hero vfunc 0x86c (0xfdeea00, `ret 8`, args = his matrix
//! rows (row 0 forward, row 1 up, row 2 sideways) and position) runs every frame: a foot whose floor (hero vfunc 0x918)
//! is 1..85 cm above it is planted on the world (link vfunc 0x54(0), bit 8 of link+0x100, position via link vfunc
//! 0x4c(mat, pos, f64)); otherwise it is put back ON THE BODY beside the other foot (x +-0.5 x hero+0x2e75, z 0).
//! When 47 stops, his standing pose ends with the feet side by side (measured: 20 cm apart sideways, 0-1 cm along).
//! Stopping at a kerb or step edge, the leg IK then lifts one foot ~11 cm onto the step right next to the other:
//! the owner's angled leg (foot_probe --walk: kerb at spot 002 toe gap 11.4 cm with the feet 0.5 cm apart along him,
//! stairs at 005 10.8 cm / 8 cm).
//!
//! Fix, after vfunc 0x86c while he stands still with both feet planted (once per stop, after STILL_S): if the floors
//! under the two feet differ by more than GAP cm, every pair of positions for the two feet along his facing (each foot
//! -30..+30 cm in 5 cm steps, sideways as it is) is scored: a foot must stand flat on one surface (floor at heel, toe and
//! both sides within FLAT cm), feet at different heights must be a stride apart along him (>= STRIDE cm, like 005)
//! and at most 35 cm in height / 50 cm along apart; the cheapest (least moved) pair wins. The feet that move take a
//! short step there (STEP_S, lifted up to 6 cm in the middle), in game time, one after the other. Walking again ends it
//! (the engine unplants them as usual). The engine pulls a re-placed foot back 6-20 cm on some frames (not via the
//! balance test 0x888 as far as measured); it is put back each frame after vfunc 0x86c (HOLD). Skipping vfunc 0x86c while
//! holding was tried: feet then jumped up to 16 cm (another engine step moves them too).
use crate::*;

pub(crate) static mut ON: bool = false;                // [Move] FootStance (missing = 0 until it passes test_foot_stance)
pub(crate) static mut DEBUG_FLOORS: bool = false;      // [Move] FootStanceDebug (tests): c47turn_feet[13..18] every frame
const VF_FOOT: usize = 0x86c;                          // hero vfunc: foot plant / unplant (0xfdeea00, ret 8)
const VF_FLOOR: usize = 0x918;                         // hero vfunc: floor height under a point (pos, out obj) -> st0, ret 8
const LINK_GET: usize = 0x30;                          // link vfunc (mat out, pos out, hero mat, hero pos), ret 0x10
const LINK_SET: usize = 0x4c;                          // link vfunc (mat, pos, f64), ret 0x10
const LINK_ATTACH: usize = 0x54;                       // link vfunc (parent; 0 = the world), ret 4
const FOOT: [usize; 2] = [0x2ea9, 0x2ead];             // left, right
const GAP: f32 = 4.0;                                  // cm: floors closer than this = flat ground, nothing to do
const FLAT: f32 = 2.5;                                 // cm: a foot is flat when its heel / toe / sides are this close
const STRIDE: f32 = 22.0;                              // cm along him between feet on two levels
const STILL_S: f64 = 0.25;                             // s standing still before the stance is judged
const STEP_S: f64 = 0.30;                              // s a corrective step takes
const BALANCE: f32 = 25.0;                             // cm: the engine's balance limit is 30 (0x888)

/// Distance from p to the segment a-b (as 0xfdec7d0: along beyond the ends adds, across is the 3D perpendicular).
fn seg_dist(p: &[f32; 3], a: &[f32; 3], b: &[f32; 3]) -> f32 {
    let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    let l = sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).max(1e-3);
    let u = [d[0] / l, d[1] / l, d[2] / l];
    let r = [p[0] - a[0], p[1] - a[1], p[2] - a[2]];
    let t = r[0] * u[0] + r[1] * u[1] + r[2] * u[2];
    let c = [r[0] - u[0] * t, r[1] - u[1] * t, r[2] - u[2] * t];
    let mut q = c[0] * c[0] + c[1] * c[1] + c[2] * c[2];
    if t > l { q += (t - l) * (t - l); }
    if t < 0.0 { q += t * t; }
    sqrt(q)
}

const HOLD_MAX_CM: f32 = 80.0;                         // a held foot further than this from his position is stale
static mut ORIG: usize = 0;                            // the engine's vfunc 0x86c
static mut STILL_T: f64 = -1.0;                        // game time he stopped (-1 = moving)
static mut DONE: bool = false;                         // this stop's stance is judged
static mut STEPS: [(i32, [f32; 3], [f32; 3]); 2] = [(-1, [0.0; 3], [0.0; 3]); 2];   // (foot, from, to) queue
static mut STEP_T: f64 = -1.0;                         // game time the current step started
static mut STEP_MAT: [f32; 9] = [0.0; 9];
static mut HOLD: [(i32, [f32; 3], [f32; 9]); 2] = [(-1, [0.0; 3], [0.0; 9]); 2];   // feet put down, held while he stands

/// Tests: [0] stops judged, [1] stances changed, [2] last floor gap (f32 cm), [3] / [4] last chosen move L / R (f32 cm,
/// + = forward), [5] step frames driven, [6] 1 = hooked, [7] last floor under the left foot (f32), [8] right (f32),
/// [9] candidates rejected as not flat (last judge), [10] last best cost (f32), [11] largest distance a held foot had
/// been moved from its spot by the engine before we put it back (f32 cm, this stop), [12] held-foot frames,
/// [13] / [14] floor under the left / right foot link now (f32, every frame once the stop is judged), [15] / [16] the
/// links' height now (f32), [17] held-foot frames the engine had unplanted it (bit 8 off after vfunc 0x86c),
/// [18] held-foot frames 0x888 (balance) said "off balance", [19] held foot's height over his position along his up row
/// (f32, last), [20] its horizontal distance from him (f32, last)
#[no_mangle]
pub static mut c47turn_feet: [u32; 21] = [0; 21];

unsafe fn vf(obj: usize, off: usize) -> usize { ((obj as *const usize).read_unaligned() as *const usize).add(off / 4).read_unaligned() }

unsafe fn floor_at(hero: usize, p: &[f32; 3]) -> f32 {
    let f: extern "thiscall" fn(usize, *const f32, usize) -> f64 = core::mem::transmute(vf(hero, VF_FLOOR));
    f(hero, p.as_ptr(), 0) as f32
}

unsafe fn link_get(link: usize, m: *const f32, q: *const f32) -> ([f32; 9], [f32; 3]) {
    let f: extern "thiscall" fn(usize, *mut f32, *mut f32, *const f32, *const f32) -> u32 = core::mem::transmute(vf(link, LINK_GET));
    let (mut mm, mut p) = ([0f32; 12], [0f32; 4]);                 // room to spare
    f(link, mm.as_mut_ptr(), p.as_mut_ptr(), m, q);
    let mut r = [0f32; 9]; r.copy_from_slice(&mm[..9]);
    (r, [p[0], p[1], p[2]])
}

unsafe fn link_put(link: usize, mat: &[f32; 9], p: &[f32; 3]) {
    let at: extern "thiscall" fn(usize, usize) -> u32 = core::mem::transmute(vf(link, LINK_ATTACH));
    at(link, 0);
    let set: extern "thiscall" fn(usize, *const f32, *const f32, f64) -> u32 = core::mem::transmute(vf(link, LINK_SET));
    let mut mm = [0f32; 12]; mm[..9].copy_from_slice(mat);
    set(link, mm.as_ptr(), p.as_ptr(), 0.0);
    let fl = (link + 0x100) as *mut u32; fl.write_unaligned(fl.read_unaligned() | 8);
}

unsafe fn still(hero: usize) -> bool {
    let vx = ((hero + 0x2eda) as *const u32).read_unaligned() << 1;     // velocity x / z == +-0 (as the steady turn stub)
    let vz = ((hero + 0x2ee2) as *const u32).read_unaligned() << 1;
    let st = ((hero + 0x3034) as *const u32).read_unaligned();
    vx == 0 && vz == 0 && st & (0x1f | 0x60 | 0x400 | 0x2000) == 0      // not moving, turning, in 0x400 or falling
}

/// The engine's foot step, then ours (thiscall, 2 stack args: matrix, position).
unsafe extern "thiscall" fn foot_hook(hero: usize, m: *const f32, q: *const f32) -> u32 {
    let f: extern "thiscall" fn(usize, *const f32, *const f32) -> u32 = core::mem::transmute(ORIG);
    let ours = ON && (hero as *const u32).read_unaligned() as usize == rb(HERO_VTABLE, PREF_BASE, GC_DLC);
    let r = f(hero, m, q);
    if ours { stance(hero, m, q); }
    r
}

static mut GEN: u32 = 0;                               // hero_gen the state below belongs to
unsafe fn forget() {
    STILL_T = -1.0; DONE = false; STEPS = [(-1, [0.0; 3], [0.0; 3]); 2]; STEP_T = -1.0; HOLD = [(-1, [0.0; 3], [0.0; 9]); 2];
}
unsafe fn stance(hero: usize, m: *const f32, q: *const f32) {
    let dbg = core::ptr::addr_of_mut!(c47turn_feet) as *mut u32;
    let now = game_time();
    let link = [(hero + FOOT[0]) as *const usize, (hero + FOOT[1]) as *const usize].map(|p| p.read_unaligned());
    if link[0] < 0x10000 || link[1] < 0x10000 { return; }
    // a3-fix2: a load / restart while he stood still kept the old level's held feet (world positions) and step queue
    let g = crate::hero_gen(hero);
    if g != GEN { GEN = g; forget(); }
    if !still(hero) { forget(); return; }
    if STILL_T < 0.0 { STILL_T = now; *dbg.add(11) = 0; }
    // feet already put down stay there while he stands (the engine pulls a re-placed foot back beside the other one)
    for i in 0..2 {
        let (k, p, mat) = HOLD[i];
        if k < 0 { continue; }
        // a held foot far from him is not his any more (moved by the game: a teleport, a cut scene): let go of both
        let (rx, rz) = (p[0] - *q, p[2] - *q.add(2));
        if rx * rx + rz * rz > HOLD_MAX_CM * HOLD_MAX_CM { forget(); return; }
        let (_, cur) = link_get(link[k as usize], m, q);
        if ((link[k as usize] + 0x100) as *const u32).read_unaligned() & 8 == 0 { *dbg.add(17) = (*dbg.add(17)).wrapping_add(1); }
        let r = [p[0] - *q, p[1] - *q.add(1), p[2] - *q.add(2)];
        *dbg.add(19) = (r[0] * *m.add(3) + r[1] * *m.add(4) + r[2] * *m.add(5)).to_bits();
        *dbg.add(20) = sqrt(r[0] * r[0] + r[2] * r[2]).to_bits();
        let d = sqrt((cur[0] - p[0]) * (cur[0] - p[0]) + (cur[1] - p[1]) * (cur[1] - p[1]) + (cur[2] - p[2]) * (cur[2] - p[2]));
        if d > f32::from_bits(*dbg.add(11)) { *dbg.add(11) = d.to_bits(); }
        if d > 0.05 { link_put(link[k as usize], &mat, &p); }
        if DEBUG_FLOORS && (i == 1 || HOLD[1].0 < 0) {
            let bal: extern "thiscall" fn(usize, *const f32, *const f32) -> u32 = core::mem::transmute(vf(hero, 0x888));
            if bal(hero, m, q) & 0xff != 0 { *dbg.add(18) = (*dbg.add(18)).wrapping_add(1); }
        }
        *dbg.add(12) = (*dbg.add(12)).wrapping_add(1);
    }
    // a step in progress
    if STEPS[0].0 >= 0 {
        if STEP_T < 0.0 { STEP_T = now; STEP_MAT = link_get(link[STEPS[0].0 as usize], m, q).0; }
        let t = (((now - STEP_T) / STEP_S) as f32).max(0.0).min(1.0);
        let (k, a, b) = STEPS[0];
        let lift = 4.0 * t * (1.0 - t) * 6.0;
        let p = [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t + lift, a[2] + (b[2] - a[2]) * t];
        link_put(link[k as usize], &*core::ptr::addr_of!(STEP_MAT), &p);
        *dbg.add(5) = (*dbg.add(5)).wrapping_add(1);
        if t >= 1.0 {
            let slot = if HOLD[0].0 < 0 || HOLD[0].0 == k { 0 } else { 1 };
            HOLD[slot] = (k, b, STEP_MAT);
            STEPS[0] = STEPS[1]; STEPS[1] = (-1, [0.0; 3], [0.0; 3]); STEP_T = -1.0;
        }
        return;
    }
    if DONE {
        if DEBUG_FLOORS {                               // tests: floors / heights under the feet now (engine calls every frame)
            let (_, c0) = link_get(link[0], m, q); let (_, c1) = link_get(link[1], m, q);
            let top = c0[1].max(c1[1]) + 30.0;
            *dbg.add(13) = floor_at(hero, &[c0[0], top, c0[2]]).to_bits(); *dbg.add(14) = floor_at(hero, &[c1[0], top, c1[2]]).to_bits();
            *dbg.add(15) = c0[1].to_bits(); *dbg.add(16) = c1[1].to_bits();
        }
        return;
    }
    if now - STILL_T < STILL_S { return; }
    let planted = |l: usize| ((l + 0x100) as *const u32).read_unaligned() & 8 != 0;
    if !planted(link[0]) || !planted(link[1]) { return; }
    DONE = true;
    *dbg = (*dbg).wrapping_add(1);
    let (m0, p0) = link_get(link[0], m, q); let (m1, p1) = link_get(link[1], m, q);
    let pos = [p0, p1];
    let toe = [[m0[0] * 8.0, m0[1] * 8.0, m0[2] * 8.0], [m1[0] * 8.0, m1[1] * 8.0, m1[2] * 8.0]];
    // his facing (row 0) and side (row 2), flat
    let (fx, fz) = { let (x, z) = (*m, *m.add(2)); let l = sqrt(x * x + z * z).max(1e-3); (x / l, z / l) };
    let (sx, sz) = (-fz, fx);
    // every floor query starts 30 cm over the higher foot: the engine's query finds floors at and under the point
    // (0xfdeea00 asks at the foot for floors up to 85 cm over it), so asking at the LOWER foot's height for a spot under
    // the step read the low floor and slid that foot into the step
    let top = pos[0][1].max(pos[1][1]) + 30.0;
    let up = |p: &[f32; 3]| [p[0], top, p[2]];
    let h = [floor_at(hero, &up(&pos[0])), floor_at(hero, &up(&pos[1]))];
    *dbg.add(7) = h[0].to_bits(); *dbg.add(8) = h[1].to_bits();
    *dbg.add(2) = (h[0] - h[1]).abs().to_bits();
    if !((h[0] - h[1]).abs() > GAP) { return; }
    // per foot, per offset: floor at the centre and whether the whole foot is on one surface
    let mut cand = [[(0f32, false); 13]; 2];
    let mut rejected = 0u32;
    for k in 0..2 {
        for i in 0..13 {
            let s = (i as f32 - 6.0) * 5.0;
            let c = [pos[k][0] + fx * s, top, pos[k][2] + fz * s];
            let pt = |a: f32, b: f32| [c[0] + fx * a + sx * b, c[1], c[2] + fz * a + sz * b];
            let hc = floor_at(hero, &c);
            let mut lo = hc; let mut hi = hc;
            for (a, b) in [(10.0, 0.0), (-10.0, 0.0), (0.0, 5.0), (0.0, -5.0)] {
                let v = floor_at(hero, &pt(a, b)); lo = lo.min(v); hi = hi.max(v);
            }
            let flat = hi - lo <= FLAT;
            if !flat { rejected += 1; }
            cand[k][i] = (hc, flat);
        }
    }
    *dbg.add(9) = rejected;
    // the engine's balance test (hero vfunc 0x888 = 0xfdec7d0): the floor point under him (ray down from his position)
    // must lie within 30 cm (3D, 0xfeb18f0) of the segment between the two feet's points 8 cm along their own facing
    // (link matrix row 0), else both feet are put back beside him every frame. Candidates keep 5 cm margin.
    let body = [*q, floor_at(hero, &[*q, top.max(*q.add(1)), *q.add(2)]), *q.add(2)];
    // along-him coordinate of each foot now
    let along = |p: &[f32; 3]| (p[0] - pos[0][0]) * fx + (p[2] - pos[0][2]) * fz;
    let (a0, a1) = (0.0f32, along(&pos[1]));
    let mut best = (f32::MAX, 6usize, 6usize);
    for i in 0..13 {
        for j in 0..13 {
            let (s0, s1) = ((i as f32 - 6.0) * 5.0, (j as f32 - 6.0) * 5.0);
            let ((h0, f0), (h1, f1)) = (cand[0][i], cand[1][j]);
            let mut cost = s0.abs() + s1.abs();
            if !f0 { cost += 100.0; }
            if !f1 { cost += 100.0; }
            let dh = (h0 - h1).abs(); let stride = ((a0 + s0) - (a1 + s1)).abs();
            if dh > GAP && stride < STRIDE { cost += 60.0; }
            if dh > 35.0 || stride > 50.0 { cost += 200.0; }
            let a = [pos[0][0] + fx * s0 + toe[0][0], h0 + toe[0][1], pos[0][2] + fz * s0 + toe[0][2]];
            let b = [pos[1][0] + fx * s1 + toe[1][0], h1 + toe[1][1], pos[1][2] + fz * s1 + toe[1][2]];
            if seg_dist(&body, &a, &b) > BALANCE { cost += 200.0; }
            if cost < best.0 { best = (cost, i, j); }
        }
    }
    *dbg.add(10) = best.0.to_bits();
    let (s0, s1) = ((best.1 as f32 - 6.0) * 5.0, (best.2 as f32 - 6.0) * 5.0);
    *dbg.add(3) = s0.to_bits(); *dbg.add(4) = s1.to_bits();
    if best.0 >= 100.0 || (s0 == 0.0 && s1 == 0.0) { return; }      // nothing better than now
    let to = |k: usize, s: f32, hk: f32| [pos[k][0] + fx * s, hk, pos[k][2] + fz * s];
    let mut n = 0;
    // the foot that moves further first
    let order = if s0.abs() >= s1.abs() { [(0usize, s0, cand[0][best.1].0), (1, s1, cand[1][best.2].0)] }
                else { [(1usize, s1, cand[1][best.2].0), (0, s0, cand[0][best.1].0)] };
    for (k, s, hk) in order {
        if s != 0.0 { STEPS[n] = (k as i32, pos[k], to(k, s, hk)); n += 1; }
    }
    *dbg.add(1) = (*dbg.add(1)).wrapping_add(1);
}

/// Point hero vtable slot 0x86c at foot_hook (the slot must still hold the engine's 0xfdeea00).
pub(crate) unsafe fn install(dlc: usize, _vprot: FnVirtualProtect) {
    let slot = (rb(HERO_VTABLE, PREF_BASE, dlc) + VF_FOOT) as *mut usize;
    let orig = rb(0x0fde_ea00, PREF_BASE, dlc);
    if slot.read_unaligned() != orig { return; }
    ORIG = orig;
    if !crate::vprot::write_slot(slot, foot_hook as usize) { return; }  // can't fault (startup-death-1224)
    (*core::ptr::addr_of_mut!(c47turn_feet))[6] = 1;
}
