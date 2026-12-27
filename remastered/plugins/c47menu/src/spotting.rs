//! c47menu: spotting - a warning before "attack on sight", one distance curve, and two kinds of stealth cover
//! (c47menu.ini [Spotting]; needs [Menu] Suspicion=1; tasks/notes/detection-warning.md).
//! - Warning (owner 2026-12-17: "I should get some warning as I'm being detected ... not just have it be instant"):
//!   the cases that used to make a guard react in the frame he saw 47 - a gun out (suspicion.rs: INSTANT within
//!   [Detection] WeaponCm, then nothing at all further out, so Guard.sdl's ValidateAttack fired at once), a body
//!   dragged or lying beside him (INSTANT), and a hostile outfit (the jungle suit in C4: C4_1 via rr_jungle_hostile.py,
//!   C4_2 / C4_3 stock; the meter had no grounds, so the stock event went through at once) - now fill that guard's
//!   meter along the curve below first; the stock event (and the attack) only goes through when it is full. Closer
//!   than InstantCm it stays instant. Enabled=0 = the old gates.
//! - The curve: seconds to fill at 2 / 5 / 10 / 20 / 30 m (walking, in the middle of his view, Normal), linear in
//!   between, the last stretch carried on past 30 m. Running / crouched / sneak walk / standing still / the edge of
//!   his view scale the RATE (percent keys). Difficulty and alert levels multiply as for every other rise.
//! - Blending in (C5_1, owner: "as you're disguised as a patient you can reduce your suspicion detection speed by
//!   standing next to another patient"): 47 in a patient's clothes (PatientSuits: the C5_1 madmen's names, which are
//!   the outfit names 47 takes) is watched by the orderlies and police (PatientStaff name prefixes; PatientWatched=1:
//!   they examine him the way a guard in 47's outfit does - the disguise examination of suspicion.rs, a full meter =
//!   recognised (rr_recognize.py) - stock let any patient walk past). Within
//!   BlendCm of another living patient who isn't running, every rise is x BlendPercent; "BLENDING IN" is shown.
//! - Jungle camo (C4, owner: "standing right up against a tree and staying perfectly still or crouching in some leaves
//!   you should be very well hidden. But only if you aren't making much movement"): in a CamoSuits outfit, standing
//!   still within CamoTreeCm of a tree (CamoTrees name prefixes, CamoSkip excluded: the tree tops) gives x CamoStill;
//!   crouched (Ctrl) or in the sneak walk (Space) within CamoLeafCm of undergrowth (CamoLeaves) x CamoCrouch. It fades in over CamoFadeMs of keeping
//!   slower than CamoSpeed cm/s and is gone at once when he moves faster, or fires. "HIDDEN" shows from half way.
//!   The trees are found once per level: every object whose name starts with a CamoTrees / CamoLeaves prefix, its
//!   world position by vfunc 0x190(&matrix, &pos) (as elevator.rs geom_world). C4_1 has ~6.7k tree and ~5.4k
//!   undergrowth objects (scan of the level, 2026-12-17: SmallTree, BigTree, TreeBig, Tree, ThinTree ...; Leaves,
//!   Fern ...); their origins sit at the foot of the trunk / on the ground (world y 0..200).
//! - Jungle sight (playtest 041, owner: "jungle detection ranges too long"; tasks/notes/sw-jungle.md): in the
//!   JungleLevels (level-code prefixes, default C4_1) a soldier only fills his meter within JungleFarCm (2000) and
//!   the whole curve is squeezed into that distance (the 30 m point lands on JungleFarCm). Farther out the engine
//!   still "sees" 47 (Guard.sdl SetVisRange 30 m relaxed / 35-50 m alert, the jungle's fog and trees don't count)
//!   but the record is held with no rise, so no attack from there. C4_1's ZENVIRONMENT fog ends at 18.75 m at most
//!   (bonus-jungle.md): the player can't see a guard farther out either. JungleFarCm=0 = off (the 30 m curve).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

#[derive(Clone, Copy)]
pub(crate) struct Sp {
    pub(crate) on: bool, pub(crate) instant_cm: f32, pub(crate) secs: [f32; 5],
    pub(crate) run: f32, pub(crate) crouch: f32, pub(crate) sneak: f32, pub(crate) still: f32, pub(crate) periph: f32,
    pub(crate) armed: f32, pub(crate) body: f32, pub(crate) suit: f32,
    pub(crate) patient_watch: bool, pub(crate) blend_cm: f32, pub(crate) blend: f32,
    pub(crate) camo_still: f32, pub(crate) camo_crouch: f32, pub(crate) camo_tree_cm: f32, pub(crate) camo_leaf_cm: f32,
    pub(crate) camo_fade: f32, pub(crate) camo_speed: f32,
    pub(crate) jungle_far_cm: f32,
}
/// the distances of the curve's points (cm)
pub(crate) const SP_DIST: [f32; 5] = [200.0, 500.0, 1000.0, 2000.0, 3000.0];
pub(crate) static mut SP: Sp = Sp {
    on: true, instant_cm: 150.0, secs: [0.3, 0.9, 1.8, 3.5, 6.0],
    run: 1.7, crouch: 0.5, sneak: 0.7, still: 0.8, periph: 0.35, armed: 1.5, body: 2.5, suit: 1.0,
    patient_watch: true, blend_cm: 200.0, blend: 0.3,
    camo_still: 0.15, camo_crouch: 0.25, camo_tree_cm: 120.0, camo_leaf_cm: 150.0, camo_fade: 1.0, camo_speed: 40.0,
    jungle_far_cm: 2000.0,
};
pub(crate) fn sp() -> Sp { unsafe { *core::ptr::addr_of!(SP) } }
static mut L_HOSTILE: [u8; 64] = [0; 64];
static mut L_SPARE: [u8; 128] = [0; 128];
static mut L_PATIENT: [u8; 128] = [0; 128];
static mut L_STAFF: [u8; 96] = [0; 96];
static mut L_CAMO: [u8; 64] = [0; 64];
static mut L_TREES: [u8; 160] = [0; 160];
static mut L_LEAVES: [u8; 160] = [0; 160];
static mut L_SKIP: [u8; 64] = [0; 64];
static mut L_JUNGLE: [u8; 64] = [0; 64];
static mut L_LEVEL: [u8; 24] = [0; 24];   // [Spotting] Level: the level code when no level scene was pushed (a headless test's level copy)

/// For tests: [0] Enabled, [1] blend active, [2] camo factor x1000 (1000 = none), [3] near a tree, [4] in leaves,
/// [5] trees found, [6] undergrowth found, [7] 47's speed cm/s, [8] patients near, [9] spot rate x1000,
/// [10] spot reason, [11] curve seconds x1000 ([9]-[11]: the top watcher's last, suspicion.rs export_top), [12] 47 in a patient outfit, [13] 47 in a camo outfit,
/// [14] HUD hint frames, [15] hostile-suit sights, [16] jungle sight on (a JungleLevels level), [17] sights held past
/// JungleFarCm (no rise), [18] the level code seen (4 bytes, e.g. "C4_1")
#[no_mangle]
pub static mut c47menu_spot: [u32; 20] = [0; 20];
pub(crate) unsafe fn spdbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_spot) as *mut u32).add(i) }

/// Startup: [Spotting] (read whatever [Detection] says; the defaults are the first pass in the note).
pub(crate) unsafe fn sp_init(k: *const u8) {
    let gpi = export(k, b"GetPrivateProfileIntA");
    let gps = export(k, b"GetPrivateProfileStringA");
    if gpi == 0 || gps == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let get = |key: &[u8], def: i32| f(b"Spotting\0".as_ptr(), key.as_ptr(), def, ini) as i32;
    let t = &mut *core::ptr::addr_of_mut!(SP);
    let pc = |key: &[u8], def: f32| get(key, (def * 100.0 + 0.5) as i32).max(0) as f32 / 100.0;
    let ms = |key: &[u8], def: f32| get(key, (def * 1000.0 + 0.5) as i32).max(0) as f32 / 1000.0;
    t.on = get(b"Enabled\0", 1) != 0;
    t.instant_cm = get(b"InstantCm\0", t.instant_cm as i32).max(0) as f32;
    let keys: [&[u8]; 5] = [b"Ms2m\0", b"Ms5m\0", b"Ms10m\0", b"Ms20m\0", b"Ms30m\0"];
    for i in 0..5 { t.secs[i] = ms(keys[i], t.secs[i]).max(0.01); }
    for i in 1..5 { if t.secs[i] < t.secs[i - 1] { t.secs[i] = t.secs[i - 1]; } }    // never faster further out
    t.run = pc(b"RunPercent\0", t.run);
    t.crouch = pc(b"CrouchPercent\0", t.crouch);
    t.sneak = pc(b"SneakPercent\0", t.sneak);
    t.still = pc(b"StillPercent\0", t.still);
    t.periph = pc(b"PeripheryPercent\0", t.periph);
    t.armed = pc(b"ArmedPercent\0", t.armed);
    t.body = pc(b"BodyPercent\0", t.body);
    t.suit = pc(b"SuitPercent\0", t.suit);
    t.patient_watch = get(b"PatientWatched\0", 1) != 0;
    t.blend_cm = get(b"BlendCm\0", t.blend_cm as i32).max(0) as f32;
    t.blend = pc(b"BlendPercent\0", t.blend);
    t.camo_still = pc(b"CamoStill\0", t.camo_still);
    t.camo_crouch = pc(b"CamoCrouch\0", t.camo_crouch);
    t.camo_tree_cm = get(b"CamoTreeCm\0", t.camo_tree_cm as i32).max(0) as f32;
    t.camo_leaf_cm = get(b"CamoLeafCm\0", t.camo_leaf_cm as i32).max(0) as f32;
    t.camo_fade = ms(b"CamoFadeMs\0", t.camo_fade).max(0.01);
    t.camo_speed = get(b"CamoSpeed\0", t.camo_speed as i32).max(0) as f32;
    t.jungle_far_cm = get(b"JungleFarCm\0", t.jungle_far_cm as i32).max(0) as f32;
    let g: FnGetPrivateProfileStringA = core::mem::transmute(gps);
    let s = |key: &[u8], def: &[u8], buf: *mut u8, n: u32| { g(b"Spotting\0".as_ptr(), key.as_ptr(), def.as_ptr(), buf, n, ini); };
    s(b"HostileSuits\0", b"Jungle\0", core::ptr::addr_of_mut!(L_HOSTILE) as *mut u8, 64);
    s(b"SpareWatchers\0", b"Tribe,Indian,Jaguar,Pig\0", core::ptr::addr_of_mut!(L_SPARE) as *mut u8, 128);
    s(b"PatientSuits\0", b"Madman,Madchild,MadRun,CIA_Agent_Madman\0", core::ptr::addr_of_mut!(L_PATIENT) as *mut u8, 128);
    s(b"PatientStaff\0", b"SP_,Police SWAT\0", core::ptr::addr_of_mut!(L_STAFF) as *mut u8, 96);
    s(b"CamoSuits\0", b"Jungle\0", core::ptr::addr_of_mut!(L_CAMO) as *mut u8, 64);
    s(b"CamoTrees\0", b"BigTree,TreeBig,Tree,ThinTree,SmallTree,FallenTree,TreeCluster\0", core::ptr::addr_of_mut!(L_TREES) as *mut u8, 160);
    s(b"CamoLeaves\0", b"Leaves,Fern,Plant,ParaPlant,ParaSiteBush,Bush\0", core::ptr::addr_of_mut!(L_LEAVES) as *mut u8, 160);
    s(b"CamoSkip\0", b"TreeTop,Tree_Top,TreeTops\0", core::ptr::addr_of_mut!(L_SKIP) as *mut u8, 64);
    s(b"JungleLevels\0", b"C4_1\0", core::ptr::addr_of_mut!(L_JUNGLE) as *mut u8, 64);
    s(b"Level\0", b"\0", core::ptr::addr_of_mut!(L_LEVEL) as *mut u8, 24);
    *spdbg(0) = t.on as u32;
}

/// `s` (a C string) starts with one of the comma-separated prefixes in `list` (case ignored; spaces around kept out).
unsafe fn in_list(list: &[u8], s: usize) -> bool {
    if s == 0 || !ok(s, 1) { return false; }
    let mut i = 0usize;
    while i < list.len() && list[i] != 0 {
        while i < list.len() && list[i] == b' ' { i += 1; }
        let st = i;
        while i < list.len() && list[i] != 0 && list[i] != b',' { i += 1; }
        let mut en = i;
        while en > st && list[en - 1] == b' ' { en -= 1; }
        if en > st {
            let mut hit = true;
            for j in 0..(en - st) {
                let c = *((s + j) as *const u8);
                if c == 0 || c.to_ascii_lowercase() != list[st + j].to_ascii_lowercase() { hit = false; break; }
            }
            if hit { return true; }
        }
        if i < list.len() && list[i] == b',' { i += 1; }
    }
    false
}
pub(crate) unsafe fn sp_hostile_suit(hd: usize) -> bool { in_list(&*core::ptr::addr_of!(L_HOSTILE), hd) }
pub(crate) unsafe fn sp_spare(wname: usize) -> bool { in_list(&*core::ptr::addr_of!(L_SPARE), wname) }
pub(crate) unsafe fn sp_patient(name: usize) -> bool { in_list(&*core::ptr::addr_of!(L_PATIENT), name) }
pub(crate) unsafe fn sp_staff(name: usize) -> bool { in_list(&*core::ptr::addr_of!(L_STAFF), name) }

/// Seconds to fill at `dist` cm (walking, view centre, Normal); 0 = at once (closer than InstantCm).
pub(crate) fn sp_secs(dist: f32) -> f32 {
    let t = sp();
    if dist <= t.instant_cm { return 0.0; }
    if dist <= SP_DIST[0] { return t.secs[0]; }
    for i in 1..5 {
        if dist <= SP_DIST[i] {
            let k = (dist - SP_DIST[i - 1]) / (SP_DIST[i] - SP_DIST[i - 1]);
            return t.secs[i - 1] + k * (t.secs[i] - t.secs[i - 1]);
        }
    }
    let slope = (t.secs[4] - t.secs[3]) / (SP_DIST[4] - SP_DIST[3]);
    (t.secs[4] + slope * (dist - SP_DIST[4])).min(120.0)
}

/// The seconds to fill at `dist` cm where 47 is now: the curve, or in a JungleLevels level the curve squeezed into
/// JungleFarCm; < 0 = beyond the jungle's sight (no rise: suspicion.rs holds the record).
pub(crate) unsafe fn sp_secs_here(dist: f32) -> f32 {
    let t = sp();
    if !JUNGLE_ON || t.jungle_far_cm <= 0.0 { return sp_secs(dist); }
    if dist > t.jungle_far_cm { *spdbg(17) += 1; return -1.0; }
    if dist <= t.instant_cm { return 0.0; }
    sp_secs(dist * (SP_DIST[4] / t.jungle_far_cm))
}

// ---- per-frame state (game thread: sus_draw -> sp_tick) ----
static mut HERO_P: usize = 0;
static mut LAST_P: [f32; 3] = [0.0; 3];
static mut LAST_T: f32 = -1.0;
static mut SPEED: f32 = 0.0;
static mut STILL_SINCE: f32 = -1.0;
static mut SHOTS: usize = 0;
static mut CHECK_T: f32 = -1.0;
static mut IN_CAMO: bool = false;       // 47 wears a camo outfit (checked every 0.2 s)
static mut IN_PATIENT: bool = false;
static mut NEAR_TREE: bool = false;
static mut IN_LEAVES: bool = false;
static mut BLEND_ON: bool = false;
static mut BLEND_SENT: bool = false;          // Q57: last value written to scene int RR_Blend (again every 1 s: a level load clears it)
static mut BLEND_AT: f32 = -100.0;
static mut CAMO_F: f32 = 1.0;
static mut JUNGLE_ON: bool = false;      // this level is one of JungleLevels (checked every 0.2 s: the scene can change)
const NT: usize = 8192;
static mut TREES: [[f32; 3]; NT] = [[0.0; 3]; NT];
static mut LEAVES: [[f32; 3]; NT] = [[0.0; 3]; NT];
static mut N_TREES: usize = 0;
static mut N_LEAVES: usize = 0;
static mut SCAN_HERO: usize = 0;       // the 47 the foliage table was made for (a new level = a new 47)
const NP: usize = 48;
static mut PAT: [(usize, [f32; 3], f32); NP] = [(0, [0.0; 3], -1.0); NP];   // patients' last spot (speed: not running)

unsafe fn scan_foliage(nv: &Nav) {
    N_TREES = 0; N_LEAVES = 0;
    let (lt, ll, ls) = (&*core::ptr::addr_of!(L_TREES), &*core::ptr::addr_of!(L_LEAVES), &*core::ptr::addr_of!(L_SKIP));
    let mut m = [0f32; 16]; let mut q = [0f32; 4];
    for_objects(nv, &mut |o| {
        let nm = u32at(o + 0x34);
        if !ok(nm, 2) { return; }
        let c0 = *(nm as *const u8);
        if !(c0.is_ascii_alphabetic()) { return; }
        let tree = in_list(lt, nm) && !in_list(ls, nm);
        let leaf = !tree && in_list(ll, nm);
        if !tree && !leaf { return; }
        if !ok(u32at(o), 0x194) { return; }
        let f: unsafe extern "thiscall" fn(usize, *mut f32, *mut f32) = core::mem::transmute(u32at(u32at(o) + 0x190));
        q = [0.0; 4];
        f(o, m.as_mut_ptr(), q.as_mut_ptr());
        if q.iter().take(3).any(|v| !v.is_finite() || v.abs() > 1.0e6) { return; }
        if tree && N_TREES < NT { (*core::ptr::addr_of_mut!(TREES))[N_TREES] = [q[0], q[1], q[2]]; N_TREES += 1; }
        if leaf && N_LEAVES < NT { (*core::ptr::addr_of_mut!(LEAVES))[N_LEAVES] = [q[0], q[1], q[2]]; N_LEAVES += 1; }
    });
    *spdbg(5) = N_TREES as u32; *spdbg(6) = N_LEAVES as u32;
}

unsafe fn near_any(tab: &[[f32; 3]], n: usize, hp: [f32; 3], r: f32) -> bool {
    if r <= 0.0 { return false; }
    for p in &tab[..n] {
        let (dx, dz, dy) = (p[0] - hp[0], p[2] - hp[2], p[1] - hp[1]);
        if dx * dx + dz * dz <= r * r && dy > -400.0 && dy < 400.0 { return true; }
    }
    false
}

/// Every frame (sus_draw, before anything is drawn): 47's speed, stillness, the outfit checks, camo and blending.
pub(crate) unsafe fn sp_tick(nv: &Nav, now: f32) {
    let t = sp();
    let hero = sus_hero_ptr(nv);
    if hero == 0 || !ok(hero, 0x3040) { BLEND_ON = false; CAMO_F = 1.0; return; }
    let hp = [f32at(hero + 0x8e8), f32at(hero + 0x8ec), f32at(hero + 0x8f0)];
    if hero != HERO_P || LAST_T < 0.0 || now < LAST_T { HERO_P = hero; LAST_P = hp; LAST_T = now; STILL_SINCE = now; SPEED = 0.0; }
    else if now - LAST_T >= 0.1 {
        let (dx, dz) = (hp[0] - LAST_P[0], hp[2] - LAST_P[2]);
        SPEED = sqrt(dx * dx + dz * dz) / (now - LAST_T);
        if SPEED > 2000.0 { SPEED = 0.0; STILL_SINCE = now; }           // a teleport (a load, a test): start again
        LAST_P = hp; LAST_T = now;
        if SPEED > t.camo_speed { STILL_SINCE = now; }
    }
    let shots = SHOT_HERO.load(SeqCst);
    if shots != SHOTS { SHOTS = shots; STILL_SINCE = now; }             // fired: seen at once
    *spdbg(7) = SPEED as u32;
    if CHECK_T < 0.0 || now < CHECK_T || now - CHECK_T >= 0.2 {
        CHECK_T = now;
        let hd = suit(nv, hero);
        IN_CAMO = in_list(&*core::ptr::addr_of!(L_CAMO), hd);
        IN_PATIENT = sp_patient(hd);
        *spdbg(12) = IN_PATIENT as u32; *spdbg(13) = IN_CAMO as u32;
        // the level code from the last pushed level scene ("c4_colombianrainforest\c4_1" -> "C4_1")
        // (a headless test loads the level zip without pushing its scene: [Spotting] Level names it, as [Hunt] Level does)
        JUNGLE_ON = false;
        let l = crate::playtest::level_from_scene().unwrap_or(*core::ptr::addr_of!(L_LEVEL));
        if l[0] != 0 {
            JUNGLE_ON = in_list(&*core::ptr::addr_of!(L_JUNGLE), l.as_ptr() as usize);
            *spdbg(18) = u32::from_le_bytes([l[0], l[1], l[2], l[3]]);
        }
        *spdbg(16) = JUNGLE_ON as u32;
        if IN_CAMO && SCAN_HERO != hero { SCAN_HERO = hero; scan_foliage(nv); }
        // low: c47menu's crouch (Ctrl; needs its clips in the level) or the stock sneak walk (Space, hero+0x3034 bit 0x40000)
        let crouch = CROUCH_ON.load(SeqCst) != 0 || u32at(hero + 0x3034) & 0x40000 != 0;
        NEAR_TREE = IN_CAMO && near_any(&*core::ptr::addr_of!(TREES), N_TREES, hp, t.camo_tree_cm);
        IN_LEAVES = IN_CAMO && crouch && near_any(&*core::ptr::addr_of!(LEAVES), N_LEAVES, hp, t.camo_leaf_cm);
        *spdbg(3) = NEAR_TREE as u32; *spdbg(4) = IN_LEAVES as u32;
        // blending in: another living patient within BlendCm who isn't running (a running one is fleeing / alarmed)
        let mut near = 0u32;
        if IN_PATIENT && t.blend_cm > 0.0 {
            for &c in chars_list(nv) {
                if c == hero || *((c + 0x76e) as *const u8) != 0 { continue; }
                let nm = group_name(c);
                if !sp_patient(nm) { continue; }
                let p = match crate::sedative::world_spot(c) { Some(p) => p, None => continue };   // (his group's +8 is parent-space)
                // its speed since the last look (a small table by track-link object)
                let tab = &mut *core::ptr::addr_of_mut!(PAT);
                let mut sp_c = 0.0f32;
                let i = tab.iter().position(|e| e.0 == c).or_else(|| tab.iter().position(|e| e.0 == 0)).unwrap_or(0);
                if tab[i].0 == c && tab[i].2 >= 0.0 && now > tab[i].2 {
                    let (dx, dz) = (p[0] - tab[i].1[0], p[2] - tab[i].1[2]);
                    sp_c = sqrt(dx * dx + dz * dz) / (now - tab[i].2);
                }
                tab[i] = (c, p, now);
                let (dx, dy, dz) = (p[0] - hp[0], p[1] - hp[1], p[2] - hp[2]);
                if dx * dx + dz * dz <= t.blend_cm * t.blend_cm && dy.abs() < 200.0 && sp_c < 300.0 { near += 1; }
            }
        }
        *spdbg(8) = near;
        BLEND_ON = near > 0;
        *spdbg(1) = BLEND_ON as u32;
        // Q57: the C5_1 SWAT script asks for no ID when a patient blends in (rr_swat_ids.py, scene int RR_Blend)
        if BLEND_ON != BLEND_SENT || (now - BLEND_AT).abs() > 1.0 { BLEND_SENT = BLEND_ON; BLEND_AT = now; crate::rating::set_scene_int(nv, b"RR_Blend\0", BLEND_ON as i32); }
    }
    // camo: the best cover he is in, faded in over CamoFadeMs of keeping still
    let mut base = 1.0f32;
    if NEAR_TREE { base = base.min(t.camo_still); }
    if IN_LEAVES { base = base.min(t.camo_crouch); }
    let k = if base < 1.0 && STILL_SINCE >= 0.0 && now >= STILL_SINCE { ((now - STILL_SINCE) / t.camo_fade).min(1.0) } else { 0.0 };
    CAMO_F = 1.0 - k * (1.0 - base);
    *spdbg(2) = (CAMO_F * 1000.0) as u32;
}

/// The cover factor on every rise (1 = none): jungle camo x blending in.
pub(crate) unsafe fn sp_cover() -> f32 {
    let mut f = CAMO_F;
    if BLEND_ON { f *= sp().blend; }
    f
}

/// The hint under the bars: "BLENDING IN" / "HIDDEN" (game thread, overlay).
pub(crate) unsafe fn sp_draw(g: &Gl, hdc: usize) {
    if HUD_OFF.load(SeqCst) == 1 { return; }
    let hidden = CAMO_F < 1.0 && CAMO_F <= 1.0 - 0.5 * (1.0 - sp().camo_still.min(sp().camo_crouch));
    let text: &[u8] = if BLEND_ON { b"BLENDING IN\0" } else if hidden { b"HIDDEN\0" } else { return };
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[3] < 48 { return; }
    let ch = r[3] as f32;
    // right of the suspicion and slow-mo bars (meter.rs hud_bar_slot: slot 2 = the next free one), level with their bottoms
    let (x0, _y0, _x1, y1) = hud_bar_slot(ch, 2, dt().meter_size);
    let col = if BLEND_ON { (0.75, 0.9, 1.0) } else { (0.6, 0.95, 0.55) };
    ov_draw_pos(g, hdc, text, Some(x0), Some(y1), col, 0.7);
    *spdbg(14) += 1;
}

/// Test export: kind 0 = trees, 1 = undergrowth; copies up to `max` world positions (3 f32 each) to `out`; returns the
/// count found.
#[no_mangle]
pub extern "system" fn c47menu_sp_foliage(kind: usize, max: usize, out: *mut f32) -> usize {
    unsafe {
        let (tab, n) = if kind == 0 { (&*core::ptr::addr_of!(TREES), N_TREES) } else { (&*core::ptr::addr_of!(LEAVES), N_LEAVES) };
        if !out.is_null() { core::ptr::copy_nonoverlapping(tab.as_ptr() as *const f32, out, 3 * n.min(max)); }
        n
    }
}
