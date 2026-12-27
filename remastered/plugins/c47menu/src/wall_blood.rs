//! c47menu: blood on the wall behind a man who is shot (feature wall_blood; ini [WallBlood]; tasks/notes/wall-blood.md).
//!
//! The shot class's impact function 0x0fdd6a70 (thiscall(shot, hit record), ret 4; reached only through vtable slot
//! 0x0fec9db4) runs for every surface and person a bullet meets. The slot points at wb_impact: it notes a gun hit on a
//! living character and calls the original. Nothing is made there (the engine is in the middle of its shot update):
//! wb_frame, on the game thread between two frames, follows the bullet's line on from the hit up to ReachCm. The first
//! solid surface that takes bullet holes gets the stain; with none, the floor behind him (Floor=1).
//!
//! A stain is made like the engine's own blood pool (0x0fdfdb20): a ZSTDOBJ beside the surface in the same group, its
//! faces cut out of the surface's own polygons by 0x0fd8c270 (so flat, never past an edge, with the wall's lightmap),
//! handed to EngineData's decal manager (life and fading as every other decal; c47turn's DecalSeconds). The picture is
//! the game's BloodStain_01_nomip. Our own ring keeps at most Max of them, and a stain follows its surface when that
//! moves (a door). A level change, restart or load deletes them with the level's objects, like bullet holes.
//! The game's own blood switch (NoBlood: byte ZSysInterface+0x4d, tested by the impact function too) is obeyed.
use crate::*;
use crate::wall_math::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const RESOLVE: usize = 0x0fdf_3380;                    // ref -> object or 0 (fastcall)
const SLOT_IMPACT: usize = 0x0fec_9db4;
const IMPACT: usize = 0x0fdd_6a70;
const VT_ZSTDOBJ: usize = 0x0fec_46c8;
const VT_WEAPON: usize = 0x0fec_827c;                  // ZITEMGROUPWEAPON: type at +0xd9, its ammo group's ref at +0x134
const VT_AMMO: usize = 0x0fec_73d4;                    // ZITEMGROUPAMMO: kind at +0xe5 (1 = DART: blowpipe, knife, sword)
const F_SHOT: usize = 0x2;                             // geom flags (+0x3c): bullets test it
const F_THROUGH: usize = 0x4;                          // bullets fly on through it ...
const F_SOLID: usize = 0x10;                           // ... and through anything without this one (BlockSight)
const F_HIDDEN: usize = 0x4000;                        // the level's Invisible property (0x0fd83f70)
const NAME: &[u8] = b"WallBlood\0";
const MAXR: usize = 256;
const MAXQ: usize = 16;

static WB_ON: AtomicUsize = AtomicUsize::new(0);
static mut ORIG: usize = 0;
struct Cfg { reach: f32, size: f32, max: usize, floor: bool }
static mut CFG: Cfg = Cfg { reach: 250.0, size: 100.0, max: 96, floor: true };

#[derive(Clone, Copy)]
struct Hit { at: f64, victim: usize, pos: V3, dir: V3, zone: u32, dmg: f32 }
const NO_HIT: Hit = Hit { at: 0.0, victim: 0, pos: [0.0; 3], dir: [0.0; 3], zone: 0, dmg: 0.0 };
static mut QUEUE: [Hit; MAXQ] = [NO_HIT; MAXQ];
static mut NQ: usize = 0;
#[derive(Clone, Copy)]
struct Stain { dec: usize, surf: usize }               // refs; dec 0 = free
static mut RING: [Stain; MAXR] = [Stain { dec: 0, surf: 0 }; MAXR];
static mut HEAD: usize = 0;                            // the next slot = the oldest stain
static mut SCENE: usize = 0;
static mut PIC: usize = 0;                             // ref of the picture in this level
static mut RNG: Rng = Rng(0);
static CLEAR: AtomicUsize = AtomicUsize::new(0);       // tests: take every stain away at the next frame

/// Tests: [0] installed, [1] impacts seen, [2] gun hits on the living, [3] hits left out: blood switched off, [4] on a
/// body (dead / asleep), [5] not a gun, [6] queue full, [7] too old or a load; [8] wall stains, [9] floor stains,
/// [10] nothing near enough, [11] a surface that takes none, [12] objects made, [13] builder made nothing, [14] deleted
/// for the limit, [15] followed a moving surface, [16] alive now, [17] picture found, [18] most kilocycles in one
/// frame, [19] last stain's object ref, [20] its surface's ref, [21] last zone, [22] pellets merged, [23] the limit.
#[no_mangle]
pub static mut c47menu_wall_blood: [i32; 24] = [0; 24];
/// Tests: the last main stain: middle (0-2), surface normal (3-5), half width (6), stretch (7), distance from the hit
/// (8), the hit (9-11), the bullet's direction (12-14), the gun's damage (15).
#[no_mangle]
pub static mut c47menu_wall_blood_last: [f32; 16] = [0.0; 16];
/// Tests: why surfaces were refused (rays for the stain and its drops together): [0] taken, [1] no mesh, [2] a person,
/// [3] hidden, [4] an animated thing, [5] no faces, [6] no material, [7] glass / water / flesh, [8] material
/// "Undefined", [9] no normal, [10] seen from behind; the last refused one: [11] object ref, [12] polygon, [13] its flags,
/// [14] 100 x dot(normal, ray), [15] material pointer; [16] ref of what the last shot of a gun, knife or dart met.
#[no_mangle]
pub static mut c47menu_wall_blood_why: [i32; 17] = [0; 17];
/// Tests: the last shot: where it met something (0-2), its direction with the length of the ray (3-5), where it came from (6-8).
#[no_mangle]
pub static mut c47menu_wall_blood_met: [f32; 9] = [0.0; 9];
unsafe fn why(nv: &Nav, i: usize, o: usize, poly: u32, dt: f32, mat: usize) -> Option<V3> {
    let w = core::ptr::addr_of_mut!(c47menu_wall_blood_why) as *mut i32;
    *w.add(i) += 1; *w.add(11) = ref_of(nv, o) as i32; *w.add(12) = poly as i32; *w.add(13) = u32at(o + 0x3c) as i32;
    *w.add(14) = (dt * 100.0) as i32; *w.add(15) = mat as i32;
    None
}
unsafe fn dbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_wall_blood) as *mut i32).add(i) }
unsafe fn bump(i: usize) { *dbg(i) += 1; }

unsafe fn vf(o: usize, off: usize) -> usize { u32at(u32at(o) + off) }
unsafe fn res(nv: &Nav, r: usize) -> usize {
    if r == 0 || r == 0xffff_ffff { return 0; }
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    f(r)
}
/// An object's own ref ([obj-4]; not given yet: g_pSysMem vfunc 0x28(obj) makes it, as 0x0fdfe0df does).
unsafe fn ref_of(nv: &Nav, o: usize) -> usize {
    if u32at(o - 4) == 0 {
        let sm = u32at(nv.sysmem_var);
        let f: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(vf(sm, 0x28));
        f(sm, o);
    }
    u32at(o - 4)
}
unsafe fn is_kind(o: usize, k: u32) -> bool {
    let f: unsafe extern "thiscall" fn(usize, u32) -> u8 = core::mem::transmute(vf(o, 0x324));
    f(o, k) != 0
}
/// The class bits the engine tests ([obj+0x40] vfunc 0x14()): 0x200000 = has a mesh, 0x100000 = a group.
unsafe fn class_bits(o: usize) -> u32 {
    let c = u32at(o + 0x40);
    if !ok(c, 4) { return 0; }
    let f: unsafe extern "thiscall" fn(usize) -> u32 = core::mem::transmute(vf(c, 0x14));
    f(c)
}
unsafe fn vec_at(p: usize) -> V3 { [f32at(p), f32at(p + 4), f32at(p + 8)] }
unsafe fn point(o: usize, off: usize, p: &mut V3) {       // vfunc(V3*) in place
    let f: unsafe extern "thiscall" fn(usize, *mut f32) = core::mem::transmute(vf(o, off));
    f(o, p.as_mut_ptr());
}
/// (ZSysInterface, its engine data object, the scene) or None (no level yet).
unsafe fn engine(nv: &Nav) -> Option<(usize, usize, usize)> {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37d0) { return None; }
    let x = u32at(si + 0x59);
    if !ok(x, 0x110) { return None; }
    let sc = u32at(x + 0x10a);
    if !ok(sc, 0x48) || !ok(u32at(sc), 0x448) { return None; }
    Some((si, x, sc))
}
unsafe fn raw_time(si: usize) -> f64 { ((si + 0x37c5) as *const f64).read_unaligned() }
unsafe fn loading() -> bool { load_running(CK_PHASE.load(SeqCst), RS_STATE.load(SeqCst), SV_LOADING.load(SeqCst)) }

// ---------------------------------------------------------------- the hit
unsafe extern "thiscall" fn wb_impact(shot: usize, rec: usize) {
    note(shot, rec);                                      // before the original: the hit may kill him
    let f: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(ORIG);
    f(shot, rec);
}

/// A gun hit on a living character: keep what the stain needs. Changes nothing in the game.
unsafe fn note(shot: usize, rec: usize) {
    if WB_ON.load(SeqCst) == 0 { return; }
    let Some(nv) = &*core::ptr::addr_of!(NAV) else { return };
    bump(1);
    if !ok(shot, 0xdc) || !ok(rec, 0x49) { return; }
    let r = u32at(rec + 0x45);
    *(core::ptr::addr_of_mut!(c47menu_wall_blood_why) as *mut i32).add(16) = r as i32;
    let (p, d, o) = (vec_at(rec + 0x2c), vec_at(rec + 0xc), vec_at(rec));
    c47menu_wall_blood_met = [p[0], p[1], p[2], d[0], d[1], d[2], o[0], o[1], o[2]];
    let man = res(nv, r);
    if man == 0 || !ok(man, 4) { return; }
    let vt = u32at(man);
    let alive = if vt == rl(nv, VT_TLO) { ok(man, 0xa48) && *((man + 0x76e) as *const u8) != 1 }
        else if vt == rl(nv, VT_PLAYER) { ok(man, 0x3030) && ((man + 0x3024) as *const i32).read_unaligned() > 0 }
        else { return };
    if !alive { bump(4); return; }
    let Some((si, _, _)) = engine(nv) else { return };
    if loading() { bump(7); return; }
    if *((si + 0x4d) as *const u8) == 0 { bump(3); return; }
    let Some(dmg) = gun_damage(nv, u32at(shot + 0xc0)) else { bump(5); return };
    let Some(dir) = unit(vec_at(rec + 0xc)) else { return };
    let pos = vec_at(rec + 0x2c);
    if !pos.iter().all(|v| v.abs() < 1e7) { return; }     // also NaN
    let z: unsafe extern "thiscall" fn(usize, *mut u32, usize, usize) -> usize = core::mem::transmute(vf(man, 0x6c0));
    let mut out = [0u32; 2];
    z(man, out.as_mut_ptr(), rec + 0x2c, rec + 0xc);
    bump(2); *dbg(21) = out[0] as i32;
    push(Hit { at: raw_time(si), victim: r, pos, dir, zone: out[0], dmg });
}
/// Pellets of one shot (same man, same moment) are one hit: the worst zone, at the first pellet's place.
unsafe fn push(h: Hit) {
    let q = &mut *core::ptr::addr_of_mut!(QUEUE);
    for o in q[..NQ].iter_mut() {
        if o.victim == h.victim && o.at == h.at {
            if h.zone == 6 || (h.zone == 5 && o.zone != 6) { o.zone = h.zone; o.pos = h.pos; o.dir = h.dir; }
            o.dmg += h.dmg * 0.25;
            bump(22); return;
        }
    }
    if NQ >= MAXQ { bump(6); return; }
    q[NQ] = h; NQ += 1;
}
/// The near damage of the shot's weapon (item ref) when it is a gun: weapon type 1..4 and its ammunition is not DART
/// (the blowpipe is a type 2 weapon). None = knife, dart, syringe, anything thrown.
unsafe fn gun_damage(nv: &Nav, item: usize) -> Option<f32> {
    let it = res(nv, item);
    if it == 0 || !ok(it, 4) || !ok(u32at(it), 0x4c4) { return None; }
    let g: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(vf(it, 0x4c0));
    let w = g(it);
    if !ok(w, 0x150) || u32at(w) != rl(nv, VT_WEAPON) || !(1..=4).contains(&u32at(w + 0xd9)) { return None; }
    let am = res(nv, u32at(w + 0x134));
    if am == 0 || !ok(am, 0xe9) || u32at(am) != rl(nv, VT_AMMO) || u32at(am + 0xe5) <= 1 { return None; }
    let d: unsafe extern "thiscall" fn(usize, f32) -> f32 = core::mem::transmute(vf(w, 0x4e0));
    let v = d(w, 0.0);
    Some(if v > 0.0 && v < 1e4 { v } else { 0.0 })
}

// ---------------------------------------------------------------- the surface
struct Place { obj: usize, n: V3, p: V3 }
enum Look { Wall(Place), Refused, Nothing }

#[repr(align(8))]
struct Ray([u8; 0x100]);
/// The engine's bullet ray (scene vfunc 0x3c0(ray, 2, -1)) from a, `len` along unit d: object, polygon, point.
unsafe fn cast(nv: &Nav, scene: usize, a: V3, d: V3, len: f32) -> Option<(usize, u32, V3)> {
    let mut ray = Ray([0; 0x100]); let r = ray.0.as_mut_ptr();
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(a[i]);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(d[i] * len);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let f: unsafe extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 = core::mem::transmute(vf(scene, 0x3c0));
    if f(scene, r, 2, -1) & 0xff == 0 { return None; }
    let o = res(nv, u32at(r as usize + 0x45));
    if o == 0 || !ok(o, 0x80) { return None; }
    Some((o, u32at(r as usize + 0x40) as u32, vec_at(r as usize + 0x2c)))
}
/// `o` is `who` or hangs on him (his gun, his hat).
unsafe fn part_of(mut o: usize, who: usize) -> bool {
    for _ in 0..16 {
        if o == who { return true; }
        o = u32at(o + 0x44);
        if o == 0 || !ok(o, 0x48) { return false; }
    }
    false
}
unsafe fn hidden(mut o: usize) -> bool {
    for _ in 0..24 {
        if u32at(o + 0x3c) & F_HIDDEN != 0 { return true; }
        o = u32at(o + 0x44);
        if o == 0 || !ok(o, 0x48) { return false; }
    }
    false
}
/// First surface along the bullet's line from `a` that would stop a bullet, passing the man himself.
unsafe fn look(nv: &Nav, scene: usize, man: usize, a: V3, d: V3, len: f32) -> (Look, f32) {
    // the engine does the same for the shooter in 0x0fdd6f50: his Shot flag off during the ray
    let fl = (man + 0x3c) as *mut u32;
    let had = man != 0 && ok(man, 0x40) && fl.read_unaligned() as usize & F_SHOT != 0;
    if had { fl.write_unaligned(fl.read_unaligned() & !(F_SHOT as u32)); }
    let mut out = (Look::Nothing, 0.0);
    let mut at = 1.0f32;
    for _ in 0..6 {
        if at >= len { break; }
        let from = add(a, d, at);
        let Some((o, poly, p)) = cast(nv, scene, from, d, len - at) else { break };
        let far = dot(add(p, a, -1.0), d);
        let f = u32at(o + 0x3c);
        if (man != 0 && part_of(o, man)) || f & F_THROUGH != 0 || f & F_SOLID == 0 || f & F_HIDDEN != 0 {
            at = far.max(at) + 1.0; continue;
        }
        out = (match takes_blood(nv, o, poly, d) { Some(n) => Look::Wall(Place { obj: o, n, p }), None => Look::Refused }, far);
        break;
    }
    if had { fl.write_unaligned(fl.read_unaligned() | F_SHOT as u32); }
    out
}
unsafe fn name_like(nm: usize, pats: &[&[u8]]) -> bool { ok(nm, 1) && pats.iter().any(|p| crate::knives::name_has(nm, p)) }
/// A door leaf by its name: "...door...", "DDooor...", "Gate...", "D01" (level files, C1_2 / C1_4 / C3_1), not one of glass.
unsafe fn door_name(nm: usize) -> bool {
    if !ok(nm, 4) || name_like(nm, &[b"glass"]) { return false; }
    let c = *(nm as *const [u8; 3]);
    name_like(nm, &[b"door", b"dooor", b"gate"]) || (c[0] == b'D' && c[1].is_ascii_digit() && c[2].is_ascii_digit())
}
/// The surface's normal when blood may land there: scenery with a mesh, shown, of a known material that
/// is not glass, water or flesh, or a door.
unsafe fn takes_blood(nv: &Nav, o: usize, poly: u32, d: V3) -> Option<V3> {
    let no = |i: usize| why(nv, i, o, poly, 0.0, 0);
    if class_bits(o) & 0x20_0000 == 0 { return no(1); }
    if is_kind(o, 0x20_0027) || is_kind(o, 0x20_0006) { return no(2); }
    if hidden(o) { return no(3); }
    // [+0x50]+0x14 bit 0x10: set by the door group (0x0fcc90e0) and by things that are animated; the engine puts no bullet
    // hole on those, as its decals stay where they are. Ours follow (wb_frame), so a door takes blood; the rest does not.
    let nm = u32at(o + 0x34); let door = door_name(nm);
    let x = u32at(o + 0x50);
    if x != 0 && !door && (!ok(x, 0x18) || *((x + 0x14) as *const u8) & 0x10 != 0) { return no(4); }
    if u32at(o + 0x68) == 0 { return no(5); }
    let m: unsafe extern "thiscall" fn(usize, u32, u32) -> usize = core::mem::transmute(vf(o, 0x330));
    let mat = m(o, poly, 1);
    if mat == 0 {                                         // most doors have none; so have lamps' glow, marks and other helpers
        if !door { return why(nv, 6, o, poly, 0.0, mat); }
    } else {
        // Not asked: the material's hole picture (its vfunc 0xc). It was 0 for the stone wall and floor of C1_2 in every test
        // game (2026-12-26), so no wall took any blood as long as it was a condition.
        if !ok(mat, 0x1c) { return why(nv, 6, o, poly, 0.0, mat); }
        let m = u32at(mat + 0x18);
        if name_like(m, &[b"glass", b"water", b"flesh"]) || name_like(nm, &[b"water", b"river"]) { return why(nv, 7, o, poly, 0.0, mat); }
        if name_like(m, &[b"undefined"]) { return why(nv, 8, o, poly, 0.0, mat); }
    }
    let (mut p, mut n) = ([0.0f32; 3], [0.0f32; 3]);
    let f: unsafe extern "thiscall" fn(usize, *mut f32, *mut f32, u32) = core::mem::transmute(vf(o, 0x3c4));
    f(o, p.as_mut_ptr(), n.as_mut_ptr(), poly);
    let Some(n) = unit(n) else { return why(nv, 9, o, poly, 0.0, mat) };
    if dot(n, d) > -0.05 { return why(nv, 10, o, poly, dot(n, d), mat); }   // from behind, or along it
    why(nv, 0, o, poly, dot(n, d), mat);
    Some(n)
}

// ---------------------------------------------------------------- the stain
/// Texture handle of the game's small ragged splash, found as the pool finds its own (0x0fdfdb4b: scene variable
/// rMarkGroup = the group, vfunc 0x3fc(name, 0)); 0 = this level has none.
unsafe fn picture(nv: &Nav) -> usize {
    let mut pic = res(nv, PIC);
    if pic == 0 {
        PIC = 0; *dbg(17) = 0;
        let g = res(nv, scene_int(nv, b"rMarkGroup\0") as u32 as usize);
        if g == 0 || !ok(g, 0x80) || class_bits(g) & 0x10_0000 == 0 { return 0; }
        let f: unsafe extern "thiscall" fn(usize, *const u8, usize) -> usize = core::mem::transmute(vf(g, 0x3fc));
        pic = f(g, b"BloodStain_01_nomip\0".as_ptr(), 0);
        if pic == 0 || !ok(pic, 0x6c) || class_bits(pic) & 0x20_0000 == 0 { return 0; }
        PIC = ref_of(nv, pic); *dbg(17) = 1;
    }
    let t = u32at(pic + 0x68);
    if ok(t, 8) { u32at(t + 4) } else { 0 }
}
unsafe fn our_decal(nv: &Nav, r: usize) -> usize {
    let o = res(nv, r);
    if o == 0 || !ok(o, 0x80) || u32at(o) != rl(nv, VT_ZSTDOBJ) || !same_name(u32at(o + 0x34)) { 0 } else { o }
}
unsafe fn same_name(n: usize) -> bool { ok(n, NAME.len()) && same(n as *const u8, NAME) }
unsafe fn remove(o: usize) {
    let f: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(vf(o, 0x368));
    f(o, 1);
}
/// One decal object on `surf`: world corners, normal, middle. False = the builder found no polygon there.
unsafe fn build(nv: &Nav, x: usize, surf: usize, mut c: [V3; 4], n: V3, mid: V3, half: f32, tex: usize) -> bool {
    let par = u32at(surf + 0x44);
    if !ok(par, 0x48) || class_bits(par) & 0x10_0000 == 0 { return false; }
    let mk: unsafe extern "thiscall" fn(usize, *const u8, *const u8, usize) -> usize = core::mem::transmute(vf(par, 0x444));
    let o = mk(par, NAME.as_ptr(), b"ZSTDOBJ\0".as_ptr(), 0);
    if o == 0 { return false; }
    let fl: unsafe extern "thiscall" fn(usize, u32, u32) = core::mem::transmute(vf(o, 0x220));
    fl(o, 0, 0x17);                                       // not solid, not in the way of bullets, sight or loose items
    follow(o, surf);
    ((o + 0x60) as *mut u32).write_unaligned(0xff_ffff);
    for p in c.iter_mut() { point(surf, 0x1b0, p); }
    let (mut d, mut m) = ([-n[0], -n[1], -n[2]], mid);
    point(surf, 0x1c0, &mut d); point(surf, 0x1b0, &mut m);
    let b: unsafe extern "thiscall" fn(usize, usize, *const f32, *const f32, *const f32, f32, usize) -> u8 =
        core::mem::transmute(vf(o, 0x450));
    if b(o, surf, c.as_ptr() as *const f32, d.as_ptr(), m.as_ptr(), half, tex) == 0 { bump(13); remove(o); return false; }
    let r = ref_of(nv, o);
    let reg: unsafe extern "thiscall" fn(usize, usize, f32, i32, i32, usize, usize) = core::mem::transmute(vf(x, 4));
    reg(x, r, 1.0, -1, -1, 0, 1);
    let ring = &mut *core::ptr::addr_of_mut!(RING);
    let old = our_decal(nv, ring[HEAD].dec);
    if old != 0 { remove(old); bump(14); }
    ring[HEAD] = Stain { dec: r, surf: ref_of(nv, surf) };
    HEAD = (HEAD + 1) % CFG.max;
    bump(12);
    true
}
/// Same place and turn as the surface, in the same group (0x178 / 0x180 read, 0x14c / 0x148 set, as the pool does).
unsafe fn follow(o: usize, surf: usize) {
    let (mut p, mut m) = ([0.0f32; 3], [0.0f32; 9]);
    let gp: unsafe extern "thiscall" fn(usize, *mut f32) = core::mem::transmute(vf(surf, 0x178));
    let gm: unsafe extern "thiscall" fn(usize, *mut f32) = core::mem::transmute(vf(surf, 0x180));
    gp(surf, p.as_mut_ptr()); gm(surf, m.as_mut_ptr());
    let sp: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(vf(o, 0x14c));
    let sm: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(vf(o, 0x148));
    sp(o, p.as_ptr()); sm(o, m.as_ptr());
}
/// Position (+8, 3 floats) or turn (what +4 points at) differ. +4 is never 0: the constructor points an unturned object
/// at one shared identity block (0x0fd5f64d) and a turn gives it its own (0x0fd627ac), so an unturned door differs from a
/// turned one like any two. Only the first 6 of the 9 floats are compared: the setter 0x148 looks at no more (0x0fd62793).
unsafe fn moved(o: usize, surf: usize) -> bool {
    let (a, b) = (u32at(o + 4), u32at(surf + 4));
    let six = |p: usize| { let mut v = [0u32; 6]; for i in 0..6 { v[i] = u32at(p + 4 * i) as u32; } v };
    let at = |p: usize| [u32at(p + 8) as u32, u32at(p + 12) as u32, u32at(p + 16) as u32];
    at(o) != at(surf) || (a != b && ok(a, 36) && ok(b, 36) && turned(six(a), six(b)))
}

unsafe fn splash(nv: &Nav, x: usize, scene: usize, h: &Hit, pl: &Place, dist: f32, d: V3, floor: bool, tex: usize) {
    let r = &mut *core::ptr::addr_of_mut!(RNG);
    let (side, along, stretch) = axes(pl.n, d);
    let mut half = half_size(h.zone, h.dmg, dist, CFG.reach, CFG.size) * r.range(0.88, 1.12);
    if floor { half *= 0.85; }
    let turn = r.range(0.0, 6.283);
    let (s, c) = crate::meter::sincos(turn);
    let (cs, far) = corners(pl.p, side, along, half, stretch, s, c);
    if !build(nv, x, pl.obj, cs, pl.n, pl.p, far, tex) { return; }
    *dbg(19) = RING[(HEAD + CFG.max - 1) % CFG.max].dec as i32; *dbg(20) = ref_of(nv, pl.obj) as i32;
    let l = core::ptr::addr_of_mut!(c47menu_wall_blood_last) as *mut f32;
    for i in 0..3 { *l.add(i) = pl.p[i]; *l.add(3 + i) = pl.n[i]; *l.add(9 + i) = h.pos[i]; *l.add(12 + i) = h.dir[i]; }
    *l.add(6) = half; *l.add(7) = stretch; *l.add(8) = dist; *l.add(15) = h.dmg;
    bump(if floor { 9 } else { 8 });
    // a wall made of several meshes: the builder cuts the stain at the first one's border. The rest goes on the others
    let mut done = [pl.obj, 0, 0, 0]; let mut nd = 1;
    // (looked for at the corners, then nearer in: the raised strip where two door leaves meet is narrower than a stain)
    for i in 0..12 {
        if nd >= done.len() { break; }
        let q = add(pl.p, add(cs[i % 4], pl.p, -1.0), [1.0, 0.5, 0.2][i / 4]);
        if let Some(p2) = beside(nv, scene, pl, q) {
            if !done.contains(&p2) { done[nd] = p2; nd += 1; build(nv, x, p2, cs, pl.n, pl.p, far, tex); }
        }
    }
    // the drops round it, more of them the way the blood flew
    for _ in 0..drops(h.zone, h.dmg, r) {
        let (s, c) = crate::meter::sincos(r.range(0.0, 6.283));
        let out = far * r.range(0.75, 1.5) * (1.0 + 0.5 * dist / CFG.reach);
        let q = add(add(pl.p, side, s * out), along, c * out + half * (stretch - 1.0) * r.f());
        let Some((o, poly, p)) = cast(nv, scene, add(q, pl.n, 15.0), [-pl.n[0], -pl.n[1], -pl.n[2]], 30.0) else { continue };
        if dot(add(p, pl.p, -1.0), pl.n).abs() > 3.0 || u32at(o + 0x3c) & F_SOLID == 0 { continue; }
        let Some(n) = takes_blood(nv, o, poly, [-pl.n[0], -pl.n[1], -pl.n[2]]) else { continue };
        let (side, along, stretch) = axes(n, d);
        let (s, c) = crate::meter::sincos(r.range(0.0, 6.283));
        let (cs, far) = corners(p, side, along, (half * r.range(0.14, 0.34)).max(1.5), stretch, s, c);
        build(nv, x, o, cs, n, p, far, tex);
    }
}
/// The other mesh at point q of a stain on `pl`: facing the same way and at most 5 cm in front or behind, or none.
unsafe fn beside(nv: &Nav, scene: usize, pl: &Place, q: V3) -> Option<usize> {
    let d = [-pl.n[0], -pl.n[1], -pl.n[2]];
    let (o, poly, p) = cast(nv, scene, add(q, pl.n, 15.0), d, 30.0)?;
    if o == pl.obj || dot(add(p, pl.p, -1.0), pl.n).abs() > 5.0 || u32at(o + 0x3c) & F_SOLID == 0 { return None; }
    if dot(takes_blood(nv, o, poly, d)?, pl.n) < 0.98 { return None; }
    Some(o)
}

unsafe fn process(nv: &Nav, x: usize, scene: usize, h: &Hit) {
    let tex = picture(nv);
    if tex == 0 { return; }
    let man = res(nv, h.victim);
    let (l, dist) = look(nv, scene, man, h.pos, h.dir, CFG.reach);
    let room = match l {
        Look::Wall(p) => { splash(nv, x, scene, h, &p, dist, h.dir, false, tex); return; }
        Look::Refused => { bump(11); dist - 10.0 }        // glass, a door without a material, another man
        Look::Nothing => { bump(10); CFG.reach }
    };
    if !CFG.floor { return; }
    // down from a step behind him; the blood lands on the way there, so it is drawn out along the bullet's line
    let from = add(h.pos, h.dir, room.clamp(0.0, 70.0));
    if let (Look::Wall(p), _) = look(nv, scene, man, from, [0.0, -1.0, 0.0], 220.0) {
        let Some(d) = unit([h.dir[0], h.dir[1].min(0.0) - 1.0, h.dir[2]]) else { return };
        if dot(d, p.n) < -0.05 { splash(nv, x, scene, h, &p, root(dot(add(p.p, h.pos, -1.0), add(p.p, h.pos, -1.0))), d, true, tex); }
    }
}

/// Once per frame on the game thread (overlay.rs).
pub(crate) unsafe fn wb_frame() {
    if WB_ON.load(SeqCst) == 0 { return; }
    let Some(nv) = &*core::ptr::addr_of!(NAV) else { return };
    let clear = CLEAR.swap(0, SeqCst) != 0;
    if NQ == 0 && *dbg(16) == 0 { return; }
    if loading() { *dbg(7) += NQ as i32; NQ = 0; return; }
    let Some((si, x, scene)) = engine(nv) else { NQ = 0; return };
    let t0 = core::arch::x86::_rdtsc();
    if scene != SCENE { SCENE = scene; PIC = 0; }         // another level: old refs no longer resolve
    let mut live = 0;
    let ring = core::ptr::addr_of_mut!(RING) as *mut Stain;  // no reference kept: process() below writes it too
    for i in 0..CFG.max {
        let s = &mut *ring.add(i);
        if s.dec == 0 { continue; }
        let o = our_decal(nv, s.dec);
        if o == 0 { s.dec = 0; continue; }                // faded out, or gone with its level
        let w = res(nv, s.surf);
        if clear || w == 0 || !ok(w, 0x48) || hidden(w) { remove(o); s.dec = 0; continue; }
        if moved(o, w) { follow(o, w); bump(15); }
        live += 1;
    }
    if NQ > 0 {                                           // one hit a frame, the oldest first
        let q = &mut *core::ptr::addr_of_mut!(QUEUE);
        let h = q[0];
        for i in 1..NQ { q[i - 1] = q[i]; }
        NQ -= 1;
        let age = raw_time(si) - h.at;
        if (0.0..0.5).contains(&age) {
            (*core::ptr::addr_of_mut!(RNG)).0 ^= t0 as u32;
            process(nv, x, scene, &h);
            live = (0..CFG.max).filter(|&i| (*ring.add(i)).dec != 0).count() as i32;
        } else { bump(7); }
    }
    *dbg(16) = live;
    let kc = (core::arch::x86::_rdtsc().wrapping_sub(t0) >> 10) as i32;
    if kc > *dbg(18) { *dbg(18) = kc; }
}

/// Tests: a hit as if the engine had reported it: p = position, direction (6 floats), zone, damage; victim ref or 0.
#[no_mangle]
pub extern "system" fn c47menu_wall_blood_hit(p: *const f32, zone: u32, victim: usize) -> usize {
    unsafe {
        let Some(nv) = &*core::ptr::addr_of!(NAV) else { return 0 };
        if WB_ON.load(SeqCst) == 0 || !ok(p as usize, 28) { return 0; }
        let Some((si, _, _)) = engine(nv) else { return 0 };
        let a = p as usize;
        let Some(dir) = unit(vec_at(a + 12)) else { return 0 };
        push(Hit { at: raw_time(si), victim, pos: vec_at(a), dir, zone, dmg: f32at(a + 24) });
        1
    }
}

/// Tests: every stain is taken away at the next frame.
#[no_mangle]
pub extern "system" fn c47menu_wall_blood_clear() -> usize { CLEAR.store(1, SeqCst); WB_ON.load(SeqCst) }

/// At start: ini [WallBlood], then the shot class's impact slot (only if it still holds this game version's function).
pub(crate) unsafe fn wb_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let gpi = export(module(b"kernel32.dll"), b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let g = |key: &[u8], d: i32| f(b"WallBlood\0".as_ptr(), key.as_ptr(), d as _, ini) as i32;
    if g(b"Enabled\0", 0) == 0 { return; }
    CFG = Cfg { reach: g(b"ReachCm\0", 250).clamp(50, 1000) as f32, size: g(b"Size\0", 100).clamp(20, 300) as f32,
                max: g(b"Max\0", 96).clamp(8, MAXR as i32) as usize, floor: g(b"Floor\0", 1) != 0 };
    *dbg(23) = CFG.max as i32;
    let slot = rb(SLOT_IMPACT, PREF_BASE, dlc);
    let old = (slot as *const u32).read_unaligned() as usize;
    if old != rb(IMPACT, PREF_BASE, dlc) { return; }      // unknown version, or somebody else's hook
    ORIG = old;
    if !write(slot as *mut u8, &(wb_impact as usize as u32).to_le_bytes(), vprot, fic) { return; }
    *dbg(0) = 1;
    WB_ON.store(1, SeqCst);
}
