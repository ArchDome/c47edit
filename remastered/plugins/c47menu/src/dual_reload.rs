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
//!
//! Playtest 040 (owner): the double reload only happened after a few shots + the reload key. Triggers: every reload
//! REQUEST goes through hero slot 0x6dc = 0x0fda5060 (reload this item): the ReloadWeapon key (input handler, with the
//! item in hand = right), and the fire code when a clip hits 0 (once per item). That slot does `item == right: 0x488()
//! (item "needs no reload"?) else queue 0x400000`; `item == left: queue 0x200000` = the instant, animation-less left
//! refill (it ate the left gun's empty clip before our second reload could start, and a full right gun refused the key
//! so a low left gun was never reloaded). We wrap 0x6dc while both hands hold a gun: with either request, if the right
//! gun needs one it starts as usual (the left follows when it ends); if only the left needs it, the 0x400000 reload is
//! queued for the left item at once; a request while a reload runs (0x400000 set in +0x75e) from the left item is
//! swallowed (no instant refill), full + full does nothing.
//! LEFT-HAND ANIMATION (owner: "just flip the animation from the right hand"): the engine picks the reload clip by
//! weapon type (0xfda0060: hero +0x710 = the clip, played each frame by 0xfda0260 / vfunc 0x568), and has no left-hand
//! one. tools/anm_crouch_port.py OWN_MIRRORED appends C47's own UB_Reload_Gun / Ub_Reload_Gun02 mirrored (left <->
//! right bones swapped, every pose reflected across 47's centre plane, tools/anm_mirror.py) to each level's Pack.ANM as
//! "RR_Mir_<name>" (the installer / apply step). When the reload that starts is the LEFT item's, we look the clip at
//! +0x710 up by that name next to it in the animation set and put the mirrored one there. No mirrored clip in the
//! level (not installed) = the right-hand clip as before.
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
/// tests: reloads finished | left guns refilled << 8 | second reloads queued << 16 | mirrored clips swapped in << 24
pub(crate) static DR_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_dual_reload() -> usize { DR_DBG.load(SeqCst) }

const SLOT_RELOAD_REQ: usize = 0x6dc;
const RELOAD_REQ_FN: usize = 0x0fda_5060;
static DR_REQ_ORIG: AtomicUsize = AtomicUsize::new(0);
const HERO_RELOAD_CLIP: usize = 0x710;                  // hero dword [0x1c4]: the clip the reload plays (0xfda0060)
/// the dual-wield hands: Some((right item, left item)) while both hands hold a different gun
unsafe fn dual_hands(this: usize) -> Option<(usize, usize)> {
    let both = match &NAV { Some(nv) => this != 0 && this == hero(nv) && ok(this, 0x760) && u32at(this + 0x75e) & 0x300 == 0x300, None => false };
    if !both { return None; }
    let vt = u32at(this);
    let right: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x78c));
    let left: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(vt + 0x788));
    let (r, l) = (right(this), left(this));
    if r == 0 || l == 0 || l == r { None } else { Some((r, l)) }
}

/// the clip record named `name` in the animation set that holds `anchor` (records are 0x8c apart; as c47turn's find_clip)
unsafe fn find_clip(anchor: usize, name: &[u8]) -> usize {
    if !ok(anchor, 0x8c) { return 0; }
    for dir in [1isize, -1] {
        let mut p = anchor as isize;
        for _ in 0..1024 {
            let a = p as usize;
            if !ok(a, 0x8c) || !(*(a as *const u8)).is_ascii_alphabetic() { break; }
            let mut same = true;
            for (i, &c) in name.iter().enumerate() {
                if *((a + i) as *const u8) != c { same = false; break; }
                if c == 0 { break; }
            }
            if same { return a; }
            p += dir * 0x8c;
        }
    }
    0
}

unsafe extern "thiscall" fn dr_start(this: usize, item: usize) {
    DR_ITEM.store(item, SeqCst);
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(DR_START_ORIG.load(SeqCst));
    orig(this, item);
    // the LEFT gun's reload plays the mirrored clip (RR_Mir_<clip name>) when the level has it
    if let Some((_, l)) = dual_hands(this) {
        if item == l && ok(this + HERO_RELOAD_CLIP, 4) {
            let clip = u32at(this + HERO_RELOAD_CLIP);
            if ok(clip, 0x8c) {
                let mut nm = [0u8; 0x50]; let pre = b"RR_Mir_"; let mut n = 0;
                for &c in pre { nm[n] = c; n += 1; }
                let mut i = 0;
                while i < 0x40 && *((clip + i) as *const u8) != 0 && n < 0x4f { nm[n] = *((clip + i) as *const u8); n += 1; i += 1; }
                let m = find_clip(clip, &nm[..n + 1]);
                if m != 0 { *((this + HERO_RELOAD_CLIP) as *mut u32) = m as u32; DR_DBG.fetch_add(1 << 24, SeqCst); }
            }
        }
    }
}

/// hero slot 0x6dc "reload this item" (see the header): decides what a reload request starts while two guns are in hand
unsafe extern "thiscall" fn dr_request(this: usize, item: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(DR_REQ_ORIG.load(SeqCst));
    let (r, l) = match dual_hands(this) { Some(h) if item == h.0 || item == h.1 => h, _ => { orig(this, item); return; } };
    if u32at(this + 0x75e) & 0x400000 != 0 {            // a reload is running already
        if item == r { orig(this, item); }              // (the right gun's request: as stock)
        return;                                         // the left's: no instant 0x200000 refill
    }
    let (need_r, need_l) = (can_reload(this, r), can_reload(this, l));
    if need_r { orig(this, r); }                        // the left one follows when it ends (dr_done)
    else if need_l {
        let vt = u32at(this);
        let id = if ok(l - 4, 4) { u32at(l - 4) } else { 0 };
        if id != 0 {
            let queue: unsafe extern "thiscall" fn(usize, usize, usize) = core::mem::transmute(u32at(vt + 0x5b0));
            queue(this, 0x400000, id);
            DR_DBG.fetch_add(1 << 16, SeqCst);
        }
    }                                                   // both full (or no reserve): nothing (stock would replay the reload on a full gun)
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
    let qslot = rb(VT_PLAYER + SLOT_RELOAD_REQ, PREF_BASE, dlc);
    let qcur = (qslot as *const u32).read_unaligned() as usize;
    if qcur != rb(RELOAD_REQ_FN, PREF_BASE, dlc) { return; }
    DR_ORIG.store(cur, SeqCst); DR_START_ORIG.store(scur, SeqCst); DR_REQ_ORIG.store(qcur, SeqCst);
    if !write(qslot as *mut u8, &(dr_request as usize as u32).to_le_bytes(), vprot, fic) { DR_ORIG.store(0, SeqCst); return; }
    if !write(sslot as *mut u8, &(dr_start as usize as u32).to_le_bytes(), vprot, fic) { DR_ORIG.store(0, SeqCst); return; }
    if !write(slot as *mut u8, &(dr_done as usize as u32).to_le_bytes(), vprot, fic) {
        DR_ORIG.store(0, SeqCst); let _ = write(sslot as *mut u8, &(scur as u32).to_le_bytes(), vprot, fic);
    }
}
