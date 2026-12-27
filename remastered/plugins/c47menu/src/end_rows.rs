//! rating.rs: where the rows of the MISSION COMPLETE panel stand (no crate imports; unit-tested on the host by
//! tools/tests/test_plugin_units.py). All places are shares of the window height, baselines from the top.
//!
//! Each feature had a fixed place of its own, chosen with the others off. With profiles + notoriety + armory +
//! midair_trophy all on (the owner's playtest preset, 2026-12-25) they lay over each other: 0.768 / 0.77, 0.81 / 0.835 /
//! 0.85 and the midair trophy on "Press Enter" at 0.89. Now rt_panel counts the lines under the statistics first and
//! asks here; up to ROOMY lines the statistics stay where they were, with more the whole panel moves up and closer.

/// Lines under the statistics that fit without moving anything.
pub const ROOMY: usize = 4;
/// The most there can be: first-SA tip, SA count, profile, time trophy, midair trophy, unlocked weapons.
pub const MOST: usize = 6;
/// "Press Enter" (always the same place).
pub const PRESS: f32 = 0.89;
/// The rows' size in the statistics' own font (sa_font.rs TIGHT), beside Arial's.
pub const ROCKER_TIGHT: f32 = 0.85;

#[derive(Clone, Copy)]
pub struct EndRows { pub head: f32, pub title: f32, pub stat0: f32, pub stat_step: f32, foot0: f32, foot_step: f32 }

/// The places for `n` lines under the statistics.
pub fn end_rows(n: usize) -> EndRows {
    if n <= ROOMY {                                     // the last line at 0.85, as the time trophy always was
        EndRows { head: 0.17, title: 0.26, stat0: 0.34, stat_step: 0.040, foot0: 0.85 - 0.035 * n.saturating_sub(1) as f32, foot_step: 0.035 }
    } else {
        let n = n.min(MOST);
        EndRows { head: 0.14, title: 0.215, stat0: 0.28, stat_step: 0.0365, foot0: 0.845 - 0.036 * (n - 1) as f32, foot_step: 0.036 }
    }
}
impl EndRows {
    /// Row `i` of the statistics (0..10; the right column's tenth is the notoriety line).
    pub fn stat(&self, i: usize) -> f32 { self.stat0 + self.stat_step * i as f32 }
    /// Line `i` under the statistics.
    pub fn foot(&self, i: usize) -> f32 { self.foot0 + self.foot_step * i as f32 }
}

#[cfg(test)]
mod tests {
    use super::*;
    // overlay.rs ov_draw_pos: the font is 1/24 of the window height x scale (Arial bold): capitals reach 0.72 of it above
    // the baseline, g / p / commas 0.21 below
    const EM: f32 = 1.0 / 24.0;
    fn free(rows: &[(f32, f32)]) -> bool {              // (baseline, scale): every row starts below the end of the one above
        let mut r = rows.to_vec(); r.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
        r.windows(2).all(|w| w[1].0 - 0.72 * EM * w[1].1 >= w[0].0 + 0.21 * EM * w[0].1 - 1e-5)
    }
    fn rows(n: usize) -> Vec<(f32, f32)> {
        let e = end_rows(n);
        let mut r = vec![(e.head, 1.0), (e.title, 1.5), (PRESS, 1.0)];
        for i in 0..10 { r.push((e.stat(i), 0.9)); }
        for i in 0..n { r.push((e.foot(i), 0.85)); }
        r
    }
    #[test]
    fn no_two_rows_touch_with_any_number_of_lines() {
        for n in 0..=MOST { assert!(free(&rows(n)), "{} lines: {:?}", n, rows(n)); }
    }
    /// New Rocker (sa_font.rs) at 1.05 x the size: tallest glyph 0.80 above the baseline, deepest 0.2875 below (sa_font.bin).
    fn free_rocker(rows: &[(f32, f32)], tight: f32) -> bool {
        let mut r: Vec<(f32, f32)> = rows.iter().map(|&(y, s)| (y, s * 1.05 * if y < 0.27 { 1.0 } else { tight })).collect();
        r.sort_by(|a, b| a.0.partial_cmp(&b.0).unwrap());
        r.windows(2).all(|w| w[1].0 - 0.80 * EM * w[1].1 >= w[0].0 + 0.2875 * EM * w[0].1 - 1e-5)
    }
    #[test]
    fn no_two_rows_touch_in_new_rocker() {
        for n in 0..=MOST { assert!(free_rocker(&rows(n), ROCKER_TIGHT), "{} lines", n); assert!(!free_rocker(&rows(n), 1.0), "{} lines: full size must not fit", n); }
    }
    #[test]
    fn all_rows_are_inside_the_panel() {                // rt_panel's box: 0.08 .. 0.92
        for n in 0..=MOST { for (y, s) in rows(n) { assert!(y - 0.72 * EM * s > 0.08 && y + 0.21 * EM * s < 0.92, "{} lines, {}", n, y); } }
    }
    #[test]
    fn the_statistics_do_not_move_for_the_usual_lines() {
        for n in 0..=ROOMY { assert_eq!((end_rows(n).stat(0), end_rows(n).stat(9)), (0.34, 0.34 + 0.040 * 9.0)); }
    }
    #[test]
    fn the_old_places_lay_over_each_other() {           // this check sees the fault it is here for
        assert!(!free(&[(0.768, 0.85), (0.77, 0.9)]));                              // SA count, notoriety
        assert!(!free(&[(0.81, 0.9), (0.835, 0.85), (0.85, 0.9)]));                 // profile, unlocked, time trophy
        assert!(!free(&[(0.89, 0.9), (0.89, 1.0)]));                                // midair trophy, Press Enter
    }
}
