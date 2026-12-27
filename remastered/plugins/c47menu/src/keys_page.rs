//! c47menu: the "All mod keys" page (owner, 2026-12-06: "keybinds in the in-game menu must be up to date, every key
//! the mod adds or changes, with the real current bindings"). Options > Mouse & Keyboard > More settings > "All mod
//! keys >" (options.rs page 4). A row with a rebind entry (camera keys, laptop, drag, take, fast forward, restart)
//! is rebound right there (click, then the key); the weapon slots in Mouse & Keyboard > Item keys.
//!
//! Every row is read live from what the plugin is using: the key statics the ini set at start (and the panel's
//! rebinds since), and for the game's own actions the mod changes (holster, fire mode, the hold-E context menu, run,
//! lean) the player's own key from Hitman.cfg (mouse_turn.rs cfg_scan, scan code -> name). A switched-off feature's
//! key is not listed. tools/tests/test_keys_page.py checks the page against c47menu.ini AND against every `...Key`
//! ini name in the plugin sources, so a new key without a row here fails the test.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) const KP_MAX: usize = 40;                            // 35 rows with every feature on (lean, coin, PlaytestDebug)
/// One row: label, the key's name (zero-terminated), the options.rs rebind entry (usize::MAX = read-only here).
pub(crate) type KeyRow = (&'static [u8], [u8; 16], usize);

static mut KP_MVK: usize = 0;                                    // user32 MapVirtualKeyA

fn vk_row(label: &'static [u8], vk: usize) -> Option<KeyRow> {
    if vk == 0 { return None; }
    let mut v = [0u8; 12];
    vk_name(vk, &mut v);
    let mut out = [0u8; 16];
    out[..12].copy_from_slice(&v);
    Some((label, out, usize::MAX))
}
fn entry(r: Option<KeyRow>, e: usize) -> Option<KeyRow> { r.map(|(l, k, _)| (l, k, e)) }
fn text_row(label: &'static [u8], t: &[u8]) -> KeyRow {
    let mut out = [0u8; 16];
    let n = t.iter().position(|&c| c == 0).unwrap_or(t.len()).min(15);
    out[..n].copy_from_slice(&t[..n]);
    (label, out, usize::MAX)
}
/// A Hitman.cfg action's first keyboard key (scan code, bit 8 = extended) as a key name.
unsafe fn cfg_row(label: &'static [u8], action: &[u8]) -> Option<KeyRow> {
    let sc = cfg_scan(action);
    if sc == 0 { return None; }
    if KP_MVK == 0 { KP_MVK = export(module(b"user32.dll"), b"MapVirtualKeyA"); }
    if KP_MVK == 0 { return None; }
    let mv: unsafe extern "system" fn(u32, u32) -> u32 = core::mem::transmute(KP_MVK);
    // MAPVK_VSC_TO_VK_EX (3); extended scan codes (Right Ctrl, arrows) through 0xe0 << 8
    let code = (sc & 0xff) as u32 | if sc & 0x100 != 0 { 0xe000 } else { 0 };
    let vk = mv(code, 3) as usize;
    vk_row(label, vk)
}

/// The rows, in page order (left column first). Returns how many.
pub(crate) unsafe fn kp_rows(out: &mut [KeyRow; KP_MAX]) -> usize {
    let mut n = 0;
    let mut add = |r: Option<KeyRow>| { if let Some(r) = r { if n < KP_MAX { out[n] = r; n += 1; } } };
    // camera / view
    add(entry(vk_row(b"First person\0", FP_KEY.load(SeqCst)), E_CAM0));
    add(entry(vk_row(b"Camera mode\0", CAM_MODE_KEY.load(SeqCst)), E_CAM0 + 1));
    add(vk_row(b"Camera unlock (orbit)\0", CAM_FREE_KEY.load(SeqCst)));
    add(entry(vk_row(b"Camera distance\0", CAM_DIST_KEY.load(SeqCst)), E_CAM0 + 2));
    add(entry(vk_row(b"Switch shoulder\0", SHOULDER_KEY.load(SeqCst)), E_CAM0 + 3));
    add(vk_row(b"Show / hide HUD\0", HUD_KEY.load(SeqCst)));
    add(entry(vk_row(b"Laptop inventory\0", INV_KEY.load(SeqCst)), E_CAM0 + 4));
    // saves
    add(vk_row(b"Quicksave\0", CK_SAVE_KEY.load(SeqCst)));
    add(vk_row(b"Quickload\0", CK_LOAD_KEY.load(SeqCst)));
    add(vk_row(b"Save / load screen\0", sv_bound_key()));
    add(entry(vk_row(b"Restart (press twice)\0", RS_KEY.load(SeqCst)), E_RESTART));
    // moves
    add(vk_row(if CROUCH_TOGGLE.load(SeqCst) != 0 { &b"Crouch (toggle)\0"[..] } else { &b"Crouch (hold)\0"[..] }, CROUCH_KEY.load(SeqCst)));
    add(Some(text_row(b"Run on / off\0", b"Caps Lock")));
    if crate::jump::JUMP_ON.load(SeqCst) != 0 { add(vk_row(b"Jump\0", crate::jump::JUMP_KEY.load(SeqCst))); }
    add(entry(vk_row(b"Drag body\0", DRAG_KEY.load(SeqCst)), E_DRAG));
    add(entry(vk_row(b"Take clothes\0", TAKE_KEY.load(SeqCst)), E_TAKE));
    if HC_ON.load(SeqCst) != 0 { add(cfg_row(b"Context menu (hold)\0", b"\"DoAction\"")); }
    add(vk_row(b"Focus (slow-mo)\0", BT_KEY.load(SeqCst)));
    add(entry(vk_row(b"Fast forward (hold)\0", FF_KEY.load(SeqCst)), E_FF));
    if LEAN_ON.load(SeqCst) != 0 {
        add(cfg_row(b"Lean left\0", b"\"LeanOutLeft\""));
        add(cfg_row(b"Lean right\0", b"\"LeanOutRight\""));
    }
    if MT_ON.load(SeqCst) != 0 { add(Some(text_row(b"Turn left / right\0", b"Mouse 4 / 5"))); }
    if coin_bound_key() != 0 { add(vk_row(b"Throw a coin\0", coin_bound_key())); }
    // weapons and items
    add(cfg_row(b"Holster\0", b"\"EmptyHands\""));
    add(cfg_row(b"Fire mode (semi / auto)\0", b"\"ToggleWeaponMode\""));
    add(vk_row(b"Dual weapons (with a slot)\0", DUAL_KEY.load(SeqCst)));
    {
        // the quick slots: "1-6, 0" style from the live keys
        let mut t = [0u8; 16]; let mut k = 0;
        for i in 0..7 {
            let vk = QI_KEY[i];
            if vk == 0 { continue; }
            let mut v = [0u8; 12]; vk_name(vk, &mut v);
            let l = v.iter().position(|&c| c == 0).unwrap_or(12);
            if k + l + 1 >= 15 { break; }
            if k > 0 { t[k] = b' '; k += 1; }
            t[..].get_mut(k..k + l).map(|d| d.copy_from_slice(&v[..l])); k += l;
        }
        if k > 0 { add(Some(text_row(b"Weapon slots\0", &t))); }
    }
    add(entry(vk_row(b"Binoculars\0", QI_KEY[7]), E_BINO));                 // quick slot 8 (playtest 018: 9)
    if WHEEL_ON.load(SeqCst) != 0 { add(Some(text_row(b"Next / previous item\0", b"Mouse wheel"))); }
    // colour grade debug keys (modern.rs grade_key; Shift / Ctrl + the strength key: weaker / CRT preset)
    add(vk_row(b"Colour grade on / off\0", crate::modern::GRADE_KEY.load(SeqCst)));
    add(vk_row(b"Grade strength / CRT\0", crate::modern::GRADE_STR_KEY.load(SeqCst)));
    add(vk_row(b"Performance readout\0", crate::perf::PO_KEY.load(SeqCst)));      // perf.rs ([Menu] PerfOverlayKey)
    if crate::draw_dist::DD_KEYS.load(SeqCst) != 0 {
        add(vk_row(b"Draw distance: less\0", crate::draw_dist::LESS_KEY.load(SeqCst)));
        add(vk_row(b"Draw distance: more\0", crate::draw_dist::MORE_KEY.load(SeqCst)));
    }
    if PT_ON.load(SeqCst) != 0 { add(vk_row(b"Playtest snapshot\0", pt_bound_key())); add(vk_row(b"Debug overlay (Ctrl+Shift)\0", pt_overlay_key())); }
    n
}

/// Test export: the page's rows as "label=key\n" text into `out` (`cap` bytes); returns the row count.
#[no_mangle]
pub extern "system" fn c47menu_keys_page(out: *mut u8, cap: usize) -> usize {
    unsafe {
        let mut rows: [KeyRow; KP_MAX] = [(b"\0", [0; 16], usize::MAX); KP_MAX];
        let n = kp_rows(&mut rows);
        if out.is_null() || cap == 0 { return n; }
        let mut w = 0;
        let mut put = |b: u8| { if w + 1 < cap { *out.add(w) = b; w += 1; } };
        for r in rows.iter().take(n) {
            for &c in r.0.iter().take_while(|&&c| c != 0) { put(c); }
            put(b'=');
            for &c in r.1.iter().take_while(|&&c| c != 0) { put(c); }
            put(b'\n');
        }
        *out.add(w) = 0;
        n
    }
}
