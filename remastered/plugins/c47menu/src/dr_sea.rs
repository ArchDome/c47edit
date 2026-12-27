//! drown.rs: when a fall ends in C1_4's sea (no crate imports; unit-tested on the host by tools/tests/test_plugin_units.py).
//! Under the sea lies the basement: its roofs are solid and 47 stood on them alive. Two things hid the fall from the plain
//! rule (review of 16964e06): the storeroom has no room box of its own, so the engine calls it his room from y -848 down
//! although he is above its roof (-1000); and the plain rule's 0.4 s window can start again in the middle of the fall.
//! So the sea is decided while he is above DEEP and stays decided until he rises, and its fall is measured from there.
//! In no room ("ROOT") the last answer counts, so it must not outlive its 47: a mission or a load starts with none (hero()).

pub const DEEP: f32 = -800.0;        // the surface is at -687, the cliff's foot ends at -739: nothing to stand on is lower out there
pub const DROP: f32 = 100.0;         // cm below the last spot above DEEP ...
pub const RATE: f32 = 0.45;          // ... at this speed (cm per ms) or faster: no stairs, no lift (3 m/s)
const PUT_MS: u32 = 500;             // put somewhere below DEEP (a load, a test): the engine names the new room a moment later

const BACK_MS: u32 = 500;            // the game clock this far back = a fresh copy of the level, whose 47 can have the old one's address

pub struct Sea { wet: bool, y: f32, at: u32, put: u32, new: bool, who: usize, seen: u32 }

impl Sea {
    pub const fn new() -> Sea { Sea { wet: false, y: 0.0, at: 0, put: 0, new: true, who: 0, seen: 0 } }
    /// Before every sample: 47's address (0 = there is none). Another one, none, or a fresh copy of the level: everything is
    /// forgotten. True = he is not the 47 of the last sample.
    pub fn hero(&mut self, who: usize, now: u32) -> bool {
        let other = who == 0 || who != self.who || now.saturating_add(BACK_MS) < self.seen;
        if other { *self = Sea::new(); self.who = who; }
        self.seen = now; other
    }
    /// One sample: his height, game time (ms), `again` = the fall count starts again (another 47, dead, he rose, he was put
    /// somewhere), `room` = Some(true) the outside room, Some(false) another one, None = in no room. True = he drowns.
    pub fn step(&mut self, y: f32, now: u32, again: bool, room: Option<bool>) -> bool {
        if again || self.new { self.y = y; self.at = now; self.put = now; self.new = false; if y >= DEEP { self.put = now.wrapping_sub(PUT_MS); } }
        let (above, fresh) = (y >= DEEP, now.wrapping_sub(self.put) < PUT_MS);
        if above || fresh { if let Some(r) = room { self.wet = r; } }
        if above || fresh { self.y = y; self.at = now; return false; }
        let drop = self.y - y;
        self.wet && drop >= DROP && drop >= RATE * now.wrapping_sub(self.at) as f32
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    /// A fall from rest at `from` onto `floor`: gravity `a` (cm/s2), at most 1600 cm/s; frames of `frame` ms, a look every
    /// `tick` ms beginning at `phase`; the engine names another room below -848. True = he drowned.
    fn fall(from: f32, floor: f32, a: f32, frame: u32, tick: u32, phase: u32, wait: u32) -> bool {
        let mut s = Sea::new(); let mut last = from; let (mut y, mut v) = (from, 0.0f32); let mut f = 0;
        for t in 0..wait + 2500 {
            if t % frame == 0 { f = t; if t >= wait { v = (v + a * frame as f32 / 1000.0).min(1600.0); y = (y - v * frame as f32 / 1000.0).max(floor); } }
            if t < phase || (t - phase) % tick != 0 { continue; }
            if s.step(y, 5000 + f, y > last + 1.0, Some(y > -848.0)) { return true; }
            last = y;
        }
        false
    }
    #[test]
    fn every_fall_into_the_sea_drowns_him() {
        // off the beach, off the cliff's foot, off a rock; onto the storeroom's roof (his position is 13 cm over his feet)
        for from in [-673.0, -700.0, -726.0, -620.0, -435.0] { for a in [981.0, 2000.0, 6400.0] { for frame in [7, 16, 33] {
            for tick in [1, 5, 16, 30, 50] { for phase in [0, 3, 11, 29] { for wait in [0, 60, 130, 210, 290, 370, 450, 1234] {
                assert!(fall(from, -987.0, a, frame, tick, phase, wait), "from {from} a {a} frame {frame} tick {tick} phase {phase} wait {wait}");
            } } }
        } } }
    }
    fn way(s: &mut Sea, y0: f32, y1: f32, speed: f32, t0: u32, room: impl Fn(f32) -> Option<bool>) -> bool {
        let n = ((y0 - y1) / speed * 1000.0) as u32; let mut any = false;
        for t in (0..n + 1000).step_by(16) { let y = (y0 - speed * t as f32 / 1000.0).max(y1); any |= s.step(y, t0 + t, false, room(y)); }
        any
    }
    #[test]
    fn lifts_stairs_and_the_basement_do_not() {
        // a lift or stairs whose upper end the engine takes for the outside room
        assert!(!way(&mut Sea::new(), -400.0, -1387.0, 300.0, 9000, |_| Some(true)));
        // down the lift in its own room, then a drop of 2 m in the basement
        let mut s = Sea::new();
        assert!(!way(&mut s, 0.0, -1187.0, 300.0, 9000, |_| Some(false)));
        assert!(!way(&mut s, -1187.0, -1387.0, 1600.0, 20000, |_| Some(false)));
        // a fall into the basement through its own rooms
        assert!(!way(&mut Sea::new(), -600.0, -1387.0, 1600.0, 9000, |_| Some(false)));
    }
    #[test]
    fn put_into_the_basement_from_outside_he_is_dry() {
        let mut s = Sea::new();
        s.step(-567.0, 1000, false, Some(true));
        for t in 0..40u32 { let y = if t == 0 { -1187.0 } else { -1387.0 }; assert!(!s.step(y, 1016 + t * 16, t == 0, Some(t < 3))); }
        // and stays it when he jumps there
        assert!(!s.step(-1200.0, 3000, true, Some(false)));
        assert!(!way(&mut s, -1200.0, -1387.0, 1600.0, 3016, |_| Some(false)));
    }
    /// In C1_4 over the sea, then `next` (another mission or a load); there he starts in no room and falls 2 m below DEEP.
    fn after(next: impl Fn(&mut Sea), who: usize, t0: u32) -> bool {
        let mut s = Sea::new();
        for t in 0..20 { s.hero(7, 90_000 + t * 16); assert!(!s.step(-600.0, 90_000 + t * 16, false, Some(true))); }
        next(&mut s); let mut any = false; let mut y = -700.0f32;
        for t in 0..120 { let n = t0 + t * 16; let again = s.hero(who, n); if t > 40 { y = (y - 20.0).max(-1000.0); } any |= s.step(y, n, again, None); }
        any
    }
    #[test]
    fn the_sea_does_not_outlive_its_47() {
        assert!(after(|_| (), 7, 90_400));                               // the same 47 goes on: he drowns
        assert!(!after(|_| (), 8, 90_400));                              // another 47
        assert!(!after(|_| (), 7, 1_000));                               // a new one at the old address: the clock began again
        assert!(!after(|s| { s.hero(0, 90_350); }, 7, 90_400));          // none for a moment
    }
    #[test]
    fn in_no_room_the_last_one_counts() {
        let mut s = Sea::new();
        s.step(-600.0, 0, false, Some(true)); s.step(-700.0, 60, false, None);
        assert!(!s.step(-790.0, 116, false, None)); assert!(s.step(-950.0, 216, false, None));
    }
}
