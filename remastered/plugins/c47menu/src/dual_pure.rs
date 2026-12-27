//! dual_buy.rs: where the shop's "[2x]" box goes and what it does to the money, as pure code (no crate imports;
//! unit-tested on the host by tools/tests/test_plugin_units.py).
//!
//! Every number is in the row list's own units: the box, the gun's name, the ammo "-" button and the ammo count are
//! children of the same window (EquipmentPanel, HitmanDlc 0x0fd31e30: name at x 129, "-" at 370, count at 387, "+" at
//! 428, ammo price right-aligned at 486). So the page's place on the screen does not matter. The first version took
//! 356 minus the list's screen place while the page was being opened: fine on a 4:3 screen, but the widescreen layout
//! centres the 640-wide page in a wider one (853x480 at 2560x1440: 106 units to the right).

/// Free units between the box and the ammo "-" button.
pub const GAP_AMMO: f32 = 6.0;
/// Free units a gun name must leave before the box.
pub const GAP_NAME: f32 = 4.0;

/// The box's left edge: its right edge sits GAP_AMMO before the "-" button. Whole units: a letter picture drawn on a
/// half unit loses lines ("2x" at y + 4.5 did).
pub fn box_x(minus_x: f32, w: f32) -> f32 { floor(minus_x - GAP_AMMO - w) }

/// How far right a gun name may reach on a row with a box at `box_x`.
pub fn name_limit(box_x: f32) -> f32 { box_x - GAP_NAME }

fn floor(v: f32) -> f32 { let i = v as i32 as f32; if i > v { i - 1.0 } else { i } }

/// A name too long for its column is shortened where one can see it: letters off the end, then "..". Never empty.
/// `keep` = letters kept; the result's length without the final NUL.
pub fn shorten(name: &[u8], keep: usize, out: &mut [u8; 128]) -> usize {
    let mut n = keep.min(name.len()).min(125);
    while n > 1 && (name[n - 1] == b' ' || name[n - 1] == b',') { n -= 1; }
    out[..n].copy_from_slice(&name[..n]);
    out[n] = b'.'; out[n + 1] = b'.'; out[n + 2] = 0;
    n + 2
}

/// The 640x480 page's top left corner in the logical screen (the widescreen fix centres it).
pub fn page_origin(lw: f32, lh: f32) -> (f32, f32) { ((lw - 640.0) * 0.5, (lh - 480.0) * 0.5) }

/// The game's side of one shop row (dual_buy.rs Row; a model of it in the tests).
pub trait Shop {
    fn bought(&self) -> bool;
    fn price(&self) -> i32;
    fn set_price(&mut self, p: i32);
    /// the game's own tick / untick (0x0fd32c60)
    fn toggle(&mut self);
    /// add `d` to 47's money (the page's vfunc 0xbc); returns the new balance
    fn adjust(&mut self, d: f64) -> f64;
    /// the page checks the money (state +0x4a; not without a profile)
    fn checked(&self) -> bool;
    /// the game's "not enough credits" flash
    fn refuse(&mut self);
}

/// 2x on. The row's price is the pair's from now on, so the game's own untick gives both back. A row already ticked
/// pays only the second gun: unticking and ticking it again (the first version) also sold the ammo picked for it.
/// false = too dear, nothing changed.
pub fn pair_on<S: Shop>(s: &mut S) -> bool {
    let base = s.price();
    if base < 0 || base > i32::MAX / 2 { return false; }
    if s.bought() {
        if s.checked() && s.adjust(0.0) < base as f64 { s.refuse(); return false; }
        s.adjust(-(base as f64));
        s.set_price(base * 2);
        return true;
    }
    s.set_price(base * 2);
    s.toggle();
    if s.bought() { return true; }
    s.set_price(base);
    false
}

/// 2x off (`base` = one gun's price): a ticked row keeps one gun and its ammo.
pub fn pair_off<S: Shop>(s: &mut S, base: i32) {
    if s.bought() { s.adjust(base as f64); }
    s.set_price(base);
}

#[cfg(test)]
mod tests {
    use super::*;

    // the row list's numbers (0x0fd31e30) and the list's place on the 640x480 page (measured in a 640x480 screenshot:
    // a name starts at 186 = 57 + 129)
    const PANEL: f32 = 57.0;
    const PANEL_AT_BUILD: f32 = 21.0;                                 // (its window's own 36 come later: 0x0fd31840, and the 4:3 pictures)
    const NAME: f32 = 129.0;
    const MINUS: f32 = 370.0;
    const PRICE_LEFT: f32 = 486.0 - 28.0;
    const W: f32 = 26.0;
    // name widths measured in the same screenshot
    const NAMES: [(&str, f32); 4] = [("AMT 1911 'Hardballer'", 140.0), ("Beretta 92", 67.0),
                                     ("Beretta 92, silenced", 126.0), ("Desert Eagle Mark XIX", 139.0)];
    const LAYOUTS: [(f32, f32); 6] = [(640.0, 480.0), (853.0, 480.0), (768.0, 480.0), (1120.0, 480.0), (1280.0, 720.0), (2560.0, 1440.0)];

    /// the first version's rule, in list units, if the centring is in the sum when the page opens (read, not measured)
    fn old_x(lw: f32, lh: f32) -> f32 { 356.0 - (page_origin(lw, lh).0 + PANEL_AT_BUILD) }

    #[test]
    fn no_name_and_no_ammo_button_is_reached() {
        let x = box_x(MINUS, W);
        for (n, w) in NAMES { assert!(NAME + w <= name_limit(x), "{n}"); }
        assert!(x + W <= MINUS - GAP_AMMO + 0.01 && x + W < PRICE_LEFT);
        assert_eq!(x, floor(x));
    }
    #[test]
    fn the_old_fixed_place_was_only_right_on_a_4_3_screen() {
        let hits = |x: f32| NAMES.iter().filter(|(_, w)| x < NAME + w && x + W > NAME).count();
        assert_eq!(hits(old_x(640.0, 480.0)), 0);
        assert_eq!(hits(old_x(853.0, 480.0)), 3);                    // the owner's screen: all but the short "Beretta 92"
        assert!(old_x(1280.0, 720.0) < NAME && old_x(2560.0, 1440.0) < 0.0);   // left of the names, or of the whole list
        for (w, h) in LAYOUTS { let o = page_origin(w, h).0; assert_eq!(o + PANEL + box_x(MINUS, W) + W, o + 421.0, "{w}x{h}"); }
    }
    #[test]
    fn a_wider_box_moves_left_only() {
        for w in [10.0f32, 26.0, 40.0, 52.0] { assert!(box_x(MINUS, w) + w <= MINUS - GAP_AMMO + 0.01 && box_x(MINUS, w) + w > MINUS - GAP_AMMO - 1.01); }
        assert_eq!(floor(-1.5), -2.0); assert_eq!(floor(3.0), 3.0);
    }
    #[test]
    fn a_long_name_ends_in_dots() {
        let mut o = [0u8; 128];
        let n = shorten(b"Beretta 92, silenced", 12, &mut o);
        assert_eq!(&o[..n + 1], b"Beretta 92..\0");
        let long = [b'a'; 300];
        let n = shorten(&long, 300, &mut o);
        assert_eq!((n, o[n], &o[n - 2..n]), (127, 0, &b".."[..]));
        assert_eq!(shorten(b" ", 1, &mut o), 3);
    }

    /// 0x0fd32c60 / 0x0fd32fd0 as decompiled: the price at that moment; an untick also sells the row's ammo.
    struct Fake { money: f64, price: i32, bought: bool, check: bool, ammo: i32, round: f64, flashes: u32 }
    impl Shop for Fake {
        fn bought(&self) -> bool { self.bought }
        fn price(&self) -> i32 { self.price }
        fn set_price(&mut self, p: i32) { self.price = p; }
        fn toggle(&mut self) {
            if !self.bought && self.check && self.money < self.price as f64 { self.flashes += 1; return; }
            if self.bought {
                self.money += self.price as f64; self.bought = false;
                self.money += self.ammo as f64 * self.round; self.ammo = 0;
            } else { self.money -= self.price as f64; self.bought = true; }
        }
        fn adjust(&mut self, d: f64) -> f64 { self.money += d; self.money }
        fn checked(&self) -> bool { self.check }
        fn refuse(&mut self) { self.flashes += 1; }
    }
    fn row(money: f64) -> Fake { Fake { money, price: 550, bought: false, check: true, ammo: 0, round: 5.0, flashes: 0 } }

    #[test]
    fn from_an_unticked_row_and_back() {
        let mut s = row(2000.0);
        assert!(pair_on(&mut s)); assert_eq!((s.money, s.bought, s.price), (900.0, true, 1100));
        pair_off(&mut s, 550); assert_eq!((s.money, s.bought, s.price), (1450.0, true, 550));
        s.toggle(); assert_eq!((s.money, s.bought), (2000.0, false));
    }
    #[test]
    fn a_ticked_row_pays_the_second_gun_and_keeps_its_ammo() {
        let mut s = row(2000.0);
        s.toggle(); s.ammo = 14; s.money -= 70.0;
        assert!(pair_on(&mut s)); assert_eq!((s.money, s.ammo, s.price), (830.0, 14, 1100));
        pair_off(&mut s, 550); assert_eq!((s.money, s.ammo, s.price), (1380.0, 14, 550));
        assert!(pair_on(&mut s));
        s.toggle();                                                  // the row's own tick: both guns and the ammo back
        assert_eq!((s.money, s.bought, s.ammo), (2000.0, false, 0));
    }
    #[test]
    fn too_dear_changes_nothing() {
        let mut s = row(1099.0);
        assert!(!pair_on(&mut s)); assert_eq!((s.money, s.bought, s.price, s.flashes), (1099.0, false, 550, 1));
        s.toggle(); s.ammo = 2; s.money -= 10.0;                     // one gun + ammo: 539 left, the second costs 550
        assert!(!pair_on(&mut s)); assert_eq!((s.money, s.bought, s.price, s.ammo, s.flashes), (539.0, true, 550, 2, 2));
        let mut s = row(1100.0);
        assert!(pair_on(&mut s)); assert_eq!(s.money, 0.0);          // to the last credit
    }
    #[test]
    fn any_order_of_clicks_ends_square() {
        let mut seed = 7u32;
        for _ in 0..2000 {
            let mut s = row(1700.0); let mut on = false;
            for _ in 0..12 {
                seed = seed.wrapping_mul(1_103_515_245).wrapping_add(12345);
                if seed >> 16 & 1 == 0 { if on { pair_off(&mut s, 550); on = false; } else { on = pair_on(&mut s); } }
                else { s.toggle(); if !s.bought && on { s.set_price(550); on = false; } }
                let guns = if on { 2.0 } else if s.bought { 1.0 } else { 0.0 };
                assert_eq!(s.money, 1700.0 - 550.0 * guns);
                assert_eq!(s.price, if on { 1100 } else { 550 });
            }
        }
    }
    #[test]
    fn without_a_profile_the_money_is_not_checked() {
        let mut s = row(0.0); s.check = false;
        assert!(pair_on(&mut s)); assert_eq!(s.money, -1100.0);
    }
    #[test]
    fn the_page_sits_in_the_middle() {
        assert_eq!(page_origin(640.0, 480.0), (0.0, 0.0));
        assert_eq!(page_origin(1280.0, 720.0), (320.0, 120.0));
        assert_eq!(page_origin(853.0, 480.0), (106.5, 0.0));
    }
}
