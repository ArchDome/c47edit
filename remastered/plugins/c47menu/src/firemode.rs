//! c47menu: fire-mode label (owner's FIXES "Fire mode (X): ... the weapon name shows (semi-auto) / (auto)").
//!
//! The game's own ToggleWeaponMode key (X; HitmanDlc 0xfde7102 sends the item in hand state message 0xb) already
//! switches an auto-capable gun between single shots and auto. Found statically (tasks/notes/re-weapons.md):
//! - the mode lives on the item in hand (hero+0x4c, an 'Item' object): item+0xfe = 0 manual, 1 semi-auto, 2 auto
//!   (set from the weapon's Operation by the item's init 0xfdacd00, flipped by the group's handler 0xfdaf150 case 0xb
//!   through group vfunc 0x4ec = 0xfdaf920, which only toggles when Operation is Fullauto / Fullauto3);
//! - the weapon group = obj_of(item+0xb9) (item vfunc 0x464 = 0xfdac8d0), a ZITEMGROUPWEAPON (vtable 0xfec827c,
//!   class id 0x100069) with Operation {Manual, Semiauto, Fullauto, Fullauto3} at +0x138.
//! So for a gun whose Operation is 2 or 3 (UZI, MP5, ...) this draws "(auto)" / "(semi-auto)" above the weapon box,
//! for FireModeLabelMs after the mode or the item in hand changes (always, with the stock HUD: [HUD] HUDMode=0).
//! ini [Menu] FireModeLabel=1 (0 = off), FireModeLabelMs=3000. Drawn from overlay.rs ov_swap (game thread).
use crate::*;
use core::sync::atomic::Ordering::SeqCst;

pub(crate) static mut FM_ON: bool = true;                          // ini FireModeLabel
pub(crate) static mut FM_HOLD_MS: u32 = 3000;                      // ini FireModeLabelMs
const VT_WEAPON_GROUP: usize = 0x0fec827c;                         // ZITEMGROUPWEAPON (ctor 0xfdae920)
const ITEM_MODE: usize = 0xfe;
const ITEM_GROUP_REF: usize = 0xb9;
const GROUP_OPERATION: usize = 0x138;
static mut FM_HERO: usize = 0;
static mut FM_WAIT: u32 = 0;
static mut FM_ITEM: usize = 0;
static mut FM_MODE: u32 = 0xffff_ffff;
static mut FM_UNTIL: u32 = 0;

/// For tests: [0] frames the label was drawn, [1] item in hand, [2] its mode (item+0xfe), [3] the gun's Operation
/// (-1 = not a weapon), [4] mode changes seen, [5] 1 = "(auto)" was the last label, 2 = "(semi-auto)"
#[no_mangle]
pub static mut c47menu_fm: [i32; 6] = [0, 0, 0, -1, 0, 0];

unsafe fn dbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_fm) as *mut i32).add(i) }

/// (item, mode, operation) of the gun in 47's hand, if it is a ZITEMGROUPWEAPON item.
unsafe fn fm_gun(nv: &Nav) -> Option<(usize, u32, u32)> {
    let vt = rl(nv, VT_PLAYER);
    if FM_HERO == 0 || !ok(FM_HERO, 0x3038) || u32at(FM_HERO) != vt {   // 47 (looked up again at most every 64 frames)
        FM_HERO = 0;
        if FM_WAIT > 0 { FM_WAIT -= 1; return None; }
        FM_WAIT = 64; FM_HERO = hero(nv);
        if FM_HERO == 0 { return None; }
    }
    let h = FM_HERO;
    let it = u32at(h + 0x4c);
    if !ok(it, 0x104) { return None; }
    let grp = obj_of(nv, u32at(it + ITEM_GROUP_REF));
    if grp == 0 || !ok(grp, 0x13c) || u32at(grp) != rl(nv, VT_WEAPON_GROUP) { return None; }
    Some((it, u32at(it + ITEM_MODE) as u32, u32at(grp + GROUP_OPERATION) as u32))
}

pub(crate) unsafe fn fm_draw(g: &Gl, hdc: usize) {
    if !FM_ON { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let now = match TICKS { Some(t) => t(), None => return };
    let (it, mode, op) = match fm_gun(nv) { Some(x) => x, None => { FM_ITEM = 0; *dbg(3) = -1; return; } };
    *dbg(1) = it as i32; *dbg(2) = mode as i32; *dbg(3) = op as i32;
    if op < 2 || op > 3 { FM_ITEM = it; return; }                  // single-shot guns: nothing to toggle
    if it != FM_ITEM || mode != FM_MODE {
        if it == FM_ITEM { *dbg(4) += 1; }
        FM_ITEM = it; FM_MODE = mode; FM_UNTIL = now.wrapping_add(FM_HOLD_MS) | 1;
    }
    let held = FM_UNTIL != 0 && (FM_UNTIL.wrapping_sub(now) as i32) > 0;
    if !held && HUD_MODE.load(SeqCst) != 0 { return; }
    let (text, id): (&[u8], i32) = if mode == 2 { (b"(auto)\0", 1) } else { (b"(semi-auto)\0", 2) };
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    // the weapon box is laid out at x = width - 175 of the HUD's 640x480-style frame (c47hud), bottom right:
    // the label goes just above it, right side of the screen
    let s = ch / 480.0;
    ov_draw_pos(g, hdc, text, Some(cw - 175.0 * s), Some(ch - 96.0 * s), (0.92, 0.92, 0.88), 0.8);
    *dbg(0) += 1; *dbg(5) = id;
}
