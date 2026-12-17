//! c47menu: detection tuning (feature `detection_tuning`; c47menu.ini [Detection], Enabled=0 = nothing changes).
//! Every number that decides how fast a guard notices 47, in one ini section, read once at game start
//! (tasks/notes/detection-tuning.md has where each one lives and its stock value).
//! - Engine (HitmanDlc): the instructions that read a shared constant are pointed at this module's own value, so
//!   nothing else that reads the same constant changes. Each site is checked byte for byte first; a site that
//!   doesn't match is left alone (bit 8+ of c47menu_detect[0] says which went in).
//!     vis range / speed: the SetVisRange(range, speed) script native 0fe02850 multiplies both by 100 (fmul qword
//!       [0feb0ea0]) before it hands them to the visibility checker: here range x VisRangePercent, speed x
//!       VisSpeedPercent.
//!     view cone: the track-link object's constructor (0fdf29f6 / 0fdf2a64) sets the cone from cos(70 deg) and
//!       cos(45 deg) (half angles; FovH 140 / FovV 90 in full degrees). Scripts that call SetSight still override it
//!       (the dogs: 270 / 180).
//!     near radius: closer than 200 cm a guard sees 47 whatever way he faces (0fdfd418, fcomp [0feb0c48]).
//!     lost sight: ObjectNotVisible goes 1.0 s after 47 leaves the cone (0fdfd659), and records out of line of sight
//!       are still walked for 1.0 s (0fdfd03d); both read the shared 1.0f at 0feb0e98.
//! - Suspicion meter (suspicion.rs, needs [Menu] Suspicion=1): its rise / decay / factors and the meter's size and
//!   place (meter.rs) come from DT below; the defaults are the numbers suspicion.rs had built in.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const K100: usize = 0x0feb_0ea0;        // f64 100.0
const FOVH_K: usize = 0x0fec_a990;      // f64 1.2217 rad (70 deg)
const FOVV_K: usize = 0x0feb_18e8;      // f64 0.7854 rad (45 deg)
const NEAR_K: usize = 0x0feb_0c48;      // f32 200.0
const ONE_K: usize = 0x0feb_0e98;       // f32 1.0
/// (instruction, its 2 opcode bytes, the constant its operand points at); the operand is at instruction + 2
const SITES: [(usize, [u8; 2], usize); 7] = [
    (0x0fe0_2885, [0xdc, 0x0d], K100),   // 0 SetVisRange: range x 100
    (0x0fe0_2892, [0xdc, 0x0d], K100),   // 1 SetVisRange: speed x 100
    (0x0fdf_29f6, [0xdd, 0x05], FOVH_K), // 2 cone: horizontal half angle
    (0x0fdf_2a64, [0xdd, 0x05], FOVV_K), // 3 cone: vertical half angle
    (0x0fdf_d418, [0xd8, 0x1d], NEAR_K), // 4 near radius
    (0x0fdf_d659, [0xd8, 0x05], ONE_K),  // 5 ObjectNotVisible delay
    (0x0fdf_d03d, [0xd8, 0x05], ONE_K),  // 6 out-of-sight records still walked
];

static mut DT_RANGE: f64 = 100.0;
static mut DT_SPEED: f64 = 100.0;
static mut DT_FOVH: f64 = 1.2217304763960306;
static mut DT_FOVV: f64 = 0.7853981633974483;
static mut DT_NEAR: f32 = 200.0;
static mut DT_LOST: f32 = 1.0;

/// The suspicion meter's numbers (suspicion.rs / meter.rs read them; defaults = their old built-in values).
#[derive(Clone, Copy)]
pub(crate) struct Tune {
    pub(crate) base: f32, pub(crate) decay: f32, pub(crate) decay_after: f32, pub(crate) full_hold: f32,
    pub(crate) near: f32, pub(crate) far: f32, pub(crate) cone_full: f32, pub(crate) cone_edge: f32, pub(crate) cone_edge_f: f32,
    pub(crate) crouch: f32, pub(crate) sneak: f32, pub(crate) drag: f32, pub(crate) armed: f32, pub(crate) run: f32,
    pub(crate) still: f32, pub(crate) run_speed: f32, pub(crate) still_speed: f32,
    pub(crate) disguise: f32, pub(crate) trespass: f32, pub(crate) hostile: f32, pub(crate) easy: f32, pub(crate) pro: f32,
    pub(crate) meter_size: f32, pub(crate) meter_top: f32, pub(crate) meter_flash: f32,
    // range gates (Blood Money model, suspicion-port-plan.md step 2): a gun out within weapon_* cm (by difficulty) or a
    // body dragged in sight = spotted at once; a gun out beyond it counts as nothing; running only within run_cm
    pub(crate) weapon_easy: f32, pub(crate) weapon_normal: f32, pub(crate) weapon_pro: f32, pub(crate) run_cm: f32,
    // disguise (Contracts model, re-contracts-disguise.md 8, port plan step 3): only a guard in 47's outfit examines him:
    // a window opens within exam_cm with sight, lasts exam_s; rise per second exam_rate / metres x (1 + 3 x run), run
    // ramping run_ramp per second; it starts exam_delay after the window opens when walking, at once when running
    pub(crate) exam_cm: f32, pub(crate) exam_s: f32, pub(crate) exam_rate: f32, pub(crate) exam_delay: f32, pub(crate) run_ramp: f32,
    // 47 seen within body_cm of a body (dead or asleep) = spotted at once (port plan step 6a; 0 = off)
    pub(crate) body_cm: f32,
}
pub(crate) static mut DT: Tune = Tune {
    base: 0.5, decay: 0.15, decay_after: 1.5, full_hold: 10.0,
    near: 500.0, far: 3000.0, cone_full: 30.0, cone_edge: 60.0, cone_edge_f: 0.3,
    crouch: 0.5, sneak: 0.7, drag: 3.0, armed: 2.5, run: 1.5, still: 0.6, run_speed: 350.0, still_speed: 30.0,
    disguise: 0.25, trespass: 1.0, hostile: 2.0, easy: 0.6, pro: 1.4,
    meter_size: 1.0, meter_top: 0.1, meter_flash: 1.0,
    weapon_easy: 300.0, weapon_normal: 500.0, weapon_pro: 1250.0, run_cm: 1000.0,
    exam_cm: 270.0, exam_s: 5.0, exam_rate: 1.0, exam_delay: 0.45, run_ramp: 0.3, body_cm: 300.0,
};
pub(crate) fn dt() -> Tune { unsafe { *core::ptr::addr_of!(DT) } }

/// For tests: [0] bit 0 = Enabled, bits 8-14 = engine sites patched (SITES order); [1] VisRangePercent, [2]
/// VisSpeedPercent, [3] FovH, [4] FovV, [5] NearCm, [6] LostSightMs, [7] Rise (x1000 /s)
#[no_mangle]
pub static mut c47menu_detect: [u32; 8] = [0; 8];
pub(crate) static DT_ON: AtomicUsize = AtomicUsize::new(0);

/// Startup (before the suspicion hook goes in): [Detection] Enabled=1 reads every key and patches the engine sites.
pub(crate) unsafe fn dtn_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let get = |key: &[u8], def: i32| f(b"Detection\0".as_ptr(), key.as_ptr(), def, ini) as i32;
    if get(b"Enabled\0", 0) == 0 { return; }
    let d = &mut *core::ptr::addr_of_mut!(c47menu_detect);
    d[0] = 1; DT_ON.store(1, SeqCst);
    // engine numbers (clamped to what the engine accepts: SetSight refuses angles outside 0..360)
    let range = get(b"VisRangePercent\0", 100).clamp(1, 1000);
    let speed = get(b"VisSpeedPercent\0", 100).clamp(1, 1000);
    let fovh = get(b"FovH\0", 140).clamp(1, 360);
    let fovv = get(b"FovV\0", 90).clamp(1, 360);
    let near = get(b"NearCm\0", 200).clamp(0, 2000);
    let lost = get(b"LostSightMs\0", 1000).clamp(50, 10000);
    DT_RANGE = range as f64; DT_SPEED = speed as f64;                    // 100 = x100 (stock): percent of the m -> cm factor
    let rad = |deg: i32| deg as f64 * 0.5 * 0.017453292519943295;        // full angle -> half angle in radians
    DT_FOVH = rad(fovh); DT_FOVV = rad(fovv);
    DT_NEAR = near as f32; DT_LOST = lost as f32 / 1000.0;
    d[1] = range as u32; d[2] = speed as u32; d[3] = fovh as u32; d[4] = fovv as u32; d[5] = near as u32; d[6] = lost as u32;
    let mine: [usize; 7] = [core::ptr::addr_of!(DT_RANGE) as usize, core::ptr::addr_of!(DT_SPEED) as usize,
                            core::ptr::addr_of!(DT_FOVH) as usize, core::ptr::addr_of!(DT_FOVV) as usize,
                            core::ptr::addr_of!(DT_NEAR) as usize, core::ptr::addr_of!(DT_LOST) as usize,
                            core::ptr::addr_of!(DT_LOST) as usize];
    let at = |va: usize| rb(va, PREF_BASE, dlc);
    for (i, &(site, op, k)) in SITES.iter().enumerate() {
        let p = at(site) as *const u8;
        if !same(p, &op) || (p.add(2) as *const u32).read_unaligned() as usize != at(k) { continue; }
        if write(p.add(2) as *mut u8, &(mine[i] as u32).to_le_bytes(), vprot, fic) { d[0] |= 1 << (8 + i); }
    }
    // suspicion meter numbers: per-mille / percent / ms / cm / degrees in the ini
    let pm = |key: &[u8], def: f32| get(key, (def * 1000.0) as i32).max(0) as f32 / 1000.0;
    let pc = |key: &[u8], def: f32| get(key, (def * 100.0) as i32).max(0) as f32 / 100.0;
    let ms = |key: &[u8], def: f32| get(key, (def * 1000.0) as i32).max(0) as f32 / 1000.0;
    let n = |key: &[u8], def: f32| get(key, def as i32).max(0) as f32;
    let t = &mut *core::ptr::addr_of_mut!(DT);
    t.base = pm(b"Rise\0", t.base);
    t.decay = pm(b"Decay\0", t.decay);
    t.decay_after = ms(b"DecayAfterMs\0", t.decay_after);
    t.full_hold = ms(b"FullHoldMs\0", t.full_hold);
    t.near = n(b"FullNearCm\0", t.near);
    t.far = n(b"ZeroFarCm\0", t.far).max(t.near + 1.0);
    t.cone_full = n(b"ConeFullDeg\0", t.cone_full).min(180.0);
    t.cone_edge = n(b"ConeEdgeDeg\0", t.cone_edge).clamp(t.cone_full, 180.0);
    t.cone_edge_f = pc(b"ConeEdgePercent\0", t.cone_edge_f);
    t.crouch = pc(b"Crouch\0", t.crouch);
    t.sneak = pc(b"Sneak\0", t.sneak);
    t.drag = pc(b"Drag\0", t.drag);
    t.armed = pc(b"Armed\0", t.armed);
    t.run = pc(b"Running\0", t.run);
    t.still = pc(b"Still\0", t.still);
    t.run_speed = n(b"RunSpeed\0", t.run_speed);
    t.still_speed = n(b"StillSpeed\0", t.still_speed);
    t.disguise = pc(b"Disguise\0", t.disguise);
    t.trespass = pc(b"Trespass\0", t.trespass);
    t.hostile = pc(b"Hostile\0", t.hostile);
    t.easy = pc(b"EasyPercent\0", t.easy);
    t.pro = pc(b"ProPercent\0", t.pro);
    t.meter_size = pc(b"MeterSizePercent\0", t.meter_size).clamp(0.2, 4.0);
    t.meter_top = pc(b"MeterTopPercent\0", t.meter_top).min(0.9);
    t.meter_flash = ms(b"MeterFlashMs\0", t.meter_flash);
    t.weapon_easy = n(b"WeaponCmEasy\0", t.weapon_easy);
    t.weapon_normal = n(b"WeaponCm\0", t.weapon_normal);
    t.weapon_pro = n(b"WeaponCmPro\0", t.weapon_pro);
    t.exam_cm = n(b"ExamCm\0", t.exam_cm);
    t.exam_s = ms(b"ExamMs\0", t.exam_s);
    t.exam_rate = pm(b"ExamRate\0", t.exam_rate);
    t.exam_delay = ms(b"ExamDelayMs\0", t.exam_delay);
    t.run_ramp = pm(b"RunRamp\0", t.run_ramp);
    t.body_cm = n(b"BodyCm\0", t.body_cm);
    t.run_cm = n(b"RunCm\0", t.run_cm);
    d[7] = (t.base * 1000.0) as u32;
}
