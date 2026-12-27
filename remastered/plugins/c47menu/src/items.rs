//! c47menu: QuickItems (number keys) and WheelItems (mouse wheel) (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- QuickItems: number keys pick an item category
// The in-mission item menu (HitmanDlc ZWindows list "InventoryList", vtable 0xfeb41c8) has no pointer: SelectNext /
// SelectPrev (PageDown / PageUp) move a highlight bar, the fire button takes the highlighted item. Its rows are
// ZBUTTON children named after the item objects (GunHardBaller, CloseCombatPianoWire, ...; only owned items are shown,
// plus InvNothing = holster and InvCancel), 16 layout units apart with a gap between weapons and items. The bar's
// y is InventoryList +0xd4 (= row y + 4), and the first PageDown opens the menu with the bar on the item in hand.
// A quick key: PageDown (opens the menu), read the rows and the held item, pick the next owned item of the key's
// category after the held one (so pressing again cycles), step the bar there with PageDown / PageUp one press per
// ~50 ms (the game's own path; writing +0xd4 only moves the picture), then a left click takes it. All posted to the
// game window from the worker; the key itself never reaches the game.
pub(crate) const VT_INVLIST: usize = 0x0feb_41c8;
// The item menu's selection object (vtable 0xfeb3a3c): +0x50 = the selected row's ZBUTTON, which the fire button
// takes. Its slot +0x1c (0xfd15b00) runs every frame while the menu is shown; a stub there records `this`, so a pick
// can set the selection directly instead of stepping the bar (slot +0x7c, 0xfd16a90, is the PageDown/PageUp step).
pub(crate) const VT_SELCTL: usize = 0x0feb_3a3c;
pub(crate) const SELCTL_UPDATE: usize = 0x0fd1_5b00;
pub(crate) static QI_CTL: AtomicUsize = AtomicUsize::new(0);
pub(crate) static QI_REQ: AtomicUsize = AtomicUsize::new(0);                 // jump request: target row button (0 = none)
pub(crate) static QI_REQ_UNTIL: AtomicUsize = AtomicUsize::new(0);           // give the stub until then
pub(crate) static QI_HOOKED: AtomicUsize = AtomicUsize::new(0);              // 1 = the stub is in place
pub(crate) static mut QI_SELBAR: usize = 0;                                   // the menu's Inventory_Select highlight
// Q44 (tasks/notes/q44-geom-root.md): the jump used to also write the bar's y (row y + 4 = 14 + 16 k) straight to
// QI_SELBAR + 0xc, an address found by name in the object table from the worker thread and checked only for being
// readable. Both owner crashes at a level end (041 C2_2 [ext+0xc] = 46.0, 018 C1_4 = 14.0) had exactly such a y in a
// geom's extension block. The write was never needed: the stub ends with the selection's vfunc 0xa4 = 0x0fd16970, the
// engine's own bar mover (through the bar's ref). [Menu] BarViaEngine=1 (default) = only the engine moves the bar;
// 0 = the old raw write as well (mutate's sabotage).
pub(crate) static QI_BAR_POKE: AtomicUsize = AtomicUsize::new(0);
pub(crate) unsafe fn qi_bar_poke(by: f32) {
    if QI_BAR_POKE.load(SeqCst) != 0 && QI_SELBAR != 0 && ok(QI_SELBAR, 0x10) { ((QI_SELBAR + 0xc) as *mut f32).write_unaligned(by); }
}

/// Stub for the selection object's slot +0x1c: mov [QI_CTL], ecx ; jmp original.
pub(crate) unsafe fn qi_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect) -> bool {
    let slot = (rb(VT_SELCTL + 0x1c, PREF_BASE, dlc)) as *mut u32;
    let orig = rb(SELCTL_UPDATE, PREF_BASE, dlc);
    if slot.read_unaligned() as usize != orig { return false; }
    let req = QI_REQ.as_ptr() as usize;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x89, 0x0d]); c.u32(QI_CTL.as_ptr() as usize);           // mov [QI_CTL],ecx
    c.put(&[0x83, 0x3d]); c.u32(req); c.put(&[0x00]);                // cmp dword [QI_REQ],0
    c.put(&[0x74, 0x00]); let j_none = c.n;                          // je orig
    c.put(&[0x56, 0x8b, 0xf1]);                                      // push esi ; mov esi,ecx
    c.put(&[0x80, 0x7e, 0x24, 0x00]);                                // cmp byte [esi+0x24],0  (menu active, as the step checks)
    c.put(&[0x74, 0x00]); let j_off = c.n;                           // je done (request stays pending)
    c.put(&[0x8b, 0x4e, 0x50, 0x85, 0xc9]);                          // mov ecx,[esi+0x50] ; test ecx,ecx
    c.put(&[0x74, 0x00]); let j_noold = c.n;                         // je set
    c.put(&[0x8b, 0x01, 0x6a, 0x00, 0x6a, 0x00]);                    // mov eax,[ecx] ; push 0 ; push 0
    c.put(&[0xff, 0xb6, 0xd8, 0x00, 0x00, 0x00]);                    // push dword [esi+0xd8]
    c.put(&[0xff, 0x90, 0x68, 0x02, 0x00, 0x00]);                    // call [eax+0x268]   old row off
    c.b[j_noold - 1] = (c.n - j_noold) as u8;
    c.put(&[0x8b, 0x0d]); c.u32(req);                                // mov ecx,[QI_REQ]
    c.put(&[0x89, 0x4e, 0x50]);                                      // mov [esi+0x50],ecx
    c.put(&[0x8b, 0x01, 0x6a, 0x00, 0x6a, 0x01]);                    // mov eax,[ecx] ; push 0 ; push 1
    c.put(&[0xff, 0xb6, 0xd8, 0x00, 0x00, 0x00]);                    // push dword [esi+0xd8]
    c.put(&[0xff, 0x90, 0x68, 0x02, 0x00, 0x00]);                    // call [eax+0x268]   new row on
    c.put(&[0x8b, 0x06, 0x8b, 0xce]);                                // mov eax,[esi] ; mov ecx,esi
    c.put(&[0xff, 0x90, 0xa4, 0x00, 0x00, 0x00]);                    // call [eax+0xa4]    (as the step ends)
    c.put(&[0xc7, 0x05]); c.u32(req); c.u32(0);                      // mov dword [QI_REQ],0
    c.b[j_off - 1] = (c.n - j_off) as u8;
    c.put(&[0x8b, 0xce, 0x5e]);                                      // done: mov ecx,esi ; pop esi
    c.b[j_none - 1] = (c.n - j_none) as u8;
    c.put(&[0xe9]); let at = mem as usize + c.n; c.u32(0);           // orig: jmp original
    let rel = (orig as i32).wrapping_sub((at + 4) as i32);
    c.b[c.n - 4..c.n].copy_from_slice(&rel.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    // startup-death-1224: can't fault if the loader / another patcher takes the page back (vprot.rs write_nofault)
    let _ = vprot;
    crate::vprot::write_nofault(slot as *mut u8, &(mem as u32).to_le_bytes())
}
// Playtest 006 (owner: "Q drops everything in his hands; make it Holster like in the inventory"): the key the player's
// Hitman.cfg maps to EmptyHands (stock Q) is taken here (window.rs) and runs the item menu's own InvNothing row - the
// inventory's Holster - through the quick-key machinery below, with the click at once (QI_HOLSTER = a hidden extra slot
// after the eight quick slots, pattern "InvNothing", never highlight-only). The pad's Y (it posts the same scan code) too.
pub(crate) const QI_HOLSTER: usize = 8;
pub(crate) static QI_HOLSTER_SC: AtomicUsize = AtomicUsize::new(0);          // scan code (bit 8 = extended), 0 = off
/// Worker, at start: read the key, set the slot's pattern.
pub(crate) unsafe fn holster_init() {
    let sc = cfg_scan(b"\"EmptyHands\"");
    for (i, c) in b"InvNothing".iter().enumerate() { QI_PAT[QI_HOLSTER][i] = *c; }
    QI_HOLSTER_SC.store(sc, SeqCst);
}
/// mouse_turn.rs cfg_reload (a rebind on the stock key list): the holster key again (once holster_init ran).
pub(crate) unsafe fn holster_rescan() {
    if QI_READY.load(SeqCst) == 0 { return; }
    QI_HOLSTER_SC.store(cfg_scan(b"\"EmptyHands\""), SeqCst);
}
/// Does this key message carry the holster key?
pub(crate) fn holster_hit(lp: isize) -> bool {
    let b = QI_HOLSTER_SC.load(SeqCst);
    b != 0 && ((lp as usize >> 16) & 0xff) | if (lp as usize >> 24) & 1 != 0 { 0x100 } else { 0 } == b
}
fn qi_takes() -> bool { QI_TAKE.load(SeqCst) != 0 || QI_SLOT.load(SeqCst) == QI_HOLSTER + 1 }
pub(crate) const QI_SLOTS: usize = 8;                     // 1-6, 0, and 9 = binoculars (Quick8; playtest 018)
// Playtest 004 (Half-Life 2 style): a quick key only HIGHLIGHTS - the menu opens with the bar on the next item of that
// kind (again = the next one) and the player takes it with the click (pad: Fire), like the wheel. ini QuickTake=1 =
// the old behaviour (the key takes it at once).
pub(crate) static QI_TAKE: AtomicUsize = AtomicUsize::new(0);
static QI_FOUND: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut QI_KEY: [usize; QI_SLOTS] = [0; QI_SLOTS];             // virtual key per slot (0 = unused)
pub(crate) static mut QI_PAT: [[u8; 256]; QI_SLOTS + 1] = [[0; 256]; QI_SLOTS + 1];  // "A,B*,-C" patterns, case-insensitive
pub(crate) static QI_READY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static QI_SLOT: AtomicUsize = AtomicUsize::new(0);                // pending slot + 1 (0 = idle)
pub(crate) static QI_PHASE: AtomicUsize = AtomicUsize::new(0);
pub(crate) static QI_AT: AtomicUsize = AtomicUsize::new(0);                  // next action (GetTickCount)
pub(crate) static QI_UNTIL: AtomicUsize = AtomicUsize::new(0);               // give up after this
pub(crate) static QI_HWND: AtomicUsize = AtomicUsize::new(0);
pub(crate) static QI_LIST: AtomicUsize = AtomicUsize::new(0);                // cached InventoryList object
pub(crate) static QI_PRESSES: AtomicUsize = AtomicUsize::new(0);
pub(crate) static QI_TARGET: AtomicUsize = AtomicUsize::new(0);              // target row y (f32 bits)
pub(crate) static QI_DIR: AtomicUsize = AtomicUsize::new(0);                 // key held down in phase 4 (0x22 / 0x21)
pub(crate) static mut QI_ROWS: [(f32, usize); 64] = [(0.0, 0); 64];          // (row y, button) sorted by y
pub(crate) static mut QI_NROWS: usize = 0;
/// Last pick for tests: bit 31 = done, low bits = rows seen; QI_LAST_NAME = the picked button's name pointer.
pub(crate) static QI_LAST: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_quick() -> usize { QI_LAST.load(SeqCst) }

pub(crate) fn lower(c: u8) -> u8 { c.to_ascii_lowercase() }

/// Does the item name (C string at `nm`) match one pattern (`p`, no commas; trailing '*' = prefix)?
pub(crate) unsafe fn qi_match(nm: usize, p: &[u8]) -> bool {
    let (pre, star) = if p.last() == Some(&b'*') { (&p[..p.len() - 1], true) } else { (p, false) };
    for (i, &c) in pre.iter().enumerate() {
        let x = *((nm + i) as *const u8);
        if x == 0 || lower(x) != lower(c) { return false; }
    }
    star || *((nm + pre.len()) as *const u8) == 0
}

/// Patterns of a slot: calls f(pattern, excluded) for each comma-separated entry.
pub(crate) unsafe fn qi_patterns(slot: usize, f: &mut dyn FnMut(&[u8], bool)) {
    let s = &QI_PAT[slot];
    let n = s.iter().position(|&c| c == 0).unwrap_or(s.len());
    for part in s[..n].split(|&c| c == b',') {
        let mut a = 0; let mut b = part.len();
        while a < b && part[a] == b' ' { a += 1; }
        while b > a && part[b - 1] == b' ' { b -= 1; }
        if a == b { continue; }
        if part[a] == b'-' { if b > a + 1 { f(&part[a + 1..b], true); } } else { f(&part[a..b], false); }
    }
}

/// Rank of a row's item in the slot's list (pattern order), None = not in this category.
pub(crate) unsafe fn qi_rank(slot: usize, nm: usize) -> Option<usize> {
    if QI_PAT[slot][0] == b'?' && QI_PAT[slot][1] == 0 {          // "?" = every row no other slot takes
        if qi_match(nm, b"Inv*") { return None; }                   // InvNothing (holster) / InvCancel
        for s in 0..QI_SLOTS {
            if s != slot && QI_PAT[s][0] != 0 && !(QI_PAT[s][0] == b'?' && QI_PAT[s][1] == 0) && qi_rank(s, nm).is_some() { return None; }
        }
        return Some(0);
    }
    let mut excluded = false; let mut rank = None; let mut i = 0;
    qi_patterns(slot, &mut |p, ex| {
        if qi_match(nm, p) { if ex { excluded = true; } else if rank.is_none() { rank = Some(i); } }
        i += 1;
    });
    if excluded { None } else { rank }
}

pub(crate) unsafe fn qi_list(nv: &Nav) -> usize {
    let vt = rl(nv, VT_INVLIST);
    let c = QI_LIST.load(SeqCst);
    // Q44: the menu is made again by every load (a new InventoryList), and a freed list can keep its vtable bytes:
    // the cache holds only while the engine's object table still says this ref is this object (checkpoint.rs obj_of)
    if c != 0 && ok(c - 4, 0xdc) && u32at(c) == vt && crate::checkpoint::obj_of(nv, u32at(c - 4)) == c { return c; }
    let mut found = 0;
    for_objects(nv, &mut |p| {
        if found != 0 || u32at(p) != vt { return; }
        let nm = u32at(p + 0x34);
        if ok(nm, 14) && core::slice::from_raw_parts(nm as *const u8, 14) == b"InventoryList\0" { found = p; }
    });
    QI_LIST.store(found, SeqCst);
    found
}

/// The rows of the open menu, sorted by y.
pub(crate) unsafe fn qi_rows(nv: &Nav, list: usize) {
    let vt = rl(nv, VT_BUTTON);
    QI_NROWS = 0; QI_SELBAR = 0;
    for_objects(nv, &mut |b| {
        if u32at(b + 0x44) == list && u32at(b) != vt {
            let nm = u32at(b + 0x34);
            if ok(nm, 17) && core::slice::from_raw_parts(nm as *const u8, 17) == b"Inventory_Select\0" { QI_SELBAR = b; }
        }
        if QI_NROWS >= 64 || u32at(b) != vt || u32at(b + 0x44) != list || u32at(b + 0x3c) & SHOWN == 0 { return; }
        if !ok(u32at(b + 0x34), 1) { return; }
        let y = f32at(b + 0xc);
        let mut i = QI_NROWS;
        while i > 0 && QI_ROWS[i - 1].0 > y { QI_ROWS[i] = QI_ROWS[i - 1]; i -= 1; }
        QI_ROWS[i] = (y, b); QI_NROWS += 1;
    });
}

/// Index of the row under the highlight bar.
pub(crate) unsafe fn qi_cur(list: usize) -> usize {
    let bar = f32at(list + 0xd4) - 4.0;
    let mut best = 0; let mut bd = f32::MAX;
    for i in 0..QI_NROWS { let d = (QI_ROWS[i].0 - bar).abs(); if d < bd { bd = d; best = i; } }
    best
}

/// The row to pick for `slot` with row `held` in hand: the next owned item of the category below the held one in the
/// menu (wrapping), else its topmost; None = nothing of that kind owned. Menu order only (rows sorted by y): owner,
/// playtest 020 - "2" with three pistols picked the Beretta SD before the Hardballer listed above it (it went by
/// the slot's pattern order first).
pub(crate) unsafe fn qi_pick(slot: usize, held: usize) -> Option<usize> {
    let nm_of = |i: usize| u32at(QI_ROWS[i].1 + 0x34);
    let key = |i: usize| qi_rank(slot, nm_of(i)).map(|_| i);             // menu order (top to bottom)
    let mut first: Option<(usize, usize)> = None; let mut next: Option<(usize, usize)> = None;
    let hk = if held < QI_NROWS { key(held) } else { None };
    for i in 0..QI_NROWS {
        let k = match key(i) { Some(k) => k, None => continue };
        if first.map_or(true, |f| k < f.0) { first = Some((k, i)); }
        if let Some(h) = hk { if k > h && next.map_or(true, |n| k < n.0) { next = Some((k, i)); } }
    }
    next.or(first).map(|v| v.1)
}

/// Game thread (window hook, before a quick key starts): does 47 own an item of slot `slot`'s kind? Playtest 018
/// (owner): a key for an item he doesn't have must do nothing - no "Nothing of that kind" message, and no item menu
/// flashing open and shut. Reads his inventory the way the saves do (checkpoint.rs: MSG_GETINVENTORYLIST, each
/// wrapper's Items_Group template = the menu row's name) and ranks the names like the menu rows. None = can't tell
/// (no hero / message table, no Items_Group, a wrapper without a template): the key opens the menu as before.
pub(crate) unsafe fn qi_owns(slot: usize) -> Option<bool> {
    let Some(nv) = &NAV else { return None };
    let h = hero(nv);
    if !hero_ids_ok(nv, h) { return None; }
    let grp = items_group(nv);
    if grp == 0 { return None; }
    let mut ws = [0usize; crate::checkpoint::INV_MAX];
    let n = inventory(nv, h, &mut ws);
    let mut unknown = false;
    for &w in &ws[..n] {
        // reserve ammo is in the list too (model AmmoSMG, AmmoRifle556, PistolAmmo ...; template "Ammonition" or none)
        // and never a menu row
        let model = obj_name(u32at(w + 0x70));
        if model != 0 && (qi_match(model, b"Ammo*") || qi_match(model, b"PistolAmmo")) { continue; }
        let nm = obj_name(template_of(grp, w));
        // no model at all (giveall leaves some; seen since the list is read past its 32nd item): no weapon, so a slot of
        // named kinds passes over it; the "everything else" slot still can't tell
        if model == 0 && !(QI_PAT[slot][0] == b'?' && QI_PAT[slot][1] == 0) { continue; }
        if nm == 0 { unknown = true; continue; }
        if qi_rank(slot, nm).is_some() { return Some(true); }
    }
    QI_OWNS_DBG.fetch_add(1, SeqCst);
    if unknown { None } else { Some(false) }
}
/// Tests: how many quick-key checks found nothing of the kind in 47's inventory (+1 each, "can't tell" included) ...
pub(crate) static QI_OWNS_DBG: AtomicUsize = AtomicUsize::new(0);
/// ... and how many keys were dropped because of it.
pub(crate) static QI_NONE_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_quick_none() -> usize { QI_NONE_DBG.load(SeqCst) | (QI_OWNS_DBG.load(SeqCst) << 16) }

/// A posted key-down needs a game frame of its own before its key-up: posted 40 ms apart in wall time, both landed in one
/// frame when frames were slow and the game ignored the press (the menu then opened only on a retry ~1.5 s later; found
/// by test_weapon_wheel, 2026-12-18). The press records the mission frame count; the release waits for 2 more frames
/// (or 200 ms, so a paused / frameless game never keeps the key down).
static QI_DOWN_MS: AtomicUsize = AtomicUsize::new(0);
pub(crate) static KEY_DOWN_FRAME: AtomicUsize = AtomicUsize::new(0);
pub(crate) unsafe fn key_release_ok(pressed_ms: u32, now: u32) -> bool {
    let ms = now.wrapping_sub(pressed_ms);
    if ms >= 200 { return true; }
    ms >= 40 && (CUI_PTR.load(SeqCst) == 0 || CUI_FRAMES.load(SeqCst).wrapping_sub(KEY_DOWN_FRAME.load(SeqCst)) >= 2)
}
pub(crate) unsafe fn qi_key(h: usize, vk: usize, up: bool) {
    if !up { KEY_DOWN_FRAME.store(CUI_FRAMES.load(SeqCst), SeqCst); }
    if let Some(nv) = &NAV {
        let sc: isize = if vk == 0x22 { 0x51 } else { 0x49 };
        let lp = 1 | (sc << 16) | (1 << 24) | if up { 3 << 30 } else { 0 };
        (nv.post.unwrap())(h, if up { 0x0101 } else { 0x0100 }, vk, lp);
    }
}

/// Worker side (every ~10 ms): open the menu, read it, step the bar, click.
pub(crate) unsafe fn qi_tick(now: u32) {
    let slot = QI_SLOT.load(SeqCst);
    if slot == 0 { return; }
    let due = |at: usize| now.wrapping_sub(at as u32) < 0x8000_0000;
    if !due(QI_AT.load(SeqCst)) { return; }
    let h = QI_HWND.load(SeqCst);
    let nv = match &NAV { Some(n) => n, None => { QI_SLOT.store(0, SeqCst); return } };
    let stop = |release: bool| {
        if release { let d = QI_DIR.swap(0, SeqCst); if d != 0 { qi_key(h, d, true); } }
        QI_SLOT.store(0, SeqCst); QI_PHASE.store(0, SeqCst);
    };
    if due(QI_UNTIL.load(SeqCst)) && QI_PHASE.load(SeqCst) != 0 { stop(true); return; }
    let list = qi_list(nv);
    let open = list != 0 && u32at(list + 0x3c) & SHOWN != 0;
    match QI_PHASE.load(SeqCst) {
        0 => {                                                   // open the menu (unless it already is)
            QI_UNTIL.store(now.wrapping_add(3000) as usize, SeqCst);
            QI_PRESSES.store(0, SeqCst);
            if open { QI_PHASE.store(2, SeqCst); return; }
            qi_key(h, 0x22, false); QI_DIR.store(0x22, SeqCst);
            QI_PHASE.store(1, SeqCst); QI_AT.store(now.wrapping_add(40) as usize, SeqCst); QI_DOWN_MS.store(now as usize, SeqCst);
        }
        1 => { if !key_release_ok(QI_DOWN_MS.load(SeqCst) as u32, now) { return; }
               qi_key(h, 0x22, true); QI_DIR.store(0, SeqCst); QI_PHASE.store(2, SeqCst);
               QI_AT.store(now.wrapping_add(30) as usize, SeqCst); }
        2 => {                                                   // wait for the menu, read rows + held item
            if !open { QI_AT.store(now.wrapping_add(10) as usize, SeqCst); return; }
            qi_rows(nv, list);
            if QI_NROWS == 0 { stop(false); return; }
            let held = qi_cur(list);
            let pick = qi_pick(slot - 1, held);
            // playtest 018 (owner): no "Nothing of that kind" message any more - nothing owned = nothing happens
            QI_FOUND.store(pick.is_some() as usize, SeqCst);           // nothing of that kind: the click puts the menu away
            let target = pick.unwrap_or(held);                        // none owned: take what's in hand (closes)
            QI_TARGET.store(QI_ROWS[target].0.to_bits() as usize, SeqCst);
            QI_LAST.store(QI_NROWS, SeqCst);
            // fast path: ask the stub to move the selection to the target on the game thread (what a PageDown step
            // does, in one go), then click. Only if the selection object looks right: its vtable, and +0x50 holding
            // one of this menu's rows. Target = item in hand: no jump, the click below takes it.
            let c = QI_CTL.load(SeqCst);
            if target != held && QI_HOOKED.load(SeqCst) == 1 && c != 0 && ok(c, 0x60) && u32at(c) == rl(nv, VT_SELCTL) {
                let cur = u32at(c + 0x50);
                if (0..QI_NROWS).any(|i| QI_ROWS[i].1 == cur) {
                    QI_REQ.store(QI_ROWS[target].1, SeqCst);
                    QI_REQ_UNTIL.store(now.wrapping_add(500) as usize, SeqCst);
                    QI_PHASE.store(6, SeqCst); QI_AT.store(now.wrapping_add(10) as usize, SeqCst);
                    return;
                }
            }
            QI_PHASE.store(3, SeqCst);
        }
        3 => {                                                   // bar on the target? click : one more press
            if !open { stop(false); return; }
            let cur = qi_cur(list);
            let ty = f32::from_bits(QI_TARGET.load(SeqCst) as u32);
            let ti = (0..QI_NROWS).find(|&i| QI_ROWS[i].0 == ty).unwrap_or(cur);
            if ti == cur && !qi_takes() && QI_FOUND.load(SeqCst) == 1 {   // highlight only: done
                QI_LAST.store(QI_NROWS | (ti << 8) | 0x8000_0000, SeqCst);
                stop(false); return;
            }
            if ti == cur {
                let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
                let c = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
                (nv.post.unwrap())(h, 0x0201, 1, c); CLICK_AT.store(c as usize, SeqCst);
                QI_LAST.store(QI_NROWS | (ti << 8) | 0x8000_0000, SeqCst);
                QI_PHASE.store(5, SeqCst); QI_AT.store(now.wrapping_add(50) as usize, SeqCst);
                return;
            }
            if QI_PRESSES.fetch_add(1, SeqCst) > 80 { stop(false); return; }
            // the bar wraps at both ends: go the shorter way round
            let fwd = (ti + QI_NROWS - cur) % QI_NROWS;
            let vk = if fwd * 2 <= QI_NROWS { 0x22 } else { 0x21 };
            qi_key(h, vk, false); QI_DIR.store(vk, SeqCst);
            QI_PHASE.store(4, SeqCst); QI_AT.store(now.wrapping_add(25) as usize, SeqCst);
        }
        // (a press the game missed - down and up in one frame - costs a retry: the bar is re-read every step)
        4 => { let d = QI_DIR.swap(0, SeqCst); if d != 0 { qi_key(h, d, true); }
               QI_PHASE.store(3, SeqCst); QI_AT.store(now.wrapping_add(25) as usize, SeqCst); }
        6 => {                                                   // jump done on the game thread? then click
            if QI_REQ.load(SeqCst) != 0 {
                if !open || now.wrapping_sub(QI_REQ_UNTIL.load(SeqCst) as u32) < 0x8000_0000 {
                    QI_REQ.store(0, SeqCst);                         // not taken: step the bar instead
                    QI_PHASE.store(if open { 3 } else { 0 }, SeqCst);
                    if !open { stop(false); }
                    return;
                }
                QI_AT.store(now.wrapping_add(10) as usize, SeqCst); return;
            }
            // the stub took the jump, but the menu may have closed meanwhile (list 0 = nothing to write to; Antigravity
            // 12-25): no bar write and no click on whatever is under the centre now
            if !open { stop(false); return; }
            let ty = f32::from_bits(QI_TARGET.load(SeqCst) as u32);
            let ti = (0..QI_NROWS).find(|&i| QI_ROWS[i].0 == ty).unwrap_or(0);
            let by = QI_ROWS[ti].0 + 4.0;
            ((list + 0xd4) as *mut f32).write_unaligned(by);
            qi_bar_poke(by);
            if !qi_takes() {                                        // highlight only: the player clicks
                QI_LAST.store(QI_NROWS | (ti << 8) | 0x4000_0000 | 0x8000_0000, SeqCst);
                stop(false); return;
            }
            let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
            let cc = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
            (nv.post.unwrap())(h, 0x0201, 1, cc); CLICK_AT.store(cc as usize, SeqCst);
            QI_LAST.store(QI_NROWS | (ti << 8) | 0x4000_0000 | 0x8000_0000, SeqCst);   // bit 30 = jumped
            QI_PHASE.store(5, SeqCst); QI_AT.store(now.wrapping_add(50) as usize, SeqCst);
        }
        _ => {                                                   // release the click
            (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize);
            stop(false);
        }
    }
}
// ---------------------------------------------------------------- WheelItems: the mouse wheel cycles items
// The game ignores WM_MOUSEWHEEL. In a mission the wheel now steps through the item menu like modern Hitman: the first
// notch opens it (PageDown - the bar starts on the item in hand) and every notch steps one row (down = PageDown =
// next, up = PageUp). The player confirms with the left mouse button (the game's own click takes the highlighted
// row; pad: Fire). Playtest 003 (2026-11-30): the old automatic take 0.7 s after the last notch picked items the
// player was only scrolling past - it is now opt-in (ini WheelTakeMs, 0 = off = default). The game's own keys do
// all the work (posted to the window by the worker, one press per ~50 ms). Not while a quick key runs.
pub(crate) static WHEEL_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static W_PEND: AtomicIsize = AtomicIsize::new(0);                 // notches not stepped yet (+ = down / next)
pub(crate) static W_LAST: AtomicUsize = AtomicUsize::new(0);                 // last notch (GetTickCount)
pub(crate) static W_STATE: AtomicUsize = AtomicUsize::new(0);                // 0 idle, 1 opening, 2 open, 3 key down, 4 click down
pub(crate) static W_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static W_FAT: AtomicUsize = AtomicUsize::new(0);                  // the same wait in mission frames
// Playtest 004: "the wheel feels delayed". The waits below were fixed milliseconds (first step ~130 ms after the
// notch, then 50 ms a step); the game only needs a frame or two between them. Each wait now ends after `f` frames
// (CUI updates) OR the old ms, whichever comes first - never slower than before, ~6 ms a step at 165 fps.
unsafe fn w_wait(now: u32, ms: u32, f: usize) {
    W_AT.store(now.wrapping_add(ms) as usize, SeqCst);
    W_FAT.store(CUI_FRAMES.load(SeqCst).wrapping_add(f), SeqCst);
}
pub(crate) static W_UNTIL: AtomicUsize = AtomicUsize::new(0);
/// when wheel_tick pressed its key: the release waits for key_release_ok (2 frames and 40 ms), as wheel.rs does
static W_DOWN_MS: AtomicUsize = AtomicUsize::new(0);
pub(crate) static W_DIR: AtomicUsize = AtomicUsize::new(0);
pub(crate) static W_HWND: AtomicUsize = AtomicUsize::new(0);
pub(crate) static W_OPEN_AT: AtomicUsize = AtomicUsize::new(0);              // when the menu was first seen open (0 = not yet)
pub(crate) static WHEEL_TAKE_MS: AtomicUsize = AtomicUsize::new(0);  // ini WheelTakeMs: auto-take after quiet ms (0 = wait for the click)

// The context menu (playtest 004: "the wheel is broken in the context menu"). The in-mission UI object CUI (vtable
// 0xfeb1fb4; slot +0x1c = per-frame update 0xfcf26f0, thiscall, ret 4) holds the context menu CrossHairSelection at
// +0xc; its byte +4 = menu open. The stock wheel (SelectPrev1/SelectNext1, read in 0xfcf2eb0) steps the open menu -
// but the WheelItems branch of the window hook took EVERY notch in a mission, so the open context menu never got one.
// A stub on the update slot records the CUI; while its context menu is open the wheel goes to the game.
pub(crate) const VT_CUI: usize = 0x0feb_1fb4;
pub(crate) const CUI_UPDATE: usize = 0x0fcf_26f0;
pub(crate) static CUI_PTR: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CUI_FRAMES: AtomicUsize = AtomicUsize::new(0);              // CUI updates = mission frames drawn
/// Stub for CUI slot +0x1c: mov [CUI_PTR], ecx ; jmp original (the original pops its own stack argument).
pub(crate) unsafe fn cui_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect) -> bool {
    let slot = (rb(VT_CUI + 0x1c, PREF_BASE, dlc)) as *mut u32;
    let orig = rb(CUI_UPDATE, PREF_BASE, dlc);
    if slot.read_unaligned() as usize != orig { return false; }
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x89, 0x0d]); c.u32(CUI_PTR.as_ptr() as usize);          // mov [CUI_PTR],ecx
    c.put(&[0xff, 0x05]); c.u32(CUI_FRAMES.as_ptr() as usize);       // inc dword [CUI_FRAMES] (mission frames)
    c.put(&[0xe9]); let at = mem as usize + c.n; c.u32(0);           // jmp original
    let rel = (orig as i32).wrapping_sub((at + 4) as i32);
    c.b[c.n - 4..c.n].copy_from_slice(&rel.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    write(slot as *mut u8, &(mem as u32).to_le_bytes(), vprot, 0)
}
/// The in-mission context menu is open (CUI seen and its CrossHairSelection's open byte set).
pub(crate) unsafe fn ctx_menu_open() -> bool {
    let cui = CUI_PTR.load(SeqCst);
    let Some(nv) = &NAV else { return false };
    let Some(bad) = nv.bad else { return false };
    if cui < 0x10000 || bad(cui as *const u8, 0x20) != 0 { return false; }
    let cs = u32at(cui + 0xc);
    cs > 0x10000 && bad(cs as *const u8, 0x10) == 0 && *((cs + 4) as *const u8) == 1
}
/// Test export: (context menu open << 31) | the CUI object.
#[no_mangle]
pub extern "system" fn c47menu_ctx() -> usize { unsafe { ((ctx_menu_open() as usize) << 31) | (CUI_PTR.load(SeqCst) & 0x7fff_ffff) } }

pub(crate) unsafe fn wheel_reset() { W_STATE.store(0, SeqCst); W_PEND.store(0, SeqCst); W_OPEN_AT.store(0, SeqCst); }

pub(crate) unsafe fn wheel_tick(now: u32) {
    let st = W_STATE.load(SeqCst);
    if st == 0 && W_PEND.load(SeqCst) == 0 { return; }
    let due = |at: usize| now.wrapping_sub(at as u32) < 0x8000_0000;
    let fdue = CUI_PTR.load(SeqCst) != 0 && (CUI_FRAMES.load(SeqCst).wrapping_sub(W_FAT.load(SeqCst)) as isize) >= 0;
    if !due(W_AT.load(SeqCst)) && !fdue { return; }
    let nv = match &NAV { Some(n) => n, None => { wheel_reset(); return } };
    let h = W_HWND.load(SeqCst);
    let list = qi_list(nv);
    let open = list != 0 && u32at(list + 0x3c) & SHOWN != 0;
    match st {
        0 => {
            W_UNTIL.store(now.wrapping_add(3000) as usize, SeqCst);
            if open { W_STATE.store(2, SeqCst); W_OPEN_AT.store((now as usize).max(1), SeqCst); return; }   // already open: no wait
            W_OPEN_AT.store(0, SeqCst);
            qi_key(h, 0x22, false); W_DOWN_MS.store(now as usize, SeqCst); W_STATE.store(1, SeqCst); w_wait(now, 40, 1);
        }
        1 => {
            if !key_release_ok(W_DOWN_MS.load(SeqCst) as u32, now) { w_wait(now, 10, 1); return; }   // one frame is not enough at high fps
            qi_key(h, 0x22, true); W_STATE.store(2, SeqCst); w_wait(now, 30, 1);
        }
        2 => {
            if !open {                                           // not open (yet), or closed by the player
                if due(W_UNTIL.load(SeqCst)) || W_PEND.load(SeqCst) == 0 { wheel_reset(); }
                w_wait(now, 10, 1); return;
            }
            W_UNTIL.store(now.wrapping_add(3000) as usize, SeqCst);
            // a step right after the menu appears is lost: let it run ~60 ms first
            let oa = W_OPEN_AT.load(SeqCst);
            if oa == 0 { W_OPEN_AT.store((now as usize).max(1), SeqCst); w_wait(now, 60, 2); return; }
            let p = W_PEND.load(SeqCst);
            if p != 0 {
                let vk = if p > 0 { 0x22 } else { 0x21 };
                W_PEND.fetch_sub(if p > 0 { 1 } else { -1 }, SeqCst);
                qi_key(h, vk, false); W_DIR.store(vk, SeqCst); W_DOWN_MS.store(now as usize, SeqCst);
                W_STATE.store(3, SeqCst); w_wait(now, 25, 1); return;
            }
            let take = WHEEL_TAKE_MS.load(SeqCst) as u32;
            if take != 0 && now.wrapping_sub(W_LAST.load(SeqCst) as u32) >= take {   // opt-in: quiet = take the highlighted item
                let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
                let c = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
                (nv.post.unwrap())(h, 0x0201, 1, c); CLICK_AT.store(c as usize, SeqCst);
                W_STATE.store(4, SeqCst); w_wait(now, 50, 2);
            } else { w_wait(now, 20, 1); }
        }
        3 => {
            if !key_release_ok(W_DOWN_MS.load(SeqCst) as u32, now) { w_wait(now, 10, 1); return; }
            qi_key(h, W_DIR.load(SeqCst), true); W_STATE.store(2, SeqCst); w_wait(now, 25, 1);
        }
        _ => {
            (nv.post.unwrap())(h, 0x0202, 0, CLICK_AT.load(SeqCst) as isize);
            wheel_reset();
        }
    }
}
