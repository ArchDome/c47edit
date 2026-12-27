//! c47menu: the Armory, first cut (a2-buymenu; owner 2026-12-10, tasks/notes/re-armory.md stages 2 + 3). [Armory]
//! Enabled=1 (build_mod: feature `armory`, default off; needs `profiles` and the rating screen).
//!
//! Unlock: a mission that ends WELL (rating.rs rt_screen_begin) with a weapon in 47's inventory (checkpoint.rs
//! inventory -> template names) unlocks it for the current profile: C47Saves\<key>\armory.ini [Unlocked] <item>=1
//! (profiles.rs folder; never Hitman.sav). A hidden 2x copy (dual_buy.rs, `<item>2`) counts as its first copy. Only
//! weapons count (a shop-table row in sections close combat .. heavy). Loading a save never takes an unlock back.
//!
//! Shop: the laptop's StateEquipment fills its list from the level's 24 masks (vtable slot +0x8 = 0x0fd30a70,
//! thiscall(state, a, b), ret 8; each listed row -> AddAvailableEquipment 0x0fd316e0 thiscall(state, row, tier)).
//! After the stock fill, each unlocked weapon's row is added with tier 1, but only when the next mission has the
//! weapon's item group (c47menu.ini [Armory] <mission tag> = the mission zip's weapon groups, written by build_mod;
//! a mission without a list gets nothing added) - otherwise the purchase could never be handed over. The laptop
//! must have the group too: AddAvailableEquipment itself refuses ("Unable to find item"), price and preview come
//! from it. A row the laptop already lists in a richer tier (shown above a bank balance) is moved to tier 1. The mission tag = the first "C<d>_<d>" in
//! the store string strLaptopScene (else strPreScene).
//!
//! The devs' cheat profile ("Kim Bo Kastekniv", any case) unlocks everything by itself: armory.ini is neither read nor
//! written for it. No profile = nothing stored, the shop stays stock.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_EQUIP: usize = 0x0feb_69b0;
const FILL_FN: usize = 0x0fd3_0a70;
const ADD_FN: usize = 0x0fd3_16e0;
const TABLE_LEA: usize = 0x0fd3_0c2a;         // lea eax, [ecx + table] in the first fill loop (shop_rows.rs repoints it)
const WEAPON_SECTIONS: u32 = 0x007f_0000;      // close combat .. heavy (0x800000 = equipment)
const CHEAT: &[u8] = b"kim bo kastekniv";
const FILE: &[u8] = b"armory.ini\0";
const SECT: &[u8] = b"Unlocked\0";
/// the hidden 2x copies (rr_second_pistols.SECOND) -> their first copy
const SECOND: [(&[u8], &[u8]); 7] = [
    (b"GunHardBaller2", b"GunHardBaller"), (b"GunSilverballer2", b"GunSilverballer"), (b"GunSilverballerSD2", b"GunSilverballerSD"),
    (b"GunBeretta92_2", b"GunBeretta92"), (b"GunBeretta92_Silenced2", b"GunBeretta92_Silenced"),
    (b"GunDeserteagle2", b"GunDeserteagle"), (b"GunDerringer2", b"GunDerringer"),
];

static AR_ON: AtomicUsize = AtomicUsize::new(0);
static AR_FILL_ORIG: AtomicUsize = AtomicUsize::new(0);
/// tests: rows added at the last fill | unlocks written at the last mission end << 8 | fills seen << 16 |
/// cheat profile seen << 30 | hook in place << 31
static AR_DBG: AtomicUsize = AtomicUsize::new(0);
static mut AR_SCENE: [u8; 128] = [0; 128];     // tests: the store string the last fill read
static mut AR_TAG: [u8; 8] = [0; 8];
static mut AR_LINE: [u8; 160] = [0; 160];       // "Unlocked: Beretta 92, Uzi" for this mission's rating screen ("" = none)
/// short names for the line (the table's item names otherwise)
const NICE: [(&[u8], &[u8]); 31] = [
    (b"CloseCombatKnifePentagon", b"Pentagon knife"), (b"CloseCombatKnifeOyabun", b"Oyabun knife"),
    (b"CloseCombatPianoWire", b"Fibre wire"), (b"CloseCombatKnifeMeatCleaver", b"Meat cleaver"),
    (b"CloseCombatKnifeKitchen", b"Kitchen knife"), (b"Shuriken", b"Shuriken"), (b"CloseCombatStungun", b"Stun gun"),
    (b"PoisonInjection", b"Poison syringe"), (b"GunHardBaller", b"Hardballer"), (b"GunSilverballer", b"Silverballer"),
    (b"GunSilverballerSD", b"Silverballer SD"), (b"GunDeserteagle", b"Desert Eagle"), (b"GunBeretta92", b"Beretta 92"),
    (b"GunBeretta92_Silenced", b"Beretta 92 SD"), (b"GunLugerP08", b"Luger P08"), (b"GunDerringer", b"Derringer"),
    (b"SubUzi", b"Uzi"), (b"SubHKMP5", b"MP5"), (b"SubHKMP5SD", b"MP5 SD"), (b"RifleM16A2", b"M16"),
    (b"RifleKalasknikovAK103", b"AK-103"), (b"RifleKalashnikovAK47", b"AK-47"), (b"RifleWaltherWA2000", b"WA2000"),
    (b"RifleR93Tactical", b"R93 sniper rifle"), (b"RifleBlowgun", b"Blowgun"), (b"RiflePersuaderWood", b"Persuader"),
    (b"GunSawnOffShotgun", b"Sawn-off shotgun"), (b"RifleFranchiPA3Pumpgun", b"Franchi pump shotgun"),
    (b"RifleM60", b"M60"), (b"RifleMinigun", b"Minigun"), (b"CloseCombatChineseSword", b"Chinese sword"),
];
fn nice(name: &[u8]) -> &[u8] { for (a, b) in NICE.iter() { if lower_eq(a, name) { return b; } } name }

#[no_mangle]
pub extern "system" fn c47menu_armory() -> usize { AR_DBG.load(SeqCst) }
/// Tests: the scene string (i = 0) or the mission tag (i = 1) the last fill used, into buf[..128].
#[no_mangle]
pub unsafe extern "system" fn c47menu_armory_scene(i: usize, buf: *mut u8) -> usize {
    if buf.is_null() { return 0; }
    let src: &[u8] = if i == 0 { &*core::ptr::addr_of!(AR_SCENE) } else { &*core::ptr::addr_of!(AR_TAG) };
    let n = src.iter().position(|&c| c == 0).unwrap_or(src.len()).min(127);
    for k in 0..n { *buf.add(k) = src[k]; }
    *buf.add(n) = 0; n
}

pub(crate) unsafe fn ar_init(dlc: usize, vprot: FnVirtualProtect, fic: usize, on: bool) {
    if !on || NAV.is_none() { return; }
    let slot = rb(VT_EQUIP + 0x8, PREF_BASE, dlc);
    let orig = u32at(slot);
    if orig != rb(FILL_FN, PREF_BASE, dlc) { return; }
    AR_FILL_ORIG.store(orig, SeqCst);
    if write(slot as *mut u8, &(ar_fill as usize as u32).to_le_bytes(), vprot, fic) {
        AR_ON.store(1, SeqCst); AR_DBG.fetch_or(1 << 31, SeqCst);
    }
}

fn lower_eq(a: &[u8], b: &[u8]) -> bool { a.len() == b.len() && a.eq_ignore_ascii_case(b) }
fn cz(b: &[u8]) -> &[u8] { &b[..b.iter().position(|&c| c == 0).unwrap_or(b.len())] }
unsafe fn cstr_at(p: usize, out: &mut [u8]) -> usize {
    let mut n = 0;
    while n + 1 < out.len() && ok(p + n, 1) && *((p + n) as *const u8) != 0 { out[n] = *((p + n) as *const u8); n += 1; }
    out[n] = 0; n
}

/// None = no profile (store nothing, add nothing); Some(true) = the cheat profile.
unsafe fn profile() -> Option<bool> {
    let nm = crate::profiles::pf_current_name();
    let n = cz(&nm);
    if n.is_empty() { return None; }
    if lower_eq(n, CHEAT) { AR_DBG.fetch_or(1 << 30, SeqCst); return Some(true); }
    Some(false)
}

/// The live shop table (shop_rows.rs may have moved it).
unsafe fn table(nv: &Nav) -> usize {
    let lea = rl(nv, TABLE_LEA);
    if !ok(lea, 6) || *(lea as *const u8) != 0x8d { return 0; }
    let t = u32at(lea + 2);
    if ok(t, 24) { t } else { 0 }
}
/// The weapon row with this name (case-blind), 0 = none.
unsafe fn weapon_row(nv: &Nav, name: &[u8]) -> usize {
    let t = table(nv);
    if t == 0 { return 0; }
    for i in 0..256 {
        let r = t + 24 * i;
        if !ok(r, 24) { break; }
        let fl = u32at(r) as u32;
        if fl == 0 { break; }
        if fl & WEAPON_SECTIONS == 0 { continue; }
        let mut b = [0u8; 48];
        let p = u32at(r + 4);
        if p == 0 || cstr_at(p, &mut b) == 0 { continue; }
        if lower_eq(cz(&b), name) { return r; }
    }
    0
}

// ---------------------------------------------------------------- unlock at the mission end
/// rating.rs rt_screen_begin: a mission ended well.
pub(crate) unsafe fn ar_mission_done(nv: &Nav) {
    if AR_ON.load(SeqCst) == 0 { return; }
    *core::ptr::addr_of_mut!(AR_LINE) = [0; 160];
    let cheat = match profile() { None => return, Some(c) => c };
    if cheat { return; }
    let h = sus_hero_ptr(nv);
    let grp = crate::checkpoint::items_group(nv);
    if h == 0 || grp == 0 { return; }
    let mut ws = [0usize; crate::checkpoint::INV_MAX];
    let n = crate::checkpoint::inventory(nv, h, &mut ws);
    let mut new = 0usize;
    let mut line = Buf::new(); let mut shown = 0usize;
    for &w in ws.iter().take(n) {
        let t = crate::checkpoint::template_of(grp, w);
        let p = crate::checkpoint::obj_name(t);
        if p == 0 { continue; }
        let mut b = [0u8; 48];
        if cstr_at(p, &mut b) == 0 { continue; }
        let mut name: &[u8] = cz(&b);
        for (two, one) in SECOND.iter() { if lower_eq(name, two) { name = one; break; } }
        let r = weapon_row(nv, name);
        if r == 0 { continue; }
        let mut rn = [0u8; 48]; cstr_at(u32at(r + 4), &mut rn);         // store the table's spelling
        if crate::profiles::pf_ini_get(FILE, SECT, &rn, 0) != 0 { continue; }
        let mut v = Buf::new(); v.s(b"1");
        crate::profiles::pf_ini_put(FILE, SECT, &rn, &v);
        new += 1;
        if shown < 2 { line.s(if shown == 0 { b"Unlocked: " } else { b", " }).s(nice(cz(&rn))); shown += 1; }
    }
    if new > shown { line.s(b" +").u((new - shown) as u32).s(b" more"); }
    let l = &mut *core::ptr::addr_of_mut!(AR_LINE);
    *l = [0; 160];
    for k in 0..line.n.min(159) { l[k] = line.b[k]; }
    AR_DBG.store((AR_DBG.load(SeqCst) & !0xff00) | (new.min(255) << 8), SeqCst);
}

/// rating.rs rt_panel: how many lines ar_panel will draw (0 or 1).
pub(crate) unsafe fn ar_lines() -> usize { (AR_ON.load(SeqCst) != 0 && (*core::ptr::addr_of!(AR_LINE))[0] != 0) as usize }
/// rating.rs rt_panel: "Unlocked: ..." under the profile lines when this mission unlocked weapons.
pub(crate) unsafe fn ar_panel(g: &Gl, hdc: usize, ch: f32, e: &crate::rating::end_rows::EndRows, k: &mut usize) {
    if ar_lines() == 0 { return; }
    let l = &*core::ptr::addr_of!(AR_LINE);
    crate::sa_font::sf_draw(g, hdc, l, None, ch * e.foot(*k), (0.98, 0.85, 0.35), 0.85, crate::sa_font::SHADOW | crate::sa_font::TIGHT);     // 2 names: wider than the window = not drawn
    *k += 1;
}
/// Tests: the last "Unlocked: ..." line into buf[..160].
#[no_mangle]
pub unsafe extern "system" fn c47menu_armory_line(buf: *mut u8) -> usize {
    if buf.is_null() { return 0; }
    let l = &*core::ptr::addr_of!(AR_LINE);
    let n = l.iter().position(|&c| c == 0).unwrap_or(159);
    for k in 0..n { *buf.add(k) = l[k]; }
    *buf.add(n) = 0; n
}

// ---------------------------------------------------------------- the shop
pub(crate) unsafe fn store_str(nv: &Nav, key: &[u8], out: &mut [u8]) -> usize {
    out[0] = 0;
    let mgr = crate::checkpoint::msg_mgr(nv);
    if mgr == 0 { return 0; }
    let g: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x2c));
    let st = g(mgr);
    if !ok(st, 8) || !ok(u32at(st), 0xc8) { return 0; }
    let has: unsafe extern "thiscall" fn(usize, *const u8, u32) -> u8 = core::mem::transmute(u32at(u32at(st) + 0xc4));
    if has(st, key.as_ptr(), 0) == 0 { return 0; }
    let get: unsafe extern "thiscall" fn(usize, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(st) + 0xb0));
    let s = get(st, key.as_ptr(), 2);
    if !ok(s, 1) { return 0; }
    cstr_at(s, out)
}
/// The first "C<digit>_<digit>" (+ letters/digits up to '_' '-' '.' '/' or the end) in s.
fn tag_in(s: &[u8], out: &mut [u8; 8]) -> bool {
    let s = cz(s);
    for i in 0..s.len().saturating_sub(3) {
        if (s[i] == b'C' || s[i] == b'c') && s[i + 1].is_ascii_digit() && s[i + 2] == b'_' && s[i + 3].is_ascii_digit() {
            *out = [0; 8];
            let mut n = 0;
            while i + n < s.len() && n < 7 && (n < 4 || s[i + n].is_ascii_alphanumeric()) { out[n] = s[i + n].to_ascii_uppercase(); n += 1; }
            return true;
        }
    }
    false
}
fn in_list(list: &[u8], word: &[u8]) -> bool {
    cz(list).split(|&c| c == b',' || c == b' ').any(|w| !w.is_empty() && lower_eq(w, word))
}

unsafe extern "thiscall" fn ar_fill(this: usize, a: usize, b: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) -> usize = core::mem::transmute(AR_FILL_ORIG.load(SeqCst));
    let r = orig(this, a, b);
    let _ = ar_add(this);
    r
}
unsafe fn ar_add(state: usize) -> Option<()> {
    let nv = NAV.as_ref()?;
    AR_DBG.store((AR_DBG.load(SeqCst) & !0xff) + (1 << 16), SeqCst);
    if !ok(state, 0x58) || *((state + 0x4b) as *const u8) == 0 { return None; }      // the stock fill skipped too
    let mut sc = [0u8; 128];
    if store_str(nv, b"strLaptopScene\0", &mut sc) == 0 { store_str(nv, b"strPreScene\0", &mut sc); }
    AR_SCENE = sc;
    let mut tag = [0u8; 8];
    if !tag_in(&sc, &mut tag) { let mut p = [0u8; 128]; store_str(nv, b"strPreScene\0", &mut p); if !tag_in(&p, &mut tag) { return None; } }
    AR_TAG = tag;
    if profile()? { return None; }                                                  // cheat profile: stock
    let gps = export(module(b"kernel32.dll"), b"GetPrivateProfileStringA");
    if gps == 0 { return None; }
    let gps: FnGetPrivateProfileStringA = core::mem::transmute(gps);
    let mut key = [0u8; 9]; key[..8].copy_from_slice(&tag);
    let mut list = [0u8; 2048];
    gps(b"Armory\0".as_ptr(), key.as_ptr(), b"\0".as_ptr(), list.as_mut_ptr(), list.len() as u32, core::ptr::addr_of!(INI) as *const u8);
    if list[0] == 0 { return None; }
    let t = table(nv);
    if t == 0 { return None; }
    let add: unsafe extern "thiscall" fn(usize, usize, u32) -> usize = core::mem::transmute(rl(nv, ADD_FN));
    let mut added = 0usize;
    for i in 0..256 {
        let r = t + 24 * i;
        if !ok(r, 24) { break; }
        let fl = u32at(r) as u32;
        if fl == 0 { break; }
        if fl & WEAPON_SECTIONS == 0 { continue; }
        let mut nm = [0u8; 48];
        if u32at(r + 4) == 0 || cstr_at(u32at(r + 4), &mut nm) == 0 { continue; }
        if !in_list(&list, cz(&nm)) { continue; }
        if crate::profiles::pf_ini_get(FILE, SECT, &nm, 0) == 0 { continue; }
        let map = state + 0x54;                                                     // listed already (stock or 2x)?
        let has: unsafe extern "thiscall" fn(usize, u32) -> usize = core::mem::transmute(u32at(u32at(map) + 0x1c));
        if has(map, fl) != 0 {
            // listed in a richer tier (shown only above a bank balance): an unlocked weapon is always for sale -> tier 1
            let node_of: unsafe extern "thiscall" fn(usize, u32) -> usize = core::mem::transmute(u32at(u32at(map) + 0x20));
            let e = node_of(map, fl);
            if e != 0 && ok(e + 4, 0x30) && u32at(e + 4 + 8) > 1 { *((e + 4 + 8) as *mut u32) = 1; added += 1; }
            continue;
        }
        if add(state, r, 1) != 0 { added += 1; }                                    // 0 = the laptop lacks the group
    }
    AR_DBG.store((AR_DBG.load(SeqCst) & !0xff) | added.min(255), SeqCst);
    Some(())
}
