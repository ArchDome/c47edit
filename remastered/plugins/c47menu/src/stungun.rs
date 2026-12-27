//! c47menu: the stun gun puts people to sleep (feature `stun_gun`, ini [Stungun] Enabled=1; default off;
//! tasks/notes/stungun-1224.md).
//!
//! Stock: the stun gun (group CloseCombatStungun, Hands 1) is an NPC prop. In 47's hand it goes the pistols' way: fire
//! queues a shot, 47 raises the arm (hero vfunc 0x758, AimAt) and when the aim is reached the callback 0x0fdf2270
//! calls hero vfunc 0x818 (0x0fde3030, "fire": item state 5, sound). No projectile comes out, so nobody is hit
//! (owner, playtests 030 and 042: "47 only holds his arm out").
//!
//! Here: a wrapper on slot 0x818 of the player class. After the engine's own fire, with the stun gun in hand, the
//! nearest living character in front of 47 (RangeCm, ConeDeg either side of his facing, same floor, no wall between
//! the two chests) gets the syringe's hit: sedative.rs sd_sleep_hit sends him the engine's ProjectileHit from 47 with
//! RR_SedHit set, his script (rr_sleep.py) falls asleep instead of dying, and he is recorded as sedated (not a kill;
//! a later shot finishes him). The doses of the syringe are not touched.
//! The hit's damage -1 ("goes down at once") comes from the weapon group's type 5 (+0xd9, the wire / syringe) in the
//! event builder 0x0fdfe170, and the victim's clip from its name (+0x34 "*Poison*" = Die_Poison, else Die_Carrot;
//! 0x0fd9c1f0). Both are read inside the call only, so the stun gun's group shows those values for that call and gets
//! its own back right after. Die_Poison (a plain fall, 2 s) is used when the victim's skeleton has it.
//! Needs [Syringe] Enabled=1 with TargetPolicy=2 and the level scripts of feature `syringe`: without them damage -1
//! kills, so then the stun gun does nothing, as in the stock game.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_PLAYER: usize = 0x0fec_9eb4;
const SLOT_FIRE: usize = 0x818;
const FIRE_FN: usize = 0x0fde_3030;
const CHEST: f32 = 120.0;                                   // the ray's height above both men's feet
const WALL_SLACK: f32 = 25.0;                               // a hit this close to the man's middle is he himself
const WALL_MASK: i32 = 5;                                   // the camera's walls-only ray (throw_any.rs first_hit_mask)
const FLOOR_CM: f32 = 120.0;                                // more height difference than this = another floor

pub(crate) static ST_ON: AtomicUsize = AtomicUsize::new(0);
static mut ST_ORIG: usize = 0;
static mut ST_RANGE: f32 = 300.0;
static mut ST_COS: f32 = 0.7071;
static mut ST_WALLS: bool = true;                           // [Stungun] WallCheck
static SLEEP_NAME: [u8; 14] = *b"StungunPoison\0";
// tests: [0] stun gun fired, [1] put to sleep, [2] nobody in front, [3] men skipped behind a wall, [4] the script did
// not take the hit, [5] last victim's distance (cm), [6] last victim, [7] he had the clip Die_Poison, [8] his dead flag
// right after the hit
static ST_DBG: [AtomicUsize; 9] = [const { AtomicUsize::new(0) }; 9];
fn cnt(i: usize) { ST_DBG[i].fetch_add(1, SeqCst); }

/// Test export: ST_DBG[i]; any other i: 1 = the hook is in.
#[no_mangle]
pub extern "system" fn c47menu_stungun(i: usize) -> usize {
    if i < ST_DBG.len() { ST_DBG[i].load(SeqCst) } else { ST_ON.load(SeqCst) }
}

/// Player vfunc 0x818 (thiscall, no stack args): the engine's fire first, then ours.
unsafe extern "thiscall" fn st_fire(this: usize) {
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(ST_ORIG);
    orig(this);
    if ST_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    if !ok(this, 0x8f4) { return; }
    let (wref, w) = crate::knives::held_group(nv, this);
    if w == 0 || !crate::knives::name_has(u32at(w + 0x34), b"stungun") { return; }
    cnt(0);
    if !sd_sleep_ready() { return; }
    match man_in_front(nv, this) {
        Some((t, d)) => { ST_DBG[5].store(d as usize, SeqCst); ST_DBG[6].store(t, SeqCst); stun(nv, t, wref, w); }
        None => cnt(2),
    }
}

/// The nearest living character in front of 47 with no wall in between: (track-link object, distance in cm).
unsafe fn man_in_front(nv: &Nav, h: usize) -> Option<(usize, f32)> {
    // 47's matrix (+0x8c4) row 0 points backwards along his facing (coin.rs)
    let (fx, fz) = (-f32at(h + 0x8c4), -f32at(h + 0x8cc));
    let l = sqrt(fx * fx + fz * fz).max(0.001);
    let hp = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
    let vt = rl(nv, VT_TLO);
    let mut best: Option<(usize, f32)> = None;
    for_objects(nv, &mut |t| {
        // a script brain (+0xa43; 47 has none) and alive (+0x76e)
        if u32at(t) != vt || !ok(t, 0xa48) || *((t + 0x76e) as *const u8) == 1 || u32at(t + 0xa43) == 0 { return; }
        let p = match crate::sedative::world_spot(t) { Some(p) => p, None => return };   // (his group's +8 is parent-space)
        let (dx, dz) = (p[0] - hp[0], p[2] - hp[2]);
        let d = sqrt(dx * dx + dz * dz);
        if d > ST_RANGE || (p[1] - hp[1]).abs() > FLOOR_CM { return; }
        if let Some((_, b)) = best { if d >= b { return; } }
        if d > 1.0 && (dx * fx + dz * fz) / (d * l) < ST_COS { return; }
        let (a, b) = ([hp[0], hp[1] + CHEST, hp[2]], [p[0], p[1] + CHEST, p[2]]);
        if ST_WALLS {
            if let Some(hit) = crate::throw_any::first_hit_mask(nv, a, b, WALL_MASK) {
                if hit < d - WALL_SLACK { cnt(3); return; }
            }
        }
        best = Some((t, d));
    });
    best
}

/// The syringe's hit from the stun gun (see the head of the file for the two fields shown to the engine for the call).
unsafe fn stun(nv: &Nav, t: usize, wref: usize, w: usize) {
    let has: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(u32at(u32at(t) + 0x47c));
    let falls = has(t, b"Die_Poison\0".as_ptr()) != 0;
    ST_DBG[7].store(falls as usize, SeqCst);
    let (ty, nm) = ((w + 0xd9) as *mut u32, (w + 0x34) as *mut u32);
    let (ty0, nm0) = (ty.read_unaligned(), nm.read_unaligned());
    ty.write_unaligned(5);
    if falls { nm.write_unaligned(SLEEP_NAME.as_ptr() as usize as u32); }
    let slept = sd_sleep_hit(nv, t, wref);
    ty.write_unaligned(ty0);
    nm.write_unaligned(nm0);
    ST_DBG[8].store(*((t + 0x76e) as *const u8) as usize, SeqCst);
    cnt(if slept { 1 } else { 4 });
}

/// At start: ini [Stungun], then the player class's fire slot (checked: it still holds this game version's function).
pub(crate) unsafe fn st_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let gpi = export(module(b"kernel32.dll"), b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let s = b"Stungun\0".as_ptr();
    if f(s, b"Enabled\0".as_ptr(), 0, ini) == 0 { return; }
    ST_RANGE = f(s, b"RangeCm\0".as_ptr(), 300, ini).clamp(50, 1000) as f32;
    let cone = f(s, b"ConeDeg\0".as_ptr(), 45, ini).clamp(5, 180) as f32;
    ST_COS = if cone >= 180.0 { -2.0 } else { sincos(cone.to_radians()).1 };   // 180 = all round (tests)
    ST_WALLS = f(s, b"WallCheck\0".as_ptr(), 1, ini) != 0;
    let slot = rb(VT_PLAYER + SLOT_FIRE, PREF_BASE, dlc);
    let cur = (slot as *const u32).read_unaligned() as usize;
    if cur != rb(FIRE_FN, PREF_BASE, dlc) { return; }       // unknown version
    ST_ORIG = cur;
    if write(slot as *mut u8, &(st_fire as usize as u32).to_le_bytes(), vprot, fic) { ST_ON.store(1, SeqCst); }
}
