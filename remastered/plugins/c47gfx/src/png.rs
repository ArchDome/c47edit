//! A small PNG decoder for the texture replacement hook (texrep.rs): 8-bit, non-interlaced PNGs of colour type 0
//! (grey), 2 (RGB), 3 (palette), 4 (grey + alpha) and 6 (RGBA), which is what upscalers and image editors write.
//! No allocator: the caller gives three buffers (the file, scratch for the inflated rows, the output pixels).
//! `decode` returns (width, height, has_alpha) with the pixels written as u32 words 0xAARRGGBB into `out`
//! (a = the PNG's alpha, 255 when it has none).
//! The inflate (load-speed lane, 2026-12-08): canonical Huffman with a 10-bit lookup table (codes up to 10 bits - nearly
//! all of them - decode in one step; longer ones fall back to the bit-by-bit "puff" walk) and a 64-bit bit buffer.
//! The old bit-by-bit decode took 7-9 s of a 10 s C1_4 load with hd_textures (150 MB of PNGs; tools/re/load_timing.py).

struct Bits { src: *const u8, len: usize, pos: usize, buf: u64, cnt: u32, err: bool }
impl Bits {
    /// Top the buffer up to > 56 bits; past the end of the input zero bytes go in (pos keeps counting), and `need`
    /// flags an error only when such padding is actually consumed.
    #[inline(always)]
    unsafe fn refill(&mut self) {
        while self.cnt <= 56 {
            let v = if self.pos < self.len { *self.src.add(self.pos) } else { 0 };
            self.pos += 1;
            self.buf |= (v as u64) << self.cnt; self.cnt += 8;
        }
    }
    #[inline(always)]
    unsafe fn need(&mut self, n: u32) -> u32 {
        if self.cnt < n { self.refill(); }
        let v = (self.buf & ((1u64 << n) - 1)) as u32;
        self.buf >>= n; self.cnt -= n;
        if self.pos > self.len && (self.pos - self.len) * 8 > self.cnt as usize { self.err = true; }
        v
    }
    /// Stored block: drop to the byte boundary and give back the bytes read ahead, so `pos` is the next input byte.
    fn align(&mut self) {
        let drop = self.cnt % 8; self.buf >>= drop; self.cnt -= drop;
        self.pos -= (self.cnt / 8) as usize; self.buf = 0; self.cnt = 0;
    }
}

const FAST: u32 = 10;
struct Huff { fast: [u16; 1 << FAST], count: [u16; 16], sym: [u16; 288] }
impl Huff {
    fn build(lengths: &[u8]) -> Huff {
        let mut h = Huff { fast: [0; 1 << FAST], count: [0; 16], sym: [0; 288] };
        for &l in lengths { h.count[l as usize] += 1; }
        h.count[0] = 0;
        let mut offs = [0u16; 16];
        for i in 1..15 { offs[i + 1] = offs[i] + h.count[i]; }
        for (s, &l) in lengths.iter().enumerate() { if l != 0 { h.sym[offs[l as usize] as usize] = s as u16; offs[l as usize] += 1; } }
        // lookup table: deflate sends a code's most significant bit first, the bit buffer is LSB first -> index by the
        // reversed code, every entry whose low `len` bits match. Entry = len << 12 | symbol (0 = longer / unused code).
        let mut next = [0u32; 16]; let mut code = 0u32;
        for l in 1..16 { code = (code + h.count[l - 1] as u32) << 1; next[l] = code; }
        for (s, &l) in lengths.iter().enumerate() {
            let l = l as u32;
            if l == 0 { continue; }
            let c = next[l as usize]; next[l as usize] += 1;
            if l > FAST { continue; }
            let mut r = 0u32; for i in 0..l { r |= ((c >> i) & 1) << (l - 1 - i); }
            let mut k = r as usize;
            while k < (1 << FAST) { h.fast[k] = (l << 12) as u16 | s as u16; k += 1 << l; }
        }
        h
    }
    #[inline(always)]
    unsafe fn decode(&self, b: &mut Bits) -> i32 {
        if b.cnt < 15 { b.refill(); }
        let e = self.fast[(b.buf & ((1 << FAST) - 1)) as usize];
        if e != 0 { b.need((e >> 12) as u32); return (e & 0xfff) as i32; }
        self.slow(b)
    }
    unsafe fn slow(&self, b: &mut Bits) -> i32 {
        let (mut code, mut first, mut index) = (0i32, 0i32, 0i32);
        for len in 1..16 {
            code |= b.need(1) as i32;
            let count = self.count[len] as i32;
            if code - count < first { return self.sym[(index + (code - first)) as usize] as i32; }
            index += count; first += count; first <<= 1; code <<= 1;
        }
        -1
    }
}

const LBASE: [u16; 29] = [3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258];
const LEXT: [u8; 29] = [0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0];
const DBASE: [u16; 30] = [1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073, 4097, 6145,
    8193, 12289, 16385, 24577];
const DEXT: [u8; 30] = [0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13];

unsafe fn codes(b: &mut Bits, out: *mut u8, cap: usize, o: &mut usize, lit: &Huff, dist: &Huff) -> bool {
    loop {
        let s = lit.decode(b);
        if s < 0 || b.err { return false; }
        if s < 256 { if *o >= cap { return false; } *out.add(*o) = s as u8; *o += 1; }
        else if s == 256 { return true; }
        else {
            let s = (s - 257) as usize;
            if s >= 29 { return false; }
            let len = LBASE[s] as usize + b.need(LEXT[s] as u32) as usize;
            let ds = dist.decode(b);
            if ds < 0 || ds >= 30 { return false; }
            let d = DBASE[ds as usize] as usize + b.need(DEXT[ds as usize] as u32) as usize;
            if d > *o || *o + len > cap { return false; }
            for _ in 0..len { *out.add(*o) = *out.add(*o - d); *o += 1; }
        }
    }
}

/// zlib stream (2-byte header, deflate blocks) -> out; returns the output length.
unsafe fn inflate(src: *const u8, len: usize, out: *mut u8, cap: usize) -> Option<usize> {
    if len < 6 { return None; }
    let mut b = Bits { src, len, pos: 2, buf: 0, cnt: 0, err: false };
    let mut o = 0usize;
    loop {
        let last = b.need(1);
        match b.need(2) {
            0 => {
                b.align();
                if b.pos + 4 > len { return None; }
                let n = *src.add(b.pos) as usize | (*src.add(b.pos + 1) as usize) << 8; b.pos += 4;
                if b.pos + n > len || o + n > cap { return None; }
                for i in 0..n { *out.add(o + i) = *src.add(b.pos + i); }
                o += n; b.pos += n;
            }
            1 => {
                let mut l = [0u8; 288];
                for i in 0..144 { l[i] = 8; } for i in 144..256 { l[i] = 9; } for i in 256..280 { l[i] = 7; } for i in 280..288 { l[i] = 8; }
                let lit = Huff::build(&l); let dist = Huff::build(&[5u8; 30]);
                if !codes(&mut b, out, cap, &mut o, &lit, &dist) { return None; }
            }
            2 => {
                let nlen = b.need(5) as usize + 257; let ndist = b.need(5) as usize + 1; let ncode = b.need(4) as usize + 4;
                if nlen > 286 || ndist > 30 { return None; }
                const ORDER: [usize; 19] = [16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15];
                let mut cl = [0u8; 19];
                for i in 0..ncode { cl[ORDER[i]] = b.need(3) as u8; }
                let ch = Huff::build(&cl);
                let mut ls = [0u8; 320];
                let mut i = 0usize;
                while i < nlen + ndist {
                    let s = ch.decode(&mut b);
                    if s < 0 || b.err { return None; }
                    if s < 16 { ls[i] = s as u8; i += 1; }
                    else {
                        let (v, rep) = match s {
                            16 => { if i == 0 { return None; } (ls[i - 1], 3 + b.need(2) as usize) }
                            17 => (0, 3 + b.need(3) as usize),
                            _ => (0, 11 + b.need(7) as usize),
                        };
                        if i + rep > nlen + ndist { return None; }
                        for _ in 0..rep { ls[i] = v; i += 1; }
                    }
                }
                let lit = Huff::build(&ls[..nlen]); let dist = Huff::build(&ls[nlen..nlen + ndist]);
                if !codes(&mut b, out, cap, &mut o, &lit, &dist) { return None; }
            }
            _ => return None,
        }
        if b.err { return None; }
        if last == 1 { return Some(o); }
    }
}

fn be32(p: *const u8) -> u32 { unsafe { (*p as u32) << 24 | (*p.add(1) as u32) << 16 | (*p.add(2) as u32) << 8 | *p.add(3) as u32 } }

/// file: the PNG bytes (the buffer is reused: IDAT data is moved to its front), raw: scratch for the inflated rows,
/// out: width * height u32 words. max_px: largest accepted width * height. Returns (w, h, has_alpha).
pub unsafe fn decode(file: *mut u8, flen: usize, raw: *mut u8, raw_cap: usize, out: *mut u32, max_px: usize) -> Option<(usize, usize, bool)> {
    if flen < 45 || be32(file) != 0x8950_4E47 || be32(file.add(4)) != 0x0D0A_1A0A { return None; }
    let (mut w, mut h, mut ct) = (0usize, 0usize, 0u8);
    let mut pal = [0u8; 768]; let mut trns = [255u8; 256];
    let mut npal = 0usize;
    let mut z = 0usize;                                   // bytes of IDAT data compacted at the front of the file buffer
    let mut p = 8usize;
    while p + 12 <= flen {
        let n = be32(file.add(p)) as usize; let ty = be32(file.add(p + 4));
        let d = p + 8;
        if n > flen - d - 4 { return None; }              // (not d + n + 4 > flen: a broken length near 4 GB wraps to a small sum)
        match ty {
            0x4948_4452 => {                              // IHDR
                if n < 13 { return None; }
                w = be32(file.add(d)) as usize; h = be32(file.add(d + 4)) as usize;
                if w > 0x4000 || h > 0x4000 { return None; }   // the products below stay inside 32 bits
                let (depth, c, interlace) = (*file.add(d + 8), *file.add(d + 9), *file.add(d + 12));
                if depth != 8 || interlace != 0 || !(c == 0 || c == 2 || c == 3 || c == 4 || c == 6) { return None; }
                ct = c;
            }
            0x504C_5445 => { npal = (n / 3).min(256); for i in 0..npal * 3 { pal[i] = *file.add(d + i); } }   // PLTE
            0x7452_4E53 => { if ct == 3 { for i in 0..n.min(256) { trns[i] = *file.add(d + i); } } }          // tRNS
            0x4944_4154 => { for i in 0..n { *file.add(z + i) = *file.add(d + i); } z += n; }                // IDAT (compacted)
            0x4945_4E44 => break,
            _ => {}
        }
        p = d + n + 4;
    }
    if w == 0 || h == 0 || w * h > max_px || z == 0 { return None; }
    let bp = match ct { 0 => 1, 2 => 3, 3 => 1, 4 => 2, _ => 4 };
    let stride = w * bp;
    if (stride + 1) * h > raw_cap { return None; }
    let got = inflate(file, z, raw, raw_cap)?;
    if got < (stride + 1) * h { return None; }
    // unfilter in place: one loop per filter type (a = left, b = up, c = up-left; the first row's "up" is zeros)
    for y in 0..h {
        let row = raw.add(y * (stride + 1)); let f = *row; let cur = core::slice::from_raw_parts_mut(row.add(1), stride);
        let prev: &[u8] = if y > 0 { core::slice::from_raw_parts(raw.add((y - 1) * (stride + 1) + 1), stride) } else { &[] };
        let up = |x: usize| -> u8 { if prev.is_empty() { 0 } else { prev[x] } };
        match f {
            0 => {}
            1 => for x in bp..stride { cur[x] = cur[x].wrapping_add(cur[x - bp]); },
            2 => if !prev.is_empty() { for x in 0..stride { cur[x] = cur[x].wrapping_add(prev[x]); } },
            3 => for x in 0..stride {
                let a = if x >= bp { cur[x - bp] as u32 } else { 0 };
                cur[x] = cur[x].wrapping_add(((a + up(x) as u32) / 2) as u8);
            },
            4 => for x in 0..stride {
                let a = if x >= bp { cur[x - bp] as i32 } else { 0 };
                let b = up(x) as i32;
                let c = if x >= bp { up(x - bp) as i32 } else { 0 };
                let pp = a + b - c; let (pa, pb, pc) = ((pp - a).abs(), (pp - b).abs(), (pp - c).abs());
                let p = if pa <= pb && pa <= pc { a } else if pb <= pc { b } else { c };
                cur[x] = cur[x].wrapping_add(p as u8);
            },
            _ => return None,
        }
    }
    let mut alpha = false;
    for y in 0..h {
        let cur = raw.add(y * (stride + 1) + 1);
        for x in 0..w {
            let q = cur.add(x * bp);
            let (r, g, b, a) = match ct {
                0 => (*q, *q, *q, 255),
                2 => (*q, *q.add(1), *q.add(2), 255),
                3 => { let i = *q as usize; if i >= npal { (0, 0, 0, 255) } else { (pal[i * 3], pal[i * 3 + 1], pal[i * 3 + 2], trns[i]) } }
                4 => (*q, *q, *q, *q.add(1)),
                _ => (*q, *q.add(1), *q.add(2), *q.add(3)),
            };
            if a != 255 { alpha = true; }
            *out.add(y * w + x) = (a as u32) << 24 | (r as u32) << 16 | (g as u32) << 8 | b as u32;
        }
    }
    Some((w, h, alpha))
}
