//! c47menu: the "2x" box in the laptop shop (a2-buymenu; owner 2026-12-10: "a native 2x checkbox next to all one
//! hand weapons to indicate you'd like to bring two"). [Menu] DualBuy=1 (build_mod: feature dual_pistols; default 0).
//!
//! Equipment page (StateEquipment, vtable 0x0feb69b0; +0x84 Activate 0x0fd31670, +0x94 buttons 0x0fd32a80): every
//! listed weapon has an entry in the state's map at +0x54 (vfunc 0x20(row flags) -> node, entry = node + 4: +4 price,
//! +0xc its checkbox, +0x28 row flags, +0x2c bought). Its checkbox is a ZBUTTON "Checkbutton_<name>" with command id
//! 0x10000000 | row flags; a click calls the toggle 0x0fd32c60(flags), which refunds / charges the entry's price AT
//! THAT MOMENT (probe_shop_money.py: tick at 550, price set to 1100, untick gives 1100 back). So 2x on = untick,
//! price x2, tick (the game charges double and refuses when the money is short - its own "credits" flash); 2x off =
//! the reverse. Unticking the row itself while 2x is on refunds double; the button hook then puts the price back.
//!
//! The box: a ZCHAROBJ "2x" (the row font BankGothic12) at the right of each pistol row's name, a child of the
//! checkbox's parent; the engine's click doesn't reach a text, so menu_proc hands left clicks here (db_msg) to test
//! against the boxes. Dim = off, bright "[2x]" = on.
//! Hand-over: the 2x pistols' hidden second copies (tools/rr_second_pistols.py: <item>2 in every mission, never in
//! the shop) are added to 47 when the mission's hero appears within a minute of the laptop closing
//! (MSG_ADDITEMTOINVENTORY with the Items_Group template, as checkpoint.rs does). Dual wield itself stays the
//! player's: hold Tab in the item menu and click both.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_EQUIP: usize = 0x0feb_69b0;
const EQUIP_ACT_FN: usize = 0x0fd3_1670;
const EQUIP_BTN_FN: usize = 0x0fd3_2a80;
const TOGGLE_FN: usize = 0x0fd3_2c60;               // thiscall(state, row flags), ret 4
const VT_BUTTON_: usize = 0x0feb_8be8;
const BOX_X: f32 = 356.0;                           // page x of the box (between the name and the ammo columns; game-checked)
const BOX_DY: f32 = 4.5;                            // down from the checkbox top, to sit on its text line
const COL_OFF: u32 = 0x0058_8a58;                   // 0x00bbggrr: dim laptop green (grey was invisible)
const COL_ON: u32 = 0x0090_ff90;
/// pistol row bit -> the hidden second copy (rr_second_pistols.SECOND)
const SECOND: [(u32, &[u8]); 7] = [
    (0x01, b"GunHardBaller2\0"), (0x80, b"GunSilverballer2\0"), (0x20, b"GunSilverballerSD2\0"),
    (0x04, b"GunBeretta92_2\0"), (0x40, b"GunBeretta92_Silenced2\0"), (0x02, b"GunDeserteagle2\0"),
    (0x10, b"GunDerringer2\0"),
];
const PISTOLS: u32 = 0x0102_0000;

static DB_ON_FLAG: AtomicUsize = AtomicUsize::new(0);   // [Menu] DualBuy and hooks in place
static DB_ACT_ORIG: AtomicUsize = AtomicUsize::new(0);
static DB_BTN_ORIG: AtomicUsize = AtomicUsize::new(0);
static DB_STATE: AtomicUsize = AtomicUsize::new(0);
static DB_ON: AtomicUsize = AtomicUsize::new(0);        // pistol bits with 2x on (this briefing)
static DB_PENDING: AtomicUsize = AtomicUsize::new(0);   // bits to hand over at the mission start
static DB_LAP_SEEN: AtomicUsize = AtomicUsize::new(0);  // last tick the laptop was up
static mut DB_BASE: [u32; 16] = [0; 16];                // the price before 2x, per bit index
static mut DB_BOX: [(usize, u32); 8] = [(0, 0); 8];     // (label, pistol bit)
static mut DB_BTN: [usize; 8] = [0; 8];                 // each box's checkbox (db_follow)
/// tests: boxes made | 2x toggles << 8 | refusals << 16 | items handed over << 24
static DB_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_dual_buy() -> usize { DB_DBG.load(SeqCst) }
/// tests: the 2x bits on now | pending << 16
#[no_mangle]
pub extern "system" fn c47menu_dual_bits() -> usize { DB_ON.load(SeqCst) | DB_PENDING.load(SeqCst) << 16 }

pub(crate) unsafe fn db_init(dlc: usize, vprot: FnVirtualProtect, fic: usize, on: bool) {
    if !on || NAV.is_none() { return; }
    let (sa, sb) = (rb(VT_EQUIP + 0x84, PREF_BASE, dlc), rb(VT_EQUIP + 0x94, PREF_BASE, dlc));
    let (oa, ob) = (u32at(sa), u32at(sb));
    if oa != rb(EQUIP_ACT_FN, PREF_BASE, dlc) || ob != rb(EQUIP_BTN_FN, PREF_BASE, dlc) { return; }
    DB_ACT_ORIG.store(oa, SeqCst); DB_BTN_ORIG.store(ob, SeqCst);
    if write(sb as *mut u8, &(db_button as usize as u32).to_le_bytes(), vprot, fic)
        && write(sa as *mut u8, &(db_activate as usize as u32).to_le_bytes(), vprot, fic) { DB_ON_FLAG.store(1, SeqCst); }
}

fn bit_index(bit: u32) -> usize { bit.trailing_zeros() as usize & 15 }

unsafe fn entry(nv: &Nav, state: usize, flags: u32) -> usize {
    if !ok(state, 0x58) || u32at(state) != rl(nv, VT_EQUIP) { return 0; }
    let map = state + 0x54;
    let f: unsafe extern "thiscall" fn(usize, u32) -> usize = core::mem::transmute(u32at(u32at(map) + 0x20));
    let node = f(map, flags);
    if node != 0 && ok(node + 4, 0x30) { node + 4 } else { 0 }
}
unsafe fn toggle(nv: &Nav, state: usize, flags: u32) {
    let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(rl(nv, TOGGLE_FN));
    f(state, flags);
}
unsafe fn bought(e: usize) -> bool { *((e + 0x2c) as *const u8) != 0 }

pub(crate) unsafe extern "thiscall" fn db_activate(this: usize, a: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(DB_ACT_ORIG.load(SeqCst));
    orig(this, a);
    if DB_STATE.swap(this, SeqCst) != this { DB_ON.store(0, SeqCst); DB_BOX = [(0, 0); 8]; DB_BTN = [0; 8]; }   // a new briefing
    if let Some(nv) = &NAV { db_sync(nv, this); }
}

unsafe extern "thiscall" fn db_button(this: usize, b: usize, arg: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) = core::mem::transmute(DB_BTN_ORIG.load(SeqCst));
    orig(this, b, arg);
    let Some(nv) = &NAV else { return };
    DB_STATE.store(this, SeqCst);
    // a row unticked while its 2x was on: the game refunded double - the price back to single, 2x off
    let on = DB_ON.load(SeqCst) as u32;
    for &(bit, _) in SECOND.iter() {
        if on & bit == 0 { continue; }
        let e = entry(nv, this, PISTOLS | bit);
        if e != 0 && !bought(e) {
            let base = DB_BASE[bit_index(bit)];
            if base != 0 { *((e + 4) as *mut u32) = base; }
            DB_ON.fetch_and(!(bit as usize), SeqCst);
        }
    }
    DB_PENDING.store(DB_ON.load(SeqCst), SeqCst);
    db_sync(nv, this);
}

/// The boxes: one per shown pistol checkbox (made once), colours / text from the 2x state.
unsafe fn db_sync(nv: &Nav, state: usize) {
    if !ok(state, 0x58) || u32at(state) != rl(nv, VT_EQUIP) { return; }
    let vb = rl(nv, VT_BUTTON_);
    let mut rows: [(usize, u32); 8] = [(0, 0); 8]; let mut n = 0usize;
    for_objects(nv, &mut |o| {
        if n >= 8 || u32at(o) != vb || !ok(o, 0xb8) { return; }
        let cmd = u32at(o + 0xb4) as u32;
        if cmd >> 28 != 1 || cmd & 0x0fff_0000 != PISTOLS { return; }
        let bit = cmd & 0xffff;
        if !SECOND.iter().any(|&(b, _)| b == bit) { return; }
        let nm = u32at(o + 0x34);
        if !ok(nm, 12) || core::slice::from_raw_parts(nm as *const u8, 12) != b"Checkbutton_" { return; }
        rows[n] = (o, bit); n += 1;
    });
    let font = {
        let fo = u32at(state + 0xe);
        if ok(fo, 4) && ok(u32at(fo), 0x4b4) && ok(u32at(u32at(fo) + 0x4b0), 1) {   // a live font holder (playtest 034 crash)
            let f: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(u32at(u32at(fo) + 0x4b0));
            f(fo, b"BankGothic12\0".as_ptr())
        } else { 0 }
    };
    for &(btn, bit) in rows[..n].iter() {
        let have = DB_BOX.iter().position(|&(l, b)| b == bit && l != 0 && ok(l, 0x48) && u32at(l + 0x44) == u32at(btn + 0x44));
        if let Some(k) = have { DB_BTN[k] = btn; continue; }
        if font == 0 { continue; }
        let par = u32at(btn + 0x44);
        if !ok(par, 0x48) { continue; }
        let (ax, _, _) = ancestry(nv, btn);                       // the parent's page position
        let l = nr_text(nv, par, b"RR2x\0", b"2x\0".as_ptr(), font, BOX_X - ax, f32at(btn + 0xc) + BOX_DY);
        if l == 0 { continue; }
        if let Some(k) = DB_BOX.iter().position(|s| s.0 == 0 || s.1 == bit) { DB_BOX[k] = (l, bit); DB_BTN[k] = btn; }
        DB_DBG.fetch_add(1, SeqCst);
    }
    let on = DB_ON.load(SeqCst) as u32;
    for &(l, bit) in DB_BOX.iter() {
        if l == 0 || !ok(l, 0x217) { continue; }
        let set_text: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u8 = core::mem::transmute(u32at(u32at(l) + 0x4e0));
        set_text(l, if on & bit != 0 { b"[2x]\0".as_ptr() } else { b"2x\0".as_ptr() }, 0);
        let set_col: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(l) + 0x488));
        set_col(l, if on & bit != 0 { COL_ON } else { COL_OFF });
    }
    db_follow(nv);
}

/// Game thread: each box stays on its checkbox's line and is shown only while the checkbox is (playtest 030: "the 2x
/// text overlaps the gun name" - the shop's long lists scroll by moving / hiding the rows, and a box made once at
/// the row's first place stayed there, over another row's name). Run after each sync and every ~100 ms while the
/// laptop is up (db_tick posts WM_DB_FOLLOW). Box and checkbox share a parent, so the y offset is the same.
static DB_MOVES: AtomicUsize = AtomicUsize::new(0);
/// tests: boxes moved onto their rows' new place (db_follow)
#[no_mangle]
pub extern "system" fn c47menu_dual_moves() -> usize { DB_MOVES.load(SeqCst) }
unsafe fn db_follow(nv: &Nav) {
    let vb = rl(nv, VT_BUTTON_);
    for k in 0..8 {
        let (l, _) = DB_BOX[k]; let b = DB_BTN[k];
        if l == 0 || b == 0 || !ok(l, 0x217) || !ok(b, 0xb8) || u32at(b) != vb || u32at(l + 0x44) != u32at(b + 0x44) { continue; }
        let ty = f32at(b + 0xc) + BOX_DY;
        let d = f32at(l + 0xc) - ty;
        if d > 0.25 || d < -0.25 {
            let pos: [f32; 3] = [f32at(l + 8), ty, f32at(l + 0x10)];
            let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(u32at(u32at(l) + 0x14c));
            set_pos(l, pos.as_ptr());
            DB_MOVES.fetch_add(1, SeqCst);
        }
        let (bs, ls) = (u32at(b + 0x3c) & SHOWN != 0, u32at(l + 0x3c) & SHOWN != 0);
        if bs != ls {                                             // vfunc 0x214(hide) (0x0fd467c0 hides state children so)
            let hide: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(l) + 0x214));
            hide(l, !bs as usize);
        }
    }
}

/// 2x on / off for one pistol row: the game's own toggle does the money (and refuses when short).
unsafe fn db_flip(nv: &Nav, state: usize, bit: u32) {
    let flags = PISTOLS | bit;
    let e = entry(nv, state, flags);
    if e == 0 { return; }
    let i = bit_index(bit);
    let sel = bought(e);
    if DB_ON.load(SeqCst) as u32 & bit == 0 {
        let base = u32at(e + 4) as u32;
        if sel { toggle(nv, state, flags); }                    // refund the single price
        *((e + 4) as *mut u32) = base * 2;
        toggle(nv, state, flags);                               // buy the pair (refused when the money is short)
        if !bought(e) {
            *((e + 4) as *mut u32) = base;
            if sel { toggle(nv, state, flags); }                 // back to the single one as before
            DB_DBG.fetch_add(1 << 16, SeqCst);
        } else {
            DB_BASE[i] = base; DB_ON.fetch_or(bit as usize, SeqCst);
        }
    } else {
        let base = DB_BASE[i];
        if sel { toggle(nv, state, flags); }                    // refund the pair
        if base != 0 { *((e + 4) as *mut u32) = base; }
        if sel { toggle(nv, state, flags); }                    // the single one again
        DB_ON.fetch_and(!(bit as usize), SeqCst);
    }
    DB_PENDING.store(DB_ON.load(SeqCst), SeqCst);
    DB_DBG.fetch_add(1 << 8, SeqCst);
}

static DB_EAT_UP: AtomicUsize = AtomicUsize::new(0);
/// menu_proc: a left click on a shown 2x box flips it (game thread).
pub(crate) unsafe fn db_msg(_h: usize, msg: u32, _wp: usize, _lp: isize) -> Option<isize> {
    if DB_ON_FLAG.load(SeqCst) == 0 { return None; }
    DB_HWND.store(_h, SeqCst);
    if msg == WM_DB { db_handover(); return Some(0); }
    if msg == WM_DB_FOLLOW { DB_FOLLOW_POSTED.store(0, SeqCst); if let Some(nv) = &NAV { db_follow(nv); } return Some(0); }
    if msg == 0x0202 && DB_EAT_UP.swap(0, SeqCst) != 0 { return Some(0); }
    if msg != 0x0201 || !laptop_up() { return None; }
    let Some(nv) = &NAV else { return None };
    let state = DB_STATE.load(SeqCst);
    if state == 0 { return None; }
    let Some((_, px, py, _)) = pointer(nv) else { return None };
    for k in 0..8 {
        let (l, bit) = DB_BOX[k];
        if l == 0 || !ok(l, 0x48) || u32at(l + 0x3c) & SHOWN == 0 { continue; }
        let (ax, ay, _) = ancestry(nv, l);
        let (x, y, hx, hy) = (ax + f32at(l + 8), ay + f32at(l + 0xc), f32at(l + 0x20), f32at(l + 0x24));
        if px >= x - 4.0 && px <= x + 2.0 * hx + 4.0 && py >= y - 2.0 && py <= y + 2.0 * hy.max(6.0) + 2.0 {
            db_flip(nv, state, bit);
            db_sync(nv, state);
            DB_EAT_UP.store(1, SeqCst);
            return Some(0);
        }
    }
    None
}

pub(crate) const WM_DB: u32 = 0x8000 + 0x0c4d;          // WM_APP + x: hand the 2x pistols over (game thread)
pub(crate) const WM_DB_FOLLOW: u32 = 0x8000 + 0x0c4e;   // the boxes follow their rows (game thread, db_follow)
static DB_FOLLOW_POSTED: AtomicUsize = AtomicUsize::new(0);
static DB_FOLLOW_AT: AtomicUsize = AtomicUsize::new(0);
static DB_HWND: AtomicUsize = AtomicUsize::new(0);
static DB_POSTED: AtomicUsize = AtomicUsize::new(0);

/// Worker tick: the laptop's last moment; once the mission's 47 is there, the hand-over is posted to the game thread.
pub(crate) unsafe fn db_tick(now: u32) {
    if DB_ON_FLAG.load(SeqCst) == 0 { return; }
    if laptop_up() {
        DB_LAP_SEEN.store(now as usize, SeqCst);
        let w = DB_HWND.load(SeqCst);
        if w != 0 && DB_STATE.load(SeqCst) != 0 && now.wrapping_sub(DB_FOLLOW_AT.load(SeqCst) as u32) >= 100
            && DB_FOLLOW_POSTED.swap(1, SeqCst) == 0 {
            DB_FOLLOW_AT.store(now as usize, SeqCst);
            if let Some(nv) = &NAV { (nv.post.unwrap())(w, WM_DB_FOLLOW, 0, 0); }
        }
        return;
    }
    if DB_PENDING.load(SeqCst) == 0 { return; }
    if now.wrapping_sub(DB_LAP_SEEN.load(SeqCst) as u32) > 60_000 { DB_PENDING.store(0, SeqCst); return; }
    let Some(nv) = &NAV else { return };
    let h = crate::restart::hero(nv);
    if h == 0 || !ok(h, 0x3030) || ((h + 0x3024) as *const i32).read_unaligned() <= 0 || !crate::checkpoint::hero_ids_ok(nv, h) { return; }
    let w = DB_HWND.load(SeqCst);
    if w != 0 && now.wrapping_sub(DB_POSTED.load(SeqCst) as u32) > 1000 {
        DB_POSTED.store(now as usize, SeqCst);
        (nv.post.unwrap())(w, WM_DB, 0, 0);
    }
}

/// menu_proc, WM_DB (game thread): the hidden second copies of the 2x pistols into 47's inventory.
pub(crate) unsafe fn db_handover() {
    let bits = DB_PENDING.load(SeqCst) as u32;
    if bits == 0 { return; }
    let Some(nv) = &NAV else { return };
    let h = crate::restart::hero(nv);
    if h == 0 || !ok(h, 0x3030) || !crate::checkpoint::hero_ids_ok(nv, h) { return; }
    let grp = crate::checkpoint::items_group(nv);
    if grp == 0 { return; }
    let add = crate::checkpoint::msg_id(nv, b"MSG_ADDITEMTOINVENTORY\0");
    let find: unsafe extern "thiscall" fn(usize, *const u8, usize) -> usize = core::mem::transmute(u32at(u32at(grp) + 0x3fc));
    let mut given = 0usize;
    for &(bit, name) in SECOND.iter() {
        if bits & bit == 0 { continue; }
        let t = find(grp, name.as_ptr(), 0);
        if t != 0 && ok(t - 4, 8) { let r = u32at(t - 4); if r != 0 { crate::checkpoint::send_hero(h, add, r); given += 1; } }
    }
    DB_PENDING.store(0, SeqCst);
    DB_DBG.fetch_add(given << 24, SeqCst);
}

/// Test export (playtest 030 "the 2x text overlaps the gun name"): for each shown 2x box, `out[k]` = 1 | overlaps << 8
/// (shown engine texts whose box meets ours) | (box page y - its checkbox's page y, rounded, + 128) << 16. Returns the
/// number of shown boxes. Read on the game thread's frame pause (lockstep), so the scan is safe.
#[no_mangle]
pub extern "system" fn c47menu_dual_layout(out: *mut u32) -> usize {
    unsafe {
        let Some(nv) = &NAV else { return 0 };
        let vc = rl(nv, 0x0feb_4b48);                       // ZCHAROBJ
        let vb = rl(nv, VT_BUTTON_);
        let mut n = 0usize;
        for k in 0..8 {
            let (l, bit) = DB_BOX[k];
            if l == 0 || !ok(l, 0x217) || u32at(l) != vc || u32at(l + 0x3c) & SHOWN == 0 { continue; }
            let (ax, ay, _) = ancestry(nv, l);
            let (x0, y0) = (ax + f32at(l + 8), ay + f32at(l + 0xc));
            let (x1, y1) = (x0 + 2.0 * f32at(l + 0x20), y0 + 2.0 * f32at(l + 0x24));
            let mut hits = 0u32; let mut dy = 0i32;
            for_objects(nv, &mut |o| {
                if o == l || !ok(o, 0x217) || u32at(o + 0x3c) & SHOWN == 0 { return; }
                if u32at(o) == vb && ok(o, 0xb8) && u32at(o + 0xb4) as u32 == 0x1000_0000 | PISTOLS | bit {
                    let (bx, by, _) = ancestry(nv, o); let _ = bx;
                    dy = ((y0 - (by + f32at(o + 0xc))) + 0.5) as i32;
                    return;
                }
                if u32at(o) != vc { return; }
                let nm = u32at(o + 0x34);
                if ok(nm, 2) && core::slice::from_raw_parts(nm as *const u8, 2) == b"RR" { return; }
                let (ox, oy, _) = ancestry(nv, o);
                let (a0, b0) = (ox + f32at(o + 8), oy + f32at(o + 0xc));
                let (a1, b1) = (a0 + 2.0 * f32at(o + 0x20), b0 + 2.0 * f32at(o + 0x24));
                if a0 < x1 && a1 > x0 && b0 < y1 - 1.0 && b1 > y0 + 1.0 { hits += 1; }
            });
            if !out.is_null() && n < 8 { *out.add(n) = 1 | hits << 8 | ((dy + 128).clamp(0, 255) as u32) << 16; }
            n += 1;
        }
        n
    }
}
