//! c47menu: suspicion meter (tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md sections 1-7; switch `suspicion`).
//! Stock: a guard "sees" 47 in one frame - the track-link update 0fdfcf00 sends the script ObjectVisible the frame 47
//! enters its cone (or comes within 2 m) and Guard.sdl's ValidateAttack reacts at once (tasks/FIXES.md, Suspicion
//! meter: engine findings). Here every watcher keeps its own suspicion s in 0..1: the ObjectVisible send for 47
//! (0fdfd58d) is HELD while s < 1 and 47 gives that watcher grounds - the record's sent flag stays 0, so the loop
//! comes back next frame: one rise sample per frame 47 is in that watcher's sight. At s = 1 the stock event goes
//! through and the stock reactions run (warn / escort in trespass zones, attack when armed...). Without grounds
//! (rate 0: walking in public) the event passes at once, as stock (bHitmanVisible, LookAt, the benign scripts).
//! Rise per second = base x distance x view x stance x action x zone x difficulty (spec 2), decay; in a disguise only guards in the same outfit examine 47 (Contracts, step 3)
//! -0.15/s after 1.5 s without a rise; a full meter stays full while that watcher saw 47 within FULL_HOLD_MS.
//! The meter (overlay.rs draws it) shows the top watcher: fill, the needle's bearing and the biggest factor (icon).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const SITE: usize = 0x0fdf_d58d;                       // mov eax,[ebp-8] ; mov byte [edi+5],1 ; (then the send)
const SITE_ORIG: [u8; 7] = [0x8b, 0x45, 0xf8, 0xc6, 0x47, 0x05, 0x01];
const SITE_BACK: usize = 0x0fdf_d594;                  // mov eax,[eax+0xa43] (the send goes on)
const SITE_SKIP: usize = 0x0fdf_d731;                  // the loop's "nothing to send" path (je at 0fdfd587)
const RESOLVE: usize = 0x0fdf_3380;                    // ref -> object (ecx = ref)
const N: usize = 48;
// rise / decay / factors: detection.rs DT ([Detection], defaults = the old built-in BASE 0.5, DECAY 0.15 /s after 1.5 s,
// a full meter held 10 s after the last sight)

pub(crate) static SUS_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static SUS_DIFF: AtomicUsize = AtomicUsize::new(1);   // 0 Easy, 1 Normal, 2 Professional
pub(crate) static SUS_METER: AtomicUsize = AtomicUsize::new(1);  // meter drawn (hidden on Professional regardless)
pub(crate) static SUS_ARROWS: AtomicUsize = AtomicUsize::new(1); // playtest 038: per-watcher direction arrows (meter.rs)

#[derive(Clone, Copy)]
pub(crate) struct Watch { pub(crate) tlo: usize, pub(crate) s: f32, pub(crate) last_rise: f32, pub(crate) last_seen: f32,
                          pub(crate) last_sample: f32, pub(crate) reason: u8, pub(crate) full: bool, pub(crate) pos: [f32; 3],
                          pub(crate) last_heard: f32, pub(crate) exam: f32, pub(crate) armed_t: f32, pub(crate) recog: bool,
                          // this watcher's own last rate() numbers, exported for tests by export_top() (c47menu_sus [7] [8] [9],
                          // c47menu_spot [9] [10] [11]) for the watcher that drives the meter, not whichever was checked last
                          dist: f32, deg: f32, rate: f32, sp_rate: u32, sp_why: u8, sp_secs: u32 }
const EMPTY: Watch = Watch { tlo: 0, s: 0.0, last_rise: 0.0, last_seen: 0.0, last_sample: 0.0, reason: 0, full: false, pos: [0.0; 3], last_heard: -100.0, exam: -100.0, armed_t: 0.0, recog: false,
                             dist: 0.0, deg: 0.0, rate: 0.0, sp_rate: 0, sp_why: 0, sp_secs: 0 };
pub(crate) static mut WATCH: [Watch; N] = [EMPTY; N];
static mut SUS_HERO: usize = 0;
static mut SUS_LAST_POS: [f32; 3] = [0.0; 3];
static mut SUS_LAST_POS_T: f32 = -1.0;
static mut SUS_SPEED: f32 = 0.0;
static mut SUS_RUN: f32 = 0.0;          // Contracts' run input: ramps to 1 while running, back to 0 when not
static mut SUS_RUN_T: f32 = -1.0;
static mut BODY_NEAR: bool = false;     // 47 within body_cm of a body (dead or asleep), checked every 0.1 s
static mut BODY_T: f32 = -1.0;

/// 47 (at hp) stands within body_cm of a body: refreshed at most every 0.1 s of game time.
unsafe fn near_body(nv: &Nav, hero: usize, hp: [f32; 3], now: f32) -> bool {
    let lim = dt().body_cm;
    if lim <= 0.0 { return false; }
    if BODY_T >= 0.0 && now >= BODY_T && now - BODY_T < 0.1 { return BODY_NEAR; }
    BODY_T = now; BODY_NEAR = false;
    for &t in chars_list(nv) {
        if t == hero || *((t + 0x76e) as *const u8) != 1 { continue; }
        let p = match crate::sedative::world_spot(t) { Some(p) => p, None => continue };   // (his group's +8 is parent-space)
        let (dx, dy, dz) = (p[0] - hp[0], p[1] - hp[1], p[2] - hp[2]);
        if dx * dx + dy * dy + dz * dz <= lim * lim { BODY_NEAR = true; break; }
    }
    BODY_NEAR
}
static mut LAST_DECAY: f32 = -1.0;

// reasons (the icon): the biggest factor of the top watcher
pub(crate) const R_NONE: u8 = 0;
pub(crate) const R_ZONE: u8 = 1;
pub(crate) const R_WEAPON: u8 = 2;
pub(crate) const R_BODY: u8 = 3;
pub(crate) const R_ACTION: u8 = 4;
pub(crate) const R_DISGUISE: u8 = 5;
/// a hostile outfit (spotting.rs HostileSuits: the jungle suit in C4)
pub(crate) const R_SUIT: u8 = 6;
/// rate(): no rise yet but hold the record (an examination's first look): released, the engine won't send it again
const HOLD: u8 = 0xff;
/// rate(): 47 is beyond the jungle's sight (spotting.rs JungleFarCm): hold the record, no rise, and let the meter decay
const HOLD_FAR: u8 = 0xfe;
/// rate() for "spotted at once" (sus_seen fills the meter)
pub(crate) const INSTANT: f32 = 1000.0;

/// For tests: [0] calls, [1] held, [2] passed (no grounds), [3] passed (full), [4] top s x1000, [5] top watcher tlo,
/// [6] reason, [7] rate x1000, [8] distance cm, [9] angle deg - [7]-[9] of the TOP watcher (the one filling the meter,
/// export_top; before 2026-12-21 they were the last watcher checked, so with two guards in sight a test judged the
/// wrong one), [10] zone (0 public 1 trespass 2 hostile),
/// [11] watchers in the table, [12] last disguise factor x100, [13] last action factor x100, [14] hook installed
#[no_mangle]
pub static mut c47menu_sus: [u32; 16] = [0; 16];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_sus) as *mut u32).add(i) }

/// a3-clock: the engine's clock is the top scene's: in the Esc pause hub it is the hub's own time from 0, and the
/// overlay (sus_draw's decay, rt_draw) runs there too - every pause read as "the clock went back = a new mission":
/// every guard's suspicion forgotten, the rating's new-copy reset. common/clock.rs holds the mission's time still while
/// the hub is up. env C47MENU_CLOCK_RAW=1 (tests/mutate.py): the raw clock, as before.
static mut MCLOCK: crate::clock::MissionClock = crate::clock::MissionClock::new();
static mut MCLOCK_RAW: u8 = 0xff;
unsafe fn clock_raw_env() -> bool {
    if MCLOCK_RAW == 0xff {
        MCLOCK_RAW = 0;
        let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
        if ge != 0 {
            let ge: unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32 = core::mem::transmute(ge);
            let mut b = [0u8; 4];
            if ge(b"C47MENU_CLOCK_RAW\0".as_ptr(), b.as_mut_ptr(), 4) > 0 && b[0] == b'1' { MCLOCK_RAW = 1; }
        }
    }
    MCLOCK_RAW == 1
}
unsafe fn game_time(nv: &Nav) -> f32 {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37d0) { return 0.0; }
    let raw = ((si + 0x37c5) as *const f64).read_unaligned();
    let loads = if crate::airport::am_hooked() && !clock_raw_env() { Some((crate::airport::am_seq(), crate::airport::am_last_level())) } else { None };
    (*core::ptr::addr_of_mut!(MCLOCK)).read(raw, loads, crate::items::CUI_FRAMES.load(SeqCst)) as f32
}
/// Tests (a3-clock): 1 = the mission's clock is held now (the pause hub / a menu scene is up), 0 = not.
#[no_mangle]
pub extern "system" fn c47menu_clock_held() -> u32 { clock_held() as u32 }
pub(crate) fn clock_held() -> bool { unsafe { (*core::ptr::addr_of!(MCLOCK)).held() } }

pub(crate) unsafe fn sus_now(nv: &Nav) -> f32 { game_time(nv) }
pub(crate) unsafe fn sus_hero_ptr(nv: &Nav) -> usize { sus_hero(nv) }

unsafe fn resolve(nv: &Nav, r: usize) -> usize {
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    f(r)
}

/// Com.GetSceneInt(name) the way gsc.dll's native does it: store = [sysi+0x59]->vfunc 0x30(), store->vfunc 0x9c(name, &out).
pub(crate) unsafe fn scene_int(nv: &Nav, name: &[u8]) -> i32 {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x60) { return 0; }
    let mgr = u32at(si + 0x59);
    if !ok(mgr, 4) { return 0; }
    let f: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x30));
    let store = f(mgr);
    if !ok(store, 4) { return 0; }
    let mut out: i32 = 0;
    let g: unsafe extern "thiscall" fn(usize, *const u8, *mut i32) = core::mem::transmute(u32at(u32at(store) + 0x9c));
    g(store, name.as_ptr(), &mut out);
    out
}

/// A character's outfit name (what TrackLinkObj.GetSuit returns, native 0fe01f80): vfunc 0x508 (a disguise), else
/// the suit object (vfunc 0x4c4 -> ref) name at +0x34.
pub(crate) unsafe fn suit(nv: &Nav, ch: usize) -> usize {
    if !ok(ch, 0x40) { return 0; }
    let is: unsafe extern "thiscall" fn(usize, u32) -> u8 = core::mem::transmute(u32at(u32at(ch) + 0x324));
    if is(ch, 0x200006) == 0 { return 0; }
    let d: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(ch) + 0x508));
    let n = d(ch);
    if n != 0 && ok(n, 1) { return n; }
    let r: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(ch) + 0x4c4));
    let o = resolve(nv, r(ch));
    if ok(o, 0x38) { let nm = u32at(o + 0x34); if ok(nm, 1) { return nm; } }
    0
}
/// 47's outfit `hd` is the watcher's own `wd`: an NPC's outfit name is its character name, and the dress 47 takes
/// from it drops a `#...` or `_...` tail (RedDragonMember#NE2, RedDragonMember_sf_vip_... -> RedDragonMember).
unsafe fn peer(hd: usize, wd: usize) -> bool {
    if hd == 0 || wd == 0 { return false; }
    for i in 0..64 {
        let (x, y) = (*((hd + i) as *const u8), *((wd + i) as *const u8));
        if x == 0 { return y == 0 || y == b'#' || y == b'_'; }
        if x != y { return false; }
    }
    true
}
unsafe fn same_str(a: usize, b: usize) -> bool {
    if a == 0 || b == 0 { return false; }
    for i in 0..64 {
        let (x, y) = (*((a + i) as *const u8), *((b + i) as *const u8));
        if x != y { return false; }
        if x == 0 { return true; }
    }
    true
}

// The cached 47 is kept only while he is alive, like restart.rs hero(): a restart can leave the old copy's dead 47 in
// the object table (C4_3), and a corpse that passed the vtable check pinned SUS_HERO for the rest of the mission
// (bughunt-ai.md 1: every sight of the real 47 then went through stock = spotted at once, no meter, and rating.rs /
// badass.rs read the corpse). A dead one is looked up again at most every 250 ms (47 really dead: the scan is not
// repeated per watcher record).
static mut SUS_HERO_AT: u32 = 0;
unsafe fn sus_hero(nv: &Nav) -> usize {
    let vt = rl(nv, VT_PLAYER);
    if SUS_HERO != 0 && ok(SUS_HERO, 0x3040) && u32at(SUS_HERO) == vt {
        if ((SUS_HERO + 0x3024) as *const i32).read_unaligned() > 0 { return SUS_HERO; }
        let t = match TICKS { Some(f) => f(), None => 0 };
        if t != 0 && t.wrapping_sub(SUS_HERO_AT) < 250 { return SUS_HERO; }
    }
    SUS_HERO = hero(nv);
    SUS_HERO_AT = match TICKS { Some(f) => f(), None => 0 };
    SUS_HERO
}

unsafe fn slot(tlo: usize, now: f32) -> usize {
    let w = &mut *core::ptr::addr_of_mut!(WATCH);
    let mut free = N; let mut oldest = 0usize; let mut oldest_t = f32::MAX;
    for i in 0..N {
        if w[i].tlo == tlo { return i; }
        if w[i].tlo == 0 && free == N { free = i; }
        if w[i].last_seen < oldest_t { oldest_t = w[i].last_seen; oldest = i; }
    }
    let i = if free < N { free } else { oldest };
    w[i] = Watch { tlo, last_rise: now, last_seen: now, last_sample: now, ..EMPTY };
    i
}

static mut RECOG_T: f32 = -100.0;      // when RR_Recognized was last set
/// A guard in 47's outfit whose meter is full has "recognised" him (Contracts: Hint_Recognized -> hostile). Stock never
/// attacks a same-outfit guard's sight of 47, so tell the script (patch tools/rr_recognize.py: Guard.sdl's
/// ValidateAttackForGuard reads scene int RR_Recognized, clears it and attacks 47): set it as this guard's record goes
/// through. A taken flag (the script cleared it) means he is on it; one nobody takes within 2 s is cleared and re-armed.
unsafe fn recog(nv: &Nav, w: &mut Watch, now: f32) {
    if w.recog { return; }
    if scene_int(nv, b"RR_Recognized\0") != 0 { return; }                    // a flag is up (his or another's): wait
    if w.armed_t > 0.0 { w.recog = true; return; }                            // his flag was taken: he is on it
    crate::rating::set_scene_int(nv, b"RR_Recognized\0", 1); w.armed_t = now; RECOG_T = now;
}

/// The rise rate (per second) this watcher gives 47 now, with the biggest factor's reason.
unsafe fn rate(nv: &Nav, tlo: usize, rec: usize, hero: usize, now: f32, w: &mut Watch) -> (f32, u8) {
    // his world spot: [tlo+0x44]+8 is his spot inside his parent group (C1_4's men under CenterRoom read ~22 m off)
    let wp = match crate::sedative::world_spot(tlo) { Some(p) => p, None => return (0.0, R_NONE) };
    let hp = [f32at(hero + 0x8e8), f32at(hero + 0x8ec), f32at(hero + 0x8f0)];
    let (dx, dy, dz) = (hp[0] - wp[0], hp[1] - wp[1], hp[2] - wp[2]);
    let dist = sqrt(dx * dx + dy * dy + dz * dz);
    w.dist = dist;
    // C1_4: 47 just out of Lee Hong's lift was still "in sight" of the guard on the dock under the lobby (the open shaft; the
    // engine's line of sight lags; played 2026-12-26). More than 2 m over his feet = not seen (the guard's script says the same, rr_mansion_patrols.py)
    if name_has(group_name(tlo), b"TriadHQbridge") {
        if let Some(h) = crate::sedative::world_spot(hero) { if h[1] > wp[1] + 200.0 { return (0.0, HOLD_FAR); } }
    }
    // distance: 1 at <= 5 m, linear to 0 at 30 m
    let t = dt();
    let fd = if dist <= t.near { 1.0 } else if dist >= t.far { 0.0 } else { 1.0 - (dist - t.near) / (t.far - t.near) };
    // view: the angle off the watcher's view direction, as 0fdfcf00 gets it: the local forward tlo[1] (3 floats)
    // turned into world space by tlo vfunc 0x1a0(&dir)
    let vd = u32at(tlo + 4);
    let mut fv = 1.0;
    let mut deg = 0.0f32;
    if ok(vd, 12) && dist > 200.0 {
        let mut dir = [f32at(vd), f32at(vd + 4), f32at(vd + 8)];
        let tw: unsafe extern "thiscall" fn(usize, *mut [f32; 3]) = core::mem::transmute(u32at(u32at(tlo) + 0x1a0));
        tw(tlo, &mut dir);
        let (vx, vz) = (dir[0], dir[2]);
        let (l1, l2) = (sqrt(vx * vx + vz * vz), sqrt(dx * dx + dz * dz));
        if l1 > 0.01 && l2 > 0.01 {
            // (tlo[1] through 0x1a0 points BEHIND the watcher: 47 placed along it was seen only by a partner facing the
            // other way, at a computed 140-165 degrees - detection_rig probe, C4_1 paired guards 2026-12-18; so the
            // angle to 47 is taken against the reversed vector)
            let c = -(vx * dx + vz * dz) / (l1 * l2);
            deg = acos_deg(c);
            fv = if deg <= t.cone_full { 1.0 } else if deg <= t.cone_edge { t.cone_edge_f } else { 0.0 };
        }
    }
    w.deg = deg;
    // stance: crouch (crouch.rs) 0.5
    // stance: crouch 0.5; the sneak walk (hero+0x3034 bit 0x40000) 0.7
    let sneak = ok(hero, 0x3040) && u32at(hero + 0x3034) & 0x40000 != 0;
    let fs = if CROUCH_ON.load(SeqCst) != 0 { t.crouch } else if sneak { t.sneak } else { 1.0 };
    // action: from the record's flags and 47's speed
    if SUS_LAST_POS_T >= 0.0 && now > SUS_LAST_POS_T + 0.05 {
        let (ax, az) = (hp[0] - SUS_LAST_POS[0], hp[2] - SUS_LAST_POS[2]);
        SUS_SPEED = sqrt(ax * ax + az * az) / (now - SUS_LAST_POS_T);
        if SUS_SPEED > 2000.0 { SUS_SPEED = 0.0; }                 // a teleport (a load, a test), not a run
        SUS_LAST_POS = hp; SUS_LAST_POS_T = now;
    } else if SUS_LAST_POS_T < 0.0 || now < SUS_LAST_POS_T { SUS_LAST_POS = hp; SUS_LAST_POS_T = now; }
    let armed = *((rec + 9) as *const u8) != 0;
    let dragging = *((rec + 7) as *const u8) != 0;
    // reasons by priority with range gates (Blood Money, suspicion-port-plan.md step 2): a gun out close by or a body
    // dragged in sight = spotted at once (INSTANT); a gun out further away counts as nothing; running only up close
    let wrange = match SUS_DIFF.load(SeqCst) { 0 => t.weapon_easy, 2 => t.weapon_pro, _ => t.weapon_normal };
    // spotting.rs: the warning - these grounds fill the meter along the [Spotting] curve instead of at once (closer
    // than InstantCm: at once); a hostile outfit (the jungle suit) is one of them; the cover factor (blending in,
    // jungle camo) slows it
    let hd = suit(nv, hero); let wd = suit(nv, tlo);
    let sp = sp();
    if sp.on {
        let (k, why) = if dragging || near_body(nv, hero, hp, now) { (sp.body, R_BODY) }
                       else if armed { (sp.armed, R_WEAPON) }
                       else if sp_hostile_suit(hd) && !sp_spare(group_name(tlo)) { (sp.suit, R_SUIT) }
                       else { (0.0, R_NONE) };
        if k > 0.0 {
            if why == R_SUIT { *spdbg(15) += 1; }
            let secs = sp_secs_here(dist);
            if secs < 0.0 { w.sp_secs = 0; w.sp_why = why; w.sp_rate = 0; return (0.0, HOLD_FAR); }
            w.sp_secs = (secs * 1000.0) as u32; w.sp_why = why;
            if secs <= 0.0 { *dbg(13) = 999; w.sp_rate = 999_999; return (INSTANT, why); }
            let fview = if dist <= 200.0 || deg <= t.cone_full { 1.0 } else { sp.periph };
            let crouch = CROUCH_ON.load(SeqCst) != 0;
            let fst = if crouch { sp.crouch } else if sneak { sp.sneak } else { 1.0 };
            let fmove = if SUS_SPEED > t.run_speed { sp.run } else if SUS_SPEED < t.still_speed { sp.still } else { 1.0 };
            let fdiff = match SUS_DIFF.load(SeqCst) { 0 => t.easy, 2 => t.pro, _ => 1.0 };
            let r = k / secs * fview * fst * fmove * fdiff * al_suspicion_factor() * nt_suspicion_factor() * sp_cover();
            w.sp_rate = (r * 1000.0) as u32;
            return (r, why);
        }
    }
    if !sp.on && fv > 0.0 && fd > 0.0 {
        if dragging { *dbg(13) = 999; return (INSTANT, R_BODY); }
        if near_body(nv, hero, hp, now) { *dbg(13) = 998; return (INSTANT, R_BODY); }   // seen beside a body
        if armed && dist <= wrange { *dbg(13) = 999; return (INSTANT, R_WEAPON); }
    }
    // the run input (Contracts: ramps run_ramp per second in and out)
    let fast = SUS_SPEED > t.run_speed;
    if SUS_RUN_T >= 0.0 && now >= SUS_RUN_T {
        let st = (now - SUS_RUN_T).min(0.1) * t.run_ramp;
        SUS_RUN = if fast { (SUS_RUN + st).min(1.0) } else { (SUS_RUN - st).max(0.0) };
    }
    SUS_RUN_T = now;
    let fdiff = match SUS_DIFF.load(SeqCst) { 0 => t.easy, 2 => t.pro, _ => 1.0 };
    // disguise (Contracts, port plan step 3): in a disguise only a guard in the same outfit examines 47; everyone
    // else reacts only to the gates above
    let own = hd == 0 || same_str(hd, b"Hero\0".as_ptr() as usize) || same_str(hd, b"Hitman\0".as_ptr() as usize);
    if !own {
        *dbg(12) = 0;
        // spotting.rs PatientWatched: in a patient's clothes (C5_1) the staff (PatientStaff) examine him like a peer
        let watched = sp.on && sp.patient_watch && sp_patient(hd) && sp_staff(group_name(tlo));
        if !peer(hd, wd) && !watched { return (0.0, R_NONE); }      // (sight = the engine sent the record: no extra cone)
        // the examination window: opens within exam_cm, lasts exam_s; the meter fills only while it's open, or once
        // past 0.75; a new window starts from 0
        if w.exam < 0.0 || now < w.exam || now - w.exam > t.exam_s {
            if dist <= t.exam_cm { w.exam = now; if w.s < 0.75 { w.s = 0.0; } }
            else if w.s < 0.75 { return (0.0, R_NONE); }
        }
        if !fast && w.s < 0.75 && now - w.exam < t.exam_delay { return (0.0, HOLD); }   // walking: a moment's look first
        let dm = (dist / 100.0).max(0.3);
        let r = t.exam_rate / dm * (1.0 + 3.0 * SUS_RUN) * fdiff * al_suspicion_factor() * nt_suspicion_factor() * sp_cover();
        *dbg(12) = (r * 100.0) as u32;
        return (r, R_DISGUISE);
    }
    *dbg(12) = 100;
    let armed = false;                                            // beyond the gate: a gun out is no reason
    let running = SUS_SPEED > t.run_speed && dist <= t.run_cm;
    let (fa, act_reason) = if dragging { (t.drag, R_BODY) } else if armed { (t.armed, R_WEAPON) } else if running { (t.run, R_ACTION) }
                           else if SUS_SPEED < t.still_speed { (t.still, R_NONE) } else { (1.0, R_NONE) };
    *dbg(13) = (fa * 100.0) as u32;
    // zone: scene ints (C1_4's NoGo boxes set HitmanNotAllowedHere; RR_HostileZone marks hostile areas)
    let zone = if scene_int(nv, b"RR_HostileZone\0") != 0 { 2 } else if scene_int(nv, b"HitmanNotAllowedHere\0") != 0 { 1 } else { 0 };
    *dbg(10) = zone;
    // playtest 038 (C5_1, 47 in his own suit): running / dragging alone filled the bar to full although nobody there
    // reacts to either (stock: no zone = no ValidateAttack ground), so a bar and arrows that cried wolf. Outside a zone
    // the own-outfit path gives no rise; the reactions that really exist (gun out, body, hostile outfit) returned above.
    let fz = match zone { 2 => t.hostile, 1 => t.trespass, _ => 0.0 };
    // spotting.rs: past ConeEdgeDeg (up to the engine's own 70 degrees) the edge factor, not 0 (0 let the stock event
    // through at once: detection-tuning.md finding 4.1)
    let fv = if sp.on && fv <= 0.0 { sp.periph } else { fv };
    let r = t.base * fd * fv * fs * fa * fz * fdiff * al_suspicion_factor() * nt_suspicion_factor() * sp_cover();   // alert.rs: alert level / blown outfit
    // reason: the biggest contributor
    let reason = if act_reason != R_NONE { act_reason } else if zone > 0 { R_ZONE } else { R_NONE };
    (r, reason)
}

/// Game thread, from the hook: 47's record is about to be sent as visible to `tlo`. true = send it (stock).
pub(crate) unsafe extern "stdcall" fn sus_seen(tlo: usize, rec: usize) -> u32 {
    *dbg(0) += 1;
    let nv = match &NAV { Some(n) => n, None => return 1 };
    if SUS_ON.load(SeqCst) == 0 || !ok(rec, 0x12) || !ok(tlo, 0xa50) { return 1; }
    let hero = sus_hero(nv);
    if hero == 0 || resolve(nv, u32at(rec)) != hero { return 1; }
    let now = game_time(nv);
    sus_decay(now);
    if RECOG_T > -50.0 && (now - RECOG_T > 2.0 || now < RECOG_T) {          // a flag nobody took (or a new level): clear it
        RECOG_T = -100.0; crate::rating::set_scene_int(nv, b"RR_Recognized\0", 0);
        for x in (*core::ptr::addr_of_mut!(WATCH)).iter_mut() { if !x.recog { x.armed_t = 0.0; } }       // (re-armed next sight)
    }
    let i = slot(tlo, now);
    let w = &mut (*core::ptr::addr_of_mut!(WATCH))[i];
    // (a watcher's records aren't visited every frame: gaps up to 0.35 s count, longer ones = he lost sight)
    let gap = (now - w.last_sample).max(0.0);
    let dt = gap.min(0.35);
    if gap > 0.35 && gap < 3.0 && w.s > 0.0 { *dbg(15) += ((gap - 0.35) * 1000.0) as u32; }   // tests: time the cap dropped
    w.last_sample = now; w.last_seen = now;
    if let Some(p) = crate::sedative::world_spot(tlo) { w.pos = p; }
    if w.full { *dbg(3) += 1; if w.reason == R_DISGUISE { recog(nv, w, now); } return 1; }
    let (r, reason) = rate(nv, tlo, rec, hero, now, w);
    w.rate = r;
    if r <= 0.0 && w.s <= 0.0 && reason != HOLD && reason != HOLD_FAR { *dbg(2) += 1; export_top(); return 1; }       // no grounds: stock
    if r >= INSTANT { w.s = 1.0; w.last_rise = now; w.reason = reason; }
    else if r > 0.0 { w.s += r * dt; w.last_rise = now; w.reason = reason; }
    else if reason == HOLD { w.last_rise = now; }
    if w.s >= 1.0 { w.s = 1.0; w.full = true; *dbg(3) += 1; if w.reason == R_DISGUISE { recog(nv, w, now); } export_top(); return 1; }
    *((rec + 5) as *mut u8) = 0;                                  // held: the loop retries next frame
    *dbg(1) += 1;
    export_top();
    0
}

/// Tests: c47menu_sus [7] [8] [9] and c47menu_spot [9] [10] [11] from the watcher that drives the meter - the highest
/// fill (a full one counts 1), ties (all at 0: nobody has grounds yet) to the higher rate. Two soldiers who both see 47
/// each fill their own s; the meter (sus_top) shows the top one, so the numbers a test judges it by must be his.
unsafe fn export_top() {
    let w = &*core::ptr::addr_of!(WATCH);
    let mut best: Option<&Watch> = None;
    for x in w.iter() {
        if x.tlo == 0 { continue; }
        let xs = if x.full { 1.0 } else { x.s };
        best = match best {
            None => Some(x),
            Some(b) => { let bs = if b.full { 1.0 } else { b.s };
                         if xs > bs || (xs == bs && x.rate > b.rate) { Some(x) } else { Some(b) } }
        };
    }
    if let Some(b) = best {
        *dbg(7) = (b.rate * 1000.0) as u32; *dbg(8) = b.dist as u32; *dbg(9) = b.deg as u32;
        *spdbg(9) = b.sp_rate; *spdbg(10) = b.sp_why as u32; *spdbg(11) = b.sp_secs;
    }
}

/// Could a guard react to 47 here at all? A trespass / hostile zone, an alert level, or 47 in a hostile outfit (the
/// same grounds rate() and the level scripts use). Plain walking / running / footsteps in public are no ground.
unsafe fn reacts_here(nv: &Nav) -> bool {
    if scene_int(nv, b"RR_HostileZone\0") != 0 || scene_int(nv, b"HitmanNotAllowedHere\0") != 0 { return true; }
    if scene_int(nv, b"RR_AlertLevel\0") >= 1 { return true; }
    let hero = sus_hero(nv);
    hero != 0 && sp_hostile_suit(suit(nv, hero))
}

/// noise.rs (game thread, the sound loop): this watcher heard 47 - add `amt` to his suspicion (at most once per `gap`
/// seconds). A full meter means the next sight of 47 goes straight to the stock reaction. true = added.
pub(crate) unsafe fn sus_heard(nv: &Nav, tlo: usize, amt: f32, gap: f32) -> bool {
    if SUS_ON.load(SeqCst) == 0 || amt <= 0.0 || !ok(tlo, 0xa50) { return false; }
    if ok(tlo, 0x780) && *((tlo + 0x76e) as *const u8) == 1 { return false; }   // dead watcher (the flag is one byte: bughunt-ai.md 6)
    if gap > 0.0 && !reacts_here(nv) { return false; }                   // footsteps in a place nobody reacts to: no rise (playtest 038)
    let now = game_time(nv);
    sus_decay(now);
    let i = slot(tlo, now);
    let w = &mut (*core::ptr::addr_of_mut!(WATCH))[i];
    if gap > 0.0 && now - w.last_heard < gap { return false; }
    w.last_heard = now;
    if w.full { return false; }
    w.s = (w.s + amt).min(1.0); w.last_rise = now; w.reason = R_ACTION;
    if let Some(p) = crate::sedative::world_spot(tlo) { w.pos = p; }
    if w.s >= 1.0 { w.full = true; w.last_seen = now; }
    true
}

/// Decay every watcher (game thread: the hook and the overlay); keeps [4] [5] [6] [11] current.
pub(crate) unsafe fn sus_decay(now: f32) {
    let w = &mut *core::ptr::addr_of_mut!(WATCH);
    let (mut top, mut top_i, mut n) = (0.0f32, N, 0u32);
    // decay by the game time since the last call (called per frame and per watcher: not a per-call amount)
    let step = if LAST_DECAY >= 0.0 && now >= LAST_DECAY { (now - LAST_DECAY).min(0.1) } else { 0.0 };
    LAST_DECAY = now;
    for i in 0..N {
        let x = &mut w[i];
        if x.tlo == 0 { continue; }
        if now < x.last_rise - 1.0 || now < x.last_seen - 1.0 { *x = EMPTY; continue; }   // a new level / mission
        // a dead watcher: his suspicion goes with him (IsDeadBody tests [obj+0x76e] == 1)
        if ok(x.tlo, 0x780) && *((x.tlo + 0x76e) as *const u8) == 1 { *x = EMPTY; continue; }
        n += 1;
        if x.full {
            if now - x.last_seen > dt().full_hold { x.full = false; x.last_rise = now; x.armed_t = 0.0; x.recog = false; }
        } else if now - x.last_rise > dt().decay_after {
            x.s = (x.s - dt().decay * step).max(0.0);
            if x.s <= 0.0 && now - x.last_seen > 30.0 { *x = EMPTY; n -= 1; continue; }
        }
        if x.s > top { top = x.s; top_i = i; }
    }
    *dbg(4) = (top * 1000.0) as u32; *dbg(11) = n;
    if top_i < N { *dbg(5) = w[top_i].tlo as u32; *dbg(6) = w[top_i].reason as u32; } else { *dbg(5) = 0; *dbg(6) = 0; }
    export_top();
}

/// The top watcher now: (s, its position, reason, full) - for the meter.
pub(crate) unsafe fn sus_top() -> Option<(f32, [f32; 3], u8, bool)> {
    let w = &*core::ptr::addr_of!(WATCH);
    let mut best: Option<(f32, [f32; 3], u8, bool)> = None;
    for x in w.iter() {
        if x.tlo != 0 && x.s > 0.001 && best.map_or(true, |b| x.s > b.0) { best = Some((x.s, x.pos, x.reason, x.full)); }
    }
    best
}

/// Worker, at start: the hook (a stub in fresh memory). The site is checked byte for byte first.
pub(crate) unsafe fn sus_install(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) -> bool {
    let at = |va: usize| rb(va, PREF_BASE, dlc);
    if !same(at(SITE) as *const u8, &SITE_ORIG) { return false; }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return false; }
    let m = mem as usize;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x60]);                                              // pushad
    c.put(&[0x57]);                                              // push edi          (record)
    c.put(&[0xff, 0x75, 0xf8]);                                  // push dword [ebp-8] (watcher)
    c.put(&[0xb8]); c.u32(sus_seen as usize);                    // mov eax, sus_seen
    c.put(&[0xff, 0xd0]);                                        // call eax (stdcall, pops its 2 args)
    c.put(&[0x85, 0xc0]);                                        // test eax,eax
    c.put(&[0x61]);                                              // popad (flags kept)
    c.put(&[0x0f, 0x84]); let jz = c.n; c.u32(0);                // jz hold
    c.put(&SITE_ORIG);                                           // the moved instructions
    c.put(&[0xe9]); let r1 = c.n; c.u32(0);                      // jmp back
    let hold = c.n;
    c.put(&[0xe9]); let r2 = c.n; c.u32(0);                      // jmp skip
    let rel = |from: usize, to: usize| (to as isize - (m + from + 4) as isize) as i32 as u32 as usize;
    let (b1, b2, b3) = (rel(jz, m + hold), rel(r1, at(SITE_BACK)), rel(r2, at(SITE_SKIP)));
    c.n = jz; c.u32(b1); c.n = r1; c.u32(b2); c.n = r2; c.u32(b3); c.n = hold + 5;
    for i in 0..c.n { *((m + i) as *mut u8) = c.b[i]; }
    let mut j = [0x90u8; 7];
    j[0] = 0xe9;
    let d = (m as isize - (at(SITE) + 5) as isize) as i32;
    j[1..5].copy_from_slice(&d.to_le_bytes());
    if !write(at(SITE) as *mut u8, &j, vprot, fic) { return false; }
    *dbg(14) = 1;
    true
}

pub(crate) fn sqrt(x: f32) -> f32 { if x <= 0.0 { 0.0 } else { sqrt_f(x) } }
/// acos in degrees (no libm: atan2-free polynomial, ~0.1 degree)
fn acos_deg(c: f32) -> f32 {
    let c = if c > 1.0 { 1.0 } else if c < -1.0 { -1.0 } else { c };
    let x = if c < 0.0 { -c } else { c };
    // Abramowitz-Stegun 4.4.45
    let r = sqrt(1.0 - x) * (1.5707288 + x * (-0.2121144 + x * (0.0742610 - 0.0187293 * x)));
    let a = if c < 0.0 { core::f32::consts::PI - r } else { r };
    a * 57.29578
}
