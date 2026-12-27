//! c47menu: how hard each kind of gun kicks (owner 020: "up and a little sideways (AK spray to control)"; FIXES
//! "Gunplay" / Recoil). One table for both views: camera.rs rc3_tick (third person) and
//! first_person.rs pitch_tick (up -> PITCH_BASE, side -> 47's turn, rc_yaw_frame).
//!
//! A gun's group comes from the name of the weapon group of the item in 47's hand (hero+0x4c -> item+0xb9 ->
//! ZITEMGROUPWEAPON, name at +0x34: "SubHKMP5", "RifleKalashnikovAK47", ... - the game's own names, armory.rs NICE).
//! The numbers are factors on [Menu] RecoilDeg (1.5 deg): `up` per shot, `side` = the furthest a shot can go sideways.
//! Fast guns kick less per shot and wander more (a held trigger has to be steered), single heavy shots kick high.
use crate::*;
use core::sync::atomic::{AtomicU32, Ordering::SeqCst};

pub(crate) struct Kick { pub(crate) up: f32, pub(crate) side: f32 }
pub(crate) const PISTOL: usize = 0;
pub(crate) const KICKS: [Kick; 8] = [
    Kick { up: 1.0, side: 0.25 },                                  // 0 pistols (and anything not listed)
    Kick { up: 1.7, side: 0.40 },                                  // 1 heavy pistols
    Kick { up: 0.5, side: 0.45 },                                  // 2 submachine guns
    Kick { up: 0.8, side: 0.55 },                                  // 3 assault rifles
    Kick { up: 2.0, side: 0.35 },                                  // 4 sniper rifles
    Kick { up: 2.4, side: 0.60 },                                  // 5 shotguns
    Kick { up: 0.7, side: 0.70 },                                  // 6 machine guns
    Kick { up: 0.0, side: 0.0 },                                   // 7 no recoil (blowgun, stun gun, blades)
];
/// Name starts -> group, first match wins (the longer names first).
const NAMES: [(&[u8], usize); 16] = [
    (b"GunSawnOff", 5), (b"GunDeserteagle", 1), (b"Gun", PISTOL), (b"Sub", 2),
    (b"RifleWalther", 4), (b"RifleR93", 4), (b"RifleBlowgun", 7), (b"RiflePersuader", 5), (b"RifleFranchi", 5),
    (b"RifleM60", 6), (b"RifleMinigun", 6), (b"Rifle", 3),
    (b"CloseCombat", 7), (b"PoisonInjection", 7), (b"Shuriken", 7), (b"Knife", 7),
];

pub(crate) fn group_of(name: &[u8]) -> usize {
    for (start, g) in NAMES.iter() { if name.len() >= start.len() && &name[..start.len()] == *start { return *g; } }
    PISTOL
}

/// The group of the gun in 47's hand (PISTOL when it can't be read). `h` = 47.
pub(crate) unsafe fn hand_group(h: usize) -> usize {
    let nv = match &NAV { Some(n) => n, None => return PISTOL };
    if h == 0 || !ok(h, 0x50) { return PISTOL; }
    let it = u32at(h + 0x4c);
    if !ok(it, 0xbd) { return PISTOL; }
    let grp = obj_of(nv, u32at(it + 0xb9));
    if grp == 0 || !ok(grp, 0x38) { return PISTOL; }
    let p = u32at(grp + 0x34);
    if !ok(p, 32) { return PISTOL; }
    let mut b = [0u8; 32]; let mut n = 0;
    while n < 32 { let c = *((p + n) as *const u8); if c == 0 { break; } b[n] = c; n += 1; }
    group_of(&b[..n])
}

static RNG: AtomicU32 = AtomicU32::new(0x2f6e_2b1d);
fn rnd() -> f32 {                                                  // 0..1 (xorshift32)
    let mut x = RNG.load(SeqCst);
    x ^= x << 13; x ^= x >> 17; x ^= x << 5;
    RNG.store(x, SeqCst);
    (x >> 8) as f32 / 16_777_216.0
}

/// One shot's kick in degrees: (up, sideways: + = right). `deg` = RecoilDeg x the difficulty's factor.
/// Sideways is 40..100 % of the group's reach, left or right at random.
pub(crate) fn kick(group: usize, deg: f32) -> (f32, f32) {
    let k = &KICKS[if group < KICKS.len() { group } else { PISTOL }];
    let s = 0.4 + 0.6 * rnd();
    (k.up * deg, k.side * deg * if rnd() < 0.5 { -s } else { s })
}
