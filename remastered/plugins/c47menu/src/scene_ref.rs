//! saves.rs engine_ref: which scene ints hold an object's number, told by their names (no crate imports; unit-tested on
//! the host by tools/tests/test_plugin_units.py).
//!
//! A load builds the level anew and every object gets a new number, so a saved number names nobody (or somebody else).
//! Such a value is never written back: the fresh level's own value stays. The value alone does not tell (an old number
//! resolves to nothing in the fresh level, like any plain count), so the name must.
//! tools/tests/test_scene_refs.py reads OBJECT_INTS and finds every script line that stores an object under a name that
//! is not covered here. New scripts: call it l<..>Ref<..> and nothing has to be added.

/// Names without the l..Ref form. Only object numbers or 0 may ever be stored under them.
pub const OBJECT_INTS: &[&[u8]] = &[
    // ours, tools/rr_*.py
    b"RR_SmithRef",
    b"RR_SmithShooter",
    b"RR_Escorter",
    b"RR_SubOwner",
    b"RR_WaiterA",
    b"RR_WaiterB",
    b"RR_ChatSeek",
    b"RR_ChatReply",
    b"RR_LureBy",
    b"RR_PoisonHost",
    b"RR_StBodyLast",
    b"RR_HuntReq",
    b"RR_HuntCaller",
    b"RR_DisarmReq",
    b"RR_PickupReq",
    b"RR_RadioSpot",
    b"RR_RadioGiveUp",
    b"RR_SecAck",
    b"RR_SecPickReq",
    b"RR_SecPutReq",
    b"RR_SedKill",
    // the game's own
    b"HelicopterController",
    b"rRedDragonAmulet",
    b"rGQBalcony",
    b"rHQWarnLee",
    b"rVIPStafet",
    b"rHQDooor",
    b"rHQPanic1",
    b"rHQPanic2",
    b"rHQPanic3",
    b"rHQPanic4",
    b"rHQPanic5",
    b"rHQPanic6",
];

/// Does a scene int of this name (no closing 0) hold an object's number? The engine's tables (`lPoolRefTab`,
/// `lGlobalStatusReftab`, any "RefTab"), an l<..>Ref<..> name, or one of OBJECT_INTS.
pub fn holds_object(name: &[u8]) -> bool {
    let has = |pat: &[u8]| name.windows(pat.len()).any(|w| w.eq_ignore_ascii_case(pat));
    has(b"reftab") || (name.len() > 1 && name[0] == b'l' && has(b"ref")) || OBJECT_INTS.iter().any(|n| n.eq_ignore_ascii_case(name))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn the_engines_tables_and_l_ref_names_as_before() {
        for n in [&b"lPoolRefTab"[..], b"lGlobalStatusReftab", b"lRRQwBorisRef", b"lRRShRefA"] { assert!(holds_object(n)); }
    }
    #[test]
    fn our_objects_under_other_names() {
        for n in [&b"RR_SmithRef"[..], b"RR_Escorter", b"RR_WaiterB", b"rHQPanic6", b"rr_escorter"] { assert!(holds_object(n)); }
    }
    #[test]
    fn counts_flags_and_times_are_still_restored() {
        for n in [&b"RR_TrespassWarnings"[..], b"RR_SmithOut", b"RR_SmithCursed", b"RR_WaiterChat", b"RR_ChatSet", b"RR_StBodies",
                  b"RR_HuntJoined", b"RR_PoisonCut", b"RR_Escort", b"RR_EscorterX", b"HitmanKnowsOfCIA", b"SafePosition", b"l", b""] {
            assert!(!holds_object(n), "{}", core::str::from_utf8(n).unwrap());
        }
    }
}
