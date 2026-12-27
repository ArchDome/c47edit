//! 47's hands (fp-re lane, tasks/notes/fp-re.md): Q on a two-handed item, always-aim in first person, the fibre wire in view.
//!
//! Hand slots (HitmanDlc, hero vtable 0x0fec9eb4): slot B = hero+0x250 (+0x75e bit 0x100, vfunc 0x78c, type 0x790),
//! slot A = hero+0x24c (bit 0x200, vfunc 0x788, type 0x794); type = item info +0xd9, 7 = empty hand. Item changes are
//! queued as action bits on hero+0x240 (vfunc 0x5b0(bit, item), ret 8) and run one at a time.
//!
//! 1. Q / Holster on a two-handed item (types 2/3/8: R93, rifles, the Persuader) never empties the hands (owner, 009:
//!    "holster with Q stops working after a pickup"). The engine's Holster (USEITEM with nothing, vfunc 0x5c4 =
//!    0xfda40b0) for a type 2/8 item in B queues only 0x100000 (swap B <-> A) and decides "put away A afterwards" from A's
//!    type BEFORE the swap (empty = 7: no), so the item ends alone in A; a second Holster returns at once (B empty).
//!    Probed (tools/scratch/fp_holster_probe.py): a menu-taken R93 does the same, a menu-taken Uzi (type 1) holsters fine.
//!    Fix: for 3 s after the holster key (items.rs QI_HOLSTER), once the queue is empty and the item sits alone in A,
//!    queue 0x4000 (put away A: anim hero[0xb1] + cb 0xfd9d640 -> vfunc 0x638(0)), the engine's own put-away.
//!    ini [Menu] HolsterTwoHanded=0 (the default, owner 2026-12-06: the stock move - rifle to the left hand, right hand
//!    free - is the intended design; hiding a rifle with Q is unfair). 1 = this put-away.
//! 2. First person always aims (owner: hold the gun in the aim pose, visible): C47 has no aim key - 47's weapon update
//!    (vfunc 0x88c = 0xfde6f70) aims at the crosshair while game time - double hero+0x2f80 <= 1.5 s (the last shot,
//!    vfunc 0x818 sets it), with its own pose (Aim_Gun / Aim_Two / Aim_Rifle), then blends out over 0.6 s. In first
//!    person with a gun in B (type not 0 / 5 wire / 6 melee / 7) and 47 controllable (+0x8a1), +0x2f80 = now every
//!    frame; on leaving that state once +0x2f80 = now - 2 (the engine's own blend-out). ini [Menu] FirstPersonAlwaysAim=1.
//! 3. Fibre wire primed (fire held, vfunc 0x8b8 = 0xfde8280): byte hero+0x789 = 1 until released / cancelled. In first
//!    person the eye eases FirstPersonWireBack cm back along the view and FirstPersonWireDrop cm down while it is set
//!    (~120 ms of game time), so the hands and the wire stretched between them come into view. ini [Menu]
//!    FirstPersonWireBack=35, FirstPersonWireDrop=-20 (= 20 cm up; 0 / 0 = off). Chosen from screenshots
//!    (test_fp_wire_view, C1_4): 0 / 0 shows nothing (the primed hands are wide apart above the eye), 40 / 0
//!    looks through the back of his head, 35 / -20 shows both hands low in the corners and the wire between.
//! 4. Drawing in first person (owner 12-09, FIXES: "drawing a weapon is instant; play the full draw then aim"): the engine's
//!    take-the-item action (0x20000, 0xfd9dbf0) moves the arm for 0.2 s with nothing in the hand, puts the gun there at the
//!    hip, and one frame later always-aim (2.) had it up: 70 cm in one frame. Putting it away (action 0x8000, 0.43 s) plays a
//!    clip, but the aim pose fades over 0.6 s on top, so the arm swung through the eye and the gun flashed back into view.
//!    The pose function (vfunc 0x67c = 0xfda27c0) saves the clip's pose (0x550), makes the aim pose and as its last step
//!    blends the two: vfunc 0x554(saved, f64 1 - aim weight), call at 0xfda3468. Slot 0x554 is wrapped (fh_blend): after the
//!    blend the arms are swung down from the shoulders by up to FH_SWING degrees, so the gun comes up from under the
//!    picture in FirstPersonDraw ms and sinks out of it in half that. Bones: skin = [47+0x1f6], count +0, parents +0x14
//!    (0x4c a bone, i16), model space +0x18, relative to the parent +0x1c (0x30 a bone: position, then the images of the
//!    axes 2, 1, 0); 0xfdb4b30(0) makes the first from the second. Model space: y up, -z ahead, -x right.
//!    Blending from the hip instead (first version, 67ad3c1f) took the gun past the eye: 2.6 times its size in the aim pose.
//!    Only the drawn pose changes. The engine's aim timer (+0x414 / +0x41c), its callback (+0x424) and so the moment 47 can
//!    shoot stay as they are (lengthening that timer moved the first shot: Beretta 0.03 s later, MP5 0.10 s earlier).
//!    Pressing fire (latch byte +0x2f7f) finishes the raise in FH_FIRE s; the shot comes 4 frames after the press.
//!    The other caller of 0x554 (0xfdb3900, new clothes: puts a saved pose back, weight 1) is passed through. test_fp_draw.
//!    ini [Menu] FirstPersonDraw=350 (ms, 0 = off, nothing wrapped; feature first_person_draw).
//! Export c47menu_hands: [0] holster arms, [1] put-aways queued, [2] aim frames, [3] aim releases, [4] wire cm now,
//! [5] wire frames, [6] last B type, [7] last A type.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static mut FH_HOLSTER: bool = false;
// Q without the item menu (owner, playtest 010: "the holster hotkey must not open the item scroll bar"): window.rs sets
// FH_DIRECT_REQ, the next frame calls the hero's own Holster - vfunc 0x5c4(item ref) with no item (ref 0xffffffff, which
// the ref lookup FUN_0fe06a10 turns into null), what the menu's InvNothing row reaches through MSG_USEITEM: it queues
// 0x4000 / 0x8000 / 0x100000 (put away R / L, swap) from the hands' item types. ini [Menu] HolsterDirect=1 (default).
pub(crate) static mut FH_DIRECT: bool = true;
pub(crate) static FH_DIRECT_REQ: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(0);
#[no_mangle]
pub static mut c47menu_holster_direct: u32 = 0;                  // tests: direct holsters done
pub(crate) static mut FH_AIM: bool = true;
pub(crate) static mut FH_WIRE_BACK: f32 = 35.0;
pub(crate) static mut FH_WIRE_DROP: f32 = -20.0;
#[no_mangle]
pub static mut c47menu_hands: [f32; 8] = [0.0; 8];

/// ini FirstPersonDraw / 1000: seconds the gun takes from the hip to the aim pose after a draw (0 = at once).
pub(crate) static mut FH_DRAW: f64 = 0.0;
const FH_LOWER: f64 = 0.5;                                        // putting away: this part of FH_DRAW
const FH_FIRE: f64 = 0.05;                                        // fire pressed: a whole raise takes this long (s)
const FH_SWING: f32 = 45.0;                                       // degrees the arms hang below the aim pose at the start
const FH_PIVOT_DROP: f32 = 25.0;                                  // cm under the shoulders: from there a swing down takes the gun away
                                                                  // from the eye; steep views up 1.22 x its size at most (at the shoulders: 1.33 x at +39 deg)
const FK_FN: usize = 0x0fdb_4b30;
const CLAVICLE_L: usize = 7;
const CLAVICLE_R: usize = 14;                                     // its upper arm, forearm and hand are the next three
const VT_BLEND: usize = 0x554;
const BLEND_FN: usize = 0x0fdb_69c0;
const BLEND_CALL: usize = 0x0fda_3468;                            // call [edx+0x554] at the end of the aim pose
/// Tests: [0] raises started, [1] raises cut short by fire, [2] the raise now (0..1), [3] 1 = slot wrapped.
#[no_mangle]
pub static mut c47menu_draw: [f32; 4] = [0.0, 0.0, 1.0, 0.0];
static mut FH_ORIG_BLEND: usize = 0;
static mut FH_FK: usize = 0;
static mut FH_BOTH: bool = false;                                 // the left arm goes with it (two-handed, or a gun in each hand)
static mut FH_LOWERING: bool = false;
static mut FH_ITEM: usize = 0;                                    // the right hand's item last frame (0 = none)
static mut FH_V: f64 = 1.0;                                       // 0 = arms hang down, 1 = aim pose
static mut FH_T: f64 = 0.0;

static mut FH_HERO: usize = 0;
static mut FH_ARM_UNTIL: f64 = -1.0;
static mut FH_AIMING: bool = false;
static mut FH_WIRE: bool = false;
static mut FH_WIRE_CUR: f32 = 0.0;
static mut FH_WIRE_F: f32 = 0.0;                                  // its first ease stage
static mut FH_WIRE_T: u32 = 0;

unsafe fn now_s(nv: &Nav) -> Option<f64> {
    let si = u32at(nv.sysi_var);
    if si == 0 || !ok(si, 0x37d0) { return None; }
    Some(((si + 0x37c5) as *const f64).read_unaligned())
}
unsafe fn vt_call0(h: usize, slot: usize) -> u32 {
    let f: unsafe extern "thiscall" fn(usize) -> u32 = core::mem::transmute(u32at(u32at(h) + slot));
    f(h)
}
/// Actions waiting / running on 47's queue (derived ZRefTab at hero+0x240: count +0x14 minus its free list's).
unsafe fn queued(h: usize) -> usize {
    let l = u32at(h + 0x240);
    if l == 0 || !ok(l, 0x28) { return 0; }
    let fl = u32at(l + 0x24);
    let free = if fl != 0 && ok(fl, 0x18) { u32at(fl + 0x14) } else { 0 };
    u32at(l + 0x14).wrapping_sub(free)
}

/// Game thread, every frame (overlay.rs ov_swap).
pub(crate) unsafe fn fh_frame() {
    if !(FH_HOLSTER || FH_DIRECT || FH_AIM || FH_DRAW > 0.0 || FH_WIRE_BACK > 0.0 || FH_WIRE_DROP != 0.0) { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let h = sus_hero_ptr(nv);
    if h == 0 || !ok(h, 0x3040) || u32at(h) != rl(nv, VT_PLAYER) { FH_HERO = 0; FH_AIMING = false; FH_WIRE = false; return; }
    if h != FH_HERO { FH_HERO = h; FH_ARM_UNTIL = -1.0; FH_AIMING = false; FH_ITEM = usize::MAX; FH_V = 1.0; }
    let now = match now_s(nv) { Some(t) => t, None => return };
    let f = u32at(h + 0x75e);
    let tb = if f & 0x100 != 0 { vt_call0(h, 0x790) } else { 7 };
    let ta = if f & 0x200 != 0 { vt_call0(h, 0x794) } else { 7 };
    c47menu_hands[6] = tb as f32; c47menu_hands[7] = ta as f32;

    // 0. Q: the hero's own Holster, no menu
    let direct = FH_DIRECT_REQ.swap(0, SeqCst) != 0;
    if direct {
        let hol: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(h) + 0x5c4));
        hol(h, 0xffff_ffff);
        c47menu_holster_direct += 1;
    }

    // 1. Holster on a two-handed item
    if FH_HOLSTER {
        if QI_SLOT.load(SeqCst) == QI_HOLSTER + 1 || direct {
            if FH_ARM_UNTIL < now { c47menu_hands[0] += 1.0; }
            FH_ARM_UNTIL = now + 3.0;
        }
        if FH_ARM_UNTIL >= now && f & 0x300 == 0x200 && matches!(ta, 2 | 3 | 8) && queued(h) == 0 {
            let push: unsafe extern "thiscall" fn(usize, u32, u32) = core::mem::transmute(u32at(u32at(h) + 0x5b0));
            push(h, 0x4000, 0);
            FH_ARM_UNTIL = -1.0;
            c47menu_hands[1] += 1.0;
        }
    }

    // 2. Always aim in first person
    let fp = FP_ON.load(SeqCst) == 2;
    let want = FH_AIM && fp && *((h + 0x8a1) as *const u8) != 0 && !matches!(tb, 0 | 5 | 6 | 7) && queued(h) == 0;
    let at = (h + 0x2f80) as *mut f64;
    FH_BOTH = f & 0x200 != 0 || matches!(tb, 2 | 3 | 8);
    fh_draw(h, f, now, fp);
    if want {
        at.write_unaligned(now); FH_AIMING = true; c47menu_hands[2] += 1.0;
    } else if FH_AIMING {
        FH_AIMING = false;
        if at.read_unaligned() > now - 1.5 { at.write_unaligned(now - 2.0); }
        c47menu_hands[3] += 1.0;
    }

    // 3. Fibre wire primed (eye moved in fh_eye, from the camera hook)
    FH_WIRE = fp && *((h + 0x789) as *const u8) != 0;
}

/// 4. How far the gun is raised, for fh_blend (see the top).
unsafe fn fh_draw(h: usize, f: usize, now: f64, fp: bool) {
    let dt = (now - FH_T).max(0.0).min(0.1); FH_T = now;
    let item = if f & 0x100 != 0 { u32at(h + 0x250) } else { 0 };
    let new = item != FH_ITEM && item != 0 && FH_ITEM != usize::MAX;   // (usize::MAX: first frame of a level or load, not a draw)
    FH_ITEM = item;
    if FH_ORIG_BLEND == 0 { return; }
    // Q: 0x8000 = put away, 0x100000 = a rifle goes to the left hand, to be carried. Once the right hand is empty the engine
    // still shows the aim pose for a frame: the arms stay down until it ends.
    FH_LOWERING = fp && (if item != 0 { f & 0x10_8000 != 0 } else { FH_LOWERING && f & 0x20 != 0 });
    if !fp || (item == 0 && !FH_LOWERING) { FH_V = 1.0; }
    else if new { FH_V = 0.0; c47menu_draw[0] += 1.0; }
    else if FH_LOWERING { FH_V = (FH_V - dt / (FH_DRAW * FH_LOWER)).max(0.0); }
    else if *((h + 0x2f7f) as *const u8) != 0 {                        // set by the press, cleared after the release
        if FH_V < 1.0 { c47menu_draw[1] += 1.0; }
        FH_V = (FH_V + dt / FH_FIRE).min(1.0);
    }
    else { FH_V = (FH_V + dt / FH_DRAW).min(1.0); }
    c47menu_draw[2] = FH_V as f32;
}

/// 47's vfunc 0x554: blend the saved pose back in by `back` (1 - aim weight at the aim pose's call), then hang the arms.
unsafe extern "thiscall" fn fh_blend(this: usize, saved: usize, back: f64) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize, f64) -> usize = core::mem::transmute(FH_ORIG_BLEND);
    if this != FH_HERO || back >= 1.0 || (FH_V >= 1.0 && !FH_LOWERING) { return orig(this, saved, back); }
    let r = orig(this, saved, if FH_LOWERING { 0.0 } else { back });   // (put away: the aim pose stays, sinking, to the end)
    let d = (1.0 - FH_V) as f32;
    fh_swing(this, FH_SWING * d * d);
    r
}

/// Swing 47's arms (from the collarbones, rigid, both about a point under the middle of the shoulders) `deg` down.
unsafe fn fh_swing(h: usize, deg: f32) {
    let skin = u32at(h + 0x1f6);
    if deg <= 0.0 || !ok(skin, 0x20) || u32at(skin) < CLAVICLE_R + 4 { return; }
    let fk: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(FH_FK);
    fk(h, 0);
    let (tab, model, local) = (u32at(skin + 0x14), u32at(skin + 0x18) as *const [f32; 12], u32at(skin + 0x1c) as *mut [f32; 12]);
    let (sn, cs) = crate::first_person::sin_cos(deg * core::f32::consts::PI / 180.0);
    let turn = |v: [f32; 3]| [v[0], v[1] * cs + v[2] * sn, v[2] * cs - v[1] * sn];   // ahead (-z) goes down
    let (l, r) = (&*model.add(CLAVICLE_L + 1), &*model.add(CLAVICLE_R + 1));
    let piv = [(l[0] + r[0]) * 0.5, (l[1] + r[1]) * 0.5 - FH_PIVOT_DROP, (l[2] + r[2]) * 0.5];
    for b in [CLAVICLE_R, CLAVICLE_L] {
        if b == CLAVICLE_L && !FH_BOTH { continue; }
        let up = *((tab + b * 0x4c) as *const i16);
        if up < 0 || up as usize >= b { return; }
        let (m, p) = (*model.add(b), *model.add(up as usize));
        // a vector of model space in the parent's axes (rows = the images of the axes 2, 1, 0)
        let into = |v: [f32; 3]| [v[0] * p[9] + v[1] * p[10] + v[2] * p[11], v[0] * p[6] + v[1] * p[7] + v[2] * p[8],
                                  v[0] * p[3] + v[1] * p[4] + v[2] * p[5]];
        let t = turn([m[0] - piv[0], m[1] - piv[1], m[2] - piv[2]]);
        let mut o = [0.0f32; 12];
        o[..3].copy_from_slice(&into([t[0] + piv[0] - p[0], t[1] + piv[1] - p[1], t[2] + piv[2] - p[2]]));
        for k in [3, 6, 9] { o[k..k + 3].copy_from_slice(&into(turn([m[k], m[k + 1], m[k + 2]]))); }
        *local.add(b) = o;
    }
}

/// At start, after the ini is read: wrap the slot (only with FirstPersonDraw on).
pub(crate) unsafe fn fh_draw_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    if FH_DRAW <= 0.0 { return; }
    let rva = |a: usize| a - PREF_BASE + dlc;
    let slot = rva(VT_PLAYER + VT_BLEND);
    let call = core::slice::from_raw_parts(rva(BLEND_CALL) as *const u8, 6);
    if u32at(slot) != rva(BLEND_FN) || call != [0xff, 0x92, 0x54, 0x05, 0, 0] { return; }   // unknown version / someone else's hook
    FH_ORIG_BLEND = rva(BLEND_FN); FH_FK = rva(FK_FN);
    if write(slot as *mut u8, &(fh_blend as usize as u32).to_le_bytes(), vprot, fic) { c47menu_draw[3] = 1.0; } else { FH_ORIG_BLEND = 0; }
}

/// Camera hook (first_person.rs fp_clamp, game thread, first person): ease the eye back / down while the wire is primed.
pub(crate) unsafe fn fh_eye(ebp: usize) {
    if FH_WIRE_BACK <= 0.0 && FH_WIRE_DROP == 0.0 { return; }
    let target = if FH_WIRE { 1.0 } else { 0.0 };
    let t = crate::lean::lean_ms().unwrap_or(0);
    let dt = t.wrapping_sub(FH_WIRE_T) as i32; FH_WIRE_T = t;
    crate::first_person::ease2(&mut *core::ptr::addr_of_mut!(FH_WIRE_F), &mut *core::ptr::addr_of_mut!(FH_WIRE_CUR), target, dt);
    if FH_WIRE_CUR < 0.0002 { c47menu_hands[4] = 0.0; return; }
    let (fx, fz) = (FP_LAST[0], FP_LAST[1]);
    if !(fx * fx + fz * fz > 0.5) { return; }
    let pos = (ebp - 0x68) as *mut f32;
    let back = FH_WIRE_BACK * FH_WIRE_CUR;
    *pos -= fx * back; *pos.add(2) -= fz * back;
    *pos.add(1) -= FH_WIRE_DROP * FH_WIRE_CUR;
    c47menu_hands[4] = back; c47menu_hands[5] += 1.0;
}
