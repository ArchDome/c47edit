//! wheel.rs: pure helpers (no crate imports; unit-tested on the host by tools/tests/test_plugin_units.py).

/// What to do with the wheel's slow motion when it is handed back (wheel.rs slow / ww_settle).
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Back {
    /// The scale is still the one the wheel wrote: put the old one back.
    Restore,
    /// A screen froze time over it (saves.rs freeze, FROZEN = 0.0001) and holds the wheel's scale as its "before": it
    /// writes that back on close, so the wheel still owes the old scale and settles once the freeze is gone.
    Wait,
    /// Nothing owed, or someone else's scale now (bullet time 0.1, fast forward, a load's 1.0): not the wheel's to touch.
    Done,
}

/// `cur` = the engine's time scale now, `set` = the one the wheel wrote (0 = none).
/// F6 with the wheel held stored 0.25 as the save screen's "before" and the wheel's cancel saw 0.0001, not its 0.25:
/// the close wrote 0.25 back and slow motion stayed on (Antigravity 12-25 review of a3-agfix).
pub fn give_back(cur: f32, set: f32) -> Back {
    if !(set > 0.0) { return Back::Done; }
    if (cur - set).abs() < 0.001 { return Back::Restore; }
    if cur > 0.0 && cur < 0.01 { return Back::Wait; }
    Back::Done
}

#[cfg(test)]
mod tests {
    use super::*;
    const FROZEN: f32 = 0.0001;
    #[test]
    fn ours_still_running_goes_back() {
        assert_eq!(give_back(0.25, 0.25), Back::Restore);
        assert_eq!(give_back(0.2505, 0.25), Back::Restore);         // float noise
    }
    #[test]
    fn a_freeze_over_it_waits_then_the_close_hands_ours_back() {
        // F6 with the wheel up: the save screen froze 0.25 -> 0.0001, the wheel was cancelled under it
        assert_eq!(give_back(FROZEN, 0.25), Back::Wait);
        // the save screen closed and wrote its "before" (our 0.25) back: now it is ours to restore
        assert_eq!(give_back(0.25, 0.25), Back::Restore);
    }
    #[test]
    fn someone_elses_scale_is_left_alone() {
        assert_eq!(give_back(1.0, 0.25), Back::Done);               // a load / restart put 1.0 back
        assert_eq!(give_back(0.1, 0.25), Back::Done);               // bullet time took over
        assert_eq!(give_back(2.0, 0.25), Back::Done);               // fast forward
        assert_eq!(give_back(0.0, 0.25), Back::Done);
        assert_eq!(give_back(f32::NAN, 0.25), Back::Done);
    }
    #[test]
    fn nothing_owed_is_done() {
        assert_eq!(give_back(0.25, 0.0), Back::Done);
        assert_eq!(give_back(FROZEN, 0.0), Back::Done);
    }
}
