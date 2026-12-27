//! c47turn: angle helpers (wrap to [-pi, pi], sine and cosine without libm), as pure functions (no OS calls, no crate
//! imports) so tools/tests/test_plugin_units.py can compile this file on its own with `rustc --test`. Moved unchanged
//! out of lib.rs (a3-units 2026-12-24), which includes it with #[path]; camera.rs and sidestep.rs use them through it.

/// a3-units: |a| >= ~1.34e8 or +-infinity never left the loops (a - TAU == a in f32): a broken heading or mouse delta
/// hung the game thread. Infinity or more than 1e6 rad (no angle left in it) gives 0; past 100 rad whole turns are
/// taken off at once; NaN stays NaN (callers skip it). Up to 100 rad the result is as before, bit for bit.
pub fn wrap_pi(mut a: f32) -> f32 {
    const TAU: f32 = 6.283_185_3;
    if a != a { return a; }
    if !(a.abs() <= 1.0e6) { return 0.0; }
    if a.abs() > 100.0 { a -= TAU * ((a / TAU) as i32 as f32); }
    while a > 3.141_592_7 { a -= TAU; }
    while a < -3.141_592_7 { a += TAU; }
    a
}

pub fn sin_cos(a: f32) -> (f32, f32) {                   // |a| <= pi: series on a/4, then two double-angle steps
    let x = a * 0.25; let x2 = x * x;
    let mut s = x * (1.0 - x2 / 6.0 * (1.0 - x2 / 20.0 * (1.0 - x2 / 42.0)));
    let mut c = 1.0 - x2 / 2.0 * (1.0 - x2 / 12.0 * (1.0 - x2 / 30.0));
    for _ in 0..2 { let (s2, c2) = (2.0 * s * c, c * c - s * s); s = s2; c = c2; }
    (s, c)
}

#[cfg(test)]
mod tests {
    use super::*;
    const PI: f32 = 3.141_592_7;

    fn in_range(a: f32) -> bool { (-PI..=PI).contains(&a) }

    #[test]
    fn huge_and_infinite_angles_return() {
        assert_eq!(wrap_pi(f32::INFINITY), 0.0);
        assert_eq!(wrap_pi(f32::NEG_INFINITY), 0.0);
        for &a in &[2.0e8f32, -2.0e8, 1.0e30, f32::MAX, f32::MIN] { assert_eq!(wrap_pi(a), 0.0, "{}", a); }
        for &a in &[101.0f32, -101.0, 12_345.6, -98_765.4, 999_999.0] {
            let r = wrap_pi(a);
            assert!(in_range(r), "{} -> {}", a, r);
            let k = ((a - r) / 6.283_185_3).round();             // whole turns apart (f32 error grows with |a|)
            assert!(((a - r) - k * 6.283_185_3).abs() < 0.01 * (1.0 + a.abs() / 1000.0), "{} -> {}", a, r);
        }
        assert!(wrap_pi(f32::NAN).is_nan());
    }

    #[test]
    fn angles_inside_the_range_are_unchanged() {
        for &a in &[0.0f32, -0.0, 1.0, -1.0, 3.0, -3.0, PI, -PI, 1e-7, -1e-7] {
            assert_eq!(wrap_pi(a).to_bits(), a.to_bits(), "{}", a);
        }
    }

    #[test]
    fn just_past_pi_wraps_to_just_past_minus_pi() {
        let r = wrap_pi(PI + 0.1);
        assert!((r - (-PI + 0.1)).abs() < 1e-5, "{}", r);
        let r = wrap_pi(-PI - 0.1);
        assert!((r - (PI - 0.1)).abs() < 1e-5, "{}", r);
    }

    #[test]
    fn a_full_turn_and_several_turns_come_back() {
        for k in 1..=20 {
            for &a in &[0.0f32, 0.5, -2.0, 3.0] {
                let t = k as f32 * 6.283_185_3;
                let (p, m) = (wrap_pi(a + t), wrap_pi(a - t));
                assert!(in_range(p) && in_range(m));
                assert!((p - a).abs() < 1e-4 && (m - a).abs() < 1e-4, "{} {}: {} {}", a, k, p, m);
            }
        }
    }

    #[test]
    fn a_difference_of_two_headings_is_the_short_way_round() {
        // camera.rs gap = wrap_pi(heading - camera): 170 deg and -170 deg are 20 deg apart, not 340
        let d = 0.017_453_292f32;
        let g = wrap_pi(170.0 * d - (-170.0 * d));
        assert!((g - (-20.0 * d)).abs() < 1e-5, "{}", g);
        let g = wrap_pi(-170.0 * d - 170.0 * d);
        assert!((g - 20.0 * d).abs() < 1e-5, "{}", g);
    }

    #[test]
    fn large_finite_angles_still_end_in_range() {
        for &a in &[100.0f32, -100.0, 12345.0, -12345.0, 1.0e6, -1.0e6] {
            assert!(in_range(wrap_pi(a)), "{} -> {}", a, wrap_pi(a));
        }
    }

    #[test]
    fn nan_passes_through() {
        // the callers skip NaN mouse deltas (d == d); a NaN angle comes back NaN rather than looping
        assert!(wrap_pi(f32::NAN).is_nan());
    }

    #[test]
    fn sin_cos_matches_the_library_over_minus_pi_to_pi() {
        let mut worst = 0.0f32;
        for i in -1000..=1000 {
            let a = i as f32 * PI / 1000.0;
            let (s, c) = sin_cos(a);
            worst = worst.max((s - a.sin()).abs()).max((c - a.cos()).abs());
        }
        assert!(worst < 2e-5, "worst error {}", worst);  // measured 1.1e-5, at the ends (|a| near pi)
    }

    #[test]
    fn sin_cos_exact_points() {
        assert_eq!(sin_cos(0.0), (0.0, 1.0));
        let (s, c) = sin_cos(PI / 2.0);
        assert!((s - 1.0).abs() < 1e-5 && c.abs() < 1e-5);
        let (s, c) = sin_cos(-PI / 2.0);
        assert!((s + 1.0).abs() < 1e-5 && c.abs() < 1e-5);
        let (s, c) = sin_cos(PI);
        assert!(s.abs() < 2e-5 && (c + 1.0).abs() < 2e-5, "{} {}", s, c);
        let (s, c) = sin_cos(-PI);
        assert!(s.abs() < 2e-5 && (c + 1.0).abs() < 2e-5, "{} {}", s, c);
    }

    #[test]
    fn sin_cos_is_odd_and_even() {
        for i in 1..100 {
            let a = i as f32 * 0.031;
            let ((s1, c1), (s2, c2)) = (sin_cos(a), sin_cos(-a));
            assert_eq!((s1, c1), (-s2, c2));
        }
    }

    #[test]
    fn sin_cos_of_a_wrapped_angle_is_on_the_unit_circle() {
        // the garrote camera's use: sin_cos(wrap_pi(yaw)) for any yaw
        for &a in &[0.3f32, 4.0, -4.0, 10.0, -25.0, 100.0] {
            let (s, c) = sin_cos(wrap_pi(a));
            assert!((s * s + c * c - 1.0).abs() < 1e-4, "{}", a);
            assert!((s - a.sin()).abs() < 1e-3 && (c - a.cos()).abs() < 1e-3, "{}: {} {}", a, s, c);
        }
    }
}
