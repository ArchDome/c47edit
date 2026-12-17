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

static mut FH_HERO: usize = 0;
static mut FH_ARM_UNTIL: f64 = -1.0;
static mut FH_AIMING: bool = false;
static mut FH_WIRE: bool = false;
static mut FH_WIRE_CUR: f32 = 0.0;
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
    if !(FH_HOLSTER || FH_DIRECT || FH_AIM || FH_WIRE_BACK > 0.0 || FH_WIRE_DROP != 0.0) { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let h = sus_hero_ptr(nv);
    if h == 0 || !ok(h, 0x3040) || u32at(h) != rl(nv, VT_PLAYER) { FH_HERO = 0; FH_AIMING = false; FH_WIRE = false; return; }
    if h != FH_HERO { FH_HERO = h; FH_ARM_UNTIL = -1.0; FH_AIMING = false; }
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

/// Camera hook (first_person.rs fp_clamp, game thread, first person): ease the eye back / down while the wire is primed.
pub(crate) unsafe fn fh_eye(ebp: usize) {
    if FH_WIRE_BACK <= 0.0 && FH_WIRE_DROP == 0.0 { return; }
    let target = if FH_WIRE { 1.0 } else { 0.0 };
    let t = crate::lean::lean_ms().unwrap_or(0);
    let dt = t.wrapping_sub(FH_WIRE_T) as i32; FH_WIRE_T = t;
    let a = if dt <= 0 { 0.0 } else if dt > 200 { 1.0 } else { dt as f32 / (120.0 + dt as f32) };
    FH_WIRE_CUR += (target - FH_WIRE_CUR) * a;
    if FH_WIRE_CUR < 0.002 { FH_WIRE_CUR = 0.0; c47menu_hands[4] = 0.0; return; }
    let (fx, fz) = (FP_LAST[0], FP_LAST[1]);
    if !(fx * fx + fz * fz > 0.5) { return; }
    let pos = (ebp - 0x68) as *mut f32;
    let back = FH_WIRE_BACK * FH_WIRE_CUR;
    *pos -= fx * back; *pos.add(2) -= fz * back;
    *pos.add(1) -= FH_WIRE_DROP * FH_WIRE_CUR;
    c47menu_hands[4] = back; c47menu_hands[5] += 1.0;
}
