//! c47menu: the new-game screen shows each difficulty's rules, and a Permadeath toggle (spec section 8, "Difficulty
//! screen, permadeath"). Also: the mission takes its difficulty from the profile (saves.rs and suspicion.rs had only
//! their ini value "until the difficulty screen sets it").
//!
//! The screen (main menu -> Start game -> New: StateNewGame; `scratch/menu_walk.py`) holds the name box and the
//! slider "SliderDifficulty" (vtable 0xfebbab0; position = vfunc 0x4f4 0xfd4c430: [+0x113] / [+0x10f] + [+0x103],
//! rounded; 0 Easy, 1 Normal, 2 Hard - shown as "Professional" by the game's own locale). While that slider is shown
//! a panel over the right half lists the picked difficulty's rules (what this mod really does: saves, suspicion,
//! meter, respawns) and the Permadeath line. Permadeath (one life for the whole campaign, any difficulty; its effect
//! comes later) is toggled by Tab, LB / RB (the actions PagePrev / PageNext: keyboard Page Up / Down too) or a click
//! on its line, and kept in c47campaign.ini next to c47menu.ini ([NewGame] Permadeath=0/1).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, AtomicIsize, Ordering::SeqCst};

const VT_SLIDER: usize = 0x0feb_bab0;
pub(crate) static NG_SLIDER: AtomicUsize = AtomicUsize::new(0);     // the shown difficulty slider (0 = screen not up)
static NG_ON: AtomicUsize = AtomicUsize::new(0);
static NG_PERMA: AtomicUsize = AtomicUsize::new(0);
static NG_FRAMES: AtomicUsize = AtomicUsize::new(0);                // tests: frames the panel was drawn
static NG_TOGGLES: AtomicUsize = AtomicUsize::new(0);
static NG_NEXT: AtomicUsize = AtomicUsize::new(0);
static mut NG_FILE: [u8; 300] = [0; 300];                           // c47campaign.ini
static mut NG_WRITE: usize = 0;                                     // WritePrivateProfileStringA
static mut NG_RECT: [f32; 4] = [0.0; 4];                            // the Permadeath line, client coords (x0 y0 x1 y1, y down)
// GL calls the overlay's Gl does not have
type FnRectf = unsafe extern "system" fn(f32, f32, f32, f32);
type FnBlend = unsafe extern "system" fn(u32, u32);
static mut NG_GLRECT: usize = 0;
static mut NG_GLBLEND: usize = 0;
static mut NG_GLENABLE: usize = 0;
static mut NG_CTX: usize = 0;
static mut NG_FH: i32 = 0;
static mut NG_FONT: usize = 0;
static mut NG_LISTS: u32 = 0;

/// ini NewGameRules=1; the campaign file next to c47menu.ini.
pub(crate) unsafe fn ng_init(on: bool, gpi: FnGetPrivateProfileIntA) {
    if !on { return; }
    let ini = &*core::ptr::addr_of!(INI);
    let n = ini.iter().position(|&c| c == 0).unwrap_or(0);
    let cut = ini[..n].iter().rposition(|&c| c == b'\\' || c == b'/').map(|i| i + 1).unwrap_or(0);
    let name = b"c47campaign.ini\0";
    if cut + name.len() > 300 { return; }
    let f = &mut *core::ptr::addr_of_mut!(NG_FILE);
    f[..cut].copy_from_slice(&ini[..cut]); f[cut..cut + name.len()].copy_from_slice(name);
    NG_WRITE = export(module(b"kernel32.dll"), b"WritePrivateProfileStringA");
    NG_PERMA.store((gpi(b"NewGame\0".as_ptr(), b"Permadeath\0".as_ptr(), 0, f.as_ptr()) != 0) as usize, SeqCst);
    NG_ON.store(1, SeqCst);
}

/// Worker (~10x a second): is the difficulty slider shown?
pub(crate) unsafe fn ng_tick(now: u32) {
    if NG_ON.load(SeqCst) == 0 { return; }
    if now.wrapping_sub(NG_NEXT.load(SeqCst) as u32) >= 0x8000_0000 { return; }
    NG_NEXT.store(now.wrapping_add(100) as usize, SeqCst);
    let nv = match &NAV { Some(n) => n, None => return };
    let cur = NG_SLIDER.load(SeqCst);
    let vt = rl(nv, VT_SLIDER);
    if cur != 0 && ok(cur, 0x120) && u32at(cur) == vt && u32at(cur + 0x3c) & SHOWN != 0 { return; }
    // a3-frame: no menu pointer up (a mission) = no new-game screen: no full table scan 10x a second (op_tick does the same)
    if pointer(nv).is_none() { NG_SLIDER.store(0, SeqCst); return; }
    let mut hit = 0;
    let want = b"SliderDifficulty";
    for_objects(nv, &mut |p| {
        if hit != 0 || u32at(p) != vt || u32at(p + 0x3c) & SHOWN == 0 { return; }
        let nm = u32at(p + 0x34);
        if ok(nm, want.len() + 1) && core::slice::from_raw_parts(nm as *const u8, want.len()) == want
            && *((nm + want.len()) as *const u8) == 0 { hit = p; }
    });
    NG_SLIDER.store(hit, SeqCst);
}

pub(crate) fn ng_up() -> bool { NG_SLIDER.load(SeqCst) != 0 }

/// The slider's position (0 Easy, 1 Normal, 2 Professional).
pub(crate) unsafe fn ng_difficulty() -> Option<usize> {
    let s = NG_SLIDER.load(SeqCst);
    if s == 0 || !ok(s, 0x120) { return None; }
    let (lo, scale, v) = (((s + 0x103) as *const i32).read_unaligned(), ((s + 0x10f) as *const f32).read_unaligned(),
                          ((s + 0x113) as *const f32).read_unaligned());
    if !(scale > 0.0) { return None; }
    let p = v / scale + lo as f32 + 0.5;
    Some(if p < 1.0 { 0 } else if p < 2.0 { 1 } else { 2 })
}

unsafe fn ng_toggle() {
    let v = NG_PERMA.load(SeqCst) ^ 1;
    NG_PERMA.store(v, SeqCst); NG_TOGGLES.fetch_add(1, SeqCst);
    if NG_WRITE != 0 {
        let w: unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32 = core::mem::transmute(NG_WRITE);
        w(b"NewGame\0".as_ptr(), b"Permadeath\0".as_ptr(), if v != 0 { b"1\0".as_ptr() } else { b"0\0".as_ptr() },
          core::ptr::addr_of!(NG_FILE) as *const u8);
    }
}

/// input.rs do_action: PageNext / PagePrev on this screen = the Permadeath toggle.
pub(crate) unsafe fn ng_action(a: Action, repeat: bool) -> bool {
    if !ng_up() || repeat { return false; }
    if matches!(a, Action::PageNext | Action::PagePrev) { ng_toggle(); return true; }
    false
}

/// Window hook: Tab = PageNext here (the name box ignores Tab); a click on the Permadeath line toggles it.
pub(crate) unsafe fn ng_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if !ng_up() { return None; }
    if msg == 0x0100 && wp == 0x09 { if lp & (1 << 30) == 0 { do_action(h, Action::PageNext, false); } return Some(0); }
    if msg == 0x0101 && wp == 0x09 { return Some(0); }
    if msg == 0x0201 || msg == 0x0202 {
        let (x, y) = ((lp & 0xffff) as i16 as f32, ((lp >> 16) & 0xffff) as i16 as f32);
        let r = &*core::ptr::addr_of!(NG_RECT);
        if x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3] {
            if msg == 0x0201 { ng_toggle(); }
            return Some(0);
        }
    }
    None
}

unsafe fn font(g: &Gl, hdc: usize, fh: i32) -> bool {
    let ctx = (g.get_ctx)();
    if ctx == 0 { return false; }
    if ctx == NG_CTX && fh == NG_FH && NG_LISTS != 0 { return true; }
    if NG_LISTS != 0 && ctx == NG_CTX { (g.delete_lists)(NG_LISTS, 96); }
    if NG_FONT != 0 { (g.delete_obj)(NG_FONT); }
    NG_FONT = (g.create_font)(-fh, 0, 0, 0, 600, 0, 0, 0, 0, 0, 0, 4, 0, b"Arial\0".as_ptr());
    NG_LISTS = (g.gen_lists)(96);
    NG_CTX = ctx; NG_FH = fh;
    if NG_FONT == 0 || NG_LISTS == 0 { NG_LISTS = 0; return false; }
    (g.push_cattrib)(1);
    for (p, v) in [(0x0cf5u32, 4i32), (0x0cf2, 0), (0x0cf3, 0), (0x0cf4, 0), (0x0cf1, 0), (0x0cf0, 0)] { (g.pixel_store)(p, v); }
    let old = (g.select)(hdc, NG_FONT);
    let made = (g.use_font)(hdc, 32, 96, NG_LISTS);
    (g.select)(hdc, old);
    (g.pop_cattrib)();
    if made == 0 { (g.delete_lists)(NG_LISTS, 96); NG_LISTS = 0; return false; }
    true
}

unsafe fn line(g: &Gl, x: f32, y: f32, t: &[u8], c: (f32, f32, f32)) {
    let n = t.iter().position(|&b| b == 0).unwrap_or(t.len());
    if n == 0 { return; }
    (g.color)(0.0, 0.0, 0.0, 1.0); (g.raster)(x + 1.0, y - 1.0); (g.call_lists)(n as i32, 0x1401, t.as_ptr());
    (g.color)(c.0, c.1, c.2, 1.0); (g.raster)(x, y); (g.call_lists)(n as i32, 0x1401, t.as_ptr());
}

/// overlay.rs SwapBuffers hook: the rules panel while the new-game screen is up.
pub(crate) unsafe fn ng_draw(g: &Gl, hdc: usize) {
    let d = match ng_difficulty() { Some(d) => d, None => return };
    if NG_GLRECT == 0 {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return; }
        NG_GLRECT = export(gl, b"glRectf"); NG_GLBLEND = export(gl, b"glBlendFunc"); NG_GLENABLE = export(gl, b"glEnable");
        if NG_GLRECT == 0 || NG_GLBLEND == 0 || NG_GLENABLE == 0 { NG_GLRECT = 0; return; }
    }
    let rect: FnRectf = core::mem::transmute(NG_GLRECT);
    let blend: FnBlend = core::mem::transmute(NG_GLBLEND);
    let enable: FnGl1 = core::mem::transmute(NG_GLENABLE);
    let mut rc = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut rc) == 0 || rc[2] < 64 || rc[3] < 48 { return; }
    let (cw, ch) = (rc[2], rc[3]);
    let fh = (ch / 34).max(11);
    if !font(g, hdc, fh) { return; }
    let (wf, hf) = (cw as f32, ch as f32);
    let lh = fh as f32 * 1.45;
    // right half, between the logo and the Cancel / Ok buttons (GL: y up)
    let (l, r, b, t) = (wf * 0.50, wf * 0.97, hf * 0.17, hf * 0.72);
    (g.push_attrib)(0x000f_ffff);
    (g.push_cattrib)(1);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, wf as f64, 0.0, hf as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, cw, ch);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2); blend(0x0302, 0x0303);
    (g.color)(0.04, 0.04, 0.05, 0.80); rect(l, b, r, t);
    (g.color)(0.55, 0.08, 0.08, 1.0); rect(l, t - 3.0, r, t);
    (g.list_base)(NG_LISTS - 32);
    let white = (0.94, 0.94, 0.90); let grey = (0.68, 0.68, 0.66); let red = (0.95, 0.40, 0.35);
    let x = l + lh * 0.5;
    let mut y = t - lh * 1.1;
    let rows: [&[u8]; 5] = match d {
        0 => [b"EASY\0", b"Saves: unlimited, plus autosaves\0", b"Guards notice you slowly (x0.6)\0",
              b"Suspicion meter: shown\0", b"Respawns: unlimited (soon)\0"],
        1 => [b"NORMAL\0", b"Saves: 5 per mission\0", b"Guards notice you at the usual pace\0",
              b"Suspicion meter: shown\0", b"Respawns: 5 per mission (soon)\0"],
        _ => [b"PROFESSIONAL\0", b"Saves: none\0", b"Guards notice you fast (x1.4)\0",
              b"Suspicion meter: hidden\0", b"Respawns: none (death ends it)\0"],
    };
    for (i, s) in rows.iter().enumerate() { line(g, x, y, s, if i == 0 { white } else { grey }); y -= lh; }
    // spec 2026-12-01: the difficulty can change mid-campaign; campaign trophies go by the lowest one played
    line(g, x, y, b"Can be changed mid-campaign;\0", grey); y -= lh;
    line(g, x, y, b"trophies follow the lowest one\0", grey); y -= lh;
    y -= lh * 0.4;
    let pd = NG_PERMA.load(SeqCst) != 0;
    // the Permadeath line: a box + label; its rect in client coords (y down) for the click
    let bx = fh as f32 * 0.9;
    (g.color)(0.85, 0.85, 0.82, 1.0); rect(x, y - 2.0, x + bx, y - 2.0 + bx);
    (g.color)(0.04, 0.04, 0.05, 1.0); rect(x + 2.0, y, x + bx - 2.0, y - 4.0 + bx);
    if pd { (g.color)(0.85, 0.15, 0.12, 1.0); rect(x + 4.0, y + 2.0, x + bx - 4.0, y - 6.0 + bx); }
    line(g, x + bx + fh as f32 * 0.5, y, if pd { b"Permadeath: ON\0" } else { b"Permadeath: off\0" },
         if pd { red } else { white });
    *core::ptr::addr_of_mut!(NG_RECT) = [x - 4.0, hf - (y + lh * 0.8), r - 4.0, hf - (y - lh * 0.4)];
    y -= lh;
    line(g, x, y, b"One life for the whole campaign\0", grey); y -= lh;
    line(g, x, y, b"Tab, LB / RB or click: switch\0", grey); y -= lh;
    line(g, x, y, b"(takes effect in a later version)\0", grey);
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)();
    (g.pop_attrib)();
    NG_FRAMES.fetch_add(1, SeqCst);
}

/// Test export: screen up | difficulty shown << 1 (2 bits) | permadeath << 4 | toggles << 8 | panel frames << 16.
#[no_mangle]
pub extern "system" fn c47menu_newgame() -> usize {
    unsafe {
        (ng_up() as usize) | ng_difficulty().unwrap_or(0) << 1 | NG_PERMA.load(SeqCst) << 4 | (NG_TOGGLES.load(SeqCst) & 0xff) << 8
            | (NG_FRAMES.load(SeqCst) & 0xffff) << 16
    }
}
