//! What save_state.rs decides: no crate imports, so tools/tests/test_save_state_units.py compiles this file on its own
//! (`rustc --test`). a3-save-state; tasks/notes/a3-save-state.md.
//!
//! 1. Scene bools. The saves keep scene ints and floats only (saves.rs scene_walk); a bool comes back as the fresh level's
//!    constructors set it. save_state.rs mirrors every kept bool that differs from the level's start into a scene int
//!    "RRB_<name>" (0 / 1), which the saves keep; after a load the bools are set back from those ints.
//! 2. C4_1's idol cutscene (LevelControl4_1 +0x1e8 "played", scene ints ShowCutSequence / lHasidol, scene bool
//!    CutSequenceHasPlayed): the chief talks only with that bool set, and the level plays the cutscene again whenever
//!    ShowCutSequence is set and +0x1e8 is not (HitmanDlc 0x0fd00c50).
//! 3. C4_3's plane: its FlyPlane action is shown by a script on 47's Ground (C4_3MissionControl.sdl) that counts the two
//!    targets; the saves do not keep that script, LevelControl4_3's +0x1e0 lab / +0x1e1 drug lord they do.
//! 4. Level-start rolls (C2_1 "Warehouse" 1..3, C1_4 "SafePosition" 1..4): a load restarts the level, which rolls again,
//!    and the saves never held the roll (it equals the level's start value). A mirror int "RR_StRoll_<name>" rides in the saves (RR_St*: always kept);
//!    on a load the fresh level gets the saved roll as it makes its own (save_state.rs).

pub const MAX_KEEP: usize = 32;          // mirrored bools at most (the saves keep 128 changed scene values in all)
pub const NAME_MAX: usize = 47;          // scene value names the saves keep: 47 bytes + NUL
pub const PREFIX: &[u8] = b"RRB_";

/// Bools worth a mirror int. Not LevelControl's death flags ("b" + the dead's object name, one per body, re-objectives.md:
/// read by no script, and the Die native of a load does not set them either), not C3_1's seat marks (guest_mark), not names
/// too long for a mirror.
pub fn keep_bool(name: &[u8]) -> bool {
    if name.is_empty() || name.len() + PREFIX.len() > NAME_MAX { return false; }
    if name.len() >= 2 && name[0] == b'b' && name[1].is_ascii_uppercase() { return false; }
    !guest_mark(name) && !name.contains(&0)
}

/// C3_1's hotel guests (HotelGuest.sdl) mark the chair, shower and swim lane they use: "Chair_01_NN", "Shower_01_NN", "SwimLaneN".
/// A load enters their states again, and the entry takes a NEW one; with the old marks back, those stayed taken for good
/// (nobody held them), more with every load. And 62 names against MAX_KEEP: after 32 different ones DentistQuietDead found
/// no room. The fresh level's constructors free them all, which is right.
fn guest_mark(name: &[u8]) -> bool {
    [&b"Chair_01_"[..], b"Shower_01_", b"SwimLane"].iter()
        .any(|p| name.len() > p.len() && name.starts_with(p) && name[p.len()..].iter().all(|c| c.is_ascii_digit()))
}

/// "RRB_<name>" NUL-terminated; None if it does not fit.
pub fn mirror_name(name: &[u8]) -> Option<[u8; 48]> {
    if !keep_bool(name) { return None; }
    let mut a = [0u8; 48];
    a[..PREFIX.len()].copy_from_slice(PREFIX);
    a[PREFIX.len()..PREFIX.len() + name.len()].copy_from_slice(name);
    Some(a)
}
/// The bool a mirror int stands for, if `int_name` is one (and one still kept: a save can hold seat marks of an older build).
pub fn mirrored_bool(int_name: &[u8]) -> Option<&[u8]> {
    if int_name.len() > PREFIX.len() && int_name.starts_with(PREFIX) && keep_bool(&int_name[PREFIX.len()..]) { Some(&int_name[PREFIX.len()..]) } else { None }
}

/// The mirror int to write for a bool now (Some(value)), or None. `base`: the bool at the level's start (None = it did not
/// exist then: 0). Once a mirror exists it follows the bool both ways; before that only a change from the start makes one.
pub fn mirror_want(v: bool, base: Option<bool>, mirrored: Option<bool>, kept: usize) -> Option<bool> {
    match mirrored {
        Some(m) => if m != v { Some(v) } else { None },
        None => if v != base.unwrap_or(false) && kept < MAX_KEEP { Some(v) } else { None },
    }
}

#[derive(Clone, Copy, Debug, Default)]
pub struct C41 {
    pub lc: bool,              // LevelControl4_1 found
    pub lc_played: bool,       // its +0x1e8
    pub show_cut: i32,         // scene int ShowCutSequence (put back by the saves)
    pub has_idol: i32,         // scene int lHasidol (the level sets it 1 when the idol cutscene starts)
    pub mirrored: bool,        // the save holds RRB_CutSequenceHasPlayed (a save with this fix)
    pub played_now: bool,      // the bool now
}
/// After a load: (set +0x1e8 = 1, set CutSequenceHasPlayed = 1).
/// +0x1e8: the save says the cutscene was asked for (ShowCutSequence) - it played then, and playing it again would hand
/// over an idol 47 no longer carries. The bool: a save without the mirror whose level had started the cutscene (lHasidol):
/// the bodyguard set the bool at its end, the save just could not keep it. A save with the mirror gets its own value back.
pub fn c4_1_after_load(i: &C41) -> (bool, bool) {
    if !i.lc { return (false, false); }
    (!i.lc_played && i.show_cut != 0, !i.mirrored && i.has_idol != 0 && !i.played_now)
}

pub const PLANE_HOLD: f32 = 3.0;
pub const PLANE_RETRY: f32 = 10.0;
pub const PLANE_TRIES: u32 = 2;
#[derive(Clone, Copy, Debug)]
pub struct Plane { pub since: f32, pub last: f32, pub tries: u32 }
impl Plane { pub const NEW: Plane = Plane { since: -1.0, last: -1.0, tries: 0 }; }
/// C4_3: both targets done (LevelControl4_3 +0x1e0 and +0x1e1, kept by the saves) -> show the plane's action, as the
/// mission script does at its count of 2. Twice at most per level copy; the script's own show changes nothing.
pub fn plane_step(s: &mut Plane, lab: bool, lord: bool, now: f32) -> bool {
    if !(lab && lord) { s.since = -1.0; return false; }
    if s.since < 0.0 || now < s.since { s.since = now; }
    if now - s.since < PLANE_HOLD || s.tries >= PLANE_TRIES || (s.last >= 0.0 && now >= s.last && now - s.last < PLANE_RETRY) { return false; }
    s.tries += 1; s.last = now;
    true
}

#[allow(dead_code)]
// RR_St: the saves keep every RR_St* value always (saves.rs scene_capture's first pass). A plain mirror name was
// written in the level's first frame, so the saves' start-value baseline (2 s in, or at a load) held it and no save did.
pub const ROLL_PREFIX: &[u8] = b"RR_StRoll_";
/// (roll, mirror int, highest value): the scene ints a level rolls at its start.
pub const ROLLS: [(&[u8], &[u8], i32); 2] = [(b"Warehouse\0", b"RR_StRoll_Warehouse\0", 3), (b"SafePosition\0", b"RR_StRoll_SafePosition\0", 4)];
pub fn roll_ok(v: i32, max: i32) -> bool { v >= 1 && v <= max }
/// The mirror to write now: the roll when it is one and the mirror says otherwise (a fresh level, or a load whose roll
/// could not be kept: the mirror then follows the level as it is).
pub fn roll_mirror_want(v: i32, mirror: i32, max: i32) -> Option<i32> { if roll_ok(v, max) && v != mirror { Some(v) } else { None } }
/// C1_4_JadeFigure.sdl's four spots (its NativeImport PosBrothel / PosVIP / PosGuardsQuarters / PosStorage = the level's
/// objects 1307 / 1304 / 1305 / 1306), by SafePosition 1..4.
pub const JADE_SPOTS: [&[u8]; 4] = [b"PosBrothel\0", b"PosVIPArea\0", b"PosGuardQuarters\0", b"PosStorageRoom\0"];
pub fn jade_spot(o: i32) -> Option<&'static [u8]> { if roll_ok(o, 4) { Some(JADE_SPOTS[(o - 1) as usize]) } else { None } }

/// C1_4 on a load: armed at the fresh LevelControl1_4's Init when the save holds the safe. The jade's own SetRefPosition
/// (the native called with the jade as its object) gets the saved safe's spot ONCE; any other object's call is left
/// alone. Off after that one answer, when the load ends (also broken off), or after ARM_FRAMES frames.
pub const ARM_FRAMES: u32 = 600;
#[derive(Clone, Copy, Debug)]
pub struct Arm { pub on: bool, pub want: i32, pub frames: u32 }
impl Arm {
    pub const NEW: Arm = Arm { on: false, want: 0, frames: 0 };
    pub fn arm(want: i32) -> Arm { Arm { on: jade_spot(want).is_some(), want, frames: 0 } }
}
/// A SetRefPosition call: Some(saved safe) = put the jade there (and off), None = the call as it was.
pub fn jade_call(a: &mut Arm, is_jade: bool) -> Option<i32> {
    if !a.on || !is_jade { return None; }
    a.on = false;
    Some(a.want)
}
/// A frame: `loading` = the load still runs.
pub fn arm_frame(a: &mut Arm, loading: bool) {
    if !a.on { return; }
    a.frames += 1;
    if !loading || a.frames >= ARM_FRAMES { a.on = false; }
}
/// After the jade was put into safe `pend`, the script writes its own roll into SafePosition: (value to write, done).
/// `now` 0 = not written yet (wait).
pub fn safe_fix(pend: i32, now: i32) -> (Option<i32>, bool) {
    if !roll_ok(pend, 4) { return (None, true); }
    if now == pend { return (None, true); }
    if roll_ok(now, 4) { (Some(pend), false) } else { (None, false) }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn which_bools_are_kept() {
        assert!(keep_bool(b"CutSequenceHasPlayed"));
        assert!(keep_bool(b"DentistQuietDead"));
        assert!(keep_bool(b"bool_like_lowercase"));
        assert!(!keep_bool(b"bFrantz Fuchs"), "a death flag");
        assert!(!keep_bool(b"bTerrorist_Guard_02"));
        assert!(!keep_bool(b""));
        assert!(keep_bool(&[b'x'; 43]));
        assert!(!keep_bool(&[b'x'; 44]), "RRB_ + 44 + NUL would not fit 48");
    }

    /// Every seat mark of C3_1's hotel guests (HotelGuest.sdl's constructor): (stem, digits, how many).
    fn hotel_marks() -> std::vec::Vec<std::string::String> {
        let mut v = std::vec::Vec::new();
        for i in 1..45 { v.push(std::format!("Chair_01_{:02}", i)); }
        for i in 1..15 { v.push(std::format!("Shower_01_{:02}", i)); }
        for i in 1..5 { v.push(std::format!("SwimLane{}", i)); }
        v
    }

    #[test]
    fn hotel_seat_marks_are_not_kept() {
        for n in hotel_marks() {
            assert!(!keep_bool(n.as_bytes()), "{}: its guest takes a new one after a load, the old one would stay taken", n);
            let m = std::format!("RRB_{}", n);
            assert_eq!(mirrored_bool(m.as_bytes()), None, "{}: a save that holds one already does not bring it back", m);
        }
        for n in ["DentistQuietDead", "CutSequenceHasPlayed", "HasTalkedToHitman", "CutSequenceIsPossible", "HitmanHasIdol", "ApproachingHitman", "Escaped"] {
            assert!(keep_bool(n.as_bytes()), "{}", n);
        }
        assert!(keep_bool(b"Chair_01_Broken")); assert!(keep_bool(b"SwimLane")); assert!(keep_bool(b"SwimLanes1"));
    }

    #[test]
    fn a_busy_hotel_leaves_room_for_the_dentist() {
        let mut kept = 0;                                        // every chair and shower used once, then the quiet death
        for n in hotel_marks() { if keep_bool(n.as_bytes()) && mirror_want(true, Some(false), None, kept).is_some() { kept += 1; } }
        assert!(keep_bool(b"DentistQuietDead"));
        assert_eq!(mirror_want(true, Some(false), None, kept), Some(true), "{} marks kept: no room left", kept);
    }

    #[test]
    fn mirror_names() {
        let m = mirror_name(b"CutSequenceHasPlayed").unwrap();
        assert_eq!(&m[..25], b"RRB_CutSequenceHasPlayed\0");
        assert_eq!(mirrored_bool(b"RRB_CutSequenceHasPlayed"), Some(&b"CutSequenceHasPlayed"[..]));
        assert_eq!(mirrored_bool(b"RRB_"), None);
        assert_eq!(mirrored_bool(b"RRbridge"), None);
        assert_eq!(mirrored_bool(b"RR_BombState"), None);
        assert!(mirror_name(b"bGuard").is_none());
    }

    #[test]
    fn mirror_follows_a_change_from_the_start() {
        assert_eq!(mirror_want(false, Some(false), None, 0), None, "as at the start: nothing (old saves load the same)");
        assert_eq!(mirror_want(true, Some(false), None, 0), Some(true));
        assert_eq!(mirror_want(false, Some(true), None, 0), Some(false), "cleared since the start (CutSequenceIsPossible)");
        assert_eq!(mirror_want(true, None, None, 0), Some(true), "a bool made later");
        assert_eq!(mirror_want(false, None, None, 0), None);
        assert_eq!(mirror_want(false, Some(false), Some(true), 5), Some(false), "a mirror follows back");
        assert_eq!(mirror_want(true, Some(false), Some(true), 5), None);
        assert_eq!(mirror_want(true, Some(false), None, MAX_KEEP), None, "full");
        assert_eq!(mirror_want(false, Some(false), Some(true), MAX_KEEP), Some(false), "an existing mirror still follows");
    }

    #[test]
    fn c4_1_after_a_load() {
        let base = C41 { lc: true, ..Default::default() };
        assert_eq!(c4_1_after_load(&base), (false, false), "before the idol: nothing");
        // old save after the cutscene: ShowCutSequence 1, lHasidol 1, no mirror
        let old = C41 { show_cut: 1, has_idol: 1, ..base };
        assert_eq!(c4_1_after_load(&old), (true, true));
        // new save after the cutscene: the mirror put the bool back already
        let new = C41 { show_cut: 1, has_idol: 1, mirrored: true, played_now: true, ..base };
        assert_eq!(c4_1_after_load(&new), (true, false));
        // a guard saw the idol (ShowCutSequence 1) but the level had not started the cutscene: it plays after the load
        // too? No: ShowCutSequence and +0x1e8 are set in the same tick (0x0fd00c50), so a save sees both or neither.
        assert_eq!(c4_1_after_load(&C41 { show_cut: 1, lc_played: true, ..base }), (false, false));
        assert_eq!(c4_1_after_load(&C41 { lc: false, ..old }), (false, false), "not C4_1");
        // a new save whose bool was saved 0 (mirror exists with 0) keeps 0
        assert_eq!(c4_1_after_load(&C41 { has_idol: 1, mirrored: true, ..base }), (false, false));
    }

    #[test]
    fn plane() {
        let mut s = Plane::NEW;
        assert!(!plane_step(&mut s, true, false, 0.0));
        assert!(!plane_step(&mut s, false, true, 1.0));
        assert!(!plane_step(&mut s, true, true, 2.0));
        assert!(!plane_step(&mut s, true, true, 4.9));
        assert!(plane_step(&mut s, true, true, 5.0), "after PLANE_HOLD");
        assert!(!plane_step(&mut s, true, true, 6.0));
        assert!(plane_step(&mut s, true, true, 15.0), "once more 10 s later");
        for k in 0..100 { assert!(!plane_step(&mut s, true, true, 16.0 + k as f32)); }
    }

    #[test]
    fn rolls() {
        assert_eq!(jade_spot(1), Some(&b"PosBrothel\0"[..]));
        assert_eq!(jade_spot(2), Some(&b"PosVIPArea\0"[..]), "VIP = 2 (C1_4_JadeFigure.sdl, C1_4_Safe.sdl SafeDoor01_04)");
        assert_eq!(jade_spot(4), Some(&b"PosStorageRoom\0"[..]));
        assert_eq!(jade_spot(0), None); assert_eq!(jade_spot(5), None);
        assert_eq!(roll_mirror_want(2, 0, 3), Some(2), "a fresh level: the mirror is made");
        assert_eq!(roll_mirror_want(2, 2, 3), None);
        assert_eq!(roll_mirror_want(3, 1, 3), Some(3), "a load that could not keep the roll: the mirror follows the level");
        assert_eq!(roll_mirror_want(0, 0, 3), None, "not this level / not rolled yet");
        assert_eq!(roll_mirror_want(4, 0, 3), None, "no warehouse 4");
        assert_eq!(roll_mirror_want(4, 0, 4), Some(4));
        for (n, m, _) in ROLLS.iter() { assert_eq!(n[n.len() - 1], 0); let k = ROLL_PREFIX.len(); assert_eq!(&m[..k], ROLL_PREFIX); assert_eq!(&m[k..], *n); }
    }

    #[test]
    fn jade_arm() {
        let mut a = Arm::arm(3);
        assert!(a.on);
        assert_eq!(jade_call(&mut a, false), None, "another object's SetRefPosition: untouched");
        assert!(a.on);
        assert_eq!(jade_call(&mut a, true), Some(3), "the jade: the saved safe");
        assert!(!a.on);
        assert_eq!(jade_call(&mut a, true), None, "exactly one answer");
        // the jade never rolls: the load ends (or is broken off), or the frames run out
        let mut a = Arm::arm(1);
        arm_frame(&mut a, true); assert!(a.on);
        arm_frame(&mut a, false); assert!(!a.on);
        assert_eq!(jade_call(&mut a, true), None);
        let mut a = Arm::arm(1);
        for _ in 0..ARM_FRAMES - 1 { arm_frame(&mut a, true); }
        assert!(a.on); arm_frame(&mut a, true); assert!(!a.on, "frames");
        assert!(!Arm::arm(0).on, "no saved roll"); assert!(!Arm::arm(5).on);
    }

    #[test]
    fn safe_int_after_the_jade() {
        assert_eq!(safe_fix(3, 0), (None, false), "the script has not written yet");
        assert_eq!(safe_fix(3, 1), (Some(3), false), "its own roll: write the saved one");
        assert_eq!(safe_fix(3, 3), (None, true));
        assert_eq!(safe_fix(0, 2), (None, true), "nothing pending");
    }
}
