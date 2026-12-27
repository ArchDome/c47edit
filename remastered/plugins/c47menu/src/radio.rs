//! c47menu: jungle radio (feature `jungle_radio`, ini [Radio] + [Radio_<level>]; tools/rr_jungle_radio.py;
//! tasks/notes/jungle-radio.md). Owner 2026-12-17: patrols radio each other where the intruder was seen, others answer
//! and move in to secure that zone, some keep their routes.
//!
//! Game thread (overlay.rs ov_swap -> rd_frame, rd_draw). Triggers:
//!   - contact: scene int RR_RadioSpot = a soldier's ref (Guard.sdl AttackTarget start; re-entered often in a fight, so
//!     a contact is reported only when nothing was said for GapS s, or 47 is in another zone than the last report);
//!   - lost: hunt.rs hu_frame got a hunt call (RR_HuntReq) -> rd_lost(caller ref);
//!   - give up: scene int RR_RadioGiveUp = a hunter's ref (Guard.sdl HuntTarget end) -> "lost him" when quiet.
//! A report = after DelayMs the speaker's radio bark (RR_RadioReport, a random set added to the soldiers' sound set by
//! rr_jungle_radio.apply_sounds; played through the scripts' PlaySound native = TLO vfunc 0x8e4(name), knives.rs) and a
//! RADIO line: "<unit>: <what> - zone N, <name>, moving <8-way heading>" (47's motion over the last ~2 s; +X east, +Z
//! north as in tools/levelmap.py). ReplyMs later the nearest Commit mobile units (patrols; not the speaker's own, not
//! the Reserve farthest) answer (RR_RadioCopy) and their men get the engine's Msg_Sound event type RADIO_TYPE (hunt.rs's
//! call) with a point each: the spot, then points SpreadCm towards the zone's edge midpoints nearest to it (exits).
//! Guard.sdl case 33 runs rr_hunt_ai's HuntTarget sweep there. One reserve unit answers "holding" (RR_RadioHold).
//! Test exports: c47menu_radio = [reports, replies (commit), commit events posted, holds, lost lines, last zone id,
//! last speaker ref, voices played, voices with no sound, units resolved, frames, last committed unit (1-based),
//! commit events accepted by none (unused), level data loaded (units count), hash of the men found (unit, man, ordinal),
//! how they were found (1 start positions, 2 ordinals after a load)], c47menu_radio_text = the newest line.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) const RADIO_TYPE: u32 = 33;                 // rr_jungle_radio.py SOUND_TYPE
const RESOLVE: usize = 0x0fdf_3380;                    // ref -> object (fastcall, ecx = ref; disarm.rs / hunt.rs)
const SND_NAME: usize = 0x0fef_2d90;                   // "Msg_Sound" (the engine's own string; coin.rs / hunt.rs)
const MAXZ: usize = 16;
const MAXP: usize = 12;
const MAXU: usize = 48;
const MAXM: usize = 8;
const MAXQ: usize = 12;
const LINE: usize = 160;
const HIST: usize = 16;                                // 47's positions, one per 0.25 s

#[derive(Clone, Copy)]
struct Zone { id: i32, name: [u8; 32], n: usize, p: [[f32; 2]; MAXP] }
#[derive(Clone, Copy)]
struct Unit { name: [u8; 24], mobile: bool, n: usize, mname: [[u8; 40]; MAXM], mpos: [[f32; 2]; MAXM], tlo: [usize; MAXM] }
#[derive(Clone, Copy)]
struct Tx { at: f32, unit: usize, sound: u8, commit: bool, text: [u8; LINE] }   // sound: 1 report, 2 copy, 3 hold, 4 lost
const Z0: Zone = Zone { id: 0, name: [0; 32], n: 0, p: [[0.0; 2]; MAXP] };
const U0: Unit = Unit { name: [0; 24], mobile: false, n: 0, mname: [[0; 40]; MAXM], mpos: [[0.0; 2]; MAXM], tlo: [0; MAXM] };
const T0: Tx = Tx { at: 0.0, unit: 0, sound: 0, commit: false, text: [0; LINE] };

struct Cfg { delay: f32, reply: f32, gap: f32, commit: usize, reserve: usize, search_s: i32, go_s: i32, radius_cm: i32,
             spread_cm: f32, voice: bool, text: bool, text_s: f32 }
static mut CFG: Cfg = Cfg { delay: 1.2, reply: 2.6, gap: 20.0, commit: 2, reserve: 1, search_s: 60, go_s: 90, radius_cm: 1500,
                            spread_cm: 2500.0, voice: true, text: true, text_s: 6.0 };
static RD_ON: AtomicUsize = AtomicUsize::new(0);

struct St {
    hero: usize, tag_try: f32, loaded: bool, resolved: bool,
    zones: [Zone; MAXZ], nz: usize, units: [Unit; MAXU], nu: usize, grid: [f32; 5], has_grid: bool,
    hist: [[f32; 2]; HIST], hn: usize, hist_at: f32,
    q: [Tx; MAXQ],
    active: bool, last_contact: bool, last_at: f32, last_zone: i32, spot: [f32; 3], committed: [bool; MAXU], spot_zone: usize,
    lines: [[u8; LINE]; 2], line_at: [f32; 2], cfg_at: f32,
}
static mut ST: St = St { hero: 0, tag_try: -10.0, loaded: false, resolved: false, zones: [Z0; MAXZ], nz: 0, units: [U0; MAXU], nu: 0,
    grid: [0.0; 5], has_grid: false, hist: [[0.0; 2]; HIST], hn: 0, hist_at: 0.0, q: [T0; MAXQ], active: false, last_contact: false, last_at: -1000.0,
    last_zone: -1, spot: [0.0; 3], committed: [false; MAXU], spot_zone: usize::MAX, lines: [[0; LINE]; 2], line_at: [-1000.0; 2], cfg_at: -10.0 };

#[no_mangle]
pub static mut c47menu_radio: [i32; 16] = [0; 16];
#[no_mangle]
pub static mut c47menu_radio_text: [u8; LINE] = [0; LINE];
unsafe fn dbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_radio) as *mut i32).add(i) }
unsafe fn st() -> &'static mut St { &mut *core::ptr::addr_of_mut!(ST) }
unsafe fn cfg() -> &'static Cfg { &*core::ptr::addr_of!(CFG) }

// ---------------------------------------------------------------- small helpers (no_std)
struct W<'a> { b: &'a mut [u8], n: usize }
impl<'a> W<'a> {
    fn s(&mut self, t: &[u8]) -> &mut Self { for &c in t { if c == 0 { break; } if self.n + 1 < self.b.len() { self.b[self.n] = c; self.n += 1; } } self.b[self.n] = 0; self }
    fn i(&mut self, v: i32) -> &mut Self {
        let mut d = [0u8; 12]; let mut k = 0; let mut x = if v < 0 { -(v as i64) } else { v as i64 };
        if x == 0 { d[0] = b'0'; k = 1; }
        while x > 0 { d[k] = b'0' + (x % 10) as u8; x /= 10; k += 1; }
        if v < 0 { self.s(b"-"); }
        while k > 0 { k -= 1; let c = [d[k]]; self.s(&c); }
        self
    }
}
fn parse_i(b: &[u8], i: &mut usize) -> Option<i32> {
    while *i < b.len() && (b[*i] == b' ' || b[*i] == b',' || b[*i] == b';') { *i += 1; }
    let neg = *i < b.len() && b[*i] == b'-'; if neg { *i += 1; }
    let s = *i; let mut v: i64 = 0;
    while *i < b.len() && b[*i].is_ascii_digit() { v = v * 10 + (b[*i] - b'0') as i64; *i += 1; }
    if *i == s { return None; }
    Some(if neg { -v } else { v } as i32)
}
fn zlen(b: &[u8]) -> usize { b.iter().position(|&c| c == 0).unwrap_or(b.len()) }

unsafe fn set_si(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}
unsafe fn alive(nv: &Nav, t: usize) -> bool {
    t != 0 && ok(t, 0xa48) && u32at(t) == rl(nv, VT_TLO) && *((t + 0x76e) as *const u8) != 1 && u32at(t + 0xa43) != 0
}
unsafe fn root(t: usize) -> Option<[f32; 3]> {
    crate::sedative::world_spot(t)   // world spot (vfunc 0x190): his group's +8 is parent-space (C1_4's CenterRoom men, ~22 m off; Antigravity 12-25)
}
/// The character a script ref names (the TLO itself or its group; hunt.rs tlo_of_ref).
unsafe fn tlo_of_ref(nv: &Nav, r: i32) -> usize {
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    let o = f(r as u32 as usize);
    if o == 0 || !ok(o, 0x48) { return 0; }
    if ok(o, 0xa48) && u32at(o) == rl(nv, VT_TLO) { return o; }
    let mut hit = 0;
    let vt = rl(nv, VT_TLO);
    for_objects(nv, &mut |t| { if hit == 0 && u32at(t) == vt && ok(t, 0xa48) && u32at(t + 0x44) == o { hit = t; } });
    hit
}

// ---------------------------------------------------------------- level data
unsafe fn load(nv: &Nav) {
    let s = st();
    let mut buf = [0u8; 600];
    // the level: the pushed scene (as rating.rs); a headless test's private copy (rrtest_*.zip) names none, so
    // [Radio] Level=C4_1 stands in when the scene gives nothing
    let mut tag = [0u8; 24];
    match crate::playtest::level_from_scene() {
        Some(t) => tag = t,
        None => {
            crate::rating::ini_str(b"Radio\0", b"Level\0", &mut buf);
            if buf[0] == 0 { return; }
            let n = zlen(&buf).min(23); tag[..n].copy_from_slice(&buf[..n]);
        }
    }
    let mut sect = [0u8; 32];
    let mut w = W { b: &mut sect, n: 0 }; w.s(b"Radio_").s(&tag);
    CUR_SECT = sect;
    s.loaded = true;                                   // tried once per mission (no section = not a radio level)
    crate::rating::ini_str(&sect, b"Zones\0", &mut buf);
    let mut i = 0; let nz = parse_i(&buf, &mut i).unwrap_or(0).clamp(0, MAXZ as i32) as usize;
    s.nz = 0;
    for k in 0..nz {
        let mut key = [0u8; 8]; let mut w = W { b: &mut key, n: 0 }; w.s(b"Z").i(k as i32 + 1);
        crate::rating::ini_str(&sect, &key, &mut buf);
        let n = zlen(&buf); let b = &buf[..n];
        let Some(p1) = b.iter().position(|&c| c == b'|') else { continue };
        let Some(p2r) = b[p1 + 1..].iter().position(|&c| c == b'|') else { continue };
        let p2 = p1 + 1 + p2r;
        let mut z = Z0;
        let mut j = 0; z.id = parse_i(&b[..p1], &mut j).unwrap_or(0);
        let nm = &b[p1 + 1..p2]; let m = nm.len().min(31); z.name[..m].copy_from_slice(&nm[..m]);
        let mut j = p2 + 1;
        while z.n < MAXP {
            let Some(x) = parse_i(b, &mut j) else { break };
            let Some(y) = parse_i(b, &mut j) else { break };
            z.p[z.n] = [x as f32, y as f32]; z.n += 1;
        }
        if z.n >= 3 { s.zones[s.nz] = z; s.nz += 1; }
    }
    crate::rating::ini_str(&sect, b"Grid\0", &mut buf);
    let mut j = 0; let mut g = [0f32; 5]; let mut have = 0;
    for k in 0..5 { if let Some(v) = parse_i(&buf, &mut j) { g[k] = v as f32; have += 1; } }
    s.has_grid = have == 5 && g[2] > 0.0; s.grid = g;
    crate::rating::ini_str(&sect, b"Units\0", &mut buf);
    let mut i = 0; let nu = parse_i(&buf, &mut i).unwrap_or(0).clamp(0, MAXU as i32) as usize;
    s.nu = 0;
    for k in 0..nu {
        let mut key = [0u8; 8]; let mut w = W { b: &mut key, n: 0 }; w.s(b"U").i(k as i32 + 1);
        crate::rating::ini_str(&sect, &key, &mut buf);
        let n = zlen(&buf); let b = &buf[..n];
        let Some(p1) = b.iter().position(|&c| c == b'|') else { continue };
        let Some(p2r) = b[p1 + 1..].iter().position(|&c| c == b'|') else { continue };
        let p2 = p1 + 1 + p2r;
        let mut u = U0;
        let m = p1.min(23); u.name[..m].copy_from_slice(&b[..m]);
        u.mobile = b[p1 + 1..p2].first() == Some(&b'1');
        // men: name@x,z;name@x,z... (rr_jungle_radio.units: the engine's character name + start position, cm)
        for man in b[p2 + 1..].split(|&c| c == b';') {
            if u.n >= MAXM { break; }
            let Some(at) = man.iter().position(|&c| c == b'@') else { continue };
            let mut j = at + 1;
            let (Some(x), Some(z)) = (parse_i(man, &mut j), parse_i(man, &mut j)) else { continue };
            let m = at.min(39); u.mname[u.n][..m].copy_from_slice(&man[..m]);
            u.mpos[u.n] = [x as f32, z as f32]; u.n += 1;
        }
        if u.n > 0 { s.units[s.nu] = u; s.nu += 1; }
    }
    *dbg(13) = s.nu as i32;
    let _ = nv;
}

// After a load / respawn (bughunt-ai.md 5) the men stand where the save put them, not at their start spots, so the
// start-position match below lost or swapped C4_1's ~20 same-named "ColumbianSoldier_01" patrols (> 30 m from any
// start = no unit; reports from the wrong unit, the wrong men committed). A fresh copy builds its object table in the
// same order every time (saves.rs finds same-named men by that: checkpoint::ordinal), so the position match is made in
// a copy no load ran in, each man's ordinal among the characters of his name is kept per level, and a loaded copy finds
// his men by those ordinals. (No ordinals yet - the first copy of the run was a load - = the position match, as before.)
static mut CUR_SECT: [u8; 32] = [0; 32];                         // the level's [Radio_<tag>] section (load)
static mut ORD_SECT: [u8; 32] = [0; 32];                         // the level ORD was learned in ("" = none)
static mut ORD: [[u8; MAXM]; MAXU] = [[0xff; MAXM]; MAXU];       // unit, man -> ordinal (0xff = not found)
static mut COPY_LOADED: bool = false;                            // a load / restart / respawn ran in this copy
/// Script refs differ per run, so each man is found by his character's name ([tlo+0x44]+0x34) and, among same-named
/// ones (the posts' "ColumbianSoldier_01" x20), by the start position nearest to the ini's (within 30 m) - or, in a
/// loaded copy, by the ordinal learned that way in a fresh one.
unsafe fn resolve_units(nv: &Nav) {
    let s = st();
    let list = crate::checkpoint::chars_list(nv);
    let by_ord = COPY_LOADED && ord_known();
    if by_ord {
        let ord = &*core::ptr::addr_of!(ORD);
        let mut n = 0;
        for u in 0..s.nu {
            for m in 0..s.units[u].n {
                let want = s.units[u].mname[m]; let o = ord[u.min(MAXU - 1)][m] as usize;
                let mut k = 0usize; let mut t = 0usize;
                if o != 0xff {
                    for &c in list {
                        if !same_name40(group_name(c), &want) { continue; }
                        if k == o { if ok(c, 0xa48) { t = c; } break; }
                        k += 1;
                    }
                }
                s.units[u].tlo[m] = t;
                if t != 0 { n += 1; }
            }
        }
        *dbg(9) = n; *dbg(15) = 2;
        ord_dbg(list);
        s.resolved = true;
        return;
    }
    const MAXC: usize = 160;
    let mut cs = [(0usize, 0usize, [0f32; 2], false); MAXC]; let mut nc = 0;   // (tlo, name ptr, pos, taken)
    let vt = rl(nv, VT_TLO);
    for_objects(nv, &mut |t| {
        if nc >= MAXC || u32at(t) != vt || !ok(t, 0xa48) { return; }
        let g = u32at(t + 0x44);
        if !ok(g, 0x38) { return; }
        let nm = u32at(g + 0x34);
        if !ok(nm, 24) { return; }
        let Some(p) = root(t) else { return };                   // the ini's places are world places (C4_3's lab, 443 m off the origin)
        cs[nc] = (t, nm, [p[0], p[2]], false); nc += 1;
    });
    let same = |nm: usize, want: &[u8; 40]| -> bool {
        let n = zlen(want);
        (0..n).all(|k| *((nm + k) as *const u8) == want[k]) && *((nm + n) as *const u8) == 0
    };
    let mut n = 0;
    for u in 0..s.nu {
        for m in 0..s.units[u].n {
            let want = s.units[u].mname[m]; let at = s.units[u].mpos[m];
            let cnt = (0..nc).filter(|&k| same(cs[k].1, &want)).count();
            let mut best = (usize::MAX, f32::MAX);
            for k in 0..nc {
                if cs[k].3 || !same(cs[k].1, &want) { continue; }
                let d = (cs[k].2[0] - at[0]) * (cs[k].2[0] - at[0]) + (cs[k].2[1] - at[1]) * (cs[k].2[1] - at[1]);
                if d < best.1 { best = (k, d); }
            }
            let t = if best.0 != usize::MAX && (cnt == 1 || best.1 < 3000.0 * 3000.0) { cs[best.0].3 = true; cs[best.0].0 } else { 0 };
            s.units[u].tlo[m] = t;
            if t != 0 { n += 1; }
        }
    }
    *dbg(9) = n; *dbg(15) = 1;
    if !COPY_LOADED {                                            // a fresh copy: learn the ordinals
        let ord = &mut *core::ptr::addr_of_mut!(ORD);
        *ord = [[0xff; MAXM]; MAXU];
        for u in 0..s.nu.min(MAXU) {
            for m in 0..s.units[u].n {
                let t = s.units[u].tlo[m];
                ord[u][m] = if t == 0 { 0xff } else { match crate::checkpoint::ordinal(list, t) { Some(o) if o < 0xff => o as u8, _ => 0xff } };
            }
        }
        ORD_SECT = CUR_SECT;
    }
    ord_dbg(list);
    s.resolved = true;
}
/// Ordinals were learned for this level (a fresh copy of it ran before in this game run).
unsafe fn ord_known() -> bool { CUR_SECT[0] != 0 && *core::ptr::addr_of!(ORD_SECT) == *core::ptr::addr_of!(CUR_SECT) }
/// The character name at `nm` is `want` (NUL-terminated).
unsafe fn same_name40(nm: usize, want: &[u8; 40]) -> bool {
    let n = zlen(want);
    ok(nm, n + 1) && (0..n).all(|k| *((nm + k) as *const u8) == want[k]) && *((nm + n) as *const u8) == 0
}
/// Tests: c47menu_radio[14] = a hash of every unit's men as (unit, man, ordinal among his name) - the same in a fresh
/// copy and after a load when the same men were found.
unsafe fn ord_dbg(list: &[usize]) {
    let s = st();
    let mut h: u32 = 2166136261;
    for u in 0..s.nu {
        for m in 0..s.units[u].n {
            let t = s.units[u].tlo[m];
            let o = if t == 0 { 0xffff } else { crate::checkpoint::ordinal(list, t).unwrap_or(0xfffe) as u32 };
            for v in [u as u32, m as u32, o] { h = (h ^ v).wrapping_mul(16777619); }
        }
    }
    *dbg(14) = h as i32;
}

fn inside(z: &Zone, x: f32, y: f32) -> bool {
    let mut c = false; let n = z.n;
    for i in 0..n {
        let (x1, y1) = (z.p[i][0], z.p[i][1]); let (x2, y2) = (z.p[(i + 1) % n][0], z.p[(i + 1) % n][1]);
        if (y1 > y) != (y2 > y) && x < x1 + (y - y1) * (x2 - x1) / (y2 - y1) { c = !c; }
    }
    c
}
unsafe fn zone_at(x: f32, z: f32) -> usize {
    let s = st();
    for k in 0..s.nz { if inside(&s.zones[k], x, z) { return k; } }
    usize::MAX
}

/// 8-way heading of (dx, dz): +Z north, +X east (tan 22.5 deg = 0.4142).
fn heading(dx: f32, dz: f32) -> &'static [u8] {
    let (ax, az) = (dx.abs(), dz.abs());
    if ax < 0.4142 * az { return if dz > 0.0 { b"north" } else { b"south" }; }
    if az < 0.4142 * ax { return if dx > 0.0 { b"east" } else { b"west" }; }
    match (dx > 0.0, dz > 0.0) { (true, true) => b"northeast", (false, true) => b"northwest", (true, false) => b"southeast", _ => b"southwest" }
}

/// "zone 4, U'wa village" / "grid F6" / "" into w.
unsafe fn where_text(w: &mut W, x: f32, z: f32) -> i32 {
    let s = st();
    let k = zone_at(x, z);
    if k != usize::MAX {
        w.s(b"zone ").i(s.zones[k].id).s(b", ").s(&s.zones[k].name);
        return s.zones[k].id;
    }
    if s.has_grid {
        let g = s.grid;
        let ci = ((x - g[0]) / g[2]) as i32; let ri = ((g[1] - z) / g[2]) as i32;
        if x >= g[0] && z <= g[1] && ci < g[3] as i32 && ri < g[4] as i32 {
            let c = [b'A' + ci as u8]; w.s(b"grid ").s(&c).i(ri + 1);
            return 0;
        }
    }
    w.s(b"unknown area");
    0
}

unsafe fn unit_of(t: usize) -> usize {
    let s = st();
    for u in 0..s.nu { for m in 0..s.units[u].n { if s.units[u].tlo[m] == t { return u; } } }
    usize::MAX
}
unsafe fn speaker(nv: &Nav, u: usize) -> usize {
    let s = st();
    for m in 0..s.units[u].n { let t = s.units[u].tlo[m]; if alive(nv, t) { return t; } }
    0
}
unsafe fn unit_dist2(nv: &Nav, u: usize, p: [f32; 3]) -> f32 {
    let s = st(); let mut best = f32::MAX;
    for m in 0..s.units[u].n {
        let t = s.units[u].tlo[m];
        if !alive(nv, t) { continue; }
        if let Some(q) = root(t) { let d = (q[0] - p[0]) * (q[0] - p[0]) + (q[2] - p[2]) * (q[2] - p[2]); if d < best { best = d; } }
    }
    best
}

unsafe fn queue(tx: Tx) {
    let s = st();
    if let Some(k) = (0..MAXQ).find(|&k| s.q[k].sound == 0) { s.q[k] = tx; }
}
unsafe fn line(u: usize, at: f32, sound: u8, commit: bool, f: &mut dyn FnMut(&mut W)) -> Tx {
    let s = st();
    let mut t = Tx { at, unit: u, sound, commit, text: [0; LINE] };
    let mut w = W { b: &mut t.text, n: 0 };
    w.s(&s.units[u].name).s(b": ");
    f(&mut w);
    t
}

// ---------------------------------------------------------------- reports
/// A soldier saw 47 (contact = true) or lost him (a hunt call).
unsafe fn report(nv: &Nav, r: i32, contact: bool) {
    let s = st(); let c = cfg();
    let t = tlo_of_ref(nv, r);
    if t == 0 { return; }
    let u = unit_of(t);
    if u == usize::MAX { return; }
    let h = hero(nv);
    if h == 0 || !ok(h, 0x8f4) { return; }
    let now = sus_now(nv);
    let p = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
    let zk = zone_at(p[0], p[2]);
    let zid = if zk == usize::MAX { 0 } else { s.zones[zk].id };
    // contact: again only after GapS s or in another zone; lost: not twice within 4 s (a contact just before is fine)
    if s.active && zid == s.last_zone && contact == s.last_contact && now - s.last_at < if contact { c.gap } else { 4.0 } { return; }
    // 47's heading over the last ~2 s
    let back = 8usize.min(s.hn.saturating_sub(1));
    let (mut dx, mut dz) = (0.0, 0.0);
    if back > 0 {
        let a = s.hist[(s.hn - 1 - back) % HIST]; dx = p[0] - a[0]; dz = p[2] - a[1];
    }
    let moving = dx * dx + dz * dz > 150.0 * 150.0;
    let first = !s.active;
    let new_zone = !first && zid != s.last_zone;
    s.active = true; s.last_at = now; s.last_zone = zid; s.last_contact = contact; s.spot = p; s.spot_zone = zk;
    *dbg(5) = zid; *dbg(6) = r;
    let tx = line(u, now + c.delay, 1, false, &mut |w| {
        if contact { w.s(if new_zone { b"Intruder now in " } else { b"Contact! Intruder in " }); }
        else { w.s(b"Lost visual on the intruder - "); }
        where_text(w, p[0], p[2]);
        if moving { w.s(if contact { b", moving " } else { b", last seen moving " }).s(heading(dx, dz)); }
        w.s(b".");
    });
    queue(tx);
    // the answers: the nearest mobile units commit, the farthest Reserve hold
    let mut cand = [(0usize, 0f32); MAXU]; let mut n = 0;
    for v in 0..s.nu {
        if v == u || !s.units[v].mobile { continue; }
        let d = unit_dist2(nv, v, p);
        if d == f32::MAX { continue; }
        cand[n] = (v, d); n += 1;
    }
    let cs = &mut cand[..n];
    for i in 1..cs.len() { let mut k = i; while k > 0 && cs[k - 1].1 > cs[k].1 { cs.swap(k - 1, k); k -= 1; } }
    let can = n.saturating_sub(c.reserve);
    let mut when = now + c.delay + c.reply;
    let mut said = 0;
    for i in 0..can.min(c.commit) {
        let v = cs[i].0;
        let again = s.committed[v];
        s.committed[v] = true;
        if again {                                     // already on the way: redirected without a word
            commit(nv, v); continue;
        }
        let zone = zid;
        let tx = line(v, when, 2, true, &mut |w| {
            w.s(b"Copy, moving to intercept");
            if zone > 0 { w.s(b" in zone ").i(zone); }
            w.s(b".");
        });
        queue(tx); when += 2.2; said += 1;
    }
    if first && n > can {
        let v = cs[n - 1].0;
        let tx = line(v, when, 3, false, &mut |w| { w.s(b"Copy. Holding our route."); });
        queue(tx);
    }
    let _ = said;
}

/// The men of unit u get the radio event: the spot, then points towards the zone's nearest edge midpoints.
unsafe fn commit(nv: &Nav, u: usize) {
    let s = st(); let c = cfg();
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return; }
    let post: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    let name = rl(nv, SND_NAME);
    let sp = s.spot;
    // edge midpoints of the zone, nearest first
    let mut mids = [([0f32; 2], 0f32); MAXP]; let mut nm = 0;
    if s.spot_zone != usize::MAX {
        let z = s.zones[s.spot_zone];
        for i in 0..z.n {
            let a = z.p[i]; let b = z.p[(i + 1) % z.n];
            let m = [(a[0] + b[0]) * 0.5, (a[1] + b[1]) * 0.5];
            let d = (m[0] - sp[0]) * (m[0] - sp[0]) + (m[1] - sp[2]) * (m[1] - sp[2]);
            mids[nm] = (m, d); nm += 1;
        }
        let ms = &mut mids[..nm];
        for i in 1..ms.len() { let mut k = i; while k > 0 && ms[k - 1].1 > ms[k].1 { ms.swap(k - 1, k); k -= 1; } }
    }
    let mut k = 0usize;
    for m in 0..s.units[u].n {
        let t = s.units[u].tlo[m];
        if !alive(nv, t) { continue; }
        let mut pt = [sp[0], sp[2]];
        if k > 0 && nm > 0 {
            let (e, d2) = mids[(k - 1) % nm];
            let d = sqrt(d2);
            let f = if d > c.spread_cm { c.spread_cm / d } else { 1.0 };
            pt = [sp[0] + (e[0] - sp[0]) * f, sp[2] + (e[1] - sp[2]) * f];
        }
        k += 1;
        let brain = u32at(t + 0xa43);
        if brain == 0 { continue; }
        let d = match root(t) { Some(q) => sqrt((q[0] - pt[0]) * (q[0] - pt[0]) + (q[2] - pt[1]) * (q[2] - pt[1])) * 0.01, None => 0.0 };
        let ev: [u32; 8] = [pt[0].to_bits(), sp[1].to_bits(), pt[1].to_bits(), RADIO_TYPE, d.to_bits(), 0, 0, 0];
        post(mgr, brain, name, ev.as_ptr());
        *dbg(2) += 1;
    }
    *dbg(11) = u as i32 + 1;
}

/// The scripts' PlaySound on a character (TLO vtable only; knives.rs throw_sound): 0 = no sound of that name.
unsafe fn play(nv: &Nav, t: usize, name: &[u8]) -> u32 {
    if !alive(nv, t) || !ok(u32at(t + 0x8c1), 0x10) { return 0; }
    let f: unsafe extern "thiscall" fn(usize, *const u8) -> u32 = core::mem::transmute(u32at(u32at(t) + 0x8e4));
    f(t, name.as_ptr())
}

unsafe fn say(nv: &Nav, tx: &Tx, now: f32) {
    let s = st(); let c = cfg();
    let t = speaker(nv, tx.unit);
    if t == 0 { return; }                              // the whole unit is dead: nobody answers
    if c.voice {
        let nm: &[u8] = match tx.sound { 1 => b"RR_RadioReport\0", 2 => b"RR_RadioCopy\0", 3 => b"RR_RadioHold\0", _ => b"RR_RadioLost\0" };
        if play(nv, t, nm) != 0 { *dbg(7) += 1; } else { *dbg(8) += 1; }
    }
    match tx.sound { 1 => *dbg(0) += 1, 2 => *dbg(1) += 1, 3 => *dbg(3) += 1, _ => *dbg(4) += 1 }
    if tx.commit { commit(nv, tx.unit); }
    s.lines[0] = s.lines[1]; s.line_at[0] = s.line_at[1];
    s.lines[1] = tx.text; s.line_at[1] = now;
    let out = &mut *core::ptr::addr_of_mut!(c47menu_radio_text);
    *out = tx.text;
}

/// hunt.rs hu_frame: a guard lost 47 and called for help (ref = the caller).
pub(crate) unsafe fn rd_lost(nv: &Nav, r: i32) {
    if RD_ON.load(SeqCst) == 0 || !st().resolved { return; }
    report(nv, r, false);
}

/// Game thread, every frame (overlay.rs ov_swap).
pub(crate) unsafe fn rd_frame() {
    if RD_ON.load(SeqCst) == 0 { return; }
    let Some(nv) = &NAV else { return };
    let h = hero(nv);
    if h == 0 || !ok(h, 0x8f4) { return; }
    let s = st(); let c = cfg();
    let now = sus_now(nv);
    if h != s.hero {                                   // a new mission / load: start over
        COPY_LOADED = crate::load_lock::load_running(); *dbg(15) = 0;
        let keep_cfg = s.cfg_at;
        *s = St { hero: h, tag_try: -10.0, loaded: false, resolved: false, zones: [Z0; MAXZ], nz: 0, units: [U0; MAXU], nu: 0,
            grid: [0.0; 5], has_grid: false, hist: [[0.0; 2]; HIST], hn: 0, hist_at: 0.0, q: [T0; MAXQ], active: false, last_contact: false, last_at: -1000.0,
            last_zone: -1, spot: [0.0; 3], committed: [false; MAXU], spot_zone: usize::MAX, lines: [[0; LINE]; 2], line_at: [-1000.0; 2], cfg_at: keep_cfg };
        s.cfg_at = -10.0;
    }
    if !s.loaded {
        if now > 0.5 && (now - s.tag_try > 1.0 || now < s.tag_try) { s.tag_try = now; load(nv); }
        return;
    }
    if s.nu == 0 { return; }
    *dbg(10) += 1;
    if !s.resolved {
        // a load: with ordinals for this level, wait until the men are put back (then found by ordinal); without, the
        // start-position match as before (it may still run before the replay moves them)
        if crate::load_lock::load_running() { COPY_LOADED = true; if ord_known() { return; } }
        if now > 2.0 { resolve_units(nv); }
        return;
    }
    if now - s.cfg_at > 1.0 || now < s.cfg_at {
        s.cfg_at = now;
        set_si(nv, b"RR_RadioGoS\0", c.go_s); set_si(nv, b"RR_RadioSearchS\0", c.search_s); set_si(nv, b"RR_RadioRadiusCm\0", c.radius_cm);
    }
    let p = [f32at(h + 0x8e8), f32at(h + 0x8f0)];
    if now - s.hist_at >= 0.25 || now < s.hist_at { s.hist_at = now; s.hist[s.hn % HIST] = p; s.hn += 1; }
    let r = scene_int(nv, b"RR_RadioSpot\0");
    if r != 0 { set_si(nv, b"RR_RadioSpot\0", 0); report(nv, r, true); }
    let g = scene_int(nv, b"RR_RadioGiveUp\0");
    if g != 0 {
        set_si(nv, b"RR_RadioGiveUp\0", 0);
        if s.active && now - s.last_at > 8.0 {
            let t = tlo_of_ref(nv, g);
            let u = if t != 0 { unit_of(t) } else { usize::MAX };
            if u != usize::MAX {
                let tx = line(u, now + 0.8, 4, false, &mut |w| { w.s(b"Lost him. Back to patrol - stay sharp."); });
                queue(tx);
                s.active = false; s.committed = [false; MAXU];
            }
        }
    }
    if s.active && now - s.last_at > 180.0 { s.active = false; s.committed = [false; MAXU]; }
    for k in 0..MAXQ {
        if s.q[k].sound != 0 && now >= s.q[k].at {
            let tx = s.q[k]; s.q[k].sound = 0;
            say(nv, &tx, now);
        }
    }
}

/// The RADIO lines (bottom left, above the subtitles): the newest two for TextS s.
pub(crate) unsafe fn rd_draw(g: &Gl, hdc: usize) {
    if RD_ON.load(SeqCst) == 0 || !cfg().text { return; }
    let Some(nv) = &NAV else { return };
    let s = st();
    if s.nu == 0 { return; }
    let now = sus_now(nv);
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let lh = (if r[3] / 24 < 14 { 14 } else { r[3] / 24 }) as f32 * 0.9;
    let x = r[2] as f32 / 40.0;
    let mut row = 0;
    for k in 0..2 {
        let age = now - s.line_at[k];
        if age < 0.0 || age > cfg().text_s || s.lines[k][0] == 0 { continue; }
        let mut buf = [0u8; LINE + 8];
        let mut wr = W { b: &mut buf, n: 0 }; wr.s(b"RADIO  ").s(&s.lines[k]);
        let y = r[3] as f32 * 0.70 + row as f32 * lh;
        ov_draw_pos(g, hdc, &buf, Some(x), Some(y), (0.62, 1.0, 0.62), 0.8);
        row += 1;
    }
}

/// At start: ini [Radio].
pub(crate) unsafe fn rd_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let g = |key: &[u8], def: i32| f(b"Radio\0".as_ptr(), key.as_ptr(), def, ini) as i32;
    if g(b"Enabled\0", 0) == 0 { return; }
    CFG = Cfg {
        delay: g(b"DelayMs\0", 1200).clamp(0, 20000) as f32 / 1000.0, reply: g(b"ReplyMs\0", 2600).clamp(0, 20000) as f32 / 1000.0,
        gap: g(b"GapS\0", 20).clamp(1, 600) as f32, commit: g(b"Commit\0", 2).clamp(0, 8) as usize,
        reserve: g(b"Reserve\0", 1).clamp(0, 8) as usize, search_s: g(b"SearchS\0", 60).max(1), go_s: g(b"GoS\0", 90).max(1),
        radius_cm: g(b"RadiusCm\0", 1500).max(1), spread_cm: g(b"SpreadCm\0", 2500).max(0) as f32,
        voice: g(b"Voice\0", 1) != 0, text: g(b"Text\0", 1) != 0, text_s: g(b"TextS\0", 6).clamp(1, 60) as f32,
    };
    RD_ON.store(1, SeqCst);
}
