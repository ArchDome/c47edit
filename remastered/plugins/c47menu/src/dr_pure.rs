//! dual_reload.rs: pure helper (no crate imports; unit-tested on the host by tools/tests/test_plugin_units.py).

/// Is an item with this type object a gun (something with a magazine)? `type_vt` = the type's vtable, 0 = no type;
/// `weapon_vt` = ZITEMGROUPWEAPON's; `cap` reads the magazine size. `cap` must not run for any other class: its slot
/// 0x4c8 is another function there. The suitcase's copies geometry and takes an argument - asking the case for its
/// magazine ended the game when a gun ran dry with the case in the left hand (2026-12-25, C1_1's own start).
pub fn is_gun_type(type_vt: usize, weapon_vt: usize, cap: impl FnOnce() -> i32) -> bool {
    type_vt != 0 && type_vt == weapon_vt && cap() > 0
}

#[cfg(test)]
mod tests {
    use super::*;
    const WEAPON: usize = 0x0fec_827c;
    const SUITCASE: usize = 0x0fec_7dd0;
    #[test]
    fn a_weapon_with_a_magazine_is_a_gun() {
        assert!(is_gun_type(WEAPON, WEAPON, || 7));                 // Hardballer
        assert!(is_gun_type(WEAPON, WEAPON, || 1));                 // R93
    }
    #[test]
    fn another_class_is_no_gun_and_is_never_asked_for_its_magazine() {
        assert!(!is_gun_type(SUITCASE, WEAPON, || panic!("asked the suitcase for its magazine")));
        assert!(!is_gun_type(0, WEAPON, || panic!("asked an item without a type")));
        assert!(!is_gun_type(0, 0, || panic!("asked an item without a type")));
    }
    #[test]
    fn a_weapon_without_a_magazine_is_no_gun() {
        assert!(!is_gun_type(WEAPON, WEAPON, || 0));
        assert!(!is_gun_type(WEAPON, WEAPON, || -1));
    }
}
