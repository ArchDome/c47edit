//! c47turn: UNLOCKED camera mode (free orbit around 47, like Blood Money). The mode itself is picked in c47menu
//! (CameraModeKey, c47menu.ini) and read here from c47menu's export `c47menu_cam` ([0] mode 0 classic / 1 unlocked,
//! [1] view: 0 classic, 1 over the shoulder, 2 first person).
//!
//! How (same follow-camera hook as the fibre-wire free camera, HitmanDlc 0xfce7259): the follow camera builds its
//! whole orbit from 47's matrix, so rotating that matrix copy about world Y by ORB puts the camera ORB further round
//! 47 (walls are still checked on the rotated orbit). The mode keeps the camera's own heading CH in world space:
//!   - mouse X turns CH (same scale and direction as 47's own mouse turn: 0.032 deg/px at mouse speed 4);
//!   - ORB = 47's heading - CH, every camera frame - so when 47 turns, the camera stays where it looks;
//!   - 47's input handler (hook 0xfdf118b, sprint_fix): mouse turns are dropped (bits 0x20/0x40 with a turn amount
//!     hero+0x2e59 other than the 1.0 the turn KEYS write), so the mouse moves only the camera; while a movement
//!     key is held (state & 0x1f) 47 is turned towards the camera's heading through the same turn bits (1.0 = 5 deg
//!     per input frame, linear; at most ALIGN_MAX units a frame, half the gap each frame) - W walks "into the
//!     screen", A/D strafe and S backs up relative to the camera, like Blood Money.
//! Leaving the mode (or first person) eases ORB back to 0: the camera swings behind 47 again (x0.85 a frame).
//!
//! FREE LOOK ([Camera] FreeLook=1, playtest 004: "the mouse always moves the camera, never waits for 47's body"),
//! in the CLASSIC mode and in first person: the camera heading CH belongs to the mouse there too, and 47 is turned
//! towards it (the whole gap ORB, at most FOLLOW_MAX a frame) whenever his input runs - instead of the mouse turning
//! 47 and the camera following his body. Why: stock, the mouse reaches the view only through 47's yaw, and that turn
//! is lost whenever he can't take it - his input handler is off during actions (player vfunc 0x6a8 / 0x6ac counter
//! hero+0x8a6; the handler still consumes the mouse), the picker (player vfunc 0x8d8 = 0xfdeae00, the only place the
//! turn hero+0x2e59 becomes a yaw) is skipped while vfunc 0x900 reports a special move (bit 0x20000) or applies
//! no turn while Falling (0x2000), animation-driven root motion (vfunc 0x4dc) replaces it - so the camera waited
//! for the body. In bullet time (SlowMotion, sysinterface +0x398d = 0.1) 47's turn runs in game time too, while the
//! first-person pitch (c47menu) reads the mouse directly: left / right was much slower than up / down. CH is moved
//! by the raw mouse every camera frame, in real time, whatever 47 does; the turn KEYS still turn 47 and the camera
//! turns with him; a jump of his heading (> JUMP a frame: teleport, checkpoint, new level) moves CH along.
use crate::*;

static mut MENU_CAM: usize = 0;                        // address of c47menu's c47menu_cam export (0 = not found yet)
static mut MENU_TRIES: u32 = 0;
pub(crate) static mut ORB: f32 = 0.0;                  // radians: camera yaw offset from 47 (as GC_YAW)
static mut CH: f32 = 0.0;                              // camera heading in world space (unlocked mode)
static mut ACTIVE: bool = false;                       // unlocked and not first person, this camera frame
pub(crate) static mut ORB_ON: bool = true;             // c47turn.ini [Camera] Unlocked (missing = 1)
const ALIGN_MAX: f64 = 3.0;                            // turn units (5 deg) per input frame while aligning
pub(crate) static mut FREE_LOOK: bool = true;          // c47turn.ini [Camera] FreeLook (missing = 1)
static mut FOLLOW: bool = false;                       // this camera frame: free look (classic mode / first person)
static mut KEY_TURN: u32 = 0;                          // camera frames left in which 47's turn also turns CH (turn keys)
static mut LAST_HH: f32 = 0.0;                         // 47's heading at the last camera frame
static mut LAST_HERO: usize = 0;
static mut HH_OFFS: f32 = 0.0;                         // camera's copy of 47's heading - his own (+0x8c4), last frame

/// 47's own heading (his matrix at hero+0x8c4, row 0 - as the tests' hero_yaw).
unsafe fn live_heading(hero: usize) -> f32 {
    let m = (hero + 0x8c4) as *const f32;
    atan2(m.add(2).read_unaligned(), m.read_unaligned())
}
const FOLLOW_MAX: f64 = 6.0;                           // turn units (30 deg) per input frame while following
const JUMP: f32 = 0.785_4;                             // 45 deg in one camera frame = moved by the game, not turned
const DEG: f32 = 0.017_453_292;

/// Exported for tests: [0] mode seen, [1] view seen, [2] ORB (f32 degrees), [3] mouse turns dropped,
/// [4] align turns requested, [5] camera frames in unlocked mode, [6] 47's heading (f32 degrees),
/// [7] camera heading CH (f32 degrees), [8] free-look camera frames, [9] free-look turns requested,
/// [10] free-look mouse turns dropped, [11] heading jumps followed.
#[no_mangle]
pub static mut c47turn_cam: [u32; 12] = [0; 12];

fn atan2(y: f32, x: f32) -> f32 {
    let mut r: f32 = 0.0;
    unsafe {
        core::arch::asm!("fld dword ptr [{y}]", "fld dword ptr [{x}]", "fpatan", "fstp dword ptr [{r}]",
            y = in(reg) &y, x = in(reg) &x, r = in(reg) &mut r,
            out("st(0)") _, out("st(1)") _, options(nostack));
    }
    r
}

/// (mode, view) from c47menu; (0, 0) while c47menu isn't loaded.
unsafe fn menu_cam() -> (u32, u32) {
    if MENU_CAM == 0 {
        if MENU_TRIES % 120 == 0 { MENU_CAM = export(module(b"c47menu.asi"), b"c47menu_cam"); }
        MENU_TRIES = MENU_TRIES.wrapping_add(1);
        if MENU_CAM == 0 { return (0, 0); }
    }
    let p = MENU_CAM as *const u32;
    (p.read_volatile(), p.add(1).read_volatile())
}

/// Game thread, every follow-camera update (from garrote_cam), 47's matrix at m (3x3, rows; row 0 = forward).
/// Returns the extra yaw (radians) the hook rotates the matrix by.
pub(crate) unsafe fn orbit_frame(hero: usize, m: *const f32, mouse: f32, prev: f32, have_prev: bool, speed: f32) -> f32 {
    let dbg = core::ptr::addr_of_mut!(c47turn_cam) as *mut u32;
    let (mode, view) = menu_cam();
    *dbg = mode; *dbg.add(1) = view;
    let hh = atan2(*m.add(2), *m);                      // 47's heading (rotating by a lowers it by a)
    let fresh = hero != LAST_HERO;                      // first frame / new level: start behind 47
    let moved = wrap_pi(hh - LAST_HH);
    LAST_HERO = hero; LAST_HH = hh;
    HH_OFFS = wrap_pi(hh - live_heading(hero));
    ACTIVE = ORB_ON && mode == 1 && view != 2;
    FOLLOW = FREE_LOOK && !ACTIVE;
    if FOLLOW {
        *dbg.add(8) = (*dbg.add(8)).wrapping_add(1);
        if fresh { CH = hh; ORB = 0.0; }
        else {
            let d = prev - mouse;                       // same sign and scale as 47's own mouse turn (0xfdf106a)
            if have_prev && d == d && d.abs() < 5000.0 { CH = wrap_pi(CH + d * speed * 0.1 * DEG); }
            if KEY_TURN > 0 { KEY_TURN -= 1; CH = wrap_pi(CH + moved); }
            else if moved.abs() > JUMP { CH = wrap_pi(CH + moved); *dbg.add(11) = (*dbg.add(11)).wrapping_add(1); }
        }
        ORB = wrap_pi(hh - CH);
    } else if ACTIVE {
        *dbg.add(5) = (*dbg.add(5)).wrapping_add(1);
        let d = prev - mouse;                           // same sign as 47's own turn (0xfdf106a)
        if have_prev && d == d { CH = wrap_pi(CH + d * speed * 0.1 * DEG); }
        ORB = wrap_pi(hh - CH);
    } else {
        if ORB != 0.0 { ORB *= 0.85; if ORB.abs() < 0.002 { ORB = 0.0; } }
        CH = wrap_pi(hh - ORB);                         // so switching on keeps the current view
    }
    *dbg.add(2) = (ORB / DEG).to_bits(); *dbg.add(6) = (hh / DEG).to_bits(); *dbg.add(7) = (CH / DEG).to_bits();
    ORB
}

/// Game thread, 47's input handler after it wrote this frame's state word (from sprint_fix).
pub(crate) unsafe fn orbit_input(hero: usize) {
    if FOLLOW { follow_input(hero); return; }
    if !ACTIVE { return; }
    let dbg = core::ptr::addr_of_mut!(c47turn_cam) as *mut u32;
    let p = (hero + 0x3034) as *mut u32;
    let t = (hero + 0x2e59) as *mut f64;
    let mut st = p.read_unaligned();
    if st & 0x60 != 0 && t.read_unaligned() != 1.0 {   // a mouse turn (the turn keys write exactly 1.0): camera only
        st &= !0x60; t.write_unaligned(0.0);
        *dbg.add(3) = (*dbg.add(3)).wrapping_add(1);
    }
    if st & 0x1f != 0 && st & 0x60 == 0 && st & 0x0800_0000 == 0 {   // moving, no turn key, not strangling: face the camera
        let units = (ORB / DEG) as f64 / 5.0 * 0.5;
        let u = if units > ALIGN_MAX { ALIGN_MAX } else if units < -ALIGN_MAX { -ALIGN_MAX } else { units };
        if u > 0.02 || u < -0.02 {
            st |= if u > 0.0 { 0x40 } else { 0x20 };
            t.write_unaligned(if u > 0.0 { u } else { -u });
            *dbg.add(4) = (*dbg.add(4)).wrapping_add(1);
        }
    }
    p.write_unaligned(st);
}

/// Free look, from 47's input handler: his mouse turn is dropped (the mouse already turned the camera) and he is
/// turned towards the camera's heading instead - standing or moving, so the classic view still turns 47 with the
/// mouse, just never waits for him. Turn keys (exactly 1.0 in hero+0x2e59) turn him and, for the next frames, CH with
/// him. Not while strangling (the garrote's own animation; the camera looks round freely, he turns afterwards).
unsafe fn follow_input(hero: usize) {
    let dbg = core::ptr::addr_of_mut!(c47turn_cam) as *mut u32;
    let p = (hero + 0x3034) as *mut u32;
    let t = (hero + 0x2e59) as *mut f64;
    let mut st = p.read_unaligned();
    if st & 0x60 != 0 {
        if t.read_unaligned() != 1.0 { st &= !0x60; t.write_unaligned(0.0); *dbg.add(10) = (*dbg.add(10)).wrapping_add(1); }
        else { KEY_TURN = 3; }
    }
    if st & 0x60 == 0 && st & 0x0800_0000 == 0 {
        // the gap from his LIVE heading (the camera frame's ORB can be stale: frames where the camera doesn't update
        // while his input runs made him spin round - seen after input was switched back on)
        let gap = wrap_pi(live_heading(hero) + HH_OFFS - CH);
        let units = (gap / DEG) as f64 / 5.0;
        let u = if units > FOLLOW_MAX { FOLLOW_MAX } else if units < -FOLLOW_MAX { -FOLLOW_MAX } else { units };
        if u > 0.002 || u < -0.002 {
            st |= if u > 0.0 { 0x40 } else { 0x20 };
            t.write_unaligned(if u > 0.0 { u } else { -u });
            *dbg.add(9) = (*dbg.add(9)).wrapping_add(1);
        }
    }
    p.write_unaligned(st);
}

/// Free look is on this camera frame (the garrote's own free camera then stays out of the way).
pub(crate) unsafe fn following() -> bool { FOLLOW }
