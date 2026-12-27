//! c47menu: field of view (owner, playtest 015: "an FOV slider in the graphics options"; 2026-12-20: "FOV sliders
//! separate between third person and first person" - their preference is 100 % third person, 125 % first person).
//! ini [Menu] FieldOfView (third person) and FirstPersonFov (first person) = 80..140 (% of each level's own view angle,
//! 100 = stock).
//!
//! How the camera gets its angle (scratch_un/fov_probe.py, cam_probe.py): the mission's 3D camera is the ZCAMERA
//! "Camera01" (vtable 0xfebd728); its +0x16e is the horizontal view angle in radians, which RenderOpenGL (0xfb98de8)
//! and RenderD3D (0xfba67b8) turn into the frustum (tan(angle / 2)). Writing it does not stick: every frame a camera
//! rig copies its own angle in with Camera01->vfunc 0x37c SetFov(double degrees) (0xfd50520: stores deg * pi / 180,
//! marks the camera dirty; caller 0xfce5f90). The levels differ (C1_4 / C2_1 67.4, C3_1 60), so the setting is a
//! scale, not a fixed angle: our SetFov (that slot of Camera01's class only) multiplies the incoming angle for
//! Camera01 (by name) outside cutscenes (skip_hint.rs cs_playing), by FirstPersonFov while the first-person view is
//! on (first_person.rs FP_ON == 2: the first-person view is Camera01 too), else by FieldOfView. Both renderers. (The
//! older first-person glFrustum scale in cursor_aim.rs, OpenGL only, is gone: this replaces it.)
//!
//! The controls: two native rows on the Graphics page (StateConfigDisplay, vtable 0xfeb5b88), under the mod's rows - a
//! ZBUTTON "RRFov" with the label "FOV, third person" (and "RRFpFov", "FOV, first person", one row lower) and the value ("100%", right-aligned at x 230 like the stock
//! values), made when the page shows (its Activate +0x84 = 0xfd2aef0). A click (or Enter on it: menu.rs walks
//! ZBUTTONs) steps +5 % (80 .. 140, then back to 80), through the page's button handler (+0x94 = 0xfd2afd0, ids near
//! 0xfa1; ours RRFOV_ID), applied at once and saved. A real slider is not there yet: the scene's cut "SliderLOD" (a
//! whole ZSlider) can be moved into the page (window vfunc 0x43c AttachChild) and works as a control, but its
//! pictures never get their texture (+0xd4 stays 0: never loaded, the parked copy is outside the drawn tree), so it
//! does not draw (tasks/notes/ui-native.md).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_CAM: usize = 0x0feb_d728;
const CAM_SETFOV_FN: usize = 0x0fd5_0520;
const VT_GFX: usize = 0x0feb_5b88;            // StateConfigDisplay (the Graphics page)
const GFX_ACT_FN: usize = 0x0fd2_aef0;
const GFX_BTN_FN: usize = 0x0fd2_afd0;
const VT_BUTTON: usize = 0x0feb_8be8;
const VT_CHAROBJ: usize = 0x0feb_4b48;
const VT_STATEWIN: usize = 0x0feb_41c8;
const WIN_CREATE_FN: usize = 0x0fd6_c5f0;
const RRFOV_ID: usize = 0x5246;               // "RF": not a page id
const RRFP_ID: usize = 0x524b;                // after native_rows' 0x5247..0x524a (options.rs GFX_ROWS): ids must not repeat
const ROW: (f32, f32) = (30.0, 391.0);        // the first row (menu 640x480): under the mod's rows (25 px apart), left column
// per row: button id, object name, label, ini key, row y
const ROWS: [(usize, &[u8], &[u8], &[u8], f32); 2] = [
    (RRFOV_ID, b"RRFov\0", b"FOV, third person\0", b"FieldOfView\0", ROW.1),
    (RRFP_ID, b"RRFpFov\0", b"FOV, first person\0", b"FirstPersonFov\0", ROW.1 + 25.0),
];

pub(crate) static FOV_PCT: AtomicUsize = AtomicUsize::new(100);          // third person
pub(crate) static FP_PCT: AtomicUsize = AtomicUsize::new(100);           // first person
fn pct_of(i: usize) -> &'static AtomicUsize { if i == 0 { &FOV_PCT } else { &FP_PCT } }
static FV_CAM_ORIG: AtomicUsize = AtomicUsize::new(0);
static FV_MAIN: AtomicUsize = AtomicUsize::new(0);           // Camera01 (checked by name once per object)
static FV_OTHER: AtomicUsize = AtomicUsize::new(0);          // the last other camera seen (InterfaceCamera ...)
static FV_LAST_IN: AtomicUsize = AtomicUsize::new(0);        // tests: last incoming angle x100 | applied x100 << 16
static FV_GFX_ORIG: AtomicUsize = AtomicUsize::new(0);
static FV_BTN_ORIG: AtomicUsize = AtomicUsize::new(0);
static FV_BTN: [AtomicUsize; 2] = [AtomicUsize::new(0), AtomicUsize::new(0)];     // our rows' buttons
static FV_VALUE: [AtomicUsize; 2] = [AtomicUsize::new(0), AtomicUsize::new(0)];   // their value texts
static FV_DBG: AtomicUsize = AtomicUsize::new(0);            // tests: page activations | rows made << 16 | clicks << 24
static mut FV_TEXT: [u8; 8] = [0; 8];
static mut FV_WPPS: usize = 0;

fn name_is(nm: usize, s: &[u8]) -> bool {
    unsafe { ok(nm, s.len()) && core::slice::from_raw_parts(nm as *const u8, s.len()) == s }
}

unsafe extern "thiscall" fn fv_setfov(this: usize, deg: f64) {
    let orig: unsafe extern "thiscall" fn(usize, f64) = core::mem::transmute(FV_CAM_ORIG.load(SeqCst));
    let fp = crate::first_person::FP_ON.load(SeqCst) == 2;
    let pct = if fp { FP_PCT.load(SeqCst) } else { FOV_PCT.load(SeqCst) };
    let mut d = deg;
    let kh = crate::keyhole::kh_fov();                   // keyhole peek: its own narrow angle (keyhole.rs)
    if (pct != 100 || kh.is_some()) && this != 0 && this != FV_OTHER.load(SeqCst) {
        if this != FV_MAIN.load(SeqCst) {
            if ok(this, 0x48) && name_is(u32at(this + 0x34), b"Camera01\0") { FV_MAIN.store(this, SeqCst); }
            else { FV_OTHER.store(this, SeqCst); }
        }
        if this == FV_MAIN.load(SeqCst) && !cs_playing() {
            d = deg * pct as f64 / 100.0;
            if d > 150.0 { d = 150.0; }
            if let Some(k) = kh { d = k; }
        }
    }
    FV_LAST_IN.store(((deg * 100.0) as usize & 0xffff) | ((d * 100.0) as usize & 0xffff) << 16, SeqCst);
    orig(this, d)
}

unsafe fn value_text(pct: usize) -> *const u8 {
    let t = &mut *core::ptr::addr_of_mut!(FV_TEXT);
    let mut n = 0;
    if pct >= 100 { t[n] = b'0' + (pct / 100) as u8; n += 1; }
    t[n] = b'0' + (pct / 10 % 10) as u8; n += 1;
    t[n] = b'0' + (pct % 10) as u8; n += 1;
    t[n] = b'%'; n += 1; t[n] = 0;
    t.as_ptr()
}

unsafe extern "thiscall" fn fv_gfx_activate(this: usize, a: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(FV_GFX_ORIG.load(SeqCst));
    orig(this, a);
    FV_DBG.fetch_add(1, SeqCst);
    fv_build(this);
    nr_gfx_build(this);                                         // native_rows.rs: HUD size, HUD, Centre dot, Post FX
}

unsafe extern "thiscall" fn fv_gfx_button(this: usize, b: usize, arg: usize) {
    if nr_gfx_click(b) { return; }                              // native_rows.rs' rows
    for i in 0..2 {
        if b != 0 && b == FV_BTN[i].load(SeqCst) && ok(b, 0xb8) && u32at(b + 0xb4) == ROWS[i].0 {
            let p = pct_of(i).load(SeqCst);
            fv_set(i, if p >= 140 { 80 } else { p + 5 });
            if let Some(nv) = &NAV { fv_retext(nv, i); }
            FV_DBG.fetch_add(1 << 24, SeqCst);
            return;
        }
    }
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) = core::mem::transmute(FV_BTN_ORIG.load(SeqCst));
    orig(this, b, arg)
}

/// A text object, child of `parent` (the menu's own look: a stock label's font, colour 0xa0b1b8).
unsafe fn make_text(nv: &Nav, parent: usize, name: &[u8], text: *const u8, font: usize, x: f32, y: f32) -> usize {
    let vt_char = rl(nv, VT_CHAROBJ);
    let slot = |o: usize, off: usize| u32at(u32at(o) + off);
    if slot(parent, 0x444) != rl(nv, WIN_CREATE_FN) { return 0; }
    let create: unsafe extern "thiscall" fn(usize, *const u8, *const u8, usize) -> usize = core::mem::transmute(slot(parent, 0x444));
    let c = create(parent, name.as_ptr(), b"ZCHAROBJ\0".as_ptr(), 0);
    if c == 0 || !ok(c, 0x217) || u32at(c) != vt_char { return 0; }
    let f4: unsafe extern "thiscall" fn(usize, usize, usize, usize, usize) -> usize = core::mem::transmute(slot(c, 0x25c));
    f4(c, 1, 0, 0, 0);
    *((c + 0x3c) as *mut u32) |= 0x80000;
    let set_font: unsafe extern "thiscall" fn(usize, usize, usize, usize) -> u8 = core::mem::transmute(slot(c, 0x4d4));
    set_font(c, font, 0, 0);
    let set_text: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u8 = core::mem::transmute(slot(c, 0x4e0));
    set_text(c, text, 0);
    let l4c0: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(slot(c, 0x4c0));
    l4c0(c, 1);
    let pos: [f32; 3] = [x, y, 0.0];
    let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(slot(c, 0x14c));
    set_pos(c, pos.as_ptr());
    let set_col: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(slot(c, 0x488));
    set_col(c, 0x00a0_b1b8);
    c
}

/// Row i's value text: new text, right-aligned at x 230 (its width is known once the text is set).
unsafe fn fv_retext(nv: &Nav, i: usize) {
    let pct = pct_of(i).load(SeqCst);
    let v = FV_VALUE[i].load(SeqCst);
    if v == 0 || !ok(v, 0x217) || u32at(v) != rl(nv, VT_CHAROBJ) { return; }
    let set_text: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u8 = core::mem::transmute(u32at(u32at(v) + 0x4e0));
    set_text(v, value_text(pct), 0);
    let w = 2.0 * f32at(v + 0x20);
    let pos: [f32; 3] = [230.0 - ROW.0 - w, 0.0, 0.0];             // relative to the button
    let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(u32at(u32at(v) + 0x14c));
    set_pos(v, pos.as_ptr());
}

/// Game thread, the Graphics page shows: our rows (once per page window), their values = FOV_PCT / FP_PCT.
unsafe fn fv_build(state: usize) {
    let Some(nv) = &NAV else { return };
    if !ok(state + 8, 4) || u32at(state) != rl(nv, VT_GFX) { return; }
    let win = u32at(state + 8);
    let (vt_win, vt_btn, vt_char) = (rl(nv, VT_STATEWIN), rl(nv, VT_BUTTON), rl(nv, VT_CHAROBJ));
    if win == 0 || !ok(win, 0x78) || u32at(win) != vt_win { return; }
    let (mut tmpl, mut font, mut ours) = (0usize, 0usize, [0usize; 2]);
    for_objects(nv, &mut |o| {
        let vt = u32at(o);
        if vt == vt_btn && ok(o, 0xf8) && u32at(o + 0x44) == win {
            let id = u32at(o + 0xb4);
            if id == ROWS[0].0 { ours[0] = o; } else if id == ROWS[1].0 { ours[1] = o; } else if tmpl == 0 { tmpl = o; }
        } else if vt == vt_char && font == 0 && ok(o, 0x217) && u32at(o + 0x44) == win { font = u32at(o + 0x20f); }
    });
    for i in 0..2 {
        if ours[i] != 0 { FV_BTN[i].store(ours[i], SeqCst); fv_retext(nv, i); continue; }
        if tmpl == 0 || font == 0 || !ok(font, 4) { return; }
        let slot = |o: usize, off: usize| u32at(u32at(o) + off);
        if slot(win, 0x444) != rl(nv, WIN_CREATE_FN) { return; }
        let create: unsafe extern "thiscall" fn(usize, *const u8, *const u8, usize) -> usize = core::mem::transmute(slot(win, 0x444));
        let b = create(win, ROWS[i].1.as_ptr(), b"ZBUTTON\0".as_ptr(), 0);
        if b == 0 || !ok(b, 0xf8) || u32at(b) != vt_btn { return; }
        nr_button_colours(b);                                   // colour sets (native_rows.rs; not the template's)
        make_text(nv, b, b"ZTEXT\0", ROWS[i].2.as_ptr(), font, 0.0, 0.0);
        let v = make_text(nv, b, b"RRFovValue\0", value_text(pct_of(i).load(SeqCst)), font, 170.0, 0.0);
        FV_VALUE[i].store(v, SeqCst);
        let b4: unsafe extern "thiscall" fn(usize, usize, usize, usize, usize) -> usize = core::mem::transmute(slot(b, 0x25c));
        b4(b, 1, 0, 0, 0);
        *((b + 0x3c) as *mut u32) |= 0x80000;
        let b4c0: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(slot(b, 0x4c0));
        b4c0(b, 0);
        ((b + 0xb4) as *mut u32).write_unaligned(ROWS[i].0 as u32);
        let pos: [f32; 3] = [ROW.0, ROWS[i].4, 0.0];
        let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(slot(b, 0x14c));
        set_pos(b, pos.as_ptr());
        FV_BTN[i].store(b, SeqCst);
        fv_retext(nv, i);
        FV_DBG.fetch_add(1 << 16, SeqCst);
    }
}

/// Row i's new value (0 third person, 1 first person): live (the next SetFov) and in c47menu.ini.
pub(crate) unsafe fn fv_set(i: usize, pct: usize) {
    let pct = pct.clamp(80, 140);
    pct_of(i).store(pct, SeqCst);
    if FV_WPPS != 0 {
        let w: unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32 = core::mem::transmute(FV_WPPS);
        let mut b = [0u8; 4]; let mut n = 0;
        if pct >= 100 { b[n] = b'1'; n += 1; }
        b[n] = b'0' + (pct / 10 % 10) as u8; n += 1; b[n] = b'0' + (pct % 10) as u8;
        w(b"Menu\0".as_ptr(), ROWS[i].3.as_ptr(), b.as_ptr(), core::ptr::addr_of!(INI) as *const u8);
    }
}

/// Test export: [0] third-person FOV % | page activations << 16, [1] rows made | clicks << 8, [2] the last SetFov
/// angle x100 | applied x100 << 16, [3] the third-person row's button, [4] its value text, and when `out` has room
/// (set | 0x1000_0000): [5] first-person FOV %, [6] its row's button, [7] its value text. `set` 80..140 sets the
/// third-person value, 0x100 + 80..140 the first-person one; others only read.
#[no_mangle]
pub extern "system" fn c47menu_fov_state(set: usize, out: *mut u32) -> usize {
    unsafe {
        let wide = set & 0x1000_0000 != 0;
        let set = set & 0x0fff_ffff;
        if (80..=140).contains(&set) { fv_set(0, set); }
        if (0x100 + 80..=0x100 + 140).contains(&set) { fv_set(1, set - 0x100); }
        if !out.is_null() {
            let d = FV_DBG.load(SeqCst);
            *out = (FOV_PCT.load(SeqCst) | (d & 0xffff) << 16) as u32;
            *out.add(1) = (d >> 16) as u32;
            *out.add(2) = FV_LAST_IN.load(SeqCst) as u32;
            *out.add(3) = FV_BTN[0].load(SeqCst) as u32;
            *out.add(4) = FV_VALUE[0].load(SeqCst) as u32;
            if wide {
                *out.add(5) = FP_PCT.load(SeqCst) as u32;
                *out.add(6) = FV_BTN[1].load(SeqCst) as u32;
                *out.add(7) = FV_VALUE[1].load(SeqCst) as u32;
            }
        }
    }
    FOV_PCT.load(SeqCst)
}

/// At start: ini [Menu] FieldOfView and FirstPersonFov (100); hook Camera01's class SetFov and the Graphics page's Activate and button
/// handler (each checked: this game version's function).
pub(crate) unsafe fn fv_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    FV_WPPS = export(k, b"WritePrivateProfileStringA");
    if gpi == 0 || NAV.is_none() { return; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let v = f(b"Menu\0".as_ptr(), b"FieldOfView\0".as_ptr(), 100, core::ptr::addr_of!(INI) as *const u8) as usize;
    FOV_PCT.store(v.clamp(80, 140), SeqCst);
    let v = f(b"Menu\0".as_ptr(), b"FirstPersonFov\0".as_ptr(), 100, core::ptr::addr_of!(INI) as *const u8) as usize;
    FP_PCT.store(v.clamp(80, 140), SeqCst);
    let sc = rb(VT_CAM + 0x37c, PREF_BASE, dlc);
    let oc = (sc as *const u32).read_unaligned() as usize;
    if oc == rb(CAM_SETFOV_FN, PREF_BASE, dlc) {
        FV_CAM_ORIG.store(oc, SeqCst);
        write(sc as *mut u8, &(fv_setfov as usize as u32).to_le_bytes(), vprot, fic);
    }
    let (sg, sb) = (rb(VT_GFX + 0x84, PREF_BASE, dlc), rb(VT_GFX + 0x94, PREF_BASE, dlc));
    let (og, ob) = ((sg as *const u32).read_unaligned() as usize, (sb as *const u32).read_unaligned() as usize);
    if og == rb(GFX_ACT_FN, PREF_BASE, dlc) && ob == rb(GFX_BTN_FN, PREF_BASE, dlc) {
        FV_GFX_ORIG.store(og, SeqCst); FV_BTN_ORIG.store(ob, SeqCst);
        if write(sb as *mut u8, &(fv_gfx_button as usize as u32).to_le_bytes(), vprot, fic) {
            write(sg as *mut u8, &(fv_gfx_activate as usize as u32).to_le_bytes(), vprot, fic);
        }
    }
}
