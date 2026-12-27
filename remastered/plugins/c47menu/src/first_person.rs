//! c47menu: FirstPerson camera (V) (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- FirstPerson: V toggles a first-person camera
// The gameplay camera (MouseConCam update, HitmanDlc 0xfce714f / 0xfce7158) sets its follow distance [esi+0x55] to
// 150.0 (or 100.0); the camera eases to it and sits that far behind its target at 47's eye height. 0.0 = the camera
// stays at the target: a first-person view (no head in the way, the game's own aiming). Toggled by rewriting the
// two immediates; only while no menu pointer is shown (in a mission).
// NOT 0.0 exactly (playtest 004, "first person completely broken"): the camera eases its current distance (+0x51)
// towards that target by x 0.909 per camera FRAME (0xfce7172, constant 0x0feb17f8; it only stops at the target when
// it falls below it, which a target of 0 never allows), so with 0 the distance shrinks forever until the camera's
// look direction degenerates: the view froze at yaw +90 deg (and pitch 0) while 47 turned and walked his own way.
// Counted in camera frames, so at the owner's 165 fps it was frozen ~2 s after pressing V; in the tests' 30 fps
// lockstep it still turned after 12 s and was frozen ~45 s in (tests/test_free_look.py --fp0); the old tests looked
// within 2 s. Measured in the owner's setup (tools/scratch/cam_real_mouse.py: his inis, plugins, Hitman.cfg / .sav,
// h1w at 1920x1080, real-time frames, a 1000 Hz mouse moving an emulated cursor): 47 -39.7 deg, view 0.0; with a
// 0.5 cm target the view follows 47 exactly.
// FP_FOLLOW cm behind the eye point, added back to FirstPersonForward, so the eye stays where it was.
pub(crate) const FP_FOLLOW: f32 = 4.0;
pub(crate) const FP_SITES: [(usize, [u8; 4]); 2] = [(0x0fce_7152, [0x00, 0x00, 0x16, 0x43]), (0x0fce_715b, [0x00, 0x00, 0xc8, 0x42])];
pub(crate) static FP_READY: AtomicUsize = AtomicUsize::new(0);           // 1 = sites checked
pub(crate) static NAV_LOOKUP_ONLY: AtomicUsize = AtomicUsize::new(0);    // NAV set up for the pointer check only (MenuKeys off)
pub(crate) static FP_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut FP_DLC: usize = 0;

// Lower the first-person camera a little so the gun shows when 47 raises it: a hook just before the camera's
// set call (0xfce7ea1: mov ecx,[esi+8] ; mov edx,[ecx] ; lea eax,[ebp-0x68]) subtracts DROP from the position's y
// ([ebp-0x64]) while first person is on.
pub(crate) const FP_HOOK: usize = 0x0fce_7ea1;
pub(crate) const FP_HOOK_ORIG: [u8; 8] = [0x8b, 0x4e, 0x08, 0x8b, 0x11, 0x8d, 0x45, 0x98];
pub(crate) static mut FP_DATA: *mut u32 = core::ptr::null_mut();        // [0] first person on, [1] drop (f32, cm)
pub(crate) static mut FP_FORWARD: f32 = 0.0;                             // cm in front of the target (ini FirstPersonForward)

/// Hook data d: [0] on, [1] drop (f32), [2] forward (f32, view row 0), [3] side (f32, view row 2 = right);
/// d+0x800 cos(pitch), d+0x804 sin(pitch) (first-person up/down look, kept current by the worker).
pub(crate) const PITCH_AT: usize = 0x800;
// Walls: our offsets move the camera after the game's own wall check (it only guards the follow distance), so with
// 47 pressed against a wall the first-person camera (30 cm ahead) could end up behind it - you'd see the void
// outside the level (found in C1_4). fp_clamp runs at the end of the hook: it casts the game's own camera ray
// (scene vfunc 0x3c0(ray, 5, -1), as the camera update at 0xfce7dcc does: ray +0 origin, +0xc delta, +0x38 double
// 1.0, +0x44 byte 1, +0x45 dword 0; hit -> al, hit point at +0x2c) from the position before our offsets to the
// offset one plus a margin, and on a hit pulls the camera back to the margin in front of it.
pub(crate) static mut FP_P0: [f32; 3] = [0.0; 3];
pub(crate) static mut FP_RAY: [u8; 0x100] = [0; 0x100];
pub(crate) static mut FP_SCENE_IAT: usize = 0;
pub(crate) static mut FP_DBG: [f32; 8] = [0.0; 8];                             // tests: last offset length, hit distance, p0, cam
#[no_mangle]
pub extern "system" fn c47menu_fpdbg(i: u32) -> u32 { unsafe { FP_DBG[(i & 7) as usize].to_bits() } }                                // g_pSysInterface import slot (relocated)
pub(crate) static mut FP_MASK: i32 = 5;                                       // ray mask (ini FirstPersonWallMask)
pub(crate) const FP_MARGIN: f32 = 15.0;                                       // cm kept in front of the wall ray hit: facades can sit ~10 cm in front of the collision surface the ray finds (C1_4)

pub(crate) fn sqrt_f(x: f32) -> f32 {                                         // no_std: bit guess + Newton
    if x <= 0.0 { return 0.0; }
    let mut y = f32::from_bits((x.to_bits() >> 1) + 0x1fbd_1df5);
    for _ in 0..4 { y = 0.5 * (y + x / y); }
    y
}

/// Tests read this exported block straight from memory (no remote call): the view the camera set call gets in the
/// non-stock views, after our changes - [0..9] 3x3 matrix (row 0 forward, row 1 up, row 2 right), [9..12] position,
/// [12] frame counter.
#[no_mangle]
pub static mut c47menu_fpview: [f32; 16] = [0.0; 16];

/// Every camera set call (all views): the view as the game gives it, for the playtest debug overlay's world-to-screen.
pub(crate) unsafe extern "C" fn fp_record(ebp: usize) {
    h1w_undo();                                          // every view, game thread (see h1w_undo)
    if FP_DATA.is_null() || *FP_DATA == 0 || crate::keyhole::KH_FP_TWICE { crate::keyhole::kh_view(ebp); }   // keyhole peek (keyhole.rs); in first person fp_clamp calls it at its end
    crate::coin::co_view((ebp - 0x104) as *const f32);   // where a coin is thrown (coin.rs)
    if PT_ON.load(SeqCst) == 0 { return; }
    let v = core::ptr::addr_of_mut!(c47menu_fpview) as *mut f32;
    let m = (ebp - 0x104) as *const f32; let pos = (ebp - 0x68) as *const f32;
    for i in 0..9 { *v.add(i) = *m.add(i); }
    for i in 0..3 { *v.add(9 + i) = *pos.add(i); }
    *v.add(12) += 1.0;
    if FP_DATA.is_null() || *FP_DATA == 0 { crate::playtest::pt_look(m, pos); }   // (the stock path: no fp_clamp follows)
}

// The eye on 47, not on the trailing camera (007 notes: "47's face clips in when sprinting forward and shooting"):
// the first-person eye is the stock follow camera's point moved forward, and that camera eases after its target -
// measured (tools/scratch/mv_fp_head.py, along the view's heading): standing the eye is 27 cm ahead of 47's position,
// walking or running 24-40 cm BEHIND it, i.e. in or behind his head. fp_anchor puts the eye's ground position on
// 47's own (hero +0x8e8) + FirstPersonForward - FP_ANCHOR_BACK along the levelled heading, every frame; the height
// stays the camera's (it follows crouching). The wall ray then starts over 47 (FP_P0 x/z). Not when the two are more than
// FP_ANCHOR_MAX apart (another frame of reference, e.g. a parented camera): the stock point is kept.
pub(crate) static mut FP_ANCHOR: bool = true;                                // ini FirstPersonAnchor
pub(crate) const FP_ANCHOR_BACK: f32 = 2.7;                                  // cm: the standing eye was 27.3 ahead with Forward 30
pub(crate) const FP_ANCHOR_MAX: f32 = 150.0;
pub(crate) static mut FP_ANCHORED: u32 = 0;                                  // tests: frames anchored
// FirstPersonDownForward (cm, default 15): tried in scratch/mv_fp_body.py at the 75 deg limit - 27 (no change) shows
// the ground and his hands at the bottom edge; 15 his arms, gun, shirt and tie below; 5 and less put the eye inside
// his chest (the shirt from inside). 1000 = off.
pub(crate) static mut FP_DOWN_AHEAD: f32 = 15.0;
/// Tests: set FirstPersonDownForward (cm) live.
#[no_mangle]
pub extern "system" fn c47menu_fp_down(cm: i32) -> i32 { unsafe { FP_DOWN_AHEAD = cm as f32; } 1 }
/// Tests: set FirstPersonBack (cm) live.
#[no_mangle]
pub extern "system" fn c47menu_fp_back(cm: i32) -> i32 { unsafe { FP_BACK = cm as f32; } 1 }
// 47's position moves in logic ticks (about every 33 ms of game time: measured in test_fp_jitter with frame times of
// 8..33 ms - his position changes 2.6 cm on one frame, not at all on the next, 3 steps at once after a long frame), while
// the view is set on every render frame. The old follow camera eased after him and hid that; riding on his raw position
// (FirstPersonAnchor, 007) made the first-person view stutter while walking and running (owner, playtest 007: "very
// jittery"). So the eye follows his position through two cascaded low-pass stages (FP_TAU ms each, in game time, so the
// frame rate does not matter): smooth, and ~2 x tau x speed behind him (about 3 cm walking, 10 cm running); at rest it is
// exactly on him. A jump (teleport, new level, a long frame) snaps.
static mut FP_H_F1: [f32; 2] = [0.0; 2];
static mut FP_H_F2: [f32; 2] = [0.0; 2];
static mut FP_T_LAST: u32 = 0;
pub(crate) static mut FP_BACK: f32 = 0.0;                                  // ini FirstPersonBack: cm the eye sits further back (reload animation visible)
// ini FirstPersonSmooth: 0 = raw position (007), 1 = the two low-pass stages on 47's position (008/009),
// 2 = camera follow (default since fp-walk, 2026-12-03).
// Why 2 (tasks/notes/fp-walk.md; tools/tests/test_fp_jitter.py at the owner's 165 fps): 47's logic position does not move
// at a constant speed even when he walks straight - it is the walk clip's root motion applied once a tick, 2.6 cm a tick
// for 7 ticks then 8.1 cm for 6 (running 9.5 x4 then 20-30 x5), every stride. Mode 1 follows that surge: the eye's speed
// swung +-45 % (walking) / +-39 % (running) every stride at 165 fps (rel sd 0.445 / 0.389). The stock follow camera (006)
// moves at exactly his average speed (rel sd 0.000): it is smooth every frame. So in mode 2 the eye moves WITH the stock
// camera point and the offset from it to the anchor point (47 + forward x ahead) goes through two slow low-pass stages
// (FirstPersonSmoothMs, default 150): on average the eye is exactly where the anchor puts it, but it does not ride the surge.
pub(crate) static mut FP_SMOOTH: u32 = 2;
pub(crate) static mut FP_SMOOTH_MS: f32 = 150.0;                            // ini FirstPersonSmoothMs (mode 2)
const FP_TAU: f32 = 22.0;
static mut FP_O_F1: [f32; 2] = [0.0; 2];
static mut FP_O_F2: [f32; 2] = [0.0; 2];
static mut FP_O_T: u32 = 0;
// 47's logic position leaps ~62 cm ahead of his drawn body in ONE frame when a walk clip starts;
// the geometry node doesn't (measured, fp-snap: test_fp_look_snap "start + stop"). The old rule "an offset jump > 60 cm =
// a teleport, snap" threw the eye those 62 cm. A teleport moves the node too, so only that snaps now; otherwise the leap goes
// through the filter - and with FirstPersonAnchor=0 (the eye is on 47 only while he stands) it is left out for FP_O_WAIT ms,
// the time the eye needs to ease back to the stock camera.
static mut FP_O_S: [f32; 2] = [0.0; 2];                           // the node last frame
static mut FP_O_LEAP: u32 = 0;                                    // game ms the leap was first seen (0 = none)
const FP_O_WAIT: i32 = 700;
/// Mode 2: 47's smoothed ground point for his raw point (tx, tz) and his geometry node (sx, sz).
unsafe fn fp_follow_cam(tx: f32, tz: f32, sx: f32, sz: f32) -> (f32, f32) {
    let (ox, oz) = (tx - sx, tz - sz);
    let now = match crate::lean::lean_ms() { Some(t) => t, None => return (tx, tz) };
    let dt = now.wrapping_sub(FP_O_T) as i32;
    if dt == 0 { return (sx + FP_O_F2[0], sz + FP_O_F2[1]); }           // the same game ms again (paused): the same offset
    FP_O_T = now;
    let (jx, jz) = (ox - FP_O_F2[0], oz - FP_O_F2[1]);
    let (nx, nz) = (sx - FP_O_S[0], sz - FP_O_S[1]); FP_O_S = [sx, sz];
    let far = 10.0 + 1.0 * dt as f32;                                    // cm the node can move in dt ms (running: 0.6 cm per ms)
    if dt < 0 || dt > 200 || nx * nx + nz * nz > far * far {              // new level, teleport, a long frame: snap
        FP_O_F1 = [ox, oz]; FP_O_F2 = [ox, oz]; FP_O_LEAP = 0;
        return (tx, tz);
    }
    if !FP_ANCHOR && jx * jx + jz * jz > 30.0 * 30.0 {
        if FP_O_LEAP == 0 { FP_O_LEAP = now | 1; }
        if (now.wrapping_sub(FP_O_LEAP) as i32) < FP_O_WAIT { return (sx + FP_O_F2[0], sz + FP_O_F2[1]); }
    } else { FP_O_LEAP = 0; }
    let a = dt as f32 / (FP_SMOOTH_MS + dt as f32);
    FP_O_F1[0] += (ox - FP_O_F1[0]) * a; FP_O_F1[1] += (oz - FP_O_F1[1]) * a;
    FP_O_F2[0] += (FP_O_F1[0] - FP_O_F2[0]) * a; FP_O_F2[1] += (FP_O_F1[1] - FP_O_F2[1]) * a;
    (sx + FP_O_F2[0], sz + FP_O_F2[1])
}
unsafe fn fp_hero_xz(h: usize) -> (f32, f32) {
    let (x, z) = (f32at(h + 0x8e8), f32at(h + 0x8f0));
    let now = match crate::lean::lean_ms() { Some(t) if FP_SMOOTH == 1 => t, _ => return (x, z) };
    let dt = now.wrapping_sub(FP_T_LAST) as i32; FP_T_LAST = now;
    let (dx, dz) = (x - FP_H_F2[0], z - FP_H_F2[1]);
    if dt <= 0 || dt > 200 || dx * dx + dz * dz > 60.0 * 60.0 {
        FP_H_F1 = [x, z]; FP_H_F2 = [x, z];
        return (x, z);
    }
    let a = dt as f32 / (FP_TAU + dt as f32);
    for i in 0..2 {
        let t = if i == 0 { x } else { z };
        FP_H_F1[i] += (t - FP_H_F1[i]) * a;
        FP_H_F2[i] += (FP_H_F1[i] - FP_H_F2[i]) * a;
    }
    (FP_H_F2[0], FP_H_F2[1])
}
pub(crate) unsafe fn fp_anchor(ebp: usize) -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let h = FP_HERO;
    if h == 0 || !ok(h, 0x8f4) || u32at(h) != rl(nv, VT_PLAYER) { return false; }
    let (fx, fz) = (FP_LAST[0], FP_LAST[1]);
    if !(fx * fx + fz * fz > 0.5) { return false; }
    let mut ahead = f32::from_bits(*FP_DATA.add(2)) - FP_FOLLOW - FP_ANCHOR_BACK - FP_BACK;
    // looking down (007: "see 47's body when looking down"): the eye slides back over his body, from 30 deg down
    // (sin 0.5) to the down limit (PitchMaxDown, sin 0.866 at 60), towards FirstPersonDownForward cm ahead of his position
    let down = -*((FP_DATA as usize + PITCH_AT + 4) as *const f32);
    if FP_DOWN_AHEAD < ahead && down > 0.5 {
        let t = ((down - 0.5) / (PITCH_DOWN_SIN - 0.5).max(0.05)).min(1.0);
        ahead += (FP_DOWN_AHEAD - ahead) * t;
    }
    let pos = (ebp - 0x68) as *mut f32;
    let (hx, hz) = fp_hero_xz(h);
    // mode 2: only 47's ground point is smoothed - from the stock camera point minus its own forward offset (standing it is
    // exactly 27.3 cm ahead of him with FirstPersonForward 30, FP_ANCHOR_BACK), so turning and FirstPersonDownForward act at
    // once and only his stride surge is filtered
    let (hx, hz) = if FP_SMOOTH == 2 {
        // the smooth point: 47's geometry node ([hero+0x44]+8; the mesh and the stock camera move with it at his average
        // speed every frame, fp-walk notes) - it does not slide with the game's lean or the pitch as the camera does
        let gn = u32at(h + 0x44);
        if gn > 0x10000 && ok(gn, 0x14) { fp_follow_cam(hx, hz, f32at(gn + 8), f32at(gn + 0x10)) } else { (hx, hz) }
    } else { (hx, hz) };
    // Looking down with the pin (FirstPersonDownNode=1): from the point his mesh hangs on (geometry node, [hero+0x44]+8), not
    // his position. Standing, the two are ~4 cm apart towards one compass side whatever way he faces (c47turn keeps the turn's
    // pivot still), so his chest circled under an eye pinned to the position: 38 cm below it facing one way, 32 the other, shirt
    // and tie rising into the picture at 135-225 deg (playtest 043, look.py bones). NODE_AHEAD = that best side, kept all round.
    let (hx, hz) = if FP_DOWN_NODE && FP_DOWN_PIN && !FP_ANCHOR && down > 0.25 {
        let t = ((down - 0.25) / (FP_PIN_OFF - 0.25)).min(1.0);
        let gn = u32at(h + 0x44);
        let off = if gn > 0x10000 && ok(gn, 0x14) { Some((f32at(gn + 8) - f32at(h + 0x8e8), f32at(gn + 0x10) - f32at(h + 0x8f0))) } else { None };
        let (dx, dz) = fp_node_ease(off); ahead += FP_NODE_AHEAD * t;
        (hx + dx * t, hz + dz * t)
    } else { (hx, hz) };
    let (tx, tz) = (hx + fx * ahead, hz + fz * ahead);
    let (dx, dz) = (tx - *pos, tz - *pos.add(2));
    if !(dx * dx + dz * dz < FP_ANCHOR_MAX * FP_ANCHOR_MAX) { return false; }
    *pos = tx; *pos.add(2) = tz;
    FP_P0[0] = hx; FP_P0[2] = hz;                     // the ray from above his head (stock height, ~180 cm) to the eye
    FP_ANCHORED = FP_ANCHORED.wrapping_add(1);
    true
}

// Ladders in first person (owner, playtest 013: "place the camera a little farther from the rungs so it doesn't collide with
// them"): while 47 is on a ladder (FP_LADDER, fp3_tick: state bit 0x400 / the guide) the eye eases FirstPersonLadderBack cm back
// from the rungs - along 47's own back (+row0 of hero+0x8c4: the forward key moves him along -row0, measured in
// test_walk_feet), not the view, so looking round on the ladder does not swing the eye into a wall. Eased over ~120 ms of
// game time both ways. Export c47menu_ladder_eye: [0] cm applied now, [1] frames applied.
pub(crate) static mut FP_LADDER: bool = false;
pub(crate) static mut FP_LADDER_BACK: f32 = 25.0;                          // ini FirstPersonLadderBack (cm, 0 = off)
static mut FP_LAD_CUR: f32 = 0.0;
static mut FP_LAD_F: f32 = 0.0;                                   // its first ease stage
/// Two low-pass stages of 60 ms game time from `cur` towards `target` (`f` = the first stage, dt in ms; > 200 ms: at once).
/// The single 120 ms stage the ladder and wire eyes had set off at full speed: 1.2 / 1.7 cm in the first frame at 165 fps with
/// the game's camera at rest (fp-snap, test_fp_move_snap).
pub(crate) fn ease2(f: &mut f32, cur: &mut f32, target: f32, dt: i32) {
    if dt > 200 { *f = target; *cur = target; return; }
    if dt <= 0 { return; }
    let a = dt as f32 / (60.0 + dt as f32);
    *f += (target - *f) * a; *cur += (*f - *cur) * a;
}
static mut FP_LAD_T: u32 = 0;
#[no_mangle]
pub static mut c47menu_ladder_eye: [f32; 2] = [0.0; 2];
unsafe fn fp_ladder_back(ebp: usize) {
    let target = if FP_LADDER { FP_LADDER_BACK } else { 0.0 };
    let now = crate::lean::lean_ms().unwrap_or(0);
    let dt = now.wrapping_sub(FP_LAD_T) as i32; FP_LAD_T = now;
    ease2(&mut *core::ptr::addr_of_mut!(FP_LAD_F), &mut *core::ptr::addr_of_mut!(FP_LAD_CUR), target, dt);
    if FP_LAD_CUR.abs() < 0.005 { c47menu_ladder_eye[0] = 0.0; return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let h = FP_HERO;
    if h == 0 || !ok(h, 0x8f4) || u32at(h) != rl(nv, VT_PLAYER) { return; }
    let (bx, bz) = (f32at(h + 0x8c4), f32at(h + 0x8cc));
    let l = sqrt_f(bx * bx + bz * bz);
    if !(l > 0.5) { return; }
    let pos = (ebp - 0x68) as *mut f32;
    *pos += bx / l * FP_LAD_CUR; *pos.add(2) += bz / l * FP_LAD_CUR;
    c47menu_ladder_eye[0] = FP_LAD_CUR; c47menu_ladder_eye[1] += 1.0;
}

// Looking down (owner 12-22: "when you look too far down and then try to look to the left and to the right, the world
// distorts and the camera zooms in"). With FirstPersonAnchor=0 the eye is the stock follow camera's point, and with a gun
// drawn that camera takes the vertical mouse as its own tilt: fp_level takes the tilt out of the VIEW, but the camera's
// POINT still moves - measured (tools/scratch/fp_lookdown_probe.py --owner --armed, the owner's 041 inis, C1_2): the eye
// sat 12.4 cm ahead of 47 looking level, stayed there down to -38 deg, then slid forward with every further count down -
// on past our -60 deg limit (the limit only moves our pitch baseline; the stock camera keeps counting) - to 57.5 cm after
// 1800 counts. Out there the view had lost 47's arms (only the muzzle at the bottom edge), and turning swung the eye round
// him on a 58 cm radius instead of turning it on the spot: the floor slid sideways and things in front loomed - the
// "distortion" and the "zoom". Back at level the eye stayed 22 cm ahead (the stock tilt did not come all the way back).
// The view matrix stayed orthonormal and Camera01's angle constant all along (84.25 deg) - only the eye moved.
// FirstPersonDownPin=1: looking down more than 30 deg (sin 0.5, as fp_anchor's down slide) the eye rides the anchor point
// (47's smoothed ground point + the same forward / FirstPersonBack offsets: 12.3 cm ahead standing, the stock eye's own
// spot) and stays on it, as after a lean, until the stock point is back within 5 cm. 0 = the old eye (tests/mutate.py).
//
// The eye always moves between the two points through a blend (fp-snap, 2026-12-24; tools/tests/test_fp_look_snap.py). The
// first version (playtest 042) eased onto the anchor and let go of it in one frame (a jump of up to 5 cm; the stock eye sways
// ~2 cm as 47 breathes, so also with nothing in his hands), did both at exactly 30 deg, and while walking threw the eye 60 cm
// forward in 150 ms (the stock point trails 47 there) and never let go. After a lean it let go 9 cm off, 2 s later. Now:
//   - the blend FP_PIN_W goes through two low-pass stages (FP_PIN_MS each, game time) both ways: no jump, and no kink when
//     the look turns round half way;
//   - on past 30 deg, off below 25 deg (FP_PIN_OFF);
//   - not while 47 walks (his geometry node faster than FP_PIN_WALK): the stock point trails him then, and its slide from
//     looking down (measured: 23 cm at most) only brings it up to him;
//   - looking up again, off once the stock point is back within 5 cm of the anchor, or of where it was against the anchor when
//     the pin took hold (FP_PIN_G0; with a gun in hand the two stand 8 cm apart anyway): with a gun drawn it can stay ahead.
// A lean uses the same blend: full while it lasts (the game slides the stock point ~1 m); after it the same way off, or 2 s
// later at the latest (FP_LEAN_HOLD: his own position can stay 9 cm off his body after a lean, so the two may never agree).
pub(crate) static mut FP_DOWN_PIN: bool = true;                   // ini FirstPersonDownPin
pub(crate) static mut FP_DOWN_NODE: bool = true;                  // ini FirstPersonDownNode (fp_anchor)
const FP_NODE_AHEAD: f32 = 4.0;                                   // cm
static mut FP_NODE_D: [f32; 2] = [0.0; 2];                        // node - position while standing: the last good one (x, z)
static mut FP_NODE_F: [f32; 2] = [0.0; 2];                        // its first low-pass stage
static mut FP_NODE_O: [f32; 2] = [0.0; 2];                        // the second = what the eye uses
static mut FP_NODE_T: u32 = 0;
const FP_NODE_MS: f32 = 150.0;
/// The node's offset from his position, eased (two low-pass stages of game time). As a step starts the game puts his position
/// at the step's END at once (measured: 128 cm ahead of the node) and the node walks after it: such an offset is not one, the
/// last good one is kept (dropping it hopped the eye 3.9 cm in one frame: test_fp_move_snap, test_fp_look_snap). Turning on
/// the spot leaves the offset alone, so nothing lags there. Not used for 0.5 s: at once (the pin's own blend is ~0 then).
unsafe fn fp_node_ease(off: Option<(f32, f32)>) -> (f32, f32) {
    let now = crate::lean::lean_ms().unwrap_or(0);
    let dt = now.wrapping_sub(FP_NODE_T) as i32; FP_NODE_T = now;
    let fresh = dt < 0 || dt > 500;
    match off {
        Some((dx, dz)) if dx * dx + dz * dz < 10.0 * 10.0 => FP_NODE_D = [dx, dz],
        _ => if fresh { FP_NODE_D = [0.0; 2]; },
    }
    if fresh { FP_NODE_F = FP_NODE_D; FP_NODE_O = FP_NODE_D; }
    let a = dt.clamp(0, 500) as f32 / (FP_NODE_MS + dt.clamp(0, 500) as f32);
    for i in 0..2 { FP_NODE_F[i] += (FP_NODE_D[i] - FP_NODE_F[i]) * a; FP_NODE_O[i] += (FP_NODE_F[i] - FP_NODE_O[i]) * a; }
    (FP_NODE_O[0], FP_NODE_O[1])
}
static mut FP_PIN_HOLD: bool = false;                             // the eye belongs on the anchor (look down / lean)
static mut FP_PIN_F: f32 = 0.0;                                   // first low-pass stage of the blend
static mut FP_PIN_W: f32 = 0.0;                                   // 0..1 blend from the stock eye to the anchor
static mut FP_PIN_T: u32 = 0;
static mut FP_PIN_N: [f32; 2] = [0.0; 2];                         // 47's geometry node last frame (x, z)
static mut FP_PIN_V: f32 = 0.0;                                   // its smoothed ground speed, cm per ms
static mut FP_PIN_G0: [f32; 2] = [0.0; 2];                        // anchor - stock point when the pin took hold (ahead, right)
static mut FP_PIN_GO: bool = false;                               // 47 walks
static mut FP_LEAN_HOLD: u32 = 0;                                 // game ms until the post-lean anchor ends (0 = none)
const FP_PIN_MS: f32 = 110.0;
const FP_PIN_OFF: f32 = 0.4226;                                   // sin 25 deg
const FP_PIN_WALK: f32 = 0.04;                                    // cm per ms = 40 cm/s (walking is ~155); half of it = stopped
/// Tests: [0] the eye is (partly) on the anchor now (0/1), [1] blend, [2] frames so, [3] / [4] anchor - stock point (ahead, right).
#[no_mangle]
pub static mut c47menu_fp_pin: [f32; 5] = [0.0; 5];
/// FirstPersonAnchor=0: the eye for this frame - the stock camera's point less FirstPersonBack, the anchor, or between.
unsafe fn fp_eye_blend(ebp: usize, now: u32, lean: bool) {
    let pos = (ebp - 0x68) as *mut f32;
    // FirstPersonBack without the anchor: straight back along the view (the anchor point includes it too)
    let (fx, fz) = (FP_LAST[0], FP_LAST[1]);
    if FP_BACK > 0.0 && fx * fx + fz * fz > 0.5 { *pos -= fx * FP_BACK; *pos.add(2) -= fz * FP_BACK; }
    let dt = now.wrapping_sub(FP_PIN_T) as i32; FP_PIN_T = now;
    let fresh = dt < 0 || dt > 500;                                  // first person was off / another level: start over
    if fresh { FP_PIN_HOLD = false; FP_LEAN_HOLD = 0; FP_PIN_V = 0.0; }
    let gn = if FP_HERO != 0 && ok(FP_HERO, 0x8f4) { u32at(FP_HERO + 0x44) } else { 0 };
    if gn > 0x10000 && ok(gn, 0x14) {
        let (nx, nz) = (f32at(gn + 8), f32at(gn + 0x10));
        if dt > 0 && !fresh {
            let (dx, dz) = (nx - FP_PIN_N[0], nz - FP_PIN_N[1]);
            let mut v = sqrt_f(dx * dx + dz * dz) / dt as f32;
            if v > 1.0 { v = FP_PIN_V; }                            // a teleport is not walking
            FP_PIN_V += (v - FP_PIN_V) * (dt as f32 / (100.0 + dt as f32));
        }
        FP_PIN_N = [nx, nz];
    }
    FP_PIN_GO = FP_PIN_V > if FP_PIN_GO { FP_PIN_WALK * 0.5 } else { FP_PIN_WALK };
    let down = -*((FP_DATA as usize + PITCH_AT + 4) as *const f32);  // sin of the look-down angle (pitch_tick / the hook)
    let want = lean || (FP_DOWN_PIN && !FP_PIN_GO && (down > 0.5 || FP_PIN_HOLD && down > FP_PIN_OFF));
    if lean { FP_LEAN_HOLD = now.wrapping_add(2000) | 1; } else if want { FP_LEAN_HOLD = 0; }
    let took = want && !FP_PIN_HOLD;
    if want { FP_PIN_HOLD = true; }
    if !FP_PIN_HOLD && FP_PIN_W == 0.0 { c47menu_fp_pin[0] = 0.0; c47menu_fp_pin[1] = 0.0; return; }
    let (sx, sz, px, pz) = (*pos, *pos.add(2), FP_P0[0], FP_P0[2]);
    if !fp_anchor(ebp) {                                             // no 47, or another frame of reference: the stock eye
        FP_PIN_HOLD = false; FP_PIN_F = 0.0; FP_PIN_W = 0.0; c47menu_fp_pin[0] = 0.0; c47menu_fp_pin[1] = 0.0; return;
    }
    let (gx, gz) = (*pos - sx, *pos.add(2) - sz);
    let (ga, gr) = (gx * fx + gz * fz, gz * fx - gx * fz);           // the gap along the view and across it
    if took { FP_PIN_G0 = [ga, gr]; }
    let (ha, hr) = (ga - FP_PIN_G0[0], gr - FP_PIN_G0[1]);
    if !want && (gx * gx + gz * gz < 25.0 || ha * ha + hr * hr < 25.0 || FP_PIN_GO || FP_LEAN_HOLD != 0 && (now.wrapping_sub(FP_LEAN_HOLD) as i32) >= 0) {
        FP_PIN_HOLD = false; FP_LEAN_HOLD = 0;
    }
    if lean || fresh {                                               // at once
        FP_PIN_F = if FP_PIN_HOLD { 1.0 } else { 0.0 }; FP_PIN_W = FP_PIN_F;
    } else {
        let a = dt as f32 / (FP_PIN_MS + dt as f32);
        FP_PIN_F += (if FP_PIN_HOLD { 1.0 } else { 0.0 } - FP_PIN_F) * a;
        FP_PIN_W += (FP_PIN_F - FP_PIN_W) * a;
        if !FP_PIN_HOLD && FP_PIN_W < 0.001 { FP_PIN_F = 0.0; FP_PIN_W = 0.0; }
    }
    let w = FP_PIN_W;
    *pos = sx + gx * w; *pos.add(2) = sz + gz * w;
    FP_P0[0] = px + (FP_P0[0] - px) * w; FP_P0[2] = pz + (FP_P0[2] - pz) * w;   // the wall ray's start moves over with it
    c47menu_fp_pin[0] = 1.0; c47menu_fp_pin[1] = w; c47menu_fp_pin[2] += 1.0; c47menu_fp_pin[3] = ga; c47menu_fp_pin[4] = gr;
}
/// Tests: the game's own camera point this frame, before any of our offsets (test_fp_move_snap: eye minus this = what we add).
#[no_mangle]
pub static mut c47menu_fp_stock: [f32; 3] = [0.0; 3];
pub(crate) unsafe extern "C" fn fp_clamp(ebp: usize) {
    c47menu_fp_stock = FP_P0;
    crate::draw_dist::dd_apply();
    // FirstPersonAnchor=0 (006's camera, shipped since 013): the eye stays on the stock camera, except looking down and while
    // leaning (the game's lean slides that camera ~1 m sideways: lean.rs lean_engaged) - standing, the anchor point is the
    // stock eye's own spot
    if FP_ON.load(SeqCst) == 2 && !FP_DATA.is_null() {
        fp_mouse_on();
        if FP_ANCHOR { fp_anchor(ebp); }
        else { fp_eye_blend(ebp, crate::lean::lean_ms().unwrap_or(0), crate::lean::lean_engaged()); }
    }
    if FP_ON.load(SeqCst) == 2 && !FP_DATA.is_null() { fp_ladder_back(ebp); crate::fp_hands::fh_eye(ebp); }
    crate::cursor_aim::ca_frame();
    lean_eye(ebp);                                    // lean.rs: before the wall ray, so the leaned eye stays out of walls
    fp_clamp_ray(ebp);
    let v = core::ptr::addr_of_mut!(c47menu_fpview) as *mut f32;
    let m = (ebp - 0x104) as *const f32; let pos = (ebp - 0x68) as *const f32;
    for i in 0..9 { *v.add(i) = *m.add(i); }
    for i in 0..3 { *v.add(9 + i) = *pos.add(i); }
    *v.add(12) += 1.0;
    crate::keyhole::kh_view(ebp);                     // keyhole peek (keyhole.rs): over the first-person offsets
    crate::playtest::pt_look(m, pos);                 // debug mode: the F12 snapshot's look_last_2s
    if FP_ON.load(SeqCst) == 2 || KEEP_MOUSE { fp_mouse_on(); }
}

// First person: the mouse always looks. 47's input handler turns him by mouse only while byte hero+0x900 is set
// (HitmanDlc 0xfdf102f); the ToggleMouseControl key flips it (0xfdf0f8e; F1 in the playtest Hitman.cfg) and the
// level start restores it from the campaign value "lMouseCon" (0xfd069b2 -> player vfunc 0x940), so one stray press
// keeps the mouse dead through later missions - with it off nothing turns in any view, which reads as "can't look
// left / right" in first person. No script reaches it (only that level-start caller), so first person keeps it on
// every frame. The hero pointer is cached (object table scan) and re-found at most every 64 frames when the cached
// one no longer has the player vtable (new level). Leaving first person leaves it on.
pub(crate) static mut FP_HERO: usize = 0;
pub(crate) static mut FP_HERO_WAIT: u32 = 0;
pub(crate) unsafe fn fp_mouse_on() {
    let nv = match &NAV { Some(n) => n, None => return };
    let vt = rl(nv, VT_PLAYER);
    if FP_HERO == 0 || !ok(FP_HERO, 0x904) || u32at(FP_HERO) != vt {
        if FP_HERO_WAIT > 0 { FP_HERO_WAIT -= 1; return; }
        FP_HERO = hero(nv); FP_HERO_WAIT = 64;
        if FP_HERO == 0 { return; }
    }
    let p = (FP_HERO + 0x900) as *mut u8;
    if crate::cursor_aim::ca_active() { *p = 0; return; }          // cinematic cursor: the mouse does not turn 47
    if *p == 0 { *p = 1; }
}

// First person: the stock follow camera tilts its view with its own height / elevation (vertical mouse with a
// weapon drawn, `FIXES` "First-person mode": +-45 cm), which at the tiny first-person distance (FP_FOLLOW) is a big
// angle - measured in the owner's setup: +330 counts down = -45 deg instead of our pitch's -26 (and -31 deg at rest
// after the first move). So the view is levelled before our pitch is applied: forward and right projected onto the
// ground plane, up = world up. Up / down is then only FirstPersonPitch's (PitchSpeed, PitchMax).
pub(crate) static mut FP_LEVELS: u32 = 0;                                // tests: views levelled
pub(crate) static mut FP_LAST: [f32; 2] = [0.0; 2];                      // last good levelled forward (x, z)
pub(crate) unsafe extern "C" fn fp_level(ebp: usize) {
    if FP_ON.load(SeqCst) != 2 { return; }
    let m = (ebp - 0x104) as *mut f32;
    let (fx, fz, rx, rz) = (*m, *m.add(2), *m.add(6), *m.add(8));
    let lf = sqrt_f(fx * fx + fz * fz); let lr = sqrt_f(rx * rx + rz * rz);
    // Playtest 006 "looking far down flips the view upside down onto 47": once the stock camera's own tilt passes
    // straight down, its forward's ground projection points BACK (and its up row's y goes negative), so the
    // levelled view faced 47; near straight down the old code left the stock matrix as it was (our pitch then
    // turned it past vertical). Now: up.y < 0 -> the projection is reversed back; too short -> the last good one.
    let (mut hx, mut hz) = (FP_LAST[0], FP_LAST[1]);
    if lf > 0.05 {
        let s = if *m.add(4) < 0.0 { -1.0 / lf } else { 1.0 / lf };
        hx = fx * s; hz = fz * s; FP_LAST = [hx, hz];
    }
    if !(hx * hx + hz * hz > 0.5) || !(lr > 0.05) { return; }                // no good view yet: leave it
    *m = hx; *m.add(1) = 0.0; *m.add(2) = hz;
    *m.add(3) = 0.0; *m.add(4) = 1.0; *m.add(5) = 0.0;
    *m.add(6) = rx / lr; *m.add(7) = 0.0; *m.add(8) = rz / lr;
    FP_LEVELS = FP_LEVELS.wrapping_add(1);
}

pub(crate) unsafe fn fp_clamp_ray(ebp: usize) {
    if FP_SCENE_IAT == 0 { return; }
    let pos = (ebp - 0x68) as *mut f32;
    let p0 = FP_P0;
    let d = [*pos - p0[0], *pos.add(1) - p0[1], *pos.add(2) - p0[2]];
    let len = sqrt_f(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
    if !(len > 0.5) { return; }
    let dir = [d[0] / len, d[1] / len, d[2] / len];
    let si = *((*(FP_SCENE_IAT as *const usize)) as *const usize);
    if si < 0x10000 { return; }
    let x = *((si + 0x59) as *const usize);
    if x < 0x10000 { return; }
    let scene = *((x + 0x10a) as *const usize);
    if scene < 0x10000 { return; }
    let r = core::ptr::addr_of_mut!(FP_RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    let reach = len + FP_MARGIN;
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(p0[i]);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(dir[i] * reach);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 =
        core::mem::transmute(*((*(scene as *const usize) + 0x3c0) as *const usize));
    FP_DBG[0] = len; FP_DBG[1] = -1.0; for i in 0..3 { FP_DBG[2 + i] = p0[i]; FP_DBG[5 + i] = *pos.add(i); }
    if cast(scene, r, FP_MASK, -1) & 0xff == 0 { return; }
    let h = [(r.add(0x2c) as *const f32).read_unaligned(), (r.add(0x30) as *const f32).read_unaligned(),
             (r.add(0x34) as *const f32).read_unaligned()];
    let hd = sqrt_f((h[0] - p0[0]) * (h[0] - p0[0]) + (h[1] - p0[1]) * (h[1] - p0[1]) + (h[2] - p0[2]) * (h[2] - p0[2]));
    FP_DBG[1] = hd;
    let keep = hd - FP_MARGIN;
    if keep >= len { return; }
    let k = if keep > 0.0 { keep } else { 0.0 };
    for i in 0..3 { *pos.add(i) = p0[i] + dir[i] * k; }
}

pub(crate) unsafe fn fp_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    FP_SCENE_IAT = rb(SYS_IAT, PREF_BASE, dlc);
    let d = mem as usize; let code = d + 16;
    for i in 0..4 { *((d + 4 * i) as *mut u32) = 0; }
    *((d + PITCH_AT) as *mut f32) = 1.0; *((d + PITCH_AT + 4) as *mut f32) = 0.0;
    let site = rb(FP_HOOK, PREF_BASE, dlc);
    let mut c = Code { b: [0; 512], n: 0 };
    // every view (also the stock one): the debug mode's (playtest.rs) camera: pushad ; push ebp ; call fp_record ; add esp,4 ; popad
    c.put(&[0x60, 0x55, 0xb8]); c.u32(fp_record as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);
    c.put(&[0x83, 0x3d]); c.u32(d); c.put(&[0x00]);                  // cmp dword [on],0
    c.put(&[0x0f, 0x84]); let j = c.n; c.u32(0);                     // je orig (near)
    // first person: level the stock view first (pushad ; push ebp ; call fp_level ; add esp,4 ; popad)
    c.put(&[0x60, 0x55, 0xb8]); c.u32(fp_level as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);
    // remember the camera position before our offsets (fp_clamp casts a ray from it)
    let p0 = core::ptr::addr_of_mut!(FP_P0) as usize;
    for i in 0..3usize {
        c.put(&[0x8b, 0x45, (0x98 + 4 * i) as u8]);                   // mov eax,[ebp-0x68+4i]
        c.put(&[0xa3]); c.u32(p0 + 4 * i);                            // mov [p0+4i],eax
    }
    // pos[i] += fwd * view[0][i] + side * view[2][i]   (view = 3x3 at [ebp-0x104], row-major)
    for i in 0..3usize {
        let (r0, r2) = ((-0x104i32 + 4 * i as i32) as u32, (-0x104i32 + 4 * (6 + i) as i32) as u32);
        c.put(&[0xd9, 0x85]); c.u32(r0 as usize);                     // fld dword [ebp+row0]
        c.put(&[0xd8, 0x0d]); c.u32(d + 8);                           // fmul dword [fwd]
        c.put(&[0xd9, 0x85]); c.u32(r2 as usize);                     // fld dword [ebp+row2]
        c.put(&[0xd8, 0x0d]); c.u32(d + 12);                          // fmul dword [side]
        c.put(&[0xde, 0xc1]);                                         // faddp st(1)
        c.put(&[0xd8, 0x45, (0x98 + 4 * i) as u8]);                   // fadd dword [ebp-0x68+4i]
        c.put(&[0xd9, 0x5d, (0x98 + 4 * i) as u8]);                   // fstp dword [ebp-0x68+4i]
    }
    c.put(&[0xd9, 0x45, 0x9c, 0xd8, 0x25]); c.u32(d + 4);            // fld [ebp-0x64] ; fsub [drop]
    c.put(&[0xd9, 0x5d, 0x9c]);                                      // fstp [ebp-0x64]
    // Pitch AFTER the eye offsets (playtest 005: "looking far down the view jumps into 47's chest, the pistol much
    // too close to the face"): with the pitch first, the 30 cm forward offset swung down with the view - at -50 deg
    // the eye sank 26 cm, from 140 to 114 cm above his feet (chest height, where his arms hold the gun) and 7 cm
    // back (tools/scratch/mv_fp_pitch.py). Now the offsets use the levelled view, so the eye stays put and only turns.
    // pitch angle from the live vertical mouse, every frame on the game thread:
    //   a = clamp(-(mouse_y - base) * k_rad, -max, +max) ; cos/sin via fsincos   (identity unless enabled)
    let (cs, sn) = (d + PITCH_AT, d + PITCH_AT + 4);
    let (en, base, kr, mx, nmx) = (d + PITCH_AT + 8, d + PITCH_AT + 12, d + PITCH_AT + 16, d + PITCH_AT + 20, d + PITCH_AT + 24);
    c.put(&[0x83, 0x3d]); c.u32(en); c.put(&[0x00]);                 // cmp dword [enabled],0
    c.put(&[0x74, 0x00]); let jp = c.n;                              // je skip angle (keeps cos 1 / sin 0)
    c.put(&[0xa1]); c.u32(rb(SYS_IAT, PREF_BASE, dlc));                 // mov eax,[g_pSysInterface import]
    c.put(&[0x8b, 0x00]);                                            // mov eax,[eax]
    c.put(&[0xd9, 0x80, 0x99, 0x0a, 0x00, 0x00]);                    // fld dword [eax+0xa99]  (mouse y)
    c.put(&[0xd8, 0x25]); c.u32(base);                               // fsub dword [base]
    c.put(&[0xd8, 0x0d]); c.u32(kr);                                 // fmul dword [-k rad]
    c.put(&[0xd9, 0x05]); c.u32(mx);                                 // fld [max]
    c.put(&[0xdb, 0xf1, 0xdb, 0xc1, 0xdd, 0xd9]);                    // fcomi ; fcmovnb ; fstp st1  -> min
    c.put(&[0xd9, 0x05]); c.u32(nmx);                                // fld [-max]
    c.put(&[0xdb, 0xf1, 0xda, 0xc1, 0xdd, 0xd9]);                    // fcomi ; fcmovb ; fstp st1   -> max
    c.put(&[0xd9, 0xfb]);                                            // fsincos (st0 cos, st1 sin)
    c.put(&[0xd9, 0x1d]); c.u32(cs); c.put(&[0xd9, 0x1d]); c.u32(sn);  // fstp [cos] ; fstp [sin]
    c.b[jp - 1] = (c.n - jp) as u8;
    // pitch: forward' = f*c + u*s ; up' = u*c - f*s   (rows 0 / 1 of the view matrix)
    for i in 0..3usize {
        let (f, u) = ((-0x104i32 + 4 * i as i32) as u32 as usize, (-0x104i32 + 4 * (3 + i) as i32) as u32 as usize);
        c.put(&[0xd9, 0x85]); c.u32(f); c.put(&[0xd8, 0x0d]); c.u32(cs);   // f*c
        c.put(&[0xd9, 0x85]); c.u32(u); c.put(&[0xd8, 0x0d]); c.u32(sn);   // u*s
        c.put(&[0xde, 0xc1]);                                               // faddp  -> f'
        c.put(&[0xd9, 0x85]); c.u32(u); c.put(&[0xd8, 0x0d]); c.u32(cs);   // u*c
        c.put(&[0xd9, 0x85]); c.u32(f); c.put(&[0xd8, 0x0d]); c.u32(sn);   // f*s
        c.put(&[0xde, 0xe9]);                                               // fsubp  -> u' = u*c - f*s
        c.put(&[0xd9, 0x9d]); c.u32(u);                                     // fstp [u]
        c.put(&[0xd9, 0x9d]); c.u32(f);                                     // fstp [f]
    }
    // keep the offset camera out of walls: pushad ; push ebp ; call fp_clamp ; add esp,4 ; popad
    c.put(&[0x60, 0x55, 0xb8]); c.u32(fp_clamp as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);
    let rel = (c.n - (j + 4)) as i32; c.b[j..j + 4].copy_from_slice(&rel.to_le_bytes());
    c.put(&FP_HOOK_ORIG); c.put(&[0xe9]);
    let at = code + c.n; c.u32(0);
    let v = (site + 8) as i32 - (at + 4) as i32; c.b[c.n - 4..c.n].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(16 + i) = c.b[i]; }
    let mut jmp = [0xe9, 0, 0, 0, 0, 0x90, 0x90, 0x90];
    jmp[1..5].copy_from_slice(&((code as i32) - (site as i32 + 5)).to_le_bytes());
    FP_DATA = mem as *mut u32;
    write(site as *mut u8, &jmp, vprot, fic)
}

// First-person up/down look: the worker turns the accumulated vertical mouse (sysinterface +0xa99, raw counts)
// into a pitch (degrees per count PITCH_K, clamped to PITCH_UP / -PITCH_DOWN; the baseline follows at the limits so
// reversing reacts at once) and stores cos/sin for the hook. Identity outside first person.
// Limits (owner, playtests 015 + 016): up to 75 deg (the old single PitchMax) looking up showed "47's own face and chin" -
// headless at +75 (C1_4 street, FieldOfView 120 as in the owner's ini) skin-coloured ribbons of his head/neck cross the
// view while he runs, walks back or strafes (the stock eye trails him, so it is inside his head); at +60 none. Looking
// straight down and turning skewed the view badly at the owner's FieldOfView=120 (a near-vertical view spun about the
// world up axis, edges stretched by the wide view; the matrix itself stays orthonormal: scratch pitch_probe.py). So
// PitchMaxUp=60 / PitchMaxDown=60, and on a ladder (FP_LADDER) PitchMaxLadderDown=25: looking down there swung the head
// through the ladder and the wall (owner, 015). The ladder limit eases in at LIMIT_EASE deg per second of game time
// (lean_ms) so grabbing a ladder while looking down tilts the view up smoothly instead of snapping.
pub(crate) static mut PITCH_ON: bool = true;
pub(crate) static mut PITCH_K: f32 = 0.08;
pub(crate) static mut PITCH_UP: f32 = 60.0;                       // ini PitchMaxUp
pub(crate) static mut PITCH_DOWN: f32 = 60.0;                     // ini PitchMaxDown
pub(crate) static mut PITCH_LADDER_DOWN: f32 = 25.0;              // ini PitchMaxLadderDown
pub(crate) static mut PITCH_DOWN_SIN: f32 = 0.866;               // sin(PITCH_DOWN): fp_anchor's look-down slide
static mut PITCH_DOWN_CUR: f32 = 60.0;                           // the down limit now (eases to the ladder's and back)
static mut PITCH_LIM_T: u32 = 0;                                 // game ms of the last ease step
const LIMIT_EASE: f32 = 0.15;                                    // deg per game ms (150 deg/s)
pub(crate) static mut PITCH_BASE: f32 = 0.0;
pub(crate) static mut PITCH_INIT: bool = false;
// Recoil (FIXES "Gunplay", owner: "each shot kicks the camera up ... amount by difficulty"): in first person each of 47's
// shots (shot.rs SHOT_HERO: game frames his shot code ran) lifts the view RC_DEG degrees x the difficulty's factor
// (Easy 0.5, Normal 1, Professional 1.5) x the kind of gun's (recoil.rs KICKS) by moving the pitch baseline - the aim
// follows the view (test_first_person_aim), so a held trigger climbs and the player pulls the mouse down to hold it on
// target. Sideways (owner 020: "up and a little sideways (AK spray to control)"): the table's random left / right part
// turns 47 like a small mouse move would: counts added to the x accumulator (sysinterface +0xa95) on the game thread
// (rc_yaw_frame). No pull-back by itself, either way. Third person: camera.rs rc3_tick.
// ini [Menu] Recoil=1 (feature recoil, off by default), RecoilDeg x10 (15).
pub(crate) static mut RC_ON: bool = false;
pub(crate) static mut RC_DEG: f32 = 1.5;
static mut RC_SEEN: usize = usize::MAX;
/// Tests: [0] kicks applied, [1] degrees up of the last kick, [2] degrees sideways of it (+ = right), [3] the gun's group,
/// [4] degrees sideways in all, [5] of these handed to 47's turn.
#[no_mangle]
pub static mut c47menu_recoil: [f32; 6] = [0.0; 6];
static RC_YAW_PEND: AtomicUsize = AtomicUsize::new(0);              // f32 bits: degrees sideways not yet handed over

/// Game thread, every frame (overlay.rs ov_swap): the sideways kicks since the last frame, as mouse counts. (Here and not
/// in pitch_tick: that also runs on the worker thread, where adding to the accumulator could swallow a mouse move.)
pub(crate) unsafe fn rc_yaw_frame() {
    let deg = f32::from_bits(RC_YAW_PEND.swap(0, SeqCst) as u32);
    if deg == 0.0 || FP_ON.load(SeqCst) != 2 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37e8) { return; }
    let speed = ((si + 0x37dd) as *const f64).read_unaligned() as f32;
    if !(speed > 0.001) { return; }
    let p = (si + 0xa95) as *mut f32;
    p.write_unaligned(p.read_unaligned() + deg / (speed * 0.1));      // the game's own rate: speed x 0.1 deg a count (camera.rs)
    c47menu_recoil[5] += deg;
}

/// Tests: [0] up limit, [1] down limit now (degrees, positive).
#[no_mangle]
pub static mut c47menu_pitch_lim: [f32; 2] = [0.0; 2];

pub(crate) fn sin_cos(x: f32) -> (f32, f32) {                       // |x| <= ~1 rad: series is plenty
    let x2 = x * x;
    (x * (1.0 - x2 / 6.0 * (1.0 - x2 / 20.0 * (1.0 - x2 / 42.0))),
     1.0 - x2 / 2.0 * (1.0 - x2 / 12.0 * (1.0 - x2 / 30.0)))
}

/// Keeps the hook's pitch inputs: enabled flag, baseline (follows the mouse past the limits), -k in radians,
/// +-max in radians. The angle itself is computed by the hook every frame from the live mouse value.
pub(crate) unsafe fn pitch_tick() {
    if FP_DATA.is_null() { return; }
    let p = (FP_DATA as usize + PITCH_AT) as *mut f32;
    let en = p.add(2) as *mut u32;
    let nv = match &NAV { Some(n) => n, None => return };
    if !PITCH_ON || FP_ON.load(SeqCst) != 2 { *en = 0; *p = 1.0; *p.add(1) = 0.0; PITCH_INIT = false; RC_SEEN = usize::MAX; return; }
    let si = u32at(nv.sysi_var);
    if !ok(si, 0xaa0) { return; }
    let my = f32at(si + 0xa99);
    if !PITCH_INIT { PITCH_BASE = my; PITCH_INIT = true; PITCH_DOWN_CUR = PITCH_DOWN; }
    let shots = crate::shot::SHOT_HERO.load(SeqCst);
    if RC_SEEN == usize::MAX { RC_SEEN = shots; }
    if shots != RC_SEEN {
        let n = shots.wrapping_sub(RC_SEEN).min(4);                    // several frames since the last tick: at most 4
        RC_SEEN = shots;
        if RC_ON && PITCH_K > 0.0 {
            let f = match crate::respawn::RP_DIFF.load(SeqCst) { 0 => 0.5, 2 => 1.5, _ => 1.0 };
            let g = crate::recoil::hand_group(FP_HERO);
            for _ in 0..n {
                let (up, side) = crate::recoil::kick(g, RC_DEG * f);
                PITCH_BASE += up / PITCH_K;                               // deg = -(my - base) * k: a higher base looks up
                let _ = RC_YAW_PEND.fetch_update(SeqCst, SeqCst, |o| Some((f32::from_bits(o as u32) + side).to_bits() as usize));
                c47menu_recoil[1] = up; c47menu_recoil[2] = side; c47menu_recoil[4] += side;
            }
            c47menu_recoil[0] += n as f32; c47menu_recoil[3] = g as f32;
        }
    }
    let want = if FP_LADDER && PITCH_LADDER_DOWN < PITCH_DOWN { PITCH_LADDER_DOWN } else { PITCH_DOWN };
    let now = crate::lean::lean_ms().unwrap_or(0);
    let dt = now.wrapping_sub(PITCH_LIM_T) as i32; PITCH_LIM_T = now;
    let step = if dt < 0 || dt > 500 { 0.0 } else { dt as f32 * LIMIT_EASE };   // paused: holds; a jump (new level): next tick
    let gap = want - PITCH_DOWN_CUR;
    PITCH_DOWN_CUR = if gap.abs() <= step { want } else { PITCH_DOWN_CUR + step * gap.signum() };
    let (up, dn) = (PITCH_UP, PITCH_DOWN_CUR);
    let deg = -(my - PITCH_BASE) * PITCH_K;
    if deg > up { PITCH_BASE = my + up / PITCH_K; }
    if deg < -dn { PITCH_BASE = my - dn / PITCH_K; }
    let rad = 0.017_453_292f32;
    *p.add(3) = PITCH_BASE; *p.add(4) = -PITCH_K * rad; *p.add(5) = up * rad; *p.add(6) = -dn * rad;
    c47menu_pitch_lim = [up, dn];
    *en = 1;
}

/// Camera views: 0 = stock, 1 = over the shoulder, 2 = first person.
/// (follow distance, forward, side, drop) per view; set from the ini at start.
pub(crate) static mut VIEWS: [(f32, f32, f32, f32); 3] = [(150.0, 0.0, 0.0, 0.0), (80.0, 0.0, 35.0, 0.0), (FP_FOLLOW, 30.0 + FP_FOLLOW, 0.0, 40.0)];
pub(crate) static mut SHOULDER: bool = true;

pub(crate) unsafe fn fp_set(view: usize) {
    let (dist, fwd, side, drop) = VIEWS[view];
    if !FP_DATA.is_null() {
        *FP_DATA.add(1) = drop.to_bits(); *FP_DATA.add(2) = fwd.to_bits(); *FP_DATA.add(3) = side.to_bits();
        *FP_DATA = (view != 0 || KEEP_MOUSE || crate::draw_dist::DD_ON.load(SeqCst) != 0) as u32;   // classic view too: mouse control (camera.rs), draw distance
    }
    if FP_DLC == 0 { return; }
    for (k, (va, orig)) in FP_SITES.iter().enumerate() {
        let p = (rb(*va, PREF_BASE, FP_DLC)) as *mut u8;
        // each view its distance (classic: CameraDistance, 150 = the original bytes); the 100 slot scaled alike
        let _ = orig;
        let bytes = (if k == 0 { dist } else { dist * 100.0 / 150.0 }).to_le_bytes();
        if !crate::vprot::write_nofault(p, &bytes) { return; }
    }
    FP_ON.store(view, SeqCst);
    *cam_slot(1) = view as u32;
}

// The in-game console (the key below Esc, scan code 0x29 on every layout): while it is open every key is typing -
// none of our keys may act (V, arrows, Enter, Esc). No game flag tracks it outside the renderer's draw state
// (searched every game DLL's data, ZSysInterface, ZSysCom), so the hook follows it: that key toggles, Esc closes.
pub(crate) static CONSOLE: AtomicUsize = AtomicUsize::new(0);

// ---------------------------------------------------------------- Draw distance: draw_dist.rs; here only the widescreen fix's own patch
// Playtest 022 (F12 010-014: a far building in C1_4's street missing until 47 turns; tasks/notes/re-draw-distance.md):
// the widescreen fix h1w.asi (third party) patches HitmanDlc 0xfce4ec2 `mov eax, [ebp+0x18a]` (the HIGH dword of the
// camera's Far double) into `push <h47.ini Draw_Distance as float bits> ; nop`, and the `push eax` at 0xfce4ecd into a nop:
// the renderer then gets a double whose high dword is a float's bits (6.0 -> 8192 cm, 15.0 -> ~1.7e7 cm), whatever the
// camera's Far (and so DrawDistance) says. Cut by a plane along the view at 82 m (fog follows Far: no fog there) = pop on
// turning; a bigger Draw_Distance = no cut at all (the C4 jungle drew 4-9x more). Undo it: the original 7 bytes back,
// only when the bytes are exactly h1w's (else leave them alone). Game thread (fp_record: every camera set, any view),
// so the patched code isn't running meanwhile.
const H1W_SITE: usize = 0x0fce_4ec2;
const H1W_ORIG: [u8; 6] = [0x8b, 0x85, 0x8a, 0x01, 0x00, 0x00];
const H1W_ORIG2: u8 = 0x50;                              // + 0xb: push eax
/// Tests: 1 h1w's patch found and undone, 2 site checked and stock / ours (nothing to do), 3 unknown bytes (left alone).
pub(crate) static H1W_UNDO: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_h1w_undo() -> usize { H1W_UNDO.load(SeqCst) }
pub(crate) unsafe fn h1w_undo() {
    if H1W_UNDO.load(SeqCst) == 1 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let a = rl(nv, H1W_SITE);
    if !ok(a, 12) { return; }
    let b = core::slice::from_raw_parts(a as *const u8, 12);
    if b[..6] == H1W_ORIG && b[11] == H1W_ORIG2 { H1W_UNDO.store(2, SeqCst); return; }   // stock (h1w not loaded / not yet)
    if !(b[0] == 0x68 && b[5] == 0x90 && b[11] == 0x90) { H1W_UNDO.store(3, SeqCst); return; }
    // one write over both sites: half of h1w's patch undone would unbalance the stack
    let mut fix = [0u8; 12]; fix.copy_from_slice(b);
    fix[..6].copy_from_slice(&H1W_ORIG); fix[11] = H1W_ORIG2;
    if !crate::vprot::write_nofault(a as *mut u8, &fix) { return; }
    H1W_UNDO.store(1, SeqCst);
}

// ---------------------------------------------------------------- Third person during pickups / ladders (owner, 2026-12-02)
// Hitman 2 / Contracts: the camera goes third person for the pickup animation and for ladders.
// The pickup: 47's base message handler (0xfda51c0) queues the item with vfunc 0x5b0 = 0xfd9b030(key 0x2000, item)
// (c47turn NoActionBreak notes): this=47, arg1 = key. A stub on its entry (the first 7 bytes: push -1 ; push SEH
// handler, copied from memory because the handler address is rebased) reports every queue call to fpq_note.
// (A hook on the play-animation function 0xfdb54c0 only showed a burst of track set-up calls, no clip names.)
pub(crate) const FPQ_SITE: usize = 0x0fd9_b030;
/// Tests: [0] queue calls, [1] last this, [2] last key, [3] calls with this = the player, [4] calls with key 0x2000.
#[no_mangle]
pub static mut c47menu_pq: [u32; 8] = [0; 8];
pub(crate) unsafe extern "C" fn fpq_note(this: usize, key: usize, item: usize) {
    let q = core::ptr::addr_of_mut!(c47menu_pq) as *mut u32;
    *q += 1; *q.add(1) = this as u32; *q.add(2) = key as u32;
    if this != 0 && this == FP_HERO { *q.add(3) += 1; }
    if key == 0x2000 { crate::saves::sv_note_pick(this, item); *q.add(4) += 1; if this != 0 && this == FP_HERO { FP3_REQ = 1; PQ_REQ = 1; } }
}

// First person -> third person for the pickup (and ladders): the pickup request (key 0x2000 above) is picked up by the
// worker (fp3_tick, every 10 ms), which leaves first person (camera.rs cam_apply = the view F2 / V / H have set) and
// returns (fp_set(2), as the F1 key does) FP3_PICK_MS later. The animation's end has no clean signal (probes: the
// state word hero+0x3034 bit 0x20000000 stays set for good, hero+0x8a1 / 0x8a6 never change), so it is a timer with
// the pickup clips' length (Pick_Up_RightHand / LeftHand). Only if the player was in first person; pressing F1 (or
// anything else that leaves FP_ON != 3rd person) meanwhile cancels the return.
pub(crate) static mut FP3_GUIDE: bool = false;                     // ini FirstPersonLadderGuide (+0x2efe span; unverified in game)
pub(crate) static mut FP3_ON: bool = false;                        // ini FirstPersonThirdPerson (pickups; off since 015: owner)
pub(crate) static mut FP3_LADDER_TP: bool = false;                 // ini FirstPersonLadderThirdPerson (ladders; off since 013: owner)
pub(crate) static mut FP3_PICK_MS: u32 = 2000;                      // ini ThirdPersonPickupMs
static mut FP3_REQ: u32 = 0;
static mut PQ_REQ: u32 = 0;                                         // a pickup was queued (PickupHeadFollow: c47menu_cam[14])
static mut PQ_END: u32 = 0;
static mut FP3_END: u32 = 0;                                        // GetTickCount of the return (0 = none pending)

// Ladders: 47's state word [hero+0x3034] bit 0x400 is "Climbing Ladder" (the debug state text built at 0xfdefcdb,
// FUN_0fdefc10, tests exactly that bit; the ladder clips Climb_Ladder_Start / Climb_Ladder / Climb_Ladder_Off are looked up
// at 0xfdde0ae). Rising edge = third person, falling edge = back to first person. (Not verified on a real ladder
// headless - no way found to get 47 onto one; the test sets the bit itself. The cutscene ladder does not use it.)
// Exact span (re-weapons notes, 2026-12-02): [hero+0x2efe] = the ladder guide 47 holds. The grab (hero vfunc 0x8f0 =
// 0xfdec310, from the level's "T1GuideList") sets it; the per-frame climb (vfunc 0x8f4 = 0xfde8c60) ORs 0x400 in only
// on the steep part of the guide and clears it on the flat ends, and its exit zeroes +0x2efe. So the ladder is
// "+0x2efe != 0", with the 0x400 bit kept as a fallback (it can't be set without +0x2efe in the engine).
const ST_LADDER: u32 = 0x400;
const HERO_LADDER: usize = 0x2efe;
static mut FP3_LAD_PREV: bool = false;                              // on a ladder last tick
static mut FP3_LAD: bool = false;                                   // we left first person for this ladder

unsafe fn fp3_state() -> Option<(u32, usize)> {
    let nv = match &NAV { Some(n) => n, None => return None };
    let h = FP_HERO;
    if h == 0 || !ok(h, 0x3038) || u32at(h) != rl(nv, VT_PLAYER) { return None; }
    Some((u32at(h + 0x3034) as u32, u32at(h + HERO_LADDER)))
}

pub(crate) unsafe fn fp3_tick(now: u32) {
    let q = core::ptr::addr_of_mut!(c47menu_pq) as *mut u32;
    if PQ_REQ != 0 { PQ_REQ = 0; PQ_END = now.wrapping_add(FP3_PICK_MS).max(1); }
    *crate::camera::cam_slot(14) = (PQ_END != 0 && (now.wrapping_sub(PQ_END) as i32) < 0) as u32;   // the pickup animation runs (c47turn PickupHeadFollow)
    if let Some((st, guide)) = fp3_state() {
        let lad = (FP3_GUIDE && guide != 0) || st & ST_LADDER != 0;   // 2026-12-02: the test's guide never ended its climb
        FP_LADDER = lad;                                              // first person: the eye backs off the rungs (fp_ladder_back)
        if lad && !FP3_LAD_PREV && FP3_LADDER_TP && !FP_DATA.is_null() {
            if FP_ON.load(SeqCst) == 2 || FP3_END != 0 {
                FP3_END = 0; FP3_LAD = true;
                if FP_ON.load(SeqCst) == 2 { crate::camera::cam_apply(true); }
                *q.add(5) = 1; *q.add(6) += 1;
            }
        }
        if !lad && FP3_LAD_PREV && FP3_LAD {
            FP3_LAD = false;
            if FP_ON.load(SeqCst) != 2 { crate::camera::tank_release(); fp_set(2); *q.add(7) += 1; }
            *q.add(5) = 0;
        }
        if FP3_LAD && FP_ON.load(SeqCst) == 2 { FP3_LAD = false; *q.add(5) = 0; }     // the player went back to first person
        FP3_LAD_PREV = lad;
    }
    if FP3_REQ != 0 {
        FP3_REQ = 0;
        if FP3_ON && !FP3_LAD && FP_ON.load(SeqCst) == 2 && !FP_DATA.is_null() {
            FP3_END = now.wrapping_add(FP3_PICK_MS).max(1);
            crate::camera::cam_apply(true);
            *q.add(5) = 1; *q.add(6) += 1;
        }
        return;
    }
    if FP3_END == 0 || FP3_LAD { return; }
    if FP_ON.load(SeqCst) == 2 { FP3_END = 0; *q.add(5) = 0; return; }       // the player went back to first person
    if (now.wrapping_sub(FP3_END) as i32) < 0 { return; }
    FP3_END = 0;
    crate::camera::tank_release(); fp_set(2);
    *q.add(5) = 0; *q.add(7) += 1;
}

pub(crate) unsafe fn fpq_install(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = rb(FPQ_SITE, PREF_BASE, dlc);
    // c47turn (NoActionBreak, GP_SITE) patches the same 7 bytes into `jmp its_stub ; nop ; nop`: then ours goes in front of
    // that stub (the jmp is re-pointed, ours ends with a jmp to its target) - the pickup -> third person feature was
    // dead whenever c47turn was installed first (found 2026-12-03 by test_pickup_head_follow with both plugins loaded).
    let chained = *(site as *const u8) == 0xe9 && same((site + 5) as *const u8, &[0x90, 0x90]);
    if !chained && !same(site as *const u8, &[0x6a, 0xff, 0x68]) { return false; }
    let code = mem as usize;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x60, 0xff, 0x74, 0x24, 0x28, 0xff, 0x74, 0x24, 0x28, 0x51, 0xb8]); c.u32(fpq_note as usize);   // pushad ; push arg2 ; push arg1 ; push ecx ; mov eax,fn
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x0c, 0x61]);                       // call eax ; add esp,12 ; popad
    let back = if chained {                                             // the other stub's address: where the jmp at the site goes
        ((site + 5) as isize + ((site + 1) as *const i32).read_unaligned() as isize) as usize
    } else {
        for i in 0..7 { c.b[c.n] = *(site as *const u8).add(i); c.n += 1; }
        site + 7
    };
    c.put(&[0xe9]);
    let at = code + c.n; c.u32(0);
    let v = back as i32 - (at + 4) as i32; c.b[c.n - 4..c.n].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let mut jmp = [0xe9, 0, 0, 0, 0, 0x90, 0x90];
    jmp[1..5].copy_from_slice(&((code as i32) - (site as i32 + 5)).to_le_bytes());
    write(site as *mut u8, &jmp, vprot, fic)
}
