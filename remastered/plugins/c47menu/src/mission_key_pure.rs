//! mission_key.rs: pure part (no crate imports; unit-tested on the host by tools/tests/test_plugin_units.py).

/// Counts the copies of a mission seen: a start, a restart and a load each make a new one, and each starts the game clock again.
/// 47's own laptop, opened in the mission, starts that clock again too (its scene is on top, tasks/notes/gameover.md; only the
/// Esc hub is held by common/clock.rs) - but the mission's UI stands while it is up. So the clock counts only in frames in which
/// the mission's UI ran, and a lower one only when it ran BACK_FRAMES of them (one could be the frame the laptop was pushed in).
pub struct Copies { last: f32, ui: usize, back: usize, pub n: usize }
pub const BACK_FRAMES: usize = 2;
impl Copies {
    pub const fn new() -> Self { Copies { last: -1.0, ui: 0, back: 0, n: 0 } }
    /// Every frame. `now` = the mission's clock in seconds (0 = could not be read), `ui` = the mission UI's frame counter (items.rs CUI_FRAMES).
    pub fn frame(&mut self, now: f32, ui: usize) {
        let ran = ui.wrapping_sub(self.ui); self.ui = ui;
        if ran == 0 || !(now > 0.0) { return; }
        if now + 0.5 < self.last {
            self.back += ran;
            if self.back < BACK_FRAMES { return; }
            self.n += 1;
        }
        self.back = 0; self.last = now;
    }
}
/// The mission's key: 0 without a mission UI, else another number for another UI object or another copy.
pub fn key(cui: usize, copies: usize) -> usize { if cui == 0 { 0 } else { (cui as u32 ^ (copies as u32).wrapping_mul(0x9e37_79b1)).max(1) as usize } }

#[cfg(test)]
mod tests {
    use super::*;
    const UI: usize = 0xe4a424c;                                              // some UI object's address
    struct Run { c: Copies, ui: usize }
    impl Run {
        fn new() -> Self { Run { c: Copies::new(), ui: 0 } }
        /// the clock from .. to; `runs`: the mission's UI runs (false = the laptop is up)
        fn go(&mut self, from: f32, to: f32, runs: bool) { let mut t = from; while t < to { if runs { self.ui += 1; } self.c.frame(t, self.ui); t += 0.033; } }
        fn key(&self) -> usize { key(UI, self.c.n) }
    }
    #[test]
    fn a_restart_with_the_ui_at_the_same_address_is_another_mission() {
        let mut r = Run::new(); r.go(0.0, 300.0, true); let a = r.key();
        r.go(0.0, 5.0, false);                                                // the briefing
        r.go(0.0, 0.2, true); assert_ne!(a, r.key());                         // seen in the new copy's first frames
        let b = r.key(); r.go(0.2, 60.0, true); assert_eq!(b, r.key());
    }
    #[test]
    fn the_laptop_in_the_mission_is_not() {
        let mut r = Run::new(); r.go(0.0, 300.0, true); let a = r.key();
        r.go(0.0, 20.0, false); r.go(300.0, 310.0, true); assert_eq!(a, r.key());
        r.ui += 1; r.c.frame(0.03, r.ui);                                     // one UI frame still ran when it was pushed
        r.go(0.06, 400.0, false); r.go(310.0, 320.0, true); assert_eq!(a, r.key());
        for _ in 0..50 { r.ui += 1; r.c.frame(0.03, r.ui); r.go(0.06, 1.0, false); r.go(320.0, 320.2, true); }   // opened 50 times: never adds up
        assert_eq!(a, r.key());
    }
    #[test]
    fn a_restart_from_the_laptop_is() {
        let mut r = Run::new(); r.go(0.0, 300.0, true); let a = r.key();
        r.go(0.0, 20.0, false); r.go(0.0, 1.0, true); assert_ne!(a, r.key());
    }
    #[test]
    fn play_a_held_pause_and_an_unreadable_clock_are_not() {
        let mut r = Run::new(); r.go(0.0, 60.0, true); let a = r.key();
        for _ in 0..100 { r.c.frame(59.9, r.ui); }
        r.ui += 1; r.c.frame(0.0, r.ui); r.go(60.0, 90.0, true);
        assert_eq!(a, r.key());
    }
    #[test]
    fn no_ui_no_mission() { assert_eq!((key(0, 0), key(0, 7)), (0, 0)); assert_ne!(key(1, 0), key(2, 0)); }
}
