//! c47menu: throwing knives (feature `knives`, ini [Knives] Enabled=1, default off; tasks/notes/throwing-knives.md).
//!
//! Blood Money (exe ZHitmanActionThrowItem, M11 0x10061651 = Eve) throws real knife objects along a ballistic arc
//! (knifethrower.cpp 0x5be5a0). C47 has no throw code at all (the Shuriken was cut before code). Stage 1 was an
//! invisible knife, like coin.rs's coin; stage 2 adds line of sight, the engine's own knife kill (ragdoll, credit),
//! the knife landing at the victim (Visible), 47's swing clip at the throw (ThrowAnim) and a sound call (Sound).
//!
//! Player: the throw key ([Knives] Key, VK, default 84 = T) with a knife in hand (NeedKnife=1) picks the living
//! character nearest 47's facing line within RangeCm and ConeDeg; after the flight (distance / SpeedCmS, game time)
//! he gets the script event Msg_InstantDeath, posted the way coin.rs posts Msg_Sound ([[sysi]+0x38fd] vfunc 0x64(brain
//! [tlo+0xa43], name, &event)). being.sdl's handler reads no event fields: iDead, iHitPoints = -1, BecomeRagDoll,
//! Dead state (the head-shot path). The name is the engine's own string 0x0fedf364 (its sender: 0x0fdf53a8).
//!
//! Enemy (the airport mission's Kim Bo): his level script sets scene int RR_KnifeThrower = iRefThis on aggro (0 =
//! stop). While that names a living character and 47 is MinCm..MaxCm away (Eve never throws under 1.5 m), he throws
//! every RR_KnifeCadenceMs (default CadenceMs): after the flight 47 loses RR_KnifeDamage hitpoints (default Damage;
//! armour first), unless he moved more than DodgeCm sideways from where the knife was aimed. RR_KnifeCount knives
//! (default Count, -1 = endless); RR_KnifeLeft reports what is left, RR_KnifeThrowNow = 1 at each throw (for his
//! script's throw animation, stage 2). ONE thrower at a time: one scene int, one state; the last ref set wins and a new
//! ref starts a fresh knife count.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const INSTANT_DEATH: usize = 0x0fed_f364;                   // "Msg_InstantDeath" (the engine's own string)
const RESOLVE: usize = 0x0fdf_3380;                         // ref -> object (fastcall, ecx = ref)
pub(crate) static KN_ON: AtomicUsize = AtomicUsize::new(0);
static KN_KEY: AtomicUsize = AtomicUsize::new(84);
static KN_REQ: AtomicUsize = AtomicUsize::new(0);           // key presses not yet handled
static mut KN_NEED_KNIFE: bool = true;
static mut KN_RANGE: f32 = 1500.0;
static mut KN_COS: f32 = 0.985;                             // cos(ConeDeg)
static mut KN_SPEED: f32 = 2000.0;                          // cm/s
// player knife in flight
static mut KN_TARGET: usize = 0;
static mut KN_LAND_AT: f32 = -1.0;
// enemy thrower
static mut EN_MIN: f32 = 150.0;
static mut EN_MAX: f32 = 1500.0;
static mut EN_CADENCE: f32 = 1.6;
static mut EN_DAMAGE: i32 = 35;
static mut EN_COUNT: i32 = 6;
static mut EN_DODGE: f32 = 100.0;
static mut EN_REF: i32 = 0;
static mut EN_LEFT: i32 = 0;
static mut EN_NEXT: f32 = 0.0;
static mut EN_LAND_AT: f32 = -1.0;
static mut EN_AIM: [f32; 3] = [0.0; 3];
static mut EN_FROM: [f32; 3] = [0.0; 3];

/// Tests: [0] player throws, [1] player kills (event posted), [2] refused (no knife / no target), [3] enemy throws,
/// [4] enemy hits, [5] enemy misses (dodged), [6] last distance cm, [7] installed, [8] enemy knives left,
/// [9] last enemy damage dealt, [10] enemy skipped (too close / too far) frames, [11] last kill path (1 = the
/// event, 2 = Die native), [12] last player target (track-link object), [13] player
/// candidates skipped behind a wall, [14] enemy throws held back by a wall, [15] LOS probe result (see
/// c47menu_knife_los), [16] / [17] the last ray's hit distance / length (f32 bits), [18] kills by the engine's knife hit,
/// [19] the held knife's weapon ref at the last throw (0 = none: the script event + Die fallback)
#[no_mangle]
pub static mut c47menu_knives: [u32; 28] = [0; 28];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_knives) as *mut u32).add(i) }

/// Window hook: the throw key pressed (first press, not a repeat). Never eats the key.
pub(crate) unsafe fn kn_key(msg: u32, wp: usize, lp: isize) {
    if KN_ON.load(SeqCst) == 0 || msg != 0x0100 || lp & (1 << 30) != 0 { return; }
    if crate::throw_any::TA_ON.load(SeqCst) != 0 { return; }      // throw_any (hold G) replaces the T throw (owner design, playtest 017)
    if wp == KN_KEY.load(SeqCst) { KN_REQ.fetch_add(1, SeqCst); }
}

/// Test export: make this track-link object a thrower as if his script had set RR_KnifeThrower (0 = stop). Tests
/// can't set scene ints from outside; the scene-int path differs only in how the thrower is found (thrower()).
static EN_TEST: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_knife_test_thrower(tlo: usize) -> usize { EN_TEST.store(tlo, SeqCst); KN_ON.load(SeqCst) }

/// Test export: 1 = 47 holds a knife (holding_knife), | 2 if its weapon ref was found (held_knife_ref).
#[no_mangle]
pub extern "system" fn c47menu_knife_held() -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        let h = hero(nv);
        if h == 0 { return 0; }
        (holding_knife(nv, h) as usize) | ((held_knife_ref(nv, h) != 0) as usize) << 1
    }
}

/// Test export (diagnosis): the names holding_knife reads, "item|group|tTYPE rFOUND" into `out` (cap bytes); returns length.
#[no_mangle]
pub extern "system" fn c47menu_knife_held_names(out: *mut u8, cap: usize) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        let h = hero(nv);
        let mut n = 0usize;
        let mut put = |nm: usize| {
            let mut i = 0;
            while ok(nm, 1) && i < 47 && ok(nm + i, 1) && *((nm + i) as *const u8) != 0 && n + 1 < cap {
                *out.add(n) = *((nm + i) as *const u8); n += 1; i += 1;
            }
            if n + 1 < cap { *out.add(n) = b'|'; n += 1; }
        };
        let it = if h != 0 && ok(h, 0x50) { u32at(h + 0x4c) } else { 0 };
        put(if ok(it, 0x38) { u32at(it + 0x34) } else { 0 });
        let (r, g) = held_group(nv, h);
        put(if g != 0 { u32at(g + 0x34) } else { 0 });
        let ty = if g != 0 { (u32at(g + 0xd9) & 0xff) as u8 } else { 0xff };
        let txt = [b't', b'0' + ty / 100 % 10, b'0' + ty / 10 % 10, b'0' + ty % 10, b' ', b'r', if r != 0 { b'1' } else { b'0' }];
        for &c in txt.iter() { if n + 1 < cap { *out.add(n) = c; n += 1; } }
        if n < cap { *out.add(n) = 0; }
        n
    }
}

/// Test export: throw now (as the key does).
#[no_mangle]
pub extern "system" fn c47menu_knife_throw() -> usize { KN_REQ.fetch_add(1, SeqCst); KN_ON.load(SeqCst) }

pub(crate) unsafe fn name_has(nm: usize, pat: &[u8]) -> bool {
    if !ok(nm, 2) { return false; }
    let mut name = [0u8; 64]; let mut n = 0;
    while n < 63 && ok(nm + n, 1) && *((nm + n) as *const u8) != 0 { name[n] = *((nm + n) as *const u8); n += 1; }
    name[..n].windows(pat.len()).any(|w| w.eq_ignore_ascii_case(pat))
}

/// 47's weapon in hand: the item [hero+0x4c] ('Item'), its group ref at item+0xb9 resolving to a ZITEMGROUPWEAPON
/// (vtable 0x0fec827c) - firemode.rs's way. The group carries the weapon type at +0xd9 (6 = knives, 5 = syringe;
/// re-weapons-knife.md). Returns (group ref, group) or (0, 0). (Test 2026-12-06 02:25: [[hero+0x4c]+0x70] and the
/// item's +0x34 named nothing while the item menu showed ClosecombatKnifePentagon in hand.)
const VT_WEAPON_GROUP: usize = 0x0fec_827c;
const ITEM_GROUP_REF: usize = 0xb9;
pub(crate) unsafe fn held_group(nv: &Nav, h: usize) -> (usize, usize) {
    let it = if ok(h, 0x50) { u32at(h + 0x4c) } else { 0 };
    if !ok(it, 0x104) { return (0, 0); }
    let r = u32at(it + ITEM_GROUP_REF);
    if r == 0 { return (0, 0); }
    let g = obj_of_ref(nv, r);
    if ok(g, 0x13c) && u32at(g) == rl(nv, VT_WEAPON_GROUP) { (r, g) } else { (0, 0) }
}
/// Is 47 holding a knife (or the cut Shuriken)? Weapon type 6, or a knife-like group name.
unsafe fn holding_knife(nv: &Nav, h: usize) -> bool {
    let (_, g) = held_group(nv, h);
    if g == 0 { return false; }
    let nm = u32at(g + 0x34);
    u32at(g + 0xd9) & 0xff == 6 || name_has(nm, b"knife") || name_has(nm, b"shuriken") || name_has(nm, b"cleaver")
}

unsafe fn pos_of(t: usize) -> Option<[f32; 3]> {
    crate::sedative::world_spot(t)   // world spot (vfunc 0x190): his group's +8 is parent-space (C1_4's CenterRoom men, ~22 m off; Antigravity 12-25)
}
// Line of sight (stage 2): the scene's ray cast, as first_person.rs fp_clamp_ray / cursor_aim.rs ca_pick call it:
// scene = [[[g_pSysInterface import]]+0x59]+0x10a; vfunc 0x3c0(ray, mask, -1) (test_signatures covers it); ray block
// 0x100 bytes: origin +0, delta +0xc, f64 1.0 at +0x38, byte 1 at +0x44; low byte of the result != 0 = hit, the hit
// point at +0x2c. Mask: FirstPersonWallMask 5 also hits things bullets pass (re-weapons-syringe-coin.md), so [Knives]
// LosMask (default 2, cursor_aim's) is tunable. From chest to chest (LOS_Y above the feet); a hit within LOS_SLACK of
// the far end is the target's own body = clear.
static mut KN_LOS: bool = true;
static mut KN_LOS_MASK: i32 = 2;
const LOS_Y: f32 = 140.0;
const LOS_SLACK: f32 = 80.0;
const LOS_START: f32 = 100.0;
static mut KN_RAY: [u8; 0x100] = [0; 0x100];
static mut KN_LAST_LEN: f32 = 0.0;                       // tests: the last ray's length and hit distance (-1 = none)
static mut KN_LAST_HIT: f32 = -1.0;
/// Some(true) = clear, Some(false) = a wall in between, None = no scene (then the throw is allowed).
unsafe fn los_clear(nv: &Nav, a: [f32; 3], b: [f32; 3]) -> Option<bool> {
    let iat = rl(nv, SYS_IAT);
    if !ok(iat, 4) { return None; }
    let si = u32at(u32at(iat));
    if !ok(si, 0x60) { return None; }
    let x = u32at(si + 0x59);
    if !ok(x, 0x110) { return None; }
    let scene = u32at(x + 0x10a);
    if !ok(scene, 4) || !ok(u32at(scene), 0x3c4) { return None; }
    let a = [a[0], a[1] + LOS_Y, a[2]];
    let b = [b[0], b[1] + LOS_Y, b[2]];
    let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    let len = sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
    if len < 1.0 { return Some(true); }
    // past the thrower's own body: from 50 cm the ray hit 47 himself at 57-63 cm when he faced away from the target
    // (test 2026-12-06 02:06, probe hit/len 63/338); a wall closer than this is not seen (it would stop his arm anyway)
    let start = LOS_START.min(len * 0.5);
    let r = core::ptr::addr_of_mut!(KN_RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(a[i] + d[i] / len * start);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(d[i] / len * (len - start));
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 = core::mem::transmute(u32at(u32at(scene) + 0x3c0));
    KN_LAST_LEN = len; KN_LAST_HIT = -1.0;
    if cast(scene, r, KN_LOS_MASK, -1) & 0xff == 0 { return Some(true); }
    let h = [(r.add(0x2c) as *const f32).read_unaligned(), (r.add(0x30) as *const f32).read_unaligned(),
             (r.add(0x34) as *const f32).read_unaligned()];
    let hd = sqrt((h[0] - a[0]) * (h[0] - a[0]) + (h[1] - a[1]) * (h[1] - a[1]) + (h[2] - a[2]) * (h[2] - a[2]));
    KN_LAST_HIT = hd;
    Some(hd >= len - LOS_SLACK)
}
/// Test export: queue a line-of-sight probe between two points (f32 bits; feet positions, the chest height is added).
/// It runs on the game thread in the next kn_frame: called from the test's remote thread the ray said "blocked" for
/// everything (test_throwing_knives 2026-12-06 01:30) while the game thread's throws saw clear. Result in
/// c47menu_knives[15]: 0 = pending, 1 = blocked, 2 = clear, 3 = no scene.
static mut KN_PROBE: [f32; 6] = [0.0; 6];
static KN_PROBE_REQ: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_knife_los(ax: u32, ay: u32, az: u32, bx: u32, by: u32, bz: u32) -> usize {
    unsafe {
        let f = f32::from_bits;
        KN_PROBE = [f(ax), f(ay), f(az), f(bx), f(by), f(bz)];
        *dbg(15) = 0;
        KN_PROBE_REQ.store(1, SeqCst);
        KN_ON.load(SeqCst)
    }
}
unsafe fn run_probe(nv: &Nav) {
    if KN_PROBE_REQ.swap(0, SeqCst) == 0 { return; }
    let p = KN_PROBE;
    let r = los_clear(nv, [p[0], p[1], p[2]], [p[3], p[4], p[5]]);
    *dbg(16) = KN_LAST_HIT.to_bits(); *dbg(17) = KN_LAST_LEN.to_bits();
    *dbg(15) = match r { Some(false) => 1, Some(true) => 2, None => 3 };
}

unsafe fn alive_char(nv: &Nav, t: usize) -> bool {
    ok(t, 0xa48) && u32at(t) == rl(nv, VT_TLO) && *((t + 0x76e) as *const u8) != 1 && u32at(t + 0xa43) != 0   // ok() first: kept pointers
}
unsafe fn hero_pos(h: usize) -> [f32; 3] { [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)] }

/// Post a script event to a character's brain (coin.rs's call).
unsafe fn post(nv: &Nav, t: usize, name_va: usize, ev: &[u32; 8]) -> bool {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return false; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return false; }
    let brain = u32at(t + 0xa43);
    if brain == 0 { return false; }
    let f: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    f(mgr, brain, rl(nv, name_va), ev.as_ptr());
    true
}

/// Game thread, every frame.
pub(crate) unsafe fn kn_frame() {
    if KN_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let now = sus_now(nv);
    run_probe(nv);
    player(nv, now);
    check_kill(nv, now);
    enemy(nv, now);
}

unsafe fn player(nv: &Nav, now: f32) {
    if KN_REQ.swap(0, SeqCst) != 0 && KN_LAND_AT < 0.0 {
        let h = hero(nv);
        if h == 0 || !ok(h, 0x8f4) || (KN_NEED_KNIFE && !holding_knife(nv, h)) { *dbg(2) += 1; }
        else {
            // 47's matrix (+0x8c4) row 0 points backwards along his facing (coin.rs)
            let (fx, fz) = (-f32at(h + 0x8c4), -f32at(h + 0x8cc));
            let l = sqrt(fx * fx + fz * fz).max(0.001);
            let (fx, fz) = (fx / l, fz / l);
            let hp = hero_pos(h);
            let (mut best, mut bd) = (0usize, KN_RANGE);
            for_objects(nv, &mut |t| {
                if !alive_char(nv, t) { return; }
                let p = match pos_of(t) { Some(p) => p, None => return };
                let (dx, dy, dz) = (p[0] - hp[0], p[1] - hp[1], p[2] - hp[2]);
                let d = sqrt(dx * dx + dz * dz);
                if d < 50.0 || d > bd || dy.abs() > 300.0 { return; }   // 47 himself has no brain; 50 cm keeps clear
                if (dx * fx + dz * fz) / d < KN_COS { return; }
                if KN_LOS && los_clear(nv, hp, p) == Some(false) { *dbg(13) += 1; return; }   // behind a wall
                best = t; bd = d;
            });
            if best == 0 { *dbg(2) += 1; }
            else {
                KN_WREF = held_knife_ref(nv, h);
                *dbg(19) = KN_WREF as u32;
                if KN_ANIM { throw_anim(h); }
                if KN_SOUND { throw_sound(nv, best); }   // characters only: 47's vtable 0x8e4 is another function
                if KN_VISIBLE_ON.load(SeqCst) != 0 && KN_WREF != 0 {
                    if let Some(p) = pos_of(best) { drop_knife(nv, h, KN_WREF, hp, p); }
                }
                KN_TARGET = best; *dbg(12) = best as u32; KN_LAND_AT = now + bd / KN_SPEED;
                *dbg(0) += 1; *dbg(6) = bd as u32;
            }
        }
    }
    if KN_LAND_AT < 0.0 { return; }
    if now + 5.0 < KN_LAND_AT { KN_LAND_AT = -1.0; return; }   // the clock went back (a load): drop it
    if now < KN_LAND_AT { return; }
    KN_LAND_AT = -1.0;
    let t = KN_TARGET; KN_TARGET = 0;
    if !alive_char(nv, t) { return; }                           // died / unloaded in the meantime
    // the engine's own knife hit, when 47's knife is known (KN_WREF, taken at the throw); else the script event
    if KN_WREF != 0 && knife_hit(nv, t, KN_WREF) { *dbg(1) += 1; *dbg(18) += 1; }
    else if post(nv, t, INSTANT_DEATH, &[0; 8]) { *dbg(1) += 1; }
    if KN_DIE_FALLBACK { KN_CHECK = t; KN_CHECK_AT = now + 0.25; }
}

// The real knife kill (stage 2): the track-link object's message handler 0x0fdf34d0 (thiscall(tlo, id, block), ret 8)
// with its ProjectileHit id [tlo+0x899] and a block with no hit info: shooter ref = scene int HitmanGround (+8), weapon
// ref (+0xc) - sedative.rs c47menu_syringe_test_hit's call. For a knife (weapon +0xd9 == 6) and no hit info the
// conversion 0x0fdfe170 gives damage -2 (re-weapons-knife.md): being.sdl's instant death - Strangulated (a fall clip),
// then Killed (CheckBecomeRagDoll) and Dead, which sends ActorDeadRef to 47 and KillPerson to LevelControl (credit,
// objectives) - all of which the Die native skips. Posting Msg_InstantDeath ourselves did nothing (test 2026-12-06
// 01:49, --nofallback: the guard never moved).
const TLO_MSG: usize = 0x0fdf_34d0;
static mut KN_WREF: usize = 0;
unsafe fn knife_hit(nv: &Nav, t: usize, wref: usize) -> bool {
    if !ok(t, 0x900) { return false; }
    let w = obj_of_ref(nv, wref);
    if !ok(w, 0xe0) || u32at(w + 0xd9) != 6 { return false; }
    let blk: [u32; 8] = [0, 0, scene_int(nv, b"HitmanGround\0") as u32, wref as u32, 0, 0, 0, 0];
    let h: unsafe extern "thiscall" fn(usize, u32, *const u32) -> u32 = core::mem::transmute(rl(nv, TLO_MSG));
    h(t, u32at(t + 0x899) as u32, blk.as_ptr());
    true
}
// The visible knife (stage 2, [Knives] Visible=1): the thrown knife leaves 47's hand and ends up at the victim, where
// it can be picked up again. 47's own drop (MSG_DROPITEM, saves.rs hero_item_msg) with drop_spot.rs's hook choosing
// where it falls (ds_expect: the world position the drop sets once before the item's rigid body wakes; DS_LIFT cm
// over it). The drop lets go a moment later, so the knife shows up at the victim after the hit, not along the flight.
// The dropped wrapper: 47's inventory wrapper of the held weapon group (wrapper +0xb9 == the group ref; the item in
// hand [h+0x4c] first). dbg[20] drops sent, [21] how the wrapper was found (1 = the item in hand, 2 = inventory).
// The throw sound ([Knives] Sound=1): the scripts' PlaySound native (HitmanDlc 0x0fdff5d0 = actor vfunc 0x8e4(name
// pattern), ret 4; 0x0fdfc500 looks the pattern up in the actor's sound list [a+0x8c1] and plays it in 3D at him,
// returning the sound's ref, 0 if nothing matched). The cut Shuriken's Shuriken_Throwing.wav is in every level's sound
// list (throwing-knives.md). Played at the victim for 47's throws (47 has no PlaySound), at the thrower for Kim Bo's.
// So far 47 and C1_2's guards have no sound list (0), so nothing plays yet. dbg[22] = the last call's returned ref (0 = no match), dbg[23] = calls.
static mut KN_SOUND: bool = true;
const KN_SOUND_NAME: &[u8] = b"*Shuriken_Throwing*\0";
// ONLY on a character (TLO vtable): the hero's vtable slot 0x8e4 is a different function (0x0fdeb5a0, 5 args;
// test_signatures 2026-12-06), so calling it with one argument would wreck the stack.
unsafe fn throw_sound(nv: &Nav, a: usize) -> bool {
    if !ok(a, 0x8c5) || u32at(a) != rl(nv, VT_TLO) || !ok(u32at(a + 0x8c1), 0x10) { return false; }
    let f: unsafe extern "thiscall" fn(usize, *const u8) -> u32 = core::mem::transmute(u32at(u32at(a) + 0x8e4));
    *dbg(22) = f(a, KN_SOUND_NAME.as_ptr());
    *dbg(23) += 1;
    true
}

// The throw animation ([Knives] ThrowAnim=1): C47's own knife swing, first segment. 47's stab 0x0fde8750 plays his
// knife clip handle [h+0x2e29] with vfunc 0x52c(handle, 1, f64 from, f64 to, f64 0, f64 speed 1.0), one of three
// frame windows (49-72, 75-100, 100-129) chosen by [h+0x2e99] % 3, then locks him (bit 0x8000000 in [h+0x3034]) until
// an unlock frame. Here only the clip, no lock-out: an overhand slash of the right arm reads as the throw.
// (BM's own UB_Throw_Item_Release_Straight would need an anm port: later.) dbg[24] = clips started.
static mut KN_ANIM: bool = true;
const H_KNIFE_CLIP: usize = 0x2e29;
unsafe fn throw_anim(h: usize) {
    if !ok(h, 0x3030) || !ok(u32at(h), 0x530) { return; }
    let clip = u32at(h + H_KNIFE_CLIP);
    if !ok(clip, 4) { return; }
    let f: unsafe extern "thiscall" fn(usize, usize, u32, f64, f64, f64, f64) = core::mem::transmute(u32at(u32at(h) + 0x52c));
    f(h, clip, 1, 49.0, 72.0, 0.0, 1.0);
    *dbg(24) += 1;
}

pub(crate) static KN_VISIBLE_ON: AtomicUsize = AtomicUsize::new(0);
const KN_DROP_BACK: f32 = 50.0;                              // cm short of the victim, towards 47 (not inside him)
unsafe fn drop_knife(nv: &Nav, h: usize, gref: usize, from: [f32; 3], to: [f32; 3]) {
    if !hero_ids_ok(nv, h) { return; }
    let mut ws = [0usize; crate::checkpoint::INV_MAX];
    let k = inventory(nv, h, &mut ws);
    let it = u32at(h + 0x4c);
    let mine = |w: usize| ok(w, 0x104) && u32at(w + ITEM_GROUP_REF) == gref;
    let (w, how) = if (0..k).any(|i| ws[i] == it) && mine(it) { (it, 1) }
        else { match (0..k).find(|&i| mine(ws[i])) { Some(i) => (ws[i], 2), None => return } };
    if !ok(w - 4, 4) { return; }
    let (dx, dz) = (from[0] - to[0], from[2] - to[2]);
    let l = sqrt(dx * dx + dz * dz).max(0.001);
    let b = KN_DROP_BACK.min(l * 0.5);
    ds_expect(w, [to[0] + dx / l * b, to[1], to[2] + dz / l * b]);
    if hero_item_msg(nv, h, b"MSG_DROPITEM\0", u32at(w - 4)) { *dbg(20) += 1; *dbg(21) = how; }
}

unsafe fn obj_of_ref(nv: &Nav, r: usize) -> usize {
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    f(r)
}
/// The weapon ref of the knife 47 holds (the ProjectileHit block's +0xc): his weapon group's ref when its type is 6.
pub(crate) unsafe fn held_knife_ref(nv: &Nav, h: usize) -> usize {
    let (r, g) = held_group(nv, h);
    if g != 0 && u32at(g + 0xd9) & 0xff == 6 { r } else { 0 }
}

/// Safety net (NOT yet run in game): whether the posted Msg_InstantDeath alone kills is unverified, so a
/// victim still alive KN_CHECK_AT later dies by the Die native 0x0fe009c0 (thiscall(tlo), no args: the scripts' Die;
/// death clip, +0x76e = 1; checkpoint.rs / the tests use it). dbg[11]: 1 = died from the event, 2 = Die native.
static mut KN_DIE_FALLBACK: bool = true;                    // [Knives] DieFallback (0 = the event alone, diagnosis)
static mut KN_CHECK: usize = 0;
static mut KN_CHECK_AT: f32 = -1.0;
const DIE_NATIVE: usize = 0x0fe0_09c0;
/// throw_any.rs c47menu_throw_test_rewind: a pending kill check moved `d` seconds later (true = one was pending).
pub(crate) unsafe fn kn_test_rewind(d: f32) -> bool { if KN_CHECK != 0 { KN_CHECK_AT += d; true } else { false } }
unsafe fn check_kill(nv: &Nav, now: f32) {
    // the clock went back (a load) = drop it, never fire it (throw_any.rs stale_or_wait; bughunt-combat.md #2)
    if KN_CHECK == 0 || crate::throw_any::stale_or_wait(now, KN_CHECK_AT, core::ptr::addr_of_mut!(KN_CHECK)) { return; }
    let t = KN_CHECK; KN_CHECK = 0;
    if !ok(t, 0xa48) || u32at(t) != rl(nv, VT_TLO) { return; }
    if *((t + 0x76e) as *const u8) == 1 { *dbg(11) = 1; return; }
    let die: unsafe extern "thiscall" fn(usize) = core::mem::transmute(rl(nv, DIE_NATIVE));
    die(t);
    *dbg(11) = 2;
}

unsafe fn set_scene_int(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}

/// The living track-link object a script ref names (the ref may resolve to the TLO itself or to its geom).
unsafe fn thrower(nv: &Nav, r: i32) -> usize {
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    let o = f(r as u32 as usize);
    if o == 0 || !ok(o, 0x48) { return 0; }
    if alive_char(nv, o) { return o; }
    let mut hit = 0;
    for_objects(nv, &mut |t| { if hit == 0 && alive_char(nv, t) && u32at(t + 0x44) == o { hit = t; } });
    hit
}

unsafe fn enemy(nv: &Nav, now: f32) {
    let sr = scene_int(nv, b"RR_KnifeThrower\0");
    let test = EN_TEST.load(SeqCst);
    if sr == 0 && test == 0 { EN_REF = 0; EN_LAND_AT = -1.0; return; }
    let r = if sr != 0 { sr } else { test as i32 };
    if r != EN_REF {                                           // a new thrower: his knives
        EN_REF = r;
        let c = scene_int(nv, b"RR_KnifeCount\0");
        EN_LEFT = if c != 0 { c } else { EN_COUNT };
        EN_NEXT = now + 0.5; EN_LAND_AT = -1.0;
        set_scene_int(nv, b"RR_KnifeLeft\0", EN_LEFT);
    }
    *dbg(8) = EN_LEFT as u32;
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3030) || ((h + 0x3024) as *const i32).read_unaligned() <= 0 { EN_LAND_AT = -1.0; return; }
    if EN_LAND_AT >= 0.0 {
        if now + 5.0 < EN_LAND_AT { EN_LAND_AT = -1.0; }
        else if now >= EN_LAND_AT {
            EN_LAND_AT = -1.0;
            let p = hero_pos(h);
            // sideways = 47's move off the throw line (from the thrower to the aim point)
            let (lx, lz) = (EN_AIM[0] - EN_FROM[0], EN_AIM[2] - EN_FROM[2]);
            let ll = sqrt(lx * lx + lz * lz).max(1.0);
            let (mx, mz) = (p[0] - EN_AIM[0], p[2] - EN_AIM[2]);
            let side = ((mx * lz - mz * lx) / ll).abs();
            if side > EN_DODGE || (p[1] - EN_AIM[1]).abs() > 250.0 { *dbg(5) += 1; }
            else { hit_hero(nv, h); }
        }
        return;
    }
    if EN_LEFT == 0 || now < EN_NEXT { return; }
    let t = if sr != 0 { thrower(nv, sr) } else if alive_char(nv, test) { test } else { 0 };
    if t == 0 { return; }                                      // dead or gone: nothing to throw
    let (tp, hp) = match pos_of(t) { Some(p) => (p, hero_pos(h)), None => return };
    let (dx, dy, dz) = (hp[0] - tp[0], hp[1] - tp[1], hp[2] - tp[2]);
    let d = sqrt(dx * dx + dz * dz);
    if d < EN_MIN || d > EN_MAX || dy.abs() > 400.0 { *dbg(10) += 1; return; }
    if KN_LOS && los_clear(nv, tp, hp) == Some(false) { *dbg(14) += 1; return; }   // no clear throw: wait
    let cad = scene_int(nv, b"RR_KnifeCadenceMs\0");
    EN_NEXT = now + if cad > 0 { cad as f32 / 1000.0 } else { EN_CADENCE };
    EN_LAND_AT = now + d / KN_SPEED;
    EN_AIM = hp; EN_FROM = tp;
    if EN_LEFT > 0 { EN_LEFT -= 1; }
    set_scene_int(nv, b"RR_KnifeLeft\0", EN_LEFT);
    set_scene_int(nv, b"RR_KnifeThrowNow\0", 1);
    if KN_SOUND { throw_sound(nv, t); }
    *dbg(3) += 1; *dbg(6) = d as u32; *dbg(8) = EN_LEFT as u32;
}

/// A knife reaches 47: armour (+0x3028) takes it first, then hitpoints (+0x3024); a fatal one ends him the way a
/// fatal hit does (restart.rs rs_kill).
unsafe fn hit_hero(nv: &Nav, h: usize) {
    let sd = scene_int(nv, b"RR_KnifeDamage\0");
    let mut dmg = if sd > 0 { sd } else { EN_DAMAGE };
    *dbg(4) += 1; *dbg(9) = dmg as u32;
    let ar = ((h + 0x3028) as *const i32).read_unaligned();
    if ar > 0 { let a = ar.min(dmg); ((h + 0x3028) as *mut i32).write_unaligned(ar - a); dmg -= a; }
    let hp = ((h + 0x3024) as *const i32).read_unaligned();
    if dmg >= hp { rs_kill(); } else if dmg > 0 { ((h + 0x3024) as *mut i32).write_unaligned(hp - dmg); }
}

/// At start: ini [Knives].
pub(crate) unsafe fn kn_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let g = |key: &[u8], d: i32| f(b"Knives\0".as_ptr(), key.as_ptr(), d as _, ini) as i32;
    if g(b"Enabled\0", 0) == 0 { return; }
    KN_KEY.store(g(b"Key\0", 84).clamp(1, 254) as usize, SeqCst);
    KN_NEED_KNIFE = g(b"NeedKnife\0", 1) != 0;
    KN_RANGE = g(b"RangeCm\0", 1500).clamp(100, 5000) as f32;
    let cone = g(b"ConeDeg\0", 10).clamp(1, 60) as f32 * 0.017_453_3;
    KN_COS = 1.0 - cone * cone / 2.0 + cone * cone * cone * cone / 24.0;   // cos without libm
    KN_SPEED = g(b"SpeedCmS\0", 2000).clamp(200, 20000) as f32;
    EN_MIN = g(b"EnemyMinCm\0", 150).clamp(0, 5000) as f32;
    EN_MAX = g(b"EnemyMaxCm\0", 1500).clamp(100, 5000) as f32;
    EN_CADENCE = g(b"CadenceMs\0", 1600).clamp(200, 20000) as f32 / 1000.0;
    EN_DAMAGE = g(b"Damage\0", 35).clamp(1, 1000);
    EN_COUNT = g(b"Count\0", 6).clamp(-1, 1000);
    if EN_COUNT == 0 { EN_COUNT = 6; }
    EN_DODGE = g(b"DodgeCm\0", 100).clamp(0, 1000) as f32;
    KN_LOS = g(b"LineOfSight\0", 1) != 0;
    KN_DIE_FALLBACK = g(b"DieFallback\0", 1) != 0;
    KN_LOS_MASK = g(b"LosMask\0", 2);
    KN_SOUND = g(b"Sound\0", 1) != 0;
    KN_ANIM = g(b"ThrowAnim\0", 1) != 0;
    KN_VISIBLE_ON.store((g(b"Visible\0", 1) != 0) as usize, SeqCst);
    *dbg(7) = 1;
    KN_ON.store(1, SeqCst);
}
