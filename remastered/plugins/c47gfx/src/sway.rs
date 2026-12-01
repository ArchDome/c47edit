//! c47gfx: the camera "screen shake" (handheld sway) runs at the same speed at any frame rate, or is switched off.
//!
//! Playtest 004: "screen shake on/off/strength (and not tied to high fps)". There is no explosion / hit shake in the
//! engine (no shake strings, no random offsets in any camera; static search). What moves the view is a slow handheld
//! sway on three cameras: each frame (sin a + sin b, sin c + sin d) is added to the camera position in its own x / y,
//! and the four phases grow by FIXED steps per frame - 0.01, 0.02, 0.005, 0.015 rad - with no frame time, so at 144
//! fps it sways 4.8x faster than at 30 (same size):
//!   MouseConCam (the follow camera, vtable 0xfeb1748, update 0xfce6f20)  +-2 cm  phases +0x65/69/6d/71  fadd 0xfce7a67..
//!   NewDialogCamera 0xfce8920                                            +-4     phases +0xae..        fadd 0xfce89c7..
//!   StaticActivationCamera 0xfcf0420 (when byte +0x62)                   +-4     phases +0x63..        fadd 0xfcf04f8..
//! The 12 `fadd qword [constant]` (dc 05 <addr>) point at the shared constants 0xfeb0f08 / 0xfeb0568 / 0xfeb15e8 /
//! 0xfeb17e8 (the first three are used by 45 / 13 / 20 other places: never change those). They are repointed to four
//! doubles of ours, set every 10 ms to step x (game frame time x 30) - the sway of a 30 fps game at any rate, slow
//! motion and fast forward included. ini [Window] ScreenSway: 1 = on (that), 0 = off (steps 0: the view stops
//! swaying; it keeps the offset of that moment, under 2 cm).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static SWAY: AtomicUsize = AtomicUsize::new(1);
static SWAY_STATE: AtomicUsize = AtomicUsize::new(0);    // number of the 12 sites repointed
const DLC_PREF: usize = 0x0fcc_0000;
const CONSTS: [usize; 4] = [0x0feb_0f08, 0x0feb_0568, 0x0feb_15e8, 0x0feb_17e8];
const STEPS: [f64; 4] = [0.01, 0.02, 0.005, 0.015];
// per camera: the four fadd sites in phase order (a, b, c, d)
const SITES: [[usize; 4]; 3] = [[0x0fce_7a67, 0x0fce_7a73, 0x0fce_7a7f, 0x0fce_7a8b],
                                [0x0fce_89c7, 0x0fce_89d9, 0x0fce_89eb, 0x0fce_89fd],
                                [0x0fcf_04f8, 0x0fcf_0504, 0x0fcf_0510, 0x0fcf_051c]];
static mut INC: [f64; 4] = [0.01, 0.02, 0.005, 0.015];

/// Repoint the fadd operands (once HitmanDlc is in). Every site is checked byte for byte first.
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
}

/// Watcher tick: the steps for the frame time just measured.
pub(crate) unsafe fn sway_tick() {
    if SWAY_STATE.load(SeqCst) == 0 { return; }
    let k = if SWAY.load(SeqCst) == 0 { 0.0 } else {
        let si = sysi();
        if si == 0 || !ok(si, 0x37d5) { return; }
        let now = (si as *const u8).add(0x37c5) as *const f64;
        let dt = now.read_unaligned() - ((si as *const u8).add(0x37cd) as *const f64).read_unaligned();
        if !(dt > 0.0 && dt < 0.5) { return; }                       // paused / loading: keep the last steps
        dt * 30.0
    };
    for i in 0..4 { (core::ptr::addr_of_mut!(INC[i])).write_volatile(STEPS[i] * k); }
}

/// Test export: sites repointed (12 = all) | ScreenSway << 8.
#[no_mangle]
pub extern "system" fn c47gfx_sway() -> usize { SWAY_STATE.load(SeqCst) | (SWAY.load(SeqCst) << 8) }
