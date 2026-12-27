//! c47menu: what the saves did not keep and a mission needs (a3-save-state; tasks/notes/a3-save-state.md). Decisions in
//! ss_pure.rs. saves.rs calls ss_after_load once, right after it put the scene values and LevelControl fields back
//! (sv_place_living, game thread, before any script runs again); ss_frame runs every 15th frame in a running mission.
//!
//! 1. Scene bools: the saves keep ints and floats only. A mirror int "RRB_<name>" per bool that changed since the level's
//!    start (not the per-body death flags) rides in the saves; after a load the bools are set back from it through the
//!    store's own bool setter (vfunc 0x5c(name, value): LevelControl's ActorDeadRef, HitmanDlc 0x0fd0720a). A save without
//!    mirrors loads as before.
//! 2. C4_1 (chief): LevelControl4_1 +0x1e8 "idol cutscene played" is set again when the saved ShowCutSequence says it
//!    was asked for, so the cutscene does not play a second time (HitmanDlc 0x0fd00c50); an old save whose level started
//!    the cutscene (scene int lHasidol) gets the bool CutSequenceHasPlayed, without which the chief never talks again.
//! 3. C4_3 (plane): with LevelControl4_3's lab (+0x1e0) and drug lord (+0x1e1) flags both set, the plane's action is
//!    shown, as C4_3MissionControl.sdl does at its count of 2 (that script is on 47's Ground and not saved). Old saves too.
//! 4. Level-start rolls (C2_1's warehouse, C1_4's safe): mirrored into "RR_StRoll_<name>" (the saves never held the roll: it
//!    equals the level's start value); on a load the fresh level gets the saved one while it rolls its own - C2_1 right
//!    after LevelControl2_1's Init wrote it (before any character's script reads it). C1_4_JadeFigure.sdl places the jade
//!    (GeomObj.SetRefPosition) BEFORE it writes SafePosition, so writing the int alone would leave the jade in another
//!    safe: armed at LevelControl1_4's Init, the jade's own SetRefPosition call gets the saved safe's spot once (no other
//!    object's call is touched, Random is not), then SafePosition is set to the saved safe over the jade's own roll.
//! Found the engine's way: 47's events "LevelControl4_1" / "LevelControl4_3" and the plane's "Action" by geom vfunc
//! 0x23c(name) (bomb_save.rs); messages from 47's geom by vfunc 0x270(to, id, data) / 0x26c(ref, id, data).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};
#[path = "ss_pure.rs"] mod ss_pure;
use ss_pure::*;

const ED_PREF: usize = 0x0ff6_0000;
const TY_BOOL: usize = 0x0ff9_7b20;                 // EngineData's type table: "b" (code 0, 4 bytes), then "c", "l" (int), "f"
const VT_LC41: usize = 0x0feb_293c;
const VT_LC43: usize = 0x0feb_2b74;
const LC41_PLAYED: usize = 0x1e8;
const LC43_LAB: usize = 0x1e0;
const LC43_LORD: usize = 0x1e1;
const MAXB: usize = 96;
// rolls (HitmanDlc / gsc.dll at their preferred bases; every hook checks the slot or the bytes first)
const LC21_INIT_SLOT: usize = 0x0feb_258c;          // LevelControl2_1 vtable 0x0feb2584 +8: Init(a, b), ret 8
const LC21_INIT: usize = 0x0fcf_aa30;               // rolls Warehouse = rand % 3 + 1 (0x0fcfaace), store 0x68 (0x0fcfaafb)
const LC14_INIT_SLOT: usize = 0x0feb_24a4;          // LevelControl1_4 vtable 0x0feb249c +8: Init(a, b), ret 8
const LC14_INIT: usize = 0x0fcf_9c30;
// GeomObj.SetRefPosition's native (registered at 0x0fd64ae9): mov eax,[ecx]; jmp [eax+0x54] - the script's own object
// in ecx, the ref on the stack. Other classes' vtables share this little thunk (other slots, other argument counts),
// so the stub keeps the stack as it is and only rewrites the jade's argument.
const SETREF_THUNK: usize = 0x0fcd_7be0;
const SETREF_BYTES: [u8; 5] = [0x8b, 0x01, 0xff, 0x60, 0x54];
const VT_ITEM: usize = 0x0fec_78fc;                 // ZITEM (saves.rs VT_ITEM); +0x54 = 0x0fd66130, ret 4

type Name = [u8; 48];
static mut BASE: [(Name, u8); MAXB] = [([0; 48], 0); MAXB];   // the bools at the level's start
static BASE_N: AtomicUsize = AtomicUsize::new(0);
static BASE_HERO: AtomicUsize = AtomicUsize::new(0);
static BASE_GEN: AtomicUsize = AtomicUsize::new(0);     // ... and the copy of the level (airport.rs am_level_seq): a restart whose
                                                        // 47 got the old address is a new copy all the same (review 12-25)
static N_COPIES: AtomicUsize = AtomicUsize::new(0);     // tests: new copies seen by ss_frame
static mut PLANE: Plane = Plane::NEW;
static PLANE_GEOM: AtomicUsize = AtomicUsize::new(0);
static FRAMES: AtomicUsize = AtomicUsize::new(0);
static MUTE: AtomicUsize = AtomicUsize::new(0);     // tests: 1 = no mirror writes (a save "from before")
static OFF: AtomicUsize = AtomicUsize::new(0);      // tests (mutation): 1 = nothing after a load, no plane
static REQ: AtomicUsize = AtomicUsize::new(0);
static N_RESTORED: AtomicUsize = AtomicUsize::new(0);
static N_WRITES: AtomicUsize = AtomicUsize::new(0);
static N_LOADS: AtomicUsize = AtomicUsize::new(0);
static N_C41: AtomicUsize = AtomicUsize::new(0);    // bit 0..7 +0x1e8 set, 8..15 bool set
static N_PLANE: AtomicUsize = AtomicUsize::new(0);
static SNAP41: AtomicUsize = AtomicUsize::new(0);
static SNAP43: AtomicUsize = AtomicUsize::new(0);
static mut ORIG21: usize = 0;
static mut ORIG14: usize = 0;
static mut VPROT: usize = 0;
static mut FIC: usize = 0;
static SETREF_HOOK: AtomicUsize = AtomicUsize::new(0);   // 1 = the SetRefPosition thunk goes through ss_setref
static mut ARM: Arm = Arm::NEW;
static PEND_SAFE: AtomicUsize = AtomicUsize::new(0);  // the jade went into this safe: SafePosition follows (safe_fix)
static PEND_FRAMES: AtomicUsize = AtomicUsize::new(0);
static N_ROLL: AtomicUsize = AtomicUsize::new(0);     // warehouses kept | jade armed << 8 | jade redirected << 16
static N_ROLL_W: AtomicUsize = AtomicUsize::new(0);   // roll mirror writes
static SNAPR: AtomicUsize = AtomicUsize::new(0);      // tests: the rolls and their mirrors now (k = 7)
static SNAPJ: AtomicUsize = AtomicUsize::new(0);      // tests: the jade's nearest spot (k = 8, after request 22)

/// Tests. k: 0 = loads seen | bools restored << 8 | mirror writes << 16 | plane shows << 24; 1 = C4_1 fixes (+0x1e8 set |
/// bool set << 8); 2 = C4_1 now: LevelControl4_1 found | +0x1e8 << 1 | CutSequenceHasPlayed << 2 | ShowCutSequence != 0
/// << 3 | lHasidol != 0 << 4; 3 = C4_3 now: LevelControl4_3 found | lab << 1 | drug lord << 2 | plane found << 3;
/// 4 = the plane's geom (0 = none); 9 = new level copies seen | airport.rs am_level_seq << 16; 10 / 11 = mirror off / on; 12 / 13 = everything off / on (mutation);
/// 20 = DrugLordKilled to 47, 21 = ItemActivateConfirmed to 47 (the lab remote), 23 = scene int ShowCutSequence 1 (C4_1:
/// what a guard who sees 47 with the idol sets; LevelControl4_1 then plays the idol cutscene) - on the game thread, once;
/// 5 = rolls: warehouses kept | jade armed << 8 | jade redirected << 16 (all & 0xff) | hooks: LevelControl2_1 << 24,
/// LevelControl1_4 << 25, SetRefPosition << 26, armed now << 27, SafePosition still to follow << 28; 6 = roll mirror writes; 7 = rolls now: Warehouse |
/// SafePosition << 8 | RR_StRoll_Warehouse << 16 | RR_StRoll_SafePosition << 24 (each & 0xff).
#[no_mangle]
pub extern "system" fn c47menu_save_state(k: usize) -> usize {
    match k {
        0 => N_LOADS.load(SeqCst) & 0xff | (N_RESTORED.load(SeqCst) & 0xff) << 8 | (N_WRITES.load(SeqCst) & 0xff) << 16
            | (N_PLANE.load(SeqCst) & 0xff) << 24,
        1 => N_C41.load(SeqCst),
        2 => SNAP41.load(SeqCst),
        3 => SNAP43.load(SeqCst),
        4 => PLANE_GEOM.load(SeqCst),
        9 => N_COPIES.load(SeqCst) & 0xffff | (crate::airport::am_level_seq() & 0xffff) << 16,
        5 => unsafe { N_ROLL.load(SeqCst) & 0xff_ffff | ((ORIG21 != 0) as usize) << 24 | ((ORIG14 != 0) as usize) << 25
            | SETREF_HOOK.load(SeqCst) << 26 | ((*core::ptr::addr_of!(ARM)).on as usize) << 27
            | ((PEND_SAFE.load(SeqCst) != 0) as usize) << 28 },
        6 => N_ROLL_W.load(SeqCst),
        7 => SNAPR.load(SeqCst),
        8 => SNAPJ.load(SeqCst),
        10 | 11 => { MUTE.store(11 - k, SeqCst); 1 }
        12 | 13 => { OFF.store(13 - k, SeqCst); 1 }
        20 | 21 | 22 | 23 => { REQ.fetch_or(1 << (k - 20), SeqCst); 1 }
        _ => 0,
    }
}

/// Every bool of the scene store: f(name, value). (saves.rs scene_walk's iteration, for the bool type.)
unsafe fn bool_walk(nv: &Nav, f: &mut dyn FnMut(&[u8], bool)) {
    bool_walk_at(nv, &mut |n, p| f(n, *p != 0));
}
/// The same walk, with the address of each bool's byte (set_bool writes it there).
unsafe fn bool_walk_at(nv: &Nav, f: &mut dyn FnMut(&[u8], *mut u8)) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let lst = u32at(st + 4);
    if !ok(lst, 4) { return; }
    let ed = module(b"enginedata.dll");
    if ed.is_null() { return; }
    let tb = rb(TY_BOOL, ED_PREF, ed as usize);
    let begin: unsafe extern "thiscall" fn(usize, *mut u32) = core::mem::transmute(u32at(u32at(lst) + 0x3c));
    let next: unsafe extern "thiscall" fn(usize, *mut u32) -> usize = core::mem::transmute(u32at(u32at(lst) + 0x44));
    let mut it = [0u32; 4];
    begin(lst, it.as_mut_ptr());
    for _ in 0..4096 {
        let e = next(lst, it.as_mut_ptr());
        if it[0] == 0 || !ok(e, 16) { break; }
        let (nl, ty, sz) = (u32at(e), u32at(e + 4), u32at(e + 8));
        if sz != 4 || nl < 2 || nl > 47 || ty != tb || !ok(e + 12, nl + 4) { continue; }
        // a bool is one byte in its 4-byte slot: the other three are left over (C4_1 at the start: CutSequenceHasPlayed
        // false read 0x001af400 as a whole word - every bool looked set)
        f(core::slice::from_raw_parts((e + 12) as *const u8, nl - 1), (e + 12 + nl) as *mut u8);
    }
}
/// Set a scene bool that the store holds: its byte, where bool_walk reads it. Not the store's setter (vtable 0x5c is
/// EngineData's set-by-name 0x0ff88b90, which takes the type from a Hungarian prefix of the name - "CutSequenceHasPlayed"
/// has none: the type lookup gave NULL and the game crashed at enginedata+0x28bb8 in the 12-25 chief run). A bool the
/// store does not hold is left alone (false returned).
unsafe fn set_bool(nv: &Nav, name: &[u8], v: bool) -> bool {     // name NUL-terminated
    let want = &name[..name.iter().position(|&c| c == 0).unwrap_or(name.len())];
    let mut at: *mut u8 = core::ptr::null_mut();
    bool_walk_at(nv, &mut |n, p| if n == want { at = p; });
    if at.is_null() { return false; }
    *at = v as u8;
    true
}
fn nul(n: &[u8]) -> Name { let mut a = [0u8; 48]; let k = n.len().min(47); a[..k].copy_from_slice(&n[..k]); a }
fn len0(a: &Name) -> usize { a.iter().position(|&c| c == 0).unwrap_or(48) }

/// The mirror ints in the store now: (bool name NUL-terminated, value).
unsafe fn mirrors(nv: &Nav, out: &mut [(Name, bool); MAX_KEEP + 8]) -> usize {
    let mut n = 0;
    scene_walk(nv, &mut |name, kind, bits| {
        if kind != 1 || n >= out.len() { return; }
        if let Some(b) = mirrored_bool(name) { out[n] = (nul(b), bits != 0); n += 1; }
    });
    n
}
unsafe fn take_baseline(nv: &Nav) {
    let base = &mut *core::ptr::addr_of_mut!(BASE);
    let mut n = 0;
    bool_walk(nv, &mut |name, v| { if n < MAXB { base[n] = (nul(name), v as u8); n += 1; } });
    BASE_N.store(n, SeqCst);
}

unsafe fn event(geom: usize, name: &[u8]) -> usize {
    if !ok(geom, 0x74) || !ok(u32at(geom), 0x240) { return 0; }
    let f: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(u32at(u32at(geom) + 0x23c));
    let slot = f(geom, name.as_ptr());
    if ok(slot, 0xc) { u32at(slot + 8) } else { 0 }
}
unsafe fn level_control(nv: &Nav, hero: usize, name: &[u8], vt: usize) -> usize {
    let lc = event(hero, name);
    if ok(lc, 0x1f0) && u32at(lc) == rl(nv, vt) && u32at(lc + 8) == hero { lc } else { 0 }
}
unsafe fn send_obj(nv: &Nav, from: usize, to: usize, msg: &[u8]) {
    let id = msg_id(nv, msg);
    if id == 0 || to == 0 { return; }
    let f: unsafe extern "thiscall" fn(usize, usize, usize, usize) -> usize = core::mem::transmute(u32at(u32at(from) + 0x270));
    f(from, to, id, 0);
}
unsafe fn send_ref(nv: &Nav, from: usize, to: usize, msg: &[u8]) {
    let id = msg_id(nv, msg);
    if id == 0 || to == 0 { return; }
    let f: unsafe extern "thiscall" fn(usize, usize, usize, usize) -> usize = core::mem::transmute(u32at(u32at(from) + 0x26c));
    f(from, to, id, 0);
}

/// saves.rs sv_place_living, after scene_restore / ms_restore (game thread): the level is the fresh one, the saved scene
/// ints / floats and LevelControl fields are back, no script has run since.
pub(crate) unsafe fn ss_after_load() {
    let Some(nv) = &NAV else { return };
    N_LOADS.fetch_add(1, SeqCst);
    take_baseline(nv);                                          // this copy of the level, before the bools come back
    let hero = sus_hero_ptr(nv);
    BASE_HERO.store(hero, SeqCst); BASE_GEN.store(crate::airport::am_level_seq(), SeqCst);
    *core::ptr::addr_of_mut!(PLANE) = Plane::NEW;
    PLANE_GEOM.store(0, SeqCst);
    if OFF.load(SeqCst) != 0 { return; }
    let mut m = [([0u8; 48], false); MAX_KEEP + 8];
    let nm = mirrors(nv, &mut m);
    let mut now = [([0u8; 48], false); MAX_KEEP + 8];
    for i in 0..nm {
        let (name, v) = m[i];
        let mut cur = None;
        bool_walk(nv, &mut |b, x| if b == &name[..len0(&name)] { cur = Some(x); });
        now[i] = (name, cur != Some(v));
    }
    for i in 0..nm { if now[i].1 && set_bool(nv, &m[i].0, m[i].1) { N_RESTORED.fetch_add(1, SeqCst); } }
    // C4_1
    if hero == 0 { return; }
    let lc = level_control(nv, hero, b"LevelControl4_1\0", VT_LC41);
    if lc == 0 { return; }
    let mut played_now = false;
    bool_walk(nv, &mut |b, x| if b == b"CutSequenceHasPlayed" { played_now = x; });
    let i = C41 { lc: true, lc_played: *((lc + LC41_PLAYED) as *const u8) != 0,
                  show_cut: scene_int(nv, b"ShowCutSequence\0"), has_idol: scene_int(nv, b"lHasidol\0"),
                  mirrored: m[..nm].iter().any(|(n, _)| &n[..len0(n)] == b"CutSequenceHasPlayed"), played_now };
    let (set_lc, set_bool_now) = c4_1_after_load(&i);
    if set_lc { *((lc + LC41_PLAYED) as *mut u8) = 1; N_C41.fetch_add(1, SeqCst); }
    if set_bool_now && set_bool(nv, b"CutSequenceHasPlayed\0", true) { N_C41.fetch_add(1 << 8, SeqCst); }
}

/// The plane of C4_3: the "PiperCherokee_01" with an Action event (the cutscene's copy has none).
unsafe fn find_plane(nv: &Nav) -> usize {
    let (lo, hi) = (rl(nv, 0x0fcc_0000), rl(nv, 0x0ff1_0000));
    let mut cands = [0usize; 4]; let mut n = 0;
    for_objects(nv, &mut |o| {
        if n < 4 && ok(o, 0x74) && cstr_eq(obj_name(o), b"PiperCherokee_01\0".as_ptr() as usize) { cands[n] = o; n += 1; }
    });
    for &o in &cands[..n] {
        let vt = u32at(o);
        if vt >= lo && vt < hi && ok(vt, 0x274) && event(o, b"Action\0") != 0 { return o; }
    }
    0
}

/// Game thread, every frame; works every 15th, in a running mission only.
pub(crate) unsafe fn ss_frame() {
    arm_frame(&mut *core::ptr::addr_of_mut!(ARM), SV_LOADING.load(SeqCst) != 0);
    safe_follow();
    if FRAMES.fetch_add(1, SeqCst) % 15 != 0 { return; }
    let Some(nv) = &NAV else { return };
    if SV_LOADING.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || laptop_up() { return; }
    let hero = sus_hero_ptr(nv);
    if hero == 0 || !hero_ids_ok(nv, hero) || items_group(nv) == 0 { return; }
    let gen = crate::airport::am_level_seq();
    // a new copy of the level (a load took its baseline already): the plane found in the old copy is freed memory now
    if (BASE_HERO.swap(hero, SeqCst) != hero) | (BASE_GEN.swap(gen, SeqCst) != gen) {
        N_COPIES.fetch_add(1, SeqCst);
        take_baseline(nv);
        *core::ptr::addr_of_mut!(PLANE) = Plane::NEW;
        PLANE_GEOM.store(0, SeqCst);
    }
    // tests: what the drug lord's death / the lab remote send to 47's Ground
    let req = REQ.swap(0, SeqCst);
    if req != 0 {
        let ground = scene_int(nv, b"HitmanGround\0") as u32 as usize;
        if req & 1 != 0 { send_ref(nv, hero, ground, b"DrugLordKilled\0"); }
        if req & 2 != 0 { send_ref(nv, hero, ground, b"ItemActivateConfirmed\0"); }
        if req & 4 != 0 { SNAPJ.store(jade_where(nv), SeqCst); }
        if req & 8 != 0 { crate::rating::set_scene_int(nv, b"ShowCutSequence\0", 1); }   // what an Indian guard's CheckHitmanForIdol sets
        return;
    }
    let lc41 = level_control(nv, hero, b"LevelControl4_1\0", VT_LC41);
    if lc41 != 0 {
        let mut played = false;
        bool_walk(nv, &mut |b, x| if b == b"CutSequenceHasPlayed" { played = x; });
        SNAP41.store(1 | (*((lc41 + LC41_PLAYED) as *const u8) as usize & 1) << 1 | (played as usize) << 2
            | ((scene_int(nv, b"ShowCutSequence\0") != 0) as usize) << 3 | ((scene_int(nv, b"lHasidol\0") != 0) as usize) << 4, SeqCst);
    }
    if MUTE.load(SeqCst) == 0 && OFF.load(SeqCst) == 0 { mirror(nv); mirror_rolls(nv); }
    let mut r = 0usize;
    for (k, (name, mname, _)) in ROLLS.iter().enumerate() {
        r |= (scene_int(nv, name) as usize & 0xff) << (8 * k) | (scene_int(nv, mname) as usize & 0xff) << (16 + 8 * k);
    }
    SNAPR.store(r, SeqCst);
    let lc43 = level_control(nv, hero, b"LevelControl4_3\0", VT_LC43);
    if lc43 == 0 { return; }
    let (lab, lord) = (*((lc43 + LC43_LAB) as *const u8) != 0, *((lc43 + LC43_LORD) as *const u8) != 0);
    let mut plane = PLANE_GEOM.load(SeqCst);
    if plane == 0 && lab && lord { plane = find_plane(nv); PLANE_GEOM.store(plane, SeqCst); }
    SNAP43.store(1 | (lab as usize) << 1 | (lord as usize) << 2 | ((plane != 0) as usize) << 3, SeqCst);
    if OFF.load(SeqCst) != 0 { return; }                             // (the snapshots above still run: tests --stock)
    if plane != 0 && plane_step(&mut *core::ptr::addr_of_mut!(PLANE), lab, lord, sus_now(nv)) {
        send_obj(nv, hero, plane, b"ActionShow\0");
        N_PLANE.fetch_add(1, SeqCst);
    }
}

/// The mirror ints for the bools that changed since the level's start (writes after the walk: the store's list must
/// not change under its iterator).
unsafe fn mirror(nv: &Nav) {
    let mut m = [([0u8; 48], false); MAX_KEEP + 8];
    let nm = mirrors(nv, &mut m);
    let base = &*core::ptr::addr_of!(BASE);
    let nb = BASE_N.load(SeqCst).min(MAXB);
    let mut w = [([0u8; 48], false); 16]; let mut nw = 0;
    let mut kept = nm;
    bool_walk(nv, &mut |name, v| {
        if nw >= w.len() || !keep_bool(name) { return; }
        let b = base[..nb].iter().find(|(n, _)| &n[..len0(n)] == name).map(|(_, x)| *x != 0);
        let mm = m[..nm].iter().find(|(n, _)| &n[..len0(n)] == name).map(|(_, x)| *x);
        if let Some(x) = mirror_want(v, b, mm, kept) {
            if let Some(mn) = mirror_name(name) { w[nw] = (mn, x); nw += 1; if mm.is_none() { kept += 1; } }
        }
    });
    for i in 0..nw { set_scene_int(nv, &w[i].0, w[i].1 as i32); N_WRITES.fetch_add(1, SeqCst); }
}

/// The level-start rolls into their mirror ints (each level holds its own roll only: scene_int is 0 for the others).
unsafe fn mirror_rolls(nv: &Nav) {
    for (name, mname, max) in ROLLS.iter() {
        if let Some(v) = roll_mirror_want(scene_int(nv, name), scene_int(nv, mname), *max) {
            set_scene_int(nv, mname, v); N_ROLL_W.fetch_add(1, SeqCst);
        }
    }
}

/// Start (lib.rs, after saves.rs's LevelControl hook): LevelControl2_1's and LevelControl1_4's Init. Only where the slot
/// holds this game version's function.
pub(crate) unsafe fn ss_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    VPROT = vprot as usize; FIC = fic;
    // the original first: once the slot is ours, a call may come at any time
    let s21 = rb(LC21_INIT_SLOT, PREF_BASE, dlc); let o21 = rb(LC21_INIT, PREF_BASE, dlc);
    if u32at(s21) == o21 { ORIG21 = o21; if !write(s21 as *mut u8, &(lc21_init as usize as u32).to_le_bytes(), vprot, fic) { ORIG21 = 0; } }
    let s14 = rb(LC14_INIT_SLOT, PREF_BASE, dlc); let o14 = rb(LC14_INIT, PREF_BASE, dlc);
    if u32at(s14) == o14 { ORIG14 = o14; if !write(s14 as *mut u8, &(lc14_init as usize as u32).to_le_bytes(), vprot, fic) { ORIG14 = 0; } }
}
/// C2_1: the level has rolled its warehouse; while a load runs, the save's goes over it. The guards' and dogs'
/// constructors, Ivan's start state and the gang car's route read it after this (they are made after the LevelControl).
unsafe extern "thiscall" fn lc21_init(this: usize, a: usize, b: usize) -> u32 {
    let f: unsafe extern "thiscall" fn(usize, usize, usize) -> u32 = core::mem::transmute(ORIG21);
    let r = f(this, a, b);
    if OFF.load(SeqCst) == 0 {
        if let (Some(nv), Some(v)) = (&NAV, sv_saved_int(b"RR_StRoll_Warehouse")) {
            if roll_ok(v, 3) { set_scene_int(nv, b"Warehouse\0", v); N_ROLL.fetch_add(1, SeqCst); }
        }
    }
    r
}
/// C1_4: while a load runs and its save holds the safe, the jade's SetRefPosition is redirected once (ss_setref).
unsafe extern "thiscall" fn lc14_init(this: usize, a: usize, b: usize) -> u32 {
    let f: unsafe extern "thiscall" fn(usize, usize, usize) -> u32 = core::mem::transmute(ORIG14);
    let r = f(this, a, b);
    *core::ptr::addr_of_mut!(ARM) = Arm::NEW;                     // a restart: whatever an earlier one armed is over
    PEND_SAFE.store(0, SeqCst);
    if OFF.load(SeqCst) == 0 {
        if let Some(o) = sv_saved_int(b"RR_StRoll_SafePosition") {
            if jade_spot(o).is_some() && setref_hook() {
                *core::ptr::addr_of_mut!(ARM) = Arm::arm(o);
                N_ROLL.fetch_add(1 << 8, SeqCst);
            }
        }
    }
    r
}
/// The stub's question for every SetRefPosition (any object, game thread): the ref to put on the stack instead, 0 = none.
/// Only the C1_4 jade (a ZITEM named FigureJade) while armed, once.
unsafe extern "C" fn ss_setref(this: usize) -> usize {
    let a = &mut *core::ptr::addr_of_mut!(ARM);
    if !a.on { return 0; }
    let Some(nv) = &NAV else { return 0 };
    let jade = ok(this, 0x74) && u32at(this) == rl(nv, VT_ITEM) && cstr_eq(obj_name(this), b"FigureJade\0".as_ptr() as usize);
    let Some(o) = jade_call(a, jade) else { return 0 };
    let Some(spot) = jade_spot(o) else { return 0 };
    let mut r = 0usize;
    for_objects(nv, &mut |t| {
        if r == 0 && ok(t, 0x74) && cstr_eq(obj_name(t), spot.as_ptr() as usize) && ok(t - 4, 8) {
            let x = u32at(t - 4);
            if x != 0 && obj_of(nv, x) == t { r = x; }
        }
    });
    if r != 0 { PEND_SAFE.store(o as usize, SeqCst); PEND_FRAMES.store(0, SeqCst); N_ROLL.fetch_add(1 << 16, SeqCst); }
    r
}
/// Tests (request 22): which of the four spots the jade (ZITEM FigureJade) lies nearest to - 1..4 | that distance in cm
/// << 8 (0 = no jade / no spot). Positions as saves.rs witems takes them: the object's +8 under its parent's +8.
unsafe fn jade_where(nv: &Nav) -> usize {
    let at = |t: usize| -> [f32; 3] {
        let p = u32at(t + 0x44);
        let pp = if ok(p, 0x14) { [f32at(p + 8), f32at(p + 12), f32at(p + 16)] } else { [0.0; 3] };
        [pp[0] + f32at(t + 8), pp[1] + f32at(t + 12), pp[2] + f32at(t + 16)]
    };
    let vi = rl(nv, VT_ITEM);
    let mut jade = None; let mut spots = [None; 4];
    for_objects(nv, &mut |t| {
        if !ok(t, 0x74) { return; }
        if u32at(t) == vi && cstr_eq(obj_name(t), b"FigureJade\0".as_ptr() as usize) { jade = Some(at(t)); }
        for k in 0..4 { if cstr_eq(obj_name(t), JADE_SPOTS[k].as_ptr() as usize) { spots[k] = Some(at(t)); } }
    });
    let Some(j) = jade else { return 0 };
    let mut best = (0usize, f32::MAX);
    for k in 0..4 {
        if let Some(q) = spots[k] {
            let d = (j[0] - q[0]) * (j[0] - q[0]) + (j[1] - q[1]) * (j[1] - q[1]) + (j[2] - q[2]) * (j[2] - q[2]);
            if d < best.1 { best = (k + 1, d); }
        }
    }
    if best.0 == 0 { return 0; }
    let mut r = best.1; let mut x = if r > 0.0 { r } else { 0.0 };   // sqrt (no_std): Newton
    if x > 0.0 { for _ in 0..30 { x = 0.5 * (x + r / x); } }
    r = x;
    best.0 | ((r as usize).min(0xff_ffff)) << 8
}
/// Every frame: after the redirect, SafePosition = the saved safe over the jade's own roll (it writes it right after).
unsafe fn safe_follow() {
    let pend = PEND_SAFE.load(SeqCst);
    if pend == 0 { return; }
    let Some(nv) = &NAV else { return };
    let (w, done) = safe_fix(pend as i32, scene_int(nv, b"SafePosition\0"));
    if let Some(v) = w { set_scene_int(nv, b"SafePosition\0", v); }
    if done || PEND_FRAMES.fetch_add(1, SeqCst) > 2 * ARM_FRAMES as usize { PEND_SAFE.store(0, SeqCst); }
}
/// Game thread: the SetRefPosition thunk through a stub (once, the first time a load needs it). true = in place.
/// Stub: pushad; push ecx; call ss_setref; add esp,4; test eax,eax; jz +4; mov [esp+0x24],eax (the first argument,
/// above pushad's 32 bytes and the return address); popad; mov eax,[ecx]; jmp [eax+0x54] - the thunk's own two
/// instructions, every register and the stack as the caller left them.
unsafe fn setref_hook() -> bool {
    if SETREF_HOOK.load(SeqCst) != 0 { return true; }
    let Some(nv) = &NAV else { return false };
    let site = rl(nv, SETREF_THUNK) as *mut u8;
    if VPROT == 0 || !ok(site as usize, 8) || core::slice::from_raw_parts(site, 5) != SETREF_BYTES { return false; }
    let va = export(module(b"kernel32.dll"), b"VirtualAlloc");
    if va == 0 { return false; }
    let valloc: FnVirtualAlloc = core::mem::transmute(va);
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return false; }
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x60, 0x51, 0xe8]);
    let at = mem as usize + c.n + 4;
    c.u32((ss_setref as usize).wrapping_sub(at));
    c.put(&[0x83, 0xc4, 0x04, 0x85, 0xc0, 0x74, 0x04, 0x89, 0x44, 0x24, 0x24, 0x61, 0x8b, 0x01, 0xff, 0x60, 0x54]);
    core::ptr::copy_nonoverlapping(c.b.as_ptr(), mem, c.n);
    let rel = (mem as usize).wrapping_sub(site as usize + 5) as u32;
    let mut j = [0xe9u8, 0, 0, 0, 0]; j[1..].copy_from_slice(&rel.to_le_bytes());
    if !write(site, &j, core::mem::transmute(VPROT), FIC) { return false; }
    SETREF_HOOK.store(1, SeqCst);
    true
}
