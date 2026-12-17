// ---------------------------------------------------------------- the side-step legs ([Move] SideStep)
// Owner 022/023 (front view of the strafe): "both legs appear to move together, almost on top of each other ... a
// little hop with both legs. The legs need to alternate". Every side-walk clip of both games is a crossover walk (hips
// turned 35-90 deg, the trailing foot passes 45-64 cm across the leading one). The engine can't play a real side-step
// clip either: its walk logic (step analysis hero vfunc 0x80c, the foot plants) assumes feet that leapfrog along the
// move - with one it held the lead foot down (the feet crossed by 8 cm) and moved 47 in a saw-tooth (33 cm jumps).
// So the walk side slots play RR_SideStep_* (tools/anm_sidestep.py): upper body square to the front, and legs that
// are only a motion CARRIER (an even leapfrog: the engine moves him smoothly), never seen - while he side-steps the
// legs are drawn here, after the animation and before the skinning (the head hook, camera::head_pose):
//   - a gait on how far he has moved sideways (one side-step = STEP cm): a planted foot stays put on the floor;
//   - the LEAD foot lifts and reaches out, then the TRAIL foot lifts and closes in to the stance; they never cross;
//   - the hips dip when the stance is wide (every bone moves down: the legs couldn't reach otherwise);
//   - two-bone IK (thigh, calf), knees towards his front; feet keep the clip's own (flat) turn; toes follow the foot;
//   - on at once (both feet start at the stance); stopping, the feet close in, then the legs fade back (0.4 s).
// Pose array (camera.rs head_pose): 12 floats a bone, model space (x = his left, y up, -z ahead): translation, then
// the rotation's columns at 9 (x), 6 (y), 3 (z).

const STEP: f32 = 50.0;               // cm sideways per step (as the clip)
const SWING: f32 = 0.4;               // part of a step's cycle a foot is in the air (lead 0-0.4, trail 0.5-0.9)
const LIFT: f32 = 7.0;                // cm the swinging ankle rises
const ANKLE: f32 = 10.2;              // cm the ankle is above the Ground bone, standing
const STANCE: f32 = 10.8;             // cm each ankle from the middle, standing (C47 Stand_Relaxed: 21.6 apart)
const SETTLE_T: f32 = 0.2;            // s: stopping, the feet close in to the stance
const FADE_T: f32 = 0.2;              // s: then the legs go back to the engine's
const BONES: [(usize, usize, usize, usize); 2] = [(21, 22, 23, 24), (25, 26, 27, 28)];   // L / R thigh, calf, foot, toe

static mut PHASE: f32 = 0.0;          // side-steps taken (cycles), from the distance moved
static mut W: f32 = 0.0;              // blend weight 0..1
static mut SETTLE: f32 = 0.0;         // seconds since the side-step stopped (the feet go home, then W fades)
static mut LAST_POS: [f32; 3] = [0.0; 3];
static mut SIDE: f32 = 0.0;           // -1 stepping right (-x), +1 left
static mut LAST_T: f64 = -1.0;
/// Tests: [0] frames the legs were solved, [1] phase (f32 cycles), [2] weight (f32), [3] side (f32)
#[no_mangle]
pub static mut c47turn_sidestep: [u32; 4] = [0; 4];

type V = [f32; 3];
fn sub(a: V, b: V) -> V { [a[0] - b[0], a[1] - b[1], a[2] - b[2]] }
fn add(a: V, b: V) -> V { [a[0] + b[0], a[1] + b[1], a[2] + b[2]] }
fn mul(a: V, s: f32) -> V { [a[0] * s, a[1] * s, a[2] * s] }
fn dot(a: V, b: V) -> f32 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] }
fn cross(a: V, b: V) -> V { [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]] }
fn len(a: V) -> f32 { crate::sqrt(dot(a, a)) }
fn norm(a: V) -> V { let l = len(a); if l > 1e-6 { mul(a, 1.0 / l) } else { a } }
fn smooth(x: f32) -> f32 { let x = if x < 0.0 { 0.0 } else if x > 1.0 { 1.0 } else { x }; x * x * (3.0 - 2.0 * x) }
fn floor(x: f32) -> f32 { let i = x as i32 as f32; if i > x { i - 1.0 } else { i } }
fn sin_pi(x: f32) -> f32 { let (s, _) = crate::sin_cos(x * 3.141_592_7); s }

/// columns: the bone axis u, the hinge n = f x u, u x n
fn frame(u: V, f: V) -> [V; 3] { let n = norm(cross(f, u)); [u, n, cross(u, n)] }
/// Q v with Q = F1 * F0^T (turns frame F0 onto F1)
fn turn(f0: &[V; 3], f1: &[V; 3], v: V) -> V {
    let (a, b, c) = (dot(f0[0], v), dot(f0[1], v), dot(f0[2], v));
    add(add(mul(f1[0], a), mul(f1[1], b)), mul(f1[2], c))
}

unsafe fn t(arr: usize, b: usize) -> V { let m = (arr + b * 0x30) as *const f32; [*m, *m.add(1), *m.add(2)] }
unsafe fn set_t(arr: usize, b: usize, v: V) { let m = (arr + b * 0x30) as *mut f32; *m = v[0]; *m.add(1) = v[1]; *m.add(2) = v[2]; }
unsafe fn rot_bone(arr: usize, b: usize, f0: &[V; 3], f1: &[V; 3]) {
    let m = (arr + b * 0x30) as *mut f32;
    for c in [3usize, 6, 9] {
        let v = turn(f0, f1, [*m.add(c), *m.add(c + 1), *m.add(c + 2)]);
        *m.add(c) = v[0]; *m.add(c + 1) = v[1]; *m.add(c + 2) = v[2];
    }
}

/// Steps taken by a foot at phase p (the trail foot: p - 0.5): whole ones + this one's progress.
fn steps(p: f32) -> (f32, f32) { let k = floor(p); let ph = p - k; (k + smooth(ph / SWING), ph) }

pub(crate) unsafe fn legs(hero: usize, arr: usize, nbones: usize, now: f64) {
    if !crate::SIDE_STEP || nbones < 29 { return; }
    let dbg = core::ptr::addr_of_mut!(c47turn_sidestep) as *mut u32;
    let c = &*core::ptr::addr_of!(crate::CLIPS);
    let st = crate::rd32((hero + 0x3034) as *const u8);
    // side-stepping: walking (no run, no drag), A or D alone, the side slot holding our clip
    let walk = st & 2 == 0 && st & 0x20_0000 == 0 && st & 0x40000 == 0 && st & 5 == 0;
    let (l, r) = (st & 8 != 0, st & 0x10 != 0);
    let k = if l && !r { 0 } else if r && !l { 1 } else { 2 };
    let on = walk && k < 2 && c.hero == hero && c.side_step[k] != 0
        && crate::rd32((hero + crate::SWAP_SLOTS[5 + k]) as *const u8) == c.side_step[k];
    let dt = if LAST_T >= 0.0 && now > LAST_T { (now - LAST_T).min(0.1) as f32 } else { 0.0 };
    LAST_T = now;
    // the gait runs on how far he has really moved sideways (model x = world row 2 of his matrix): a planted foot stays
    // put on the floor whatever the engine does with his speed (it surges ~3:1 within each step, as on every walk);
    // a jump (a teleport, a respawn) or a step the wrong way doesn't count
    let mx = (hero + 0x8c4) as *const f32;
    // the DRAWN position ([hero+0x44]+8, eased every frame), not the logic's (hero+0x8e8, 30 Hz): the feet are drawn
    // with the body (test_walk_feet: on the logic position a planted toe slid 1-3 cm a frame at 165 fps)
    let geo = crate::rd32((hero + 0x44) as *const u8) as usize;
    let pp = if geo >= 0x10000 { geo + 8 } else { hero + 0x8e8 };
    let pos = [*(pp as *const f32), *((pp + 4) as *const f32), *((pp + 8) as *const f32)];
    let d = sub(pos, LAST_POS); LAST_POS = pos;
    let side = dot(d, [*mx.add(6), *mx.add(7), *mx.add(8)]);
    if on {
        let sg = if k == 1 { -1.0 } else { 1.0 };
        if W <= 0.0 || SIDE != sg { PHASE = 0.0; SIDE = sg; }
        let m = side * sg;
        if m > 0.0 && m < 20.0 { PHASE += m / STEP; }
        if PHASE > 1000.0 { PHASE -= 1000.0; }
    }
    // The clip under it is only a motion carrier (its legs leapfrog: anm_sidestep.CARRIER) and must never show: on at
    // once (PHASE 0 = both feet at the standing stance, as he stands); stopping, the feet first close in to the stance
    // (SETTLE_T) while the engine blends to his standing pose, then the legs fade over FADE_T.
    if on { W = 1.0; SETTLE = 0.0; }
    else if W > 0.0 {
        SETTLE += dt;
        if SETTLE > SETTLE_T { W -= dt / FADE_T; if W < 0.0 { W = 0.0; } }
    }
    *dbg.add(1) = PHASE.to_bits(); *dbg.add(2) = W.to_bits(); *dbg.add(3) = SIDE.to_bits();
    if W <= 0.0 { return; }
    let sg = SIDE;
    let lead = if sg < 0.0 { 1 } else { 0 };                          // stepping right: the right foot leads
    let fwd: V = [0.0, 0.0, -1.0];
    // foot targets (model space): sideways from the gait, height = the clip's own foot (the engine puts it on the
    // floor) + the lift, forward = the clip's own
    let floor_y = t(arr, 0)[1] + ANKLE;                                // the Ground bone is on the floor
    let mut tgt = [[0.0f32; 3]; 2];
    let mut reach_drop = 0.0f32;
    let mut lens = [(0.0f32, 0.0f32); 2];
    for i in 0..2 {
        let (th, ca, fo, _) = BONES[i];
        let (n, ph) = steps(if i == lead { PHASE } else { PHASE - 0.5 });
        let home = if i == 0 { STANCE } else { -STANCE };
        let hb = smooth(SETTLE / SETTLE_T);                            // 1 = home (stopping)
        let x = home + sg * STEP * (n - PHASE) * (1.0 - hb);
        let lift = if ph < SWING { LIFT * sin_pi(ph / SWING) * (1.0 - hb) } else { 0.0 };
        let f0 = t(arr, fo);
        let gait = [x, floor_y + lift, f0[2]];
        tgt[i] = add(f0, mul(sub(gait, f0), W));
        let (l1, l2) = (len(sub(t(arr, ca), t(arr, th))), len(sub(f0, t(arr, ca))));
        lens[i] = (l1, l2);
        // how far the hips must come down for this leg to reach (keeping it as bent as standing)
        let h = t(arr, th); let dx2 = (h[0] - tgt[i][0]) * (h[0] - tgt[i][0]) + (h[2] - tgt[i][2]) * (h[2] - tgt[i][2]);
        let full = (l1 + l2) * 0.985; let up = if full * full > dx2 { crate::sqrt(full * full - dx2) } else { 0.0 };
        let need = tgt[i][1] + up - h[1];
        if need < reach_drop { reach_drop = need; }
    }
    let drop = reach_drop * W;
    for b in 0..nbones { let v = t(arr, b); set_t(arr, b, [v[0], v[1] + drop, v[2]]); }
    for i in 0..2 {
        let (th, ca, fo, to) = BONES[i];
        let (l1, l2) = lens[i];
        let h = t(arr, th); let k0 = t(arr, ca); let f0 = t(arr, fo); let toe = t(arr, to);
        let ft = tgt[i];
        let mut dist = len(sub(ft, h)); if dist > l1 + l2 - 0.05 { dist = l1 + l2 - 0.05; }
        let u = norm(sub(ft, h));
        let a = (l1 * l1 - l2 * l2 + dist * dist) / (2.0 * dist);
        let hh = if l1 * l1 > a * a { crate::sqrt(l1 * l1 - a * a) } else { 0.0 };
        let pole = norm(sub(fwd, mul(u, dot(fwd, u))));
        let knee = add(add(h, mul(u, a)), mul(pole, hh));
        let foot = add(h, mul(u, dist));
        // thigh: turned so it points at the new knee; the calf turns with it, then onto the foot
        let fa = frame(norm(sub(k0, h)), fwd); let fb = frame(norm(sub(knee, h)), fwd);
        rot_bone(arr, th, &fa, &fb);
        rot_bone(arr, ca, &fa, &fb);
        let calf_dir = turn(&fa, &fb, norm(sub(f0, k0)));
        let fc = frame(calf_dir, fwd); let fd = frame(norm(sub(foot, knee)), fwd);
        rot_bone(arr, ca, &fc, &fd);
        set_t(arr, ca, knee);
        set_t(arr, fo, foot);
        set_t(arr, to, add(foot, sub(toe, f0)));
    }
    *dbg = (*dbg).wrapping_add(1);
}
