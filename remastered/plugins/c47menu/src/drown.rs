//! c47menu: deep water is fatal (playtest 004 follow-up: "remove the invisible walls by water for 47 too - walking
//! into water should do whatever the game does with water; check 47 doesn't get stuck or fall out of the world").
//! The game has no water handling: a water plane is either a floor (Background 1, e.g. C2_2's harbour - 47 would
//! stand 3.7 m below the quay with no way back up) or nothing (C1_4's sea, C2_1's harbour, the C4 river - 47 falls
//! through the world for good, health untouched; tools/scratch/water_probe.py). Those walls go (switch water_walls,
//! tools/rr_water_walls.py), so this ends what would otherwise be a fall out of the world: 47 drowns - he dies the
//! way QuickRestart ends him (restart.rs rs_kill: death screen, then the briefing laptop). It needs no level data:
//! free fall here is a steady 1600 cm/s, nothing else in the game moves him down that fast for long (elevators,
//! slopes, stairs), and no fall inside a level is DROP_CM deep (the C1_4 catwalk is 6 m, C3_1's pool roof 14 m).
//! Worker: 47's height every tick against game time; a descent averaging under MIN_RATE (cm/ms) over a window, any rise, or a jump of
//! more than TELEPORT_CM in one tick (checkpoint placement) starts the count again.
//! C1_4's sea is not bottomless everywhere (2026-12-25, garden_route): the roof of Lee Hong's basement lies 3 m under it,
//! right beside the rocks, and 47 stood there alive under water. In that outside room a fall below y -800 is enough: dr_sea.rs.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};
#[path = "dr_sea.rs"] mod dr_sea;                         // pure (unit-tested: tools/tests/test_plugin_units.py)

const DROP_CM: f32 = 2000.0;
const MIN_RATE: f32 = 0.9;               // cm per ms (free fall 1.6; its first 0.4 s from rest average ~1.1)
const WINDOW_MS: u32 = 400;
const TELEPORT_CM: f32 = 300.0;
const SEA_ROOM: &[u8] = b"C1-4_TriadLeaderHQOutside\0";
static mut DR_SEA: dr_sea::Sea = dr_sea::Sea::new();
pub(crate) static DROWN_ON: AtomicUsize = AtomicUsize::new(0);
static DR_DBG: AtomicUsize = AtomicUsize::new(0);         // for tests: drownings | deepest drop seen (cm) << 8
static mut DR_HERO: usize = 0;
static mut DR_SCAN_AT: u32 = 0;
static mut DR_TOP: f32 = 0.0;
static mut DR_TOP_AT: u32 = 0;
static mut DR_LAST: f32 = 0.0;
static mut DR_LAST_AT: u32 = 0;
static mut DR_SENT: bool = false;
#[no_mangle]
pub extern "system" fn c47menu_drown() -> usize { DR_DBG.load(SeqCst) }

unsafe fn dr_hero(nv: &Nav, now: u32) -> usize {
    let vt = rl(nv, VT_PLAYER);
    if DR_HERO != 0 && ok(DR_HERO, 0x3030) && u32at(DR_HERO) == vt { return DR_HERO; }
    DR_HERO = 0; (*core::ptr::addr_of_mut!(DR_SEA)).hero(0, 0);
    if now.wrapping_sub(DR_SCAN_AT) < 2000 { return 0; }          // the object table scan is not free
    DR_SCAN_AT = now;
    DR_HERO = hero(nv);
    if DR_HERO != 0 { DR_TOP = f32at(DR_HERO + 0x8ec); DR_TOP_AT = 0; DR_LAST = DR_TOP; DR_SENT = false; }   // (game clock set by the caller)
    DR_HERO
}

/// The room the engine has 47 in: Some(true) = SEA_ROOM, Some(false) = another, None = none ("ROOT").
unsafe fn dr_room(h: usize) -> Option<bool> {
    let g = u32at(h + 0x44); let r = if ok(g, 0x48) { u32at(g + 0x44) } else { 0 }; let n = if ok(r, 0x38) { u32at(r + 0x34) } else { 0 };
    let is = |s: &[u8]| ok(n, s.len()) && core::slice::from_raw_parts(n as *const u8, s.len()) == s;
    if is(SEA_ROOM) { Some(true) } else if n == 0 || is(b"ROOT\0") { None } else { Some(false) }
}

/// Worker, every tick. `wall` = GetTickCount (for the hero scan); the fall is timed in GAME time (System.GetTime,
/// the double at sysinterface+0x37c5): pauses and menus stop it, slow frames and fast forward count right.
pub(crate) unsafe fn drown_tick(hwnd: usize, wall: u32) {
    if hwnd == 0 || DROWN_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37d0) { return; }
    let gt = ((si + 0x37c5) as *const f64).read_unaligned();
    if !(gt >= 0.0 && gt < 4.0e6) { return; }
    let now = (gt * 1000.0) as u32;
    let h = dr_hero(nv, wall);
    let other = (*core::ptr::addr_of_mut!(DR_SEA)).hero(h, now);          // another 47, or a fresh copy of the level
    if h != 0 && DR_TOP_AT == 0 { DR_TOP_AT = now; }
    if h == 0 { return; }
    let y = f32at(h + 0x8ec);
    if !(y > -1.0e7 && y < 1.0e7) { return; }
    let alive = ((h + 0x3024) as *const i32).read_unaligned() > 0;
    let restart = |y: f32| { DR_TOP = y; DR_TOP_AT = now; };
    // (a jump down faster than any fall since the last sample = 47 put somewhere, e.g. a checkpoint load)
    let jump = DR_LAST - y > TELEPORT_CM + 2.0 * (now.wrapping_sub(DR_LAST_AT).min(100_000) as f32);
    let again = !alive || y > DR_LAST + 1.0 || jump || other;
    if again { restart(y); DR_SENT = false; }
    DR_LAST = y; DR_LAST_AT = now;
    let sea = (*core::ptr::addr_of_mut!(DR_SEA)).step(y, now, again, dr_room(h));      // before the window below: that one may start again in mid-fall
    let drop = DR_TOP - y;
    let ms = now.wrapping_sub(DR_TOP_AT);
    if ms >= WINDOW_MS && drop < MIN_RATE * ms as f32 { restart(y); if !sea { return; } }
    let deepest = DR_DBG.load(SeqCst) >> 8;
    if drop as usize > deepest { DR_DBG.store((drop as usize) << 8 | (DR_DBG.load(SeqCst) & 0xff), SeqCst); }
    if (drop >= DROP_CM || sea) && !DR_SENT {
        DR_SENT = true;
        (nv.post.unwrap())(hwnd, WM_CK, 5, 0);           // (window.rs hands WM_CK to checkpoint.rs -> drown_now)
    }
}

/// Game thread (WM_CK 5): 47 drowns.
pub(crate) unsafe fn drown_now() {
    if rs_kill() { DR_DBG.fetch_add(1, SeqCst); }
}
