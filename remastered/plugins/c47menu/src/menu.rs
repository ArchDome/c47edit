//! c47menu: MenuKeys - arrows + Enter in every menu (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- MenuKeys: arrows + Enter in every menu
// Window objects (HitmanDlc): +0x08/+0x0c position (relative to the parent, 640x480 layout units), +0x20/+0x24 half
// size, +0x34 name, +0x3c flags (0x00100000 = shown), +0x44 parent. The ZWindows root keeps the cursor as doubles at
// +0xd6 / +0xde (window pixels; 0xfd45550 clamps them, moves MousePointer_* and runs the hover test). Buttons
// (ZBUTTON, also the level-list rows and laptop buttons) are found in the engine's object table (g_pSysMem +0xd).
pub(crate) const VT_POINTER: usize = 0x0feb_3ce0;
pub(crate) const VT_WINDOWS: usize = 0x0feb_86e8;
pub(crate) const VT_BUTTON: usize = 0x0feb_8be8;
pub(crate) const SHOWN: usize = 0x0010_0000;
pub(crate) type FnIsBadReadPtr = unsafe extern "system" fn(*const u8, usize) -> i32;
pub(crate) type FnPostMessageA = unsafe extern "system" fn(usize, u32, usize, isize) -> i32;
pub(crate) type FnGetClientRect = unsafe extern "system" fn(usize, *mut [i32; 4]) -> i32;
pub(crate) struct Nav {
    pub(crate) dlc: usize, pub(crate) sysi_var: usize, pub(crate) sysmem_var: usize, pub(crate) bad: Option<FnIsBadReadPtr>, pub(crate) post: Option<FnPostMessageA>,
    pub(crate) rect: Option<FnGetClientRect>, pub(crate) tx: f32, pub(crate) ty: f32, pub(crate) valid: bool, pub(crate) k: (f64, f64),
}
pub(crate) static mut NAV: Option<Nav> = None;
pub(crate) static EAT_ENTER_UP: AtomicUsize = AtomicUsize::new(0);

pub(crate) unsafe fn ok(p: usize, n: usize) -> bool {
    let nv = match &NAV { Some(nv) => nv, None => return false };
    if !(p >= 0x10000 && p < 0x8000_0000) { return false; }
    // Pages that failed before are asked with VirtualQuery first (no exception). Name scans meet ~1900 objects whose +0x34
    // is not a readable pointer in every level; each one was an access violation inside IsBadReadPtr (~+8 ms frames about
    // once a second, 2026-12-14 hitch probe; a crawl under a debugger). Exact: a page that became readable is dropped.
    let pg = p >> 12; let slot = &BAD_PG[pg & (BAD_PG.len() - 1)];
    if slot.load(SeqCst) == pg {
        if !vq_readable(p) { return false; }
        slot.store(0, SeqCst);
    }
    let r = (nv.bad.unwrap())(p as *const u8, n) == 0;
    if !r && !vq_readable(p) { slot.store(pg, SeqCst); }
    r
}
static BAD_PG: [AtomicUsize; 1024] = [const { AtomicUsize::new(0) }; 1024];
static VQ_FN: AtomicUsize = AtomicUsize::new(0);
/// The page holding `p` is committed and readable (VirtualQuery; true when it can't be asked, so IsBadReadPtr decides).
unsafe fn vq_readable(p: usize) -> bool {
    let mut f = VQ_FN.load(SeqCst);
    if f == 0 { f = export(module(b"kernel32.dll"), b"VirtualQuery"); if f == 0 { return true; } VQ_FN.store(f, SeqCst); }
    let mut mbi = [0u32; 7];   // BaseAddress, AllocationBase, AllocationProtect, RegionSize, State, Protect, Type
    let q: unsafe extern "system" fn(usize, *mut u32, usize) -> usize = core::mem::transmute(f);
    if q(p, mbi.as_mut_ptr(), 28) == 0 { return true; }
    mbi[4] == 0x1000 && mbi[5] & 0x101 == 0 && mbi[5] & 0xee != 0     // MEM_COMMIT; not NOACCESS / GUARD; some read access
}
pub(crate) unsafe fn u32at(p: usize) -> usize { (p as *const u32).read_unaligned() as usize }
pub(crate) unsafe fn f32at(p: usize) -> f32 { (p as *const f32).read_unaligned() }
pub(crate) fn rl(nv: &Nav, va: usize) -> usize { rb(va, PREF_BASE, nv.dlc) }

/// Sum of the ancestors' positions and the ZWindows root above `p` (0 = none).
pub(crate) unsafe fn ancestry(nv: &Nav, mut p: usize) -> (f32, f32, usize) {
    let (mut x, mut y) = (0.0f32, 0.0f32);
    for _ in 0..24 {
        let par = u32at(p + 0x44);
        if par == 0 || !ok(par, 0x48) { return (x, y, 0); }
        if u32at(par) == rl(nv, VT_WINDOWS) { return (x, y, par); }
        x += f32at(par + 8); y += f32at(par + 0xc); p = par;
    }
    (x, y, 0)
}

pub(crate) unsafe fn for_objects(nv: &Nav, f: &mut dyn FnMut(usize)) {
    let sm = u32at(nv.sysmem_var);
    if !ok(sm, 0x20) { return; }
    let tab = u32at(sm + 0xd);
    if !ok(tab, 0x40000 * 4) { return; }
    for i in 0..0x40000usize {
        let p = u32at(tab + 4 * i);
        if p == 0 || p == 0xffff_ffff || !ok(p, 0x48) { continue; }
        f(p);
    }
}

/// The shown menu pointer: (pointer object, its position, ZWindows root). The position is the pointer's own +8/+0xc,
/// already in screen layout units: its parents' offsets don't apply (the widescreen fix centres the 640x480 menus
/// with a (320,120) offset on the StateController, which the pointer is drawn without).
/// The shown menu pointer. Cheap on the common paths: the last one found is re-checked directly (still a shown
/// MousePointer?), and while none is shown (a mission: arrows may be movement keys, with key repeat) the full scan of
/// the object table runs at most every 300 ms.
pub(crate) static PTR_CACHE: AtomicUsize = AtomicUsize::new(0);
pub(crate) static PTR_MISS_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) unsafe fn pointer(nv: &Nav) -> Option<(usize, f32, f32, usize)> {
    let vt = rl(nv, VT_POINTER);
    let is_ptr = |p: usize| -> bool {
        if !ok(p, 0x48) || u32at(p) != vt { return false; }
        let nm = u32at(p + 0x34);
        ok(nm, 12) && core::slice::from_raw_parts(nm as *const u8, 12) == b"MousePointer"
    };
    let c = PTR_CACHE.load(SeqCst);
    if c != 0 && is_ptr(c) {
        if u32at(c + 0x3c) & SHOWN != 0 {
            let (_, _, root) = ancestry(nv, c);
            if root != 0 { return Some((c, f32at(c + 8), f32at(c + 0xc), root)); }
        }
    }
    if let Some(t) = TICKS {
        let now = t() as usize; let miss = PTR_MISS_AT.load(SeqCst);
        if miss != 0 && now.wrapping_sub(miss) < 300 { return None; }
    }
    let found = pointer_scan(nv, vt);
    match found { Some(f) => { PTR_CACHE.store(f.0, SeqCst); PTR_MISS_AT.store(0, SeqCst); }
                  None => { if let Some(t) = TICKS { PTR_MISS_AT.store(t() as usize | 1, SeqCst); } } }
    found
}

/// A key press (arrow / Enter): look the pointer up again, without the cache. A new screen (Enter on Options,
/// Esc back) frees the old MousePointer; its memory can still pass is_ptr (vtable + name intact), so the cached
/// object would steer a dead cursor while the new screen's pointer sits at (0,0) (test_menu_keys: Down x2 lost on
/// Options, ~4 of 6 runs). Key presses are rare, so the scan costs nothing that matters.
pub(crate) unsafe fn pointer_fresh(nv: &Nav) -> Option<(usize, f32, f32, usize)> {
    PTR_CACHE.store(0, SeqCst); PTR_MISS_AT.store(0, SeqCst);
    pointer(nv)
}

pub(crate) unsafe fn pointer_scan(nv: &Nav, vt: usize) -> Option<(usize, f32, f32, usize)> {
    let mut found = None;
    for_objects(nv, &mut |p| {
        if found.is_some() || u32at(p) != vt || u32at(p + 0x3c) & SHOWN == 0 { return; }
        let nm = u32at(p + 0x34);
        if !ok(nm, 12) || core::slice::from_raw_parts(nm as *const u8, 12) != b"MousePointer" { return; }
        let (_, _, root) = ancestry(nv, p);
        if root != 0 { found = Some((p, f32at(p + 8), f32at(p + 0xc), root)); }
    });
    found
}

/// Write the cursor so the pointer lands on (tx, ty): cursor = layout units * k (learned from the live pointer
/// whenever it is away from the corner; 1 until then - the layout spans the logical screen, ZSysInterface
/// +0x19/+0x1d: 640x480 stock, the full window with the widescreen fix, where the 640x480 menus sit centred).
pub(crate) unsafe fn put_cursor(nv: &mut Nav, root: usize, px: f32, py: f32, tx: f32, ty: f32) {
    let (cx, cy) = ((root + 0xd6) as *mut f64, (root + 0xde) as *mut f64);
    if nv.k.0 == 0.0 { nv.k = (1.0, 1.0); }
    if px > 8.0 && py > 8.0 { nv.k = (cx.read_unaligned() / px as f64, cy.read_unaligned() / py as f64); }
    if nv.k.0 <= 0.0 || nv.k.1 <= 0.0 { nv.k = (1.0, 1.0); }
    cx.write_unaligned(tx as f64 * nv.k.0); cy.write_unaligned(ty as f64 * nv.k.1);
    nv.tx = tx; nv.ty = ty; nv.valid = true;
}

// sliders: Left/Right on a selected slider knob drag it (button down on the knob now, the cursor moves a step
// ~50 ms later, more steps on key repeat, button up ~50 ms after the key-up) - spread over frames, because the
// game must see the button go down while the cursor is still on the knob
pub(crate) const VT_SLIDER: usize = 0x0feb_bab0;
pub(crate) static SLIDE_ROOT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static SLIDE_STEPS: AtomicIsize = AtomicIsize::new(0);        // pending cursor steps (signed)
pub(crate) static SLIDE_PX: AtomicUsize = AtomicUsize::new(0);           // one step in window pixels x 1000
pub(crate) static SLIDE_UP_AT: AtomicUsize = AtomicUsize::new(0);        // GetTickCount when to release (0 = not yet)
pub(crate) static SLIDE_HWND: AtomicUsize = AtomicUsize::new(0);
pub(crate) static SLIDER_SEL: AtomicUsize = AtomicUsize::new(0);         // the slider whose knob the arrows selected
pub(crate) static SLIDE_DOWN_AT: AtomicUsize = AtomicUsize::new(0);      // when to press (cursor placed first)
pub(crate) static SLIDE_MOVE_AT: AtomicUsize = AtomicUsize::new(0);      // when moves may start (press registered)

pub(crate) unsafe fn knob_of(nv: &Nav, slider: usize, root: usize) -> Option<(f32, f32)> {
    let vt = rl(nv, VT_BUTTON);
    let mut out = None;
    for_objects(nv, &mut |b| {
        if out.is_some() || u32at(b) != vt || u32at(b + 0x44) != slider || u32at(b + 0x3c) & SHOWN == 0 { return; }
        let (ox, oy, r) = ancestry(nv, b);
        if r == root { out = Some((f32at(b + 8) + ox + f32at(b + 0x20), f32at(b + 0xc) + oy + f32at(b + 0x24))); }
    });
    out
}

/// Left/Right while a slider knob is selected: start or extend a drag. true = handled.
pub(crate) unsafe fn slide(h: usize, dx: f32, repeat: bool, px: f32, py: f32, root: usize) -> bool {
    let nv = match &mut NAV { Some(n) => n, None => return false };
    let s = SLIDER_SEL.load(SeqCst);
    if s == 0 || !ok(s, 0x48) || u32at(s) != rl(nv, VT_SLIDER) { return false; }
    let (kx, ky) = match knob_of(nv, s, root) { Some(k) => k, None => return false };
    let step = { let w = f32at(s + 0x20) * 2.0 / 8.0; if w < 4.0 { 4.0 } else { w } };
    if SLIDE_ROOT.load(SeqCst) == 0 {                // new drag: cursor onto the knob now, button down ~50 ms later
        if repeat { return true; }
        put_cursor(nv, root, px, py, kx, ky);
        let c = click_lparam(nv, h, kx, ky);
        if let Some(t) = TICKS { SLIDE_DOWN_AT.store(t().wrapping_add(50) as usize, SeqCst); }
        CLICK_AT.store(c as usize, SeqCst); SLIDE_HWND.store(h, SeqCst);
        SLIDE_PX.store((step as f64 * nv.k.0 * 1000.0) as usize, SeqCst);
        SLIDE_ROOT.store(root, SeqCst);
    }
    SLIDE_UP_AT.store(0, SeqCst);
    SLIDE_STEPS.fetch_add(if dx < 0.0 { -1 } else { 1 }, SeqCst);
    true
}

/// Worker side of a drag: apply pending steps, then release.
pub(crate) unsafe fn slide_tick(now: u32) {
    let root = SLIDE_ROOT.load(SeqCst);
    if root == 0 { return; }
    let due = |at: usize| at != 0 && now.wrapping_sub(at as u32) < 0x8000_0000;
    let down = SLIDE_DOWN_AT.load(SeqCst);
    if down != 0 {                                                   // 1. press on the (now hovered) knob
        if !due(down) { return; }
        if let Some(nv) = &NAV {
            (nv.post.unwrap())(SLIDE_HWND.load(SeqCst), 0x0201, 1, CLICK_AT.load(SeqCst) as isize);
        }
        SLIDE_DOWN_AT.store(0, SeqCst); SLIDE_MOVE_AT.store(now.wrapping_add(50) as usize, SeqCst);
        return;
    }
    if !due(SLIDE_MOVE_AT.load(SeqCst)) { return; }                  // 2. let the press register first
    let n = SLIDE_STEPS.swap(0, SeqCst);
    if n != 0 {
        let cx = (root + 0xd6) as *mut f64;
        cx.write_unaligned(cx.read_unaligned() + n as f64 * SLIDE_PX.load(SeqCst) as f64 / 1000.0);
        return;
    }
    let up = SLIDE_UP_AT.load(SeqCst);
    if up != 0 && now.wrapping_sub(up as u32) < 0x8000_0000 {
        if let Some(nv) = &mut NAV {
            (nv.post.unwrap())(SLIDE_HWND.load(SeqCst), 0x0202, 0, CLICK_AT.load(SeqCst) as isize);
            nv.valid = false;
        }
        SLIDE_ROOT.store(0, SeqCst); SLIDE_UP_AT.store(0, SeqCst); SLIDE_MOVE_AT.store(0, SeqCst);
    }
}

/// Arrow key: move to the nearest shown button in that direction. false = no menu up (key goes to the game).
/// For tests: last arrow step - bit 0 pointer found, bits 8-15 shown buttons under the menu root, bits 16-23 of them
/// inside the 640x480 layout, bit 31 a button was picked.
pub(crate) static NAV_DBG: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_navdbg() -> usize { NAV_DBG.load(SeqCst) }

pub(crate) unsafe fn nav_step(h: usize, dx: f32, dy: f32, repeat: bool) -> bool {
    let nv = match &mut NAV { Some(n) => n, None => return false };
    NAV_DBG.store(0, SeqCst);
    let (_, px, py, root) = match pointer_fresh(nv) { Some(v) => v, None => return false };
    NAV_DBG.store(1, SeqCst);
    if dx != 0.0 && slide(h, dx, repeat, px, py, root) { return true; }
    if SLIDE_ROOT.load(SeqCst) != 0 { return true; }                 // mid-drag: ignore Up/Down
    let nv = match &mut NAV { Some(n) => n, None => return false };
    // unmoved since mouse_start.rs put it on Start game / Ok: start from where it was before (same picks as before)
    let (sx, sy) = if nv.valid { (nv.tx, nv.ty) } else { crate::mouse_start::ms_arrow_from(root).unwrap_or((px, py)) };
    let vt = rl(nv, VT_BUTTON);
    // the layout's size = the logical screen (640x480 stock; e.g. 1280x720 with the widescreen fix)
    let si = u32at(nv.sysi_var);
    let (lw, lh) = if ok(si, 0x30) {
        let w = ((si + 0x19) as *const i32).read_unaligned() as f32;
        let hh = ((si + 0x1d) as *const i32).read_unaligned() as f32;
        if w >= 320.0 && hh >= 240.0 { (w, hh) } else { (640.0, 480.0) }
    } else { (640.0, 480.0) };
    let mut best: Option<(f32, f32, f32, usize)> = None;
    let mut nearest: Option<(f32, f32, f32, usize)> = None;
    // a target (centre bx/by, half size hx/hy; b = the button, 0 = one of options.rs' rows)
    let mut consider = |bx: f32, by: f32, hx: f32, hy: f32, b: usize| {
        if !(bx >= 0.0 && bx <= lw && by >= 0.0 && by <= lh) { return; }    // on screen (layout = logical screen)
        NAV_DBG.fetch_add(1 << 16, SeqCst);
        let (rx, ry) = (bx - sx, by - sy);
        let d = rx * rx + ry * ry;
        if nearest.map_or(true, |n| d < n.0) { nearest = Some((d, bx, by, b)); }
        let along = rx * dx + ry * dy;
        // sideways: distance from the cursor to the button's extent (0 inside it), so left-aligned rows of
        // different widths (level list) count as straight below each other
        let (ax, ay) = (if rx < 0.0 { -rx } else { rx }, if ry < 0.0 { -ry } else { ry });
        let perp = if dx != 0.0 { if ay > hy { ay - hy } else { 0.0 } } else { if ax > hx { ax - hx } else { 0.0 } };
        if along > 2.0 {
            let score = along + 2.0 * perp;
            if best.map_or(true, |c| score < c.0) { best = Some((score, bx, by, b)); }
        }
    };
    let page = op_page_up();                                         // an options page covers the screen: its rows only
    for_objects(nv, &mut |b| {
        if page || u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }
        let (ox, oy, r) = ancestry(nv, b);
        if r != root { return; }
        let (hx, hy) = (f32at(b + 0x20), f32at(b + 0x24));
        if hx <= 0.0 || hy <= 0.0 { return; }
        NAV_DBG.fetch_add(1 << 8, SeqCst);
        consider(f32at(b + 8) + ox + hx, f32at(b + 0xc) + oy + hy, hx, hy, b);
    });
    let mut rows = [(0.0f32, 0.0f32, 0.0f32, 0.0f32); 32];             // the mod's rows on an Options screen
    for i in 0..op_nav_rows(&mut rows) { let (bx, by, hx, hy) = rows[i]; consider(bx, by, hx, hy, 0); }
    let nv = match &mut NAV { Some(n) => n, None => return false };
    // first press with the cursor away from every button: go to the nearest one
    let pick = if !nv.valid && nearest.map_or(false, |n| n.0 > 100.0) { nearest } else { best };
    if let Some((_, bx, by, b)) = pick {
        NAV_DBG.fetch_or(1 << 31, SeqCst);
        put_cursor(nv, root, px, py, bx, by);
        let par = if b != 0 { u32at(b + 0x44) } else { 0 };
        SLIDER_SEL.store(if par != 0 && ok(par, 0x48) && u32at(par) == rl(nv, VT_SLIDER) { par } else { 0 }, SeqCst);
    }
    true
}

/// After the arrow's key-up (a few frames later): nudge the cursor if the pointer landed off target.
pub(crate) unsafe fn nav_settle() {
    let nv = match &mut NAV { Some(n) => n, None => return };
    if !nv.valid { return; }
    if let Some((_, px, py, root)) = pointer(nv) {
        let (ex, ey) = (nv.tx - px, nv.ty - py);
        if ex * ex + ey * ey > 1.0 && ex * ex + ey * ey < 400.0 {
            let (cx, cy) = ((root + 0xd6) as *mut f64, (root + 0xde) as *mut f64);
            cx.write_unaligned(cx.read_unaligned() + ex as f64 * nv.k.0);
            cy.write_unaligned(cy.read_unaligned() + ey as f64 * nv.k.1);
        }
    }
}

/// Enter after the arrows picked a button and the pointer is still on it: click it (button messages at the window
/// centre = no mouse movement). false = let Enter through.
/// Mouse-button lParam: the window centre. The game moves its cursor by the change in mouse-message position, so a
/// click anywhere else would knock the pointer off the button (by ~0.64 x the pixel difference at 1600x900).
pub(crate) unsafe fn click_lparam(nv: &Nav, h: usize, _x: f32, _y: f32) -> isize {
    let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
    (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize
}

pub(crate) unsafe fn nav_click(h: usize) -> bool {
    let nv = match &mut NAV { Some(n) => n, None => return false };
    if !nv.valid { return false; }
    let (_, px, py, _) = match pointer_fresh(nv) { Some(v) => v, None => { nv.valid = false; return false } };
    if (px - nv.tx) * (px - nv.tx) + (py - nv.ty) * (py - nv.ty) > 16.0 { nv.valid = false; return false; }
    let c = click_lparam(nv, h, nv.tx, nv.ty);
    (nv.post.unwrap())(h, 0x0201, 1, c);                         // button down now, up with Enter's key-up
    CLICK_AT.store(c as usize, SeqCst);
    nv.valid = false;
    true
}
pub(crate) static CLICK_AT: AtomicUsize = AtomicUsize::new(0);
