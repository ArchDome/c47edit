//! c47menu: the load screen's spinning object (owner, playtest 022: "a hi-res in-game object rotating about its centre,
//! bottom right, a random one each time"). Pre-rendered turntables (tools/blender_turntable.py -> tools/turntable_pack.py):
//! every <game>\<LoadSpinDir>\*.c47tt (default LoadScreen); each load (ls_show) picks one at random, reads it once into
//! memory, and the curtain (loadscreen.rs ls_draw) shows the frame for the time - one turn per LoadSpinMs - as a texture,
//! LoadSpinSize percent of the window height, in the bottom-right corner. Without a file: the polygon pistol as before.
//! ini [Menu]: LoadSpin=1 (0 = the polygon pistol), LoadSpinDir=LoadScreen, LoadSpinMs=4000, LoadSpinSize=22.
//! File format: tools/turntable_pack.py (RGBA runs, rows top to bottom, power-of-two sides).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

type FnFindFirstA = unsafe extern "system" fn(*const u8, *mut u8) -> isize;
type FnFindNextA = unsafe extern "system" fn(isize, *mut u8) -> i32;
type FnFindClose = unsafe extern "system" fn(isize) -> i32;
type FnGenTex = unsafe extern "system" fn(i32, *mut u32);
type FnBindTex = unsafe extern "system" fn(u32, u32);
type FnTexImage = unsafe extern "system" fn(u32, i32, i32, i32, i32, i32, u32, u32, *const u8);
type FnTexParam = unsafe extern "system" fn(u32, u32, i32);
type FnTexCoord = unsafe extern "system" fn(f32, f32);
type FnVertex = unsafe extern "system" fn(f32, f32);
type FnBlend = unsafe extern "system" fn(u32, u32);

pub(crate) static TT_ON: AtomicUsize = AtomicUsize::new(1);
pub(crate) const SHIFT: f32 = 0.05;                     // the spinning object's extra distance from the right edge (x window height)
pub(crate) static TT_MS: AtomicUsize = AtomicUsize::new(4000);
pub(crate) static TT_SIZE: AtomicUsize = AtomicUsize::new(22);
static TT_STAT: AtomicUsize = AtomicUsize::new(0);      // tests: frames | last frame drawn << 8 | draws << 16
static TT_FILES: AtomicUsize = AtomicUsize::new(0);     // tests: files found | loads << 8 | read errors << 16
static mut TT_DIR: [u8; 128] = [0; 128];
static mut TT_PATH: [u8; 400] = [0; 400];               // the file loaded now
static mut TT_MEM: *mut u8 = core::ptr::null_mut();     // the file (VirtualAlloc, kept: a new pick of another file frees nothing, reuses if big enough)
static mut TT_CAP: usize = 0;
static mut TT_W: usize = 0;
static mut TT_H: usize = 0;
static mut TT_N: usize = 0;
static mut TT_OFF: [u32; 256] = [0; 256];               // frame data offsets in TT_MEM
static mut TT_PIX: *mut u8 = core::ptr::null_mut();     // one decoded frame
static mut TT_PIX_CAP: usize = 0;
static mut TT_TEX: u32 = 0;
static mut TT_TEX_FRAME: usize = usize::MAX;
static mut TT_GL: [usize; 7] = [0; 7];                   // glGenTextures glBindTexture glTexImage2D glTexParameteri glTexCoord2f glVertex2f glBlendFunc

/// Worker, at start: the ini.
pub(crate) unsafe fn tn_init(on: bool, dir: &[u8], ms: u32, size: u32) {
    TT_ON.store(on as usize, SeqCst);
    TT_MS.store(ms.clamp(500, 60000) as usize, SeqCst);
    TT_SIZE.store(size.clamp(5, 60) as usize, SeqCst);
    let d = if dir.is_empty() { &b"LoadScreen"[..] } else { dir };
    let n = d.len().min(120);
    (&mut *core::ptr::addr_of_mut!(TT_DIR))[..n].copy_from_slice(&d[..n]);
}

/// "<game folder>\<dir>\" (or the dir itself if absolute) into out; its length.
unsafe fn folder(out: &mut [u8; 400]) -> usize {
    let dir = &*core::ptr::addr_of!(TT_DIR);
    let dn = dir.iter().position(|&c| c == 0).unwrap_or(0);
    let mut n = 0;
    if !(dn > 2 && (dir[1] == b':' || dir[0] == b'\\')) {
        let g = export(module(b"kernel32.dll"), b"GetModuleFileNameA");
        if g == 0 { return 0; }
        let g: unsafe extern "system" fn(usize, *mut u8, u32) -> u32 = core::mem::transmute(g);
        let m = g(0, out.as_mut_ptr(), 260) as usize;
        if m == 0 || m >= 260 { return 0; }
        n = m; while n > 0 && out[n - 1] != b'\\' && out[n - 1] != b'/' { n -= 1; }
    }
    if n + dn + 2 >= out.len() { return 0; }
    out[n..n + dn].copy_from_slice(&dir[..dn]); n += dn;
    if out[n - 1] != b'\\' { out[n] = b'\\'; n += 1; }
    out[n] = 0;
    n
}

/// The curtain goes up: pick one *.c47tt at random and have it in memory (the last one stays if it is the pick).
pub(crate) unsafe fn tt_pick() {
    if TT_ON.load(SeqCst) == 0 { return; }
    let k = module(b"kernel32.dll");
    let (ff, fnx, fc) = (export(k, b"FindFirstFileA"), export(k, b"FindNextFileA"), export(k, b"FindClose"));
    if ff == 0 || fnx == 0 || fc == 0 { return; }
    let (ff, fnx, fc): (FnFindFirstA, FnFindNextA, FnFindClose) = (core::mem::transmute(ff), core::mem::transmute(fnx), core::mem::transmute(fc));
    let mut base = [0u8; 400];
    let bn = folder(&mut base);
    if bn == 0 { return; }
    let mut pat = base; for (i, &c) in b"*.c47tt\0".iter().enumerate() { pat[bn + i] = c; }
    // count, then take the (tick % count)-th
    let mut fd = [0u8; 320];
    let mut count = 0usize;
    let h = ff(pat.as_ptr(), fd.as_mut_ptr());
    if h == -1 || h == 0 { TT_FILES.store(0, SeqCst); TT_N = 0; return; }
    loop { if fd[0] & 0x10 == 0 { count += 1; } if fnx(h, fd.as_mut_ptr()) == 0 { break; } }
    fc(h);
    TT_FILES.store(count | TT_FILES.load(SeqCst) & !0xff, SeqCst);
    if count == 0 { TT_N = 0; return; }
    let want = match TICKS { Some(t) => t() as usize, None => 0 } / 7 % count;
    let h = ff(pat.as_ptr(), fd.as_mut_ptr());
    if h == -1 || h == 0 { return; }
    let mut i = 0usize;
    let mut path = base;
    loop {
        if fd[0] & 0x10 == 0 {
            if i == want {
                let mut j = 44; let mut n = bn;
                while j < 300 && fd[j] != 0 && n < 398 { path[n] = fd[j]; n += 1; j += 1; }
                path[n] = 0;
                break;
            }
            i += 1;
        }
        if fnx(h, fd.as_mut_ptr()) == 0 { break; }
    }
    fc(h);
    if TT_N != 0 && path == *core::ptr::addr_of!(TT_PATH) { return; }      // already in memory
    if !tt_read(&path) { TT_N = 0; TT_FILES.fetch_add(1 << 16, SeqCst); return; }
    *core::ptr::addr_of_mut!(TT_PATH) = path;
    TT_FILES.fetch_add(1 << 8, SeqCst);
}

unsafe fn tt_read(path: &[u8; 400]) -> bool {
    let k = module(b"kernel32.dll");
    let (cf, rf, gs, ch, va) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"GetFileSize"), export(k, b"CloseHandle"), export(k, b"VirtualAlloc"));
    if cf == 0 || rf == 0 || gs == 0 || ch == 0 || va == 0 { return false; }
    let cf: FnCreateFileA2 = core::mem::transmute(cf); let rf: FnReadFile2 = core::mem::transmute(rf);
    let gs: FnGetFileSize = core::mem::transmute(gs); let ch: FnClose = core::mem::transmute(ch); let va: FnVirtualAlloc = core::mem::transmute(va);
    let h = cf(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);          // GENERIC_READ, share read, OPEN_EXISTING
    if h == -1 { return false; }
    let size = gs(h, core::ptr::null_mut()) as usize;
    if size < 16 || size > 64 << 20 { ch(h); return false; }
    if TT_CAP < size {
        let p = va(core::ptr::null_mut(), size, 0x3000, 0x04);
        if p.is_null() { ch(h); return false; }
        TT_MEM = p; TT_CAP = size;
    }
    TT_N = 0;
    let mut got = 0u32;
    let ok = rf(h, TT_MEM, size as u32, &mut got, 0) != 0 && got as usize == size;
    ch(h);
    if !ok { return false; }
    let m = core::slice::from_raw_parts(TT_MEM, size);
    if &m[..4] != b"C47T" { return false; }
    let rd16 = |o: usize| u16::from_le_bytes([m[o], m[o + 1]]) as usize;
    let (w, hh, n) = (rd16(4), rd16(6), rd16(8));
    if w == 0 || hh == 0 || w & (w - 1) != 0 || hh & (hh - 1) != 0 || w > 1024 || hh > 1024 || n == 0 || n > 256 { return false; }
    let mut o = 12usize;
    for i in 0..n {
        if o + 4 > size { return false; }
        let len = u32::from_le_bytes([m[o], m[o + 1], m[o + 2], m[o + 3]]) as usize;
        TT_OFF[i] = (o + 4) as u32; o += 4 + len;
        if o > size { return false; }
    }
    let need = w * hh * 4;
    if TT_PIX_CAP < need {
        let p = va(core::ptr::null_mut(), need, 0x3000, 0x04);
        if p.is_null() { return false; }
        TT_PIX = p; TT_PIX_CAP = need;
    }
    TT_W = w; TT_H = hh; TT_N = n; TT_TEX_FRAME = usize::MAX;
    TT_STAT.store(n, SeqCst);
    true
}

/// Frame i into TT_PIX (RGBA, rows top to bottom).
unsafe fn decode(i: usize) {
    let total = TT_W * TT_H;
    let px = core::slice::from_raw_parts_mut(TT_PIX, total * 4);
    let end = if i + 1 < TT_N { TT_OFF[i + 1] as usize - 4 } else { TT_CAP.min(usize::MAX) };
    let m = TT_MEM;
    let mut p = TT_OFF[i] as usize; let mut q = 0usize;
    while q < total && p + 2 <= end {
        let k = (*m.add(p) as usize) | (*m.add(p + 1) as usize) << 8; p += 2;
        if k & 0x8000 != 0 {
            let n = (k & 0x7fff).min(total - q);
            for b in &mut px[q * 4..(q + n) * 4] { *b = 0; }
            q += n;
        } else {
            let n = k.min(total - q);
            core::ptr::copy_nonoverlapping(m.add(p), px.as_mut_ptr().add(q * 4), n * 4);
            p += 4 * k; q += n;
        }
    }
    for b in &mut px[q * 4..] { *b = 0; }
}

/// From the curtain (ls_draw), inside its y-up pixel ortho: the turntable at the bottom right. False = nothing to show
/// (the caller draws the polygon pistol).
pub(crate) unsafe fn tt_draw(g: &Gl, cw: f32, ch: f32, t_ms: u32) -> bool {
    if TT_ON.load(SeqCst) == 0 || TT_N == 0 { return false; }
    if TT_GL[0] == 0 {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return false; }
        let n: [&[u8]; 7] = [b"glGenTextures", b"glBindTexture", b"glTexImage2D", b"glTexParameteri", b"glTexCoord2f", b"glVertex2f", b"glBlendFunc"];
        let mut f = [0usize; 7];
        for i in 0..7 { f[i] = export(gl, n[i]); if f[i] == 0 { return false; } }
        TT_GL = f;
    }
    let gen: FnGenTex = core::mem::transmute(TT_GL[0]); let bind: FnBindTex = core::mem::transmute(TT_GL[1]);
    let img: FnTexImage = core::mem::transmute(TT_GL[2]); let par: FnTexParam = core::mem::transmute(TT_GL[3]);
    let tc: FnTexCoord = core::mem::transmute(TT_GL[4]); let v: FnVertex = core::mem::transmute(TT_GL[5]);
    let blend: FnBlend = core::mem::transmute(TT_GL[6]);
    let ms = TT_MS.load(SeqCst) as u32;
    let fr = ((t_ms % ms) as usize * TT_N / ms as usize).min(TT_N - 1);
    if TT_TEX == 0 { gen(1, core::ptr::addr_of_mut!(TT_TEX)); TT_TEX_FRAME = usize::MAX; }
    bind(0x0de1, TT_TEX);                                            // GL_TEXTURE_2D (the caller's push_attrib restores the binding)
    if TT_TEX_FRAME != fr {
        decode(fr);
        par(0x0de1, 0x2801, 0x2601); par(0x0de1, 0x2800, 0x2601);    // MIN / MAG filter = LINEAR
        par(0x0de1, 0x2802, 0x812f); par(0x0de1, 0x2803, 0x812f);    // wrap S / T = CLAMP_TO_EDGE
        (g.pixel_store)(0x0cf5, 1);                                  // GL_UNPACK_ALIGNMENT
        img(0x0de1, 0, 0x1908, TT_W as i32, TT_H as i32, 0, 0x1908, 0x1401, TT_PIX);   // RGBA, UNSIGNED_BYTE
        TT_TEX_FRAME = fr;
    }
    let en: FnGl1 = core::mem::transmute(export(module(b"opengl32.dll"), b"glEnable"));
    en(0x0de1); en(0x0be2);                                          // GL_TEXTURE_2D, GL_BLEND
    blend(0x0302, 0x0303);                                           // SRC_ALPHA, ONE_MINUS_SRC_ALPHA
    (g.color)(1.0, 1.0, 1.0, 1.0);
    let q = ch * TT_SIZE.load(SeqCst) as f32 / 100.0;
    let m = ch * 0.03;
    // playtest 030: "move it a bit to the left" - SHIFT of the window height further in from the right edge
    let (x0, y0) = (cw - m - q - ch * SHIFT, m);                     // y up: the image's top row at y0 + q
    let begin: FnGl1 = core::mem::transmute(export(module(b"opengl32.dll"), b"glBegin"));
    let end: FnGl0 = core::mem::transmute(export(module(b"opengl32.dll"), b"glEnd"));
    begin(7);
    tc(0.0, 1.0); v(x0, y0); tc(1.0, 1.0); v(x0 + q, y0); tc(1.0, 0.0); v(x0 + q, y0 + q); tc(0.0, 0.0); v(x0, y0 + q);
    end();
    (g.disable)(0x0de1); (g.disable)(0x0be2);
    TT_STAT.store(TT_N | fr << 8 | ((TT_STAT.load(SeqCst) >> 16).wrapping_add(1) & 0xffff) << 16, SeqCst);
    true
}

/// Tests: frames in the file | frame drawn last << 8 | draws << 16 (16 bits).
#[no_mangle] pub extern "system" fn c47menu_ls_tt() -> usize { TT_STAT.load(SeqCst) }
/// Tests: *.c47tt files found | files read << 8 | read errors << 16.
#[no_mangle] pub extern "system" fn c47menu_ls_tt_files() -> usize { TT_FILES.load(SeqCst) }
