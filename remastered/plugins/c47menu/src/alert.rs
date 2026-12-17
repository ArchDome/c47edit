//! c47menu: alert levels + blown-disguise memory (feature `alert_levels`, ini [Alert] Enabled=1, default off;
//! tasks/notes/alert.md; research: tasks/notes/re-gameplay-upgrades.md ranks 2 and 6).
//!
//! The level: scene int `RR_AlertLevel` = 0 calm, 1 suspicious (bodies found / a disguise doubted / a shot heard),
//! 2 alarm (more bodies / an alarm / several shots: lockdown). Raised from the mission counters the scripts already keep
//! (rr_stats.py: RR_StBodies, RR_StAlarm; RR_StWit for blown disguises) and from noise.rs's heard shots; it cools
//! down one step after [Alert] Level2CoolS / Level1CoolS seconds without a new event (0 = never). The time of the last
//! event is the scene int `RR_AlertAt` (game seconds), so F5 / F9 restore level and timer with the other RR_ scene
//! values (saves.rs keeps every scene value that differs from the level's start) - no saves.rs change.
//!
//! What the level does:
//!   - suspicion.rs: rise rate x [Alert] Level1Suspicion / Level2Suspicion (x1000) - `al_suspicion_factor`.
//!   - guard scripts (tools/rr_alert_levels.py, on top of the small-talk patch like rr_enforcers_all): at level 1+ any
//!     guard who sees 47 in a disguise within RR_AlertRange cm for RR_AlertSpotMs sees through it (a hint first at
//!     half that time); the plugin writes those two scene ints for the current level (Level1Range / Level1SpotMs,
//!     Level2Range / Level2SpotMs - level 2 only when [Alert] Lockdown=1, else level 2 uses level 1's numbers).
//!   - blown disguises: when a guard sees through 47's disguise (the script sets scene int RR_DressSeen = 1, or a new
//!     witness while 47 is disguised with [Alert] BlowOnWitness=1) that outfit is remembered until the mission ends:
//!     `RR_DressBlown` = 1 while 47 wears one (the scripts then use BlownSpotMs), suspicion x BlownSuspicion.
//!     The list is plugin memory: exports `c47menu_alert_blown(i, out)` / `c47menu_alert_blown_restore(name)` let
//!     the saves session store it with F5 / F9 (not wired here: saves.rs is locked).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static AL_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static AL_SHOTS_HEARD: AtomicUsize = AtomicUsize::new(0);   // noise.rs: guards who heard 47's loud shots
const TOAST_AL_1: usize = 43; const TOAST_AL_2: usize = 44; const TOAST_AL_CALM: usize = 45; const TOAST_AL_BLOWN: usize = 46; const TOAST_AL_PATROL: usize = 47;
const MAXB: usize = 8;

// [Alert] numbers (defaults in al_init)
static mut CFG: Cfg = Cfg { l1_bodies: 1, l2_bodies: 3, l2_alarms: 1, l1_shots: 1, l2_shots: 3, cool2: 120, cool1: 300,
    lockdown: true, range1: 500, spot1: 4000, range2: 800, spot2: 1500, blown_spot: 800, blow_on_witness: true,
    sus1: 1.4, sus2: 2.0, sus_blown: 3.0, toasts: true, witness_range: 1200, door_range: 600 };
struct Cfg { l1_bodies: i32, l2_bodies: i32, l2_alarms: i32, l1_shots: i32, l2_shots: i32, cool2: i32, cool1: i32,
    lockdown: bool, range1: i32, spot1: i32, range2: i32, spot2: i32, blown_spot: i32, blow_on_witness: bool,
    sus1: f32, sus2: f32, sus_blown: f32, toasts: bool, witness_range: i32, door_range: i32 }

// what was seen last frame (a lower count = a load / a new mission: resync without raising)
static mut SEEN: [i32; 4] = [0; 4];                 // bodies, alarms, witnesses, shots heard
static mut SEEN_OK: bool = false;
static mut LEVEL: i32 = 0;
static mut BLOWN: [[u8; 32]; MAXB] = [[0; 32]; MAXB];
static AL_NBLOWN: AtomicUsize = AtomicUsize::new(0);
static AL_CUI: AtomicUsize = AtomicUsize::new(0);
static AL_FRAMES: AtomicUsize = AtomicUsize::new(0);
static mut WEARING_BLOWN: bool = false;
static AL_FLOOR: AtomicUsize = AtomicUsize::new(0);           // notoriety.rs: the level a new mission starts at
static mut PEND_FLOOR: bool = false;
/// notoriety.rs: the alert level the next mission starts at (applied once per mission).
pub(crate) fn al_set_floor(level: usize) { AL_FLOOR.store(level.min(2), SeqCst); }

/// For tests: [0] frames evaluated, [1] level, [2] raises, [3] cool-downs, [4] blown outfits, [5] RR_DressBlown now,
/// [6] last event game second, [7] bodies seen, [8] alarms seen, [9] shots heard seen
#[no_mangle]
pub static mut c47menu_alert: [i32; 12] = [0; 12];
unsafe fn dbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_alert) as *mut i32).add(i) }

unsafe fn set_scene_int(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}

fn cstr(b: &[u8]) -> &[u8] { &b[..b.iter().position(|&c| c == 0).unwrap_or(b.len())] }
unsafe fn copy_name(p: usize, out: &mut [u8; 32]) -> usize {
    *out = [0; 32];
    let mut n = 0;
    while n < 31 && ok(p + n, 1) && *((p + n) as *const u8) != 0 { out[n] = *((p + n) as *const u8); n += 1; }
    n
}
unsafe fn is_blown(name: &[u8]) -> bool {
    let n = AL_NBLOWN.load(SeqCst).min(MAXB);
    let b = &*core::ptr::addr_of!(BLOWN);
    !name.is_empty() && b[..n].iter().any(|x| cstr(x) == name)
}
unsafe fn add_blown(name: &[u8]) -> bool {
    if name.is_empty() || is_blown(name) { return false; }
    let n = AL_NBLOWN.load(SeqCst);
    if n >= MAXB { return false; }
    let mut v = [0u8; 32]; v[..name.len().min(31)].copy_from_slice(&name[..name.len().min(31)]);
    BLOWN[n] = v; AL_NBLOWN.store(n + 1, SeqCst);
    true
}
/// 47's current outfit name, or "" in his own suit.
unsafe fn hero_dress(nv: &Nav, hero: usize, out: &mut [u8; 32]) -> usize {
    let s = suit(nv, hero);
    if s == 0 { *out = [0; 32]; return 0; }
    let n = copy_name(s, out);
    if cstr(out) == b"Hero" || cstr(out) == b"Hitman" { *out = [0; 32]; return 0; }
    n
}

/// suspicion.rs rate(): the alert's multiplier for 47 seen now.
pub(crate) unsafe fn al_suspicion_factor() -> f32 {
    if AL_ON.load(SeqCst) == 0 { return 1.0; }
    let c = &*core::ptr::addr_of!(CFG);
    let lv = match LEVEL { 2 => c.sus2, 1 => c.sus1, _ => 1.0 };
    if WEARING_BLOWN { lv.max(1.0) * c.sus_blown } else { lv }
}

unsafe fn raise(nv: &Nav, to: i32, now: i32) {
    if to > LEVEL {
        LEVEL = to;
        set_scene_int(nv, b"RR_AlertLevel\0", LEVEL);
        *dbg(2) += 1;
        if (*core::ptr::addr_of!(CFG)).toasts { toast(if LEVEL >= 2 { TOAST_AL_2 } else { TOAST_AL_1 }); }
    }
    set_scene_int(nv, b"RR_AlertAt\0", now.max(1));
    *dbg(6) = now;
}

/// Game thread (SwapBuffers hook), every frame; works every 15th.
pub(crate) unsafe fn al_frame() {
    if AL_ON.load(SeqCst) == 0 { return; }
    if AL_FRAMES.fetch_add(1, SeqCst) % 15 != 0 { return; }
    let Some(nv) = &NAV else { return };
    let hero = sus_hero_ptr(nv);
    if hero == 0 { SEEN_OK = false; return; }                    // menus / no mission
    let cui = CUI_PTR.load(SeqCst);
    if cui != 0 && AL_CUI.swap(cui, SeqCst) != cui { AL_NBLOWN.store(0, SeqCst); SEEN_OK = false; PEND_FLOOR = true; }   // a new mission
    *dbg(0) += 1;
    let c = &*core::ptr::addr_of!(CFG);
    let now = sus_now(nv) as i32;
    let cnt = [scene_int(nv, b"RR_StBodies\0"), scene_int(nv, b"RR_StAlarm\0"), scene_int(nv, b"RR_StWit\0"),
               AL_SHOTS_HEARD.load(SeqCst) as i32];
    *dbg(7) = cnt[0]; *dbg(8) = cnt[1]; *dbg(9) = cnt[3];
    LEVEL = scene_int(nv, b"RR_AlertLevel\0").clamp(0, 2);       // (a load puts the saved value back)
    let f = AL_FORCE.swap(0, SeqCst);                               // test export: force a level (game thread)
    if f != 0 { LEVEL = (f as i32 - 1).clamp(0, 2); set_scene_int(nv, b"RR_AlertLevel\0", LEVEL); set_scene_int(nv, b"RR_AlertAt\0", now.max(1)); }
    if PEND_FLOOR {                                                // notoriety: the mission starts on edge
        PEND_FLOOR = false;
        let fl = AL_FLOOR.load(SeqCst) as i32;
        if fl > LEVEL { raise(nv, fl, now); }
    }
    let at = scene_int(nv, b"RR_AlertAt\0");
    let seen = &mut *core::ptr::addr_of_mut!(SEEN);
    if !SEEN_OK || cnt.iter().zip(seen.iter()).any(|(a, b)| a < b) { *seen = cnt; SEEN_OK = true; }
    // new events
    let mut dress = [0u8; 32];
    let dn = hero_dress(nv, hero, &mut dress);
    if cnt[0] > seen[0] {
        let to = if cnt[0] >= c.l2_bodies { 2 } else if cnt[0] >= c.l1_bodies { 1 } else { 0 };
        if to > 0 { raise(nv, to, now); }
    }
    if cnt[1] > seen[1] && cnt[1] >= c.l2_alarms { raise(nv, 2, now); }
    if cnt[3] > seen[3] {
        let to = if cnt[3] >= c.l2_shots { 2 } else if cnt[3] >= c.l1_shots { 1 } else { 0 };
        if to > 0 { raise(nv, to, now); }
    }
    // blown disguises: a script saw through it (RR_DressSeen), or a new witness while disguised
    let script_seen = scene_int(nv, b"RR_DressSeen\0") != 0;
    if script_seen { set_scene_int(nv, b"RR_DressSeen\0", 0); }
    if dn > 0 && (script_seen || (c.blow_on_witness && cnt[2] > seen[2])) {
        if add_blown(cstr(&dress)) { *dbg(4) += 1; if c.toasts { toast(TOAST_AL_BLOWN); } }
        raise(nv, 1, now);
    }
    *seen = cnt;
    // patrol.rs: a patrol guard dead / asleep for PatrolMissS seconds missed his round (feature patrol_checkin)
    if pc_frame(nv, now) > 0 {
        raise(nv, 1, now);
        if c.toasts { toast(TOAST_AL_PATROL); }
    }
    // cool down one step
    if LEVEL > 0 && at > 0 {
        let wait = if LEVEL >= 2 { c.cool2 } else { c.cool1 };
        if wait > 0 && now - at >= wait {
            LEVEL -= 1;
            set_scene_int(nv, b"RR_AlertLevel\0", LEVEL);
            set_scene_int(nv, b"RR_AlertAt\0", now.max(1));
            *dbg(3) += 1;
            if LEVEL == 0 && c.toasts { toast(TOAST_AL_CALM); }
        }
    }
    // what the guard scripts read
    WEARING_BLOWN = dn > 0 && is_blown(cstr(&dress));
    let (range, spot) = if WEARING_BLOWN { (c.range2.max(c.range1), c.blown_spot) }
        else if LEVEL >= 2 && c.lockdown { (c.range2, c.spot2) } else if LEVEL >= 1 { (c.range1, c.spot1) } else { (0, 0) };
    set_scene_int(nv, b"RR_AlertRange\0", range);
    set_scene_int(nv, b"RR_AlertSpotMs\0", spot);
    set_scene_int(nv, b"RR_DressBlown\0", WEARING_BLOWN as i32);
    set_scene_int(nv, b"RR_WitnessRange\0", c.witness_range);      // rr_witness_report.py: civilians report a gun
    set_scene_int(nv, b"RR_DoorRange\0", c.door_range);            // rr_door_notice.py: guards check doors (alert / trespass)
    *dbg(1) = LEVEL; *dbg(5) = WEARING_BLOWN as i32;
}

static AL_FORCE: AtomicUsize = AtomicUsize::new(0);
/// Test export: set the alert level (0..2) at the next evaluated frame; returns the level now.
#[no_mangle]
pub extern "system" fn c47menu_alert_force(level: usize) -> usize { AL_FORCE.store(level.min(2) + 1, SeqCst); unsafe { LEVEL as usize } }

/// Saves session: the i-th blown outfit name into `out` (32 bytes); returns its length (0 = no such entry).
#[no_mangle]
pub extern "system" fn c47menu_alert_blown(i: usize, out: *mut u8) -> usize {
    unsafe {
        if i >= AL_NBLOWN.load(SeqCst).min(MAXB) || out.is_null() { return 0; }
        let b = &(*core::ptr::addr_of!(BLOWN))[i];
        for k in 0..32 { *out.add(k) = b[k]; }
        cstr(b).len()
    }
}
/// Saves session, after a load: `name` = remember this outfit as blown; null / "" = forget all. Returns the count.
#[no_mangle]
pub extern "system" fn c47menu_alert_blown_restore(name: *const u8) -> usize {
    unsafe {
        // start over = this mission from now on (al_frame's new-mission check then keeps what the load sets)
        if name.is_null() || *name == 0 { AL_CUI.store(CUI_PTR.load(SeqCst), SeqCst); AL_NBLOWN.store(0, SeqCst); return 0; }
        let mut v = [0u8; 32]; let mut n = 0;
        while n < 31 && *name.add(n) != 0 { v[n] = *name.add(n); n += 1; }
        add_blown(&v[..n]);
        AL_NBLOWN.load(SeqCst)
    }
}

/// At start: ini [Alert].
pub(crate) unsafe fn al_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let g = |key: &[u8], def: i32| f(b"Alert\0".as_ptr(), key.as_ptr(), def, ini) as i32;
    if g(b"Enabled\0", 0) == 0 { return; }
    CFG = Cfg {
        l1_bodies: g(b"Level1Bodies\0", 1), l2_bodies: g(b"Level2Bodies\0", 3), l2_alarms: g(b"Level2Alarms\0", 1),
        l1_shots: g(b"Level1HeardShots\0", 1), l2_shots: g(b"Level2HeardShots\0", 3),
        cool2: g(b"Level2CoolS\0", 120), cool1: g(b"Level1CoolS\0", 300), lockdown: g(b"Lockdown\0", 1) != 0,
        range1: g(b"Level1Range\0", 500), spot1: g(b"Level1SpotMs\0", 4000), range2: g(b"Level2Range\0", 800),
        spot2: g(b"Level2SpotMs\0", 1500), blown_spot: g(b"BlownSpotMs\0", 800), blow_on_witness: g(b"BlowOnWitness\0", 1) != 0,
        sus1: g(b"Level1Suspicion\0", 1400) as f32 / 1000.0, sus2: g(b"Level2Suspicion\0", 2000) as f32 / 1000.0,
        sus_blown: g(b"BlownSuspicion\0", 3000) as f32 / 1000.0, toasts: g(b"Messages\0", 1) != 0,
        witness_range: g(b"WitnessRange\0", 1200), door_range: g(b"DoorRange\0", 600),
    };
    pc_set(g(b"PatrolMissS\0", 0));                                // patrol.rs (0 = off)
    AL_ON.store(1, SeqCst);
}
