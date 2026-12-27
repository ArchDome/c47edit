//! laptop.rs (LaptopSpace and the laptop clicks): pure helpers (no crate imports; unit-tested on the host by
//! tools/tests/test_plugin_units.py).

/// What the window hook does with a key message on a laptop.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum KeyVerdict {
    /// Leave it alone: it goes on as before (LaptopKeys, MenuKeys, the game).
    Pass,
    /// Eat it: nothing happens.
    Eat,
    /// Start the mission (the briefing's power action), and eat the key.
    Start,
}

pub const VK_SPACE: usize = 0x20;
pub const VK_ESCAPE: usize = 0x1b;

/// The briefing laptop with LaptopSpace on (owner, 12-25: "if esc is too much of a conflict with the laptop briefing menu
/// why dont we make it so space bar or another key skips the menu?"):
///   - Space down (not an auto-repeat) starts the mission; its repeats and its release are eaten.
///   - Esc does nothing (down and up eaten), except the plugin's own Esc presses (`ours`: a load / restart / respawn
///     powering the briefing): those pass, so the load routes keep working.
///   - every other key, and everything off the briefing laptop (the F2 laptop in a mission, the main menu), passes.
///   - the engine console open: everything passes (a space typed into a command).
///   - a cut sequence playing over the laptop (C1_1's arrival sits on its briefing laptop): Esc skips it as before, and
///     Space passes too.
/// `down`: WM_KEYDOWN (false = WM_KEYUP); `repeat`: lParam bit 30 of a key-down.
pub fn key_verdict(on: bool, briefing: bool, console: bool, cutscene: bool, vk: usize, down: bool, repeat: bool, ours: bool) -> KeyVerdict {
    if !on || !briefing || console || cutscene { return KeyVerdict::Pass; }
    match vk {
        VK_SPACE => if down && !repeat { KeyVerdict::Start } else { KeyVerdict::Eat },
        VK_ESCAPE => if ours { KeyVerdict::Pass } else { KeyVerdict::Eat },
        _ => KeyVerdict::Pass,
    }
}

/// Space held on after it started the mission must not reach the mission (sneak, a cut-scene skip or Continue bound to
/// it): it reads "up" to the game's key polls until the player lets go. Given the mask now and the real key state, the
/// mask after this poll. A fresh press after the release is the player's again.
pub fn mask_after(masked: bool, really_down: bool) -> bool { masked && really_down }

/// Which laptop is the briefing: every laptop the player did not ask for (coordinator 12-26: "the laptop in a mission
/// only ever opens because the player pressed a key (I / M / F2 or the pad); remember that press, and every laptop
/// without it is a briefing"). Scene names and clocks could not tell them apart (12-25 game runs): from the menu the
/// briefing sits on "<level>_Laptop" over a living 47 and a 13.9 s clock, and the I key pushes the same scene.
/// The press is kept as its tick (0 = none), with whether its laptop has been up since (`seen`) and the tick it was first
/// seen away after that (`away`, | 1; 0 = not away). Given those, now, and whether the laptop is up now: the state after
/// this look. A press that opened none within KEY_MS is forgotten; so is one whose laptop has been away AWAY_MS on end.
/// Not at the first look that finds it away (12-26, Antigravity / coordinator): laptop_up() is a wall-clock test (400 ms
/// since the laptop's last frame), so a hitch while the I laptop was open forgot the key, the laptop came back as "the
/// briefing" and every Esc was eaten for as long as it stayed up (game: a 0.6 s stop, 3 of 3 Esc eaten).
pub const KEY_MS: u32 = 3000;
pub const AWAY_MS: u32 = 1500;

/// A pushed scene that is a mission level itself ("C1_HongKong\\C1_2"): a folder, no extension (cut scenes are .zip),
/// not its loading scene (_Pre) or its laptop (_Laptop, the briefing's and the I key's alike). Menus have no folder.
pub fn is_level_scene(s: &[u8]) -> bool {
    let i = match s.iter().rposition(|&c| c == b'\\' || c == b'/') { Some(i) => i, None => return false };
    let base = &s[i + 1..];
    let ends = |suf: &[u8]| base.len() >= suf.len() && base[base.len() - suf.len()..].iter().zip(suf).all(|(a, b)| a.to_ascii_lowercase() == *b);
    !base.is_empty() && !base.contains(&b'.') && !ends(b"_laptop") && !ends(b"_pre")
}

/// Has the mission started (coordinator 12-26: the briefing is a laptop up while the mission has NOT started - the game's
/// own pages in a mission, 47's car or the boat, are not briefings, and neither is the I laptop after a hitch)? A level's
/// push sets "not started". It starts once the ENGINE clock has run with no laptop up: AWAY_MS after its first laptop
/// (the briefing gone), or QUIET_MS with no laptop drawn at all (an F9 / respawn whose own laptop the plugin powered
/// before it drew, a level without a briefing). Engine time, not wall time: a game standing still on the briefing
/// (Alt+Tab, a slow disk, a hitch - laptop_up() is wall-clock and reads false) moves no clock, so it never starts the
/// mission. `quiet`: ms of it so far; `dt_ms`: the clock's advance since the last look, at most 1 s counted.
/// `hold`: a cut sequence plays (C1_1's arrival sits on its briefing; laptop_up() is false under it) - not counted.
/// State (started, seen, quiet) -> the state after this look.
pub const QUIET_MS: u32 = 3000;
pub fn started_next(started: bool, seen: bool, quiet: u32, up: bool, hold: bool, dt_ms: u32) -> (bool, bool, u32) {
    if started { return (true, seen, 0); }
    if up { return (false, true, 0); }
    if hold { return (false, seen, quiet); }
    let quiet = quiet.saturating_add(dt_ms.min(1000));
    if quiet >= if seen { AWAY_MS } else { QUIET_MS } { (true, seen, 0) } else { (false, seen, quiet) }
}
pub fn key_next(key_at: u32, seen: bool, away: u32, now: u32, up: bool) -> (u32, bool, u32) {
    let el = |t: u32| { let d = now.wrapping_sub(t) as i32; if d < 0 { 0 } else { d as u32 } };   // signed: a stamp after `now` = 0 ms
    if key_at == 0 { return (0, false, 0); }
    if up { return (key_at, true, 0); }
    if !seen { return if el(key_at) > KEY_MS { (0, false, 0) } else { (key_at, false, 0) }; }
    let away = if away == 0 { now | 1 } else { away };
    if el(away) > AWAY_MS { (0, false, 0) } else { (key_at, true, away) }
}

/// The laptop's clicks (Esc = the power button, Backspace = the back button) are a button down, then its up: the up
/// waits until the laptop has drawn `FRAMES_HELD` frames since the down (and at least `MIN_MS`). Down and up 30 ms apart
/// while the game drew no frame were lost (the lead's trace, 12-25: the laptop stayed up). `CAP_MS`: the up is sent
/// anyway once the down is that old (the laptop went away: no frames will come, and the button must not stay down).
pub const FRAMES_HELD: u32 = 2;
pub const MIN_MS: u32 = 30;
pub const CAP_MS: u32 = 1000;
/// `ms`: since the button down (wrapping tick difference, read signed: a stamp just after the read = 0 ms);
/// `frames`: laptop frames drawn since the down (wrapping).
pub fn click_up_due(ms: u32, frames: u32) -> bool {
    let ms = if (ms as i32) < 0 { 0 } else { ms };
    (ms >= MIN_MS && frames >= FRAMES_HELD) || ms >= CAP_MS
}

/// A power request (Space's start, Esc / the pad's power) still standing with no laptop up is dropped (laptop.rs
/// lap_request_expire: a stale one closed the NEXT laptop on its first frame). Not in its first `REQ_GRACE_MS`:
/// laptop_up() is wall clock (400 ms since the laptop's last frame), and a hitch right after Space dropped the start
/// before the stub's next frame could take it - the briefing stayed and F9 / F11 were refused under it (12-26,
/// r2-bisect stuck_repro.py: 3 of 3). `ms`: since the request (wrapping tick difference, read signed: a stamp just
/// after the read = 0 ms).
pub const REQ_GRACE_MS: u32 = 1000;
pub fn request_expires(standing: bool, keep: bool, up: bool, ms: u32) -> bool {
    let ms = if (ms as i32) < 0 { 0 } else { ms };
    standing && !keep && !up && ms >= REQ_GRACE_MS
}

#[cfg(test)]
mod tests {
    use super::*;
    use KeyVerdict::*;

    #[test]
    fn space_starts_the_briefing_once() {
        assert_eq!(key_verdict(true, true, false, false, VK_SPACE, true, false, false), Start);
        assert_eq!(key_verdict(true, true, false, false, VK_SPACE, true, true, false), Eat);     // auto-repeat
        assert_eq!(key_verdict(true, true, false, false, VK_SPACE, false, false, false), Eat);   // release
    }
    #[test]
    fn esc_does_nothing_on_the_briefing_but_the_plugins_own_pass() {
        assert_eq!(key_verdict(true, true, false, false, VK_ESCAPE, true, false, false), Eat);
        assert_eq!(key_verdict(true, true, false, false, VK_ESCAPE, false, false, false), Eat);
        assert_eq!(key_verdict(true, true, false, false, VK_ESCAPE, true, false, true), Pass);
        assert_eq!(key_verdict(true, true, false, false, VK_ESCAPE, false, false, true), Pass);
    }
    #[test]
    fn off_the_briefing_or_switched_off_nothing_changes() {
        for &(on, briefing) in &[(false, true), (true, false), (false, false)] {
            for &vk in &[VK_SPACE, VK_ESCAPE, 0x08, 0x41, 0x0d] {
                for &down in &[true, false] {
                    assert_eq!(key_verdict(on, briefing, false, false, vk, down, false, false), Pass, "{} {} {:#x} {}", on, briefing, vk, down);
                }
            }
        }
    }
    #[test]
    fn other_keys_pass_on_the_briefing() {
        for vk in 0..256usize {
            if vk == VK_SPACE || vk == VK_ESCAPE { continue; }
            assert_eq!(key_verdict(true, true, false, false, vk, true, false, false), Pass, "{:#x}", vk);
        }
    }
    #[test]
    fn a_cut_sequence_over_the_laptop_keeps_its_esc() {
        assert_eq!(key_verdict(true, true, false, true, VK_ESCAPE, true, false, false), Pass);
        assert_eq!(key_verdict(true, true, false, true, VK_SPACE, true, false, false), Pass);
    }
    #[test]
    fn the_console_takes_every_key() {
        assert_eq!(key_verdict(true, true, true, false, VK_SPACE, true, false, false), Pass);
        assert_eq!(key_verdict(true, true, true, false, VK_ESCAPE, true, false, false), Pass);
    }
    #[test]
    fn space_stays_masked_until_released() {
        assert!(mask_after(true, true));
        assert!(!mask_after(true, false));
        assert!(!mask_after(false, true));                              // never masked: a press is the player's
        let mut m = true;
        for &down in &[true, true, false, true] { m = mask_after(m, down); }
        assert!(!m);                                                    // released once: a new press is not masked
    }
    #[test]
    fn a_click_is_held_until_two_frames_were_drawn() {
        assert!(!click_up_due(30, 0));                                  // the old way: up at 30 ms with no frame
        assert!(!click_up_due(30, 1));
        assert!(click_up_due(30, 2));
        assert!(!click_up_due(10, 5));                                  // and not sooner than 30 ms
        assert!(!click_up_due(999, 1));
        assert!(click_up_due(1000, 0));                                 // the cap: no laptop frames any more
        assert!(!click_up_due(0xffff_fff0, 9));                         // a down stamped just after the read: 0 ms
    }
    #[test]
    fn a_fresh_power_request_outlives_a_hitch() {
        assert!(!request_expires(true, false, false, 0));               // Space, then no frame for a moment: kept
        assert!(!request_expires(true, false, false, 999));
        assert!(request_expires(true, false, false, 1000));             // stale: dropped as before (C5_1, 044)
        assert!(!request_expires(true, false, true, 60_000));           // a laptop up: its own request
        assert!(!request_expires(false, false, false, 60_000));         // none standing
        assert!(!request_expires(true, true, false, 60_000));           // tests: the old way, never dropped
        assert!(!request_expires(true, false, false, 0xffff_fff0));     // stamped just after the read: 0 ms
    }
    #[test]
    fn the_laptop_key_is_kept_until_its_laptop_closes() {
        assert_eq!(key_next(0, true, 0, 500, true), (0, false, 0));                 // no press: a briefing
        assert_eq!(key_next(1000, false, 0, 1100, false), (1000, false, 0));        // pressed, the laptop not up yet
        assert_eq!(key_next(1000, false, 0, 1100, true), (1000, true, 0));          // up: the mission's own laptop
        assert_eq!(key_next(1000, true, 0, 99_000, true), (1000, true, 0));         // as long as it stays up
        assert_eq!(key_next(1000, false, 0, 4000, false), (1000, false, 0));        // KEY_MS to come up
        assert_eq!(key_next(1000, false, 0, 4001, false), (0, false, 0));           // a press that opened nothing
        assert_eq!(key_next(0xffff_ff00, false, 0, 0x100, false), (0xffff_ff00, false, 0));   // across the tick wrap
    }
    #[test]
    fn level_scenes() {
        assert!(is_level_scene(b"C1_HongKong\\C1_2"));
        assert!(is_level_scene(b"c5_sanitarium/C5_1"));
        assert!(!is_level_scene(b"C1_Hongkong\\C1_2_Laptop"));
        assert!(!is_level_scene(b"C1_HongKong\\C1_2_Pre"));
        assert!(!is_level_scene(b"C1_HongKong\\c1_2_pre"));
        assert!(!is_level_scene(b"CutScenes/C1_HongKong/C1_1_HitmanArrive.zip"));
        assert!(!is_level_scene(b"OptionsScreen"));
        assert!(!is_level_scene(b"optionsscreen_pre"));
        assert!(!is_level_scene(b"C1_HongKong\\"));
    }
    #[test]
    fn the_mission_starts_when_its_first_laptop_has_gone() {
        // (started, seen, quiet); dt 0 = the engine clock stands (loading, Alt+Tab, a hitch)
        assert_eq!(started_next(false, false, 0, false, false, 0), (false, false, 0));          // loading: no laptop yet, clock standing
        let b = started_next(false, false, 0, true, false, 16);                                  // the briefing up
        assert_eq!(b, (false, true, 0));
        let mut s = b;
        for _ in 0..100 { s = started_next(s.0, s.1, s.2, false, false, 0); }                    // the game stands on it (Alt+Tab):
        assert_eq!(s, (false, true, 0));                                                         // laptop_up() false, no clock: not started
        for _ in 0..93 { s = started_next(s.0, s.1, s.2, false, false, 16); }                    // gone (Space), the mission runs 1.49 s
        assert_eq!(s, (false, true, 1488));
        assert_eq!(started_next(s.0, s.1, s.2, true, false, 16), (false, true, 0));              // the briefing back: over again
        assert_eq!(started_next(s.0, s.1, s.2, false, false, 16), (true, true, 0));              // 1.5 s of clock: started
        assert_eq!(started_next(true, true, 0, true, false, 16), (true, true, 0));               // a later laptop: started stays
        assert_eq!(started_next(false, true, 900, false, true, 500), (false, true, 900));        // a cut sequence over it: not counted
        assert_eq!(started_next(false, true, 1000, false, false, 5000), (true, true, 0));        // a jump: 1 s counted, 2 s
        assert_eq!(started_next(false, true, 0, false, false, 5000), (false, true, 1000));       // capped: 1 s, not yet
    }
    #[test]
    fn the_mission_starts_on_its_clock_without_any_laptop() {
        // an F9 / respawn whose laptop was never drawn: no laptop seen, the engine clock runs
        let mut s = (false, false, 0u32);
        for _ in 0..187 { s = started_next(s.0, s.1, s.2, false, false, 16); }
        assert_eq!(s, (false, false, 2992));                                                     // 2.99 s of clock: not yet
        assert_eq!(started_next(s.0, s.1, s.2, false, false, 16), (true, false, 0));             // 3 s: started
        assert_eq!(started_next(false, false, 2900, true, false, 16), (false, true, 0));         // a laptop up: the count starts over
        assert_eq!(started_next(false, false, 2900, false, true, 500), (false, false, 2900));    // under a cut sequence: not counted
    }
    #[test]
    fn a_dip_of_laptop_up_does_not_forget_the_key() {
        // up until 10 000, then away (a hitch: laptop_up() false) from 10 100
        let s = key_next(1000, true, 0, 10_100, false);
        assert_eq!(s, (1000, true, 10_101));                                         // away noted, the key kept
        assert_eq!(key_next(s.0, s.1, s.2, 10_700, false), (1000, true, 10_101));   // 0.6 s away: kept
        assert_eq!(key_next(s.0, s.1, s.2, 11_601, false), (1000, true, 10_101));   // AWAY_MS on the dot: kept
        assert_eq!(key_next(s.0, s.1, s.2, 11_602, false), (0, false, 0));          // longer: closed, forgotten
        assert_eq!(key_next(s.0, s.1, s.2, 10_800, true), (1000, true, 0));         // back up: the away clock reset
        let t = key_next(1000, true, 0, 20_000, false);                             // a later dip counts afresh
        assert_eq!(key_next(t.0, t.1, t.2, 21_000, false), (1000, true, 20_001));
        assert_eq!(key_next(1000, true, 0xffff_ff01, 0x200, false), (1000, true, 0xffff_ff01));   // away across the wrap: 767 ms
        assert_eq!(key_next(1000, true, 30_001, 30_000, false), (1000, true, 30_001));  // a stamp after now: 0 ms
        assert_eq!(key_next(1000, true, 0, 0, false), (1000, true, 1));             // tick 0: away still marked (| 1)
    }
}
