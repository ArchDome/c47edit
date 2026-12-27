//! c47menu: native UI prototype - our text as a real engine object on the main menu instead of an OpenGL overlay
//! (tasks/notes/ui-native.md). ini [Menu] NativeVersionText=1 (default on; 0 = off), [Menu] VersionText=<text>
//! (build_mod writes "Remastered and Restored v<mod/VERSION>").
//!
//! How the stock main menu is built (scratch tree dump, tasks/notes/ui-native.md): Intro.zip is a scene whose
//! ZWindows root holds a StateController (vtable 0xfeb5e38) with one window per state (vtable 0xfeb41c8: StateIntro =
//! the main menu, StateMain, StateSelectLevel, StateNewGame, ...). StateIntro's children are ZBUTTONs (command id at
//! +0xb4: Quit 1, Options 2, Start game 3, Credits 6), each with a ZCHAROBJ "ZTEXT" label, and the build label "b192"
//! (ZCHAROBJ at 630,40). Fonts are ZTTFONT objects (vtable 0xfebbfcc) named NewTimesRomanItalic18 / ...20.
//!
//! Creating a text at runtime is what the game's own HUD code does (HitmanDlc 0xfd13930, IngameDisplay's headers):
//!   child = window->vfunc 0x444(name, "ZCHAROBJ", 0)   ; window classes only (slot = 0xfd6c5f0, ret 0xc): looks the
//!                                                         ; class up by name (scene vfunc 0xe0), makes one, attaches it
//!   child->0x294() ; child[+0x3c] |= 0x80000 ; child->0x25c(1,0,0,0)
//!   child->0x4d4(font, 0, 0)     ; ZCHAROBJ font at +0x20f (ret 0xc)
//!   child->0x4e0(text, 0)        ; raw text, copied to +0x10b (ret 8)  (0x4e4(section, key, 0) = localised text)
//!   child->0x14c(&[x, y, z])     ; position relative to the parent, 640x480 layout units (ret 4)
//!   child->0x488(0x00bbggrr)     ; colour at +0xb7 (ret 4); the menu's own labels use 0xa0b1b8
//! Careful: on geometry classes (ZCHAROBJ, MousePointer) slot 0x444 is a different 4-argument function - the parent's
//! slot is checked against 0xfd6c5f0 before the call.
//!
//! Trigger: the main menu state's StartState (Intro vtable 0xfeb5044 slot 0x58 = 0xfd21780, game thread, every time
//! the main menu page starts - the scene is fully loaded then). Renderer-independent (no SwapBuffers / OpenGL).
//! Also Intro's Activate (slot 0x84 = 0xfd21400, StartState ends with this->0x84(1)): back from Options,
//! OptionsScreen.zip is popped and Intro.zip loaded again, but the Intro state object lives on and gets NO new
//! StartState, only Activate (playtest 015: the text was missing after Options). The window is the state's own
//! ([this+8], the StateIntro of the scene now shown), not the first one in the object table.
//! Idempotent: a StateIntro window that already holds our "RRVersion" child is left alone; a new Intro scene gets a
//! new one with the new window.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_INTRO: usize = 0x0feb_5044;          // Intro.cpp state (main menu logic)
const SLOT_START: usize = 0x58;               // StateBase: StartState (FUN_0fd26700: event 0 -> 0x58, 1 -> 0x5c)
const INTRO_START_FN: usize = 0x0fd2_1780;
const SLOT_ACTIVATE: usize = 0x84;            // Intro: Activate(show) (0xfd21400; StartState ends with this->0x84(1))
const INTRO_ACT_FN: usize = 0x0fd2_1400;
const VT_STATEWIN: usize = 0x0feb_41c8;       // state windows (StateIntro, StateMain, ...)
const WIN_CREATE_FN: usize = 0x0fd6_c5f0;     // window vfunc 0x444 = create child by class name
const VT_CHAROBJ: usize = 0x0feb_4b48;
const VT_TTFONT: usize = 0x0feb_bfcc;

static NV_ON: AtomicUsize = AtomicUsize::new(0);
static NV_ORIG: AtomicUsize = AtomicUsize::new(0);
static NV_OBJ: AtomicUsize = AtomicUsize::new(0);         // the last text object made
static NV_WIN: AtomicUsize = AtomicUsize::new(0);         // the StateIntro window it was made in
static NV_MADE: AtomicUsize = AtomicUsize::new(0);        // tests: objects made | StartState calls << 16
static NV_ACT_ORIG: AtomicUsize = AtomicUsize::new(0);
static NV_ACTS: AtomicUsize = AtomicUsize::new(0);         // tests: Activate calls
static mut NV_TEXT: [u8; 96] = [0; 96];

/// Test export: the text object (0 = none yet); `out` (16 bytes) gets [made count, StartState calls, window, font].
#[no_mangle]
pub extern "system" fn c47menu_nv_text(out: *mut u32) -> usize {
    let m = NV_MADE.load(SeqCst);
    unsafe {
        if !out.is_null() {
            *out = (m & 0xffff) as u32; *out.add(1) = ((m >> 16) | (NV_ACTS.load(SeqCst) << 16)) as u32; *out.add(2) = NV_WIN.load(SeqCst) as u32;
            let o = NV_OBJ.load(SeqCst);
            *out.add(3) = if o != 0 && ok(o, 0x213) { u32at(o + 0x20f) as u32 } else { 0 };
        }
    }
    NV_OBJ.load(SeqCst)
}

fn name_is(nm: usize, s: &[u8]) -> bool {
    unsafe { ok(nm, s.len()) && core::slice::from_raw_parts(nm as *const u8, s.len()) == s }
}

unsafe extern "thiscall" fn nv_start(this: usize) {
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(NV_ORIG.load(SeqCst));
    orig(this);
    NV_MADE.fetch_add(1 << 16, SeqCst);
    nv_build(this);
    crate::saves_menu::sm_build(this);                       // saves_menu.rs: the "Load game" button (Q52)
}

unsafe extern "thiscall" fn nv_activate(this: usize, a: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(NV_ACT_ORIG.load(SeqCst));
    orig(this, a);
    NV_ACTS.fetch_add(1, SeqCst);
    nv_build(this);
    crate::saves_menu::sm_build(this);                       // saves_menu.rs: the "Load game" button (Q52)
}

/// Game thread: make the text in the shown StateIntro window (once per window).
unsafe fn nv_build(state: usize) {
    let Some(nv) = &NAV else { return };
    let (vt_win, vt_char, vt_font) = (rl(nv, VT_STATEWIN), rl(nv, VT_CHAROBJ), rl(nv, VT_TTFONT));
    let (mut win, mut font, mut ours) = (0usize, 0usize, false);
    // the state's own window (state +8; Intro's StartState draws into [this+8]): the one of THIS scene - after
    // Options the old Intro.zip's windows may still be in the object table
    if ok(state + 8, 4) {
        let w = u32at(state + 8);
        if w != 0 && ok(w, 0x48) && u32at(w) == vt_win && name_is(u32at(w + 0x34), b"StateIntro\0") { win = w; }
    }
    for_objects(nv, &mut |o| {
        let vt = u32at(o);
        if vt == vt_win && win == 0 && name_is(u32at(o + 0x34), b"StateIntro\0") { win = o; }
        else if vt == vt_font && font == 0 && name_is(u32at(o + 0x34), b"NewTimesRomanItalic18\0") { font = o; }
    });
    if win == 0 { return; }
    if font == 0 {                                             // fallback: the font of a label in that window
        for_objects(nv, &mut |o| {
            if font == 0 && u32at(o) == vt_char && ok(o, 0x213) && u32at(o + 0x44) != 0 {
                let p = u32at(o + 0x44);
                if p == win || (ok(p, 0x48) && u32at(p + 0x44) == win) { font = u32at(o + 0x20f); }
            }
        });
    }
    for_objects(nv, &mut |o| {                                 // already made in this window?
        if !ours && u32at(o) == vt_char && u32at(o + 0x44) == win && name_is(u32at(o + 0x34), b"RRVersion\0") { ours = true; }
    });
    if ours || font == 0 || !ok(font, 4) { return; }
    let vt = u32at(win);
    if !ok(vt + 0x444, 4) || u32at(vt + 0x444) != rl(nv, WIN_CREATE_FN) { return; }   // not a window class: different 0x444
    let slot = |o: usize, off: usize| u32at(u32at(o) + off);
    let create: unsafe extern "thiscall" fn(usize, *const u8, *const u8, usize) -> usize = core::mem::transmute(u32at(vt + 0x444));
    let c = create(win, b"RRVersion\0".as_ptr(), b"ZCHAROBJ\0".as_ptr(), 0);
    if c == 0 || !ok(c, 0x217) || u32at(c) != vt_char { return; }
    let f0: unsafe extern "thiscall" fn(usize) = core::mem::transmute(slot(c, 0x294));
    f0(c);
    *((c + 0x3c) as *mut u32) |= 0x80000;
    let f4: unsafe extern "thiscall" fn(usize, usize, usize, usize, usize) -> usize = core::mem::transmute(slot(c, 0x25c));
    f4(c, 1, 0, 0, 0);
    let set_font: unsafe extern "thiscall" fn(usize, usize, usize, usize) -> u8 = core::mem::transmute(slot(c, 0x4d4));
    set_font(c, font, 0, 0);
    let set_text: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u8 = core::mem::transmute(slot(c, 0x4e0));
    set_text(c, core::ptr::addr_of!(NV_TEXT) as *const u8, 0);
    let pos: [f32; 3] = [12.0, 462.0, 0.0];                  // bottom left of the 640x480 page
    let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(slot(c, 0x14c));
    set_pos(c, pos.as_ptr());
    let set_col: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(slot(c, 0x488));
    set_col(c, 0x00a0_b1b8);
    NV_OBJ.store(c, SeqCst); NV_WIN.store(win, SeqCst);
    NV_MADE.fetch_add(1, SeqCst);
}

/// At start: ini [Menu] NativeVersionText / VersionText; hook Intro's StartState slot (checked: it still holds this
/// game version's function). Needs NAV (MenuKeys, default on).
pub(crate) unsafe fn nv_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let (gpi, gps) = (export(k, b"GetPrivateProfileIntA"), export(k, b"GetPrivateProfileStringA"));
    if gpi == 0 || gps == 0 || NAV.is_none() { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Menu\0".as_ptr(), b"NativeVersionText\0".as_ptr(), 1, ini) == 0 { return; }
    let s: FnGetPrivateProfileStringA = core::mem::transmute(gps);
    let t = &mut *core::ptr::addr_of_mut!(NV_TEXT);
    s(b"Menu\0".as_ptr(), b"VersionText\0".as_ptr(), b"Remastered and Restored\0".as_ptr(), t.as_mut_ptr(), 95, ini);
    let site = rb(VT_INTRO + SLOT_START, PREF_BASE, dlc);
    let o = (site as *const u32).read_unaligned() as usize;
    if o != rb(INTRO_START_FN, PREF_BASE, dlc) { return; }     // unknown version
    NV_ORIG.store(o, SeqCst);
    if write(site as *mut u8, &(nv_start as usize as u32).to_le_bytes(), vprot, fic) { NV_ON.store(1, SeqCst); }
    let site = rb(VT_INTRO + SLOT_ACTIVATE, PREF_BASE, dlc);
    let o = (site as *const u32).read_unaligned() as usize;
    if o != rb(INTRO_ACT_FN, PREF_BASE, dlc) { return; }
    NV_ACT_ORIG.store(o, SeqCst);
    write(site as *mut u8, &(nv_activate as usize as u32).to_le_bytes(), vprot, fic);
}
