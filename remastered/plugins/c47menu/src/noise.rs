//! c47menu: noise by stance + what guards hear (feature `noise_stance`, ini [Noise] Enabled=1, default off;
//! tasks/notes/noise.md, research: tasks/notes/re-gameplay-upgrades.md on branch re-objectives).
//!
//! Engine (static RE 2026-12-02, corrected 2026-12-03): Sound.dll's dispatcher (vtable 0x0ff50a2c slot 0x20 =
//! 0x0ff344f0, per frame) gives each listener the sound events within 100 m (event kind 1) / 30 m (the rest; doubles
//! 0x0ff50a58 / 0x0ff509c8) as the message "Msg_Actor_EventNotify". The track-link object's message handler
//! (HitmanDlc 0xfdf34d0) passes it to 0xfdfd8e0 (a direct call at 0xfdf3ac8; NOT a vtable slot). So nothing is heard
//! without Sound.dll: headless tests must run with sound=True. Per record in 0xfdfd8e0: +0x0c type (1 shot, 2 gun empty, 3 pain, 4 footstep, 5 door, 6 bullet impact, 7 die,
//! 8 strangled, 9 silent shot), +0x10 distance (double, cm), +0x18 owner ref (resolved into edi before the switch;
//! the watcher's own sounds are skipped). A switch at 0xfdfd93f applies a hearing limit per type (footstep / door
//! 10 m, impact 15 m, strangle / silent shot 7 m, the rest unlimited) and then sends the script event Msg_Sound
//! (0xfdfd9f9 = deliver, 0xfdfda62 = skip to the next record).
//!
//! Here a stub replaces that switch (the 13 bytes at 0xfdfd93f are checked first) and asks `ns_decide`:
//!   - 47's footsteps: limit by stance and difficulty ([Noise] FootCrouch / FootSneak / FootWalk / FootRun =
//!     "easy,normal,pro" cm, one number = all; defaults Blood Money's: walk 2 / 3 / 4 m, run x1.5, crouch silent).
//!     Other characters' footsteps: stock.
//!   - 47's loud shots: [Noise] Shot = 2000,2500,3000 cm (Blood Money). Other characters' shots: stock.
//!   - strangling / silenced shots (anyone): limit per difficulty ([Noise] Strangle / SilentShot = easy,normal,pro cm).
//!   - every sound of 47's that is delivered to a watcher raises that watcher's suspicion (suspicion.rs `sus_heard`,
//!     feature `suspicion`): [Noise] Heard* amounts, scaled down with distance; footsteps rate-limited per watcher.
//!   - other types / emitters: the stock switch runs unchanged.
//! VERIFY IN GAME: whether 47 emits footstep records at all while sneaking / crouching (the emitter side is not
//! decoded); radii above Sound.dll's 30 m pre-filter have no effect (noise.md has the breakpoint recipe).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const SITE: usize = 0x0fdf_d93f;
const SITE_ORIG: [u8; 13] = [0x8b, 0x46, 0x0c, 0x48, 0x83, 0xf8, 0x08, 0x0f, 0x87, 0x89, 0x00, 0x00, 0x00];
const DELIVER: usize = 0x0fdf_d9f9;
const SKIP: usize = 0x0fdf_da62;
const BAD_TYPE: usize = 0x0fdf_d9d5;                   // the switch's "ja" target
const TABLE: usize = 0x0fdf_da88;                      // jmp [eax*4 + TABLE]

const T_SHOT: u32 = 1; const T_FOOT: u32 = 4; const T_DOOR: u32 = 5; const T_IMPACT: u32 = 6;
const T_STRANGLE: u32 = 8; const T_SILENT: u32 = 9;
const ST_STAND: u32 = 0x100; const ST_RUN: u32 = 0x10000; const ST_SNEAK: u32 = 0x40000;

pub(crate) static NS_ON: AtomicUsize = AtomicUsize::new(0);
/// The stub is in (NS_ON = the [Noise] rules too). With [Noise] Enabled=0 it is still installed when [Throw] Enabled=1
/// and OneInvestigator=1, for the thrown-item victim rule alone (`victim_drop`).
static NS_HOOK: AtomicUsize = AtomicUsize::new(0);
static NS_VICTIM: AtomicUsize = AtomicUsize::new(0);           // [Throw] Enabled && OneInvestigator
const T_PAIN: u32 = 3; const T_DIE: u32 = 7;
const VICTIM_S: f32 = 3.0;                                      // a thrown item's victim's screams this long after the hit
// [Noise] numbers (cm / suspicion amounts x1000), defaults = the stock-like feel described in noise.md
// 47's footsteps per difficulty (easy, normal, pro) x stance (standing, crouch, sneak, walk, run): Blood Money's
// walk 2 / 3 / 4 m, run x1.5, crouch silent (suspicion-port-plan.md step 4)
static mut FOOT: [[f32; 5]; 3] = [[0.0, 0.0, 150.0, 200.0, 300.0], [0.0, 0.0, 150.0, 300.0, 450.0], [0.0, 0.0, 150.0, 400.0, 600.0]];
static mut SHOT: [f32; 3] = [2000.0, 2500.0, 3000.0];                // 47's loud shots, per difficulty (BM 20 / 25 / 30 m)
static mut STRANGLE: [f32; 3] = [500.0, 700.0, 900.0];               // per difficulty
static mut SILENT: [f32; 3] = [500.0, 700.0, 900.0];
static mut HEARD: [f32; 10] = [0.0; 10];                             // per sound type: suspicion added at distance 0
static mut FOOT_GAP: f32 = 0.5;                                      // s between two footstep rises per watcher

/// For tests: [0] calls, [1] 47's footsteps delivered, [2] 47's footsteps dropped, [3] suspicion rises,
/// [4] last limit cm, [5] last distance cm, [6] hook installed, [7] last stance (0..4), [8] strangle/silent delivered,
/// [9] strangle/silent dropped, [10] last type, [11] thrown-item victim screams dropped
#[no_mangle]
pub static mut c47menu_noise: [u32; 12] = [0; 12];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_noise) as *mut u32).add(i) }
/// Tests / RE (rank 9, which sounds reach the guards): records seen by the stub per type. [t] = all records of type
/// t (1..9; [0] = any other type), [10 + t] = those whose emitter is 47.
#[no_mangle]
pub static mut c47menu_noise_types: [u32; 20] = [0; 20];

/// 47's stance index for the footstep table: 0 standing, 1 crouch-walk, 2 sneak, 3 walk, 4 run.
unsafe fn stance(hero: usize) -> usize {
    let st = u32at(hero + 0x3034) as u32;
    if st & ST_STAND != 0 && st & 0x7f == 0 { return 0; }
    if CROUCH_ON.load(SeqCst) != 0 { return 1; }
    if st & ST_SNEAK != 0 { return 2; }
    if st & ST_RUN != 0 { return 4; }
    3
}

/// The stub's question (game thread). 0 = drop this record, 1 = deliver it, 2 = the stock switch decides.
pub(crate) unsafe extern "stdcall" fn ns_decide(watcher: usize, rec: usize, emitter: usize) -> u32 {
    *dbg(0) += 1;
    if NS_HOOK.load(SeqCst) == 0 || !ok(rec, 0x24) { return 2; }
    let Some(nv) = &NAV else { return 2 };
    let t = u32at(rec + 0xc) as u32;
    if NS_VICTIM.load(SeqCst) != 0 && victim_drop(t, emitter, sus_now(nv)) { *dbg(11) += 1; return 0; }
    if t == T_FOOT && crate::footstep_turn::FT_ON.load(SeqCst) != 0 { foot_turn(nv, watcher, rec, emitter); }
    if NS_ON.load(SeqCst) == 0 { return 2; }
    let d = ((rec + 0x10) as *const f64).read_unaligned() as f32;
    *dbg(10) = t; *dbg(5) = d.max(0.0) as u32;
    let hero = sus_hero_ptr(nv);
    let from_hero = hero != 0 && emitter == hero && ok(hero, 0x3040);
    {
        let k = if (1..10).contains(&t) { t as usize } else { 0 };
        let ty = &mut *core::ptr::addr_of_mut!(c47menu_noise_types);
        ty[k] = ty[k].wrapping_add(1);
        if from_hero { ty[10 + k] = ty[10 + k].wrapping_add(1); }
    }
    let diff = SUS_DIFF.load(SeqCst).min(2);
    let s = if from_hero && t == T_FOOT { stance(hero) } else { 0 };
    let (verdict, lim) = verdict_for(t, d, from_hero, s, diff);
    *dbg(4) = lim as u32;
    if t == T_FOOT && from_hero { *dbg(7) = s as u32; if verdict == 1 { *dbg(1) += 1 } else { *dbg(2) += 1 } }
    if (t == T_STRANGLE || t == T_SILENT) && verdict != 2 { if verdict == 1 { *dbg(8) += 1 } else { *dbg(9) += 1 } }
    // suspicion from what the watcher hears of 47 (only sounds he will actually get)
    // (a bullet impact's owner is the shooter, so 47's impacts count too)
    if from_hero {
        let delivered = match verdict { 1 => true, 0 => false, _ => match t { T_DOOR => d <= 1000.0, T_IMPACT => d <= 1500.0, _ => true } };
        if delivered { heard(nv, watcher, t, d); }
    }
    verdict
}

/// footstep_turn.rs: 47's walk / run step within the walk / run radius of this watcher ([Noise] FootWalk / FootRun; also with
/// [Noise] Enabled=0, where the stock 10 m still decides who hears what).
unsafe fn foot_turn(nv: &Nav, watcher: usize, rec: usize, emitter: usize) {
    let hero = sus_hero_ptr(nv);
    if hero == 0 || emitter != hero || !ok(hero, 0x3040) { return; }
    let s = stance(hero);
    let d = ((rec + 0x10) as *const f64).read_unaligned() as f32;
    if s >= 3 && d <= FOOT[SUS_DIFF.load(SeqCst).min(2)][s] { crate::footstep_turn::ft_step(nv, watcher, hero); }
}

/// One investigator per thrown-item sound (tasks/notes/one-investigator.md): a character hit by a thrown item
/// (throw_any.rs TA_VICTIM) screams (pain 3 / die 7 records from Sound.dll). Stock, every guard within 20 m answers a
/// die scream with Ctrl.ApproachCrimeScene - the "one thrown knife drew ~4 guards" of F12 009. The item's own landing
/// noise (Msg_Sound 21 at the hit spot, the same frame) already sends ONE guard - the nearest idle one - to look and
/// the others glance (coin.rs sound_event), so the victim's screams are dropped for VICTIM_S after the hit.
unsafe fn victim_drop(t: u32, emitter: usize, now: f32) -> bool {
    if t != T_PAIN && t != T_DIE { return false; }
    let (v, at) = crate::throw_any::ta_victim();
    v != 0 && emitter == v && now >= at && now - at < VICTIM_S
}

/// Test export: the victim rule for a made-up record - type, emitter, game time in ms (0 = now).
/// Returns dropped | stub installed << 1 | victim rule on << 2.
#[no_mangle]
pub extern "system" fn c47menu_noise_victim_rule(t: u32, emitter: u32, now_ms: u32) -> u32 {
    unsafe {
        let now = if now_ms == 0 { match &NAV { Some(nv) => sus_now(nv), None => 0.0 } } else { now_ms as f32 / 1000.0 };
        victim_drop(t, emitter as usize, now) as u32 | (NS_HOOK.load(SeqCst) as u32) << 1 | (NS_VICTIM.load(SeqCst) as u32) << 2
    }
}

/// The rule alone: (verdict 0 drop / 1 deliver / 2 stock, the limit used in cm). `stance` 0..4, `diff` 0..2.
unsafe fn verdict_for(t: u32, d: f32, from_hero: bool, stance: usize, diff: usize) -> (u32, f32) {
    match t {
        T_FOOT if from_hero => { let lim = FOOT[diff.min(2)][stance.min(4)]; (if lim > 0.0 && d <= lim { 1 } else { 0 }, lim) }
        T_SHOT if from_hero => { let lim = SHOT[diff.min(2)]; (if d <= lim { 1 } else { 0 }, lim) }
        T_STRANGLE | T_SILENT => {
            let lim = if t == T_STRANGLE { STRANGLE[diff.min(2)] } else { SILENT[diff.min(2)] };
            (if d <= lim { 1 } else { 0 }, lim)
        }
        _ => (2, 0.0),
    }
}

/// Test export: the rule for a made-up sound - type, distance cm, from 47 (0/1), stance 0..4, difficulty 0..2.
/// Returns verdict | limit cm << 8 | NS_ON << 31.
#[no_mangle]
pub extern "system" fn c47menu_noise_rule(t: u32, d_cm: u32, from_hero: u32, stance: u32, diff: u32) -> u32 {
    unsafe {
        let (v, lim) = verdict_for(t, d_cm as f32, from_hero != 0, stance as usize, diff as usize);
        v | ((lim as u32) & 0x7f_ffff) << 8 | (NS_ON.load(SeqCst) as u32) << 31
    }
}

// alert.rs's "shots heard" (bughunt-ai.md 2): Sound.dll gives every listener within 100 m its own record of one shot, so
// counting records made one shot heard by 3 guards = 3 = Level2HeardShots (lockdown), and the count lived for the whole
// plugin run (never lowered by a load, never reset by a new mission). Now: once per shot - per game frame 47's shot code
// ran (shot.rs SHOT_HERO; without that hook, at most once per 0.5 s of game time) - in the scene int RR_StShotsHeard, which
// a new mission starts at 0 and saves.rs restores with the other scene values. Counted with Suspicion off too.
static mut SHOT_COUNTED: usize = usize::MAX;
static mut SHOT_COUNTED_T: f32 = -100.0;
unsafe fn count_shot(nv: &Nav) {
    let s = SHOT_HERO.load(SeqCst);
    let now = sus_now(nv);
    let new = if s != 0 { s != SHOT_COUNTED } else { now < SHOT_COUNTED_T || now - SHOT_COUNTED_T > 0.5 };
    if !new { return; }
    SHOT_COUNTED = s; SHOT_COUNTED_T = now;
    crate::rating::set_scene_int(nv, b"RR_StShotsHeard\0", scene_int(nv, b"RR_StShotsHeard\0") + 1);
}

unsafe fn heard(nv: &Nav, watcher: usize, t: u32, d: f32) {
    if t == T_SHOT { count_shot(nv); }                                // alert.rs: 47 was heard firing (once per shot)
    if SUS_ON.load(SeqCst) == 0 || t as usize >= 10 { return; }
    let base = HEARD[t as usize];
    if base <= 0.0 { return; }
    let df = SUS_DIFF.load(SeqCst).min(2);
    let lim = match t { T_FOOT => FOOT[df][4].max(1.0), T_SHOT => SHOT[df], T_STRANGLE => STRANGLE[df], T_SILENT => SILENT[df], T_IMPACT => 1500.0, _ => 3000.0 };
    let amt = base * (1.0 - (d / lim).min(1.0) * 0.7);              // 100 % close up, 30 % at the edge
    let gap = if t == T_FOOT { FOOT_GAP } else { 0.0 };
    if sus_heard(nv, watcher, amt, gap) { *dbg(3) += 1; }
}

/// Worker, at start: ini [Noise], then the stub over the switch (byte-checked; anything unexpected = stays off).
pub(crate) unsafe fn ns_init(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let (gpi, gps) = (export(k, b"GetPrivateProfileIntA"), export(k, b"GetPrivateProfileStringA"));
    if gpi == 0 || gps == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let victim = f(b"Throw\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) != 0 && f(b"Throw\0".as_ptr(), b"OneInvestigator\0".as_ptr(), 1, ini) != 0;
    let rules = f(b"Noise\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) != 0;
    let turn = crate::footstep_turn::ft_init(f, ini, dlc, vprot, fic);
    if !rules && !victim && !turn { return; }
    let int = |key: &[u8], def: i32| f(b"Noise\0".as_ptr(), key.as_ptr(), def, ini) as i32 as f32;
    let s: FnGetPrivateProfileStringA = core::mem::transmute(gps);
    let triple = |key: &[u8], def: [f32; 3]| -> [f32; 3] {
        let mut b = [0u8; 48];
        let n = s(b"Noise\0".as_ptr(), key.as_ptr(), b"\0".as_ptr(), b.as_mut_ptr(), 47, ini) as usize;
        let mut out = def; let mut i = 0; let mut cur = 0u32; let mut any = false;
        for &c in &b[..n] {
            if c.is_ascii_digit() { cur = cur.saturating_mul(10).saturating_add((c - b'0') as u32); any = true; }
            else if c == b',' { if any && i < 3 { out[i] = cur as f32; } i += 1; cur = 0; any = false; }
        }
        if any && i < 3 { out[i] = cur as f32; }
        if i == 0 && any { out = [cur as f32; 3]; }                  // one number: every difficulty
        out
    };
    // footsteps: "easy,normal,pro" cm per stance (one number = every difficulty); run defaults to walk x1.5
    let (cr, sn, wk) = (triple(b"FootCrouch\0", [0.0; 3]), triple(b"FootSneak\0", [150.0; 3]), triple(b"FootWalk\0", [200.0, 300.0, 400.0]));
    let rn = triple(b"FootRun\0", [wk[0] * 1.5, wk[1] * 1.5, wk[2] * 1.5]);
    for d in 0..3 { FOOT[d] = [0.0, cr[d], sn[d], wk[d], rn[d]]; }
    SHOT = triple(b"Shot\0", SHOT);
    STRANGLE = triple(b"Strangle\0", [500.0, 700.0, 900.0]);
    SILENT = triple(b"SilentShot\0", [500.0, 700.0, 900.0]);
    // suspicion amounts in thousandths (0.08 = 80); the suspicion meter fills at 1.0
    HEARD[T_SHOT as usize] = int(b"HeardShot\0", 1000) / 1000.0;
    HEARD[T_FOOT as usize] = int(b"HeardFootstep\0", 80) / 1000.0;
    HEARD[T_DOOR as usize] = int(b"HeardDoor\0", 0) / 1000.0;
    HEARD[T_IMPACT as usize] = int(b"HeardImpact\0", 300) / 1000.0;
    HEARD[T_STRANGLE as usize] = int(b"HeardStrangle\0", 600) / 1000.0;
    HEARD[T_SILENT as usize] = int(b"HeardSilentShot\0", 500) / 1000.0;
    FOOT_GAP = int(b"FootstepGapMs\0", 500) / 1000.0;
    if SUS_ON.load(SeqCst) == 0 { SUS_DIFF.store(f(b"Menu\0".as_ptr(), b"Difficulty\0".as_ptr(), 1, ini).min(2) as usize, SeqCst); }

    let at = |va: usize| rb(va, PREF_BASE, dlc);
    if !same(at(SITE) as *const u8, &SITE_ORIG) { return; }
    let tab = (at(SITE) + 13) as *const u8;                          // the jmp [eax*4+TABLE] right after
    if !same(tab, &[0xff, 0x24, 0x85]) || (tab.add(3) as *const u32).read_unaligned() as usize != at(TABLE) { return; }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return; }
    let m = mem as usize;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x60]);                                    // pushad
    c.put(&[0x57]);                                    // push edi            (emitter object)
    c.put(&[0x56]);                                    // push esi            (record)
    c.put(&[0xff, 0x74, 0x24, 0x38]);                  // push [esp+0x38]     (watcher = this, [esp+0x10] at the site)
    c.put(&[0xb8]); c.u32(ns_decide as usize);         // mov eax, ns_decide
    c.put(&[0xff, 0xd0]);                              // call eax            (stdcall: pops 3)
    c.put(&[0x89, 0x44, 0x24, 0x1c]);                  // mov [esp+0x1c], eax (popad restores it as eax)
    c.put(&[0x61]);                                    // popad
    c.put(&[0x85, 0xc0]);                              // test eax, eax
    c.put(&[0x0f, 0x84]); let j_skip = c.n; c.u32(0);  // jz SKIP
    c.put(&[0x83, 0xf8, 0x01]);                        // cmp eax, 1
    c.put(&[0x0f, 0x84]); let j_del = c.n; c.u32(0);   // jz DELIVER
    c.put(&[0x8b, 0x46, 0x0c, 0x48, 0x83, 0xf8, 0x08]); // stock: mov eax,[esi+0xc] ; dec eax ; cmp eax,8
    c.put(&[0x0f, 0x87]); let j_bad = c.n; c.u32(0);   // ja BAD_TYPE
    c.put(&[0xff, 0x24, 0x85]); c.u32(at(TABLE));      // jmp [eax*4+TABLE]
    let rel = |from: usize, to: usize| (to as isize - (m + from + 4) as isize) as i32 as u32 as usize;
    let end = c.n;
    let (a, b, d) = (rel(j_skip, at(SKIP)), rel(j_del, at(DELIVER)), rel(j_bad, at(BAD_TYPE)));
    c.n = j_skip; c.u32(a); c.n = j_del; c.u32(b); c.n = j_bad; c.u32(d); c.n = end;
    for i in 0..c.n { *((m + i) as *mut u8) = c.b[i]; }
    let mut j = [0x90u8; 13];
    j[0] = 0xe9;
    let rel5 = (m as isize - (at(SITE) + 5) as isize) as i32;
    j[1..5].copy_from_slice(&rel5.to_le_bytes());
    if !write(at(SITE) as *mut u8, &j, vprot, fic) { return; }
    *dbg(6) = 1;
    NS_VICTIM.store(victim as usize, SeqCst);
    NS_HOOK.store(1, SeqCst);
    if rules { NS_ON.store(1, SeqCst); }
}
