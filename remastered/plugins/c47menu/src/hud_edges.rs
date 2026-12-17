//! c47menu: the scaled HUD keeps the stock edge margins (FIXES 020: "HUD zoom: right element (inventory) drifts inward
//! when zoomed. Keep the edge margins fixed, elements grow inwards").
//!
//! c47hud scales the HUD by laying it out on a smaller screen (ZSysInterface +0x19/+0x1d = real size / s) that is drawn
//! s times bigger, so every gap to the screen edge grew s times too (10 px at 1x -> 30 px at 1440p, HUD size 3).
//! The whole top HUD is one window, "NEWWeaponDisplay" (stock x 0, y 3; AllLevels/ZWindows.zip), made once at boot.
//! In it: the health group "ActionGroup" at x 10 (layout data), and, placed by code from the layout width W, the
//! weapon box "ActiveGroup" at W - 175 (HitmanDlc 0xfd164d5), the weapon icon "AmmoDisplay" at W - 73 (0xfd16606) and
//! the opened item list "InventoryList" at W - 339 (0xfd15c51). The window system keeps those right-hand offsets when
//! the layout size changes (a level load under a new HUD size re-anchors them; measured: 1207 at W 1280 -> 780 at 853).
//! Fix, with d = 1 - 1/s: the container sits at (-10 d, 3 / s) so its 10 px left and 3 px top gaps stay the same in
//! real pixels, and each right-hand element sits 20 d further right (the container's shift back plus its own), so the
//! 10 px right gap stays too. The elements themselves still grow by s, inwards. s = 1: stock positions.
//! - the three SetPosition calls (window vfunc 0x14c, [x, y, z] floats) go through a stub: the element lands in place
//!   at once (weapon change, list opened);
//! - he_tick (worker) puts the container and the two always-shown elements back in place after a re-anchor.
//! ini [Menu] HudFixedMargins=1 (0 = stock scaling, the gaps grow with the HUD).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const HE_SITES: [usize; 3] = [0x0fd1_64f5, 0x0fd1_662e, 0x0fd1_5c71];   // call [edx+0x14c] (ff 92 4c 01 00 00)
const HE_ORIG: [u8; 6] = [0xff, 0x92, 0x4c, 0x01, 0x00, 0x00];
const MARGIN_X: f32 = 10.0;                                               // stock gap left / right of the HUD (layout units at 1x)
const MARGIN_TOP: f32 = 3.0;                                              // NEWWeaponDisplay's stock y
static HE_IAT: AtomicUsize = AtomicUsize::new(0);                         // g_pSysInterface import slot (relocated)
static HE_DBG: AtomicUsize = AtomicUsize::new(0);                         // tests: stub calls << 16 | tick moves
// the windows (he_find): [0] NEWWeaponDisplay, [1] ActiveGroup, [2] AmmoDisplay
static HE_WIN: [AtomicUsize; 3] = [AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0)];
static HE_AT: AtomicUsize = AtomicUsize::new(0);
static HE_FIND_AT: AtomicUsize = AtomicUsize::new(0);

/// For tests: stub calls << 16 | positions the tick put back (both 16 bits).
#[no_mangle]
pub extern "system" fn c47menu_hud_edges() -> usize { HE_DBG.load(SeqCst) }
static HE_STAGE: AtomicUsize = AtomicUsize::new(0);
/// For tests: how far the last worker pass got (1 ran, 2 layout read, 3 windows found).
#[no_mangle]
pub extern "system" fn c47menu_hud_edges_stage() -> usize { HE_STAGE.load(SeqCst) }

/// A plausible pointer. The HUD is laid out once while the game boots, before menu.rs's checked reads (ok) work;
/// everything the stub reads comes from the game's own call (the window, its parent, their names, g_pSysInterface).
fn live(p: usize) -> bool { p >= 0x10000 && p < 0x8000_0000 }

unsafe fn name_is(p: usize, want: &[u8]) -> bool {
    let s = u32at(p + 0x34);
    if !live(s) || (NAV.is_some() && !ok(s, want.len() + 1)) { return false; }
    let b = s as *const u8;
    for (i, c) in want.iter().enumerate() { if *b.add(i) != *c { return false; } }
    *b.add(want.len()) == 0
}

/// (layout width, scale): c47hud's layout width and real width / layout width (1 without c47hud).
unsafe fn layout() -> (f32, f32) {
    let iat = HE_IAT.load(SeqCst);
    if !live(iat) { return (0.0, 1.0); }
    let var = u32at(iat);                                                 // the import slot holds &g_pSysInterface
    if !live(var) { return (0.0, 1.0); }
    let si = u32at(var);
    if !live(si) { return (0.0, 1.0); }
    let w = ((si + 0x19) as *const i32).read_unaligned() as f32;
    let cw = ((si + 0x21) as *const i32).read_unaligned() as f32;
    if w < 64.0 || cw < w { (w, 1.0) } else { (w, cw / w) }
}

/// (container x, container y, extra x of a right-hand element) for scale s.
fn targets(s: f32) -> (f32, f32, f32) {
    let d = if s < 1.01 { 0.0 } else { 1.0 - 1.0 / s };
    (-MARGIN_X * d, if d == 0.0 { MARGIN_TOP } else { MARGIN_TOP / s }, 2.0 * MARGIN_X * d)
}

unsafe fn put_xy(p: usize, x: f32, y: f32) -> bool {
    let (px, py) = ((p + 8) as *mut f32, (p + 0xc) as *mut f32);
    // hud_hide.rs parks a hidden box (F4 / auto-hide) 20000 units to the left: leave it there, or F4 never hides
    if px.read_unaligned() < -10000.0 { return false; }
    if px.read_unaligned() == x && py.read_unaligned() == y { return false; }
    px.write_unaligned(x); py.write_unaligned(y);
    true
}

/// Called by the stub before the game's own SetPosition(this, pos): pos = [x, y, z] in layout units.
unsafe extern "stdcall" fn he_adjust(this: usize, pos: *mut f32) {
    HE_DBG.fetch_add(1 << 16, SeqCst);
    if !live(this) || !live(pos as usize) { return; }
    let par = u32at(this + 0x44);
    if !live(par) || !name_is(par, b"NEWWeaponDisplay") { return; }
    let (cx, cy, extra) = targets(layout().1);
    put_xy(par, cx, cy);
    *pos += extra;
}

/// The container and its two right-hand windows (cached; looked for again at most every 2 s, two object-table passes:
/// the weapon icon's parent is the container; there is a second, small NEWWeaponDisplay without one).
unsafe fn he_find(nv: &Nav, now: u32) -> bool {
    let c = HE_WIN[0].load(SeqCst);
    let fine = |p: usize| p != 0 && ok(p, 0x48) && u32at(p + 0x44) == c;
    if c != 0 && ok(c, 0x48) && name_is(c, b"NEWWeaponDisplay") && fine(HE_WIN[1].load(SeqCst)) && fine(HE_WIN[2].load(SeqCst)) {
        return true;
    }
    if now.wrapping_sub(HE_FIND_AT.load(SeqCst) as u32) < 2000 { return false; }
    HE_FIND_AT.store(now as usize, SeqCst);
    let (mut c, mut bx, mut ic) = (0usize, 0usize, 0usize);
    for_objects(nv, &mut |p| {                                            // the icon's parent is the container
        if c == 0 && name_is(p, b"AmmoDisplay") {
            let par = u32at(p + 0x44);
            if ok(par, 0x48) && name_is(par, b"NEWWeaponDisplay") { c = par; ic = p; }
        }
    });
    if c == 0 { return false; }
    for_objects(nv, &mut |p| {
        if u32at(p + 0x44) == c && name_is(p, b"ActiveGroup") { bx = p; }
    });
    HE_WIN[0].store(c, SeqCst); HE_WIN[1].store(bx, SeqCst); HE_WIN[2].store(ic, SeqCst);
    bx != 0 && ic != 0
}

/// Worker, every tick (a pass every 50 ms): the container and the weapon box / icon in place, also after the window
/// system re-anchored them (a level load under another HUD size).
pub(crate) unsafe fn he_tick(now: u32) {
    if HE_IAT.load(SeqCst) == 0 || now.wrapping_sub(HE_AT.load(SeqCst) as u32) < 50 { return; }
    HE_AT.store(now as usize, SeqCst);
    let Some(nv) = &NAV else { return };
    HE_STAGE.store(1, SeqCst);
    let (w, s) = layout();
    if w < 64.0 { return; }
    HE_STAGE.store(2, SeqCst);
    if !he_find(nv, now) { return; }
    HE_STAGE.store(3, SeqCst);
    let c = HE_WIN[0].load(SeqCst);
    let (cx, cy, extra) = targets(s);
    let mut moved = put_xy(c, cx, cy) as usize;
    for (i, k) in [(1usize, 175.0f32), (2, 73.0)] {
        let p = HE_WIN[i].load(SeqCst);
        let y = ((p + 0xc) as *const f32).read_unaligned();
        moved += put_xy(p, w - k + extra, y) as usize;
    }
    if moved != 0 { HE_DBG.fetch_add(moved, SeqCst); }
}

/// Worker, at start: true = the three call sites go through the stub.
pub(crate) unsafe fn he_install(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let at = |va: usize| rb(va, PREF_BASE, dlc) as *mut u8;
    if !HE_SITES.iter().all(|va| same(at(*va), &HE_ORIG)) { return false; }
    HE_IAT.store(rb(SYS_IAT, PREF_BASE, dlc), SeqCst);
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x51]);                                                       // push ecx (this)
    c.put(&[0xff, 0x74, 0x24, 0x08]);                                     // push [esp+8] (pos)
    c.put(&[0x51]);                                                       // push ecx
    c.put(&[0xb8]); c.u32(he_adjust as usize);                            // mov eax, he_adjust
    c.put(&[0xff, 0xd0]);                                                 // call eax (stdcall, 2 args)
    c.put(&[0x59]);                                                       // pop ecx
    c.put(&[0x8b, 0x01]);                                                 // mov eax, [ecx]
    c.put(&[0xff, 0xa0, 0x4c, 0x01, 0x00, 0x00]);                         // jmp [eax+0x14c] (returns to the site)
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    HE_SITES.iter().all(|va| {
        let site = at(*va);
        let rel = (mem as i32 - (site as usize + 5) as i32).to_le_bytes();
        write(site, &[0xe8, rel[0], rel[1], rel[2], rel[3], 0x90], vprot, fic)
    })
}
