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
const MAXCELL: usize = 5120;
struct Cells { hero: usize, n: usize, p: [[i16; 3]; MAXCELL] }           // the level's walkable points, metres (x, z, y)
static mut CELLS: Cells = Cells { hero: 0, n: 0, p: [[0; 3]; MAXCELL] };
static mut CFG: Cfg = Cfg { allies: 3, ask: 10, join_cm: 4000.0, flank_cm: 1200.0, search_s: 30, max_s: 90, sense_cm: 800,
                            run_sense_cm: 2000, lose_cm: 5000, radius_cm: 600, direct: 1 };

#[no_mangle]
pub static mut c47menu_hunt: [i32; 16] = [0; 16];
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


fn parse_i(b: &[u8], i: &mut usize) -> Option<i32> {
    while *i < b.len() && (b[*i] == b' ' || b[*i] == b',' || b[*i] == b';') { *i += 1; }
    let neg = *i < b.len() && b[*i] == b'-'; if neg { *i += 1; }
    let s = *i; let mut v: i64 = 0;
    while *i < b.len() && b[*i].is_ascii_digit() { v = v * 10 + (b[*i] - b'0') as i64; *i += 1; }
    if *i == s { return None; }
    Some(if neg { -v } else { v } as i32)
}
unsafe fn put(b: &mut [u8], n: &mut usize, t: &[u8]) { for &c in t { if *n + 1 < b.len() { b[*n] = c; *n += 1; } } b[*n] = 0; }
unsafe fn put_i(b: &mut [u8], n: &mut usize, v: i32) {
    let mut d = [0u8; 12]; let mut k = 0; let mut x = v.unsigned_abs() as u64;
    if x == 0 { d[0] = b'0'; k = 1; }
    while x > 0 { d[k] = b'0' + (x % 10) as u8; x /= 10; k += 1; }
    if v < 0 { put(b, n, b"-"); }
    while k > 0 { k -= 1; put(b, n, &[d[k]]); }
}
/// The level's walkable points from c47hunt.ini [Hunt_<level>] next to c47menu.ini (written by build_mod, rr_hunt_ai.ini_text): Cells=N,
/// C1..: "x,z,y;" metres. Read once per mission (the hero object changes with the level).
unsafe fn load_cells(h: usize) {
    let cl = &mut *core::ptr::addr_of_mut!(CELLS);
    if cl.hero == h { return; }
    cl.hero = h; cl.n = 0;
    let mut buf = [0u8; 1200];
    let mut tag = [0u8; 24];
    match crate::playtest::level_from_scene() {
        Some(t) => tag = t,
        None => {
            crate::rating::ini_str(b"Hunt\0", b"Level\0", &mut buf);      // a headless test's private level copy names none
            if buf[0] == 0 { return; }
            let n = buf.iter().position(|&c| c == 0).unwrap_or(0).min(23); tag[..n].copy_from_slice(&buf[..n]);
        }
    }
    let tn = tag.iter().position(|&c| c == 0).unwrap_or(24);
    let mut path = [0u8; 300];                                       // c47menu.ini's folder + c47hunt.ini
    let ini = core::ptr::addr_of!(crate::INI) as *const u8;
    let mut pn = 0; while pn < 270 && *ini.add(pn) != 0 { path[pn] = *ini.add(pn); pn += 1; }
    while pn > 0 && path[pn - 1] != b'\\' && path[pn - 1] != b'/' { pn -= 1; }
    for (j, c) in b"c47hunt.ini\0".iter().enumerate() { path[pn + j] = *c; }
    let path = path.as_ptr();
    let mut sect = [0u8; 40]; let mut sn = 0;
    put(&mut sect, &mut sn, b"Hunt_"); put(&mut sect, &mut sn, &tag[..tn]);
    crate::rating::ini_str_in(path, &sect, b"Cells\0", &mut buf);
    let mut i = 0; let total = parse_i(&buf, &mut i).unwrap_or(0).clamp(0, MAXCELL as i32) as usize;
    let mut k = 0;
    while cl.n < total {
        let mut key = [0u8; 12]; let mut kn = 0;
        put(&mut key, &mut kn, b"C"); put_i(&mut key, &mut kn, k as i32 + 1); k += 1;
        crate::rating::ini_str_in(path, &sect, &key, &mut buf);
        let n = buf.iter().position(|&c| c == 0).unwrap_or(buf.len());
        if n == 0 { break; }
        let b = &buf[..n]; let mut j = 0;
        while cl.n < total {
            let Some(x) = parse_i(b, &mut j) else { break };
            let Some(z) = parse_i(b, &mut j) else { break };
            let Some(y) = parse_i(b, &mut j) else { break };
            cl.p[cl.n] = [x as i16, z as i16, y as i16]; cl.n += 1;
        }
    }
}
/// A reachable flank point for the direction (dx, dz) (unit) from the spot: the walkable point nearest the ideal point
/// `f` cm along it, on that side (within ~35 degrees), 0.5 to 2.2 f from the spot and at about its height.
/// None = no such point (the caller keeps the free point).
unsafe fn flank_cell(spot: [f32; 3], dx: f32, dz: f32, f: f32) -> Option<(f32, f32)> {
    let cl = &*core::ptr::addr_of!(CELLS);
    let (ix, iz) = (spot[0] + dx * f, spot[2] + dz * f);
    let mut best: Option<(f32, f32)> = None; let mut bd = f32::MAX;
    for k in 0..cl.n {
        let c = cl.p[k];
        let (cx, cz, cy) = (c[0] as f32 * 100.0, c[1] as f32 * 100.0, c[2] as f32 * 100.0);
        if (cy - spot[1]).abs() > 350.0 { continue; }
        let (vx, vz) = (cx - spot[0], cz - spot[2]);
        let d = sqrt(vx * vx + vz * vz);
        if d < 0.5 * f || d > 2.2 * f { continue; }
        if (vx * dx + vz * dz) / d < 0.82 { continue; }
        let e = (cx - ix) * (cx - ix) + (cz - iz) * (cz - iz);
        if e < bd { bd = e; best = Some((cx, cz)); }
    }
    best
}

/// The walkable point nearest the spot (same height band, within `max` cm): where the pathfinder can take a guard when the
/// spot itself is in the bushes (the scripts run the rest straight). None = no point that close.
unsafe fn snap_cell(spot: [f32; 3], max: f32) -> Option<(f32, f32)> {
    let cl = &*core::ptr::addr_of!(CELLS);
    let mut best: Option<(f32, f32)> = None; let mut bd = max * max;
    for k in 0..cl.n {
        let c = cl.p[k];
        let (cx, cz, cy) = (c[0] as f32 * 100.0, c[1] as f32 * 100.0, c[2] as f32 * 100.0);
        if (cy - spot[1]).abs() > 350.0 { continue; }
        let e = (cx - spot[0]) * (cx - spot[0]) + (cz - spot[2]) * (cz - spot[2]);
        if e < bd { bd = e; best = Some((cx, cz)); }
    }
    best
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
    let spot = match root(h) { Some(p) => p, None => [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)] };   // the object's own position (h+0x8e8 lags a teleport)
    // the spot the caller's script took (47 may have moved since; a teleport in a test)
    let (sx, sz) = (scene_int(nv, b"RR_HuntSpotX\0"), scene_int(nv, b"RR_HuntSpotZ\0"));
    let spot = if sx != 0 || sz != 0 { [sx as f32, spot[1], sz as f32] } else { spot };
    let caller = tlo_of_ref(nv, req);
    let cp = if caller != 0 { root(caller) } else { None };
    // the caller's line to the spot: flanks to its left / right, and behind the spot
    let (mut dx, mut dz) = match cp { Some(p) => (spot[0] - p[0], spot[2] - p[2]), None => (1.0, 0.0) };
    let l = sqrt(dx * dx + dz * dz);
    if l < 1.0 { dx = 1.0; dz = 0.0; } else { dx /= l; dz /= l; }
    let f = c.flank_cm;
    let dirs = [(-dz, dx), (dz, -dx), (dx, dz)];
    load_cells(h);
    let mut pts = [(0f32, 0f32); 3]; let mut real = 0;
    for i in 0..3 {
        pts[i] = (spot[0] + dirs[i].0 * f, spot[2] + dirs[i].1 * f);      // free point (the old behaviour)
        if let Some(c) = flank_cell(spot, dirs[i].0, dirs[i].1, f) { pts[i] = c; real += 1; }
    }
    for i in 0..3 { *dbg(8 + 2 * i) = pts[i].0 as i32; *dbg(9 + 2 * i) = pts[i].1 as i32; }   // flank points (cm), for the test
    *dbg(5) = real; *dbg(6) = (*core::ptr::addr_of!(CELLS)).n as i32;
    let names: [(&[u8], &[u8]); 3] = [(b"RR_HuntF1X\0", b"RR_HuntF1Z\0"), (b"RR_HuntF2X\0", b"RR_HuntF2Z\0"), (b"RR_HuntF3X\0", b"RR_HuntF3Z\0")];
    for i in 0..3 {
        set_si(nv, names[i].0, pts[i].0 as i32);
        set_si(nv, names[i].1, pts[i].1 as i32);
    }
    let (snx, snz) = match snap_cell(spot, 3500.0) { Some((x, z)) => (x as i32, z as i32), None => (0, 0) };
    set_si(nv, b"RR_HuntSnapX\0", snx);                      // Guard.sdl: path to this point first, then straight to the spot
    set_si(nv, b"RR_HuntSnapZ\0", snz);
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
