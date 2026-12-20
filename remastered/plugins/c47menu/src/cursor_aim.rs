//! c47menu: cinematic camera mode with a free mouse cursor (owner, playtest 007: "cinematic mode should unlock the mouse
//! cursor: 47 keeps facing, but the player can aim and shoot at anyone on screen"). Option `CinematicCursor` (ini, Options >
//! Mouse & Keyboard), default OFF until the owner has tried it.
//!
//! * In cinematic mode (camera.rs TP_MODE 2) the mouse no longer turns 47 (byte hero+0x900 = 0, as the game's own
//!   ToggleMouseControl) and the OS cursor is shown; its client position comes from the mouse messages (window.rs).
//! * A shot of 47's goes where the cursor points: the bullets are projectiles (HitmanDlc 0xfdd6f50, once per frame: position +=
//!   direction x speed x dt, direction = the projectile's own rotation turned into a vector by 0xfe78770 -> [ebp-0x44]).
//!   A stub after that call (CA_SITE) lets ca_proj replace the direction: on a projectile's first update after a hero
//!   shot (shot.rs SHOT_HERO) the direction becomes muzzle -> the point under the cursor (a scene ray from the camera
//!   through the cursor, the same cast the bullets use: scene vfunc 0x3c0, flags 2 / -1, hit point at +0x2c), and is kept
//!   for the projectile's later updates (small table by projectile pointer). 47's heading is never touched.
//! The cursor ray needs the camera's field of view: the first glFrustum of each frame (right / top / near) and the client size.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static CA_ON: AtomicUsize = AtomicUsize::new(0);                  // ini CinematicCursor
static mut CA_X: i32 = -1;
static mut CA_Y: i32 = -1;
static mut CA_W: i32 = 0;
static mut CA_H: i32 = 0;
static mut CA_FRU: [f32; 3] = [0.0; 3];                                      // right, top, near of the last 3D frustum
static mut CA_FR_NEW: bool = false;
static mut CA_REAL_FRUSTUM: usize = 0;
static mut CA_SEEN: usize = 0;                                               // SHOT_HERO value last looked at
static mut CA_TOK_UNTIL: u32 = 0;                                            // game ms: projectiles may be claimed until
static mut CA_TOK_N: u32 = 0;
static mut CA_TBL: [(usize, [f32; 3]); 16] = [(0, [0.0; 3]); 16];
static mut CA_TBL_N: usize = 0;
static mut CA_SHOWN: i32 = 0;                                                // ShowCursor(TRUE) calls we made
static mut CA_RAY: [u8; 0x100] = [0; 0x100];
static mut CA_FN_SHOW: usize = 0;
static mut CA_FN_RECT: usize = 0;
static mut CA_FN_SETCUR: usize = 0;
static mut CA_FN_LOADCUR: usize = 0;
pub(crate) const CA_SITE: usize = 0x0fdd_6fc1;
const CA_ORIG: [u8; 9] = [0xdd, 0x45, 0xd4, 0xdc, 0x8e, 0xb4, 0x00, 0x00, 0x00];   // fld qword [ebp-0x2c] ; fmul qword [esi+0xb4]

/// Tests: [0..3] the cursor ray's direction, [3..6] its hit point, [6] shots redirected, [7..10] the last redirected direction,
/// [10..13] its start (the muzzle), [13] cursor x, [14] cursor y, [15] active now (1) / frustum seen (2).
#[no_mangle]
pub static mut c47menu_ca: [f32; 16] = [0.0; 16];

/// Tests: the last first-person frustum as applied: [0] right, [1] top, [2] near, [3] the stock right (FirstPersonFov).
#[no_mangle]
pub static mut c47menu_fov: [f32; 4] = [0.0; 4];

/// Tests: set the cursor position (client pixels) and the client size without a window message.
#[no_mangle]
pub extern "system" fn c47menu_ca_cursor(x: i32, y: i32) -> i32 { unsafe { CA_X = x; CA_Y = y; } 1 }

pub(crate) unsafe fn ca_init(on: bool) {
    CA_ON.store(on as usize, SeqCst);
    if !on { return; }
    let u = module(b"user32.dll");
    CA_FN_SHOW = export(u, b"ShowCursor");
    CA_FN_RECT = export(u, b"GetClientRect");
    CA_FN_SETCUR = export(u, b"SetCursor");
    CA_FN_LOADCUR = export(u, b"LoadCursorA");
}

/// Cinematic mode, the option on, no menu / laptop up: the mouse is a cursor.
pub(crate) unsafe fn ca_active() -> bool {
    if CA_ON.load(SeqCst) == 0 { return false; }
    if crate::camera::TP_MODE != 2 || FP_ON.load(SeqCst) == 2 { return false; }
    let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
    !menu && !laptop_up()
}

/// Window hook, every message. Some = taken.
pub(crate) unsafe fn ca_msg(h: usize, msg: u32, lp: isize) -> Option<isize> {
    if CA_ON.load(SeqCst) == 0 { return None; }
    if !(0x0200..=0x020a).contains(&msg) && msg != 0x0020 { return None; }
    if !ca_active() { return None; }
    if msg == 0x0020 && CA_FN_SETCUR != 0 && CA_FN_LOADCUR != 0 {         // WM_SETCURSOR: the arrow, whatever the game wants
        let load: unsafe extern "system" fn(usize, usize) -> usize = core::mem::transmute(CA_FN_LOADCUR);
        let set: unsafe extern "system" fn(usize) -> usize = core::mem::transmute(CA_FN_SETCUR);
        set(load(0, 32512));
        return Some(1);
    }
    if msg != 0x0020 && msg != 0x020a {
        CA_X = (lp & 0xffff) as i16 as i32; CA_Y = ((lp >> 16) & 0xffff) as i16 as i32;
        if CA_FN_RECT != 0 {
            let mut r = [0i32; 4];
            let f: unsafe extern "system" fn(usize, *mut i32) -> i32 = core::mem::transmute(CA_FN_RECT);
            if f(h, r.as_mut_ptr()) != 0 { CA_W = r[2]; CA_H = r[3]; }
        }
    }
    None
}

/// Worker, every tick: the OS cursor is shown while active and hidden again (as many times as we showed it) after.
pub(crate) unsafe fn ca_tick() {
    if CA_ON.load(SeqCst) == 0 || CA_FN_SHOW == 0 { return; }
    let show: unsafe extern "system" fn(i32) -> i32 = core::mem::transmute(CA_FN_SHOW);
    let act = ca_active();
    c47menu_ca[15] = if act { 1.0 } else { 0.0 } + if CA_FRU[2] > 0.0 { 2.0 } else { 0.0 };
    if act && CA_SHOWN == 0 {
        let mut n = 0; while show(1) < 0 && n < 20 { CA_SHOWN += 1; n += 1; }
        CA_SHOWN += 1;
    } else if !act && CA_SHOWN > 0 {
        while CA_SHOWN > 0 { show(0); CA_SHOWN -= 1; }
    }
}

/// Camera set (first_person.rs fp_clamp): a new frame - the next glFrustum is the 3D one.
pub(crate) unsafe fn ca_frame() { CA_FR_NEW = false; }

unsafe extern "system" fn ca_frustum(l: f64, r: f64, b: f64, t: f64, n: f64, f: f64) {
    let real: unsafe extern "system" fn(f64, f64, f64, f64, f64, f64) = core::mem::transmute(CA_REAL_FRUSTUM);
    let first = !CA_FR_NEW && n > 0.0 && r > 0.0 && t > 0.0;
    if first && FP_ON.load(SeqCst) == 2 && crate::first_person::FP_FOV != 100.0
        && crate::fov::FOV_PCT.load(SeqCst) == 100 {                   // FirstPersonFov (off while fov.rs FieldOfView scales the camera)
        let k = (crate::first_person::FP_FOV / 100.0) as f64;
        c47menu_fov = [(r * k) as f32, (t * k) as f32, n as f32, r as f32];
        real(l * k, r * k, b * k, t * k, n, f);
    } else { real(l, r, b, t, n, f); }
    if !CA_FR_NEW && n > 0.0 && r > 0.0 && t > 0.0 { CA_FR_NEW = true; CA_FRU = [r as f32, t as f32, n as f32]; }
}

/// Worker, until it returns true: redirect RenderOpenGL's glFrustum import.
pub(crate) unsafe fn ca_hooks_install(vprot: FnVirtualProtect) -> bool {
    if CA_ON.load(SeqCst) == 0 && crate::first_person::FP_FOV == 100.0 { return true; }
    let rgl = module(b"renderopengl.dll");
    if rgl.is_null() { return false; }
    let slot = crate::overlay::iat_slot(rgl, b"opengl32.dll", b"glFrustum");
    if slot == 0 { return false; }
    let p = slot as *mut usize;
    if p.read() == ca_frustum as usize { return true; }
    CA_REAL_FRUSTUM = p.read();
    let mut old = 0u32;
    if vprot(p as *mut u8, 4, 0x04, &mut old) == 0 { return false; }
    p.write(ca_frustum as usize);
    vprot(p as *mut u8, 4, old, &mut old);
    true
}

/// Camera position and the direction through the cursor (unit); None until a frame, a frustum and a cursor are known.
unsafe fn ca_cursor_ray() -> Option<([f32; 3], [f32; 3])> {
    let v = &*core::ptr::addr_of!(c47menu_fpview);
    let fr = CA_FRU;
    if v[12] == 0.0 || !(fr[2] > 0.0) || CA_W <= 0 || CA_H <= 0 || CA_X < 0 || CA_Y < 0 { return None; }
    let nx = (CA_X as f32 - CA_W as f32 * 0.5) / (CA_W as f32 * 0.5);
    let ny = (CA_H as f32 * 0.5 - CA_Y as f32) / (CA_H as f32 * 0.5);
    let (sx, sy) = (nx * fr[0] / fr[2], ny * fr[1] / fr[2]);
    let mut d = [0.0f32; 3];
    for i in 0..3 { d[i] = v[i] + v[6 + i] * sx + v[3 + i] * sy; }       // forward + right * sx + up * sy
    let l = sqrt_f(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
    if !(l > 0.01) { return None; }
    Some(([v[9], v[10], v[11]], [d[0] / l, d[1] / l, d[2] / l]))
}

/// The world point under the cursor: the scene's ray cast from just past 47 along the cursor ray.
unsafe fn ca_pick(cam: [f32; 3], d: [f32; 3], hero: [f32; 3]) -> [f32; 3] {
    let far = [cam[0] + d[0] * 3000.0, cam[1] + d[1] * 3000.0, cam[2] + d[2] * 3000.0];
    let nv = match &NAV { Some(n) => n, None => return far };
    let _ = nv;
    let si = *((*(crate::first_person::FP_SCENE_IAT as *const usize)) as *const usize);
    if crate::first_person::FP_SCENE_IAT == 0 || si < 0x10000 { return far; }
    let x = *((si + 0x59) as *const usize);
    if x < 0x10000 { return far; }
    let scene = *((x + 0x10a) as *const usize);
    if scene < 0x10000 { return far; }
    let mut s = (hero[0] - cam[0]) * d[0] + (hero[1] - cam[1]) * d[1] + (hero[2] - cam[2]) * d[2] + 60.0;
    if s < 0.0 { s = 0.0; }
    let r = core::ptr::addr_of_mut!(CA_RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(cam[i] + d[i] * s);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(d[i] * 8000.0);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 =
        core::mem::transmute(*((*(scene as *const usize) + 0x3c0) as *const usize));
    if cast(scene, r, 2, -1) & 0xff == 0 { return far; }
    [(r.add(0x2c) as *const f32).read_unaligned(), (r.add(0x30) as *const f32).read_unaligned(), (r.add(0x34) as *const f32).read_unaligned()]
}

/// The stub's call, on the game thread, once per projectile update after its direction was computed: esi = the
/// projectile, [ebp-0x44] = its direction (3 floats).
pub(crate) unsafe extern "C" fn ca_proj(esi: usize, ebp: usize) {
    if CA_ON.load(SeqCst) == 0 { return; }
    let dir = (ebp - 0x44) as *mut f32;
    for i in 0..CA_TBL_N.min(16) {
        if CA_TBL[i].0 == esi {
            // a projectile that is not launched yet is a NEW shot in a recycled object: forget the old entry (it handed the
            // previous shot's direction to the next click, 2 of 4 runs of test_cinematic_cursor)
            if u32at(esi + 0xcc) == 0 { CA_TBL[i].0 = 0; break; }
            for k in 0..3 { *dir.add(k) = CA_TBL[i].1[k]; } return;
        }
    }
    if !ca_active() { return; }
    let now = match crate::lean::lean_ms() { Some(t) => t, None => return };
    let shots = crate::shot::SHOT_HERO.load(SeqCst);
    if shots != CA_SEEN { CA_SEEN = shots; CA_TOK_UNTIL = now.wrapping_add(400); CA_TOK_N = 8; }
    if CA_TOK_N == 0 || (CA_TOK_UNTIL.wrapping_sub(now) as i32) < 0 { return; }
    if u32at(esi + 0xcc) != 0 { return; }                                // already launched: not this shot's
    let h = crate::first_person::FP_HERO;
    if h == 0 || !ok(h, 0x8f4) { return; }
    let hero = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
    let s = [f32at(esi + 8), f32at(esi + 0xc), f32at(esi + 0x10)];
    let dd = [s[0] - hero[0], s[1] - hero[1], s[2] - hero[2]];
    if dd[0] * dd[0] + dd[1] * dd[1] + dd[2] * dd[2] > 250.0 * 250.0 { return; }   // not 47's muzzle
    let (cam, d) = match ca_cursor_ray() { Some(r) => r, None => return };
    let p = ca_pick(cam, d, hero);
    let mut w = [p[0] - s[0], p[1] - s[1], p[2] - s[2]];
    let l = sqrt_f(w[0] * w[0] + w[1] * w[1] + w[2] * w[2]);
    if !(l > 1.0) { return; }
    for k in 0..3 { w[k] /= l; *dir.add(k) = w[k]; }
    CA_TOK_N -= 1;
    CA_TBL[CA_TBL_N % 16] = (esi, w); CA_TBL_N += 1;
    let e = core::ptr::addr_of_mut!(c47menu_ca) as *mut f32;
    for k in 0..3 { *e.add(k) = d[k]; *e.add(3 + k) = p[k]; *e.add(7 + k) = w[k]; *e.add(10 + k) = s[k]; }
    *e.add(6) += 1.0; *e.add(13) = CA_X as f32; *e.add(14) = CA_Y as f32;
}

/// Stub over CA_SITE: pushad ; push ebp ; push esi ; call ca_proj ; add esp,8 ; popad ; the 9 original bytes ; jmp back.
pub(crate) unsafe fn ca_install(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    if CA_ON.load(SeqCst) == 0 { return true; }
    let site = rb(CA_SITE, PREF_BASE, dlc);
    if !same(site as *const u8, &CA_ORIG) { return false; }
    let code = mem as usize;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x60, 0x55, 0x56, 0xb8]); c.u32(ca_proj as usize);            // pushad ; push ebp ; push esi ; mov eax,fn
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x08, 0x61]);                        // call eax ; add esp,8 ; popad
    for i in 0..9 { c.b[c.n] = CA_ORIG[i]; c.n += 1; }
    c.put(&[0xe9]);
    let at = code + c.n; c.u32(0);
    let v = (site + 9) as i32 - (at + 4) as i32; c.b[c.n - 4..c.n].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let mut jmp = [0xe9, 0, 0, 0, 0, 0x90, 0x90, 0x90, 0x90];
    jmp[1..5].copy_from_slice(&((code as i32) - (site as i32 + 5)).to_le_bytes());
    write(site as *mut u8, &jmp, vprot, fic)
}
