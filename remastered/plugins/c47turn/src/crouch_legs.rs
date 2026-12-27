//! c47turn: the Ctrl crouch-walk plays its Contracts clip's LEGS (movement plan step 2: the kneel).
//! c47turn.ini [Move] CrouchLegs (missing = 1).
//!
//! What the engine does (HitmanDlc, measured with tools/capture_bvh.py + a per-joint breakdown, 2026-12-21): 47's legs are
//! not the clip's legs while he walks. Every frame FUN_0fdf14d0 hands each leg an IK target from the walk logic's foot
//! links (hero+0x2ea9 / +0x2ead, placed from the slot's step analysis by FUN_0fded4b0 / hero vfunc 0x870 and planted by
//! 0xfdeea00): hero vfunc 0x734 (left) / 0x738 (right) = leg IK on, args (0, target pos, f64 blend s = 0.1, 0), `ret 0x14`;
//! hero vfunc 0x73c / 0x740 = leg IK off, args (f64 blend s, 0), `ret 0xc` - the engine itself turns the IK off that way
//! (blend 0.2 / 0.4) when a foot link has bit 0x40 or the state has 0x10010000. Contracts' crouch-walk is a half kneel:
//! the right shin drags on the floor behind him while the left leg steps. The links put the right foot under the hips,
//! so the IK lifted the right knee 30 cm and pulled the foot 25 cm forward (pose error 16-20 cm against the clip; the
//! hips, thighs, arms all within 1-2 cm). Overriding the 0x86c plant (skip it) changed nothing; pinning the links froze
//! the legs: the IK targets are the whole story.
//! Fix: while crouching (RR_Crouch_Ambient in the sneak idle slot, c47menu crouch.rs) and moving, the two "IK on" calls
//! become "IK off" with the engine's own 0.2 s blend: the legs are the clip's, as in Contracts. Standing crouched, and
//! every other move, keep the engine's leg IK (feet on stairs / kerbs).
//! With the IK off the clip phase shows as it is, and the engine's (hero vfunc 0x848) jumps and holds now and then, so
//! the phase follows the ground covered as well (`phase`, [Move] CrouchLegPhase, missing = 1): planted toe slide 0.1 cm a
//! frame. Trade-off: on a kerb the clip's feet do not step up / down while he crouch-walks (the IK used to).
//! [Move] CrouchLegs=0 gives the old IK legs back. Measurements: tasks/notes/crouch-kneel.md.
//! Sneak (movement plan step 4, [Move] SneakLegs, missing = 1): the same IK pulled the Contracts sneak clips' feet 2-5 cm
//! up and 4-10 cm back (pose 6-7.5 cm against the clip, hands within 1-2 cm; walk-compare.md's "strides 10-20 % short").
//! While a Contracts sneak clip (RR_Sneak_*) plays in a moving sneak slot the legs are the clip's too, phase included.
//! C47's own sneak clips (SneakLeftClip / SneakRightClip = 0) keep the engine's IK. Measurements: movement-pace.md.
use crate::*;

pub(crate) static mut ON: bool = true;                 // [Move] CrouchLegs
pub(crate) static mut SNEAK_ON: bool = true;           // [Move] SneakLegs
const VF_IK_ON: [usize; 2] = [0x734, 0x738];           // left, right: (u32, *pos, f64 blend, u32), ret 0x14
const VF_IK_OFF: [usize; 2] = [0x73c, 0x740];          // left, right: (f64 blend, u32), ret 0xc
const ORIG_ON: [usize; 2] = [0x0fda_0b40, 0x0fda_0ec0];
const BLEND_OFF: f64 = 0.2;                            // s, as FUN_0fdf14d0's own release
static mut ORIG: [usize; 2] = [0; 2];
pub(crate) static mut PHASE_ON: bool = true;           // [Move] CrouchLegPhase (test switch): the clip phase follows the ground covered
const VF_PHASE: usize = 0x848;                         // hero vfunc 0xfde1fa0: the move clip's phase (hero+0x93d, 0..1), ret 0x14
const ORIG_PHASE: usize = 0x0fde_1fa0;
static mut ORIG_PH: usize = 0;
static mut PH: f64 = -1.0;                             // our phase (0..1; -1 = take the engine's at the next call)
static mut PH_SLOT: (usize, u32) = (0, 0);             // the slot / clip it belongs to
static mut PH_POS: [f32; 3] = [0.0; 3];                // where he was drawn at the last call

/// A new set-up (lib.rs clips()): take the engine's phase again at the next call.
pub(crate) unsafe fn reset() { PH = -1.0; PH_SLOT = (0, 0); MOVED_T = -1.0; }
/// Tests: [0] / [1] left / right IK calls turned off (crouch- or Contracts-sneak-walking), [2] 1 = hooked (+2 = phase hooked),
/// [3] phase calls driven by the ground covered, [4] engine stalls (Std_Pose clip handed back) kept on the move clip
#[no_mangle]
pub static mut c47turn_crouchlegs: [u32; 5] = [0; 5];

unsafe fn vf(obj: usize, off: usize) -> usize { ((obj as *const usize).read_unaligned() as *const usize).add(off / 4).read_unaligned() }

/// 47, crouching (c47menu crouch.rs: RR_Crouch_Ambient in the sneak idle slot) and a move key held.
unsafe fn crouch_walking(hero: usize) -> bool {
    if (hero as *const u32).read_unaligned() as usize != rb(HERO_VTABLE, PREF_BASE, GC_DLC) { return false; }
    let a = (*core::ptr::addr_of!(CLIPS)).crouch[0];
    let st = ((hero + 0x3034) as *const u32).read_unaligned();
    if a == 0 || ((hero + SLOT_SNEAK_AMB) as *const u32).read_unaligned() != a || st & (1 | 4 | 8 | 0x10) == 0 { return false; }
    true
}

/// The move slot playing (+0x945) is one of 47's sneak slots and holds a Contracts sneak clip (RR_Sneak_*, not crouching).
unsafe fn sneak_clip_slot(hero: usize) -> Option<(usize, u32)> {
    let slot = ((hero + 0x945) as *const usize).read_unaligned();
    if slot < 0x10000 || !(0..4).any(|k| hero + SLOT_SNEAK[k] == slot) { return None; }
    let clip = (slot as *const u32).read_unaligned();
    if clip == 0 || !(*core::ptr::addr_of!(CLIPS)).sneak.contains(&clip) { return None; }
    Some((slot, clip))
}

/// 47 walking with a Contracts sneak clip ([Move] SneakLegs): a move key held, not crouching.
unsafe fn sneak_walking(hero: usize) -> bool {
    if !SNEAK_ON { return false; }
    if (hero as *const u32).read_unaligned() as usize != rb(HERO_VTABLE, PREF_BASE, GC_DLC) { return false; }
    let a = (*core::ptr::addr_of!(CLIPS)).crouch[0];
    if a != 0 && ((hero + SLOT_SNEAK_AMB) as *const u32).read_unaligned() == a { return false; }
    let st = ((hero + 0x3034) as *const u32).read_unaligned();
    st & (1 | 4 | 8 | 0x10) != 0 && sneak_clip_slot(hero).is_some()
}

unsafe fn ik(k: usize, hero: usize, a: u32, pos: *const f32, t: f64, e: u32) -> u32 {
    if (ON && crouch_walking(hero)) || sneak_walking(hero) {
        let off: extern "thiscall" fn(usize, f64, u32) -> u32 = core::mem::transmute(vf(hero, VF_IK_OFF[k]));
        let dbg = core::ptr::addr_of_mut!(c47turn_crouchlegs) as *mut u32;
        *dbg.add(k) = (*dbg.add(k)).wrapping_add(1);
        return off(hero, BLEND_OFF, 0);
    }
    let f: extern "thiscall" fn(usize, u32, *const f32, f64, u32) -> u32 = core::mem::transmute(ORIG[k]);
    f(hero, a, pos, t, e)
}
unsafe extern "thiscall" fn ik_left(hero: usize, a: u32, pos: *const f32, t: f64, e: u32) -> u32 { ik(0, hero, a, pos, t, e) }
unsafe extern "thiscall" fn ik_right(hero: usize, a: u32, pos: *const f32, t: f64, e: u32) -> u32 { ik(1, hero, a, pos, t, e) }

/// The clip phase (hero vfunc 0x848 = 0xfde1fa0, thiscall (slot out, f64, u32, pos), returns the phase in st0 and keeps it
/// in hero+0x93d). Measured while crouch-walking with the IK off (tasks/notes/crouch-kneel.md): the engine's walk logic moves
/// him 1.8 / 0.6 cm a frame by turns (its foot-plant steps) and now and then jumps or holds the phase (0.95 -> 0.21 -> 0.51,
/// 20 frames on one spot) - with the clip's own legs both show as foot slide. While crouch-walking the phase here is the
/// ground he covered (his drawn position, [hero+0x44]+8) over the slot's root motion per cycle (+0x28): a foot the clip
/// plants stays planted, whatever the engine's pace (CrouchSpeed included).
/// The engine's "stall" (FUN_0fde1fa0 = this vfunc, LAB_0fde2752; sw-movement 2026-12-22): while one foot is planted, if
/// hero+0x7ac (the support fraction vfunc 0x85c gives the next step's landing spot, FUN_0fdeccd0: 1.0 on open floor)
/// is < 0.5 and hero+0x2f5a > 3.0, the slot it hands back (*slot_out) becomes the clip of the slot at [hero+0x949] (=
/// +0xae1 Std_Pose, which holds RR_Crouch_Ambient while crouching) with a phase from the clock. Measured in test_walk_feet
/// crouch_d (C1_4, crouch-walking right along a kerb edge, the front foot on the kerb): 0x7ac 0.09-0.43 and 0x2f5a 4.9-23
/// for 30 frames at 165 fps while he kept moving - the kneel blended toward the standing crouch for ~0.5 s (hips 9 cm
/// down, left toe 12 cm along, planted toe slide 95 % 0.53-0.57). With the IK off nothing hides it. While the phase here
/// follows the ground he covers, the move slot's clip stays: [Move] CrouchKeepClip (missing = 1).
/// Only while he is really moving: walking into a wall the engine's standing pose is right (he stands, no frozen
/// mid-step), so the clip is kept only within KEEP_S of game time after his drawn position last moved.
pub(crate) static mut KEEP_CLIP: bool = true;
const KEEP_S: f64 = 0.25;
static mut MOVED_T: f64 = -1.0;                        // game time he last moved (crouch / sneak walking)
unsafe fn std_clip(hero: usize) -> u32 {
    let s = ((hero + 0x949) as *const usize).read_unaligned();
    if s < 0x10000 { 0 } else { (s as *const u32).read_unaligned() }
}

unsafe fn phase(hero: usize, slot_out: *mut u32, a: f64, b: u32, pos: *const f32) -> f64 {
    let f: extern "thiscall" fn(usize, *mut u32, f64, u32, *const f32) -> f64 = core::mem::transmute(ORIG_PH);
    let r = f(hero, slot_out, a, b, pos);
    if !PHASE_ON { PH = -1.0; return r; }
    let (slot, clip) = if ON && crouch_walking(hero) {
        let slot = ((hero + 0x945) as *const usize).read_unaligned();
        if slot < 0x10000 || !(0..4).any(|k| hero + SLOT_SNEAK[k] == slot) { PH = -1.0; return r; }
        let clip = (slot as *const u32).read_unaligned();
        let c = &*core::ptr::addr_of!(CLIPS);
        if clip == 0 || !(c.crouch[1..].contains(&clip) || c.crouch_strafe.contains(&clip)) { PH = -1.0; return r; }
        (slot, clip)
    } else if sneak_walking(hero) {
        match sneak_clip_slot(hero) { Some(v) => v, None => { PH = -1.0; return r; } }
    } else { PH = -1.0; return r; };
    let geo = ((hero + 0x44) as *const usize).read_unaligned();
    if geo < 0x10000 { return r; }
    let p = [((geo + 8) as *const f32).read_unaligned(), ((geo + 12) as *const f32).read_unaligned(), ((geo + 16) as *const f32).read_unaligned()];
    let rm = [0usize, 4, 8].map(|o| ((slot + 0x28 + o) as *const f32).read_unaligned());
    let cyc = sqrt(rm[0] * rm[0] + rm[2] * rm[2]) as f64;
    let cur = ((hero + 0x93d) as *const f64).read_unaligned();
    if PH < 0.0 || PH_SLOT != (slot, clip) || !(cyc > 1.0) {
        PH = if cur >= 0.0 && cur < 1.0 { cur } else { 0.0 }; PH_SLOT = (slot, clip); PH_POS = p; return r;
    }
    let (dx, dz) = (p[0] - PH_POS[0], p[2] - PH_POS[2]);
    PH_POS = p;
    let d = sqrt(dx * dx + dz * dz) as f64;
    if d > 50.0 { PH = cur; return r; }                // placed / teleported: start again from the engine's
    let now = game_time();
    if d > 0.001 { MOVED_T = now; }
    PH += d / cyc;
    PH -= (PH as i64) as f64;
    ((hero + 0x93d) as *mut f64).write_unaligned(PH);
    let dbg = core::ptr::addr_of_mut!(c47turn_crouchlegs) as *mut u32;
    *dbg.add(3) = (*dbg.add(3)).wrapping_add(1);
    if KEEP_CLIP && !slot_out.is_null() && MOVED_T >= 0.0 && now >= MOVED_T && now - MOVED_T < KEEP_S {
        let out = slot_out.read_unaligned();
        if out != clip && out != 0 && out == std_clip(hero) {
            slot_out.write_unaligned(clip);
            *dbg.add(4) = (*dbg.add(4)).wrapping_add(1);
        }
    }
    // the engine returns a slot BLEND fraction instead while hero+0x79c (start time of a blend) is set: leave that one
    if ((hero + 0x79c) as *const f64).read_unaligned() != 0.0 { r } else { PH }
}
unsafe extern "thiscall" fn phase_hook(hero: usize, slot_out: *mut u32, a: f64, b: u32, pos: *const f32) -> f64 { phase(hero, slot_out, a, b, pos) }

/// Point 47's vtable slots 0x734 / 0x738 at ik_left / ik_right (both must still hold the engine's functions).
pub(crate) unsafe fn install(dlc: usize, _vprot: FnVirtualProtect) {
    let hooks = [ik_left as usize, ik_right as usize];
    for k in 0..2 {
        if ((rb(HERO_VTABLE, PREF_BASE, dlc) + VF_IK_ON[k]) as *const usize).read_unaligned() != rb(ORIG_ON[k], PREF_BASE, dlc) { return; }
    }
    for k in 0..2 {
        let slot = (rb(HERO_VTABLE, PREF_BASE, dlc) + VF_IK_ON[k]) as *mut usize;
        ORIG[k] = slot.read_unaligned();
        if !crate::vprot::write_slot(slot, hooks[k]) { return; }        // can't fault (startup-death-1224)
    }
    (*core::ptr::addr_of_mut!(c47turn_crouchlegs))[2] = 1;
    let slot = (rb(HERO_VTABLE, PREF_BASE, dlc) + VF_PHASE) as *mut usize;
    if slot.read_unaligned() != rb(ORIG_PHASE, PREF_BASE, dlc) { return; }
    ORIG_PH = slot.read_unaligned();
    if !crate::vprot::write_slot(slot, phase_hook as usize) { return; }
    (*core::ptr::addr_of_mut!(c47turn_crouchlegs))[2] = 3;
}
