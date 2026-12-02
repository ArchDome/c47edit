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

const RGL_PREF: usize = 0x0fb7_0000;
const SLOT: usize = 0x0fb9_f5dc;                     // vtable slot holding the upload function
const UPLOAD: usize = 0x0fb8_3700;
const CAP1: usize = 0x0fb8_3725;                     // cmp esi, 0x100  (imm32)
const CAP2: usize = 0x0fb8_373c;                     // cmp edi, 0x200
const CAP3: usize = 0x0fb8_3748;                     // cmp edi, 0x100
const MAX_PX: usize = 2048 * 1024;
const FILE_CAP: usize = 8 << 20;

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
static mut FOLDER: [u8; 300] = [0; 300];
static mut FLEN: usize = 0;
static mut LOGPATH: [u8; 300] = [0; 300];
static mut LOGH: isize = -1;
static mut SCRATCH: usize = 0;                       // file | raw | out
static mut LAST: [u8; 64] = [0; 64];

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

unsafe fn try_file(base: &[u8], suffix: &[u8], file: *mut u8) -> Option<usize> {
    let (cf, rf, ch, gs) = (k32(b"CreateFileA\0"), k32(b"ReadFile\0"), k32(b"CloseHandle\0"), k32(b"GetFileSize\0"));
    if cf == 0 || rf == 0 || ch == 0 || gs == 0 { return None; }
    let mut path = [0u8; 400]; let mut n = 0usize;
    let f = &*core::ptr::addr_of!(FOLDER);
    for i in 0..FLEN { path[n] = f[i]; n += 1; }
    for &c in base { path[n] = c; n += 1; }
    for &c in suffix { if c == 0 { break; } path[n] = c; n += 1; }
    path[n] = 0;
    let h = (core::mem::transmute::<usize, FnCreateFileA>(cf))(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);
    if h == -1 { return None; }
    let size = (core::mem::transmute::<usize, FnGetFileSize>(gs))(h, core::ptr::null_mut()) as usize;
    let mut got = 0u32;
    let ok = size > 0 && size <= FILE_CAP && (core::mem::transmute::<usize, FnReadFile>(rf))(h, file, size as u32, &mut got, 0) != 0 && got as usize == size;
    (core::mem::transmute::<usize, FnCloseHandle>(ch))(h);
    if ok { Some(size) } else { BAD.fetch_add(1, SeqCst); None }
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
        let sz = if REPLACE_ON.load(SeqCst) == 0 { None }
                 else { match try_file(lowname, b".png\0", file) { Some(s) => Some(s), None => try_file(lowname, b"_upscayl_4x_ultramix_balanced.png\0", file) } };
        if let Some(sz) = sz {
            res = png::decode(file, sz, raw, 9 * (1 << 20), out, MAX_PX);
            if res.is_none() { BAD.fetch_add(1, SeqCst); }
        }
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
                let r = orig(this, rec, nf, nw as i32, if alpha { nh as i32 * 2 } else { nh as i32 }, p5, out as usize, 0, name, p9, mips, p11);
                LOCK.store(0, SeqCst);
                filter_fix(mips);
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
    orig(this, rec, flags, w, h, p5, pix, pal, name, p9, mips, p11)
}

unsafe fn plugin_dir(ini: *const u8, out: &mut [u8; 300]) -> usize {
    let mut i = 0usize; while i < 299 && *ini.add(i) != 0 { out[i] = *ini.add(i); i += 1; }
    while i > 0 && out[i - 1] != b'\\' && out[i - 1] != b'/' { i -= 1; }
    i
}

pub(crate) unsafe fn setup(ini: *const u8) {
    let mut want = false; let mut dir = [0u8; 300];
    let d = plugin_dir(ini, &mut dir);
    let mut folder = [0u8; 300]; let mut fl = 0usize;
    if let Some(gp) = GPPI {
        if *ini != 0 {
            if gp(b"Render\0".as_ptr(), b"TextureReplace\0".as_ptr(), 0, ini) != 0 { want = true; REPLACE_ON.store(1, SeqCst); }
            if gp(b"Render\0".as_ptr(), b"TextureLog\0".as_ptr(), 0, ini) != 0 { LOGGING.store(1, SeqCst); }
            FILTER.store((gp(b"Render\0".as_ptr(), b"TextureFilter\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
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
                let abs = n > 2 && (nm[1] == b':' || nm[0] == b'\\');
                if !abs { for i in 0..d { folder[fl] = dir[i]; fl += 1; } }
                for i in 0..n { folder[fl] = nm[i]; fl += 1; }
            }
        }
    }
    let ge = k32(b"GetEnvironmentVariableA\0");
    if ge != 0 {
        let mut b = [0u8; 260];
        let n = (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_TEXREP\0".as_ptr(), b.as_mut_ptr(), 259) as usize;
        if n > 0 && n < 259 { want = true; REPLACE_ON.store(1, SeqCst); fl = 0; for i in 0..n { folder[fl] = b[i]; fl += 1; } }
        let mut sb = [0u8; 120];
        let sn = (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_SOFT\0".as_ptr(), sb.as_mut_ptr(), 119) as usize;
        if sn > 0 && sn < 119 { set_soft(&sb[..sn]); }
        let mut c = [0u8; 4];
        if (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_TEXLOG\0".as_ptr(), c.as_mut_ptr(), 4) != 0 { LOGGING.store(1, SeqCst); }
    }
    if fl > 0 && folder[fl - 1] != b'\\' && folder[fl - 1] != b'/' { folder[fl] = b'\\'; fl += 1; }
    let f = &mut *core::ptr::addr_of_mut!(FOLDER);
    for i in 0..fl { f[i] = folder[i]; }
    FLEN = fl;
    let lp = &mut *core::ptr::addr_of_mut!(LOGPATH);
    for i in 0..d { lp[i] = dir[i]; }
    for (j, c) in b"c47gfx_textures.log\0".iter().enumerate() { lp[d + j] = *c; }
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
    if u32at(slot) != up && u32at(slot) != upload as usize { PATCHED.store(b, SeqCst); return; }     // unknown build
    let mut cap = true;
    for (site, from, to) in [(CAP1, 0x100u32, 0x1000u32), (CAP2, 0x200, 0x2000), (CAP3, 0x100, 0x1000)] {
        if REPLACE_ON.load(SeqCst) == 0 { break; }                 // soft textures only: the cap stays
        let s = rl(site, RGL_PREF, b);
        cap &= patch(s, &from.to_le_bytes(), &to.to_le_bytes());
    }
    if !cap { PATCHED.store(b, SeqCst); return; }
    ORIG = hook_slot(slot, up, upload as usize);
    if ORIG != 0 { PATCHED.store(b, SeqCst); }
}

/// Test export: i 0 = hooked (1), 1 = names seen, 2 = replaced, 3 = unusable files, 4 = folder length.
#[no_mangle]
pub extern "system" fn c47gfx_texrep(i: usize) -> usize {
    match i { 0 => (PATCHED.load(SeqCst) != 0 && unsafe { ORIG != 0 }) as usize, 1 => SEEN.load(SeqCst), 2 => DONE.load(SeqCst),
              3 => BAD.load(SeqCst), 4 => unsafe { FLEN }, 5 => SOFTENED.load(SeqCst),
              6 => FILTERED.load(SeqCst), 7 => ANISO_MAX.load(SeqCst), _ => 0 }
}
