//! c47gfx: post-processing pass (colour grading LUT + film grain), drawn on the finished frame just before the swap.
//!
//! Where: RenderOpenGL's present function 0xfb748f0 (device vtable, called once per frame) does
//!   call [eax+0x90] (make the device context current) ; call [glFinish] (0xfb74902, ff 15 <IAT 0xfb9f1b0>) ;
//!   SwapBuffers(device+0x12d) ; call [edx+0x94].
//! The operand of that `call [glFinish]` (0xfb74904, 4-byte aligned) is pointed at a cell of ours holding
//! post_entry: one aligned u32 write, so the watcher thread can do it while the game renders. post_entry draws the pass
//! (the device context is current there, the frame is complete, HUD included) and then calls the real glFinish. The
//! IAT is left alone, so the test harness's SwapBuffers capture (tools/re/headless.py _install_glcap) still runs
//! after us and its screenshots include the effect. RenderOpenGL is reloaded on a driver / size switch: the watcher
//! re-patches the new copy.
//! How: GL 1.1 copy of the back buffer into a texture (glCopyTexSubImage2D), then one full-screen quad with a GLSL
//! 1.10 program (GL 2.0 entry points via wglGetProcAddress, in the game's legacy context). All GL state is saved with
//! glPushAttrib / glPushClientAttrib and restored (the renderer caches texture state, e.g. the active unit 0xfbbd64b).
//! No GL 2.0 (or a shader error): the pass is skipped, the game looks original.
//! Settings (c47gfx.ini [Post], all default OFF = original graphics; without any effect on, nothing is patched):
//!   ColorGrade=0|1, GradeStrength=0..100 (100), LutFile=<bmp next to the plugin> (empty = built-in grade),
//!   FilmGrain=0|1, GrainStrength=0..100 (30).
//!   LutFile: an uncompressed 24/32-bit .bmp in the usual "LUT strip" layout (ReShade LUT.png saved as BMP): N slices
//!   of N x N side by side (width N*N, height N, N = 2..32), red across a slice, green down, blue across slices.
//! Test hooks: env C47GFX_POST=<mask> (1 grade, 2 grain) overrides the ini and patches even with mask 0; exports
//! c47gfx_post() (state) and c47gfx_post_set(mask) (tools/tests/test_post_fx.py).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const RGL_PREF: usize = 0x0fb7_0000;
const SITE: usize = 0x0fb7_4902;                 // ff 15 <glFinish IAT> in the present function 0xfb748f0
const GLFINISH_IAT: usize = 0x0fb9_f1b0;

static MASK: AtomicUsize = AtomicUsize::new(0);  // 1 colour grade, 2 film grain
static WANT: AtomicUsize = AtomicUsize::new(0);  // patch at all (an effect on in the ini, or the test env)
static PATCHED: AtomicUsize = AtomicUsize::new(0);   // RenderOpenGL base we patched
static OK_GL: AtomicUsize = AtomicUsize::new(0); // 1 program built, 2 failed (no GL 2.0 / shader error)
static LUT_FILE: AtomicUsize = AtomicUsize::new(0);
static FRAMES: AtomicUsize = AtomicUsize::new(0);
static mut GRADE_K: f32 = 1.0;
static mut GRAIN_K: f32 = 0.075;
static mut FINISH_SLOT: usize = 0;
static mut ENTRY_CELL: usize = 0;                // the call's new operand points here
static mut LUT_PATH: [u8; 300] = [0; 300];

// ---------------------------------------------------------------- GL entry points
const NAMES11: [&[u8]; 22] = [b"glPushAttrib\0", b"glPopAttrib\0", b"glPushClientAttrib\0", b"glPopClientAttrib\0",
    b"glEnable\0", b"glDisable\0", b"glGenTextures\0", b"glBindTexture\0", b"glTexImage2D\0", b"glTexParameteri\0",
    b"glCopyTexSubImage2D\0", b"glViewport\0", b"glBegin\0", b"glEnd\0", b"glTexCoord2f\0", b"glVertex2f\0",
    b"glColorMask\0", b"glDepthMask\0", b"glReadBuffer\0", b"glPixelStorei\0", b"wglGetCurrentContext\0",
    b"wglGetProcAddress\0"];
const NAMES20: [&[u8]; 15] = [b"glCreateShader\0", b"glShaderSource\0", b"glCompileShader\0", b"glGetShaderiv\0",
    b"glCreateProgram\0", b"glAttachShader\0", b"glLinkProgram\0", b"glGetProgramiv\0", b"glUseProgram\0",
    b"glGetUniformLocation\0", b"glUniform1i\0", b"glUniform1f\0", b"glActiveTexture\0", b"glBindAttribLocation\0",
    b"glDeleteProgram\0"];
const PUSHA: usize = 0; const POPA: usize = 1; const PUSHCA: usize = 2; const POPCA: usize = 3; const EN: usize = 4;
const DIS: usize = 5; const GENTEX: usize = 6; const BINDTEX: usize = 7; const TEXIMG: usize = 8; const TEXPAR: usize = 9;
const COPYSUB: usize = 10; const VIEWPORT: usize = 11; const BEGIN: usize = 12; const END: usize = 13;
const TC2: usize = 14; const V2: usize = 15; const CMASK: usize = 16; const DMASK: usize = 17; const READBUF: usize = 18;
const PSTORE: usize = 19; const CURCTX: usize = 20; const GPA: usize = 21;
const CSH: usize = 22; const SSRC: usize = 23; const COMP: usize = 24; const GSHIV: usize = 25; const CPROG: usize = 26;
const ATT: usize = 27; const LINK: usize = 28; const GPROGIV: usize = 29; const USE: usize = 30; const ULOC: usize = 31;
const U1I: usize = 32; const U1F: usize = 33; const ACTTEX: usize = 34;
static mut G: [usize; 37] = [0; 37];
unsafe fn g(i: usize) -> usize { core::ptr::addr_of!(G).cast::<usize>().add(i).read() }

type T0 = unsafe extern "system" fn();
type T0r = unsafe extern "system" fn() -> usize;
type T1 = unsafe extern "system" fn(u32);
type T1r = unsafe extern "system" fn(u32) -> u32;
type T2 = unsafe extern "system" fn(u32, u32);
type T3 = unsafe extern "system" fn(u32, u32, u32);
type T4 = unsafe extern "system" fn(u32, u32, u32, u32);
type T8 = unsafe extern "system" fn(u32, u32, u32, u32, u32, u32, u32, u32);
type TImg = unsafe extern "system" fn(u32, i32, i32, i32, i32, i32, u32, u32, *const u8);
type TFF = unsafe extern "system" fn(f32, f32);
type TGen = unsafe extern "system" fn(i32, *mut u32);
type TGpa = unsafe extern "system" fn(*const u8) -> usize;
type TSrc = unsafe extern "system" fn(u32, i32, *const *const u8, *const i32);
type TIv = unsafe extern "system" fn(u32, u32, *mut i32);
type TLoc = unsafe extern "system" fn(u32, *const u8) -> i32;
type TU1f = unsafe extern "system" fn(i32, f32);
macro_rules! call { ($i:expr, $t:ty $(, $a:expr)*) => { (core::mem::transmute::<usize, $t>(g($i)))($($a),*) } }

/// GL 1.1 exports of the opengl32.dll the renderer uses (ReShade's proxy included). False if any is missing.
unsafe fn load11() -> bool {
    let m = module(b"opengl32.dll");
    if m == 0 { return false; }
    for (i, n) in NAMES11.iter().enumerate() {
        let a = export(m, &n[..n.len() - 1]);
        if a == 0 { return false; }
        (core::ptr::addr_of_mut!(G) as *mut usize).add(i).write(a);
    }
    true
}
/// GL 2.0 entry points (need a current context). False if the driver has no GLSL.
unsafe fn load20() -> bool {
    for (i, n) in NAMES20.iter().enumerate() {
        let a = call!(GPA, TGpa, n.as_ptr());
        if a < 0x10000 || a == usize::MAX { if i < 13 { return false; } else { continue; } }
        (core::ptr::addr_of_mut!(G) as *mut usize).add(22 + i).write(a);
    }
    true
}

// ---------------------------------------------------------------- the shader
static VS: &[u8] = b"varying vec2 uv;\nvoid main() { uv = gl_MultiTexCoord0.xy; gl_Position = gl_Vertex; }\n\0";
static FS: &[u8] = b"uniform sampler2D scene;
uniform sampler2D lut;
uniform float grade;
uniform float grain;
uniform float seed;
uniform float n;
varying vec2 uv;
vec3 lookup(vec3 c) {
    float b = c.b * (n - 1.0);
    float s0 = floor(b);
    float s1 = min(s0 + 1.0, n - 1.0);
    float u = (c.r * (n - 1.0) + 0.5) / (n * n);
    float v = (c.g * (n - 1.0) + 0.5) / n;
    vec3 a = texture2D(lut, vec2(u + s0 / n, v)).rgb;
    vec3 d = texture2D(lut, vec2(u + s1 / n, v)).rgb;
    return mix(a, d, b - s0);
}
float hash(vec2 p) {
    p = fract(p * vec2(0.1031, 0.1030));
    p += dot(p, p.yx + 33.33);
    return fract((p.x + p.y) * p.x);
}
void main() {
    vec3 c = texture2D(scene, uv).rgb;
    if (grade > 0.0) c = mix(c, lookup(clamp(c, 0.0, 1.0)), grade);
    if (grain > 0.0) {
        float l = dot(c, vec3(0.299, 0.587, 0.114));
        vec2 p = floor(gl_FragCoord.xy);
        float r = hash(p + vec2(seed * 7.13, seed * 3.71)) + hash(p.yx + vec2(seed * 1.93, seed * 9.31)) - 1.0;
        c += r * grain * (0.35 + 2.6 * l * (1.0 - l));
    }
    gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
}
\0";

// per GL context (a driver / size switch makes a new one)
static mut CTX: usize = 0;
static mut PROG: u32 = 0;
static mut SCENE_TEX: u32 = 0;
static mut LUT_TEX: u32 = 0;
static mut TEX_W: i32 = 0;
static mut TEX_H: i32 = 0;
static mut LUT_N: i32 = 32;
static mut LOCS: [i32; 6] = [-1; 6];             // scene, lut, grade, grain, seed, n

unsafe fn shader(kind: u32, src: &[u8]) -> u32 {
    let s = call!(CSH, T1r, kind);
    let p = src.as_ptr(); let len = (src.len() - 1) as i32;
    call!(SSRC, TSrc, s, 1, &p, &len);
    call!(COMP, T1, s);
    let mut ok = 0i32; call!(GSHIV, TIv, s, 0x8B81, &mut ok);      // GL_COMPILE_STATUS
    if ok == 0 { 0 } else { s }
}

unsafe fn build() -> bool {
    if !load20() { return false; }
    let (v, f) = (shader(0x8B31, VS), shader(0x8B30, FS));
    if v == 0 || f == 0 { return false; }
    let p = call!(CPROG, T0r) as u32;
    call!(ATT, T2, p, v); call!(ATT, T2, p, f);
    call!(LINK, T1, p);
    let mut ok = 0i32; call!(GPROGIV, TIv, p, 0x8B82, &mut ok);    // GL_LINK_STATUS
    if ok == 0 { return false; }
    PROG = p;
    for (i, n) in [&b"scene\0"[..], b"lut\0", b"grade\0", b"grain\0", b"seed\0", b"n\0"].iter().enumerate() {
        LOCS[i] = call!(ULOC, TLoc, p, n.as_ptr());
    }
    call!(GENTEX, TGen, 1, core::ptr::addr_of_mut!(SCENE_TEX));
    call!(GENTEX, TGen, 1, core::ptr::addr_of_mut!(LUT_TEX));
    upload_lut();
    true
}

// ---------------------------------------------------------------- the LUT
static mut LUT: [u8; 1024 * 32 * 4] = [0; 1024 * 32 * 4];    // RGBA, row y = green y, x = blue slice * N + red
static mut FILE_BUF: [u8; 1024 * 32 * 4 + 2048] = [0; 1024 * 32 * 4 + 2048];

fn clamp01(v: f32) -> f32 { if v < 0.0 { 0.0 } else if v > 1.0 { 1.0 } else { v } }
/// The built-in grade (Kane & Lynch 2-ish, gentle): a little less colour, more contrast (smoothstep S-curve),
/// teal in the shadows, warm highlights.
fn builtin(r: f32, g: f32, b: f32) -> (f32, f32, f32) {
    let l = 0.299 * r + 0.587 * g + 0.114 * b;
    let mut c = [l + (r - l) * 0.80, l + (g - l) * 0.80, l + (b - l) * 0.80];
    for v in c.iter_mut() { let x = clamp01(*v); let s = x * x * (3.0 - 2.0 * x); *v = x + (s - x) * 0.3; }
    // (0.5 measured brightness x0.84 on C1_2 and crushed 47's suit; 0.3 keeps the dark detail)
    let (ws, wh) = ((1.0 - l) * (1.0 - l), l * l);
    let sh = [-0.025, 0.010, 0.040]; let hi = [0.045, 0.015, -0.035];
    for i in 0..3 { c[i] = clamp01(c[i] + ws * sh[i] + wh * hi[i]); }
    (c[0], c[1], c[2])
}

unsafe fn fill_builtin() {
    let n = 32usize; LUT_N = 32;
    let lut = &mut *core::ptr::addr_of_mut!(LUT);
    for gi in 0..n { for bi in 0..n { for ri in 0..n {
        let k = (n - 1) as f32;
        let (r, g, b) = builtin(ri as f32 / k, gi as f32 / k, bi as f32 / k);
        let o = 4 * (gi * n * n + bi * n + ri);
        lut[o] = (r * 255.0 + 0.5) as u8; lut[o + 1] = (g * 255.0 + 0.5) as u8; lut[o + 2] = (b * 255.0 + 0.5) as u8;
        lut[o + 3] = 255;
    } } }
}

type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnReadFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;

/// LutFile (.bmp, uncompressed 24/32-bit, width N*N, height N) into LUT. False = not usable (built-in stays).
unsafe fn load_bmp() -> bool {
    let path = core::ptr::addr_of!(LUT_PATH) as *const u8;
    if *path == 0 { return false; }
    let k = module(b"kernel32.dll");
    let (cf, rf, ch) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"CloseHandle"));
    if cf == 0 || rf == 0 || ch == 0 { return false; }
    let h = (core::mem::transmute::<usize, FnCreateFileA>(cf))(path, 0x8000_0000, 1, 0, 3, 0x80, 0);
    if h == -1 { return false; }
    let buf = &mut *core::ptr::addr_of_mut!(FILE_BUF);
    let mut got = 0u32;
    let r = (core::mem::transmute::<usize, FnReadFile>(rf))(h, buf.as_mut_ptr(), buf.len() as u32, &mut got, 0);
    (core::mem::transmute::<usize, FnCloseHandle>(ch))(h);
    let got = got as usize;
    if r == 0 || got < 54 || buf[0] != b'B' || buf[1] != b'M' { return false; }
    let rd = |o: usize| u32::from_le_bytes([buf[o], buf[o + 1], buf[o + 2], buf[o + 3]]);
    let (off, w, hh) = (rd(10) as usize, rd(18) as i32, rd(22) as i32);
    let bpp = u16::from_le_bytes([buf[28], buf[29]]) as usize; let comp = rd(30);
    let (n, top_down) = (hh.unsigned_abs() as usize, hh < 0);
    if !(2..=32).contains(&n) || w as usize != n * n || !(bpp == 24 || bpp == 32) || !(comp == 0 || comp == 3) { return false; }
    let stride = (w as usize * bpp / 8 + 3) & !3;
    if off + stride * n > got { return false; }
    let lut = &mut *core::ptr::addr_of_mut!(LUT);
    for y in 0..n {                                  // image row 0 (top) = green 0; BMP stores bottom-up
        let src_row = if top_down { y } else { n - 1 - y };
        for x in 0..n * n {
            let s = off + src_row * stride + x * bpp / 8; let o = 4 * (y * n * n + x);
            lut[o] = buf[s + 2]; lut[o + 1] = buf[s + 1]; lut[o + 2] = buf[s]; lut[o + 3] = 255;
        }
    }
    LUT_N = n as i32;
    true
}

unsafe fn upload_lut() {
    if load_bmp() { LUT_FILE.store(1, SeqCst); } else { fill_builtin(); }
    let n = LUT_N;
    call!(BINDTEX, T2, 0x0DE1, LUT_TEX);
    call!(TEXIMG, TImg, 0x0DE1, 0, 0x1908, n * n, n, 0, 0x1908, 0x1401, core::ptr::addr_of!(LUT) as *const u8);
    for (p, v) in [(0x2801u32, 0x2601u32), (0x2800, 0x2601), (0x2802, 0x812F), (0x2803, 0x812F)] {
        call!(TEXPAR, T3, 0x0DE1, p, v);            // linear, clamp to edge
    }
}

// ---------------------------------------------------------------- the pass
type FnWindowFromDC = unsafe extern "system" fn(usize) -> usize;
type FnGetClientRect = unsafe extern "system" fn(usize, *mut i32) -> i32;
static mut WFDC: usize = 0;
static mut GCR: usize = 0;
static mut GCDC: usize = 0;

unsafe fn pass(mask: usize) {
    let ctx = call!(CURCTX, T0r);
    if ctx == 0 { return; }
    if ctx != CTX {                                  // new context: build everything again
        CTX = ctx; PROG = 0; TEX_W = 0; TEX_H = 0;
        OK_GL.store(0, SeqCst);
    }
    if OK_GL.load(SeqCst) == 2 { return; }
    // the window's client size (the frame may use a smaller viewport; the pass covers the whole back buffer)
    let dc = (core::mem::transmute::<usize, T0r>(GCDC))();
    let hwnd = (core::mem::transmute::<usize, FnWindowFromDC>(WFDC))(dc);
    let mut rc = [0i32; 4];
    if hwnd == 0 || (core::mem::transmute::<usize, FnGetClientRect>(GCR))(hwnd, rc.as_mut_ptr()) == 0 { return; }
    let (w, h) = (rc[2] - rc[0], rc[3] - rc[1]);
    if w < 16 || h < 16 { return; }

    call!(PUSHA, T1, 0x000F_FFFF);                   // GL_ALL_ATTRIB_BITS
    call!(PUSHCA, T1, 0x0000_0001);                  // GL_CLIENT_PIXEL_STORE_BIT
    if PROG == 0 {
        call!(PSTORE, T2, 0x0CF5, 4);                // GL_UNPACK_ALIGNMENT (RGBA rows anyway)
        call!(PSTORE, T2, 0x0CF2, 0); call!(PSTORE, T2, 0x0CF3, 0); call!(PSTORE, T2, 0x0CF4, 0);  // row length, skips
        if !build() { OK_GL.store(2, SeqCst); call!(POPCA, T0); call!(POPA, T0); return; }
        OK_GL.store(1, SeqCst);
    }
    for cap in [0x0B71u32, 0x0BE2, 0x0BC0, 0x0B60, 0x0B44, 0x0B50, 0x0C11, 0x0B90, 0x8037, 0x0BF2, 0x0B10] {
        call!(DIS, T1, cap);                         // depth, blend, alpha test, fog, cull, lighting, scissor, stencil,
    }                                                // polygon offset, logic op, (0x0B10 GL_POINT_SMOOTH: harmless)
    call!(CMASK, T4, 1, 1, 1, 1); call!(DMASK, T1, 0);
    call!(VIEWPORT, T4, 0, 0, w as u32, h as u32);
    call!(READBUF, T1, 0x0405);                      // GL_BACK
    call!(ACTTEX, T1, 0x84C1);                       // unit 1: the LUT
    call!(DIS, T1, 0x0DE1);
    call!(BINDTEX, T2, 0x0DE1, LUT_TEX);
    call!(ACTTEX, T1, 0x84C0);                       // unit 0: the frame
    call!(EN, T1, 0x0DE1);
    call!(BINDTEX, T2, 0x0DE1, SCENE_TEX);
    if w != TEX_W || h != TEX_H {
        call!(TEXIMG, TImg, 0x0DE1, 0, 0x1907, w, h, 0, 0x1907, 0x1401, core::ptr::null());
        for (p, v) in [(0x2801u32, 0x2600u32), (0x2800, 0x2600), (0x2802, 0x812F), (0x2803, 0x812F)] {
            call!(TEXPAR, T3, 0x0DE1, p, v);         // nearest: 1 texel = 1 pixel
        }
        TEX_W = w; TEX_H = h;
    }
    call!(COPYSUB, T8, 0x0DE1, 0, 0, 0, 0, 0, w as u32, h as u32);
    call!(USE, T1, PROG);
    let fr = FRAMES.fetch_add(1, SeqCst);
    let l = *core::ptr::addr_of!(LOCS);
    call!(U1I, T2, l[0] as u32, 0); call!(U1I, T2, l[1] as u32, 1);
    call!(U1F, TU1f, l[2], if mask & 1 != 0 { GRADE_K } else { 0.0 });
    call!(U1F, TU1f, l[3], if mask & 2 != 0 { GRAIN_K } else { 0.0 });
    call!(U1F, TU1f, l[4], (fr % 977) as f32);
    call!(U1F, TU1f, l[5], LUT_N as f32);
    call!(BEGIN, T1, 0x0007);                        // GL_QUADS, clip-space corners (the vertex shader skips matrices)
    for (u, v) in [(0.0f32, 0.0f32), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)] {
        call!(TC2, TFF, u, v); call!(V2, TFF, u * 2.0 - 1.0, v * 2.0 - 1.0);
    }
    call!(END, T0);
    call!(USE, T1, 0);
    call!(POPCA, T0);
    call!(POPA, T0);                                 // enables, viewport, masks, read buffer, units + bindings
}

/// Replaces the present function's glFinish (stdcall, no arguments): the pass, then the real glFinish.
unsafe extern "system" fn post_entry() {
    let m = MASK.load(SeqCst);
    if m != 0 && g(GPA) != 0 { pass(m); }
    let f = u32at(FINISH_SLOT);
    if f != 0 { (core::mem::transmute::<usize, T0>(f))(); }
}

// ---------------------------------------------------------------- settings + install
type FnGetPrivateProfileStringA = unsafe extern "system" fn(*const u8, *const u8, *const u8, *mut u8, u32, *const u8) -> u32;

fn env_num(name: &[u8]) -> Option<usize> {
    unsafe {
        let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
        let mut b = [0u8; 12];
        if ge == 0 || (core::mem::transmute::<usize, FnGetEnvA>(ge))(name.as_ptr(), b.as_mut_ptr(), 12) == 0 { return None; }
        let mut v = 0usize; for &c in b.iter() { if !c.is_ascii_digit() { break; } v = v * 10 + (c - b'0') as usize; }
        Some(v)
    }
}

/// Read [Post] from c47gfx.ini (worker thread, after api()).
pub(crate) unsafe fn setup(ini: *const u8) {
    let mut mask = 0usize;
    if let Some(gp) = GPPI {
        if *ini != 0 {
            let s = b"Post\0".as_ptr();
            if gp(s, b"ColorGrade\0".as_ptr(), 0, ini) != 0 { mask |= 1; }
            if gp(s, b"FilmGrain\0".as_ptr(), 0, ini) != 0 { mask |= 2; }
            GRADE_K = (gp(s, b"GradeStrength\0".as_ptr(), 100, ini).min(100)) as f32 / 100.0;
            GRAIN_K = (gp(s, b"GrainStrength\0".as_ptr(), 30, ini).min(100)) as f32 / 400.0;
            let gs = export(module(b"kernel32.dll"), b"GetPrivateProfileStringA");
            if gs != 0 {
                let mut name = [0u8; 120];
                let n = (core::mem::transmute::<usize, FnGetPrivateProfileStringA>(gs))(s, b"LutFile\0".as_ptr(),
                    b"\0".as_ptr(), name.as_mut_ptr(), 119, ini) as usize;
                if n > 0 {                               // relative to the plugin's folder
                    let p = core::ptr::addr_of_mut!(LUT_PATH) as *mut u8;
                    let mut i = 0usize; while i < 299 && *ini.add(i) != 0 { *p.add(i) = *ini.add(i); i += 1; }
                    while i > 0 && *p.add(i - 1) != b'\\' && *p.add(i - 1) != b'/' { i -= 1; }
                    for j in 0..n { if i + j < 298 { *p.add(i + j) = name[j]; } }
                    *p.add((i + n).min(298)) = 0;
                }
            }
        }
    }
    let mut want = mask != 0;
    if let Some(v) = env_num(b"C47GFX_POST\0") { mask = v & 3; want = true; }
    MASK.store(mask, SeqCst); WANT.store(want as usize, SeqCst);
    let u = module(b"user32.dll");
    WFDC = export(u, b"WindowFromDC"); GCR = export(u, b"GetClientRect");
}

/// Watcher tick (focus.rs, every 10 ms): patch each new copy of RenderOpenGL.
pub(crate) unsafe fn tick() {
    if WANT.load(SeqCst) == 0 { return; }
    let b = module(b"renderopengl.dll");
    if b == 0 || PATCHED.load(SeqCst) == b { return; }
    if WFDC == 0 || GCR == 0 || !load11() { return; }
    GCDC = export(module(b"opengl32.dll"), b"wglGetCurrentDC");
    if GCDC == 0 { return; }
    let site = rl(SITE, RGL_PREF, b);
    let iat = rl(GLFINISH_IAT, RGL_PREF, b);
    let p = site as *const u8;
    if *p != 0xff || *p.add(1) != 0x15 || u32at(site + 2) != iat { PATCHED.store(b, SeqCst); return; }  // unknown build
    FINISH_SLOT = iat;
    ENTRY_CELL = post_entry as usize;
    let mut old = 0u32;
    let vp = VPROT.unwrap();
    if vp((site + 2) as *mut u8, 4, 0x40, &mut old) == 0 { return; }
    ((site + 2) as *mut u32).write_volatile(core::ptr::addr_of!(ENTRY_CELL) as u32);   // aligned: one atomic store
    vp((site + 2) as *mut u8, 4, old, &mut old);
    if FLUSH != 0 { let f: FnFlushIC = core::mem::transmute(FLUSH); f(-1, site as *const u8, 6); }
    PATCHED.store(b, SeqCst);
}

/// Test export: 1 patched (this RenderOpenGL) | 2 program built | 4 program failed | 8 LutFile loaded |
/// mask << 4 | frames drawn << 8.
#[no_mangle]
pub extern "system" fn c47gfx_post() -> usize {
    unsafe {
        let b = module(b"renderopengl.dll");
        let patched = b != 0 && PATCHED.load(SeqCst) == b && u32at(rl(SITE, RGL_PREF, b) + 2) == core::ptr::addr_of!(ENTRY_CELL) as usize;
        let ok = OK_GL.load(SeqCst);
        (patched as usize) | if ok == 1 { 2 } else if ok == 2 { 4 } else { 0 } | (LUT_FILE.load(SeqCst) << 3)
            | (MASK.load(SeqCst) << 4) | (FRAMES.load(SeqCst).min(0xff_ffff) << 8)
    }
}
/// Test export: set the effect mask (1 grade, 2 grain) at run time; returns the old one.
#[no_mangle]
pub extern "system" fn c47gfx_post_set(mask: usize) -> usize { MASK.swap(mask & 3, SeqCst) }
