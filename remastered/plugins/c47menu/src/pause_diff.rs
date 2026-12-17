//! c47menu: the pause menu shows the mission's difficulty and changes it (owner, playtest 015). Native engine objects
//! (tasks/notes/ui-native.md), not an overlay: a ZBUTTON "RRDifficulty" with a ZTEXT label, made through the window
//! factory in the Options hub (Esc in a mission: OptionsScreen, state window StateMainMenu) in the free row between
//! "Mouse & Keyboard" (y 240) and "Exit to main menu" (y 320), copying the look of the stock buttons.
//!
//! Hub state class: vtable 0xfeb5c6c (scratch_un/hub_state_probe.py): +0x84 Activate (0xfd27920, thiscall(show),
//! ret 4: every time the hub page shows), +0x94 button handler (0xfd2c1b0, thiscall(button, arg), ret 8: switch on
//! button->0x4c4() = +0xb4, ids 1..8). Only in a mission: the hub there has the "Exit to main menu" button (id 6),
//! the main menu's hub has not. Our id: DIFF_ID; a click = the next difficulty (Easy -> Normal -> Professional ->
//! Easy), applied at once (respawn.rs rp_set_difficulty: saves, suspicion, the profile) and the label
//! re-texted. The stock pointer, hover colours and keyboard / pad navigation (menu.rs walks ZBUTTONs) need nothing.
//! ini [Menu] PauseDifficulty=1 (0 = off). Needs NAV.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_HUB: usize = 0x0feb_5c6c;
const HUB_ACT_FN: usize = 0x0fd2_7920;
const HUB_BTN_FN: usize = 0x0fd2_c1b0;
const VT_STATEWIN: usize = 0x0feb_41c8;
const VT_BUTTON: usize = 0x0feb_8be8;
const VT_CHAROBJ: usize = 0x0feb_4b48;
const WIN_CREATE_FN: usize = 0x0fd6_c5f0;
const DIFF_ID: usize = 0x5244;                // "RD": no stock id (the hub's switch takes 1..8)
const EXIT_ID: usize = 6;                     // "Exit to main menu": only in a mission
const TEMPLATE_ID: usize = 3;                 // "Mouse & Keyboard": colours and font to copy
const ROW_Y: f32 = 285.0;                     // the label then sits in the stock 40 px rhythm (text 293)
// The "Save / Load" row (FIXES "Save menu reachable from a native option in the pause menu"): below "Exit to main
// menu" (320) in the same rhythm (y 365); a click opens the save screen over the menu (saves.rs sv_menu_open, what F6 does
// there). Only with saves on (SV_ON) and ini [Menu] PauseSaves=1 (default).
const SAVE_ID: usize = 0x5253;                // "RS"
const SAVE_Y: f32 = 365.0;                    // label at the 40 px rhythm (Exit 333 -> 373 on a 640 shot)
static PD_SAVES: AtomicUsize = AtomicUsize::new(1);
static PD_SAVE_BTN: AtomicUsize = AtomicUsize::new(0);

static PD_ACT_ORIG: AtomicUsize = AtomicUsize::new(0);
static PD_BTN_ORIG: AtomicUsize = AtomicUsize::new(0);
static PD_BTN: AtomicUsize = AtomicUsize::new(0);           // our button (last made)
static PD_LABEL: AtomicUsize = AtomicUsize::new(0);         // its label
static PD_MADE: AtomicUsize = AtomicUsize::new(0);          // tests: buttons made | clicks << 8 | profile writes << 16
static mut PD_TEXT: [u8; 48] = [0; 48];
static PD_DBG: AtomicUsize = AtomicUsize::new(0);           // tests: Activate calls | last stage reached << 16

/// rating.rs: the in-mission Options hub (Esc) is up - our difficulty row is shown, and so is its page window.
pub(crate) unsafe fn pd_hub_up() -> bool {
    let b = PD_BTN.load(SeqCst);
    let Some(nv) = &NAV else { return false };
    if b == 0 || !ok(b, 0xb8) || u32at(b) != rl(nv, VT_BUTTON) || u32at(b + 0xb4) != DIFF_ID || u32at(b + 0x3c) & 0x100000 == 0 { return false; }
    let p = u32at(b + 0x44);                                    // (page windows do not always carry the shown flag)
    p != 0 && ok(p, 0x48)
}

/// The hub state of the last Activate / button press (for pd_popup_up).
static PD_HUB: AtomicUsize = AtomicUsize::new(0);
const HUB_POPUP: usize = 0x57;                // hub state: the "are you sure" box of "Exit to main menu" (case 6 sets it, No clears)

/// rating.rs: the hub's "Exit to main menu" confirm box is up (owner, playtest 020: the SA stats covered it). The box
/// pointer at hub state +0x57 (HUB_BTN_FN case 6 stores the popup manager's new box, case 8 = No clears it) and the box
/// shown (+0x3c 0x100000, so a box closed any other way does not keep the stats hidden).
pub(crate) unsafe fn pd_popup_up() -> bool {
    let st = PD_HUB.load(SeqCst);
    let Some(nv) = &NAV else { return false };
    if st == 0 || !ok(st + HUB_POPUP, 4) || u32at(st) != rl(nv, VT_HUB) { return false; }
    let p = u32at(st + HUB_POPUP);
    p != 0 && ok(p, 0x40) && u32at(p + 0x3c) & 0x100000 != 0
}

fn name_is(nm: usize, s: &[u8]) -> bool {
    unsafe { ok(nm, s.len()) && core::slice::from_raw_parts(nm as *const u8, s.len()) == s }
}

unsafe fn label_text(d: usize) -> *const u8 {
    let name: &[u8] = match d { 0 => b"Easy", 2 => b"Professional", _ => b"Normal" };
    let pre = b"Difficulty: ";
    let t = &mut *core::ptr::addr_of_mut!(PD_TEXT);
    let mut n = 0;
    for &c in pre.iter().chain(name.iter()) { t[n] = c; n += 1; }
    t[n] = 0;
    t.as_ptr()
}

// The hub makes its buttons AFTER Activate returns (none under StateMainMenu yet when it does): Activate only notes
// the state; the worker (pd_tick, ~10 ms) then posts WM_CK PD_MSG to the game window every 50 ms for up to 3 s, and
// the game thread (pd_message) builds once the stock buttons are there.
static PD_PENDING: AtomicUsize = AtomicUsize::new(0);       // the hub state waiting for our row
static PD_SINCE: AtomicUsize = AtomicUsize::new(0);         // GetTickCount of its Activate
static PD_POSTED: AtomicUsize = AtomicUsize::new(0);
pub(crate) const WM_CK_PD: usize = 11;                      // checkpoint.rs ck_message -> pd_message

unsafe extern "thiscall" fn pd_activate(this: usize, a: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(PD_ACT_ORIG.load(SeqCst));
    orig(this, a);
    PD_HUB.store(this, SeqCst);
    PD_DBG.fetch_add(1, SeqCst);
    if pd_build(this) { PD_PENDING.store(0, SeqCst); return; }
    if let Some(t) = TICKS { PD_SINCE.store(t() as usize, SeqCst); PD_PENDING.store(this, SeqCst); }
}

/// Worker tick: while a hub waits for our row, ask the game thread to try again.
pub(crate) unsafe fn pd_tick(hwnd: usize, now: u32) {
    if PD_PENDING.load(SeqCst) == 0 || hwnd == 0 { return; }
    if now.wrapping_sub(PD_SINCE.load(SeqCst) as u32) > 3000 { PD_PENDING.store(0, SeqCst); return; }
    if now.wrapping_sub(PD_POSTED.load(SeqCst) as u32) < 50 { return; }
    PD_POSTED.store(now as usize, SeqCst);
    let Some(nv) = &NAV else { return };
    if let Some(post) = nv.post { post(hwnd, WM_CK, WM_CK_PD, 0); }
}

/// Game thread (WM_CK PD_MSG): try the pending hub again.
pub(crate) unsafe fn pd_message() {
    let st = PD_PENDING.load(SeqCst);
    if st != 0 && pd_build(st) { PD_PENDING.store(0, SeqCst); }
}

unsafe extern "thiscall" fn pd_button(this: usize, b: usize, arg: usize) {
    PD_HUB.store(this, SeqCst);
    if b != 0 && ok(b, 0xb8) && b == PD_SAVE_BTN.load(SeqCst) && u32at(b + 0xb4) == SAVE_ID {
        PD_MADE.fetch_add(1 << 24, SeqCst);
        crate::saves::sv_menu_open();
        return;
    }
    if b != 0 && ok(b, 0xb8) && b == PD_BTN.load(SeqCst) && u32at(b + 0xb4) == DIFF_ID {
        let d = (rp_difficulty_now() + 1) % 3;
        let wrote = rp_set_difficulty(d);
        PD_MADE.fetch_add(1 << 8 | (wrote as usize) << 16, SeqCst);
        pd_retext(d);
        return;
    }
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) = core::mem::transmute(PD_BTN_ORIG.load(SeqCst));
    orig(this, b, arg)
}

unsafe fn pd_retext(d: usize) {
    let l = PD_LABEL.load(SeqCst);
    let Some(nv) = &NAV else { return };
    if l == 0 || !ok(l, 0x217) || u32at(l) != rl(nv, VT_CHAROBJ) { return; }
    let set_text: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u8 = core::mem::transmute(u32at(u32at(l) + 0x4e0));
    set_text(l, label_text(d), 0);
}

/// Game thread, the hub page shows: make our row once per hub window (a mission only), else re-text it. True =
/// done (made, already there, or not a mission's hub); false = the hub's buttons are not there yet.
unsafe fn pd_build(state: usize) -> bool {
    let Some(nv) = &NAV else { return true };
    if !ok(state + 8, 4) || u32at(state) != rl(nv, VT_HUB) { return true; }
    let win = u32at(state + 8);
    let stage = |n: usize| PD_DBG.store(PD_DBG.load(SeqCst) & 0xffff | n << 16, SeqCst);
    stage(1);
    let (vt_win, vt_btn, vt_char) = (rl(nv, VT_STATEWIN), rl(nv, VT_BUTTON), rl(nv, VT_CHAROBJ));
    if win == 0 || !ok(win, 0x48) || u32at(win) != vt_win || !name_is(u32at(win + 0x34), b"StateMainMenu\0") { return true; }
    stage(2);
    let (mut exit, mut tmpl, mut ours, mut sv) = (0usize, 0usize, 0usize, 0usize);
    for_objects(nv, &mut |o| {
        if u32at(o) != vt_btn || !ok(o, 0xf8) || u32at(o + 0x44) != win { return; }
        match u32at(o + 0xb4) { EXIT_ID => exit = o, TEMPLATE_ID => tmpl = o, DIFF_ID => ours = o, SAVE_ID => sv = o, _ => {} }
    });
    let d = rp_difficulty_now();
    if sv != 0 { PD_SAVE_BTN.store(sv, SeqCst); }
    if ours != 0 { PD_BTN.store(ours, SeqCst); pd_retext(d); return true; }
    if tmpl == 0 { return false; }                              // the hub's buttons are not made yet
    stage(3 | (exit != 0) as usize * 0x10 | (tmpl != 0) as usize * 0x20);
    if exit == 0 { return true; }                               // not a mission's hub
    let mut font = 0usize;                                      // the template's label font
    for_objects(nv, &mut |o| {
        if font == 0 && u32at(o) == vt_char && ok(o, 0x217) && u32at(o + 0x44) == tmpl { font = u32at(o + 0x20f); }
    });
    stage(4);
    if font == 0 || !ok(font, 4) { return false; }
    stage(5);
    let Some((b, l)) = make_row(nv, win, tmpl, font, b"RRDifficulty\0", label_text(d), DIFF_ID, ROW_Y, &stage) else { return true };
    PD_BTN.store(b, SeqCst); PD_LABEL.store(l, SeqCst);
    PD_MADE.fetch_add(1, SeqCst);
    if PD_SAVES.load(SeqCst) != 0 && crate::saves::SV_ON.load(SeqCst) != 0 {
        if let Some((sb, _)) = make_row(nv, win, tmpl, font, b"RRSaves\0", b"Save / Load\0".as_ptr(), SAVE_ID, SAVE_Y, &|_| {}) {
            PD_SAVE_BTN.store(sb, SeqCst);
        }
    }
    true
}

/// A stock-looking hub button + label (copied from the template button `tmpl`) at (tmpl x, y) with the button id `id`.
unsafe fn make_row(nv: &Nav, win: usize, tmpl: usize, font: usize, name: &[u8], text: *const u8, id: usize, y: f32,
                   stage: &dyn Fn(usize)) -> Option<(usize, usize)> {
    let (vt_btn, vt_char) = (rl(nv, VT_BUTTON), rl(nv, VT_CHAROBJ));
    let vt = u32at(win);
    if !ok(vt + 0x444, 4) || u32at(vt + 0x444) != rl(nv, WIN_CREATE_FN) { return None; }
    let slot = |o: usize, off: usize| u32at(u32at(o) + off);
    let create: unsafe extern "thiscall" fn(usize, *const u8, *const u8, usize) -> usize = core::mem::transmute(u32at(vt + 0x444));
    let b = create(win, name.as_ptr(), b"ZBUTTON\0".as_ptr(), 0);
    stage(6);
    if b == 0 || !ok(b, 0xf8) || u32at(b) != vt_btn { return None; }
    stage(7);
    nr_button_colours(b);                                       // colour sets (native_rows.rs; not the template's)
    let bcreate: unsafe extern "thiscall" fn(usize, *const u8, *const u8, usize) -> usize = core::mem::transmute(slot(b, 0x444));
    if slot(b, 0x444) != rl(nv, WIN_CREATE_FN) { return None; }      // a button is a window class: same factory
    let l = bcreate(b, b"ZTEXT\0".as_ptr(), b"ZCHAROBJ\0".as_ptr(), 0);
    stage(8);
    if l == 0 || !ok(l, 0x217) || u32at(l) != vt_char { return None; }
    stage(9);
    let f4: unsafe extern "thiscall" fn(usize, usize, usize, usize, usize) -> usize = core::mem::transmute(slot(l, 0x25c));
    f4(l, 1, 0, 0, 0);
    *((l + 0x3c) as *mut u32) |= 0x80000;
    let set_font: unsafe extern "thiscall" fn(usize, usize, usize, usize) -> u8 = core::mem::transmute(slot(l, 0x4d4));
    set_font(l, font, 0, 0);
    let set_text: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u8 = core::mem::transmute(slot(l, 0x4e0));
    set_text(l, text, 0);
    let l4c0: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(slot(l, 0x4c0));
    l4c0(l, 1);
    let set_col: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(slot(l, 0x488));
    set_col(l, 0x00a0_b1b8);
    let b4: unsafe extern "thiscall" fn(usize, usize, usize, usize, usize) -> usize = core::mem::transmute(slot(b, 0x25c));
    b4(b, 1, 0, 0, 0);
    *((b + 0x3c) as *mut u32) |= 0x80000;
    let b4c0: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(slot(b, 0x4c0));
    b4c0(b, 0);
    ((b + 0xb4) as *mut u32).write_unaligned(id as u32);
    let pos: [f32; 3] = [f32at(tmpl + 8), y, 0.0];
    let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(slot(b, 0x14c));
    set_pos(b, pos.as_ptr());
    Some((b, l))
}

/// Test export: the hub state of the last Activate / button press (0 = none yet) and pd_popup_up(), as
/// [state, popup up] in out (8 bytes); returns the state.
#[no_mangle]
pub extern "system" fn c47menu_pause_hub(out: *mut u32) -> usize {
    unsafe {
        if !out.is_null() { *out = PD_HUB.load(SeqCst) as u32; *out.add(1) = pd_popup_up() as u32; }
    }
    PD_HUB.load(SeqCst)
}

/// Test export: our button (0 = none yet); `out` (12 bytes) gets [made | clicks << 8 | profile writes << 16, label,
/// difficulty now | hub Activate calls << 8 | the build's last stage << 24].
#[no_mangle]
pub extern "system" fn c47menu_pause_diff(out: *mut u32) -> usize {
    unsafe {
        if !out.is_null() {
            *out = PD_MADE.load(SeqCst) as u32;
            *out.add(1) = PD_LABEL.load(SeqCst) as u32;
            *out.add(2) = rp_difficulty_now() as u32 | (PD_DBG.load(SeqCst) as u32) << 8;
        }
    }
    PD_BTN.load(SeqCst)
}

/// At start: ini [Menu] PauseDifficulty (default 1); hook the hub's Activate and button handler (checked: this game
/// version's functions).
pub(crate) unsafe fn pd_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 || NAV.is_none() { return; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Menu\0".as_ptr(), b"PauseDifficulty\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) == 0 { return; }
    PD_SAVES.store((f(b"Menu\0".as_ptr(), b"PauseSaves\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0) as usize, SeqCst);
    let (sa, sb) = (rb(VT_HUB + 0x84, PREF_BASE, dlc), rb(VT_HUB + 0x94, PREF_BASE, dlc));
    let (oa, ob) = ((sa as *const u32).read_unaligned() as usize, (sb as *const u32).read_unaligned() as usize);
    if oa != rb(HUB_ACT_FN, PREF_BASE, dlc) || ob != rb(HUB_BTN_FN, PREF_BASE, dlc) { return; }   // unknown version
    PD_ACT_ORIG.store(oa, SeqCst); PD_BTN_ORIG.store(ob, SeqCst);
    if write(sb as *mut u8, &(pd_button as usize as u32).to_le_bytes(), vprot, fic) {
        write(sa as *mut u8, &(pd_activate as usize as u32).to_le_bytes(), vprot, fic);
    }
}
