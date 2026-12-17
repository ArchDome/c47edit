//! c47gfx: a better OpenGL pixel format (c47gfx.ini [Render] BetterDepth=1; default 0 = the engine's own choice).
//!
//! RenderOpenGL's chooser 0xfb71ff0 (fastcall: ecx = HDC, edx = colour bits) returns the FIRST pixel format that has the
//! requested colour bits, draws to a window, is double buffered, is hardware (not generic-software) and has any depth
//! (cDepthBits != 0). Which depth / stencil that is depends on the driver's order (can be 16-bit depth, no stencil).
//! It is called from two places in the window-context function 0xfb721d0 (0xfb721e3 and 0xfb7220b: `call rel32`).
//! The rel32 of those two calls is pointed at `choose`, which calls the original (so its log lines still happen) and then
//! looks at every format with the same criteria and prefers 24/32-bit depth + 8-bit stencil (score below); a format
//! is only taken when its score beats the original's. The result (and what the original picked) is readable with
//! c47gfx_pixfmt() for the tests. MSAA (msaa.rs later) builds on the same hook.
//! The two call operands are patched by the watcher thread (post.rs tick pattern) as soon as RenderOpenGL is loaded; the
//! window context is created a little later, so this normally takes effect on the first window (c47gfx_pixfmt counts the
//! calls: 0 after the first frame = the patch came too late for the first window, it applies after a size switch).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const RGL_PREF: usize = 0x0fb7_0000;
const CHOOSER: usize = 0x0fb7_1ff0;
const CALL1: usize = 0x0fb7_21e3;                // e8 rel32 to the chooser
const CALL2: usize = 0x0fb7_220b;

static WANT: AtomicUsize = AtomicUsize::new(0);
static DEPTH_ON: AtomicUsize = AtomicUsize::new(0);  // BetterDepth
static PATCHED: AtomicUsize = AtomicUsize::new(0);   // RenderOpenGL base patched
static CALLS: AtomicUsize = AtomicUsize::new(0);
static RESULT: AtomicUsize = AtomicUsize::new(0);    // chosen: index << 16 | depth bits << 8 | stencil bits
static ORIGINAL: AtomicUsize = AtomicUsize::new(0);  // the engine's own pick, same packing
static mut BASE: usize = 0;

type FnDescribe = unsafe extern "system" fn(usize, i32, u32, *mut u8) -> i32;
type FnChooser = unsafe extern "fastcall" fn(usize, u32) -> i32;
static mut DESCRIBE: usize = 0;

unsafe fn describe(hdc: usize, i: i32, pfd: &mut [u8; 40]) -> bool {
    (core::mem::transmute::<usize, FnDescribe>(DESCRIBE))(hdc, i, 40, pfd.as_mut_ptr()) != 0
}

/// index << 16 | depth bits << 8 | stencil bits
fn pack(i: i32, pfd: &[u8; 40]) -> usize { ((i as usize & 0xffff) << 16) | ((pfd[23] as usize) << 8) | pfd[24] as usize }

/// Higher = better. Depth 24 / 32 beats 16, stencil 8 beats none, and among equals the smaller depth (24 over 32).
fn score(pfd: &[u8; 40]) -> u32 {
    let (d, s) = (pfd[23] as u32, pfd[24] as u32);
    (d >= 24) as u32 * 8 + (s >= 8) as u32 * 4 + (d == 24) as u32 * 2 + (d >= 16) as u32
}

/// Same test as the engine's: colour bits, window + double buffer (0x21), not generic software, any depth.
fn matches(pfd: &[u8; 40], bits: u32) -> bool {
    let fl = u32::from_le_bytes([pfd[4], pfd[5], pfd[6], pfd[7]]);
    let ok_hw = fl & 0x40 == 0 || fl & 0x1000 != 0;
    pfd[9] as u32 == bits && fl & 0x21 == 0x21 && ok_hw && pfd[23] != 0
}

// ---------------------------------------------------------------- MSAA ([Render] MSAA=2|4|8)
// WGL_ARB_pixel_format is only reachable with a current context, and a window's pixel format can be set once, so a tiny
// hidden window gets a plain format + context just to call wglChoosePixelFormatARB (colour bits, 24-bit depth, 8-bit stencil,
// sample buffers 1, N samples; N, N/2 ... 2 are tried). The index it returns is then valid on the game's own DC (same adapter).
// The game's context that was current is restored. Any failure = no MSAA, the engine's own pick.
static SAMPLES: AtomicUsize = AtomicUsize::new(0);     // wanted (0 = off)
static GOT_SAMPLES: AtomicUsize = AtomicUsize::new(0);

unsafe fn gl_fn(name: &[u8]) -> usize { export(module(b"opengl32.dll"), name) }

// ---------------------------------------------------------------- 2D views without multisampling ([Render] MSAA2D=0, default)
// Owner 019 (2560x1440, MSAA=4): thin 1-px vertical lines in the HUD's "A" of HEALTH / ARMOR, next to its "%", and left of
// S / T in the laptop / cutscene titles. Same frame with MSAA=0: none (tasks/notes/font-fixes.md). With multisampling the
// glyph quads' edge pixels are partly covered and take their colour from the texture at the PIXEL CENTRE, which lies outside
// the glyph's rect, so they pick up the next glyph's column in the ZTTFont page (packed edge to edge, HitmanDlc 0x0fd4d2c0).
// 2D gains nothing from MSAA: every top-level view without depth (the HUD view and the text after it, menus, the laptop:
// camera +0xbd != 0, post.rs begin_view) is drawn with GL_MULTISAMPLE off; the 3D view turns it back on.
// The laptop draws its pages inside views WITH depth (2 + 2 top-level views a frame), so while c47menu reports a menu up
// (c47gfx_post_menu: main menu, laptop, pause / options) every view is drawn without MSAA.
static MSAA_2D: AtomicUsize = AtomicUsize::new(0);     // 1 = keep MSAA on 2D too (the old look)
static FLAT_VIEWS: AtomicUsize = AtomicUsize::new(0);  // 2D views drawn without multisampling (test counter)
static DEEP_VIEWS: AtomicUsize = AtomicUsize::new(0);  // 3D views (MSAA back on; test counter)
static mut GL_ENABLE: usize = 0;
static mut GL_DISABLE: usize = 0;

/// post.rs begin_view, each top-level view: `flat` = a view without depth (HUD, text, menus, laptop).
/// Multisampling is on for what is drawn now (rast.rs alpha-to-coverage needs it: without samples a lowered alpha cut
/// would only fatten the cut-out edges).
pub(crate) fn ms_live() -> bool { GOT_SAMPLES.load(SeqCst) >= 2 && (MSAA_2D.load(SeqCst) != 0 || MS_LIVE.load(SeqCst) != 0) }
static MS_LIVE: AtomicUsize = AtomicUsize::new(0);
pub(crate) unsafe fn view(flat: bool) {
    if GOT_SAMPLES.load(SeqCst) < 2 || MSAA_2D.load(SeqCst) != 0 { return; }
    MS_LIVE.store(!(flat || crate::post::menu_up()) as usize, SeqCst);
    if GL_ENABLE == 0 { GL_ENABLE = gl_fn(b"glEnable\0"); GL_DISABLE = gl_fn(b"glDisable\0"); }
    let flat = flat || crate::post::menu_up();          // the laptop draws its text in depth views: menus / laptop all flat
    let f = if flat { GL_DISABLE } else { GL_ENABLE };
    if f == 0 { return; }
    (core::mem::transmute::<usize, unsafe extern "system" fn(u32)>(f))(0x809d);   // GL_MULTISAMPLE
    if flat { FLAT_VIEWS.fetch_add(1, SeqCst); } else { DEEP_VIEWS.fetch_add(1, SeqCst); }
}

/// Test export: 2D views drawn without multisampling (15 bits) | 3D views << 15 (15 bits) | MSAA2D << 31.
#[no_mangle]
pub extern "system" fn c47gfx_msaa2d() -> usize { FLAT_VIEWS.load(SeqCst).min(0x7fff) | DEEP_VIEWS.load(SeqCst).min(0x7fff) << 15 | (MSAA_2D.load(SeqCst) << 31) }
unsafe fn u32f(name: &[u8]) -> usize { export(module(b"user32.dll"), name) }

unsafe fn msaa_format(hdc: usize, bits: u32, want: u32) -> i32 {
    type FnCreateWindowExA = unsafe extern "system" fn(u32, *const u8, *const u8, u32, i32, i32, i32, i32, usize, usize, usize, usize) -> usize;
    type FnGetDC = unsafe extern "system" fn(usize) -> usize;
    type FnReleaseDC = unsafe extern "system" fn(usize, usize) -> i32;
    type FnDestroyWindow = unsafe extern "system" fn(usize) -> i32;
    type FnChoosePF = unsafe extern "system" fn(usize, *const u8) -> i32;
    type FnSetPF = unsafe extern "system" fn(usize, i32, *const u8) -> i32;
    type FnCreateCtx = unsafe extern "system" fn(usize) -> usize;
    type FnMakeCur = unsafe extern "system" fn(usize, usize) -> i32;
    type FnGetCur = unsafe extern "system" fn() -> usize;
    type FnDelCtx = unsafe extern "system" fn(usize) -> i32;
    type FnGetProc = unsafe extern "system" fn(*const u8) -> usize;
    type FnChooseArb = unsafe extern "system" fn(usize, *const i32, *const f32, u32, *mut i32, *mut u32) -> i32;
    let gdi = module(b"gdi32.dll");
    let (cw, gdc, rdc, dw) = (u32f(b"CreateWindowExA\0"), u32f(b"GetDC\0"), u32f(b"ReleaseDC\0"), u32f(b"DestroyWindow\0"));
    let (cpf, spf) = (export(gdi, b"ChoosePixelFormat\0"), export(gdi, b"SetPixelFormat\0"));
    let (cc, mc, gc, gcd, dc, gp) = (gl_fn(b"wglCreateContext\0"), gl_fn(b"wglMakeCurrent\0"), gl_fn(b"wglGetCurrentContext\0"),
                                     gl_fn(b"wglGetCurrentDC\0"), gl_fn(b"wglDeleteContext\0"), gl_fn(b"wglGetProcAddress\0"));
    if [cw, gdc, rdc, dw, cpf, spf, cc, mc, gc, gcd, dc, gp].iter().any(|&f| f == 0) { return 0; }
    let win = (core::mem::transmute::<usize, FnCreateWindowExA>(cw))(0, b"STATIC\0".as_ptr(), b"\0".as_ptr(), 0, 0, 0, 16, 16, 0, 0, 0, 0);
    if win == 0 { return 0; }
    let wdc = (core::mem::transmute::<usize, FnGetDC>(gdc))(win);
    let mut result = 0i32;
    let mut pfd = [0u8; 40];
    pfd[0] = 40; pfd[2] = 1;                                    // nSize, nVersion
    pfd[4..8].copy_from_slice(&0x25u32.to_le_bytes());          // draw to window | OpenGL | double buffer
    pfd[9] = 32; pfd[23] = 24; pfd[24] = 8;
    let pf = (core::mem::transmute::<usize, FnChoosePF>(cpf))(wdc, pfd.as_ptr());
    if wdc != 0 && pf > 0 && (core::mem::transmute::<usize, FnSetPF>(spf))(wdc, pf, pfd.as_ptr()) != 0 {
        let rc = (core::mem::transmute::<usize, FnCreateCtx>(cc))(wdc);
        if rc != 0 {
            let (old_rc, old_dc) = ((core::mem::transmute::<usize, FnGetCur>(gc))(), (core::mem::transmute::<usize, FnGetCur>(gcd))());
            if (core::mem::transmute::<usize, FnMakeCur>(mc))(wdc, rc) != 0 {
                let arb = (core::mem::transmute::<usize, FnGetProc>(gp))(b"wglChoosePixelFormatARB\0".as_ptr());
                if arb != 0 {
                    let mut n = want.min(16);
                    while n >= 2 && result == 0 {
                        let a: [i32; 22] = [0x2001, 1, 0x2010, 1, 0x2011, 1, 0x2013, 0x202B, 0x2003, 0x2027, 0x2014, bits as i32,
                                            0x2022, 24, 0x2023, 8, 0x2041, 1, 0x2042, n as i32, 0, 0];
                        let (mut fm, mut cnt) = (0i32, 0u32);
                        if (core::mem::transmute::<usize, FnChooseArb>(arb))(hdc, a.as_ptr(), core::ptr::null(), 1, &mut fm, &mut cnt) != 0 && cnt > 0 && fm > 0 {
                            result = fm; GOT_SAMPLES.store(n as usize, SeqCst);
                        }
                        n /= 2;
                    }
                }
                (core::mem::transmute::<usize, FnMakeCur>(mc))(old_dc, old_rc);
            }
            (core::mem::transmute::<usize, FnDelCtx>(dc))(rc);
        }
    }
    if wdc != 0 { (core::mem::transmute::<usize, FnReleaseDC>(rdc))(win, wdc); }
    (core::mem::transmute::<usize, FnDestroyWindow>(dw))(win);
    result
}

unsafe extern "fastcall" fn choose(hdc: usize, bits: u32) -> i32 {
    CALLS.fetch_add(1, SeqCst);
    let orig = (core::mem::transmute::<usize, FnChooser>(BASE))(hdc, bits);
    let mut pfd = [0u8; 40];
    let mut best = orig;
    let samples = SAMPLES.load(SeqCst) as u32;
    if orig > 0 && DESCRIBE != 0 && describe(hdc, orig, &mut pfd) { ORIGINAL.store(pack(orig, &pfd), SeqCst); }
    if samples >= 2 && bits == 32 && orig > 0 {
        let m = msaa_format(hdc, bits, samples);
        if m > 0 {
            if describe(hdc, m, &mut pfd) { RESULT.store(pack(m, &pfd), SeqCst); }
            return m;
        }
    }
    if DEPTH_ON.load(SeqCst) != 0 && orig > 0 && DESCRIBE != 0 && describe(hdc, orig, &mut pfd) {
        ORIGINAL.store(pack(orig, &pfd), SeqCst);
        let mut best_score = score(&pfd);
        let n = (core::mem::transmute::<usize, FnDescribe>(DESCRIBE))(hdc, 0, 0, core::ptr::null_mut());
        let mut p2 = [0u8; 40];
        let mut i = 1;
        while i <= n && i < 400 {
            if describe(hdc, i, &mut p2) && matches(&p2, bits) && score(&p2) > best_score { best = i; best_score = score(&p2); }
            i += 1;
        }
        if best != orig { describe(hdc, best, &mut pfd); }
        RESULT.store(pack(best, &pfd), SeqCst);
    }
    best
}

/// Another feature (stencil shadows) needs the 24-bit depth + 8-bit stencil format.
pub(crate) fn want_depth() { DEPTH_ON.store(1, SeqCst); WANT.store(1, SeqCst); }

pub(crate) unsafe fn setup(ini: *const u8) {
    let mut want = false;
    if let Some(gp) = GPPI {
        if *ini != 0 {
            if gp(b"Render\0".as_ptr(), b"BetterDepth\0".as_ptr(), 0, ini) != 0 { want = true; DEPTH_ON.store(1, SeqCst); }
            let s = gp(b"Render\0".as_ptr(), b"MSAA\0".as_ptr(), 0, ini) as usize;
            if s >= 2 { SAMPLES.store(s.min(16), SeqCst); want = true; }
            MSAA_2D.store((gp(b"Render\0".as_ptr(), b"MSAA2D\0".as_ptr(), 0, ini) != 0) as usize, SeqCst);
        }
    }
    let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
    let mut b = [0u8; 4];
    if ge != 0 && (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_DEPTH\0".as_ptr(), b.as_mut_ptr(), 4) != 0 && b[0] == b'1' { want = true; DEPTH_ON.store(1, SeqCst); }
    if ge != 0 {
        let mut m = [0u8; 4];
        if (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_MSAA\0".as_ptr(), m.as_mut_ptr(), 4) != 0 && m[0] >= b'2' && m[0] <= b'9' {
            SAMPLES.store((m[0] - b'0') as usize, SeqCst); want = true;
        }
    }
    if ge != 0 {
        let mut m = [0u8; 4];
        if (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_MSAA2D\0".as_ptr(), m.as_mut_ptr(), 4) != 0 { MSAA_2D.store((m[0] == b'1') as usize, SeqCst); }   // test: MSAA2D
    }
    if SAMPLES.load(SeqCst) >= 2 { crate::post::want_hook(); }    // 2D views without MSAA: post.rs begin_view calls view()
    WANT.store(want as usize, SeqCst);
    DESCRIBE = export(module(b"gdi32.dll"), b"DescribePixelFormat");
}

/// Watcher tick: point the two call operands at `choose` in each new copy of RenderOpenGL.
pub(crate) unsafe fn tick() {
    if WANT.load(SeqCst) == 0 || DESCRIBE == 0 { return; }
    let b = module(b"renderopengl.dll");
    if b == 0 || PATCHED.load(SeqCst) == b { return; }
    let (c, s1, s2) = (rl(CHOOSER, RGL_PREF, b), rl(CALL1, RGL_PREF, b), rl(CALL2, RGL_PREF, b));
    // both sites must be `e8 <rel32 to the chooser>` (an unknown build keeps the engine's choice)
    for s in [s1, s2] {
        let p = s as *const u8;
        if *p != 0xe8 || (s + 5).wrapping_add(i32at(s + 1) as usize) != c { PATCHED.store(b, SeqCst); return; }
    }
    BASE = c;
    let mut ok = true;
    for s in [s1, s2] {
        let old = (c.wrapping_sub(s + 5)) as u32;
        let new = (choose as usize).wrapping_sub(s + 5) as u32;
        let (mut a, mut n) = ([0xe8u8, 0, 0, 0, 0], [0xe8u8, 0, 0, 0, 0]);
        a[1..5].copy_from_slice(&old.to_le_bytes()); n[1..5].copy_from_slice(&new.to_le_bytes());
        ok &= patch(s, &a, &n);
    }
    if ok { PATCHED.store(b, SeqCst); }
}

/// Test export: 0 patched flag (1) | calls << 8; with c47gfx_pixfmt_get(i): 0 chosen, 1 the engine's own, 2 calls.
#[no_mangle]
pub extern "system" fn c47gfx_pixfmt() -> usize { PATCHED.load(SeqCst).min(1) | (CALLS.load(SeqCst) << 8) }
/// Test export: i 0 = chosen format (index | depth << 8 | stencil << 16), 1 = the engine's own pick (same packing).
#[no_mangle]
pub extern "system" fn c47gfx_pixfmt_get(i: usize) -> usize {
    match i { 0 => RESULT.load(SeqCst), 1 => ORIGINAL.load(SeqCst), 2 => GOT_SAMPLES.load(SeqCst), 3 => SAMPLES.load(SeqCst), _ => 0 }
}
