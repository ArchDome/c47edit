//! Draw distance keys (draw_dist.rs): the steps, and the mark that tells our own Far values from a level's. No crate
//! imports: unit tests run in tools/tests/test_plugin_units.py.
//!
//! The camera's Far is a double. Every value we write carries a mark in its low 32 bits (a change of under 0.02 cm on a
//! 6000 cm range) with the percent in it, so a camera says by itself whether its Far is the level's own or ours, and what
//! the level's own was: a step, F9, a restart or a camera copied by the engine can never multiply a value twice.

/// Percent of the level's own range.
pub const STEPS: [u32; 9] = [50, 75, 100, 125, 150, 200, 250, 300, 400];
const MARK: u32 = 0x47dd_0000;

pub fn clamp(p: u32) -> u32 { if p < STEPS[0] { STEPS[0] } else if p > STEPS[8] { STEPS[8] } else { p } }

/// The next step up / down from any percent (an ini value may lie between two steps); the ends stay. The level's default
/// `def` is a step too, whatever its number: the keys always lead back to it.
pub fn step(cur: u32, up: bool, def: u32) -> u32 {
    let s = if up { *STEPS.iter().find(|&&s| s > cur).unwrap_or(&STEPS[8]) } else { *STEPS.iter().rev().find(|&&s| s < cur).unwrap_or(&STEPS[0]) };
    if (up && def > cur && def < s) || (!up && def < cur && def > s) { def } else { s }
}

/// What to keep for a level: the player's own percent, or nothing (0) when it is the level's default.
pub fn keep(pct: u32, def: u32) -> u32 { if pct == def { 0 } else { pct } }

/// The Far to write: 100 = the level's own, bit for bit.
pub fn far_for(base: f64, pct: u32) -> f64 {
    if pct == 100 { return base; }
    let b = (base * pct as f64 / 100.0).to_bits();
    f64::from_bits(b & !0xffff_ffff | (MARK | pct) as u64)
}

/// The level's own Far behind the value a camera holds, and the percent it stands at (100 = the level's own).
pub fn base_of(far: f64) -> (f64, u32) {
    let lo = far.to_bits() as u32;
    let pct = lo & 0xffff;
    if lo & 0xffff_0000 != MARK || pct < STEPS[0] || pct > STEPS[8] { return (far, 100); }
    let b = far * 100.0 / pct as f64;
    let r = (b + 0.5) as i64 as f64;                               // the levels' ranges are whole centimetres
    let d = b - r;
    (if d < 0.05 && d > -0.05 { r } else { b }, pct)
}

/// A press counts; a held key's repeats only every `gap` ms.
pub fn due(repeat: bool, now: u32, last: u32, gap: u32) -> bool { !repeat || now.wrapping_sub(last) >= gap }

/// "Draw distance 150 %", with " (default)" at the level's default (zero-terminated).
pub fn text(pct: u32, def: u32, out: &mut [u8; 32]) {
    *out = [0; 32];
    let h = b"Draw distance ";
    out[..h.len()].copy_from_slice(h);
    let mut n = h.len();
    if pct >= 100 { out[n] = b'0' + (pct / 100 % 10) as u8; n += 1; }
    out[n] = b'0' + (pct / 10 % 10) as u8; out[n + 1] = b'0' + (pct % 10) as u8;
    out[n + 2] = b' '; out[n + 3] = b'%';
    if pct == def { out[n + 4..n + 14].copy_from_slice(b" (default)"); }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn steps_go_up_and_down_and_stop_at_the_ends() {
        let mut p = 50; let mut seen = vec![p];
        for _ in 0..12 { let n = step(p, true, 250); if n != p { seen.push(n); } p = n; }
        assert_eq!(seen, STEPS); assert_eq!(step(400, true, 250), 400);
        for w in STEPS.windows(2) { assert_eq!(step(w[1], false, 250), w[0]); }
        assert_eq!(step(50, false, 250), 50);
        assert_eq!((step(175, true, 250), step(175, false, 250)), (200, 150));
        assert_eq!((clamp(0), clamp(175), clamp(999)), (50, 175, 400));
    }
    #[test]
    fn the_levels_default_is_always_a_step() {
        assert_eq!((step(150, true, 175), step(175, true, 175), step(200, false, 175), step(175, false, 175)), (175, 200, 175, 150));
        assert_eq!((step(300, true, 175), step(125, false, 175)), (400, 100));
        assert_eq!((keep(175, 175), keep(150, 175)), (0, 150));
    }
    #[test]
    fn hundred_is_the_levels_own_value_and_nothing_multiplies_up() {
        for base in [1500.0, 6000.0, 8192.0, 20000.0, 150000.0] {
            let mut far = base;
            for k in 0..300u32 {
                let (b, _) = base_of(far);
                assert_eq!(b, base, "round {k}");
                let pct = STEPS[(k as usize * 7) % 9];
                far = far_for(b, pct);
                assert!((far - base * pct as f64 / 100.0).abs() < base * 1e-5);
                assert_eq!(base_of(far).1, pct);
            }
            assert_eq!(far_for(base_of(far).0, 100).to_bits(), base.to_bits());
        }
    }
    #[test]
    fn a_range_that_is_not_whole_stays_close() {
        let far = far_for(6000.37, 250);
        assert!((base_of(far).0 - 6000.37).abs() < 0.02);
    }
    #[test]
    fn repeats_wait() {
        assert!(due(false, 10, 5, 350)); assert!(!due(true, 300, 5, 350)); assert!(due(true, 355, 5, 350));
        assert!(due(true, 100, 0xffff_ff00, 350));                  // the clock wraps
    }
    #[test]
    fn texts() {
        let mut t = [0u8; 32];
        for (p, s) in [(50, "Draw distance 50 %"), (100, "Draw distance 100 %"), (125, "Draw distance 125 %"), (400, "Draw distance 400 %"), (60, "Draw distance 60 % (default)")] {
            text(p, 60, &mut t); let n = t.iter().position(|&c| c == 0).unwrap();
            assert_eq!(std::str::from_utf8(&t[..n]).unwrap(), s);
        }
    }
}
