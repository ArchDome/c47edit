//! c47menu: footsteps behind a calm guard make him turn his whole body to the spot (feature `footstep_turn`, ini [Noise]
//! FootstepTurn=1; tasks/notes/footstep-turn.md; the owner's idea after Blood Money: step on one side of a guard, and while
//! he turns, slip round him at his back).
//!
//! The rule (game thread; noise.rs `ns_decide` reports each of 47's walk / run steps a guard is near enough to hear):
//!   - a calm guard with 47 outside his view cone stops (PauseMs), turns to the SPOT of that step at TurnSpeedDps (0 = by how fast this
//!     player's 47 sneaks: auto_dps), the shorter way round, looks LookMs, turns back to where he faced (and walks on, if he was walking). The spot is fixed: he never tracks 47. Another
//!     step = a new spot, at most one per AgainMs. Sneaking and crouching make no turn.
//!   - only where guards react to 47 (a trespass / hostile zone, an alert, a hostile suit): FootstepTurnAll=1 = everywhere.
//!   - behind a calm guard (more than BehindDeg off his facing) the engine's "sees him within 2 m whatever way he faces" shrinks
//!     to BehindCm; in front and at his sides it stays.
//!   - anything else he starts to do (his script leaves the state it was in, he sees 47 and reacts, he dies) ends it at once.
//!
//! Engine (HitmanDlc, static + tools/scratch/ft probes 2026-12-25):
//!   LookAt() (0fe02220 -> vfunc 0x728) turns only the head. SetFacing() (0fdffb10 -> 0x768) does turn the body: vfunc 0x688
//!   (0fda2170) plays *T_45_Q_L* / *T_45_Q_R* until he is within 30 degrees, about 90 deg/s and only in steps of 45. The clips
//!   Turn_45_Quick / Turn_90 / Turn_135 _Left / _Right (every skeleton has them) turn him by their root motion.
//!   A character's walk and root motion are one function per frame: vfunc 0x888 (0fdfa950). It does nothing while the byte +0x8fe is
//!   set (the engine's own "hold": vfunc 0x7f4). So a held walker keeps his path, and his script, blocked on "path finished",
//!   never notices: he walks on afterwards. Here that slot is wrapped: while a guard of ours is held the wrapper turns his matrix
//!   (0x190 read, 0x160 write) at our speed and the clip only moves his legs, played at the speed that ends with the turn.
//!   Nothing of this is in the script or in a save (ft_saved): a load in mid-turn has him back at his post / on his way.
//!   Near radius: 0fdfd418 fcomp [200.0] in the sight update (vfunc 0x8ac = 0fdfcf00, per watcher). The operand points at FT_NEAR
//!   and the wrapped slot 0x8ac sets that for each watcher (47 is the only one it is used for).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};
#[path = "ft_pure.rs"]
mod pure;
use pure::{calm_state, circle_dps, over, same_man, Man, NO_PATH};

const NEAR_SITE: usize = 0x0fdf_d418;                    // fcomp dword [200.0] (d8 1d imm32); detection.rs may have pointed it at its own
const MOVE_SLOT: usize = 0x888;
const SIGHT_SLOT: usize = 0x8ac;
const CONE: f32 = 70.0;                                  // half the engine's view cone (FovH 140)

pub(crate) static FT_ON: AtomicUsize = AtomicUsize::new(0);
static FT_ALL: AtomicUsize = AtomicUsize::new(0);
static MOVE_REAL: AtomicUsize = AtomicUsize::new(0);
static SIGHT_REAL: AtomicUsize = AtomicUsize::new(0);
struct Cfg { dps: f32, look: f32, pause: f32, again: f32, behind_cm: f32, behind_deg: f32 }
static mut CFG: Cfg = Cfg { dps: 0.0, look: 2.5, pause: 0.3, again: 1.0, behind_cm: 60.0, behind_deg: 110.0 };
static mut FT_NEAR: f32 = 200.0;
static mut NEAR_BASE: usize = 0;                         // where the operand pointed before

const PAUSE: u8 = 1; const TURN: u8 = 2; const LOOK: u8 = 3; const BACK: u8 = 4; const REST: u8 = 5;
const REST_S: f32 = 0.4;                                 // s a standing man is still held after turning back, until his turning clip has faded out: let go at
                                                         // once he swung 16 degrees back (far from 47, where he is moved every 8th frame; 2026-12-26)
#[derive(Clone, Copy)]
struct T { t: usize, man: Man, phase: u8, at: f32, last: f32, heard: f32, home: f32, spot: [f32; 2], left: f32, dps: f32, path: f32, walker: bool, state: usize, clip: bool }
const EMPTY: T = T { t: 0, man: Man { t: 0, script: 0, group: 0 }, phase: 0, at: 0.0, last: 0.0, heard: 0.0, home: 0.0, spot: [0.0; 2], left: 0.0, dps: 90.0, path: 0.0, walker: false, state: 0, clip: false };
const N: usize = 16;
static mut TS: [T; N] = [EMPTY; N];

/// For tests: [0] on (bit 0) | slots wrapped (1, 2) | near radius (3), [1] steps reported, [2] turns started, [3] new spots while
/// turning, [4] turns ended by themselves, [5] broken off (his script went on to something else), [6] refused: not calm, [7] refused:
/// 47 in his view, [8] refused: nobody reacts here, [9] last guard, [10] his phase, [11] last turn ms, [12] last turn angle in degrees,
/// [13] near radius shrunk (sight updates), [14] 47's sneak speed in cm/s (TurnSpeedDps=0), [15] this turn's speed in degrees a second
#[no_mangle]
pub static mut c47menu_footturn: [u32; 16] = [0; 16];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_footturn) as *mut u32).add(i) }
unsafe fn bump(i: usize) { *dbg(i) = (*dbg(i)).wrapping_add(1); }

fn wrap(mut d: f32) -> f32 { while d > 180.0 { d -= 360.0; } while d < -180.0 { d += 360.0; } d }
fn deg(x: f32, z: f32) -> f32 { crate::meter::atan2(z, x) * 57.29578 }

/// Which way he faces, degrees in x / z (suspicion.rs rate(): tlo[1] through vfunc 0x1a0 points behind him).
unsafe fn facing(t: usize) -> Option<f32> {
    let vd = u32at(t + 4);
    if !ok(vd, 12) { return None; }
    let mut d = [f32at(vd), f32at(vd + 4), f32at(vd + 8)];
    let f: unsafe extern "thiscall" fn(usize, *mut [f32; 3]) = core::mem::transmute(u32at(u32at(t) + 0x1a0));
    f(t, &mut d);
    if d[0].abs() + d[2].abs() < 0.001 { None } else { Some(deg(-d[0], -d[2])) }
}
/// Where he stands in the world, as 47's +0x8e8 is (his group's +8 is his spot inside its parent: C1_4's men under CenterRoom are 9 to
/// 70 m off there). rotate()'s 0x190 / 0x160 are both in world space too (0x160 and SetAbsolutePosition's 0x5a0 end in the same 0x910).
unsafe fn pos(t: usize) -> Option<[f32; 3]> { crate::sedative::world_spot(t) }
unsafe fn man(nv: &Nav, t: usize) -> Man {
    if !ok(t, 0xa50) || u32at(t) != rl(nv, VT_TLO) { return Man { t, script: 0, group: 0 }; }
    Man { t, script: u32at(t + 0xa43), group: u32at(t + 0x44) }
}
/// Is the character at the entry's address still its man (ft_pure.rs same_man)? Else nothing of his may be written.
unsafe fn ours(nv: &Nav, e: &T, now: f32) -> bool { same_man(e.man, man(nv, e.t), e.last, now) }
unsafe fn on_path(t: usize) -> bool { *((t + 0x941) as *const u8) != 0 }

/// The pointer to his script state's name (0 = no script).
unsafe fn state_ptr(t: usize) -> usize { let vm = u32at(t + 0xa43); if ok(vm, 0xfa) { u32at(vm + 0xb9) } else { 0 } }
/// Is he a guard (his script has an AttackTarget state: Guard.sdl and what extends it)?
unsafe fn is_guard(t: usize) -> bool {
    let vm = u32at(t + 0xa43);
    if !ok(vm, 0xfa) { return false; }
    let (tab, n) = (u32at(vm + 0x5d), u32at(vm + 0x65));
    if n == 0 || n > 512 || !ok(tab, 4 * n) { return false; }
    for i in 0..n {
        let r = u32at(tab + 4 * i);
        if !ok(r, 12) { continue; }
        let s = u32at(r + 8);
        if !ok(s, 64) { continue; }
        let b = core::slice::from_raw_parts(s as *const u8, 64);
        let e = b.iter().position(|&c| c == 0).unwrap_or(64);
        if b[..e].ends_with(b".AttackTarget") { return true; }
    }
    false
}
/// On his feet, alive, awake, on his post or his rounds: not fighting, searching, talking, sitting, facing something on purpose.
unsafe fn calm(t: usize) -> bool {
    if *((t + 0x76e) as *const u8) == 1 || u32at(t + 0x9de) != 0 { return false; }       // dead; +0x9de = on a chair (his get-up clip)
    if u32at(t + 0x75e) & 0x1000_0000 != 0 { return false; }                             // SetFacing in force
    let s = match crate::saves::script_state(t) { Some(s) => s, None => return false };
    calm_state(s)
}
/// Could a guard react to 47 here (suspicion.rs reacts_here)?
unsafe fn reacts(nv: &Nav, hero: usize) -> bool {
    FT_ALL.load(SeqCst) != 0 || scene_int(nv, b"RR_HostileZone\0") != 0 || scene_int(nv, b"HitmanNotAllowedHere\0") != 0
        || scene_int(nv, b"RR_AlertLevel\0") >= 1 || sp_hostile_suit(suit(nv, hero))
}
unsafe fn find(t: usize) -> Option<&'static mut T> { (*core::ptr::addr_of_mut!(TS)).iter_mut().find(|e| e.t == t) }

/// saves.rs sv_save: `m` = the 3x3 matrix it is about to store for character `t`. In mid-turn: the way he faced before it (nothing of
/// the turn is in a save, and a guard's script does not go back to his post's facing after a load).
pub(crate) unsafe fn ft_saved(t: usize, m: *mut u8) {
    let Some(e) = find(t) else { return };
    let Some(nv) = &NAV else { return };
    let now = sus_now(nv);
    if over(e.last, now) || !ours(nv, e, now) || state_ptr(t) != e.state { return; }          // left over from another level or a load
    let Some(f) = facing(t) else { return };
    let m = m as *mut f32;
    let mut a = [0f32; 9];
    for i in 0..9 { a[i] = m.add(i).read_unaligned(); }
    spin(&mut a, wrap(e.home - f));
    for i in 0..9 { m.add(i).write_unaligned(a[i]); }
}

/// 47's sneak speed in cm/s as this player has it: the engine moves him at the sneak-forward slot's +0x1c (cm a clip frame, a double) x
/// ~31 frames a second. Two speeds are possible: C47's own sneak (~70), or with c47turn's [Move] ContractsSneak and the clip in
/// the level (the installer ports it with `crouch_walk`, if the player has Contracts) that clip's own at SneakPace (~133 at 81 %;
/// c47turn swap_slot). c47turn puts it in the slot only while he sneaks, and at a step he walks: so it is worked out here.
unsafe fn sneak_cms(hero: usize) -> f32 {
    const SLOT: usize = 0x2711;
    let h = u32at(hero + SLOT);
    if !ok(h, 0x84) { return SNEAK_STOCK; }
    if TURN_INI[0] == 0 { turn_ini(); }
    if TURN_INI[0] > 1 {
        let g = |k: &[u8], d: i32| GPPI.map_or(d, |f| f(b"Move\0".as_ptr(), k.as_ptr(), d, core::ptr::addr_of!(TURN_INI) as *const u8) as i32);
        if g(b"ContractsSneak\0", 1) != 0 && g(b"SneakFwdClip\0", 1) != 0 {
            let c = crate::crouch::find_clip(h, b"RR_Sneak_Forward\0") as usize;
            if c != 0 {
                let (x, y, z) = (f32at(c + 0x70), f32at(c + 0x74), f32at(c + 0x78));
                let n = u32at(c + 0x64) as i32 - u32at(c + 0x60) as i32;
                if n > 0 && n < 2000 {
                    return crate::suspicion::sqrt(x * x + y * y + z * z) / n as f32 * g(b"SneakPace\0", 100).clamp(30, 250) as f32 / 100.0 * SLOT_FPS;
                }
            }
        }
    }
    if crate::crouch::CROUCH_ON.load(SeqCst) != 0 { return SNEAK_STOCK; }                  // (the crouch's clip is in the slot)
    let v = ((hero + SLOT + 0x1c) as *const f64).read_unaligned() as f32 * SLOT_FPS;
    if v > 20.0 && v < 400.0 { v } else { SNEAK_STOCK }
}
const SLOT_FPS: f32 = 31.0;
const SNEAK_STOCK: f32 = 70.0;
static mut GPPI: Option<FnGetPrivateProfileIntA> = None;
static mut TURN_INI: [u8; 300] = [0; 300];               // c47turn.ini's path; [0]: 0 = not looked yet, 1 = c47turn is not loaded
/// c47turn.ini lies beside c47menu.ini (every install puts all plugins in scripts/).
unsafe fn turn_ini() {
    let p = &mut *core::ptr::addr_of_mut!(TURN_INI);
    p[0] = 1;
    if module(b"c47turn.asi").is_null() { return; }
    let src = core::ptr::addr_of!(INI) as *const u8;
    let mut n = 0; while n < 299 && *src.add(n) != 0 { n += 1; }
    if n < 11 { return; }
    for i in 0..n { p[i] = *src.add(i); }
    p[n] = 0;
    p[n - 11..n].copy_from_slice(b"c47turn.ini");
}
/// [Noise] TurnSpeedDps=0: the turn speed that makes the trick possible but tight at the sneak speed this player has. 47 at R cm goes
/// round him at w = v / R. A step ANGLE degrees off his facing: he takes PauseMs + ANGLE / dps; in that time 47 must get BehindDeg
/// round the spot (then he is still at his back when the turn is over), and the player loses LOST s on stopping, sneaking and
/// turning off. So dps = ANGLE / (BehindDeg / w + LOST - pause): ~80 at 133 cm/s, ~42 at 70 cm/s. A step nearer to straight behind, or a
/// tighter circle, gives him time in hand; a slower start or a wider circle and he is seen.
unsafe fn auto_dps(hero: usize) -> f32 {
    let v = sneak_cms(hero);
    *dbg(14) = v as u32;
    circle_dps(v, CFG.behind_deg, CFG.pause)
}

/// noise.rs, game thread: `t` is near enough to hear this walk / run step of 47's.
pub(crate) unsafe fn ft_step(nv: &Nav, t: usize, hero: usize) {
    if FT_ON.load(SeqCst) == 0 || !ok(t, 0xa50) || u32at(t) != rl(nv, VT_TLO) { return; }
    bump(1);
    let (Some(p), Some(f)) = (pos(t), facing(t)) else { return };
    let (sx, sz) = (f32at(hero + 0x8e8), f32at(hero + 0x8f0));
    let off = wrap(deg(sx - p[0], sz - p[2]) - f);
    let now = sus_now(nv);
    for e in (*core::ptr::addr_of_mut!(TS)).iter_mut() {                                   // left over from another level or a load
        if e.t != 0 && (over(e.last, now) || !ours(nv, e, now)) { let o = ours(nv, e, now); release(e, o); }
    }
    if let Some(e) = find(t) {
        if off.abs() <= CONE || (now >= e.heard && now - e.heard < CFG.again) { return; }
        e.heard = now; e.spot = [sx, sz]; e.phase = TURN; e.at = now; e.clip = false;
        bump(3);
        return;
    }
    if off.abs() <= CONE { bump(7); return; }
    if !calm(t) || !is_guard(t) { bump(6); return; }
    if !reacts(nv, hero) { bump(8); return; }
    let Some(e) = find(0) else { return };
    let walker = on_path(t);
    let dps = if CFG.dps > 0.0 { CFG.dps } else { auto_dps(hero) };
    *dbg(15) = dps as u32;
    *e = T { t, man: man(nv, t), phase: PAUSE, at: now, last: now, heard: now, home: f, spot: [sx, sz], left: 0.0, dps, path: now, walker, state: state_ptr(t), clip: false };
    *((t + 0x8fe) as *mut u8) = 1;
    if walker { play(t, b"Stand_Relaxed\0", true, 1.0); }
    *dbg(9) = t as u32;
    bump(2);
}

/// TLO vfunc 0x82c(name, 1 once / 5 loop, 1 = the engine's own: a path under way stays, f64 from, f64 to, f64 speed).
unsafe fn play(t: usize, name: &[u8], looped: bool, speed: f64) {
    let f: unsafe extern "thiscall" fn(usize, *const u8, u32, u32, f64, f64, f64) -> u32 = core::mem::transmute(u32at(u32at(t) + 0x82c));
    f(t, name.as_ptr(), if looped { 5 } else { 1 }, 1, 0.0, -1.0, speed);
}
/// The turning clip for `a` degrees (+ = to his `Right` clips' side) and how long it lasts at speed 1 (vfunc 0x824: the clip's record).
unsafe fn turn_clip(t: usize, a: f32) -> (&'static [u8], f32) {
    let c: [&'static [u8]; 2] = if a.abs() < 68.0 { [b"Turn_45_Quick_Left\0", b"Turn_45_Quick_Right\0"] }
        else if a.abs() < 113.0 { [b"Turn_90_Left\0", b"Turn_90_Right\0"] } else { [b"Turn_135_Left\0", b"Turn_135_Right\0"] };
    let n = c[(a > 0.0) as usize];
    let f: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(u32at(u32at(t) + 0x824));
    let r = f(t, n.as_ptr());
    if !ok(r, 0x70) || u32at(r + 0x6c) == 0 { return (n, 0.0); }
    (n, (u32at(r + 0x64) as i32 - u32at(r + 0x60) as i32) as f32 / u32at(r + 0x6c) as f32)
}
fn spin(m: &mut [f32], d: f32) {
    let (s, c) = crate::meter::sincos(d / 57.29578);
    for r in 0..3 { let (x, z) = (m[3 * r], m[3 * r + 2]); m[3 * r] = x * c - z * s; m[3 * r + 2] = x * s + z * c; }
}
/// Turn his matrix by `d` degrees round the vertical.
unsafe fn rotate(t: usize, d: f32) {
    let (mut m, mut p) = ([0f32; 12], [0f32; 4]);
    let get: unsafe extern "thiscall" fn(usize, *mut f32, *mut f32) = core::mem::transmute(u32at(u32at(t) + 0x190));
    let set: unsafe extern "thiscall" fn(usize, *const f32, *const f32) = core::mem::transmute(u32at(u32at(t) + 0x160));
    get(t, m.as_mut_ptr(), p.as_mut_ptr());
    spin(&mut m, d);
    set(t, m.as_ptr(), p.as_ptr());
}
/// The entry is over. `own` (ours()): he is still its man, so his hold comes off; any other man at his address is left alone.
unsafe fn release(e: &mut T, own: bool) {
    let t = e.t;
    if own {
        *((t + 0x8fe) as *mut u8) = 0;
        if e.walker || on_path(t) { ((t + 0x8ea) as *mut u32).write_unaligned(0xffff_ffff); }          // the mover starts his walk clip again
    }
    *e = EMPTY;
    *dbg(10) = 0;
}

/// One frame of his turn. false = it is over.
unsafe fn tick(e: &mut T, now: f32) -> bool {
    let t = e.t;
    let dt = (now - e.last).clamp(0.0, 1.0); e.last = now;                      // (far from 47 a character is not moved every frame)
    *dbg(10) = e.phase as u32;
    let (Some(p), Some(f)) = (pos(t), facing(t)) else { return false };
    match e.phase {
        PAUSE => { if now - e.at >= CFG.pause { e.phase = TURN; e.at = now; e.clip = false; } }
        TURN | BACK => {
            let goal = if e.phase == TURN { deg(e.spot[0] - p[0], e.spot[1] - p[2]) } else { e.home };
            if !e.clip {                                                                   // the way round is chosen once
                e.clip = true; e.left = wrap(goal - f);
                *dbg(12) = e.left as i32 as u32;
                if e.left.abs() > 10.0 {
                    let (n, secs) = turn_clip(t, e.left);
                    let want = e.left.abs() / e.dps;
                    if secs > 0.0 { play(t, n, false, (secs / want).clamp(0.4, 3.0) as f64); }
                }
            }
            let step = (e.dps * dt).min(e.left.abs()) * if e.left < 0.0 { -1.0 } else { 1.0 };
            if step != 0.0 { rotate(t, step); e.left -= step; }
            if e.left.abs() < 0.5 {
                if e.phase == BACK {                                                       // (else what is left of the clip turns him on)
                    // (his round may have sent him off meanwhile: RRPatrol goes by the clock)
                    if !e.walker && !on_path(t) { play(t, b"Stand_Relaxed\0", false, 1.0); e.phase = REST; e.at = now; return true; }
                    bump(4); return false;
                }
                *dbg(11) = ((now - e.at) * 1000.0) as u32;
                e.phase = LOOK; e.at = now;
                if e.walker { play(t, b"Stand_Relaxed\0", true, 1.0); }
            }
        }
        REST => if on_path(t) || now - e.at >= REST_S { bump(4); return false; }
        _ => if now - e.at >= CFG.look {                                                    // a walker too: his mover would snap him round
            e.phase = BACK; e.at = now; e.clip = false;
        }
    }
    true
}

/// In the characters' vtable slot 0x888 (walk + root motion, each character, each frame).
unsafe extern "thiscall" fn moved(t: usize) -> usize {
    let real: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(MOVE_REAL.load(SeqCst));
    if let (Some(e), Some(nv)) = (find(t), &NAV) {
        let now = sus_now(nv);
        if on_path(t) { e.path = now; }
        let own = ours(nv, e, now);                                                         // not after a load: another man at his address
        let broken = !own || over(e.last, now) || state_ptr(t) != e.state || !calm(t) || (e.walker && now - e.path > NO_PATH);
        if broken { bump(5); release(e, own); }
        else if !tick(e, now) { release(e, true); }
    }
    real(t)
}
/// In slot 0x8ac (what he sees, each character, each frame): the near radius for this watcher.
unsafe extern "thiscall" fn sees(t: usize) -> usize {
    let real: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(SIGHT_REAL.load(SeqCst));
    let base = f32at(NEAR_BASE);
    FT_NEAR = base;
    if let Some(nv) = &NAV {
        let h = sus_hero_ptr(nv);
        if h != 0 && base > CFG.behind_cm {
            if let Some(p) = pos(t) {
                let (dx, dz) = (f32at(h + 0x8e8) - p[0], f32at(h + 0x8f0) - p[2]);
                if dx * dx + dz * dz < base * base && calm(t) {
                    if let Some(f) = facing(t) {
                        if wrap(deg(dx, dz) - f).abs() > CFG.behind_deg { FT_NEAR = CFG.behind_cm; bump(13); }
                    }
                }
            }
        }
    }
    real(t)
}

/// noise.rs ns_init, after detection.rs. true = on (noise.rs then puts its stub in, whatever [Noise] Enabled says).
pub(crate) unsafe fn ft_init(f: FnGetPrivateProfileIntA, ini: *const u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let g = |k: &[u8], d: i32| f(b"Noise\0".as_ptr(), k.as_ptr(), d, ini) as i32;
    if g(b"FootstepTurn\0", 0) == 0 { return false; }
    GPPI = Some(f);
    let dps = g(b"TurnSpeedDps\0", 0);
    CFG = Cfg { dps: if dps <= 0 { 0.0 } else { dps.clamp(20, 720) as f32 }, look: g(b"LookMs\0", 2500).clamp(0, 20_000) as f32 / 1000.0,
                pause: g(b"PauseMs\0", 300).clamp(0, 5000) as f32 / 1000.0, again: g(b"AgainMs\0", 1000).clamp(0, 10_000) as f32 / 1000.0,
                behind_cm: g(b"BehindCm\0", 60).clamp(0, 2000) as f32, behind_deg: g(b"BehindDeg\0", 110).clamp(0, 180) as f32 };
    FT_ALL.store((g(b"FootstepTurnAll\0", 0) != 0) as usize, SeqCst);
    let vt = rb(VT_TLO, PREF_BASE, dlc);
    let (m, s) = (vt + MOVE_SLOT, vt + SIGHT_SLOT);
    // this game version's functions only
    if u32at(m) != rb(0x0fdf_a950, PREF_BASE, dlc) || u32at(s) != rb(0x0fdf_cf00, PREF_BASE, dlc) { return false; }
    MOVE_REAL.store(u32at(m), SeqCst); SIGHT_REAL.store(u32at(s), SeqCst);
    if !crate::vprot::write_slot(m as *mut usize, moved as *const () as usize) { return false; }
    *dbg(0) |= 3;
    let site = rb(NEAR_SITE, PREF_BASE, dlc);
    if same(site as *const u8, &[0xd8, 0x1d]) && ok(u32at(site + 2), 4) {
        NEAR_BASE = u32at(site + 2); FT_NEAR = f32at(NEAR_BASE);
        if crate::vprot::write_slot(s as *mut usize, sees as *const () as usize) {
            *dbg(0) |= 4;
            if write((site + 2) as *mut u8, &(core::ptr::addr_of!(FT_NEAR) as u32).to_le_bytes(), vprot, fic) { *dbg(0) |= 8; }
        }
    }
    FT_ON.store(1, SeqCst);
    true
}
/// Tests: what character `t` is doing here (0 nothing, 1 pause, 2 turning, 3 looking, 4 turning back, 5 standing out the last of the clip).
#[no_mangle]
pub unsafe extern "system" fn c47menu_footturn_phase(t: usize) -> u32 { if t == 0 { 0 } else { find(t).map_or(0, |e| e.phase as u32) } }
/// Tests: where the plugin has character `t` (3 floats to `out`). 1 = known.
#[no_mangle]
pub unsafe extern "system" fn c47menu_footturn_pos(t: usize, out: *mut f32) -> u32 {
    match pos(t) { Some(p) => { for i in 0..3 { *out.add(i) = p[i]; } 1 } None => 0 }
}
