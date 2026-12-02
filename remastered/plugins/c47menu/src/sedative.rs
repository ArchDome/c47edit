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
//!     state, so the strike does nothing) and a toast says the syringe is empty. A new mission (new CUI) refills it.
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
const SEDATE_MS: u32 = 4000;
pub(crate) const TOAST_SYR_EMPTY: usize = 40;
pub(crate) const TOAST_SYR_LAST: usize = 41;
pub(crate) const TOAST_SYR_TARGET: usize = 42;
// [Syringe] TargetPolicy: 0 = refuse the syringe on a mission target (default: a sedated target could never complete
// its objective - the target's script only reports OnDead, the mission would be stuck); 1 = allow (the engine treats it
// as a kill: objective done, rating counts it as a target kill, NOT sedated). rating.rs's per-level table decides.
static SD_POLICY: AtomicUsize = AtomicUsize::new(0);
// sedated characters by GROUP NAME (survives a save/load if the saves session restores them: c47menu_sedated_name /
// c47menu_sedate_restore), cleared on a new mission
static mut SD_SEDN: [[u8; 48]; MAXS] = [[0; 48]; MAXS];

pub(crate) static SD_ON: AtomicUsize = AtomicUsize::new(0);
static SD_USES: AtomicUsize = AtomicUsize::new(2);          // per mission
static SD_LEFT: AtomicUsize = AtomicUsize::new(2);
static SD_CUI: AtomicUsize = AtomicUsize::new(0);           // the mission the count belongs to
static SD_HIT_AT: AtomicUsize = AtomicUsize::new(0);        // GetTickCount of the last hit | 1 (0 = none pending)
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
        SD_NSED.store(0, SeqCst); SD_HIT_AT.store(0, SeqCst);
    }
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
    orig(this, item);
    if !watch || before != 0 || u32at(this + 0x3034) as u32 & BUSY == 0 { return; }   // no hit
    refill_if_new_mission();
    let left = SD_LEFT.load(SeqCst);
    if left > 0 { SD_LEFT.store(left - 1, SeqCst); if left == 2 { toast(TOAST_SYR_LAST); } }
    if let Some(t) = TICKS { SD_HIT_AT.store(t() as usize | 1, SeqCst); }
    SD_HITS.fetch_add(1, SeqCst);
}

/// The living character nearest to 47 within reach (the strike's victim: it needs him right in front) is a mission
/// target of this level (rating.rs [RatingTargets] table)?
unsafe fn target_in_front(hero: usize) -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    if !ok(hero, 0x8f4) { return false; }
    let hp = core::slice::from_raw_parts((hero + 0x8e8) as *const f32, 3);
    let vt = rl(nv, VT_TLO);
    let (mut best, mut bd) = (0usize, 110.0f32 * 110.0);
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) == 1 { return; }
        let g = u32at(t + 0x44);
        if !ok(g, 0x14) { return; }
        let p = core::slice::from_raw_parts((g + 8) as *const f32, 3);
        let d = (p[0] - hp[0]) * (p[0] - hp[0]) + (p[2] - hp[2]) * (p[2] - hp[2]);
        if d < bd && (p[1] - hp[1]).abs() < 120.0 { bd = d; best = t; }
    });
    best != 0 && is_target(group_name(best))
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
pub(crate) unsafe fn sd_tick(now: u32) {
    if SD_ON.load(SeqCst) == 0 { return; }
    let at = SD_HIT_AT.load(SeqCst);
    if at == 0 { return; }
    if now.wrapping_sub(at as u32) > SEDATE_MS { SD_HIT_AT.store(0, SeqCst); return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let vt = rl(nv, VT_TLO);
    let was = &*core::ptr::addr_of!(SD_WAS_DEAD);
    let nwas = SD_NWAS;
    let mut found = 0usize;
    for_objects(nv, &mut |t| {
        if found != 0 || u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 1 { return; }
        if was[..nwas].contains(&t) || sd_is_sedated(t) { return; }
        found = t;
    });
    if found == 0 { return; }
    let n = SD_NSED.load(SeqCst);
    if n < MAXS {
        SD_SED[n] = found;
        let nm = group_name(found); SD_SEDN[n] = [0; 48];
        let mut k = 0; while k < 47 && ok(nm + k, 1) && *((nm + k) as *const u8) != 0 { SD_SEDN[n][k] = *((nm + k) as *const u8); k += 1; }
        SD_NSED.store(n + 1, SeqCst);
    }
    SD_HIT_AT.store(0, SeqCst);
}

/// Was this character (track-link object) put to sleep by the syringe this mission?
pub(crate) unsafe fn sd_is_sedated(tlo: usize) -> bool {
    let n = SD_NSED.load(SeqCst).min(MAXS);
    let s = &*core::ptr::addr_of!(SD_SED);
    s[..n].contains(&tlo)
}
/// Every sedated character (track-link object) this mission.
pub(crate) unsafe fn sd_each(f: &mut dyn FnMut(usize)) {
    let n = SD_NSED.load(SeqCst).min(MAXS);
    let s = &*core::ptr::addr_of!(SD_SED);
    for &t in &s[..n] { f(t); }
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
        if name.is_null() { SD_NSED.store(0, SeqCst); return 0; }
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
    SD_POLICY.store(f(b"Syringe\0".as_ptr(), b"TargetPolicy\0".as_ptr(), 0, ini).clamp(0, 1) as usize, SeqCst);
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
}
