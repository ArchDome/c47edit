//! c47menu: suspicion meter (tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md sections 1-7; switch `suspicion`).
//! Stock: a guard "sees" 47 in one frame - the track-link update 0fdfcf00 sends the script ObjectVisible the frame 47
//! enters its cone (or comes within 2 m) and Guard.sdl's ValidateAttack reacts at once (tasks/FIXES.md, Suspicion
//! meter: engine findings). Here every watcher keeps its own suspicion s in 0..1: the ObjectVisible send for 47
//! (0fdfd58d) is HELD while s < 1 and 47 gives that watcher grounds - the record's sent flag stays 0, so the loop
//! comes back next frame: one rise sample per frame 47 is in that watcher's sight. At s = 1 the stock event goes
//! through and the stock reactions run (warn / escort in trespass zones, attack when armed...). Without grounds
//! (rate 0: walking in public) the event passes at once, as stock (bHitmanVisible, LookAt, the benign scripts).
//! Rise per second = base x distance x view x stance x action x zone x disguise x difficulty (spec 2), decay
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
const BASE: f32 = 0.5;
const DECAY: f32 = 0.15;
const DECAY_AFTER: f32 = 1.5;
const FULL_HOLD: f32 = 10.0;                           // a full meter stays this long after the last sight

pub(crate) static SUS_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static SUS_DIFF: AtomicUsize = AtomicUsize::new(1);   // 0 Easy, 1 Normal, 2 Professional
pub(crate) static SUS_METER: AtomicUsize = AtomicUsize::new(1);  // meter drawn (hidden on Professional regardless)

#[derive(Clone, Copy)]
pub(crate) struct Watch { pub(crate) tlo: usize, pub(crate) s: f32, pub(crate) last_rise: f32, pub(crate) last_seen: f32,
                          pub(crate) last_sample: f32, pub(crate) reason: u8, pub(crate) full: bool, pub(crate) pos: [f32; 3] }
const EMPTY: Watch = Watch { tlo: 0, s: 0.0, last_rise: 0.0, last_seen: 0.0, last_sample: 0.0, reason: 0, full: false, pos: [0.0; 3] };
pub(crate) static mut WATCH: [Watch; N] = [EMPTY; N];
static mut SUS_HERO: usize = 0;
static mut SUS_LAST_POS: [f32; 3] = [0.0; 3];
static mut SUS_LAST_POS_T: f32 = -1.0;
static mut SUS_SPEED: f32 = 0.0;
static mut LAST_DECAY: f32 = -1.0;

// reasons (the icon): the biggest factor of the top watcher
pub(crate) const R_NONE: u8 = 0;
pub(crate) const R_ZONE: u8 = 1;
pub(crate) const R_WEAPON: u8 = 2;
pub(crate) const R_BODY: u8 = 3;
pub(crate) const R_ACTION: u8 = 4;
pub(crate) const R_DISGUISE: u8 = 5;

/// For tests: [0] calls, [1] held, [2] passed (no grounds), [3] passed (full), [4] top s x1000, [5] top watcher tlo,
/// [6] reason, [7] last rate x1000, [8] last distance cm, [9] last angle deg, [10] zone (0 public 1 trespass 2 hostile),
/// [11] watchers in the table, [12] last disguise factor x100, [13] last action factor x100, [14] hook installed
#[no_mangle]
pub static mut c47menu_sus: [u32; 16] = [0; 16];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_sus) as *mut u32).add(i) }

unsafe fn game_time(nv: &Nav) -> f32 {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37d0) { return 0.0; }
    ((si + 0x37c5) as *const f64).read_unaligned() as f32
}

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
unsafe fn same_str(a: usize, b: usize) -> bool {
    if a == 0 || b == 0 { return false; }
    for i in 0..64 {
        let (x, y) = (*((a + i) as *const u8), *((b + i) as *const u8));
        if x != y { return false; }
        if x == 0 { return true; }
    }
    true
}

unsafe fn sus_hero(nv: &Nav) -> usize {
    let vt = rl(nv, VT_PLAYER);
    if SUS_HERO != 0 && ok(SUS_HERO, 0x3040) && u32at(SUS_HERO) == vt { return SUS_HERO; }
    SUS_HERO = hero(nv);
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

/// The rise rate (per second) this watcher gives 47 now, with the biggest factor's reason.
unsafe fn rate(nv: &Nav, tlo: usize, rec: usize, hero: usize, now: f32) -> (f32, u8) {
    let ch = u32at(tlo + 0x44);
    if !ok(ch, 0x14) { return (0.0, R_NONE); }
    let wp = [f32at(ch + 8), f32at(ch + 12), f32at(ch + 16)];
    let hp = [f32at(hero + 0x8e8), f32at(hero + 0x8ec), f32at(hero + 0x8f0)];
    let (dx, dy, dz) = (hp[0] - wp[0], hp[1] - wp[1], hp[2] - wp[2]);
    let dist = sqrt(dx * dx + dy * dy + dz * dz);
    *dbg(8) = dist as u32;
    // distance: 1 at <= 5 m, linear to 0 at 30 m
    let fd = if dist <= 500.0 { 1.0 } else if dist >= 3000.0 { 0.0 } else { 1.0 - (dist - 500.0) / 2500.0 };
    // view: the angle off the watcher's view direction, as 0fdfcf00 gets it: the local forward tlo[1] (3 floats)
    // turned into world space by tlo vfunc 0x1a0(&dir)
    let vd = u32at(tlo + 4);
    let mut fv = 1.0;
    if ok(vd, 12) && dist > 200.0 {
        let mut dir = [f32at(vd), f32at(vd + 4), f32at(vd + 8)];
        let tw: unsafe extern "thiscall" fn(usize, *mut [f32; 3]) = core::mem::transmute(u32at(u32at(tlo) + 0x1a0));
        tw(tlo, &mut dir);
        let (vx, vz) = (dir[0], dir[2]);
        let (l1, l2) = (sqrt(vx * vx + vz * vz), sqrt(dx * dx + dz * dz));
        if l1 > 0.01 && l2 > 0.01 {
            let c = (vx * dx + vz * dz) / (l1 * l2);
            let deg = acos_deg(c);
            *dbg(9) = deg as u32;
            fv = if deg <= 30.0 { 1.0 } else if deg <= 60.0 { 0.3 } else { 0.0 };
        }
    }
    // stance: crouch (crouch.rs) 0.5
    // stance: crouch 0.5; the sneak walk (hero+0x3034 bit 0x40000) 0.7
    let sneak = ok(hero, 0x3040) && u32at(hero + 0x3034) & 0x40000 != 0;
    let fs = if CROUCH_ON.load(SeqCst) != 0 { 0.5 } else if sneak { 0.7 } else { 1.0 };
    // action: from the record's flags and 47's speed
    if SUS_LAST_POS_T >= 0.0 && now > SUS_LAST_POS_T + 0.05 {
        let (ax, az) = (hp[0] - SUS_LAST_POS[0], hp[2] - SUS_LAST_POS[2]);
        SUS_SPEED = sqrt(ax * ax + az * az) / (now - SUS_LAST_POS_T);
        SUS_LAST_POS = hp; SUS_LAST_POS_T = now;
    } else if SUS_LAST_POS_T < 0.0 || now < SUS_LAST_POS_T { SUS_LAST_POS = hp; SUS_LAST_POS_T = now; }
    let armed = *((rec + 9) as *const u8) != 0;
    let dragging = *((rec + 7) as *const u8) != 0;
    let running = SUS_SPEED > 350.0;
    let (fa, act_reason) = if dragging { (3.0, R_BODY) } else if armed { (2.5, R_WEAPON) } else if running { (1.5, R_ACTION) }
                           else if SUS_SPEED < 30.0 { (0.6, R_NONE) } else { (1.0, R_NONE) };
    *dbg(13) = (fa * 100.0) as u32;
    // zone: scene ints (C1_4's NoGo boxes set HitmanNotAllowedHere; RR_HostileZone marks hostile areas)
    let zone = if scene_int(nv, b"RR_HostileZone\0") != 0 { 2 } else if scene_int(nv, b"HitmanNotAllowedHere\0") != 0 { 1 } else { 0 };
    *dbg(10) = zone;
    let fz = match zone { 2 => 2.0, 1 => 1.0, _ => if act_reason != R_NONE { 1.0 } else { 0.0 } };
    // disguise: his own suit 1.0; a disguise 0.25; the watcher's own outfit (peers) 1.0
    let hd = suit(nv, hero); let wd = suit(nv, ch);
    let own = hd == 0 || same_str(hd, b"Hero\0".as_ptr() as usize) || same_str(hd, b"Hitman\0".as_ptr() as usize);
    let fg = if own { 1.0 } else if same_str(hd, wd) { 1.0 } else { 0.25 };
    *dbg(12) = (fg * 100.0) as u32;
    let fdiff = match SUS_DIFF.load(SeqCst) { 0 => 0.6, 2 => 1.4, _ => 1.0 };
    let r = BASE * fd * fv * fs * fa * fz * fg * fdiff;
    // reason: the biggest contributor
    let reason = if act_reason != R_NONE { act_reason } else if zone > 0 && !own && same_str(hd, wd) { R_DISGUISE }
                 else if zone > 0 { R_ZONE } else { R_NONE };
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
    let i = slot(tlo, now);
    let w = &mut (*core::ptr::addr_of_mut!(WATCH))[i];
    // (a watcher's records aren't visited every frame: gaps up to 0.35 s count, longer ones = he lost sight)
    let gap = (now - w.last_sample).max(0.0);
    let dt = gap.min(0.35);
    if gap > 0.35 && gap < 3.0 && w.s > 0.0 { *dbg(15) += ((gap - 0.35) * 1000.0) as u32; }   // tests: time the cap dropped
    w.last_sample = now; w.last_seen = now;
    let ch = u32at(tlo + 0x44);
    if ok(ch, 0x14) { w.pos = [f32at(ch + 8), f32at(ch + 12), f32at(ch + 16)]; }
    if w.full { *dbg(3) += 1; return 1; }
    let (r, reason) = rate(nv, tlo, rec, hero, now);
    *dbg(7) = (r * 1000.0) as u32;
    if r <= 0.0 && w.s <= 0.0 { *dbg(2) += 1; return 1; }       // no grounds: stock
    if r > 0.0 { w.s += r * dt; w.last_rise = now; w.reason = reason; }
    if w.s >= 1.0 { w.s = 1.0; w.full = true; *dbg(3) += 1; return 1; }
    *((rec + 5) as *mut u8) = 0;                                  // held: the loop retries next frame
    *dbg(1) += 1;
    0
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
        if ok(x.tlo, 0x780) && u32at(x.tlo + 0x76e) == 1 { *x = EMPTY; continue; }
        n += 1;
        if x.full {
            if now - x.last_seen > FULL_HOLD { x.full = false; x.last_rise = now; }
        } else if now - x.last_rise > DECAY_AFTER {
            x.s = (x.s - DECAY * step).max(0.0);
            if x.s <= 0.0 && now - x.last_seen > 30.0 { *x = EMPTY; n -= 1; continue; }
        }
        if x.s > top { top = x.s; top_i = i; }
    }
    *dbg(4) = (top * 1000.0) as u32; *dbg(11) = n;
    if top_i < N { *dbg(5) = w[top_i].tlo as u32; *dbg(6) = w[top_i].reason as u32; } else { *dbg(5) = 0; *dbg(6) = 0; }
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
