//! c47menu: the .c47tt frame runs (tools/turntable_pack.py), as pure functions over byte slices - no OS or GL calls, no
//! crate imports - so tools/tests/test_plugin_units.py can compile this file on its own with `rustc --test` and feed it
//! good, truncated and hand-edited frames (gfx-fix 2026-12-22, bughunt-gfx #6: the last frame was decoded up to the
//! VirtualAlloc size, which can be an earlier, bigger file's, and a literal run was copied without checking that its
//! pixels are inside the frame, so a bad file read past the block).
//! A frame is runs of u16 k: bit 15 set = (k & 0x7fff) fully transparent pixels; else k literal RGBA pixels (4 k bytes) follow.

/// Frame data m[start..end] (end = start + the frame's length word) walks cleanly: every run header and every literal
/// run lies inside it and the last run ends exactly at `end` (turntable_pack.py writes nothing else). Runs that would
/// paint past the picture are allowed (decode_frame clips them).
pub fn frame_ok(m: &[u8], start: usize, end: usize) -> bool {
    if start > end || end > m.len() { return false; }
    let mut p = start;
    while p + 2 <= end {
        let k = m[p] as usize | (m[p + 1] as usize) << 8;
        p += 2;
        if k & 0x8000 == 0 {
            if 4 * k > end - p { return false; }
            p += 4 * k;
        }
    }
    p == end
}

/// Frame data m[start..end] into px (RGBA, 4 bytes a pixel, rows top to bottom): transparent runs zeroed, literal runs
/// copied. Stops at the end of the data, at a literal run that would cross `end`, or when the picture is full; the
/// rest of px is zeroed. Never reads outside m[start..end] (end is clamped to m.len()).
pub fn decode_frame(m: &[u8], start: usize, end: usize, px: &mut [u8]) {
    let total = px.len() / 4;
    let end = end.min(m.len());
    let (mut p, mut q) = (start, 0usize);
    while q < total && p + 2 <= end {
        let k = m[p] as usize | (m[p + 1] as usize) << 8;
        p += 2;
        if k & 0x8000 != 0 {
            let n = (k & 0x7fff).min(total - q);
            px[q * 4..(q + n) * 4].fill(0);
            q += n;
        } else {
            if 4 * k > end - p { break; }
            let n = k.min(total - q);
            px[q * 4..(q + n) * 4].copy_from_slice(&m[p..p + 4 * n]);
            p += 4 * k;
            q += n;
        }
    }
    px[q * 4..].fill(0);
}

#[cfg(test)]
mod tests {
    use super::*;
    fn lit(px: &[[u8; 4]]) -> Vec<u8> {
        let mut v = (px.len() as u16).to_le_bytes().to_vec();
        for p in px { v.extend_from_slice(p); }
        v
    }
    fn clear(n: u16) -> Vec<u8> { (0x8000 | n).to_le_bytes().to_vec() }

    #[test]
    fn good_frame_round_trips() {
        let mut f = clear(2); f.extend(lit(&[[1, 2, 3, 4], [5, 6, 7, 8]]));
        assert!(frame_ok(&f, 0, f.len()));
        let mut px = [9u8; 16];
        decode_frame(&f, 0, f.len(), &mut px);
        assert_eq!(px, [0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8]);
    }

    #[test]
    fn truncated_literal_run_is_refused_and_not_read_past() {
        let mut f = lit(&[[1, 1, 1, 1], [2, 2, 2, 2], [3, 3, 3, 3]]);
        f.truncate(f.len() - 5);                         // the run says 3 pixels, 1.75 are there
        assert!(!frame_ok(&f, 0, f.len()));
        let mut px = [9u8; 16];
        decode_frame(&f, 0, f.len(), &mut px);          // would index past f (panic) without the run check
        assert_eq!(px, [0u8; 16]);
    }

    #[test]
    fn run_longer_than_the_frame_inside_a_bigger_buffer() {
        // the old last-frame end was the allocation size: garbage after the frame must not be read as pixels
        let mut buf = lit(&[[1, 1, 1, 1]]);
        let end = buf.len();
        buf.extend_from_slice(&[0x02, 0x00, 7, 7, 7, 7, 8, 8, 8, 8]);   // a stale earlier file's bytes
        let mut px = [9u8; 12];
        decode_frame(&buf, 0, end, &mut px);
        assert_eq!(px, [1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0]);
        assert!(frame_ok(&buf, 0, end));
        assert!(!frame_ok(&buf, 0, end - 1));
    }

    #[test]
    fn odd_trailing_byte_and_bad_bounds_are_refused() {
        let mut f = clear(4); f.push(0);
        assert!(!frame_ok(&f, 0, f.len()));
        assert!(!frame_ok(&f, 2, 1));
        assert!(!frame_ok(&f, 0, f.len() + 1));
        let mut px = [9u8; 8];
        decode_frame(&f, 0, f.len() + 100, &mut px);   // end past the slice: clamped
        assert_eq!(px, [0u8; 8]);
    }

    #[test]
    fn shipped_files_pass() {
        // env C47TT_FILES = ';'-separated .c47tt paths (the test install's LoadScreen files): every frame walks cleanly
        let list = match std::env::var("C47TT_FILES") { Ok(s) => s, Err(_) => return };
        for path in list.split(';').filter(|s| !s.is_empty()) {
            let m = std::fs::read(path).unwrap();
            assert_eq!(&m[..4], b"C47T");
            let n = u16::from_le_bytes([m[8], m[9]]) as usize;
            let mut o = 12;
            for _ in 0..n {
                let len = u32::from_le_bytes([m[o], m[o + 1], m[o + 2], m[o + 3]]) as usize;
                assert!(frame_ok(&m, o + 4, o + 4 + len), "{}: frame at {} does not walk", path, o);
                o += 4 + len;
            }
            println!("{}: {} frames ok", path, n);
        }
    }

    #[test]
    fn runs_past_the_picture_are_clipped() {
        let f = lit(&[[1, 1, 1, 1], [2, 2, 2, 2], [3, 3, 3, 3]]);
        assert!(frame_ok(&f, 0, f.len()));
        let mut px = [9u8; 8];
        decode_frame(&f, 0, f.len(), &mut px);
        assert_eq!(px, [1, 1, 1, 1, 2, 2, 2, 2]);
    }
}
