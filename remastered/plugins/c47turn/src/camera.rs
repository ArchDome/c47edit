//! c47turn: UNLOCKED camera mode (free orbit around 47, like Blood Money). The mode itself is picked in c47menu
//! (CameraModeKey, c47menu.ini) and read here from c47menu's export `c47menu_cam` ([0] mode 0 classic / 1 unlocked,
//! [1] view: 0 classic, 1 over the shoulder, 2 first person).
//!
//! How (same follow-camera hook as the fibre-wire free camera, HitmanDlc 0xfce7259): the follow camera builds its
//! whole orbit from 47's matrix, so rotating that matrix copy about world Y by ORB puts the camera ORB further round
//! 47 (walls are still checked on the rotated orbit). The mode keeps the camera's own heading CH in world space:
//!   - mouse X turns CH (same scale and direction as 47's own mouse turn: 0.032 deg/px at mouse speed 4);
//!   - ORB = 47's heading - CH, every camera frame - so when 47 turns, the camera stays where it looks;
//!   - 47's input handler (hook 0xfdf118b, sprint_fix): mouse turns are dropped (bits 0x20/0x40 with a turn amount
//!     hero+0x2e59 other than the 1.0 the turn KEYS write), so the mouse moves only the camera; while a movement
//!     key is held (state & 0x1f) 47 is turned towards the camera's heading through the same turn bits (1.0 = 5 deg
//!     per input frame, linear; at most ALIGN_MAX units a frame, half the gap each frame) - W walks "into the
//!     screen", A/D strafe and S backs up relative to the camera, like Blood Money ([Camera] UnlockedMove=0);
//!     UnlockedMove=1 (default since 023): every key walks him FORWARD towards its own camera-relative heading
//!     (rel_keys below: S walks him towards the camera, A / D turn him to the camera's left / right).
//! Leaving the mode (or first person) eases ORB back to 0: the camera swings behind 47 again (x0.85 a frame).
//!
//! FREE LOOK ([Camera] FreeLook=1, playtest 004: "the mouse always moves the camera, never waits for 47's body"),
//! in the CLASSIC mode and in first person: the camera heading CH belongs to the mouse there too, and 47 is turned
//! towards it (the whole gap ORB, at most FOLLOW_MAX a frame) whenever his input runs - instead of the mouse turning
//! 47 and the camera following his body. Why: stock, the mouse reaches the view only through 47's yaw, and that turn
//! is lost whenever he can't take it - his input handler is off during actions (player vfunc 0x6a8 / 0x6ac counter
//! hero+0x8a6; the handler still consumes the mouse), the picker (player vfunc 0x8d8 = 0xfdeae00, the only place the
//! turn hero+0x2e59 becomes a yaw) is skipped while vfunc 0x900 reports a special move (bit 0x20000) or applies
//! no turn while Falling (0x2000), animation-driven root motion (vfunc 0x4dc) replaces it - so the camera waited
//! for the body. In bullet time (SlowMotion, sysinterface +0x398d = 0.1) 47's turn runs in game time too, while the
//! first-person pitch (c47menu) reads the mouse directly: left / right was much slower than up / down. CH is moved
//! by the raw mouse every camera frame, in real time, whatever 47 does; the turn KEYS still turn 47 and the camera
//! turns with him; a jump of his heading (> JUMP a frame: teleport, checkpoint, new level) moves CH along.
use crate::*;

static mut MENU_CAM: usize = 0;                        // address of c47menu's c47menu_cam export (0 = not found yet)
static mut MENU_TRIES: u32 = 0;
pub(crate) static mut ORB: f32 = 0.0;                  // radians: camera yaw offset from 47 (as GC_YAW)
static mut CH: f32 = 0.0;                              // camera heading in world space (unlocked mode)
static mut ACTIVE: bool = false;                       // unlocked and not first person, this camera frame
pub(crate) static mut ORB_ON: bool = true;             // c47turn.ini [Camera] Unlocked (missing = 1)
const ALIGN_MAX: f64 = 3.0;                            // turn units (5 deg) per input frame while aligning
pub(crate) static mut FREE_LOOK: bool = true;          // c47turn.ini [Camera] FreeLook (missing = 1)
pub(crate) static mut HEAD_FOLLOW: bool = true;        // c47turn.ini [Camera] HeadFollow (missing = 1, owner 020): the head looks, the body holds, see follow_input
pub(crate) static mut PICKUP_HEAD: bool = false;        // c47turn.ini [Camera] PickupHeadFollow (missing = 0): the head follows the camera during a pickup
pub(crate) static mut HEAD_DEG: f32 = 40.0;            // [Camera] HeadFollowAngle: the body stays put until the camera is this far round
pub(crate) static mut BODY_DPS: f32 = 120.0;           // [Camera] BodyTurnSpeed: deg/s (game time) the body turns at
pub(crate) static mut NECK_DEG: f32 = 60.0;            // [Camera] HeadNeckLimit: the head never turns further than this off the chest
static mut CATCH: bool = false;                        // the body is turning after the camera (HeadFollow)
static mut WAS_STRANGLE: bool = false;                 // the last input frame was strangling (follow_input)
static mut IN_T: f64 = -1.0;                           // game time of the last input frame (follow_input), -1 = none yet
static mut HEAD_T: f64 = -1.0;                         // game time of the last head pose (head_pose)
static mut FOLLOW: bool = false;                       // this camera frame: free look (classic mode / first person)
static mut KEY_TURN: u32 = 0;                          // camera frames left in which 47's turn also turns CH (turn keys)
static mut LAST_HH: f32 = 0.0;                         // 47's heading at the last camera frame
static mut LAST_HERO: usize = 0;
static mut LAST_GEN: u32 = 0;                         // hero_gen at the last orbit_frame
static mut HH_OFFS: f32 = 0.0;                         // camera's copy of 47's heading - his own (+0x8c4), last frame
pub(crate) static mut FOLLOW_LIVE: bool = true;        // [Camera] FollowLive: the follow turn's gap from his live heading (Q43)

/// 47's own heading (his matrix at hero+0x8c4, row 0 - as the tests' hero_yaw).
unsafe fn live_heading(hero: usize) -> f32 {
    let m = (hero + 0x8c4) as *const f32;
    atan2(m.add(2).read_unaligned(), m.read_unaligned())
}
const FOLLOW_MAX: f64 = 6.0;                           // turn units (30 deg) per input frame while following
const JUMP: f32 = 0.785_4;                             // 45 deg in one camera frame = moved by the game, not turned
const DEG: f32 = 0.017_453_292;

/// Exported for tests: [0] mode seen, [1] view seen, [2] ORB (f32 degrees), [3] mouse turns dropped,
/// [4] align turns requested, [5] camera frames in unlocked mode, [6] 47's heading (f32 degrees),
/// [7] camera heading CH (f32 degrees), [8] free-look camera frames, [9] free-look turns requested,
/// [10] free-look mouse turns dropped, [11] heading jumps followed.
#[no_mangle]
pub static mut c47turn_cam: [u32; 12] = [0; 12];

fn atan2(y: f32, x: f32) -> f32 {
    let mut r: f32 = 0.0;
    unsafe {
        core::arch::asm!("fld dword ptr [{y}]", "fld dword ptr [{x}]", "fpatan", "fstp dword ptr [{r}]",
            y = in(reg) &y, x = in(reg) &x, r = in(reg) &mut r,
            out("st(0)") _, out("st(1)") _, options(nostack));
    }
    r
}

/// (mode, view) from c47menu; (0, 0) while c47menu isn't loaded.
unsafe fn menu_cam() -> (u32, u32) {
    if MENU_CAM == 0 {
        if MENU_TRIES % 120 == 0 { MENU_CAM = export(module(b"c47menu.asi"), b"c47menu_cam"); }
        MENU_TRIES = MENU_TRIES.wrapping_add(1);
        if MENU_CAM == 0 { return (0, 0); }
    }
    let p = MENU_CAM as *const u32;
    (p.read_volatile(), p.add(1).read_volatile())
}

/// A gun is in 47's hand (c47menu_cam[13], from c47menu's firemode.rs); false while c47menu isn't loaded.
#[allow(dead_code)]
unsafe fn menu_armed() -> bool { MENU_CAM != 0 && (MENU_CAM as *const u32).add(13).read_volatile() != 0 }

/// 47 is aiming / shooting: the engine's aim time hero+0x2f80 (f64 game time, written while the aim pose is up - firing,
/// first-person aim; fp-re.md) is under AIM_HOLD s old. HeadFollow then turns him to the camera at once.
const AIM_HOLD: f64 = 1.0;
unsafe fn aiming(hero: usize, now: f64) -> bool {
    let t = ((hero + 0x2f80) as *const f64).read_unaligned();
    t > 0.0 && now - t < AIM_HOLD && now >= t - 0.5
}

/// c47menu's knife stab plays as an upper-body layer (c47menu_knife_aim [0] on, [1] its end in game time, knife_aim.rs):
/// the blade lands where the camera looks, so the body turns to the camera at once meanwhile (HeadFollow would hold it).
static mut MENU_KNIFE: usize = 0;
static mut KNIFE_TRIES: u32 = 0;
unsafe fn menu_stab(now: f64) -> bool {
    if MENU_KNIFE == 0 {
        if KNIFE_TRIES % 120 == 0 { MENU_KNIFE = export(module(b"c47menu.asi"), b"c47menu_knife_aim"); }
        KNIFE_TRIES = KNIFE_TRIES.wrapping_add(1);
        if MENU_KNIFE == 0 { return false; }
    }
    let p = MENU_KNIFE as *const u32;
    // [7] bit 2 = AimStab; [20] start <= now < [1] end (game time restarts on a load: an old end alone could hold for minutes)
    p.read_volatile() != 0 && p.add(7).read_volatile() & 2 != 0
        && f32::from_bits(p.add(20).read_volatile()) as f64 <= now && now < f32::from_bits(p.add(1).read_volatile()) as f64
}

/// The pickup animation runs (c47menu_cam[14], from first_person.rs fp3_tick).
unsafe fn menu_pickup() -> bool { MENU_CAM != 0 && (MENU_CAM as *const u32).add(14).read_volatile() != 0 }

/// Game thread, every follow-camera update (from garrote_cam), 47's matrix at m (3x3, rows; row 0 = forward).
/// Returns the extra yaw (radians) the hook rotates the matrix by.
pub(crate) unsafe fn orbit_frame(hero: usize, m: *const f32, mouse: f32, prev: f32, have_prev: bool, speed: f32) -> f32 {
    let dbg = core::ptr::addr_of_mut!(c47turn_cam) as *mut u32;
    let (mode, view) = menu_cam();
    *dbg = mode; *dbg.add(1) = view;
    let hh = atan2(*m.add(2), *m);                      // 47's heading (rotating by a lowers it by a)
    // a NaN in 47's matrix gives no orbit this frame and leaves the state alone; a NaN that got into ORB / CH is
    // dropped (else it stays for good: wrap_pi passes NaN on, and the hook would write a NaN camera) (a3-review 12-24)
    if hh != hh { return 0.0; }
    if ORB != ORB || CH != CH { ORB = 0.0; CH = hh; }
    // first frame / new level / a load or restart: start behind 47. lib.rs hero_gen, not the address alone: a load
    // can put the new 47 at the old address (a3-fix2), then CH kept the old world heading (a3-review 12-24)
    let g = crate::hero_gen(hero);
    let fresh = hero != LAST_HERO || g != LAST_GEN;
    LAST_GEN = g;
    let moved = wrap_pi(hh - LAST_HH);
    LAST_HERO = hero; LAST_HH = hh;
    HH_OFFS = wrap_pi(hh - live_heading(hero));
    ACTIVE = ORB_ON && mode == 1 && view != 2;
    FOLLOW = FREE_LOOK && !ACTIVE;
    if FOLLOW {
        *dbg.add(8) = (*dbg.add(8)).wrapping_add(1);
        if fresh { CH = hh; ORB = 0.0; }
        else {
            let d = prev - mouse;                       // same sign and scale as 47's own mouse turn (0xfdf106a)
            if have_prev && d == d && d.abs() < 5000.0 { CH = wrap_pi(CH + d * speed * 0.1 * DEG); }
            if KEY_TURN > 0 { KEY_TURN -= 1; CH = wrap_pi(CH + moved); }
            else if moved.abs() > JUMP { CH = wrap_pi(CH + moved); *dbg.add(11) = (*dbg.add(11)).wrapping_add(1); }
        }
        ORB = wrap_pi(hh - CH);
    } else if ACTIVE {
        *dbg.add(5) = (*dbg.add(5)).wrapping_add(1);
        // a new level / load / restart starts behind 47 as FOLLOW does (the F3 mode is kept across levels, so CH held the
        // old level's world heading: a random start view), and a mouse-counter jump is ignored (a3-hunt 12-24)
        if fresh { CH = hh; }
        else {
            let d = prev - mouse;                       // same sign as 47's own turn (0xfdf106a)
            if have_prev && d == d && d.abs() < 5000.0 { CH = wrap_pi(CH + d * speed * 0.1 * DEG); }
        }
        ORB = wrap_pi(hh - CH);
    } else {
        if ORB != 0.0 { ORB *= 0.85; if ORB.abs() < 0.002 { ORB = 0.0; } }
        CH = wrap_pi(hh - ORB);                         // so switching on keeps the current view
    }
    *dbg.add(2) = (ORB / DEG).to_bits(); *dbg.add(6) = (hh / DEG).to_bits(); *dbg.add(7) = (CH / DEG).to_bits();
    ORB
}

// Camera-relative movement in the UNLOCKED mode ([Camera] UnlockedMove=1, owner 020 / 023: "F3 unlocked camera =
// camera-relative movement: A/D turn 47's body and walk straight that way (no strafe); the camera can face 47's front;
// S walks him towards the camera"). rel_keys (sprint_fix, before the clip picks) turns the movement keys into a heading
// off the camera's (W 0, A +90, S 180, D -90, the diagonals between) and leaves him only the forward key - so the walk,
// run and sneak FORWARD clips play, never a strafe or back-pedal; orbit_input then turns him towards that heading at
// most UnlockedTurnSpeed deg/s (game time) - he walks round in a short curve instead of snapping about.
// Not while dragging a body (he walks backwards dragging it) or strangling.
pub(crate) static mut REL_MOVE: bool = true;           // c47turn.ini [Camera] UnlockedMove (missing = 1)
pub(crate) static mut REL_DPS: f32 = 360.0;            // [Camera] UnlockedTurnSpeed: deg/s
static mut REL_ON: bool = false;                       // this input frame: moving camera-relative
static mut REL_DIR: f32 = 0.0;                         // radians off the camera's heading he should walk along
static mut REL_T: f64 = -1.0;                          // game time of the last such input frame
/// Tests: [0] input frames moved camera-relative, [1] the heading he should walk along (f32 degrees, CH's terms),
/// [2] his heading's gap to it (f32 degrees)
#[no_mangle]
pub static mut c47turn_rel: [u32; 3] = [0; 3];

pub(crate) unsafe fn rel_keys(st: u32) -> u32 {
    REL_ON = false;
    if !(ACTIVE && REL_MOVE) || st & 0x1d == 0 || st & 0x0860_0000 != 0 { return st; }
    let x = (st & 0x10 != 0) as i32 - (st & 8 != 0) as i32;           // + = the camera's right
    let y = if st & 4 != 0 { -1 } else { (st & 1 != 0) as i32 };     // + = away (S is 5: WalkBackward ORs 1 | 4)
    if x == 0 && y == 0 { return st & !0x1d; }                        // opposite keys: stand
    REL_DIR = atan2(-x as f32, y as f32); REL_ON = true;              // (his left = heading + 90 deg: a classic A strafe)
    (st & !0x1d) | 1
}

/// Game thread, 47's input handler after it wrote this frame's state word (from sprint_fix).
pub(crate) unsafe fn orbit_input(hero: usize) {
    if FOLLOW { follow_input(hero); return; }
    if !ACTIVE { return; }
    let dbg = core::ptr::addr_of_mut!(c47turn_cam) as *mut u32;
    let p = (hero + 0x3034) as *mut u32;
    let t = (hero + 0x2e59) as *mut f64;
    let mut st = p.read_unaligned();
    if st & 0x60 != 0 && t.read_unaligned() != 1.0 {   // a mouse turn (the turn keys write exactly 1.0): camera only
        st &= !0x60; t.write_unaligned(0.0);
        *dbg.add(3) = (*dbg.add(3)).wrapping_add(1);
    }
    if REL_ON && st & 0x60 == 0 {                       // camera-relative: turn towards the heading the keys ask for
        let r = core::ptr::addr_of_mut!(c47turn_rel) as *mut u32;
        let target = wrap_pi(CH + REL_DIR);
        let gap = wrap_pi(live_heading(hero) + HH_OFFS - target);
        let now = crate::game_time();
        // (a key press can run the handler twice in one frame: the second gets no more turn, not another 1/30 s)
        let dt = if REL_T >= 0.0 && now >= REL_T && now - REL_T < 0.1 { now - REL_T } else { 1.0 / 60.0 };
        // (the first input frame of a walk: the engine turned him twice in it - 24 deg in one frame at 1 / 30 s)
        REL_T = now;
        let a = (gap.abs() / DEG) as f64;
        let step = (REL_DPS as f64 * dt).min(a) / 5.0;                 // turn units this input frame (1.0 = 5 deg)
        if step > 0.002 {
            st |= if gap > 0.0 { 0x40 } else { 0x20 };
            t.write_unaligned(step);
            *dbg.add(4) = (*dbg.add(4)).wrapping_add(1);
        }
        *r = (*r).wrapping_add(1); *r.add(1) = (target / DEG).to_bits(); *r.add(2) = (gap / DEG).to_bits();
    } else if st & 0x1f != 0 && st & 0x60 == 0 && st & 0x0800_0000 == 0 {   // moving, no turn key, not strangling: face the camera
        let units = (ORB / DEG) as f64 / 5.0 * 0.5;
        let u = if units > ALIGN_MAX { ALIGN_MAX } else if units < -ALIGN_MAX { -ALIGN_MAX } else { units };
        if u > 0.02 || u < -0.02 {
            st |= if u > 0.0 { 0x40 } else { 0x20 };
            t.write_unaligned(if u > 0.0 { u } else { -u });
            *dbg.add(4) = (*dbg.add(4)).wrapping_add(1);
        }
    }
    p.write_unaligned(st);
}

/// Free look, from 47's input handler: his mouse turn is dropped (the mouse already turned the camera) and he is
/// turned towards the camera's heading instead - standing or moving, so the classic view still turns 47 with the
/// mouse, just never waits for him. Turn keys (exactly 1.0 in hero+0x2e59) turn him and, for the next frames, CH with
/// him. Not while strangling (the garrote's own animation; the camera looks round freely, he turns afterwards).
unsafe fn follow_input(hero: usize) {
    let dbg = core::ptr::addr_of_mut!(c47turn_cam) as *mut u32;
    let p = (hero + 0x3034) as *mut u32;
    let t = (hero + 0x2e59) as *mut f64;
    let mut st = p.read_unaligned();
    if st & 0x60 != 0 {
        if t.read_unaligned() != 1.0 { st &= !0x60; t.write_unaligned(0.0); *dbg.add(10) = (*dbg.add(10)).wrapping_add(1); }
        else { KEY_TURN = 3; }
    }
    // test_garrote_camera (2026-12-20): during the strangle the engine turned his body heading with the mouse further
    // than the camera (-99 deg vs -76.8 for 2400 px); at the end he kept it, and the 22 deg left was inside HeadFollow's
    // HEAD_DEG, so only his head turned. The strangle's end starts the body catch-up turn ("he turns afterwards").
    let strangling = st & 0x0800_0000 != 0;
    if WAS_STRANGLE && !strangling { CATCH = true; }
    WAS_STRANGLE = strangling;
    // Spawn (2026-12-21, found when headless started plugins before the level like the real ASI loader): for the first
    // 2 frames of a level his own matrix (+0x8c4) still holds the 90 deg default while the camera's copy already has
    // the level's start heading (C1_4: -60), so HH_OFFS = -150 deg; on frame 3 the engine places him, and the gap below
    // came out -150 -> HeadFollow turned him round (C1_4: he stood at +10 instead of -60, and every walk test then
    // walked into a wall). No camera frame tells apart a heading his input can reach in one frame from that: past JUMP
    // the camera hasn't seen his heading yet - no follow turn until it has (the next camera frame).
    let stale = HH_OFFS.abs() > JUMP;
    if st & 0x60 == 0 && !strangling && !stale {
        // the gap from his LIVE heading (the camera frame's ORB can be stale: frames where the camera doesn't update
        // while his input runs made him spin round - seen after input was switched back on)
        // Q43 (2026-12-22, q42's C1_3 trace, lockstep 30 fps): live + HH_OFFS is the CAMERA's copy of his heading, and at
        // <= 30 fps (every frame an input tick) that copy hasn't seen the last tick's turn yet; turning the whole gap
        // again turned him past the camera: -30 / -5 / +23 / +25 / +2 / -20 / -20 deg a frame as he started to run with
        // the camera 38 deg round (a 6-frame zig-zag, the turn bits flipping every 2-3 frames). At rest the two headings
        // are the same (C1_3: -145.67 both), so the gap is taken from his live heading ([Camera] FollowLive=0: as before).
        let gap = if FOLLOW_LIVE { wrap_pi(live_heading(hero) - CH) } else { wrap_pi(live_heading(hero) + HH_OFFS - CH) };
        let units = (gap / DEG) as f64 / 5.0;
        let mut u = if units > FOLLOW_MAX { FOLLOW_MAX } else if units < -FOLLOW_MAX { -FOLLOW_MAX } else { units };
        // HeadFollow (owner 020: "strange for 47 to turn on a dime"): standing (armed or not, owner 021), the chest and legs hold
        // still while the camera looks round and only the head follows (head_pose); past HEAD_DEG the body turns at
        // ONE speed, BODY_DPS (Contracts' Turn_90 clip: 90 deg in 26 frames = ~104 deg/s), in GAME time (the same at
        // any frame rate, slow in bullet time), until he faces the camera (within 3 deg), and stops - every turn the
        // same (owner 022: with the speed 3 x the gap, a camera still turning kept him in one slow endless follow,
        // "the next ones come faster").
        // Past NECK_DEG (the head's limit) the body turns at least the excess at once: the head never twists further,
        // the body keeps up with a fast camera instead. The turn bits make the picker play the turn-in-place clips
        // (feet step, unless [Turn] SteadyHead=1 puts the standing pose there). The engine turns hero+0x2e59 x 5 deg
        // per input frame, not per second.
        // Moving, or aiming / shooting (aiming(): the engine's aim pose is up), he follows the camera at once, as before.
        let now = crate::game_time();
        let dt = if IN_T >= 0.0 && now > IN_T { (now - IN_T).min(0.1) } else { 0.0 };
        IN_T = now;
        if HEAD_FOLLOW && st & 0x1f == 0 && !aiming(hero, now) && !menu_stab(now) && !fp_look_down(hero) {
            let a = gap.abs() / DEG;
            if CATCH { if a < 3.0 { CATCH = false; } }
            if !CATCH && a > HEAD_DEG { CATCH = true; }
            let over = (a - NECK_DEG).max(0.0) as f64;                          // the head can't look further round
            let mut step = if CATCH { BODY_DPS as f64 * dt } else { 0.0 };
            step = step.max(over).min(a as f64);
            let step = step / 5.0;                                              // units this input frame
            u = if units > 0.0 { step } else { -step };
            // never more than the moving follow's cap in one input frame (a3-hunt 12-24): a turn over JUMP (45 deg) is read
            // by orbit_frame as a teleport and moves CH by the same amount, so the gap never closed - 47 and the view
            // spun on after a fast flick past NECK_DEG + 45 deg (or an ordinary sweep in bullet time)
            u = u.clamp(-FOLLOW_MAX, FOLLOW_MAX);
        } else { CATCH = false; }
        if u > 0.002 || u < -0.002 {
            st |= if u > 0.0 { 0x40 } else { 0x20 };
            t.write_unaligned(if u > 0.0 { u } else { -u });
            *dbg.add(9) = (*dbg.add(9)).wrapping_add(1);
        }
    }
    p.write_unaligned(st);
}

// ---------------------------------------------------------------- the head turns with the camera (HeadFollow)
// The per-frame mesh deform (HitmanDlc 0xfdb4520, ecx = the model; for 47 that is the player object itself) skins every
// point with its bone's pose: skin = [model+0x1f6], 12 floats a bone at [skin+0x18] (translation x y z, then 9 floats:
// out_k = p2*m[3+k] + p1*m[6+k] + p0*m[9+k] - the pose is model space, y up, rewritten by the animation every frame
// before the deform; bone 6 = Head, origin = the neck joint). Called just before the deform (stub in lib.rs head_install):
// the head's three columns are turned about the vertical (model y) by the gap between the camera and his body, the
// translation stays: he looks where the camera looks while the body holds still.
const HEAD_BONE: usize = 6;
const CHEST_BONE: usize = 4;                           // Spine1 (its yaw, like the head's, is 0 facing ahead at rest)
static mut HEAD_CUR: f32 = 0.0;                        // radians the head is turned off his facing now
static mut LOOK: f32 = 0.0;                            // the heading (CH's terms) the head looks along, eased towards the camera's
static mut STEADY: f32 = 0.0;                          // 0..1: how much of the clip's own head yaw is taken out (eased)
pub(crate) static mut HEAD_SIGN: f32 = 1.0;            // model-space direction of a positive gap (checked in the game)
/// Tests: [0] deform calls that turned the head, [1] head turn now (f32 degrees), [2] 1 = hook installed, [3] last gap (f32 degrees)
#[no_mangle]
pub static mut c47turn_head: [u32; 4] = [0; 4];

fn sincos(a: f32) -> (f32, f32) {
    let (mut s, mut c) = (0.0f32, 0.0f32);
    unsafe {
        core::arch::asm!("fld dword ptr [{a}]", "fsincos", "fstp dword ptr [{c}]", "fstp dword ptr [{s}]",
            a = in(reg) &a, s = in(reg) &mut s, c = in(reg) &mut c, out("st(0)") _, out("st(1)") _, options(nostack));
    }
    (s, c)
}

pub(crate) static mut SNEAK_LOOK: bool = true;          // [Move] SneakLookAhead (missing = 1): see head_pose
static mut SNEAK_CUR: f32 = 0.0;                       // radians (model space) the sneak head correction is now (eased)
/// Tests: the sneak head correction now (f32 degrees, model space)
#[no_mangle]
pub static mut c47turn_head_sneak: u32 = 0;
/// Tests: the clip's head yaw, the chest's (Spine1) yaw, the head's final yaw (f32 degrees, model space), STEADY (f32)
#[no_mangle]
pub static mut c47turn_head_pose: [u32; 4] = [0; 4];

// HeadPitch (owner 12-23: "when he looks up and down, 47 is also following the camera, not just when the camera moves left
// to right ... his body and chest stays pointed forward, but his head is able to look around a little bit"): while the
// head follows the camera's heading (HeadFollow, free look, third person), it also tilts towards the camera's pitch -
// the view's forward row in c47menu_fpview (probe 12-23, C1_2 classic view: 0 deg at rest, mouse up = +, ~0.05 deg a
// mouse count). Head bone only, clamped to HeadPitchUp / HeadPitchDown, eased like the look (10 / s, game time), back to
// the clip's own pitch when it stops (aiming, dragging, strangling, first person, a head or chest that isn't near level).
// The tilt turns the head's three columns about the horizontal axis square to its FINAL forward (after the yaw above),
// so a look up and round is one turn of the head - no twist about the neck. The face is the head's input column 0
// (m[3..6]; probe 12-23, C1_2 at rest: (0.06, -0.09, -0.99), along the foot -> toe vectors at -57 / -118 deg model yaw,
// i.e. model -z = his facing); column 1 (m[6..9], +x) is the side axis the yaw code measures its angle on.
pub(crate) static mut HEAD_PITCH: bool = true;          // [Camera] HeadPitch (missing = 1)
pub(crate) static mut PITCH_UP: f32 = 30.0;             // [Camera] HeadPitchUp: deg the head tilts up at most
pub(crate) static mut PITCH_DOWN: f32 = 40.0;           // [Camera] HeadPitchDown: deg the head tilts down at most
static mut MENU_VIEW: usize = 0;                       // address of c47menu's c47menu_fpview export (0 = not found yet)
static mut VIEW_TRIES: u32 = 0;
static mut PITCH_CUR: f32 = 0.0;                       // radians the head is tilted now (eased; + = up)
/// Tests: [0] the camera's pitch (f32 deg, + = up), [1] the head's tilt now (f32 deg), [2] frames tilted, [3] the face's
/// (input column 0) pitch after the tilt (f32 deg, model space)
#[no_mangle]
pub static mut c47turn_head_pitch: [u32; 4] = [0; 4];

/// The camera's pitch (radians, + = up) from c47menu's last camera set; None while c47menu or its view isn't there,
/// or stale: its frame counter ([12]) unchanged for VIEW_STALE s of game time. Measured (views probe 12-23): after F2
/// from the shoulder view back to classic, c47menu stops writing c47menu_fpview (the counter stops) - read as live,
/// the head would keep the old tilt for the rest of the level; stale, it eases back level.
static mut VIEW_CNT: f32 = 0.0;
static mut VIEW_SEEN: f64 = -1.0;
const VIEW_STALE: f64 = 0.25;
unsafe fn cam_pitch(now: f64) -> Option<f32> {
    if MENU_VIEW == 0 {
        if VIEW_TRIES % 120 == 0 { MENU_VIEW = export(module(b"c47menu.asi"), b"c47menu_fpview"); }
        VIEW_TRIES = VIEW_TRIES.wrapping_add(1);
        if MENU_VIEW == 0 { return None; }
    }
    let v = MENU_VIEW as *const f32;
    let cnt = v.add(12).read_volatile();
    if cnt == 0.0 { return None; }
    if cnt != VIEW_CNT || now < VIEW_SEEN { VIEW_CNT = cnt; VIEW_SEEN = now; }
    if now - VIEW_SEEN > VIEW_STALE { return None; }
    let (x, y, z) = (v.read_volatile(), v.add(1).read_volatile(), v.add(2).read_volatile());
    let h = crate::sqrt(x * x + z * z);
    if !(h > 0.1) { return None; }
    Some(atan2(y, h))
}

// Looking down in first person (owner, playtest 043: "I should be able to look down in first person and do full 360s ... 47's
// chest facing one direction but his head trying to look too far to one side"). Exactly that: with nothing in his hands the
// body held still until the view was HEAD_DEG round and then turned after it at BODY_DPS (measured, C1_4, 60 deg down: view
// up to 41 deg off his chest), and the turn-in-place clip swings his shoulders - so his shoulder, shirt and arm swept
// through the camera, which sits 15 cm in front of him then. Now, first person and looking down more than ~20 deg: the body
// follows the view at once (as with a gun out) and turns in the standing pose (lib.rs head_fix, as SteadyHead).
pub(crate) static mut LOOK_DOWN_BODY: bool = true;      // [Camera] LookDownBody (missing = 1)
static mut DOWN_NOW: bool = false;
const LEAN_BITS: u32 = 0x180_0000;                      // hero+0x3034: leaning left 0x800000 / right 0x1000000 (c47menu lean.rs)
/// Tests: 1 = the body is locked to the view now.
#[no_mangle]
pub static mut c47turn_look_down: u32 = 0;
/// Not on a ladder (0x400) and not leaning (the engine's two lean bits): there the body holds still as before (review 12-25).
pub(crate) unsafe fn fp_look_down(hero: usize) -> bool {
    let st = ((hero + 0x3034) as *const u32).read_unaligned();
    let on = LOOK_DOWN_BODY && menu_cam().1 == 2 && st & (0x400 | LEAN_BITS) == 0 && match cam_pitch(crate::game_time()) {
        Some(p) => -p > if DOWN_NOW { 15.0 * DEG } else { 20.0 * DEG },
        None => false,
    };
    DOWN_NOW = on; c47turn_look_down = on as u32;
    on
}

pub(crate) unsafe extern "C" fn head_pose(model: usize) {
    let dbg = core::ptr::addr_of_mut!(c47turn_head) as *mut u32;
    let pick = PICKUP_HEAD && menu_pickup();
    if !(HEAD_FOLLOW || PICKUP_HEAD || SNEAK_LOOK || crate::SIDE_STEP) || model < 0x10000 || (model as *const u32).read_unaligned() as usize != rb(0x0fec_9eb4, PREF_BASE, GC_DLC) { return; }
    let follow = (HEAD_FOLLOW && FOLLOW) || (pick && (FOLLOW || ACTIVE));
    let base = live_heading(model) + HH_OFFS;                          // his facing, in CH's terms
    if follow { *dbg.add(3) = (wrap_pi(base - CH) / DEG).to_bits(); }  // follow_input's gap: his heading - the camera's
    // The look is eased in WORLD terms (10 / s, game time: the same at any frame rate) and the head turn is the look
    // minus his facing, every frame: the body's turn (stepped at the 30 Hz input rate) no longer shakes the head round
    // (owner 022: "a bit jittery") - the head stays on the camera's heading while the body steps under it.
    let now = crate::game_time();
    let k = if HEAD_T >= 0.0 && now > HEAD_T { ((now - HEAD_T) * 10.0).min(1.0) as f32 } else if HEAD_T < 0.0 { 1.0 } else { 0.0 };
    if HEAD_T < 0.0 { LOOK = base; }
    HEAD_T = now;
    LOOK = wrap_pi(LOOK + wrap_pi((if follow { CH } else { base }) - LOOK) * k);
    let lim = NECK_DEG * DEG;
    let t = wrap_pi(LOOK - base);
    HEAD_CUR = if t > lim { lim } else if t < -lim { -lim } else { t };
    STEADY += ((if follow && (CATCH || HEAD_CUR.abs() > 0.17) { 1.0 } else { 0.0 }) - STEADY) * k;
    *dbg.add(1) = (HEAD_CUR / DEG).to_bits();
    let skin = (model + 0x1f6) as *const usize; let skin = skin.read_unaligned();
    if skin < 0x10000 { return; }
    let arr = ((skin + 0x18) as *const usize).read_unaligned();
    if arr < 0x10000 || ((skin as *const u32).read_unaligned() as usize) <= HEAD_BONE { return; }
    crate::sidestep::legs(model, arr, (skin as *const u32).read_unaligned() as usize, now);
    let m = (arr + HEAD_BONE * 0x30) as *mut f32;
    // Sneaking forward (owner 021: "walking diagonally front-right, 47's head looks off to the right instead of
    // forward"): Contracts' sneak clips turn the whole body (hips -36 deg straight ahead, -36 -+ 45 on the diagonals)
    // and the head with it: -14 deg W, -8 W+A, -65 W+D off his facing (sneak_head_probe.py, ported C1_4). The head's own
    // yaw in model space (its forward axis = input column 1) is turned back to his facing, eased like the look.
    let st = ((model + 0x3034) as *const u32).read_unaligned();
    let sn = if SNEAK_LOOK && st & 0x40000 != 0 && st & 1 != 0 {
        let y = atan2(*m.add(8), *m.add(6));
        if y > 1.0 { -1.0 } else if y < -1.0 { 1.0 } else { -y }       // at most 57 deg (the neck twists the rest)
    } else { 0.0 };
    SNEAK_CUR += (sn - SNEAK_CUR) * k;
    c47turn_head_sneak = (SNEAK_CUR / DEG).to_bits();
    // Owner 022: "47 turns his neck and it appears unnatural/impossible". The turn-in-place clips swing the head +-25 deg
    // off the chest on their own; added to the look that made 117 deg (head_sweep probe, camera at 150 deg/s). While
    // he looks round, the clip's own head yaw is taken out (STEADY) and the head's twist off the chest (Spine1) is
    // held within NECK_DEG.
    let yh = atan2(*m.add(8), *m.add(6));
    let ms = (arr + CHEST_BONE * 0x30) as *const f32;
    let yc = atan2(*ms.add(8), *ms.add(6));
    let cancel = SNEAK_CUR + STEADY * (-yh - SNEAK_CUR);
    let mut fin = yh + cancel + HEAD_SIGN * HEAD_CUR;                  // the head's final yaw (model space)
    // only while he looks round and both bones' forward axes are near level (a yaw means nothing on a head looking
    // at the floor or a body lying down: those clips stay as they are)
    let level = |q: *const f32| { let (x, z) = (*q.add(6), *q.add(8)); x * x + z * z > 0.25 };
    if follow && sn == 0.0 && level(m) && level(ms) {           // not on the sneak (its own fix above, accepted in 021)
        let tw = wrap_pi(fin - yc);
        if tw > lim { fin = yc + lim; } else if tw < -lim { fin = yc - lim; }
    }
    let a = wrap_pi(fin - yh);
    c47turn_head_pose = [(yh / DEG).to_bits(), (yc / DEG).to_bits(), (fin / DEG).to_bits(), (STEADY).to_bits()];
    if a <= -0.002 || a >= 0.002 {
        let (s, c) = sincos(a);
        for j in 0..3 {                                                // input column j: out x = m[9-3j], out z = m[11-3j]
            let (x, z) = (*m.add(9 - 3 * j), *m.add(11 - 3 * j));
            *m.add(9 - 3 * j) = c * x - s * z; *m.add(11 - 3 * j) = s * x + c * z;
        }
        *dbg = (*dbg).wrapping_add(1);
    }
    // HeadPitch (see c47turn_head_pitch): the target is the camera's pitch while the head follows the camera, else 0
    let pd = core::ptr::addr_of_mut!(c47turn_head_pitch) as *mut u32;
    let (_, view) = menu_cam();
    let cp = if HEAD_PITCH && follow && !pick && view != 2 && st & 0x0820_0000 == 0 && !aiming(model, now)
        && level(m) && level(ms) { cam_pitch(now) } else { None };
    *pd = (cp.unwrap_or(0.0) / DEG).to_bits();
    let want = match cp { Some(p) => p.max(-PITCH_DOWN * DEG).min(PITCH_UP * DEG), None => 0.0 };
    PITCH_CUR += (want - PITCH_CUR) * k;
    *pd.add(1) = (PITCH_CUR / DEG).to_bits();
    if PITCH_CUR > -0.002 && PITCH_CUR < 0.002 { return; }
    // Rodrigues about n = the horizontal axis square to the face (input column 0, m[3..6]): n = f x up levelled, so a
    // positive angle lifts the face towards model +y (up)
    let (fx, fz) = (*m.add(3), *m.add(5));
    let hl = crate::sqrt(fx * fx + fz * fz);
    if !(hl > 0.1) { return; }
    let (nx, nz) = (-fz / hl, fx / hl);
    let (s, c) = sincos(PITCH_CUR);
    for j in 0..3 {
        let q = m.add(3 + 3 * j);
        let (vx, vy, vz) = (*q, *q.add(1), *q.add(2));
        let d = (nx * vx + nz * vz) * (1.0 - c);
        *q = vx * c - nz * vy * s + nx * d;
        *q.add(1) = vy * c + (nz * vx - nx * vz) * s;
        *q.add(2) = vz * c + nx * vy * s + nz * d;
    }
    *pd.add(2) = (*pd.add(2)).wrapping_add(1);
    *pd.add(3) = (atan2(*m.add(4), crate::sqrt(*m.add(3) * *m.add(3) + *m.add(5) * *m.add(5))) / DEG).to_bits();
}

/// Free look is on this camera frame (the garrote's own free camera then stays out of the way).
pub(crate) unsafe fn following() -> bool { FOLLOW }
