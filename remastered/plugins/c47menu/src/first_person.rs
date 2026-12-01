//! c47menu: FirstPerson camera (V) (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- FirstPerson: V toggles a first-person camera
// The gameplay camera (MouseConCam update, HitmanDlc 0xfce714f / 0xfce7158) sets its follow distance [esi+0x55] to
// 150.0 (or 100.0); the camera eases to it and sits that far behind its target at 47's eye height. 0.0 = the camera
// stays at the target: a first-person view (no head in the way, the game's own aiming). Toggled by rewriting the
// two immediates; only while no menu pointer is shown (in a mission).
// NOT 0.0 exactly (playtest 004, "first person completely broken"): the camera eases its current distance (+0x51)
// towards that target by x 0.909 per camera FRAME (0xfce7172, constant 0x0feb17f8; it only stops at the target when
// it falls below it, which a target of 0 never allows), so with 0 the distance shrinks forever until the camera's
// look direction degenerates: the view froze at yaw +90 deg (and pitch 0) while 47 turned and walked his own way.
// Counted in camera frames, so at the owner's 165 fps it was frozen ~2 s after pressing V; in the tests' 30 fps
// lockstep it still turned after 12 s and was frozen ~45 s in (tests/test_free_look.py --fp0); the old tests looked
// within 2 s. Measured in the owner's setup (tools/scratch/cam_real_mouse.py: his inis, plugins, Hitman.cfg / .sav,
// h1w at 1920x1080, real-time frames, a 1000 Hz mouse moving an emulated cursor): 47 -39.7 deg, view 0.0; with a
// 0.5 cm target the view follows 47 exactly.
// FP_FOLLOW cm behind the eye point, added back to FirstPersonForward, so the eye stays where it was.
pub(crate) const FP_FOLLOW: f32 = 4.0;
pub(crate) const FP_SITES: [(usize, [u8; 4]); 2] = [(0x0fce_7152, [0x00, 0x00, 0x16, 0x43]), (0x0fce_715b, [0x00, 0x00, 0xc8, 0x42])];
pub(crate) static FP_READY: AtomicUsize = AtomicUsize::new(0);           // 1 = sites checked
pub(crate) static NAV_LOOKUP_ONLY: AtomicUsize = AtomicUsize::new(0);    // NAV set up for the pointer check only (MenuKeys off)
pub(crate) static FP_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut FP_DLC: usize = 0;
pub(crate) static mut FP_VPROT: Option<FnVirtualProtect> = None;

// Lower the first-person camera a little so the gun shows when 47 raises it: a hook just before the camera's
// set call (0xfce7ea1: mov ecx,[esi+8] ; mov edx,[ecx] ; lea eax,[ebp-0x68]) subtracts DROP from the position's y
// ([ebp-0x64]) while first person is on.
pub(crate) const FP_HOOK: usize = 0x0fce_7ea1;
pub(crate) const FP_HOOK_ORIG: [u8; 8] = [0x8b, 0x4e, 0x08, 0x8b, 0x11, 0x8d, 0x45, 0x98];
pub(crate) static mut FP_DATA: *mut u32 = core::ptr::null_mut();        // [0] first person on, [1] drop (f32, cm)
pub(crate) static mut FP_FORWARD: f32 = 0.0;                             // cm in front of the target (ini FirstPersonForward)

/// Hook data d: [0] on, [1] drop (f32), [2] forward (f32, view row 0), [3] side (f32, view row 2 = right);
/// d+0x800 cos(pitch), d+0x804 sin(pitch) (first-person up/down look, kept current by the worker).
pub(crate) const PITCH_AT: usize = 0x800;
// Walls: our offsets move the camera after the game's own wall check (it only guards the follow distance), so with
// 47 pressed against a wall the first-person camera (30 cm ahead) could end up behind it - you'd see the void
// outside the level (found in C1_4). fp_clamp runs at the end of the hook: it casts the game's own camera ray
// (scene vfunc 0x3c0(ray, 5, -1), as the camera update at 0xfce7dcc does: ray +0 origin, +0xc delta, +0x38 double
// 1.0, +0x44 byte 1, +0x45 dword 0; hit -> al, hit point at +0x2c) from the position before our offsets to the
// offset one plus a margin, and on a hit pulls the camera back to the margin in front of it.
pub(crate) static mut FP_P0: [f32; 3] = [0.0; 3];
pub(crate) static mut FP_RAY: [u8; 0x100] = [0; 0x100];
pub(crate) static mut FP_SCENE_IAT: usize = 0;
pub(crate) static mut FP_DBG: [f32; 8] = [0.0; 8];                             // tests: last offset length, hit distance, p0, cam
#[no_mangle]
pub extern "system" fn c47menu_fpdbg(i: u32) -> u32 { unsafe { FP_DBG[(i & 7) as usize].to_bits() } }                                // g_pSysInterface import slot (relocated)
pub(crate) static mut FP_MASK: i32 = 5;                                       // ray mask (ini FirstPersonWallMask)
pub(crate) const FP_MARGIN: f32 = 15.0;                                       // cm kept in front of the wall ray hit: facades can sit ~10 cm in front of the collision surface the ray finds (C1_4)

pub(crate) fn sqrt_f(x: f32) -> f32 {                                         // no_std: bit guess + Newton
    if x <= 0.0 { return 0.0; }
    let mut y = f32::from_bits((x.to_bits() >> 1) + 0x1fbd_1df5);
    for _ in 0..4 { y = 0.5 * (y + x / y); }
    y
}

/// Tests read this exported block straight from memory (no remote call): the view the camera set call gets in the
/// non-stock views, after our changes - [0..9] 3x3 matrix (row 0 forward, row 1 up, row 2 right), [9..12] position,
/// [12] frame counter.
#[no_mangle]
pub static mut c47menu_fpview: [f32; 16] = [0.0; 16];

pub(crate) unsafe extern "C" fn fp_clamp(ebp: usize) {
    fp_clamp_ray(ebp);
    let v = core::ptr::addr_of_mut!(c47menu_fpview) as *mut f32;
    let m = (ebp - 0x104) as *const f32; let pos = (ebp - 0x68) as *const f32;
    for i in 0..9 { *v.add(i) = *m.add(i); }
    for i in 0..3 { *v.add(9 + i) = *pos.add(i); }
    *v.add(12) += 1.0;
    if FP_ON.load(SeqCst) == 2 || KEEP_MOUSE { fp_mouse_on(); }
}

// First person: the mouse always looks. 47's input handler turns him by mouse only while byte hero+0x900 is set
// (HitmanDlc 0xfdf102f); the ToggleMouseControl key flips it (0xfdf0f8e; F1 in the playtest Hitman.cfg) and the
// level start restores it from the campaign value "lMouseCon" (0xfd069b2 -> player vfunc 0x940), so one stray press
// keeps the mouse dead through later missions - with it off nothing turns in any view, which reads as "can't look
// left / right" in first person. No script reaches it (only that level-start caller), so first person keeps it on
// every frame. The hero pointer is cached (object table scan) and re-found at most every 64 frames when the cached
// one no longer has the player vtable (new level). Leaving first person leaves it on.
pub(crate) static mut FP_HERO: usize = 0;
pub(crate) static mut FP_HERO_WAIT: u32 = 0;
pub(crate) unsafe fn fp_mouse_on() {
    let nv = match &NAV { Some(n) => n, None => return };
    let vt = rl(nv, VT_PLAYER);
    if FP_HERO == 0 || !ok(FP_HERO, 0x904) || u32at(FP_HERO) != vt {
        if FP_HERO_WAIT > 0 { FP_HERO_WAIT -= 1; return; }
        FP_HERO = hero(nv); FP_HERO_WAIT = 64;
        if FP_HERO == 0 { return; }
    }
    let p = (FP_HERO + 0x900) as *mut u8;
    if *p == 0 { *p = 1; }
}

// First person: the stock follow camera tilts its view with its own height / elevation (vertical mouse with a
// weapon drawn, `FIXES` "First-person mode": +-45 cm), which at the tiny first-person distance (FP_FOLLOW) is a big
// angle - measured in the owner's setup: +330 counts down = -45 deg instead of our pitch's -26 (and -31 deg at rest
// after the first move). So the view is levelled before our pitch is applied: forward and right projected onto the
// ground plane, up = world up. Up / down is then only FirstPersonPitch's (PitchSpeed, PitchMax).
pub(crate) static mut FP_LEVELS: u32 = 0;                                // tests: views levelled
pub(crate) unsafe extern "C" fn fp_level(ebp: usize) {
    if FP_ON.load(SeqCst) != 2 { return; }
    let m = (ebp - 0x104) as *mut f32;
    let (fx, fz, rx, rz) = (*m, *m.add(2), *m.add(6), *m.add(8));
    let lf = sqrt_f(fx * fx + fz * fz); let lr = sqrt_f(rx * rx + rz * rz);
    if !(lf > 0.05) || !(lr > 0.05) { return; }                              // looking straight up / down: leave it
    *m = fx / lf; *m.add(1) = 0.0; *m.add(2) = fz / lf;
    *m.add(3) = 0.0; *m.add(4) = 1.0; *m.add(5) = 0.0;
    *m.add(6) = rx / lr; *m.add(7) = 0.0; *m.add(8) = rz / lr;
    FP_LEVELS = FP_LEVELS.wrapping_add(1);
}

pub(crate) unsafe fn fp_clamp_ray(ebp: usize) {
    if FP_SCENE_IAT == 0 { return; }
    let pos = (ebp - 0x68) as *mut f32;
    let p0 = FP_P0;
    let d = [*pos - p0[0], *pos.add(1) - p0[1], *pos.add(2) - p0[2]];
    let len = sqrt_f(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
    if !(len > 0.5) { return; }
    let dir = [d[0] / len, d[1] / len, d[2] / len];
    let si = *((*(FP_SCENE_IAT as *const usize)) as *const usize);
    if si < 0x10000 { return; }
    let x = *((si + 0x59) as *const usize);
    if x < 0x10000 { return; }
    let scene = *((x + 0x10a) as *const usize);
    if scene < 0x10000 { return; }
    let r = core::ptr::addr_of_mut!(FP_RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    let reach = len + FP_MARGIN;
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(p0[i]);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(dir[i] * reach);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 =
        core::mem::transmute(*((*(scene as *const usize) + 0x3c0) as *const usize));
    FP_DBG[0] = len; FP_DBG[1] = -1.0; for i in 0..3 { FP_DBG[2 + i] = p0[i]; FP_DBG[5 + i] = *pos.add(i); }
    if cast(scene, r, FP_MASK, -1) & 0xff == 0 { return; }
    let h = [(r.add(0x2c) as *const f32).read_unaligned(), (r.add(0x30) as *const f32).read_unaligned(),
             (r.add(0x34) as *const f32).read_unaligned()];
    let hd = sqrt_f((h[0] - p0[0]) * (h[0] - p0[0]) + (h[1] - p0[1]) * (h[1] - p0[1]) + (h[2] - p0[2]) * (h[2] - p0[2]));
    FP_DBG[1] = hd;
    let keep = hd - FP_MARGIN;
    if keep >= len { return; }
    let k = if keep > 0.0 { keep } else { 0.0 };
    for i in 0..3 { *pos.add(i) = p0[i] + dir[i] * k; }
}

pub(crate) unsafe fn fp_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    FP_SCENE_IAT = rb(SYS_IAT, PREF_BASE, dlc);
    let d = mem as usize; let code = d + 16;
    for i in 0..4 { *((d + 4 * i) as *mut u32) = 0; }
    *((d + PITCH_AT) as *mut f32) = 1.0; *((d + PITCH_AT + 4) as *mut f32) = 0.0;
    let site = rb(FP_HOOK, PREF_BASE, dlc);
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x83, 0x3d]); c.u32(d); c.put(&[0x00]);                  // cmp dword [on],0
    c.put(&[0x0f, 0x84]); let j = c.n; c.u32(0);                     // je orig (near)
    // first person: level the stock view first (pushad ; push ebp ; call fp_level ; add esp,4 ; popad)
    c.put(&[0x60, 0x55, 0xb8]); c.u32(fp_level as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);
    // remember the camera position before our offsets (fp_clamp casts a ray from it)
    let p0 = core::ptr::addr_of_mut!(FP_P0) as usize;
    for i in 0..3usize {
        c.put(&[0x8b, 0x45, (0x98 + 4 * i) as u8]);                   // mov eax,[ebp-0x68+4i]
        c.put(&[0xa3]); c.u32(p0 + 4 * i);                            // mov [p0+4i],eax
    }
    // pos[i] += fwd * view[0][i] + side * view[2][i]   (view = 3x3 at [ebp-0x104], row-major)
    for i in 0..3usize {
        let (r0, r2) = ((-0x104i32 + 4 * i as i32) as u32, (-0x104i32 + 4 * (6 + i) as i32) as u32);
        c.put(&[0xd9, 0x85]); c.u32(r0 as usize);                     // fld dword [ebp+row0]
        c.put(&[0xd8, 0x0d]); c.u32(d + 8);                           // fmul dword [fwd]
        c.put(&[0xd9, 0x85]); c.u32(r2 as usize);                     // fld dword [ebp+row2]
        c.put(&[0xd8, 0x0d]); c.u32(d + 12);                          // fmul dword [side]
        c.put(&[0xde, 0xc1]);                                         // faddp st(1)
        c.put(&[0xd8, 0x45, (0x98 + 4 * i) as u8]);                   // fadd dword [ebp-0x68+4i]
        c.put(&[0xd9, 0x5d, (0x98 + 4 * i) as u8]);                   // fstp dword [ebp-0x68+4i]
    }
    c.put(&[0xd9, 0x45, 0x9c, 0xd8, 0x25]); c.u32(d + 4);            // fld [ebp-0x64] ; fsub [drop]
    c.put(&[0xd9, 0x5d, 0x9c]);                                      // fstp [ebp-0x64]
    // Pitch AFTER the eye offsets (playtest 005: "looking far down the view jumps into 47's chest, the pistol much
    // too close to the face"): with the pitch first, the 30 cm forward offset swung down with the view - at -50 deg
    // the eye sank 26 cm, from 140 to 114 cm above his feet (chest height, where his arms hold the gun) and 7 cm
    // back (tools/scratch/mv_fp_pitch.py). Now the offsets use the levelled view, so the eye stays put and only turns.
    // pitch angle from the live vertical mouse, every frame on the game thread:
    //   a = clamp(-(mouse_y - base) * k_rad, -max, +max) ; cos/sin via fsincos   (identity unless enabled)
    let (cs, sn) = (d + PITCH_AT, d + PITCH_AT + 4);
    let (en, base, kr, mx, nmx) = (d + PITCH_AT + 8, d + PITCH_AT + 12, d + PITCH_AT + 16, d + PITCH_AT + 20, d + PITCH_AT + 24);
    c.put(&[0x83, 0x3d]); c.u32(en); c.put(&[0x00]);                 // cmp dword [enabled],0
    c.put(&[0x74, 0x00]); let jp = c.n;                              // je skip angle (keeps cos 1 / sin 0)
    c.put(&[0xa1]); c.u32(rb(SYS_IAT, PREF_BASE, dlc));                 // mov eax,[g_pSysInterface import]
    c.put(&[0x8b, 0x00]);                                            // mov eax,[eax]
    c.put(&[0xd9, 0x80, 0x99, 0x0a, 0x00, 0x00]);                    // fld dword [eax+0xa99]  (mouse y)
    c.put(&[0xd8, 0x25]); c.u32(base);                               // fsub dword [base]
    c.put(&[0xd8, 0x0d]); c.u32(kr);                                 // fmul dword [-k rad]
    c.put(&[0xd9, 0x05]); c.u32(mx);                                 // fld [max]
    c.put(&[0xdb, 0xf1, 0xdb, 0xc1, 0xdd, 0xd9]);                    // fcomi ; fcmovnb ; fstp st1  -> min
    c.put(&[0xd9, 0x05]); c.u32(nmx);                                // fld [-max]
    c.put(&[0xdb, 0xf1, 0xda, 0xc1, 0xdd, 0xd9]);                    // fcomi ; fcmovb ; fstp st1   -> max
    c.put(&[0xd9, 0xfb]);                                            // fsincos (st0 cos, st1 sin)
    c.put(&[0xd9, 0x1d]); c.u32(cs); c.put(&[0xd9, 0x1d]); c.u32(sn);  // fstp [cos] ; fstp [sin]
    c.b[jp - 1] = (c.n - jp) as u8;
    // pitch: forward' = f*c + u*s ; up' = u*c - f*s   (rows 0 / 1 of the view matrix)
    for i in 0..3usize {
        let (f, u) = ((-0x104i32 + 4 * i as i32) as u32 as usize, (-0x104i32 + 4 * (3 + i) as i32) as u32 as usize);
        c.put(&[0xd9, 0x85]); c.u32(f); c.put(&[0xd8, 0x0d]); c.u32(cs);   // f*c
        c.put(&[0xd9, 0x85]); c.u32(u); c.put(&[0xd8, 0x0d]); c.u32(sn);   // u*s
        c.put(&[0xde, 0xc1]);                                               // faddp  -> f'
        c.put(&[0xd9, 0x85]); c.u32(u); c.put(&[0xd8, 0x0d]); c.u32(cs);   // u*c
        c.put(&[0xd9, 0x85]); c.u32(f); c.put(&[0xd8, 0x0d]); c.u32(sn);   // f*s
        c.put(&[0xde, 0xe9]);                                               // fsubp  -> u' = u*c - f*s
        c.put(&[0xd9, 0x9d]); c.u32(u);                                     // fstp [u]
        c.put(&[0xd9, 0x9d]); c.u32(f);                                     // fstp [f]
    }
    // keep the offset camera out of walls: pushad ; push ebp ; call fp_clamp ; add esp,4 ; popad
    c.put(&[0x60, 0x55, 0xb8]); c.u32(fp_clamp as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);
    let rel = (c.n - (j + 4)) as i32; c.b[j..j + 4].copy_from_slice(&rel.to_le_bytes());
    c.put(&FP_HOOK_ORIG); c.put(&[0xe9]);
    let at = code + c.n; c.u32(0);
    let v = (site + 8) as i32 - (at + 4) as i32; c.b[c.n - 4..c.n].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(16 + i) = c.b[i]; }
    let mut jmp = [0xe9, 0, 0, 0, 0, 0x90, 0x90, 0x90];
    jmp[1..5].copy_from_slice(&((code as i32) - (site as i32 + 5)).to_le_bytes());
    FP_DATA = mem as *mut u32;
    write(site as *mut u8, &jmp, vprot, fic)
}

// First-person up/down look: the worker turns the accumulated vertical mouse (sysinterface +0xa99, raw counts)
// into a pitch (degrees per count PITCH_K, clamped to +-PITCH_MAX; the baseline follows at the limits so
// reversing reacts at once) and stores cos/sin for the hook. Identity outside first person.
pub(crate) static mut PITCH_ON: bool = true;
pub(crate) static mut PITCH_K: f32 = 0.08;
pub(crate) static mut PITCH_MAX: f32 = 75.0;
pub(crate) static mut PITCH_BASE: f32 = 0.0;
pub(crate) static mut PITCH_INIT: bool = false;

pub(crate) fn sin_cos(x: f32) -> (f32, f32) {                       // |x| <= ~1 rad: series is plenty
    let x2 = x * x;
    (x * (1.0 - x2 / 6.0 * (1.0 - x2 / 20.0 * (1.0 - x2 / 42.0))),
     1.0 - x2 / 2.0 * (1.0 - x2 / 12.0 * (1.0 - x2 / 30.0)))
}

/// Keeps the hook's pitch inputs: enabled flag, baseline (follows the mouse past the limits), -k in radians,
/// +-max in radians. The angle itself is computed by the hook every frame from the live mouse value.
pub(crate) unsafe fn pitch_tick() {
    if FP_DATA.is_null() { return; }
    let p = (FP_DATA as usize + PITCH_AT) as *mut f32;
    let en = p.add(2) as *mut u32;
    let nv = match &NAV { Some(n) => n, None => return };
    if !PITCH_ON || FP_ON.load(SeqCst) != 2 { *en = 0; *p = 1.0; *p.add(1) = 0.0; PITCH_INIT = false; return; }
    let si = u32at(nv.sysi_var);
    if !ok(si, 0xaa0) { return; }
    let my = f32at(si + 0xa99);
    if !PITCH_INIT { PITCH_BASE = my; PITCH_INIT = true; }
    let deg = -(my - PITCH_BASE) * PITCH_K;
    if deg > PITCH_MAX { PITCH_BASE = my + PITCH_MAX / PITCH_K; }
    if deg < -PITCH_MAX { PITCH_BASE = my - PITCH_MAX / PITCH_K; }
    let rad = 0.017_453_292f32;
    *p.add(3) = PITCH_BASE; *p.add(4) = -PITCH_K * rad; *p.add(5) = PITCH_MAX * rad; *p.add(6) = -PITCH_MAX * rad;
    *en = 1;
}

/// Camera views: 0 = stock, 1 = over the shoulder, 2 = first person.
/// (follow distance, forward, side, drop) per view; set from the ini at start.
pub(crate) static mut VIEWS: [(f32, f32, f32, f32); 3] = [(150.0, 0.0, 0.0, 0.0), (80.0, 0.0, 35.0, 0.0), (FP_FOLLOW, 30.0 + FP_FOLLOW, 0.0, 40.0)];
pub(crate) static mut SHOULDER: bool = true;

pub(crate) unsafe fn fp_set(view: usize) {
    let (dist, fwd, side, drop) = VIEWS[view];
    if !FP_DATA.is_null() {
        *FP_DATA.add(1) = drop.to_bits(); *FP_DATA.add(2) = fwd.to_bits(); *FP_DATA.add(3) = side.to_bits();
        *FP_DATA = (view != 0 || KEEP_MOUSE) as u32;     // classic view too: keeps mouse control on (camera.rs)
    }
    let vp = match FP_VPROT { Some(f) => f, None => return };
    for (k, (va, orig)) in FP_SITES.iter().enumerate() {
        let p = (rb(*va, PREF_BASE, FP_DLC)) as *mut u8;
        let mut old = 0u32;
        if vp(p, 4, 0x40, &mut old) == 0 { return; }
        // each view its distance (classic: CameraDistance, 150 = the original bytes); the 100 slot scaled alike
        let _ = orig;
        let bytes = (if k == 0 { dist } else { dist * 100.0 / 150.0 }).to_le_bytes();
        for i in 0..4 { *p.add(i) = bytes[i]; }
        vp(p, 4, old, &mut old);
    }
    FP_ON.store(view, SeqCst);
    *cam_slot(1) = view as u32;
}

// The in-game console (the key below Esc, scan code 0x29 on every layout): while it is open every key is typing -
// none of our keys may act (V, arrows, Enter, Esc). No game flag tracks it outside the renderer's draw state
// (searched every game DLL's data, ZSysInterface, ZSysCom), so the hook follows it: that key toggles, Esc closes.
pub(crate) static CONSOLE: AtomicUsize = AtomicUsize::new(0);
