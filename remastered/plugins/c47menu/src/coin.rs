//! c47menu: the coin (Blood Money style distraction; feature `coin`, ini [Coin] Enabled=1, default off;
//! tasks/notes/re-weapons-syringe-coin.md).
//!
//! Infinite coins: the coin key ([Coin] Key, VK, default 89 = Y; unbound in the stock Hitman.cfg and in c47menu) "throws" one
//! ThrowCm ahead of 47 along his facing. After FlightMs (game time) it lands: every character with a script brain
//! within RadiusCm of the spot gets the script event Msg_Sound exactly the way the engine sends heard sounds
//! (HitmanDlc 0xfdfda59: [[sysi]+0x38fd] vfunc 0x64(script object [tlo+0xa43], "Msg_Sound", &event); event = fx fy
//! fz, iSoundType, fDistance in m, rOwner, 2 more), with the coin's own sound type 21. Guard.sdl (build_mod rr_coin.py)
//! answers it: an idle guard who can't see 47 walks over to look (the noise lure's approach); a guard who sees 47
//! when it lands is not fooled (he looks at 47 instead). Other characters' scripts ignore an unknown type.
//! No coin model or landing sound yet (the event is what the AI hears).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const SND_NAME: usize = 0x0fef_2d90;                        // "Msg_Sound" (the engine's own string)
pub(crate) const COIN_TYPE: u32 = 21;
pub(crate) static CO_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CO_KEY: AtomicUsize = AtomicUsize::new(89);
static CO_ENABLED: AtomicUsize = AtomicUsize::new(0);
/// The coin key while the coin is on (keys_page.rs), else 0.
pub(crate) fn coin_bound_key() -> usize { if CO_ENABLED.load(SeqCst) != 0 { CO_KEY.load(SeqCst) } else { 0 } }
static CO_REQ: AtomicUsize = AtomicUsize::new(0);           // key presses not yet thrown
static mut CO_THROW_CM: f32 = 900.0;
static mut CO_RADIUS_CM: f32 = 1500.0;
static mut CO_FLIGHT_S: f32 = 0.7;
static mut CO_SPOT: [f32; 3] = [0.0; 3];
static mut CO_LAND_AT: f32 = -1.0;                          // game time the coin in the air lands (-1 = none)
/// Tests: [0] throws, [1] landings, [2] characters told, [3] last told count, [4..7] last spot x,y,z (f32 bits),
/// [7] installed
#[no_mangle]
pub static mut c47menu_coin: [u32; 8] = [0; 8];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_coin) as *mut u32).add(i) }

/// Window hook: the coin key pressed (first press, not a repeat). Never eats the key.
pub(crate) unsafe fn co_key(msg: u32, wp: usize, lp: isize) {
    if CO_ON.load(SeqCst) == 0 || msg != 0x0100 || lp & (1 << 30) != 0 { return; }
    if wp == CO_KEY.load(SeqCst) { CO_REQ.fetch_add(1, SeqCst); }
}

/// Test export: throw a coin now (as the key does).
#[no_mangle]
pub extern "system" fn c47menu_coin_throw() -> usize { CO_REQ.fetch_add(1, SeqCst); CO_ON.load(SeqCst) }

/// Game thread, every frame: a throw (spot ahead of 47), a landing (tell everyone in range).
pub(crate) unsafe fn co_frame() {
    if CO_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let now = sus_now(nv);
    if TA_ON.load(SeqCst) == 0 { lure_frame(nv, now); }        // (else ta_frame runs it)
    if CO_REQ.swap(0, SeqCst) != 0 && CO_LAND_AT < 0.0 {
        let h = hero(nv);
        if h != 0 && ok(h, 0x8f4) {
            // 47's matrix (+0x8c4) row 0 points backwards along his facing (test_syringe place_live)
            let (fx, fz) = (-f32at(h + 0x8c4), -f32at(h + 0x8cc));
            let l = sqrt(fx * fx + fz * fz);
            if l > 0.01 {
                CO_SPOT = [f32at(h + 0x8e8) + fx / l * CO_THROW_CM, f32at(h + 0x8ec), f32at(h + 0x8f0) + fz / l * CO_THROW_CM];
                CO_LAND_AT = now + CO_FLIGHT_S;
                *dbg(0) += 1;
                for i in 0..3 { *dbg(4 + i) = CO_SPOT[i].to_bits(); }
            }
        }
    }
    if CO_LAND_AT < 0.0 { return; }
    if now + 5.0 < CO_LAND_AT { CO_LAND_AT = -1.0; return; }  // the clock went back (a load): drop it
    if now < CO_LAND_AT { return; }
    CO_LAND_AT = -1.0;
    *dbg(1) += 1;
    let told = sound_event(nv, CO_SPOT, CO_RADIUS_CM, COIN_TYPE);
    *dbg(2) += told; *dbg(3) = told;
}

/// A heard sound at `sp`: every living character with a script brain within `radius` cm (and 4 m up or down) gets
/// Msg_Sound (sound type `typ`, distance in m), as the engine sends heard sounds. Returns how many were told.
/// Also throw_any.rs' landing noise.
///
/// One investigator per sound (owner, FIXES "one thrown knife drew ~4 guards"; tasks/notes/one-investigator.md):
/// with [Throw] OneInvestigator=1 the listeners are told NEAREST FIRST, so the first idle guard who can't see 47 -
/// the nearest such one - claims the spot (Guard.sdl RRLureFree, rr_lure.py) and walks over; every later idle guard
/// finds it taken and only turns his head to the claimer (RRGlance: LookAt + scene int RR_Glanced = 1). The post runs
/// the script handler at once, so RR_Glanced is read back after each guard: those glancers get Msg_Sound type 28
/// ("stop looking", LookAt(0)) GlanceMs later (lure_frame).
pub(crate) unsafe fn sound_event(nv: &Nav, sp: [f32; 3], radius: f32, typ: u32) -> u32 {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return 0; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return 0; }
    let post: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    let name = rl(nv, SND_NAME);
    let vt = rl(nv, VT_TLO);
    let r2 = radius * radius;
    // the listeners, nearest first (up to MAXL; any beyond are told last, in object order)
    let mut l: [(f32, usize); MAXL] = [(0.0, 0); MAXL];
    let mut n = 0usize;
    let mut extra = 0u32;
    let one = LU_ONE.load(SeqCst) != 0;
    // the character a thrown item just hit is not a listener of its landing: he is nearest (distance ~0) but not dead
    // yet that frame, and must not claim the spot (coordinator review 2026-12-20: the test only covered floor landings)
    let (vic, vic_at) = crate::throw_any::ta_victim();
    let vic = if vic != 0 && (sus_now(nv) - vic_at).abs() < 1.0 { vic } else { 0 };
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0xa48) || *((t + 0x76e) as *const u8) == 1 || t == vic { return; }
        let brain = u32at(t + 0xa43);
        if brain == 0 { return; }
        let g = u32at(t + 0x44);
        if !ok(g, 0x14) { return; }
        let p = core::slice::from_raw_parts((g + 8) as *const f32, 3);
        let (dx, dy, dz) = (p[0] - sp[0], p[1] - sp[1], p[2] - sp[2]);
        let d2 = dx * dx + dz * dz;
        if d2 > r2 || dy.abs() > 400.0 { return; }
        if n < MAXL { l[n] = (d2, t); n += 1; }
        else {                                                  // more than MAXL in range: tell him now, unsorted
            let ev: [u32; 8] = [sp[0].to_bits(), sp[1].to_bits(), sp[2].to_bits(), typ, (sqrt(d2) * 0.01).to_bits(), 0, 0, 0];
            post(mgr, brain, name, ev.as_ptr());
            extra += 1;
        }
    });
    if one { for i in 1..n { let mut j = i; while j > 0 && l[j - 1].0 > l[j].0 { l.swap(j - 1, j); j -= 1; } } }
    let lure = one && typ == COIN_TYPE;
    if typ == COIN_TYPE { set_scene_int(nv, b"RR_NoGlance\0", (!one) as i32); }   // Guard.sdl RRGlance: off = no glance
    if lure { set_scene_int(nv, b"RR_Glanced\0", 0); }
    let mut glancers = 0usize;
    for &(d2, t) in &l[..n] {
        let brain = u32at(t + 0xa43);
        if brain == 0 { continue; }
        let ev: [u32; 8] = [sp[0].to_bits(), sp[1].to_bits(), sp[2].to_bits(), typ, (sqrt(d2) * 0.01).to_bits(), 0, 0, 0];
        post(mgr, brain, name, ev.as_ptr());
        if lure && scene_int(nv, b"RR_Glanced\0") != 0 {
            set_scene_int(nv, b"RR_Glanced\0", 0);
            if glancers < MAXL { LU_GLANCE[glancers] = t; glancers += 1; }
        }
    }
    if lure {
        let ld = &mut *core::ptr::addr_of_mut!(c47menu_lure);
        ld[0] += 1; ld[1] = n as u32 + extra; ld[2] = glancers as u32; ld[3] += glancers as u32;
        if n > 0 { ld[4] = sqrt(l[0].0) as u32; }
        // a glance still running from an earlier sound: end it now (its guards may be told again below)
        if LU_N > 0 && glancers > 0 { lure_release(nv); }
        if glancers > 0 { LU_N = glancers; LU_UNTIL = sus_now(nv) + LU_GLANCE_S; }
    }
    n as u32 + extra
}

const MAXL: usize = 32;
const STOP_LOOK_TYPE: u32 = 28;                             // Guard.sdl (rr_lure.py): LookAt(0) after a glance
static LU_ONE: AtomicUsize = AtomicUsize::new(1);           // [Throw] OneInvestigator
static mut LU_GLANCE_S: f32 = 4.0;                          // [Throw] GlanceMs
static mut LU_GLANCE: [usize; MAXL] = [0; MAXL];            // the guards turning their heads now
static mut LU_N: usize = 0;
static mut LU_UNTIL: f32 = -1.0;
/// Tests: [0] lure sounds sent (one investigator on), [1] listeners told by the last, [2] glancers by the last,
/// [3] glancers in all, [4] nearest listener cm (last), [5] "stop looking" sent, [6] OneInvestigator, [7] GlanceMs
#[no_mangle]
pub static mut c47menu_lure: [u32; 8] = [0; 8];

unsafe fn set_scene_int(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}

/// The glancers stop looking: Msg_Sound type 28 to each one still alive (checked against the live object list).
unsafe fn lure_release(nv: &Nav) {
    let n = LU_N;
    LU_N = 0; LU_UNTIL = -1.0;
    if n == 0 { return; }
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return; }
    let post: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    let (name, vt) = (rl(nv, SND_NAME), rl(nv, VT_TLO));
    let list = LU_GLANCE;
    for_objects(nv, &mut |t| {
        if !list[..n].contains(&t) || u32at(t) != vt || !ok(t, 0xa48) || *((t + 0x76e) as *const u8) == 1 { return; }
        let brain = u32at(t + 0xa43);
        if brain == 0 { return; }
        let ev: [u32; 8] = [0, 0, 0, STOP_LOOK_TYPE, 0, 0, 0, 0];
        post(mgr, brain, name, ev.as_ptr());
        c47menu_lure[5] += 1;
    });
}

/// Game thread, every frame (co_frame / ta_frame): end the glances when GlanceMs is up.
pub(crate) unsafe fn lure_frame(nv: &Nav, now: f32) {
    if LU_N == 0 { return; }
    if now >= LU_UNTIL || now + 5.0 < LU_UNTIL - LU_GLANCE_S { lure_release(nv); }   // (or the clock went back: a load)
}

/// [Throw] OneInvestigator / GlanceMs (read by co_init and ta_init; shared by the coin and thrown items).
pub(crate) unsafe fn lure_ini(f: FnGetPrivateProfileIntA, ini: *const u8) {
    LU_ONE.store((f(b"Throw\0".as_ptr(), b"OneInvestigator\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
    LU_GLANCE_S = f(b"Throw\0".as_ptr(), b"GlanceMs\0".as_ptr(), 4000, ini).clamp(0, 30_000) as f32 / 1000.0;
    c47menu_lure[6] = LU_ONE.load(SeqCst) as u32; c47menu_lure[7] = (LU_GLANCE_S * 1000.0) as u32;
}

/// At start: ini [Coin].
pub(crate) unsafe fn co_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Coin\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) == 0 { return; }
    CO_KEY.store(f(b"Coin\0".as_ptr(), b"Key\0".as_ptr(), 89, ini).clamp(1, 254) as usize, SeqCst);
    CO_ENABLED.store(1, SeqCst);
    lure_ini(f, ini);
    CO_THROW_CM = f(b"Coin\0".as_ptr(), b"ThrowCm\0".as_ptr(), 900, ini).clamp(100, 3000) as f32;
    CO_RADIUS_CM = f(b"Coin\0".as_ptr(), b"RadiusCm\0".as_ptr(), 1500, ini).clamp(100, 3000) as f32;
    CO_FLIGHT_S = f(b"Coin\0".as_ptr(), b"FlightMs\0".as_ptr(), 700, ini).clamp(0, 3000) as f32 / 1000.0;
    *dbg(7) = 1;
    CO_ON.store(1, SeqCst);
}
