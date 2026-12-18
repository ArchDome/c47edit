//! c47menu: hunting AI, the "call for backup" half (feature `hunt_ai`, ini [Hunt] Enabled=1; tasks/notes/hunt-ai.md).
//!
//! The guard scripts (tools/rr_hunt_ai.py, patched Guard.sdl HuntTarget) do the hunting; what a script can't do is
//! find the other guards near it. So: a guard who loses sight of 47 sets scene int RR_HuntReq = his ref. On the game
//! thread (overlay.rs ov_swap -> hu_frame) this module
//!   - takes 47's position now as the last known spot (the script's tLastSuspectPos is the same frame's GetObjectPos),
//!   - writes three flank points FlankCm from it, seen from the caller: RR_HuntF1 left, F2 right, F3 behind (X / Z ints,
//!     cm; the scripts take Y from the spot), RR_HuntCaller = his ref, RR_HuntBarked = 0 (the caller's script has
//!     reset RR_HuntJoined; guards who lost 47 within 6 s of the call take flank slots too, scene float RR_HuntCallT),
//!   - posts the engine's own Msg_Sound script event (coin.rs's call, sound type HUNT_TYPE, spot = the last known spot)
//!     to the nearest Ask living characters within JoinCm of the spot or of the caller (and 6 m up / down), nearest
//!     first. The script decides who joins (not fighting, can't see 47, knows him as the threat) up to RR_HuntCap.
//!   - and keeps the scripts' settings in scene ints (RR_HuntCap, RR_HuntSearchS, ...; re-written every second, so a
//!     load or a new level gets them back). Nothing is called while scene int RR_HuntOff is set (C4_1: 47 crossed the
//!     river and the soldiers backed off).
//! Test export c47menu_hunt = [calls, characters told (last call), told in all, last caller ref, frames].
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) const HUNT_TYPE: u32 = 31;                  // rr_hunt_ai.py SOUND_TYPE
const RESOLVE: usize = 0x0fdf_3380;                    // ref -> object (fastcall, ecx = ref; disarm.rs)
const SND_NAME: usize = 0x0fef_2d90;                   // "Msg_Sound" (the engine's own string; coin.rs)
const MAXC: usize = 48;

static HU_ON: AtomicUsize = AtomicUsize::new(0);
static HU_FRAMES: AtomicUsize = AtomicUsize::new(0);
struct Cfg { allies: i32, ask: usize, join_cm: f32, flank_cm: f32, search_s: i32, max_s: i32, sense_cm: i32,
             run_sense_cm: i32, lose_cm: i32, radius_cm: i32, direct: i32 }
static mut CFG: Cfg = Cfg { allies: 3, ask: 10, join_cm: 4000.0, flank_cm: 1200.0, search_s: 30, max_s: 90, sense_cm: 800,
                            run_sense_cm: 2000, lose_cm: 5000, radius_cm: 600, direct: 1 };

#[no_mangle]
pub static mut c47menu_hunt: [i32; 8] = [0; 8];
unsafe fn dbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_hunt) as *mut i32).add(i) }

unsafe fn set_si(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}

unsafe fn alive(nv: &Nav, t: usize) -> bool {
    u32at(t) == rl(nv, VT_TLO) && ok(t, 0xa48) && *((t + 0x76e) as *const u8) != 1 && u32at(t + 0xa43) != 0
}
unsafe fn root(t: usize) -> Option<[f32; 3]> {
    let g = u32at(t + 0x44);
    if !ok(g, 0x14) { return None; }
    Some([f32at(g + 8), f32at(g + 0xc), f32at(g + 0x10)])
}
/// The living character a script ref names (it may resolve to the TLO itself or to its group; disarm.rs tlo_of_ref).
unsafe fn tlo_of_ref(nv: &Nav, r: i32) -> usize {
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    let o = f(r as u32 as usize);
    if o == 0 || !ok(o, 0x48) { return 0; }
    if alive(nv, o) { return o; }
    let mut hit = 0;
    for_objects(nv, &mut |t| { if hit == 0 && alive(nv, t) && u32at(t + 0x44) == o { hit = t; } });
    hit
}

unsafe fn write_cfg(nv: &Nav) {
    let c = &*core::ptr::addr_of!(CFG);
    set_si(nv, b"RR_HuntCap\0", c.allies);
    set_si(nv, b"RR_HuntSearchS\0", c.search_s);
    set_si(nv, b"RR_HuntMaxS\0", c.max_s);
    set_si(nv, b"RR_HuntSenseCm\0", c.sense_cm);
    set_si(nv, b"RR_HuntRunSenseCm\0", c.run_sense_cm);
    set_si(nv, b"RR_HuntLoseCm\0", c.lose_cm);
    set_si(nv, b"RR_HuntRadiusCm\0", c.radius_cm);
    set_si(nv, b"RR_HuntDirect\0", if c.direct != 0 { 1 } else { 2 });   // Guard.sdl RRHuntLeg: 2 = no straight legs off the paths
}

/// Game thread (SwapBuffers hook), every frame.
pub(crate) unsafe fn hu_frame() {
    if HU_ON.load(SeqCst) == 0 { return; }
    let Some(nv) = &NAV else { return };
    let h = hero(nv);
    if h == 0 || !ok(h, 0x8f4) { return; }
    let fr = HU_FRAMES.fetch_add(1, SeqCst);
    *dbg(4) = fr as i32;
    if fr % 30 == 0 { write_cfg(nv); }
    let req = scene_int(nv, b"RR_HuntReq\0");
    if req == 0 { return; }
    set_si(nv, b"RR_HuntReq\0", 0);
    if scene_int(nv, b"RR_HuntOff\0") != 0 { return; }
    write_cfg(nv);
    let c = &*core::ptr::addr_of!(CFG);
    let spot = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
    let caller = tlo_of_ref(nv, req);
    let cp = if caller != 0 { root(caller) } else { None };
    // the caller's line to the spot: flanks to its left / right, and behind the spot
    let (mut dx, mut dz) = match cp { Some(p) => (spot[0] - p[0], spot[2] - p[2]), None => (1.0, 0.0) };
    let l = sqrt(dx * dx + dz * dz);
    if l < 1.0 { dx = 1.0; dz = 0.0; } else { dx /= l; dz /= l; }
    let f = c.flank_cm;
    let pts = [(spot[0] - dz * f, spot[2] + dx * f), (spot[0] + dz * f, spot[2] - dx * f), (spot[0] + dx * f, spot[2] + dz * f)];
    let names: [(&[u8], &[u8]); 3] = [(b"RR_HuntF1X\0", b"RR_HuntF1Z\0"), (b"RR_HuntF2X\0", b"RR_HuntF2Z\0"), (b"RR_HuntF3X\0", b"RR_HuntF3Z\0")];
    for i in 0..3 {
        set_si(nv, names[i].0, pts[i].0 as i32);
        set_si(nv, names[i].1, pts[i].1 as i32);
    }
    set_si(nv, b"RR_HuntBarked\0", 0);
    set_si(nv, b"RR_HuntCaller\0", req);
    crate::radio::rd_lost(nv, req);                            // jungle radio: "lost visual" report (radio.rs)
    // the nearest characters (to the spot or to the caller)
    let mut cand = [(0usize, 0f32); MAXC];
    let mut n = 0usize;
    let j2 = c.join_cm * c.join_cm;
    for_objects(nv, &mut |t| {
        if n >= MAXC || t == caller || !alive(nv, t) { return; }
        let Some(p) = root(t) else { return };
        if (p[1] - spot[1]).abs() > 600.0 { return; }
        let ds = (p[0] - spot[0]) * (p[0] - spot[0]) + (p[2] - spot[2]) * (p[2] - spot[2]);
        let dc = match cp { Some(q) => (p[0] - q[0]) * (p[0] - q[0]) + (p[2] - q[2]) * (p[2] - q[2]), None => ds };
        let d = if ds < dc { ds } else { dc };
        if d > j2 { return; }
        cand[n] = (t, ds); n += 1;
    });
    let cs = &mut cand[..n];
    for i in 1..cs.len() {                                       // insertion sort by distance to the spot
        let mut k = i;
        while k > 0 && cs[k - 1].1 > cs[k].1 { cs.swap(k - 1, k); k -= 1; }
    }
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return; }
    let post: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    let name = rl(nv, SND_NAME);
    let mut told = 0;
    for &(t, d2) in cs.iter().take(c.ask) {
        let brain = u32at(t + 0xa43);
        if brain == 0 { continue; }
        let ev: [u32; 8] = [spot[0].to_bits(), spot[1].to_bits(), spot[2].to_bits(), HUNT_TYPE, (sqrt(d2) * 0.01).to_bits(), 0, 0, 0];
        post(mgr, brain, name, ev.as_ptr());
        told += 1;
    }
    *dbg(0) += 1; *dbg(1) = told; *dbg(2) += told; *dbg(3) = req;
}

/// At start: ini [Hunt].
pub(crate) unsafe fn hu_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let g = |key: &[u8], def: i32| f(b"Hunt\0".as_ptr(), key.as_ptr(), def, ini) as i32;
    if g(b"Enabled\0", 0) == 0 { return; }
    CFG = Cfg {
        allies: g(b"Allies\0", 3).clamp(0, 8), ask: g(b"Ask\0", 10).clamp(0, MAXC as i32) as usize,
        join_cm: g(b"JoinCm\0", 4000).max(0) as f32, flank_cm: g(b"FlankCm\0", 1200).max(0) as f32,
        search_s: g(b"SearchS\0", 30).max(1), max_s: g(b"MaxS\0", 90).max(1), sense_cm: g(b"SenseCm\0", 800).max(1),
        run_sense_cm: g(b"RunSenseCm\0", 2000).max(1), lose_cm: g(b"LoseCm\0", 5000).max(1),
        radius_cm: g(b"RadiusCm\0", 600).max(1), direct: g(b"ChaseDirect\0", 1),
    };
    HU_ON.store(1, SeqCst);
}
