//! c47menu: controller button names <-> button bits for c47menu.ini [ControllerMap] and the options page, as pure
//! functions (no OS calls, no crate imports) so tools/tests/test_plugin_units.py can compile this file on its own with
//! `rustc --test`. Moved unchanged out of pad_game.rs (a3-units 2026-12-24), which includes it with #[path] and
//! re-exports these names to the rest of the crate.

pub const BTN_LT: u32 = 0x1_0000;
pub const BTN_RT: u32 = 0x2_0000;
pub const BTN_LT_FULL: u32 = 0x4_0000;          // LT pressed fully (PADG_LT_FULL); LT alone = between half and full
/// Button names (ini + page). First name of a bit = what is written / shown.
pub const BTN_NAMES: [(&[u8], u32); 19] = [(b"A", 0x1000), (b"B", 0x2000), (b"X", 0x4000), (b"Y", 0x8000),
    (b"LB", 0x100), (b"RB", 0x200), (b"LT", BTN_LT), (b"LTFull", BTN_LT_FULL), (b"RT", BTN_RT), (b"Back", 0x20), (b"Start", 0x10),
    (b"LS", 0x40), (b"RS", 0x80), (b"DpadUp", 0x1), (b"DpadDown", 0x2), (b"DpadLeft", 0x4), (b"DpadRight", 0x8),
    (b"View", 0x20), (b"Select", 0x20)];
pub fn btn_bit(name: &[u8]) -> u32 {
    for (n, bit) in BTN_NAMES.iter() {
        if n.len() == name.len() && n.iter().zip(name).all(|(a, b)| a.to_ascii_lowercase() == b.to_ascii_lowercase()) { return *bit; }
    }
    0
}
/// "RT", "A,B" -> button word; Some(0) = "None"; None = nothing usable (keep the default).
pub fn parse_btns(s: &[u8]) -> Option<u32> {
    let mut m = 0u32; let mut any = false;
    for tok in s.split(|&c| c == b',' || c == b' ' || c == b'+') {
        if tok.is_empty() { continue; }
        if tok.eq_ignore_ascii_case(b"none") || tok == b"-" { any = true; continue; }
        let b = btn_bit(tok);
        if b != 0 { m |= b; any = true; }
    }
    if any { Some(m) } else { None }
}
/// Buttons -> "RT" / "A, B" / "None" (NUL-terminated in `out`); the length.
pub fn btn_text(mask: u32, out: &mut [u8; 32]) -> usize {
    *out = [0; 32];
    if mask == 0 { out[..4].copy_from_slice(b"None"); return 4; }
    let mut n = 0; let mut left = mask;
    for (name, bit) in BTN_NAMES.iter() {
        if left & bit == 0 { continue; }
        left &= !bit;
        if n != 0 && n + 2 < 31 { out[n] = b','; out[n + 1] = b' '; n += 2; }
        if n + name.len() < 31 { out[n..n + name.len()].copy_from_slice(name); n += name.len(); }
    }
    n
}

#[cfg(test)]
mod tests {
    use super::*;
    const A: u32 = 0x1000; const B: u32 = 0x2000; const X: u32 = 0x4000; const LB: u32 = 0x100; const BACK: u32 = 0x20;

    fn text(mask: u32) -> (usize, [u8; 32]) { let mut o = [0xffu8; 32]; let n = btn_text(mask, &mut o); (n, o) }

    #[test]
    fn names_are_case_blind_and_exact_length() {
        assert_eq!(btn_bit(b"A"), A);
        assert_eq!(btn_bit(b"a"), A);
        assert_eq!(btn_bit(b"rt"), BTN_RT);
        assert_eq!(btn_bit(b"LTFULL"), BTN_LT_FULL);
        assert_eq!(btn_bit(b"dpadleft"), 0x4);
        assert_eq!(btn_bit(b"LT"), BTN_LT);           // not LTFull: the whole name must match
        assert_eq!(btn_bit(b"LTF"), 0);
        assert_eq!(btn_bit(b"AA"), 0);
        assert_eq!(btn_bit(b""), 0);
        assert_eq!(btn_bit(b"A\0"), 0);
    }

    #[test]
    fn back_view_and_select_are_one_button() {
        assert_eq!(btn_bit(b"Back"), BACK);
        assert_eq!(btn_bit(b"View"), BACK);
        assert_eq!(btn_bit(b"select"), BACK);
    }

    #[test]
    fn every_bit_has_a_name_that_reads_back() {
        for (name, bit) in BTN_NAMES.iter() {
            assert_ne!(*bit, 0);
            assert_eq!(btn_bit(name), *bit);
            assert_eq!(parse_btns(name), Some(*bit));
        }
        // the trigger bits sit above wButtons' 16 bits and do not overlap
        assert_eq!(BTN_LT & 0xffff, 0); assert_eq!(BTN_RT & 0xffff, 0); assert_eq!(BTN_LT_FULL & 0xffff, 0);
        assert_eq!(BTN_LT & BTN_RT | BTN_LT & BTN_LT_FULL | BTN_RT & BTN_LT_FULL, 0);
    }

    #[test]
    fn lists_with_commas_spaces_and_plus() {
        assert_eq!(parse_btns(b"A,B"), Some(A | B));
        assert_eq!(parse_btns(b"A, B"), Some(A | B));
        assert_eq!(parse_btns(b"A+B+X"), Some(A | B | X));
        assert_eq!(parse_btns(b"  LB  ,,  A "), Some(LB | A));
        assert_eq!(parse_btns(b"A,A"), Some(A));
    }

    #[test]
    fn none_and_dash_mean_unbound() {
        assert_eq!(parse_btns(b"None"), Some(0));
        assert_eq!(parse_btns(b"none"), Some(0));
        assert_eq!(parse_btns(b"-"), Some(0));
        assert_eq!(parse_btns(b"None,A"), Some(A));   // "None" alongside a button: just the button
    }

    #[test]
    fn nothing_usable_keeps_the_default() {
        assert_eq!(parse_btns(b""), None);
        assert_eq!(parse_btns(b" , "), None);
        assert_eq!(parse_btns(b"Triangle"), None);
        assert_eq!(parse_btns(b"Triangle,A"), Some(A)); // unknown names are skipped
    }

    #[test]
    fn text_of_none_and_single_buttons() {
        let (n, o) = text(0);
        assert_eq!((n, &o[..5]), (4, &b"None\0"[..]));
        let (n, o) = text(BTN_RT);
        assert_eq!((n, &o[..3]), (2, &b"RT\0"[..]));
        let (n, o) = text(BACK);                       // the first name of a bit is shown
        assert_eq!(&o[..n], b"Back");
        assert!(o[n..].iter().all(|&c| c == 0));       // the rest of the buffer is cleared
    }

    #[test]
    fn text_lists_in_table_order() {
        let (n, o) = text(B | A | BTN_LT);
        assert_eq!(&o[..n], b"A, B, LT");
        assert_eq!(o[n], 0);
    }

    #[test]
    fn text_of_every_button_stays_in_the_buffer_and_nul_terminated() {
        let all = BTN_NAMES.iter().fold(0, |m, (_, b)| m | b);
        let (n, o) = text(all);
        assert!(n <= 31);
        assert_eq!(o[31], 0);
        assert_eq!(o[n], 0);
        assert!(o[..n].starts_with(b"A, B, X, Y, LB, RB, LT"));
    }

    #[test]
    fn text_of_unknown_bits_only_is_empty() {
        let (n, o) = text(0x8000_0000);
        assert_eq!(n, 0);
        assert!(o.iter().all(|&c| c == 0));
    }

    #[test]
    fn text_reads_back_as_the_same_mask() {
        for &m in &[A, A | B, BTN_LT | BTN_RT, LB | 0x1 | 0x8, BTN_LT_FULL | X, BACK | 0x10] {
            let (n, o) = text(m);
            assert_eq!(parse_btns(&o[..n]), Some(m), "{:x}", m);
        }
        let (n, o) = text(0);
        assert_eq!(parse_btns(&o[..n]), Some(0));
    }
}
