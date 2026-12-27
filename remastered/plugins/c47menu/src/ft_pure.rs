//! c47menu: footstep_turn.rs's rules as pure functions (no engine, no crate imports), so tools/tests/test_plugin_units.py can
//! compile this file on its own with `rustc --test`.

/// s without a frame of his after which an entry is over (far from 47 the engine moves a man less often).
pub const STALE: f32 = 60.0;

/// Which man an entry is for: his object, his script instance, his group. Objects are freed at a load and the addresses used again.
#[derive(Clone, Copy, PartialEq, Debug)]
pub struct Man { pub t: usize, pub script: usize, pub group: usize }

/// Is the character now at that address still the man the entry was made for? Only then may his hold be taken off (another man's
/// hold byte is the engine's business), and then it must be, also when the entry is stale: else he would stand held for good.
/// The mission's clock gone back = a restart or a load.
pub fn same_man(then: Man, now: Man, last: f32, clock: f32) -> bool { then == now && then.t != 0 && clock >= last }
/// Is the entry over by the clock?
pub fn over(last: f32, clock: f32) -> bool { clock < last || clock - last > STALE }

/// The states of a man on his post or his round, by name: every other state is refused, so that a new scene (RRShift, the change of
/// guards) never turns to footsteps by accident. A new round's state has to be added here.
const ROUNDS: [&[u8]; 24] = [
    b"Guard", b"RunRoute", b"Patrol", b"Behave", b"Wait", b"Idle",                          // Guard.sdl, PatrolGuard, Lee Hong's men
    b"DoPatrol", b"Patrolling", b"sPatrol", b"WaitThenPatrol", b"WalkToWayPoint", b"WalkToGuardPoint", b"StopAndWaitGuarding", b"StartGuard",
    b"GuardDoors", b"GuardDoorAgain", b"GuardBackDoor", b"GuardStairs", b"GuardTheFront", b"GuardStripJoint", b"GuardMySquare", b"GuardMyPigs",
    b"RRPatrol",                                                                            // rr_mansion_patrols.py, rr_c4_1_bridge_guards.py
    b"RRWay"];                                                                              // rr_basement_shift.py: the small rounds
/// `full` = "Class.State" or "Class.State.Sub". Dogs have a guard's script too, but not his turning clips.
pub fn calm_state(full: &[u8]) -> bool {
    let (class, state) = match full.iter().position(|&c| c == b'.') { Some(i) => (&full[..i], &full[i + 1..]), None => (&full[..0], full) };
    !class.windows(3).any(|w| w == b"Dog") && ROUNDS.contains(&state)
}
/// s a held walker may be without a path before it counts as given up: a round gives its walk again when he gets nowhere (RRWay every 2 s).
pub const NO_PATH: f32 = 0.5;

/// Degrees a second for TurnSpeedDps=0 (footstep_turn.rs auto_dps): 47 at `v` cm/s on a circle of 1.2 m gets `behind` degrees round in
/// the time the guard takes for `pause` s + 135 degrees, with 0.25 s to lose.
pub fn circle_dps(v: f32, behind: f32, pause: f32) -> f32 {
    const R: f32 = 120.0; const ANGLE: f32 = 135.0; const LOST: f32 = 0.25;
    let secs = behind / (v.max(1.0) / R * 57.29578) + LOST - pause;
    (ANGLE / secs.max(0.1)).clamp(30.0, 180.0)
}

#[cfg(test)]
mod tests {
    use super::*;
    const A: Man = Man { t: 0x1000, script: 0x2000, group: 0x3000 };

    #[test]
    fn the_same_man_a_moment_later_and_after_a_long_gap() {
        assert!(same_man(A, A, 10.0, 10.0) && same_man(A, A, 10.0, 10.03));
        assert!(over(10.0, 71.0) && same_man(A, A, 10.0, 71.0));                     // stale, but his hold must still come off
    }
    #[test]
    fn another_man_at_the_same_address() {
        assert!(!same_man(A, Man { script: 0x2100, ..A }, 10.0, 11.0));
        assert!(!same_man(A, Man { group: 0x3100, ..A }, 10.0, 11.0));
        assert!(!same_man(A, Man { script: 0, group: 0, ..A }, 10.0, 11.0));       // freed
    }
    #[test]
    fn a_restart_that_puts_everything_at_the_same_addresses() { assert!(!same_man(A, A, 300.0, 5.0) && over(300.0, 5.0)); }
    #[test]
    fn an_empty_entry_is_nobody() { let z = Man { t: 0, script: 0, group: 0 }; assert!(!same_man(z, z, 0.0, 1.0)); }
    #[test]
    fn over_only_when_rewound_or_a_minute_old() { assert!(!over(10.0, 10.0) && !over(10.0, 70.0) && over(10.0, 70.1) && over(10.0, 9.9)); }
    #[test]
    fn men_on_posts_and_rounds_turn() {
        for s in ["C1_4_TriadLeaderGuard.RunRoute", "C1_4_TriadLeaderGuard.RRPatrol", "C4_1_BridgeGuard.RRPatrol", "C1_4_RedDragonGuard.RRWay", "C1_4_DoorGuard.RRWay",
                  "Guard.Guard", "C1_4_PatrolBodyGuard.Patrol", "Enemy.sPatrol"] { assert!(calm_state(s.as_bytes()), "{s}"); }
    }
    #[test]
    fn scenes_fights_and_anything_unknown_do_not() {
        for s in ["C1_4_DoorGuardCia.RRShift", "C1_4_DoorGuard.RRQwShift", "Guard.RRSpeech", "Guard.RRInvestigate", "Guard.AttackTarget.Dist3Meters", "Guard.HeardCreepySound",
                  "Guard.StandDown", "Guard.Alert", "PatrolGuard.RRPatSearch", "PatrolGuard.RRPatAsk", "Guard.RRPatrolTalk", "Guard.RRPatrol.Talk", "Guard.RRWayOut",
                  "GuardDog.Idle", "Guard.", "", "RRPatrol.Dead"] { assert!(!calm_state(s.as_bytes()), "{s}"); }
    }
    #[test]
    fn turn_speed_for_both_sneaks() {
        assert!((circle_dps(133.0, 110.0, 0.3) - 80.2).abs() < 0.5);                 // Contracts' sneak
        assert!((circle_dps(70.0, 110.0, 0.3) - 41.6).abs() < 0.5);                  // C47's own
        assert_eq!(circle_dps(1.0, 110.0, 0.3), 30.0); assert_eq!(circle_dps(900.0, 110.0, 5.0), 180.0);
    }
}
