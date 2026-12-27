//! c47menu: the knife stab as a modern melee (owner 12-23: "while the stabbing animation is playing, I can still walk
//! around ... the attack is directed where my mouse is aiming ... start facing one way, turn to keep looking at a guard,
//! and because my cursor is on him, he gets stabbed"). ini [Knife] WalkStab=1, AimStab=1.
//!
//! How C47 stabs (HitmanDlc, decoded 2026-12-23, tasks/notes/knife-aim.md):
//!   - player vfunc 0x8a8 = 0xfde8750 (item): looks for a character in a box in front of 47 (vfunc 0x8c4(&(0,0,-70),
//!     &(30,40,70)) = the nearest one's ref). Found, unaware (victim vfunc 0x2c4) -> the Cut_Throat takedown (handle
//!     +0x2e41, full body, kill sent at once). Otherwise a frame window of 47's "Stabbing" clip (handle +0x2e29, 0..217:
//!     49-72, 75-100, 100-129, 0-27, 27-49, 129-180) plays through vfunc 0x52c(clip, 1, f64 from, f64 to, f64 0, f64 1.0),
//!     which returns the clip's track; 0xfdb2800(frame, 0xfdf2210, item) on that track then calls vfunc 0x8a0
//!     (0xfde83b0) every frame from the window's blade frame (57, 83, 108, 8, 35, 137): it takes 47's hand bone
//!     (+0x73d) world position and asks the scene for a living character there - the hit is decided where the blade IS
//!     at that moment. It clears 47's busy bit 0x8000000 (+0x3034) when it hit or the swing is over. The busy bit,
//!     set by 0x8a8, is what stops his walking (input) meanwhile.
//!   - "Stabbing" animates all 29 bones (full body). C47's Ub_* clips (reloads, Ub_Stab_Injektion) animate only spine,
//!     head and arms and play over the walk. tools/anm_crouch_port.py OWN_UPPER builds "RR_Stab_UB" = Stabbing's own
//!     keys on those 18 bones, in every mission level.
//! Here:
//!   - WalkStab: while 0x8a8 runs, the play wrapper on vfunc 0x52c swaps the Stabbing handle for RR_Stab_UB (same
//!     frame numbers); after 0x8a8 the busy bit is cleared, so his legs keep walking. The hit wrapper on vfunc 0x8a0
//!     sets the bit again around the engine's own hit test (it ends the stab by clearing it), then clears it again.
//!     No second stab until this one is over. The takedown (Cut_Throat) stays full body.
//!   - AimStab: at the start 47 is turned to the camera's heading (c47turn's free-look heading, c47turn_cam[7]), so
//!     the target box looks where the camera does; while the stab plays c47turn turns his body to the camera at once
//!     (HeadFollow waits otherwise), so the blade lands where the camera looks when it lands. At the blade frame, if the
//!     engine's own test (at the upper-body hand) hit nobody, aim_hit stabs the nearest living character on his facing
//!     line within reach (ARM_CM + ReachCm), never through a wall.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_PLAYER: usize = 0x0fec_9eb4;
const SLOT_KNIFE: usize = 0x8a8;
const SLOT_PLAY: usize = 0x52c;
const SLOT_HIT: usize = 0x8a0;
const SLOT_GET: usize = 0x190;             // (&mtx3x3 + 16, &pos + 4)
const SLOT_PLACE: usize = 0x5a0;           // (&mtx3x3 + 16, &pos + 4)
const KNIFE_FN: usize = 0x0fde_8750;
const PLAY_FN: usize = 0x0fdb_81a0;
const HIT_FN: usize = 0x0fde_83b0;
const H_STAB: usize = 0x2e29;              // 47's "Stabbing" clip handle (a handle = the clip record's address, name at +0)
const H_ANCHOR: usize = 0x1001;            // 47's Sneak_Ambient record (crouch.rs find_clip anchor)
const BUSY: u32 = 0x0800_0000;
const FPS: f32 = 25.0;
const UB_NAME: &[u8] = b"RR_Stab_UB\0";

static KA_WALK: AtomicUsize = AtomicUsize::new(0);
static KA_AIM: AtomicUsize = AtomicUsize::new(0);
static mut KA_BASE: usize = 0;
static mut KA_ORIG_KNIFE: usize = 0;
static mut KA_ORIG_PLAY: usize = 0;
static mut KA_ORIG_HIT: usize = 0;
static mut KA_IN: usize = 0;               // the hero inside 0x8a8 (0 = not)
static mut KA_SWAP: bool = false;          // this 0x8a8 played the upper-body clip
static mut KA_WIN: (f64, f64) = (0.0, 0.0);
static mut KA_HERO: usize = 0;             // the hero of the stab that plays now
static mut KA_TURN: usize = 0;             // c47turn's c47turn_cam export
static mut KA_REACH: f32 = 30.0;           // [Knife] ReachCm: the aimed hit reaches ARM_CM + this ahead of him
static mut KA_SNAP_H: Option<f32> = None; // the heading this stab's start turned 47 to (face_camera), None = no turn
static mut KA_TESTS: u32 = 0;              // blade tests so far in this stab (the aimed hit is tried on the first)
const CHEST_CM: f32 = 100.0;               // the wall ray starts this high above his feet
const ARM_CM: f32 = 60.0;                  // ... and must be clear this far plus the extra reach
const SIDE_CM: f32 = 35.0;                 // the aimed hit: no further than this off his facing line
const UP_CM: f32 = 200.0;                  // ... nor this far above / below him (0x190 heights: 47's spot and a guard's
                                           // differ by their own pivots; run 19 refused a guard 60 cm ahead at 80)
const TORSO_CM: f32 = 110.0;               // ... and it lands this high on the target (hit info: a torso hit)
const TLO_MSG: usize = 0x0fdf_34d0;        // a character's message handler (knives.rs knife_hit; test_signatures)
const WALL_MASK: i32 = 5;                  // scene ray mask: the camera's walls ray (2 = bullets' also hits the guard)

/// Tests / c47turn: [0] 1 = an upper-body stab plays (47 may walk; c47turn turns him to the camera at once),
/// [1] its latest end (game time, f32 bits), [2] stabs turned to the camera, [3] upper-body stabs, [4] hit tests during
/// one, [5] blade tests that returned 1 (hit OR the swing is over), [6] second stabs refused, [7] 1 walk | 2 aim | 4 hooks in | 8 no RR_Stab_UB in this level (last stab),
/// [8] the turn at the start (f32 degrees), [9] stabs that ended by the engine (busy bit cleared in its hit test),
/// [16] the last aimed hit's distance ahead (f32 cm), [17] aimed hits sent (aim_hit), [18] blade frames with nobody on
/// the aim line, [19] aimed hits refused by a wall,
/// [20] the stab's start (game time, f32 bits): active only while start <= now < end, since game time restarts on a
/// load / restart (F9 mid-stab would otherwise leave it 'active' for as long as the old mission had run).
/// [21] characters the last aimed check looked at; the one closest to the facing line 0..150 cm ahead: [22] its flat
/// distance, [23] its distance along the line, [24] off it, [25] its height over 47's spot (f32 cm); [26] [27] the aim
/// (x, z) and [28] [29] 47's spot (x, z) of the last aimed check (f32).
/// [10] stab calls (0x8a8 for 47), [11] clip plays inside them, [12] the last clip played inside one (a handle: name at +0),
/// [13] 47's Stabbing handle then, [14] its window from, [15] to (frames).
#[no_mangle]
pub static mut c47menu_knife_aim: [u32; 30] = [0; 30];

unsafe fn addr(a: usize) -> usize { a - PREF_BASE + KA_BASE }
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_knife_aim) as *mut u32).add(i) }
unsafe fn now() -> f32 {
    let nv = match &NAV { Some(n) => n, None => return 0.0 };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37d0) { return 0.0; }
    ((si + 0x37c5) as *const f64).read_unaligned() as f32
}
unsafe fn busy(h: usize) -> bool { ((h + 0x3034) as *const u32).read_unaligned() & BUSY != 0 }
unsafe fn set_busy(h: usize, on: bool) {
    let p = (h + 0x3034) as *mut u32;
    let v = p.read_unaligned();
    p.write_unaligned(if on { v | BUSY } else { v & !BUSY });
}
/// An upper-body stab plays now (also read by c47turn through the export).
unsafe fn active(t: f32) -> bool {
    if *dbg(0) == 0 { return false; }
    if f32::from_bits(*dbg(20)) <= t && t < f32::from_bits(*dbg(1)) { return true; }
    finish();                                                    // over, or game time went back (load / restart)
    false
}
unsafe fn finish() { *dbg(0) = 0; KA_HERO = 0; }

unsafe fn ub_clip(h: usize) -> u32 { crate::crouch::find_clip(u32at(h + H_ANCHOR), UB_NAME) }   // per stab: a new level may reuse h

/// The camera's heading (radians, 47's heading terms: atan2(m[2], m[0]) of his matrix) from c47turn; None without it.
unsafe fn cam_heading() -> Option<f32> {
    if KA_TURN == 0 { KA_TURN = export(module(b"c47turn.asi"), b"c47turn_cam"); }
    if KA_TURN == 0 { return None; }
    let p = KA_TURN as *const u32;
    if p.add(8).read_volatile() == 0 { return None; }            // no free-look camera frame yet
    let d = f32::from_bits(p.add(7).read_volatile());
    if d.is_finite() { Some(d * 0.017_453_292) } else { None }
}

fn sincos(a: f32) -> (f32, f32) {
    let (mut s, mut c) = (0f32, 0f32);
    unsafe {
        core::arch::asm!("fld dword ptr [{a}]", "fsincos", "fstp dword ptr [{c}]", "fstp dword ptr [{s}]",
            a = in(reg) &a, s = in(reg) &mut s, c = in(reg) &mut c, out("st(0)") _, out("st(1)") _, options(nostack));
    }
    (s, c)
}
fn wrap(mut a: f32) -> f32 {
    while a > 3.141_592_7 { a -= 6.283_185_3; }
    while a < -3.141_592_7 { a += 6.283_185_3; }
    a
}

/// 47 turned on the spot to the camera's heading (his own position kept) - the scripts' SetAbsolutePosition call.
unsafe fn face_camera(h: usize) {
    let Some(ch) = cam_heading() else { return };
    let m = (h + 0x8c4) as *const f32;
    let (m0, m2) = (m.read_unaligned(), m.add(2).read_unaligned());
    if !(m0.is_finite() && m2.is_finite()) || m0 * m0 + m2 * m2 < 0.25 { return; }
    let mut cur = 0f32;
    core::arch::asm!("fld dword ptr [{y}]", "fld dword ptr [{x}]", "fpatan", "fstp dword ptr [{r}]",
        y = in(reg) &m2, x = in(reg) &m0, r = in(reg) &mut cur, out("st(0)") _, out("st(1)") _, options(nostack));
    let gap = wrap(ch - cur);
    *dbg(8) = (gap * 57.295_78).to_bits();
    if gap.abs() < 0.035 { return; }                             // within 2 deg
    KA_SNAP_H = Some(ch);
    let mut gm = [0u8; 52]; let mut pos = [0f32; 4];
    let get: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) = core::mem::transmute(u32at(u32at(h) + SLOT_GET));
    get(h, gm.as_mut_ptr(), pos.as_mut_ptr());
    if !pos[..3].iter().all(|v| v.is_finite() && v.abs() < 1.0e7) { return; }
    let (s, c) = sincos(ch);
    let rows = [c, 0.0, s, 0.0, 1.0, 0.0, s, 0.0, -c];           // row 0 (c, 0, s): heading ch, as the tests' place()
    let mut mm = [0u8; 52];
    for (i, v) in rows.iter().enumerate() { mm[4 * i..4 * i + 4].copy_from_slice(&v.to_le_bytes()); }
    let place: unsafe extern "thiscall" fn(usize, *const u8, *const f32) = core::mem::transmute(u32at(u32at(h) + SLOT_PLACE));
    place(h, mm.as_ptr(), pos.as_ptr());
    *dbg(2) += 1;
}

unsafe extern "thiscall" fn ka_knife(this: usize, item: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(KA_ORIG_KNIFE);
    if !ok(this, 0x3040) || u32at(this) != addr(VT_PLAYER) { orig(this, item); return; }
    *dbg(10) += 1;
    let t = now();
    if KA_HERO == this && active(t) { *dbg(6) += 1; return; }    // the last stab still plays (he walks meanwhile)
    if KA_HERO != 0 { finish(); }
    KA_SNAP_H = None;
    if KA_AIM.load(SeqCst) != 0 { face_camera(this); }
    KA_IN = if KA_WALK.load(SeqCst) != 0 { this } else { 0 };
    KA_SWAP = false;
    orig(this, item);
    KA_IN = 0;
    if KA_SWAP {                                                 // (a swing at nobody never sets the busy bit)
        let len = ((KA_WIN.1 - KA_WIN.0) as f32 / FPS).clamp(0.2, 4.0);
        *dbg(1) = (t + len + 0.1).to_bits(); *dbg(20) = t.to_bits();
        *dbg(0) = 1; KA_HERO = this; KA_TESTS = 0;
        *dbg(3) += 1;
        if busy(this) { set_busy(this, false); }                 // his legs keep walking
    }
}

/// vfunc 0x52c(clip, flags, f64 from, f64 to, f64 blend, f64 speed): the stab's window on the upper-body clip.
unsafe extern "thiscall" fn ka_play(this: usize, clip: usize, flags: u32, from: f64, to: f64, blend: f64, speed: f64) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize, u32, f64, f64, f64, f64) -> usize = core::mem::transmute(KA_ORIG_PLAY);
    let mut c = clip;
    if KA_IN != 0 && this == KA_IN { *dbg(11) += 1; *dbg(12) = clip as u32; *dbg(13) = u32at(this + H_STAB) as u32; *dbg(14) = from as u32; *dbg(15) = to as u32; }
    if KA_IN != 0 && this == KA_IN && clip != 0 && clip == u32at(this + H_STAB) {
        let ub = ub_clip(this);
        if ub != 0 { c = ub as usize; KA_SWAP = true; KA_WIN = (from, to); *dbg(7) &= !8; } else { *dbg(7) |= 8; }
    }
    orig(this, c, flags, from, to, blend, speed)
}

/// vfunc 0x8a0 (4 stack args from the track's event call, ret 0x10 - test_signatures; the decompile shows none): the engine's blade test, each frame from the blade frame. It ends the swing by clearing the
/// busy bit: around it the bit is set as the engine left it, then cleared again while the swing goes on.
unsafe extern "thiscall" fn ka_hit(this: usize, a: usize, b: usize, c: usize, d: usize) -> u32 {
    let orig: unsafe extern "thiscall" fn(usize, usize, usize, usize, usize) -> u32 = core::mem::transmute(KA_ORIG_HIT);
    if KA_HERO == 0 || this != KA_HERO || !active(now()) { return orig(this, a, b, c, d); }
    set_busy(this, true);                                        // as the engine left it (a swing at nobody: it clears it, harmless)
    let first = KA_TESTS == 0; KA_TESTS = KA_TESTS.wrapping_add(1);
    let mut r = orig(this, a, b, c, d);
    *dbg(4) += 1;
    if r & 0xff != 0 { *dbg(5) += 1; }
    // the blade frame (the first test; it can't be "swing over" yet, so 1 = the engine hit someone): nobody where the
    // upper-body clip's hand is -> the one on the aim line gets the stab (aim_hit), and 1 ends this swing's tests
    if first && r & 0xff == 0 && aim_hit(this) { r = 1; set_busy(this, false); }
    if busy(this) { set_busy(this, false); } else { *dbg(9) += 1; finish(); }
    r
}

/// The aimed hit. The upper-body clip has no hip lunge, so its hand goes where the full clip's never did (behind him
/// in window 100-129, 33 cm out in 27-49) and the engine's own test (a 5 cm box at the hand) missed a guard under the
/// aim in some windows; moving that box's point (vfunc 0x1d0's output) changed nothing measurable (runs 10-15). So at
/// the blade frame, when the engine hit nobody: the nearest living character on his facing line (the camera's way with
/// AimStab), 10 .. ARM_CM + ReachCm ahead, within SIDE_CM of the line and UP_CM of his height, with no wall between
/// (walls-only scene ray at chest height), gets the engine's knife ProjectileHit with hit info at his torso -
/// badass.rs op 2's block: the stock body-part knife damage (damage.rs: 2-3 stabs), his death, credit and objectives.
unsafe fn aim_hit(h: usize) -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let wref = crate::knives::held_knife_ref(nv, h);
    if wref == 0 { return false; }
    // the aim (what the mouse points at), with AimStab: the heading this stab's start turned him to (face_camera's camera
    // heading) when it turned him - after that turn neither his matrix row (run 21) nor c47turn's camera heading (runs
    // 24-26: the pre-turn body heading + ~180 deg at the blade frame) still gave it; with no turn, the camera's heading
    // now (B2: the camera turned onto the guard after the start). Without AimStab / c47turn: his facing.
    let aim_h = if KA_AIM.load(SeqCst) == 0 { None } else if KA_SNAP_H.is_some() { KA_SNAP_H } else { cam_heading() };
    let (fx, fz) = match aim_h {
        Some(ch) => { let (sn, cs) = sincos(ch); (-cs, -sn) }            // heading terms: row 0 = (cos, 0, sin), facing = -row 0
        _ => {
            let m = (h + 0x8c4) as *const f32;
            let (fx, fz) = (-m.read_unaligned(), -m.add(2).read_unaligned());
            let l = sqrt(fx * fx + fz * fz);
            if !(l > 0.5 && l < 2.0) { return false; }
            (fx / l, fz / l)
        }
    };
    // 47's world feet (+0x8e8, elevator.rs feet): after the start snap (0x5a0) his 0x190 spot was not where he stood
    // (run 22: nobody ahead in B even along the camera; B2, unsnapped, worked)
    let mut gm = [0u8; 52];
    let pos = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
    if !pos.iter().all(|v| v.is_finite() && v.abs() < 1.0e7) { return false; }
    *dbg(26) = fx.to_bits(); *dbg(27) = fz.to_bits(); *dbg(28) = pos[0].to_bits(); *dbg(29) = pos[2].to_bits();
    let reach = ARM_CM + KA_REACH;
    let (mut best, mut bd, mut bp) = (0usize, f32::MAX, [0f32; 3]);
    let (mut seen, mut nd) = (0u32, f32::MAX);
    for &t in crate::checkpoint::chars_list(nv) {
        if *((t + 0x76e) as *const u8) != 0 { continue; }                  // dead
        let mut tq = [0f32; 4];                                           // world spot: vfunc 0x190 (the group's +8 is
        let tget: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) =  // in its parent's space - checkpoint.rs)
            core::mem::transmute(u32at(u32at(t) + SLOT_GET));
        tget(t, gm.as_mut_ptr(), tq.as_mut_ptr());
        let q = [tq[0], tq[1], tq[2]];
        if !q.iter().all(|v| v.is_finite() && v.abs() < 1.0e7) { continue; }
        let (dx, dy, dz) = (q[0] - pos[0], q[1] - pos[1], q[2] - pos[2]);
        let along = dx * fx + dz * fz;
        let side = (dx * fz - dz * fx).abs();
        seen += 1;
        let flat = sqrt(dx * dx + dz * dz);
        if along > 0.0 && along < 150.0 && side < nd { nd = side; *dbg(22) = flat.to_bits(); *dbg(23) = along.to_bits(); *dbg(24) = side.to_bits(); *dbg(25) = dy.to_bits(); }
        if along < 10.0 || along > reach || side > SIDE_CM || dy.abs() > UP_CM { continue; }
        if along < bd { best = t; bd = along; bp = q; }
    }
    *dbg(21) = seen;
    if best == 0 { *dbg(18) += 1; return false; }
    let a = [pos[0], pos[1] + CHEST_CM, pos[2]];
    let b = [bp[0], bp[1] + CHEST_CM, bp[2]];
    if let Some(d) = crate::throw_any::first_hit_mask(nv, a, b, WALL_MASK) { if d < bd - 20.0 { *dbg(19) += 1; return false; } }
    // the hit info the builder reads: direction +0xc, position +0x2c (badass.rs c47menu_badass_test op 2)
    let mut hi = [0u32; 32];
    hi[3] = fx.to_bits(); hi[4] = 0f32.to_bits(); hi[5] = fz.to_bits();
    hi[11] = bp[0].to_bits(); hi[12] = (bp[1] + TORSO_CM).to_bits(); hi[13] = bp[2].to_bits();
    let blk: [u32; 8] = [hi.as_ptr() as u32, 0, crate::suspicion::scene_int(nv, b"HitmanGround\0") as u32, wref as u32, 0, 0, 0, 0];
    let f: unsafe extern "thiscall" fn(usize, u32, *const u32) -> u32 = core::mem::transmute(rl(nv, TLO_MSG));
    f(best, u32at(best + 0x899) as u32, blk.as_ptr());
    *dbg(16) = bd.to_bits();
    *dbg(17) += 1;
    true
}

/// Tests: make `hero` the stab's hero (KA_HERO) - with [0] / [1] / [20] written, the state a load mid-stab leaves
/// (test_knife_aim case D); returns the old one.
#[no_mangle]
pub extern "system" fn c47menu_knife_hero(hero: usize) -> usize { unsafe { let o = KA_HERO; KA_HERO = hero; o } }

/// Tests: set ReachCm now (cm, 0..100); returns the old value.
#[no_mangle]
pub extern "system" fn c47menu_knife_reach(cm: u32) -> u32 { unsafe { let o = KA_REACH as u32; KA_REACH = cm.min(100) as f32; o } }

/// At start (after td_init: its knife wrapper may already sit on the slot - we chain to it).
pub(crate) unsafe fn ka_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let walk = f(b"Knife\0".as_ptr(), b"WalkStab\0".as_ptr(), 1, ini) != 0;
    let aim = f(b"Knife\0".as_ptr(), b"AimStab\0".as_ptr(), 1, ini) != 0;
    KA_WALK.store(walk as usize, SeqCst); KA_AIM.store(aim as usize, SeqCst);
    KA_REACH = f(b"Knife\0".as_ptr(), b"ReachCm\0".as_ptr(), 30, ini).clamp(0, 100) as f32;
    *dbg(7) = walk as u32 | (aim as u32) << 1;
    if !walk && !aim { return; }
    KA_BASE = dlc;
    let (ks, ps, hs) = (addr(VT_PLAYER + SLOT_KNIFE), addr(VT_PLAYER + SLOT_PLAY), addr(VT_PLAYER + SLOT_HIT));
    let kcur = u32at(ks);
    if kcur == 0 || u32at(ps) != addr(PLAY_FN) || u32at(hs) != addr(HIT_FN) { return; }   // unknown version / someone else's hook
    if kcur != addr(KNIFE_FN) && !crate::takedown::td_knife_hooked(kcur) { return; }
    // the engine bytes the wrappers lean on: the blade-test callback jumps through slot 0x8a0, the stab calls 0x52c
    let cb = addr(0x0fdf_2210) as *const u8;
    if *cb != 0x8b || *cb.add(1) != 0x01 || *cb.add(2) != 0xff || *cb.add(3) != 0xa0 { return; }
    KA_ORIG_KNIFE = kcur; KA_ORIG_PLAY = addr(PLAY_FN); KA_ORIG_HIT = addr(HIT_FN);
    if !write(ps as *mut u8, &(ka_play as usize as u32).to_le_bytes(), vprot, fic) { return; }
    write(hs as *mut u8, &(ka_hit as usize as u32).to_le_bytes(), vprot, fic);
    write(ks as *mut u8, &(ka_knife as usize as u32).to_le_bytes(), vprot, fic);
    *dbg(7) |= 4;
}
