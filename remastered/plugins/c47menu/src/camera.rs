//! c47menu: camera modes and distance, first-person turn speed, mouse control kept on, scope wheel zoom
//! (playtest 003, 2026-11-30). See tasks/FIXES.md "Camera / view".
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicU64, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- modes + distance
// CameraModeKey toggles CLASSIC (the stock camera, locked behind 47) / UNLOCKED (the mouse orbits the camera round
// 47 - Blood Money style; the orbit itself is c47turn's camera.rs, which reads `c47menu_cam`). CameraDistanceKey
// cycles the follow distance of the classic / unlocked view through CameraDistances (cm; the stock 150 first). The
// follow camera eases to the distance written into the two immediates FP_SITES (first_person.rs) and does its own
// wall check on it, so a far camera still stops in front of walls.
pub(crate) static CAM_MODE_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CAM_FREE_KEY: AtomicUsize = AtomicUsize::new(0);          // F3: the unlocked orbit camera on / off (owner's ideas inbox 2026-12-03)
pub(crate) static CAM_DIST_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut CAM_DISTS: [f32; 4] = [150.0, 250.0, 400.0, 0.0];
pub(crate) static mut CAM_NDIST: usize = 3;
pub(crate) static mut CAM_DIST_I: usize = 0;

/// Read by c47turn and tests: [0] mode (0 classic, 1 unlocked), [1] view (FP_ON: 0 classic, 1 over the shoulder,
/// 2 first person), [2] distance index, [3] distance (f32 cm), [4] first-person mouse moves scaled,
/// [5] scope: binocular frames, [6] scope: sniper frames, [7] scope: wheel zooms applied, [8] the scope camera object,
/// [11] scope: whole wheel notches seen, [12] binoculars: wheel zooms ended at the zoom limit.
#[no_mangle]
pub static mut c47menu_cam: [u32; 15] = [0; 15];

pub(crate) unsafe fn cam_slot(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_cam) as *mut u32).add(i) }

/// Worker, at start (after the FirstPerson set-up). gpi / gps = GetPrivateProfileIntA / StringA.
pub(crate) unsafe fn cam_init(gpi: usize, gps: usize) {
    if gpi == 0 { return; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let int = |k: &[u8], d: i32| f(b"Menu\0".as_ptr(), k.as_ptr(), d, ini) as i32;
    FP_KEY.store(int(b"FirstPersonKey\0", 0x70) as usize & 0xff, SeqCst);             // F1
    CAM_MODE_KEY.store(int(b"CameraModeKey\0", 0x71) as usize & 0xff, SeqCst);        // F2
    CAM_FREE_KEY.store(int(b"CameraUnlockKey\0", 0x72) as usize & 0xff, SeqCst);       // F3 (0 = off)
    CAM_DIST_KEY.store(int(b"CameraDistanceKey\0", 0x56) as usize & 0xff, SeqCst);    // V
    SHOULDER_KEY.store(int(b"ShoulderSwapKey\0", 0x48) as usize & 0xff, SeqCst);      // H
    INV_KEY.store(int(b"LaptopInventoryKey\0", 0x49) as usize & 0xff, SeqCst);        // I
    *cam_slot(0) = (int(b"CameraMode\0", 0) == 1) as u32;          // the unlocked orbit (c47turn), ini only now
    // over the shoulder, close = the ShoulderDistance / ShoulderSide / ShoulderDrop the view had (lib.rs)
    OTS[0].0 = VIEWS[1].0; OTS[0].1 = VIEWS[1].2; OTS_DROP = VIEWS[1].3;
    if gps != 0 {
        let g: unsafe extern "system" fn(*const u8, *const u8, *const u8, *mut u8, u32, *const u8) -> u32 =
            core::mem::transmute(gps);
        let list = |key: &[u8], def: &[u8], lo: u32, hi: u32| -> ([f32; 3], usize) {
            let mut buf = [0u8; 64];
            g(b"Menu\0".as_ptr(), key.as_ptr(), def.as_ptr(), buf.as_mut_ptr(), 63, ini);
            let (mut out, mut n, mut v, mut any) = ([0f32; 3], 0usize, 0u32, false);
            for &c in buf.iter() {
                if c >= b'0' && c <= b'9' { v = v * 10 + (c - b'0') as u32; any = true; }
                else if c == b',' || c == 0 {
                    if any && n < 3 && v >= lo && v <= hi { out[n] = v as f32; n += 1; }
                    v = 0; any = false;
                    if c == 0 { break; }
                }
            }
            (out, n)
        };
        let (d, n) = list(b"CameraDistances\0", b"150,260,420\0", 50, 1500);
        if n > 0 { for i in 0..n { CAM_DISTS[i] = d[i]; } CAM_NDIST = n; }
        let (d, n) = list(b"ShoulderDistances\0", b"0,200,380\0", 0, 1500);      // 0 = ShoulderDistance
        for i in 0..n { if d[i] >= 50.0 { OTS[i].0 = d[i]; } }
        let (d, n) = list(b"ShoulderOffsets\0", b"0,42,48\0", 0, 200);           // 0 = ShoulderSide
        for i in 0..n { if d[i] > 0.0 { OTS[i].1 = d[i]; } }
    }
    while CAM_NDIST < 3 { CAM_DISTS[CAM_NDIST] = CAM_DISTS[CAM_NDIST - 1]; CAM_NDIST += 1; }
    let i = int(b"CameraDistance\0", 0);
    CAM_DIST_I = if (0..3).contains(&i) { i as usize } else { 0 };
    let m = int(b"ThirdPersonMode\0", 1);                          // classic centred by default, as in 006 (owner)
    TP_MODE = if (0..3).contains(&m) { m as usize } else { 1 };
    SH_RIGHT = int(b"ShoulderRight\0", 1) != 0;
    KEEP_MOUSE = int(b"KeepMouseControl\0", 1) != 0;
    let ts = int(b"FirstPersonTurnSpeed\0", 8);
    FP_TURN = if ts > 0 && ts <= 100 { ts as f32 / 100.0 } else { 0.0 };
    mt_scans(); tank_init();
    cam_apply(true);        // the mode's view with its distance, and the camera hook on (KeepMouseControl)
}

// ---------------------------------------------------------------- camera keys (tasks/SPEC_CAMERA_MODES.md, 007)
// F1 = first person on / off (back to the third-person mode, distance and shoulder it left), F2 = the third-person
// mode (classic centred at start, ini ThirdPersonMode=1): over the shoulder -> classic centred -> cinematic (the classic view + tank controls: A / D turn 47; the
// level's own trigger cameras - StaticActivationCamera, switched on by the level's Activate messages - take over
// where they exist, as in the stock game) -> over the shoulder. V = close / medium / far in both framed modes
// (far: all of 47 with room around him), H = the other shoulder (slides ~110 ms; from classic: over the shoulder on
// the other side), I = the laptop (the stock ShowLaptop key, which F1 was). All rebindable: [Menu] FirstPersonKey,
// CameraModeKey, CameraDistanceKey, ShoulderSwapKey, LaptopInventoryKey (and the Item keys panel, options.rs).
pub(crate) static FP_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static SHOULDER_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static INV_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut TP_MODE: usize = 1;                          // 0 over the shoulder, 1 classic centred, 2 cinematic
pub(crate) static mut SH_RIGHT: bool = true;
/// Over the shoulder per distance: (follow distance, side, lift) cm; ShoulderDrop (VIEWS[1].3 at start) minus lift.
/// The view direction is set before the offset, so a LOWER camera puts 47 higher in the frame: medium / far are
/// lowered (negative lift) to keep room under his shoes (camera_keys_far.png).
pub(crate) static mut OTS: [(f32, f32, f32); 3] = [(110.0, 35.0, 0.0), (200.0, 42.0, -8.0), (380.0, 48.0, -20.0)];
pub(crate) static mut OTS_DROP: f32 = 40.0;
pub(crate) static mut CLS_LIFT: [f32; 3] = [0.0, -8.0, -30.0];
static mut SIDE_CUR: f32 = 35.0;
static mut SIDE_TGT: f32 = 35.0;
static mut CAM_TICK_AT: u32 = 0;

/// The third-person view of the current mode, distance and shoulder (`snap`: no shoulder slide).
pub(crate) unsafe fn cam_apply(snap: bool) {
    let d = CAM_DIST_I.min(2);
    if TP_MODE == 0 {
        let (dist, side, lift) = OTS[d];
        SIDE_TGT = if SH_RIGHT { side } else { -side };
        if snap || FP_ON.load(SeqCst) != 1 { SIDE_CUR = SIDE_TGT; }
        VIEWS[1] = (dist, 0.0, SIDE_CUR, OTS_DROP - lift);
        fp_set(1);
    } else {
        VIEWS[0] = (CAM_DISTS[d.min(CAM_NDIST - 1)], 0.0, 0.0, -CLS_LIFT[d]);
        fp_set(0);
    }
    if TP_MODE != 2 { tank_release(); }
    *cam_slot(2) = d as u32; *cam_slot(3) = (if TP_MODE == 0 { VIEWS[1].0 } else { VIEWS[0].0 }).to_bits();
    *cam_slot(9) = TP_MODE as u32 | (SH_RIGHT as u32) << 8;
}

// Third-person recoil (playtest 031: "recoil only active in first person"). The third-person aim has no vertical
// control, so each of 47's shots kicks the CAMERA instead: it rises by distance x tan(RC_DEG x difficulty factor) -
// the view tilts up, 47 drops in the frame - and settles back (tau 120 ms). First person keeps its pitch kick.
static mut RC3_SEEN: usize = usize::MAX;
static mut RC3_DEG: f32 = 0.0;                                      // current kick, degrees
/// Tests: [0] third-person kicks applied, [1] current camera rise (cm).
#[no_mangle]
pub static mut c47menu_recoil3: [f32; 2] = [0.0; 2];

unsafe fn rc3_tick(dt_ms: f32) {
    let third = !FP_DATA.is_null() && FP_ON.load(SeqCst) != 2;
    let shots = crate::shot::SHOT_HERO.load(SeqCst);
    if RC3_SEEN == usize::MAX || !third { RC3_SEEN = shots; }
    let n = shots.wrapping_sub(RC3_SEEN).min(4); RC3_SEEN = shots;
    if !third || !crate::first_person::RC_ON { if RC3_DEG != 0.0 && !FP_DATA.is_null() { RC3_DEG = 0.0; rc3_apply(); } return; }
    if n > 0 {
        let f = match crate::respawn::RP_DIFF.load(SeqCst) { 0 => 0.5, 2 => 1.5, _ => 1.0 };
        RC3_DEG = (RC3_DEG + crate::first_person::RC_DEG * f * n as f32).min(8.0);
        c47menu_recoil3[0] += n as f32;
    } else if RC3_DEG == 0.0 { return; }
    else { RC3_DEG *= expf(-dt_ms / 120.0); if RC3_DEG < 0.02 { RC3_DEG = 0.0; } }
    rc3_apply();
}
unsafe fn rc3_apply() {
    let v = VIEWS[(FP_ON.load(SeqCst)).min(1)];
    let up = v.0 * RC3_DEG * 0.017453;
    *FP_DATA.add(1) = (v.3 - up).to_bits();
    c47menu_recoil3[1] = up;
}

/// Worker, every ~10 ms: the shoulder slide (exponential, tau 45 ms ~ 110 ms to settle).
pub(crate) unsafe fn cam_tick(now: u32) {
    let dt_ms = (now.wrapping_sub(CAM_TICK_AT) as f32).min(100.0); CAM_TICK_AT = now;
    rc3_tick(dt_ms);
    if FP_DATA.is_null() || FP_ON.load(SeqCst) != 1 || SIDE_CUR == SIDE_TGT { return; }
    let k = 1.0 - expf(-dt_ms / 45.0);
    SIDE_CUR += (SIDE_TGT - SIDE_CUR) * k;
    if (SIDE_TGT - SIDE_CUR).abs() < 0.3 { SIDE_CUR = SIDE_TGT; }
    VIEWS[1].2 = SIDE_CUR;
    *FP_DATA.add(3) = SIDE_CUR.to_bits();
    *cam_slot(10) = SIDE_CUR.to_bits();
}
fn expf(x: f32) -> f32 {                                            // e^x for x in [-10, 0] (no libm)
    let x = if x < -10.0 { -10.0 } else { x };
    let mut t = 1.0f32; let mut s = 1.0f32;
    let y = x / 8.0;
    for i in 1..8 { t *= y / i as f32; s += t; }
    let s2 = s * s; let s4 = s2 * s2; s4 * s4
}

/// Window hook, key down (first press) in a mission: the camera keys. True = taken.
pub(crate) unsafe fn cam_key(h: usize, wp: usize) -> bool {
    if FP_READY.load(SeqCst) != 1 || wp == 0 { return false; }
    let fp = FP_ON.load(SeqCst) == 2;
    if wp == FP_KEY.load(SeqCst) {
        if fp { cam_apply(true); } else { tank_release(); fp_set(2); }   // no "First person" text (playtest 005)
        return true;
    }
    if wp == CAM_MODE_KEY.load(SeqCst) {
        if !fp { TP_MODE = (TP_MODE + 1) % 3; }                  // first person: back to the mode it left
        cam_apply(true);                                          // no status text (playtest 015)
        return true;
    }
    if wp == CAM_FREE_KEY.load(SeqCst) {                          // F3: the mouse orbits 47 (c47turn reads c47menu_cam[0])
        if fp { return true; }
        let on = *cam_slot(0) == 0;
        *cam_slot(0) = on as u32;                                 // no status text (playtest 015)
        return true;
    }
    if wp == CAM_DIST_KEY.load(SeqCst) {
        if !fp { CAM_DIST_I = (CAM_DIST_I + 1) % 3; }
        cam_apply(false);                                         // no status text (playtest 015)
        return true;
    }
    if wp == SHOULDER_KEY.load(SeqCst) {
        if fp || TP_MODE == 2 { return true; }                   // no-op there (spec 2.1)
        SH_RIGHT = !SH_RIGHT;
        let snap = TP_MODE != 0;
        TP_MODE = 0;
        cam_apply(snap);
        return true;
    }
    if wp == INV_KEY.load(SeqCst) {                               // the laptop: the game's ShowLaptop key, by scan code
        if let Some(nv) = &NAV {
            let sc = SCAN[11] as isize;                           // pad_game.rs LAPTOP: read from Hitman.cfg
            (nv.post.unwrap())(h, 0x0100, 0, 1 | (sc << 16) | PAD_TAG);
            (nv.post.unwrap())(h, 0x0101, 0, 1 | (sc << 16) | (3 << 30) | PAD_TAG);
        }
        return true;
    }
    false
}

/// Game thread (pad_message): the controller's camera buttons (owner 2026-12-16; pad_game.rs posts them). The same
/// state the keys change (CAM_DIST_I / fp_set = V / F1, c47menu_cam[0] = F3, TP_MODE / SH_RIGHT = F2 / H):
///   0 cycle  - close -> medium -> far -> first person -> close (third person in the mode / side it had)
///   1 unlock - the unlocked orbit camera on / off (not in first person, like F3)
///   2 side   - left shoulder -> right shoulder -> centred (classic) -> left (not in first person, like H)
static CAM_PAD_DBG: AtomicUsize = AtomicUsize::new(0);
/// Test export: camera operations the game thread took (cam_pad), a byte per op (cycle, unlock, side) | refused << 24.
#[no_mangle]
pub extern "system" fn c47menu_campad() -> usize { CAM_PAD_DBG.load(SeqCst) }
pub(crate) unsafe fn cam_pad(op: usize) {
    if FP_READY.load(SeqCst) != 1 || CONSOLE.load(SeqCst) != 0 || laptop_up()
        || !matches!(&NAV, Some(nv) if pointer(nv).is_none()) { CAM_PAD_DBG.fetch_add(1 << 24, SeqCst); return; }   // a menu is up
    if op < 3 { CAM_PAD_DBG.fetch_add(1 << (8 * op), SeqCst); }
    let fp = FP_ON.load(SeqCst) == 2;
    match op {
        0 => {
            if fp { CAM_DIST_I = 0; cam_apply(true); }
            else if CAM_DIST_I < 2 { CAM_DIST_I += 1; cam_apply(false); }
            else { tank_release(); fp_set(2); }
        }
        1 => { if !fp { *cam_slot(0) = (*cam_slot(0) == 0) as u32; } }
        2 => {
            if fp { return; }
            if TP_MODE == 0 && !SH_RIGHT { SH_RIGHT = true; cam_apply(false); }        // left -> right (slides)
            else if TP_MODE == 0 { TP_MODE = 1; cam_apply(true); }                    // right -> centred
            else { TP_MODE = 0; SH_RIGHT = false; cam_apply(true); }                  // centred / cinematic -> left
        }
        _ => {}
    }
}

// ---------------------------------------------------------------- cinematic mode: tank controls
// A / D (the game's WalkLeft / WalkRight keys, by scan code from Hitman.cfg) turn 47 instead of side-stepping: the
// game's own TurnLeft / TurnRight keys are posted in their place (mouse_turn.rs's scan codes), down with the key, up
// with it. W / S already walk along 47's heading in this game.
static TANK_HELD: AtomicUsize = AtomicUsize::new(0);                // bits 1 left, 2 right
static TANK_HWND: AtomicUsize = AtomicUsize::new(0);
static TANK_SC: [AtomicUsize; 2] = [AtomicUsize::new(30), AtomicUsize::new(32)];   // WalkLeft / WalkRight scan codes
pub(crate) static TANK_POSTS: AtomicUsize = AtomicUsize::new(0);

pub(crate) unsafe fn tank_init() {
    for (i, a) in [&b"\"WalkLeft\""[..], b"\"WalkRight\""].iter().enumerate() {
        let sc = cfg_scan(a);
        if sc > 0 { TANK_SC[i].store(sc & 0xff, SeqCst); }
    }
}

/// Window hook: A / D in cinematic mode. Some = taken.
pub(crate) unsafe fn tank_msg(h: usize, msg: u32, lp: isize) -> Option<isize> {
    if msg != 0x0100 && msg != 0x0101 { return None; }
    if lp & PAD_TAG != 0 && TP_MODE != 2 { return None; }
    let sc = ((lp >> 16) & 0xff) as usize;
    let side = if sc == TANK_SC[0].load(SeqCst) { 0 } else if sc == TANK_SC[1].load(SeqCst) { 1 } else { return None };
    let bit = 1usize << side;
    if msg == 0x0101 {
        if TANK_HELD.fetch_and(!bit, SeqCst) & bit != 0 { turn_key(h, side, false); return Some(0); }
        return None;
    }
    if TP_MODE != 2 || FP_ON.load(SeqCst) == 2 || CONSOLE.load(SeqCst) != 0 { return None; }
    let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
    if menu || laptop_up() { return None; }
    TANK_HWND.store(h, SeqCst);
    if TANK_HELD.fetch_or(bit, SeqCst) & bit == 0 { turn_key(h, side, true); TANK_POSTS.fetch_add(1, SeqCst); }
    Some(0)                                                       // (its repeats too)
}

/// Let go of the turn keys tank_msg pressed (mode change, first person, focus loss).
pub(crate) unsafe fn tank_release() {
    let held = TANK_HELD.swap(0, SeqCst);
    if held == 0 { return; }
    let h = TANK_HWND.load(SeqCst);
    for side in 0..2 { if held & (1 << side) != 0 { turn_key(h, side, false); } }
}

// ---------------------------------------------------------------- mouse control kept on (all views)
// 47's mouse turn needs byte hero+0x900 (ToggleMouseControl flips it; the level start restores it from the campaign
// value "lMouseCon", so one stray press keeps the mouse dead through later missions - FIXES "First person").
// KeepMouseControl=1: the camera hook keeps it on in every view, not only in first person.
pub(crate) static mut KEEP_MOUSE: bool = true;

// ---------------------------------------------------------------- first person: turn speed
// 47's mouse turn is (mouse delta) x mouse speed (sysinterface +0x37dd, 0.32 at the menu's speed 4) x 0.02 turn
// units, 5 deg each = 0.032 deg per count; first-person pitch is PitchSpeed / 100 deg per count (0.08). Left/right
// was 2.5x slower than up/down. FirstPersonTurnSpeed (deg per 100 counts, default 8 = PitchSpeed's default): in
// first person each mouse move the renderer adds to the x accumulator (+0xa95) is scaled to that rate, so 47 (and
// the view) turn as fast as the view tilts. 0 = the game's own rate.
pub(crate) static mut FP_TURN: f32 = 0.08;

/// Window hook, WM_MOUSEMOVE in first person: x accumulator before the game took the move.
pub(crate) unsafe fn fp_mouse_before() -> f32 {
    let nv = match &NAV { Some(n) => n, None => return f32::NAN };
    let si = u32at(nv.sysi_var);
    if FP_TURN <= 0.0 || !ok(si, 0x37e8) { return f32::NAN; }
    f32at(si + 0xa95)
}

/// ... and after: add the extra part of the move.
pub(crate) unsafe fn fp_mouse_after(before: f32) {
    if before != before { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    let speed = ((si + 0x37dd) as *const f64).read_unaligned() as f32;
    if !(speed > 0.001) { return; }
    let k = FP_TURN / (speed * 0.1);                              // wanted deg/count over the game's deg/count
    let p = (si + 0xa95) as *mut f32;
    let d = p.read_unaligned() - before;
    if d != 0.0 && k > 0.0 && k < 50.0 {
        p.write_unaligned(before + d * k);
        *cam_slot(4) = (*cam_slot(4)).wrapping_add(1);
    }
}

// ---------------------------------------------------------------- scope: the wheel zooms, W / S don't
// The binoculars and the sniper rifle's scope are one camera, ScopeCamera (HitmanDlc ScopeCamera.cpp; activation
// 0xfcee5cd: 47's input off via player vfunc 0x6a8, his model hidden, zoom level table [cam+0xd8 + i*4]).
// Binoculars (0xfcedbb0, every frame): zoom in while WalkForward / ZoomUp / LeftMouse is held, out on WalkBackward /
// ZoomDown / RightMouse (continuous: [cam+8]+0x16e scaled each step). Sniper scope (0xfcee31b): one zoom level per
// press of WalkForward / ZoomUp (in) or WalkBackward / ZoomDown (out); latch [cam+0xbd] re-arms when released.
// So W / S zoomed instead of walking. Now W / S are dropped from those checks (the pushed action names
// 0xfee29bc "WalkForward" / 0xfee29ac "WalkBackward" -> "ZoomUp" / "ZoomDown") and the ZoomUp / ZoomDown checks
// also return true when the wheel asks: binoculars - a notch up starts zooming in until any further notch, a notch
// down the same zooming out; sniper - one level per notch.
const SC_NAMES: [(usize, usize); 4] = [(0x0fce_dbfb, 0x0fee_288c), (0x0fce_ddab, 0x0fee_2878),
                                       (0x0fce_e337, 0x0fee_288c), (0x0fce_e373, 0x0fee_2878)];
const SC_WALK: [usize; 4] = [0x0fee_29bc, 0x0fee_29ac, 0x0fee_29bc, 0x0fee_29ac];
// (site of "call [reg+0x24] ; test al,al", reg byte (0x52 edx / 0x50 eax), kind: 0 bino in, 1 bino out, 2 sniper in,
// 3 sniper out)
const SC_CALLS: [(usize, u8, u32); 6] = [(0x0fce_dc1d, 0x52, 0), (0x0fce_dccb, 0x52, 0), (0x0fce_ddce, 0x50, 1),
                                         (0x0fce_de7e, 0x50, 1), (0x0fce_e35c, 0x52, 2), (0x0fce_e394, 0x52, 3)];
pub(crate) static SC_BINO_DIR: AtomicIsize = AtomicIsize::new(0);   // binoculars: 1 zooming in, -1 out, 0 still
static SC_BINO_Z: AtomicU64 = AtomicU64::new(0);
static SC_BINO_STILL: AtomicUsize = AtomicUsize::new(0);
pub(crate) static SC_SNIPER_PEND: AtomicIsize = AtomicIsize::new(0);// sniper: levels still to step (+ in, - out)
pub(crate) static SC_BINO_SEEN: AtomicUsize = AtomicUsize::new(0);  // game time (ms) of the last binocular frame
pub(crate) static SC_SNIPER_SEEN: AtomicUsize = AtomicUsize::new(0);
const SC_ACTIVE_MS: u32 = 300;

/// Game time in ms (sysinterface +0x37c5; game time, not wall time: lockstep tests stretch the wall clock).
unsafe fn game_ms() -> Option<u32> {
    let nv = match &NAV { Some(n) => n, None => return None };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37d0) { return None; }
    Some((((si + 0x37c5) as *const f64).read_unaligned() * 1000.0) as u32)
}

/// The binoculars are up now (a binocular frame in the last 300 ms of game time).
pub(crate) unsafe fn bino_up() -> bool {
    match game_ms() { Some(n) => recent(n, SC_BINO_SEEN.load(SeqCst) as u32), None => false }
}

/// A scope frame `last` (game ms) counts as recent: 0..SC_ACTIVE_MS ago (game time restarts with every level).
fn recent(now: u32, last: u32) -> bool { let d = now.wrapping_sub(last) as i32; last != 0 && d >= 0 && d < SC_ACTIVE_MS as i32 }

/// Game thread, from the stubs: `held` = the game's own answer for ZoomUp / ZoomDown; returns the answer to use.
unsafe extern "C" fn scope_key(held: u32, kind: u32, cam: u32) -> u32 {
    let held = held & 0xff;
    *cam_slot(8) = cam;
    let now = match game_ms() { Some(t) => t, None => return held };
    if kind < 2 {
        let last = SC_BINO_SEEN.swap(now.max(1) as usize, SeqCst) as u32;
        if !recent(now, last) { SC_BINO_DIR.store(0, SeqCst); }    // binoculars just raised
        *cam_slot(5) = (*cam_slot(5)).wrapping_add(1);
        let d = SC_BINO_DIR.load(SeqCst);
        if (kind == 0 && d > 0) || (kind == 1 && d < 0) {
            // at the zoom limit the camera stops changing but the game keeps asking (and playing the zoom sound):
            // the wheel's zoom ends once the zoom value ([[cam+8]+0x16e] double) has stood still for 12 calls (a few frames)
            let cb = u32at(cam as usize + 8);
            if ok(cb, 0x180) {
                let z = ((cb + 0x16e) as *const u64).read_unaligned();
                if z == SC_BINO_Z.swap(z, SeqCst) { 
                    if SC_BINO_STILL.fetch_add(1, SeqCst) >= 12 { SC_BINO_DIR.store(0, SeqCst); SC_BINO_STILL.store(0, SeqCst); *cam_slot(12) += 1; return held; }
                } else { SC_BINO_STILL.store(0, SeqCst); }
            }
            return 1;
        }
        return held;
    }
    let last = SC_SNIPER_SEEN.swap(now.max(1) as usize, SeqCst) as u32;
    if !recent(now, last) { SC_SNIPER_PEND.store(0, SeqCst); }
    *cam_slot(6) = (*cam_slot(6)).wrapping_add(1);
    let p = SC_SNIPER_PEND.load(SeqCst);
    if kind == 2 && p > 0 { SC_SNIPER_PEND.fetch_sub(1, SeqCst); *cam_slot(7) = (*cam_slot(7)).wrapping_add(1); return 1; }
    if kind == 3 && p < 0 { SC_SNIPER_PEND.fetch_add(1, SeqCst); *cam_slot(7) = (*cam_slot(7)).wrapping_add(1); return 1; }
    held
}

// Wheel tolerance (playtest 004, session movement: "a long fast wheel scroll gives jittery zoom sounds / camera"):
// every WM_MOUSEWHEEL counted as one notch, so a long scroll toggled the binoculars' zoom on / off once per notch
// (each start and stop with its sound) and fine-step wheels (deltas < 120 per message) even more often. Now deltas
// add up to whole notches (120), and notches in the same direction less than SC_BURST_MS apart (game time) are one
// input: a fast scroll starts (or stops) the binocular zoom once, and steps the sniper scope one level.
static SC_ACC: AtomicIsize = AtomicIsize::new(0);              // wheel delta not yet a whole notch
static SC_LAST: AtomicUsize = AtomicUsize::new(0);             // game ms of the last notch
static SC_LAST_DIR: AtomicIsize = AtomicIsize::new(0);
const SC_BURST_MS: u32 = 250;

/// Window hook, WM_MOUSEWHEEL: true = a scope is up and took the notch.
pub(crate) unsafe fn scope_wheel(delta: i16) -> bool {
    let now = match game_ms() { Some(t) => t, None => return false };
    let up = |a: &AtomicUsize| recent(now, a.load(SeqCst) as u32);
    if !up(&SC_BINO_SEEN) && !up(&SC_SNIPER_SEEN) { SC_ACC.store(0, SeqCst); return false; }
    let mut acc = SC_ACC.load(SeqCst);
    if (acc > 0 && delta < 0) || (acc < 0 && delta > 0) { acc = 0; }   // turned round: start a new notch
    acc += delta as isize;
    let notches = acc / 120;
    SC_ACC.store(acc - notches * 120, SeqCst);
    if notches == 0 { return true; }
    let dir: isize = if notches > 0 { 1 } else { -1 };
    let last = SC_LAST.swap(now.max(1) as usize, SeqCst) as u32;
    let d = now.wrapping_sub(last) as i32;
    let burst = last != 0 && d >= 0 && d < SC_BURST_MS as i32 && SC_LAST_DIR.swap(dir, SeqCst) == dir;
    SC_LAST_DIR.store(dir, SeqCst);
    *cam_slot(11) = (*cam_slot(11)).wrapping_add(1);                  // whole notches seen (test)
    if burst { return true; }                                          // the same fast scroll: already acted on
    let delta: i16 = if dir > 0 { 120 } else { -120 };
    if up(&SC_BINO_SEEN) {
        let want: isize = if delta > 0 { 1 } else { -1 };
        let d = SC_BINO_DIR.load(SeqCst);
        SC_BINO_DIR.store(if d != 0 { 0 } else { want }, SeqCst);    // any notch stops; from still it starts
        return true;
    }
    if up(&SC_SNIPER_SEEN) {
        let p = SC_SNIPER_PEND.load(SeqCst) + if delta > 0 { 1 } else { -1 };
        SC_SNIPER_PEND.store(if p > 4 { 4 } else if p < -4 { -4 } else { p }, SeqCst);
        return true;
    }
    false
}

/// Worker, at start: the scope patches (ini ScopeWheel=1). Bit 1 of the result = names patched, bit 2 = stubs.
pub(crate) unsafe fn scope_install(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) -> u32 {
    let at = |va: usize| (rb(va, PREF_BASE, dlc)) as *mut u8;
    for (i, (site, _)) in SC_NAMES.iter().enumerate() {
        let p = at(*site);
        if *p != 0x68 || rd32(p.add(1)) as usize != rb(SC_WALK[i], PREF_BASE, dlc) { return 0; }
    }
    for (site, reg, _) in SC_CALLS.iter() {
        if !same(at(*site), &[0xff, *reg, 0x24, 0x84, 0xc0]) { return 0; }
    }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return 0; }
    let mut r = 0;
    for (k, (site, reg, kind)) in SC_CALLS.iter().enumerate() {
        // call [reg+0x24] ; movzx eax,al ; push esi (the camera) ; push kind ; push eax ; call scope_key ; add esp,12 ;
        // test al,al ; jmp back
        let base = mem as usize + k * 0x40;
        let mut c = Code { b: [0; 512], n: 0 };
        c.put(&[0xff, *reg, 0x24, 0x0f, 0xb6, 0xc0, 0x56, 0x68]); c.u32(*kind as usize);
        c.put(&[0x50, 0xb8]); c.u32(scope_key as usize);
        c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x0c, 0x84, 0xc0, 0xe9]);
        let back = (rb(*site + 5, PREF_BASE, dlc)) as i32 - (base + c.n + 4) as i32; c.u32(back as u32 as usize);
        for i in 0..c.n { *(base as *mut u8).add(i) = c.b[i]; }
        let mut j = [0xe9u8, 0, 0, 0, 0];
        j[1..5].copy_from_slice(&((base as i32) - (at(*site) as i32 + 5)).to_le_bytes());
        if !write(at(*site), &j, vprot, fic) { return r; }
    }
    r |= 2;
    for (site, name) in SC_NAMES.iter() {
        let mut b = [0x68u8, 0, 0, 0, 0];
        b[1..5].copy_from_slice(&((rb(*name, PREF_BASE, dlc)) as u32).to_le_bytes());
        if !write(at(*site), &b, vprot, fic) { return r; }
    }
    r | 1
}

// ScopeMove: the scope's activation turns 47's input off (player vfunc 0x6a8 at 0xfcee615, back on with 0x6ac at
// 0xfcee932 when it closes - a counter, hero+0x8a6; while it is non-zero byte hero+0x8a1 is 0 and 47's input
// handler 0xfdf0d36 does nothing). Both calls become NOPs (the pair stays balanced): 47 keeps walking / strafing
// with WASD while zoomed, and the scope view follows him (the scope re-reads his head position every frame, player
// vfunc 0x520 at 0xfcef061 - measured: the binocular distance readout drops as he walks towards a wall).
const SC_INPUT: [(usize, [u8; 6]); 2] = [(0x0fce_e615, [0xff, 0x92, 0xa8, 0x06, 0x00, 0x00]),
                                        (0x0fce_e932, [0xff, 0x92, 0xac, 0x06, 0x00, 0x00])];

/// Worker, at start (ini ScopeMove=1): true = patched.
pub(crate) unsafe fn scope_move_install(dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let at = |va: usize| (rb(va, PREF_BASE, dlc)) as *mut u8;
    if !SC_INPUT.iter().all(|(va, orig)| same(at(*va), orig)) { return false; }
    SC_INPUT.iter().all(|(va, _)| write(at(*va), &[0x90; 6], vprot, fic))
}
