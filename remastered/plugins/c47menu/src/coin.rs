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
pub(crate) unsafe fn sound_event(nv: &Nav, sp: [f32; 3], radius: f32, typ: u32) -> u32 {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return 0; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return 0; }
    let post: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    let name = rl(nv, SND_NAME);
    let vt = rl(nv, VT_TLO);
    let r2 = radius * radius;
    let mut told = 0u32;
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0xa48) || *((t + 0x76e) as *const u8) == 1 { return; }
        let brain = u32at(t + 0xa43);
        if brain == 0 { return; }
        let g = u32at(t + 0x44);
        if !ok(g, 0x14) { return; }
        let p = core::slice::from_raw_parts((g + 8) as *const f32, 3);
        let (dx, dy, dz) = (p[0] - sp[0], p[1] - sp[1], p[2] - sp[2]);
        let d2 = dx * dx + dz * dz;
        if d2 > r2 || dy.abs() > 400.0 { return; }
        let ev: [u32; 8] = [sp[0].to_bits(), sp[1].to_bits(), sp[2].to_bits(), typ, (sqrt(d2) * 0.01).to_bits(), 0, 0, 0];
        post(mgr, brain, name, ev.as_ptr());
        told += 1;
    });
    told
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
    CO_THROW_CM = f(b"Coin\0".as_ptr(), b"ThrowCm\0".as_ptr(), 900, ini).clamp(100, 3000) as f32;
    CO_RADIUS_CM = f(b"Coin\0".as_ptr(), b"RadiusCm\0".as_ptr(), 1500, ini).clamp(100, 3000) as f32;
    CO_FLIGHT_S = f(b"Coin\0".as_ptr(), b"FlightMs\0".as_ptr(), 700, ini).clamp(0, 3000) as f32 / 1000.0;
    *dbg(7) = 1;
    CO_ON.store(1, SeqCst);
}
