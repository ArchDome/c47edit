//! saves.rs: pure helpers (no crate imports; unit-tested on the host by tools/tests/test_plugin_units.py).

/// A wait that began at tick `at` has lasted longer than `ms` at tick `t` (GetTickCount values, wrapping).
/// `t` may be OLDER than `at` by a tick or two: the worker reads its `t` once per pass, and the game thread can stamp
/// `at` after that read (F9: saves.rs SV_PEND_AT). Unsigned, that age was 4e9 ms and the wait "timed out" in the very
/// pass that saw it begin: the F9 just pressed answered "That save could not be loaded" (sv_err 1). Signed: a stamp
/// from the future has waited 0 ms.
pub fn waited_over(t: u32, at: u32, ms: u32) -> bool {
    let d = t.wrapping_sub(at);
    (d as i32) > 0 && d > ms
}

/// saves.rs scene_busy: does a character in script state `s` ("Script.State") keep saves off? Owner decision 12-03
/// (saves-design-v2.md section 6): no saving during a dialog or a cut sequence - a state named with Dialog / CutSeq /
/// Cutscene / CutScene; plus C1_2's sLeaveCar (passengers wait for the arrival sequence; a load there never ends it).
/// A state whose own name starts with "Wait" is a passive wait for one, not one going on, and never keeps saves off
/// (save-while-waiting, 12-25): C4_3's DrugLord.WaitForCutSeq is his START state - he sits in his chair until 47 goes
/// inside the mansion - so C4_3 could not be saved at all before that; C5_1's Madman.WaitOnInitDialog / WaitOnDialog
/// and the patients' WaitForDialog only loop an animation (their talk calls are commented out in the stock scripts).
pub fn busy_state(s: &[u8]) -> bool {
    let own = match s.iter().rposition(|&c| c == b'.') { Some(i) => &s[i + 1..], None => s };
    if own.starts_with(b"Wait") { return false; }
    let has = |p: &[u8]| s.windows(p.len()).any(|w| w == p);
    has(b"Dialog") || has(b"CutSeq") || has(b"Cutscene") || has(b"CutScene") || has(b"sLeaveCar")
}
/// save_keys.rs: may a remembered F5 / F9 still be carried out? Only for a living 47, in the mission it was pressed in
/// (level prints; 0 = the mission is not known: no).
pub fn wish_stands(alive: bool, pressed_in: usize, now_in: usize) -> bool { alive && pressed_in != 0 && pressed_in == now_in }
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn a_remembered_key_needs_a_living_47_and_its_own_mission() {
        assert!(wish_stands(true, 0x1234, 0x1234));
        assert!(!wish_stands(false, 0x1234, 0x1234));               // dead since
        assert!(!wish_stands(true, 0x1234, 0x4321));                // another mission since
        assert!(!wish_stands(true, 0, 0));                          // no mission known
    }
    #[test]
    fn waiting_for_a_scene_is_not_a_scene() {
        assert!(!busy_state(b"DrugLord.WaitForCutSeq"));             // C4_3: his start state, the whole mission
        assert!(!busy_state(b"Madman.WaitOnInitDialog"));            // C5_1
        assert!(!busy_state(b"Madman.WaitOnDialog"));
        assert!(!busy_state(b"Patient.WaitForDialog"));
        assert!(!busy_state(b"DrugLord.sdl.WaitForCutSeq"));         // a script named with its file
    }
    #[test]
    fn a_scene_going_on_still_keeps_saves_off() {
        assert!(busy_state(b"C1_4_Madame.Dialog"));                  // test_saves_no_dialog_save
        assert!(busy_state(b"DrugLord.InCutSeq"));                   // C4_3 after 47 went in: the sequence plays
        assert!(busy_state(b"being.DialogRun"));
        assert!(busy_state(b"C1_4_Lei.PlayCutSeq_GoodBye"));
        assert!(busy_state(b"C1_2_BlueBase.sLeaveCar"));
        assert!(busy_state(b"ProfAss.RunCutSequence"));
        assert!(busy_state(b"WaitForDialog") == false);              // no script part: its own name
        assert!(busy_state(b"Waiter.Dialog"));                       // a SCRIPT named Wait* still counts its states
    }
    #[test]
    fn other_states_never_did() {
        assert!(!busy_state(b"Guard.Patrol"));
        assert!(!busy_state(b"DrugLord.SniffCoke"));
        assert!(!busy_state(b""));
    }
    #[test]
    fn a_stamp_newer_than_the_workers_tick_has_not_timed_out() {
        assert!(!waited_over(1000, 1016, 8000));
        assert!(!waited_over(1000, 1001, 8000));
        assert!(!waited_over(0xffff_fff0, 5, 8000));               // the same across the 49-day wrap
    }
    #[test]
    fn it_times_out_after_ms_and_not_before() {
        assert!(!waited_over(1000, 1000, 8000));
        assert!(!waited_over(9000, 1000, 8000));
        assert!(waited_over(9001, 1000, 8000));
        assert!(waited_over(8000, 0xffff_ff00, 8000));              // across the wrap: 8256 ms
        assert!(!waited_over(7000, 0xffff_ff00, 8000));
    }
}
