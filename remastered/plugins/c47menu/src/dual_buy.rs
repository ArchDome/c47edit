//! c47menu: the "[2x]" box in the laptop shop (a2-buymenu; owner 2026-12-10: "a native 2x checkbox next to all one
//! hand weapons to indicate you'd like to bring two"). [Menu] DualBuy=1 (build_mod: feature dual_pistols).
//!
//! Equipment page (StateEquipment, vtable 0x0feb69b0; +0x30 the laptop closes 0x0fd32660, +0x80 build the page
//! 0x0fd31840, +0x84 Activate 0x0fd31670, +0x94 buttons 0x0fd32a80): every listed weapon has an entry in the state's map
//! at +0x54 (vfunc 0x20(row flags) -> node, entry = node + 4: +4 price, +0xc its checkbox, +0x10 the ammo count's text,
//! +0x14 "+", +0x18 "-" (object ids), +0x28 row flags, +0x2c bought). Its checkbox is a ZBUTTON with command id
//! 0x10000000 | row flags; a click calls the toggle 0x0fd32c60(flags), which refunds / charges the entry's price AT THAT
//! MOMENT (probe_shop_money.py). So with 2x on the entry's price is the pair's: the row's own tick then gives both back.
//! The money rules are in dual_pure.rs (unit tests); the second gun of a ticked row is paid through the page's own
//! money call (vfunc 0xbc), because an untick would also sell the ammo picked for the row (0x0fd32fd0).
//!
//! The box: a ZCHAROBJ "[2x]" in the row's own font, a sibling of the row's texts, in a column of its own that ends
//! right before the ammo "-" button (dual_pure.rs box_x, from the live "-" button and the box's drawn width; the text line is
//! the ammo count's). dim = off, bright = on. A gun name that would reach the column is shortened with "..". The
//! engine's click doesn't reach a text, so menu_proc hands left clicks here (db_msg); the arrows / D-pad stop on the boxes
//! too (db_nav_rows, menu.rs nav_step), and Enter / A there is the same click.
//! Up to playtest 043 the box's x was 356 minus the list's place on the SCREEN, worked out once while the page was being
//! opened (its window not yet at its final place: 36 short, so 392 on a 4:3 screen). A wide screen centres the page; if
//! that shift is already in the sum by then, the boxes land on the gun names (853x480: page x 285). Read from the code;
//! test_shop_dual.py --old measures it.
//!
//! Hand-over: closing the briefing laptop writes the bought items' names to the store value lSelectedItems (0x0fd32660, the
//! string map 0x0ff03ce0), and 47's inventory is filled from it when the mission starts (0x0fcf3e60: each item from
//! Items_Group, then a magazine for each gun out of the bought ammo). The hidden second copies (tools/rr_second_pistols.py:
//! <item>2 in every mission, never in the shop) are added to that same list. (Until 2026-12-25 they were sent to 47 up to a
//! minute after the laptop closed: a longer start lost the paid gun, and a restart never had it.)
//! A restart goes through the laptop again, where the game ticks what was bought before: the pairs come back the same way
//! (DB_LAST, this laptop and profile only, as long as the game runs).
//! Dual wield itself stays the player's: hold Tab in the item menu and click both.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};
#[path = "dual_pure.rs"] mod dual_pure;                     // the box's place + the money (tools/tests/test_plugin_units.py)
use dual_pure::{box_x, name_limit, page_origin, pair_off, pair_on, shorten, Shop};

const VT_EQUIP: usize = 0x0feb_69b0;
const EQUIP_EXIT_FN: usize = 0x0fd3_2660;
const EQUIP_BUILD_FN: usize = 0x0fd3_1840;
const EQUIP_ACT_FN: usize = 0x0fd3_1670;
const EQUIP_BTN_FN: usize = 0x0fd3_2a80;
const TOGGLE_FN: usize = 0x0fd3_2c60;               // thiscall(state, row flags), ret 4
const SELECTED: usize = 0x0ff0_3ce0;                // the string map behind lSelectedItems
const MAP_ADD_FN: usize = 0x0fe7_fc40;              // thiscall(map, name) -> its value, 0 = was there already; ret 4
const VT_BUTTON_: usize = 0x0feb_8be8;
const VT_TEXT: usize = 0x0feb_4b48;                 // ZCHAROBJ
const LABEL: &[u8] = b"[2x]\0";
const COL_OFF: u32 = 0x0058_8a58;                   // dim laptop green (grey was invisible)
const COL_ON: u32 = 0x0090_ff90;
/// The list's window on the 640x480 page (0x0fd31840: 500 x 215 units): rows scrolled out of it are cut off there.
const LIST_TOP: f32 = 117.0;
const LIST_BOTTOM: f32 = 334.0;
/// pistol row bit -> the hidden second copy (rr_second_pistols.SECOND)
const SECOND: [(u32, &[u8]); 7] = [
    (0x01, b"GunHardBaller2\0"), (0x80, b"GunSilverballer2\0"), (0x20, b"GunSilverballerSD2\0"),
    (0x04, b"GunBeretta92_2\0"), (0x40, b"GunBeretta92_Silenced2\0"), (0x02, b"GunDeserteagle2\0"),
    (0x10, b"GunDerringer2\0"),
];
const PISTOLS: u32 = 0x0102_0000;

static DB_ON_FLAG: AtomicUsize = AtomicUsize::new(0);   // [Menu] DualBuy and hooks in place
static DB_EXIT_ORIG: AtomicUsize = AtomicUsize::new(0);
static DB_BUILD_ORIG: AtomicUsize = AtomicUsize::new(0);
static DB_ACT_ORIG: AtomicUsize = AtomicUsize::new(0);
static DB_BTN_ORIG: AtomicUsize = AtomicUsize::new(0);
static DB_STATE: AtomicUsize = AtomicUsize::new(0);     // the open laptop's Equipment page (0 = none)
static DB_ON: AtomicUsize = AtomicUsize::new(0);        // pistol bits with 2x on (this laptop)
static DB_LAST: AtomicUsize = AtomicUsize::new(0);      // the pairs bought when the laptop last closed ..
static DB_LAST_KEY: AtomicUsize = AtomicUsize::new(0);  // .. and which laptop + profile that was (0 = none)
static DB_KEY: AtomicUsize = AtomicUsize::new(0);       // the open laptop + profile (shop_key, read at the build)
static DB_CLOSED: AtomicUsize = AtomicUsize::new(0);    // the page db_exit has closed (its pairs = DB_LAST), until the next build
static mut DB_BASE: [i32; 7] = [0; 7];                  // one gun's price while 2x is on (index as SECOND)
static mut DB_BOX: [usize; 7] = [0; 7];                 // the labels
static DB_OLD_PLACE: AtomicUsize = AtomicUsize::new(0);  // env C47_DUAL_OLDX=1 (test_shop_dual's MUTATE, before pictures): the box where it was up to 043
/// tests: boxes made | 2x toggles << 8 | refusals << 16 | second guns put on the mission's list << 24 (low 8 bits of each)
static DB_DBG: [AtomicUsize; 4] = [const { AtomicUsize::new(0) }; 4];
#[no_mangle]
pub extern "system" fn c47menu_dual_buy() -> usize { (0..4).fold(0, |v, i| v | (DB_DBG[i].load(SeqCst) & 0xff) << (8 * i)) }
/// tests: the 2x bits on now | the pairs remembered from the last laptop << 16
#[no_mangle]
pub extern "system" fn c47menu_dual_bits() -> usize { DB_ON.load(SeqCst) | DB_LAST.load(SeqCst) << 16 }

pub(crate) unsafe fn db_init(dlc: usize, vprot: FnVirtualProtect, fic: usize, on: bool) {
    if !on || NAV.is_none() { return; }
    let hooks: [(usize, usize, &AtomicUsize, usize); 4] = [
        (0x30, EQUIP_EXIT_FN, &DB_EXIT_ORIG, db_exit as usize), (0x80, EQUIP_BUILD_FN, &DB_BUILD_ORIG, db_build as usize),
        (0x94, EQUIP_BTN_FN, &DB_BTN_ORIG, db_button as usize), (0x84, EQUIP_ACT_FN, &DB_ACT_ORIG, db_activate as usize)];
    if hooks.iter().any(|h| u32at(rb(VT_EQUIP + h.0, PREF_BASE, dlc)) != rb(h.1, PREF_BASE, dlc)) { return; }
    for h in hooks.iter() { h.2.store(rb(h.1, PREF_BASE, dlc), SeqCst); }
    // all four or none: without the exit hook a pair would be paid and not handed over
    for (i, h) in hooks.iter().enumerate() {
        if write(rb(VT_EQUIP + h.0, PREF_BASE, dlc) as *mut u8, &(h.3 as u32).to_le_bytes(), vprot, fic) { continue; }
        for g in hooks[..i].iter() { write(rb(VT_EQUIP + g.0, PREF_BASE, dlc) as *mut u8, &(rb(g.1, PREF_BASE, dlc) as u32).to_le_bytes(), vprot, fic); }
        return;
    }
    let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
    if ge != 0 {
        let ge: unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32 = core::mem::transmute(ge);
        let mut b = [0u8; 4];
        if ge(b"C47_DUAL_OLDX\0".as_ptr(), b.as_mut_ptr(), 4) > 0 && b[0] == b'1' { DB_OLD_PLACE.store(1, SeqCst); }
    }
    DB_ON_FLAG.store(1, SeqCst);
}

unsafe fn live_state(nv: &Nav, state: usize) -> bool { state != 0 && ok(state, 0x80) && u32at(state) == rl(nv, VT_EQUIP) }

pub(crate) unsafe fn entry(nv: &Nav, state: usize, flags: u32) -> usize {
    if !live_state(nv, state) { return 0; }
    let map = state + 0x54;
    let f: unsafe extern "thiscall" fn(usize, u32) -> usize = core::mem::transmute(u32at(u32at(map) + 0x20));
    let node = f(map, flags);
    if node != 0 && ok(node + 4, 0x30) { node + 4 } else { 0 }
}

/// The object behind an engine id (0x0fd302c0), 0 = gone.
unsafe fn by_id(nv: &Nav, id: usize) -> usize {
    let sm = u32at(nv.sysmem_var);
    if id == 0 || !ok(sm, 0x20) { return 0; }
    let i = id & 0x3ffff;
    let (gens, tab) = (u32at(sm + 9), u32at(sm + 0xd));
    if !ok(gens + 4 * i, 4) || !ok(tab + 4 * i, 4) || u32at(gens + 4 * i) != id >> 0x12 { return 0; }
    let p = u32at(tab + 4 * i);
    if ok(p, 0x48) { p } else { 0 }
}

/// One pistol row's entry as the money rules see it.
struct Row { state: usize, e: usize, flags: u32, toggle: usize, box_btn: usize }
impl Shop for Row {
    fn bought(&self) -> bool { unsafe { *((self.e + 0x2c) as *const u8) != 0 } }
    fn price(&self) -> i32 { unsafe { u32at(self.e + 4) as i32 } }
    fn set_price(&mut self, p: i32) { unsafe { ((self.e + 4) as *mut i32).write_unaligned(p) } }
    fn toggle(&mut self) {
        unsafe { let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(self.toggle); f(self.state, self.flags) }
    }
    fn adjust(&mut self, d: f64) -> f64 {
        unsafe { let f: unsafe extern "thiscall" fn(usize, f64) -> f64 = core::mem::transmute(u32at(u32at(self.state) + 0xbc)); f(self.state, d) }
    }
    fn checked(&self) -> bool { unsafe { *((self.state + 0x4a) as *const u8) != 0 } }
    /// The toggle's own refusal (flash, nothing charged): it is asked to tick this row at a price nobody has, then the row
    /// is put back; it also shows the checkbox unticked (button vfunc 0x498(1)), so tick it again (8, as 0x0fd32e2d).
    fn refuse(&mut self) {
        if !self.checked() || !self.bought() { return; }
        unsafe {
            let p = self.price();
            *((self.e + 0x2c) as *mut u8) = 0; self.set_price(i32::MAX);
            self.toggle();
            *((self.e + 0x2c) as *mut u8) = 1; self.set_price(p);
            if self.box_btn != 0 {
                let f: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(self.box_btn) + 0x498));
                f(self.box_btn, 8);
            }
        }
    }
}
/// The row, when the player can change it: listed, with a checkbox (none = above 47's price class, or a laptop that
/// sells nothing now).
unsafe fn row(nv: &Nav, state: usize, bit: u32) -> Option<Row> {
    let e = entry(nv, state, PISTOLS | bit);
    if e == 0 || *((state + 0x4b) as *const u8) == 0 { return None; }
    let box_btn = by_id(nv, u32at(e + 0xc));
    if box_btn == 0 || u32at(box_btn) != rl(nv, VT_BUTTON_) || !ok(box_btn, 0xb8) { return None; }
    Some(Row { state, e, flags: PISTOLS | bit, toggle: rl(nv, TOGGLE_FN), box_btn })
}

/// Which laptop and which profile this is (a hash, never 0).
unsafe fn shop_key(nv: &Nav) -> usize {
    let mut h: u32 = 0x811c_9dc5;
    for key in [&b"strLaptopScene\0"[..], &b"strCurrentProfile\0"[..]] {
        let mut b = [0u8; 128];
        let n = crate::armory::store_str(nv, key, &mut b);
        for &c in &b[..=n.min(127)] { h = (h ^ c as u32).wrapping_mul(0x0100_0193); }
    }
    h as usize | 1
}

/// The page is built (once per laptop, before anything is shown): the game has just ticked again what was bought here
/// before; the pairs among it are pairs again if the money is there.
unsafe extern "thiscall" fn db_build(this: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(DB_BUILD_ORIG.load(SeqCst));
    let first = *((this + 0x7c) as *const u8) == 0;             // 0x0fd31840's own "built" flag
    let r = orig(this);
    if !first { return r; }
    DB_STATE.store(this, SeqCst); DB_ON.store(0, SeqCst); DB_CLOSED.store(0, SeqCst); DB_BOX = [0; 7];
    let Some(nv) = &NAV else { return r };
    let key = shop_key(nv);
    DB_KEY.store(key, SeqCst);
    let last = DB_LAST.load(SeqCst) as u32;
    if last == 0 || key != DB_LAST_KEY.load(SeqCst) || u32at(this + 0x1a) == 1 { return r; }   // (1 = inside a mission)
    for (i, &(bit, _)) in SECOND.iter().enumerate() {
        if last & bit == 0 { continue; }
        let Some(mut w) = row(nv, this, bit) else { continue };
        if !w.bought() || (w.checked() && w.adjust(0.0) < w.price() as f64) { continue; }
        let base = w.price();
        if pair_on(&mut w) { DB_BASE[i] = base; DB_ON.fetch_or(bit as usize, SeqCst); }
    }
    r
}

/// The laptop closes: the game writes the bought items to lSelectedItems; the second guns follow.
unsafe extern "thiscall" fn db_exit(this: usize) {
    let orig: unsafe extern "thiscall" fn(usize) = core::mem::transmute(DB_EXIT_ORIG.load(SeqCst));
    let mut pairs = 0u32;
    let sells = u32at(this + 0x1a) != 1;                         // 1 = the laptop inside a mission: 0x0fd32660 writes nothing
    if let Some(nv) = &NAV {
        if DB_STATE.load(SeqCst) == this && sells {
            let on = DB_ON.load(SeqCst) as u32;
            for (i, &(bit, _)) in SECOND.iter().enumerate() {
                if on & bit == 0 { continue; }
                // the entry only, as the game's own list below: the page's buttons are gone by now, so row() found nothing and
                // a paid second gun was never handed over (shop_pair_probe.py, 2026-12-26)
                let e = entry(nv, this, PISTOLS | bit);
                if e != 0 && *((e + 0x2c) as *const u8) != 0 && u32at(e + 4) as i32 == 2 * DB_BASE[i] { pairs |= bit; }
            }
            DB_LAST_KEY.store(DB_KEY.load(SeqCst), SeqCst); DB_LAST.store(pairs as usize, SeqCst);
        } else if DB_CLOSED.load(SeqCst) == this && sells {
            pairs = DB_LAST.load(SeqCst) as u32;                 // closed twice: the game writes its list anew, so do we
        }
    }
    orig(this);
    if DB_STATE.load(SeqCst) == this { DB_CLOSED.store(this, SeqCst); }
    // (the 2x bits stay with the page: should it be shown again without a rebuild, its prices are still the pairs')
    let _ = DB_STATE.compare_exchange(this, 0, SeqCst, SeqCst);
    if pairs == 0 { return; }
    let Some(nv) = &NAV else { return };
    let map = rl(nv, SELECTED);
    if !ok(map, 0x1c) || !ok(u32at(map), 0x74) { return; }
    let add: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(rl(nv, MAP_ADD_FN));
    for &(bit, name) in SECOND.iter() {
        if pairs & bit == 0 { continue; }
        let v = add(map, name.as_ptr());                         // the map copies the name
        if v != 0 { *(v as *mut u32) = 0; DB_DBG[3].fetch_add(1, SeqCst); }
    }
}

pub(crate) unsafe extern "thiscall" fn db_activate(this: usize, a: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(DB_ACT_ORIG.load(SeqCst));
    let r = orig(this, a);
    // db_build saw it already, or db_exit just closed it: anything else is a page whose build was missed
    if DB_STATE.swap(this, SeqCst) != this && DB_CLOSED.load(SeqCst) != this { DB_ON.store(0, SeqCst); DB_BOX = [0; 7]; }
    if let Some(nv) = &NAV { db_sync(nv, this); }
    r
}

unsafe extern "thiscall" fn db_button(this: usize, b: usize, arg: usize) {
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) = core::mem::transmute(DB_BTN_ORIG.load(SeqCst));
    let tick = ok(b, 0xb8) && u32at(b + 0xb4) >> 28 == 1;        // (read first: the click may leave the page)
    orig(this, b, arg);
    if !tick || DB_STATE.load(SeqCst) != this { return; }        // "+" / "-": [FILL] presses hundreds of them
    let Some(nv) = &NAV else { return };
    // a row unticked while its 2x was on: the game gave both prices back - one gun's price again, 2x off
    let on = DB_ON.load(SeqCst) as u32;
    for (i, &(bit, _)) in SECOND.iter().enumerate() {
        if on & bit == 0 { continue; }
        let Some(mut w) = row(nv, this, bit) else { continue };
        if !w.bought() { w.set_price(DB_BASE[i]); DB_ON.fetch_and(!(bit as usize), SeqCst); }
    }
    db_sync(nv, this);
}

/// `l` is still one of our boxes' kind (ZCHAROBJ): readable is not enough to call through one.
unsafe fn live_text(nv: &Nav, l: usize) -> bool { l != 0 && ok(l, 0x217) && u32at(l) == rl(nv, VT_TEXT) }

/// A row's checkbox, "-" button and ammo count (the box's line), all children of one window.
unsafe fn parts(nv: &Nav, w: &Row) -> Option<(usize, usize, usize)> {
    let (minus, count) = (by_id(nv, u32at(w.e + 0x18)), by_id(nv, u32at(w.e + 0x10)));
    if minus == 0 || u32at(minus) != rl(nv, VT_BUTTON_) || !live_text(nv, count) { return None; }
    let par = u32at(w.box_btn + 0x44);
    if !ok(par, 0x48) || u32at(minus + 0x44) != par || u32at(count + 0x44) != par { return None; }
    Some((w.box_btn, minus, count))
}

/// The boxes: one per pistol row that can be ticked (made once), coloured from the 2x state.
unsafe fn db_sync(nv: &Nav, state: usize) {
    if !live_state(nv, state) { return; }
    let on = DB_ON.load(SeqCst) as u32;
    for (i, &(bit, _)) in SECOND.iter().enumerate() {
        let Some(w) = row(nv, state, bit) else { continue };
        let Some((btn, minus, count)) = parts(nv, &w) else { continue };
        let par = u32at(btn + 0x44);
        if !live_text(nv, DB_BOX[i]) || u32at(DB_BOX[i] + 0x44) != par {
            DB_BOX[i] = 0;
            let font = u32at(count + 0x20f);
            if font == 0 { continue; }
            let old = DB_OLD_PLACE.load(SeqCst) != 0;
            let x = if old { 356.0 - ancestry(nv, btn).0 } else { 0.0 };
            let l = nr_text(nv, par, b"RR2x\0", if old { b"2x\0".as_ptr() } else { LABEL.as_ptr() }, font, x, f32at(count + 0xc));
            if l == 0 { continue; }
            if !old { same_line(nv, l, count); }
            DB_BOX[i] = l; DB_DBG[0].fetch_add(1, SeqCst);
            if !old { fit_name(nv, par, minus, count, box_x(f32at(minus + 8), 2.0 * f32at(l + 0x20))); }
        }
        let set_col: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(u32at(DB_BOX[i]) + 0x488));
        set_col(DB_BOX[i], if on & bit != 0 { COL_ON } else { COL_OFF });
    }
    db_follow(nv);
}

/// A text's alignment (+0xb3, vfunc 0x4ac): low 4 bits across, high 4 bits up / down (0x10 = its top at y, 0 = where the font
/// puts it; 0x0fd1d230). A new text has 0x11, the page's rows have no up / down bits: at the same y the box was drawn 6
/// page units above its row (owner's shop, 2026-12-26). The box takes the count's.
const SET_ALIGN_FN: usize = 0x0fd1_d1f0;
unsafe fn same_line(nv: &Nav, l: usize, count: usize) {
    if u32at(u32at(l) + 0x4ac) != rl(nv, SET_ALIGN_FN) { return; }
    let f: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(rl(nv, SET_ALIGN_FN));
    f(l, 1 | (u32at(count + 0xb3) & 0xf0));
}

/// The gun's name must end before the box's column: too long = letters off the end, then ".." (the (i) page has it whole).
unsafe fn fit_name(nv: &Nav, par: usize, minus: usize, count: usize, bx: f32) {
    let mut name = 0usize;
    for_objects(nv, &mut |o| {
        if name != 0 || u32at(o + 0x44) != par || !live_text(nv, o) || u32at(o + 0xb3) != 1 { return; }
        if (f32at(o + 0xc) - f32at(count + 0xc)).abs() < 0.5 && f32at(o + 8) < f32at(minus + 8) && !ours(o) { name = o; }
    });
    if name == 0 || f32at(name + 8) + 2.0 * f32at(name + 0x20) <= name_limit(bx) { return; }
    let s = u32at(name + 0x10b);
    let (mut full, mut n) = ([0u8; 128], 0usize);
    while n < 127 && ok(s + n, 1) && *((s + n) as *const u8) != 0 { full[n] = *((s + n) as *const u8); n += 1; }
    let set_text: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u8 = core::mem::transmute(u32at(u32at(name) + 0x4e0));
    for keep in (1..n).rev() {
        let mut t = [0u8; 128];
        shorten(&full[..n], keep, &mut t);
        set_text(name, t.as_ptr(), 0);
        if f32at(name + 8) + 2.0 * f32at(name + 0x20) <= name_limit(bx) { break; }
    }
}
unsafe fn ours(o: usize) -> bool { let nm = u32at(o + 0x34); ok(nm, 2) && *(nm as *const u8) == b'R' && *((nm + 1) as *const u8) == b'R' }

/// Game thread: each box on its row's text line, before its "-" button, shown while the row's checkbox is (long lists
/// scroll by moving / hiding the rows). After each sync and every ~30 ms while the laptop is up (db_tick posts it).
static DB_MOVES: AtomicUsize = AtomicUsize::new(0);
/// tests: boxes moved onto their rows' new place (db_follow)
#[no_mangle]
pub extern "system" fn c47menu_dual_moves() -> usize { DB_MOVES.load(SeqCst) }
unsafe fn db_follow(nv: &Nav) {
    let state = DB_STATE.load(SeqCst);
    for (i, &(bit, _)) in SECOND.iter().enumerate() {
        let l = DB_BOX[i];
        if l == 0 || !live_text(nv, l) { continue; }
        let Some(w) = row(nv, state, bit) else { continue };
        let Some((btn, minus, count)) = parts(nv, &w) else { continue };
        if u32at(l + 0x44) != u32at(btn + 0x44) { continue; }
        let (mut tx, mut ty) = (box_x(f32at(minus + 8), 2.0 * f32at(l + 0x20)), f32at(count + 0xc));
        if DB_OLD_PLACE.load(SeqCst) != 0 { tx = f32at(l + 8); ty = f32at(btn + 0xc) + 4.5; }
        if (f32at(l + 8) - tx).abs() > 0.25 || (f32at(l + 0xc) - ty).abs() > 0.25 {
            let pos: [f32; 3] = [tx, ty, f32at(l + 0x10)];
            let set_pos: unsafe extern "thiscall" fn(usize, *const f32) = core::mem::transmute(u32at(u32at(l) + 0x14c));
            set_pos(l, pos.as_ptr());
            DB_MOVES.fetch_add(1, SeqCst);
        }
        let (bs, ls) = (u32at(btn + 0x3c) & SHOWN != 0, u32at(l + 0x3c) & SHOWN != 0);
        if bs != ls {                                             // vfunc 0x214(hide) (0x0fd467c0 hides state children so)
            let hide: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(l) + 0x214));
            hide(l, !bs as usize);
        }
    }
}

/// 2x on / off for one pistol row (dual_pure.rs).
unsafe fn db_flip(nv: &Nav, state: usize, i: usize) {
    let bit = SECOND[i].0;
    let Some(mut w) = row(nv, state, bit) else { return };
    if DB_ON.load(SeqCst) as u32 & bit == 0 {
        let base = w.price();
        if pair_on(&mut w) { DB_BASE[i] = base; DB_ON.fetch_or(bit as usize, SeqCst); } else { DB_DBG[2].fetch_add(1, SeqCst); }
    } else {
        pair_off(&mut w, DB_BASE[i]);
        DB_ON.fetch_and(!(bit as usize), SeqCst);
    }
    DB_DBG[1].fetch_add(1, SeqCst);
}

/// The logical screen's page corner (0, 0 on 4:3).
pub(crate) unsafe fn shop_origin(nv: &Nav) -> (f32, f32) {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x30) { return (0.0, 0.0); }
    let (w, h) = (((si + 0x19) as *const i32).read_unaligned() as f32, ((si + 0x1d) as *const i32).read_unaligned() as f32);
    if w >= 640.0 && h >= 480.0 { page_origin(w, h) } else { (0.0, 0.0) }
}

/// Box `i` on the screen (x0, y0, x1, y1): as wide as the text, as high as the row's "-" button, cut at the list's edge.
unsafe fn box_rect(nv: &Nav, i: usize) -> Option<(f32, f32, f32, f32)> {
    let l = DB_BOX[i];
    if !live_text(nv, l) || u32at(l + 0x3c) & SHOWN == 0 { return None; }
    let w = row(nv, DB_STATE.load(SeqCst), SECOND[i].0)?;
    let (_, minus, _) = parts(nv, &w)?;
    let (ax, ay, _) = ancestry(nv, l);
    let oy = shop_origin(nv).1;
    let (x0, y0) = (ax + f32at(l + 8), (ay + f32at(minus + 0xc)).max(oy + LIST_TOP));
    let (x1, y1) = (x0 + 2.0 * f32at(l + 0x20), (ay + f32at(minus + 0xc) + 2.0 * f32at(minus + 0x24)).min(oy + LIST_BOTTOM));
    if y1 - y0 < 4.0 { None } else { Some((x0, y0, x1, y1)) }
}

/// menu.rs nav_step: the shown boxes as targets for the arrows / D-pad (centre x, y, half size).
pub(crate) unsafe fn db_nav_rows(nv: &Nav, out: &mut [(f32, f32, f32, f32); 7]) -> usize {
    if DB_ON_FLAG.load(SeqCst) == 0 || DB_STATE.load(SeqCst) == 0 || !laptop_up() { return 0; }
    let mut n = 0;
    for i in 0..SECOND.len() {
        if let Some((x0, y0, x1, y1)) = box_rect(nv, i) { out[n] = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (x1 - x0) * 0.5, (y1 - y0) * 0.5); n += 1; }
    }
    n
}

static DB_EAT_UP: AtomicUsize = AtomicUsize::new(0);
/// menu_proc: a left click on a shown 2x box flips it (game thread).
pub(crate) unsafe fn db_msg(h: usize, msg: u32, _wp: usize, _lp: isize) -> Option<isize> {
    if DB_ON_FLAG.load(SeqCst) == 0 { return None; }
    DB_HWND.store(h, SeqCst);
    if msg == WM_DB_FOLLOW { DB_FOLLOW_POSTED.store(0, SeqCst); if let Some(nv) = &NAV { db_follow(nv); } return Some(0); }
    if msg == 0x0202 && DB_EAT_UP.swap(0, SeqCst) != 0 { return Some(0); }
    if (msg != 0x0201 && msg != 0x0203) || !laptop_up() { return None; }     // (0x203: the second click of a double click)
    let Some(nv) = &NAV else { return None };
    let state = DB_STATE.load(SeqCst);
    if !live_state(nv, state) { return None; }
    let Some((_, px, py, _)) = pointer(nv) else { return None };
    for i in 0..SECOND.len() {
        let Some((x0, y0, x1, y1)) = box_rect(nv, i) else { continue };
        if px >= x0 - 1.0 && px <= x1 + 1.0 && py >= y0 && py < y1 {
            db_flip(nv, state, i);
            db_sync(nv, state);
            DB_EAT_UP.store(1, SeqCst);
            return Some(0);
        }
    }
    None
}

pub(crate) const WM_DB_FOLLOW: u32 = 0x8000 + 0x0c4e;   // the boxes follow their rows (game thread, db_follow)
static DB_FOLLOW_POSTED: AtomicUsize = AtomicUsize::new(0);
static DB_FOLLOW_AT: AtomicUsize = AtomicUsize::new(0);
static DB_HWND: AtomicUsize = AtomicUsize::new(0);

/// Worker tick: while the laptop is up, the boxes are kept on their rows (on the game thread).
pub(crate) unsafe fn db_tick(now: u32) {
    if DB_ON_FLAG.load(SeqCst) == 0 || DB_STATE.load(SeqCst) == 0 || !laptop_up() { return; }
    let w = DB_HWND.load(SeqCst);
    if w == 0 || now.wrapping_sub(DB_FOLLOW_AT.load(SeqCst) as u32) < 30 || DB_FOLLOW_POSTED.swap(1, SeqCst) != 0 { return; }
    DB_FOLLOW_AT.store(now as usize, SeqCst);
    if let Some(nv) = &NAV { (nv.post.unwrap())(w, WM_DB_FOLLOW, 0, 0); }
}

/// Test export: every shown text and button of the window `page` is under (0 = the open Equipment page), 9 dwords each:
/// object, kind (1 text, 2 button, 3 our box, 4 [FILL]), x0, y0, x1, y1 (floats, 640x480 page units), its text (char*) or
/// command id, parent, alignment. A text's rectangle comes from its place, drawn width and alignment (+0xb3: 1 = from
/// the left, 2 = to the right, 4 = centred). Returns how many there are; at most `max` are written. Read on the frame pause.
#[no_mangle]
pub extern "system" fn c47menu_shop_rects(out: *mut u32, max: usize) -> usize {
    unsafe {
        let Some(nv) = &NAV else { return 0 };
        let state = DB_STATE.load(SeqCst);
        if !live_state(nv, state) { return 0; }
        let win = u32at(state + 8);
        let (ox, oy) = shop_origin(nv);
        let (vt, vb) = (rl(nv, VT_TEXT), rl(nv, VT_BUTTON_));
        let mut n = 0usize;
        for_objects(nv, &mut |o| {
            let v = u32at(o);
            if (v != vt && v != vb) || !ok(o, 0xb8) || u32at(o + 0x3c) & SHOWN == 0 { return; }
            let (mut p, mut under) = (o, false);
            for _ in 0..12 { p = u32at(p + 0x44); if !ok(p, 0x48) { break; } if p == win { under = true; break; } }
            if !under || (v == vt && !ok(o, 0x217)) { return; }
            let (ax, ay, _) = ancestry(nv, o);
            let (w, h) = (2.0 * f32at(o + 0x20), 2.0 * f32at(o + 0x24));
            let al = if v == vt { u32at(o + 0xb3) } else { 1 };
            let x0 = ax + f32at(o + 8) - ox - match al { 2 => w, 4 => w * 0.5, _ => 0.0 };
            let y0 = ay + f32at(o + 0xc) - oy;
            let kind = if v == vb { 2 } else if !ours(o) { 1 } else if DB_BOX.contains(&o) { 3 } else { 4 };
            if n < max && !out.is_null() {
                let rec = [o as u32, kind, x0.to_bits(), y0.to_bits(), (x0 + w).to_bits(), (y0 + h).to_bits(),
                           u32at(o + if v == vb { 0xb4 } else { 0x10b }) as u32, u32at(o + 0x44) as u32, al as u32];
                core::ptr::copy_nonoverlapping(rec.as_ptr(), out.add(9 * n), 9);
            }
            n += 1;
        });
        n
    }
}

/// Test export: pistol bit `bit`'s row: 1 listed | 2 ticked | 4 can be ticked | 8 has a box | price << 4; 0 = not listed.
#[no_mangle]
pub extern "system" fn c47menu_dual_row(bit: u32) -> usize {
    unsafe {
        let Some(nv) = &NAV else { return 0 };
        let state = DB_STATE.load(SeqCst);
        let e = entry(nv, state, PISTOLS | bit);
        if e == 0 { return 0; }
        let k = SECOND.iter().position(|s| s.0 == bit);
        1 | (*((e + 0x2c) as *const u8) != 0) as usize * 2 | row(nv, state, bit).is_some() as usize * 4
            | k.map_or(false, |k| live_text(nv, DB_BOX[k])) as usize * 8 | u32at(e + 4) << 4
    }
}

/// Test export: where to click pistol bit `bit`'s box (its centre, 640x480 page units: x | y << 16), 0 = no box shown.
#[no_mangle]
pub extern "system" fn c47menu_dual_box(bit: u32) -> usize {
    unsafe {
        let Some(nv) = &NAV else { return 0 };
        let Some(i) = SECOND.iter().position(|s| s.0 == bit) else { return 0 };
        let Some((x0, y0, x1, y1)) = box_rect(nv, i) else { return 0 };
        let (ox, oy) = shop_origin(nv);
        ((x0 + x1) * 0.5 - ox) as usize | (((y0 + y1) * 0.5 - oy) as usize) << 16
    }
}

/// Test export (test_shop_dual --mutate): set 47's money through the page's own call; returns the balance before.
#[no_mangle]
pub extern "system" fn c47menu_shop_money(set: i32) -> i32 {
    unsafe {
        let Some(nv) = &NAV else { return -1 };
        let state = DB_STATE.load(SeqCst);
        if !live_state(nv, state) { return -1; }
        let f: unsafe extern "thiscall" fn(usize, f64) -> f64 = core::mem::transmute(u32at(u32at(state) + 0xbc));
        let b = f(state, 0.0);
        if set >= 0 { f(state, set as f64 - b); }
        b as i32
    }
}
