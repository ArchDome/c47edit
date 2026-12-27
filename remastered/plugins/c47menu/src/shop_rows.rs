//! c47menu: new rows in HitmanDlc's item / shop table (a2-buymenu; owner, playtest 021: the Silverballer and the
//! Silverballer SD as NEW shop items next to the original Hardballer / Beretta SD; [Menu] ShopSilverballers=1) and a
//! SECOND copy of every pistol for the game's own dual wield (owner 2026-12-10; [Menu] DualBuy=1, never listed: no laptop has their bits - dual_buy.rs hands them over). Both off
//! by default.
//!
//! The table (HitmanDlc 0x0feb63b0, 24-byte rows {flags = section << 16 | bit, item name, hi-res name, f32, ptr, u32},
//! 63 rows + an all-zero row) is read by ~60 code sites, every one through the table's START address (none points
//! inside it). The item lookups stop at the zero row, but the laptop shop's per-section loops stop at a row count
//! (`cmp eax, 63` just before the reference, 25 sites): those counts are raised too. Only one row is free (slot 7, close combat 0x80), so the table is
//! copied with the new rows appended (before the zero row) into our memory and every relocated reference to the
//! start is pointed at the copy: the base relocation list finds them on any HitmanDlc build and base.
//! A laptop lists a row when its StateEquipment mask has the row's bit (build side: tools/rr_new_pistols.py, to do);
//! a mission needs the item group with that name (a clone, c47spk clone_subtree) - static work, game-verified later.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const TABLE: usize = 0x0feb_63b0;
const ROW: usize = 24;
const MAX_ROWS: usize = 96;
/// New rows: (item name, the stock row to copy the rest from, new flags, hi-res preview group). Pistols are section 2
/// (0x0102_xxxx); stock pistol bits 1, 2, 4, 8, 0x10, 0x40 - 0x20 and 0x80 are free. The laptop's (i) preview loads
/// the hi-res group the row names (the build clones it per laptop: rr_new_pistols.preview_zip).
const NEW: [(&[u8], &[u8], u32, &[u8]); 2] = [
    (b"GunSilverballer\0", b"GunHardBaller\0", 0x0102_0080, b"Weapons\\Silverballer_Hires\0"),
    (b"GunSilverballerSD\0", b"GunBeretta92_Silenced\0", 0x0102_0020, b"Weapons\\SilverballerSD_Hires\0"),
];
/// Second copies (tools/rr_second_pistols.py SECOND: item <name>2, same bits): (item name, the row to copy - preview
/// included - and the new flags). A row whose first copy is not in the table (the Silverballers when
/// ShopSilverballers=0) is skipped.
const SECOND: [(&[u8], &[u8], u32); 7] = [
    (b"GunHardBaller2\0", b"GunHardBaller\0", 0x0102_0100),
    (b"GunSilverballer2\0", b"GunSilverballer\0", 0x0102_0200),
    (b"GunSilverballerSD2\0", b"GunSilverballerSD\0", 0x0102_0400),
    (b"GunBeretta92_2\0", b"GunBeretta92\0", 0x0102_0800),
    (b"GunBeretta92_Silenced2\0", b"GunBeretta92_Silenced\0", 0x0102_1000),
    (b"GunDeserteagle2\0", b"GunDeserteagle\0", 0x0102_2000),
    (b"GunDerringer2\0", b"GunDerringer\0", 0x0102_4000),
];
/// The coin ([Coin] Enabled=1 and Shop=1; coin.rs, tools/rr_coin_item.py): equipment section, bit 0x100 (stock: 1, 4, 8,
/// 0x10 .. 0x80), copied from the compass. The preview distance is its own: the model is a 26 cm coin.
const COIN: (&[u8], &[u8], u32, &[u8], f32) = (b"Coin\0", b"Compass\0", 0x0080_0100, b"Items\\Coin_Hires\0", 60.0);
/// Armory ([Armory] Enabled=1, stage 4): the Chinese sword takes the stock table's one blank row (slot 7, close combat
/// bit 0x80: no name, no preview), with the preview group the laptop build makes (tools/rr_armory_groups.py
/// SWORD_HIRES) and the cleaver's preview distance.
const SWORD_FLAGS: u32 = 0x0101_0080;
const SWORD: &[u8] = b"CloseCombatChineseSword\0";
const SWORD_HIRES: &[u8] = b"Weapons\\ChineseSword_Hires\0";
const SWORD_LIKE: &[u8] = b"CloseCombatKnifeMeatCleaver\0";
static mut COPY: [u8; ROW * MAX_ROWS] = [0; ROW * MAX_ROWS];
/// sites rewritten | rows in the new table << 16 | row-count compares raised << 24 (0 = off / not done); test export
/// c47menu_shop_rows.
static SR_STATE: AtomicUsize = AtomicUsize::new(0);

#[no_mangle]
pub extern "system" fn c47menu_shop_rows() -> usize { SR_STATE.load(SeqCst) }

unsafe fn cstr_eq(p: usize, s: &[u8]) -> bool {
    if p == 0 { return false; }
    for (i, &c) in s.iter().enumerate() { if *(p as *const u8).add(i) != c { return false; } if c == 0 { return true; } }
    true
}

pub(crate) unsafe fn sr_init(dlc: usize, vprot: FnVirtualProtect, gpi: usize) {
    if gpi == 0 { return; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let sb = f(b"Menu\0".as_ptr(), b"ShopSilverballers\0".as_ptr(), 0, ini) != 0;
    let sp = f(b"Menu\0".as_ptr(), b"DualBuy\0".as_ptr(), 0, ini) != 0;
    let ar = f(b"Armory\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) != 0;
    let co = f(b"Coin\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) != 0 && f(b"Coin\0".as_ptr(), b"Shop\0".as_ptr(), 0, ini) != 0;
    if !sb && !sp && !ar && !co { return; }
    let t = rb(TABLE, PREF_BASE, dlc);
    // the stock rows (up to the zero row) and sanity: the first one is the Pentagon knife
    let rd = |a: usize| (a as *const u32).read_unaligned() as usize;
    if !cstr_eq(rd(t + 4), b"CloseCombatKnifePentagon\0") { return; }
    let mut n = 0usize;
    while n < MAX_ROWS - NEW.len() - SECOND.len() - 2 && rd(t + n * ROW) != 0 { n += 1; }
    if rd(t + n * ROW) != 0 { return; }                               // no zero row where expected: leave it alone
    let copy = core::ptr::addr_of_mut!(COPY) as *mut u8;
    core::ptr::copy_nonoverlapping(t as *const u8, copy, n * ROW);
    let mut rows = n;
    if ar {                                                            // the sword into the blank slot (in the copy)
        let c = copy as usize;
        let blank = (0..rows).find(|&i| rd(c + i * ROW) as u32 == SWORD_FLAGS && (rd(c + i * ROW + 4) == 0 || *(rd(c + i * ROW + 4) as *const u8) == 0));
        let like = (0..rows).find(|&i| cstr_eq(rd(c + i * ROW + 4), SWORD_LIKE));
        if let (Some(i), Some(k)) = (blank, like) {
            let d = copy.add(i * ROW);
            (d.add(4) as *mut u32).write_unaligned(SWORD.as_ptr() as u32);
            (d.add(8) as *mut u32).write_unaligned(SWORD_HIRES.as_ptr() as u32);
            core::ptr::copy_nonoverlapping(copy.add(k * ROW + 12), d.add(12), 4);   // the preview distance
        }
    }
    // append a row: a copy of the row named `like` (looked up in the copy, so a second copy can follow a new row),
    // with its own flags, name and (Some) preview group
    let mut add = |name: &'static [u8], like: &[u8], flags: u32, hires: Option<&'static [u8]>| {
        let c = copy as usize;
        let Some(src) = (0..rows).find(|&i| cstr_eq(rd(c + i * ROW + 4), like)) else { return };
        if (0..rows).any(|i| cstr_eq(rd(c + i * ROW + 4), name)) { return; }  // already there (another copy of us)
        let d = copy.add(rows * ROW);
        core::ptr::copy_nonoverlapping((c + src * ROW) as *const u8, d, ROW);
        (d as *mut u32).write_unaligned(flags);
        (d.add(4) as *mut u32).write_unaligned(name.as_ptr() as u32);
        if let Some(h) = hires { (d.add(8) as *mut u32).write_unaligned(h.as_ptr() as u32); }
        rows += 1;
    };
    if sb { for (name, like, flags, hires) in NEW.iter() { add(name, like, *flags, Some(hires)); } }
    if sp { for (name, like, flags) in SECOND.iter() { add(name, like, *flags, None); } }
    if co {
        add(COIN.0, COIN.1, COIN.2, Some(COIN.3));
        let c = copy as usize;
        if let Some(i) = (0..rows).find(|&i| cstr_eq(rd(c + i * ROW + 4), COIN.0)) { ((c + i * ROW + 12) as *mut f32).write_unaligned(COIN.4); }
    }
    core::ptr::write_bytes(copy.add(rows * ROW), 0, ROW);              // the zero row
    // every relocated dword that holds the table's start -> the copy
    let pe = dlc + rd(dlc + 0x3c);
    let (rva, size) = (rd(pe + 0xa0), rd(pe + 0xa4));
    if rva == 0 || size == 0 { return; }
    let (mut b, end, mut sites, mut counts) = (dlc + rva, dlc + rva + size, 0usize, 0usize);
    while b + 8 <= end {
        let (page, len) = (rd(b), rd(b + 4));
        if len < 8 { break; }
        for k in 0..(len - 8) / 2 {
            let e = (b + 8 + 2 * k) as *const u16;
            let e = e.read_unaligned() as usize;
            if e >> 12 != 3 { continue; }                                  // IMAGE_REL_BASED_HIGHLOW
            let a = dlc + page + (e & 0xfff);
            if rd(a) != t { continue; }
            // startup-death-1224: can't fault if the loader / another patcher takes the page back
            if !crate::vprot::write_nofault(a as *mut u8, &(copy as u32).to_le_bytes()) { continue; }
            sites += 1;
            // the laptop's per-section shop loops (0x0fd30c19.., 0x0fd31b7c) stop on a row COUNT, not the zero row:
            // `cmp eax, 63` (83 f8 3f) a few bytes before the table reference -> the new count
            if n < 128 && rows < 128 {
                for back in 3..24usize {
                    let c = (a - back) as *mut u8;
                    if *c == 0x83 && *c.add(1) == 0xf8 && *c.add(2) as usize == n {
                        if crate::vprot::write_nofault(c.add(2), &[rows as u8]) { counts += 1; }
                        break;
                    }
                }
            }
        }
        b += len;
    }
    SR_STATE.store(sites | rows << 16 | counts << 24, SeqCst);
}
