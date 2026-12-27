//! c47menu: the in-mission laptop reopens on the page you left it on (owner, 2026-12-02; ini [Menu] LaptopRemember=1).
//!
//! The laptop's start (HitmanDlc 0x0fd2dcb0) reads the GLOBAL store's string `sStateOverride` (store vfunc 0xb0(name, 2)),
//! looks that state up by name (laptop vfunc 0x494), switches to it (vfunc 0x4a0) and deletes the value (vfunc
//! 0xc0(name, 0)). LevelControl uses it for ShowStatus (= "StateDebriefingBase", 0x0fd06e00: store vfunc 0x44(name,
//! value, 0xd), 3 stack args - checked in the disassembly). So: while the in-mission laptop is up, the worker notes the
//! shown page (a shown object whose name starts with "State", not StateExit); when it closes, the game thread (the
//! SwapBuffers hook) writes that name as sStateOverride; the next open starts there. A new mission (new CUI) deletes
//! it again. "In-mission" = the mission's CUI was updating within 1.5 s before the laptop came up (the briefing laptop
//! before a mission is left alone). OpenGL only (the write runs in the SwapBuffers hook).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static LP_ON: AtomicUsize = AtomicUsize::new(0);
static LP_AT: AtomicUsize = AtomicUsize::new(0);
static LP_WAS_UP: AtomicUsize = AtomicUsize::new(0);
static LP_IN_MISSION: AtomicUsize = AtomicUsize::new(0);
static LP_HAVE: AtomicUsize = AtomicUsize::new(0);
static LP_SET: AtomicUsize = AtomicUsize::new(0);           // 1 = write sStateOverride on the game thread
static LP_CLEAR: AtomicUsize = AtomicUsize::new(0);         // 1 = delete it
static LP_CUI: AtomicUsize = AtomicUsize::new(0);
static LP_CUI_FR: AtomicUsize = AtomicUsize::new(0);
static LP_CUI_AT: AtomicUsize = AtomicUsize::new(0);        // when CUI_FRAMES last moved
static LP_WRITES: AtomicUsize = AtomicUsize::new(0);        // tests: overrides written | cleared << 16
static mut LP_NAME: [u8; 48] = [0; 48];

pub(crate) fn lp_init(on: bool) { LP_ON.store(on as usize, SeqCst); }
/// Test export: the remembered page name copied to `out` (48 bytes); returns its length | writes << 8.
#[no_mangle]
pub extern "system" fn c47menu_laptop_page(out: *mut u8) -> usize {
    unsafe {
        let n = (*core::ptr::addr_of!(LP_NAME)).iter().position(|&c| c == 0).unwrap_or(48);
        if !out.is_null() { for i in 0..48 { *out.add(i) = LP_NAME[i]; } }
        n | (LP_WRITES.load(SeqCst) & 0xffffff) << 8
    }
}

/// Worker, every tick.
pub(crate) unsafe fn lp_tick(now: u32) {
    if LP_ON.load(SeqCst) == 0 { return; }
    let fr = CUI_FRAMES.load(SeqCst);
    if fr != LP_CUI_FR.swap(fr, SeqCst) { LP_CUI_AT.store(now as usize, SeqCst); }
    let cui = CUI_PTR.load(SeqCst);
    if cui != 0 && LP_CUI.swap(cui, SeqCst) != cui {             // a new mission: forget the page
        LP_HAVE.store(0, SeqCst); LP_SET.store(0, SeqCst); LP_CLEAR.store(1, SeqCst);
    }
    if now.wrapping_sub(LP_AT.load(SeqCst) as u32) < 150 { return; }
    LP_AT.store(now as usize, SeqCst);
    let up = laptop_up();
    let was = LP_WAS_UP.swap(up as usize, SeqCst) != 0;
    if up && !was { LP_IN_MISSION.store((now.wrapping_sub(LP_CUI_AT.load(SeqCst) as u32) < 1500 && cui != 0) as usize, SeqCst); }
    if up && LP_IN_MISSION.load(SeqCst) != 0 {
        let Some(nv) = &NAV else { return };
        let mut best = [0u8; 48];
        if lp_page_state(nv, &mut best) != 0 { LP_NAME = best; LP_HAVE.store(1, SeqCst); }
    }
    if was && !up && LP_IN_MISSION.load(SeqCst) != 0 && LP_HAVE.load(SeqCst) != 0 { LP_SET.store(1, SeqCst); }
}

/// An object's name (its +0x34 string), at most 47 bytes.
unsafe fn obj_name<'a>(o: usize) -> Option<&'a [u8]> {
    if !ok(o, 0x38) { return None; }
    let nm = u32at(o + 0x34);
    if !ok(nm, 1) { return None; }
    let mut n = 0; while n < 47 && ok(nm + n, 1) && *((nm + n) as *const u8) != 0 { n += 1; }
    Some(core::slice::from_raw_parts(nm as *const u8, n))
}

/// A name that is safe to write as sStateOverride: a page's ZWINGROUP_LaptopState "...Base" state (its enter shows the
/// title and goes on to the page). Playtest 017 crash: the old scan took the first SHOWN object named "State*", which
/// can be the laptop's root StateMain (ZWINGROUP_StateMain, start state StateICAGreeting, exit state StateExit). Switched
/// to as a page (StateController 0x0fd2db10 pushstate: old->0x88 exit, current = new, new->0x84 enter), StateMain's enter
/// (0x0fd39880) goes to StateICAGreeting by name; that switch calls the still-current StateMain's exit (0x0fd399d0),
/// which goes to StateExit, whose switch calls StateMain's exit again... endless (stack overflow, HitmanDlc +0x1be54d,
/// loop +0x66b80 / +0x799f0 / +0x6db54 / +0x6db01). A bare page (StateDebriefing without its Base) opened blank.
pub(crate) fn lp_safe(s: &[u8]) -> bool {
    s.len() > 9 && s.starts_with(b"State") && s.ends_with(b"Base") && s != b"StateBackgroundBase" && s != b"StateBackGroundBase"
}

/// The page the laptop is on, as the name of its "<page>Base" state (0 = none: greeting / root only, nothing kept).
/// Measured on C1_4's laptop (scratch lap_probe.py): the SHOWN "State*" objects are always StateMain (first in the
/// object table: what the old scan kept), StateBackgroundBase, and the page itself (StateMission, StateTarget,
/// StateEquipment...); the "<page>Base" states (ZWINGROUP_LaptopState, which show the title and go on to the page)
/// are never shown. So: a shown "State*" object X for which an object "XBase" exists -> "XBase".
unsafe fn lp_page_state(nv: &Nav, out: &mut [u8; 48]) -> usize {
    let mut cand = [[0u8; 48]; 4]; let mut cn = [0usize; 4]; let mut nc = 0usize;
    let mut bases = [0usize; 32]; let mut nb = 0usize;              // name pointers of every "...Base" object
    for_objects(nv, &mut |o| {
        let Some(s) = obj_name(o) else { return };
        if s.len() < 6 || s.len() > 42 || !s.starts_with(b"State") { return; }
        if s.ends_with(b"Base") { if nb < 32 { bases[nb] = o; nb += 1; } return; }
        if u32at(o + 0x3c) & SHOWN != 0 && nc < 4 && s != b"StateMain" && s != b"StateExit" {
            cand[nc][..s.len()].copy_from_slice(s); cn[nc] = s.len(); nc += 1;
        }
    });
    for i in 0..nc {
        let n = cn[i];
        let mut want = [0u8; 48]; want[..n].copy_from_slice(&cand[i][..n]); want[n..n + 4].copy_from_slice(b"Base");
        if !lp_safe(&want[..n + 4]) { continue; }
        if bases[..nb].iter().any(|&b| obj_name(b) == Some(&want[..n + 4])) { *out = want; return n + 4; }
    }
    0
}

static MR_MAP: AtomicUsize = AtomicUsize::new(0);
static MR_LAP: AtomicUsize = AtomicUsize::new(0);
static MR_COUNT: AtomicUsize = AtomicUsize::new(0);          // tests: map key presses turned into the laptop on its map page
static MR_INV: AtomicUsize = AtomicUsize::new(0);            // tests: inventory key (I) presses turned into the laptop
static MR_INV_VK: AtomicUsize = AtomicUsize::new(0);         // the LaptopInventoryKey VK the cached scan code is for
static MR_INV_SC: AtomicUsize = AtomicUsize::new(0);         // its scan code (bit 8 = extended), 0 = none
static MR_HELD: AtomicUsize = AtomicUsize::new(0);           // bit 0 map, bit 1 inventory: its key-down was redirected
/// The camera's LaptopInventoryKey (camera.rs INV_KEY, a VK; options can rebind it) as a scan code, bit 8 = extended.
unsafe fn inv_scan() -> usize {
    let vk = INV_KEY.load(SeqCst);
    if vk == 0 { return 0; }
    if MR_INV_VK.load(SeqCst) != vk {
        let mv = export(module(b"user32.dll"), b"MapVirtualKeyA");
        let sc = if mv == 0 { 0 } else {
            let f: unsafe extern "system" fn(u32, u32) -> u32 = core::mem::transmute(mv);
            let c = f(vk as u32, 4) as usize;                     // MAPVK_VK_TO_VSC_EX: 0xe0xx for extended keys
            (c & 0xff) | if c >> 8 == 0xe0 || c >> 8 == 0xe1 { 0x100 } else { 0 }
        };
        MR_INV_SC.store(sc, SeqCst); MR_INV_VK.store(vk, SeqCst);
    }
    MR_INV_SC.load(SeqCst)
}
/// mouse_turn.rs cfg_reload (a rebind on the stock key list): map_redirect reads both keys again.
pub(crate) fn mr_rescan() { MR_MAP.store(0, SeqCst); MR_LAP.store(0, SeqCst); }
/// Playtest 007: the stock ShowMap pushes the laptop scene with the variable ShowMapOnly set, and the map page then
/// overflowed the stack ("Unable to find room for Ground", StateLocation.cpp:326, HitmanDlc+0x1be54d) - the game died.
/// The map key (and the pad's D-pad down) is turned into the ShowLaptop key instead, with sStateOverride = StateLocationBase
/// written first: the laptop opens on its map page the way LaptopRemember reopens a page (no ShowMapOnly). Window hook,
/// game thread: key messages of the ShowMap scan code in a mission -> Some(the message's lParam with ShowLaptop's code).
/// The camera's laptop inventory key (LaptopInventoryKey, I) goes the same way, without the page override (the laptop
/// opens where it would on its own key). Playtest 042 ("pressing I doesn't bring up the laptop"): it used to be posted as a
/// new WM_KEYDOWN with no virtual key (camera.rs cam_key), which never opened the laptop; rewritten in place like the map key
/// it reaches the game as the ShowLaptop key itself.
unsafe fn mr_load() {
    if MR_MAP.load(SeqCst) == 0 {                                // Hitman.cfg's scan codes, read once (ShowMap, ShowLaptop)
        let (m, l) = (cfg_scan(b"\"ShowMap\""), cfg_scan(b"\"ShowLaptop\""));
        MR_MAP.store(if m > 0 { m } else { 0xffff }, SeqCst); MR_LAP.store(if l > 0 { l } else { 0xffff }, SeqCst);
    }
}
/// laptop.rs LaptopSpace: a key-down (not a repeat) that opens the laptop in a mission - ShowLaptop, ShowMap or the
/// inventory key, from the keyboard or the pad (its posts carry the same scan codes) - with no laptop and no menu up.
pub(crate) unsafe fn opens_laptop(msg: u32, lp: isize) -> bool {
    if msg != 0x0100 || lp & (1 << 30) != 0 || laptop_up() { return false; }
    if match &NAV { Some(nv) => pointer(nv).is_some(), None => true } { return false; }
    mr_load();
    let sc = ((lp as usize >> 16) & 0xff) | if (lp as usize >> 24) & 1 != 0 { 0x100 } else { 0 };
    let (map, lap, inv) = (MR_MAP.load(SeqCst), MR_LAP.load(SeqCst), inv_scan());
    [map, lap, inv].iter().any(|&k| k != 0 && k != 0xffff && k == sc)
}
pub(crate) unsafe fn map_redirect(msg: u32, lp: isize) -> Option<isize> {
    if !matches!(msg, 0x0100 | 0x0101) { return None; }
    mr_load();
    let (map, lap) = (MR_MAP.load(SeqCst), MR_LAP.load(SeqCst));
    if lap == 0xffff || lap == 0 { return None; }
    let sc = ((lp as usize >> 16) & 0xff) | if (lp as usize >> 24) & 1 != 0 { 0x100 } else { 0 };
    let is_map = map != 0xffff && map != 0 && map != lap && sc == map;
    let inv = if is_map || lp & crate::pad_game::PAD_TAG != 0 { 0 } else { inv_scan() };
    let is_inv = inv != 0 && inv != lap && sc == inv;
    if !is_map && !is_inv { return None; }
    // Antigravity 12-25: only the repeats / key-up of a press whose key-down was redirected become ShowLaptop's; a press
    // that began in a menu / the laptop stays M / I to its end (else its key-up went out as F1's: M stuck down)
    let bit = if is_map { 1usize } else { 2 };
    if !(msg == 0x0100 && lp & (1 << 30) == 0) {
        if MR_HELD.load(SeqCst) & bit == 0 { return None; }
        if msg == 0x0101 { MR_HELD.fetch_and(!bit, SeqCst); }
    } else {
        MR_HELD.fetch_and(!bit, SeqCst);
        let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
        if menu || laptop_up() { return None; }
        if is_inv { MR_INV.fetch_add(1, SeqCst); MR_HELD.fetch_or(bit, SeqCst); }
        let ext = if lap & 0x100 != 0 { 1isize << 24 } else { 0 };
        if is_inv { return Some((lp & !(0xff << 16) & !(1isize << 24)) | ((lap as isize & 0xff) << 16) | ext); }
        let Some(nv) = &NAV else { return None };
        let mgr = msg_mgr(nv);
        if mgr == 0 { return None; }
        let g: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x2c));
        let st = g(mgr);
        if !ok(st, 8) { return None; }
        let set: unsafe extern "thiscall" fn(usize, *const u8, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(st) + 0x44));
        // the Base state (title, hand/zoom buttons, floor list, then the page): the bare StateLocation opened a map
        // without any of them (test_laptop_remember screenshots, playtest 017)
        set(st, b"sStateOverride\0".as_ptr(), b"StateLocationBase\0".as_ptr(), 0xd);
        MR_COUNT.fetch_add(1, SeqCst);
        MR_HELD.fetch_or(bit, SeqCst);
    }
    let ext = if lap & 0x100 != 0 { 1isize << 24 } else { 0 };
    Some((lp & !(0xff << 16) & !(1isize << 24)) | ((lap as isize & 0xff) << 16) | ext)
}
/// Test export: map key presses redirected to the laptop's map page.
#[no_mangle]
pub extern "system" fn c47menu_map_redirects() -> usize { MR_COUNT.load(SeqCst) }
/// Test export: inventory key (LaptopInventoryKey) presses turned into ShowLaptop | its scan code << 16.
#[no_mangle]
pub extern "system" fn c47menu_inv_redirects() -> usize { MR_INV.load(SeqCst) & 0xffff | unsafe { inv_scan() } << 16 }

// ---- test exports (tools/tests/test_laptop_remember.py). The harness cannot open the IN-MISSION laptop (posted ShowLaptop
// keys do nothing there, and pushing the laptop scene ourselves stops the lockstep frames), so the test loads the
// laptop scene itself and drives the same sStateOverride path the in-mission reopen uses.
static mut LP_T_STATE: [u8; 48] = [0; 48];
/// Test export: the page LaptopRemember would keep right now (lp_page_state) copied to `out` (48 bytes); its length.
#[no_mangle]
pub extern "system" fn c47menu_laptop_cur(out: *mut u8) -> usize {
    unsafe {
        let Some(nv) = &NAV else { return 0 };
        let mut b = [0u8; 48];
        let n = lp_page_state(nv, &mut b);
        if !out.is_null() { for i in 0..48 { *out.add(i) = b[i]; } }
        n
    }
}
/// Test export: a state name for c47menu_laptop_test_go mode 1 (unchecked, e.g. the old scan's "StateMain").
#[no_mangle]
pub extern "system" fn c47menu_laptop_test_state(state: *const u8) -> usize {
    unsafe {
        if state.is_null() { return 0; }
        let st = &mut *core::ptr::addr_of_mut!(LP_T_STATE);
        for i in 0..47 { st[i] = *state.add(i); st[47] = 0; if st[i] == 0 { break; } }
        1
    }
}
/// Test export, run on the game thread at the start of a frame (headless game_thread_call): write sStateOverride the
/// way lp_frame does. mode 0 = the page lp_page_state keeps now, through the lp_safe gate (the fixed path);
/// mode 1 = the c47menu_laptop_test_state name, unchecked. The laptop's StateController applies it on its next update
/// (0x0fd2dcb0). Returns the written name's length (0 = nothing written).
#[no_mangle]
pub extern "system" fn c47menu_laptop_test_go(mode: usize) -> usize {
    unsafe {
        let Some(nv) = &NAV else { return 0 };
        let mut b = [0u8; 48];
        let n = if mode == 1 {
            b = *core::ptr::addr_of!(LP_T_STATE); b.iter().position(|&c| c == 0).unwrap_or(47)
        } else {
            let n = lp_page_state(nv, &mut b);
            if n == 0 || !lp_safe(&b[..n]) { return 0; }
            n
        };
        if n == 0 { return 0; }
        let mgr = msg_mgr(nv);
        if mgr == 0 { return 0; }
        let g: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x2c));
        let st = g(mgr);
        if !ok(st, 8) { return 0; }
        let set: unsafe extern "thiscall" fn(usize, *const u8, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(st) + 0x44));
        set(st, b"sStateOverride\0".as_ptr(), b.as_ptr(), 0xd);
        n
    }
}

/// SwapBuffers hook (game thread): write / delete sStateOverride in the global store.

pub(crate) unsafe fn lp_frame() {
    if LP_ON.load(SeqCst) == 0 || (LP_SET.load(SeqCst) == 0 && LP_CLEAR.load(SeqCst) == 0) { return; }
    let Some(nv) = &NAV else { return };
    let mgr = msg_mgr(nv);
    if mgr == 0 { return; }
    let g: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x2c));
    let st = g(mgr);
    if !ok(st, 8) { return; }
    if LP_CLEAR.swap(0, SeqCst) != 0 {
        let del: unsafe extern "thiscall" fn(usize, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(st) + 0xc0));
        del(st, b"sStateOverride\0".as_ptr(), 0);
        LP_WRITES.fetch_add(1 << 16, SeqCst);
    }
    let name: [u8; 48] = *core::ptr::addr_of!(LP_NAME);
    let nl = name.iter().position(|&c| c == 0).unwrap_or(48);
    if LP_SET.swap(0, SeqCst) != 0 && lp_safe(&name[..nl]) {
        let set: unsafe extern "thiscall" fn(usize, *const u8, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(st) + 0x44));
        set(st, b"sStateOverride\0".as_ptr(), core::ptr::addr_of!(LP_NAME) as *const u8, 0xd);
        LP_WRITES.fetch_add(1, SeqCst);
    }
}
