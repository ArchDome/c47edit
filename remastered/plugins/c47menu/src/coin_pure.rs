//! coin.rs' decisions that need no game (no crate imports; unit tests run by tools/tests/test_plugin_units.py): is this still
//! the same copy of the mission, what a press of the coin key comes to, how far a held key throws.
#![allow(dead_code)]

/// The mission copy the coin in the air (and the loose coin found for it) belongs to.
pub struct Copy { hero: usize, seq: usize, clock: f32 }
impl Copy {
    pub const fn new() -> Self { Copy { hero: 0, seq: 0, clock: -1.0 } }
    /// Every frame. true = another copy of the mission (or none now): forget the coin, its object, its room and the key.
    /// `hero`: 47 now (0 = none). `loads`: (scenes loaded so far, the last one has a folder: a level or its laptop, not the
    /// pause hub), None = not known. `loading`: a load / restart is on its way. `clock`: the mission's clock.
    pub fn changed(&mut self, hero: usize, loads: Option<(usize, bool)>, loading: bool, clock: f32) -> bool {
        let mut c = loading || hero == 0 || hero != self.hero || clock < self.clock;
        self.hero = hero; self.clock = clock;
        if let Some((seq, level)) = loads {
            if seq != self.seq { self.seq = seq; c |= level; }        // (the hub alone: the same mission goes on after it)
        }
        c
    }
}

pub const UP: usize = 0;
pub const DOWN: usize = 1;          // seen down by a frame
pub const LET_GO: usize = 2;
pub const PRESSED: usize = 3;       // no frame since
pub const TAPPED: usize = 4;        // down and up with no frame between
/// The window's key message: the key's new state.
pub fn key_msg(state: usize, down: bool) -> usize {
    match (down, state) { (true, _) => PRESSED, (false, DOWN) => LET_GO, (false, PRESSED) => TAPPED, (false, s) => s }
}
/// One frame: (the key's new state, when it went down, a throw: the seconds it was held). `free` = 47 can throw now (alive, in
/// the mission, nothing over it); a press made or let go while he cannot is forgotten, not kept for later.
pub fn key_frame(state: usize, at: f32, free: bool, now: f32) -> (usize, f32, Option<f32>) {
    if !free { return (UP, at, None); }
    match state {
        PRESSED => (DOWN, now, None),
        LET_GO => (UP, at, Some(if now > at { now - at } else { 0.0 })),
        TAPPED => (UP, at, Some(0.0)),
        s => (s, at, None),
    }
}
/// A press up to this long is a short one.
pub const QUICK_S: f32 = 0.15;
pub fn range(held: f32, near: f32, far: f32, hold: f32) -> f32 {
    let k = if hold > QUICK_S { ((held - QUICK_S) / (hold - QUICK_S)).clamp(0.0, 1.0) } else { 1.0 };
    near + (far - near) * k
}

#[cfg(test)]
mod tests {
    use super::*;
    fn running() -> Copy { let mut c = Copy::new(); c.changed(7, Some((5, true)), false, 50.0); assert!(!c.changed(7, Some((5, true)), false, 50.1)); c }

    #[test]
    fn the_same_mission_goes_on() {
        let mut c = running();
        assert!(!c.changed(7, Some((6, false)), false, 50.1));       // Esc: the hub is loaded, the clock is held
        assert!(!c.changed(7, Some((6, false)), false, 50.1));
        assert!(!c.changed(7, Some((6, false)), false, 50.2));       // closed
    }
    #[test]
    fn a_new_copy_even_with_the_old_address() {
        assert!(running().changed(8, Some((5, true)), false, 50.2));     // another 47
        assert!(running().changed(0, Some((5, true)), false, 50.2));     // none
        assert!(running().changed(7, Some((6, true)), false, 90.0));     // a load whose clock is later, 47 at the same address
        assert!(running().changed(7, Some((5, true)), false, 49.9));     // a restart after less than a second
        assert!(running().changed(7, None, false, 0.0));
        assert!(running().changed(7, Some((5, true)), true, 50.2));      // on its way
        let mut c = running();                                          // through the hub's load row: hub, then the level
        assert!(!c.changed(7, Some((6, false)), false, 50.1));
        assert!(c.changed(7, Some((7, true)), false, 90.0));
        assert!(!c.changed(7, Some((7, true)), false, 90.1));            // once
    }
    #[test]
    fn a_press_and_a_hold() {
        let s = key_msg(UP, true);
        let (s, at, t) = key_frame(s, -1.0, true, 10.0); assert_eq!((s, at, t), (DOWN, 10.0, None));
        let (s, at, t) = key_frame(s, at, true, 10.4); assert_eq!((s, t), (DOWN, None));
        let (s, _, t) = key_frame(key_msg(s, false), at, true, 10.5); assert_eq!((s, t), (UP, Some(0.5)));
        assert_eq!(key_frame(key_msg(key_msg(UP, true), false), 3.0, true, 10.0), (UP, 3.0, Some(0.0)));   // between two frames
        assert_eq!(key_msg(UP, false), UP);                              // a key-up alone (pressed in the console)
    }
    #[test]
    fn nothing_kept_from_a_menu_or_a_dead_47() {
        for s in [DOWN, LET_GO, PRESSED, TAPPED] { assert_eq!(key_frame(s, 1.0, false, 2.0), (UP, 1.0, None)); }
        // down before Esc, let go in the menu or after it: no throw
        let (s, at, _) = key_frame(DOWN, 1.0, false, 2.0);
        assert_eq!(key_frame(key_msg(s, false), at, true, 3.0).2, None);
    }
    #[test]
    fn how_far() {
        assert_eq!(range(0.0, 500.0, 1200.0, 0.8), 500.0);
        assert_eq!(range(0.15, 500.0, 1200.0, 0.8), 500.0);
        assert!((range(0.475, 500.0, 1200.0, 0.8) - 850.0).abs() < 0.1);
        assert_eq!(range(5.0, 500.0, 1200.0, 0.8), 1200.0);
        assert_eq!(range(0.0, 500.0, 1200.0, 0.0), 1200.0);              // HoldMs=0: always far
    }
}
