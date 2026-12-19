//! c47menu: DUAL PISTOLS RELOAD BOTH (owner, playtest 038: "reloading only refills the right-hand gun"). [Menu]
//! DualReloadBoth=1 (default on).
//!
//! How the engine stores it (probe tools/scratch/dual_reload_probe.py, Hardballer right + Beretta SD left, C1_4): each
//! hand's gun is its own item (hero vfunc 0x78c = right, 0x788 = left; +0x75e bits 0x100 / 0x200 = hand in use) and
//! its clip count is a dword at item +0xed (7 -> 4 -> 1 for the Hardballer, 15 -> 12 -> 9 for the SD: both fire on
//! every click). The reload (action bit 0x400000, hero vfunc 0x61c = 0x0fda0200 when its animation is done) only does
//! `vfunc 0x624(right item)` = 0x0fda03c0: the engine's refill (the item's script gets the reserve in "lAmmoLeft", fills
//! the clip, and the new reserve is written back with 0x7dc). The left item is never refilled.
//! Fix (owner: "play the reload twice"): the reload runs TWICE. Reloads are queued actions: hero vfunc 0x5b0(0x400000, item id)
//! queues one, the dispatcher (0xfd9c4c0) calls slot 0x65c(item) = 0xfdf2190 to start it (0xfda0060 picks the item's reload
//! clip, +0x1c4) and 0xfda0260 plays it each frame, then calls 0x61c. We wrap 0x65c to remember WHICH item is being reloaded
//! and 0x61c: when the right gun's reload ends (stock refill of the right clip) and the left gun is not full (clip at item
//! +0xed < the item type's capacity, item vfunc 0x4c0() -> type, type vfunc 0x4c8()) and has reserve ammo (0x7d8), we queue a
//! second reload for the LEFT item (0x5b0(0x400000, left id)). When that one ends the left clip is refilled (0x624(left)),
//! not before. Interrupting (fire, run, switch) removes the action like any reload, so nothing is refilled without its
//! animation. No mirrored/left-hand clip exists (the engine has no mirror playback and the left "reload" action 0x200000
//! refills instantly), so the left gun plays its own item's reload clip, the same right-hand one for equal guns.
//! If the second reload cannot be queued (no item id) the left gun is refilled at once as before.
//! Only while both hands hold a gun (+0x75e bits 0x100 and 0x200, two different items).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const SLOT_RELOAD_DONE: usize = 0x61c;
const RELOAD_DONE_FN: usize = 0x0fda_0200;
const SLOT_RELOAD_START: usize = 0x65c;
const RELOAD_START_FN: usize = 0x0fdf_2190;
static DR_ORIG: AtomicUsize = AtomicUsize::new(0);
static DR_START_ORIG: AtomicUsize = AtomicUsize::new(0);
/// the item whose reload was started last (a stale value is harmless: every reload start overwrites it)
static DR_ITEM: AtomicUsize = AtomicUsize::new(0);
/// tests: reloads finished | left guns refilled << 8 | second reloads queued << 16
pub(crate) static DR_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_dual_reload() -> usize { DR_DBG.load(SeqCst) }

unsafe extern "thiscall" fn dr_start(this: usize, item: usize) {
    DR_ITEM.store(item, SeqCst);
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(DR_START_ORIG.load(SeqCst));
    orig(this, item);
}

/// clip < capacity and reserve > 0
unsafe fn can_reload(this: usize, item: usize) -> bool {
    if !ok(item, 0x100) { return false; }
    let vt = u32at(this);
    let ivt = u32at(item);
    let ty: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(ivt + 0x4c0));
    let t = ty(item);
    if !ok(t, 4) { return false; }
    let cap: unsafe extern "thiscall" fn(usize) -> i32 = core::mem::transmute(u32at(u32at(t) + 0x4c8));
    let reserve: unsafe extern "thiscall" fn(usize, usize) -> i32 = core::mem::transmute(u32at(vt + 0x7d8));
    let clip = u32at(item + 0xed) as i32;
    clip < cap(t) && reserve(this, item) > 0
}

unsafe extern "thiscall" fn dr_done(this: usize) {
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(DR_ORIG.load(SeqCst));
    // the hands before the original runs (it ends the reload action)
    let both = match &NAV { Some(nv) => this != 0 && this == hero(nv) && ok(this, 0x760) && u32at(this + 0x75e) & 0x300 == 0x300, None => false };
    let started = DR_ITEM.swap(0, SeqCst);
    orig(this);
    DR_DBG.fetch_add(1, SeqCst);
    if !both { return; }
    let vt = u32at(this);
    let right: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x78c));
    let left: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x788));
    let (r, l) = (right(this), left(this));
    if l == 0 || l == r { return; }
    let refill: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(vt + 0x624));
    if started == l {
        // the second reload (left gun's) ends: refill the left clip now
        refill(this, l);
        DR_DBG.fetch_add(1 << 8, SeqCst);
        return;
    }
    if !can_reload(this, l) { return; }                  // left already full (or no ammo): one reload only
    let id = if ok(l - 4, 4) { u32at(l - 4) } else { 0 };
    if id == 0 { refill(this, l); DR_DBG.fetch_add(1 << 8, SeqCst); return; }
    let queue: unsafe extern "thiscall" fn(usize, usize, usize) = core::mem::transmute(u32at(vt + 0x5b0));
    queue(this, 0x400000, id);
    DR_DBG.fetch_add(1 << 16, SeqCst);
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
    let sslot = rb(VT_PLAYER + SLOT_RELOAD_START, PREF_BASE, dlc);
    let scur = (sslot as *const u32).read_unaligned() as usize;
    if scur != rb(RELOAD_START_FN, PREF_BASE, dlc) { return; }
    DR_ORIG.store(cur, SeqCst); DR_START_ORIG.store(scur, SeqCst);
    if !write(sslot as *mut u8, &(dr_start as usize as u32).to_le_bytes(), vprot, fic) { DR_ORIG.store(0, SeqCst); return; }
    if !write(slot as *mut u8, &(dr_done as usize as u32).to_le_bytes(), vprot, fic) {
        DR_ORIG.store(0, SeqCst); let _ = write(sslot as *mut u8, &(scur as u32).to_le_bytes(), vprot, fic);
    }
}
