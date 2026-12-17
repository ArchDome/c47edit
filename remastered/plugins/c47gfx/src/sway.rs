//! c47gfx: the camera "screen shake" (handheld sway): smaller, the same speed at any frame rate, or switched off.
//!
//! Playtest 004: "screen shake on/off/strength (and not tied to high fps)"; the owner confirmed (2026-12-01) that this
//! sway is the shake they meant: reduce it and give it an off switch. There is no explosion / hit shake in the engine
//! (no shake strings, no random offsets in any camera; static search). What moves the view is a slow handheld sway on
//! three cameras: each frame (sin a + sin b, sin c + sin d) (x2 on the last two) is added to the camera position in its
//! own x / y, and the four phases grow by FIXED steps per frame - 0.01, 0.02, 0.005, 0.015 rad - with no frame time,
//! so at 144 fps it sways 4.8x faster than at 30 (same size):
//!   MouseConCam (the follow camera, vtable 0xfeb1748, update 0xfce6f20)  +-2 cm  phases +0x65/69/6d/71  fadd 0xfce7a67..
//!   NewDialogCamera 0xfce8920                                            +-4     phases +0xae..        fadd 0xfce89c7..
//!   StaticActivationCamera 0xfcf0420 (when byte +0x62)                   +-4     phases +0x63..        fadd 0xfcf04f8..
//! Speed: the 12 `fadd qword [constant]` (dc 05 <addr>) point at the shared constants 0xfeb0f08 / 0xfeb0568 /
//! 0xfeb15e8 / 0xfeb17e8 (the first three are used by 45 / 13 / 20 other places: never change those). They are
//! repointed to four doubles of ours, set every 10 ms to step x (game frame time x 30) - the sway of a 30 fps game at
//! any rate, slow motion and fast forward included.
//! Size: the two sums of each camera are stored right after they are added up (`faddp st1; [fadd st0,st0;] fstp
//! dword [ebp-x]`, 6 sites, no jump lands inside them). Each becomes a jmp to a stub of ours that does the same with
//! `fmul qword [AMP]` before the store: the offset x SwayStrength / 100 (0 when ScreenSway=0: the view stands still,
//! no frozen offset).
//! ini [Window] ScreenSway: 1 = on, 0 = off; SwayStrength 0-100 (% of the original size, default 50).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static SWAY: AtomicUsize = AtomicUsize::new(1);
pub(crate) static STRENGTH: AtomicUsize = AtomicUsize::new(50);      // % of the stock sway size
static SWAY_STATE: AtomicUsize = AtomicUsize::new(0);    // number of the 12 speed sites repointed
static SIZE_STATE: AtomicUsize = AtomicUsize::new(0);    // number of the 6 size sites hooked
const DLC_PREF: usize = 0x0fcc_0000;
const CONSTS: [usize; 4] = [0x0feb_0f08, 0x0feb_0568, 0x0feb_15e8, 0x0feb_17e8];
const STEPS: [f64; 4] = [0.01, 0.02, 0.005, 0.015];
// per camera: the four fadd sites in phase order (a, b, c, d)
const SITES: [[usize; 4]; 3] = [[0x0fce_7a67, 0x0fce_7a73, 0x0fce_7a7f, 0x0fce_7a8b],
                                [0x0fce_89c7, 0x0fce_89d9, 0x0fce_89eb, 0x0fce_89fd],
                                [0x0fcf_04f8, 0x0fcf_0504, 0x0fcf_0510, 0x0fcf_051c]];
// the size sites: address, original bytes (the last 3 = fstp dword [ebp+disp8])
const SIZE_SITES: [(usize, &[u8]); 6] = [
    (0x0fce_7a50, &[0xde, 0xc1, 0xd9, 0x5d, 0x98]),             // MouseConCam x: faddp; fstp [ebp-0x68]
    (0x0fce_7a5f, &[0xde, 0xc1, 0xd9, 0x5d, 0x9c]),             //             y: faddp; fstp [ebp-0x64]
    (0x0fce_89a3, &[0xde, 0xc1, 0xdc, 0xc0, 0xd9, 0x5d, 0xe4]), // NewDialogCamera x: faddp; fadd st0,st0; fstp [ebp-0x1c]
    (0x0fce_89ba, &[0xde, 0xc1, 0xdc, 0xc0, 0xd9, 0x5d, 0xe8]), //                 y
    (0x0fcf_04dd, &[0xde, 0xc1, 0xdc, 0xc0, 0xd9, 0x5d, 0xe4]), // StaticActivationCamera x
    (0x0fcf_04ee, &[0xde, 0xc1, 0xdc, 0xc0, 0xd9, 0x5d, 0xe8]), //                        y
];
static mut INC: [f64; 4] = [0.01, 0.02, 0.005, 0.015];
static mut AMP: f64 = 0.5;
static mut CODE: [u8; 192] = [0; 192];                  // the 6 stubs (made executable once)

/// Repoint the fadd operands and hook the size sites (once HitmanDlc is in). Every site is checked byte for byte first.
pub(crate) unsafe fn sway_install(d: usize) {
    let mut n = 0;
    for cam in SITES.iter() {
        for (i, &site) in cam.iter().enumerate() {
            let s = rl(site, DLC_PREF, d);
            let mut a = [0xdcu8, 0x05, 0, 0, 0, 0]; a[2..6].copy_from_slice(&le(rl(CONSTS[i], DLC_PREF, d)));
            let mut b = a; b[2..6].copy_from_slice(&le(core::ptr::addr_of!(INC[i]) as usize));
            if patch(s, &a, &b) { n += 1; }
        }
    }
    SWAY_STATE.store(n, SeqCst);
    sway_tick();                                          // AMP right before the first hooked frame
    let code = core::ptr::addr_of_mut!(CODE) as *mut u8;
    let mut old = 0u32;
    if VPROT.map_or(0, |vp| vp(code, 192, 0x40, &mut old)) == 0 { return; }
    let mut m = 0; let mut at = 0usize;
    for &(site, orig) in SIZE_SITES.iter() {
        let s = rl(site, DLC_PREF, d);
        let k = orig.len();
        let stub = code.add(at) as usize;
        // stub: the sum instructions, fmul qword [AMP], the fstp, jmp back
        let mut c = [0u8; 24]; let mut j = 0;
        for &x in &orig[..k - 3] { c[j] = x; j += 1; }
        c[j] = 0xdc; c[j + 1] = 0x0d; c[j + 2..j + 6].copy_from_slice(&le(core::ptr::addr_of!(AMP) as usize)); j += 6;
        for &x in &orig[k - 3..] { c[j] = x; j += 1; }
        c[j] = 0xe9; c[j + 1..j + 5].copy_from_slice(&le((s + k).wrapping_sub(stub + j + 5))); j += 5;
        // the site: jmp stub (+ nops)
        let mut p = [0x90u8; 7];
        p[0] = 0xe9; p[1..5].copy_from_slice(&le(stub.wrapping_sub(s + 5)));
        if *(s as *const u8) == 0xde { for i in 0..j { *code.add(at + i) = c[i]; } }
        if patch(s, orig, &p[..k]) { m += 1; at += 32; }
    }
    SIZE_STATE.store(m, SeqCst);
}

/// Watcher tick: the steps for the frame time just measured, and the size.
pub(crate) unsafe fn sway_tick() {
    let pct = if SWAY.load(SeqCst) == 0 { 0 } else { STRENGTH.load(SeqCst) };
    core::ptr::addr_of_mut!(AMP).write_volatile(pct as f64 / 100.0);
    if SWAY_STATE.load(SeqCst) == 0 { return; }
    let si = sysi();
    if si == 0 || !ok(si, 0x37d5) { return; }
    let now = (si as *const u8).add(0x37c5) as *const f64;
    let dt = now.read_unaligned() - ((si as *const u8).add(0x37cd) as *const f64).read_unaligned();
    if !(dt > 0.0 && dt < 0.5) { return; }                           // paused / loading: keep the last steps
    let k = dt * 30.0;
    for i in 0..4 { (core::ptr::addr_of_mut!(INC[i])).write_volatile(STEPS[i] * k); }
}

/// Set the sway at run time (c47menu's Options page): on 0/1, strength 0..100 (% of stock). Returns c47gfx_sway().
#[no_mangle]
pub extern "system" fn c47gfx_sway_set(on: usize, strength: usize) -> usize {
    SWAY.store((on != 0) as usize, SeqCst); STRENGTH.store(strength.min(100), SeqCst);
    c47gfx_sway()
}
/// Test export: speed sites repointed (12 = all) | size sites hooked << 4 (6 = all) | on << 8 | strength % << 16.
#[no_mangle]
pub extern "system" fn c47gfx_sway() -> usize {
    SWAY_STATE.load(SeqCst) | (SIZE_STATE.load(SeqCst) << 4) | (SWAY.load(SeqCst) << 8) | (STRENGTH.load(SeqCst) << 16)
}
