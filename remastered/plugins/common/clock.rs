//! Shared (#[path] include, no crate imports; unit tests in tools/tests/test_plugin_units.py): the mission's game clock
//! through the Esc pause hub (a3-clock 2026-12-24).
//!
//! The engine's clock (System.GetTime, the f64 at sysinterface+0x37c5) is the TOP scene's time. Esc pushes the pause hub
//! (OptionsScreen.zip: "Execute Push Scene OptionsScreen") and the clock then reads the hub's own time from 0; closing the
//! hub pops it and the mission's clock goes on where it stood (tools/scratch/clock_pause_probe.py, C1_2: 105.8 before,
//! the hub 0 .. 19.6, 125.3 after 3 s more of play; c47turn_hero_gen unchanged: the game thread does not run in the hub).
//! Code that runs in every frame, the hub's included (c47menu's overlay: suspicion's decay, the rating), read the hub's
//! 0 as "the clock went back = a new copy of the mission (a load / a restart)" on every pause: every guard's suspicion
//! was forgotten (suspicion.rs sus_decay) and the rating started a new copy (rating.rs rt_draw, c47menu_rating_backs).
//!
//! The real new copy has a second sign: a scene load with a folder ("C1_HongKong\C1_2_Laptop": a mission or its laptop;
//! the hub and the main menu are "OptionsScreen" / "Intro", no folder). MissionClock holds the mission's time still from
//! the load of a scene without a folder until the mission runs frames again (its UI's frame counter moves), and passes
//! every other drop on unchanged, so a load / restart / a new mission still reads as one.
#![allow(dead_code)]

/// The mission's UI frames that must run after a hub push before the clock counts as the mission's again (1 could be the
/// frame the push was made in).
pub const POP_FRAMES: usize = 2;

pub struct MissionClock {
    ready: bool,
    seq: usize,         // scene loads seen at the last read
    menu: bool,         // a scene without a folder was loaded over the mission: hold the clock
    frames: usize,      // the mission's frame counter when the hold began
    mission_t: f64,     // the mission's clock at the last read outside the hold
}

impl MissionClock {
    pub const fn new() -> Self { MissionClock { ready: false, seq: 0, menu: false, frames: 0, mission_t: 0.0 } }

    /// `raw`: the engine's clock now. `loads`: (scene loads so far, the last one has a folder), None = not known (the
    /// scene hook is off): the raw clock is passed on, as before. `frames`: the mission's frame counter (c47menu
    /// items.rs CUI_FRAMES: frames of a running mission). Returns the mission's clock.
    pub fn read(&mut self, raw: f64, loads: Option<(usize, bool)>, frames: usize) -> f64 {
        let (seq, level) = match loads { Some(l) => l, None => { self.ready = false; return raw; } };
        if !self.ready {
            self.ready = true; self.seq = seq; self.menu = false; self.mission_t = raw;
            return raw;
        }
        if seq != self.seq {
            self.seq = seq;
            if level { self.menu = false; }                        // a mission / its laptop: its own clock, drop or not
            else if !self.menu { self.menu = true; self.frames = frames; }   // the hub / the main menu: hold
        }
        if self.menu {
            if frames.wrapping_sub(self.frames) < POP_FRAMES { return self.mission_t; }
            self.menu = false;                                     // the mission runs again (the hub was closed)
        }
        self.mission_t = raw;
        raw
    }

    /// The clock is held now (a scene without a folder is up). Tests.
    pub fn held(&self) -> bool { self.menu }
}

/// A scene name (as the engine loads it) has a folder: a mission scene, not the hub / main menu.
pub fn has_folder(name: &[u8]) -> bool { name.iter().take_while(|&&c| c != 0).any(|&c| c == b'\\' || c == b'/') }

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn pause_hub_holds_the_mission_clock() {
        let mut c = MissionClock::new();
        assert_eq!(c.read(100.0, Some((5, true)), 10), 100.0);
        assert_eq!(c.read(105.0, Some((5, true)), 20), 105.0);
        // Esc: the hub is loaded (no folder), its clock starts at 0; the mission's UI stands
        assert_eq!(c.read(0.0, Some((6, false)), 20), 105.0);
        assert!(c.held());
        assert_eq!(c.read(3.0, Some((6, false)), 20), 105.0);
        assert_eq!(c.read(200.0, Some((6, false)), 20), 105.0);    // a hub open longer than the mission so far
        // closed: the mission's clock goes on, its UI runs again
        assert_eq!(c.read(105.03, Some((6, false)), 21), 105.0);   // one frame could still be the push's own
        assert_eq!(c.read(105.07, Some((6, false)), 22), 105.07);
        assert!(!c.held());
        assert_eq!(c.read(106.0, Some((6, false)), 50), 106.0);
    }

    #[test]
    fn push_seen_before_the_drop() {
        let mut c = MissionClock::new();
        c.read(50.0, Some((1, true)), 100);
        assert_eq!(c.read(50.03, Some((2, false)), 100), 50.0);   // the load hook ran, the clock not dropped yet
        assert_eq!(c.read(0.0, Some((2, false)), 100), 50.0);
        assert_eq!(c.read(0.5, Some((2, false)), 101), 50.0);
        assert_eq!(c.read(50.1, Some((2, false)), 102), 50.1);
    }

    #[test]
    fn a_real_load_still_drops() {
        let mut c = MissionClock::new();
        c.read(80.0, Some((3, true)), 500);
        // F9 / a restart: the mission's laptop is loaded (a folder): the new copy's clock passes on, dropped
        assert_eq!(c.read(0.2, Some((4, true)), 500), 0.2);
        assert!(!c.held());
        // the load row of the pause hub: hub (no folder), then the level (folder)
        c.read(30.0, Some((4, true)), 900);
        assert_eq!(c.read(0.0, Some((5, false)), 900), 30.0);
        assert_eq!(c.read(4.0, Some((5, false)), 900), 30.0);
        assert_eq!(c.read(0.1, Some((6, true)), 900), 0.1);
        // a drop with no load at all (the laptop popped, the mission starts at 0) passes on too
        c.read(25.0, Some((6, true)), 950);
        assert_eq!(c.read(0.0, Some((6, true)), 951), 0.0);
    }

    #[test]
    fn exit_to_the_main_menu_then_a_new_mission() {
        let mut c = MissionClock::new();
        c.read(60.0, Some((2, true)), 10);
        assert_eq!(c.read(0.0, Some((3, false)), 10), 60.0);       // the hub
        assert_eq!(c.read(0.0, Some((4, false)), 10), 60.0);       // Intro (main menu): still held, no frames
        assert_eq!(c.read(9.0, Some((4, false)), 10), 60.0);
        assert_eq!(c.read(0.0, Some((5, true)), 10), 0.0);         // a mission's laptop: a new copy, dropped
    }

    #[test]
    fn no_hook_passes_the_raw_clock() {
        let mut c = MissionClock::new();
        assert_eq!(c.read(40.0, None, 1), 40.0);
        assert_eq!(c.read(0.0, None, 1), 0.0);
        // the hook comes up later: starts from there
        assert_eq!(c.read(1.0, Some((9, false)), 1), 1.0);
        assert!(!c.held());
    }

    #[test]
    fn folders() {
        assert!(has_folder(b"C1_HongKong\\C1_2_Laptop\0junk"));
        assert!(has_folder(b"C3_BudapestHotel/Airport"));
        assert!(!has_folder(b"OptionsScreen\0C1\\x"));
        assert!(!has_folder(b"Intro"));
        assert!(!has_folder(b""));
    }
}
