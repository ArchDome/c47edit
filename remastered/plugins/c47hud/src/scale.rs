//! c47hud: the [HUD] Scale ini value read and written, as pure functions (no OS calls, no crate imports) so
//! tools/tests/test_plugin_units.py can compile this file on its own with `rustc --test`. Moved unchanged out of lib.rs
//! (a3-units 2026-12-24), which includes it with #[path].

/// Parse "auto" / "1.5" / "2"; returns 0.0 for auto.
pub fn parse_scale(s: &[u8]) -> f32 {
    let mut v = 0.0f32; let mut frac = 0.0f32; let mut seen = false;
    for &c in s {
        match c {
            b'0'..=b'9' => { let d = (c - b'0') as f32; if frac > 0.0 { v += d * frac; frac *= 0.1; } else { v = v * 10.0 + d; } seen = true; }
            b'.' | b',' => { if frac == 0.0 { frac = 0.1; } }
            0 => break,
            _ => {}
        }
    }
    if seen { v } else { 0.0 }
}

pub fn fmt_scale(v: f32, out: &mut [u8; 8]) {
    // "x.yy" for 0.25 steps
    let c = (v * 100.0 + 0.5) as u32;
    let (i, f) = (c / 100, c % 100);
    out[0] = b'0' + (i % 10) as u8; out[1] = b'.'; out[2] = b'0' + (f / 10) as u8; out[3] = b'0' + (f % 10) as u8; out[4] = 0;
}

#[cfg(test)]
mod tests {
    use super::*;

    fn near(a: f32, b: f32) -> bool { (a - b).abs() < 1e-5 }
    fn fmt(v: f32) -> [u8; 8] { let mut o = [0xffu8; 8]; fmt_scale(v, &mut o); o }

    #[test]
    fn auto_and_empty_are_zero() {
        assert_eq!(parse_scale(b"auto"), 0.0);
        assert_eq!(parse_scale(b"auto\0\0\0"), 0.0);
        assert_eq!(parse_scale(b""), 0.0);
        assert_eq!(parse_scale(b"\0"), 0.0);
        assert_eq!(parse_scale(b"  "), 0.0);
        assert_eq!(parse_scale(b"."), 0.0);           // a point alone has no digit
    }

    #[test]
    fn plain_numbers() {
        assert_eq!(parse_scale(b"2"), 2.0);
        assert_eq!(parse_scale(b"1"), 1.0);
        assert_eq!(parse_scale(b"12"), 12.0);
        assert!(near(parse_scale(b"1.5"), 1.5));
        assert!(near(parse_scale(b"1.25"), 1.25));
        assert!(near(parse_scale(b"2.75"), 2.75));
        assert!(near(parse_scale(b".5"), 0.5));
        assert_eq!(parse_scale(b"3."), 3.0);
    }

    #[test]
    fn zero_is_a_number_but_means_auto_too() {
        // "0" is read as 0.0, the same value as auto (the worker treats <= 0 as auto)
        assert_eq!(parse_scale(b"0"), 0.0);
        assert_eq!(parse_scale(b"0.00"), 0.0);
    }

    #[test]
    fn a_comma_works_as_the_decimal_point() {
        assert!(near(parse_scale(b"1,5"), 1.5));
        assert!(near(parse_scale(b"2,25"), 2.25));
    }

    #[test]
    fn a_second_point_is_ignored() {
        assert!(near(parse_scale(b"1..5"), 1.5));
        assert!(near(parse_scale(b"1.2.3"), 1.23));
        assert!(near(parse_scale(b"1.,5"), 1.5));
    }

    #[test]
    fn other_characters_are_skipped_and_nul_ends_the_value() {
        assert!(near(parse_scale(b" 1.5 "), 1.5));
        assert_eq!(parse_scale(b"-2"), 2.0);          // no sign: a minus is skipped like any other character
        assert_eq!(parse_scale(b"x2"), 2.0);
        assert!(near(parse_scale(b"1.5\0 9"), 1.5));  // GetPrivateProfileString's buffer: digits after the NUL are junk
        assert!(near(parse_scale(b"1.50\0\0\0\0"), 1.5));
    }

    #[test]
    fn format_is_x_point_two_digits_and_nul() {
        assert_eq!(&fmt(1.0)[..5], b"1.00\0");
        assert_eq!(&fmt(1.25)[..5], b"1.25\0");
        assert_eq!(&fmt(1.5)[..5], b"1.50\0");
        assert_eq!(&fmt(2.75)[..5], b"2.75\0");
        assert_eq!(&fmt(4.5)[..5], b"4.50\0");          // 2160p auto (2160 / 480)
        assert_eq!(&fmt(9.0)[..5], b"9.00\0");          // 4320p auto
        assert_eq!(&fmt(0.0)[..5], b"0.00\0");
        assert!(fmt(1.0)[5..].iter().all(|&c| c == 0xff));   // only 5 bytes written
    }

    #[test]
    fn format_rounds_to_the_nearest_hundredth() {
        assert_eq!(&fmt(1.004)[..5], b"1.00\0");
        assert_eq!(&fmt(1.006)[..5], b"1.01\0");
        assert_eq!(&fmt(1.999)[..5], b"2.00\0");
        assert_eq!(&fmt(2.25 + 1e-4)[..5], b"2.25\0");
        assert_eq!(&fmt(2.25 - 1e-4)[..5], b"2.25\0");
        assert_eq!(&fmt(1080.0 / 480.0)[..5], b"2.25\0");
        assert_eq!(&fmt(1440.0 / 480.0)[..5], b"3.00\0");
        assert_eq!(&fmt(1200.0 / 480.0)[..5], b"2.50\0");
    }

    #[test]
    fn negative_and_nan_format_as_zero() {
        // the float -> u32 cast saturates: a negative or NaN scale is written as "0.00" (read back as auto)
        assert_eq!(&fmt(-1.5)[..5], b"0.00\0");
        assert_eq!(&fmt(f32::NAN)[..5], b"0.00\0");
    }

    #[test]
    fn every_quarter_step_round_trips() {
        // the hotkeys and the options page write 0.25 steps from 1.00 up to the screen's auto value (< 10 for any
        // screen up to 4800 px high): each one reads back as the same value
        let mut q = 4;
        while q < 40 {
            let v = q as f32 * 0.25;
            let s = fmt(v);
            assert!(near(parse_scale(&s), v), "{} -> {:?}", v, &s[..5]);
            q += 1;
        }
    }
}
