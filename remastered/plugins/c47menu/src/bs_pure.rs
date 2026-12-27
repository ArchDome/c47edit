//! What bomb_save.rs decides and when: no crate imports, so tools/tests/test_bomb_save_units.py compiles this very file on
//! its own (`rustc --test`) and walks it through the saves it meets: a new save with the clock running, an old save made
//! before this fix, a disarmed bomb, Boris alive, and c2-2-suit's sleeping bomb (scene ints RR_QwSleep / RR_QwQuiet).
//!
//! The bomb (C2_2's BombControl2_2 on TimerBox, HitmanDlc 0x0fcfd860) keeps +0x30 time left, +0x34 armed, +0x37
//! disarmed, +0x38 explosion started. A load is a fresh level: the control comes back unarmed with 240 s and its action
//! hidden, and Boris' OnDead (the only stock script that arms it after his death) does not run again. So the mirror
//! writes the bomb into two scene values the saves keep (RR_BombState, RR_BombLeft), and after a load the step arms it
//! again through its own messages (SetTimer, ArmBomb2).

pub const NONE: i32 = -1;        // RR_BombState is not in the scene store (a save from before this fix, or never armed)
pub const UNARMED: i32 = 0;
pub const TICKING: i32 = 1;
pub const DISARMED: i32 = 2;
pub const BLOWN: i32 = 3;        // the explosion cutscene started (+0x38)

pub const HOLD: f32 = 2.0;       // s a case must hold before anything is sent (Boris' OnDead arms in the same moment)
pub const OLD_HOLD: f32 = 5.0;   // the same for a save without the values: a load puts things back one after the other
pub const RETRY: f32 = 5.0;      // s between two tries on the same bomb
pub const TRIES: u32 = 3;
pub const MAX_SECS: i32 = 3600;
/// The tick's warnings (HitmanDlc 0x0fcfe250): "MinutesLeft" at 180 / 120 / 60 s, "SecondsLeft" at 30 / 10 / 5 s.
pub const WARN: [f32; 6] = [180.0, 120.0, 60.0, 30.0, 10.0, 5.0];

#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Ctl { pub armed: bool, pub disarmed: bool, pub blown: bool, pub left: f32 }

pub fn state_of(c: &Ctl) -> i32 {
    if c.blown { BLOWN } else if c.disarmed { DISARMED } else if c.armed { TICKING } else { UNARMED }
}

/// What to write into the scene store now: (state, time left), or None. Never a lower state than the stored one (after a
/// load the fresh control is unarmed until the step arms it: the saved state must outlive that), and never a value for
/// a bomb nobody armed (no entry = what a save from before this fix holds; both load the same way).
pub fn mirror(c: &Ctl, stored: i32, stored_left: f32) -> Option<(i32, f32)> {
    let s = state_of(c);
    if s == UNARMED || s < stored { return None; }
    let l = if c.left.is_finite() { c.left } else if stored_left.is_finite() { stored_left } else { 0.0 };
    if s > stored || (s == TICKING && !((l - stored_left).abs() < 0.5)) { return Some((s, l)); }
    None
}

#[derive(Clone, Copy, Debug)]
pub struct In {
    pub stored: i32, pub stored_left: f32,       // RR_BombState (NONE = no entry), RR_BombLeft
    pub ctl: Ctl,
    pub lc: bool,                                // LevelControl2_2 found (then killed / lc_disarmed are its +0x215 / +0x216)
    pub killed: bool, pub lc_disarmed: bool,
    pub qw_sleep: i32, pub qw_quiet: i32,        // c2-2-suit's scene ints (0 when absent: that branch not merged / off)
}

#[derive(Clone, Copy, Debug)]
pub struct St { pub since: f32, pub last: f32, pub tries: u32 }
impl St { pub const NEW: St = St { since: -1.0, last: -1.0, tries: 0 }; }

#[derive(Clone, Copy, Debug, PartialEq)]
pub enum Act {
    Nothing,
    /// SetTimer(secs) first (0 = keep the bomb's own clock: Boris' 240 s), then ArmBomb2 (armed, the action shown, the
    /// "Nuke disarmed" objective, the ArmedNuke warning).
    Arm { secs: i32 },
}

/// The case this bomb is in, before the hold / retry rules.
pub fn want(i: &In) -> Act {
    if state_of(&i.ctl) != UNARMED { return Act::Nothing; }          // armed, disarmed or blown: nothing to give back
    if i.lc && i.lc_disarmed { return Act::Nothing; }                 // the level says disarmed (LC fields put back)
    match i.stored {
        TICKING => {
            let l = i.stored_left;
            let secs = if l.is_finite() && l > 0.0 { let c = l as i32; if (c as f32) < l { c + 1 } else { c } } else { 1 };
            Act::Arm { secs: secs.clamp(1, MAX_SECS) }
        }
        BLOWN => Act::Arm { secs: 3 },                                // the explosion had started: it starts again
        NONE => {
            // A save from before this fix (or with the mirror off): Boris dead, the bomb neither disarmed nor armed, so
            // stock could never finish the mission. Arm it the way his OnDead does, on its own fresh clock. Not with
            // c2-2-suit's quiet way on (RR_QwSleep): there a dead Boris may mean a sleeping bomb, and sleeping_bomb.rs
            // shows the action on it after a load itself.
            if i.qw_sleep == 0 && i.qw_quiet != 1 && i.lc && i.killed { Act::Arm { secs: 0 } } else { Act::Nothing }
        }
        _ => Act::Nothing,                                            // UNARMED / DISARMED saved: the fresh bomb is right
    }
}

/// Called a few times a second while the mission runs; `s` is per bomb control (a new one = St::NEW).
pub fn step(s: &mut St, i: &In, now: f32) -> Act {
    let a = want(i);
    if a == Act::Nothing { s.since = -1.0; return a; }
    if s.since < 0.0 || now < s.since { s.since = now; }
    let hold = if i.stored == NONE { OLD_HOLD } else { HOLD };
    if now - s.since < hold || s.tries >= TRIES || (s.last >= 0.0 && now - s.last < RETRY && now >= s.last) { return Act::Nothing; }
    s.tries += 1; s.last = now;
    a
}

/// The tick's warning index (HitmanDlc DAT_0ff03c18: a DLL global, only ever counted up to 5, never reset) for a clock
/// that starts at `left`: the warnings already past are skipped, the next one comes on time.
pub fn warn_index(left: f32) -> u32 {
    (WARN.iter().filter(|&&t| t > left).count() as u32).min(5)
}

#[cfg(test)]
mod tests {
    use super::*;
    const FRESH: Ctl = Ctl { armed: false, disarmed: false, blown: false, left: 240.0 };
    fn ticking(left: f32) -> Ctl { Ctl { armed: true, left, ..FRESH } }
    fn inp(stored: i32, left: f32) -> In {
        In { stored, stored_left: left, ctl: FRESH, lc: true, killed: true, lc_disarmed: false, qw_sleep: 0, qw_quiet: 0 }
    }
    /// `secs` of steps; `arms`: the bomb arms when told (the engine), else it stays unarmed (a message that got lost).
    fn run_(i: &In, secs: f32, arms: bool) -> Vec<(f32, Act)> {
        let (mut s, mut i, mut out, mut t) = (St::NEW, *i, vec![], 100.0);
        while t < 100.0 + secs {
            let a = step(&mut s, &i, t);
            if let Act::Arm { secs } = a { out.push((t, a)); if arms { i.ctl = ticking(if secs > 0 { secs as f32 } else { 240.0 }); } }
            t += 0.25;
        }
        out
    }
    fn run(i: &In, secs: f32) -> Vec<(f32, Act)> { run_(i, secs, true) }

    #[test]
    fn states() {
        assert_eq!(state_of(&FRESH), UNARMED);
        assert_eq!(state_of(&ticking(10.0)), TICKING);
        assert_eq!(state_of(&Ctl { disarmed: true, ..ticking(10.0) }), DISARMED);
        assert_eq!(state_of(&Ctl { blown: true, ..ticking(3.0) }), BLOWN);
    }

    #[test]
    fn mirror_writes_only_what_a_load_needs() {
        assert_eq!(mirror(&FRESH, NONE, 0.0), None, "a bomb nobody armed: no entry (as old saves)");
        assert_eq!(mirror(&ticking(200.0), NONE, 0.0), Some((TICKING, 200.0)));
        assert_eq!(mirror(&ticking(199.8), TICKING, 200.0), None, "less than half a second: no write");
        assert_eq!(mirror(&ticking(199.4), TICKING, 200.0), Some((TICKING, 199.4)));
        assert_eq!(mirror(&FRESH, TICKING, 150.0), None, "after a load: the fresh unarmed bomb never overwrites the save");
        assert_eq!(mirror(&Ctl { disarmed: true, ..ticking(80.0) }, TICKING, 80.0), Some((DISARMED, 80.0)));
        assert_eq!(mirror(&FRESH, DISARMED, 80.0), None);
        assert_eq!(mirror(&ticking(f32::NAN), TICKING, 100.0), None, "a NaN clock is never written");
        assert_eq!(mirror(&ticking(f32::NAN), NONE, 0.0), Some((TICKING, 0.0)));
    }

    #[test]
    fn new_save_ticking_is_armed_again_with_its_time() {
        let a = run(&inp(TICKING, 87.3), 30.0);
        assert_eq!(a.len(), 1, "{:?}", a);
        assert_eq!(a[0].1, Act::Arm { secs: 88 });
        assert!(a[0].0 >= 100.0 + HOLD, "waits HOLD s first");
        assert_eq!(want(&inp(TICKING, 0.0)), Act::Arm { secs: 1 });
        assert_eq!(want(&inp(TICKING, 1.0e9)), Act::Arm { secs: MAX_SECS });
        assert_eq!(want(&inp(TICKING, f32::NAN)), Act::Arm { secs: 1 });
        // works without the LevelControl too, and with Boris alive (he armed it and ran for the car)
        assert_eq!(want(&In { lc: false, killed: false, ..inp(TICKING, 50.0) }), Act::Arm { secs: 50 });
        assert_eq!(want(&In { killed: false, ..inp(TICKING, 50.0) }), Act::Arm { secs: 50 });
    }

    #[test]
    fn once_armed_nothing_more() {
        let mut s = St::NEW;
        let i = inp(TICKING, 60.0);
        let mut t = 0.0; while step(&mut s, &i, t) == Act::Nothing { t += 0.25; }
        let armed = In { ctl: ticking(60.0), ..i };
        for k in 0..200 { assert_eq!(step(&mut s, &armed, t + k as f32 * 0.25), Act::Nothing); }
    }

    #[test]
    fn a_bomb_that_will_not_arm_is_tried_three_times() {
        let a = run_(&inp(TICKING, 60.0), 120.0, false);
        assert_eq!(a.len(), TRIES as usize);
        for w in a.windows(2) { assert!(w[1].0 - w[0].0 >= RETRY); }
    }

    #[test]
    fn disarmed_or_unarmed_saves_change_nothing() {
        assert_eq!(want(&inp(DISARMED, 40.0)), Act::Nothing);
        assert_eq!(want(&inp(UNARMED, 240.0)), Act::Nothing);
        assert_eq!(want(&In { lc_disarmed: true, ..inp(TICKING, 40.0) }), Act::Nothing, "the level says disarmed");
        assert_eq!(want(&In { ctl: Ctl { disarmed: true, ..FRESH }, ..inp(TICKING, 40.0) }), Act::Nothing);
        assert_eq!(want(&In { ctl: ticking(40.0), ..inp(TICKING, 40.0) }), Act::Nothing, "armed already (c2-2-suit, a script)");
    }

    #[test]
    fn blown_starts_again() { assert_eq!(want(&inp(BLOWN, 2.0)), Act::Arm { secs: 3 }); }

    #[test]
    fn old_save_with_boris_dead_stays_finishable() {
        assert_eq!(want(&inp(NONE, 0.0)), Act::Arm { secs: 0 }, "Boris dead, not disarmed, unarmed: armed on its own clock");
        assert_eq!(want(&In { killed: false, ..inp(NONE, 0.0) }), Act::Nothing, "Boris alive: as today");
        assert_eq!(want(&In { lc: false, ..inp(NONE, 0.0) }), Act::Nothing, "no LevelControl known: as today");
        assert_eq!(want(&In { lc_disarmed: true, ..inp(NONE, 0.0) }), Act::Nothing);
        assert_eq!(run(&inp(NONE, 0.0), 30.0).len(), 1);
    }

    #[test]
    fn a_sleeping_bomb_is_not_started() {
        // c2-2-suit's quiet way: Boris died unaware, the bomb sleeps (RR_QwQuiet 1) and sleeping_bomb.rs shows its action
        assert_eq!(want(&In { qw_sleep: 1, qw_quiet: 1, ..inp(NONE, 0.0) }), Act::Nothing);
        assert_eq!(want(&In { qw_sleep: 2, qw_quiet: 0, ..inp(NONE, 0.0) }), Act::Nothing, "their part writes his death itself");
        assert_eq!(want(&In { qw_sleep: 1, qw_quiet: 3, ..inp(NONE, 0.0) }), Act::Nothing);
        assert_eq!(want(&In { qw_sleep: 0, qw_quiet: 1, ..inp(NONE, 0.0) }), Act::Nothing);
        // a clock that ran when the save was made is ours to restore, with or without their part
        assert_eq!(want(&In { qw_sleep: 1, qw_quiet: 2, ..inp(TICKING, 75.0) }), Act::Arm { secs: 75 });
        assert_eq!(want(&In { qw_sleep: 1, qw_quiet: 1, ..inp(UNARMED, 240.0) }), Act::Nothing);
    }

    #[test]
    fn a_case_that_ends_during_the_hold_sends_nothing() {
        let mut s = St::NEW; let i = inp(NONE, 0.0);
        assert_eq!(step(&mut s, &i, 0.0), Act::Nothing);
        assert_eq!(step(&mut s, &i, 1.0), Act::Nothing);
        // Boris' OnDead armed it meanwhile
        assert_eq!(step(&mut s, &In { ctl: ticking(240.0), ..i }, 1.5), Act::Nothing);
        assert_eq!(step(&mut s, &i, 2.5), Act::Nothing, "the hold starts again");
        assert_eq!(step(&mut s, &i, 4.5), Act::Nothing, "an old save waits OLD_HOLD");
        assert_eq!(step(&mut s, &i, 7.5), Act::Arm { secs: 0 });
    }

    #[test]
    fn values_put_back_during_the_old_hold_win() {
        let mut s = St::NEW;
        assert_eq!(step(&mut s, &inp(NONE, 0.0), 0.0), Act::Nothing);
        assert_eq!(step(&mut s, &inp(NONE, 0.0), 1.0), Act::Nothing);
        assert_eq!(step(&mut s, &inp(TICKING, 120.0), 2.0), Act::Arm { secs: 120 }, "the saved clock, not a fresh one");
    }

    #[test]
    fn a_clock_that_goes_back_restarts_the_hold() {
        let mut s = St::NEW; let i = inp(TICKING, 30.0);
        assert_eq!(step(&mut s, &i, 50.0), Act::Nothing);
        assert_eq!(step(&mut s, &i, 1.0), Act::Nothing);
        assert_eq!(step(&mut s, &i, 3.0), Act::Arm { secs: 30 });
    }

    #[test]
    fn warnings_from_the_restored_time() {
        assert_eq!(warn_index(240.0), 0);
        assert_eq!(warn_index(180.0), 0, "at exactly 180 s the 3-minute warning still comes");
        assert_eq!(warn_index(150.0), 1);
        assert_eq!(warn_index(60.0), 2);
        assert_eq!(warn_index(45.0), 3);
        assert_eq!(warn_index(7.0), 5);
        assert_eq!(warn_index(1.0), 5, "the tick never counts past 5");
    }
}
