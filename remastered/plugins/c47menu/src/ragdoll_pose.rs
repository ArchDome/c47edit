//! c47menu: ragdoll poses in saves (ini [Saves] SavesRagdollPose=1, on by default since saves-solid).
//!
//! A save remembers each dead character's body as the positions of its ragdoll particles; a load re-kills such a
//! character with a ragdoll (BecomeRagDoll, checkpoint.rs step 1) instead of the scripts' Die native - which plays a
//! death animation and never makes a ragdoll (HitmanDlc 0xfe009c0: 0xfe00690 + 0xfe007a0, then +0x76e = 1) - and
//! writes the particles back half a second later (step 2), so the body lies as it fell.
//! Why particles: Hitman 2 bakes a resting ragdoll into the bone records it saves (tasks/notes/re-h2-ragdoll.md);
//! C47 has no such step - its CRagDoll's CalcMats (HitmanDlc 0xfe54ab0) sets every skeleton link from the particles
//! while the particle system is awake, so the particles are the pose.
//!
//! Engine objects (HitmanDlc, re-h2-ragdoll.md section 4, checked at runtime by tools/re/c47_ragdoll_probe.py):
//! track-link vfunc 0x240(name) (thiscall, ret 4; 0xfd63ea0) = the state object of the routine whose name (routine
//! +0x20) is `name` - "RagDoll" -> CRagDoll (0x1c0; +4 routine, +8 the track-link object); NOT vfunc 0x248, which ADDS
//! a routine. CRagDoll+0x14 = the ConstrainedParticleSystem: +4 asleep, +0xf particle array, +0x28 count (16);
//! particle 0x39 bytes: +0x00 previous pos (= pos after each step), +0x0c pos, +0x18 old pos (Verlet: velocity =
//! pos - old), +0x24 force accumulator, +0x30 / +0x34 1.0, +0x38 in-use byte.
//! BecomeRagDoll 0xfe009f0 (thiscall(tlo, float hit[6] = position, push), ret 4): the shot death - death bookkeeping
//! (0xfe00690) unless already dead, adds the routine, sends RagDollHit (-> 0xfe56e30 -> 0xfe58db0: particles from
//! the current skeleton, dead flag +0x76e).
//! CRagDoll +0x43 settled, +0x44 frames left (1000 at the death, -1 = off), +0x1b4 still frames; track-link +0x75e
//! bit 0x2000000 = "ragdoll needs an update" (the hit / drag handlers 0xfe56ee0 set it).
//!
//! Save: every dead character with a ragdoll (a shot body was still not asleep 8 s after the death in the probe,
//! so "at rest" can't be required); the positions as they are.
//! Load: after the ragdoll re-kill + body placement; every saved float finite and the saved centroid within 30 m of
//! the new ragdoll's, the same particle count and in-use pattern - else the body is left as the re-kill made it.
//! Written: previous = pos = old = saved (zero velocity), accumulator 0; then a short settle (30 frames).
//! 1.5 s later the check: a body whose particles went non-finite or more than 3 m away gets the re-kill's pose back.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) const RG_MAGIC: u32 = 0x4752_3734;               // "47RG": tail.spare[3], size in tail.spare[4]
const MAXP: usize = 32;                                     // particles per body (C47 guards: 16)
const PSZ: usize = 0x39;
const NAME: &[u8] = b"RagDoll\0";                    // the routine's name (routine+0x20)
const BECOME_RAGDOLL: usize = 0x0fe0_09f0;
const SETTLE_FRAMES: i32 = 30;
const MAX_OFF: f32 = 3000.0;                                // cm: saved centroid vs the re-kill's ragdoll (a sanity bound: the write puts the saved world positions back; 3 m skipped bodies whose root sat ~2-4 m from their particles)

#[repr(C)]
#[derive(Clone, Copy)]
pub(crate) struct Body { name: [u8; 48], n: u32, used: u32, pos: [[f32; 3]; MAXP] }
#[repr(C)]
pub(crate) struct Poses { pub(crate) n: u32, spare: u32, b: [Body; MAX_DEAD] }
const BODY0: Body = Body { name: [0; 48], n: 0, used: 0, pos: [[0.0; 3]; MAXP] };
pub(crate) static mut RG_SAVE: Poses = Poses { n: 0, spare: 0, b: [BODY0; MAX_DEAD] };
pub(crate) static mut RG_LOAD: Poses = Poses { n: 0, spare: 0, b: [BODY0; MAX_DEAD] };
static mut RG_UNDO: Poses = Poses { n: 0, spare: 0, b: [BODY0; MAX_DEAD] };   // the re-kill's poses we replaced
static mut RG_TLO: [usize; MAX_DEAD] = [0; MAX_DEAD];

pub(crate) static RG_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static RG_PENDING: AtomicUsize = AtomicUsize::new(0);    // a save file's poses are loaded, not yet written
static RG_CHECK_AT: AtomicUsize = AtomicUsize::new(0);              // tick | 1: the check is due (worker posts WM_CK 10)
static RG_DBG: AtomicUsize = AtomicUsize::new(0);                   // captured | written << 8 | skipped << 16 | undone << 24
pub(crate) const WM_CK_RG: usize = 10;

/// Tests: bodies captured at the last save | written at the last load << 8 | skipped << 16 | undone << 24.
#[no_mangle]
pub extern "system" fn c47menu_rg_dbg() -> usize { RG_DBG.load(SeqCst) }
/// Tests: switch the feature (1 on, 0 off) without the ini; returns the old value.
#[no_mangle]
pub extern "system" fn c47menu_rg_set(on: usize) -> usize { RG_ON.swap((on != 0) as usize, SeqCst) }

pub(crate) fn rg_size() -> usize { core::mem::size_of::<Poses>() }

/// The character's particle system, or 0.
unsafe fn cps_of(t: usize) -> usize {
    let rd = ragdoll_of(t);
    if rd == 0 { return 0; }
    let cps = u32at(rd + 0x14);
    if !ok(cps, 0x2c) { return 0; }
    let n = (cps as *const u8).add(0x28).cast::<i32>().read_unaligned();
    if n <= 0 || n as usize > MAXP || !ok(u32at(cps + 0xf), n as usize * PSZ) { return 0; }
    cps
}
/// The character's CRagDoll (a routine lookup by name, no allocation), or 0.
unsafe fn ragdoll_of(t: usize) -> usize {
    let Some(nv) = &NAV else { return 0 };
    if !ok(t, 0x900) || u32at(t) != rl(nv, VT_TLO) { return 0; }   // rg_check runs 1.5 s after RG_TLO was filled: a restart frees them
    let state: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(u32at(u32at(t) + 0x240));
    let rd = state(t, NAME.as_ptr());
    if !ok(rd, 0x1c0) || u32at(rd + 8) != t { return 0; }
    rd
}
unsafe fn read_body(cps: usize, b: &mut Body) {
    let n = u32at(cps + 0x28).min(MAXP); let arr = u32at(cps + 0xf);
    b.n = n as u32; b.used = 0;
    for i in 0..n {
        let p = arr + i * PSZ;
        if *((p + 0x38) as *const u8) != 0 { b.used |= 1 << i; }
        for k in 0..3 { b.pos[i][k] = f32at(p + 0xc + 4 * k); }
    }
}
fn centroid(b: &Body) -> Option<[f32; 3]> {
    let (mut c, mut m) = ([0f32; 3], 0f32);
    for i in 0..(b.n as usize).min(MAXP) {
        if b.used & (1 << i) == 0 { continue; }
        for k in 0..3 { if !b.pos[i][k].is_finite() { return None; } c[k] += b.pos[i][k]; }
        m += 1.0;
    }
    if m == 0.0 { return None; }
    Some([c[0] / m, c[1] / m, c[2] / m])
}
fn far(a: &[f32; 3], b: &[f32; 3], lim: f32) -> bool {
    let (x, y, z) = (a[0] - b[0], a[1] - b[1], a[2] - b[2]); !(x * x + y * y + z * z <= lim * lim)
}

/// Game thread, from sv_save after ck_capture: the resting bodies' particles (by the dead's group names).
pub(crate) unsafe fn rg_capture(nv: &Nav) {
    let s = &mut *core::ptr::addr_of_mut!(RG_SAVE);
    s.n = 0;
    if RG_ON.load(SeqCst) == 0 { return; }
    let list = crate::checkpoint::chars_list(nv);
    for &t in list {
        if s.n as usize >= MAX_DEAD || *((t + 0x76e) as *const u8) == 0 { continue; }
        let nm = group_name(t);
        if !ok(nm, 1) { continue; }
        let cps = cps_of(t);
        if cps == 0 { continue; }                                       // no ragdoll (an animated death)
        let b = &mut s.b[s.n as usize];
        *b = BODY0;
        for i in 0..47 { let c = *((nm + i) as *const u8); b.name[i] = c; if c == 0 { break; } }
        // which character of a shared name (checkpoint.rs ORD_AT: C4_1's 23 "ColumbianSoldier_01")
        if let Some(o) = crate::checkpoint::ordinal(list, t) { crate::checkpoint::ord_set(&mut b.name, o); }
        read_body(cps, b);
        if centroid(b).is_none() { continue; }
        s.n += 1;
    }
    RG_DBG.store(s.n as usize, SeqCst);
}

/// Game thread, checkpoint.rs step 1 (after the body placement): a character whose saved body has a pose dies the
/// shot way (BecomeRagDoll, the hit at the saved centroid, no push). false = not one of them (the caller uses Die).
/// A saved pose for this character: same name and - when both are known - the same ordinal among that name's characters.
fn pose_for(l: &Poses, nm: usize, ord: Option<usize>) -> Option<usize> {
    let n = (l.n as usize).min(MAX_DEAD);
    let named = |i: &usize| unsafe { same_name(nm, &l.b[*i].name) };
    (0..n).filter(named).find(|&i| match (crate::checkpoint::ord_get(&l.b[i].name), ord) { (Some(a), Some(b)) => a == b, _ => true })
}
pub(crate) unsafe fn rg_kill(nv: &Nav, t: usize, ord: Option<usize>) -> bool {
    if RG_PENDING.load(SeqCst) == 0 { return false; }
    let l = &*core::ptr::addr_of!(RG_LOAD);
    let nm = group_name(t);
    let i = match pose_for(l, nm, ord) { Some(i) => i, None => return false };
    let c = match centroid(&l.b[i]) { Some(c) => c, None => return false };
    let hit: [f32; 6] = [c[0], c[1], c[2], 0.0, 0.0, 0.0];
    let become_: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(rl(nv, BECOME_RAGDOLL));
    become_(t, hit.as_ptr());
    true
}

/// Game thread, checkpoint.rs step 2 (after the re-kill and the body placement): write the loaded poses.
pub(crate) unsafe fn rg_restore(nv: &Nav) {
    if RG_PENDING.swap(0, SeqCst) == 0 { return; }
    let l = &*core::ptr::addr_of!(RG_LOAD);
    let u = &mut *core::ptr::addr_of_mut!(RG_UNDO);
    let tl = &mut *core::ptr::addr_of_mut!(RG_TLO);
    u.n = 0;
    let (mut wrote, mut skipped) = (0usize, 0usize);
    let list = crate::checkpoint::chars_list(nv);
    for &t in list {
        if *((t + 0x76e) as *const u8) == 0 { continue; }
        let nm = group_name(t);
        let i = match pose_for(l, nm, crate::checkpoint::ordinal(list, t)) { Some(i) => i, None => continue };
        let sb = &l.b[i];
        let cps = cps_of(t);
        if cps == 0 { skipped += 1; continue; }
        let mut now = BODY0; read_body(cps, &mut now);
        let (cs, cn) = match (centroid(sb), centroid(&now)) { (Some(a), Some(b)) => (a, b), _ => { skipped += 1; continue; } };
        if now.n != sb.n || now.used != sb.used || far(&cs, &cn, MAX_OFF) || u.n as usize >= MAX_DEAD { skipped += 1; continue; }
        now.name = sb.name;
        tl[u.n as usize] = t; u.b[u.n as usize] = now; u.n += 1;
        write_body(cps, sb);
        let rd = ragdoll_of(t);
        *((rd + 0x43) as *mut u8) = 0;
        ((rd + 0x44) as *mut i32).write_unaligned(SETTLE_FRAMES);
        ((rd + 0x1b4) as *mut i32).write_unaligned(0);
        *((cps + 4) as *mut u8) = 0;
        let f = (t + 0x75e) as *mut u32; f.write_unaligned(f.read_unaligned() | 0x200_0000);
        wrote += 1;
    }
    RG_DBG.store((RG_DBG.load(SeqCst) & 0xff) | (wrote & 0xff) << 8 | (skipped & 0xff) << 16, SeqCst);
    if wrote != 0 { if let Some(tk) = TICKS { RG_CHECK_AT.store(tk().wrapping_add(1500) as usize | 1, SeqCst); } }
}
unsafe fn write_body(cps: usize, b: &Body) {
    let arr = u32at(cps + 0xf);
    for i in 0..(b.n as usize).min(MAXP) {
        if b.used & (1 << i) == 0 { continue; }
        let p = arr + i * PSZ;
        for off in [0x00usize, 0x0c, 0x18] { for k in 0..3 { ((p + off + 4 * k) as *mut f32).write_unaligned(b.pos[i][k]); } }
        for k in 0..3 { ((p + 0x24 + 4 * k) as *mut f32).write_unaligned(0.0); }
    }
}

/// checkpoint.rs lay_ragdolls: right after a load's BecomeRagDoll, every particle's velocity to zero (previous = old =
/// pos) - the particles are built from a skeleton whose last animated frame may be elsewhere. Returns the lowest
/// particle's height under `y` in cm (tests: c47menu_rg_still_dbg), or None without a ragdoll.
static RG_STILL_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_rg_still_dbg() -> usize { RG_STILL_DBG.load(SeqCst) }
pub(crate) unsafe fn rg_still(t: usize, y: f32) -> bool {
    let cps = cps_of(t);
    if cps == 0 { return false; }
    let mut b = BODY0;
    read_body(cps, &mut b);
    let mut low = f32::MAX;
    for i in 0..(b.n as usize).min(MAXP) {
        if b.used & (1 << i) == 0 { continue; }
        if !b.pos[i].iter().all(|v| v.is_finite()) { return false; }
        if b.pos[i][1] < low { low = b.pos[i][1]; }
    }
    write_body(cps, &b);
    RG_STILL_DBG.store(((y - low) as i32 as usize & 0xffff) | (RG_STILL_DBG.load(SeqCst) & 0xffff_0000).wrapping_add(1 << 16), SeqCst);
    true
}

/// checkpoint.rs lay_ragdolls: move a load's new ragdoll by `d` (every particle, no velocity). The ragdoll made from
/// the Die pose lies about a body length from the saved body's root (test_saves_dead: 1.9 m in the lobby).
pub(crate) unsafe fn rg_shift(t: usize, d: [f32; 3]) -> bool {
    let cps = cps_of(t);
    if cps == 0 { return false; }
    let mut b = BODY0;
    read_body(cps, &mut b);
    for i in 0..(b.n as usize).min(MAXP) {
        if !b.pos[i].iter().all(|v| v.is_finite()) { return false; }
        for k in 0..3 { b.pos[i][k] += d[k]; }
    }
    write_body(cps, &b);
    *((cps + 4) as *mut u8) = 0;                                 // awake: CalcMats sets the skeleton from the particles
    true
}

/// Worker tick: post the check when due.
pub(crate) unsafe fn rg_tick(t: u32) {
    crate::checkpoint::lay_tick(t);                              // checkpoint.rs: a load's delayed ragdolls
    let at = RG_CHECK_AT.load(SeqCst);
    if at == 0 || t.wrapping_sub(at as u32) >= 0x8000_0000 { return; }
    RG_CHECK_AT.store(0, SeqCst);
    let nv = match &NAV { Some(n) => n, None => return };
    let (post, hw) = match (nv.post, RS_HWND.load(SeqCst)) { (Some(p), h) if h != 0 => (p, h), _ => return };
    post(hw, WM_CK, WM_CK_RG, 0);
}

/// Game thread (WM_CK 10): a restored body that went bad gets the re-kill's pose back.
pub(crate) unsafe fn rg_check() {
    let l = &*core::ptr::addr_of!(RG_LOAD);
    let u = &*core::ptr::addr_of!(RG_UNDO);
    let tl = &*core::ptr::addr_of!(RG_TLO);
    let mut undone = 0usize;
    for j in 0..(u.n as usize).min(MAX_DEAD) {
        let t = tl[j];
        let cps = cps_of(t);
        if cps == 0 { continue; }
        let mut now = BODY0; read_body(cps, &mut now);
        let i = match (0..(l.n as usize).min(MAX_DEAD)).find(|&i| l.b[i].name == u.b[j].name) { Some(i) => i, None => continue };
        let bad = (0..(now.n as usize).min(MAXP)).any(|p| now.used & (1 << p) != 0
            && (now.pos[p].iter().any(|v| !v.is_finite()) || far(&now.pos[p], &l.b[i].pos[p], MAX_OFF)));
        if bad {
            write_body(cps, &u.b[j]);
            let rd = ragdoll_of(t);
            ((rd + 0x44) as *mut i32).write_unaligned(SETTLE_FRAMES);
            *((cps + 4) as *mut u8) = 0;
            undone += 1;
        }
    }
    RG_DBG.store((RG_DBG.load(SeqCst) & 0x00ff_ffff) | (undone & 0xff) << 24, SeqCst);
}
