//! c47menu: "[FILL]" in the laptop shop (owner 2026-12-16: "next to the ammo count on the laptop screen lets have a
//! button to fill for max ammo for all currently selected weapons"). [Menu] AmmoFill=1 (default on).
//!
//! Equipment page (StateEquipment, vtable 0x0feb69b0; see dual_buy.rs for the row map): every weapon row with ammo has
//! a "-" / "+" ZBUTTON pair with command id 0x80000000 / 0x40000000 | row flags. The page's button handler (vtable
//! +0x94, 0x0fd32a80) turns "+" into 0x0fd32fd0(step, flags): the row's count (map node +0x24) + step, clamped to the
//! ammo's maximum, costs (new - old) x the row's price per round (node +0x28) and is refused with the "credits" flash
//! when the money is short; rows sharing an ammo type (node +0x20) all get the new count. "[FILL]" presses each
//! ticked row's "+" through that same handler (the page's own vtable slot, so every hook sees it) until the count stops
//! growing: full, or out of money - the normal price per clip, nothing new about the money.
//!
//! The label: a ZCHAROBJ (the row font BankGothic12, laptop green like dual_buy's "[2x]") on the "Ammo" heading line,
//! a child of the "+" buttons' parent, made when the page activates (vtable +0x84, chained after dual_buy's hook when
//! that is on). menu_proc hands left clicks here (af_msg): the engine's click doesn't reach a text.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_EQUIP: usize = 0x0feb_69b0;
const EQUIP_ACT_FN: usize = 0x0fd3_1670;
const VT_BUTTON_: usize = 0x0feb_8be8;
const CMD_PLUS: u32 = 0x4;                           // command id >> 28 of an ammo "+" button
const LABEL_X: f32 = 500.0;                          // place on the 640x480 page: right of the "Ammo" heading (game-checked);
                                                     // a wide screen centres the page (dual_buy::shop_origin): up to 043
                                                     // the label stayed at screen x 500 and left the heading there
const LABEL_Y: f32 = 104.0;
const COL: u32 = 0x0090_ff90;                        // 0x00bbggrr: dual_buy's bright "[2x]" green
const MAX_PRESSES: usize = 400;                      // per row (a step is one clip; the cap is never near this)

static AF_ON: AtomicUsize = AtomicUsize::new(0);
static AF_ACT_ORIG: AtomicUsize = AtomicUsize::new(0);
static AF_STATE: AtomicUsize = AtomicUsize::new(0);
static AF_LABEL: AtomicUsize = AtomicUsize::new(0);
static AF_EAT_UP: AtomicUsize = AtomicUsize::new(0);
/// tests: labels made | fills << 8 | rows filled (count grew) << 16 | "+" presses << 24 (low 8 bits of each)
static AF_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_ammo_fill() -> usize { AF_DBG.load(SeqCst) }

pub(crate) unsafe fn af_init(dlc: usize, vprot: FnVirtualProtect, fic: usize, on: bool) {
    if !on || NAV.is_none() { return; }
    let sa = rb(VT_EQUIP + 0x84, PREF_BASE, dlc);
    let cur = u32at(sa);
    // the stock Activate, or dual_buy's hook in front of it (db_init ran first and checked the stock one)
    if cur != rb(EQUIP_ACT_FN, PREF_BASE, dlc) && cur != crate::dual_buy::db_activate as usize { return; }
    AF_ACT_ORIG.store(cur, SeqCst);
    if write(sa as *mut u8, &(af_activate as usize as u32).to_le_bytes(), vprot, fic) { AF_ON.store(1, SeqCst); }
}

unsafe extern "thiscall" fn af_activate(this: usize, a: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(AF_ACT_ORIG.load(SeqCst));
    let r = orig(this, a);                                       // al = shown (0x0fd31670), kept for the caller
    AF_STATE.store(this, SeqCst);
    // the label is made later (af_tick -> WM_AF): at Activate the page's windows are not laid out yet - a label placed
    // by their offsets then ended up on the first weapon row (test_shop_fill)
    r
}

pub(crate) const WM_AF: u32 = 0x8000 + 0x0c4f;           // WM_APP + x: make / place the label (game thread)
static AF_HWND: AtomicUsize = AtomicUsize::new(0);
static AF_AT: AtomicUsize = AtomicUsize::new(0);
static AF_POSTED: AtomicUsize = AtomicUsize::new(0);
/// Worker tick: while the laptop is up, every 200 ms the game thread checks the label (af_msg WM_AF).
pub(crate) unsafe fn af_tick(now: u32) {
    if AF_ON.load(SeqCst) == 0 || AF_STATE.load(SeqCst) == 0 || !laptop_up() { return; }
    let w = AF_HWND.load(SeqCst);
    if w == 0 || now.wrapping_sub(AF_AT.load(SeqCst) as u32) < 200 || AF_POSTED.swap(1, SeqCst) != 0 { return; }
    AF_AT.store(now as usize, SeqCst);
    if let Some(nv) = &NAV { (nv.post.unwrap())(w, WM_AF, 0, 0); }
}

/// The page's map node of a row (dual_buy.rs entry() - 4): +0x20 ammo type, +0x24 count, +0x28 price per round,
/// +0x30 ticked.
unsafe fn node(nv: &Nav, state: usize, flags: u32) -> usize {
    if !ok(state, 0x58) || u32at(state) != rl(nv, VT_EQUIP) { return 0; }
    let map = state + 0x54;
    let f: unsafe extern "thiscall" fn(usize, u32) -> usize = core::mem::transmute(u32at(u32at(map) + 0x20));
    let n = f(map, flags);
    if n != 0 && ok(n, 0x34) { n } else { 0 }
}

/// The ammo "+" buttons of the page: (button, row flags).
unsafe fn plus_buttons(nv: &Nav, out: &mut [(usize, u32); 32]) -> usize {
    let vb = rl(nv, VT_BUTTON_);
    let mut n = 0usize;
    for_objects(nv, &mut |o| {
        if n >= 32 || u32at(o) != vb || !ok(o, 0xb8) { return; }
        let cmd = u32at(o + 0xb4) as u32;
        if cmd >> 28 != CMD_PLUS { return; }
        out[n] = (o, cmd & 0x0fff_ffff); n += 1;
    });
    n
}

/// Make the label once per page (a new page = new objects; the old label went with its parent).
unsafe fn af_label(nv: &Nav, state: usize) {
    // AF_STATE outlives its page: after a death or a new mission it points at freed memory, and the next laptop's
    // WM_AF read a font object from it - playtest 034 crashed entering C3_1 after C4_1 (c47menu+0x38211, vfunc 0x4b0
    // on a null vtable). Only a live Equipment page goes on.
    if !ok(state, 0x58) || u32at(state) != rl(nv, VT_EQUIP) { AF_STATE.store(0, SeqCst); AF_LABEL.store(0, SeqCst); return; }
    let mut b = [(0usize, 0u32); 32];
    let n = plus_buttons(nv, &mut b);
    if n == 0 { return; }                                         // a page without ammo rows
    // the "+" buttons sit in the row list, whose window keeps its children inside it (a label above its top edge was
    // pushed down onto the first row, test_shop_fill): the label goes into the first window up the chain that reaches
    // the "Ammo" heading line, made like dual_buy's boxes (nr_text)
    let btn = b[0].0;
    let mut c = btn; let mut par = 0usize; let mut px = 0.0f32; let mut py = 0.0f32;
    let (ox, oy) = crate::dual_buy::shop_origin(nv);
    let (lx, ly) = (LABEL_X + ox, LABEL_Y + oy);
    for _ in 0..6 {
        let p = u32at(c + 0x44);
        if !ok(p, 0x48) { break; }
        let (x, y, _) = ancestry(nv, c);                          // p's page position
        if y <= ly - 4.0 && x <= lx - 4.0 { par = p; px = x; py = y; break; }
        c = p;
    }
    if par == 0 { return; }
    let l = AF_LABEL.load(SeqCst);
    if l != 0 && ok(l, 0x217) && u32at(l) == rl(nv, 0x0feb_4b48) && u32at(l + 0x44) == par { af_place(nv, l); return; }   // made already
    AF_LABEL.store(0, SeqCst);
    let fo = u32at(state + 0xe);
    if !ok(fo, 4) || !ok(u32at(fo), 0x4b4) || !ok(u32at(u32at(fo) + 0x4b0), 1) { return; }
    let f: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(u32at(u32at(fo) + 0x4b0));
    let font = f(fo, b"BankGothic12\0".as_ptr());
    if font == 0 { return; }
    let l = nr_text(nv, par, b"RRFill\0", b"[FILL]\0".as_ptr(), font, lx - px, ly - py);
    if l == 0 { return; }
    af_place(nv, l);
    let set_col: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(l) + 0x488));
    set_col(l, COL);
    AF_LABEL.store(l, SeqCst);
    AF_DBG.fetch_add(1, SeqCst);
}

/// Keep the label on its page spot (its windows may still move): shift it by the miss.
unsafe fn af_place(nv: &Nav, l: usize) {
    let (lx, ly, _) = ancestry(nv, l);
    let (ox, oy) = crate::dual_buy::shop_origin(nv);
    let (dx, dy) = (LABEL_X + ox - (lx + f32at(l + 8)), LABEL_Y + oy - (ly + f32at(l + 0xc)));
    if dx.abs() > 0.5 || dy.abs() > 0.5 {
        let pos: [f32; 3] = [f32at(l + 8) + dx, f32at(l + 0xc) + dy, f32at(l + 0x10)];
        let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(u32at(u32at(l) + 0x14c));
        set_pos(l, pos.as_ptr());
    }
}

/// Every ticked row with ammo: its "+" until the count stops growing (full, or the money ran out).
unsafe fn af_fill(nv: &Nav, state: usize) {
    if !ok(state, 0x98) || u32at(state) != rl(nv, VT_EQUIP) { return; }
    let press: unsafe extern "thiscall" fn(usize, usize, usize) = core::mem::transmute(u32at(u32at(state) + 0x94));
    let mut b = [(0usize, 0u32); 32];
    let n = plus_buttons(nv, &mut b);
    let (mut rows, mut presses) = (0usize, 0usize);
    for &(btn, flags) in b[..n].iter() {
        let nd = node(nv, state, flags);
        if nd == 0 || *((nd + 0x30) as *const u8) == 0 { continue; }   // not ticked
        let start = u32at(nd + 0x24);
        for _ in 0..MAX_PRESSES {
            let c0 = u32at(nd + 0x24);
            press(state, btn, 0);
            presses += 1;
            let nd2 = node(nv, state, flags);                      // (the map node stays; check anyway)
            if nd2 != nd || u32at(nd + 0x24) <= c0 { break; }
        }
        if u32at(nd + 0x24) > start { rows += 1; }
    }
    AF_DBG.fetch_add((1 << 8) | (rows & 0xff) << 16 | (presses & 0xff) << 24, SeqCst);
}

/// Test export: the ticked ammo rows: out[2k] = row flags, out[2k + 1] = its count (up to 16 rows). Returns the
/// number of ticked rows. Read on the game thread's frame pause (lockstep).
#[no_mangle]
pub extern "system" fn c47menu_ammo_rows(out: *mut u32) -> usize {
    unsafe {
        let Some(nv) = &NAV else { return 0 };
        let state = AF_STATE.load(SeqCst);
        if state == 0 { return 0; }
        let mut b = [(0usize, 0u32); 32];
        let n = plus_buttons(nv, &mut b);
        let mut k = 0usize;
        for &(_, flags) in b[..n].iter() {
            let nd = node(nv, state, flags);
            if nd == 0 || *((nd + 0x30) as *const u8) == 0 { continue; }
            if !out.is_null() && k < 16 { *out.add(2 * k) = flags; *out.add(2 * k + 1) = u32at(nd + 0x24) as u32; }
            k += 1;
        }
        k
    }
}

/// Test export (test_shop_stale_state): point the shop state at `p` (a stale / fake page) and return the old one; the
/// worker's next WM_AF then runs af_label on it, as after a death / a new mission (playtest 034 C3_1 crash).
#[no_mangle]
pub extern "system" fn c47menu_ammo_poke_state(p: usize) -> usize { AF_LABEL.store(0, SeqCst); AF_STATE.swap(p, SeqCst) }   // the old label went with its page

/// Test export: AF_STATE now (0 = cleared).
#[no_mangle]
pub extern "system" fn c47menu_ammo_state() -> usize { AF_STATE.load(SeqCst) }

/// The shown label on the screen (x0, y0, x1, y1): the click test, and a target for the arrows / D-pad (menu.rs nav_step).
pub(crate) unsafe fn af_rect(nv: &Nav) -> Option<(f32, f32, f32, f32)> {
    if AF_ON.load(SeqCst) == 0 || AF_STATE.load(SeqCst) == 0 || !laptop_up() { return None; }
    let l = AF_LABEL.load(SeqCst);
    if l == 0 || !ok(l, 0x217) || u32at(l) != rl(nv, 0x0feb_4b48) || u32at(l + 0x3c) & SHOWN == 0 { return None; }
    let (ax, ay, _) = ancestry(nv, l);
    let (x, y) = (ax + f32at(l + 8), ay + f32at(l + 0xc));
    Some((x, y, x + 2.0 * f32at(l + 0x20), y + 2.0 * f32at(l + 0x24).max(6.0)))
}

/// menu_proc: a left click on the shown label fills (game thread).
pub(crate) unsafe fn af_msg(_h: usize, msg: u32, _wp: usize, _lp: isize) -> Option<isize> {
    if AF_ON.load(SeqCst) == 0 { return None; }
    AF_HWND.store(_h, SeqCst);
    if msg == WM_AF {
        AF_POSTED.store(0, SeqCst);
        let st = AF_STATE.load(SeqCst);
        if let Some(nv) = &NAV { if st != 0 && laptop_up() { af_label(nv, st); } }
        return Some(0);
    }
    if msg == 0x0202 && AF_EAT_UP.swap(0, SeqCst) != 0 { return Some(0); }
    if msg != 0x0201 || !laptop_up() { return None; }
    let Some(nv) = &NAV else { return None };
    let state = AF_STATE.load(SeqCst);
    let (x0, y0, x1, y1) = af_rect(nv)?;
    let Some((_, px, py, _)) = pointer(nv) else { return None };
    if px >= x0 - 4.0 && px <= x1 + 4.0 && py >= y0 - 3.0 && py <= y1 + 3.0 {
        af_fill(nv, state);
        AF_EAT_UP.store(1, SeqCst);
        return Some(0);
    }
    None
}

/// Test export: the shown label's centre in page units (x | y << 16), 0 = none.
#[no_mangle]
pub extern "system" fn c47menu_ammo_label() -> usize {
    unsafe {
        let Some(nv) = &NAV else { return 0 };
        let l = AF_LABEL.load(SeqCst);
        if l == 0 || !ok(l, 0x217) || u32at(l) != rl(nv, 0x0feb_4b48) || u32at(l + 0x3c) & SHOWN == 0 { return 0; }
        let (ax, ay, _) = ancestry(nv, l);
        let (ox, oy) = crate::dual_buy::shop_origin(nv);
        let (x, y) = (ax + f32at(l + 8) + f32at(l + 0x20) - ox, ay + f32at(l + 0xc) + f32at(l + 0x24) - oy);
        (x.max(0.0) as usize) | (y.max(0.0) as usize) << 16
    }
}

/// Test export: the label's own offset (x | y << 16, rounded) and its parent's page position (in `out[0..2]`).
#[no_mangle]
pub extern "system" fn c47menu_ammo_label_raw(out: *mut f32) -> usize {
    unsafe {
        let Some(nv) = &NAV else { return 0 };
        let l = AF_LABEL.load(SeqCst);
        if l == 0 || !ok(l, 0x217) { return 0; }
        let (ax, ay, _) = ancestry(nv, l);
        if !out.is_null() { *out = ax; *out.add(1) = ay; *out.add(2) = f32at(l + 8); *out.add(3) = f32at(l + 0xc);
                            *out.add(4) = f32at(l + 0x20); *out.add(5) = f32at(l + 0x24); }
        1
    }
}
