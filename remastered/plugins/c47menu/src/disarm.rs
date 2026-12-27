//! c47menu: disarm by shooting, stage 1 (feature `disarm`, ini [Disarm] Enabled=1, default off; tasks/notes/disarm-pickup.md).
//!
//! The decision is in the scripts (tools/rr_disarm.py): an armed character hit in his gun arm (being.sdl iLastHitLink 4)
//! sets scene int RR_DisarmReq = his ref and waits. This module, on the game thread (overlay.rs ov_swap, da_frame):
//!   - writes scene ints RR_DisarmOn = [Disarm] Chance (percent; the scripts' switch), RR_DisarmLeftArm;
//!   - RR_DisarmReq: takes the gun out of his hand the way a dead guard's gun falls (HitmanDlc TLO frame update
//!     0x0fdf6550): TLO vfunc 0x7ac() (detach: item 0x4c4(0,0,1), hand cleared 0x7c4(0), re-parented to the level,
//!     world transform set), item vfunc 0x4a8(7, 0) (lState 7), 0x4c4(0, 0, 1), 0x120(), and the item's
//!     ZGEOM_QRigidBody (item vfunc 0x248(name, 1)) gets events 1, 2 and "Activate" (rb vfunc 0xc(a, b, c)) so it falls.
//!     Then TLO +0x7d2 (the item ref in his hand) and +0x7da (drawn) = 0. A moment later (it has landed) he gets the
//!     script event Msg_Sound type 22 with the gun's spot, re-sent every ResendMs until he asks for it (a state change
//!     can swallow one); type 23 = there was no gun in his hand.
//!   - RR_PickupReq: if that item still lies where it fell (same level parent) within PickupCm of him: +0x7d2 = its ref
//!     and its lState back to what it was in his hand; his script's drawWeapon -> PullWeapon then takes PullWeapon's
//!     "he has an item" branch (re-parent to him, vfunc 0x7c4 into the hand) - the SAME gun, no new one. Answer 24.
//!     Gone (47 took it, or it lies more than DeepCm under his feet: it fell into the water or off a ledge) -> 23; too far
//!     -> 22 with the spot again.
//! One request per frame per scene int (scripts are global); a request lost to a second guard in the same frame times
//! out in his script and he keeps his gun (nothing was dropped). Records are forgotten when 47 changes (a load / new
//! level) - stage 1 does not save disarm state (saves lane 2 is told; tasks/notes/disarm-pickup.md risks).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const RESOLVE: usize = 0x0fdf_3380;                         // ref -> object (fastcall, ecx = ref)
const SND_NAME: usize = 0x0fef_2d90;                        // "Msg_Sound" (the engine's own string)
const TLO_MSG: usize = 0x0fdf_34d0;                         // the TLO's message handler: thiscall(tlo, id, block), ret 8
const T_SPOT: u32 = 22;
const RB_BITS: u32 = 0x8000 | 0x10 | 0x8;                     // item +0x3c bits the QRigidBody owns
const T_NONE: u32 = 23;
const T_BACK: u32 = 24;
const N: usize = 8;

pub(crate) static DM_ON: AtomicUsize = AtomicUsize::new(0);
static mut DM_CHANCE: i32 = 100;
static mut DM_LEFT: i32 = 0;
static mut DM_PICKUP_CM: f32 = 250.0;
static mut DM_DEEP_CM: f32 = 250.0;                       // [Disarm] DeepCm: a gun this far under his feet is gone (Q48)
static mut DM_LAND_S: f32 = 1.0;
static mut DM_RESEND_S: f32 = 0.7;
static mut DM_HERO: usize = 0;
static mut DM_SCENE_AT: f32 = -100.0;
static DM_TEST_LINK: AtomicUsize = AtomicUsize::new(0);
static mut DM_TEST_CLEAR_AT: f32 = -1.0;

#[derive(Clone, Copy)]
struct Rec {
    tlo: usize, iref: usize, item: usize, parent: usize, state0: u32, flags0: u32,
    drop_at: f32, next_send: f32, asked: bool,
}
const R0: Rec = Rec { tlo: 0, iref: 0, item: 0, parent: 0, state0: 0, flags0: 0, drop_at: 0.0, next_send: 0.0, asked: false };
static mut RECS: [Rec; N] = [R0; N];

/// Tests: [0] installed, [1] drop requests, [2] drops done, [3] requests with no gun in hand, [4] spot messages sent,
/// [5] pickup requests, [6] re-armed, [7] pickups refused: gone, [8] refused: too far, [9] last dropped item object,
/// [10] last item ref, [11] last item lState before the drop, [12] last spot x (f32 bits), [13] y, [14] z,
/// [15] last item vtable, [16] last disarmed TLO, [17] last pickup distance cm, [18] item parent after the drop,
/// [19] test hits sent, [20] drops not done: the record table was full (N living disarmed guards)
#[no_mangle]
pub static mut c47menu_disarm: [u32; 21] = [0; 21];
const DBG_FULL: usize = 20;
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_disarm) as *mut u32).add(i) }

// Skeletons that can't pick their gun up: 47's floor pick-up is copied onto every humanoid NPC skeleton as
// "RR_PickUp_Gun" (tools/rr_pickup_anim.py, build time). A character whose animation set has no such clip (the dog,
// the jaguar, C4_2's 23-bone jungle body, C0_1's dummies; or a level built without the clips) is not disarmed: the
// gun stays in his hand and his script gets Msg_Sound type 25 (rr_disarm.py: back to Attacked, still drawn).
// Lookup: character vfunc 0x690(name) -> clip handle, 0 = not in his sets (HitmanDlc 0x0fda5e60, ret 4: the same
// function on 47 and on NPCs; crouch.rs uses it for 47).
const T_REFUSED: u32 = 25;
const PICKUP_CLIP: &[u8] = b"RR_PickUp_Gun\0";
static DM_TEST_NOCLIP: AtomicUsize = AtomicUsize::new(0);
/// Tests: [0] refusals (no clip), [1] last refused TLO, [2] last clip handle found, [3] clip checks
#[no_mangle]
pub static mut c47menu_disarm_skel: [u32; 4] = [0; 4];
unsafe fn sk(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_disarm_skel) as *mut u32).add(i) }
unsafe fn has_pickup_clip(t: usize) -> bool {
    *sk(3) += 1;
    let mode = DM_TEST_NOCLIP.load(SeqCst);
    if mode == 2 { return true; }                                      // test --before: the old crouch, no check
    let name: &[u8] = if mode == 1 { b"RR_NoSuchClip\0" } else { PICKUP_CLIP };
    if !ok(u32at(t), 0x694) { return false; }
    let find: unsafe extern "thiscall" fn(usize, *const u8) -> u32 = core::mem::transmute(u32at(u32at(t) + 0x690));
    let h = find(t, name.as_ptr());
    *sk(2) = h;
    h != 0
}
unsafe fn refuse(nv: &Nav, t: usize) {
    *sk(0) += 1; *sk(1) = t as u32;
    tell(nv, t, T_REFUSED, root(t));
}
/// Tests: shots fired with one gun object. shot.rs's shot hook (HitmanDlc 0xfdb07fc, ebx = the Item that fires, for
/// every character) counts a shot of item DA_WATCH into DA_WATCH_SHOTS.
pub(crate) static DA_WATCH: AtomicUsize = AtomicUsize::new(0);
pub(crate) static DA_WATCH_SHOTS: AtomicUsize = AtomicUsize::new(0);
/// Test export: watch gun object `item` (0 = none); returns the shots counted for the previous one.
#[no_mangle]
pub extern "system" fn c47menu_disarm_watch(item: usize) -> usize {
    let n = DA_WATCH_SHOTS.swap(0, SeqCst); DA_WATCH.store(item, SeqCst); n
}
/// Test export: `tlo`'s current script state name (saves.rs script_state) copied into `out` (NUL-ended); its length.
#[no_mangle]
pub extern "system" fn c47menu_disarm_state(tlo: usize, out: *mut u8, cap: usize) -> usize {
    unsafe {
        if out.is_null() || cap == 0 || !ok(tlo, 0xa48) { return 0; }
        let s = match crate::saves::script_state(tlo) { Some(s) => s, None => return 0 };
        let k = s.len().min(cap - 1);
        for i in 0..k { *out.add(i) = s[i]; }
        *out.add(k) = 0; k
    }
}
/// Test export: shots counted so far for the watched gun.
#[no_mangle]
pub extern "system" fn c47menu_disarm_shots() -> usize { DA_WATCH_SHOTS.load(SeqCst) }
/// Test export: the item the engine holds in `tlo`'s hand: TLO vfunc 0x78c() (0x0fd9c800: 0 unless +0x75e bit 0x100 -
/// the hand attachment 0x7c4 sets - then the resolved hand item). 0 = nothing attached to his hand.
#[no_mangle]
pub extern "system" fn c47menu_disarm_handitem(tlo: usize) -> usize {
    unsafe {
        if !ok(tlo, 0x7e0) || !ok(u32at(tlo), 0x790) { return 0; }
        let f: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(tlo) + 0x78c));
        f(tlo)
    }
}
/// Test export: 1 = look up a clip no skeleton has (every disarm is refused), 2 = no check (the old crouch pick-up,
/// for before / after shots), 0 = normal.
#[no_mangle]
pub extern "system" fn c47menu_disarm_test_noclip(on: usize) -> usize { DM_TEST_NOCLIP.store(on, SeqCst); DM_ON.load(SeqCst) }
/// Test export: character `tlo`'s handle for clip `name` (vfunc 0x690; 0 = he has none). Game thread not needed: a lookup.
#[no_mangle]
pub extern "system" fn c47menu_disarm_clip(tlo: usize, name: *const u8) -> usize {
    unsafe {
        if !ok(tlo, 0x48) || !ok(u32at(tlo), 0x694) || name.is_null() { return 0; }
        let find: unsafe extern "thiscall" fn(usize, *const u8) -> u32 = core::mem::transmute(u32at(u32at(tlo) + 0x690));
        find(tlo, name) as usize
    }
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
/// The living character a script ref names (the ref may resolve to the TLO itself or to its group).
unsafe fn tlo_of_ref(nv: &Nav, r: i32) -> usize {
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    let o = f(r as u32 as usize);
    if o == 0 || !ok(o, 0x48) { return 0; }
    if alive(nv, o) { return o; }
    let mut hit = 0;
    for_objects(nv, &mut |t| { if hit == 0 && alive(nv, t) && u32at(t + 0x44) == o { hit = t; } });
    hit
}
unsafe fn root(t: usize) -> [f32; 3] {
    let g = u32at(t + 0x44);
    if !ok(g, 0x14) { return [0.0; 3]; }
    [f32at(g + 8), f32at(g + 0xc), f32at(g + 0x10)]
}
/// Item vfunc 0x190(&mtx, &pos): its world transform (test_signatures: 2 args).
unsafe fn item_pos(item: usize) -> [f32; 3] {
    let mut m = [0f32; 16]; let mut p = [0f32; 4];
    let f: unsafe extern "thiscall" fn(usize, *mut f32, *mut f32) = core::mem::transmute(u32at(u32at(item) + 0x190));
    f(item, m.as_mut_ptr(), p.as_mut_ptr());
    [p[0], p[1], p[2]]
}
unsafe fn tell(nv: &Nav, t: usize, ty: u32, spot: [f32; 3]) {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return; }
    let brain = u32at(t + 0xa43);
    if brain == 0 { return; }
    let r = root(t);
    let (dx, dz) = (r[0] - spot[0], r[2] - spot[2]);
    let ev: [u32; 8] = [spot[0].to_bits(), spot[1].to_bits(), spot[2].to_bits(), ty, (sqrt(dx * dx + dz * dz) * 0.01).to_bits(), 0, 0, 0];
    let post: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    post(mgr, brain, rl(nv, SND_NAME), ev.as_ptr());
}

/// The dead-guard drop (0x0fdf6550) on a living one. Returns the record slot.
unsafe fn drop_gun(nv: &Nav, t: usize, now: f32) -> bool {
    let iref = u32at(t + 0x7d2);
    if iref == 0 { return false; }
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    let item = f(iref);
    if !ok(item, 0xe0) { return false; }
    let vt = u32at(item);
    *dbg(9) = item as u32; *dbg(10) = iref as u32; *dbg(15) = vt as u32; *dbg(16) = t as u32;
    // the record slot first: with all N in use by living disarmed guards there is none, and the drop is not done (the
    // caller tells him T_NONE: he keeps his gun). It used to overwrite slot 0, whose guard then never re-armed.
    let slot = (0..N).find(|&i| RECS[i].tlo == t).or_else(|| (0..N).find(|&i| RECS[i].tlo == 0 || !alive(nv, RECS[i].tlo)));
    let i = match slot { Some(i) => i, None => { *dbg(DBG_FULL) += 1; return false; } };
    let state0 = u32at(item + 0xcd) as u32;
    let flags0 = u32at(item + 0x3c) as u32;                          // its geom flags in his hand (RB_BITS)
    *dbg(11) = state0;
    let v = |o: usize| u32at(u32at(t) + o);
    let detach: unsafe extern "thiscall" fn(usize) = core::mem::transmute(v(0x7ac));
    detach(t);
    let iv = |o: usize| u32at(vt + o);
    let st: unsafe extern "thiscall" fn(usize, i32, usize) -> u32 = core::mem::transmute(iv(0x4a8));
    st(item, 7, 0);
    let own: unsafe extern "thiscall" fn(usize, usize, usize, u32) -> i32 = core::mem::transmute(iv(0x4c4));
    own(item, 0, 0, 1);
    let upd: unsafe extern "thiscall" fn(usize) = core::mem::transmute(iv(0x120));
    upd(item);
    let gc: unsafe extern "thiscall" fn(usize, *const u8, u32) -> usize = core::mem::transmute(iv(0x248));
    let rb = gc(item, b"ZGEOM_QRigidBody\0".as_ptr(), 1);
    if ok(rb, 4) && ok(u32at(rb), 0x10) {
        let ev: unsafe extern "thiscall" fn(usize, u32, usize, usize) = core::mem::transmute(u32at(u32at(rb) + 0xc));
        ev(rb, 1, 0, 0);
        ev(rb, 2, 0, 0);
        let act = msg_id(nv, b"Activate\0");
        if act != 0 { ev(rb, 0x80, 0, act); }
    }
    *((t + 0x7d2) as *mut u32) = 0;
    *((t + 0x7da) as *mut u8) = 0;
    let parent = u32at(item + 0x44);
    *dbg(18) = parent as u32;
    RECS[i] = Rec { tlo: t, iref, item, parent, state0, flags0, drop_at: now, next_send: now + DM_LAND_S, asked: false };
    true
}

/// Is `par` (an item's parent) 47's group or a character's group?
unsafe fn held_by_someone(nv: &Nav, par: usize) -> bool {
    if par == 0 || !ok(par, 0x38) { return true; }
    // 47's inventory: saves.rs level_parent's rule (a parent named ROOT or Hero is no level group)
    let nm = u32at(par + 0x34);
    if ok(nm, 5) {
        let is = |w: &[u8]| (0..w.len()).all(|i| *((nm + i) as *const u8) == w[i]);
        if is(b"ROOT\0") || is(b"Hero\0") { return true; }
    }
    let h = hero(nv);
    if h != 0 && ok(h, 0x48) && u32at(h + 0x44) == par { return true; }
    let vt = rl(nv, VT_TLO); let mut hit = false;
    for_objects(nv, &mut |o| { if !hit && u32at(o) == vt && ok(o, 0x48) && u32at(o + 0x44) == par { hit = true; } });
    hit
}

unsafe fn pickup(nv: &Nav, t: usize) {
    *dbg(5) += 1;
    let i = match (0..N).find(|&i| RECS[i].tlo == t) { Some(i) => i, None => { tell(nv, t, T_NONE, root(t)); *dbg(7) += 1; return; } };
    let r = RECS[i];
    RECS[i].asked = true;
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    // gone = it no longer resolves, or a character holds it (its parent is 47's or someone's group). A gun that fell into
    // another room / level group is still on the floor (test_disarm at 1280x960: it dropped off a step, its parent
    // changed and the guard gave up as if 47 had taken it).
    if f(r.iref) != r.item || !ok(r.item, 0xe0) || held_by_someone(nv, u32at(r.item + 0x44)) {
        tell(nv, t, T_NONE, root(t)); *dbg(7) += 1; RECS[i] = R0; return;     // 47 (or someone) took it
    }
    let p = item_pos(r.item); let g = root(t);
    // Q48 (test_water_guns): a gun shot out of his hand at the quay's edge sinks in the harbour; with only the distance
    // across tested, he stood at the edge over it and got it back from 15 m under the water. Under his feet by more than
    // DeepCm = gone (he stays unarmed, RRUnarmed), as when 47 took it.
    if p[1] < g[1] - DM_DEEP_CM { tell(nv, t, T_NONE, root(t)); *dbg(7) += 1; RECS[i] = R0; return; }
    let (dx, dz) = (p[0] - g[0], p[2] - g[2]);
    let d = sqrt(dx * dx + dz * dz);
    *dbg(17) = d as u32;
    if d > DM_PICKUP_CM { tell(nv, t, T_SPOT, p); *dbg(8) += 1; return; }
    let st: unsafe extern "thiscall" fn(usize, i32, usize) -> u32 = core::mem::transmute(u32at(u32at(r.item) + 0x4a8));
    // lState 4 = drawn in an NPC's hand (test_disarm: every calm disarm). NOT the state it had when the bullet hit: a
    // guard shot mid-burst had 12 (item 0x4a8 always re-applies 5 and 12), and putting that back on the picked-up gun
    // ended the game at 1280x960 (test_disarm --res 1280x960, 2026-12-09)
    let _ = r.state0;
    st(r.item, 4, 0);
    // back under his group, where a drawn gun lives (test_disarm: parent == his group while drawn). PullWeapon's own
    // re-parent (group vfunc 0x43c when item vfunc 0x208 says so) did not fire for a picked-up gun: it stayed under
    // the level group and its hand-local transform put it near the level origin. 0x43c(item, 0, 0) as 47's drop calls
    // it (0x0fd9e516: 3 pushes) and as PullWeapon calls it on this same character group (0x0fdff720, param_1[0x11]).
    // First its rigid body goes, as when 47 takes an item into his hand (0x0fd9ea90: item vfunc 0x284("QRigidBody"),
    // ret 4): left active it put the gun back under the level group on the next frame (c47menu_disarm_ph). A later drop
    // makes a new one (0x248(name, 1)).
    let rm: unsafe extern "thiscall" fn(usize, *const u8) = core::mem::transmute(u32at(u32at(r.item) + 0x284));
    rm(r.item, b"QRigidBody\0".as_ptr());
    // ... and the geom flag bits the rigid body set give way to what they were in his hand: the QRigidBody's set-up
    // (0x0fe66820) keeps the item's +0x3c and sets 0x8000, its events (0x0fe677f0) set / clear 0x10 and 0x8; removing
    // the component by name doesn't put them back. Left set, the re-armed gun was not drawn and didn't fire (owner,
    // playtests 020 / 021, C1_4; test_disarm part 4: +0x3c 0x04182000 drawn -> 0x04080018 after the re-arm).
    let fl = (r.item + 0x3c) as *mut u32;
    fl.write_unaligned((fl.read_unaligned() & !RB_BITS) | (r.flags0 & RB_BITS));
    let grp = u32at(t + 0x44);
    if ok(grp, 4) && ok(u32at(grp), 0x440) {
        let rp: unsafe extern "thiscall" fn(usize, usize, usize, usize) = core::mem::transmute(u32at(u32at(grp) + 0x43c));
        rp(grp, r.item, 0, 0);
        // its local position (item +8: world = parent + local, secure_gun.rs put_down) still held the floor spot's
        // WORLD numbers, now read under his group = twice the spot (test_disarm --level C1_4: [502 202 9912] for a gun
        // at [251 101 4956]). Re-filed there (item vfunc 0x120 -> the parent's 0x434: the room / cell lists the renderer
        // walks, +0x3c bits 0x100000 / 0x2000), off C1_4's map, the gun left the room lists for good and his group for a
        // frame (owner, playtest 022: "after the pick-up animation he turned invisible"). Now the spot relative to him
        // (drawWeapon then moves it to his hand).
        if ok(grp, 0x14) { for k in 0..3 { *((r.item + 8 + 4 * k) as *mut f32) = p[k] - f32at(grp + 8 + 4 * k); } }
        // ... and his again, as PullWeapon gives a guard the gun it makes (0x0fdff7e0: item vfunc 0x4c4(his ref, his
        // group, 1)); the drop took it away with 0x4c4(0, 0, 1). Without it neither a re-file before nor after the
        // re-parent kept the gun in his room lists (test_disarm --level C1_4: its room bits 0 next to his 0x102000).
        let me = u32at(t - 4);
        if me != 0 {
            let own: unsafe extern "thiscall" fn(usize, usize, usize, u32) -> i32 = core::mem::transmute(u32at(u32at(r.item) + 0x4c4));
            own(r.item, me, grp, 1);
        }
        // No re-file (item vfunc 0x120) here any more: playtest 021's fix added it as a guess, and it is what filed the
        // gun at the doubled spot. The +0x3c bits it set (0x100000 / 0x2000) are no drawn flag: 0 on guards that are
        // drawn and fighting, before any disarm (test_disarm C1_2 street, C1_4 restaurant).
    }
    PH_ITEM = r.item; PH_N = 0; PH_LAST = 0;
    ph_note(1, u32at(r.item + 0x44));                                // parent right after the re-parent
    *((t + 0x7d2) as *mut u32) = r.iref as u32;
    *((t + 0x7da) as *mut u8) = 0;
    tell(nv, t, T_BACK, p);
    *dbg(6) += 1;
    RECS[i] = R0;
}

// Diagnosis (tests): the re-armed item's parent history - (where << 28 | frame count) and the parent, 8 changes.
static mut PH_ITEM: usize = 0;
static mut PH_N: usize = 0;
static mut PH_LAST: usize = 0;
static mut PH_FRAMES: u32 = 0;
#[no_mangle]
pub static mut c47menu_disarm_ph: [u32; 16] = [0; 16];
unsafe fn ph_note(tag: u32, parent: usize) {
    if parent == PH_LAST || PH_N >= 8 { return; }
    PH_LAST = parent;
    let a = core::ptr::addr_of_mut!(c47menu_disarm_ph) as *mut u32;
    *a.add(2 * PH_N) = tag << 28 | PH_FRAMES; *a.add(2 * PH_N + 1) = parent as u32;
    PH_N += 1;
}

/// secure_gun.rs: is this item a gun a disarmed guard is fetching (its owner gets it first)?
pub(crate) unsafe fn da_owns(item: usize) -> bool { (0..N).any(|i| RECS[i].tlo != 0 && RECS[i].item == item) }

/// Game thread, every frame.
pub(crate) unsafe fn da_frame() {
    if DM_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    if PH_ITEM != 0 && ok(PH_ITEM, 0x48) { PH_FRAMES += 1; ph_note(2, u32at(PH_ITEM + 0x44)); if PH_FRAMES > 600 { PH_ITEM = 0; } }
    let h = hero(nv);
    if h == 0 { return; }
    if h != DM_HERO { DM_HERO = h; RECS = [R0; N]; DM_SCENE_AT = -100.0; }
    let now = sus_now(nv);
    if now < DM_SCENE_AT || now > DM_SCENE_AT + 1.0 {             // the scripts' switches (cheap; again after loads)
        DM_SCENE_AT = now;
        set_scene_int(nv, b"RR_DisarmOn\0", DM_CHANCE);
        set_scene_int(nv, b"RR_DisarmLeftArm\0", DM_LEFT);
    }
    let req = scene_int(nv, b"RR_DisarmReq\0");
    if req != 0 {
        set_scene_int(nv, b"RR_DisarmReq\0", 0);
        *dbg(1) += 1;
        let t = tlo_of_ref(nv, req);
        if t != 0 {
            if !has_pickup_clip(t) { refuse(nv, t); }
            else if drop_gun(nv, t, now) { *dbg(2) += 1; } else { *dbg(3) += 1; tell(nv, t, T_NONE, root(t)); }
        }
    }
    let pr = scene_int(nv, b"RR_PickupReq\0");
    if pr != 0 {
        set_scene_int(nv, b"RR_PickupReq\0", 0);
        let t = tlo_of_ref(nv, pr);
        if t != 0 { pickup(nv, t); }
    }
    for i in 0..N {
        let r = RECS[i];
        if r.tlo == 0 { continue; }
        if !alive(nv, r.tlo) || now + 5.0 < r.drop_at || now > r.drop_at + 120.0 { RECS[i] = R0; continue; }
        if r.asked || now < r.next_send { continue; }
        RECS[i].next_send = now + DM_RESEND_S;
        if now > r.drop_at + 15.0 { continue; }                        // he heard us by now (or never will)
        let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
        if f(r.iref) != r.item || !ok(r.item, 0xe0) { RECS[i] = R0; continue; }   // the gun is gone: pickup() then tells him T_NONE
        let p = item_pos(r.item);
        for k in 0..3 { *dbg(12 + k) = p[k].to_bits(); }
        tell(nv, r.tlo, T_SPOT, p);
        *dbg(4) += 1;
    }
    if DM_TEST_LINK.swap(0, SeqCst) != 0 { DM_TEST_CLEAR_AT = now + 2.0; }     // the script reads it within a few frames
    if DM_TEST_CLEAR_AT > 0.0 && (now > DM_TEST_CLEAR_AT || now + 5.0 < DM_TEST_CLEAR_AT) {
        set_scene_int(nv, b"RR_DisarmTestLink\0", 0);
        DM_TEST_CLEAR_AT = -1.0;
    }
}

/// Test export: shoot character `tlo` with 47's gun (weapon ref `wref`, the engine's ProjectileHit message to the
/// TLO's handler, as knives.rs / sedative.rs send it) with a hit block at his chest from 47's side. `link` > 0 = scene
/// int RR_DisarmTestLink for this hit (the arm the script sees; 0 = the engine's own zone). Runs on the caller's
/// thread like c47menu_syringe_test_hit. Returns the handler's result, or MAX - n on a refusal.
#[no_mangle]
pub extern "system" fn c47menu_disarm_test_hit(tlo: usize, wref: usize, link: usize) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return usize::MAX };
        if !ok(tlo, 0x900) || wref == 0 { return usize::MAX - 1; }
        set_scene_int(nv, b"RR_DisarmTestLink\0", link as i32);
        let h = hero(nv);
        let g = root(tlo);
        let hp = if h != 0 && ok(h, 0x8f4) { [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)] } else { [g[0] + 300.0, g[1], g[2]] };
        let mut d = [g[0] - hp[0], 0.0, g[2] - hp[2]];
        let l = sqrt(d[0] * d[0] + d[2] * d[2]).max(1.0); d[0] /= l; d[2] /= l;
        // the hit info the conversion 0x0fdfe170 reads: direction +0xc, position +0x2c
        let mut hi = [0u32; 32];
        hi[3] = d[0].to_bits(); hi[4] = d[1].to_bits(); hi[5] = d[2].to_bits();
        hi[11] = g[0].to_bits(); hi[12] = (g[1] + 130.0).to_bits(); hi[13] = g[2].to_bits();
        let blk: [u32; 8] = [hi.as_ptr() as u32, 0, scene_int(nv, b"HitmanGround\0") as u32, wref as u32, 0, 0, 0, 0];
        let f: unsafe extern "thiscall" fn(usize, u32, *const u32) -> u32 = core::mem::transmute(rl(nv, TLO_MSG));
        let r = f(tlo, u32at(tlo + 0x899) as u32, blk.as_ptr()) as usize;
        DM_TEST_LINK.store(1, SeqCst);                                // clear RR_DisarmTestLink on the next frame
        *dbg(19) += 1;
        r
    }
}
/// Test export: TLO +0x7d2 (item ref in his hand) | drawn (+0x7da) << 31.
#[no_mangle]
pub extern "system" fn c47menu_disarm_hand(tlo: usize) -> usize {
    unsafe { if !ok(tlo, 0x7e0) { return 0; } (u32at(tlo + 0x7d2) & 0x7fff_ffff) | ((*((tlo + 0x7da) as *const u8) != 0) as usize) << 31 }
}
/// Test export: a gun's weapon group ref for c47menu_disarm_test_hit: the group of the item in `tlo`'s hand (item
/// +0xb9, firemode.rs), else the first ZITEMGROUPWEAPON (vtable 0x0fec827c) in the level with a gun type (+0xd9 1..4)
/// and a ref (+(-4)). 0 = none.
#[no_mangle]
pub extern "system" fn c47menu_disarm_gunref(tlo: usize) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
        if ok(tlo, 0x7e0) && u32at(tlo + 0x7d2) != 0 {
            let it = f(u32at(tlo + 0x7d2));
            if ok(it, 0xc0) && u32at(it + 0xb9) != 0 { return u32at(it + 0xb9); }
        }
        let vt = rl(nv, 0x0fec_827c);
        let mut r = 0;
        for_objects(nv, &mut |o| {
            if r != 0 || u32at(o) != vt || !ok(o - 4, 0xe0) { return; }
            let ty = u32at(o + 0xd9) & 0xff;
            if (1..=4).contains(&ty) && u32at(o - 4) != 0 && f(u32at(o - 4)) == o { r = u32at(o - 4); }
        });
        r
    }
}
/// Test export: how many item objects of vtable `vt` and weapon group `gref` (item +0xb9) are within `cm` of `tlo`
/// (in his hand or on the floor): the "no second gun" check.
#[no_mangle]
pub extern "system" fn c47menu_disarm_count(gref: usize, vt: usize, tlo: usize, cm: usize) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return usize::MAX };
        if !ok(tlo, 0x48) || vt == 0 { return usize::MAX; }
        let g = root(tlo); let r2 = (cm * cm) as f32;
        let mine = u32at(tlo + 0x44);
        // re-armed: his gun is parented to a node of his skeleton, not to him, and its position is local - the object his
        // hand slot (+0x7d2) names is the held one
        let hand = u32at(tlo + 0x7d2) & 0x7fff_ffff;
        let held_obj = if hand != 0 { let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE)); f(hand) } else { 0 };
        // guns other characters hold don't count (with 47 seen, the second door guard - same gun - fights next to him)
        let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
        let vtlo = rl(nv, VT_TLO);
        let mut others = [0usize; 128]; let mut no = 0;
        for_objects(nv, &mut |t| {
            if t == tlo || u32at(t) != vtlo || !ok(t, 0x7e0) || no + 2 > others.len() { return; }
            others[no] = u32at(t + 0x44); no += 1;
            let h = u32at(t + 0x7d2) & 0x7fff_ffff;
            if h != 0 { others[no] = f(h); no += 1; }
        });
        let mut n = 0;
        for_objects(nv, &mut |o| {
            if u32at(o) != vt || !ok(o, 0xc0) || u32at(o + 0xb9) != gref { return; }
            if o == held_obj || u32at(o + 0x44) == mine { n += 1; return; }             // held: parented to him (vfunc 0x190 is then local)
            if others[..no].iter().any(|&x| x != 0 && (x == o || x == u32at(o + 0x44))) { return; }
            let p = item_pos(o);
            let (dx, dy, dz) = (p[0] - g[0], p[1] - g[1], p[2] - g[2]);
            if dx * dx + dy * dy + dz * dz <= r2 { n += 1; }
        });
        n
    }
}
/// Test export: every item object of vtable `vt` and weapon group `gref` in the level, up to `max` records of 6 u32
/// into `out`: object, parent (+0x44), x, y, z (f32 bits), who holds it (1 = `tlo`, 2 = another character, 0 = loose).
/// Returns how many there are. The "no second gun" check: a gun object that wasn't there before the disarm.
#[no_mangle]
pub extern "system" fn c47menu_disarm_guns(gref: usize, vt: usize, tlo: usize, out: *mut u32, max: usize) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        if !ok(tlo, 0x48) || vt == 0 { return 0; }
        let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
        let vtlo = rl(nv, VT_TLO);
        let mut held = [(0usize, 0usize, 0u32); 128]; let mut nh = 0;      // (group, hand object, 1 = him / 2 = other)
        for_objects(nv, &mut |t| {
            if u32at(t) != vtlo || !ok(t, 0x7e0) || nh >= held.len() { return; }
            let h = u32at(t + 0x7d2) & 0x7fff_ffff;
            held[nh] = (u32at(t + 0x44), if h != 0 { f(h) } else { 0 }, if t == tlo { 1 } else { 2 }); nh += 1;
        });
        let mut n = 0;
        for_objects(nv, &mut |o| {
            if u32at(o) != vt || !ok(o, 0xc0) || u32at(o + 0xb9) != gref { return; }
            if n < max && !out.is_null() {
                let par = u32at(o + 0x44);
                let who = held[..nh].iter().find(|h| h.1 == o || (h.0 != 0 && h.0 == par)).map(|h| h.2).unwrap_or(0);
                let p = item_pos(o);
                let rec = [o as u32, par as u32, p[0].to_bits(), p[1].to_bits(), p[2].to_bits(), who];
                for k in 0..6 { *out.add(n * 6 + k) = rec[k]; }
            }
            n += 1;
        });
        n
    }
}
/// Test export: the item object a ref names (0 = none) and, via `out` (3 f32), its world position.
#[no_mangle]
pub extern "system" fn c47menu_disarm_item(r: usize, out: *mut f32) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        if r == 0 { return 0; }
        let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
        let o = f(r);
        if !ok(o, 0xe0) { return 0; }
        if !out.is_null() { let p = item_pos(o); for k in 0..3 { *out.add(k) = p[k]; } }
        o
    }
}

/// At start: ini [Disarm].
pub(crate) unsafe fn da_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let g = |key: &[u8], d: i32| f(b"Disarm\0".as_ptr(), key.as_ptr(), d as _, ini) as i32;
    if g(b"Enabled\0", 0) == 0 { return; }
    DM_CHANCE = g(b"Chance\0", 100).clamp(0, 100);
    DM_LEFT = (g(b"LeftArm\0", 0) != 0) as i32;
    DM_PICKUP_CM = g(b"PickupCm\0", 250).clamp(50, 2000) as f32;
    DM_DEEP_CM = g(b"DeepCm\0", 250).clamp(50, 100_000) as f32;
    DM_LAND_S = g(b"LandMs\0", 1000).clamp(0, 5000) as f32 / 1000.0;
    DM_RESEND_S = g(b"ResendMs\0", 700).clamp(100, 5000) as f32 / 1000.0;
    *dbg(0) = 1;
    DM_ON.store(1, SeqCst);
}
