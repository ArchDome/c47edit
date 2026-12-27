//! c47gfx: post-processing pass (colour grading LUT + film grain) on the finished 3D scene, before the HUD is drawn.
//!
//! Where (1), the pass: device vtable slot 0x30 BeginView(camera, clear) 0xfb98a40 is hooked (one aligned store in
//! the vtable 0xfb9f340). The pass runs at the first top-level view whose camera has no depth test (camera +0xbd: the
//! HUD) after a 3D view: the scene and its depth buffer are complete, no HUD / text yet, so they stay ungraded.
//! Frames with no 3D view (laptop, loading) get no pass, nor does the main menu (its scene draws a depth-tested 3D
//! view; c47menu reports "no level": c47gfx_post_menu). See begin_view.
//! Where (2), the fallback + frame end: RenderOpenGL's present function 0xfb748f0 does
//!   call [eax+0x90] (make the device context current) ; call [glFinish] (0xfb74902, ff 15 <IAT 0xfb9f1b0>) ;
//!   SwapBuffers(device+0x12d) ; call [edx+0x94].
//! The operand of that `call [glFinish]` (0xfb74904, 4-byte aligned) is pointed at a cell of ours holding
//! post_entry: one aligned u32 write, so the watcher thread can do it while the game renders. post_entry runs the pass
//! for 3D frames that had no HUD view, then calls the real glFinish. The IAT is left alone, so the test harness's
//! SwapBuffers capture (tools/re/headless.py _install_glcap) still runs after us and its screenshots include the
//! effect. RenderOpenGL is reloaded on a driver / size switch: the watcher re-patches the new copy.
//! How: the frame (back buffer) and, for AO, its depth buffer are copied into textures (glCopyTexSubImage2D), then
//! a few full-screen quads with GLSL 1.10 programs (GL 2.0 entry points via wglGetProcAddress, in the game's legacy
//! context) render through one FBO (GL 3.0) into textures of ours and finally the back buffer:
//!   AO (half size, from depth: normal from the depth neighbours + 12 spiral samples on a 4x4 ordered rotation
//!   pattern, faded out with distance, then a depth-aware 9x9 blur)
//!   -> bloom (bright pass at 1/4 size, two separable gaussian blurs) -> composite (scene x AO, + bloom as a screen
//!   blend, colour grade LUT, grain) -> FXAA (+ grain) when on.
//! All GL state is saved with glPushAttrib / glPushClientAttrib and restored (the renderer caches texture state, e.g.
//! the active unit 0xfbbd64b); the FBO binding goes back to 0. No GL 2.0 (or a shader error): the pass is skipped, the
//! game looks original. No FBOs: only grade + grain. AO needs the pass before the HUD (it reads the 3D view's
//! projection and viewport there; letterboxed scenes work); world units are ~cm (near 5, far 6000..12000).
//! Settings (c47gfx.ini [Post], all default OFF = original graphics; without any effect on, nothing is patched):
//!   ColorGrade=0|1, GradeStrength=0..200 (100; above 100 = mix(c, lut(c), k) extrapolated, clamped), LutFile=<bmp next to the plugin> (empty = built-in grade),
//!   FilmGrain=0|1, GrainStrength=0..100 (30),
//!   Bloom=0|1, BloomStrength=0..100 (60), BloomThreshold=0..95 (50, brightest channel in %),
//!   Antialias=0|1 (FXAA),
//!   AmbientOcclusion=0|1, AOStrength=0..100 (70), AORadius=10..400 (100 = 64 units, about 64 cm).
//!   AODistance=0..500 (40, metres: AO fades out from 35 % of it and is gone at it; 0 = no fade, playtest 034 shimmer).
//!   FogFollowsGrade=0|1 (1): the level's distance fog colour shifts with the grade strength (fog_follow; Colombia only).
//!   Sharpen=0|1 (SharpenStrength 0..100, 40: after FXAA), Vignette=0|1 (VignetteStrength 0..100, 35),
//!   LevelGrade=0|1 (the built-in grade follows the chapter c47menu reports: modern.rs -> c47gfx_post_level),
//!   Preset=0|1|2 (1 = Modern: grade + FXAA + sharpen + vignette + LevelGrade; 2 = Custom, written by the options page).
//!   LutFile0..LutFile5=<bmp> (per chapter: 0 Training, 1 Hong Kong, 2 Rotterdam, 3 Budapest, 4 Colombia, 5 Sanitarium;
//!   used with LevelGrade / Modern, relative to the plugin's folder, e.g. grades\c1.bmp). With LevelGrade the chapter's
//!   file wins, then LutFile, then the built-in per-chapter tones(). Made by tools/grade/ (tasks/notes/color-grade.md).
//!   LutFile: an uncompressed 24/32-bit .bmp in the usual "LUT strip" layout (ReShade LUT.png saved as BMP): N slices
//!   of N x N side by side (width N*N, height N, N = 2..32), red across a slice, green down, blue across slices.
//!   CRT=0|1|2|3 (experiment, default 0 = off): 1 Clean monitor (scanlines), 2 Arcade (scanlines + aperture mask +
//!   slight curvature + glow), 3 Old TV (stronger curve, mask and glow). Mask bit 0x800; FXAA is skipped while it is
//!   on (it would smear the mask); the glow reuses the bloom blur. Scanlines: a virtual ~270-line raster, at least
//!   3 screen pixels a line. Test / tuning: c47gfx_post_crt(n) (preset), c47gfx_post_crt_param(i, v) (0..100).
//!   CrtOnHud=0|1 (default 1, owner playtest 022): with a CRT preset on, the CRT runs on the WHOLE finished frame -
//!   HUD and c47menu's overlays included - instead of before the HUD: the pre-HUD pass leaves the CRT out, and a
//!   CRT-only pass runs at the frame's end. c47menu calls c47gfx_post_crt_frame() from its SwapBuffers hook after its
//!   overlays are drawn; without c47menu (never called) it runs at present (glFinish) instead. Laptop / menu frames
//!   (no 3D view) get none, as before. Runtime: c47gfx_post_crt_hud(0|1).
//!   FocusLook=0|1|2|3 (default 1; owner 12-23 "a cool tint with extra motion blur, look at Hitman: Absolution"): while
//!   bullet time runs (c47menu slowmo.rs calls c47gfx_post_focus(1) / (0) as it starts / ends) the scene fades over
//!   FocusFadeMs (200) into a cool, drained look: desaturation, a blue/teal tint, a darker vignette, a trail (each
//!   frame mixed with the last finished one: the history texture TEX[7], copied from the back buffer after the
//!   pass; blended over the finished frame LAST, after vignette / CRT / grain / FXAA, so it never feeds them back
//!   into themselves - review 12-23; P_TRAIL) and, in some variants, a zoom blur toward the view centre. 1 Cool (default), 2 Drained (Absolution-like:
//!   darker, nearly grey, zoom blur), 3 Dream (light tint, long trail, strong zoom blur). 0 = off. It needs nothing
//!   else on: with FocusLook > 0 the pass is patched in, and runs only on frames where the look is fading or on.
//!   Test / tuning: c47gfx_post_focus(v) (0 off, 1 on, 2 on at once, 3 off at once; returns state),
//!   c47gfx_post_focus_variant(n).
//! Test hooks: env C47GFX_POST=<mask> (1 grade, 2 grain, 4 bloom, 8 FXAA, 16 AO, 0x40 show the AO buffer, 0x80 run at
//! present) overrides the ini and patches even with mask 0; exports c47gfx_post() (state), c47gfx_post_count(i),
//! c47gfx_post_set(mask) and c47gfx_post_param(i, v) (tools/tests/test_post_*.py).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const RGL_PREF: usize = 0x0fb7_0000;
const SITE: usize = 0x0fb7_4902;                 // ff 15 <glFinish IAT> in the present function 0xfb748f0
const GLFINISH_IAT: usize = 0x0fb9_f1b0;
const VT_BEGINVIEW: usize = 0x0fb9_f340 + 0x30;  // device vtable slot 0x30: BeginView(camera, clear) 0xfb98a40
const BEGINVIEW: usize = 0x0fb9_8a40;

static MASK: AtomicUsize = AtomicUsize::new(0);  // 1 colour grade, 2 film grain
// The Focus look (bullet time; see the header). FOCUS_BIT is never in MASK: eff_mask adds it while the look shows.
const FOCUS_BIT: usize = 0x1000;
static FOCUS_VAR: AtomicUsize = AtomicUsize::new(0); // [Post] FocusLook: 0 off, 1..3 the variant
static FOCUS_ON: AtomicUsize = AtomicUsize::new(0);  // c47menu: bullet time runs
static FOCUS_FRAMES: AtomicUsize = AtomicUsize::new(0);   // tests: passes drawn with the look
static mut FOCUS_K: f32 = 0.0;                   // the look's amount now, 0..1 (fades)
static mut FOCUS_FADE_MS: f32 = 200.0;
static mut FOCUS_T: u32 = 0;                     // GetTickCount at the last fade step
static mut FOCUS_GTC: usize = 0;
static mut HIST_FRESH: bool = false;             // the history texture holds last frame's finished image
static HISTFIX: AtomicUsize = AtomicUsize::new(1);   // tests (mutation proof, env C47GFX_FOCUS_HISTFIX=0): the pre-a4f75b37
                                                     // behaviour, the CRT-only HUD pass clears the history (no trail with a CRT)
static TRAIL_LAST: AtomicUsize = AtomicUsize::new(1);  // tests (mutation proof, env C47GFX_FOCUS_TRAILLAST=0): the trail
                                                       // inside the composite, before vignette / CRT / grain (the 4fbcd268 order)
static TRAIL_OVR: AtomicUsize = AtomicUsize::new(usize::MAX);  // tests: the trail in percent instead of the variant's (MAX = none)
static FOCUS_TRAIL: AtomicUsize = AtomicUsize::new(0);   // tests: passes drawn with the look AND a trail (history was fresh)
/// Variants 1..3: desaturation, trail (mix with the last frame), zoom blur, tint (multiplier), vignette.
const FOCUS_PRESETS: [[f32; 7]; 3] = [
    [0.60, 0.45, 0.25, 0.70, 0.94, 1.22, 0.45],  // 1 Cool: teal-blue, most colour gone, a short trail, a hint of zoom
    [0.78, 0.30, 0.5, 0.74, 0.92, 1.10, 0.65],   // 2 Drained: nearly grey and dark at the edges, light zoom blur
    [0.25, 0.62, 1.0, 0.86, 1.00, 1.12, 0.20],   // 3 Dream: light tint, long trail, strong zoom blur
];
static WANT: AtomicUsize = AtomicUsize::new(0);  // patch at all (an effect on in the ini, or the test env)
static PATCHED: AtomicUsize = AtomicUsize::new(0);   // RenderOpenGL base we patched
static OK_GL: AtomicUsize = AtomicUsize::new(0); // 1 program built, 2 failed (no GL 2.0 / shader error)
static LUT_FILE: AtomicUsize = AtomicUsize::new(0);
static FRAMES: AtomicUsize = AtomicUsize::new(0);
static PRE_HUD: AtomicUsize = AtomicUsize::new(0);   // frames whose pass ran before the HUD (BeginView hook)
static HOOKED: AtomicUsize = AtomicUsize::new(0);    // RenderOpenGL base whose BeginView slot we hooked
static mut ORIG_BV: usize = 0;
static mut SCENE: bool = false;                  // a top-level 3D (depth-tested) view began this frame
static mut DONE: bool = false;                   // the pass already ran this frame
static mut GRADE_K: f32 = 1.0;
static mut GRAIN_K: f32 = 0.075;
static mut BLOOM_K: f32 = 0.60;
static mut BLOOM_T: f32 = 0.50;
static mut AO_K: f32 = 0.70;
static mut SHARP_K: f32 = 0.40;                  // SharpenStrength 40 -> k
static mut VIG_K: f32 = 0.35;
static HAZE_BLACK: AtomicUsize = AtomicUsize::new(0);   // c47menu: this level's haze fades to black (C2_1, playtest 030)
static mut HAZE_K: f32 = 0.50;                   // DepthHaze strength (mask 0x200)
static mut TONE_K: f32 = 0.50;                   // Tonemap strength (mask 0x400)
const CRT_BIT: usize = 0x800;
static mut CRT_P: [f32; 4] = [0.0; 4];           // CRT: scanlines, aperture mask, curvature, glow (0..1)
static CRT_N: AtomicUsize = AtomicUsize::new(0);   // the CRT preset in use (0 off; c47menu's Ctrl+F8 cycles)
static CRT_HUD: AtomicUsize = AtomicUsize::new(1);        // ini [Post] CrtOnHud (default on): the CRT after the HUD
static CRT_PENDING: AtomicUsize = AtomicUsize::new(0);    // this frame wants its CRT-only pass at the frame's end
static CRT_MENU: AtomicUsize = AtomicUsize::new(0);       // c47menu calls c47gfx_post_crt_frame (it runs the end pass)
static CRT_END: AtomicUsize = AtomicUsize::new(0);        // tests: end-of-frame CRT passes run
// CRT presets (ini [Post] CRT=1..3): Clean monitor, Arcade, Old TV
const CRT_PRESETS: [[f32; 4]; 3] = [[0.35, 0.0, 0.0, 0.10], [0.55, 0.30, 0.10, 0.30], [0.45, 0.25, 0.22, 0.45]];
static LEVEL_MODE: AtomicUsize = AtomicUsize::new(0);   // LevelGrade: the built-in grade follows the chapter (c47menu reports it)
static CH_WANT: AtomicUsize = AtomicUsize::new(0);      // chapter 1..5 of the running level, 0 = unknown
static CH_BUILT: AtomicUsize = AtomicUsize::new(0);     // chapter the built-in LUT was filled for
static mut AO_CONTACT: f32 = 0.0;                 // AOContact 0..100: extra darkening right where things touch (the nearest AO samples)
static mut AO_R: f32 = 64.0;                     // view-space units at AORadius=100 (world units ~ cm: near 5, far 12000)
static AO_RAN: AtomicUsize = AtomicUsize::new(0);    // the last pass drew AO
static NO_LEVEL: AtomicUsize = AtomicUsize::new(0);  // c47menu: no level running (main menu): no pass, like the other 2D UI
// Fog follows the grade (playtest 034: "as I adjust the color grade the fog color shifts too"). See fog_follow.
static FOG_FOLLOW: AtomicUsize = AtomicUsize::new(1);    // ini [Post] FogFollowsGrade (default 1)
static FOG_CAM: AtomicUsize = AtomicUsize::new(0);       // the camera whose colour we track
static FOG_STOCK: AtomicUsize = AtomicUsize::new(0);     // its own colour (packed 0xRRGGBB), as the engine set it
static FOG_SET: AtomicUsize = AtomicUsize::new(usize::MAX);   // the colour we last wrote there (MAX = none)
static FOG_SEEN: AtomicUsize = AtomicUsize::new(0);      // tests: 3D views the fog code looked at
/// Fog colour shift per chapter at GradeStrength 100 (r, g, b added to the level's own fog colour; 200 % = twice).
/// Chapter 4 Colombia: C4_1..C4_3 stock (36, 42, 28) -> (42, 66, 35) at 100 %, (48, 90, 42) at 200 %
/// (playtest 032 had a fixed (46, 82, 40) baked into the levels; 034: "a little too green").
const FOG_SHIFT: [[i32; 3]; 6] = [[0; 3], [0; 3], [0; 3], [0; 3], [6, 24, 7], [0; 3]];
/// AO distance fade (ini [Post] AODistance, metres, default 40; 0 = no fade): AO is full up to 35 % of it and gone at it.
static mut AO_FADE: f32 = 4000.0;
static mut AO_LEGACY: f32 = 0.0;                 // tests: 1 = the pre-034 AO (white-noise rotation, no bias, no fade)
static mut FINISH_SLOT: usize = 0;
static mut ENTRY_CELL: usize = 0;                // the call's new operand points here
// LUT files: 0..5 = LutFile0..LutFile5 (per chapter, used with LevelGrade), 6 = LutFile (every level). Empty = none.
const LUT_ANY: usize = 6;
static mut LUT_PATHS: [[u8; 300]; 7] = [[0; 300]; 7];
static LUT_RELOAD: AtomicUsize = AtomicUsize::new(0);  // a path changed at run time (c47gfx_post_lut): upload again

// ---------------------------------------------------------------- GL entry points
const NAMES11: [&[u8]; 24] = [b"glPushAttrib\0", b"glPopAttrib\0", b"glPushClientAttrib\0", b"glPopClientAttrib\0",
    b"glEnable\0", b"glDisable\0", b"glGenTextures\0", b"glBindTexture\0", b"glTexImage2D\0", b"glTexParameteri\0",
    b"glCopyTexSubImage2D\0", b"glViewport\0", b"glBegin\0", b"glEnd\0", b"glTexCoord2f\0", b"glVertex2f\0",
    b"glColorMask\0", b"glDepthMask\0", b"glReadBuffer\0", b"glPixelStorei\0", b"wglGetCurrentContext\0",
    b"wglGetProcAddress\0", b"glGetFloatv\0", b"glBlendFunc\0"];
const NAMES20: [&[u8]; 21] = [b"glCreateShader\0", b"glShaderSource\0", b"glCompileShader\0", b"glGetShaderiv\0",
    b"glCreateProgram\0", b"glAttachShader\0", b"glLinkProgram\0", b"glGetProgramiv\0", b"glUseProgram\0",
    b"glGetUniformLocation\0", b"glUniform1i\0", b"glUniform1f\0", b"glActiveTexture\0", b"glUniform2f\0",
    b"glUniform4f\0", b"glGetShaderInfoLog\0",
    // GL 3.0 / ARB_framebuffer_object (optional: without them bloom, AO and FXAA are skipped)
    b"glGenFramebuffers\0", b"glBindFramebuffer\0", b"glFramebufferTexture2D\0", b"glCheckFramebufferStatus\0",
    b"glDeleteProgram\0"];
const PUSHA: usize = 0; const POPA: usize = 1; const PUSHCA: usize = 2; const POPCA: usize = 3; const EN: usize = 4;
const DIS: usize = 5; const GENTEX: usize = 6; const BINDTEX: usize = 7; const TEXIMG: usize = 8; const TEXPAR: usize = 9;
const COPYSUB: usize = 10; const VIEWPORT: usize = 11; const BEGIN: usize = 12; const END: usize = 13;
const TC2: usize = 14; const V2: usize = 15; const CMASK: usize = 16; const DMASK: usize = 17; const READBUF: usize = 18;
const PSTORE: usize = 19; const CURCTX: usize = 20; const GPA: usize = 21; const GETF: usize = 22;
const BLENDF: usize = 23;
const B20: usize = 24;
const CSH: usize = B20; const SSRC: usize = B20 + 1; const COMP: usize = B20 + 2; const GSHIV: usize = B20 + 3;
const CPROG: usize = B20 + 4; const ATT: usize = B20 + 5; const LINK: usize = B20 + 6; const GPROGIV: usize = B20 + 7;
const USE: usize = B20 + 8; const ULOC: usize = B20 + 9; const U1I: usize = B20 + 10; const U1F: usize = B20 + 11;
const ACTTEX: usize = B20 + 12; const U2F: usize = B20 + 13; const U4F: usize = B20 + 14; const SHLOG: usize = B20 + 15;
const GENFB: usize = B20 + 16; const BINDFB: usize = B20 + 17; const FBTEX: usize = B20 + 18; const FBSTAT: usize = B20 + 19;
static mut G: [usize; 48] = [0; 48];
unsafe fn g(i: usize) -> usize { core::ptr::addr_of!(G).cast::<usize>().add(i).read() }

type T0 = unsafe extern "system" fn();
type T0r = unsafe extern "system" fn() -> usize;
type T1 = unsafe extern "system" fn(u32);
type T1r = unsafe extern "system" fn(u32) -> u32;
type T2 = unsafe extern "system" fn(u32, u32);
type T3 = unsafe extern "system" fn(u32, u32, u32);
type T4 = unsafe extern "system" fn(u32, u32, u32, u32);
type T5 = unsafe extern "system" fn(u32, u32, u32, u32, u32);
type T8 = unsafe extern "system" fn(u32, u32, u32, u32, u32, u32, u32, u32);
type TImg = unsafe extern "system" fn(u32, i32, i32, i32, i32, i32, u32, u32, *const u8);
type TFF = unsafe extern "system" fn(f32, f32);
type TGen = unsafe extern "system" fn(i32, *mut u32);
type TGpa = unsafe extern "system" fn(*const u8) -> usize;
type TSrc = unsafe extern "system" fn(u32, i32, *const *const u8, *const i32);
type TIv = unsafe extern "system" fn(u32, u32, *mut i32);
type TLoc = unsafe extern "system" fn(u32, *const u8) -> i32;
type TU1f = unsafe extern "system" fn(i32, f32);
type TU2f = unsafe extern "system" fn(i32, f32, f32);
type TU4f = unsafe extern "system" fn(i32, f32, f32, f32, f32);
type TGetF = unsafe extern "system" fn(u32, *mut f32);
type TLog = unsafe extern "system" fn(u32, i32, *mut i32, *mut u8);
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
/// GL 2.0 entry points (need a current context). False if the driver has no GLSL. FBO_OK: the GL 3.0 framebuffer
/// entry points are there too.
unsafe fn load20() -> bool {
    FBO_OK = true;
    for (i, n) in NAMES20.iter().enumerate() {
        let a = call!(GPA, TGpa, n.as_ptr());
        if a < 0x10000 || a == usize::MAX {
            if i < 16 { return false; }
            if i < 20 { FBO_OK = false; }
            continue;
        }
        (core::ptr::addr_of_mut!(G) as *mut usize).add(B20 + i).write(a);
    }
    true
}

// ---------------------------------------------------------------- the shaders
// All passes draw one full-screen quad (clip-space corners, the vertex shader skips the matrices) into either a
// texture of ours (FBO) or the back buffer. GLSL 1.10 (the game's legacy context).
static VS: &[u8] = b"varying vec2 uv;\nvoid main() { uv = gl_MultiTexCoord0.xy; gl_Position = gl_Vertex; }\n\0";
// shared by the passes (prepended)
static COMMON: &[u8] = b"varying vec2 uv;
uniform vec2 px;
uniform float grain;
uniform float seed;
uniform vec4 proj;
uniform vec4 vp;                 /* the 3D view's viewport in uv: x, y, width, height */
uniform float sharpk;
uniform float vigk;
float hash(vec2 p) {
    p = fract(p * vec2(0.1031, 0.1030));
    p += dot(p, p.yx + 33.33);
    return fract((p.x + p.y) * p.x);
}
float luma(vec3 c) { return dot(c, vec3(0.299, 0.587, 0.114)); }
vec3 add_grain(vec3 c) {
    if (grain <= 0.0) return c;
    float l = luma(c);
    vec2 p = floor(gl_FragCoord.xy);
    float r = hash(p + vec2(seed * 7.13, seed * 3.71)) + hash(p.yx + vec2(seed * 1.93, seed * 9.31)) - 1.0;
    return c + r * grain * (0.35 + 2.6 * l * (1.0 - l));
}
vec3 sharpen(sampler2D t, vec3 c) {
    if (sharpk <= 0.0) return c;
    vec3 b = 0.25 * (texture2D(t, uv + px * vec2(1.0, 0.0)).rgb + texture2D(t, uv - px * vec2(1.0, 0.0)).rgb
                   + texture2D(t, uv + px * vec2(0.0, 1.0)).rgb + texture2D(t, uv - px * vec2(0.0, 1.0)).rgb);
    return c + (c - b) * sharpk;
}
vec3 vignette(vec3 c) {
    if (vigk <= 0.0) return c;
    vec2 q = ((uv - vp.xy) / vp.zw - 0.5) * vec2(1.0, 0.85);
    float v = smoothstep(0.22, 0.70, length(q));
    return c * (1.0 - vigk * v * v);
}
/* view-space distance from a depth-buffer value: glFrustum's z_ndc = -P10 - P14 / z_eye (proj = P0, P5, P10, P14) */
float lin(float d) { return proj.w / ((d * 2.0 - 1.0) + proj.z); }
\n\0";
// 0: the composite: AO, bloom (screen blend), colour grade, grain (when FXAA doesn't follow)
static FS_FINAL: &[u8] = b"uniform sampler2D scene;
uniform sampler2D lut;
uniform sampler2D bloom;
uniform sampler2D ao;
uniform float grade;
uniform float n;
uniform float bloomk;
uniform float aok;
uniform float showao;
uniform sampler2D depth;
uniform float hazek;
uniform float hazeblack;
uniform float tonek;
uniform vec4 crt;                /* CRT: x scanlines, y aperture mask, z curvature, w glow (0 = off) */
uniform sampler2D hist;          /* the last finished frame (Focus trail) */
uniform vec4 focus;              /* Focus look: x amount (0 = off), y desaturation, z trail, w zoom blur */
uniform vec4 focus2;             /* its tint (rgb multiplier) and vignette (a) */
/* Focus zoom blur: the scene sampled along the line to the view centre (a rush toward the middle of the screen) */
vec3 focus_zoom(vec3 c, vec2 t) {
    vec2 dv = (t - (vp.xy + vp.zw * 0.5)) * focus.w * 0.05;
    vec3 s = c;
    for (int i = 1; i < 6; i++) s += texture2D(scene, t - dv * (float(i) / 5.0)).rgb;
    return mix(c, s / 6.0, focus.x);
}
/* Focus colour: drained, tinted cool, darker edges; then mixed with the last frame (the trail) */
vec3 focus_look(vec3 c, vec2 t) {
    vec3 g = mix(c, vec3(luma(c)), focus.y) * focus2.rgb;
    vec2 q = ((t - vp.xy) / vp.zw - 0.5) * vec2(1.0, 0.85);
    g *= 1.0 - focus2.a * smoothstep(0.20, 0.72, length(q));
    c = mix(c, g, focus.x);
    if (focus.z > 0.0) c = mix(c, texture2D(hist, t).rgb, focus.z * focus.x);
    return c;
}
/* barrel curvature: the screen bulges, the corners round off; returns the uv to sample (outside -> < 0) */
vec2 crt_warp(vec2 t) {
    if (crt.z <= 0.0) return t;
    vec2 q = (t - vp.xy) / vp.zw * 2.0 - 1.0;
    q *= 1.0 + crt.z * 0.5 * vec2(q.y * q.y, q.x * q.x);
    if (abs(q.x) > 1.0 || abs(q.y) > 1.0) return vec2(-1.0);
    return (q * 0.5 + 0.5) * vp.zw + vp.xy;
}
vec3 crt_apply(vec3 c, vec2 t) {
    vec2 q = (t - vp.xy) / vp.zw;
    if (crt.x > 0.0) {
        float lines = min(270.0, vp.w / px.y / 3.0);
        float s = 0.5 + 0.5 * cos(6.2831853 * (q.y * lines));
        s = pow(s, mix(2.2, 0.7, clamp(luma(c) * 1.4, 0.0, 1.0)));     /* bright lines bloom wider, like a real beam */
        c *= mix(1.0, s, crt.x) * (1.0 + 0.55 * crt.x);
    }
    if (crt.y > 0.0) {
        float k = mod(floor(gl_FragCoord.x), 3.0);
        vec3 m = vec3(1.0 - crt.y);
        if (k < 0.5) m.r = 1.0; else if (k < 1.5) m.g = 1.0; else m.b = 1.0;
        c *= m / (1.0 - 2.0 * crt.y / 3.0);
    }
    if (crt.z > 0.0) {                                   /* the tube's dark rounded corners */
        vec2 e = min(q, 1.0 - q) * vp.zw / max(vp.z, vp.w);
        c *= smoothstep(0.0, 0.02 + 0.05 * crt.z, min(e.x, e.y));
    }
    return c;
}
/* depth haze: distance fades toward a cool grey-blue (units ~ cm: it starts at 5 m, strength 1 = 50% at about 30 m); the sky (depth 1) is left alone */
vec3 haze(vec3 c) {
    if (hazek <= 0.0) return c;
    float d = texture2D(depth, uv).r;
    if (d > 0.99995) return c;
    float z = lin(d);
    float f = (1.0 - exp(-hazek * max(z - 500.0, 0.0) / 4300.0)) * 0.85;
    vec3 col = mix(vec3(luma(c)), vec3(0.62, 0.69, 0.79), 0.65) * 0.55 + vec3(0.30, 0.32, 0.36);
    col = mix(col, vec3(0.0), hazeblack);
    return mix(c, col, f);
}
/* tonemap: Reinhard-style highlight compression, strength tonek (0.5 = default). The curve c*(1+k/2)/(1+k*c) leaves the
   mid-tones (about 0.5) where they are and pulls the highlights down (1 -> (1+k/2)/(1+k)); black stays black. */
vec3 tonemap(vec3 c) {
    if (tonek <= 0.0) return c;
    float k = 0.8 * tonek;
    c = clamp(c, 0.0, 1.0);
    return c * (1.0 + 0.5 * k) / (1.0 + k * c);
}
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
void main() {
    vec2 t = crt_warp(uv);
    if (t.x < 0.0) { gl_FragColor = vec4(0.0, 0.0, 0.0, 1.0); return; }
    vec3 c = crt.z > 0.0 ? texture2D(scene, t).rgb : sharpen(scene, texture2D(scene, uv).rgb);
    if (focus.x > 0.0 && focus.w > 0.0) c = focus_zoom(c, t);
    if (aok > 0.0) {
        float o = texture2D(ao, t).r;
        if (showao > 0.0) c = vec3(o); else c *= mix(1.0, o, aok);
    }
    if (bloomk > 0.0) c = 1.0 - (1.0 - c) * (1.0 - clamp(texture2D(bloom, t).rgb * bloomk, 0.0, 1.0));
    if (crt.w > 0.0) c += texture2D(bloom, t).rgb * crt.w;                    /* CRT glow: phosphor halo */
    c = haze(c);
    c = tonemap(c);
    if (grade > 0.0) c = clamp(mix(c, lookup(clamp(c, 0.0, 1.0)), grade), 0.0, 1.0);   /* grade > 1: extrapolated */
    if (focus.x > 0.0) c = focus_look(c, t);
    if (crt.x > 0.0 || crt.y > 0.0 || crt.z > 0.0) c = crt_apply(c, t);
    gl_FragColor = vec4(clamp(add_grain(vignette(c)), 0.0, 1.0), 1.0);
}
\0";
// 1: ambient occlusion (half resolution) from the depth buffer alone: normal from the depth neighbours, then 12
// samples on a per-pixel rotated spiral within `radius` (view units) on screen, each occluding by how far it rises
// above the surface (cosine), fading with distance ("Alchemy" / HBAO-like).
static FS_AO: &[u8] = b"uniform sampler2D depth;
uniform float radius;
uniform float contact;
uniform float fade;              /* AODistance in view units: AO full up to 35 % of it, gone at it (0 = no fade) */
uniform float legacy;            /* tests only (c47gfx_post_param 13): the AO as it was before playtest 034 */
vec3 pos(vec2 t) {
    float z = lin(texture2D(depth, t).r);
    return vec3(((t - vp.xy) / vp.zw * 2.0 - 1.0) * z / proj.xy, z);
}
/* 4x4 ordered (Bayer) index 0..15 of a pixel: 2x2 Bayer [[0,2],[3,1]] of the low bit, x4 plus the same of the next bit */
float bayer4(vec2 f) {
    vec2 a = mod(f, 4.0), lo = mod(a, 2.0), hi = floor(a * 0.5);
    return 4.0 * mod(2.0 * lo.x + 3.0 * lo.y, 4.0) + mod(2.0 * hi.x + 3.0 * hi.y, 4.0);
}
void main() {
    /* this pass is half size: its pixel centre uv lies exactly on the border of two full-size depth texels, and the
       nearest-filtered depth then rounds to either side by row / column (float error), so p and a neighbour could be
       the same texel (slope 0): wrong normals in regular screen-fixed lines (playtest 016: dark horizontal bands).
       c = the centre of full-size texel 2i: p and its neighbours are always distinct, exact texels. */
    vec2 c = (floor(gl_FragCoord.xy) * 2.0 + 0.5) * px;
    float d = texture2D(depth, c).r;
    vec2 q = (c - vp.xy) / vp.zw;
    if (d > 0.99995 || q.x < 0.0 || q.y < 0.0 || q.x > 1.0 || q.y > 1.0) { gl_FragColor = vec4(1.0); return; }
    vec3 p = pos(c);
    /* playtest 034 (shimmering static far away, C4_1): far off, the 12 samples fall within a few pixels of sub-pixel
       foliage and 24-bit depth steps, so the AO there is noise that changes with every small camera move. It fades out
       with distance (fade) and as its screen radius shrinks to a few pixels (was a hard cut at 1.5 px: popping). */
    float fd = fade > 0.0 && legacy <= 0.0 ? 1.0 - smoothstep(0.35 * fade, fade, p.z) : 1.0;
    float sr = min(radius * proj.x * 0.5 * vp.z / p.z, 0.12);
    fd *= legacy > 0.0 ? step(1.5, sr / px.x) : smoothstep(2.0, 6.0, sr / px.x);
    if (fd <= 0.0) { gl_FragColor = vec4(1.0); return; }
    vec3 r = pos(c + vec2(px.x, 0.0)) - p, l = p - pos(c - vec2(px.x, 0.0));
    vec3 u = pos(c + vec2(0.0, px.y)) - p, w = p - pos(c - vec2(0.0, px.y));
    vec3 dx = abs(r.z) < abs(l.z) ? r : l;
    vec3 dy = abs(u.z) < abs(w.z) ? u : w;
    vec3 nrm = normalize(cross(dx, dy));
    if (dot(nrm, p) > 0.0) nrm = -nrm;
    /* sample rotation + radial offset: a 4x4 ordered pattern (was white noise per pixel). The 9x9 blur (sigma 2 AO
       texels) removes a 4-pixel period almost completely (gain ~0.007), white noise it only halves: the leftover was
       a fixed screen-space grain the surfaces slid under ('a flat shadow texture that shimmers', playtest 034). */
    float b = bayer4(floor(gl_FragCoord.xy));
    float a0 = legacy > 0.0 ? hash(floor(gl_FragCoord.xy)) * 6.2832 : (b + 0.5) * 0.3926991;
    float j = mod(b * 7.0, 16.0) / 16.0;
    /* beyond 10 m a sample's height above the surface's plane counts from eps up (0.2 % of the distance past 10 m):
       there the samples span few pixels of foliage and depth steps, and the shallow ones only add flicker. Nearer the
       AO keeps its full strength (tried a bias near too: it also took the creases, test_post_ssao). */
    float eps = legacy > 0.0 ? 0.0 : 0.002 * max(p.z - 1000.0, 0.0);
    float occ = 0.0, occn = 0.0;
    for (int i = 0; i < 12; i++) {
        float fi = float(i);
        float a = a0 + fi * 2.39996;
        float k = legacy > 0.0 ? (fi + 0.5) / 12.0 : (fi + j) / 12.0 + 0.02;
        vec2 o = vec2(cos(a), sin(a) * px.y / px.x) * sr * k;
        vec3 v = pos(c + o) - p;
        float vv = dot(v, v);
        float fall = clamp(1.0 - vv / (radius * radius), 0.0, 1.0);
        float term = max(0.0, (dot(nrm, v) - eps) * inversesqrt(vv + 1e-6) - 0.15) * fall;
        occ += term;
        if (k < 0.34) occn += term;                  /* the nearest samples: contact darkening */
    }
    float ao = clamp(1.0 - 2.4 * (occ + contact * 3.0 * occn) / 12.0, 0.0, 1.0);
    gl_FragColor = vec4(mix(1.0, ao * ao, fd), 0.0, 0.0, 1.0);
}
\0";
// 2: depth-aware blur of the AO (separable, dir = one texel of the AO texture along x or y)
static FS_AOBLUR: &[u8] = b"uniform sampler2D src;
uniform sampler2D depth;
uniform vec2 dir;
void main() {
    vec2 c = (floor(gl_FragCoord.xy) * 2.0 + 0.5) * px;     /* the full-size depth texel the AO pass used (see there) */
    float z = lin(texture2D(depth, c).r);
    float s = 0.0, ws = 0.0;
    for (int i = -4; i <= 4; i++) {
        vec2 t = uv + dir * float(i);
        float zi = lin(texture2D(depth, c + dir * float(i)).r);
        float w = exp(-float(i * i) / 8.0) * max(0.0, 1.0 - abs(zi - z) / (0.04 * z + 1e-4));
        s += texture2D(src, t).r * w; ws += w;
    }
    gl_FragColor = vec4(ws > 0.0 ? s / ws : texture2D(src, uv).r, 0.0, 0.0, 1.0);
}
\0";
// 3: bloom bright pass + 4x downsample (4 bilinear taps = a 4x4 box), soft threshold on the brightest channel
static FS_BRIGHT: &[u8] = b"uniform sampler2D src;
uniform float thr;
void main() {
    vec3 c = 0.25 * (texture2D(src, uv + px * vec2(-1.0, -1.0)).rgb + texture2D(src, uv + px * vec2(1.0, -1.0)).rgb
                   + texture2D(src, uv + px * vec2(-1.0, 1.0)).rgb + texture2D(src, uv + px * vec2(1.0, 1.0)).rgb);
    float m = max(c.r, max(c.g, c.b));
    float w = clamp((m - thr) / (1.0 - thr + 1e-4), 0.0, 1.0);
    gl_FragColor = vec4(c * w * w, 1.0);
}
\0";
// 4: 9-tap gaussian along dir (5 bilinear taps)
static FS_BLUR: &[u8] = b"uniform sampler2D src;
uniform vec2 dir;
void main() {
    vec3 c = texture2D(src, uv).rgb * 0.2270270;
    c += (texture2D(src, uv + dir * 1.3846154).rgb + texture2D(src, uv - dir * 1.3846154).rgb) * 0.3162162;
    c += (texture2D(src, uv + dir * 3.2307692).rgb + texture2D(src, uv - dir * 3.2307692).rgb) * 0.0702703;
    gl_FragColor = vec4(c, 1.0);
}
\0";
// 5: FXAA (the well-known "FXAA 3 lite" edge-direction filter), then grain
static FS_FXAA: &[u8] = b"uniform sampler2D src;
void main() {
    vec3 nw = texture2D(src, uv + px * vec2(-1.0, -1.0)).rgb, ne = texture2D(src, uv + px * vec2(1.0, -1.0)).rgb;
    vec3 sw = texture2D(src, uv + px * vec2(-1.0, 1.0)).rgb, se = texture2D(src, uv + px * vec2(1.0, 1.0)).rgb;
    vec3 m = texture2D(src, uv).rgb;
    float lnw = luma(nw), lne = luma(ne), lsw = luma(sw), lse = luma(se), lm = luma(m);
    float lmin = min(lm, min(min(lnw, lne), min(lsw, lse)));
    float lmax = max(lm, max(max(lnw, lne), max(lsw, lse)));
    vec3 c = m;
    if (lmax - lmin > max(0.0312, lmax * 0.125)) {
        vec2 d = vec2(-((lnw + lne) - (lsw + lse)), (lnw + lsw) - (lne + lse));
        float red = max((lnw + lne + lsw + lse) * 0.03125, 1.0 / 128.0);
        float rcp = 1.0 / (min(abs(d.x), abs(d.y)) + red);
        d = clamp(d * rcp, -8.0, 8.0) * px;
        vec3 a = 0.5 * (texture2D(src, uv + d * (1.0 / 3.0 - 0.5)).rgb + texture2D(src, uv + d * (2.0 / 3.0 - 0.5)).rgb);
        vec3 b = a * 0.5 + 0.25 * (texture2D(src, uv - d * 0.5).rgb + texture2D(src, uv + d * 0.5).rgb);
        float lb = luma(b);
        c = (lb < lmin || lb > lmax) ? a : b;
    }
    c = vignette(sharpen(src, c));
    gl_FragColor = vec4(clamp(add_grain(c), 0.0, 1.0), 1.0);
}
\0";
// 6: the Focus trail: the last finished frame, blended over the finished frame with alpha k (applied LAST, after
// vignette / CRT / grain / FXAA, so it never feeds those back into themselves: review 12-23)
static FS_TRAIL: &[u8] = b"uniform sampler2D src;
uniform float k;
void main() { gl_FragColor = vec4(texture2D(src, uv).rgb, k); }
\0";
const FS_ALL: [&[u8]; 7] = [FS_FINAL, FS_AO, FS_AOBLUR, FS_BRIGHT, FS_BLUR, FS_FXAA, FS_TRAIL];
const P_FINAL: usize = 0; const P_AO: usize = 1; const P_AOBLUR: usize = 2; const P_BRIGHT: usize = 3;
const P_BLUR: usize = 4; const P_FXAA: usize = 5; const P_TRAIL: usize = 6;

// per GL context (a driver / size switch makes a new one)
static mut CTX: usize = 0;
static mut PROGS: [u32; 7] = [0; 7];
static mut FBO_OK: bool = false;
static mut FBO: u32 = 0;
static mut LUT_TEX: u32 = 0;
// textures: 0 scene, 1 depth, 2 composite (FXAA input), 3/4 AO (1/2 size), 5/6 bloom (1/4 size)
static mut TEX: [u32; 8] = [0; 8];               // ... 7 = the last finished frame (Focus trail)
static mut TEX_W: i32 = 0;
static mut TEX_H: i32 = 0;
static mut LUT_N: i32 = 32;
static mut PROJ: [f32; 4] = [0.0; 4];            // P0, P5, P10, P14 of the 3D view (read before the HUD view)
static mut VPT: [f32; 4] = [0.0, 0.0, 1.0, 1.0]; // its viewport as fractions of the window (letterboxed scenes)
// gfx-fix 2026-12-22 (bughunt-gfx #10): VPT used to be set only by read_proj, which runs only while AO or haze is on.
// Switch those off during a letterboxed cutscene and the vignette / CRT curve kept the letterbox rectangle for the rest
// of the session (and with the CRT alone the end pass never refreshed it). Now every frame that asks for a pass notes
// the 3D view's viewport (note_vp, just before crt_split: before the HUD view, or at present for frames without one)
// and pass() turns that into VPT, whatever effects are on.
static mut VP_PX: [f32; 4] = [0.0; 4];           // this frame's viewport in pixels (note_vp)
static VPFIX: AtomicUsize = AtomicUsize::new(1); // tests (mutation proof): 0 = the old behaviour (VPT from read_proj only)
static mut SHADER_LOG: [u8; 1024] = [0; 1024];   // first compile / link error (c47gfx_post_count(3) = its address)

unsafe fn shader(kind: u32, src: &[u8]) -> u32 {
    let s = call!(CSH, T1r, kind);
    let srcs: [*const u8; 2] = [COMMON.as_ptr(), src.as_ptr()];
    let lens: [i32; 2] = [(COMMON.len() - 1) as i32, (src.len() - 1) as i32];
    if kind == 0x8B31 { let p = src.as_ptr(); let l = lens[1]; call!(SSRC, TSrc, s, 1, &p, &l); }
    else { call!(SSRC, TSrc, s, 2, srcs.as_ptr(), lens.as_ptr()); }
    call!(COMP, T1, s);
    let mut ok = 0i32; call!(GSHIV, TIv, s, 0x8B81, &mut ok);      // GL_COMPILE_STATUS
    if ok == 0 {
        if SHADER_LOG[0] == 0 { let mut n = 0i32; call!(SHLOG, TLog, s, 1023, &mut n, core::ptr::addr_of_mut!(SHADER_LOG) as *mut u8); }
        return 0;
    }
    s
}

unsafe fn program(v: u32, fs: &[u8]) -> u32 {
    let f = shader(0x8B30, fs);
    if f == 0 { return 0; }
    let p = call!(CPROG, T0r) as u32;
    call!(ATT, T2, p, v); call!(ATT, T2, p, f);
    call!(LINK, T1, p);
    let mut ok = 0i32; call!(GPROGIV, TIv, p, 0x8B82, &mut ok);    // GL_LINK_STATUS
    if ok == 0 { 0 } else { p }
}

unsafe fn build() -> bool {
    if !load20() { return false; }
    let v = shader(0x8B31, VS);
    if v == 0 { return false; }
    for (i, fs) in FS_ALL.iter().enumerate() {
        let p = program(v, fs);
        if p == 0 { return false; }
        (core::ptr::addr_of_mut!(PROGS) as *mut u32).add(i).write(p);
    }
    call!(GENTEX, TGen, 1, core::ptr::addr_of_mut!(LUT_TEX));
    call!(GENTEX, TGen, 8, core::ptr::addr_of_mut!(TEX) as *mut u32);
    if FBO_OK { call!(GENFB, TGen, 1, core::ptr::addr_of_mut!(FBO)); }
    upload_lut();
    true
}

// ---------------------------------------------------------------- the LUT
static mut LUT: [u8; 1024 * 32 * 4] = [0; 1024 * 32 * 4];    // RGBA, row y = green y, x = blue slice * N + red
static mut FILE_BUF: [u8; 1024 * 32 * 4 + 2048] = [0; 1024 * 32 * 4 + 2048];

fn clamp01(v: f32) -> f32 { if v < 0.0 { 0.0 } else if v > 1.0 { 1.0 } else { v } }
/// The built-in grade (Kane & Lynch 2-ish, gentle): a little less colour, more contrast (smoothstep S-curve),
/// teal in the shadows, warm highlights.
/// Per chapter (1 Hong Kong, 2 Rotterdam, 3 Budapest, 4 Colombia, 5 Sanitarium): (saturation, shadow tint, highlight tint);
/// 0 = the default grade. Used when LevelGrade is on and c47menu reports the chapter.
fn tones(ch: usize) -> (f32, [f32; 3], [f32; 3]) {
    match ch {
        1 => (0.85, [-0.030, 0.015, 0.050], [0.060, 0.020, -0.050]),     // neon night: teal shadows, orange lights
        2 => (0.72, [-0.020, 0.000, 0.050], [0.000, 0.010, 0.020]),      // cold harbour
        3 => (0.88, [0.020, 0.000, -0.010], [0.060, 0.035, -0.040]),     // warm gold interiors
        4 => (0.95, [-0.020, 0.030, -0.010], [0.040, 0.030, -0.040]),    // humid green, warm sun
        5 => (0.60, [-0.020, 0.020, 0.040], [0.000, 0.020, 0.020]),      // sickly, desaturated
        _ => (0.80, [-0.025, 0.010, 0.040], [0.045, 0.015, -0.035]),
    }
}
fn builtin(ch: usize, r: f32, g: f32, b: f32) -> (f32, f32, f32) {
    let l = 0.299 * r + 0.587 * g + 0.114 * b;
    let (sat, sh, hi) = tones(ch);
    let mut c = [l + (r - l) * sat, l + (g - l) * sat, l + (b - l) * sat];
    for v in c.iter_mut() { let x = clamp01(*v); let s = x * x * (3.0 - 2.0 * x); *v = x + (s - x) * 0.3; }
    // (0.5 measured brightness x0.84 on C1_2 and crushed 47's suit; 0.3 keeps the dark detail)
    let (ws, wh) = ((1.0 - l) * (1.0 - l), l * l);
    for i in 0..3 { c[i] = clamp01(c[i] + ws * sh[i] + wh * hi[i]); }
    (c[0], c[1], c[2])
}

unsafe fn fill_builtin() {
    let n = 32usize; LUT_N = 32;
    let ch = if LEVEL_MODE.load(SeqCst) != 0 { CH_WANT.load(SeqCst) } else { 0 };
    CH_BUILT.store(CH_WANT.load(SeqCst), SeqCst);
    let lut = &mut *core::ptr::addr_of_mut!(LUT);
    for gi in 0..n { for bi in 0..n { for ri in 0..n {
        let k = (n - 1) as f32;
        let (r, g, b) = builtin(ch, ri as f32 / k, gi as f32 / k, bi as f32 / k);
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
    let paths = &*core::ptr::addr_of!(LUT_PATHS);
    let ch = CH_WANT.load(SeqCst).min(5);
    let path = if LEVEL_MODE.load(SeqCst) != 0 && paths[ch][0] != 0 { paths[ch].as_ptr() } else { paths[LUT_ANY].as_ptr() };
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
    if off > got || stride * n > got - off { return false; }     // (off comes from the file: off + ... could wrap)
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
    CH_BUILT.store(CH_WANT.load(SeqCst), SeqCst);
    if load_bmp() { LUT_FILE.store(1, SeqCst); } else { LUT_FILE.store(0, SeqCst); fill_builtin(); }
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

const TEX2D: u32 = 0x0DE1;
/// (Re)allocate texture i at w x h (internal format, format, type), linear + clamp to edge.
unsafe fn alloc(i: usize, w: i32, h: i32, ifmt: i32, fmt: u32, ty: u32, filter: u32) {
    call!(BINDTEX, T2, TEX2D, TEX[i]);
    call!(TEXIMG, TImg, TEX2D, 0, ifmt, w.max(1), h.max(1), 0, fmt, ty, core::ptr::null());
    for (p, v) in [(0x2801u32, filter), (0x2800, filter), (0x2802, 0x812F), (0x2803, 0x812F)] {
        call!(TEXPAR, T3, TEX2D, p, v);
    }
}
unsafe fn alloc_all(w: i32, h: i32) {
    const LIN: u32 = 0x2601; const NEAR: u32 = 0x2600;
    alloc(0, w, h, 0x8058, 0x1908, 0x1401, LIN);                 // scene RGBA8
    alloc(1, w, h, 0x81A6, 0x1902, 0x1405, NEAR);                // depth 24 (GL_DEPTH_COMPONENT, unsigned int)
    call!(TEXPAR, T3, TEX2D, 0x884C, 0);                         // GL_TEXTURE_COMPARE_MODE = none: read the value
    alloc(2, w, h, 0x8058, 0x1908, 0x1401, LIN);                 // composite (FXAA input)
    for i in [3usize, 4] { alloc(i, w / 2, h / 2, 0x8058, 0x1908, 0x1401, LIN); }
    for i in [5usize, 6] { alloc(i, w / 4, h / 4, 0x8058, 0x1908, 0x1401, LIN); }
    alloc(7, w, h, 0x8058, 0x1908, 0x1401, LIN);                 // history (Focus trail)
    HIST_FRESH = false;
    if FBO_OK {                                                  // one FBO, retargeted per pass: check it once
        call!(BINDFB, T2, 0x8D40, FBO);
        call!(FBTEX, T5, 0x8D40, 0x8CE0, TEX2D, TEX[5], 0);
        if call!(FBSTAT, T1r, 0x8D40) != 0x8CD5 { FBO_OK = false; }   // GL_FRAMEBUFFER_COMPLETE
        call!(BINDFB, T2, 0x8D40, 0);
    }
}

/// Draw into texture i (w x h) or, with i = usize::MAX, the back buffer (full window).
unsafe fn target(i: usize, w: i32, h: i32) {
    if i == usize::MAX { call!(BINDFB, T2, 0x8D40, 0); }
    else {
        call!(BINDFB, T2, 0x8D40, FBO);
        call!(FBTEX, T5, 0x8D40, 0x8CE0, TEX2D, TEX[i], 0);
    }
    call!(VIEWPORT, T4, 0, 0, w.max(1) as u32, h.max(1) as u32);
}
unsafe fn bind(unit: u32, tex: u32) {
    call!(ACTTEX, T1, 0x84C0 + unit);
    call!(BINDTEX, T2, TEX2D, tex);
}
unsafe fn loc(p: u32, name: &[u8]) -> i32 { call!(ULOC, TLoc, p, name.as_ptr()) }
unsafe fn u1i(p: u32, name: &[u8], v: u32) { let l = loc(p, name); if l >= 0 { call!(U1I, T2, l as u32, v); } }
unsafe fn u1f(p: u32, name: &[u8], v: f32) { let l = loc(p, name); if l >= 0 { call!(U1F, TU1f, l, v); } }
unsafe fn u2f(p: u32, name: &[u8], a: f32, b: f32) { let l = loc(p, name); if l >= 0 { call!(U2F, TU2f, l, a, b); } }
/// Use program k with the shared uniforms (texel size of its source, projection, grain off, frame seed).
unsafe fn use_prog(k: usize, sw: i32, sh: i32) -> u32 {
    let p = PROGS[k];
    call!(USE, T1, p);
    u2f(p, b"px\0", 1.0 / sw.max(1) as f32, 1.0 / sh.max(1) as f32);
    let l = loc(p, b"proj\0");
    if l >= 0 { call!(U4F, TU4f, l, PROJ[0], PROJ[1], PROJ[2], PROJ[3]); }
    let l = loc(p, b"vp\0");
    if l >= 0 { call!(U4F, TU4f, l, VPT[0], VPT[1], VPT[2], VPT[3]); }
    u1f(p, b"grain\0", 0.0);
    u1f(p, b"seed\0", (FRAMES.load(SeqCst) % 977) as f32);
    p
}
unsafe fn quad() {
    call!(BEGIN, T1, 0x0007);                        // GL_QUADS, clip-space corners
    for (u, v) in [(0.0f32, 0.0f32), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)] {
        call!(TC2, TFF, u, v); call!(V2, TFF, u * 2.0 - 1.0, v * 2.0 - 1.0);
    }
    call!(END, T0);
}

/// The frame's projection (glFrustum): P0, P5, P10, P14. False for an orthographic or odd matrix (no AO then).
unsafe fn read_proj() -> bool {
    let mut m = [0f32; 16];
    call!(GETF, TGetF, 0x0BA7, m.as_mut_ptr());     // GL_PROJECTION_MATRIX
    if m[11] > -0.99 || m[11] < -1.01 || m[0] <= 0.0 || m[5] <= 0.0 || m[14] >= 0.0 { return false; }
    PROJ = [m[0], m[5], m[10], m[14]];
    let mut v = [0f32; 4];
    call!(GETF, TGetF, 0x0BA2, v.as_mut_ptr());     // GL_VIEWPORT (still the 3D view's before the HUD view)
    let (w, h) = (TEX_W.max(1) as f32, TEX_H.max(1) as f32);
    if v[2] < 8.0 || v[3] < 8.0 { return false; }
    VPT = [v[0] / w, v[1] / h, v[2] / w, v[3] / h];
    true
}

/// The viewport the frame's 3D view drew with (GL_VIEWPORT before the HUD view sets its own; or at present).
unsafe fn note_vp() {
    let mut v = [0f32; 4];
    call!(GETF, TGetF, 0x0BA2, v.as_mut_ptr());     // GL_VIEWPORT
    VP_PX = v;
}

unsafe fn pass(mask: usize, pre_hud: bool) {
    let ctx = call!(CURCTX, T0r);
    if ctx == 0 { return; }
    if ctx != CTX {                                  // new context: build everything again
        CTX = ctx; PROGS = [0; 7]; TEX_W = 0; TEX_H = 0;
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
    if PROGS[0] == 0 {
        call!(PSTORE, T2, 0x0CF5, 4);                // GL_UNPACK_ALIGNMENT (RGBA rows anyway)
        call!(PSTORE, T2, 0x0CF2, 0); call!(PSTORE, T2, 0x0CF3, 0); call!(PSTORE, T2, 0x0CF4, 0);  // row length, skips
        if !build() { OK_GL.store(2, SeqCst); call!(POPCA, T0); call!(POPA, T0); return; }
        OK_GL.store(1, SeqCst);
    }
    for cap in [0x0B71u32, 0x0BE2, 0x0BC0, 0x0B60, 0x0B44, 0x0B50, 0x0C11, 0x0B90, 0x8037, 0x0BF2, 0x0B10] {
        call!(DIS, T1, cap);                         // depth, blend, alpha test, fog, cull, lighting, scissor, stencil,
    }                                                // polygon offset, logic op, (0x0B10 GL_POINT_SMOOTH: harmless)
    call!(CMASK, T4, 1, 1, 1, 1); call!(DMASK, T1, 0);
    call!(READBUF, T1, 0x0405);                      // GL_BACK
    for u in [3u32, 2, 1] { call!(ACTTEX, T1, 0x84C0 + u); call!(DIS, T1, TEX2D); }
    call!(ACTTEX, T1, 0x84C0);
    call!(EN, T1, TEX2D);
    if w != TEX_W || h != TEX_H { alloc_all(w, h); TEX_W = w; TEX_H = h; }
    if VPFIX.load(SeqCst) != 0 {                     // this frame's viewport for the vignette / CRT (and AO, haze)
        let v = VP_PX;
        VPT = if v[2] < 8.0 || v[3] < 8.0 { [0.0, 0.0, 1.0, 1.0] } else { [v[0] / w as f32, v[1] / h as f32, v[2] / w as f32, v[3] / h as f32] };
    }

    // which effects can run: bloom / AO / FXAA need the FBO; AO needs the 3D view's depth + projection (pre-HUD)
    let fbo = FBO_OK;
    let proj_ok = fbo && pre_hud && mask & 0x210 != 0 && read_proj();
    let ao = proj_ok && mask & 16 != 0;
    let haze = proj_ok && mask & 0x200 != 0;
    let crt = mask & CRT_BIT != 0;
    let glow = fbo && crt && CRT_P[3] > 0.0;
    let bloom = fbo && (mask & 4 != 0 || glow);       // the CRT glow reuses the bloom blur
    let fxaa = fbo && mask & 8 != 0 && !crt;          // FXAA would smear the CRT mask
    let focus = mask & FOCUS_BIT != 0 && FOCUS_K > 0.0;
    AO_RAN.store(ao as usize, SeqCst);

    bind(0, TEX[0]);
    call!(COPYSUB, T8, TEX2D, 0, 0, 0, 0, 0, w as u32, h as u32);     // the frame (back buffer) -> scene
    if ao || haze {
        bind(0, TEX[1]);
        call!(COPYSUB, T8, TEX2D, 0, 0, 0, 0, 0, w as u32, h as u32); // its depth buffer -> depth
    }
    if ao {
        let (hw, hh) = (w / 2, h / 2);
        target(3, hw, hh);
        let p = use_prog(P_AO, w, h);
        u1i(p, b"depth\0", 0); u1f(p, b"radius\0", AO_R); u1f(p, b"contact\0", AO_CONTACT);
        u1f(p, b"fade\0", AO_FADE); u1f(p, b"legacy\0", AO_LEGACY);
        bind(0, TEX[1]); quad();
        for (src, dst, dx, dy) in [(3usize, 4usize, 1.0f32, 0.0f32), (4, 3, 0.0, 1.0)] {
            target(dst, hw, hh);
            let p = use_prog(P_AOBLUR, w, h);
            u1i(p, b"src\0", 0); u1i(p, b"depth\0", 1);
            u2f(p, b"dir\0", dx / hw.max(1) as f32, dy / hh.max(1) as f32);
            bind(1, TEX[1]); bind(0, TEX[src]); quad();
        }
    }
    if bloom {
        let (qw, qh) = (w / 4, h / 4);
        target(5, qw, qh);
        let p = use_prog(P_BRIGHT, w, h);
        u1i(p, b"src\0", 0); u1f(p, b"thr\0", BLOOM_T);
        bind(0, TEX[0]); quad();
        for step in [1.0f32, 2.0] {                  // two separable blurs, the second twice as wide
            for (src, dst, dx, dy) in [(5usize, 6usize, step, 0.0f32), (6, 5, 0.0, step)] {
                target(dst, qw, qh);
                let p = use_prog(P_BLUR, qw, qh);
                u1i(p, b"src\0", 0); u2f(p, b"dir\0", dx / qw.max(1) as f32, dy / qh.max(1) as f32);
                bind(0, TEX[src]); quad();
            }
        }
    }
    if LUT_RELOAD.swap(0, SeqCst) != 0
        || (LEVEL_MODE.load(SeqCst) != 0 && CH_BUILT.load(SeqCst) != CH_WANT.load(SeqCst)) {
        upload_lut();                                // the chapter (or a LUT path) changed: its grade
    }
    // composite -> back buffer (or the FXAA input)
    if fxaa { target(2, w, h); } else if fbo { target(usize::MAX, w, h); } else { call!(VIEWPORT, T4, 0, 0, w as u32, h as u32); }
    let p = use_prog(P_FINAL, w, h);
    u1i(p, b"scene\0", 0); u1i(p, b"lut\0", 1); u1i(p, b"bloom\0", 2); u1i(p, b"ao\0", 3);
    u1f(p, b"grade\0", if mask & 1 != 0 { GRADE_K } else { 0.0 });
    u1f(p, b"grain\0", if mask & 2 != 0 && !fxaa { GRAIN_K } else { 0.0 });
    u1f(p, b"n\0", LUT_N as f32);
    u1f(p, b"bloomk\0", if bloom && mask & 4 != 0 { BLOOM_K } else { 0.0 });
    { let c = if crt { CRT_P } else { [0.0; 4] }; let l = loc(p, b"crt\0"); if l >= 0 { call!(U4F, TU4f, l, c[0], c[1], c[2], if glow { c[3] } else { 0.0 }); } }
    u1f(p, b"aok\0", if ao { AO_K } else { 0.0 });
    u1f(p, b"showao\0", if mask & 0x40 != 0 { 1.0 } else { 0.0 });
    u1f(p, b"sharpk\0", if mask & 0x20 != 0 && !fxaa { SHARP_K } else { 0.0 });
    u1f(p, b"vigk\0", if mask & 0x100 != 0 && !fxaa { VIG_K } else { 0.0 });
    u1i(p, b"depth\0", 4); u1f(p, b"hazek\0", if haze { HAZE_K } else { 0.0 });
    u1f(p, b"hazeblack\0", if HAZE_BLACK.load(SeqCst) != 0 { 1.0 } else { 0.0 });
    u1f(p, b"tonek\0", if mask & 0x400 != 0 { TONE_K } else { 0.0 });
    let trail_last = TRAIL_LAST.load(SeqCst) != 0;
    let fv = FOCUS_PRESETS[FOCUS_VAR.load(SeqCst).clamp(1, 3) - 1];
    let trail = if !focus || !HIST_FRESH { 0.0 }         // the first frame of the look has no last frame yet
        else { match TRAIL_OVR.load(SeqCst) { usize::MAX => fv[1], t => t.min(100) as f32 / 100.0 } };
    if trail > 0.0 { FOCUS_TRAIL.fetch_add(1, SeqCst); }
    {
        let f = fv;
        let k = if focus { FOCUS_K } else { 0.0 };
        let l = loc(p, b"focus\0"); if l >= 0 { call!(U4F, TU4f, l, k, f[0], if trail_last { 0.0 } else { trail }, f[2]); }
        let l = loc(p, b"focus2\0"); if l >= 0 { call!(U4F, TU4f, l, f[3], f[4], f[5], f[6]); }
        u1i(p, b"hist\0", 5);
        if focus { bind(5, TEX[7]); }
    }
    if haze { bind(4, TEX[1]); }
    bind(3, TEX[3]); bind(2, TEX[5]); bind(1, LUT_TEX); bind(0, TEX[0]);
    quad();
    if fxaa {
        target(usize::MAX, w, h);
        let p = use_prog(P_FXAA, w, h);
        u1i(p, b"src\0", 0);
        u1f(p, b"grain\0", if mask & 2 != 0 { GRAIN_K } else { 0.0 });
        u1f(p, b"sharpk\0", if mask & 0x20 != 0 { SHARP_K } else { 0.0 });
        u1f(p, b"vigk\0", if mask & 0x100 != 0 { VIG_K } else { 0.0 });
        bind(0, TEX[2]); quad();
    }
    if trail > 0.0 && trail_last {                   // the trail: last frame blended over the finished one
        if fbo { target(usize::MAX, w, h); } else { call!(VIEWPORT, T4, 0, 0, w as u32, h as u32); }
        let p = use_prog(P_TRAIL, w, h);
        u1i(p, b"src\0", 0); u1f(p, b"k\0", trail * FOCUS_K);
        call!(EN, T1, 0x0BE2); call!(BLENDF, T2, 0x0302, 0x0303);   // GL_BLEND, SRC_ALPHA / ONE_MINUS_SRC_ALPHA
        bind(0, TEX[7]); quad();
        call!(DIS, T1, 0x0BE2);
    }
    if focus {                                       // the finished frame -> history, for the next frame's trail
        if fbo { call!(BINDFB, T2, 0x8D40, 0); }
        bind(0, TEX[7]);
        call!(COPYSUB, T8, TEX2D, 0, 0, 0, 0, 0, w as u32, h as u32);
        HIST_FRESH = true;
        FOCUS_FRAMES.fetch_add(1, SeqCst);
    } else if mask != CRT_BIT || HISTFIX.load(SeqCst) == 0 { HIST_FRESH = false; }    // (the CRT-only HUD pass keeps the scene pass's history: Antigravity 12-23)
    FRAMES.fetch_add(1, SeqCst);
    call!(USE, T1, 0);
    call!(POPCA, T0);
    call!(POPA, T0);                                 // enables, viewport, masks, read buffer, units + bindings
}

/// Mask bit for tests: run the pass at present (HUD graded too, the prototype's behaviour) instead of before the HUD.
const AT_PRESENT: usize = 0x80;
/// The "Modern" preset: colour grade (per chapter), FXAA, sharpen, vignette. Original = no switch on, nothing patched.
const MODERN: usize = 1 | 8 | 0x20 | 0x100;

/// The distance fog colour follows the colour grade (playtest 034). How the engine sets the fog, found 2026-12-17:
/// BeginView 0xfb98a40 reads the camera's packed 0xRRGGBB colour at camera +0x18e on every view and passes it, with
/// the fog distances (+0x192 / +0x196 x far), to device vfunc 0x11c = 0xfb734d0 (glFogfv GL_FOG_COLOR, GL_FOG_START /
/// END). HitmanDlc's camera control 0xfce4d90 copies the level's colour (ZDEF CameraBackColor, kept in the control
/// at +0x76) onto the gameplay camera's +0x18e every frame, so a poke between frames is overwritten (why the 032 probe
/// "changed nothing"), but a write here, just before the engine's BeginView reads it, is what that view's fog uses.
/// Colour = stock + FOG_SHIFT[chapter] x GradeStrength / 100 while the grade is on; grade off / 0 % = stock. The value
/// stays written (the background quad drawn later in the frame uses it too); stock = whatever the engine put there
/// since our last write (so a cutscene's *_OverrideBackCol white is shifted, clamped, and handed back unchanged when off).
unsafe fn fog_follow(cam: usize) {
    FOG_SEEN.fetch_add(1, SeqCst);
    let at = cam + 0x18e;
    let cur = u32at(at);
    if FOG_CAM.swap(cam, SeqCst) != cam { FOG_SET.store(usize::MAX, SeqCst); }
    let set = FOG_SET.load(SeqCst);
    if cur != set { FOG_STOCK.store(cur, SeqCst); }  // the engine (re)wrote it: its own colour
    let stock = FOG_STOCK.load(SeqCst);
    let m = MASK.load(SeqCst);
    let k = if FOG_FOLLOW.load(SeqCst) != 0 && m & 1 != 0 && NO_LEVEL.load(SeqCst) == 0 { GRADE_K } else { 0.0 };
    let sh = FOG_SHIFT[CH_WANT.load(SeqCst).min(5)];
    let mut want = stock;
    if k > 0.0 && (sh[0] | sh[1] | sh[2]) != 0 && stock >> 24 == 0 {
        let mut v = 0usize;
        for (i, s) in sh.iter().enumerate() {
            let c = ((stock >> (16 - 8 * i)) & 0xff) as f32 + *s as f32 * k;
            v |= ((c + 0.5).clamp(0.0, 255.0) as usize) << (16 - 8 * i);
        }
        want = v;
    }
    if want != cur { (at as *mut u32).write_unaligned(want as u32); }
    FOG_SET.store(if want != stock { want } else { usize::MAX }, SeqCst);
}

/// Device vtable slot 0x30, BeginView(camera, clear) (thiscall). Views nest (device +0xa7 = depth). A frame is: the
/// 3D view (camera +0xbd = 0: depth test on), with nested views inside, then the HUD view (camera +0xbd != 0: the
/// view sets glDepthFunc(GL_ALWAYS)), then text. The pass runs once, just before the first top-level no-depth view
/// that follows a 3D view: the scene (and its depth buffer) is complete, nothing 2D is drawn yet. Frames without a 3D
/// view (menus, loading screens) get no pass; frames without a HUD view get it at present (post_entry).
unsafe extern "thiscall" fn begin_view(this: usize, cam: usize, clear: u32) {
    crate::smooth::flush();                      // held character polygons (smooth.rs, default off) are drawn before any view change
    crate::rast::note_device(this);              // the device pointer (rast.rs finds the rasteriser lookup array through it)
    if u32at(this + 0xa7) == 0 { crate::rast::view_tick(); crate::focus::console_font(); }   // lookup-array wrappers, console text size: on this (the render) thread
    if u32at(this + 0xa7) == 0 && cam != 0 {
        crate::pixfmt::view(*((cam + 0xbd) as *const u8) != 0);   // 2D views without multisampling (pixfmt.rs)
        if *((cam + 0xbd) as *const u8) == 0 { if !SCENE { crate::stencil::new_frame(); } SCENE = true; fog_follow(cam); }
        else if SCENE && !DONE {
            crate::stencil::draw();                  // stencil shadow volumes (default off), before the post pass
            let m = eff_mask();
            if m != 0 && m & AT_PRESENT == 0 && g(GPA) != 0 && NO_LEVEL.load(SeqCst) == 0 {
                DONE = true;
                note_vp();
                let mp = crt_split(m);
                if mp != 0 { pass(mp, true); }
                PRE_HUD.fetch_add(1, SeqCst);
            }
        }
    }
    (core::mem::transmute::<usize, unsafe extern "thiscall" fn(usize, usize, u32)>(ORIG_BV))(this, cam, clear);
}

/// The mask for the scene pass: with CrtOnHud and a CRT preset on, without the CRT (it runs at the frame's end, see
/// c47gfx_post_crt_frame) - and that end pass is asked for.
unsafe fn crt_split(m: usize) -> usize {
    if m & CRT_BIT != 0 && CRT_HUD.load(SeqCst) != 0 { CRT_PENDING.store(1, SeqCst); m & !CRT_BIT } else { m }
}
/// The frame's mask: MASK, plus FOCUS_BIT while the Focus look shows. Steps the fade (real time, FocusFadeMs).
unsafe fn eff_mask() -> usize {
    let m = MASK.load(SeqCst);
    if FOCUS_VAR.load(SeqCst) == 0 { FOCUS_K = 0.0; return m; }
    if FOCUS_GTC == 0 { FOCUS_GTC = export(module(b"kernel32.dll"), b"GetTickCount"); if FOCUS_GTC == 0 { FOCUS_GTC = 1; } }
    let now = if FOCUS_GTC > 1 { (core::mem::transmute::<usize, T0r>(FOCUS_GTC))() as u32 } else { FOCUS_T.wrapping_add(16) };
    let dt = (now.wrapping_sub(FOCUS_T).min(100)) as f32;
    FOCUS_T = now;
    let step = if FOCUS_FADE_MS > 0.0 { dt / FOCUS_FADE_MS } else { 1.0 };
    FOCUS_K = if FOCUS_ON.load(SeqCst) != 0 { (FOCUS_K + step).min(1.0) } else { (FOCUS_K - step).max(0.0) };
    if FOCUS_K > 0.0 { m | FOCUS_BIT } else { m }
}

/// c47menu's SwapBuffers hook, after its overlays: the CRT-only pass on the finished frame (HUD + overlays), if this
/// frame's scene pass asked for it. Returns 1 when it ran.
#[no_mangle]
pub extern "system" fn c47gfx_post_crt_frame(_a: usize) -> usize {
    CRT_MENU.store(1, SeqCst);
    unsafe {
        if CRT_PENDING.swap(0, SeqCst) == 0 || g(GPA) == 0 || MASK.load(SeqCst) & CRT_BIT == 0 { return 0; }
        pass(CRT_BIT, false);
    }
    CRT_END.fetch_add(1, SeqCst);
    1
}
/// CrtOnHud at run time (the Options row): 0 = the CRT before the HUD (as before), 1 = over everything. Returns the
/// old value | end passes run so far << 8 (tests).
#[no_mangle]
pub extern "system" fn c47gfx_post_crt_hud(on: usize) -> usize {
    let old = CRT_HUD.load(SeqCst);
    if on <= 1 { CRT_HUD.store(on, SeqCst); if on == 0 { CRT_PENDING.store(0, SeqCst); } }
    old | (CRT_END.load(SeqCst) & 0xffffff) << 8
}

/// Replaces the present function's glFinish (stdcall, no arguments): the pass if it hasn't run this frame (3D frames
/// without a HUD view, or the AT_PRESENT test mode), then the real glFinish.
unsafe extern "system" fn post_entry() {
    crate::smooth::flush();
    let m = if SCENE && !DONE { eff_mask() } else { MASK.load(SeqCst) };
    if m != 0 && g(GPA) != 0 && SCENE && !DONE && NO_LEVEL.load(SeqCst) == 0 { note_vp(); let mp = crt_split(m); if mp != 0 { pass(mp, false); } }
    // CrtOnHud without c47menu: the CRT-only pass here, on the frame with its HUD (c47menu's overlays come later)
    if CRT_MENU.load(SeqCst) == 0 && CRT_PENDING.swap(0, SeqCst) != 0 && g(GPA) != 0 { pass(CRT_BIT, false); CRT_END.fetch_add(1, SeqCst); }
    SCENE = HOOKED.load(SeqCst) == 0;            // no BeginView hook (unknown build): every frame at present
    DONE = false;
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
            if gp(s, b"Bloom\0".as_ptr(), 0, ini) != 0 { mask |= 4; }
            if gp(s, b"Antialias\0".as_ptr(), 0, ini) != 0 { mask |= 8; }
            if gp(s, b"AmbientOcclusion\0".as_ptr(), 0, ini) != 0 { mask |= 16; }
            if gp(s, b"Sharpen\0".as_ptr(), 0, ini) != 0 { mask |= 0x20; }
            if gp(s, b"Vignette\0".as_ptr(), 0, ini) != 0 { mask |= 0x100; }
            if gp(s, b"DepthHaze\0".as_ptr(), 0, ini) != 0 { mask |= 0x200; }
            if gp(s, b"Tonemap\0".as_ptr(), 0, ini) != 0 { mask |= 0x400; }
            let crt = gp(s, b"CRT\0".as_ptr(), 0, ini);
            if (1..=3).contains(&crt) { CRT_P = CRT_PRESETS[crt as usize - 1]; mask |= CRT_BIT; CRT_N.store(crt as usize, SeqCst); }
            CRT_HUD.store((gp(s, b"CrtOnHud\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
            HAZE_K = (gp(s, b"HazeStrength\0".as_ptr(), 50, ini).min(100)) as f32 / 100.0;
            TONE_K = (gp(s, b"TonemapStrength\0".as_ptr(), 50, ini).min(100)) as f32 / 100.0;
            if gp(s, b"LevelGrade\0".as_ptr(), 0, ini) != 0 { LEVEL_MODE.store(1, SeqCst); }
            if gp(s, b"Preset\0".as_ptr(), 0, ini) == 1 { mask |= MODERN; LEVEL_MODE.store(1, SeqCst); }   // Modern
            SHARP_K = (gp(s, b"SharpenStrength\0".as_ptr(), 40, ini).min(100)) as f32 / 100.0;
            VIG_K = (gp(s, b"VignetteStrength\0".as_ptr(), 35, ini).min(100)) as f32 / 100.0;
            BLOOM_K = (gp(s, b"BloomStrength\0".as_ptr(), 60, ini).min(100)) as f32 / 100.0;
            BLOOM_T = (gp(s, b"BloomThreshold\0".as_ptr(), 50, ini).min(95)) as f32 / 100.0;
            AO_K = (gp(s, b"AOStrength\0".as_ptr(), 70, ini).min(100)) as f32 / 100.0;
            AO_CONTACT = (gp(s, b"AOContact\0".as_ptr(), 0, ini).min(100)) as f32 / 100.0;
            AO_R = (gp(s, b"AORadius\0".as_ptr(), 100, ini).clamp(10, 400)) as f32 / 100.0 * AO_R;
            AO_FADE = (gp(s, b"AODistance\0".as_ptr(), 40, ini).min(500)) as f32 * 100.0;   // metres -> units (~cm)
            FOG_FOLLOW.store((gp(s, b"FogFollowsGrade\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
            GRADE_K = (gp(s, b"GradeStrength\0".as_ptr(), 100, ini).min(200)) as f32 / 100.0;   // > 100: extrapolated (playtest 032)
            GRAIN_K = (gp(s, b"GrainStrength\0".as_ptr(), 30, ini).min(100)) as f32 / 400.0;
            FOCUS_VAR.store((gp(s, b"FocusLook\0".as_ptr(), 1, ini).min(3)) as usize, SeqCst);
            FOCUS_FADE_MS = (gp(s, b"FocusFadeMs\0".as_ptr(), 200, ini).min(2000)) as f32;
            let gs = export(module(b"kernel32.dll"), b"GetPrivateProfileStringA");
            if gs != 0 {
                let keys: [&[u8]; 7] = [b"LutFile0\0", b"LutFile1\0", b"LutFile2\0", b"LutFile3\0", b"LutFile4\0",
                    b"LutFile5\0", b"LutFile\0"];
                for (k, key) in keys.iter().enumerate() {
                    let mut name = [0u8; 120];
                    let n = (core::mem::transmute::<usize, FnGetPrivateProfileStringA>(gs))(s, key.as_ptr(),
                        b"\0".as_ptr(), name.as_mut_ptr(), 119, ini) as usize;
                    if n > 0 { set_lut_path(k, ini, &name[..n]); }  // relative to the plugin's folder
                }
            }
        }
    }
    let mut want = mask != 0 || FOCUS_VAR.load(SeqCst) != 0;
    if let Some(v) = env_num(b"C47GFX_POST\0") { mask = v & 0xfff; want = true; }
    if env_num(b"C47GFX_FOCUS_HISTFIX\0") == Some(0) { HISTFIX.store(0, SeqCst); }
    if env_num(b"C47GFX_FOCUS_TRAILLAST\0") == Some(0) { TRAIL_LAST.store(0, SeqCst); }
    MASK.store(mask, SeqCst); WANT.store(want as usize, SeqCst);
    crate::trace::setup();
    let u = module(b"user32.dll");
    WFDC = export(u, b"WindowFromDC"); GCR = export(u, b"GetClientRect");
}

/// LUT_PATHS[k] = the folder of `dir` (a path ending in a file name: the ini) + `name`; an empty name clears it.
unsafe fn set_lut_path(k: usize, dir: *const u8, name: &[u8]) {
    let p = (*core::ptr::addr_of_mut!(LUT_PATHS))[k].as_mut_ptr();
    if name.is_empty() { *p = 0; return; }
    let mut i = 0usize; while i < 299 && *dir.add(i) != 0 { *p.add(i) = *dir.add(i); i += 1; }
    while i > 0 && *p.add(i - 1) != b'\\' && *p.add(i - 1) != b'/' { i -= 1; }
    for (j, &c) in name.iter().enumerate() { if i + j < 298 { *p.add(i + j) = c; } }
    *p.add((i + name.len()).min(298)) = 0;
}

/// Watcher tick (focus.rs, every 10 ms): patch each new copy of RenderOpenGL.
/// Ask for the BeginView hook without any effect on (rast.rs needs the device pointer it passes by).
pub(crate) fn want_hook() { WANT.store(1, SeqCst); }

pub(crate) unsafe fn tick() {
    crate::trace::tick();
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
    let Some(vp) = VPROT else { return };
    let _ = (vp, &mut old);
    // startup-death-1224: can't fault if the page is taken back (vprot.rs write_slot)
    if !crate::vprot::write_slot((site + 2) as *mut usize, core::ptr::addr_of!(ENTRY_CELL) as usize) { return; }
    if FLUSH != 0 { let f: FnFlushIC = core::mem::transmute(FLUSH); f(-1, site as *const u8, 6); }
    let slot = rl(VT_BEGINVIEW, RGL_PREF, b);
    if u32at(slot) == rl(BEGINVIEW, RGL_PREF, b) {   // the BeginView hook (vtable in .rdata: one aligned store)
        ORIG_BV = u32at(slot);
        if crate::vprot::write_slot(slot as *mut usize, begin_view as usize) { HOOKED.store(b, SeqCst); }
    }
    PATCHED.store(b, SeqCst);
}

/// c47menu slowmo.rs: bullet time started (1) / ended (0); the Focus look fades in / out. Tests: 2 = on at once,
/// 3 = off at once, 9 = only read. Returns the amount x 1000 | on << 11 | passes drawn with the look << 12.
#[no_mangle]
pub extern "system" fn c47gfx_post_focus(v: usize) -> usize {
    unsafe {
        match v {
            0 | 1 => FOCUS_ON.store(v, SeqCst),
            2 => { FOCUS_ON.store(1, SeqCst); FOCUS_K = 1.0; }
            3 => { FOCUS_ON.store(0, SeqCst); FOCUS_K = 0.0; }
            _ => {}
        }
        ((FOCUS_K * 1000.0) as usize).min(1000) | FOCUS_ON.load(SeqCst) << 11 | (FOCUS_FRAMES.load(SeqCst) & 0xf_ffff) << 12
    }
}
/// Tests: passes drawn with the Focus look and its trail (the history was fresh).
#[no_mangle]
pub extern "system" fn c47gfx_post_focus_trail() -> usize { FOCUS_TRAIL.load(SeqCst) }
/// Tests: the trail in percent (0..100) instead of the variant's; > 100 = the variant's again. Returns the old value.
#[no_mangle]
pub extern "system" fn c47gfx_post_focus_trail_set(v: usize) -> usize { TRAIL_OVR.swap(if v > 100 { usize::MAX } else { v }, SeqCst) }

/// FocusLook at run time (0 off, 1..3 the variant; > 3 only reads). Returns the old value. Turning it on from 0 needs
/// the pass patched (FocusLook > 0 in the ini, or any other effect on).
#[no_mangle]
pub extern "system" fn c47gfx_post_focus_variant(n: usize) -> usize {
    let old = FOCUS_VAR.load(SeqCst);
    if n <= 3 { FOCUS_VAR.store(n, SeqCst); }
    old
}

/// Test export: 1 patched (this RenderOpenGL) | 2 program built | 4 program failed | 8 LutFile loaded |
/// 16 BeginView hooked | frames drawn << 8. c47gfx_post_count(1) = frames whose pass ran before the HUD.
#[no_mangle]
pub extern "system" fn c47gfx_post() -> usize {
    unsafe {
        let b = module(b"renderopengl.dll");
        let patched = b != 0 && PATCHED.load(SeqCst) == b && u32at(rl(SITE, RGL_PREF, b) + 2) == core::ptr::addr_of!(ENTRY_CELL) as usize;
        let ok = OK_GL.load(SeqCst);
        (patched as usize) | if ok == 1 { 2 } else if ok == 2 { 4 } else { 0 } | (LUT_FILE.load(SeqCst) << 3)
            | (((b != 0 && HOOKED.load(SeqCst) == b) as usize) << 4) | (FRAMES.load(SeqCst).min(0xff_ffff) << 8)
    }
}
/// Test export: 0 mask, 1 frames drawn, 2 frames drawn before the HUD, 3 shader error text address, 4 FBOs usable,
/// 5 the last pass drew AO, 6..9 the 3D view's projection P0, P5, P10, P14 (f32 bits), 10 LevelGrade on, 11 chapter
/// wanted, 12 chapter built, 13 no level running (c47gfx_post_menu), 14 the 3D camera's own fog colour (0xRRGGBB),
/// 15 the fog colour fog_follow wrote (usize::MAX = none: stock), 16 3D views fog_follow saw, 17 AO fade end (units),
/// 18..21 the viewport the last pass used, as fractions of the window x 10000 (x, y, w, h), 22..25 the last noted
/// viewport in pixels (x, y, w, h).
#[no_mangle]
pub extern "system" fn c47gfx_post_count(i: usize) -> usize {
    unsafe { match i {
        0 => MASK.load(SeqCst), 1 => FRAMES.load(SeqCst), 2 => PRE_HUD.load(SeqCst),
        3 => core::ptr::addr_of!(SHADER_LOG) as usize, 4 => FBO_OK as usize, 5 => AO_RAN.load(SeqCst),
        6..=9 => PROJ[i - 6].to_bits() as usize, 10 => LEVEL_MODE.load(SeqCst), 11 => CH_WANT.load(SeqCst),
        12 => CH_BUILT.load(SeqCst), 13 => NO_LEVEL.load(SeqCst),
        14 => FOG_STOCK.load(SeqCst), 15 => FOG_SET.load(SeqCst), 16 => FOG_SEEN.load(SeqCst),
        17 => (AO_FADE + 0.5) as usize,
        18..=21 => (VPT[i - 18] * 10000.0 + 0.5).max(0.0) as usize, 22..=25 => VP_PX[i - 22].max(0.0) as usize, _ => 0 } }
}
/// Tests (mutation proof, bughunt-gfx #10): 0 = the old behaviour (the viewport only refreshed while AO / haze run),
/// 1 = every pass (default). Returns the old value.
#[no_mangle]
pub extern "system" fn c47gfx_post_vpfix(on: usize) -> usize { VPFIX.swap((on != 0) as usize, SeqCst) }
/// Set the effect mask (see the header) at run time; returns the old one. An effect on = the pass is wanted: the
/// watcher patches RenderOpenGL now if it had nothing on at start (c47menu's Options > Graphics > Post FX page).
#[no_mangle]
pub extern "system" fn c47gfx_post_set(mask: usize) -> usize {
    if mask & 0xfff != 0 { WANT.store(1, SeqCst); }
    MASK.swap(mask & 0xfff, SeqCst)
}
/// Preset: 0 Original (every effect off), 1 Modern (MODERN bits + the per-chapter grade). Returns the old mask.
#[no_mangle]
pub extern "system" fn c47gfx_preset(n: usize) -> usize {
    if n == 1 { LEVEL_MODE.store(1, SeqCst); WANT.store(1, SeqCst); MASK.swap(MODERN, SeqCst) }
    else { LEVEL_MODE.store(0, SeqCst); MASK.swap(0, SeqCst) }
}
/// c47menu reports whether a level is running (on = 1: no hero, i.e. the main menu). The main menu scene draws a
/// depth-tested 3D view, so it used to get the whole pass (grade, vignette, bloom) and lost it on Start game, when
/// the briefing / laptop screens (no 3D view) came up (playtest 016). Now it stays ungraded like the rest of the 2D UI.
/// Without c47menu nothing reports: the old behaviour. Returns the old value.
#[no_mangle]
pub extern "system" fn c47gfx_post_menu(on: usize) -> usize { NO_LEVEL.swap((on != 0) as usize, SeqCst) }
/// A menu is up (c47menu: main menu, laptop, pause / options): pixfmt.rs draws it without MSAA.
pub(crate) fn menu_up() -> bool { NO_LEVEL.load(SeqCst) != 0 }
/// c47menu reports the running level's chapter (1..5, 0 = unknown); only used with LevelGrade / Modern.
#[no_mangle]
pub extern "system" fn c47gfx_post_level(ch: usize) -> usize { CH_WANT.swap(ch.min(5), SeqCst) }
/// c47menu: 1 = this level's depth haze fades to black instead of grey-blue (C2_1), 0 = the usual colour.
#[no_mangle]
pub extern "system" fn c47gfx_post_haze_black(on: usize) -> usize { HAZE_BLACK.swap(on.min(1), SeqCst) }
/// Set LUT file k (0..5 = LutFile0..5 per chapter, 6 = LutFile) to `path` (absolute, NUL-terminated; null or "" clears
/// it); the next pass uploads the LUT again. tools/grade/ (review frames, test_post_grade_match). Returns 1 if k is known.
#[no_mangle]
pub unsafe extern "system" fn c47gfx_post_lut(k: usize, path: *const u8) -> usize {
    if k > LUT_ANY { return 0; }
    let mut n = 0usize;
    if !path.is_null() { while n < 298 && *path.add(n) != 0 { n += 1; } }
    let name = if n == 0 { &[][..] } else { core::slice::from_raw_parts(path, n) };
    set_lut_path(k, b"\0".as_ptr(), name);              // no folder: the path as given
    LUT_RELOAD.store(1, SeqCst);
    1
}
/// CRT preset at run time: 0 off, 1..3 the presets (ini CRT=). Returns the old mask.
#[no_mangle]
pub extern "system" fn c47gfx_post_crt(n: usize) -> usize {
    unsafe {
        if (1..=3).contains(&n) { CRT_N.store(n, SeqCst); CRT_P = CRT_PRESETS[n - 1]; WANT.store(1, SeqCst); MASK.fetch_or(CRT_BIT, SeqCst) }
        else { CRT_N.store(0, SeqCst); MASK.fetch_and(!CRT_BIT, SeqCst) }
    }
}
/// c47menu's CRT debug key: cmd 1 = the next preset (off -> 1 -> 2 -> 3 -> off), 0 = only read. Not saved.
/// Returns the preset now in use (0 off).
#[no_mangle]
pub extern "system" fn c47gfx_post_crt_cycle(cmd: usize) -> usize {
    let on = MASK.load(SeqCst) & CRT_BIT != 0;
    let cur = if on { CRT_N.load(SeqCst) } else { 0 };
    if cmd == 1 { c47gfx_post_crt((cur + 1) % 4); }
    if MASK.load(SeqCst) & CRT_BIT != 0 { CRT_N.load(SeqCst) } else { 0 }
}
/// CRT tuning: i 0 scanlines, 1 aperture mask, 2 curvature, 3 glow; v 0..100. Returns 1 if i is known.
#[no_mangle]
pub extern "system" fn c47gfx_post_crt_param(i: usize, v: usize) -> usize {
    if i > 3 { return 0; }
    unsafe { CRT_P[i] = (v.min(100)) as f32 / 100.0; }
    1
}
/// The colour grade's in-game debug keys (c47menu grade_keys: F7 / F8, playtest 021 "debug toggle + intensity").
/// cmd 1 = grade on / off (mask bit 1; on also asks for the pass), 2 = strength +10, 3 = strength -10 (0..200, the
/// ini's GradeStrength scale; above 100 the grade is pushed past the LUT, playtest 032), 4 = LevelGrade (the chapter's grade) on / off; 0 = only read. Nothing is written to
/// the ini. Returns on | strength << 8 | LevelGrade << 16 | chapter << 20.
#[no_mangle]
pub extern "system" fn c47gfx_post_grade(cmd: usize) -> usize {
    unsafe {
        let step = |d: i32| { GRADE_K = ((((GRADE_K * 100.0 + 0.5) as i32 + d).clamp(0, 200)) as f32) / 100.0; };
        match cmd {
            1 => { let old = MASK.fetch_xor(1, SeqCst); if old & 1 == 0 { WANT.store(1, SeqCst); } }
            2 => step(10),
            3 => step(-10),
            4 => { LEVEL_MODE.fetch_xor(1, SeqCst); LUT_RELOAD.store(1, SeqCst); }
            _ => {}
        }
        (MASK.load(SeqCst) & 1) | (((GRADE_K * 100.0 + 0.5) as usize) << 8) | (LEVEL_MODE.load(SeqCst) << 16)
            | (CH_WANT.load(SeqCst) << 20)
    }
}
/// Test export: set a strength like the ini does (0 GradeStrength, 1 GrainStrength, 2 BloomStrength,
/// 3 BloomThreshold, 4 AOStrength, 5 AORadius, 6 SharpenStrength, 7 VignetteStrength, 8 AOContact, 9 HazeStrength,
/// 10 TonemapStrength, 11 AODistance (metres), 12 FogFollowsGrade 0/1, 13 the pre-034 AO 0/1 (test_ao_shimmer --stock);
/// v in the ini's scale); returns 1 if i is known.
#[no_mangle]
pub extern "system" fn c47gfx_post_param(i: usize, v: usize) -> usize {
    let f = v as f32 / 100.0;
    unsafe { match i {
        0 => GRADE_K = f.min(2.0), 1 => GRAIN_K = f.min(1.0) / 4.0, 2 => BLOOM_K = f.min(1.0),
        3 => BLOOM_T = f.min(0.95), 4 => AO_K = f.min(1.0), 5 => AO_R = f.clamp(0.1, 4.0) * 64.0,
        6 => SHARP_K = f.min(1.0), 7 => VIG_K = f.min(1.0), 8 => AO_CONTACT = f.min(1.0),
        9 => HAZE_K = f.min(1.0), 10 => TONE_K = f.min(1.0),
        11 => AO_FADE = v.min(500) as f32 * 100.0,                 // AODistance in metres (v as given; 0 = no fade)
        12 => FOG_FOLLOW.store((v != 0) as usize, SeqCst),
        13 => AO_LEGACY = (v != 0) as u32 as f32,
        _ => return 0 } }
    1
}
