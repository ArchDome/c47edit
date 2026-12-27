//! c47menu: weapon wheel v1 for the controller (re-controller.md stage 5; feature `weapon_wheel`, ini [Controller]
//! WeaponWheel=1, default off).
//!
//! Hold the Wheel button ([ControllerMap] Wheel, default LB while the wheel is on; PrevItem then defaults to none): the
//! game's own item menu opens (PageDown, like the quick keys), its owned items are laid out on a ring drawn in the
//! overlay (SwapBuffers hook, OpenGL), the right stick points at one (the stick does not turn 47 meanwhile), and
//! letting go takes it: the item menu's selection object is moved to that row by items.rs's stub (QI_REQ: the game
//! thread sets selection +0x50 and lights the row, exactly what the quick keys' fast path does), then the game's own
//! click takes it. Letting go with the stick centred keeps what's in hand (the click on the held row closes the menu).
//! Rows = items.rs qi_rows (ZBUTTON children of InventoryList, name at +0x34); InvCancel is left out, InvNothing is
//! shown as "Holster". Not while a quick key or the mouse-wheel stepping is running.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};
#[path = "ww_pure.rs"] mod ww_pure;                         // pure helpers (unit-tested: tools/tests/test_plugin_units.py)
use ww_pure::{give_back, Back};

pub(crate) static WW_ON: AtomicUsize = AtomicUsize::new(0);
static WW_STATE: AtomicUsize = AtomicUsize::new(0);      // 0 idle, 1 PageDown down, 2 waiting for the menu, 3 open, 5 jump, 6 click down
static WW_AT: AtomicUsize = AtomicUsize::new(0);
static WW_UNTIL: AtomicUsize = AtomicUsize::new(0);
static WW_SEL: AtomicUsize = AtomicUsize::new(0);        // entry index
static WW_N: AtomicUsize = AtomicUsize::new(0);
static WW_HELD: AtomicUsize = AtomicUsize::new(0);       // entry index of the item in hand when the wheel opened
static WW_PICKS: AtomicUsize = AtomicUsize::new(0);      // test export: takes done | jumps << 16
const MAXE: usize = 16;
// (row button, row y, label) per entry, in menu order
static mut WW_E: [(usize, f32, [u8; 24]); MAXE] = [(0, 0.0, [0; 24]); MAXE];
static mut WW_CAT: [u8; MAXE] = [0xff; MAXE];            // quick-key slot of each entry (items.rs qi_rank), 0xff = none
pub(crate) static mut WW_SLOW: f32 = 0.0;                // [Controller] WheelSlowMo percent / 100 (0 = off)
static mut WW_SCALE_SET: f32 = 0.0;                      // the time scale we wrote (0 = none)
static mut WW_SCALE_OLD: f32 = 1.0;
static WW_OWED: AtomicUsize = AtomicUsize::new(0);       // 1 = closed under a freeze: WW_SCALE_OLD still to put back (ww_settle)

pub(crate) unsafe fn ww_init(on: bool, slow_pct: i32) {
    WW_ON.store(on as usize, SeqCst);
    WW_SLOW = if slow_pct > 0 && slow_pct < 100 { slow_pct as f32 / 100.0 } else { 0.0 };
}
/// Slow motion while the ring is up: the engine's time scale (ZSysInterface +0x398d, what ffwd.rs and SlowMotion use),
/// only if it was normal (1.0) - a running fast forward / bullet time is left alone; put back on close if unchanged.
unsafe fn slow(nv: &Nav, on: bool) {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3994) { return; }
    let f = (si + 0x398d) as *mut f32;
    if on {
        if WW_OWED.load(SeqCst) != 0 { hand_back(f); }             // still owed from a freeze: settle it first
        if WW_SLOW <= 0.0 || WW_SCALE_SET != 0.0 { return; }
        let cur = f.read_unaligned();
        if (cur - 1.0).abs() > 0.01 { return; }
        WW_SCALE_OLD = cur; WW_SCALE_SET = WW_SLOW; f.write_unaligned(WW_SLOW);
    } else { hand_back(f); }
}
/// The wheel's slow motion handed back (ww_pure.rs give_back): restored if still ours; under a screen's freeze (F6's
/// save screen holds our 0.25 as its "before" and writes it back on close) owed until ww_settle sees it again.
unsafe fn hand_back(f: *mut f32) {
    match give_back(f.read_unaligned(), WW_SCALE_SET) {
        Back::Restore => { f.write_unaligned(WW_SCALE_OLD); WW_SCALE_SET = 0.0; WW_OWED.store(0, SeqCst); }
        Back::Wait => WW_OWED.store(1, SeqCst),
        Back::Done => { WW_SCALE_SET = 0.0; WW_OWED.store(0, SeqCst); }
    }
}
/// Game thread, every frame (ww_draw): a slow motion owed since a cancel under a freeze goes back once the freeze is.
unsafe fn ww_settle() {
    if WW_OWED.load(SeqCst) == 0 || WW_STATE.load(SeqCst) != 0 { return; }
    let Some(nv) = &NAV else { return };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3994) { return; }
    hand_back((si + 0x398d) as *mut f32);
}
/// The wheel is up (or taking): the right stick must not turn 47.
pub(crate) fn ww_active() -> bool { WW_STATE.load(SeqCst) != 0 }
/// Test export: state | entries << 8 | selected << 16 | (takes & 0xff) << 24.
#[no_mangle]
pub extern "system" fn c47menu_wheel() -> usize {
    WW_STATE.load(SeqCst) | (WW_N.load(SeqCst) & 0xff) << 8 | (WW_SEL.load(SeqCst) & 0xff) << 16 | (WW_PICKS.load(SeqCst) & 0xff) << 24
}

fn label(nm: &[u8], out: &mut [u8; 24]) {
    *out = [0; 24];
    if nm == b"InvNothing" { out[..7].copy_from_slice(b"Holster"); return; }
    let mut s = nm;
    for p in [&b"CloseCombat"[..], b"Gun", b"Rifle", b"Sub"] {
        if s.len() > p.len() && s.starts_with(p) { s = &s[p.len()..]; break; }
    }
    let k = s.len().min(23); out[..k].copy_from_slice(&s[..k]);
}

/// Read the open item menu into the entries; the held row's entry index.
unsafe fn read_entries(nv: &Nav, list: usize) -> usize {
    qi_rows(nv, list);
    let cur = qi_cur(list);
    let mut n = 0; let mut held = 0;
    for i in 0..QI_NROWS {
        let (y, b) = QI_ROWS[i];
        let nm = u32at(b + 0x34);
        if !ok(nm, 2) { continue; }
        let mut len = 0; while len < 40 && ok(nm + len, 1) && *((nm + len) as *const u8) != 0 { len += 1; }
        let name = core::slice::from_raw_parts(nm as *const u8, len);
        if name == b"InvCancel" || n >= MAXE { continue; }
        if i == cur { held = n; }
        let mut l = [0u8; 24];
        // "2 HardBaller": the quick-key number of the item's category first (text icon), as inv_squares shows it
        let cat = (0..QI_SLOTS).find(|&s| qi_rank(s, nm).is_some());
        WW_CAT[n] = cat.map_or(0xff, |s| s as u8);
        let mut t = [0u8; 24]; label(name, &mut t);
        let mut p = 0;
        if let Some(s) = cat { if s <= 6 { l[0] = if s == 6 { b'0' } else { b'1' + s as u8 }; l[1] = b' '; p = 2; } }
        let tl = t.iter().position(|&c| c == 0).unwrap_or(24).min(23 - p);
        l[p..p + tl].copy_from_slice(&t[..tl]);
        WW_E[n] = (b, y, l); n += 1;
    }
    WW_N.store(n, SeqCst);
    held
}

/// atan2(x, y) in [0, 2pi): 0 = up, clockwise (x right, y up). No libm: a polynomial good to ~0.3 degrees.
fn bearing(x: f32, y: f32) -> f32 {
    let (ax, ay) = (x.abs(), y.abs());
    if ax < 1e-6 && ay < 1e-6 { return 0.0; }
    let (a, swap) = if ax > ay { (ay / ax, true) } else { (ax / ay, false) };
    let s = a * a;
    let mut r = ((-0.0464964749 * s + 0.15931422) * s - 0.327622764) * s * a + a;   // atan(a), a in [0, 1]
    if swap { r = 1.5707963 - r; }                       // angle from the y axis
    let r = if y < 0.0 { 3.14159265 - r } else { r };
    if x < 0.0 { 6.2831853 - r } else { r }
}

/// A menu / the laptop / the console came up, or the pad went away (pad_game.rs padg_release): the wheel closes without
/// taking anything - its ring off, the time scale back, a half-sent PageDown or click let go (Antigravity 12-25: the ring
/// stayed drawn over the menu and the console ran at 0.25x, as ww_input only runs from the gameplay tick).
pub(crate) unsafe fn ww_cancel(h: usize) {
    let st = WW_STATE.swap(0, SeqCst);
    if st == 0 { return; }
    WW_N.store(0, SeqCst);
    let Some(nv) = &NAV else { return };
    match st {
        1 => qi_key(h, 0x22, true),                                     // PageDown's key-up
        5 => QI_REQ.store(0, SeqCst),                                   // the jump not taken
        6 => { (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize); }   // the click's button-up
        _ => {}
    }
    slow(nv, false);
}
/// Worker, every pad poll in a mission (pad_game.rs padg_tick): `held` = the Wheel button, (rx, ry) = right stick.
pub(crate) unsafe fn ww_input(h: usize, held: bool, rx: i32, ry: i32, now: u32) {
    if WW_ON.load(SeqCst) == 0 { return; }
    let due = |at: usize| now.wrapping_sub(at as u32) < 0x8000_0000;
    let nv = match &NAV { Some(n) => n, None => return };
    let reset = || { slow(nv, false); WW_STATE.store(0, SeqCst); WW_N.store(0, SeqCst); };
    let st = WW_STATE.load(SeqCst);
    if st != 0 && st < 5 && due(WW_UNTIL.load(SeqCst)) && st != 3 { reset(); return; }
    let list = qi_list(nv);
    let open = list != 0 && u32at(list + 0x3c) & SHOWN != 0;
    match st {
        0 => {
            if !held || QI_SLOT.load(SeqCst) != 0 || W_STATE.load(SeqCst) != 0 { return; }
            WW_UNTIL.store(now.wrapping_add(1500) as usize, SeqCst);
            if open { WW_STATE.store(2, SeqCst); return; }
            qi_key(h, 0x22, false);                       // PageDown: the game opens its item menu on the held item
            WW_STATE.store(1, SeqCst); WW_AT.store(now.wrapping_add(40) as usize, SeqCst);
        }
        1 => if crate::items::key_release_ok(WW_AT.load(SeqCst).wrapping_sub(40) as u32, now) { qi_key(h, 0x22, true); WW_STATE.store(2, SeqCst); },
        2 => {
            if !open { return; }
            let hi = read_entries(nv, list);
            if WW_N.load(SeqCst) == 0 { reset(); return; }
            WW_HELD.store(hi, SeqCst); WW_SEL.store(hi, SeqCst);
            WW_STATE.store(3, SeqCst);
            slow(nv, true);
        }
        3 => {
            if !open { reset(); return; }                     // closed meanwhile (Esc, the fire button...)
            let n = WW_N.load(SeqCst);
            if held {
                let (x, y) = (rx as f32, ry as f32);
                if x * x + y * y > 18000.0 * 18000.0 && n > 0 {   // pointed far enough: the segment under the stick
                    let seg = 6.2831853 / n as f32;
                    let i = ((bearing(x, y) + seg * 0.5) / seg) as usize % n;
                    WW_SEL.store(i, SeqCst);
                }
                return;
            }
            // let go: take the pointed item (or keep the held one); normal speed again for the take
            slow(nv, false);
            let sel = WW_SEL.load(SeqCst).min(n.saturating_sub(1));
            let target = WW_E[sel].0;
            let c = QI_CTL.load(SeqCst);
            // the row buttons were read when the wheel opened, seconds ago: ask only for one that is still in the list
            qi_rows(nv, list);
            let there = (0..QI_NROWS).any(|i| QI_ROWS[i].1 == target);
            if there && sel != WW_HELD.load(SeqCst) && QI_HOOKED.load(SeqCst) == 1 && c != 0 && ok(c, 0x60) && u32at(c) == rl(nv, VT_SELCTL) {
                QI_REQ.store(target, SeqCst);
                QI_REQ_UNTIL.store(now.wrapping_add(500) as usize, SeqCst);
                WW_PICKS.fetch_add(1 << 16, SeqCst);
            }
            WW_STATE.store(5, SeqCst); WW_UNTIL.store(now.wrapping_add(800) as usize, SeqCst);
        }
        5 => {
            if QI_REQ.load(SeqCst) != 0 && !due(QI_REQ_UNTIL.load(SeqCst)) && open { return; }   // the stub not done yet
            QI_REQ.store(0, SeqCst);
            if !open { reset(); return; }
            let sel = WW_SEL.load(SeqCst).min(WW_N.load(SeqCst).saturating_sub(1));
            let by = WW_E[sel].1 + 4.0;                       // the bar's picture onto the row too (as items.rs phase 6)
            ((list + 0xd4) as *mut f32).write_unaligned(by);
            crate::items::qi_bar_poke(by);
            let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
            let cc = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
            (nv.post.unwrap())(h, 0x0201, 1, cc); CLICK_AT.store(cc as usize, SeqCst);
            WW_STATE.store(6, SeqCst); WW_AT.store(now.wrapping_add(50) as usize, SeqCst);
        }
        6 => if due(WW_AT.load(SeqCst)) {
            (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize);
            WW_PICKS.fetch_add(1, SeqCst);
            reset();
        },
        _ => reset(),
    }
}

// ---------------------------------------------------------------- the ring (SwapBuffers hook, OpenGL)
static mut GLW: [usize; 4] = [0; 4];                     // glBegin glEnd glVertex2f glEnable
type FnB = unsafe extern "system" fn(u32);
type FnE = unsafe extern "system" fn();
type FnV = unsafe extern "system" fn(f32, f32);
fn sin_a(a: f32) -> f32 {
    let mut x = a; while x > 3.14159265 { x -= 6.2831853; } while x < -3.14159265 { x += 6.2831853; }
    let x2 = x * x;
    x * (1.0 - x2 / 6.0 * (1.0 - x2 / 20.0 * (1.0 - x2 / 42.0 * (1.0 - x2 / 72.0))))
}
fn cos_a(a: f32) -> f32 { sin_a(a + 1.5707963) }

pub(crate) unsafe fn ww_draw(g: &Gl, hdc: usize) {
    ww_settle();
    if WW_STATE.load(SeqCst) != 3 { return; }
    let n = WW_N.load(SeqCst);
    if n == 0 { return; }
    if GLW[0] == 0 {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return; }
        for (i, nm) in [&b"glBegin"[..], b"glEnd", b"glVertex2f", b"glEnable"].iter().enumerate() { GLW[i] = export(gl, nm); }
        if GLW.iter().any(|&f| f == 0) { GLW[0] = 0; return; }
    }
    let (begin, end, v, enable): (FnB, FnE, FnV, FnB) = (core::mem::transmute(GLW[0]), core::mem::transmute(GLW[1]),
        core::mem::transmute(GLW[2]), core::mem::transmute(GLW[3]));
    let mut rc = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut rc) == 0 || rc[2] < 64 || rc[3] < 48 { return; }
    let (cw, ch) = (rc[2] as f32, rc[3] as f32);
    let (cx, cy) = (cw * 0.5, ch * 0.5);
    let (r1, r0) = (ch * 0.30, ch * 0.14);
    let sel = WW_SEL.load(SeqCst);
    (g.push_attrib)(0x000f_ffff); (g.push_cattrib)(1);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, ch as f64, 0.0, -1.0, 1.0);             // y down
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, rc[2], rc[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2);
    let bl = export(module(b"opengl32.dll"), b"glBlendFunc");
    if bl != 0 { let bf: unsafe extern "system" fn(u32, u32) = core::mem::transmute(bl); bf(0x0302, 0x0303); }
    let seg = 6.2831853 / n as f32;
    for i in 0..n {
        let a0 = i as f32 * seg - seg * 0.5 + 0.02; let a1 = a0 + seg - 0.04;
        // category tint (the quick-key slots: melee, pistols, SMGs, shotguns, rifles, sniper, items, spare)
        const TINT: [(f32, f32, f32); 8] = [(0.30, 0.22, 0.12), (0.12, 0.20, 0.32), (0.14, 0.26, 0.18), (0.30, 0.16, 0.10),
            (0.22, 0.24, 0.12), (0.18, 0.14, 0.28), (0.20, 0.20, 0.20), (0.12, 0.12, 0.12)];
        let t = match WW_CAT[i] { c if (c as usize) < 8 => TINT[c as usize], _ => (0.08, 0.08, 0.09) };
        if i == sel { (g.color)(0.72, 0.10, 0.10, 0.88); } else { (g.color)(t.0, t.1, t.2, 0.70); }
        begin(5);                                                     // GL_TRIANGLE_STRIP: the segment
        for k in 0..=8 {
            let a = a0 + (a1 - a0) * k as f32 / 8.0;
            let (s, c) = (sin_a(a), cos_a(a));                        // bearing: 0 = up, clockwise
            v(cx + s * r0, cy - c * r0); v(cx + s * r1, cy - c * r1);
        }
        end();
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)(); (g.pop_attrib)();
    // labels (overlay font): in the middle of each segment, roughly centred
    let fh = (if ch / 24.0 < 14.0 { 14.0 } else { ch / 24.0 }) * 0.8;
    for i in 0..n {
        let a = i as f32 * seg;
        let rm = (r0 + r1) * 0.5;
        let (lx, ly) = (cx + sin_a(a) * rm, cy - cos_a(a) * rm);
        let t = &(*core::ptr::addr_of!(WW_E))[i].2;
        let len = t.iter().position(|&c| c == 0).unwrap_or(24);
        let col = if i == sel { (1.0, 1.0, 1.0) } else { (0.85, 0.85, 0.82) };
        ov_draw_pos(g, hdc, t, Some(lx - len as f32 * fh * 0.27), Some(ly + fh * 0.35), col, 0.8);
    }
}

// ---------------------------------------------------------------- D-pad scroll arrows (owner, 2026-12-02)
// With the pad as the last device, a small up arrow above and a down arrow below the open item list say "D-pad up /
// down steps it" (MenuUp / MenuDown post wheel notches). The list's rows come from inv_squares.rs's cache (SQ: rows with
// a quick-key number, so the very first / last row may sit just outside the arrows; it needs KeySquares=1).
// The open context menu (it takes priority): CrossHairSelection (CUI +0xc) +0x70 / +0x74 = its anchor, floats centred
// on 0 (-0.5..0.5 of the screen; 0xfcf0e38 turns them into pixels as (v + 0.5) * resolution and sends them to the
// menu widget). The box size is not decoded, so the pair sits just left of the anchor, stacked: up over down.
/// The open context menu's anchor in 0..1 screen fractions (None = closed / unreadable).
unsafe fn ctx_anchor() -> Option<(f32, f32)> {
    if !ctx_menu_open() { return None; }
    let cs = u32at(CUI_PTR.load(SeqCst) + 0xc);
    let (x, y) = (((cs + 0x70) as *const f32).read_unaligned(), ((cs + 0x74) as *const f32).read_unaligned());
    if !(x > -0.6 && x < 0.6 && y > -0.6 && y < 0.6) { return None; }       // also rejects NaN
    Some((x + 0.5, y + 0.5))
}
pub(crate) unsafe fn ww_arrows(g: &Gl, hdc: usize) {
    if LAST_PAD.load(SeqCst) == 0 || PADG_MAP[C_MUP] == 0 && PADG_MAP[C_MDOWN] == 0 { return; }
    let n = SQ_N.load(SeqCst);
    let ctx = ctx_anchor();
    if n == 0 && ctx.is_none() { return; }
    if GLW[0] == 0 {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return; }
        for (i, nm) in [&b"glBegin"[..], b"glEnd", b"glVertex2f", b"glEnable"].iter().enumerate() { GLW[i] = export(gl, nm); }
        if GLW.iter().any(|&f| f == 0) { GLW[0] = 0; return; }
    }
    let (begin, end, v): (FnB, FnE, FnV) = (core::mem::transmute(GLW[0]), core::mem::transmute(GLW[1]), core::mem::transmute(GLW[2]));
    let mut rc = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut rc) == 0 || rc[2] < 64 || rc[3] < 48 { return; }
    let (cw, ch) = (rc[2] as f32, rc[3] as f32);
    let (kx, ky) = (cw / SQ_W, ch / SQ_H);
    let s = 5.0 * ky;
    let (ax, yt, yb) = if let Some((fx, fy)) = ctx {
        let (px, py) = (fx * cw - s * 2.0, fy * ch);                    // left of the anchor: up arrow over down arrow
        (px, py - s * 0.6, py + s * 2.2)
    } else {
        let sq = &*core::ptr::addr_of!(SQ);
        let (mut top, mut bot, mut x) = (f32::MAX, f32::MIN, 0.0f32);
        for i in 0..n.min(sq.len()) { let (lx, ty, hh, _) = sq[i]; if ty < top { top = ty; x = lx; } if ty + hh > bot { bot = ty + hh; } }
        ((x + 6.0) * kx, top * ky - s * 1.6, bot * ky + s * 1.6)
    };
    (g.push_attrib)(0x000f_ffff); (g.push_cattrib)(1);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, ch as f64, 0.0, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, rc[2], rc[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    (g.color)(0.95, 0.95, 0.92, 1.0);
    if PADG_MAP[C_MUP] != 0 { begin(4); v(ax, yt - s); v(ax - s, yt + s * 0.4); v(ax + s, yt + s * 0.4); end(); }    // GL_TRIANGLES
    if PADG_MAP[C_MDOWN] != 0 { begin(4); v(ax, yb + s); v(ax + s, yb - s * 0.4); v(ax - s, yb - s * 0.4); end(); }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)(); (g.pop_attrib)();
}
