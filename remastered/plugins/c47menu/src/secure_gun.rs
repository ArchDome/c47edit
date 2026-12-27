//! c47menu: stage 4 of the Blood Money style throwing (feature `throw_any`, ini [Throw] Secure=1; tasks/notes/bm-throw.md
//! 5 "Secure the gun"): an idle guard who sees a loose gun (thrown, dropped by 47, a dead or disarmed guard's) walks to it,
//! picks it up, carries it to a storage spot and puts it down there.
//!
//! Blood Money's own rule is in its mission scripts (not decoded), and C47 has no ZWeaponStorage, so this is C47's own
//! simple rule, split like disarm.rs: the plugin decides and does the item work, Guard.sdl (tools/rr_secure.py) walks.
//!   - Every SCAN_MS the plugin lists the level's loose guns (VT_ITEM wrappers under a level group whose weapon group has
//!     a gun type 1..4 at +0xd9). The guns lying there when the level (or a load) started are IGNORED, like guns he
//!     already secured; an ignored gun that 47 picks up or that moves 1 m is forgotten, so it counts when it lies still
//!     again. A gun must lie still for REST scans, and must not belong to disarm.rs (da_owns: its owner fetches it).
//!   - One offer at a time: the nearest living character within SeeCm (same floor, scene ray clear)
//!     gets the engine's Msg_Sound with sound type 25 at the gun's spot (disarm.rs tell). Guard.sdl accepts when he is idle
//!     (iStatus 0) and answers with scene int RR_SecAck = his ref; anybody else stays silent and is skipped for
//!     CoolS seconds. One guard per gun, one gun per guard.
//!   - RR_SecPickReq (his ref, he stands crouched at the gun): if the gun still lies where it was and he is within PickupCm,
//!     its rigid body goes and it is re-parented under his group (disarm.rs pickup: group vfunc 0x43c) - out of the
//!     level, so 47's pickup cannot take it, and saves.rs does not list it. He gets sound type 26 (carry on), else 27.
//!   - RR_SecPutReq (he stands crouched at the storage spot): the gun goes back to the level group at his feet with the
//!     drop sequence (lState 7, 0x4c4, set transform 0x160, 0x120, rigid body events - disarm.rs drop_gun / drop_spot) and
//!     joins the ignored list. A carry that lasts more than CarryS seconds, or whose guard died, is put down where he is.
//! Known limits: a gun still in a guard's arms when a save is loaded is gone (carried guns are not level items; the
//! carry is ~10-20 s); storage spots are a list per level in rr_secure.py, else the guard's own post.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const RESOLVE: usize = 0x0fdf_3380;
const SND_NAME: usize = 0x0fef_2d90;
const VT_ITEM_L: usize = 0x0fec_78fc;
const VT_WEAPON_GROUP: usize = 0x0fec_827c;
const T_OFFER: u32 = 25;
const T_GO: u32 = 26;
const T_NO: u32 = 27;
const NIGN: usize = 96;
const NREC: usize = 4;

static mut SG_ON: bool = false;
static mut SG_SEE: f32 = 800.0;
static mut SG_PICKUP: f32 = 200.0;
static mut SG_SCAN: f32 = 0.5;
static mut SG_REST: u32 = 2;
static mut SG_COOL: f32 = 20.0;
static mut SG_CARRY: f32 = 60.0;
static mut SG_ACK: f32 = 1.5;
static mut SG_WALK: f32 = 45.0;
static mut SG_HERO: usize = 0;
static mut SG_T0: f32 = 0.0;
static mut SG_NEXT: f32 = 0.0;

#[derive(Clone, Copy)]
struct Ign { w: usize, p: [f32; 3] }
static mut IGN: [Ign; NIGN] = [Ign { w: 0, p: [0.0; 3] }; NIGN];
#[derive(Clone, Copy)]
struct Seen { w: usize, p: [f32; 3], n: u32 }
static mut SEEN: [Seen; NIGN] = [Seen { w: 0, p: [0.0; 3], n: 0 }; NIGN];
#[derive(Clone, Copy)]
struct Cool { t: usize, until: f32 }
static mut COOL: [Cool; 16] = [Cool { t: 0, until: 0.0 }; 16];
/// state: 0 free, 1 offered (waiting for his ack), 2 walking to the gun, 3 carrying
#[derive(Clone, Copy)]
struct Rec { st: u32, t: usize, iref: usize, w: usize, par: usize, spot: [f32; 3], at: f32 }
const R0: Rec = Rec { st: 0, t: 0, iref: 0, w: 0, par: 0, spot: [0.0; 3], at: 0.0 };
static mut RECS: [Rec; NREC] = [R0; NREC];

/// Tests: [0] installed, [1] offers, [2] acks, [3] pickups, [4] put down, [5] pickups refused, [6] last gun wrapper,
/// [7] last guard, [8] last gun's parent while carried, [9] carries timed out / guard died, [10] ignored guns now,
/// [11] loose new guns seen at rest (last scan), [12] offers nobody answered, [13] last put-down x, [14] y, [15] z (f32 bits)
#[no_mangle]
pub static mut c47menu_secure: [u32; 24] = [0; 24];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_secure) as *mut u32).add(i) }

/// disarm.rs / throw_any.rs: the engine's resolve, scene ints, a character's state (own copies: those are private).
unsafe fn obj_of_ref(nv: &Nav, r: usize) -> usize {
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    f(r)
}
unsafe fn set_scene_int(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}
unsafe fn alive(nv: &Nav, t: usize) -> bool {
    ok(t, 0xa48) && u32at(t) == rl(nv, VT_TLO) && *((t + 0x76e) as *const u8) != 1 && u32at(t + 0xa43) != 0   // ok() first: kept pointers
}
unsafe fn tlo_of_ref(nv: &Nav, r: i32) -> usize {
    let o = obj_of_ref(nv, r as u32 as usize);
    if o == 0 || !ok(o, 0x48) { return 0; }
    if alive(nv, o) { return o; }
    let mut hit = 0;
    for_objects(nv, &mut |t| { if hit == 0 && alive(nv, t) && u32at(t + 0x44) == o { hit = t; } });
    hit
}
unsafe fn root(t: usize) -> [f32; 3] {
    crate::sedative::world_spot(t).unwrap_or([0.0; 3])   // world spot (vfunc 0x190): his group's +8 is parent-space (C1_4's CenterRoom men, ~22 m off; Antigravity 12-25)
}
unsafe fn item_pos(item: usize) -> [f32; 3] {
    let mut m = [0f32; 16]; let mut p = [0f32; 4];
    let f: unsafe extern "thiscall" fn(usize, *mut f32, *mut f32) = core::mem::transmute(u32at(u32at(item) + 0x190));
    f(item, m.as_mut_ptr(), p.as_mut_ptr());
    [p[0], p[1], p[2]]
}
fn d3(a: &[f32; 3], b: &[f32; 3]) -> f32 { let (x, y, z) = (a[0] - b[0], a[1] - b[1], a[2] - b[2]); sqrt(x * x + y * y + z * z) }
fn d2(a: &[f32; 3], b: &[f32; 3]) -> f32 { let (x, z) = (a[0] - b[0], a[2] - b[2]); sqrt(x * x + z * z) }

/// A level group = not ROOT, not 47's, not a character's (saves.rs level_parent).
unsafe fn level_par(nv: &Nav, par: usize, hero_grp: usize) -> bool {
    if !ok(par, 0x38) || par == hero_grp { return false; }
    let np = u32at(par + 0x34);
    if !ok(np, 5) { return false; }
    let nm = core::slice::from_raw_parts(np as *const u8, 5);
    if nm == b"ROOT\0" || nm == b"Hero\0" { return false; }
    let vt = rl(nv, VT_TLO); let mut ch = false;
    for_objects(nv, &mut |t| { if !ch && u32at(t) == vt && ok(t, 0x48) && u32at(t + 0x44) == par { ch = true; } });
    !ch
}
unsafe fn is_gun(nv: &Nav, w: usize) -> bool {
    let g = obj_of_ref(nv, u32at(w + 0xb9));
    ok(g, 0xe0) && u32at(g) == rl(nv, VT_WEAPON_GROUP) && (1..=4).contains(&(u32at(g + 0xd9) & 0xff))
}
/// The level's loose guns (not hidden): (wrapper, position).
unsafe fn loose_guns(nv: &Nav, hg: usize, out: &mut [(usize, usize, [f32; 3]); NIGN]) -> usize {
    let vt = rl(nv, VT_ITEM_L);
    let mut cand = [0usize; NIGN]; let mut nc = 0;
    for_objects(nv, &mut |w| { if nc < NIGN && u32at(w) == vt && ok(w, 0xe0) { cand[nc] = w; nc += 1; } });
    let mut n = 0;
    for &w in cand[..nc].iter() {
        let par = u32at(w + 0x44);
        if u32at(w + 0x3c) & 0x400 != 0 || !is_gun(nv, w) || !level_par(nv, par, hg) { continue; }
        out[n] = (w, par, item_pos(w)); n += 1;
    }
    n
}

unsafe fn tell(nv: &Nav, t: usize, ty: u32, spot: [f32; 3]) {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return; }
    let brain = u32at(t + 0xa43);
    if brain == 0 { return; }
    let r = root(t);
    let ev: [u32; 8] = [spot[0].to_bits(), spot[1].to_bits(), spot[2].to_bits(), ty, (d2(&r, &spot) * 0.01).to_bits(), 0, 0, 0];
    let post: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    post(mgr, brain, rl(nv, SND_NAME), ev.as_ptr());
}

/// Scene ray from `a` to `b` clear? (throw_any.rs first_hit: None = clear.)
unsafe fn clear(nv: &Nav, a: [f32; 3], b: [f32; 3]) -> bool {
    match crate::throw_any::first_hit(nv, a, b) { None => true, Some(d) => d + 40.0 >= d3(&a, &b) }
}

unsafe fn ign_has(w: usize) -> bool { (0..NIGN).any(|i| IGN[i].w == w) }
unsafe fn ign_add(w: usize, p: [f32; 3]) {
    if ign_has(w) { return; }
    if let Some(i) = (0..NIGN).find(|&i| IGN[i].w == 0) { IGN[i] = Ign { w, p }; }
}
unsafe fn cooling(t: usize, now: f32) -> bool { (0..16).any(|i| COOL[i].t == t && now < COOL[i].until) }
unsafe fn cool(t: usize, now: f32) {
    let i = (0..16).find(|&i| COOL[i].t == t || COOL[i].t == 0 || now >= COOL[i].until).unwrap_or(0);
    COOL[i] = Cool { t, until: now + SG_COOL };
}

unsafe fn rm_rigid(item: usize) {
    let rm: unsafe extern "thiscall" fn(usize, *const u8) = core::mem::transmute(u32at(u32at(item) + 0x284));
    rm(item, b"QRigidBody\0".as_ptr());
}
/// Under his group, out of the level (disarm.rs pickup).
unsafe fn carry(t: usize, item: usize) {
    rm_rigid(item);
    let grp = u32at(t + 0x44);
    if ok(grp, 4) && ok(u32at(grp), 0x440) {
        let rp: unsafe extern "thiscall" fn(usize, usize, usize, usize) = core::mem::transmute(u32at(u32at(grp) + 0x43c));
        rp(grp, item, 0, 0);
    }
    carry_pose(item);
}
/// Its local transform is still the old world spot (far from him): hold it at his chest (item +8 = local position, as saves.rs reads it).
unsafe fn carry_pose(item: usize) {
    if !ok(item, 0x20) { return; }
    *((item + 8) as *mut f32) = 0.0; *((item + 0xc) as *mut f32) = 100.0; *((item + 0x10) as *mut f32) = 30.0;
}
/// Back into the level at `at` with the drop sequence (disarm.rs drop_gun after its detach, drop_spot.rs).
unsafe fn put_down(nv: &Nav, item: usize, par: usize, at: [f32; 3]) {
    if ok(par, 4) && ok(u32at(par), 0x440) {
        let rp: unsafe extern "thiscall" fn(usize, usize, usize, usize) = core::mem::transmute(u32at(u32at(par) + 0x43c));
        rp(par, item, 0, 0);
    }
    let vt = u32at(item);
    let iv = |o: usize| u32at(vt + o);
    let st: unsafe extern "thiscall" fn(usize, i32, usize) -> u32 = core::mem::transmute(iv(0x4a8));
    st(item, 7, 0);
    let own: unsafe extern "thiscall" fn(usize, usize, usize, u32) -> i32 = core::mem::transmute(iv(0x4c4));
    own(item, 0, 0, 1);
    let mtx: [f32; 9] = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0];
    let pos: [f32; 3] = [at[0], at[1] + 5.0, at[2]];                 // drop_spot.rs DS_LIFT: a rigid body woken in the floor falls through it
    let set: unsafe extern "thiscall" fn(usize, *const f32, *const f32) = core::mem::transmute(iv(0x160));
    set(item, mtx.as_ptr(), pos.as_ptr());
    // the local position (item +8, under its level group: world = group + local, saves.rs witems) - 0x160 alone left the
    // carry pose's local numbers, which put it at the group's origin + (0, 100, 30)
    if ok(par, 0x14) { for k in 0..3 { *((item + 8 + 4 * k) as *mut f32) = pos[k] - f32at(par + 8 + 4 * k); } }
    let upd: unsafe extern "thiscall" fn(usize) = core::mem::transmute(iv(0x120));
    upd(item);
    // no rigid body: on a slope a woken one rolled the gun 5 m away from the storage spot (test_throw_secure). A level-placed
    // item has none until something drops it, so it lies where it is put (and 47's pickup works as for any placed item).
    ign_add(item, at);
    *dbg(4) += 1;
    for k in 0..3 { *dbg(13 + k) = at[k].to_bits(); }
}

unsafe fn finish(nv: &Nav, i: usize, at: [f32; 3]) {
    let r = RECS[i];
    if r.st == 3 && ok(r.w, 0xe0) && obj_of_ref(nv, u32at(r.w - 4)) == r.w { put_down(nv, r.w, r.par, at); }
    RECS[i] = R0;
}

/// Game thread, every frame (overlay.rs ov_swap).
pub(crate) unsafe fn sg_frame() {
    if !SG_ON { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let h = hero(nv);
    if h == 0 { return; }
    let now = sus_now(nv);
    if h != SG_HERO {                                                 // new level / load: what lies here is not loose
        SG_HERO = h; SG_T0 = now; SG_NEXT = now + 1.0;
        IGN = [Ign { w: 0, p: [0.0; 3] }; NIGN]; SEEN = [Seen { w: 0, p: [0.0; 3], n: 0 }; NIGN]; RECS = [R0; NREC];
        let mut all = [(0usize, 0usize, [0f32; 3]); NIGN];
        let n = loose_guns(nv, u32at(h + 0x44), &mut all);
        for k in 0..n { ign_add(all[k].0, all[k].2); }
        *dbg(10) = n as u32;
        return;
    }
    // answers from the scripts
    let ack = scene_int(nv, b"RR_SecAck\0");
    if ack != 0 {
        set_scene_int(nv, b"RR_SecAck\0", 0);
        let t = tlo_of_ref(nv, ack);
        if let Some(i) = (0..NREC).find(|&i| RECS[i].st == 1 && RECS[i].t == t) { RECS[i].st = 2; RECS[i].at = now; *dbg(2) += 1; }
    }
    let pk = scene_int(nv, b"RR_SecPickReq\0");
    if pk != 0 {
        set_scene_int(nv, b"RR_SecPickReq\0", 0);
        let t = tlo_of_ref(nv, pk);
        if t != 0 { if let Some(i) = (0..NREC).find(|&i| RECS[i].st == 2 && RECS[i].t == t) {
            let r = RECS[i];
            let here = ok(r.w, 0xe0) && obj_of_ref(nv, u32at(r.w - 4)) == r.w && u32at(r.w + 0x44) == r.par;
            if here && d2(&item_pos(r.w), &root(t)) <= SG_PICKUP {
                carry(t, r.w);
                RECS[i].st = 3; RECS[i].at = now;
                *dbg(3) += 1; *dbg(8) = u32at(r.w + 0x44) as u32;
                tell(nv, t, T_GO, root(t));
            } else {
                *dbg(5) += 1; tell(nv, t, T_NO, root(t)); RECS[i] = R0;
            }
        } }
    }
    let pt = scene_int(nv, b"RR_SecPutReq\0");
    if pt != 0 {
        set_scene_int(nv, b"RR_SecPutReq\0", 0);
        let t = tlo_of_ref(nv, pt);
        if t != 0 { if let Some(i) = (0..NREC).find(|&i| RECS[i].st == 3 && RECS[i].t == t) {
            let g = root(t);
            finish(nv, i, [g[0] + 60.0, g[1], g[2]]);
        } }
    }
    for i in 0..NREC {
        let r = RECS[i];
        if r.st == 0 { continue; }
        if r.st == 1 && now > r.at + SG_ACK { *dbg(12) += 1; cool(r.t, now); RECS[i] = R0; continue; }
        if r.st == 2 && (now > r.at + SG_WALK || !alive(nv, r.t) || !ok(r.w, 0xe0)) { RECS[i] = R0; continue; }
        if r.st == 3 && ok(r.w, 0xe0) && u32at(r.w + 0x44) == u32at(h + 0x44) {    // 47 took it from him: it is his now
            *dbg(9) += 1; RECS[i] = R0; continue;
        }
        // (both looked at again every frame: a restart can free guard and gun with 47 back at the same address)
        if r.st == 3 && alive(nv, r.t) && ok(r.w, 0xe0) && obj_of_ref(nv, u32at(r.w - 4)) == r.w
            && u32at(r.w + 0x44) == u32at(r.t + 0x44) { carry_pose(r.w); }
        if r.st == 3 && (now > r.at + SG_CARRY || !alive(nv, r.t)) {
            *dbg(9) += 1;
            // his vtable too, not only ok(): root() calls vfunc 0x190, and a restart's freed guard may be another
            // object (or junk) at that address by now (Antigravity 12-25 review of a3-agfix)
            let at = if ok(r.t, 0xa48) && u32at(r.t) == rl(nv, VT_TLO) { root(r.t) } else { r.spot };
            finish(nv, i, [at[0] + 60.0, at[1], at[2]]);
        }
    }
    if now < SG_NEXT { return; }
    SG_NEXT = now + SG_SCAN;
    // forget ignored guns that were picked up or moved a metre
    let mut all = [(0usize, 0usize, [0f32; 3]); NIGN];
    let n = loose_guns(nv, u32at(h + 0x44), &mut all);
    for k in 0..NIGN {
        let e = IGN[k];
        if e.w == 0 { continue; }
        match (0..n).find(|&j| all[j].0 == e.w) { Some(j) if d3(&all[j].2, &e.p) < 100.0 => {}, _ => IGN[k].w = 0 }
    }
    // loose new guns at rest
    let mut seen2 = [Seen { w: 0, p: [0.0; 3], n: 0 }; NIGN];
    let mut cand = None; let mut resting = 0u32; *dbg(22) = 0;
    for j in 0..n {
        let (w, par, p) = all[j];
        if ign_has(w) { continue; }
        let prev = (0..NIGN).find(|&k| SEEN[k].w == w).map(|k| SEEN[k]);
        if let Some(s) = prev { *dbg(23) = (d3(&s.p, &p) * 10.0) as u32; }
        *dbg(22) += 1;
        let cnt = match prev { Some(s) if d3(&s.p, &p) < 8.0 => s.n + 1, _ => 0 };
        seen2[j] = Seen { w, p, n: cnt };
        if cnt >= SG_REST {
            resting += 1;
            let busy = RECS.iter().any(|r| r.st != 0 && r.w == w);
            if cand.is_none() && !busy && !da_owns(w) { cand = Some((w, par, p)); }
        }
    }
    SEEN = seen2;
    *dbg(11) = resting;
    if let Some((w, par, p)) = cand {
        *dbg(16) = w as u32; for k in 0..3 { *dbg(17 + k) = p[k].to_bits(); }
        if RECS.iter().any(|r| r.st == 1) { return; }                 // one offer at a time (the ack is a scene int)
        let slot = match (0..NREC).find(|&i| RECS[i].st == 0) { Some(i) => i, None => return };
        let mut best: Option<(f32, usize)> = None;
        for_objects(nv, &mut |t| {
            if t == h || !alive(nv, t) || cooling(t, now) { return; }       // the script decides who answers (a holstered guard's +0x7d2 is 0)
            if RECS.iter().any(|r| r.st != 0 && r.t == t) { return; }
            let g = root(t);
            let d = d2(&g, &p);
            if d > SG_SEE || (g[1] - p[1]).abs() > 250.0 { *dbg(20) += 1; return; }
            // right next to it needs no look; else a clear scene ray from his head or chest to the gun
            if d > 250.0 && !clear(nv, [g[0], g[1] + 150.0, g[2]], [p[0], p[1] + 50.0, p[2]]) && !clear(nv, [g[0], g[1] + 100.0, g[2]], [p[0], p[1] + 50.0, p[2]]) { *dbg(21) += 1; return; }
            if best.map_or(true, |b| d < b.0) { best = Some((d, t)); }
        });
        if let Some((_, t)) = best {
            tell(nv, t, T_OFFER, p);
            RECS[slot] = Rec { st: 1, t, iref: u32at(t + 0x44), w, par, spot: p, at: now };
            *dbg(1) += 1; *dbg(6) = w as u32; *dbg(7) = t as u32;
        }
    }
}

/// Test export: the last secured gun's parent; its world position into `out` (3 f32).
#[no_mangle]
pub extern "system" fn c47menu_secure_item(out: *mut f32) -> usize {
    unsafe {
        let w = *dbg(6) as usize;
        if !ok(w, 0xe0) { return 0; }
        if !out.is_null() { let p = item_pos(w); for k in 0..3 { *out.add(k) = p[k]; } }
        u32at(w + 0x44)
    }
}

pub(crate) unsafe fn sg_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let g = |key: &[u8], d: i32| f(b"Throw\0".as_ptr(), key.as_ptr(), d, ini);
    if g(b"Enabled\0", 0) == 0 || g(b"Secure\0", 1) == 0 { return; }
    SG_SEE = g(b"SeeCm\0", 800).clamp(100, 3000) as f32;
    SG_PICKUP = g(b"SecPickupCm\0", 200).clamp(50, 1000) as f32;
    SG_CARRY = g(b"CarryS\0", 60).clamp(10, 600) as f32;
    SG_COOL = g(b"SecCoolS\0", 20).clamp(1, 300) as f32;
    SG_WALK = g(b"SecWalkS\0", 45).clamp(5, 300) as f32;
    SG_ON = true;
    *dbg(0) = 1;
}
