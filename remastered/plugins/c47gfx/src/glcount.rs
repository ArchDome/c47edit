//! c47gfx dev probe (env C47GFX_GLCOUNT=1 only; nothing is patched otherwise): counts what RenderOpenGL sends to OpenGL per frame,
//! to settle how the 3D scene and the lit characters are drawn (tasks/notes/graphics-research.md, "How lit characters are drawn").
//! It walks RenderOpenGL's import table, finds the opengl32 / gdi32 IAT slots by name and points a few of them at counting
//! wrappers (one aligned store each); the wrappers call the real function. At every SwapBuffers the frame's counters are copied
//! to LAST and reset. Read with c47gfx_glcount(i) (tools/re/probe_glcount.py):
//!   0 glDrawElements calls   1 indices   2 triangle calls (mode 4)   3 quad calls (mode 7)   4 other modes
//!   5 glBegin calls          6 glVertexPointer   7 glColorPointer   8 glTexCoordPointer   9 colour array enabled (calls)
//!   10 colour array disabled 11 glColor4ub calls 12 glBindTexture calls 13 distinct textures (up to 256)
//!   14 frames counted        15 last glColorPointer size  16 stride  17 last glVertexPointer stride  18 glNormalPointer-ish (enable 0x8075)
//!   19 glColor4ub: last r<<24|g<<16|b<<8|a   20 distinct glColor4ub values (up to 64)   21 glDrawElements max indices in one call
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const N: usize = 24;
static ON: AtomicUsize = AtomicUsize::new(0);
static PATCHED: AtomicUsize = AtomicUsize::new(0);
static CUR: [AtomicUsize; N] = [const { AtomicUsize::new(0) }; N];
static LAST: [AtomicUsize; N] = [const { AtomicUsize::new(0) }; N];
static mut TEXSEEN: [u32; 256] = [0; 256];
static mut NTEX: usize = 0;
static mut COLSEEN: [u32; 64] = [0; 64];
static mut NCOL: usize = 0;
static mut O: [usize; 12] = [0; 12];

unsafe fn seen(p: *const u32, n: usize, v: u32) -> bool { for i in 0..n { if *p.add(i) == v { return true; } } false }
fn inc(i: usize, by: usize) { CUR[i].fetch_add(by, SeqCst); }

type F4 = unsafe extern "system" fn(u32, i32, u32, usize);
type F1 = unsafe extern "system" fn(u32);
type F2 = unsafe extern "system" fn(u32, u32);
type F4b = unsafe extern "system" fn(u32, u32, u32, u32);
type FSwap = unsafe extern "system" fn(usize) -> i32;

unsafe extern "system" fn w_draw(mode: u32, count: i32, ty: u32, p: usize) {
    inc(0, 1); inc(1, count.max(0) as usize);
    if mode == 4 { inc(2, 1); } else if mode == 7 { inc(3, 1); } else { inc(4, 1); }
    if count as usize > CUR[21].load(SeqCst) { CUR[21].store(count as usize, SeqCst); }
    (core::mem::transmute::<usize, F4>(O[0]))(mode, count, ty, p)
}
unsafe extern "system" fn w_begin(mode: u32) { inc(5, 1); (core::mem::transmute::<usize, F1>(O[1]))(mode) }
unsafe extern "system" fn w_vptr(size: u32, ty: u32, stride: u32, p: usize) { inc(6, 1); CUR[17].store(stride as usize, SeqCst); (core::mem::transmute::<usize, F4b>(O[2]))(size, ty, stride, p as u32) }
unsafe extern "system" fn w_cptr(size: u32, ty: u32, stride: u32, p: usize) { inc(7, 1); CUR[15].store(size as usize, SeqCst); CUR[16].store(stride as usize, SeqCst); (core::mem::transmute::<usize, F4b>(O[3]))(size, ty, stride, p as u32) }
unsafe extern "system" fn w_tptr(size: u32, ty: u32, stride: u32, p: usize) { inc(8, 1); (core::mem::transmute::<usize, F4b>(O[4]))(size, ty, stride, p as u32) }
unsafe extern "system" fn w_en(a: u32) { if a == 0x8076 { inc(9, 1); } if a == 0x8075 { inc(18, 1); } (core::mem::transmute::<usize, F1>(O[5]))(a) }
unsafe extern "system" fn w_dis(a: u32) { if a == 0x8076 { inc(10, 1); } (core::mem::transmute::<usize, F1>(O[6]))(a) }
unsafe extern "system" fn w_bind(t: u32, tex: u32) {
    inc(12, 1);
    if NTEX < 256 && !seen(core::ptr::addr_of!(TEXSEEN) as *const u32, NTEX, tex) { (*core::ptr::addr_of_mut!(TEXSEEN))[NTEX] = tex; NTEX += 1; CUR[13].store(NTEX, SeqCst); }
    (core::mem::transmute::<usize, F2>(O[7]))(t, tex)
}
unsafe extern "system" fn w_c4ub(r: u32, g: u32, b: u32, a: u32) {
    inc(11, 1);
    let v = (r & 255) << 24 | (g & 255) << 16 | (b & 255) << 8 | (a & 255);
    CUR[19].store(v as usize, SeqCst);
    if NCOL < 64 && !seen(core::ptr::addr_of!(COLSEEN) as *const u32, NCOL, v) { (*core::ptr::addr_of_mut!(COLSEEN))[NCOL] = v; NCOL += 1; CUR[20].store(NCOL, SeqCst); }
    (core::mem::transmute::<usize, F4b>(O[8]))(r, g, b, a)
}
unsafe extern "system" fn w_swap(dc: usize) -> i32 {
    for i in 0..N { LAST[i].store(CUR[i].load(SeqCst), SeqCst); if i != 14 { CUR[i].store(0, SeqCst); } }
    LAST[14].fetch_add(1, SeqCst);
    NTEX = 0; NCOL = 0;
    (core::mem::transmute::<usize, FSwap>(O[9]))(dc)
}

pub(crate) unsafe fn setup() {
    let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
    let mut b = [0u8; 4];
    if ge != 0 && (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_GLCOUNT\0".as_ptr(), b.as_mut_ptr(), 4) != 0 && b[0] == b'1' { ON.store(1, SeqCst); }
}

unsafe fn cstr_eq(p: usize, s: &[u8]) -> bool {
    for (i, &c) in s.iter().enumerate() { if *((p + i) as *const u8) != c { return false; } }
    *((p + s.len()) as *const u8) == 0
}

/// The IAT slot of `func` imported from `dll` in the module at base `b`, or 0.
unsafe fn iat_slot(b: usize, dll: &[u8], func: &[u8]) -> usize {
    let pe = b + u32at(b + 0x3c);
    let dir = u32at(pe + 0x80);
    if dir == 0 { return 0; }
    let mut d = b + dir;
    while u32at(d + 12) != 0 {
        let name = b + u32at(d + 12);
        let mut m = true;
        for (i, &c) in dll.iter().enumerate() { if (*((name + i) as *const u8)).to_ascii_lowercase() != c { m = false; break; } }
        if m && *((name + dll.len()) as *const u8) == 0 {
            let oft = if u32at(d) != 0 { u32at(d) } else { u32at(d + 16) };
            let mut i = 0usize;
            loop {
                let t = u32at(b + oft + 4 * i);
                if t == 0 { break; }
                if t & 0x8000_0000 == 0 && cstr_eq(b + t + 2, func) { return b + u32at(d + 16) + 4 * i; }
                i += 1;
            }
        }
        d += 20;
    }
    0
}

pub(crate) unsafe fn tick() {
    if ON.load(SeqCst) == 0 { return; }
    let b = module(b"renderopengl.dll");
    if b == 0 || PATCHED.load(SeqCst) == b { return; }
    let items: [(&[u8], &[u8], usize, usize); 10] = [
        (b"opengl32.dll", b"glDrawElements", w_draw as usize, 0), (b"opengl32.dll", b"glBegin", w_begin as usize, 1),
        (b"opengl32.dll", b"glVertexPointer", w_vptr as usize, 2), (b"opengl32.dll", b"glColorPointer", w_cptr as usize, 3),
        (b"opengl32.dll", b"glTexCoordPointer", w_tptr as usize, 4), (b"opengl32.dll", b"glEnableClientState", w_en as usize, 5),
        (b"opengl32.dll", b"glDisableClientState", w_dis as usize, 6), (b"opengl32.dll", b"glBindTexture", w_bind as usize, 7),
        (b"opengl32.dll", b"glColor4ub", w_c4ub as usize, 8), (b"gdi32.dll", b"SwapBuffers", w_swap as usize, 9)];
    let Some(vp) = VPROT else { return };
    for (dll, func, wrap, idx) in items {
        let slot = iat_slot(b, dll, func);
        if slot == 0 { continue; }
        let cur = u32at(slot);
        if cur == wrap { continue; }
        let mut old = 0u32;
        if vp(slot as *mut u8, 4, 0x04, &mut old) == 0 { continue; }
        O[idx] = cur;
        (slot as *mut u32).write_volatile(wrap as u32);
        vp(slot as *mut u8, 4, old, &mut old);
    }
    PATCHED.store(b, SeqCst);
}

/// Test export: the last frame's counter i (see the header); 14 = frames counted.
#[no_mangle]
pub extern "system" fn c47gfx_glcount(i: usize) -> usize { if i < N { LAST[i].load(SeqCst) } else { 0 } }
