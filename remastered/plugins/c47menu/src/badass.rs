//! c47menu: the "Badass Assassin" rating and its gunplay statistics (tasks/SPEC_RATING.md section 6; [Menu] Rating).
//!
//! Badass Assassin = the other end from Silent Assassin: flawless gunplay. No hit taken, every kill a headshot, no
//! missed shot, with ONE slip in total allowed ([Rating] BadassSlips=1: one miss OR one kill that was not a headshot OR
//! one hit taken), and at least one headshot kill ([Rating] BadassMinKills=1: a mission with no kill is not "badass").
//!
//! Where the numbers come from (all scene ints RR_St*, so saves.rs saves and restores them with the mission):
//!   RR_StShots  shots fired = game frames in which 47's shot code ran (shot.rs SHOT_HERO; the shot function
//!               0x0fdb0220 runs once per projectile, so a shotgun's pellets in one frame = one shot). rating.rs.
//!   RR_StHits   shots that hit a living person: the track-link hit -> SE_ProjectileHit builder 0x0fdfe170 (sedative.rs
//!               sd_hit wraps its one call 0x0fdf39c3 and calls ba_hit first) with shooter = 47 (block +8 = scene int
//!               HitmanGround) and a gun (weapon block +0xc -> type +0xd9 in 1..4; knives 6, syringe 5, thrown items
//!               carry no hit info at block +0 and never count). At most one hit per shot (pellets, two guards in line).
//!   RR_StHeads  headshots: the hit's zone is the head. The zone comes from the character's own zone function
//!               (vfunc 0x6c0 = 0x0fd9c130: thiscall(out{zone u32, front u8}, &hitpos, &dir), ret 0xc; the builder calls
//!               it the same way first with hit info +0x2c / +0xc). Zone 6 = head (5 torso, 1-4 arms / legs).
//!   RR_StHsKill kills by a headshot: the person 47 last hit (with a headshot) is dead within 3 s.
//!   RR_StHurt   hits taken: 47's health (+0x3024) or armour (+0x3028) went down (one per frame; any cause: bullets,
//!               falls, explosions). RR_StDmg = the health + armour lost.
//!   RR_StPlayMs mission time in ms: game time of frames in which the mission itself ran (its UI updated, no laptop,
//!               no pause menu, no load in progress).
//! Misses = shots - hits; kills that were not headshots = all kills (rating.rs) - headshot kills.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const RESOLVE: usize = 0x0fdf_3380;                          // ref -> object (fastcall, ecx = ref)
const TLO_MSG: usize = 0x0fdf_34d0;                          // the track-link object's message handler: thiscall(tlo, id, block), ret 8
const SLOT_ZONE: usize = 0x6c0;
const ZONE_HEAD: u32 = 6;
// a death this soon after 47's last hit on him = his kill. Game time (a3-fix2): the Esc menu or the laptop between the
// hit and the death no longer used up the window (it was GetTickCount ms), and slow-mo no longer shortens it
const KILL_S: f32 = 3.0;

pub(crate) static mut BA_SLIPS: i32 = 1;                     // [Rating] BadassSlips
pub(crate) static mut BA_MIN_KILLS: i32 = 1;                 // [Rating] BadassMinKills

#[derive(Clone, Copy)]
struct Rec { tlo: usize, at: f32, head: bool, id: u32 }
const NO_REC: Rec = Rec { tlo: 0, at: 0.0, head: false, id: 0 };
static mut RECS: [Rec; 16] = [NO_REC; 16];                   // 47's latest gun hit on each person (until he dies or 3 s)
static mut SHOT_ID: u32 = 0;                                 // shots (frames) seen in this mission copy
static mut HIT_ID: u32 = u32::MAX;                           // the shot the last counted hit belonged to
static mut LAST_HP: i32 = -1;
static mut LAST_AR: i32 = -1;
static mut LAST_NOW: f32 = -1.0;
static mut LAST_CUI: usize = 0;
static mut PEND_S: f32 = 0.0;                                // play time not yet in RR_StPlayMs
static mut FORCE_HUB: bool = false;
static mut PLAYING: bool = false;                           // the mission ran this frame (no menu, laptop or load)
static mut PLAY_SEEN: i32 = 0;                               // RR_StPlayMs at the last played frame (menus may not read it)
pub(crate) fn ba_playing() -> bool { unsafe { PLAYING } }
pub(crate) fn ba_play_seen() -> i32 { unsafe { PLAY_SEEN } }                          // test: draw the pause-menu block now

/// Test export: [0] builder calls seen, [1] 47's gun hits on the living, [2] the last hit's zone, [3] 47's gun hits on
/// bodies (dead / asleep: not hits), [4] health drops counted, [5] headshot kills, [6] hit records expired without a
/// death, [7] frames with play time, [8] shots (frames) this copy, [9] frames the live timer / stats box was drawn;
/// frames not played because of: [10] no mission UI frame since the last look, [11] a load / restart, [12] the laptop,
/// [13] the pause hub (one frame can count in several).
#[no_mangle]
pub static mut c47menu_badass: [i32; 16] = [0; 16];
unsafe fn d(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_badass) as *mut i32).add(i) }
unsafe fn add(nv: &Nav, name: &[u8], v: i32) { if v != 0 { set_scene_int(nv, name, scene_int(nv, name) + v); } }

/// [Rating] keys, read with the level's other rating settings (rating.rs load_level).
pub(crate) unsafe fn ba_settings(get: &mut dyn FnMut(&[u8]) -> Option<i32>) {
    if let Some(v) = get(b"BadassSlips\0") { BA_SLIPS = v.clamp(0, 99); }
    if let Some(v) = get(b"BadassMinKills\0") { BA_MIN_KILLS = v.clamp(0, 99); }
}

/// rating.rs: a new 47 (new mission / a load): forget this copy's per-frame state (the counters are scene ints).
pub(crate) unsafe fn ba_reset() {
    RECS = [NO_REC; 16]; SHOT_ID = 0; HIT_ID = u32::MAX; LAST_HP = -1; LAST_AR = -1; LAST_NOW = -1.0; PEND_S = 0.0;
    PLAY_SEEN = 0;                                           // a fresh mission: the live timer must not show the last run's time (a3-hunt)
}

/// sedative.rs sd_hit, before the builder runs: one hit on track-link `tlo` with the ProjectileHit block `blk`.
pub(crate) unsafe fn ba_hit(tlo: usize, blk: usize) {
    if RT_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    *d(0) += 1;
    if !ok(blk, 0x10) || !ok(tlo, 0x900) { return; }
    let info = u32at(blk);
    if info == 0 || !ok(info, 0x38) { return; }              // no hit info: a knife / thrown item / syringe, not a bullet
    let res: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    let sref = u32at(blk + 8);
    if sref == 0 { return; }
    let h = hero(nv);
    let me = sref as i32 == scene_int(nv, b"HitmanGround\0")
        || { let by = res(sref); by != 0 && h != 0 && (by == h || (ok(h, 0x48) && u32at(h + 0x44) == by)) };
    if !me { return; }
    let wr = u32at(blk + 0xc);
    let w = if wr != 0 { res(wr) } else { 0 };
    if !ok(w, 0xe0) || !(1..=4).contains(&u32at(w + 0xd9)) { return; }
    if *((tlo + 0x76e) as *const u8) == 1 { *d(3) += 1; return; }   // a body (dead or asleep): not a hit on a person
    let vt = u32at(tlo);
    if !ok(vt + SLOT_ZONE, 4) { return; }
    let zf: unsafe extern "thiscall" fn(usize, *mut u32, usize, usize) -> usize = core::mem::transmute(u32at(vt + SLOT_ZONE));
    let mut out = [0u32; 2];
    zf(tlo, out.as_mut_ptr(), info + 0x2c, info + 0xc);
    let zone = out[0];
    let head = zone == ZONE_HEAD;
    *d(1) += 1; *d(2) = zone as i32;
    // the shot it belongs to: shots of this frame are counted at the frame's end (rating.rs rt_draw)
    let id = if rt_shots_pending() { SHOT_ID + 1 } else { SHOT_ID };
    if id != HIT_ID { HIT_ID = id; add(nv, b"RR_StHits\0", 1); }
    let t = sus_now(nv);
    let recs = &mut *core::ptr::addr_of_mut!(RECS);
    let i = recs.iter().position(|r| r.tlo == tlo)
        .or_else(|| recs.iter().position(|r| r.tlo == 0))
        .unwrap_or_else(|| { let mut o = 0; for k in 1..16 { if recs[k].at > recs[o].at { } else { o = k; } } o });
    let dup_head = recs[i].tlo == tlo && recs[i].id == id && recs[i].head;
    if head && !dup_head { add(nv, b"RR_StHeads\0", 1); }
    recs[i] = Rec { tlo, at: t, head: head || dup_head, id };
}

/// rating.rs rt_draw, every frame of a rated mission: shots, kills, hits taken, play time.
pub(crate) unsafe fn ba_frame(nv: &Nav, hero: usize, shot: bool) {
    if shot { SHOT_ID += 1; *d(8) = SHOT_ID as i32; }
    let t = sus_now(nv);
    let loading = CK_PHASE.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0;
    // kills: the people 47 hit last
    for r in (*core::ptr::addr_of_mut!(RECS)).iter_mut() {
        if r.tlo == 0 { continue; }
        if !ok(r.tlo, 0x900) { r.tlo = 0; continue; }
        if *((r.tlo + 0x76e) as *const u8) == 1 {
            let asleep = sd_is_sedated(r.tlo);
            if !asleep { GUN_KILLS += 1; }
            if r.head && !asleep { add(nv, b"RR_StHsKill\0", 1); *d(5) += 1; }
            r.tlo = 0;
        } else if !(t >= r.at && t - r.at <= KILL_S) { r.tlo = 0; *d(6) += 1; }   // also a clock that went back (a load)
    }
    // hits taken (not while a save is put back: checkpoint.rs writes the saved health then)
    if ok(hero, 0x3030) && !loading {
        let hp = ((hero + 0x3024) as *const i32).read_unaligned();
        let ar = ((hero + 0x3028) as *const i32).read_unaligned();
        if LAST_HP >= 0 && (hp < LAST_HP || ar < LAST_AR) {
            add(nv, b"RR_StHurt\0", 1); add(nv, b"RR_StDmg\0", (LAST_HP - hp).max(0) + (LAST_AR - ar).max(0)); *d(4) += 1;
        }
        LAST_HP = hp; LAST_AR = ar;
    } else { LAST_HP = -1; LAST_AR = -1; }
    // play time: the mission's own frames (its UI ran since the last look), no laptop, no pause menu, no load
    let now = sus_now(nv);
    let f = CUI_FRAMES.load(SeqCst);
    let (no_ui, lap, hub) = (f == LAST_CUI, laptop_up(), pd_hub_up());
    let playing = !no_ui && !loading && !lap && !hub;
    LAST_CUI = f;
    // why a frame did not play (tests, Q21: the slow-mo meter only counts played frames)
    if no_ui { *d(10) += 1; } if loading { *d(11) += 1; } if lap { *d(12) += 1; } if hub { *d(13) += 1; }
    if LAST_NOW >= 0.0 && playing {
        let dt = now - LAST_NOW;
        if dt > 0.0 && dt < 0.5 { PEND_S += dt; *d(7) += 1; }
    }
    LAST_NOW = now;
    if PEND_S >= 0.25 { ba_flush(nv); }
    PLAYING = playing;
    if playing { PLAY_SEEN = scene_int(nv, b"RR_StPlayMs\0"); }
}
pub(crate) unsafe fn ba_flush(nv: &Nav) {
    let ms = (PEND_S * 1000.0) as i32;
    if ms > 0 { add(nv, b"RR_StPlayMs\0", ms); PEND_S -= ms as f32 / 1000.0; }
}

/// The Badass numbers of a Stats (rating.rs fills the scene ints in).
impl Stats {
    pub(crate) fn kills(&self) -> i32 { self.k_guard + self.k_civ + self.k_target }
    pub(crate) fn misses(&self) -> i32 { (self.shots - self.hits).max(0) }
    pub(crate) fn body_kills(&self) -> i32 { (self.kills() - self.hs_kills).max(0) }
    pub(crate) fn slips(&self) -> i32 { self.misses() + self.body_kills() + self.hurt }
    pub(crate) fn accuracy(&self) -> i32 { if self.shots <= 0 { 100 } else { (self.hits.min(self.shots) * 100 + self.shots / 2) / self.shots } }
    /// Badass Assassin still held?
    pub(crate) fn badass(&self) -> bool { unsafe { self.hs_kills >= BA_MIN_KILLS && self.slips() <= BA_SLIPS } }
}

/// rating.rs: the hub block is forced on (tests: the harness cannot open the Esc menu).
pub(crate) fn ba_force_hub() -> bool { unsafe { FORCE_HUB } }

/// slowmo.rs: kills by 47's gun seen in this plugin session (the person 47 last shot died; never reset - read as deltas).
static mut GUN_KILLS: i32 = 0;
pub(crate) fn ba_gun_kills() -> i32 { unsafe { GUN_KILLS } }

/// Live mission info in game (owner, playtest 022; Options "Live mission timer" / "Live mission stats", ini [Menu]
/// LiveTimer / LiveStats, both default off): one box at the top centre in the HUD's look - the mission time (play
/// time, as the rating counts it) and under it one compact line of the rating's numbers. It stays above the suspicion
/// meter (which starts 10% down the screen).
pub(crate) static BA_LIVE_TIME: AtomicUsize = AtomicUsize::new(0);
pub(crate) static BA_LIVE_STATS: AtomicUsize = AtomicUsize::new(0);
fn put_str(b: &mut [u8], n: &mut usize, s: &[u8]) { for &c in s { if c == 0 { break; } if *n + 1 < b.len() { b[*n] = c; *n += 1; } } }
pub(crate) unsafe fn ba_live_draw(g: &Gl, hdc: usize, s: &Stats) {
    let (lt, ls) = (BA_LIVE_TIME.load(SeqCst) != 0, BA_LIVE_STATS.load(SeqCst) != 0);
    if !lt && !ls { return; }
    let Some((cw, ch)) = win_size(g, hdc) else { return };
    let mut tb = [0u8; 16]; let mut tn = 0;
    put_time(&mut tb, &mut tn, s.time); tb[tn] = 0;
    // two short lines (one long line ran into the HUD's top-right weapon box at 640x480)
    let mut sa = [0u8; 96]; let mut na = 0;
    let mut sb = [0u8; 96]; let mut nb = 0;
    for (lab, v, pct) in [(&b"Kills \0"[..], s.kills(), false), (b"   Headshots \0", s.hs_kills, false), (b"   Shots \0", s.shots, false),
                          (b"   Accuracy \0", s.accuracy(), true)] {
        put_str(&mut sa, &mut na, lab); put_int(&mut sa, &mut na, v); if pct { put_str(&mut sa, &mut na, b"%"); }
    }
    for (lab, v) in [(&b"Spotted \0"[..], s.spotted), (b"   Alarms \0", s.alarms), (b"   Bodies found \0", s.bodies)] {
        put_str(&mut sb, &mut nb, lab); put_int(&mut sb, &mut nb, v);
    }
    sa[na] = 0; sb[nb] = 0;
    // sizes as ov_draw_pos makes them (font height = max(14, ch / 24) x scale; Arial bold ~0.56 of that per character)
    let fh = (ch / 24.0).max(14.0);
    let (st, ss) = (0.8, 0.45);
    let (ht, hs) = (fh * st, fh * ss);
    let tw = if lt { tn as f32 * ht * 0.56 } else { 0.0 };
    let sw = if ls { na.max(nb) as f32 * hs * 0.56 } else { 0.0 };
    let w = tw.max(sw) + ch * 0.03;
    let y0 = ch * 0.012;                                   // the box ends above the suspicion meter (10% down)
    let mut y = y0 + ch * 0.006;
    let tb_y = if lt { y += ht; y } else { y };
    let (sa_y, sb_y) = if ls { y += hs * 1.1; let a = y; y += hs * 1.1; (a, y) } else { (y, y) };
    let y1 = y + ch * 0.006;
    hud_rects(g, hdc, &[((cw - w) * 0.5, y0, (cw + w) * 0.5, y1, HUD_FILL, true)]);
    if lt { ov_draw_pos(g, hdc, &tb, None, Some(tb_y), HUD_TEXT, st); }
    if ls { ov_draw_pos(g, hdc, &sa, None, Some(sa_y), HUD_TEXT, ss); ov_draw_pos(g, hdc, &sb, None, Some(sb_y), HUD_TEXT, ss); }
    *d(9) += 1;
}

/// Test export: the numbers: 0 shots, 1 hits, 2 misses, 3 accuracy %, 4 headshots, 5 headshot kills, 6 kills that
/// were not headshots, 7 hits taken, 8 damage taken, 9 slips, 10 Badass held (0/1), 11 play time ms, 12 kills,
/// 13 the title index (rating.rs RATINGS; 5 = Badass Assassin). -1 = no mission.
#[no_mangle]
pub extern "system" fn c47menu_badass_get(i: usize) -> i32 {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return -1 };
        if sus_hero_ptr(nv) == 0 { return -1; }
        let s = rt_stats(nv);
        match i {
            0 => s.shots, 1 => s.hits, 2 => s.misses(), 3 => s.accuracy(), 4 => s.heads, 5 => s.hs_kills, 6 => s.body_kills(),
            7 => s.hurt, 8 => s.dmg, 9 => s.slips(), 10 => s.badass() as i32, 11 => scene_int(nv, b"RR_StPlayMs\0"), 12 => s.kills(),
            13 => rt_title(&s) as i32, _ => -1,
        }
    }
}

/// Test export: op 1 = one shot of 47's (the shot hook's counter, as a fired gun moves it), 2 = 47's gun hits `tlo` at
/// `height` cm above his feet from 47's side (the engine's ProjectileHit message with hit info, through the real hit
/// path; `wref` = a gun's weapon group ref), 3 = lower 47's health by `tlo` points (a hit taken), 4 = force the pause
/// menu's rating block on (`tlo` = 1) / off (0), 5 = c47menu_badass[`tlo`]. Runs on the caller's thread. Returns the handler's result / 1.
#[no_mangle]
pub extern "system" fn c47menu_badass_test(op: usize, tlo: usize, wref: usize, height: usize) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return usize::MAX };
        match op {
            1 => { SHOT_HERO.fetch_add(1, SeqCst); 1 }
            2 => {
                if !ok(tlo, 0x900) || wref == 0 { return usize::MAX - 1; }
                let h = hero(nv);
                let gp = u32at(tlo + 0x44);
                if !ok(gp, 0x14) { return usize::MAX - 2; }
                let g = [f32at(gp + 8), f32at(gp + 0xc), f32at(gp + 0x10)];
                let hp = if h != 0 && ok(h, 0x8f4) { [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)] } else { [g[0] + 300.0, g[1], g[2]] };
                let mut dv = [g[0] - hp[0], 0.0, g[2] - hp[2]];
                let l = sqrt(dv[0] * dv[0] + dv[2] * dv[2]).max(1.0); dv[0] /= l; dv[2] /= l;
                // the hit info the builder reads: direction +0xc, position +0x2c (disarm.rs c47menu_disarm_test_hit)
                let mut hi = [0u32; 32];
                hi[3] = dv[0].to_bits(); hi[4] = dv[1].to_bits(); hi[5] = dv[2].to_bits();
                hi[11] = g[0].to_bits(); hi[12] = (g[1] + height as f32).to_bits(); hi[13] = g[2].to_bits();
                let blk: [u32; 8] = [hi.as_ptr() as u32, 0, scene_int(nv, b"HitmanGround\0") as u32, wref as u32, 0, 0, 0, 0];
                let f: unsafe extern "thiscall" fn(usize, u32, *const u32) -> u32 = core::mem::transmute(rl(nv, TLO_MSG));
                f(tlo, u32at(tlo + 0x899) as u32, blk.as_ptr()) as usize
            }
            3 => {
                let h = hero(nv);
                if h == 0 || !ok(h, 0x3030) { return usize::MAX - 1; }
                let p = (h + 0x3024) as *mut i32;
                p.write_unaligned((p.read_unaligned() - tlo as i32).max(1));
                1
            }
            4 => { FORCE_HUB = tlo != 0; 1 }
            5 => if tlo < 16 { *d(tlo) as usize } else { 0 },
            _ => 0,
        }
    }
}
