//! c47gfx: texture replacement hook (c47gfx.ini [Render] TextureReplace=1, default 0 = the original textures only).
//!
//! RenderOpenGL's texture upload FUN_0fb83700 is a thiscall method reached through a vtable slot (0xfb9f5dc, one aligned
//! store) with 11 stack arguments (decompile, read 2026-12-02):
//!   (this, tex record or 0, flags, width, height, p5, pixels, palette, name, p9, mipmaps, p11) ; callee pops 0x2c.
//!   flags & 4 = the data is a stacked colour + alpha image (height counts both: 2 * h; alpha stored inverted, 255 - A);
//!   pixels are u32 words 0xAARRGGBB (palette == 0), or 8-bit indices + a palette (palette != 0, the usual case);
//!   the size cap (width > 0x100, height > 0x100 / 0x200 with flag 4) replaces a texture by a 2x2 dummy: the three
//!   `cmp reg, imm32` (immediates at 0xfb83725 / 0xfb8373c / 0xfb83748) get 0x1000 / 0x2000 / 0x1000 so replacements can be bigger (the immediates are at those addresses).
//! The hook looks at the texture NAME (arg 8, e.g. "Asphalt_01.tga"): folder\<base>.png (base = last path part, no
//! extension; also <base>_upscayl_4x_ultramix_balanced.png, the owner's upscaler output) is decoded (png.rs) and handed to
//! the original function as 32-bit pixels with palette 0, so its own mip-map and upload code runs unchanged. No file / any
//! error / an aspect ratio that differs from the original = the original texture. Only when TextureReplace=1 is the cap
//! patched or the slot hooked: with it off nothing changes.
//! Folder: [Render] TextureFolder= (absolute, or relative to the plugin's folder), default "textures" next to
//! c47gfx.asi. Dev aids: env C47GFX_TEXREP=<folder> turns it on with that folder; [Render] TextureLog=1 / env
//! C47GFX_TEXLOG=1 writes c47gfx_textures.log (next to the plugin) with every uploaded name, size and what happened.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};
#[path = "texpath.rs"] mod texpath;                     // the folder join, bounded (unit-tested: tools/tests/test_plugin_units.py)

const RGL_PREF: usize = 0x0fb7_0000;
const SLOT: usize = 0x0fb9_f5dc;                     // vtable slot holding the upload function
const UPLOAD: usize = 0x0fb8_3700;
const WSLOT: usize = 0x0fb9_f5e0;                    // vtable slot of the object upload FUN_0fb83000 (world textures: DXT / paletted / RGBA from a texture object)
const WFN: usize = 0x0fb8_3000;
const BIND_IAT: usize = 0x0fb9_f140;                 // IAT entry glBindTexture
const CAP1: usize = 0x0fb8_3725;                     // cmp esi, 0x100  (imm32)
const CAP2: usize = 0x0fb8_373c;                     // cmp edi, 0x200
const CAP3: usize = 0x0fb8_3748;                     // cmp edi, 0x100
const MAX_PX: usize = 2048 * 1024;
const FILE_CAP: usize = 8 << 20;

static TRIES: AtomicUsize = AtomicUsize::new(0);
static ENVN: AtomicUsize = AtomicUsize::new(7777);
static FOLDER_REFUSED: AtomicUsize = AtomicUsize::new(0);   // tests: the TextureFolder path was too long (its length; 0 = fine)
static WANT: AtomicUsize = AtomicUsize::new(0);
static PATCHED: AtomicUsize = AtomicUsize::new(0);
static SEEN: AtomicUsize = AtomicUsize::new(0);      // uploads seen with a name
static DONE: AtomicUsize = AtomicUsize::new(0);      // replaced
static BAD: AtomicUsize = AtomicUsize::new(0);       // file found but unusable
static LOCK: AtomicUsize = AtomicUsize::new(0);
static REPLACE_ON: AtomicUsize = AtomicUsize::new(0); // TextureReplace (file lookups + the lifted cap)
static SOFTENED: AtomicUsize = AtomicUsize::new(0);  // textures feathered (SoftTextures)
static SOFT_R: AtomicUsize = AtomicUsize::new(2);    // blur radius in texels
static mut SOFT: [[u8; 20]; 6] = [[0; 20]; 6];       // SoftTextures patterns (lower case, 0-terminated)
static mut NSOFT: usize = 0;
static FILTER: AtomicUsize = AtomicUsize::new(1);    // [Render] TextureFilter (trilinear + anisotropy on replaced textures)
static ANISO: AtomicUsize = AtomicUsize::new(8);     // [Render] Aniso
static ANISO_MAX: AtomicUsize = AtomicUsize::new(1);
static GENM: AtomicUsize = AtomicUsize::new(0);      // glGenerateMipmap (1 = none)
static GLTP: AtomicUsize = AtomicUsize::new(0);      // glTexParameteri
static FILTERED: AtomicUsize = AtomicUsize::new(0);
static LOGGING: AtomicUsize = AtomicUsize::new(0);
static mut ORIG: usize = 0;
static mut WORLD_ORIG: usize = 0;
static mut BIND_ORIG: usize = 0;
static FONT_NEAREST: AtomicUsize = AtomicUsize::new(0); // [Render] FontNearest: the engine's `Font` atlas (subtitles) sampled with GL_NEAREST (no bleed from the neighbouring glyph)
static FILTER_ALL: AtomicUsize = AtomicUsize::new(0);  // [Render] TextureFilterAll: trilinear + anisotropy on every world texture that has mip levels
static ACTIVE: AtomicUsize = AtomicUsize::new(0);
static BIND_FIRST: AtomicUsize = AtomicUsize::new(0);
static BIND_LAST: AtomicUsize = AtomicUsize::new(0);
static WSEEN: AtomicUsize = AtomicUsize::new(0);
static mut SCRATCH2: usize = 0;
static mut FOLDER: [u8; 300] = [0; 300];
static mut FLEN: usize = 0;
static mut LOGPATH: [u8; 300] = [0; 300];
static mut LOGH: isize = -1;
static mut SCRATCH: usize = 0;                       // file | raw | out
static mut LAST: [u8; 64] = [0; 64];
// load-speed lane (2026-12-08): where a level load's replacement time goes, in QueryPerformanceCounter ticks
// (c47gfx_texrep 16..22; tools/re/load_timing.py reads them). Cheap: two QPC calls per step.
static T_FILE: AtomicUsize = AtomicUsize::new(0);    // try_file: open + read (hits and misses)
static T_DEC: AtomicUsize = AtomicUsize::new(0);     // png::decode
static T_ORIG: AtomicUsize = AtomicUsize::new(0);    // the engine's own upload of a replaced texture (its CPU mip chain + glTexImage)
static T_GL: AtomicUsize = AtomicUsize::new(0);      // world path: our glTexImage2D + glGenerateMipmap, and filter_fix
static T_WORIG: AtomicUsize = AtomicUsize::new(0);   // world path: the engine's upload of the original (also when replaced)
static B_READ: AtomicUsize = AtomicUsize::new(0);    // PNG bytes read
static N_MISS: AtomicUsize = AtomicUsize::new(0);    // file lookups that found nothing
static mut QPC: usize = 0;
unsafe fn now() -> usize {
    if QPC == 0 { QPC = k32(b"QueryPerformanceCounter\0"); if QPC == 0 { QPC = 1; } }
    if QPC == 1 { return 0; }
    let mut t = 0i64; (core::mem::transmute::<usize, unsafe extern "system" fn(*mut i64) -> i32>(QPC))(&mut t); t as usize
}
unsafe fn qpf() -> usize {
    let f = k32(b"QueryPerformanceFrequency\0"); if f == 0 { return 0; }
    let mut t = 0i64; (core::mem::transmute::<usize, unsafe extern "system" fn(*mut i64) -> i32>(f))(&mut t); t as usize
}
fn add(c: &AtomicUsize, t0: usize) { let t = unsafe { now() }; c.fetch_add(t.wrapping_sub(t0), SeqCst); }

type FnUpload = unsafe extern "thiscall" fn(usize, usize, u32, i32, i32, i32, usize, usize, usize, i32, u32, i32) -> usize;
type FnVirtualAlloc = unsafe extern "system" fn(usize, usize, u32, u32) -> usize;
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnReadFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnWriteFile = unsafe extern "system" fn(isize, *const u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;
type FnGetFileSize = unsafe extern "system" fn(isize, *mut u32) -> u32;
type FnGetPrivateProfileStringA = unsafe extern "system" fn(*const u8, *const u8, *const u8, *mut u8, u32, *const u8) -> u32;

unsafe fn k32(name: &[u8]) -> usize { export(module(b"kernel32.dll"), name) }

/// "tag name a b c" line into the log (when on).
unsafe fn log(tag: &[u8], name: &[u8], a: i32, b: i32, c: i32) {
    if LOGGING.load(SeqCst) == 0 { return; }
    if LOGH == -1 {
        let cf = k32(b"CreateFileA\0");
        if cf == 0 { return; }
        LOGH = (core::mem::transmute::<usize, FnCreateFileA>(cf))(core::ptr::addr_of!(LOGPATH) as *const u8, 0x4000_0000, 1, 0, 2, 0x80, 0);
        if LOGH == -1 { LOGGING.store(0, SeqCst); return; }
    }
    let mut buf = [0u8; 160]; let mut n = 0usize;
    for &ch in tag { buf[n] = ch; n += 1; }
    buf[n] = b' '; n += 1;
    for &ch in name { if n < 120 { buf[n] = ch; n += 1; } }
    for v in [a, b, c] {
        buf[n] = b' '; n += 1;
        let mut v = v; if v < 0 { buf[n] = b'-'; n += 1; v = -v; }
        let mut t = [0u8; 12]; let mut k = 0; let mut x = v as u32;
        loop { t[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 { break; } }
        while k > 0 { k -= 1; buf[n] = t[k]; n += 1; }
    }
    buf[n] = 10; n += 1;
    let wf = k32(b"WriteFile\0");
    if wf != 0 { let mut w = 0u32; (core::mem::transmute::<usize, FnWriteFile>(wf))(LOGH, buf.as_ptr(), n as u32, &mut w, 0); }
}

/// Last path component of the name without its extension, as bytes (max 63).
unsafe fn base_of(name: usize, out: &mut [u8; 64]) -> usize {
    let mut len = 0usize; while len < 200 && *((name + len) as *const u8) != 0 { len += 1; }
    let mut s = 0usize; for i in 0..len { let c = *((name + i) as *const u8); if c == b'\\' || c == b'/' { s = i + 1; } }
    let mut e = len; for i in s..len { if *((name + i) as *const u8) == b'.' { e = i; } }
    let n = (e - s).min(63);
    for i in 0..n { out[i] = *((name + s + i) as *const u8); }
    n
}

/// Intro / flash-back / fade effect textures (logos, title text, gradients, fades, caustics ...): 2D art that is not world geometry, so they
/// keep the engine's own filter and are never replaced (an anisotropic trilinear logo is soft; the original EIDOS / IOI look is wanted).
fn is_2d_effect(base: &[u8]) -> bool {
    let mut l = [0u8; 64]; let n = base.len().min(64);
    for i in 0..n { l[i] = base[i].to_ascii_lowercase(); }
    let l = &l[..n];
    const PRE: [&[u8]; 9] = [b"gradient", b"text_", b"logo_", b"iologo", b"fade_", b"bluestreaks", b"red_glow", b"watercaustics", b"grey50"];
    const EXACT: [&[u8]; 7] = [b"metal_01", b"add", b"add_cells", b"cell", b"checker", b"clouds_03", b"white"];
    PRE.iter().any(|p| l.starts_with(p)) || EXACT.iter().any(|e| l == *e)
}

unsafe fn try_file(base: &[u8], suffix: &[u8], file: *mut u8) -> Option<usize> {
    let (cf, rf, ch, gs) = (k32(b"CreateFileA\0"), k32(b"ReadFile\0"), k32(b"CloseHandle\0"), k32(b"GetFileSize\0"));
    if cf == 0 || rf == 0 || ch == 0 || gs == 0 { return None; }
    let mut path = [0u8; 400]; let mut n = 0usize;
    let f = &*core::ptr::addr_of!(FOLDER);
    for i in 0..FLEN { path[n] = f[i]; n += 1; }
    for &c in base { path[n] = c; n += 1; }
    for &c in suffix { if c == 0 { break; } path[n] = c; n += 1; }
    path[n] = 0;
    let t0 = now();
    let h = (core::mem::transmute::<usize, FnCreateFileA>(cf))(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);
    if h == -1 { N_MISS.fetch_add(1, SeqCst); add(&T_FILE, t0); return None; }
    let size = (core::mem::transmute::<usize, FnGetFileSize>(gs))(h, core::ptr::null_mut()) as usize;
    let mut got = 0u32;
    let ok = size > 0 && size <= FILE_CAP && (core::mem::transmute::<usize, FnReadFile>(rf))(h, file, size as u32, &mut got, 0) != 0 && got as usize == size;
    (core::mem::transmute::<usize, FnCloseHandle>(ch))(h);
    add(&T_FILE, t0); if ok { B_READ.fetch_add(size, SeqCst); }
    if ok { Some(size) } else { BAD.fetch_add(1, SeqCst); None }
}

// ---------------------------------------------------------------- decoded-texture cache (load-speed lane, 2026-12-08)
// tools/re/load_timing.py: with hd_textures a C1_4 load took ~10 s, 7-9 s of it decoding ~150 MB of PNGs (texrep timers).
// [Render] TextureCache=1 (default; env C47GFX_TEXCACHE=0 turns it off): the first time a PNG is decoded its pixels go to
// <TextureFolder>\cache\<name>.c47t; later loads read them back (one file read, no inflate). Header [u32; 8]: "C47T",
// version 1, width, height, flags (1 alpha, 2 packed BGR without alpha byte, 4 = the _upscayl name), and the PNG's size
// + last-write time: a changed PNG no longer matches and is decoded (and cached) again. Any error = the plain decode.
const UPS: &[u8] = b"_upscayl_4x_ultramix_balanced.png\0";
const C47T: u32 = 0x5437_3443;
static CACHE_ON: AtomicUsize = AtomicUsize::new(1);
static NO_GHOST: AtomicUsize = AtomicUsize::new(0);   // DisableProcessWindowsGhosting called ([Window] NoGhosting)
static C_HIT: AtomicUsize = AtomicUsize::new(0);
static C_WRITE: AtomicUsize = AtomicUsize::new(0);
static C_DIR: AtomicUsize = AtomicUsize::new(0);     // cache folder created (or found)
static T_CACHE: AtomicUsize = AtomicUsize::new(0);   // cache reads + writes (QPC ticks)
type FnGetAttrEx = unsafe extern "system" fn(*const u8, u32, *mut u32) -> i32;

/// FOLDER + `mid` + base + `suffix` (0-terminated) into `path`.
unsafe fn join(path: &mut [u8; 400], mid: &[u8], base: &[u8], suffix: &[u8]) {
    let mut n = 0usize;
    let f = &*core::ptr::addr_of!(FOLDER);
    for i in 0..FLEN { path[n] = f[i]; n += 1; }
    for &c in mid.iter().chain(base.iter()) { if n < 390 { path[n] = c; n += 1; } }
    for &c in suffix { if c == 0 || n >= 399 { break; } path[n] = c; n += 1; }
    path[n] = 0;
}

/// Size and last-write time of the PNG (WIN32_FILE_ATTRIBUTE_DATA: [5], [6] = time, [8] = size).
unsafe fn png_stat(base: &[u8], suffix: &[u8], st: &mut [u32; 9]) -> bool {
    let ga = k32(b"GetFileAttributesExA\0");
    if ga == 0 { return false; }
    let mut p = [0u8; 400]; join(&mut p, b"", base, suffix);
    (core::mem::transmute::<usize, FnGetAttrEx>(ga))(p.as_ptr(), 0, st.as_mut_ptr()) != 0 && st[0] & 0x10 == 0
}

unsafe fn cache_read(base: &[u8], key: &[u32; 4], out: *mut u32) -> Option<(usize, usize, bool)> {
    let (cf, rf, ch, gs) = (k32(b"CreateFileA\0"), k32(b"ReadFile\0"), k32(b"CloseHandle\0"), k32(b"GetFileSize\0"));
    if cf == 0 || rf == 0 || ch == 0 || gs == 0 { return None; }
    let mut p = [0u8; 400]; join(&mut p, b"cache\\", base, b".c47t\0");
    let h = (core::mem::transmute::<usize, FnCreateFileA>(cf))(p.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);
    if h == -1 { return None; }
    let read = |dst: *mut u8, n: usize| -> bool {
        let mut got = 0u32;
        (core::mem::transmute::<usize, FnReadFile>(rf))(h, dst, n as u32, &mut got, 0) != 0 && got as usize == n
    };
    let mut hd = [0u32; 8];
    let mut res = None;
    if read(hd.as_mut_ptr() as *mut u8, 32) && hd[0] == C47T && hd[1] == 1 && hd[4] & 4 == key[0] && hd[5] == key[1] && hd[6] == key[2] && hd[7] == key[3] {
        let (w, hh, fl) = (hd[2] as usize, hd[3] as usize, hd[4]);
        let n = w * hh; let packed = fl & 2 != 0;
        let bytes = if packed { n * 3 } else { n * 4 };
        let size = (core::mem::transmute::<usize, FnGetFileSize>(gs))(h, core::ptr::null_mut()) as usize;
        if n > 0 && n <= MAX_PX && size == 32 + bytes && read(out as *mut u8, bytes) {
            if packed {                                   // B G R bytes -> 0xFFRRGGBB words, from the back (in place)
                let b = out as *const u8;
                for i in (0..n).rev() {
                    let q = b.add(i * 3);
                    *out.add(i) = 0xff00_0000 | (*q.add(2) as u32) << 16 | (*q.add(1) as u32) << 8 | *q as u32;
                }
            }
            res = Some((w, hh, fl & 1 != 0));
        }
    }
    (core::mem::transmute::<usize, FnCloseHandle>(ch))(h);
    res
}

unsafe fn cache_write(base: &[u8], key: &[u32; 4], w: usize, h: usize, alpha: bool, out: *const u32, tmp: *mut u8) {
    let (cf, wf, ch, mv, cd) = (k32(b"CreateFileA\0"), k32(b"WriteFile\0"), k32(b"CloseHandle\0"), k32(b"MoveFileExA\0"), k32(b"CreateDirectoryA\0"));
    if cf == 0 || wf == 0 || ch == 0 || mv == 0 { return; }
    if C_DIR.swap(1, SeqCst) == 0 && cd != 0 {
        let mut d = [0u8; 400]; join(&mut d, b"cache", b"", b"\0");
        (core::mem::transmute::<usize, unsafe extern "system" fn(*const u8, usize) -> i32>(cd))(d.as_ptr(), 0);
    }
    let n = w * h;
    let (data, bytes) = if alpha { (out as *const u8, n * 4) } else {
        for i in 0..n { let v = *out.add(i); let q = tmp.add(i * 3); *q = v as u8; *q.add(1) = (v >> 8) as u8; *q.add(2) = (v >> 16) as u8; }
        (tmp as *const u8, n * 3)
    };
    let hd: [u32; 8] = [C47T, 1, w as u32, h as u32, key[0] | alpha as u32 | if alpha { 0 } else { 2 }, key[1], key[2], key[3]];
    let mut fin = [0u8; 400]; join(&mut fin, b"cache\\", base, b".c47t\0");
    let mut tp = [0u8; 400]; join(&mut tp, b"cache\\", base, b".c47t.tmp\0");
    let f = (core::mem::transmute::<usize, FnCreateFileA>(cf))(tp.as_ptr(), 0x4000_0000, 0, 0, 2, 0x80, 0);
    if f == -1 { return; }
    let wr = core::mem::transmute::<usize, FnWriteFile>(wf);
    let mut put = 0u32; let mut put2 = 0u32;
    let ok = wr(f, hd.as_ptr() as *const u8, 32, &mut put, 0) != 0 && wr(f, data, bytes as u32, &mut put2, 0) != 0 && put2 as usize == bytes;
    (core::mem::transmute::<usize, FnCloseHandle>(ch))(f);
    if ok && (core::mem::transmute::<usize, unsafe extern "system" fn(*const u8, *const u8, u32) -> i32>(mv))(tp.as_ptr(), fin.as_ptr(), 1) != 0 {
        C_WRITE.fetch_add(1, SeqCst);
    }
}

/// The replacement PNG for `base` (`base.png`, else the upscaler's name) decoded into `out` - from the cache when it
/// holds this exact file. `file` / `raw` are the scratch buffers (FILE_CAP, 9 MB).
unsafe fn load_png(base: &[u8], file: *mut u8, raw: *mut u8, out: *mut u32) -> Option<(usize, usize, bool)> {
    let cache = CACHE_ON.load(SeqCst) != 0;
    let mut key = [0u32; 4]; let mut suffix: &[u8] = b".png\0";
    if cache {
        let t0 = now();
        let mut st = [0u32; 9];
        let found = if png_stat(base, b".png\0", &mut st) { true } else if png_stat(base, UPS, &mut st) { key[0] = 4; suffix = UPS; true } else { false };
        add(&T_FILE, t0);
        if !found { N_MISS.fetch_add(2, SeqCst); return None; }
        key[1] = st[8]; key[2] = st[5]; key[3] = st[6];
        let t0 = now();
        let r = cache_read(base, &key, out);
        add(&T_CACHE, t0);
        if r.is_some() { C_HIT.fetch_add(1, SeqCst); return r; }
    }
    let sz = if cache { try_file(base, suffix, file) }
             else { match try_file(base, b".png\0", file) { Some(s) => Some(s), None => try_file(base, UPS, file) } };
    let sz = sz?;
    let t0 = now();
    let res = png::decode(file, sz, raw, 9 * (1 << 20), out, MAX_PX);
    add(&T_DEC, t0);
    match res {
        None => { BAD.fetch_add(1, SeqCst); }
        Some((w, h, alpha)) => if cache { let t0 = now(); cache_write(base, &key, w, h, alpha, out, raw); add(&T_CACHE, t0); },
    }
    res
}

fn is_soft(base: &[u8]) -> bool {
    unsafe {
        let n = NSOFT;
        let list = &*core::ptr::addr_of!(SOFT);
        'e: for e in 0..n {
            let pat = &list[e]; let pl = pat.iter().position(|&c| c == 0).unwrap_or(pat.len());
            if pl == 0 || pl > base.len() { continue; }
            for s in 0..=base.len() - pl {
                let mut ok = true;
                for k in 0..pl { if base[s + k].to_ascii_lowercase() != pat[k] { ok = false; break; } }
                if ok { return true; }
            }
            continue 'e;
        }
        false
    }
}

/// The engine's own decoding of a texture (palette / 32-bit, optional stacked alpha plane: see the header) into `out`
/// (0xAARRGGBB, A = 255 - final alpha: the stacked-alpha convention), then a box blur of radius r (premultiplied by the
/// alpha, so edges don't darken). Returns whether any pixel is not opaque (the caller then sets flag 4).
unsafe fn soften(flags: u32, w: usize, h: usize, pix: usize, pal: usize, out: *mut u32, tmp: *mut u32, r: usize) -> bool {
    let n = w * h;
    let f4 = flags & 4 != 0;
    // 1. decode: out = colour (0x00RRGGBB) and tmp = final alpha in the low byte
    for i in 0..n {
        let (c, a) = if pal != 0 {
            let idx = *((pix + i) as *const u8) as usize;
            let word = *((pal + idx * 4) as *const u32);
            let a = if f4 { 255 - *((pix + n + i) as *const u8) as u32 } else { 255 - (word >> 24) };
            (word & 0x00ff_ffff, a)
        } else {
            let word = *((pix + i * 4) as *const u32);
            (word & 0x00ff_ffff, if f4 { 255 - (word >> 24) } else { 255 })
        };
        *out.add(i) = c; *tmp.add(i) = a;
    }
    // 2. blur (separable box, premultiplied) into the second half of tmp, then back
    let r = r.clamp(1, 4) as isize;
    let (sw, sh) = (w as isize, h as isize);
    let mut any = false;
    for y in 0..sh {
        for x in 0..sw {
            let (mut sr, mut sg, mut sb, mut sa, mut cnt) = (0u32, 0u32, 0u32, 0u32, 0u32);
            for dy in -r..=r { for dx in -r..=r {
                let (xx, yy) = ((x + dx).clamp(0, sw - 1), (y + dy).clamp(0, sh - 1));
                let k = (yy * sw + xx) as usize;
                let (c, a) = (*out.add(k), *tmp.add(k));
                sr += ((c >> 16) & 255) * a; sg += ((c >> 8) & 255) * a; sb += (c & 255) * a; sa += a; cnt += 1;
            } }
            let k = (y * sw + x) as usize;
            let fa_out = sa / cnt;
            let (r2, g2, b2) = if sa > 0 { (sr / sa, sg / sa, sb / sa) } else { ((*out.add(k) >> 16) & 255, (*out.add(k) >> 8) & 255, *out.add(k) & 255) };
            if fa_out < 255 { any = true; }
            *tmp.add(n + k) = ((255 - fa_out) << 24) | (r2 << 16) | (g2 << 8) | b2;
        }
    }
    for i in 0..n { *out.add(i) = *tmp.add(n + i); }
    any
}

/// Shimmer fix for high-resolution replacements: the engine leaves the min filter at GL_NEAREST_MIPMAP_LINEAR (0x2701) unless
/// its own trilinear option is on, and never sets anisotropy for uploads. Right after the engine's upload the new texture is
/// still bound, so set trilinear (0x2703) and the anisotropy level ([Render] Aniso, default 8, clamped to the driver maximum)
/// on it. Only replaced textures are touched; [Render] TextureFilter=0 turns this off.
unsafe fn filter_fix(mips: u32) {
    if FILTER.load(SeqCst) == 0 { return; }
    let gl = module(b"opengl32.dll");
    if gl == 0 { return; }
    if GLTP.load(SeqCst) == 0 {
        let tp = export(gl, b"glTexParameteri\0");
        let gf = export(gl, b"glGetFloatv\0");
        let gs = export(gl, b"glGetString\0");
        if tp == 0 { FILTER.store(0, SeqCst); return; }
        let mut maxa = 1.0f32;
        // the extension string contains "texture_filter_anisotropic" when 0x84ff (max anisotropy) is valid
        if gs != 0 && gf != 0 {
            let s = (core::mem::transmute::<usize, unsafe extern "system" fn(u32) -> usize>(gs))(0x1f03);
            if s > 0x10000 {
                let pat = b"texture_filter_anisotropic";
                let mut i = 0usize; let mut found = false;
                while i < 20000 && *((s + i) as *const u8) != 0 {
                    let mut k = 0; while k < pat.len() && *((s + i + k) as *const u8) == pat[k] { k += 1; }
                    if k == pat.len() { found = true; break; }
                    i += 1;
                }
                if found { (core::mem::transmute::<usize, unsafe extern "system" fn(u32, *mut f32)>(gf))(0x84ff, &mut maxa); }
            }
        }
        ANISO_MAX.store(maxa as usize, SeqCst);
        GLTP.store(tp, SeqCst);
    }
    let tp = core::mem::transmute::<usize, unsafe extern "system" fn(u32, u32, i32)>(GLTP.load(SeqCst));
    // a complete mip chain is needed for 0x2703: regenerate it from level 0 when the driver can, else only trust the engine's own
    let mut chain = mips & 0xff != 0;
    if GENM.load(SeqCst) == 0 {
        let wg = export(gl, b"wglGetProcAddress\0");
        let mut f = 1usize;
        if wg != 0 {
            let g = core::mem::transmute::<usize, unsafe extern "system" fn(*const u8) -> usize>(wg);
            let a = g(b"glGenerateMipmap\0".as_ptr());
            let b = if a > 0x10000 { a } else { g(b"glGenerateMipmapEXT\0".as_ptr()) };
            if b > 0x10000 { f = b; }
        }
        GENM.store(f, SeqCst);
    }
    let gm = GENM.load(SeqCst);
    if gm > 1 { (core::mem::transmute::<usize, unsafe extern "system" fn(u32)>(gm))(0xde1); chain = true; }
    if chain { tp(0xde1, 0x2801, 0x2703); }
    let want = ANISO.load(SeqCst).min(ANISO_MAX.load(SeqCst));
    if want > 1 { tp(0xde1, 0x84fe, want as i32); }
    FILTERED.fetch_add(1, SeqCst);
}

unsafe extern "thiscall" fn upload(this: usize, rec: usize, flags: u32, w: i32, h: i32, p5: i32, pix: usize, pal: usize, name: usize,
                                   p9: i32, mips: u32, p11: i32) -> usize {
    let orig = core::mem::transmute::<usize, FnUpload>(ORIG);
    if name < 0x10000 || pix == 0 { return orig(this, rec, flags, w, h, p5, pix, pal, name, p9, mips, p11); }
    SEEN.fetch_add(1, SeqCst);
    let mut base = [0u8; 64];
    let bn = base_of(name, &mut base);
    let lowname = &base[..bn];
    if bn == 0 || lowname == b"MiniFont" || lowname == b"minifont" { return orig(this, rec, flags, w, h, p5, pix, pal, name, p9, mips, p11); }
    let (oh, ow) = (if flags & 4 != 0 { h / 2 } else { h }, w);
    // one replacement at a time (the scratch buffers are shared)
    while LOCK.swap(1, SeqCst) != 0 { }
    let mut res: Option<(usize, usize, bool)> = None;
    if SCRATCH == 0 {
        let va = k32(b"VirtualAlloc\0");
        if va != 0 { SCRATCH = (core::mem::transmute::<usize, FnVirtualAlloc>(va))(0, FILE_CAP + 9 * (1 << 20) + MAX_PX * 4 + 4096, 0x3000, 4); }
    }
    if SCRATCH != 0 {
        let file = SCRATCH as *mut u8;
        let raw = (SCRATCH + FILE_CAP) as *mut u8;
        let out = (SCRATCH + FILE_CAP + 9 * (1 << 20)) as *mut u32;
        if REPLACE_ON.load(SeqCst) != 0 { res = load_png(lowname, file, raw, out); }
        if let Some((nw, nh, alpha)) = res {
            let pow2 = |v: usize| v != 0 && v & (v - 1) == 0;
            if !pow2(nw) || !pow2(nh) || nw * (oh.max(1) as usize) != nh * (ow.max(1) as usize) { BAD.fetch_add(1, SeqCst); res = None; }
            else {
                // words are 0xAARRGGBB with the PNG's alpha; with alpha the engine wants it inverted and flag 4 (stacked height)
                let n = nw * nh; let px = core::slice::from_raw_parts_mut(out, n);
                let mut nf = flags & !4;
                if alpha { for v in px.iter_mut() { *v = (*v & 0x00ff_ffff) | ((255 - (*v >> 24)) << 24); } nf |= 4; }
                else { for v in px.iter_mut() { *v |= 0xff00_0000; } }
                DONE.fetch_add(1, SeqCst);
                log(b"replaced", &base[..bn], nw as i32, nh as i32, w);
                let t0 = now();
                let r = orig(this, rec, nf, nw as i32, if alpha { nh as i32 * 2 } else { nh as i32 }, p5, out as usize, 0, name, p9, mips, p11);
                add(&T_ORIG, t0);
                LOCK.store(0, SeqCst);
                let t0 = now(); filter_fix(mips); add(&T_GL, t0);
                return r;
            }
        }
        // no replacement: textures named in SoftTextures= are feathered (a box blur of the decoded pixels, same size)
        if is_soft(lowname) && (w as usize) * (oh.max(1) as usize) <= 512 * 512 && w > 0 && oh > 0 {
            let alpha = soften(flags, w as usize, oh as usize, pix, pal, out, raw as *mut u32, SOFT_R.load(SeqCst));
            SOFTENED.fetch_add(1, SeqCst);
            log(b"softened", &base[..bn], w, oh, SOFT_R.load(SeqCst) as i32);
            let nf = if alpha { flags | 4 } else { flags & !4 };
            let r = orig(this, rec, nf, w, if alpha { oh * 2 } else { oh }, p5, out as usize, 0, name, p9, mips, p11);
            LOCK.store(0, SeqCst);
            return r;
        }
    }
    LOCK.store(0, SeqCst);
    log(b"original", &base[..bn], w, h, (flags as i32) | if pal != 0 { 0x1000 } else { 0 });
    let r = orig(this, rec, flags, w, h, p5, pix, pal, name, p9, mips, p11);
    if FONT_NEAREST.load(SeqCst) != 0 && lowname.eq_ignore_ascii_case(b"font") {
        // right after the engine's upload the texture is still bound: plain nearest, min and mag (the atlas has no mip chain use for text)
        let tp = export(module(b"opengl32.dll"), b"glTexParameteri\0");
        if tp != 0 {
            let tp = core::mem::transmute::<usize, unsafe extern "system" fn(u32, u32, i32)>(tp);
            tp(0xde1, 0x2801, 0x2600); tp(0xde1, 0x2800, 0x2600);
            log(b"fontnearest", lowname, w, h, 0);
        }
    }
    r
}


unsafe extern "system" fn bind_hook(target: u32, id: u32) {
    if ACTIVE.load(SeqCst) == 1 && target == 0xde1 { if BIND_FIRST.load(SeqCst) == 0 { BIND_FIRST.store(id as usize, SeqCst); } BIND_LAST.store(id as usize, SeqCst); }
    (core::mem::transmute::<usize, unsafe extern "system" fn(u32, u32)>(BIND_ORIG))(target, id)
}

/// World textures: the texture-object upload FUN_0fb83000 (thiscall, one argument: an object with vfunc 4 = name, 0x1c / 0x20 = width / height)
/// uploads DXT / paletted / RGBA data itself. After the engine's own upload the new GL texture is re-specified at level 0 with the PNG
/// (BGRA), the mip chain regenerated and the filter fix applied; the texture id comes from the glBindTexture the function makes first.
unsafe extern "thiscall" fn world(this: usize, obj: usize) -> usize {
    let orig = core::mem::transmute::<usize, unsafe extern "thiscall" fn(usize, usize) -> usize>(WORLD_ORIG);
    if obj < 0x10000 || (REPLACE_ON.load(SeqCst) == 0 && FILTER_ALL.load(SeqCst) == 0) { return orig(this, obj); }
    let vt = *(obj as *const usize);
    let vf = |o: usize| core::mem::transmute::<usize, unsafe extern "thiscall" fn(usize) -> usize>(*((vt + o) as *const usize));
    let name = vf(4)(obj);
    if name < 0x10000 { return orig(this, obj); }
    WSEEN.fetch_add(1, SeqCst);
    let mut base = [0u8; 64];
    let bn = base_of(name, &mut base);
    if bn == 0 { return orig(this, obj); }
    if is_2d_effect(&base[..bn]) { return orig(this, obj); }
    let (ow, oh) = (vf(0x1c)(obj) as i32, vf(0x20)(obj) as i32);
    let mut res: Option<(usize, usize, bool)> = None;
    if SCRATCH2 == 0 {
        let va = k32(b"VirtualAlloc\0");
        if va != 0 { SCRATCH2 = (core::mem::transmute::<usize, FnVirtualAlloc>(va))(0, FILE_CAP + 9 * (1 << 20) + MAX_PX * 4 + 4096, 0x3000, 4); }
    }
    let rep_on = REPLACE_ON.load(SeqCst) != 0;
    if !rep_on { SCRATCH2 = SCRATCH2; }
    let out = if SCRATCH2 != 0 { (SCRATCH2 + FILE_CAP + 9 * (1 << 20)) as *mut u32 } else { core::ptr::null_mut() };
    if SCRATCH2 != 0 && rep_on {
        let file = SCRATCH2 as *mut u8; let raw = (SCRATCH2 + FILE_CAP) as *mut u8;
        let lowname = &base[..bn];
        res = load_png(lowname, file, raw, out);
    }
    BIND_FIRST.store(0, SeqCst); BIND_LAST.store(0, SeqCst); ACTIVE.store(1, SeqCst);
    let t0 = now();
    let r = orig(this, obj);
    add(&T_WORIG, t0);
    ACTIVE.store(0, SeqCst);
    let tg = now();
    let first = BIND_FIRST.load(SeqCst) as u32; let last = BIND_LAST.load(SeqCst) as u32;
    if let Some((nw, nh, alpha)) = res {
        let gl = module(b"opengl32.dll");
        let (ti, wg) = (export(gl, b"glTexImage2D\0"), export(gl, b"wglGetProcAddress\0"));
        let mut gm = 0usize;
        if wg != 0 && ow > 0 && oh > 0 {
            let g = core::mem::transmute::<usize, unsafe extern "system" fn(*const u8) -> usize>(wg);
            let a = g(b"glGenerateMipmap\0".as_ptr()); gm = if a > 0x10000 { a } else { g(b"glGenerateMipmapEXT\0".as_ptr()) };
            if gm <= 0x10000 { gm = 0; }
        }
        let same_aspect = (nw as i64) * (oh as i64) == (nh as i64) * (ow as i64);
        if first != 0 && ti != 0 && gm != 0 && same_aspect {
            let px = core::slice::from_raw_parts_mut(out, nw * nh);
            if !alpha { for v in px.iter_mut() { *v |= 0xff00_0000; } }
            let bind = core::mem::transmute::<usize, unsafe extern "system" fn(u32, u32)>(BIND_ORIG);
            bind(0xde1, first);
            (core::mem::transmute::<usize, unsafe extern "system" fn(u32, i32, i32, i32, i32, i32, u32, u32, *const u32)>(ti))(0xde1, 0, 0x1908, nw as i32, nh as i32, 0, 0x80e1, 0x1401, out);
            (core::mem::transmute::<usize, unsafe extern "system" fn(u32)>(gm))(0xde1);
            filter_fix(1);
            if last != 0 && last != first { bind(0xde1, last); }
            DONE.fetch_add(1, SeqCst);
            log(b"wreplaced", &base[..bn], nw as i32, nh as i32, ow);
        } else { log(b"wskipped", &base[..bn], nw as i32, nh as i32, ow); }
    } else {
        log(b"woriginal", &base[..bn], ow, oh, 0);
        if first != 0 && FILTER_ALL.load(SeqCst) != 0 { filter_original(first, last); }
    }
    add(&T_GL, tg);
    r
}

/// TextureFilterAll: an original world texture (just uploaded and still bound): trilinear when the engine uploaded a second mip level (a one-level
/// texture stays on its own plain filter: trilinear would make it incomplete), plus anisotropy.
unsafe fn filter_original(first: u32, last: u32) {
    let gl = module(b"opengl32.dll");
    if gl == 0 { return; }
    if GLTP.load(SeqCst) == 0 { filter_fix(1); return; }      // first use: filter_fix finds the entry points (it regenerates the chain of this one texture; harmless)
    let (gt, tp) = (export(gl, b"glGetTexLevelParameteriv\0"), GLTP.load(SeqCst));
    if gt == 0 || tp == 0 || BIND_ORIG == 0 { return; }
    let bind = core::mem::transmute::<usize, unsafe extern "system" fn(u32, u32)>(BIND_ORIG);
    let tpf = core::mem::transmute::<usize, unsafe extern "system" fn(u32, u32, i32)>(tp);
    bind(0xde1, first);
    let mut w1 = 0i32;
    core::mem::transmute::<usize, unsafe extern "system" fn(u32, i32, u32, *mut i32)>(gt)(0xde1, 1, 0x1000, &mut w1);
    if w1 > 0 { tpf(0xde1, 0x2801, 0x2703); }
    let want = ANISO.load(SeqCst).min(ANISO_MAX.load(SeqCst));
    if want > 1 && w1 > 0 { tpf(0xde1, 0x84fe, want as i32); }
    FILTERED.fetch_add(1, SeqCst);
    if last != 0 && last != first { bind(0xde1, last); }
}

unsafe fn plugin_dir(ini: *const u8, out: &mut [u8; 300]) -> usize {
    let mut i = 0usize; while i < 299 && *ini.add(i) != 0 { out[i] = *ini.add(i); i += 1; }
    while i > 0 && out[i - 1] != b'\\' && out[i - 1] != b'/' { i -= 1; }
    i
}

pub(crate) unsafe fn setup(ini: *const u8) {
    // load-speed lane (2026-12-08): a level load runs on the window's thread without pumping messages; after 5 s Windows
    // swaps in a "Not responding" ghost window, and a click on it offers to close the game (playtest 019: the first,
    // cold C1_4 load was closed as a hang, AppHangB1). [Window] NoGhosting=1 (default): DisableProcessWindowsGhosting,
    // so a long load just looks busy. The game itself is unchanged.
    if let Some(gp) = GPPI {
        if *ini == 0 || gp(b"Window\0".as_ptr(), b"NoGhosting\0".as_ptr(), 1, ini) != 0 {
            let f = export(module(b"user32.dll"), b"DisableProcessWindowsGhosting\0");
            if f != 0 { (core::mem::transmute::<usize, unsafe extern "system" fn()>(f))(); NO_GHOST.store(1, SeqCst); }
        }
    }
    let mut want = false; let mut dir = [0u8; 300];
    let d = plugin_dir(ini, &mut dir);
    let mut folder = [0u8; 300]; let mut fl = 0usize;
    if let Some(gp) = GPPI {
        if *ini != 0 {
            if gp(b"Render\0".as_ptr(), b"TextureReplace\0".as_ptr(), 0, ini) != 0 { want = true; REPLACE_ON.store(1, SeqCst); }
            if gp(b"Render\0".as_ptr(), b"TextureLog\0".as_ptr(), 0, ini) != 0 { LOGGING.store(1, SeqCst); }
            if gp(b"Render\0".as_ptr(), b"FontNearest\0".as_ptr(), 0, ini) != 0 { want = true; FONT_NEAREST.store(1, SeqCst); }
            if gp(b"Render\0".as_ptr(), b"TextureFilterAll\0".as_ptr(), 0, ini) != 0 { want = true; FILTER_ALL.store(1, SeqCst); }
            FILTER.store((gp(b"Render\0".as_ptr(), b"TextureFilter\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
            CACHE_ON.store((gp(b"Render\0".as_ptr(), b"TextureCache\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
            ANISO.store(gp(b"Render\0".as_ptr(), b"Aniso\0".as_ptr(), 8, ini).clamp(1, 16) as usize, SeqCst);
            SOFT_R.store(gp(b"Render\0".as_ptr(), b"SoftRadius\0".as_ptr(), 2, ini) as usize, SeqCst);
            let gs = k32(b"GetPrivateProfileStringA\0");
            if gs != 0 {
                let mut sl = [0u8; 120];
                let sn = (core::mem::transmute::<usize, FnGetPrivateProfileStringA>(gs))(b"Render\0".as_ptr(), b"SoftTextures\0".as_ptr(),
                    b"\0".as_ptr(), sl.as_mut_ptr(), 119, ini) as usize;
                set_soft(&sl[..sn.min(119)]);
                let mut nm = [0u8; 200];
                let n = (core::mem::transmute::<usize, FnGetPrivateProfileStringA>(gs))(b"Render\0".as_ptr(), b"TextureFolder\0".as_ptr(),
                    b"textures\0".as_ptr(), nm.as_mut_ptr(), 199, ini) as usize;
                let n = n.min(199);
                let abs = n > 2 && (nm[1] == b':' || nm[0] == b'\\');
                // bounded (bughunt-gfx #9): an over-long path is refused with a log line - replacement off - instead of a panic
                match texpath::join_folder(if abs { &[] } else { &dir[..d] }, &nm[..n], &mut folder) {
                    Some(k) => fl = k,
                    None => {
                        let len = if abs { n } else { d + n };
                        FOLDER_REFUSED.store(len.max(1), SeqCst); REPLACE_ON.store(0, SeqCst); fl = 0;
                        startlog::stage(b"texrep: [Render] TextureFolder path too long (max 259), texture replacement off; length", Some(len));
                    }
                }
            }
        }
    }
    let ge = k32(b"GetEnvironmentVariableA\0");
    if ge != 0 {
        let mut b = [0u8; 260];
        let n = (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_TEXREP\0".as_ptr(), b.as_mut_ptr(), 259) as usize;
        ENVN.store(n + 1000 * (ge != 0) as usize, SeqCst);
        if n > 0 && n < 259 {
            if let Some(k) = texpath::join_folder(&[], &b[..n], &mut folder) { want = true; REPLACE_ON.store(1, SeqCst); fl = k; }
        }
        let mut sb = [0u8; 120];
        let sn = (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_SOFT\0".as_ptr(), sb.as_mut_ptr(), 119) as usize;
        if sn > 0 && sn < 119 { set_soft(&sb[..sn]); }
        let mut fa = [0u8; 4];
        if (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_FILTERALL\0".as_ptr(), fa.as_mut_ptr(), 4) != 0 && fa[0] == b'1' { want = true; FILTER_ALL.store(1, SeqCst); }
        let mut tc = [0u8; 4];
        if (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_TEXCACHE\0".as_ptr(), tc.as_mut_ptr(), 4) != 0 && tc[0] == b'0' { CACHE_ON.store(0, SeqCst); }
        let mut c = [0u8; 4];
        if (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_TEXLOG\0".as_ptr(), c.as_mut_ptr(), 4) != 0 { LOGGING.store(1, SeqCst); }
    }
    let f = &mut *core::ptr::addr_of_mut!(FOLDER);
    for i in 0..fl { f[i] = folder[i]; }               // (join_folder added the trailing '\\'; fl <= 259)
    FLEN = fl;
    let lp = &mut *core::ptr::addr_of_mut!(LOGPATH);
    let tail = b"c47gfx_textures.log\0";
    if d + tail.len() <= lp.len() {                     // (a longer plugin folder: no log file, LOGPATH stays empty)
        for i in 0..d { lp[i] = dir[i]; }
        for (j, c) in tail.iter().enumerate() { lp[d + j] = *c; }
    }
    let r = FOLDER_REFUSED.load(SeqCst);
    if r != 0 { log(b"refused-folder-too-long", b"TextureFolder", r as i32, texpath::MAX_FOLDER as i32, 0); }
    if NSOFT > 0 { want = true; }
    WANT.store(want as usize, SeqCst);
}

/// "shadow,blob" -> lower-case patterns (up to 6, 19 characters each).
unsafe fn set_soft(s: &[u8]) {
    let list = &mut *core::ptr::addr_of_mut!(SOFT);
    let (mut e, mut k) = (0usize, 0usize);
    *list = [[0u8; 20]; 6]; NSOFT = 0;
    for &c in s {
        if c == b',' || c == b';' || c == b' ' { if k > 0 { e += 1; k = 0; if e >= 6 { break; } } continue; }
        if k < 19 { list[e][k] = c.to_ascii_lowercase(); k += 1; }
    }
    NSOFT = if k > 0 { e + 1 } else { e };
}

/// Watcher tick: lift the size cap and hook the upload slot in each new copy of RenderOpenGL.
pub(crate) unsafe fn tick() {
    if WANT.load(SeqCst) == 0 { return; }
    let b = module(b"renderopengl.dll");
    if b == 0 || PATCHED.load(SeqCst) == b { return; }
    let slot = rl(SLOT, RGL_PREF, b); let up = rl(UPLOAD, RGL_PREF, b);
    let early = TRIES.fetch_add(1, SeqCst) < 3000;         // the module may still be mapping when first seen: retry for a while
    if u32at(slot) != up && u32at(slot) != upload as usize { if !early { PATCHED.store(b, SeqCst); } return; }     // unknown build
    let mut cap = true;
    for (site, from, to) in [(CAP1, 0x100u32, 0x1000u32), (CAP2, 0x200, 0x2000), (CAP3, 0x100, 0x1000)] {
        if REPLACE_ON.load(SeqCst) == 0 { break; }                 // soft textures only: the cap stays
        let s = rl(site, RGL_PREF, b);
        cap &= patch(s, &from.to_le_bytes(), &to.to_le_bytes());
    }
    if !cap { if !early { PATCHED.store(b, SeqCst); } return; }
    ORIG = hook_slot(slot, up, upload as usize);
    if ORIG != 0 {
        if REPLACE_ON.load(SeqCst) != 0 || FILTER_ALL.load(SeqCst) != 0 {
            let (ws, wf, bs) = (rl(WSLOT, RGL_PREF, b), rl(WFN, RGL_PREF, b), rl(BIND_IAT, RGL_PREF, b));
            let cur = u32at(bs);
            if cur > 0x10000 && BIND_ORIG == 0 { BIND_ORIG = hook_slot(bs, cur, bind_hook as usize); }
            if BIND_ORIG != 0 { WORLD_ORIG = hook_slot(ws, wf, world as usize); }
        }
        PATCHED.store(b, SeqCst);
    }
}

/// Test export: i 0 = hooked (1), 1 = names seen, 2 = replaced, 3 = unusable files, 4 = folder length.
#[no_mangle]
pub extern "system" fn c47gfx_texrep(i: usize) -> usize {
    match i { 0 => (PATCHED.load(SeqCst) != 0 && unsafe { ORIG != 0 }) as usize, 1 => SEEN.load(SeqCst), 2 => DONE.load(SeqCst),
              3 => BAD.load(SeqCst), 4 => unsafe { FLEN }, 5 => SOFTENED.load(SeqCst),
              6 => FILTERED.load(SeqCst), 7 => ANISO_MAX.load(SeqCst), 8 => WANT.load(SeqCst), 9 => PATCHED.load(SeqCst), 10 => unsafe { ORIG },
              11 => REPLACE_ON.load(SeqCst), 12 => ENVN.load(SeqCst), 13 => WSEEN.load(SeqCst), 14 => unsafe { WORLD_ORIG }, 15 => FILTER_ALL.load(SeqCst),
              // load-speed timers (QPC ticks; 22 = ticks per second): 16 file, 17 decode, 18 engine upload (replaced), 19 our GL work,
              // 20 engine world upload, 21 PNG bytes read, 23 lookups that missed; cache: 24 hits, 25 written, 26 its read + write time, 27 on
              16 => T_FILE.load(SeqCst), 17 => T_DEC.load(SeqCst), 18 => T_ORIG.load(SeqCst), 19 => T_GL.load(SeqCst),
              20 => T_WORIG.load(SeqCst), 21 => B_READ.load(SeqCst), 22 => unsafe { qpf() }, 23 => N_MISS.load(SeqCst),
              24 => C_HIT.load(SeqCst), 25 => C_WRITE.load(SeqCst), 26 => T_CACHE.load(SeqCst), 27 => CACHE_ON.load(SeqCst), 28 => NO_GHOST.load(SeqCst),
              29 => FOLDER_REFUSED.load(SeqCst), _ => 0 }
}
