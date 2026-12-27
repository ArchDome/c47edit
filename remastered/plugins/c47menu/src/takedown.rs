//! c47menu: Contracts takedown animations for C47's close kills (feature `takedown_anims`, ini [Takedowns] Enabled=1,
//! default off). The clips are ported from the player's OWN Contracts at install time (tools/anm_takedown_port.py:
//! 47's RR_ clips into Skeleton_01, the victims' into Skeleton_07; never shipped). tasks/notes/nonlethal.md.
//!
//! How C47 plays a close kill (HitmanDlc, decoded 2026-12-02):
//!   - 47's clip handles are set up once per 47 by 0xfdddc60: +0x2e25 = Poison (syringe), +0x2e21 = Carrot (wire),
//!     +0x2e41 = Cut_Throat (knife), +0x2e1d = Carrot_Dummy. A handle is the clip record's address (crouch.rs).
//!   - strike = player vfunc +0x8b4 (0xfde7db0; syringe when the item matches "*Poison*", else the wire) plays the
//!     handle with vfunc 0x534 and registers "at frame N call vfunc 0x894" (0xfdb2800 with callback 0xfdf2250):
//!     0x894 = 0xfde7d70 clears the busy bit 0x8000000 = the LOCK-OUT end. N is an immediate float in the code:
//!     `push 40.0f` at 0xfde817b (syringe), `push 100.0f` at 0xfde8198 (wire).
//!   - the knife strike = player vfunc +0x8a8 (0xfde8750): Cut_Throat, unlock callback 0xfdf2220 at `push 30.0f`
//!     (0xfde88a9).
//!   - the VICTIM's death clip: the hit chooser 0xfd9c1f0 (thiscall(victim, 3 args), ret 0xc; in 3 NPC vtables)
//!     returns "Die_Poison" (hands 5 + *Poison*) / "Die_Carrot" (hands 6); the victim then plays it. The knife's
//!     Die_Throat_Cut is not in this chooser (it comes from level data): knife / cleaver victims keep the stock clip.
//!
//! Here: a wrapper on each strike slot swaps 47's handle to a variant's RR_ clip (found by name in 47's clip array,
//! like crouch.rs), patches the unlock frame to that clip's length, calls the original, then puts both back. A wrapper
//! on the chooser returns the matching RR_Die_ name instead of the stock one for a strike in the last TD_PEND_MS ms -
//! only if the victim has that clip (victim vfunc 0x47c, as the chooser's own lookup); otherwise the stock name.
//! Missing clips (no Contracts / feature off at install) -> the lookups fail and everything stays stock.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_PLAYER: usize = 0x0fec_9eb4;
const SLOT_STRIKE: usize = 0x8b4;          // syringe + wire
const SLOT_KNIFE: usize = 0x8a8;           // knife (Cut_Throat)
const STRIKE_FN: usize = 0x0fde_7db0;
const KNIFE_FN: usize = 0x0fde_8750;
const CHOOSER_FN: usize = 0x0fd9_c1f0;
const CHOOSER_VTS: [usize; 3] = [0x0fec_67a8, 0x0fec_a578, 0x0fec_b05c];   // vtable slots holding the chooser
const DIE_POISON: usize = 0x0fee_d7a4;     // "Die_Poison"
const DIE_CARROT: usize = 0x0fee_d798;     // "Die_Carrot"
// unlock-frame immediates: (push opcode address, original float bits)
const UNLOCK_SYR: (usize, u32) = (0x0fde_817b, 0x4220_0000);   // 40.0
const UNLOCK_WIRE: (usize, u32) = (0x0fde_8198, 0x42c8_0000);  // 100.0
const UNLOCK_KNIFE: (usize, u32) = (0x0fde_88a9, 0x41f0_0000); // 30.0
const H_POISON: usize = 0x2e25;
const H_CARROT: usize = 0x2e21;
const H_CUT: usize = 0x2e41;
const TD_PEND_MS: u32 = 1500;
const UNLOCK_EARLY: f32 = 4.0;             // give control back this many frames before the clip ends

// (47's clip, the victim's clip ("" = stock), frames) - frame counts from anm_takedown_port.py (its check table)
const SYRINGE: [(&[u8], &[u8], u32); 1] = [(b"RR_Kill_Syringe\0", b"RR_Die_Syringe\0", 90)];
const WIRE: [(&[u8], &[u8], u32); 5] = [
    (b"RR_Carrot\0", b"RR_Die_Carrot\0", 146), (b"RR_Carrot_Quick\0", b"RR_Die_Carrot_Quick\0", 25),
    (b"RR_Carrot_Alt_01\0", b"RR_Die_Carrot_Alt_01\0", 156), (b"RR_Carrot_Alt_02\0", b"RR_Die_Carrot_Alt_02\0", 241),
    (b"RR_Carrot_Alt_03\0", b"RR_Die_Carrot_Alt_03\0", 106),
];
const KNIFE: [(&[u8], &[u8], u32); 3] = [
    (b"RR_Knife_Alt_01\0", b"\0", 179), (b"RR_Knife_Alt_02\0", b"\0", 166), (b"RR_Knife_Alt_03\0", b"\0", 264),
];
const CLEAVER: [(&[u8], &[u8], u32); 1] = [(b"RR_Cleaver_Behind\0", b"\0", 89)];

pub(crate) static TD_ON: AtomicUsize = AtomicUsize::new(0);
static TD_KNIFE: AtomicUsize = AtomicUsize::new(0);         // [Takedowns] Knife=1: knife / cleaver too (victim stock)
static TD_DBG: AtomicUsize = AtomicUsize::new(0);           // tests: swaps | victim swaps << 8 | victim misses << 16 | no clip << 24
static TD_PEND_AT: AtomicUsize = AtomicUsize::new(0);       // GetTickCount of the swapped strike (min 1; 0 = none)
static mut TD_PEND_DIE: &[u8] = b"\0";
static mut TD_ORIG_STRIKE: usize = 0;
static mut TD_ORIG_KNIFE: usize = 0;
static mut TD_ORIG_CHOOSER: usize = 0;
static mut TD_VPROT: usize = 0;
static mut TD_FIC: usize = 0;
static mut TD_BASE: usize = 0;                              // HitmanDlc load base
static TD_RNG: AtomicUsize = AtomicUsize::new(0x2545_f491);

unsafe fn addr(a: usize) -> usize { rb(a, PREF_BASE, TD_BASE) }

/// The held item's group name contains `pat` (any case)? (item vfunc 0x4c0 = group, name at +0x34)
unsafe fn item_has(item: usize, pat: &[u8]) -> bool {
    if !ok(item, 8) || !ok(u32at(item), 0x4c4) { return false; }
    let f: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(item) + 0x4c0));
    let grp = f(item);
    if !ok(grp, 0x38) { return false; }
    let nm = u32at(grp + 0x34);
    let mut n = 0; let mut name = [0u8; 48];
    while n < 47 && ok(nm + n, 1) && *((nm + n) as *const u8) != 0 { name[n] = *((nm + n) as *const u8); n += 1; }
    name[..n].windows(pat.len()).any(|w| w.eq_ignore_ascii_case(pat))
}

/// Pick a variant whose 47 clip exists in this level; returns (index, handle). Starts at a random variant.
unsafe fn pick(h: usize, set: &[(&[u8], &[u8], u32)]) -> Option<(usize, u32)> {
    let anchor = u32at(h + 0x1001);                                  // 47's Sneak_Ambient record (crouch.rs)
    let r = TD_RNG.load(SeqCst).wrapping_mul(1103515245).wrapping_add(12345 + TICKS.map(|t| t() as usize).unwrap_or(0));
    TD_RNG.store(r, SeqCst);
    for k in 0..set.len() {
        let i = ((r >> 8) + k) % set.len();
        let c = find_clip(anchor, set[i].0);
        if c != 0 { return Some((i, c)); }
    }
    None
}

/// c47turn PlayThrough turns the `push imm` of the strangle end frames into `jmp stub` (stub: push dword [c47turn_ge_end + 4 k] ;
/// jmp next). Then the end frame is that exported float: k = 0 Carrot (wire), 1 Carrot_Dummy, 2 Poison (c47turn GE_SITES).
unsafe fn ge_slot(site: usize) -> Option<*mut f32> {
    let k = match site { 0x0fde_8198 => 0, 0x0fde_7d33 => 1, 0x0fde_817b => 2, _ => return None };
    let m = module(b"c47turn.asi");
    if m.is_null() { return None; }
    let e = export(m, b"c47turn_ge_end");
    if e == 0 { None } else { Some((e as *mut f32).add(k)) }
}
/// The site holds either the original `push imm32` (0x68) or c47turn's jump to a stub that starts `push dword [mem]` (ff 35).
unsafe fn unlock_site_ok(site: (usize, u32)) -> bool {
    let p = addr(site.0) as *const u8;
    if *p == 0x68 { return (p.add(1) as *const u32).read_unaligned() == site.1; }
    if *p != 0xe9 || ge_slot(site.0).is_none() { return false; }
    let stub = (p as isize + 5 + (p.add(1) as *const i32).read_unaligned() as isize) as *const u8;
    *stub == 0xff && *stub.add(1) == 0x35
}

unsafe fn set_unlock(site: (usize, u32), frames: f32) {
    if *(addr(site.0) as *const u8) != 0x68 {                       // c47turn's jump: its end frame is the exported float
        if let Some(g) = ge_slot(site.0) { g.write_volatile(frames); }
        return;
    }
    let vprot: FnVirtualProtect = core::mem::transmute(TD_VPROT);
    write((addr(site.0) + 1) as *mut u8, &frames.to_bits().to_le_bytes(), vprot, TD_FIC);
}

/// Swap, call, restore. `kind`: 0 syringe, 1 wire, 2 knife / cleaver.
unsafe fn with_takedown(this: usize, item: usize, kind: usize, orig: usize) {
    let call = |p: usize, i: usize| { let f: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(orig); f(p, i); };
    if TD_ON.load(SeqCst) == 0 || !ok(this, 0x3040) || (kind == 2 && TD_KNIFE.load(SeqCst) == 0) { call(this, item); return; }
    let (set, slot, site): (&[(&[u8], &[u8], u32)], usize, (usize, u32)) = match kind {
        0 => (&SYRINGE[..], H_POISON, UNLOCK_SYR),
        1 => (&WIRE[..], H_CARROT, UNLOCK_WIRE),
        _ => (if item_has(item, b"leaver") { &CLEAVER[..] } else { &KNIFE[..] }, H_CUT, UNLOCK_KNIFE),
    };
    let Some((i, clip)) = pick(this, set) else { TD_DBG.fetch_add(1 << 24, SeqCst); call(this, item); return; };
    let saved = u32at(this + slot) as u32;
    let ge_prev = ge_slot(site.0).map(|g| g.read_volatile());       // c47turn's end frame before the swap (put back below)
    ((this + slot) as *mut u32).write_unaligned(clip);
    set_unlock(site, (set[i].2 as f32 - UNLOCK_EARLY).max(1.0));
    TD_PEND_DIE = set[i].1;
    if let Some(t) = TICKS { TD_PEND_AT.store(t().max(1) as usize, SeqCst); }
    call(this, item);
    ((this + slot) as *mut u32).write_unaligned(saved);
    if *(addr(site.0) as *const u8) == 0x68 { set_unlock(site, f32::from_bits(site.1)); }
    else if let (Some(g), Some(v)) = (ge_slot(site.0), ge_prev) { g.write_volatile(v); }
    TD_DBG.fetch_add(1, SeqCst);
}

unsafe extern "thiscall" fn td_strike(this: usize, item: usize) {
    let kind = if item_has(item, b"poison") { 0 } else { 1 };        // the strike's own "*Poison*" test
    with_takedown(this, item, kind, TD_ORIG_STRIKE);
}
unsafe extern "thiscall" fn td_knife(this: usize, item: usize) { with_takedown(this, item, 2, TD_ORIG_KNIFE); }
/// knife_aim.rs: is the knife slot this module's wrapper (it chains to it)?
pub(crate) fn td_knife_hooked(p: usize) -> bool { p == td_knife as usize }

/// The victim's death clip: the matching RR_Die_ clip right after a swapped strike, if the victim has it.
unsafe extern "thiscall" fn td_chooser(this: usize, a: usize, b: usize, c: usize) -> usize {
    let f: unsafe extern "thiscall" fn(usize, usize, usize, usize) -> usize = core::mem::transmute(TD_ORIG_CHOOSER);
    let r = f(this, a, b, c);
    let at = TD_PEND_AT.load(SeqCst);
    if at == 0 || (r != addr(DIE_POISON) && r != addr(DIE_CARROT)) { return r; }
    let now = TICKS.map(|t| t()).unwrap_or(0);
    if now.wrapping_sub(at as u32) > TD_PEND_MS { TD_PEND_AT.store(0, SeqCst); return r; }
    let die = TD_PEND_DIE;
    if die.len() < 2 || !ok(this, 8) || !ok(u32at(this), 0x480) { return r; }
    let find: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(u32at(u32at(this) + 0x47c));
    if find(this, die.as_ptr()) == 0 { TD_DBG.fetch_add(1 << 16, SeqCst); return r; }   // victim lacks it: stock pair
    TD_PEND_AT.store(0, SeqCst);
    TD_DBG.fetch_add(1 << 8, SeqCst);
    die.as_ptr() as usize
}

/// Test export: swaps | victim swaps << 8 | victim misses << 16 | no clip << 24 (low 7 bits each) | on << 31.
#[no_mangle]
pub extern "system" fn c47menu_takedown() -> usize {
    let d = TD_DBG.load(SeqCst);
    (d & 0x7f) | (d >> 8 & 0x7f) << 8 | (d >> 16 & 0x7f) << 16 | (d >> 24 & 0x7f) << 24 | TD_ON.load(SeqCst) << 31
}

/// Test export: the unlock-frame write of a strike (0 syringe, 1 wire) with `frames_bits` (f32): the immediate or, with c47turn's
/// PlayThrough jump in place, its exported end frame. Returns 1 when the site was a jump, 0 when an immediate, -1 unknown.
#[no_mangle]
pub extern "system" fn c47menu_td_unlock(kind: u32, frames_bits: u32) -> i32 {
    let site = if kind == 0 { UNLOCK_SYR } else { UNLOCK_WIRE };
    unsafe {
        if TD_ON.load(SeqCst) == 0 { return -1; }
        let jump = *(addr(site.0) as *const u8) != 0x68;
        set_unlock(site, f32::from_bits(frames_bits));
        jump as i32
    }
}

/// At start (after sd_init: the syringe stub may already sit on the strike slot - we chain to it).
pub(crate) unsafe fn td_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Takedowns\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) == 0 { return; }
    TD_KNIFE.store((f(b"Takedowns\0".as_ptr(), b"Knife\0".as_ptr(), 0, ini) != 0) as usize, SeqCst);
    TD_BASE = dlc; TD_VPROT = vprot as usize; TD_FIC = fic;
    // this game version? the three unlock immediates and the two chooser returns
    for (a, v) in [UNLOCK_SYR, UNLOCK_WIRE, UNLOCK_KNIFE] {
        if !unlock_site_ok((a, v)) { return; }
    }
    for (a, s) in [(0x0fd9_c238usize, DIE_POISON), (0x0fd9_c24c, DIE_CARROT)] {
        let p = addr(a) as *const u8;
        if *p != 0xb8 || (p.add(1) as *const u32).read_unaligned() as usize != addr(s) { return; }
    }
    let sslot = addr(VT_PLAYER + SLOT_STRIKE) as *mut u8;
    let kslot = addr(VT_PLAYER + SLOT_KNIFE) as *mut u8;
    let cur = (sslot as *const u32).read_unaligned() as usize;
    let syr = sedative_strike_stub();
    if cur != addr(STRIKE_FN) && cur != syr { return; }               // someone else's hook: leave it
    if (kslot as *const u32).read_unaligned() as usize != addr(KNIFE_FN) { return; }
    for v in CHOOSER_VTS { if (addr(v) as *const u32).read_unaligned() as usize != addr(CHOOSER_FN) { return; } }
    TD_ORIG_STRIKE = cur; TD_ORIG_KNIFE = addr(KNIFE_FN); TD_ORIG_CHOOSER = addr(CHOOSER_FN);
    if !write(sslot, &(td_strike as usize as u32).to_le_bytes(), vprot, fic) { return; }
    write(kslot, &(td_knife as usize as u32).to_le_bytes(), vprot, fic);
    for v in CHOOSER_VTS { write(addr(v) as *mut u8, &(td_chooser as usize as u32).to_le_bytes(), vprot, fic); }
    TD_ON.store(1, SeqCst);
}
