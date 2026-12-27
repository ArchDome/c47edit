//! c47menu: mission statistics, Silent Assassin state and its HUD circle (tasks/SPEC_RATING.md; switch [Menu] Rating).
//!
//! Where the numbers come from. Everything is kept as scene ints / floats named RR_St*, so the F5 / F9 / autosave /
//! respawn code (saves.rs scene values: everything that differs from the level's start is saved and put back) restores
//! the statistics with the rest of the mission and no save format change is needed.
//!   scripts (tools/rr_stats.py, Being.sdl + Guard.sdl): RR_StKGrd / RR_StKCiv / RR_StKTgt kills by the dying
//!     character's DNA code (2 guard, 1 civilian, else target / special), RR_StBodies bodies found by a guard,
//!     RR_StWit witnesses (guards who recognised 47), RR_StSpot times spotted (20 s apart), RR_StAlarm alarms
//!     (a guard goes for 47, 20 s apart).
//!   here, every frame (ov_swap): RR_StShots (47's shots: shot.rs SHOT_HERO deltas), RR_StDisg (his outfit changed)
//!     and the time taken (script time, which saves.rs rebases after a load = System.GetTime).
//! Silent Assassin (the rule, like Hitman 2 / Contracts): it is held while NO non-target was killed (guards and
//! civilians both count), NO body was found, NO guard recognised 47 (a witness / spotted) and NO alarm was raised.
//! Shots, disguises and time do not matter. Derived from the counters on every read, so loading an older save gives
//! it back. The circle: bottom left, small, green while held, red once lost.
#![allow(unused_imports)]
use crate::sa_font::{sf_draw, RED_RULE, SHADOW, TIGHT};
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static RT_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static RT_CIRCLE: AtomicUsize = AtomicUsize::new(1);
pub(crate) static RT_GPS: AtomicUsize = AtomicUsize::new(0);
pub(crate) static RT_SCREEN: AtomicUsize = AtomicUsize::new(1);   // [Menu] RatingScreen
static RT_SHOW: AtomicUsize = AtomicUsize::new(0);                // the end-of-mission screen is up
static mut SNAP: Stats = Stats { k_guard: 0, k_civ: 0, k_target: 0, bodies: 0, witnesses: 0, spotted: 0, alarms: 0, shots: 0, disguises: 0, sedated: 0, time: 0.0,
    hits: 0, heads: 0, hs_kills: 0, hurt: 0, dmg: 0 };

// ---- which mission this is, and which characters are its targets (data: c47menu.ini, written by build_mod.py from
// tools/rating_targets.py). [RatingTargets] <level tag> = comma-separated group-name prefixes (case-insensitive) of the
// characters whose death is a mission target (killing one never costs Silent Assassin); [Rating] NoRating = level tags
// with no rating at all (the training mission). The tag comes from the level's own objects (names like
// "C1_HongKong/C1_2-Facade.zip" -> "C1_2", the way playtest.rs finds it).
static mut TAG: [u8; 8] = [0; 8];
static mut TGT: [u8; 256] = [0; 256];
static mut NORATE: bool = false;
// weights of the rating ladder, [Rating] in c47menu.ini (defaults = tasks/SPEC_RATING.md section 3)
static mut RW: [i32; 12] = [20, 4, 3, 2, 6, 8, 20, 50, 100, 0, 1, 4];
const RW_KEYS: [&[u8]; 12] = [b"WeightCivilian\0", b"WeightGuard\0", b"WeightBody\0", b"WeightWitness\0", b"WeightSpotted\0", b"WeightAlarm\0",
    b"ProfessionalMax\0", b"HitmanMax\0", b"ButcherMax\0", b"ProfessionalCivilians\0", b"HitmanCivilians\0", b"ButcherCivilians\0"];
unsafe fn load_weights() {
    for i in 0..12 {
        let mut b = [0u8; 12]; ini_str(b"Rating\0", RW_KEYS[i], &mut b);
        let (mut v, mut any, mut neg) = (0i32, false, false);
        for (j, &c) in b.iter().enumerate() { if c == 0 { break; } if j == 0 && c == b'-' { neg = true; } else if c.is_ascii_digit() { v = v.saturating_mul(10).saturating_add((c - b'0') as i32); any = true; } else { break; } }
        if any { RW[i] = if neg { -v } else { v }; }
    }
    let num = |sect: &[u8], key: &[u8]| -> Option<i32> {
        let mut b = [0u8; 12]; ini_str(sect, key, &mut b);
        let n = b.iter().position(|&c| c == 0).unwrap_or(0);
        if n == 0 || !b[..n].iter().all(|c| c.is_ascii_digit()) { return None; }
        Some(b[..n].iter().fold(0i32, |a, &c| a.saturating_mul(10).saturating_add((c - b'0') as i32)))
    };
    ba_settings(&mut |key| num(b"Rating\0", key));                // badass.rs: BadassSlips, BadassMinKills
    sm_settings(&mut |key| num(b"SlowMo\0", key));                // slowmo.rs: Meter, Seconds, the refill table
    if let Some(v) = num(b"Menu\0", b"LiveTimer\0") { BA_LIVE_TIME.store((v != 0) as usize, SeqCst); }   // badass.rs live HUD
    if let Some(v) = num(b"Menu\0", b"LiveStats\0") { BA_LIVE_STATS.store((v != 0) as usize, SeqCst); }
}
static mut IGNORE_KILLS: bool = false;   // [Rating] IgnoreKills: every death counts as a target (C5_2: Ort-Meyer + his clones)
static mut TAG_TRY: f32 = -100.0;
static mut TAG_SCANS: u32 = 0;           // tries without a level name since this 47 (name_scan_due)
static mut TAG_TICK: u32 = 0;            // GetTickCount of the last tag scan (load_level)

pub(crate) unsafe fn ini_str(sect: &[u8], key: &[u8], out: &mut [u8]) {
    ini_str_in(core::ptr::addr_of!(INI) as *const u8, sect, key, out)
}
/// Same, from another ini file (NUL-terminated path), e.g. c47hunt.ini (hunt.rs).
pub(crate) unsafe fn ini_str_in(path: *const u8, sect: &[u8], key: &[u8], out: &mut [u8]) {
    out[0] = 0;
    let f = RT_GPS.load(SeqCst);
    if f == 0 { return; }
    let gps: FnGetPrivateProfileStringA = core::mem::transmute(f);
    gps(sect.as_ptr(), key.as_ptr(), b"\0".as_ptr(), out.as_mut_ptr(), out.len() as u32, path);
}
fn in_list(list: &[u8], word: &[u8]) -> bool {
    let n = list.iter().position(|&c| c == 0).unwrap_or(list.len());
    list[..n].split(|&c| c == b',' || c == b' ').any(|w| !w.is_empty() && w.len() == word.len() && w.eq_ignore_ascii_case(word))
}
unsafe fn level_tag_from(nm: usize, out: &mut [u8; 8]) -> bool {
    if !ok(nm, 40) { return false; }
    let mut i = 0usize;
    while i < 40 && *((nm + i) as *const u8) != b'/' { if *((nm + i) as *const u8) == 0 { return false; } i += 1; }
    let s = nm + i + 1;
    let c = |k: usize| *((s + k) as *const u8);
    if !(c(0) == b'C' && c(1).is_ascii_digit() && c(2) == b'_' && c(3).is_ascii_digit()) { return false; }
    let mut n = 4;
    while n < 6 && c(n).is_ascii_alphanumeric() { n += 1; }
    if c(n) != b'-' && c(n) != b'.' { return false; }
    *out = [0; 8];
    for k in 0..n { out[k] = c(k); }
    true
}
/// The scan of all objects' names for the level's (0.2-0.4 s in C4_1, which has none to find): only on tries 0, 1, 3, 7 and
/// 15 (3 s apart), then no more for this 47. A level started without the menu ran it every 3 s for ever, here and in
/// playtest.rs (12-25: a 0.4 s frame every 1.5 s). The scene's name is still asked for on every try.
pub(crate) fn name_scan_due(tries: u32) -> bool { tries < 16 && (tries + 1).is_power_of_two() }
/// Find the level tag (a new 47 = a new copy; tried every 3 s of game time until found), then load its target list.
unsafe fn load_level(nv: &Nav, now: f32) {
    if TAG_TRY == f32::MAX || (now >= TAG_TRY && now < TAG_TRY + 3.0) { return; }   // found: never scan again (a new 47 resets TAG_TRY)
    // load-speed lane (2026-12-08): only once the mission clock runs, and at most one scan per wall-clock second. While a
    // level loads the game time stands at 0, the check above never held and the engine swaps many times: each swap
    // scanned all 0x40000 object slots (an IsBadReadPtr per object, ~0.3-0.6 s a scan) - 1-1.5 s of a C1_4 load
    // (tools/re/thread_sampler.py: rating::load_level < for_objects < ok on the game thread, 30-40 % of the samples).
    if !(now > 0.5) { return; }
    if let Some(tk) = TICKS {
        let t = tk();
        if TAG_TICK != 0 && t.wrapping_sub(TAG_TICK) < 1000 { return; }
        TAG_TICK = t.max(1);
    }
    TAG_TRY = now;
    let mut tag = [0u8; 8]; let mut have = false;
    // the pushed level scene first (playtest 035: C3_1 and C4_1 never matched the object-name scan below - no rating,
    // no live timer, no slow-mo drain all mission); the name scan stays as the fallback
    if let Some(l) = crate::playtest::level_from_scene() { tag.copy_from_slice(&l[..8]); have = true; }
    let due = have || name_scan_due(TAG_SCANS); TAG_SCANS += 1;
    if !have && due { for_objects(nv, &mut |p| { if !have { let nm = u32at(p + 0x34); if nm > 0x10000 && nm < 0x7fff_0000 && level_tag_from(nm, &mut tag) { have = true; } } }); }
    if !have { return; }
    TAG = tag; TAG_TRY = f32::MAX;
    let mut key = [0u8; 9]; key[..8].copy_from_slice(&tag);
    ini_str(b"RatingTargets\0", &key, &mut *core::ptr::addr_of_mut!(TGT));
    let mut nr = [0u8; 128]; ini_str(b"Rating\0", b"NoRating\0", &mut nr);
    let tl = tag.iter().position(|&c| c == 0).unwrap_or(8);
    NORATE = in_list(&nr, &tag[..tl]);
    load_weights();
    let mut ig = [0u8; 128]; ini_str(b"Rating\0", b"IgnoreKills\0", &mut ig);
    IGNORE_KILLS = in_list(&ig, &tag[..tl]);
    *rdbg(13) = NORATE as i32; *rdbg(14) = i32::from_le_bytes([tag[0], tag[1], tag[2], tag[3]]); *rdbg(15) = i32::from_le_bytes([TGT[0], TGT[1], TGT[2], TGT[3]]);
}
static mut LEVEL_HERO: usize = 0;
/// Game thread, every frame of a mission (rt_draw, with [Menu] Rating on or off): a new 47 (a new copy: a mission, a load)
/// = look for the level tag again and forget the previous level's targets (they answered is_target for the ~0.5-1.5 s
/// until the tag scan: bughunt-ai.md 4), then load_level.
unsafe fn rt_level_frame(nv: &Nav, hero: usize) {
    if hero != LEVEL_HERO {
        LEVEL_HERO = hero;
        TAG_TRY = -100.0; TAG_TICK = 0; TAG_SCANS = 0; NORATE = false;
        (*core::ptr::addr_of_mut!(TGT))[0] = 0;
    }
    load_level(nv, sus_now(nv));
}
/// Is this group name one of the level's mission targets?
pub(crate) unsafe fn is_target(nm: usize) -> bool {     // also sedative.rs (TargetPolicy)
    if !ok(nm, 2) { return false; }
    let mut len = 0usize; while len < 63 && *((nm + len) as *const u8) != 0 { len += 1; }
    let name = core::slice::from_raw_parts(nm as *const u8, len);
    let list = &*core::ptr::addr_of!(TGT);
    list.split(|&c| c == b',' || c == 0).any(|w| { let w = trim(w); !w.is_empty() && name.len() >= w.len() && name[..w.len()].eq_ignore_ascii_case(w) })
}
fn trim(mut w: &[u8]) -> &[u8] { while let [b' ', r @ ..] = w { w = r; } while let [r @ .., b' '] = w { w = r; } w }

/// Test export: [0] frames the circle was drawn, [1] SA lost (0/1), [2] shots counted, [3] disguises counted,
/// [4] guard kills, [5] civilian kills, [6] target / other kills, [7] bodies, [8] witnesses, [9] spotted, [10] alarms,
/// [11] time x10, [12] circle frames hidden by the setting, [13] circle frames hidden (auto-hide / not in the game)
#[no_mangle]
pub static mut c47menu_rating: [i32; 16] = [0; 16];
unsafe fn rdbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_rating) as *mut i32).add(i) }

#[derive(Clone, Copy, Default)]
pub(crate) struct Stats {
    pub(crate) k_guard: i32, pub(crate) k_civ: i32, pub(crate) k_target: i32, pub(crate) bodies: i32,
    pub(crate) witnesses: i32, pub(crate) spotted: i32, pub(crate) alarms: i32, pub(crate) shots: i32,
    pub(crate) disguises: i32, pub(crate) sedated: i32, pub(crate) time: f32,
    // badass.rs: shots that hit a person, headshots, headshot kills, hits taken, health + armour lost
    pub(crate) hits: i32, pub(crate) heads: i32, pub(crate) hs_kills: i32, pub(crate) hurt: i32, pub(crate) dmg: i32,
}
impl Stats {
    /// Silent Assassin still held?
    pub(crate) fn sa(&self) -> bool {
        self.k_guard == 0 && self.k_civ == 0 && self.bodies == 0 && self.witnesses == 0 && self.spotted == 0 && self.alarms == 0
    }
}

static mut DEAD_NOW: i32 = 0;
static mut DEAD_TGT: i32 = 0;
static mut DEAD_QUIET: u32 = 0;      // real ms: dead that appear before this are adopted, not counted (a new copy / a load)
static mut DEAD_POLL_AT: f32 = -1.0;
static mut DEAD_POLL_N: i32 = 0;
// Objective-based target kills (tasks/notes/re-objectives.md): a target's own script completes an objective when he dies,
// so an objective that flips to "accomplished" within ~1 s of a death marks that death as a target kill. The engine's
// objective list (HitmanDlc 0x0fd23720, serializer: "name\0status\0"... "\0" then kill pairs) is read every poll; a status
// text different from the one first seen = flipped (no locale dependence). OBJ_OK stays false when the read fails.
const OBJ_SER: usize = 0x0fd23720;
static mut OBJ_BUF: [u8; 2048] = [0; 2048];
static mut OBJ_INIT: [u32; 24] = [0; 24];
static mut OBJ_N: usize = 0;          // objectives seen at the first read of this copy
static mut OBJ_DONE: i32 = 0;         // flipped objectives at the last poll
static mut OBJ_OK: bool = false;
/// slowmo.rs: objectives flipped to done in this mission copy (0 when the list cannot be read).
pub(crate) fn rt_objectives_done() -> i32 { unsafe { if OBJ_OK { OBJ_DONE } else { 0 } } }
static mut PEND_D: i32 = 0; static mut PEND_D_AT: f32 = 0.0; static mut PEND_F: i32 = 0; static mut PEND_F_AT: f32 = 0.0;
unsafe fn poll_objectives(nv: &Nav, now: f32, new_dead: i32, quiet: bool) {
    let f: unsafe extern "fastcall" fn(*mut u8, i32) -> i32 = core::mem::transmute(rl(nv, OBJ_SER));
    let buf = core::ptr::addr_of_mut!(OBJ_BUF) as *mut u8;
    if quiet { OBJ_N = 0; }                                     // a load / a new copy: adopt what is done now (as the dead)
    let need = f(core::ptr::null_mut(), 0);
    if need <= 0 || need > 2040 { OBJ_OK = false; return; }
    if f(buf, 2048) <= 0 { OBJ_OK = false; return; }
    let b = core::slice::from_raw_parts(buf, need as usize);
    let (mut i, mut idx, mut done) = (0usize, 0usize, 0i32);
    while i < b.len() && b[i] != 0 && idx < 24 {
        let n = match b[i..].iter().position(|&c| c == 0) { Some(v) => i + v, None => break };
        let st = match b[n + 1..].iter().position(|&c| c == 0) { Some(v) => n + 1 + v, None => break };
        let mut h: u32 = 2166136261; for &c in &b[n + 1..st] { h = (h ^ c as u32).wrapping_mul(16777619); }
        let h = h | 1;
        if idx >= OBJ_N { OBJ_INIT[idx] = h; OBJ_N = idx + 1; }
        if OBJ_INIT[idx] != h { done += 1; }
        idx += 1; i = st + 1;
    }
    if idx == 0 { OBJ_OK = false; OBJ_N = 0; OBJ_DONE = 0; return; }
    OBJ_OK = true;
    let flips = (done - OBJ_DONE).max(0); OBJ_DONE = done;
    if new_dead > 0 { PEND_D += new_dead; PEND_D_AT = now; }
    if flips > 0 { PEND_F += flips; PEND_F_AT = now; }
    let m = PEND_D.min(PEND_F);
    if m > 0 { PEND_D -= m; PEND_F -= m; set_scene_int(nv, b"RR_StTgt\0", scene_int(nv, b"RR_StTgt\0") + m); }
    // (a load can put the game clock back before AT: that pending one is stale too - bughunt-ai.md 3)
    if PEND_D > 0 && (now < PEND_D_AT || now - PEND_D_AT > 1.0) { PEND_D = 0; }
    if PEND_F > 0 && (now < PEND_F_AT || now - PEND_F_AT > 1.0) { PEND_F = 0; }
}
unsafe fn poll_dead(nv: &Nav, now: f32) {
    if DEAD_POLL_AT >= 0.0 && now >= DEAD_POLL_AT && now < DEAD_POLL_AT + 0.5 { return; }
    DEAD_POLL_AT = now;
    let vt = rl(nv, VT_TLO);
    let mut n = 0i32; let mut tg = 0i32;
    for_objects(nv, &mut |t| {
        if u32at(t) == vt && ok(t, 0x900) && *((t + 0x76e) as *const u8) == 1 { n += 1; if is_target(group_name(t)) { tg += 1; } }
    });
    // A death counts once, when it happens in play: the count lives in the scene value RR_StKDead, which saves.rs saves
    // and restores with the other stats. The first look at a new mission copy (a fresh level's own dead) and anything
    // that dies during a load / restart / respawn and 2 s after it (the replayed saved dead; C4_1, 2026-12-11: a load
    // after killing the vehicle rider left 23 dead objects under his name = "24 guards killed") is adopted, not counted.
    let tk = match TICKS { Some(f) => f(), None => 0 };
    if DEAD_POLL_N == 0 || crate::load_lock::load_running() { DEAD_QUIET = tk.wrapping_add(2000); }
    let quiet = (tk.wrapping_sub(DEAD_QUIET) as i32) < 0;
    let new_dead = if quiet { 0 } else { (n - DEAD_NOW).max(0) }; DEAD_POLL_N += 1;
    DEAD_NOW = n; DEAD_TGT = tg;
    if new_dead > 0 { set_scene_int(nv, b"RR_StKDead\0", scene_int(nv, b"RR_StKDead\0") + new_dead); }
    poll_objectives(nv, now, new_dead, quiet);
}

pub(crate) unsafe fn rt_stats(nv: &Nav) -> Stats {
    // Deaths the script's Dead state did not see (the Die native, explosions, anything that ends a character without
    // his script's death handler): the deaths poll_dead saw happen in play (track-link objects whose +0x76e became set,
    // polled every 0.5 s of game time; RR_StKDead, kept by saves) when more than the script counted. The rest count as guards.
    let (kg, kc, kt) = (scene_int(nv, b"RR_StKGrd\0"), scene_int(nv, b"RR_StKCiv\0"), scene_int(nv, b"RR_StKTgt\0"));
    // targets: the level's table (a dead character on it); everything else that died is a non-target: civilians as the
    // script classed them, the rest guards
    let total = (kg + kc + kt).max(scene_int(nv, b"RR_StKDead\0"));
    let tgt = DEAD_TGT.max(if OBJ_OK { scene_int(nv, b"RR_StTgt\0") } else { 0 }).min(total);   // the level's name table AND the objective flips (a bodyguard / a Die-native kill flips nothing)
    let (tgt, civ) = if IGNORE_KILLS { (total, 0) } else { (tgt, kc.min(total - tgt)) };
    // sedated (syringe, sedative.rs): a non-target put to sleep is not a kill (the body still counts when found)
    let mut sed = 0i32;
    sd_each_name(&mut |nm| { if !is_target(nm) { sed += 1; } });
    let guards = total - tgt - civ;
    let sg = sed.min(guards); let sc = (sed - sg).min(civ);
    // mission time = play time (badass.rs RR_StPlayMs; script time for a save made before it was counted)
    let play = scene_int(nv, b"RR_StPlayMs\0");
    let kills = guards - sg + civ - sc + tgt;
    Stats {
        hits: scene_int(nv, b"RR_StHits\0"), heads: scene_int(nv, b"RR_StHeads\0"),
        hs_kills: scene_int(nv, b"RR_StHsKill\0").min(kills), hurt: scene_int(nv, b"RR_StHurt\0"), dmg: scene_int(nv, b"RR_StDmg\0"),
        k_guard: guards - sg, k_civ: civ - sc, k_target: tgt, sedated: sg + sc,
        bodies: scene_int(nv, b"RR_StBodies\0"), witnesses: scene_int(nv, b"RR_StWit\0"), spotted: scene_int(nv, b"RR_StSpot\0"),
        alarms: scene_int(nv, b"RR_StAlarm\0"), shots: scene_int(nv, b"RR_StShots\0"), disguises: scene_int(nv, b"RR_StDisg\0"),
        time: if play > 0 { play as f32 / 1000.0 } else if ba_play_seen() > 0 { ba_play_seen() as f32 / 1000.0 } else { sus_now(nv) },
    }
}

pub(crate) unsafe fn set_scene_int(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}

static mut LAST_HERO: usize = 0;
static mut LIVE: Stats = Stats { k_guard: 0, k_civ: 0, k_target: 0, bodies: 0, witnesses: 0, spotted: 0, alarms: 0, shots: 0, disguises: 0, sedated: 0, time: 0.0,
    hits: 0, heads: 0, hs_kills: 0, hurt: 0, dmg: 0 };    // the stats of the last frame the mission ran (shown in menus)
static mut LIVE_HERO: usize = 0;
static mut LAST_SHOTS: usize = 0;
/// badass.rs: 47's shot code ran this frame and rt_draw has not counted it yet.
pub(crate) unsafe fn rt_shots_pending() -> bool { SHOT_HERO.load(SeqCst) != LAST_SHOTS }
static mut LAST_SUIT: u32 = 0;

unsafe fn suit_hash(nv: &Nav, hero: usize) -> u32 {
    let s = suit(nv, hero);
    if s == 0 { return 1; }
    let mut h: u32 = 5381;
    for i in 0..64 { let c = *((s + i) as *const u8); if c == 0 { break; } h = h.wrapping_mul(33).wrapping_add(c as u32); }
    h | 2
}

#[path = "mission_key_pure.rs"] mod mission_key_pure;          // unit-tested: tools/tests/test_plugin_units.py
static mut RT_COPIES: mission_key_pure::Copies = mission_key_pure::Copies::new();   // copies of a mission seen by the clock
static mut RT_BACKS: u32 = 0;                                // new copies rt_draw saw by the clock (tests)
/// Tests (a3-clock): how often rt_draw saw the game clock go back > 0.5 s and started a new copy (read-only).
#[no_mangle]
pub extern "system" fn c47menu_rating_backs() -> u32 { unsafe { RT_BACKS } }
/// Game thread, every frame: the counters only the plugin sees, then the circle (or the end screen).
pub(crate) unsafe fn rt_draw(g: &Gl, hdc: usize) {
    // a3-fix2: the game clock went back = a new copy of the mission (a load / restart), even when the new 47 got the old
    // one's address (LAST_HERO / LEVEL_HERO alone missed that): forget both, so the new-47 path below runs as for a new
    // address. Only while the mission's UI runs (mission_key_pure.rs): 47's own laptop starts that clock again too, and each
    // look at it was a new mission - its rating panel never showed (test_rating_laptop). That is seen two UI frames late: a 47
    // who had his fresh start below in this copy (START_CUI: a few UI frames ago, or none) is not started twice, since who
    // dies in the 2 s after a fresh start is taken for dead before.
    if let Some(nv) = &NAV {
        let c = &mut *core::ptr::addr_of_mut!(RT_COPIES); let n = c.n;
        c.frame(sus_now(nv), CUI_FRAMES.load(SeqCst));
        if c.n != n {
            let done = RT_ON.load(SeqCst) != 0 && LAST_HERO != 0 && CUI_FRAMES.load(SeqCst).wrapping_sub(START_CUI) < 10;
            if !done { LAST_HERO = 0; LEVEL_HERO = 0; }
            RT_BACKS = RT_BACKS.wrapping_add(1);
        }
    }
    if RT_ON.load(SeqCst) == 0 {
        // no rating, but the level's target table still: sedative.rs [Syringe] TargetPolicy=0 asks is_target (bughunt-ai.md 4)
        if let Some(nv) = &NAV { let h = sus_hero_ptr(nv); if h != 0 { rt_level_frame(nv, h); } else { LEVEL_HERO = 0; } }
        return;
    }
    if RT_SHOW.load(SeqCst) != 0 { rt_panel(g, hdc); return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let hero = sus_hero_ptr(nv);
    if hero == 0 { LAST_HERO = 0; LEVEL_HERO = 0; return; }
    let shots = SHOT_HERO.load(SeqCst);
    let sh = suit_hash(nv, hero);
    if hero != LAST_HERO {                                       // a new mission / load: start counting from here
        LAST_HERO = hero; LAST_SHOTS = shots; LAST_SUIT = sh; DEAD_POLL_N = 0; DEAD_POLL_AT = -1.0;
        START_CUI = CUI_FRAMES.load(SeqCst);
        // the objective baseline and the pending death / flip pairs belong to one copy (bughunt-ai.md 3: the first read
        // of the session stayed the baseline of every later mission; a pending kill outlived a load)
        OBJ_N = 0; OBJ_DONE = 0; OBJ_OK = false; PEND_D = 0; PEND_F = 0;
        ba_reset(); sm_reset();
    }
    rt_level_frame(nv, hero);
    if NORATE { return; }                                        // the training mission: no rating, no circle
    poll_dead(nv, sus_now(nv));
    // one shot per frame the shot code ran in (badass.rs: a shotgun's pellets = one shot)
    let shot = shots > LAST_SHOTS;
    if shot { set_scene_int(nv, b"RR_StShots\0", scene_int(nv, b"RR_StShots\0") + 1); }
    LAST_SHOTS = shots;
    ba_frame(nv, hero, shot);
    if sh != LAST_SUIT {
        // (1 = no outfit readable yet, e.g. the first frames of a mission: adopt it without counting)
        let counts = LAST_SUIT != 1 && sh != 1;
        LAST_SUIT = sh;
        if counts { set_scene_int(nv, b"RR_StDisg\0", scene_int(nv, b"RR_StDisg\0") + 1); }
    }
    let s = rt_stats(nv);
    sm_frame(nv, &s);                                            // slowmo.rs: the slow-mo meter (refills, drain)
    // The pause menu and the laptop show the stats of the last played frame (owner, playtest 022: the time there restarted
    // from 0 on every open - in a menu the mission's own numbers are not what the plugin reads, so it froze the last good set)
    let lap = laptop_up();
    let hub = pd_hub_up() || ba_force_hub();
    let s = if lap || hub { if LIVE_HERO == hero { LIVE } else { s } } else { if ba_playing() { LIVE = s; LIVE_HERO = hero; } s };
    *rdbg(1) = !s.sa() as i32; *rdbg(2) = s.shots; *rdbg(3) = s.disguises; *rdbg(4) = s.k_guard; *rdbg(5) = s.k_civ;
    *rdbg(6) = s.k_target; *rdbg(7) = s.bodies; *rdbg(8) = s.witnesses; *rdbg(9) = s.spotted; *rdbg(10) = s.alarms;
    *rdbg(11) = (s.time * 10.0) as i32;
    // the laptop in a mission, or debug mode (ip_debug on): the current score and stats as text; never the circle on the laptop
    let dbg = { let v = ip_debug_var(); v != 0 && ok(v, 4) && *(v as *const f32) != 0.0 };
    // the Esc pause menu (owner, playtest 017): the rating there too, right of its buttons (pause_diff.rs knows the hub)
    // (not over the "Exit to main menu" confirm box: owner, playtest 020 - the stats covered it)
    if hub { *rdbg(12) += 1; if !pd_popup_up() { rt_mini_hub(g, hdc, &s); } return; }   // (laptop_up can read true there)
    // the laptop a mission starts with: no rating yet (owner, 017: it showed top left at once)
    // (mission time runs from the level load, under the briefing too: "started" = the mission's UI has run frames)
    let fresh = CUI_FRAMES.load(SeqCst).wrapping_sub(START_CUI) < 60;
    if (lap && !fresh) || dbg { *rdbg(12) += 1; rt_mini(g, hdc, &s, lap); }
    if lap { return; }
    let now = match TICKS { Some(t) => t(), None => return };
    let f = CUI_FRAMES.load(SeqCst);
    if f != CIRC_F { CIRC_F = f; CIRC_F_AT = now; }
    let in_game = now.wrapping_sub(CIRC_F_AT) < 300 && !laptop_up() && pointer(nv).is_none();
    // the mod's own HUD items of playtest 022 (off by default): live timer + stats (badass.rs), slow-mo meter (slowmo.rs)
    if in_game && HUD_OFF.load(SeqCst) == 0 { ba_live_draw(g, hdc, &s); if !crate::death::dh_dead_now() { sm_draw(g, hdc); } }
    if RT_CIRCLE.load(SeqCst) == 0 { *rdbg(12) += 1; return; }
    // the circle is for the game only: never in the laptop, a menu or a pause (only drawn in frames the mission's UI
    // was updated in), and it goes with the HUD (F4)
    let sa = s.sa();
    if !in_game { *rdbg(13) += 1; return; }
    if HUD_OFF.load(SeqCst) == 1 { *rdbg(13) += 1; return; }       // F4: the whole HUD off, the SA circle too (owner, 016)
    if TAG_TRY != f32::MAX { return; }   // level not identified yet (first ~0.5-1.5 s): it may be the training (NoRating), no flash
    rt_circle(g, hdc, sa);
}
static mut CIRC_F: usize = 0;                            // the mission CUI's frame count at the last look
static mut CIRC_F_AT: u32 = 0;

/// Current rating and stats as a text column (left side). Laptop: bigger, with a header; debug: small.
unsafe fn rt_mini(g: &Gl, hdc: usize, s: &Stats, lap: bool) {
    let _ = g;
    ROW_S = *s;
    let rating = rt_title(s);
    let col = title_col(rating);
    let white = (0.92, 0.92, 0.88);
    // debug column (the laptop shows no HUD bars): its last row must stay above the vertical bars' labels (slowmo.rs /
    // meter.rs hud_bar_slot: the warning triangle above them starts at ~0.627 of the height): 18.8 steps from 0.05 end ~0.58
    let sc = if lap { 1.0 } else { 0.62 };
    let mut y = 0.05f32;
    let step = if lap { 0.045 } else { 0.028 };
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    let mut put = |label: &[u8], v: i32, y: f32| {
        let mut b = [0u8; 40]; let mut n = 0usize;
        let l = label.iter().position(|&c| c == 0).unwrap_or(label.len());
        b[..l].copy_from_slice(&label[..l]); n += l; b[n] = b' '; n += 1; put_int(&mut b, &mut n, v);
        sf_draw(g, hdc, &b, Some(cw * 0.02), y * ch, white, sc, SHADOW);
    };
    let mut head = [0u8; 40]; let rl_ = RATINGS[rating]; let hl = rl_.iter().position(|&c| c == 0).unwrap_or(rl_.len());
    head[..hl].copy_from_slice(&rl_[..hl]);
    sf_draw(g, hdc, &head, Some(cw * 0.02), y * ch, col, sc + 0.2, SHADOW | RED_RULE); y += step * 1.4;
    put(b"Targets\0", s.k_target, y); y += step; put(b"Guards killed\0", s.k_guard, y); y += step;
    put(b"Civilians killed\0", s.k_civ, y); y += step; put(b"Sedated\0", s.sedated, y); y += step;
    put(b"Bodies found\0", s.bodies, y); y += step; put(b"Witnesses\0", s.witnesses, y); y += step;
    put(b"Spotted\0", s.spotted, y); y += step; put(b"Alarms\0", s.alarms, y); y += step * 1.4;
    // Badass Assassin (badass.rs)
    let bc = if s.badass() { (1.0, 0.72, 0.25) } else { (0.62, 0.62, 0.60) };
    sf_draw(g, hdc, if s.badass() { b"Badass: held\0" } else { b"Badass: lost\0" }, Some(cw * 0.02), y * ch, bc, sc, SHADOW); y += step;
    for (label, v) in ba_rows(s).iter() {
        let mut b = [0u8; 40]; let mut n = 0usize; row_text(&mut b, &mut n, label, *v);
        sf_draw(g, hdc, &b, Some(cw * 0.02), y * ch, white, sc, SHADOW); y += step;
    }
    if !lap {   // tests (test_hud_bars): the column's box, longest row ~18 characters
        let fh = (ch / 24.0).max(14.0) * sc;
        hud_bar_note(4, [cw * 0.02, 0.05 * ch - fh, cw * 0.02 + 18.0 * fh * 0.56, (y - step) * ch + fh * 0.25]);
    }
}
/// The Badass rows (pause menu, laptop list): value -1 = mm:ss of the play time, -2 = "N%" accuracy, -3 = "N of M" slips.
const BA_ROWS: usize = 9;
fn ba_rows(s: &Stats) -> [(&'static [u8], i32); BA_ROWS] {
    [(b"Slips\0", -3), (b"Shots fired\0", s.shots), (b"Hits\0", s.hits), (b"Misses\0", s.misses()), (b"Accuracy\0", -2),
     (b"Headshots\0", s.heads), (b"Non-head kills\0", s.body_kills()), (b"Hits taken\0", s.hurt), (b"Time\0", -1)]
}
static mut ROW_S: Stats = Stats { k_guard: 0, k_civ: 0, k_target: 0, bodies: 0, witnesses: 0, spotted: 0, alarms: 0, shots: 0, disguises: 0, sedated: 0, time: 0.0,
    hits: 0, heads: 0, hs_kills: 0, hurt: 0, dmg: 0 };
/// "label value" for a row of ba_rows (ROW_S = the stats the special values come from).
fn row_text(b: &mut [u8], n: &mut usize, label: &[u8], v: i32) {
    let l = label.iter().position(|&c| c == 0).unwrap_or(label.len());
    b[..l].copy_from_slice(&label[..l]); *n += l; b[*n] = b' '; *n += 1;
    let s = unsafe { &*core::ptr::addr_of!(ROW_S) };
    match v {
        -1 => put_time(b, n, s.time),
        -2 => { put_int(b, n, s.accuracy()); b[*n] = b'%'; *n += 1; }
        -3 => { put_int(b, n, s.slips()); for &c in b" of " { b[*n] = c; *n += 1; } put_int(b, n, unsafe { BA_SLIPS }); }
        _ => put_int(b, n, v),
    }
}
pub(crate) fn put_time(b: &mut [u8], n: &mut usize, t: f32) {
    let (mins, secs) = ((t / 60.0) as i32, (t as i32) % 60);
    put_int(b, n, mins); b[*n] = b':'; *n += 1; if secs < 10 { b[*n] = b'0'; *n += 1; } put_int(b, n, secs);
}
fn title_col(t: usize) -> (f32, f32, f32) {
    match t { 0 => (0.35, 0.95, 0.45), 1 | 2 => (0.95, 0.85, 0.35), 3 => (0.98, 0.55, 0.25), 5 => (1.0, 0.72, 0.25), _ => (0.95, 0.25, 0.20) }
}

/// The rating in the Esc pause menu (the in-mission Options hub): a block right of the hub's buttons (they end at
/// x ~310 of the 640x480 page; "OPTIONS" above, Ok at 580,380), dark text on the page's white. RT_HUB_BOX = its box in
/// page units (tests: no overlap with the hub's own text).
pub(crate) static mut RT_HUB_BOX: [f32; 4] = [0.0; 4];
static mut START_CUI: usize = 0;                // CUI_FRAMES when this hero appeared (the briefing laptop: none since)
const HUB_X: f32 = 330.0;
const HUB_Y: f32 = 172.0;                       // the heading's baseline (page units)
const HUB_STEP: f32 = 17.0;
unsafe fn rt_mini_hub(g: &Gl, hdc: usize, s: &Stats) {
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    let k = ch / 480.0;                                     // the menu page is 640x480, centred (widescreen fix: sides)
    let ox = ((cw - 640.0 * k) * 0.5).max(0.0);
    let px = |x: f32| ox + x * k;
    let rating = rt_title(s);
    let col = match rating { 0 => (0.10, 0.55, 0.20), 1 | 2 => (0.62, 0.50, 0.05), 3 => (0.70, 0.35, 0.10), 5 => (0.72, 0.42, 0.02), _ => (0.70, 0.12, 0.10) };
    let dark = (0.30, 0.33, 0.37);
    ROW_S = *s;
    if ba_force_hub() { hub_backing(g, cw, ch, px(HUB_X - 10.0), 150.0 * k, px(HUB2_X + 150.0), 345.0 * k); }
    let sc = 0.75;
    let mut head = [0u8; 40]; let rl_ = RATINGS[rating]; let hl = rl_.iter().position(|&c| c == 0).unwrap_or(rl_.len());
    head[..hl].copy_from_slice(&rl_[..hl]);
    sf_draw(g, hdc, &head, Some(px(HUB_X)), HUB_Y * k, col, sc + 0.15, RED_RULE);
    let mut y = HUB_Y + HUB_STEP * 1.3;
    let rows: [(&[u8], i32); 8] = [(b"Targets\0", s.k_target), (b"Guards killed\0", s.k_guard), (b"Civilians killed\0", s.k_civ),
        (b"Sedated\0", s.sedated), (b"Bodies found\0", s.bodies), (b"Witnesses\0", s.witnesses), (b"Spotted\0", s.spotted),
        (b"Alarms\0", s.alarms)];
    for (label, v) in rows.iter() {
        let mut b = [0u8; 40]; let mut n = 0usize;
        let l = label.iter().position(|&c| c == 0).unwrap_or(label.len());
        b[..l].copy_from_slice(&label[..l]); n += l; b[n] = b' '; n += 1; put_int(&mut b, &mut n, *v);
        sf_draw(g, hdc, &b, Some(px(HUB_X)), y * k, dark, sc, 0);
        y += HUB_STEP;
    }
    // second column: Badass Assassin and the gunplay stats (badass.rs)
    let (bc, bt): ((f32, f32, f32), &[u8]) = if s.badass() { ((0.72, 0.42, 0.02), b"Badass: held\0") } else { ((0.45, 0.45, 0.45), b"Badass: lost\0") };
    sf_draw(g, hdc, bt, Some(px(HUB2_X)), HUB_Y * k, bc, sc + 0.15, 0);
    let mut y2 = HUB_Y + HUB_STEP * 1.3;
    for (label, v) in ba_rows(s).iter() {
        let mut b = [0u8; 40]; let mut n = 0usize; row_text(&mut b, &mut n, label, *v);
        sf_draw(g, hdc, &b, Some(px(HUB2_X)), y2 * k, dark, sc, 0);
        y2 += HUB_STEP;
    }
    // (the widest line, "Civilians killed 99", is ~130 page units at this size; the heading ~150; column 2's
    // "Non-head kills 99" ~120, "Badass Assassin" ~150)
    RT_HUB_BOX = [HUB_X, HUB_Y - 16.0, HUB2_X + 150.0, y.max(y2) - HUB_STEP + 5.0];
}
const HUB2_X: f32 = 485.0;
/// Test only (the forced hub block over the game): the page's white behind the text.
unsafe fn hub_backing(g: &Gl, cw: f32, ch: f32, x0: f32, y0: f32, x1: f32, y1: f32) {
    if GLF[0] == 0 {
        let gl = module(b"opengl32.dll");
        let names: [&[u8]; 6] = [b"glBegin", b"glEnd", b"glVertex2f", b"glEnable", b"glBlendFunc", b"glLineWidth"];
        for i in 0..6 { GLF[i] = export(gl, names[i]); }
        if GLF.iter().any(|&f| f == 0) { GLF[0] = 0; return; }
    }
    let begin: FnGlBegin = core::mem::transmute(GLF[0]);
    let end: FnGl0 = core::mem::transmute(GLF[1]);
    let v: FnGlV2 = core::mem::transmute(GLF[2]);
    (g.push_attrib)(0x000f_ffff);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, ch as f64, 0.0, -1.0, 1.0);          // y down, like the text
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0b44, 0x0b90, 0x0c11, 0x0de0, 0x0be2] { (g.disable)(cap); }
    (g.color)(0.95, 0.95, 0.93, 1.0);
    begin(7); v(x0, y0); v(x1, y0); v(x1, y1); v(x0, y1); end();
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
}
/// Test export: the hub block's box (page units: x0, y0, x1, y1) into `out` (4 floats); returns frames drawn (any panel).
#[no_mangle]
pub extern "system" fn c47menu_rating_hub_box(out: *mut f32) -> i32 {
    unsafe { if !out.is_null() { for i in 0..4 { *out.add(i) = RT_HUB_BOX[i]; } } *rdbg(12) }
}

type FnGlBegin = unsafe extern "system" fn(u32);
type FnGlV2 = unsafe extern "system" fn(f32, f32);
type FnGlBlend = unsafe extern "system" fn(u32, u32);
type FnGlWidth = unsafe extern "system" fn(f32);
static mut GLF: [usize; 6] = [0; 6];                    // glBegin glEnd glVertex2f glEnable glBlendFunc glLineWidth

unsafe fn rt_circle(g: &Gl, hdc: usize, sa: bool) {
    if GLF[0] == 0 {
        let gl = module(b"opengl32.dll");
        let names: [&[u8]; 6] = [b"glBegin", b"glEnd", b"glVertex2f", b"glEnable", b"glBlendFunc", b"glLineWidth"];
        for i in 0..6 { GLF[i] = export(gl, names[i]); }
        if GLF.iter().any(|&f| f == 0) { GLF[0] = 0; return; }
    }
    let begin: FnGlBegin = core::mem::transmute(GLF[0]);
    let end: FnGl0 = core::mem::transmute(GLF[1]);
    let v: FnGlV2 = core::mem::transmute(GLF[2]);
    let enable: FnGl1 = core::mem::transmute(GLF[3]);
    let blend: FnGlBlend = core::mem::transmute(GLF[4]);
    let width: FnGlWidth = core::mem::transmute(GLF[5]);
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    let rad = ch / 48.0;
    let (cx, cy) = (ch / 14.0, ch / 14.0);                  // bottom left (GL y is up)
    (g.push_attrib)(0x000f_ffff);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, r[2], r[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2); blend(0x0302, 0x0303);
    let ring = |rr: f32, a: f32| {
        begin(6); v(cx, cy);
        for i in 0..=24 { let (s, c) = sincos(i as f32 * (2.0 * core::f32::consts::PI / 24.0)); v(cx + rr * c, cy + rr * s); }
        end(); let _ = a;
    };
    (g.color)(0.05, 0.05, 0.05, 0.75); ring(rad * 1.25, 0.75);
    if sa { (g.color)(0.18, 0.80, 0.28, 0.95); } else { (g.color)(0.88, 0.12, 0.10, 0.95); }
    ring(rad, 0.95);
    let _ = width;
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
    *rdbg(0) += 1;
}

/// Test export: the nth entry of c47menu_rating (see the list above), -1 out of range.
#[no_mangle]
pub extern "system" fn c47menu_rating_get(i: usize) -> i32 { if i < 16 { unsafe { *rdbg(i) } } else { -1 } }
/// Tests: the dead characters at the last poll (low 16 bits) | the deaths counted in play (RR_StKDead, high 16 bits).
#[no_mangle]
pub extern "system" fn c47menu_rating_dead() -> u32 {
    unsafe {
        let k = match &NAV { Some(nv) => scene_int(nv, b"RR_StKDead\0"), None => 0 };
        (DEAD_NOW.max(0) as u32 & 0xffff) | (k.max(0) as u32 & 0xffff) << 16
    }
}

// ---------------------------------------------------------------- the rating and the end-of-mission screen
pub(crate) const RATINGS: [&[u8]; 6] = [b"Silent Assassin\0", b"Professional\0", b"Hitman\0", b"Butcher\0", b"Mass Murderer\0", b"Badass Assassin\0"];

/// The rating shown (index into RATINGS): Silent Assassin first, then Badass Assassin (badass.rs), then the ladder.
/// (profiles.rs / notoriety.rs keep getting the ladder, rt_rating: their best-rating order has no Badass rung yet.)
pub(crate) fn rt_title(s: &Stats) -> usize { if s.sa() { 0 } else if s.badass() { 5 } else { rt_rating(s) } }

/// The rating (index into RATINGS; tasks/SPEC_RATING.md section 3).
pub(crate) fn rt_rating(s: &Stats) -> usize {
    if s.sa() { return 0; }
    let w = unsafe { &*core::ptr::addr_of!(RW) };
    let p = s.k_civ * w[0] + s.k_guard * w[1] + s.bodies * w[2] + s.witnesses * w[3] + s.spotted * w[4] + s.alarms * w[5];
    if p <= w[6] && s.k_civ <= w[9] { 1 } else if p <= w[7] && s.k_civ <= w[10] { 2 } else if p <= w[8] && s.k_civ <= w[11] { 3 } else { 4 }
}

/// death.rs, a mission about to end WELL: show the screen? (stats frozen now). false = let the end run.
pub(crate) unsafe fn rt_screen_begin() -> bool {
    if RT_ON.load(SeqCst) == 0 || RT_SCREEN.load(SeqCst) == 0 || NORATE { return false; }
    let nv = match &NAV { Some(n) => n, None => return false };
    if sus_hero_ptr(nv) == 0 { return false; }
    poll_dead(nv, sus_now(nv) + 1.0e6);                          // (forces a fresh look at the dead)
    // (that poll stamped DEAD_POLL_AT / PEND_*_AT 1e6 s ahead: put the clock back, so a mission that goes on after a
    // cancelled screen - death.rs dh_forget - polls every 0.5 s again and its pendings expire)
    { let n = sus_now(nv); DEAD_POLL_AT = n; PEND_D = 0; PEND_F = 0; PEND_D_AT = n; PEND_F_AT = n; }
    ba_flush(nv);
    SNAP = rt_stats(nv);
    pf_mission_done(&*core::ptr::addr_of!(TAG), SNAP.time, rt_rating(&*core::ptr::addr_of!(SNAP)), SNAP.badass());   // profiles.rs: best time / trophy
    nt_mission_done(&*core::ptr::addr_of!(SNAP), rt_rating(&*core::ptr::addr_of!(SNAP)));   // notoriety.rs: carry-over
    crate::armory::ar_mission_done(nv);                         // armory.rs: weapons carried out unlock in the shop
    RT_SHOW.store(1, SeqCst);
    true
}
pub(crate) fn rt_screen_end() { RT_SHOW.store(0, SeqCst); }
pub(crate) fn rt_showing() -> bool { RT_SHOW.load(SeqCst) != 0 }

/// Test export: screen up | rating index << 8 | snapshot kills << 16.
#[no_mangle]
pub extern "system" fn c47menu_rating_screen() -> usize {
    unsafe { let s = &*core::ptr::addr_of!(SNAP); RT_SHOW.load(SeqCst) | rt_rating(s) << 8 | ((s.k_guard + s.k_civ + s.k_target) as usize & 0xff) << 16 }
}
/// Test export: the end screen's title (RATINGS index: 5 = Badass Assassin) | its slips << 8 | Badass held << 16.
#[no_mangle]
pub extern "system" fn c47menu_rating_title() -> usize {
    unsafe { let s = &*core::ptr::addr_of!(SNAP); rt_title(s) | (s.slips().clamp(0, 255) as usize) << 8 | (s.badass() as usize) << 16 }
}

pub(crate) fn put_int(b: &mut [u8], n: &mut usize, v: i32) {
    let mut t = [0u8; 12]; let mut k = 0; let mut u = v.max(0) as u32;
    if u == 0 { t[0] = b'0'; k = 1; }
    while u > 0 { t[k] = b'0' + (u % 10) as u8; u /= 10; k += 1; }
    while k > 0 { k -= 1; if *n + 1 < b.len() { b[*n] = t[k]; *n += 1; } }
}

#[path = "end_rows.rs"] pub(crate) mod end_rows;            // the rows' places (unit-tested: tools/tests/test_plugin_units.py)

unsafe fn rt_panel(g: &Gl, hdc: usize) {
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    if GLF[0] == 0 {
        let gl = module(b"opengl32.dll");
        let names: [&[u8]; 6] = [b"glBegin", b"glEnd", b"glVertex2f", b"glEnable", b"glBlendFunc", b"glLineWidth"];
        for i in 0..6 { GLF[i] = export(gl, names[i]); }
        if GLF.iter().any(|&f| f == 0) { GLF[0] = 0; return; }
    }
    let begin: FnGlBegin = core::mem::transmute(GLF[0]);
    let end: FnGl0 = core::mem::transmute(GLF[1]);
    let v: FnGlV2 = core::mem::transmute(GLF[2]);
    let enable: FnGl1 = core::mem::transmute(GLF[3]);
    let blend: FnGlBlend = core::mem::transmute(GLF[4]);
    (g.push_attrib)(0x000f_ffff);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, r[2], r[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2); blend(0x0302, 0x0303);
    (g.color)(0.02, 0.02, 0.03, 0.82);
    begin(7);
    let (x0, x1, y0, y1) = (cw * 0.16, cw * 0.84, ch * 0.08, ch * 0.92);
    v(x0, y0); v(x1, y0); v(x1, y1); v(x0, y1);
    end();
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
    let s = &*core::ptr::addr_of!(SNAP);
    let rating = rt_title(s);
    let col = title_col(rating);
    let white = (0.92, 0.92, 0.88);
    let lines = pf_lines() + crate::armory::ar_lines();          // the lines under the statistics, counted first
    let e = end_rows::end_rows(lines);
    sf_draw(g, hdc, b"MISSION COMPLETE\0", None, ch * e.head, white, 1.0, SHADOW);
    sf_draw(g, hdc, RATINGS[rating], None, ch * e.title, col, 1.5, SHADOW | RED_RULE);
    ROW_S = *s;
    // two columns: the stealth stats left, the gunplay stats (badass.rs) right
    let rows: [(&[u8], i32); 10] = [(b"Time taken\0", -1), (b"Targets eliminated\0", s.k_target), (b"Guards killed\0", s.k_guard),
        (b"Civilians killed\0", s.k_civ), (b"Bodies found\0", s.bodies), (b"Witnesses\0", s.witnesses),
        (b"Times spotted\0", s.spotted), (b"Alarms raised\0", s.alarms),
        (b"Outfits changed\0", s.disguises), (b"Sedated\0", s.sedated)];
    let br = ba_rows(s);
    let right: [(&[u8], i32); 8] = [br[1], br[2], br[3], br[4], br[5], (b"Headshot kills\0", s.hs_kills), br[6], br[7]];
    let cell = |x: f32, y: f32, label: &[u8], v: i32, vx: f32| {
        sf_draw(g, hdc, label, Some(cw * x), y, white, 0.9, SHADOW | TIGHT);
        let mut b = [0u8; 40]; let mut n = 0usize; row_text(&mut b, &mut n, b"\0", v);
        sf_draw(g, hdc, &b[1..], Some(cw * vx), y, white, 0.9, SHADOW | TIGHT);
    };
    // (at 640 px "Targets eliminated" is ~0.26 of the width at this size: values at +0.28)
    for (i, (label, v)) in rows.iter().enumerate() { cell(0.18, ch * e.stat(i), label, *v, 0.46); }
    for (i, (label, v)) in right.iter().enumerate() { cell(0.53, ch * e.stat(i), label, *v, 0.76); }
    let mut b = [0u8; 40]; let mut n = 0usize; row_text(&mut b, &mut n, b"Badass slips\0", -3);
    sf_draw(g, hdc, &b, Some(cw * 0.53), ch * e.stat(8), if s.badass() { (1.0, 0.72, 0.25) } else { white }, 0.9, SHADOW | TIGHT);
    nt_panel(g, hdc, cw * 0.53, ch * e.stat(9));                 // notoriety.rs: "Notoriety: N (+d)", the right column's free tenth row
    let mut k = 0usize;                                          // lines drawn under the statistics so far
    pf_panel(g, hdc, ch, &e, &mut k);                            // profiles.rs: SA progress, best time, trophies
    crate::armory::ar_panel(g, hdc, ch, &e, &mut k);             // armory.rs: "Unlocked: ..."
    END_LINES.store(lines | k << 8, SeqCst);
    let pt = press_text(2, b"Press Enter (or click) to continue\0", b"Press ", b" to continue");
    sf_draw(g, hdc, pt, None, ch * end_rows::PRESS, (0.75, 0.75, 0.72), 1.0, SHADOW | TIGHT);
}

static END_LINES: AtomicUsize = AtomicUsize::new(0);
/// Test export (test_end_screen_rows): lines under the statistics in the last end-screen frame, counted | drawn << 8.
/// `midair` = 1: as if a weapon had been taken midair in this mission (for the picture; nothing is written).
#[no_mangle]
pub extern "system" fn c47menu_end_lines(midair: usize) -> usize {
    if midair == 1 { crate::trophy_air::AIR_THIS.store(1, SeqCst); }
    END_LINES.load(SeqCst)
}

/// Test export: end the mission well, the way the engine does (LevelControl's TerminateLevel through its vtable, so the
/// death.rs hook sees it), with the "done" state set. Returns the LevelControl found (0 = none).
#[no_mangle]
pub extern "system" fn c47menu_rating_end_test() -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        let _ = nv;
        dh_fake_success_end()
    }
}
