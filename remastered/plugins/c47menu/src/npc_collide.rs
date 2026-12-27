//! c47menu: guards and NPCs no longer walk into solid scenery (feature `npc_collision`, ini [Npc] Collide=1;
//! tasks/notes/npc-collision.md).
//!
//! The engine's NPC movement (path grid + root motion, or a straight RunToAbsolute) has no world collision at all: a
//! guard walks through a pillar or tree trunk that stops 47. This module gives each living NPC the hero's own
//! "can he stand here" test: scene vfunc 0x3d8(matrix[9], pos[3], extents[3], 1, mask 0x200000, 1) -> an iterator
//! (vfunc 0x14 = anything hit) released with scene vfunc 0x3dc (the call 0x0fde7a00 / 0x0fde56c0 / 0x0fde5d30 make).
//! [Npc] NpcDrawnWhereHeld (feature guards_drawn_where_held): 0 = the default, `work_042`: everything as in playtest 042. 1 = what follows here.
//! Game thread, every frame, before it is drawn (camera.rs cg_frame -> nc_draw; overlay.rs ov_swap -> nc_frame when no camera was set):
//!   - the character list is refreshed every 500 ms of game time and at once after a load (the object table scan is the costly part);
//!   - per NPC the last position that was FREE is kept. A move from free into blocked is undone: first the sliding
//!     moves (x only, then z only, keeping the free one), else the last free position. Written as a delta into the
//!     NPC's group position (+8..+0x10 of [tlo+0x44]) so the path / animation drivers go on from the corrected spot.
//!   - the engine's path driver does not notice that he is held: his path point runs on, and 1-3 s later the held guard was
//!     put on it in one jump of 150-450 cm - through whatever wall was between (playtest 042: "guards running straight through
//!     walls"; C1_4, test_hunt_walls: 13 in 100 s, 12 of them such jumps). So a jump of a held guard is judged by the straight line
//!     to the new spot, at chest height with a thin box (`tight`): a wall on it = undone like any step; no wall = he only
//!     brushed a corner or door frame (the baked paths pass them closer than the 25 cm box) and follows at 7.5 m/s
//!     (faster when the gap is wide, at most 15 m/s), also after the engine's own walk has ended, so he does not fall behind any more. A guard already closer to a wall than the box (posts against a wall)
//!     is tracked with the thin box until he is clear, instead of not at all.
//!   - left alone: anyone inside geometry when first seen (until he is free), bodies (+0x76e), steps over TeleportCm
//!     in one frame (spawns, scripted entries through invisible walls, elevators), NPCs farther than FarCm from 47.
//!   - a placement is never undone (review 12-24): a script's SetAbsolutePosition and a load (saves.rs, checkpoint.rs `place`) call the
//!     character's vfunc 0x5a0; `placed` stands in its slot and forgets where that character was held. A load / level change (other
//!     47, other scene, game clock back or > 1 s on) forgets everybody. The engine's own catch-up jump does not come this way.
//!   - nothing happens while the game clock stands (pause menu): a held guard would go on by himself.
//! Test export c47menu_npc = [checks, blocked frames, pushed back, slid, teleports seen, avg cycles per frame, frames,
//! tracked now, placements, load resets, most samples of one move, frames done before the drawing, frames done after it,
//! longest stand ms (within 40 cm, path point > 1 m on), most kilocycles of one frame]; c47menu_npc_probe(float[6] x y z hx hy hz) = 1 when the box hits something.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const MAXN: usize = 128;
static NC_ON: AtomicUsize = AtomicUsize::new(0);
static NC_FRAMES: AtomicUsize = AtomicUsize::new(0);
struct Cfg { hx: f32, hy: f32, hz: f32, y0: f32, tele: f32, far: f32 }
static mut CFG: Cfg = Cfg { hx: 25.0, hy: 50.0, hz: 25.0, y0: 60.0, tele: 150.0, far: 6000.0 };
#[derive(Clone, Copy)]
struct Npc { tlo: usize, free: [f32; 3], seen: bool, side: f32, held: usize, tight: bool, hn: usize, hp: [f32; 3], round: usize, want: [f32; 3], chase: bool, stop: [f32; 3], sp: [f32; 3], sm: usize, sl: usize, way: [([f32; 3], usize); WAY] }
// all times in game ms, all speeds per second: the same at any frame rate
const CATCH: f32 = 750.0;                              // cm/s: a held guard's way back to his path point (at least), the fastest side step
const FASTEST: f32 = 1500.0;                           // cm/s: the most, however far behind. Without it he shot round a corner at 30 m/s: free frame by
                                                       // frame, but on screen (and in test_hunt_walls, 0.1 s apart) through the corner. 750 is too slow: stuck, then put 10 m on
const CLIP: f32 = 150.0;                               // cm behind his path point before he may brush past a corner (after going round)
const ROUND: usize = 3500;                             // ms of side steps before he gives up going round (reset when his way is free)
const SQUEEZE: usize = 1500;                           // ms of side steps before the thin box is enough (a gap between a pole and a table)
const HELD: usize = 4000;                              // ms after a hold in which a jump is the engine's catch-up, not a teleport
const STILL: usize = 650;                              // ms held on one spot = he may stand closer to things than the box
const SNAP: f32 = 1000.0;                              // cm: the longest catch-up jump (seen: 581)
const WAY: usize = 8;                                  // his last places, >= 15 ms apart: where he was 0.1 s ago
const SCAN: usize = 500;                               // ms between two scans for new characters
const RISE: f32 = 250.0;                               // cm: a move higher or lower than this in one frame = a teleport, for everyone
static mut NPCS: [Npc; MAXN] = [Npc { tlo: 0, free: [0.0; 3], seen: false, side: 1.0, held: 0, tight: false, hn: 0, hp: [0.0; 3], round: 0, want: [0.0; 3], chase: false, stop: [0.0; 3], sp: [0.0; 3], sm: 0, sl: 0, way: [([0.0; 3], 0); WAY] }; MAXN];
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

/// The thin box: 12 cm wide, 60-120 cm above the feet (over chairs and tables, under door lintels): is there a wall here?
unsafe fn wall(sc: usize, p: [f32; 3]) -> bool { hit(sc, [p[0], p[1] + 90.0, p[2]], [6.0, 30.0, 6.0]) }

/// Is the straight move a -> b free all the way (tight: for the thin box)? Samples at most 8 cm apart: a step bigger than a
/// pole's inside (the box is narrower than a 50 cm pole) would otherwise jump over its faces (seen: a 41 cm step in one frame).
unsafe fn seg_free(sc: usize, c: &Cfg, a: [f32; 3], b: [f32; 3], tight: bool) -> bool {
    let d = sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]) + (b[2] - a[2]) * (b[2] - a[2]));
    let n = (d / 8.0) as usize + 1;
    if n as i32 > *dbg(10) { *dbg(10) = n as i32; }
    for k in 1..=n {                                                    // (callers: at most SNAP across and RISE up = 129 samples)
        let f = k as f32 / n as f32;
        let q = [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f];
        if if tight { wall(sc, q) } else { blocked(sc, c, q) } { return false; }
    }
    true
}

/// A fast catch-up step f -> to (free itself) may still cut a corner for the eye: he comes along one side of it, and 0.1 s later he is far
/// down the other. So more than CATCH only when the line from where he was 0.1 s ago is free of walls too; else CATCH.
unsafe fn shown(sc: usize, c: &Cfg, e: &Npc, f: [f32; 3], to: [f32; 3], now: usize, ds: f32) -> [f32; 3] {
    let (x, z) = (to[0] - f[0], to[2] - f[2]);
    let l = sqrt(x * x + z * z);
    if l <= CATCH * ds + 0.1 { return to; }
    let mut old = f; let mut t = 0;
    for (p, w) in e.way { let a = now.wrapping_sub(w); if w > t && a >= 90 && a <= 250 { t = w; old = p; } }
    if t == 0 || seg_free(sc, c, old, to, true) { return to; }
    let k = CATCH * ds / l;
    [f[0] + x * k, f[1] + (to[1] - f[1]) * k, f[2] + z * k]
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
    ok(t, 0xa48) && u32at(t) == rl(nv, VT_TLO) && *((t + 0x76e) as *const u8) == 0 && ok(u32at(t + 0x44), 0x40)
}

unsafe fn refresh(nv: &Nav) {
    let vt = rl(nv, VT_TLO);
    let old = NPCS;
    let mut n = 0usize;
    for_objects(nv, &mut |t| {
        if n >= MAXN || u32at(t) != vt || !live(nv, t) { return; }
        let mut e = Npc { tlo: t, free: [0.0; 3], seen: false, side: if (t >> 4) & 1 == 0 { 1.0 } else { -1.0 }, held: 0, tight: false, hn: 0, hp: [0.0; 3], round: 0, want: [0.0; 3], chase: false, stop: [0.0; 3], sp: [0.0; 3], sm: 0, sl: 0, way: [([0.0; 3], 0); WAY] };
        for k in 0..MAXN { if old[k].tlo == t { e = old[k]; break; } }
        NPCS[n] = e; n += 1;
    });
    NN = n;
}

/// Which side is the shorter way round what stands in direction (ux, uz) of f: 1.0 / -1.0 (a side step moves by (-uz, ux) * side),
/// 0.0 = none within 3.2 m (C1_4's restaurant: the run past the poles met a table 25 cm from its near end and 2.5 m from the far one).
unsafe fn way_round(sc: usize, c: &Cfg, f: [f32; 3], ux: f32, uz: f32, tight: bool) -> f32 {
    let at = |fw: f32, sd: f32| [f[0] + ux * fw - uz * sd, f[1], f[2] + uz * fw + ux * sd];
    let bad = |q: [f32; 3]| if tight { wall(sc, q) } else { blocked(sc, c, q) };
    let mut open = [true, true];
    for n in 1..=8 {
        for k in 0..2 {
            let s = if k == 0 { 1.0 } else { -1.0 };
            let d = n as f32 * 40.0;
            if !open[k] { continue; }
            if bad(at(0.0, s * (d - 20.0))) || bad(at(0.0, s * d)) { open[k] = false; continue; }
            if !bad(at(25.0, s * d)) && !bad(at(45.0, s * d)) { return s; }
        }
    }
    0.0
}

/// In the characters' vtable slot 0x5a0 (set position: scripts, loads, `place`): he is where they want him, also behind a wall.
static PLACE: AtomicUsize = AtomicUsize::new(0);
unsafe extern "thiscall" fn placed(t: usize, m: *const u8, p: *const f32) -> usize {
    let f: unsafe extern "thiscall" fn(usize, *const u8, *const f32) -> usize = core::mem::transmute(PLACE.load(SeqCst));
    let r = f(t, m, p);
    for i in 0..NN.min(MAXN) {
        let e = &mut (*core::ptr::addr_of_mut!(NPCS))[i];
        if e.tlo == t { e.seen = false; e.held = 0; e.chase = false; bump(8); break; }
    }
    r
}
unsafe fn hook_place(nv: &Nav) {
    let a = rl(nv, VT_TLO) + 0x5a0;
    let me = placed as *const () as usize;
    if !ok(a, 4) || u32at(a) == me || !ok(u32at(a), 4) { return; }
    PLACE.store(u32at(a), SeqCst);
    crate::vprot::write_slot(a as *mut usize, me);
}

fn held_now(e: &Npc, now: usize) -> bool { e.held != 0 && now.wrapping_sub(e.held) < HELD }
static NC_MS: AtomicUsize = AtomicUsize::new(0);
static NC_SCAN: AtomicUsize = AtomicUsize::new(0);
static NC_HERO: AtomicUsize = AtomicUsize::new(0);
static NC_SCENE: AtomicUsize = AtomicUsize::new(0);

static NC_DREW: AtomicUsize = AtomicUsize::new(0);
static NC_SHOW: AtomicUsize = AtomicUsize::new(0);                       // [Npc] NpcDrawnWhereHeld
/// camera.rs, when the frame's camera is set: every character has moved, nothing is drawn yet. Until 12-24 the work was done after the
/// drawing (nc_frame in ov_swap) and the engine puts a held guard on his path point again every frame: 3105 of 3109 frames of guards
/// more than 30 cm off showed them there, through whatever was between, while every test read the corrected place after the frame.
pub(crate) unsafe fn nc_draw() {
    if NC_ON.load(SeqCst) != 0 && NC_SHOW.load(SeqCst) != 0 && NC_DREW.swap(1, SeqCst) == 0 { bump(11); nc_work(); }
}
/// After the drawing: NpcDrawnWhereHeld=0, or a frame without a camera call.
pub(crate) unsafe fn nc_frame() {
    if NC_ON.load(SeqCst) == 0 || NC_DREW.swap(0, SeqCst) == 1 { return; }
    bump(12); nc_work();
}
/// NpcDrawnWhereHeld=0 (default): playtest 042's own work on the characters, word for word (its source: 20ff850e), done after the drawing as
/// it was then. So the picture is 042's: the engine puts a held guard back on its path every frame and that is what is drawn. The owner
/// wants no guard who visibly stands (2026-12-24); the new work below drew them where they are held, up to 3 s on one spot.
/// Added to it, none of it to be seen: `live` checks the pointer first, a load or a script's placement forgets where he was held.
unsafe fn seg_042(sc: usize, c: &Cfg, a: [f32; 3], b: [f32; 3]) -> bool {
    let d = sqrt((b[0] - a[0]) * (b[0] - a[0]) + (b[1] - a[1]) * (b[1] - a[1]) + (b[2] - a[2]) * (b[2] - a[2]));
    let n = (d / 8.0) as usize + 1;
    for k in 1..=n.min(30) {
        let f = k as f32 / n as f32;
        if blocked(sc, c, [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f]) { return false; }
    }
    true
}
unsafe fn work_042(nv: &Nav, sc: usize, c: &Cfg, hp: [f32; 3], fr: usize) {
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
        if seg_042(sc, c, e.free, p) { e.free = p; continue; }
        bump(1);
        let f = e.free;
        let ax = [p[0], p[1], f[2]]; let az = [f[0], p[1], p[2]];       // slide: keep the x move / the z move
        let (mx, mz) = ((p[0] - f[0]).abs(), (p[2] - f[2]).abs());
        let order = if mx >= mz { [ax, az] } else { [az, ax] };
        let mut to = f;
        let mut slid = false;
        for cand in order {
            if (cand[0] - f[0]).abs() + (cand[2] - f[2]).abs() > 0.01 && seg_042(sc, c, f, cand) { to = cand; slid = true; break; }
        }
        if !slid {                                                      // a dead-on push into a flat face (no sideways part to slide
            let (vx, vz) = (p[0] - f[0], p[2] - f[2]);                  // along): step sideways instead, round it, either side
            let l = sqrt(vx * vx + vz * vz);
            if l > 0.01 {
                for k in 0..2 {
                    let s = if k == 0 { e.side } else { -e.side };
                    let cand = [f[0] - vz / l * l * s, p[1], f[2] + vx / l * l * s];
                    if seg_042(sc, c, f, cand) { to = cand; e.side = s; bump(3); break; }
                }
            }
        }
        shift(e.tlo, [to[0] - p[0], to[1] - p[1], to[2] - p[2]]);
        e.free = to; e.held = fr.max(1);
        if slid { bump(3); } else { bump(2); }
    }
}
unsafe fn nc_work() {
    let Some(nv) = &NAV else { return };
    let h = hero(nv);
    if h == 0 || !ok(h, 0x8f4) { NN = 0; return; }
    let t0 = core::arch::x86::_rdtsc();
    let fr = NC_FRAMES.fetch_add(1, SeqCst);
    let sc = scene(nv);
    if sc == 0 { return; }
    let now = (sus_now(nv) * 1000.0).max(1.0) as usize;                  // game clock, ms
    let last = NC_MS.swap(now, SeqCst);
    let (h0, s0) = (NC_HERO.swap(h, SeqCst), NC_SCENE.swap(sc, SeqCst));
    let fresh = h0 != h || s0 != sc || now < last || now - last > 1000;
    if fresh {                                                           // a load or a new level: nobody is held any more
        for i in 0..MAXN { let e = &mut (*core::ptr::addr_of_mut!(NPCS))[i]; e.seen = false; e.held = 0; e.chase = false; }
        bump(9);
    }
    let old = NC_SHOW.load(SeqCst) == 0;
    // the scan goes over every object: twice a second at any frame rate (by frames it was 5.5 a second at 165 fps)
    if fresh || now.wrapping_sub(NC_SCAN.load(SeqCst)) >= SCAN { NC_SCAN.store(now, SeqCst); refresh(nv); hook_place(nv); }
    let dt = now.wrapping_sub(last).min(100);
    if dt == 0 && !old { return; }                                       // the clock stands (pause menu)
    let ds = dt as f32 / 1000.0;
    let c = &*core::ptr::addr_of!(CFG);
    let hp = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
    *dbg(7) = NN as i32;
    if old { work_042(nv, sc, c, hp, fr); }
    for i in 0..if old { 0 } else { NN } {
        let e = &mut (*core::ptr::addr_of_mut!(NPCS))[i];
        if !live(nv, e.tlo) { e.seen = false; continue; }
        let Some(mut p) = wpos(e.tlo) else { continue };
        let at = p;                                                      // where the engine has him
        let (dx, dz) = (p[0] - hp[0], p[2] - hp[2]);
        if dx * dx + dz * dz > c.far * c.far { e.seen = false; continue; }
        if e.seen {
            let (mx, my, mz) = (p[0] - e.free[0], p[1] - e.free[1], p[2] - e.free[2]);
            let d2 = mx * mx + my * my + mz * mz;
            if d2 < 0.01 {                                               // not moving. The engine ends a leg by its own clock: one held
                if !e.chase || !held_now(e, now) { e.chase = false; continue; }      // back on the way still has the rest to go
                p = e.want;
                let (wx, wz) = (p[0] - at[0], p[2] - at[2]);
                if wx * wx + wz * wz < 60.0 * 60.0 { e.chase = false; continue; }            // near enough
            }
            // a TELEPORT is a sideways jump (xz only): a drop off a ledge (dy 80 + dx 135 in one frame) is a move and must still be
            // checked. A jump shortly after we held him back is the engine putting him on his path point again (C1_4: 146-452 cm
            // in one frame): no teleport, judged below like any other move.
            let xz2 = mx * mx + mz * mz;
            if my.abs() > RISE || (xz2 > c.tele * c.tele && !(held_now(e, now) && xz2 < SNAP * SNAP)) {
                bump(4); e.free = p; e.held = 0; e.chase = false; e.seen = !wall(sc, p); e.tight = e.seen && blocked(sc, c, p); continue;
            }
        }
        let rest = e.seen && p != at;                                   // the engine stands still, he goes on
        bump(0);
        if !e.seen {                                                    // first sight: inside a wall = left alone until he is out
            if !wall(sc, p) { e.free = p; e.seen = true; e.tight = blocked(sc, c, p); }
            continue;
        }
        let f = e.free;
        let (vx, vy, vz) = (p[0] - f[0], p[1] - f[1], p[2] - f[2]);
        let l = sqrt(vx * vx + vz * vz);
        if last.wrapping_sub(e.way[0].1) >= 15 { e.way.rotate_right(1); e.way[0] = (f, last); }
        let most = (CATCH * ds).max(l * (6.0 * ds).min(1.0)).min(FASTEST * ds);
        // test counter: how long he stands (within 40 cm) while the engine walks on more than 1 m ahead (not: his leg is over)
        if l > 100.0 && !rest {
            if now.wrapping_sub(e.sl) > 100 || (f[0] - e.sp[0]).abs().max((f[2] - e.sp[2]).abs()) > 40.0 { e.sp = f; e.sm = now; }
            e.sl = now;
            if (now - e.sm) as i32 > *dbg(13) { *dbg(13) = (now - e.sm) as i32; }
        }
        let behind = held_now(e, now) && l > most;                        // on his way back to the path point: `most` cm this frame
        let k = if behind { most / l } else { 1.0 };
        let near = [f[0] + vx * k, if behind { f[1] + vy * k } else { p[1] }, f[2] + vz * k];
        if seg_free(sc, c, f, p, e.tight) {
            let near = if behind { shown(sc, c, e, f, near, now, ds) } else { near };
            if behind || rest { shift(e.tlo, [near[0] - at[0], near[1] - at[1], near[2] - at[2]]); }
            if behind && !rest { e.held = now; }
            e.want = p; e.chase = behind;
            e.free = near; e.hn = 0; e.round = 0;
            if e.tight { e.tight = blocked(sc, c, near); }
            continue;
        }
        bump(1);
        // held on one spot (< 15 cm in STILL ms): his goal itself is closer to something than the box (the C1_4 chef at his
        // counter trembled 5-8 cm a frame for 13 s) - let him stand there if no wall is between
        if e.hn == 0 { e.hp = f; }
        e.hn += dt;
        let still = (f[0] - e.hp[0]).abs() + (f[2] - e.hp[2]).abs() < 15.0;
        if e.hn > STILL && !still { e.hp = f; e.hn = dt; }
        let thin = e.tight || e.round >= SQUEEZE;                       // no way round for the wide box: squeeze past with the thin one
        let ax = [near[0], near[1], f[2]]; let az = [f[0], near[1], near[2]];       // slide: keep the x move / the z move
        let order = if vx.abs() >= vz.abs() { [ax, az] } else { [az, ax] };
        let mut to = f;
        let mut slid = false;
        if (l > CLIP || (still && e.hn > STILL)) && !e.tight && seg_free(sc, c, f, p, true) {        // no wall between: a corner / door frame, brush past it
            to = near; slid = true; e.tight = true;
        }
        // slide along the axis that brings him on; along the other one only when a good part of the move lies that way and he is
        // not on his way round something (a dead-on pole: each small slide back to the middle undid the side step)
        let (big, small) = (vx.abs().max(vz.abs()), vx.abs().min(vz.abs()));
        for (k, cand) in order.into_iter().enumerate() {
            if slid || (k == 1 && (e.round != 0 || small < 0.3 * big)) { continue; }
            if (cand[0] - f[0]).abs() + (cand[2] - f[2]).abs() > 0.01 && seg_free(sc, c, f, cand, thin) { to = cand; slid = true; }
        }
        // he gave up here, but his path point has gone on: another way may be free now (a chef stood 1.5 s in C1_4)
        if e.round >= ROUND && (p[0] - e.stop[0]).abs() + (p[2] - e.stop[2]).abs() > 100.0 { e.round = SQUEEZE - 1; }       // (with the thin box: the wide one found none)
        if !slid && l > 0.01 && e.round < ROUND {                       // a dead-on push into a flat face: step sideways, to one
            let w = l.min(CATCH * ds);                                  // side until he is round it (the other side if that is blocked)
            let r0 = e.round; e.round += dt;
            if e.round >= ROUND { e.stop = p; }
            if r0 == 0 || (r0 < SQUEEZE && e.round >= SQUEEZE) {
                let s = way_round(sc, c, f, vx / l, vz / l, thin || e.round >= SQUEEZE);
                if s != 0.0 { e.side = s; }
            }
            if r0 < 2500 && e.round >= 2500 { e.side = -e.side; }      // no way round here: the other side
            for k in 0..2 {
                let s = if k == 0 { e.side } else { -e.side };
                let cand = [f[0] - vz / l * w * s, near[1], f[2] + vx / l * w * s];
                if seg_free(sc, c, f, cand, thin) { to = cand; e.side = s; bump(3); break; }
            }
        }
        to = shown(sc, c, e, f, to, now, ds);
        shift(e.tlo, [to[0] - at[0], to[1] - at[1], to[2] - at[2]]);
        e.free = to; e.want = p; e.chase = true;
        if !rest { e.held = now; }
        if thin || e.tight { e.tight = blocked(sc, c, to); }
        if slid { bump(3); } else { bump(2); }
    }
    let cy = core::arch::x86::_rdtsc().wrapping_sub(t0); CYC += cy;
    if !fresh && (cy / 1000) as i32 > *dbg(14) { *dbg(14) = (cy / 1000) as i32; }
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
                y0: g(b"BoxY\0", 60) as f32, tele: g(b"TeleportCm\0", 150).clamp(50, 1000) as f32, far: g(b"FarCm\0", 6000) as f32 };
    NC_SHOW.store((g(b"NpcDrawnWhereHeld\0", 0) != 0) as usize, SeqCst);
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
