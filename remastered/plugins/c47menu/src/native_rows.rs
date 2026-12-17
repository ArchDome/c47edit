//! c47menu: native option rows - the shared builder for "Label ........ Value" rows made of the game's own objects
//! (tasks/notes/ui-native.md), and the first page that moved from the OpenGL overlay: Options > Sound "Subtitles".
//!
//! A row = a ZBUTTON (window factory 0x444, the colour sets of a stock button of that page copied in, its command id
//! at +0xb4) with two ZCHAROBJ children: the label at the left and the value right-aligned at `right` (its width is
//! known once its text is set). The page's own button handler (+0x94 of its state class) gets the click: a hook
//! catches our id. Pointer, hover colours, the arrows / D-pad (menu.rs walks ZBUTTONs) and Enter / A come for free,
//! in every renderer.
//!
//! Sound page: the StateSound window's state (vtable 0xfeb5d44; +0x84 Activate 0xfd2ca10, +0x94 buttons 0xfd2d360 - checked
//! against this game version before hooking). Row "Subtitles  On / Off" in the left column under "Music quality";
//! options.rs no longer draws its checkbox row while this one is up (op_native_subs). On this page the engine's click
//! never reaches the new button (its handler sees the stock buttons' clicks, not ours; scratch tests 2026-12-06), so
//! options.rs' message hook tests a left click against the row's box (ns_click); the row is still the game's object
//! (drawn by the engine in every renderer, walked by the arrows / D-pad, whose A / Enter posts that same click).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_BUTTON: usize = 0x0feb_8be8;
const VT_CHAROBJ: usize = 0x0feb_4b48;
const VT_STATEWIN: usize = 0x0feb_41c8;
const WIN_CREATE_FN: usize = 0x0fd6_c5f0;
const LABEL_COLOUR: u32 = 0x00a0_b1b8;

fn name_is(nm: usize, s: &[u8]) -> bool {
    unsafe { ok(nm, s.len()) && core::slice::from_raw_parts(nm as *const u8, s.len()) == s }
}

/// Darker grey on hover (playtest 030: "on hover a darker grey, on leave the original colour").
pub(crate) const HOVER_COLOUR: u32 = 0x0068_7074;

/// A new button's colour sets, so its labels keep the menu's grey and go a darker grey under the pointer.
/// ZBUTTON +0xd1 = 1: the button recolours its text children itself on each state change (0x0fd467c0: state 1 normal
/// -> the RGB float triple (0..255) at +0xd2, 2 / 8 hover / focus -> +0xde, 4 pressed -> +0xea, 0x10 -> +0xf6; the
/// engine's own text buttons fill them, e.g. 0x0fd26ea0). Stock SPK buttons keep +0xd1 = 0 (they switch child objects
/// per state instead), so their +0xd2.. bytes mean nothing: copied into our rows they gave blue on hover and red after
/// (playtest 030). Written here instead.
pub(crate) unsafe fn nr_button_colours(b: usize) {
    // (0x488's colour reads 0x00rrggbb on screen: 0xa0b1b8 shows as R 160 G 177 B 184 in test_native_subtitles'
    // screenshots; the sets are R, G, B - the laptop's own are green-heavy, e.g. (110, 170, 100))
    let rgb = |c: u32| [((c >> 16) & 0xff) as f32, ((c >> 8) & 0xff) as f32, (c & 0xff) as f32];
    let sets = [rgb(LABEL_COLOUR), rgb(HOVER_COLOUR), rgb(HOVER_COLOUR), rgb(LABEL_COLOUR)];
    for (i, s) in sets.iter().enumerate() {
        for (j, v) in s.iter().enumerate() { ((b + 0xd2 + 12 * i + 4 * j) as *mut f32).write_unaligned(*v); }
    }
    *((b + 0xd1) as *mut u8) = 1;
}

/// A text object, child of `parent`, in the menu's look.
pub(crate) unsafe fn nr_text(nv: &Nav, parent: usize, name: &[u8], text: *const u8, font: usize, x: f32, y: f32) -> usize {
    let slot = |o: usize, off: usize| u32at(u32at(o) + off);
    if slot(parent, 0x444) != rl(nv, WIN_CREATE_FN) { return 0; }
    let create: unsafe extern "thiscall" fn(usize, *const u8, *const u8, usize) -> usize = core::mem::transmute(slot(parent, 0x444));
    let c = create(parent, name.as_ptr(), b"ZCHAROBJ\0".as_ptr(), 0);
    if c == 0 || !ok(c, 0x217) || u32at(c) != rl(nv, VT_CHAROBJ) { return 0; }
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
    set_col(c, LABEL_COLOUR);
    c
}

/// A row's value: new text, right edge at `right` (page x; the row starts at `x0`).
pub(crate) unsafe fn nr_set_value(nv: &Nav, v: usize, text: *const u8, x0: f32, right: f32) {
    if v == 0 || !ok(v, 0x217) || u32at(v) != rl(nv, VT_CHAROBJ) { return; }
    let set_text: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u8 = core::mem::transmute(u32at(u32at(v) + 0x4e0));
    set_text(v, text, 0);
    let w = 2.0 * f32at(v + 0x20);
    let pos: [f32; 3] = [right - x0 - w, 0.0, 0.0];
    let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(u32at(u32at(v) + 0x14c));
    set_pos(v, pos.as_ptr());
}

/// Find in `win`: a stock button to copy (any ZBUTTON child that is not ours), a label font, and ours (by command
/// id). The font: a plain label of the page (a ZCHAROBJ child of `win` or of a group in it, like the Sound page's
/// "Music quality") first - the buttons' labels (Ok, Load default) are the larger italic one. (template, font, ours)
pub(crate) unsafe fn nr_scan(nv: &Nav, win: usize, our_id: usize) -> (usize, usize, usize) {
    let (vt_btn, vt_char) = (rl(nv, VT_BUTTON), rl(nv, VT_CHAROBJ));
    let (mut tmpl, mut font, mut bfont, mut ours) = (0usize, 0usize, 0usize, 0usize);
    for_objects(nv, &mut |o| {
        let vt = u32at(o);
        if vt == vt_btn && ok(o, 0xf8) && u32at(o + 0x44) == win {
            if u32at(o + 0xb4) == our_id { ours = o; } else if tmpl == 0 { tmpl = o; }
        } else if vt == vt_char && ok(o, 0x217) && !name_is(u32at(o + 0x34), b"RR") {
            let p = u32at(o + 0x44);
            let p_ok = p != 0 && ok(p, 0x48);
            let in_button = p_ok && u32at(p) == vt_btn;
            if (p == win || (p_ok && u32at(p + 0x44) == win)) && !in_button { if font == 0 { font = u32at(o + 0x20f); } }
            else if in_button && u32at(p + 0x44) == win && u32at(p + 0xb4) != our_id && bfont == 0 { bfont = u32at(o + 0x20f); }
        }
    });
    (tmpl, if font != 0 { font } else { bfont }, ours)
}

/// Make a row in `win` at (x, y): ZBUTTON `id` with the label and a value (right edge at `right`). (button, value)
pub(crate) unsafe fn nr_row(nv: &Nav, win: usize, tmpl: usize, font: usize, name: &[u8], id: usize, label: *const u8,
                            value: *const u8, x: f32, y: f32, right: f32) -> (usize, usize) {
    let slot = |o: usize, off: usize| u32at(u32at(o) + off);
    if win == 0 || !ok(win, 0x78) || u32at(win) != rl(nv, VT_STATEWIN) || slot(win, 0x444) != rl(nv, WIN_CREATE_FN) { return (0, 0); }
    if tmpl == 0 || font == 0 || !ok(font, 4) { return (0, 0); }
    let create: unsafe extern "thiscall" fn(usize, *const u8, *const u8, usize) -> usize = core::mem::transmute(slot(win, 0x444));
    let b = create(win, name.as_ptr(), b"ZBUTTON\0".as_ptr(), 0);
    if b == 0 || !ok(b, 0xf8) || u32at(b) != rl(nv, VT_BUTTON) { return (0, 0); }
    nr_button_colours(b);                                       // colour sets (native_rows.rs; not the template's)
    nr_text(nv, b, b"ZTEXT\0", label, font, 0.0, 0.0);
    let v = nr_text(nv, b, b"RRValue\0", value, font, 0.0, 0.0);
    let b4: unsafe extern "thiscall" fn(usize, usize, usize, usize, usize) -> usize = core::mem::transmute(slot(b, 0x25c));
    b4(b, 1, 0, 0, 0);
    *((b + 0x3c) as *mut u32) |= 0x80000;
    let b4c0: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(slot(b, 0x4c0));
    b4c0(b, 0);
    ((b + 0xb4) as *mut u32).write_unaligned(id as u32);
    let pos: [f32; 3] = [x, y, 0.0];
    let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(slot(b, 0x14c));
    set_pos(b, pos.as_ptr());
    nr_set_value(nv, v, value, x, right);
    (b, v)
}

// ---------------------------------------------------------------- Options > Sound: Subtitles
const VT_SOUND: usize = 0x0feb_5d44;
const SOUND_ACT_FN: usize = 0x0fd2_ca10;
const SOUND_BTN_FN: usize = 0x0fd2_d360;
const SUBS_ID: usize = 0x5253;                // "RS"
// Left column, under "Music quality" (its label at 30,305, value right-aligned at 230), a child of the page window.
// Under "Enable speech" (inside the "Labels" group's box (30,145)-(385,324), as the page window's child or as the
// CheckButtons group's) the row drew but no click ever reached the page's handler: the clicks only find buttons
// outside that group's box.
const SUBS_ROW: (f32, f32, f32) = (30.0, 345.0, 230.0);    // x, y, the value's right edge
static NS_ACT_ORIG: AtomicUsize = AtomicUsize::new(0);
static NS_BTN_ORIG: AtomicUsize = AtomicUsize::new(0);
static NS_BTN: AtomicUsize = AtomicUsize::new(0);
static NS_VALUE: AtomicUsize = AtomicUsize::new(0);
static NS_ON: AtomicUsize = AtomicUsize::new(0);              // hooks in: options.rs leaves the row to us
static NS_DBG: AtomicUsize = AtomicUsize::new(0);             // tests: activations | rows made << 8 | clicks << 16 | handler calls << 24

fn subs_text() -> *const u8 { if SUBS_ON.load(SeqCst) != 0 { b"On\0".as_ptr() } else { b"Off\0".as_ptr() } }

/// options.rs: the native Subtitles row is in charge (its overlay row is not drawn / not a target).
pub(crate) fn op_native_subs() -> bool { NS_ON.load(SeqCst) != 0 }

unsafe extern "thiscall" fn ns_activate(this: usize, a: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(NS_ACT_ORIG.load(SeqCst));
    orig(this, a);
    NS_DBG.fetch_add(1, SeqCst);
    let Some(nv) = &NAV else { return };
    if !ok(this + 8, 4) || u32at(this) != rl(nv, VT_SOUND) { return; }
    let win = u32at(this + 8);
    let group = win;
    let (tmpl, font, ours) = nr_scan(nv, group, SUBS_ID);
    if ours != 0 {
        NS_BTN.store(ours, SeqCst);
        let mut val = 0usize;
        for_objects(nv, &mut |o| { if val == 0 && ok(o, 0x48) && u32at(o + 0x44) == ours && name_is(u32at(o + 0x34), b"RRValue\0") { val = o; } });
        NS_VALUE.store(val, SeqCst);
        nr_set_value(nv, val, subs_text(), SUBS_ROW.0, SUBS_ROW.2);
        return;
    }
    let (b, v) = nr_row(nv, group, tmpl, font, b"RRSubtitles\0", SUBS_ID, b"Subtitles\0".as_ptr(), subs_text(),
                        SUBS_ROW.0, SUBS_ROW.1, SUBS_ROW.2);
    if b != 0 { NS_BTN.store(b, SeqCst); NS_VALUE.store(v, SeqCst); NS_DBG.fetch_add(1 << 8, SeqCst); }
}

unsafe extern "thiscall" fn ns_button(this: usize, b: usize, arg: usize) {
    NS_DBG.fetch_add(1 << 24, SeqCst);                           // tests: handler calls (any button)
    if b != 0 && b == NS_BTN.load(SeqCst) && ok(b, 0xb8) && u32at(b + 0xb4) == SUBS_ID {
        op_toggle_subs();
        if let Some(nv) = &NAV { nr_set_value(nv, NS_VALUE.load(SeqCst), subs_text(), SUBS_ROW.0, SUBS_ROW.2); }
        NS_DBG.fetch_add(1 << 16, SeqCst);
        return;
    }
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) = core::mem::transmute(NS_BTN_ORIG.load(SeqCst));
    orig(this, b, arg)
}

/// options.rs op_msg (game thread), a left click on the Sound screen at page point (x, y): on our row = toggle.
pub(crate) unsafe fn ns_click(x: f32, y: f32) -> bool {
    let Some(nv) = &NAV else { return false };
    let b = NS_BTN.load(SeqCst);
    if b == 0 || !ok(b, 0xb8) || u32at(b) != rl(nv, VT_BUTTON) || u32at(b + 0xb4) != SUBS_ID || u32at(b + 0x3c) & 0x100000 == 0 { return false; }
    let (bx, by, hx, hy) = (f32at(b + 8), f32at(b + 0xc), f32at(b + 0x20), f32at(b + 0x24));
    if !(x >= bx && x <= bx + 2.0 * hx && y >= by && y <= by + 2.0 * hy) { return false; }
    op_toggle_subs();
    nr_set_value(nv, NS_VALUE.load(SeqCst), subs_text(), SUBS_ROW.0, SUBS_ROW.2);
    NS_DBG.fetch_add(1 << 16, SeqCst);
    true
}

// ---------------------------------------------------------------- Options > Graphics: HUD size, HUD, Centre dot, Post FX
// The Graphics page's state (StateConfigDisplay) is hooked by fov.rs (Activate, buttons): it calls these. The rows sit
// where options.rs drew them (x 30, values right-aligned at 230, y 291 .. 366); the overlay draws none once they exist.
// The engine's click reaches new buttons on this page (the FOV row's way): fv_gfx_button hands ours to nr_gfx_click.
static mut NG_BTN: [usize; 4] = [0; 4];
static mut NG_VAL: [usize; 4] = [0; 4];
static NG_DBG: AtomicUsize = AtomicUsize::new(0);              // tests: rows made | clicks << 8
static mut NG_TEXT: [u8; 16] = [0; 16];
unsafe fn ng_retext(nv: &Nav) {
    for i in 0..4 {
        let t = &mut *core::ptr::addr_of_mut!(NG_TEXT);
        op_gfx_value(GFX_ROWS[i].1, t);
        nr_set_value(nv, NG_VAL[i], t.as_ptr(), 30.0, 230.0);
    }
}
/// fov.rs, the Graphics page shows (game thread): make the rows once per page window, else re-text them.
pub(crate) unsafe fn nr_gfx_build(state: usize) {
    let Some(nv) = &NAV else { return };
    if !ok(state + 8, 4) { return; }
    let win = u32at(state + 8);
    op_gfx_prepare();
    let (tmpl, font, _) = nr_scan(nv, win, 0);
    let vt_btn = rl(nv, VT_BUTTON);
    for i in 0..4 {
        let id = GFX_ROWS[i].0;
        let mut ours = 0usize;
        for_objects(nv, &mut |o| { if ours == 0 && u32at(o) == vt_btn && ok(o, 0xb8) && u32at(o + 0x44) == win && u32at(o + 0xb4) == id { ours = o; } });
        if ours != 0 {
            let mut val = 0usize;
            for_objects(nv, &mut |o| { if val == 0 && ok(o, 0x48) && u32at(o + 0x44) == ours && name_is(u32at(o + 0x34), b"RRValue\0") { val = o; } });
            NG_BTN[i] = ours; NG_VAL[i] = val;
            continue;
        }
        let t = &mut *core::ptr::addr_of_mut!(NG_TEXT);
        op_gfx_value(GFX_ROWS[i].1, t);
        let (b, v) = nr_row(nv, win, tmpl, font, b"RRGfxRow\0", id, GFX_ROWS[i].2.as_ptr(), t.as_ptr(), 30.0, GFX_ROWS[i].3, 230.0);
        if b == 0 { return; }
        NG_BTN[i] = b; NG_VAL[i] = v;
        NG_DBG.fetch_add(1, SeqCst);
    }
    OP_NATIVE_GFX.store(1, SeqCst);
    ng_retext(nv);
}
/// options.rs (arrows / D-pad Left / Right): the row under page point (x, y) - its overlay row id.
pub(crate) unsafe fn nr_gfx_at(x: f32, y: f32) -> Option<usize> {
    let Some(nv) = &NAV else { return None };
    for i in 0..4 {
        let b = NG_BTN[i];
        if b == 0 || !ok(b, 0xb8) || u32at(b) != rl(nv, VT_BUTTON) || u32at(b + 0x3c) & 0x100000 == 0 { continue; }
        let (bx, by, hx, hy) = (f32at(b + 8), f32at(b + 0xc), f32at(b + 0x20), f32at(b + 0x24));
        if x >= bx && x <= bx + 2.0 * hx && y >= by && y <= by + 2.0 * hy { return Some(GFX_ROWS[i].1); }
    }
    None
}
/// Tests: a click taken by options.rs' own hit test.
pub(crate) fn nr_gfx_count() { NG_DBG.fetch_add(1 << 8, SeqCst); }
/// The values again (a change made through options.rs).
pub(crate) unsafe fn nr_gfx_retext() { if let Some(nv) = &NAV { ng_retext(nv); } }
/// fov.rs' button hook: one of our rows? (then done)
pub(crate) unsafe fn nr_gfx_click(b: usize) -> bool {
    let Some(nv) = &NAV else { return false };
    if b == 0 || !ok(b, 0xb8) { return false; }
    for i in 0..4 {
        if b == NG_BTN[i] && u32at(b + 0xb4) == GFX_ROWS[i].0 {
            op_gfx_click(GFX_ROWS[i].1);
            ng_retext(nv);
            NG_DBG.fetch_add(1 << 8, SeqCst);
            return true;
        }
    }
    false
}
/// Test export: rows made | clicks << 8; `out` (8 u32): the four buttons, then their value texts.
#[no_mangle]
pub extern "system" fn c47menu_native_gfx(out: *mut u32) -> usize {
    unsafe { if !out.is_null() { for i in 0..4 { *out.add(i) = NG_BTN[i] as u32; *out.add(4 + i) = NG_VAL[i] as u32; } } }
    NG_DBG.load(SeqCst)
}

/// Test export: [0] activations | rows made << 8 | clicks << 16, [1] the row's button, [2] its value text.
#[no_mangle]
pub extern "system" fn c47menu_native_subs(out: *mut u32) -> usize {
    unsafe {
        if !out.is_null() {
            *out = NS_DBG.load(SeqCst) as u32; *out.add(1) = NS_BTN.load(SeqCst) as u32; *out.add(2) = NS_VALUE.load(SeqCst) as u32;
        }
    }
    NS_ON.load(SeqCst)
}

/// At start (needs NAV): hook the Sound page's Activate and button handler (each checked first).
pub(crate) unsafe fn nr_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    if NAV.is_none() { return; }
    let (sa, sb) = (rb(VT_SOUND + 0x84, PREF_BASE, dlc), rb(VT_SOUND + 0x94, PREF_BASE, dlc));
    let (oa, ob) = ((sa as *const u32).read_unaligned() as usize, (sb as *const u32).read_unaligned() as usize);
    if oa != rb(SOUND_ACT_FN, PREF_BASE, dlc) || ob != rb(SOUND_BTN_FN, PREF_BASE, dlc) { return; }
    NS_ACT_ORIG.store(oa, SeqCst); NS_BTN_ORIG.store(ob, SeqCst);
    if write(sb as *mut u8, &(ns_button as usize as u32).to_le_bytes(), vprot, fic)
        && write(sa as *mut u8, &(ns_activate as usize as u32).to_le_bytes(), vprot, fic) { NS_ON.store(1, SeqCst); }
}
