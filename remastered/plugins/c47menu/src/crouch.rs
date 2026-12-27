//! c47menu: hold-to-crouch (owner's design 2026-11-30, like Contracts: Space = C47's stock sneak walk, HOLD Ctrl =
//! crouch walk; two separate modes). tasks/OTHER_TITLES.md "Crouch".
//! 47's animation slots are set up by HitmanDlc 0xfdddc60 as `slot = hero vfunc 0x690(name)`; vfunc 0x690 works at
//! any time (0 for an unknown name) and writing only the slot's handle dword switches what plays (proven headless).
//! While the key is held: the 5 sneak slots get the RR_Crouch_* clips (ported from the player's own Contracts by
//! tools/anm_crouch_port.py into 47's Pack.ANM set) and 47 is put in sneak movement (state hero+0x3034 bit 0x40000);
//! release (or losing focus) puts back the sneak handles and the player's own sneak toggle. No clips in the level ->
//! the lookups return 0 and the key does nothing.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static CROUCH_KEY: AtomicUsize = AtomicUsize::new(0);     // virtual key (17 = Ctrl), 0 = off
pub(crate) static CROUCH_TOGGLE: AtomicUsize = AtomicUsize::new(0);  // [Menu] CrouchToggle: 1 = one press toggles crouch (default 0 = hold)
pub(crate) static CROUCH_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CROUCH_DBG: AtomicUsize = AtomicUsize::new(0);     // for tests: presses | engaged << 8 | no clips << 16
const SNEAK_BIT: u32 = 0x40000;
// slot -> crouch clip (NUL-terminated names for vfunc 0x690): the 5 sneak slots + the 2 turn-in-place slots (turning
// on the spot otherwise played the standing pose - c47turn SteadyHead copies Std_Pose there once per 47 - and 47
// popped upright while crouched)
const SLOTS: [(usize, &[u8]); 7] = [
    (0x1001, b"RR_Crouch_Ambient\0"), (0x2711, b"RR_Crouch_Forward\0"), (0x27b5, b"RR_Crouch_Backwards\0"),
    (0x2859, b"RR_Crouch_Strafe_Left\0"), (0x28fd, b"RR_Crouch_Strafe_Right\0"),
    (0x20a9, b"RR_Crouch_Turn90_Left\0"), (0x214d, b"RR_Crouch_Turn90_Right\0"),
];
static mut HERO: usize = 0;              // the 47 the handles below belong to
static mut HERO_KEY: usize = 0;          // ... and his set-up: the stairs slot's handle (hero +0x1f61, c47turn SLOT_KEY)
static mut CROUCH_H: [u32; 7] = [0; 7];  // looked-up crouch handles (per 47 object)
static mut SAVED_H: [u32; 7] = [0; 7];   // the replaced handles while crouching
static mut SNEAK_BEFORE: bool = false;

// Slot data (tasks/notes/re-animation.md "Why the crouch walk's leg breaks"). A slot is 0xa4 bytes: the clip handle
// (= the clip record) at +0, then data the engine MEASURES from that clip once, at set-up: hero vfunc 0x808 calls
// vfunc 0x80c (0xfddc320, `(slot, 1)` for the movement and turn slots) per slot, which plays the clip on 47 (vfunc
// 0x560), reads the foot bones' world positions (vfunc 0x70c on the bones at hero +0x741 / +0x745 / +0x751) and stores
// root motion and foot data in the slot. Writing only the handle left the sneak clips' measurements in place under the
// crouch clips. [Menu] CrouchSlotData=1: once per 47, measure each crouch clip with the engine's own vfunc 0x80c and
// keep the slot image; crouching then swaps the whole slot, releasing puts the whole stock slot back.
// The idle slot (+0x1001, index 0) is not measured by the engine (vfunc 0x808 skips it): handle only.
pub(crate) static CROUCH_SLOT_DATA: AtomicUsize = AtomicUsize::new(0);  // [Menu] CrouchSlotData (default 0 = off)
const SLOT_SIZE: usize = 0xa4;
static mut CROUCH_IMG: [[u8; SLOT_SIZE]; 7] = [[0; SLOT_SIZE]; 7];   // measured crouch slots (per 47)
static mut SAVED_IMG: [[u8; SLOT_SIZE]; 7] = [[0; SLOT_SIZE]; 7];    // the stock slots replaced while crouching
static mut IMG_READY: bool = false;                                    // CROUCH_IMG belongs to HERO

/// Measure the crouch clips into CROUCH_IMG with the engine's slot set-up (vfunc 0x80c). Each slot is put back to its
/// stock bytes right after, so nothing changes until the key is held.
unsafe fn measure_slots(h: usize) {
    let init: unsafe extern "thiscall" fn(usize, usize, u32) = core::mem::transmute(u32at(u32at(h) + 0x80c));
    for (i, (off, _)) in SLOTS.iter().enumerate().skip(1) {
        let slot = h + off;
        let stock = core::ptr::read_unaligned(slot as *const [u8; SLOT_SIZE]);
        (slot as *mut u32).write_unaligned(CROUCH_H[i]);
        init(h, slot, 1);
        CROUCH_IMG[i] = core::ptr::read_unaligned(slot as *const [u8; SLOT_SIZE]);
        core::ptr::write_unaligned(slot as *mut [u8; SLOT_SIZE], stock);
    }
    IMG_READY = true;
    CROUCH_DBG.fetch_or(1 << 17, SeqCst);
}

/// A clip of 47's set by name, found from a known clip's handle: the set's clip records sit contiguously in memory,
/// 0x8c bytes each (the 132-byte file record + 8), name inline at +0 - so walk both ways from the anchor. Needed because
/// hero vfunc 0x690 (-> 0x47c: searches the anim sets at hero +0xd6 / +0xd2) can't find 47's clips in every level
/// after set-up (C4_1: +0xd6 is 0 and +0xd2 is another set, even "Sneak_Ambient" -> 0; 2026-11-30).
pub(crate) unsafe fn find_clip(anchor: usize, name: &[u8]) -> u32 {
    if !ok(anchor, 0x8c) { return 0; }
    for dir in [1isize, -1] {
        let mut p = anchor as isize;
        for _ in 0..1024 {
            let a = p as usize;
            if !ok(a, 0x8c) || !(*(a as *const u8)).is_ascii_alphabetic() { break; }   // left the array
            let mut same = true;
            for (i, &c) in name.iter().enumerate() {
                if *((a + i) as *const u8) != c { same = false; break; }
                if c == 0 { break; }
            }
            if same { return a as u32; }
            p += dir * 0x8c;
        }
    }
    0
}

#[no_mangle]
pub extern "system" fn c47menu_crouch() -> usize { CROUCH_DBG.load(SeqCst) | (CROUCH_ON.load(SeqCst) << 24) }

/// Set-up identity of 47 (c47turn clips(): the stairs slot's handle, nobody rewrites it). The same 47 address after a
/// restart / load gets a new set-up and new clip handles (c47turn 8ac20b7), so the handles are keyed on both.
unsafe fn setup_key(h: usize) -> usize { if ok(h, 0x1f65) { u32at(h + 0x1f61) } else { 0 } }

/// CROUCH_ON / the handles are left over from another 47 or another set-up of him (new level / restart / load): the
/// press should crouch, not release, and the old handles must not be written into his slots.
pub(crate) unsafe fn crouch_stale() -> bool {
    match &NAV { Some(nv) => { let h = hero(nv); h != 0 && (h != HERO || setup_key(h) != HERO_KEY) } None => false }
}

/// Game thread (window hook). true = engaged / released; false = nothing done (no 47, no clips).
pub(crate) unsafe fn crouch_set(on: bool) -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let h = hero(nv);
    if !on {
        if CROUCH_ON.swap(0, SeqCst) == 0 { return false; }
        if h != 0 && h == HERO && ok(h, 0x3040) && setup_key(h) == HERO_KEY {
            for (i, (off, _)) in SLOTS.iter().enumerate() {
                if u32at(h + off) as u32 != CROUCH_H[i] { continue; }
                if IMG_READY && i > 0 {
                    core::ptr::write_unaligned((h + off) as *mut [u8; SLOT_SIZE], SAVED_IMG[i]);
                } else {
                    ((h + off) as *mut u32).write_unaligned(SAVED_H[i]);
                }
            }
            if !SNEAK_BEFORE {
                let st = (h + 0x3034) as *mut u32; st.write_unaligned(st.read_unaligned() & !SNEAK_BIT);
            }
        }
        return true;
    }
    if h == 0 || !ok(h, 0x3040) || ((h + 0x3024) as *const i32).read_unaligned() <= 0 { return false; }
    // still on from another 47 / set-up (its key-up never came: a load in between): forget it, his slots are new
    if CROUCH_ON.load(SeqCst) == 1 { if crouch_stale() { CROUCH_ON.store(0, SeqCst); } else { return false; } }
    CROUCH_DBG.fetch_add(1, SeqCst);
    let key = setup_key(h);
    if h != HERO || key != HERO_KEY {                                 // a new 47 or set-up (level start / restart / load): look up again
        // walk 47's clip array from his own Sneak_Ambient (always in the slot); the engine lookup as a fallback
        let anchor = u32at(h + 0x1001);
        let find: unsafe extern "thiscall" fn(usize, *const u8) -> u32 = core::mem::transmute(u32at(u32at(h) + 0x690));
        for (i, (_, nm)) in SLOTS.iter().enumerate() {
            let c = find_clip(anchor, nm);
            CROUCH_H[i] = if c != 0 { c } else { find(h, nm.as_ptr()) };
        }
        HERO = h; HERO_KEY = key;
        IMG_READY = false;
    }
    if CROUCH_H.iter().any(|&x| x == 0) { CROUCH_DBG.fetch_or(1 << 16, SeqCst); return false; }
    if CROUCH_SLOT_DATA.load(SeqCst) != 0 && !IMG_READY { measure_slots(h); }
    for (i, (off, _)) in SLOTS.iter().enumerate() {
        SAVED_H[i] = u32at(h + off) as u32;
        if IMG_READY && i > 0 {
            SAVED_IMG[i] = core::ptr::read_unaligned((h + off) as *const [u8; SLOT_SIZE]);
            core::ptr::write_unaligned((h + off) as *mut [u8; SLOT_SIZE], CROUCH_IMG[i]);
        } else {
            ((h + off) as *mut u32).write_unaligned(CROUCH_H[i]);
        }
    }
    let st = (h + 0x3034) as *mut u32; let v = st.read_unaligned();
    SNEAK_BEFORE = v & SNEAK_BIT != 0;
    st.write_unaligned(v | SNEAK_BIT);
    CROUCH_ON.store(1, SeqCst);
    CROUCH_DBG.fetch_add(1 << 8, SeqCst);
    true
}
