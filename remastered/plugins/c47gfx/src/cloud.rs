//! c47gfx: cloud speed. The sky (and every other scrolling texture) is a ZSTDOBJ_ScrollTexture: HitmanDlc 0x0fe303b0 adds
//! (game time - last time) x speed (+0x1c / +0x24) to its UV offset each frame - game-time based, so it is the same at any frame rate,
//! but the stock sky speed (0.1 UV/s: a full texture loop per 10 s) is fast (owner, playtest 017: "clouds move too fast").
//! The frame time it uses is made `dt x CloudSpeed / 100` by a stub: at 0x0fe30477 `fsub qword [eax+0x37cd]` + `fst qword [esp+8]`
//! (10 bytes, checked byte for byte) become a jmp to ours, which does the same with `fmul qword [SCALE]` in between.
//! ini [Render] CloudSpeed = percent of the stock speed (default 50; 100 = stock = nothing patched). Affects every scroller (water, sky, flags ...).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static PCT: AtomicUsize = AtomicUsize::new(50);
static STATE: AtomicUsize = AtomicUsize::new(0);                 // 1 = patched
const DLC_PREF: usize = 0x0fcc_0000;
const SITE: usize = 0x0fe3_0477;
const ORIG: [u8; 10] = [0xdc, 0xa0, 0xcd, 0x37, 0x00, 0x00, 0xdd, 0x54, 0x24, 0x08];
static mut SCALE: f64 = 0.5;
static mut CODE: [u8; 32] = [0; 32];

pub(crate) unsafe fn cloud_install(d: usize) {
    let pct = PCT.load(SeqCst).min(100);
    if pct >= 100 { return; }
    core::ptr::addr_of_mut!(SCALE).write_volatile(pct as f64 / 100.0);
    let s = rl(SITE, DLC_PREF, d);
    if *(s as *const u8) != 0xdc { return; }
    let code = core::ptr::addr_of_mut!(CODE) as *mut u8;
    let mut old = 0u32;
    if VPROT.map_or(0, |vp| vp(code, 32, 0x40, &mut old)) == 0 { return; }
    let stub = code as usize;
    let mut c = [0u8; 32]; let mut j = 0;
    for &x in &ORIG[..6] { c[j] = x; j += 1; }                                   // fsub [eax+0x37cd]
    c[j] = 0xdc; c[j + 1] = 0x0d; c[j + 2..j + 6].copy_from_slice(&le(core::ptr::addr_of!(SCALE) as usize)); j += 6;   // fmul [SCALE]
    for &x in &ORIG[6..] { c[j] = x; j += 1; }                                   // fst [esp+8]
    c[j] = 0xe9; c[j + 1..j + 5].copy_from_slice(&le((s + 10).wrapping_sub(stub + j + 5))); j += 5;
    for i in 0..j { *code.add(i) = c[i]; }
    let mut p = [0x90u8; 10]; p[0] = 0xe9; p[1..5].copy_from_slice(&le(stub.wrapping_sub(s + 5)));
    if patch(s, &ORIG, &p) { STATE.store(1, SeqCst); }
}

/// Test export: patched (1) | percent << 8.
#[no_mangle]
pub extern "system" fn c47gfx_cloud() -> usize { STATE.load(SeqCst) | (PCT.load(SeqCst) << 8) }
