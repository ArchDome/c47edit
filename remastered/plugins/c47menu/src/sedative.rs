//! c47menu: the sedative syringe (tasks/notes/re-nonlethal.md stage 2; feature `syringe`, ini [Syringe] Enabled=1,
//! default off).
//!
//! C47's syringe is the item group `PoisonInjection` (Hands 5): the hero's close-kill path picks the syringe moves
//! whenever the held item's name matches "*Poison*" (HitmanDlc string 0x0feed7b0): prepare = player vfunc +0x8b8
//! (0x0fde8280: UB_Prepare, arms +0x78b), strike = vfunc +0x8b4 (0x0fde7db0: finds the character in front, moves him,
//! plays Poison, sends him ProjectileHit; a hit sets the busy bit 0x8000000 at player +0x3034, a miss doesn't). Both
//! are thiscall(player, item), ret 4. The victim dies the engine's way (Die_Poison): that is the "unconscious" body
//! (drag, take clothes and guards finding him all work on corpses; no engine state for a living sleeper).
//!
//! Here (both vtable slots of the player class 0x0fec9eb4 point at our stubs):
//!   - uses: [Syringe] Uses (default 2) per mission; a hit uses one; with none left the prepare is refused (no armed
//!     state, so the strike does nothing) and a toast says the syringe is empty. A new mission (new CUI) refills it; a
//!     load / respawn (saves.rs restore) keeps the uses left ([Syringe] KeepOnLoad).
//!   - sedated: the characters' dead flags (+0x76e of the track-link objects) are snapshotted just before a hit; a
//!     character who dies within SEDATE_S seconds after it is recorded as SEDATED (not killed). rating.rs / others
//!     ask `sd_is_sedated(tlo)`; exports for tests.
//! Item names: every "*Poison*" item counts (C47 has only the syringe); [Syringe] Name=<substring> narrows it.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_PLAYER: usize = 0x0fec_9eb4;
const SLOT_STRIKE: usize = 0x8b4;
const SLOT_PREPARE: usize = 0x8b8;
const STRIKE_FN: usize = 0x0fde_7db0;
const PREPARE_FN: usize = 0x0fde_8280;
const BUSY: u32 = 0x0800_0000;
// [Syringe] SedateMs: how long after a hit the victim may take to go down (wall clock; the death animation runs in game
// time, slower when frames drop or a test steps the game)
static SD_SEDATE_MS: AtomicUsize = AtomicUsize::new(10_000);
pub(crate) const TOAST_SYR_EMPTY: usize = 40;
pub(crate) const TOAST_SYR_LAST: usize = 41;
pub(crate) const TOAST_SYR_TARGET: usize = 42;
// [Syringe] TargetPolicy: 2 = sleep (default): anyone can be sedated; the level scripts (build_mod rr_sleep.py,
// being.sdl) keep the victim asleep - a ragdoll that has reported nothing - until a hit finishes him, and only then
// run the Dead state (OnDead / ActorDeadRef / KillPerson: a target's objective completes on that shot). The plugin
// tells the script which damage -1 hit was the syringe (scene int RR_SedHit = 1 after a confirmed hit) and hears the
// finishing hit back (scene int RR_SedKill = the victim's ref): he is then a kill, no longer sedated.
// 0 = refuse the syringe on a mission target (rating.rs's per-level table decides); 1 = allow, the stock death (a
// target sedated = killed: objective done, rating counts a target kill).
static SD_POLICY: AtomicUsize = AtomicUsize::new(2);
static SD_FLAG_AT: AtomicUsize = AtomicUsize::new(0);       // game time (ms) | 1 when RR_SedHit was set (0 = not set)
static SD_FINISHED: AtomicUsize = AtomicUsize::new(0);      // sedated characters finished off this mission (tests)
// sedated characters by GROUP NAME (survives a save/load if the saves session restores them: c47menu_sedated_name /
// c47menu_sedate_restore), cleared on a new mission
static mut SD_SEDN: [[u8; 48]; MAXS] = [[0; 48]; MAXS];

pub(crate) static SD_ON: AtomicUsize = AtomicUsize::new(0);
static SD_USES: AtomicUsize = AtomicUsize::new(2);          // per mission
static SD_LEFT: AtomicUsize = AtomicUsize::new(2);
static SD_CUI: AtomicUsize = AtomicUsize::new(0);           // the mission the count belongs to
static SD_KEEP_ON_LOAD: AtomicUsize = AtomicUsize::new(1);  // [Syringe] KeepOnLoad: a load keeps the uses left
static SD_HIT_AT: AtomicUsize = AtomicUsize::new(0);        // game ms of the last hit | 1 (0 = none pending)
static SD_CAND: AtomicUsize = AtomicUsize::new(0);          // the character in front at the last hit (0 = unknown)
static SD_HITS: AtomicUsize = AtomicUsize::new(0);          // tests: hits | refusals << 16
static mut SD_ORIG_STRIKE: usize = 0;
static mut SD_ORIG_PREPARE: usize = 0;
static mut SD_NAME: [u8; 32] = [0; 32];                     // extra filter (empty = any *Poison*)
// dead flags just before the last hit: track-link objects that were already dead
const MAXD: usize = 256;
static mut SD_WAS_DEAD: [usize; MAXD] = [0; MAXD];
static mut SD_NWAS: usize = 0;
// sedated characters (track-link object pointers) this mission
const MAXS: usize = 64;
static mut SD_SED: [usize; MAXS] = [0; MAXS];
static SD_NSED: AtomicUsize = AtomicUsize::new(0);

/// Is the item a syringe? item vfunc 0x4c0 = its group object, name at +0x34 (as 0x0fde8280 reads it).
unsafe fn is_syringe(item: usize) -> bool {
    if !ok(item, 8) || !ok(u32at(item), 0x4c4) { return false; }
    let f: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(item) + 0x4c0));
    let grp = f(item);
    if !ok(grp, 0x38) { return false; }
    let nm = u32at(grp + 0x34);
    if !ok(nm, 2) { return false; }
    let mut name = [0u8; 48]; let mut n = 0;
    while n < 47 && ok(nm + n, 1) && *((nm + n) as *const u8) != 0 { name[n] = *((nm + n) as *const u8); n += 1; }
    let s = &name[..n];
    let has = |pat: &[u8]| !pat.is_empty() && s.windows(pat.len()).any(|w| w.eq_ignore_ascii_case(pat));
    if !has(b"poison") { return false; }
    let fl = (*core::ptr::addr_of!(SD_NAME)).iter().position(|&c| c == 0).unwrap_or(32);
    fl == 0 || has(&SD_NAME[..fl])
}

unsafe fn refill_if_new_mission() {
    let cui = CUI_PTR.load(SeqCst);
    if cui != 0 && SD_CUI.swap(cui, SeqCst) != cui {
        SD_LEFT.store(SD_USES.load(SeqCst), SeqCst);
        SD_NSED.store(0, SeqCst); SD_HIT_AT.store(0, SeqCst); SD_FINISHED.store(0, SeqCst); SD_FLAG_AT.store(0, SeqCst);
    }
}

static SD_LIST_CUI: AtomicUsize = AtomicUsize::new(0);      // the mission the sedated list belongs to
static SD_KEEP_LIST: AtomicUsize = AtomicUsize::new(0);     // env C47_SED_KEEP_LIST=1 (test_syringe_restart's MUTATE): the old way
/// Game thread, every frame: a new mission (new CUI: a restart, the next level) starts with nobody sedated. Only a syringe
/// use emptied the list before, so rating.rs took the old names off the new run's kills (fable-weapons-1224.md 2). Its own
/// marker, not SD_CUI: the uses keep their KeepOnLoad way. A load puts its names back after this
/// (c47menu_sedate_restore takes the new CUI).
unsafe fn list_if_new_mission() {
    let cui = CUI_PTR.load(SeqCst);
    if cui == 0 || SD_LIST_CUI.swap(cui, SeqCst) == cui || SD_KEEP_LIST.load(SeqCst) != 0 { return; }
    SD_NSED.store(0, SeqCst); SD_HIT_AT.store(0, SeqCst); SD_CAND.store(0, SeqCst);
    SD_FINISHED.store(0, SeqCst); SD_FLAG_AT.store(0, SeqCst);
}

unsafe extern "thiscall" fn sd_prepare(this: usize, item: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(SD_ORIG_PREPARE);
    if SD_ON.load(SeqCst) != 0 && is_syringe(item) {
        refill_if_new_mission();
        if SD_LEFT.load(SeqCst) == 0 { toast(TOAST_SYR_EMPTY); SD_HITS.fetch_add(1 << 16, SeqCst); return; }
    }
    orig(this, item);
}

unsafe extern "thiscall" fn sd_strike(this: usize, item: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(SD_ORIG_STRIKE);
    let watch = SD_ON.load(SeqCst) != 0 && ok(this, 0x3038) && is_syringe(item);
    let before = if watch { u32at(this + 0x3034) as u32 & BUSY } else { 0 };
    if watch { snapshot_dead(); }
    if watch && SD_POLICY.load(SeqCst) == 0 && target_in_front(this) {
        // refuse: no strike (the prepare's armed flag off, as the strike itself does first)
        *((this + 0x78b) as *mut u8) = 0; *((this + 0x789) as *mut u8) = 0;
        toast(TOAST_SYR_TARGET); SD_HITS.fetch_add(1 << 16, SeqCst);
        return;
    }
    // sleep policy: the victim's script takes this hit's damage -1 as the syringe's (it clears the flag). Set BEFORE
    // the strike: its ProjectileHit reaches the victim's script inside the call (live 2026-12-03).
    let sleep = watch && before == 0 && SD_POLICY.load(SeqCst) == 2;
    if sleep { if let Some(nv) = &NAV { set_scene_int(nv, b"RR_SedHit\0", 1); SD_FLAG_AT.store(game_ms(nv) | 1, SeqCst); } }
    orig(this, item);
    if !watch || before != 0 || u32at(this + 0x3034) as u32 & BUSY == 0 {                 // no hit
        if sleep { if let Some(nv) = &NAV { set_scene_int(nv, b"RR_SedHit\0", 0); } SD_FLAG_AT.store(0, SeqCst); }
        return;
    }
    refill_if_new_mission();
    let left = SD_LEFT.load(SeqCst);
    if left > 0 { SD_LEFT.store(left - 1, SeqCst); if left == 2 { toast(TOAST_SYR_LAST); } }
    SD_CAND.store(nearest_in_front(this), SeqCst);
    // game time, not the wall clock: the victim goes down ~2 s of GAME time later; a pause menu, a slow PC or a
    // lockstep test let the wall clock run past SedateMs first and the sleeper was never recorded (so no save kept him)
    if let Some(nv) = &NAV { SD_HIT_AT.store(game_ms(nv) | 1, SeqCst); }
    SD_HITS.fetch_add(1, SeqCst);
}

unsafe fn set_scene_int(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}
unsafe fn game_ms(nv: &Nav) -> usize { (sus_now(nv) * 1000.0).max(0.0) as usize }
const RESOLVE: usize = 0x0fdf_3380;                        // ref -> object (fastcall, ecx = ref)

/// Game thread, every frame (sleep policy): a sedated character's finishing hit (his script set RR_SedKill = his
/// ref): no longer sedated, so rating.rs counts him as killed; RR_SedHit not taken within SedateMs: cleared (a wire
/// kill must not take it later).
pub(crate) unsafe fn sd_frame() {
    if SD_ON.load(SeqCst) == 0 { return; }
    list_if_new_mission();
    if SD_POLICY.load(SeqCst) != 2 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let at = SD_FLAG_AT.load(SeqCst);
    if at != 0 {
        let now = game_ms(nv);
        if scene_int(nv, b"RR_SedHit\0") == 0 { SD_FLAG_AT.store(0, SeqCst); }
        else if now < at || now - at > SD_SEDATE_MS.load(SeqCst) { set_scene_int(nv, b"RR_SedHit\0", 0); SD_FLAG_AT.store(0, SeqCst); }
    }
    let r = scene_int(nv, b"RR_SedKill\0");
    if r == 0 { return; }
    set_scene_int(nv, b"RR_SedKill\0", 0);
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    let o = f(r as u32 as usize);
    let n = SD_NSED.load(SeqCst).min(MAXS);
    let sed = &mut *core::ptr::addr_of_mut!(SD_SED);
    let names = &mut *core::ptr::addr_of_mut!(SD_SEDN);
    // the object the ref names: the track-link object itself or its geom (+0x44); after a load the pointers are
    // gone (0), then the name decides
    // (the list holds GROUP names; the ref resolves to the track-link object, whose own +0x34 name is not it -
    // "Ground" in C5_1 - so its group's name (+0x44 -> +0x34) is tried too: 2026-12-09, a loaded sleeper's finishing
    // shot left him counted sedated, no kill)
    let onm = if ok(o, 0x38) { u32at(o + 0x34) } else { 0 };
    let gnm = if ok(o, 0x48) && ok(u32at(o + 0x44), 0x38) { u32at(u32at(o + 0x44) + 0x34) } else { 0 };
    let hit = (0..n).find(|&i| {
        let t = sed[i];
        (o != 0 && t != 0 && (t == o || (ok(t, 0x48) && u32at(t + 0x44) == o)))
            || (t == 0 && ((onm != 0 && name_is(onm, &names[i])) || (gnm != 0 && name_is(gnm, &names[i]))))
    });
    if let Some(i) = hit {
        sed[i] = sed[n - 1]; names[i] = names[n - 1]; sed[n - 1] = 0; names[n - 1] = [0; 48];
        SD_NSED.store(n - 1, SeqCst);
    }
    SD_FINISHED.fetch_add(1, SeqCst);
}
unsafe fn name_is(nm: usize, s: &[u8; 48]) -> bool {
    let l = s.iter().position(|&c| c == 0).unwrap_or(48);
    l > 0 && ok(nm + l, 1) && core::slice::from_raw_parts(nm as *const u8, l) == &s[..l] && *((nm + l) as *const u8) == 0
}
// The finishing hit: the track-link object's ProjectileHit -> script event builder 0x0fdfe170 (thiscall(tlo, event
// name, hit block), ret 8; its one call 0x0fdf39c3) builds SE_ProjectileHit only for the living (+0x76e != 1: a
// sleeper never heard the shot; re-asleep.md, branch nonlethal). For a sedated body hit by 47 the flag is cleared for
// the call, so RRSedated gets the hit, then set back.
const HIT_CALL: usize = 0x0fdf_39c3;
const HIT_FN: usize = 0x0fdf_e170;
static mut SD_HIT_ORIG: usize = 0;
static SD_DBG_SHOOTER: AtomicUsize = AtomicUsize::new(0);   // tests: the last hit on a sleeper: shooter object
static SD_DBG_HITS: AtomicUsize = AtomicUsize::new(0);      // tests: calls | on dead bodies << 10 | on sleepers << 20 (10 bits each)
static SD_DBG_WREF: AtomicUsize = AtomicUsize::new(0);      // tests: the last syringe / knife weapon ref a hit carried
static SD_DBG_WOFF: AtomicUsize = AtomicUsize::new(0);      // tests: where the held item keeps it: child << 16 | offset | 1 << 31
unsafe fn held_bases(h: usize) -> [usize; 2] {
    let w = if ok(h, 0x50) { u32at(h + 0x4c) } else { 0 };
    [w, if ok(w, 0x74) { u32at(w + 0x70) } else { 0 }]
}
unsafe fn held_ref_off(h: usize, wr: usize) -> Option<usize> {
    let b = held_bases(h);
    for (k, &base) in b.iter().enumerate() {
        if base == 0 { continue; }
        for off in (0..0x400).step_by(4) { if ok(base + off, 4) && u32at(base + off) == wr { return Some(k << 16 | off); } }
    }
    None
}
unsafe extern "thiscall" fn sd_hit(tlo: usize, name: usize, blk: usize) -> u32 {
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) -> u32 = core::mem::transmute(SD_HIT_ORIG);
    ba_hit(tlo, blk);                           // badass.rs: 47's gun hits / headshots (reads only)
    let dead = ok(tlo, 0x900) && *((tlo + 0x76e) as *const u8) == 1;
    // a sleeper this session (pointer), or one a load brought back (saves.rs: by group name, script fresh)
    let live = dead && sd_is_sedated(tlo);
    let loaded = dead && !live && sd_is_sedated_name(group_name(tlo));
    SD_DBG_HITS.fetch_add(1 | (dead as usize) << 10 | ((live || loaded) as usize) << 20, SeqCst);
    let nv = match &NAV { Some(n) => n, None => return orig(tlo, name, blk) };
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    if ok(blk, 0x10) {                          // tests: remember a syringe / knife weapon ref (the strike's own hit)
        let wr = u32at(blk + 0xc);
        let w = if wr != 0 { f(wr) } else { 0 };
        if ok(w, 0xe0) && matches!(u32at(w + 0xd9), 5 | 6) {
            SD_DBG_WREF.store(wr, SeqCst);
            // where 47's held item (wrapper +0x4c, or its model child +0x70) keeps this ref: a load makes new items,
            // so the test hit reads the new ref from the same place
            if SD_DBG_WOFF.load(SeqCst) == 0 { if let Some(o) = held_ref_off(hero(nv), wr) { SD_DBG_WOFF.store(o | 1 << 31, SeqCst); } }
        }
    }
    if SD_ON.load(SeqCst) == 0 || SD_POLICY.load(SeqCst) != 2 || !(live || loaded) || !ok(blk, 0xc) { return orig(tlo, name, blk); }
    // 47 shot him: the shooter ref is the scripts' iRefHitman (scene int HitmanGround), or resolves to 47
    let sref = u32at(blk + 8);
    let by = f(sref);
    SD_DBG_SHOOTER.store(by, SeqCst);
    let h = hero(nv);
    let me = sref != 0 && sref as i32 == scene_int(nv, b"HitmanGround\0");
    if !me && (by == 0 || h == 0 || (by != h && !(ok(h, 0x48) && u32at(h + 0x44) == by))) { return orig(tlo, name, blk); }
    // the fresh script of a loaded sleeper doesn't know: rr_sleep's main-handler check takes RR_SedFinish (the hit
    // reaches the script inside this call)
    if loaded { set_scene_int(nv, b"RR_SedFinish\0", 1); }
    *((tlo + 0x76e) as *mut u8) = 0;
    let r = orig(tlo, name, blk);
    *((tlo + 0x76e) as *mut u8) = 1;
    if loaded { set_scene_int(nv, b"RR_SedFinish\0", 0); }
    r
}
/// lib.rs: the hit hook for the rating too (badass.rs), with the syringe off; installed once.
pub(crate) unsafe fn sd_hit_hook(dlc: usize, vprot: FnVirtualProtect, fic: usize) { sd_hit_install(dlc, vprot, fic); }
unsafe fn sd_hit_install(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    if SD_HIT_ORIG != 0 { return; }
    let at = rb(HIT_CALL, PREF_BASE, dlc);
    let f = rb(HIT_FN, PREF_BASE, dlc);
    if *(at as *const u8) != 0xe8 { return; }
    let rel = (at as *const u8).add(1).cast::<i32>().read_unaligned();
    if (at as isize + 5 + rel as isize) as usize != f { return; }          // unknown version: no finishing hits
    SD_HIT_ORIG = f;
    let nrel = (sd_hit as usize as isize - (at as isize + 5)) as i32;
    write((at + 1) as *mut u8, &nrel.to_le_bytes(), vprot, fic);
}
const TLO_MSG: usize = 0x0fdf_34d0;                         // the track-link object's message handler: thiscall(tlo, id, block), ret 8
/// Test export: send `tlo` the engine's ProjectileHit message from 47 (message id [tlo+0x899], block: no hit info,
/// shooter ref = scene int HitmanGround, weapon ref `wref` at +0xc) - what a hit delivers, without the aiming. The
/// weapon must be a knife (type 6) or the syringe (5): a gun's path reads the hit info (0x0fdfe2b4). Refused (MAX-2)
/// otherwise. `wref` 0 = the syringe / knife ref the last hit carried (the strike's own). Returns the handler's result.
#[no_mangle]
pub extern "system" fn c47menu_syringe_test_hit(tlo: usize, wref: usize) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return usize::MAX };
        if !ok(tlo, 0x900) { return usize::MAX - 1; }
        let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
        let mut wref = if wref != 0 { wref } else { SD_DBG_WREF.load(SeqCst) };   // 0: the syringe ref its own strike carried
        let mut w = if wref != 0 { f(wref) } else { 0 };
        let wo = SD_DBG_WOFF.load(SeqCst);
        if !(ok(w, 0xe0) && matches!(u32at(w + 0xd9), 5 | 6)) && wo != 0 {
            // gone (a load made new items): the ref in 47's held syringe, where the strike's was
            let base = held_bases(hero(nv))[(wo >> 16) & 1];
            if ok(base + (wo & 0xfffc), 4) { wref = u32at(base + (wo & 0xfffc)); w = if wref != 0 { f(wref) } else { 0 }; }
        }
        if !ok(w, 0xe0) || !matches!(u32at(w + 0xd9), 5 | 6) { return usize::MAX - 2; }
        let blk: [u32; 8] = [0, 0, scene_int(nv, b"HitmanGround\0") as u32, wref as u32, 0, 0, 0, 0];
        let h: unsafe extern "thiscall" fn(usize, u32, *const u32) -> u32 = core::mem::transmute(rl(nv, TLO_MSG));
        h(tlo, u32at(tlo + 0x899) as u32, blk.as_ptr()) as usize
    }
}
/// Test export: the shooter object of the last hit on a sleeper (0 = none yet).
#[no_mangle]
pub extern "system" fn c47menu_syringe_shooter() -> usize { SD_DBG_SHOOTER.load(SeqCst) }
/// Test export: finishing-hit hook counters (see SD_DBG_HITS) | installed << 31.
#[no_mangle]
pub extern "system" fn c47menu_syringe_hitdbg() -> usize { unsafe { SD_DBG_HITS.load(SeqCst) & 0x3fff_ffff | ((SD_HIT_ORIG != 0) as usize) << 31 } }
/// Test export: sedated characters finished off this mission | the RR_SedHit flag pending << 16 | policy << 24.
#[no_mangle]
pub extern "system" fn c47menu_syringe_sleep() -> usize {
    SD_FINISHED.load(SeqCst) & 0xffff | ((SD_FLAG_AT.load(SeqCst) != 0) as usize) << 16 | SD_POLICY.load(SeqCst) << 24
}

/// The syringe stub's address (takedown.rs chains to it when it sits on the strike slot).
pub(crate) fn sedative_strike_stub() -> usize { sd_strike as usize }

/// The living character nearest to 47 within reach (the strike's victim: it needs him right in front) is a mission
/// target of this level (rating.rs [RatingTargets] table)?
unsafe fn target_in_front(hero: usize) -> bool {
    let best = nearest_in_front(hero);
    best != 0 && is_target(group_name(best))
}

/// A character's world spot: vfunc 0x190(&matrix, &pos), as saves / checkpoint.rs / knife_aim.rs read it. His group's
/// +8 is his spot inside its PARENT group (C1_4's men under CenterRoom, 9 to 70 m off): only when 0x190 gives no number.
pub(crate) unsafe fn world_spot(t: usize) -> Option<[f32; 3]> {
    let good = |p: &[f32]| p[..3].iter().all(|v| v.is_finite() && v.abs() < 1.0e7);
    if ok(u32at(t), 0x194) {
        let (mut m, mut q) = ([0u8; 52], [0f32; 4]);
        let get: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) = core::mem::transmute(u32at(u32at(t) + 0x190));
        get(t, m.as_mut_ptr(), q.as_mut_ptr());
        if good(&q) { return Some([q[0], q[1], q[2]]); }
    }
    let g = u32at(t + 0x44);
    if !ok(g, 0x14) { return None; }
    let p = [f32at(g + 8), f32at(g + 0xc), f32at(g + 0x10)];
    if good(&p) { Some(p) } else { None }
}

/// The living character nearest to 47 within reach (110 cm, same floor): the strike's victim. 0 = none.
unsafe fn nearest_in_front(hero: usize) -> usize {
    let nv = match &NAV { Some(n) => n, None => return 0 };
    if !ok(hero, 0x8f4) { return 0; }
    let hp = core::slice::from_raw_parts((hero + 0x8e8) as *const f32, 3);
    let vt = rl(nv, VT_TLO);
    let (mut best, mut bd) = (0usize, 110.0f32 * 110.0);
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) == 1 { return; }
        let p = match world_spot(t) { Some(p) => p, None => return };
        let d = (p[0] - hp[0]) * (p[0] - hp[0]) + (p[2] - hp[2]) * (p[2] - hp[2]);
        if d < bd && (p[1] - hp[1]).abs() < 120.0 { bd = d; best = t; }
    });
    best
}

/// Game thread, just before a strike: who is dead already.
unsafe fn snapshot_dead() {
    let nv = match &NAV { Some(n) => n, None => return };
    let vt = rl(nv, VT_TLO);
    SD_NWAS = 0;
    for_objects(nv, &mut |t| {
        if SD_NWAS < MAXD && u32at(t) == vt && ok(t, 0x900) && *((t + 0x76e) as *const u8) == 1 { SD_WAS_DEAD[SD_NWAS] = t; SD_NWAS += 1; }
    });
}

/// Worker, every tick: after a hit, the first character to die (not dead at the snapshot) is the sedated one.
pub(crate) unsafe fn sd_tick(_now: u32) {
    if SD_ON.load(SeqCst) == 0 { return; }
    let at = SD_HIT_AT.load(SeqCst);
    if at == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let now = game_ms(nv);                                     // game time (SD_HIT_AT is game time too)
    if now < (at & !1) || now - (at & !1) > SD_SEDATE_MS.load(SeqCst) { SD_HIT_AT.store(0, SeqCst); return; }
    let vt = rl(nv, VT_TLO);
    let was = &*core::ptr::addr_of!(SD_WAS_DEAD);
    let nwas = SD_NWAS;
    let mut found = 0usize;
    let cand = SD_CAND.load(SeqCst);
    if cand != 0 {                       // the character who was in front: only he counts
        if ok(cand, 0x900) && u32at(cand) == vt && *((cand + 0x76e) as *const u8) == 1 && !sd_is_sedated(cand) { found = cand; }
    } else { for_objects(nv, &mut |t| {
        if found != 0 || u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 1 { return; }
        if was[..nwas].contains(&t) || sd_is_sedated(t) { return; }
        found = t;
    }); }
    if found == 0 { return; }
    record(found);
    SD_HIT_AT.store(0, SeqCst);
}
/// Into the sedated list, by object and by group name.
unsafe fn record(found: usize) {
    let n = SD_NSED.load(SeqCst);
    if n >= MAXS { return; }
    SD_SED[n] = found;
    let nm = group_name(found); SD_SEDN[n] = [0; 48];
    let mut k = 0; while k < 47 && ok(nm + k, 1) && *((nm + k) as *const u8) != 0 { SD_SEDN[n][k] = *((nm + k) as *const u8); k += 1; }
    SD_NSED.store(n + 1, SeqCst);
}

// ---- the stun gun (stungun.rs) sends people to sleep through the same path, without the syringe's doses
/// The sleep path is in: the syringe on, TargetPolicy 2 (otherwise the hit below would kill).
pub(crate) fn sd_sleep_ready() -> bool { SD_ON.load(SeqCst) != 0 && SD_POLICY.load(SeqCst) == 2 }
/// Game thread: 47 hits the living character `t` with the weapon group `wref` (type 5 = damage -1) and RR_SedHit set.
/// true = his script took the flag (it runs inside the call): he goes to sleep and is recorded as sedated.
pub(crate) unsafe fn sd_sleep_hit(nv: &Nav, t: usize, wref: usize) -> bool {
    refill_if_new_mission();                                // a new mission's list starts empty (also before the first syringe use)
    let flag = scene_int(nv, b"RR_SedHit\0");               // a syringe hit still waiting for its victim keeps its flag
    set_scene_int(nv, b"RR_SedHit\0", 1);
    let blk: [u32; 8] = [0, 0, scene_int(nv, b"HitmanGround\0") as u32, wref as u32, 0, 0, 0, 0];
    let h: unsafe extern "thiscall" fn(usize, u32, *const u32) -> u32 = core::mem::transmute(rl(nv, TLO_MSG));
    h(t, u32at(t + 0x899) as u32, blk.as_ptr());
    let took = scene_int(nv, b"RR_SedHit\0") == 0;
    set_scene_int(nv, b"RR_SedHit\0", flag);
    if took && !sd_is_sedated(t) { record(t); }
    took
}

/// Was this character (track-link object) put to sleep by the syringe this mission?
pub(crate) unsafe fn sd_is_sedated(tlo: usize) -> bool {
    let n = SD_NSED.load(SeqCst).min(MAXS);
    let s = &*core::ptr::addr_of!(SD_SED);
    s[..n].contains(&tlo)
}
/// Every sedated character this mission, as a pointer to its group name (NUL-terminated). By name, not by object:
/// after a load the list holds names only (SD_SED = 0) - saves-solid: rating.rs read group_name(0) every frame
/// there and the game crashed as a load with a sedated character restored the list.
pub(crate) unsafe fn sd_each_name(f: &mut dyn FnMut(usize)) {
    let n = SD_NSED.load(SeqCst).min(MAXS);
    let names = &*core::ptr::addr_of!(SD_SEDN);
    for i in 0..n { if names[i][0] != 0 { f(names[i].as_ptr() as usize); } }
}
/// Sedated characters this mission.
pub(crate) fn sd_sedated_count() -> usize { SD_NSED.load(SeqCst) }
/// Is a character with this group name sedated (e.g. after a load: the object pointers are new, the names aren't)?
pub(crate) unsafe fn sd_is_sedated_name(nm: usize) -> bool {
    if !ok(nm, 2) { return false; }
    let n = SD_NSED.load(SeqCst).min(MAXS);
    let names = &*core::ptr::addr_of!(SD_SEDN);
    (0..n).any(|i| { let s = &names[i]; let l = s.iter().position(|&c| c == 0).unwrap_or(48);
                     l > 0 && ok(nm + l, 1) && core::slice::from_raw_parts(nm as *const u8, l) == &s[..l] && *((nm + l) as *const u8) == 0 })
}
/// For the saves session (F5 / F9): sedated character i's group name into `out` (48 bytes); its length (0 = none).
#[no_mangle]
pub extern "system" fn c47menu_sedated_name(i: usize, out: *mut u8) -> usize {
    unsafe {
        if i >= SD_NSED.load(SeqCst).min(MAXS) || out.is_null() { return 0; }
        let s = &(*core::ptr::addr_of!(SD_SEDN))[i];
        for k in 0..48 { *out.add(k) = s[k]; }
        s.iter().position(|&c| c == 0).unwrap_or(48)
    }
}
/// For the saves session: after a load, mark this group name sedated again (pointer 0 = start over: clear the list).
#[no_mangle]
pub extern "system" fn c47menu_sedate_restore(name: *const u8) -> usize {
    unsafe {
        // start over: first take the new mission (refill_if_new_mission only runs at a syringe use and would clear
        // the restored names then), so the names set next stay
        // A load / respawn (saves.rs extra_restore, the only caller) CONTINUES the mission: the level copy is new, so
        // the CUI is too, and refill_if_new_mission used to refill the uses here ("2 per mission" became "2 per load";
        // bughunt-combat.md #1). [Syringe] KeepOnLoad=1 (default): take the new CUI as this mission's without a refill;
        // 0 = the old refill (tests: mutate proof). A fresh start (no load restore) still refills at the next use.
        if name.is_null() {
            let cui = CUI_PTR.load(SeqCst);
            if cui != 0 { SD_LIST_CUI.store(cui, SeqCst); }        // the names set next belong to this copy
            if SD_KEEP_ON_LOAD.load(SeqCst) != 0 {
                let cui = CUI_PTR.load(SeqCst);
                if cui != 0 { SD_CUI.store(cui, SeqCst); }
                SD_HIT_AT.store(0, SeqCst); SD_FINISHED.store(0, SeqCst); SD_FLAG_AT.store(0, SeqCst);
            } else { refill_if_new_mission(); }
            SD_NSED.store(0, SeqCst); return 0;
        }
        let n = SD_NSED.load(SeqCst);
        if n >= MAXS { return n; }
        SD_SED[n] = 0; SD_SEDN[n] = [0; 48];
        let mut k = 0; while k < 47 && *name.add(k) != 0 { SD_SEDN[n][k] = *name.add(k); k += 1; }
        SD_NSED.store(n + 1, SeqCst);
        n + 1
    }
}

/// Test export: uses left | sedated << 8 | hits << 16 (low 7 bits) | refusals << 24 (low 7 bits) | hooks in << 31.
#[no_mangle]
pub extern "system" fn c47menu_syringe() -> usize {
    let h = SD_HITS.load(SeqCst);
    (SD_LEFT.load(SeqCst) & 0xff) | (SD_NSED.load(SeqCst) & 0xff) << 8 | (h & 0x7f) << 16 | ((h >> 16) & 0x7f) << 24
        | SD_ON.load(SeqCst) << 31
}

/// At start: ini [Syringe], then point the player class's prepare / strike slots at the stubs (checked: the slots
/// still hold this game version's functions).
pub(crate) unsafe fn sd_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let (gpi, gps) = (export(k, b"GetPrivateProfileIntA"), export(k, b"GetPrivateProfileStringA"));
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Syringe\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) == 0 { return; }
    let uses = f(b"Syringe\0".as_ptr(), b"Uses\0".as_ptr(), 2, ini).clamp(1, 99) as usize;
    SD_USES.store(uses, SeqCst); SD_LEFT.store(uses, SeqCst);
    SD_KEEP_ON_LOAD.store((f(b"Syringe\0".as_ptr(), b"KeepOnLoad\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
    let ge = export(k, b"GetEnvironmentVariableA");
    if ge != 0 {
        let ge: unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32 = core::mem::transmute(ge);
        let mut b = [0u8; 4];
        if ge(b"C47_SED_KEEP_LIST\0".as_ptr(), b.as_mut_ptr(), 4) > 0 && b[0] == b'1' { SD_KEEP_LIST.store(1, SeqCst); }
    }
    SD_POLICY.store(f(b"Syringe\0".as_ptr(), b"TargetPolicy\0".as_ptr(), 2, ini).clamp(0, 2) as usize, SeqCst);
    SD_SEDATE_MS.store(f(b"Syringe\0".as_ptr(), b"SedateMs\0".as_ptr(), 10_000, ini).clamp(1000, 60_000) as usize, SeqCst);
    if gps != 0 {
        let s: FnGetPrivateProfileStringA = core::mem::transmute(gps);
        let buf = &mut *core::ptr::addr_of_mut!(SD_NAME);
        s(b"Syringe\0".as_ptr(), b"Name\0".as_ptr(), b"\0".as_ptr(), buf.as_mut_ptr(), 31, ini);
    }
    let strike = rb(VT_PLAYER + SLOT_STRIKE, PREF_BASE, dlc);
    let prep = rb(VT_PLAYER + SLOT_PREPARE, PREF_BASE, dlc);
    let (os, op) = ((strike as *const u32).read_unaligned() as usize, (prep as *const u32).read_unaligned() as usize);
    if os != rb(STRIKE_FN, PREF_BASE, dlc) || op != rb(PREPARE_FN, PREF_BASE, dlc) { return; }   // unknown version
    SD_ORIG_STRIKE = os; SD_ORIG_PREPARE = op;
    if !write(strike as *mut u8, &(sd_strike as usize as u32).to_le_bytes(), vprot, fic) { return; }
    if !write(prep as *mut u8, &(sd_prepare as usize as u32).to_le_bytes(), vprot, fic) {
        write(strike as *mut u8, &(os as u32).to_le_bytes(), vprot, fic); return;
    }
    SD_ON.store(1, SeqCst);
    if SD_POLICY.load(SeqCst) == 2 { sd_hit_install(dlc, vprot, fic); }
}
