//! c47menu: the mod's keys as rows of the game's OWN key list (Options > Mouse & Keyboard), rebound the stock way and
//! saved in Hitman.cfg with the stock bindings (owner, 2026-12-19: "ALL MOD KEYS NATIVE"). Notes: tasks/notes/native-keys.md.
//!
//! How the stock list works (EngineData / HitmanDlc at their preferred bases, read in the decompiles, probed live):
//! - The key config (EngineData class, vtable 0x0ff90150) keeps a list of mappings {name +0, keys +0x80..+0x8c (scan
//!   codes, 0x1ff = none), double tap +0x90}: 0x34(name, dbl, k1..k4) appends (ret 0x18), 0x38(entry) removes,
//!   0x3c(name, prev) = next entry of that name ("*" = any; ret 8), 0x40(name) = how many. Hitman.cfg's <Mapping>
//!   tags go through 0x34 whatever the name; the writer (0x80, 0x0ff615a0) writes every mapping back.
//! - The list of ACTIONS the page shows is a fixed table, EngineData 0x0ff93068 (23 names, null-ended), returned by
//!   0x30 (0x0ff63450) and counted by 0x2c (0x0ff612a0). The page (StateConfigControls, HitmanDlc vtable
//!   0x0feb5aac, build 0x0fd281d0) makes one label button (id 100 + i) + one key text per name, labels from the locale
//!   (Laptop/Options/ActionNames/<name>), key texts from the mappings (0xd4 = 0x0fd28690); click + key = 0x34, then
//!   0xd8 (0x0fd29230) drops older duplicates of an action AND unbinds any other action with exactly the same keys.
//!   Ok = config 0x7c (save the file) + 0x9c -> 0x88 (0x0ff62eb0: hand the mappings to the input manager).
//! So: our replacements of 0x2c / 0x30 return the stock table + our "RR..." actions (the page then makes their rows
//! itself, same look, same pointer / keys), make sure each has a mapping (the key the plugin uses), and a hook after
//! 0x88 copies the mapping's key into the plugin's key statics (+ c47menu.ini). Our rows are kept out of the page's
//! "same keys" unbinding (the mod's defaults share keys with stock actions on purpose, e.g. B = laptop / drag), and
//! "Load default" puts our defaults back. One non-key row, "Crouch: hold / toggle" ([Menu] CrouchToggle), is a
//! pseudo action without a mapping: its key text is ours and a click flips it.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const ED_PREF: usize = 0x0ff6_0000;
const ED_VT: usize = 0x0ff9_0150;                      // the key config's vtable
const ED_TABLE: usize = 0x0ff9_3068;                   // stock action names (null-ended)
const ED_COUNT_FN: usize = 0x0ff6_12a0;                // +0x2c
const ED_NAMES_FN: usize = 0x0ff6_3450;                // +0x30
const ED_APPLY_FN: usize = 0x0ff6_2eb0;                // +0x88 controls -> input manager (fastcall, ret 0)
const ED_DEFAULT_FN: usize = 0x0ff6_2e30;              // +0x98 load default (0 numpad / 1 WSAD; ret 4)
const VT_CTRL_PAGE: usize = 0x0feb_5aac;               // HitmanDlc StateConfigControls
const PAGE_BTN_FN: usize = 0x0fd2_9040;                // +0x94 (button, arg; ret 8)
const PAGE_TEXT_FN: usize = 0x0fd2_8690;               // +0xd4 key texts (ret 0)
const PAGE_DEDUP_FN: usize = 0x0fd2_9230;              // +0xd8 duplicates (ret 0)
const DLC_CFG_VAR: usize = 0x0ff0_3cc0;                // HitmanDlc: the page's key config copy

pub(crate) const NK_N: usize = 34;
const CROUCH_MODE: usize = 12;
const FF_ROW: usize = 16;
const JUMP_ROW: usize = 31;
const LESS_ROW: usize = 32;                              // draw_dist.rs
const MORE_ROW: usize = 33;
/// The page's order of our rows (row index; Jump, added last, shows under the crouch rows).
const ORDER: [usize; NK_N] = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 31, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24,
    25, 26, 27, 28, 32, 33, 29, 30];
/// Our actions (Hitman.cfg names = locale keys) and the mod's default keys (VK; "Load default" puts them back).
pub(crate) const NK_ROWS: [(&[u8], usize); NK_N] = [
    (b"RRFirstPerson\0", 0x70), (b"RRCameraMode\0", 0x71), (b"RRCameraUnlock\0", 0x72), (b"RRCameraDistance\0", 0x56),
    (b"RRSwitchShoulder\0", 0x48), (b"RRHideHUD\0", 0x73), (b"RRLaptopInventory\0", 0x49), (b"RRQuicksave\0", 0x74),
    (b"RRQuickload\0", 0x78), (b"RRSaveScreen\0", 0x75), (b"RRRestart\0", 0x7a), (b"RRCrouch\0", 0x11),
    (b"RRCrouchMode\0", 0), (b"RRDragBody\0", 0x42), (b"RRTakeClothes\0", 0x54), (b"RRBulletTime\0", 0x46),
    (b"RRFastForward\0", 0x04), (b"RRCoin\0", 89), (b"RRDualWield\0", 0x09),
    (b"RRSlot1\0", 0x31), (b"RRSlot2\0", 0x32), (b"RRSlot3\0", 0x33), (b"RRSlot4\0", 0x34), (b"RRSlot5\0", 0x35),
    (b"RRSlot6\0", 0x36), (b"RRSlot7\0", 0x30), (b"RRBinoculars\0", 0x39), (b"RRGradeToggle\0", 0x76),
    (b"RRGradeStrength\0", 0x77), (b"RRSnapshot\0", 0x7b), (b"RRDebugOverlay\0", 0x7b),
    (b"RRJump\0", 0xa4), (b"RRDrawLess\0", 0xdb), (b"RRDrawMore\0", 0xdd)];
// Owner 2026-12-23: Jump on Left Alt, fast forward (speed up time) from Left Alt to the middle mouse button. The
// middle button is the engine's scan code 0x166 ("Mouse 3", system.dll's key names: 0x164 / 0x165 / 0x166 = Mouse 1-3)
// and VK_MBUTTON (4) in the plugin; only the rows whose handler takes the button (MOUSE_ROWS) accept it.
const SC_MID: usize = 0x166;
const MOUSE_ROWS: [usize; 2] = [FF_ROW, JUMP_ROW];

// ---------------------------------------------------------------- the two presets + old controls (Q54, owner 2026-12-22)
// "lets make sure the new native keybinds page gets rid of old controls. Such as binoculars being bound to 5 currently.
// Lets also make it so the two binds presets say WASD (recommended) - which will be my current keybinds! And then IOI
// original will replace numpad." [Menu] KeyPresets=1 (0 = the stock rows and buttons as before).
// - Stock actions the mod replaces leave the page while the replacement is on (HIDE). Leftovers (`true`: nothing of the
//   mod uses their key) get no key in "WASD (recommended)": Binoculars (= the mod's quick slot 8, RRBinoculars, which
//   picks the item itself; stock 5 only hid behind slot 5) and ToggleMouseControl (camera.rs KeepMouseControl holds
//   mouse control on; its F1 is first person). ShowLaptop is a carrier (`false`): it keeps its mapping because the
//   mod's Laptop inventory key POSTS its scan code (camera.rs). The page's "same keys" rule leaves the hidden ones
//   alone (nk_dedup), so binding a shown row to B never unbinds the laptop's carrier.
// - TurnLeft / TurnRight stay (IOI original's A / D turn; a player may want turn keys), but they are carriers too:
//   Mouse 4 / 5 post their scan codes (mouse_turn.rs). While a mod row's key covers theirs (the owner's 1 / 2 = slots
//   1 / 2: the slot takes the key, it never turns), their key text says "Mouse 4" / "Mouse 5" = what turns 47 (nk_text).
// - Load default 1 (0x3ea, 0x98(0), locale LoadDefault1) = "WASD (recommended)": the owner's binds as their playtest
//   041 Hitman.cfg lists them = the stock numpad set (0x98(0)), then the second mapping per action below (only an
//   action's LAST mapping acts in play, mouse_turn.rs), the leftovers set to none, and the mod's rows' defaults
//   (NK_ROWS = the owner's RR keys). mod/setup/Hitman.cfg holds the same stock part (the test install's start).
// - Load default 2 (0x3eb, 0x98(1), locale LoadDefault2) = "IOI original": the game's own WSAD table as shipped
//   (EngineData 0x0ff930c8 third column = the GOG Hitman.cfg: W run, S walk forward, A / D turn, Z / C side step, X back,
//   Q / E lean, 1 reload, 2 binoculars, Space use ...), and every mod row whose default sits on one of those keys is
//   cleared (none, 511) so the original keys do what they did (slots 1-4, Tab dual, T take clothes, F bullet time,
//   F1 first person, F2 camera mode); the other mod rows get their defaults. WASD (recommended) gives them back.
// - ShowStatus (owner, playtest 042: "the keybinds show the show mission status shortcut as F2 but I think we just want
//   to get rid of that line"): stock F2, which is the mod's camera mode key (RRCameraMode) and never reaches the game
//   while that row is on - a leftover like Binoculars (no key in "WASD (recommended)").
const HIDE: [(&[u8], bool); 4] = [(b"Binoculars\0", true), (b"ToggleMouseControl\0", true), (b"ShowLaptop\0", false),
    (b"ShowStatus\0", true)];
static mut NK_HIDDEN: [bool; 4] = [false; 4];
static mut NK_TURN_POS: [usize; 2] = [usize::MAX; 2];     // TurnLeft / TurnRight: index in NK_ARR
const TURN: [(&[u8], &[u8]); 2] = [(b"TurnLeft\0", b"Mouse 4\0"), (b"TurnRight\0", b"Mouse 5\0")];
static NK_PRESETS: AtomicUsize = AtomicUsize::new(0);
const WASD: [(&[u8], usize); 18] = [
    (b"WalkForward\0", 17), (b"Run\0", 42), (b"WalkLeft\0", 30), (b"WalkRight\0", 32), (b"WalkBackWard\0", 31),
    (b"TurnLeft\0", 2), (b"TurnRight\0", 3), (b"LeanOutLeft\0", 44), (b"LeanOutRight\0", 46), (b"DoAction\0", 18),
    (b"Sneak\0", 57), (b"ToggleMouseControl\0", 59), (b"DropItemInHand\0", 34), (b"EmptyHands\0", 16),
    (b"ReloadWeapon\0", 19), (b"ToggleWeaponMode\0", 45), (b"ShowLaptop\0", 48), (b"Binoculars\0", 6)];
unsafe fn same_name(name: usize, nm: &[u8]) -> bool { name != 0 && (0..nm.len()).all(|j| *((name + j) as *const u8) == nm[j]) }
/// HIDE index of a stock action name (C string), if it is one.
unsafe fn hide_idx(name: usize) -> Option<usize> { HIDE.iter().position(|&(nm, _)| same_name(name, nm)) }
unsafe fn cfg_remove_all(cfg: usize, name: *const u8) {
    let mut e = cfg_find(cfg, name, 0);
    let mut n = 0;
    while e != 0 && n < 64 { cfg_remove(cfg, e); e = cfg_find(cfg, name, 0); n += 1; }
}

static mut NK_ARR: [usize; 64] = [0; 64];             // the page's names: stock table, then ours, null-ended
static NK_STOCK: AtomicUsize = AtomicUsize::new(0);    // stock names in NK_ARR
static NK_COUNT: AtomicUsize = AtomicUsize::new(0);    // all names in NK_ARR
static mut NK_POS: [usize; NK_N] = [usize::MAX; NK_N]; // row i -> index in NK_ARR (MAX = not shown)
static mut NK_SEEN: [usize; NK_N] = [0; NK_N];         // the key (VK) last put into / taken from the config
pub(crate) static NK_ON: AtomicUsize = AtomicUsize::new(0);
static NK_IN_DEDUP: AtomicUsize = AtomicUsize::new(0);
static NK_PAGE: AtomicUsize = AtomicUsize::new(0);       // the last Mouse & Keyboard page seen (0xd4 hook)
static NK_PAGE_DEFAULT: AtomicUsize = AtomicUsize::new(0); // inside the page's Load default buttons
static NK_APPLIED: AtomicUsize = AtomicUsize::new(0);  // test export: applies seen (Ok on the page)
static NK_MOVED: AtomicUsize = AtomicUsize::new(0);    // test export: fast forward moved off Left Alt for Jump (12-23)
static NK_DLC: AtomicUsize = AtomicUsize::new(0);
static NK_MVK: AtomicUsize = AtomicUsize::new(0);      // user32 MapVirtualKeyA
static ORIG: [AtomicUsize; 7] = [const { AtomicUsize::new(0) }; 7];   // count names apply default btn text dedup

// ---------------------------------------------------------------- the plugin's statics behind each row
unsafe fn nk_get(i: usize) -> usize {
    match i {
        0 => FP_KEY.load(SeqCst), 1 => CAM_MODE_KEY.load(SeqCst), 2 => CAM_FREE_KEY.load(SeqCst),
        3 => CAM_DIST_KEY.load(SeqCst), 4 => SHOULDER_KEY.load(SeqCst), 5 => HUD_KEY.load(SeqCst), 6 => INV_KEY.load(SeqCst),
        7 => CK_SAVE_KEY.load(SeqCst), 8 => CK_LOAD_KEY.load(SeqCst), 9 => crate::saves::SV_KEY.load(SeqCst),
        10 => RS_KEY.load(SeqCst), 11 => CROUCH_KEY.load(SeqCst), 13 => DRAG_KEY.load(SeqCst), 14 => TAKE_KEY.load(SeqCst),
        15 => BT_KEY.load(SeqCst), 16 => FF_KEY.load(SeqCst), 17 => coin_bound_key(), 18 => DUAL_KEY.load(SeqCst),
        19..=25 => QI_KEY[i - 19], 26 => QI_KEY[7], 27 => crate::modern::GRADE_KEY.load(SeqCst),
        28 => crate::modern::GRADE_STR_KEY.load(SeqCst), 29 => pt_bound_key(), 30 => pt_overlay_key(),
        31 => crate::jump::JUMP_KEY.load(SeqCst),
        LESS_ROW => crate::draw_dist::LESS_KEY.load(SeqCst), MORE_ROW => crate::draw_dist::MORE_KEY.load(SeqCst),
        _ => 0,
    }
}
unsafe fn nk_set(i: usize, vk: usize) {
    use crate::options::{put_entry_key as pe, write_ini as wi};
    let m = b"Menu\0";
    NK_PANEL.store(1, SeqCst);
    nk_set_inner(i, vk, m);
    NK_PANEL.store(0, SeqCst);
}
unsafe fn nk_set_inner(i: usize, vk: usize, m: &[u8]) {
    use crate::options::{put_entry_key as pe, write_ini as wi};
    match i {
        0 => pe(E_CAM0, vk), 1 => pe(E_CAM0 + 1, vk), 3 => pe(E_CAM0 + 2, vk), 4 => pe(E_CAM0 + 3, vk), 6 => pe(E_CAM0 + 4, vk),
        2 => { CAM_FREE_KEY.store(vk, SeqCst); wi(m, b"CameraUnlockKey\0", vk); }
        5 => { HUD_KEY.store(vk, SeqCst); wi(b"HUD\0", b"HUDToggleKey\0", vk); }
        7 => { CK_SAVE_KEY.store(vk, SeqCst); wi(m, b"CheckpointSaveKey\0", vk); }
        8 => { CK_LOAD_KEY.store(vk, SeqCst); wi(m, b"CheckpointLoadKey\0", vk); }
        9 => { crate::saves::SV_KEY.store(vk, SeqCst); wi(b"Saves\0", b"SaveMenuKey\0", vk); }   // saves.rs sv_init reads [Saves]
        10 => pe(E_RESTART, vk),
        11 => { CROUCH_KEY.store(vk, SeqCst); wi(m, b"CrouchKey\0", vk); }
        13 => pe(E_DRAG, vk), 14 => pe(E_TAKE, vk), 16 => pe(E_FF, vk),
        15 => { BT_KEY.store(vk, SeqCst); wi(m, b"BulletTimeKey\0", vk); }
        17 => { crate::coin::CO_KEY.store(vk, SeqCst); wi(b"Coin\0", b"Key\0", vk); }
        18 => { DUAL_KEY.store(vk, SeqCst); wi(m, b"DualKey\0", vk); }
        19..=25 => pe(i - 19, vk), 26 => pe(E_BINO, vk),
        27 => { crate::modern::GRADE_KEY.store(vk, SeqCst); wi(m, b"GradeToggleKey\0", vk); }
        28 => { crate::modern::GRADE_STR_KEY.store(vk, SeqCst); wi(m, b"GradeStrengthKey\0", vk); }
        29 => { crate::playtest::PT_KEY.store(vk, SeqCst); wi(m, b"SnapshotKey\0", vk); }
        30 => { crate::playtest::PT_OVL_KEY.store(vk, SeqCst); wi(m, b"OverlayKey\0", vk); }
        31 => { crate::jump::JUMP_KEY.store(vk, SeqCst); wi(m, b"JumpKey\0", vk); }
        LESS_ROW => { crate::draw_dist::LESS_KEY.store(vk, SeqCst); wi(m, b"DrawDistanceLessKey\0", vk); }
        MORE_ROW => { crate::draw_dist::MORE_KEY.store(vk, SeqCst); wi(m, b"DrawDistanceMoreKey\0", vk); }
        _ => {}
    }
}

// ---------------------------------------------------------------- VK <-> Hitman.cfg scan code (bit 8 = extended)
unsafe fn mvk(code: u32, ty: u32) -> u32 {
    let mut f = NK_MVK.load(SeqCst);
    if f == 0 { f = export(module(b"user32.dll"), b"MapVirtualKeyA"); NK_MVK.store(f, SeqCst); }   // (before nk_init: draw_dist.rs)
    if f == 0 { return 0; }
    let f: unsafe extern "system" fn(u32, u32) -> u32 = core::mem::transmute(f);
    f(code, ty)
}
pub(crate) unsafe fn vk_to_sc(vk: usize) -> usize {
    if vk == 0 { return 0; }
    if vk == 0x04 { return SC_MID; }                             // middle mouse button (MOUSE_ROWS only)
    let r = mvk(vk as u32, 4) as usize;                           // MAPVK_VK_TO_VSC_EX: 0xe0xx = extended
    if r & 0xff == 0 { return 0; }
    (r & 0xff) | if r >> 8 == 0xe0 || r >> 8 == 0xe1 { 0x100 } else { 0 }
}
/// 0 = no key / a mouse button (>= 0x160: the plugin's keys are keyboard keys), but the middle one = VK_MBUTTON.
pub(crate) unsafe fn sc_to_vk(sc: usize) -> usize {
    if sc == SC_MID { return 0x04; }
    if sc == 0 || sc >= 0x160 { return 0; }
    let code = (sc & 0xff) as u32 | if sc & 0x100 != 0 { 0xe000 } else { 0 };
    mvk(code, 3) as usize                                        // MAPVK_VSC_TO_VK_EX: L / R forms, like the options page
}
/// Row i follows scan code `sc` (unchanged when its key already gives that scan code: keeps Ctrl vs L Ctrl as set).
unsafe fn take_sc(i: usize, sc: usize) {
    let cur = nk_get(i);
    // "none" (511: cleared by IOI original, or on the mod's panels): the row has no key (Q54; before, 511 was ignored
    // and the old key stayed)
    if sc == NO_KEY && NK_PRESETS.load(SeqCst) != 0 { if cur != 0 { nk_set(i, 0); } return; }
    if sc == 0 || vk_to_sc(cur) == sc { return; }
    let vk = sc_to_vk(sc);
    if vk == 0x04 && !MOUSE_ROWS.contains(&i) { return; }          // a row whose handler reads keys only
    if vk != 0 && vk != cur { nk_set(i, vk); }
}

// ---------------------------------------------------------------- calls into the key config
unsafe fn vf(obj: usize, slot: usize) -> usize { u32at(u32at(obj) + slot) }
unsafe fn cfg_find(cfg: usize, name: *const u8, prev: usize) -> usize {
    let f: unsafe extern "thiscall" fn(usize, *const u8, usize) -> usize = core::mem::transmute(vf(cfg, 0x3c));
    f(cfg, name, prev)
}
unsafe fn cfg_add(cfg: usize, name: *const u8, k: [usize; 4]) {
    let f: unsafe extern "thiscall" fn(usize, *const u8, u32, usize, usize, usize, usize) -> usize = core::mem::transmute(vf(cfg, 0x34));
    f(cfg, name, 0, k[0], k[1], k[2], k[3]);
}
unsafe fn cfg_remove(cfg: usize, e: usize) {
    let f: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(vf(cfg, 0x38));
    f(cfg, e);
}
/// The newest mapping of `name` (the one the page and the game use), 0 = none.
unsafe fn cfg_last(cfg: usize, name: *const u8) -> usize {
    let (mut e, mut last) = (cfg_find(cfg, name, 0), 0);
    let mut n = 0;
    while e != 0 && n < 64 { last = e; e = cfg_find(cfg, name, e); n += 1; }
    last
}
unsafe fn keys_of(e: usize) -> [usize; 4] {
    let mut k = [0; 4];
    for j in 0..4 { k[j] = u32at(e + 0x80 + 4 * j); }
    k
}
fn is_key_row(i: usize) -> bool { i != CROUCH_MODE }
/// The key config's "no key" scan code (unused key slots; Hitman.cfg SCode="511").
const NO_KEY: usize = 0x1ff;
unsafe fn shown(i: usize) -> bool { NK_POS[i] != usize::MAX }

/// Every shown row has a mapping in `cfg` with the plugin's key; a key changed elsewhere (the "All mod keys" page)
/// since the last sync replaces the mapping's.
unsafe fn ensure(cfg: usize) {
    if cfg == 0 || NK_IN_DEDUP.load(SeqCst) != 0 { return; }
    for i in 0..NK_N {
        if !shown(i) || !is_key_row(i) { continue; }
        let name = NK_ROWS[i].0.as_ptr();
        let vk = nk_get(i);
        let e = cfg_last(cfg, name);
        if e == 0 {
            let sc = vk_to_sc(vk);
            if sc != 0 { cfg_add(cfg, name, [sc, 0, 0, 0]); NK_SEEN[i] = vk; }
        } else if vk != NK_SEEN[i] {
            // a key cleared on the mod's panels (vk 0): the mapping says "none" (0x1ff), else the page shows the old
            // key and its Ok (nk_apply -> take_sc) gave it back to the plugin (bughunt-menus.md 3); nk_dedup then drops it
            let sc = if vk == 0 { NO_KEY } else { vk_to_sc(vk) };
            if sc != 0 { *((e + 0x80) as *mut u32) = sc as u32; for j in 1..4 { *((e + 0x80 + 4 * j) as *mut u32) = 0; } }
            NK_SEEN[i] = vk;
        }
    }
}

// ---------------------------------------------------------------- hooks: the key config (EngineData)
unsafe extern "thiscall" fn nk_count(_this: usize) -> usize { NK_COUNT.load(SeqCst) }
unsafe extern "thiscall" fn nk_names(this: usize) -> usize {
    ensure(this);
    core::ptr::addr_of!(NK_ARR) as usize
}
/// After the controls went to the input manager (game start, Ok on the page): the plugin uses those keys.
unsafe extern "thiscall" fn nk_apply(this: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(ORIG[2].load(SeqCst));
    // rows changed on the mod's panels that this config has not taken yet (the page's copy is made when the screen
    // opens, and the key texts' ensure() may not have run since): the panel's key wins over the copy's old mapping
    let mut dirty = [false; NK_N];
    for i in 0..NK_N { dirty[i] = shown(i) && is_key_row(i) && NK_SEEN[i] == usize::MAX; }
    ensure(this);
    let r = orig(this);
    for i in 0..NK_N {
        if !shown(i) || !is_key_row(i) { continue; }
        let e = cfg_last(this, NK_ROWS[i].0.as_ptr());
        if e == 0 { continue; }
        take_sc(i, u32at(e + 0x80));
        NK_SEEN[i] = nk_get(i);
    }
    // Ok saved Hitman.cfg (0x7c) from the copy before this: its old mapping of those rows is put right again
    for i in 0..NK_N { if dirty[i] { let vk = nk_get(i); nk_file_key(i, if vk == 0 { NO_KEY } else { vk_to_sc(vk) }); } }
    crate::mouse_turn::cfg_reload();                             // Ok saved Hitman.cfg (0x7c) first: stock-action readers follow
    NK_APPLIED.fetch_add(1, SeqCst);
    r
}
/// "Load default" (the page's two buttons): the stock defaults, then the mod's. The config's own set-up also calls
/// 0x98 before it reads Hitman.cfg (a probe: entering Options put the mod's defaults over a custom c47menu.ini):
/// there our rows are left out, so ensure() gives them the plugin's keys.
unsafe extern "thiscall" fn nk_default(this: usize, which: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(ORIG[3].load(SeqCst));
    let r = orig(this, which);
    if NK_PAGE_DEFAULT.load(SeqCst) == 0 { return r; }
    let presets = NK_PRESETS.load(SeqCst) != 0;
    if presets && which == 0 {                                   // WASD (recommended): the numpad set + the second set
        for &(nm, sc) in WASD.iter() { cfg_add(this, nm.as_ptr(), [sc, 0, 0, 0]); }
        for (h, &(nm, leftover)) in HIDE.iter().enumerate() {
            if !leftover || !NK_HIDDEN[h] { continue; }
            cfg_remove_all(this, nm.as_ptr());
            cfg_add(this, nm.as_ptr(), [NO_KEY, 0, 0, 0]);
        }
    }
    // IOI original: the stock keys now in use (the 0x98 call left only the stock set), so mod defaults on them clear
    let mut used = [0usize; 64]; let mut nu = 0;
    if presets && which == 1 {
        let mut e = cfg_find(this, b"*\0".as_ptr(), 0);
        while e != 0 && nu < 64 { used[nu] = u32at(e + 0x80); nu += 1; e = cfg_find(this, b"*\0".as_ptr(), e); }
    }
    for i in 0..NK_N {
        if !shown(i) || !is_key_row(i) { continue; }
        let name = NK_ROWS[i].0.as_ptr();
        cfg_remove_all(this, name);
        // [ and ] by position: the two keys right of P on every layout
        let mut sc = match i { LESS_ROW => crate::draw_dist::SC_LESS, MORE_ROW => crate::draw_dist::SC_MORE, _ => vk_to_sc(NK_ROWS[i].1) };
        if sc != 0 && used[..nu].contains(&sc) { sc = NO_KEY; }
        if sc != 0 { cfg_add(this, name, [sc, 0, 0, 0]); }
        NK_SEEN[i] = nk_get(i);                                  // the page shows the default; Ok makes it the key
    }
    r
}

// ---------------------------------------------------------------- hooks: the page (HitmanDlc StateConfigControls)
unsafe fn page_cfg() -> usize { u32at(rb(DLC_CFG_VAR, PREF_BASE, NK_DLC.load(SeqCst))) }
/// Duplicates: our rows keep their newest mapping and stay out of the stock "same keys -> unbind the other" rule.
unsafe extern "thiscall" fn nk_dedup(this: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(ORIG[6].load(SeqCst));
    let cfg = page_cfg();
    if cfg == 0 { return orig(this); }
    let mut keep = [[0usize; 4]; NK_N];
    for i in 0..NK_N {
        if !shown(i) || !is_key_row(i) { continue; }
        let name = NK_ROWS[i].0.as_ptr();
        let e = cfg_last(cfg, name);
        if e != 0 { keep[i] = keys_of(e); }
        let mut e = cfg_find(cfg, name, 0);
        while e != 0 { cfg_remove(cfg, e); e = cfg_find(cfg, name, 0); }
    }
    // the hidden stock actions (Q54): every mapping out and back as it was (the carriers' codes are posted by the mod)
    let presets = NK_PRESETS.load(SeqCst) != 0;
    let mut hk = [[[0usize; 4]; 4]; 5]; let mut hn = [0usize; 5];
    for h in 0..HIDE.len() {
        if !presets || !NK_HIDDEN[h] { continue; }
        let name = HIDE[h].0.as_ptr();
        let mut e = cfg_find(cfg, name, 0);
        while e != 0 && hn[h] < 4 { hk[h][hn[h]] = keys_of(e); hn[h] += 1; e = cfg_find(cfg, name, e); }
        cfg_remove_all(cfg, name);
    }
    NK_IN_DEDUP.store(1, SeqCst);
    let r = orig(this);
    NK_IN_DEDUP.store(0, SeqCst);
    for i in 0..NK_N {
        // a cleared row (511) keeps its "none" with the presets on (else ensure() would hand the old key back)
        if keep[i][0] != 0 && (keep[i][0] != 0x1ff || presets) { cfg_add(cfg, NK_ROWS[i].0.as_ptr(), keep[i]); }
    }
    for h in 0..HIDE.len() { for j in 0..hn[h] { cfg_add(cfg, HIDE[h].0.as_ptr(), hk[h][j]); } }
    r
}
/// Key texts: then the crouch mode row's own text.
unsafe extern "thiscall" fn nk_text(this: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(ORIG[5].load(SeqCst));
    let r = orig(this);
    NK_PAGE.store(this, SeqCst);
    let p = NK_POS[CROUCH_MODE];
    let rows = u32at(this + 0x48);
    if p != usize::MAX && rows != 0 {
        let t = u32at(rows + p * 16 + 4);
        if t != 0 {
            let s: &[u8] = if CROUCH_TOGGLE.load(SeqCst) != 0 { b"Toggle\0" } else { b"Hold\0" };
            let f: unsafe extern "thiscall" fn(usize, *const u8, u32) -> usize = core::mem::transmute(vf(t, 0x4e0));
            f(t, s.as_ptr(), 0);
        }
    }
    // TurnLeft / TurnRight under a mod key (Q54): the text says the side button that turns 47
    let cfg = page_cfg();
    if NK_PRESETS.load(SeqCst) != 0 && MT_ON.load(SeqCst) != 0 && rows != 0 && cfg != 0 && NK_IN_DEDUP.load(SeqCst) == 0 {
        for (k, &(nm, txt)) in TURN.iter().enumerate() {
            let p = NK_TURN_POS[k];
            let e = cfg_last(cfg, nm.as_ptr());
            if p == usize::MAX || e == 0 { continue; }
            let sc = u32at(e + 0x80);
            let covered = sc != 0 && sc != NO_KEY && (0..NK_N).any(|i| shown(i) && is_key_row(i) && {
                let m = cfg_last(cfg, NK_ROWS[i].0.as_ptr()); m != 0 && u32at(m + 0x80) == sc });
            let t = u32at(rows + p * 16 + 4);
            if !covered || t == 0 { continue; }
            let f: unsafe extern "thiscall" fn(usize, *const u8, u32) -> usize = core::mem::transmute(vf(t, 0x4e0));
            f(t, txt.as_ptr(), 0);
        }
    }
    r
}
/// A click on the crouch mode row flips Hold / Toggle (no key capture).
unsafe extern "thiscall" fn nk_button(this: usize, btn: usize, arg: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) -> usize = core::mem::transmute(ORIG[4].load(SeqCst));
    let p = NK_POS[CROUCH_MODE];
    if p != usize::MAX && btn != 0 && *((this + 0x47) as *const u8) == 0 {
        let id: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(vf(btn, 0x4c4));
        if id(btn) == 100 + p { nk_crouch_flip(); nk_text(this); return 0; }
    }
    let id = if btn != 0 { let f: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(vf(btn, 0x4c4)); f(btn) } else { 0 };
    NK_PAGE_DEFAULT.store((id == 0x3ea || id == 0x3eb) as usize, SeqCst);   // Load default "numpad" / "WSAD"
    let r = orig(this, btn, arg);
    NK_PAGE_DEFAULT.store(0, SeqCst);
    r
}
pub(crate) unsafe fn nk_crouch_flip() {
    let v = (CROUCH_TOGGLE.load(SeqCst) == 0) as usize;
    CROUCH_TOGGLE.store(v, SeqCst);
    crate::options::write_ini(b"Menu\0", b"CrouchToggle\0", v);
}

// ---------------------------------------------------------------- arrows / D-pad on the key list (owner: "list gets arrows")
// The stock page has no keyboard navigation (mouse + scroll bar only), and menu.rs' nearest-button walk sent the arrows
// into options.rs' Item keys panel. Here Up / Down step through one loop: the page's buttons above the list (Mouse speed
// knob, Invert mouse), every row of the list (stock + ours), then the buttons below it (Load default x2, Ok, Cancel).
// The game's pointer is put on the target (the stock hover look), the ZScrollArea (page +0x4c; scroll position f32
// +0xe5, visible height f64 +0xd1, 0x498(pos, 1) scrolls; probe: its one child "FuskeGroup" moves to -pos) scrolls the
// row into view, and Accept is menu.rs' normal click at the pointer (= the stock capture, or our Hold / Toggle flip).
// While the page waits for a key (+0x47) nothing is taken: the arrow / Enter / Esc goes to the game's capture.
const SA_SET: usize = 0x498;
static NK_NAV_MOVES: AtomicUsize = AtomicUsize::new(0);  // test export: steps made
static NK_NAV_TARGET: AtomicUsize = AtomicUsize::new(0); // test export: the target (row i = i, else 0x1000 | button id)
// the last step's target object and the screen point the pointer was put on: while the pointer is still there, that is
// where the next step starts (the nearest-target guess can pick the neighbour after a scroll moved the rows under it)
static NK_LAST: AtomicUsize = AtomicUsize::new(0);
static NK_LAST_XY: AtomicUsize = AtomicUsize::new(0);    // (x as i16) << 16 | (y as i16), screen units

unsafe fn nk_page_up() -> usize {
    if NK_ON.load(SeqCst) == 0 || OP_SCREEN.load(SeqCst) != 3 { return 0; }
    let page = NK_PAGE.load(SeqCst);
    if page == 0 || !ok(page, 0x50) || u32at(page) != rb(VT_CTRL_PAGE, PREF_BASE, NK_DLC.load(SeqCst)) { return 0; }
    let win = u32at(page + 8);
    if win == 0 || !ok(win, 0x48) || u32at(win + 0x3c) & SHOWN == 0 { return 0; }
    let rows = u32at(page + 0x48); let sa = u32at(page + 0x4c);
    if rows == 0 || sa == 0 || !ok(sa, 0x110) { return 0; }
    page
}
unsafe fn under(nv: &Nav, mut b: usize, anc: usize) -> bool {
    for _ in 0..24 { let par = u32at(b + 0x44); if par == 0 || !ok(par, 0x48) { return false; } if par == anc { return true; } b = par; }
    let _ = nv; false
}
/// A button's centre in layout units (menu.rs ancestry: the parents' offsets, the same sums nav_step uses).
unsafe fn centre(nv: &Nav, b: usize) -> (f32, f32, usize) {
    let (ox, oy, root) = ancestry(nv, b);
    (ox + f32at(b + 8) + f32at(b + 0x20), oy + f32at(b + 0xc) + f32at(b + 0x24), root)
}
/// Where the pointer goes for a button of this page: the middle of its text, which is the hit area. The page's text
/// buttons (factory 0xd0, 0x0fd27ac0) sit at their text's anchor: right-aligned (label flag 2 / 0x12: the list's
/// labels, Load default "numpad", Ok, Cancel) at +8 = the right edge, Load default "WSAD" (0x11) at the left edge
/// (live dump: Walk forward pos 220 half 43.5 under a group at +30 -> text 163..250; WSAD pos 280 -> text 281..420).
/// Buttons without text (Invert mouse's box, the Mouse speed knob) the menu.rs way: +8 = the left edge.
unsafe fn row_point(nv: &Nav, b: usize) -> (f32, f32) {
    let (ox, oy, _) = ancestry(nv, b);
    let (x, y, hx, hy) = (f32at(b + 8), f32at(b + 0xc), f32at(b + 0x20), f32at(b + 0x24));
    let mut c = u32at(b + 0x70); let mut text = false; let mut k = 0;
    while c != 0 && k < 8 && ok(c, 0x110) {
        let t = u32at(c + 0x10b);
        if t != 0 && ok(t, 1) && *(t as *const u8) != 0 { text = true; break; }
        c = u32at(c + 0x48); k += 1;
    }
    let right = text && u32at(b + 0xb4) != 0x3eb;
    (ox + if right { x - hx } else { x + hx }, oy + y + hy)
}

/// input.rs do_action, before the other screens' handlers. None = not ours; Some(used).
pub(crate) unsafe fn nk_action(h: usize, a: Action, repeat: bool) -> Option<bool> {
    let page = nk_page_up();
    if page == 0 { return None; }
    if *((page + 0x47) as *const u8) != 0 {                         // the stock capture waits for a key: it gets it
        return if a == Action::Back || a == Action::Menu { None } else { Some(false) };
    }
    match a {
        Action::Up | Action::Down => { nk_step(if a == Action::Down { 1 } else { -1 }); Some(true) }
        Action::Left | Action::Right => {                           // only the Mouse speed knob takes sideways moves
            let Some(nv) = &NAV else { return Some(true) };
            if SLIDER_SEL.load(SeqCst) != 0 {
                if let Some((_, px, py, root)) = pointer_fresh(nv) { slide(h, if a == Action::Right { 1.0 } else { -1.0 }, repeat, px, py, root); }
            }
            Some(true)
        }
        _ => None,
    }
}

unsafe fn nk_step(dir: isize) {
    let page = nk_page_up(); if page == 0 { return; }
    let Some(nv) = &mut NAV else { return };
    let Some((_, px, py, root)) = pointer_fresh(nv) else { return };
    let (win, rows, sa) = (u32at(page + 8), u32at(page + 0x48), u32at(page + 0x4c));
    let n = NK_COUNT.load(SeqCst).min(64);
    if n == 0 { return; }
    let pos = f32at(sa + 0xe5);
    let vis = ((sa + 0xd1) as *const f64).read_unaligned() as f32;
    let lab0 = u32at(rows + 8);
    let (_, gy, _) = ancestry(nv, lab0);                            // the scrolled group's top on screen
    let (top, bottom) = (gy + pos, gy + pos + vis);
    // the page's other buttons: above / below the list
    let vt_btn = rl(nv, VT_BUTTON);
    let mut other = [(0usize, 0.0f32, 0.0f32); 16]; let mut no = 0;
    let mut collect = |b: usize| {
        if no >= 16 || u32at(b) != vt_btn || u32at(b + 0x3c) & SHOWN == 0 { return; }
        // the page window's own buttons (Invert mouse, Load default x2, Ok, Cancel) and the Mouse speed knob
        // (slider page +0x54); not the list's scroll bar knob
        let par = u32at(b + 0x44);
        if par != win && par != u32at(page + 0x54) { return; }
        let (_, _, r) = centre(nv, b);
        if r != root || f32at(b + 0x20) <= 0.0 { return; }
        let (cx, cy) = row_point(nv, b);
        other[no] = (b, cx, cy); no += 1;
    };
    for_objects(nv, &mut collect);
    let other = &mut other[..no];
    let key = |o: &(usize, f32, f32)| ((o.2 / 10.0) as i32, o.1 as i32);   // reading order: 10-unit lines, then x
    for i in 1..other.len() { let mut j = i; while j > 0 && key(&other[j]) < key(&other[j - 1]) { other.swap(j, j - 1); j -= 1; } }
    let above = other.iter().filter(|o| o.2 < top).count();
    let total = no + n;
    // the sequence: other[..above], rows 0..n, other[above..]
    let at = |k: usize| -> (usize, bool) { if k < above { (other[k].0, false) } else if k < above + n { (u32at(rows + (k - above) * 16 + 8), true) } else { (other[k - n].0, false) } };
    // where the pointer is now: the nearest target (a row only while it is in the list's window)
    let mut cur = usize::MAX; let mut best = 30.0f32 * 30.0;
    let last = NK_LAST.load(SeqCst);
    let lxy = NK_LAST_XY.load(SeqCst);
    let (lx, ly) = ((lxy >> 16) as u16 as i16 as f32, lxy as u16 as i16 as f32);
    if last != 0 && (px - lx).abs() < 2.0 && (py - ly).abs() < 2.0 {
        if let Some(k) = (0..total).find(|&k| at(k).0 == last) { cur = k; best = -1.0; }
    }
    for k in 0..total {
        if best < 0.0 { break; }
        let (b, is_row) = at(k);
        if b == 0 { continue; }
        let (cx, cy) = if is_row { let (_, cy, _) = centre(nv, b); if cy < top || cy > bottom { continue; } row_point(nv, b) } else { (other[if k < above { k } else { k - n }].1, other[if k < above { k } else { k - n }].2) };
        let d = (cx - px) * (cx - px) + (cy - py) * (cy - py);
        if d < best { best = d; cur = k; }
    }
    let next = if cur == usize::MAX { if dir > 0 { above } else { above + n - 1 } }
               else { ((cur as isize + dir + total as isize) % total as isize) as usize };
    let (b, is_row) = at(next);
    if b == 0 { return; }
    if is_row {                                                     // scroll it into the list's window
        let (ry, rh) = (f32at(b + 0xc), 2.0 * f32at(b + 0x24));
        let mut np = pos;
        if ry < pos { np = ry - 2.0; } else if ry + rh > pos + vis { np = ry + rh - vis + 2.0; }
        if np < 0.0 { np = 0.0; }
        if np != pos {
            let f: unsafe extern "thiscall" fn(usize, f32, u32) -> usize = core::mem::transmute(vf(sa, SA_SET));
            f(sa, np, 1);
        }
    }
    let (tx, ty) = row_point(nv, b);
    let Some(nv) = &mut NAV else { return };
    put_cursor(nv, root, px, py, tx, ty);
    NK_LAST.store(b, SeqCst);
    NK_LAST_XY.store(((tx as i32 as u16 as usize) << 16) | ty as i32 as u16 as usize, SeqCst);
    let par = u32at(b + 0x44);
    SLIDER_SEL.store(if !is_row && par != 0 && ok(par, 0x48) && u32at(par) == rl(nv, VT_SLIDER) { par } else { 0 }, SeqCst);
    NK_NAV_MOVES.fetch_add(1, SeqCst);
    NK_NAV_TARGET.store(if is_row { next - above } else { 0x1000 | (u32at(b + 0xb4) & 0xfff) }, SeqCst);
}

/// Test export: the arrows' last target (row index, or 0x1000 | button id) | steps << 16; scroll position in *pos.
#[no_mangle]
pub extern "system" fn c47menu_nk_nav(pos: *mut f32) -> usize {
    unsafe {
        let page = nk_page_up();
        if !pos.is_null() { *pos = if page != 0 { f32at(u32at(page + 0x4c) + 0xe5) } else { -1.0 }; }
        NK_NAV_TARGET.load(SeqCst) | (NK_NAV_MOVES.load(SeqCst) & 0xffff) << 16
    }
}

// ---------------------------------------------------------------- the "All mod keys" / Item keys panels (options.rs)
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnRw = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;
static mut NK_FILE: [u8; 16384] = [0; 16384];
static NK_PANEL: AtomicUsize = AtomicUsize::new(0);    // inside nk_set (our own sync): no file edit
/// A key rebound on the mod's own panels (options.rs put_entry_key, entry `e`): Hitman.cfg's mapping of that row, if
/// there is one, gets the new scan code, so the next start (Hitman.cfg wins) keeps the panel's choice.
pub(crate) unsafe fn nk_panel_key(e: usize, vk: usize) {
    if NK_ON.load(SeqCst) == 0 || NK_PANEL.load(SeqCst) != 0 { return; }
    let i = match e { E_DRAG => 13, E_TAKE => 14, E_FF => 16, E_RESTART => 10, E_BINO => 26,
                      _ if e >= E_CAM0 => [0, 1, 3, 4, 6][(e - E_CAM0).min(4)], _ if e < 7 => 19 + e, _ => return };
    // cleared (vk 0, Backspace or a swap onto an empty slot): "none" = 511, else Hitman.cfg kept the old scan code and
    // the next nk_apply (Ok on the stock list) handed the old key back - two slots could then share it (bughunt 3)
    let sc = if vk == 0 { NO_KEY } else { vk_to_sc(vk) };
    if sc == 0 { return; }
    NK_SEEN[i] = usize::MAX;                                     // a page copy made before this takes it too (ensure, nk_apply)
    nk_file_key(i, sc);
}
/// Hitman.cfg: row i's RR mapping (if the file has one) gets scan code `sc` as its first key.
unsafe fn nk_file_key(i: usize, sc: usize) {
    if sc == 0 || i >= NK_N { return; }
    let k = module(b"kernel32.dll");
    let (cf, rf, wf, ch) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"WriteFile"), export(k, b"CloseHandle"));
    if cf == 0 || rf == 0 || wf == 0 || ch == 0 { return; }
    let (cf, rf, wf, ch): (FnCreateFileA, FnRw, FnRw, FnCloseHandle) = (core::mem::transmute(cf), core::mem::transmute(rf), core::mem::transmute(wf), core::mem::transmute(ch));
    let buf = &mut *core::ptr::addr_of_mut!(NK_FILE);
    let h = cf(b"Hitman.cfg\0".as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);
    if h == -1 { return; }
    let mut n = 0u32;
    rf(h, buf.as_mut_ptr(), (buf.len() - 16) as u32, &mut n, 0); ch(h);
    let n = n as usize;
    if n == 0 || n >= buf.len() - 16 { return; }
    // <Mapping Action="RRxxx"> ... the first SCode="digits"
    let mut pat = [0u8; 48]; let head = b"Action=\""; let nm = NK_ROWS[i].0; let l = nm.len() - 1;
    pat[..head.len()].copy_from_slice(head); pat[head.len()..head.len() + l].copy_from_slice(&nm[..l]); pat[head.len() + l] = b'"';
    let pat = &pat[..head.len() + l + 1];
    let Some(a) = (0..n.saturating_sub(pat.len())).find(|&j| &buf[j..j + pat.len()] == pat) else { return };
    let key = b"SCode=\"";
    let Some(b) = (a..n.saturating_sub(key.len()).min(a + 120)).find(|&j| &buf[j..j + key.len()] == key) else { return };
    let d0 = b + key.len(); let mut d1 = d0;
    while d1 < n && buf[d1].is_ascii_digit() { d1 += 1; }
    let mut t = [0u8; 6]; let mut tl = 0; let mut x = sc;
    loop { t[tl] = b'0' + (x % 10) as u8; tl += 1; x /= 10; if x == 0 { break; } }
    t[..tl].reverse();
    let n2 = n - (d1 - d0) + tl;
    if n2 >= buf.len() { return; }
    buf.copy_within(d1..n, d0 + tl); buf[d0..d0 + tl].copy_from_slice(&t[..tl]);
    let h = cf(b"Hitman.cfg\0".as_ptr(), 0x4000_0000, 0, 0, 2, 0x80, 0);   // CREATE_ALWAYS
    if h == -1 { return; }
    let mut w = 0u32;
    wf(h, buf.as_mut_ptr(), n2 as u32, &mut w, 0); ch(h);
}

// ---------------------------------------------------------------- install
unsafe fn hook(slot: usize, orig_va: usize, pref: usize, base: usize, new: usize, k: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let cur = u32at(slot);
    if cur != rb(orig_va, pref, base) { return false; }
    ORIG[k].store(cur, SeqCst);
    write(slot as *mut u8, &(new as u32).to_le_bytes(), vprot, fic)
}

/// Row i's key in Hitman.cfg as the game read it at start (its last RR mapping's scan code; 0 = none listed).
unsafe fn file_sc(i: usize) -> usize {
    let mut q = [0u8; 40];
    let nm = NK_ROWS[i].0; let l = nm.len() - 1;
    q[0] = b'"'; q[1..1 + l].copy_from_slice(&nm[..l]); q[1 + l] = b'"';
    cfg_scan(&q[..l + 2])
}

/// Worker, after every key static is set from c47menu.ini. [Menu] KeyPresets=0: the stock rows and Load default buttons as before Q54. [Menu] NativeKeys=0: nothing is hooked.
pub(crate) unsafe fn nk_init(on: bool, presets: bool, dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    if !on { return; }
    let ed = module(b"enginedata.dll") as usize;
    if ed == 0 { return; }
    NK_DLC.store(dlc, SeqCst);
    NK_MVK.store(export(module(b"user32.dll"), b"MapVirtualKeyA"), SeqCst);
    if NK_MVK.load(SeqCst) == 0 { return; }
    let (evt, pvt) = (rb(ED_VT, ED_PREF, ed), rb(VT_CTRL_PAGE, PREF_BASE, dlc));
    let checks = [(evt + 0x2c, ED_COUNT_FN, ED_PREF, ed), (evt + 0x30, ED_NAMES_FN, ED_PREF, ed),
                  (evt + 0x88, ED_APPLY_FN, ED_PREF, ed), (evt + 0x98, ED_DEFAULT_FN, ED_PREF, ed),
                  (pvt + 0x94, PAGE_BTN_FN, PREF_BASE, dlc), (pvt + 0xd4, PAGE_TEXT_FN, PREF_BASE, dlc),
                  (pvt + 0xd8, PAGE_DEDUP_FN, PREF_BASE, dlc)];
    if !checks.iter().all(|&(s, o, p, b)| u32at(s) == rb(o, p, b)) { return; }   // another game version: leave it
    // the names: the stock table (less the actions the mod replaces, Q54), then our shown rows (a switched-off
    // feature's key is not listed; a row cleared by IOI original - 511 in Hitman.cfg - is, without a key)
    NK_PRESETS.store(presets as usize, SeqCst);
    let mut on = [false; NK_N];
    for i in 0..NK_N {
        on[i] = match i {
            CROUCH_MODE => CROUCH_KEY.load(SeqCst) != 0,
            29 | 30 => PT_ON.load(SeqCst) != 0,
            LESS_ROW | MORE_ROW => crate::draw_dist::DD_KEYS.load(SeqCst) != 0 && (nk_get(i) != 0 || presets && file_sc(i) == NO_KEY),
            JUMP_ROW => crate::jump::JUMP_ON.load(SeqCst) != 0 && (nk_get(i) != 0 || presets && file_sc(i) == NO_KEY),
            _ => nk_get(i) != 0 || presets && file_sc(i) == NO_KEY,
        };
    }
    if presets {
        NK_HIDDEN = [on[26], KEEP_MOUSE, on[6], on[1]];          // ShowStatus: while the camera mode row (F2) is on
    }
    let arr = &mut *core::ptr::addr_of_mut!(NK_ARR);
    let tab = rb(ED_TABLE, ED_PREF, ed);
    let (mut n, mut k) = (0, 0);
    while k < 40 && u32at(tab + 4 * k) != 0 {
        let nm = u32at(tab + 4 * k); k += 1;
        if let Some(h) = hide_idx(nm) { if NK_HIDDEN[h] { continue; } }
        for t in 0..2 { if same_name(nm, TURN[t].0) { NK_TURN_POS[t] = n; } }
        arr[n] = nm; n += 1;
    }
    NK_STOCK.store(n, SeqCst);
    for &i in ORDER.iter() {
        if on[i] && n < 63 { NK_POS[i] = n; arr[n] = NK_ROWS[i].0.as_ptr() as usize; n += 1; }
    }
    arr[n] = 0;
    NK_COUNT.store(n, SeqCst);
    // the game read Hitman.cfg before we got here: take our actions' keys from the file
    for i in 0..NK_N {
        if !shown(i) || !is_key_row(i) { continue; }
        take_sc(i, file_sc(i));
        NK_SEEN[i] = nk_get(i);
    }
    // 12-23 (Jump on Left Alt): a Hitman.cfg from before the Jump row (no RRJump mapping) that keeps fast forward on
    // Left Alt (scan code 0x38, the old default) moves fast forward to the middle button once, so Left Alt does one
    // thing. ensure() then rewrites the mapping (NK_SEEN = the old key) and the file gets it at once.
    if shown(JUMP_ROW) && shown(FF_ROW) && file_sc(JUMP_ROW) == 0 && file_sc(FF_ROW) == 0x38
        && nk_get(FF_ROW) == 0xa4 && nk_get(JUMP_ROW) == 0xa4 {
        nk_set(FF_ROW, 0x04);
        NK_SEEN[FF_ROW] = 0xa4;
        nk_file_key(FF_ROW, SC_MID);
        NK_MOVED.store(1, SeqCst);
    }
    let ok = hook(evt + 0x2c, ED_COUNT_FN, ED_PREF, ed, nk_count as usize, 0, vprot, fic)
        && hook(evt + 0x30, ED_NAMES_FN, ED_PREF, ed, nk_names as usize, 1, vprot, fic)
        && hook(evt + 0x88, ED_APPLY_FN, ED_PREF, ed, nk_apply as usize, 2, vprot, fic)
        && hook(evt + 0x98, ED_DEFAULT_FN, ED_PREF, ed, nk_default as usize, 3, vprot, fic)
        && hook(pvt + 0x94, PAGE_BTN_FN, PREF_BASE, dlc, nk_button as usize, 4, vprot, fic)
        && hook(pvt + 0xd4, PAGE_TEXT_FN, PREF_BASE, dlc, nk_text as usize, 5, vprot, fic)
        && hook(pvt + 0xd8, PAGE_DEDUP_FN, PREF_BASE, dlc, nk_dedup as usize, 6, vprot, fic);
    if ok { NK_ON.store(1, SeqCst); }
}

/// Test export: 1 = fast forward was moved off Left Alt for Jump at start (12-23 migration).
#[no_mangle]
pub extern "system" fn c47menu_nk_moved() -> usize { NK_MOVED.load(SeqCst) }

/// Test export: "action=key VK\n" per shown row of ours (VK in decimal; the crouch mode row: 0 hold / 1 toggle) into
/// `out`; returns the number of rows the page gets (stock + ours), 0 = not installed.
#[no_mangle]
pub extern "system" fn c47menu_native_keys(out: *mut u8, cap: usize) -> usize {
    unsafe {
        if NK_ON.load(SeqCst) == 0 { return 0; }
        if !out.is_null() && cap > 0 {
            let mut w = 0;
            let mut put = |b: u8| { if w + 1 < cap { *out.add(w) = b; w += 1; } };
            for i in 0..NK_N {
                if !shown(i) { continue; }
                for &c in NK_ROWS[i].0.iter().take_while(|&&c| c != 0) { put(c); }
                put(b'=');
                let v = if i == CROUCH_MODE { CROUCH_TOGGLE.load(SeqCst) } else { nk_get(i) };
                let mut t = [0u8; 10]; let mut k = 0; let mut x = v;
                loop { t[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 { break; } }
                while k > 0 { k -= 1; put(t[k]); }
                put(b'\n');
            }
            *out.add(w) = 0;
        }
        NK_COUNT.load(SeqCst) | NK_APPLIED.load(SeqCst) << 16
    }
}
