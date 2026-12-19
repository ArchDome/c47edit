//! c47menu: DUAL PISTOLS RELOAD BOTH (owner, playtest 038: "reloading only refills the right-hand gun"). [Menu]
//! DualReloadBoth=1 (default on).
//!
//! How the engine stores it (probe tools/scratch/dual_reload_probe.py, Hardballer right + Beretta SD left, C1_4): each
//! hand's gun is its own item (hero vfunc 0x78c = right, 0x788 = left; +0x75e bits 0x100 / 0x200 = hand in use) and
//! its clip count is a dword at item +0xed (7 -> 4 -> 1 for the Hardballer, 15 -> 12 -> 9 for the SD: both fire on
//! every click). The reload (action bit 0x400000, hero vfunc 0x61c = 0x0fda0200 when its animation is done) only does
//! `vfunc 0x624(right item)` = 0x0fda03c0: the engine's refill (the item's script gets the reserve in "lAmmoLeft", fills
//! the clip, and the new reserve is written back with 0x7dc). The left item is never refilled.
//! Fix: wrap slot 0x61c of the hero class: after the original (right hand done), refill the left gun the same way,
//! vfunc 0x624(left item) - clip 9 -> 15 and the shared reserve dropped by the 6 rounds (probe, manual call).
//! Only while both hands hold a gun (+0x75e bits 0x100 and 0x200, two different items).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const SLOT_RELOAD_DONE: usize = 0x61c;
const RELOAD_DONE_FN: usize = 0x0fda_0200;
static DR_ORIG: AtomicUsize = AtomicUsize::new(0);
/// tests: reloads finished | left guns refilled << 8
pub(crate) static DR_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_dual_reload() -> usize { DR_DBG.load(SeqCst) }

unsafe extern "thiscall" fn dr_done(this: usize) {
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(DR_ORIG.load(SeqCst));
    // the hands before the original runs (it ends the reload action)
    let both = match &NAV { Some(nv) => this != 0 && this == hero(nv) && ok(this, 0x760) && u32at(this + 0x75e) & 0x300 == 0x300, None => false };
    orig(this);
    DR_DBG.fetch_add(1, SeqCst);
    if !both { return; }
    let vt = u32at(this);
    let right: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x78c));
    let left: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x788));
    let (r, l) = (right(this), left(this));
    if l == 0 || l == r { return; }
    let refill: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(vt + 0x624));
    refill(this, l);
    DR_DBG.fetch_add(1 << 8, SeqCst);
}

pub(crate) unsafe fn dr_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 || NAV.is_none() { return; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Menu\0".as_ptr(), b"DualReloadBoth\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) == 0 { return; }
    let slot = rb(VT_PLAYER + SLOT_RELOAD_DONE, PREF_BASE, dlc);
    let cur = (slot as *const u32).read_unaligned() as usize;
    if cur != rb(RELOAD_DONE_FN, PREF_BASE, dlc) { return; }          // unknown game version
    DR_ORIG.store(cur, SeqCst);
    if !write(slot as *mut u8, &(dr_done as usize as u32).to_le_bytes(), vprot, fic) { DR_ORIG.store(0, SeqCst); }
}
