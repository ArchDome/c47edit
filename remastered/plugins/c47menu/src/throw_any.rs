//! c47menu: Blood Money style throwing of ANY held item (feature `throw_any`, ini [Throw] Enabled=1, default off;
//! tasks/notes/bm-throw.md). Stage 1: hold G = raise + charge, release = throw; tap G = the stock drop.
//!
//! Blood Money (exe ZHitmanActionThrowItem, update 0x60e240, launch 0x60e630): `ThrowItem=holddown(kb,g)` and
//! `DropItem=fasttap(kb,g)` share G. While G is held 47 plays an upper-body tighten clip and the throw charges 0..1
//! over one play of it (capped 0.99988); on release the release clip plays and at its event 5 the item leaves the hand
//! as a rigid body with a velocity (power 4.5 / 6.5 x charge), knives through ZGEOM_KnifeThrower.
//!
//! C47: DropItemInHand is G (scan code 34) in the mod's Hitman.cfg. While [Throw] is on, the throw key ([Throw] Key,
//! VK, default 71 = G) never reaches the game in a mission: its press and release are seen here (window thread) and the
//! game thread acts on the release:
//! - held under TapMs (default 200): the stock drop, sent the way saves.rs re-drops items (MSG_DROPITEM to 47 with
//!   the item's ref, saves.rs hero_item_msg);
//! - held longer: a throw. charge = held / ChargeMs (max 1); distance = MinCm + charge x (MaxCm - MinCm) along 47's
//!   facing (hero +0x8c4 row 0 = -forward), cut short of a wall (the scene ray knives.rs uses: chest height, stop
//!   WallBackCm before the hit). The item is dropped (MSG_DROPITEM) with drop_spot.rs told the spot (ds_expect: the
//!   world position the drop sets once before the rigid body wakes), so it lands there instead of at his feet.
//!   No flight visual yet (stage 3), no hits (stage 2), no noise (stage 3).
//! - Anim=1: once G has been held TapMs (playtest 018: a tap played the raise and then the drop on top of it; now a
//!   tap shows the stock drop alone) 47's knife-swing clip (hero vfunc 0x52c, handle [h+0x2e29]) plays its wind-up
//!   frames (RaiseFrom..RaiseTo, slow) = "raises the item"; HoldPose=1 then re-issues the last frames every frame
//!   while G is held (018: the arm dropped back after ~0.5 s) = the primed pose; on a throw the swing (RaiseTo..72) =
//!   the release. Same call as knives.rs ThrowAnim (test_signatures covers hero 0x52c). C47 has no upper-body throw
//!   clip (BM's UB_Throw_Item_* would need an anm port: tasks/notes/bm-throw.md section 8).
//! - Pitch=1 (playtest 018: "can't aim up / throw in a high arc"): the throw leaves at the camera's pitch (the view
//!   matrix first_person.rs records for every camera, c47menu_fpview row 0) + LiftDeg, at the speed that would carry
//!   it MinCm..MaxCm (by charge) on flat ground at LiftDeg; the parabola is traced with the scene ray in 1/30 s steps
//!   and the first hit is where it lands (a floor, a ledge, or short of a wall). Pitch=0 = always LiftDeg.
//! - G reliability (playtest 018: "mostly does nothing"; a headless probe with the owner's ini threw every time with
//!   an item in hand, so the cause is not known yet): the item in hand no longer has to be found in 47's inventory
//!   list (an item restored by a load may not be; dbg[48] says why a release was refused, dbg[49] counts these), a
//!   drop the hero ignored is sent once more DropRetryMs later (dbg[50]), and the F12 snapshot carries the counters.
//! Pad: the controller's drop (pad_game.rs, PAD_TAG) stays the stock drop.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static TA_ON: AtomicUsize = AtomicUsize::new(0);
static TA_KEY: AtomicUsize = AtomicUsize::new(71);
static TA_DOWN_AT: AtomicUsize = AtomicUsize::new(0);      // 1 = the key is held (its press was eaten)
static TA_RAISE: AtomicUsize = AtomicUsize::new(0);        // press seen, not yet handled on the game thread
static TA_REL: AtomicUsize = AtomicUsize::new(0);          // release seen: 1 = measure, >= 2 = held ms + 2 (test)
static mut TA_T0: f32 = 0.0;                               // game time of the press
static mut TA_TAP_MS: u32 = 200;
static mut TA_CHARGE_MS: u32 = 800;
static mut TA_MIN_CM: f32 = 150.0;
static mut TA_MAX_CM: f32 = 750.0;
static mut TA_WALL_BACK: f32 = 60.0;
static mut TA_LOS_MASK: i32 = 2;
static mut TA_ANIM: bool = true;
static mut TA_RAISE_FROM: f64 = 49.0;
static mut TA_RAISE_TO: f64 = 57.0;
static mut TA_RAISE_SPEED: f64 = 0.25;
static mut TA_PRIME: u32 = 0;                              // 0 none, 1 press seen (raise after TapMs), 2 raised
static mut TA_PRIME_AT: f32 = 0.0;                         // game time the raise started
static mut TA_HOLD_POSE: bool = true;                      // [Throw] HoldPose
static mut TA_HOLD_AFTER: f32 = 0.25;                      // [Throw] HoldAfterMs: from the raise to the held pose
static mut TA_HOLD_SPAN: f64 = 1.0;                        // frames before RaiseTo the hold replays
static mut TA_PITCH: bool = true;                          // [Throw] Pitch
static mut TA_LIFT: f32 = 12.0;                            // [Throw] LiftDeg (deg above the camera's pitch)
static mut TA_RETRY_S: f32 = 1.2;                          // [Throw] DropRetryMs (0 = never)
static mut TA_RETRY: (usize, f32, [f32; 3]) = (0, 0.0, [0.0; 3]);   // item, when, where drop_spot puts it
static mut TA_FLY_T: f32 = 0.0;                            // the traced flight time of the throw in TA_FLY
static mut TA_FLY_V: [f32; 3] = [0.0; 3];                  // its traced launch velocity (cm/s)
const TA_LAUNCH_H: f32 = 140.0;                            // the throw leaves at 47's chest (cm above his feet)
const H_KNIFE_CLIP: usize = 0x2e29;
const ITEM_GROUP_REF: usize = 0xb9;
const VT_ITEM_WRAP: usize = 0x0fec_78fc;                    // 'Item' wrapper class (saves.rs VT_ITEM)

/// Tests: [0] taps (stock drop sent), [1] throws, [2] refused (empty hands / no hero / not in inventory), [3] last
/// charge x 1000, [4] last distance cm, [5..8] last landing spot x,y,z (f32 bits), [8] installed, [9] throws cut short
/// by a wall, [10] clips started, [11] last item wrapper, [12] last held ms, [13] key presses eaten, [14] drop
/// messages that failed, [15] landing spots set on the ground found by a ray; stage 2: [16] candidates behind a wall,
/// [17] last item was a knife, [18] last target (track-link), [19] its zone (1 chest, 2 arm, 3 leg), [20] / [21] its
/// distance along / off the throw line cm, [22] non-knife hits (no damage), [23] knife kills sent, [24] knife limb hits
/// sent, [25] test pickups, [26] last hit handler return, [27] last hit's group ref, [28] / [29] / [30] item in hand
/// at the hit / the thrown wrapper / in hand at release, [31] Die fallbacks; stage 3: [32] landing noises, [33]
/// characters told in all, [34] told by the last noise, [35..38] last noise spot x,y,z (f32 bits); playtest 018:
/// [48] why the last release was refused / what held_wrapper saw (1 no hero, 2 hero ids, 3 empty hands, 4 no group
/// ref, 5 not in the inventory list but thrown anyway, 0 ok), [49] releases of type 5, [50] drop retries, [51]
/// raises started, [52] held-pose replays, [53] last elevation deg x 10 (i32), [54] last flight ms, [55] last launch
/// speed cm/s, [56] taps after a raise (must stay 0), [57] last camera pitch deg x 10 (i32); [64] swallowed hits
/// sent again after the wake (WakeIdle), [65] of them the engine's kill; [66] pending hit / Die / drop-retry / knife
/// kill-check events dropped because the clock went back (a load), [67] holds let go on focus loss
#[no_mangle]
pub static mut c47menu_throw: [u32; 68] = [0; 68];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_throw) as *mut u32).add(i) }

/// Test export: as if G had been held `ms` milliseconds and released (the game thread acts next frame).
#[no_mangle]
pub extern "system" fn c47menu_throw_hold(ms: u32) -> usize {
    TA_RAISE.store(1, SeqCst);
    TA_REL.store(ms.min(60_000) as usize + 2, SeqCst);
    TA_ON.load(SeqCst)
}

/// Test export: 47's item in hand as throw_any sees it (inventory wrapper, 0 = empty hands / no hero).
#[no_mangle]
pub extern "system" fn c47menu_throw_held() -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        let h = hero(nv);
        if h == 0 { 0 } else { held_wrapper(nv, h).0 }
    }
}
/// Test export (diagnosis): the raw [hero+0x4c] and whether hero_ids_ok holds (bit 0 of the 2nd word).
#[no_mangle]
pub extern "system" fn c47menu_throw_raw(out: *mut u32) -> usize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return 0 };
        let h = hero(nv);
        if h == 0 || !ok(h, 0x50) { return 0; }
        *out = u32at(h + 0x4c) as u32;
        *out.add(1) = hero_ids_ok(nv, h) as u32;
        *out.add(2) = h as u32;
        1
    }
}

/// Window hook (keys.rs, after the pad's own keys): Some(0) = the throw key's message was eaten here. The hold is
/// timed in GAME time on the game thread (BM times the tighten clip in game time too): press -> TA_RAISE (start),
/// release -> TA_REL = 1 (measure).
pub(crate) unsafe fn ta_key(msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if TA_ON.load(SeqCst) == 0 || wp != TA_KEY.load(SeqCst) || !matches!(msg, 0x0100 | 0x0101) { return None; }
    if msg == 0x0101 {
        if TA_DOWN_AT.swap(0, SeqCst) == 0 { return None; }          // its press went to the game (menu): so does this
        TA_REL.store(1, SeqCst);
        return Some(0);
    }
    if lp & (1 << 30) != 0 { return if TA_DOWN_AT.load(SeqCst) != 0 { Some(0) } else { None }; }   // auto-repeat
    let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
    if menu || laptop_up() { return None; }
    TA_DOWN_AT.store(1, SeqCst);
    TA_RAISE.store(1, SeqCst);
    *dbg(13) += 1;
    Some(0)
}

/// Window hook (window.rs, WM_KILLFOCUS / WM_ACTIVATEAPP 0): the throw key's WM_KEYUP will go to another window, so
/// let go here: no hold, no pending raise (bughunt-combat.md #3: TA_DOWN_AT stayed 1 and ta_frame replayed the raise
/// clip every frame until G was pressed again). The hold is dropped, not thrown. dbg[67] = resets that let go of a
/// held key. [Throw] FocusReset=0 = the old behaviour (tests: mutate proof).
static TA_FOCUS_RESET: AtomicUsize = AtomicUsize::new(1);
static TA_LET_GO: AtomicUsize = AtomicUsize::new(0);        // ta_frame: the raised state (TA_PRIME) back to none
pub(crate) unsafe fn ta_focus_lost() {
    if TA_ON.load(SeqCst) == 0 || TA_FOCUS_RESET.load(SeqCst) == 0 { return; }
    TA_RAISE.store(0, SeqCst);
    if TA_DOWN_AT.swap(0, SeqCst) != 0 { *dbg(67) += 1; TA_LET_GO.store(1, SeqCst); }
}

unsafe fn clip(h: usize, from: f64, to: f64, speed: f64, count: bool) {
    if !ok(h, 0x3030) || !ok(u32at(h), 0x530) { return; }
    let c = u32at(h + H_KNIFE_CLIP);
    if !ok(c, 4) { return; }
    let f: unsafe extern "thiscall" fn(usize, usize, u32, f64, f64, f64, f64) = core::mem::transmute(u32at(u32at(h) + 0x52c));
    f(h, c, 1, from, to, 0.0, speed);
    if count { *dbg(10) += 1; }
}

/// 47's item in hand as an inventory wrapper (the item [h+0x4c]) and why (dbg[48] codes): 0 = in his inventory
/// list, 5 = a live item with a ref that the list does not show (an item a load restored may not be listed: thrown
/// anyway, the drop message decides), 1..4 = nothing to throw, 6 = the hand object is no 'Item' wrapper (empty hand).
unsafe fn held_wrapper(nv: &Nav, h: usize) -> (usize, u32) {
    if !ok(h, 0x50) { return (0, 1); }
    if !hero_ids_ok(nv, h) { return (0, 2); }
    let it = u32at(h + 0x4c);
    if !ok(it, 0x104) || !ok(it - 4, 4) || u32at(it - 4) == 0 { return (0, 3); }
    if u32at(it + ITEM_GROUP_REF) == 0 { return (0, 4); }
    // Only an 'Item' wrapper (class 0xfec78fc, every inventory item's). Playtest 020 crash F (soak, C5_1 / C1_4):
    // after a take-out that did not happen [hero+0x4c] is 47's empty-hand object (class 0xfec1e84, not listed, its
    // +0xb9 non-zero). The why-5 path below threw it: MSG_DROPITEM with its ref sent the engine's retrieve code
    // (0xfd9d720 via 0xfd9b030 / 0xfd9c4c0) through an object that is no item; its stack broke and the game jumped
    // to 0 / 1 (hitmandlc+0xdb0ce on the stack). Proof: tasks/notes/knives.md 2026-12-09, test_throw_repeat.
    if u32at(it) != rl(nv, VT_ITEM_WRAP) { return (0, 6); }
    let mut ws = [0usize; 64];
    let k = inventory(nv, h, &mut ws);
    if (0..k).any(|i| ws[i] == it) { (it, 0) } else { (it, 5) }
}

/// The scene ray (knives.rs los_clear's call: scene = [[[g_pSysInterface]]+0x59]+0x10a, vfunc 0x3c0(ray, mask, -1);
/// ray block: origin +0, delta +0xc, f64 1.0 at +0x38, byte 1 at +0x44; hit point at +0x2c). Returns the distance
/// along a -> b of the first hit, None = clear or no scene.
static mut TA_RAY: [u8; 0x100] = [0; 0x100];
pub(crate) unsafe fn first_hit(nv: &Nav, a: [f32; 3], b: [f32; 3]) -> Option<f32> { first_hit_mask(nv, a, b, TA_LOS_MASK) }
/// first_hit with another ray mask (knife_aim.rs: 5, the camera's walls-only ray, so the target guard does not block it).
pub(crate) unsafe fn first_hit_mask(nv: &Nav, a: [f32; 3], b: [f32; 3], mask: i32) -> Option<f32> {
    let iat = rl(nv, SYS_IAT);
    if !ok(iat, 4) { return None; }
    let si = u32at(u32at(iat));
    if !ok(si, 0x60) { return None; }
    let x = u32at(si + 0x59);
    if !ok(x, 0x110) { return None; }
    let scene = u32at(x + 0x10a);
    if !ok(scene, 4) || !ok(u32at(scene), 0x3c4) { return None; }
    let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    let len = sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
    if len < 1.0 { return None; }
    let r = core::ptr::addr_of_mut!(TA_RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(a[i]);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(d[i]);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 = core::mem::transmute(u32at(u32at(scene) + 0x3c0));
    if cast(scene, r, mask, -1) & 0xff == 0 { return None; }
    let p = [(r.add(0x2c) as *const f32).read_unaligned(), (r.add(0x30) as *const f32).read_unaligned(),
             (r.add(0x34) as *const f32).read_unaligned()];
    Some(sqrt((p[0] - a[0]) * (p[0] - a[0]) + (p[1] - a[1]) * (p[1] - a[1]) + (p[2] - a[2]) * (p[2] - a[2])))
}

/// Game thread, every frame (overlay.rs ov_swap).
pub(crate) unsafe fn ta_frame() {
    if TA_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let now = sus_now(nv);
    hit_frame(nv, now);
    noise_frame(nv, now);
    crate::coin::lure_frame(nv, now);
    die_check(nv, now);
    fly_frame(nv, now);
    kf_frame(nv, now);
    scan_frame(nv);
    pick_frame(nv);
    retry_frame(nv, now);
    if TA_LET_GO.swap(0, SeqCst) != 0 && TA_RAISE.load(SeqCst) == 0 { TA_PRIME = 0; }   // focus lost mid-hold
    if TA_RAISE.swap(0, SeqCst) != 0 { TA_T0 = now; TA_PRIME = 1; }
    // the raise waits until G has been held TapMs (a tap = the stock drop alone), then the pose is held while G is down
    if TA_PRIME != 0 && TA_DOWN_AT.load(SeqCst) != 0 && TA_ANIM {
        let h = hero(nv);
        if TA_PRIME == 1 && (now - TA_T0) * 1000.0 >= TA_TAP_MS as f32 {
            TA_PRIME = 0;
            if h != 0 && held_wrapper(nv, h).0 != 0 {
                clip(h, TA_RAISE_FROM, TA_RAISE_TO, TA_RAISE_SPEED, true);
                TA_PRIME = 2; TA_PRIME_AT = now; *dbg(51) += 1;
            }
        } else if TA_PRIME == 2 && TA_HOLD_POSE && h != 0 && now - TA_PRIME_AT >= TA_HOLD_AFTER {
            // the clip ends at RaiseTo and 47's arm falls back (probe 2026-12-08: raised at 0.3 s, down at 0.8 s): replay
            // its last frames every frame, so the raised arm stays until the release clip replaces it
            clip(h, TA_RAISE_TO - TA_HOLD_SPAN, TA_RAISE_TO, TA_RAISE_SPEED, false);
            *dbg(52) += 1;
        }
    }
    let rel = TA_REL.swap(0, SeqCst);
    if rel == 0 { return; }
    let primed = TA_PRIME == 2;
    TA_PRIME = 0;
    let held = if rel >= 2 { (rel - 2) as u32 } else { (((now - TA_T0) * 1000.0).max(0.0) as u32).min(60_000) };
    *dbg(12) = held;
    let h = hero(nv);
    if h == 0 || !ok(h, 0x8f4) { *dbg(2) += 1; *dbg(48) = 1; return; }
    let (w, why) = held_wrapper(nv, h);
    *dbg(48) = why;
    if w == 0 { *dbg(2) += 1; return; }
    if why == 5 { *dbg(49) += 1; }
    *dbg(11) = w as u32;
    if held < TA_TAP_MS {
        if primed { *dbg(56) += 1; }
        if hero_item_msg(nv, h, b"MSG_DROPITEM\0", u32at(w - 4)) { *dbg(0) += 1; } else { *dbg(14) += 1; }
        return;
    }
    let charge = (held as f32 / TA_CHARGE_MS.max(1) as f32).min(1.0);
    let (fx, fz) = (-f32at(h + 0x8c4), -f32at(h + 0x8cc));
    let l = sqrt(fx * fx + fz * fz);
    if l < 0.01 { *dbg(2) += 1; return; }
    let (fx, fz) = (fx / l, fz / l);
    let p = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
    let gref = u32at(w + ITEM_GROUP_REF);
    let knife = is_knife(nv, gref);
    // stage 4 (playtest 019): a knife is never aimed at anyone; it flies (Arc) and kf_frame hits whoever it reaches
    let flight = knife && TA_ARC && TA_KFLIGHT;
    // test export c47menu_throw_test_lat: stage 2 shifts the target search line sideways; a knife flight is TURNED so
    // the throw passes that far to the side of a point 300 cm ahead
    let lat0 = TA_TEST_LAT.swap(0, SeqCst) as i32 as f32;
    let (fx, fz) = if flight && lat0 != 0.0 {
        let tx = fx * 300.0 - fz * lat0; let tz = fz * 300.0 + fx * lat0;
        let l = sqrt(tx * tx + tz * tz); (tx / l, tz / l)
    } else { (fx, fz) };
    // from his chest, 40 cm out (past his own body: knives.rs saw the ray hit 47 at 57-63 cm when it started at 50 cm
    // behind his facing; forwards 40 cm is clear of him), along the parabola the camera pitch and the charge give
    let (y, s0) = (p[1] + TA_LAUNCH_H, 40.0f32);
    let a = [p[0] + fx * s0, y, p[2] + fz * s0];
    let (es, ec) = elevation();
    let v0 = speed_for((TA_MIN_CM + charge * (TA_MAX_CM - TA_MIN_CM) - s0).max(10.0));   // the range counts from 47, the throw leaves s0 ahead
    let (vh, vy) = (v0 * ec, v0 * es);
    let (land, t_land, wall) = trace(nv, a, fx, fz, vh, vy);
    if wall { *dbg(9) += 1; }
    *dbg(54) = (t_land * 1000.0) as u32; *dbg(55) = v0 as u32;
    let mut dist = sqrt((land[0] - p[0]) * (land[0] - p[0]) + (land[2] - p[2]) * (land[2] - p[2]));
    if dist < s0 { dist = s0; }
    // the item's height above the launch point after `s` cm along the throw (None: it has not got that far / never will)
    let height_at = |s: f32| -> Option<(f32, f32)> {
        if vh < 1.0 { return None; }
        let t = (s - s0).max(0.0) / vh;
        Some((vy * t - 0.5 * TA_GRAVITY * t * t, t))
    };
    // stage 2 (items other than knives): who is on the throw line
    let (px, pz) = (-fz, fx);                                       // perpendicular (left of the facing)
    let o = if flight { [p[0], p[2]] } else { [p[0] + px * lat0, p[2] + pz * lat0] };
    let (mut tgt, mut td, mut tlat) = (0usize, f32::MAX, 0.0f32);
    if !flight { for_objects(nv, &mut |t| {
        if !alive_char(nv, t) { return; }
        let q = match pos_of(t) { Some(q) => q, None => return };
        let (dx, dz) = (q[0] - o[0], q[2] - o[1]);
        let along = dx * fx + dz * fz;
        let side = dx * px + dz * pz;
        if along < 50.0 || along > dist + TA_REACH || along >= td || side.abs() > TA_LAT_ARM || (q[1] - p[1]).abs() > 250.0 { return; }
        // a lob that passes over his head (more than 220 cm above his feet there) misses him
        match height_at(along) { Some((dy, _)) if y + dy > q[1] + 220.0 => return, None => return, _ => {} }
        // his chest in sight from the throw line's start (a hit within 80 cm of him is his own body)
        if let Some(hd) = first_hit(nv, a, [q[0], q[1] + 140.0, q[2]]) {
            let len = sqrt((q[0] - a[0]) * (q[0] - a[0]) + (q[2] - a[2]) * (q[2] - a[2]));
            if hd < len - 80.0 { *dbg(16) += 1; return; }
        }
        tgt = t; td = along; tlat = side;
    }); }
    let spot = if tgt != 0 {
        // the item falls at his feet, on 47's side
        let q = pos_of(tgt).unwrap_or(p);
        let back = 100.0f32.min(td * 0.5);           // clear of his body (40 cm: the drop never let go, test 2026-12-07)
        let (sx, sz) = (q[0] - fx * back, q[2] - fz * back);
        // the ground there (test 2026-12-07: placed at 47's own foot height by the C1_2 steps, items fell out of the world)
        let gy = match first_hit(nv, [sx, y, sz], [sx, y - 600.0, sz]) { Some(hd) => { *dbg(15) += 1; y - hd } None => q[1] };
        [sx, gy, sz]
    } else { land };
    if TA_ANIM { clip(h, TA_RAISE_TO, 72.0, 1.0, true); }
    // With a target the item leaves the hand only when the hit lands (hit_frame): test 2026-12-07, a knife hit sent
    // 0.14 s AFTER 47's MSG_DROPITEM did not kill (handler 0) and the knife never left his inventory (parent ROOT); a
    // throw past him dropped fine. So: hit first (the knife still his weapon), then the drop at the victim.
    if tgt == 0 {
        // Arc=1: the drop lets go at the launch point by 47's hand (drop_spot adds its 40 cm lift), and fly_frame gives
        // the woken rigid body a ballistic velocity to the spot; Arc=0: it appears at the spot (stage 1)
        let launch = [a[0], y - 40.0, a[2]];
        ds_expect(w, if TA_ARC { launch } else { spot });
        if !hero_item_msg(nv, h, b"MSG_DROPITEM\0", u32at(w - 4)) { *dbg(14) += 1; return; }
        TA_NOISE = (now + TA_LET_GO_S + t_land, spot); TA_SND = item_snd(nv, gref);
        if TA_ARC { TA_FLY = (w, [a[0], y, a[2]], spot, now, 0); TA_FLY_T = t_land; TA_FLY_V = [fx * vh, vy, fz * vh]; }
        if TA_RETRY_S > 0.0 { TA_RETRY = (w, now + TA_RETRY_S, if TA_ARC { launch } else { spot }); }
        if flight { TA_KF = KFlight { w, gref, t0: now, prev: [0.0; 3], have: false, still: 0, dir: [0.0; 3] }; *dbg(58) += 1; c47menu_kf[5] = u32::MAX; }
    }
    TA_LAST_REF = u32at(w - 4);
    *dbg(1) += 1;
    *dbg(3) = (charge * 1000.0) as u32;
    *dbg(4) = dist as u32;
    for i in 0..3 { *dbg(5 + i) = spot[i].to_bits(); }
    *dbg(17) = knife as u32;
    if tgt != 0 {
        // zone: off to the side = an arm; the far end of the arc (dropping) = a leg; else chest / head
        let zone = if tlat.abs() > TA_LAT_CHEST { ZONE_ARM } else if td > dist * TA_LEG_FRAC { ZONE_LEG } else { ZONE_CHEST };
        let q = pos_of(tgt).unwrap_or(p);
        let hy = if zone == ZONE_LEG { 45.0 } else if zone == ZONE_ARM { 130.0 } else { 140.0 };
        // the hit point: where the throw line passes him
        let hp = [q[0] - px * tlat, q[1] + hy, q[2] - pz * tlat];
        *dbg(30) = u32at(h + 0x4c) as u32;
        let t_hit = height_at(td).map(|(_, t)| t).unwrap_or(td / TA_SPEED).min(3.0);
        TA_HIT = Hit { t: tgt, at: now + t_hit, zone, knife, gref, pos: hp, dir: [fx, 0.0, fz], w, spot };
        *dbg(18) = tgt as u32; *dbg(19) = zone; *dbg(20) = td as u32; *dbg(21) = tlat.abs() as u32;
    }
}

/// The throw's direction above the horizontal as (sin, cos): the camera's pitch (c47menu_fpview row 0 = the view's
/// forward, recorded at every camera set call; probe 2026-12-08: 0 deg at rest in the shoulder view, +-27 deg after
/// 300 mouse counts) + LiftDeg, kept within -60..+75 deg. dbg[53] / [57] = the elevation / the camera pitch, deg x 10.
unsafe fn elevation() -> (f32, f32) {
    let v = &*core::ptr::addr_of!(c47menu_fpview);
    let (mut s, mut c) = (0.0f32, 1.0f32);
    if TA_PITCH && v[12] != 0.0 {
        let hl = sqrt(v[0] * v[0] + v[2] * v[2]);
        let l = sqrt(hl * hl + v[1] * v[1]);
        if l > 0.5 && l < 2.0 { s = v[1] / l; c = hl / l; }
    }
    let deg = 180.0 / core::f32::consts::PI;
    *dbg(57) = (crate::meter::atan2(s, c) * deg * 10.0) as i32 as u32;
    let mut e = crate::meter::atan2(s, c) + TA_LIFT / deg;
    e = e.max(-60.0 / deg).min(75.0 / deg);
    *dbg(53) = (e * deg * 10.0) as i32 as u32;
    crate::meter::sincos(e)
}
/// The launch speed (cm/s) that carries the throw `range` cm on flat ground from TA_LAUNCH_H up at LiftDeg (so with
/// the camera level a charge still means MinCm..MaxCm, as before Pitch): range(v) = v c / g (v s + sqrt(v^2 s^2 + 2 g h)),
/// solved by bisection.
unsafe fn speed_for(range: f32) -> f32 {
    let (s, c) = crate::meter::sincos(TA_LIFT * core::f32::consts::PI / 180.0);
    let g = TA_GRAVITY;
    let r = |v: f32| v * c / g * (v * s + sqrt(v * v * s * s + 2.0 * g * TA_LAUNCH_H));
    let (mut lo, mut hi) = (10.0f32, 20_000.0f32);
    for _ in 0..40 { let m = 0.5 * (lo + hi); if r(m) < range { lo = m; } else { hi = m; } }
    0.5 * (lo + hi)
}
/// Flies the parabola from `a` (horizontal speed vh along (fx, fz), vertical vy, gravity TA_GRAVITY) in 1/30 s steps,
/// each step a scene ray; the first hit is the landing: a floor / ledge = there; a wall (the step was more sideways
/// than down) = WallBackCm short of it, on the ground below. Returns (spot, flight seconds, hit a wall). Nothing hit in
/// 5 s (thrown off a roof into the void) = where it is then.
unsafe fn trace(nv: &Nav, a: [f32; 3], fx: f32, fz: f32, vh: f32, vy: f32) -> ([f32; 3], f32, bool) {
    let dt = 1.0f32 / 30.0;
    let (mut prev, mut t) = (a, 0.0f32);
    for _ in 0..150 {
        let t1 = t + dt;
        let cur = [a[0] + fx * vh * t1, a[1] + vy * t1 - 0.5 * TA_GRAVITY * t1 * t1, a[2] + fz * vh * t1];
        if let Some(hd) = first_hit(nv, prev, cur) {
            let d = [cur[0] - prev[0], cur[1] - prev[1], cur[2] - prev[2]];
            let seg = sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]).max(0.01);
            let f = (hd / seg).min(1.0);
            let hit = [prev[0] + d[0] * f, prev[1] + d[1] * f, prev[2] + d[2] * f];
            let th = t + dt * f;
            if -d[1] > vh * dt { return (hit, th, false); }
            // a wall: back off along the throw (never behind its start), then the ground below
            let ha = sqrt((hit[0] - a[0]) * (hit[0] - a[0]) + (hit[2] - a[2]) * (hit[2] - a[2]));
            let back = TA_WALL_BACK.min(ha);
            let (sx, sz) = (hit[0] - fx * back, hit[2] - fz * back);
            let top = hit[1] + 20.0;
            let gy = match first_hit(nv, [sx, top, sz], [sx, top - 800.0, sz]) { Some(g) => { *dbg(15) += 1; top - g } None => hit[1] };
            return ([sx, gy, sz], th, true);
        }
        prev = cur; t = t1;
    }
    (prev, t, false)
}

/// A pending event due at game time `at`: true = not now (still waiting, or dropped). The clock went back (an F9 load or
/// a respawn restarts the level's game time while a throw was in flight: bughunt-combat.md #2) = the event belongs to
/// the level copy before the load: `slot` (its target / item) is cleared and dbg[66] counts it, as noise_frame,
/// coin.rs and knives.rs's landing already do. These used to FIRE at once instead (a hit / Die / drop retry on an old
/// pointer, a phantom noise at the old spot). [Throw] DropStale=0 = that old behaviour (tests: mutate proof).
pub(crate) static TA_DROP_STALE: AtomicUsize = AtomicUsize::new(1);
pub(crate) unsafe fn stale_or_wait(now: f32, at: f32, slot: *mut usize) -> bool {
    if now + 5.0 < at {
        if TA_DROP_STALE.load(SeqCst) != 0 { *slot = 0; *dbg(66) += 1; return true; }
        return false;                                           // old: fire now
    }
    now < at
}

/// A drop 47 ignored (the item still in his hand DropRetryMs after the throw's MSG_DROPITEM) is sent once more.
/// dbg[50] = retries.
unsafe fn retry_frame(nv: &Nav, now: f32) {
    let (w, at, pos) = TA_RETRY;
    if w == 0 || stale_or_wait(now, at, core::ptr::addr_of_mut!(TA_RETRY.0)) { return; }
    TA_RETRY.0 = 0;
    let h = hero(nv);
    if h == 0 || !ok(h, 0x50) || u32at(h + 0x4c) != w || !ok(w - 4, 4) { return; }
    ds_expect(w, pos);
    if hero_item_msg(nv, h, b"MSG_DROPITEM\0", u32at(w - 4)) { *dbg(50) += 1; }
    if TA_FLY.0 == w { TA_FLY.3 = now; }
}

/// Playtest snapshot (playtest.rs, F12): the counters that say what G did, as a JSON array (dbg 0..2, 12, 13, 48..57).
pub(crate) unsafe fn ta_snapshot(out: &mut [u32; 16]) -> bool {
    if TA_ON.load(SeqCst) == 0 { return false; }
    let idx = [0usize, 1, 2, 12, 13, 14, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57];
    for (k, i) in idx.iter().enumerate() { out[k] = *dbg(*i); }
    true
}

// Stage 2: hits. A knife at the chest / head = the engine's knife kill (knives.rs knife_hit's call: the TLO message
// handler 0x0fdf34d0 with ProjectileHit [tlo+0x899] and NO hit info -> the conversion 0x0fdfe170 gives a knife (type 6)
// damage -2 = being.sdl's instant death: ragdoll, ActorDeadRef / KillPerson credit). A knife in an arm or a leg = the
// same message WITH hit info (direction +0xc, position +0x2c: disarm.rs c47menu_disarm_test_hit's block), so the engine
// finds the bone (char vfunc 0x6c0), the zone and LinkNum, and deals a knife's damage = the zone's factor alone
// (re-weapons-knife.md): damage only. Other items: no damage (a gun's ref would deal its BULLET damage through
// 0xfdfe170), they fall at his feet; stage 3 adds their noise.
const ZONE_CHEST: u32 = 1;
const ZONE_ARM: u32 = 2;
const ZONE_LEG: u32 = 3;
const TLO_MSG: usize = 0x0fdf_34d0;
const RESOLVE: usize = 0x0fdf_3380;                         // ref -> object (fastcall, ecx = ref)
const VT_WEAPON_GROUP: usize = 0x0fec_827c;
static TA_TEST_LAT: AtomicUsize = AtomicUsize::new(0);      // test: shift the next throw's line sideways (cm, i32 bits)
static mut TA_LAST_REF: usize = 0;                         // test: the last thrown item's ref (for the pickup export)
static mut TA_SPEED: f32 = 2000.0;
static mut TA_REACH: f32 = 60.0;
static mut TA_LAT_ARM: f32 = 60.0;
static mut TA_LAT_CHEST: f32 = 25.0;
static mut TA_LEG_FRAC: f32 = 0.8;
static mut TA_DIE_S: f32 = 0.3;                            // [Throw] DieMs: the Die fallback's wait (0 = none)
static mut TA_WAKE: bool = true;                           // [Throw] WakeIdle: a swallowed kill wakes the script (send_hit)
#[derive(Clone, Copy)]
struct Hit { t: usize, at: f32, zone: u32, knife: bool, gref: usize, pos: [f32; 3], dir: [f32; 3], w: usize, spot: [f32; 3] }
static mut TA_HIT: Hit = Hit { t: 0, at: 0.0, zone: 0, knife: false, gref: 0, pos: [0.0; 3], dir: [0.0; 3], w: 0, spot: [0.0; 3] };

unsafe fn obj_of_ref(nv: &Nav, r: usize) -> usize {
    let f: unsafe extern "fastcall" fn(usize) -> usize = core::mem::transmute(rl(nv, RESOLVE));
    f(r)
}
/// A knife's weapon group (type 6 at +0xd9, or a knife-like name: knives.rs holding_knife's test).
unsafe fn is_knife(nv: &Nav, gref: usize) -> bool {
    if gref == 0 { return false; }
    let g = obj_of_ref(nv, gref);
    if !ok(g, 0x13c) || u32at(g) != rl(nv, VT_WEAPON_GROUP) { return false; }
    if u32at(g + 0xd9) & 0xff == 6 { return true; }
    let nm = u32at(g + 0x34);
    if !ok(nm, 2) { return false; }
    let mut s = [0u8; 48]; let mut n = 0;
    while n < 47 && ok(nm + n, 1) && *((nm + n) as *const u8) != 0 { s[n] = *((nm + n) as *const u8); n += 1; }
    [&b"knife"[..], b"cleaver", b"shuriken"].iter().any(|p| s[..n].windows(p.len()).any(|w| w.eq_ignore_ascii_case(p)))
}
unsafe fn alive_char(nv: &Nav, t: usize) -> bool {
    // ok() first: t may be a pointer kept across frames (TA_HIT.t, TA_DIE_CHECK) into a level copy a load freed
    ok(t, 0xa48) && u32at(t) == rl(nv, VT_TLO) && *((t + 0x76e) as *const u8) != 1 && u32at(t + 0xa43) != 0
}
unsafe fn pos_of(t: usize) -> Option<[f32; 3]> {
    let g = u32at(t + 0x44);
    if !ok(g, 0x14) { return None; }
    let p = core::slice::from_raw_parts((g + 8) as *const f32, 3);
    Some([p[0], p[1], p[2]])
}
/// The hit lands after the flight time (game thread).
unsafe fn hit_frame(nv: &Nav, now: f32) {
    let hit = TA_HIT;
    if hit.t == 0 || stale_or_wait(now, hit.at, core::ptr::addr_of_mut!(TA_HIT.t)) { return; }
    TA_HIT.t = 0;
    if alive_char(nv, hit.t) && ok(hit.t, 0x900) {
        if hit.knife { send_hit(nv, &hit); } else { *dbg(22) += 1; }   // other items: no damage
    }
    TA_NOISE = (now, hit.spot); TA_SND = SND_FLESH; TA_VICTIM = (hit.t, now);
    // then the item leaves 47's hand and lands at the victim's feet
    let h = hero(nv);
    if h != 0 && ok(h, 0x50) { *dbg(28) = u32at(h + 0x4c) as u32; *dbg(29) = hit.w as u32; }
    if h != 0 && ok(h, 0x50) && u32at(h + 0x4c) == hit.w && ok(hit.w - 4, 4) {
        ds_expect(hit.w, hit.spot);
        if !hero_item_msg(nv, h, b"MSG_DROPITEM\0", u32at(hit.w - 4)) { *dbg(14) += 1; }
    }
}
unsafe fn send_hit(nv: &Nav, hit: &Hit) {
    let mut hi = [0u32; 32];
    hi[3] = hit.dir[0].to_bits(); hi[4] = hit.dir[1].to_bits(); hi[5] = hit.dir[2].to_bits();
    hi[11] = hit.pos[0].to_bits(); hi[12] = hit.pos[1].to_bits(); hi[13] = hit.pos[2].to_bits();
    let info = if hit.zone == ZONE_CHEST { 0 } else { hi.as_ptr() as u32 };
    let blk: [u32; 8] = [info, 0, scene_int(nv, b"HitmanGround\0") as u32, hit.gref as u32, 0, 0, 0, 0];
    let f: unsafe extern "thiscall" fn(usize, u32, *const u32) -> u32 = core::mem::transmute(rl(nv, TLO_MSG));
    *dbg(26) = f(hit.t, u32at(hit.t + 0x899) as u32, blk.as_ptr());
    *dbg(27) = hit.gref as u32;
    *dbg(if hit.zone == ZONE_CHEST { 23 } else { 24 }) += 1;
    // The script runs the event synchronously inside the post (debugger, 2026-12-08: gsc 0x0fc19b74 queue loop ->
    // handler 0x0fc1ca54 -> being.sdl's instant death -> Die, all before f returns). So dead now = the engine's kill
    // (ragdoll, kill credit); alive = the brain's CURRENT STATE swallowed it (a latent wait whose handleEvent has an empty
    // UnknownEvent, e.g. C1_2's limo state C1_2_BlueBase.sLeaveCar waiting for CutSequence_End; bullets do nothing
    // there either) -> the Die fallback right away. dbg[38] = engine kills, dbg[39] = swallowed hits.
    if hit.zone == ZONE_CHEST {
        if *((hit.t + 0x76e) as *const u8) == 1 { *dbg(38) += 1; }
        else {
            *dbg(39) += 1;
            // WakeIdle (knife-idle-kill.md): put his script in Being.Idle (no handleEvent of its own: the class handler,
            // being.sdl's SE_ProjectileHit, answers) and send the hit again -> the engine's own instant death (ragdoll,
            // Dead state: ActorDeadRef / KillPerson = kill credit). Still alive -> the Die fallback as before.
            if TA_WAKE && crate::saves::set_state(hit.t, b"Being.Idle", true, b"") {
                f(hit.t, u32at(hit.t + 0x899) as u32, blk.as_ptr());
                *dbg(64) += 1;
                if *((hit.t + 0x76e) as *const u8) == 1 { *dbg(65) += 1; return; }
            }
            if TA_DIE_S > 0.0 { TA_DIE_CHECK = (hit.t, hit.at); }
        }
    }
}
// Stage 3: the landing noise. When the item lands (a miss: the throw length / SpeedCmS after the release; a hit: at
// the hit) everyone within NoiseCm hears it: coin.rs' Msg_Sound with the coin's sound type 21 (NoiseType), so
// Guard.sdl's rr_coin patch answers it (an idle guard who can't see 47 walks over to look; one who sees 47 is not
// fooled). build_mod patches Guard.sdl when `coin` or `throw_any` is on.
static mut TA_NOISE: (f32, [f32; 3]) = (-1.0, [0.0; 3]);
static mut TA_NOISE_CM: f32 = 1500.0;
static mut TA_VICTIM: (usize, f32) = (0, -1.0);               // the last character a thrown item hit, game time (noise.rs)
/// noise.rs victim_drop: (the last character a thrown item hit, when).
pub(crate) unsafe fn ta_victim() -> (usize, f32) { TA_VICTIM }
static mut TA_NOISE_TYPE: u32 = crate::coin::COIN_TYPE;
unsafe fn noise_frame(nv: &Nav, now: f32) {
    let (at, sp) = TA_NOISE;
    if at < 0.0 { return; }
    if now + 5.0 < at { TA_NOISE.0 = -1.0; return; }           // the clock went back (a load)
    if now < at { return; }
    TA_NOISE.0 = -1.0;
    if TA_TEST_VICTIM != 0 { TA_VICTIM = (TA_TEST_VICTIM, now); TA_TEST_VICTIM = 0; }
    if TA_SOUND { impact_sound(nv, sp, TA_SND); }
    if TA_NOISE_CM <= 0.0 { return; }
    let told = crate::coin::sound_event(nv, sp, TA_NOISE_CM, TA_NOISE_TYPE);
    *dbg(32) += 1; *dbg(33) += told; *dbg(34) = told;
    for i in 0..3 { *dbg(35 + i) = sp[i].to_bits(); }
}

// The landing / impact SOUND (owner 2026-12-08: "a thrown item makes an appropriate and audible sound"). Static
// reading (HitmanDlc, 2026-12-08): the engine plays a named sound SET at a world position in 0x0fe636b0 (its leaves'
// "Rustle_Leaves", block 0x0fe637af..0x0fe6383d) and the same way a dropped item's rigid body plays its DropSound on
// its first contact (collision step 0x0fe68bf0). Knives and bottles have DropSound 0 (C1_2 data), so they land
// silently, and the item's own sound plays once only (SetSndInfo count 1, often on a graze at the release). So at the
// landing (or the hit) noise_frame plays a set here:
//   snd = [sysi+0x38f5] (0 without Sound.dll: headless tests), mgr = [snd+0x1c]; set ref = mgr vfunc 0xb4(name)
//   (thiscall, ret 4); set = 0x0fe4f730(ecx = ref) (handle resolve, fastcall-like, plain ret); sound = set vfunc
//   8() (a member of the set); then the scene root [[sysi+0x59]+0x10a] vfunc 0x3b8 = 0x0fd6ffc0(&mat9, &pos, sound,
//   0, 0, 0) (ret 0x18): a ZSNDOBJ child at pos, started, one-shot. mat9 = 0x0fe78870's {0,0,1, 0,1,0, 1,0,0}.
// Sets in every mission level's Pack.SPK: Impact_Metal (knife, gun), Impact_Glass_small (bottle / glass),
// Impact_Wood (anything else), Impact_Flesh (a hit on a person), Impact_Undefined (fallback when one is missing).
// [Throw] Sound=1. c47menu_tsnd: [0] tries, [1] no sound manager (muted run), [2] set not found, [3] played (ZSNDOBJ
// made), [4] last kind (1 metal, 2 glass, 3 wood, 4 flesh), [5] last ZSNDOBJ, [6] / [7] metal / flesh tries.
const SND_METAL: u32 = 1;
const SND_GLASS: u32 = 2;
const SND_WOOD: u32 = 3;
const SND_FLESH: u32 = 4;
const SND_RESOLVE: usize = 0x0fe4_f730;
static mut TA_SND: u32 = SND_WOOD;
static mut TA_SOUND: bool = true;                            // [Throw] Sound
#[no_mangle]
pub static mut c47menu_tsnd: [u32; 8] = [0; 8];
/// The sound kind for a thrown item: knife / gun = metal, a name with bottle / glass / vase = glass, else wood.
unsafe fn item_snd(nv: &Nav, gref: usize) -> u32 {
    if gref == 0 { return SND_WOOD; }
    let g = obj_of_ref(nv, gref);
    if !ok(g, 0x40) { return SND_WOOD; }
    if is_knife(nv, gref) || u32at(g) == rl(nv, VT_WEAPON_GROUP) { return SND_METAL; }
    let nm = u32at(g + 0x34);
    if !ok(nm, 2) { return SND_WOOD; }
    let mut s = [0u8; 48]; let mut n = 0;
    while n < 47 && ok(nm + n, 1) && *((nm + n) as *const u8) != 0 { s[n] = *((nm + n) as *const u8); n += 1; }
    if [&b"bottle"[..], b"glass", b"vase", b"jar"].iter().any(|p| s[..n].windows(p.len()).any(|w| w.eq_ignore_ascii_case(p))) { SND_GLASS } else { SND_WOOD }
}
unsafe fn impact_sound(nv: &Nav, pos: [f32; 3], kind: u32) {
    let d = &mut *core::ptr::addr_of_mut!(c47menu_tsnd);
    d[0] += 1; d[4] = kind;
    if kind == SND_METAL { d[6] += 1; } else if kind == SND_FLESH { d[7] += 1; }
    let iat = rl(nv, SYS_IAT);
    if !ok(iat, 4) { return; }
    let si = u32at(u32at(iat));
    if !ok(si, 0x38fc) { return; }
    let snd = u32at(si + 0x38f5);
    if !ok(snd, 0x20) || !ok(u32at(snd + 0x1c), 4) || !ok(u32at(u32at(snd + 0x1c)), 0xb8) { d[1] += 1; return; }
    let mgr = u32at(snd + 0x1c);
    let x = u32at(si + 0x59);
    if !ok(x, 0x110) { return; }
    let root = u32at(x + 0x10a);
    if !ok(root, 4) || !ok(u32at(root), 0x3bc) { return; }
    let name: &[u8] = match kind { SND_METAL => b"Impact_Metal\0", SND_GLASS => b"Impact_Glass_small\0",
                                   SND_FLESH => b"Impact_Flesh\0", _ => b"Impact_Wood\0" };
    let find: unsafe extern "thiscall" fn(usize, *const u8) -> u32 = core::mem::transmute(u32at(u32at(mgr) + 0xb4));
    let mut r = find(mgr, name.as_ptr());
    if r == 0 { r = find(mgr, b"Impact_Undefined\0".as_ptr()); }
    if r == 0 { d[2] += 1; return; }
    let resolve: unsafe extern "fastcall" fn(u32) -> usize = core::mem::transmute(rl(nv, SND_RESOLVE));
    let set = resolve(r);
    if !ok(set, 4) || !ok(u32at(set), 0xc) { d[2] += 1; return; }
    let pick: unsafe extern "thiscall" fn(usize) -> u32 = core::mem::transmute(u32at(u32at(set) + 8));
    let sref = pick(set);
    if sref == 0 { d[2] += 1; return; }
    let mat: [f32; 9] = [0.0, 0.0, 1.0, 0.0, 1.0, 0.0, 1.0, 0.0, 0.0];
    let play: unsafe extern "thiscall" fn(usize, *const f32, *const f32, u32, u32, u32, u32) -> usize =
        core::mem::transmute(u32at(u32at(root) + 0x3b8));
    let o = play(root, mat.as_ptr(), pos.as_ptr(), sref, 0, 0, 0);
    d[5] = o as u32;
    if o != 0 { d[3] += 1; }
}

// Flight arc (debugger, 2026-12-07; tasks/notes/bm-throw-log.md). A dropped item's rigid body: the component item
// vfunc 0x248("ZGEOM_QRigidBody", 1) (vtable 0x0febc95c) takes messages through its vfunc 0xc(0x80, &arg, id) and
// hands them to a separate dynamics object (vtable 0x0fece324, +8 = the item; not reachable from the item): its
// handler 0x0fe677f0 runs "SetVelocity" = its vfunc 0x58 0x0fe671b0. That is a Verlet body of 4 particles
// ([[dyn+0x50]+0xf] + i*0x39, i = 1..4; +0xc position, +0x18 previous): SetVelocity sets every previous position to
// rotB * rotA^-1 * (p - centre) + centre + (posA - posB), with arg = { rotA 3x3, rotB 3x3, posA, posB, dt } (0x64 B;
// dt unused). Velocity = (position - previous) per step, one step per frame. 47's drop (0x0fd9e2a0) places the item
// (0x160, drop_spot), then events 1 / 2 re-initialise the body (event 2 = 0x0fe67060) and Activate wakes it, so a
// SetVelocity sent before the drop returns is lost (the 2026-12-07 attempt). Measured (particles written from the
// test): previous = position - 20 cm up -> 18.1 cm in the first frame, then -1.8 cm per frame per frame (gravity
// ~1620 cm/s2 at 30 fps, no damping). So on the first frame after the item left his hand: SetVelocity with
// identity rotations, posA = 0, posB = v * dt, v ballistic from the launch point to the spot in dist / SpeedCmS
// seconds (min 0.25 s). dbg[40] = SetVelocity messages sent, [41] = flight ms, [42..44] = v (cm/s) bits,
// [45] = timeouts (still in his hand 3 s after the release).
static mut TA_ARC: bool = true;
static mut TA_FLY: (usize, [f32; 3], [f32; 3], f32, u32) = (0, [0.0; 3], [0.0; 3], 0.0, 0);   // item, from, to, t, sent
static mut TA_LAST_NOW: f32 = 0.0;
const TA_LET_GO_S: f32 = 0.43;                               // 47's drop lets go 400-433 ms after MSG_DROPITEM
const TA_GRAVITY: f32 = 1620.0;
const TA_DRAG_K: f32 = 0.989;
unsafe fn fly_frame(nv: &Nav, now: f32) {
    let dt = now - TA_LAST_NOW;
    TA_LAST_NOW = now;
    let (w, from, spot, t0, sent) = TA_FLY;
    if w == 0 { return; }
    if now < t0 || now > t0 + 3.0 { TA_FLY.0 = 0; if sent == 0 { *dbg(45) += 1; } return; }
    if !(dt > 0.001 && dt < 0.2) { return; }
    let h = hero(nv);
    if h == 0 || !ok(h, 0x50) || u32at(h + 0x4c) == w || !ok(w, 4) || !ok(u32at(w), 0x24c) { return; }
    // thrown from inside an elevator car: the drop woke no body (elevator.rs el_knife_out)
    if TA_DROP_RB.1 != u32at(w - 4) && sent == 0 {
        let rb = crate::elevator::el_knife_out(nv, w, t0, from, spot);
        // the SetVelocity on the next frame: the woken body takes its particles from the geom in the physics step
        if rb != 0 { TA_DROP_RB = (rb, u32at(rb + 0x38)); return; }
    }
    let rb = TA_DROP_RB.0;
    if rb == 0 || TA_DROP_RB.1 != u32at(w - 4) || !ok(rb, 0x40) || !ok(u32at(rb), 0x10) { return; }
    let id = msg_id(nv, b"SetVelocity\0");
    if id == 0 { return; }
    let d = [spot[0] - from[0], spot[1] - from[1], spot[2] - from[2]];
    // the traced flight time (Pitch: a lob flies longer than its length / SpeedCmS)
    let t = TA_FLY_T.max(0.25) - sent as f32 * dt;
    // drag: the body keeps k of its velocity per frame (measured: horizontal steps 174 / 168 / 163 cm per 3 frames
    // -> k ~0.989), so n frames cover v dt (1 - k^n) / (1 - k), not v dt n: scale v up by n (1 - k) / (1 - k^n)
    let n = (t / dt).max(1.0);
    let mut kn = 1.0f32; let mut i = 0.0f32;
    while i < n { kn *= TA_DRAG_K; i += 1.0; }
    let boost = n * (1.0 - TA_DRAG_K) / (1.0 - kn).max(0.01);
    // the traced launch velocity when there is one (a wall hit: the item climbs and meets the wall itself; solving
    // launch -> the ground below the wall in the short flight time threw it DOWN at the wall: test_throw_g 2026-12-08),
    // else the ballistic velocity from the launch point to the spot in t
    let v = if TA_FLY_V[0] != 0.0 || TA_FLY_V[1] != 0.0 || TA_FLY_V[2] != 0.0 {
        [TA_FLY_V[0] * boost, TA_FLY_V[1] * boost, TA_FLY_V[2] * boost]
    } else { [d[0] / t * boost, (d[1] / t + 0.5 * TA_GRAVITY * t) * boost, d[2] / t * boost] };
    let mut arg = [0.0f32; 25];
    for i in 0..3 { arg[i * 4] = 1.0; arg[9 + i * 4] = 1.0; }
    for k in 0..3 { arg[0x15 + k] = v[k] * dt; }
    arg[24] = dt;
    let ev: unsafe extern "thiscall" fn(usize, u32, usize, usize) = core::mem::transmute(u32at(u32at(rb) + 0xc));
    ev(rb, 0x80, arg.as_ptr() as usize, id);
    TA_FLY.4 = sent + 1;
    if sent + 1 >= 1 { TA_FLY.0 = 0; }
    *dbg(40) += 1; *dbg(41) = (t * 1000.0) as u32;
    for k in 0..3 { *dbg(42 + k) = v[k].to_bits(); }
}

// Stage 4 (playtest 019, owner: "a real knife flies through the air and hits whoever it actually reaches"): a thrown
// knife is no longer aimed at anyone at the release. It leaves the hand like a miss (drop at the launch point +
// fly_frame's one SetVelocity: the engine's own rigid body flies the traced arc at real speed and stops at walls and
// floors by itself), and every frame kf_frame follows it: its world position (item vfunc 0x190, disarm.rs item_pos'
// call) from the last frame to this one is a segment, tested against a vertical capsule round every living character
// (round his group position, feet -10 .. +185 cm: HeadRadiusCm at the head, HitRadiusCm at the torso, 60 % of it
// at the legs) and the scene ray (first_hit). The first character the
// segment passes through before any wall is hit: the height there picks the zone (>= HeadCm head, >= LegCm torso,
// lower = leg; torso further out than ChestCm from his middle = arm): head / torso = send_hit's engine knife kill,
// arm / leg = damage only. Then the knife's body gets a zero SetVelocity (it drops where it hit him, by the body) and
// the landing noise sounds there. A wall / floor first, or nothing for 5 s: tracking ends, the knife lies where the
// body came to rest (the miss noise at the traced landing time stays). The rigid body does not collide with characters
// (it passed through them in the 2026-12-07 arc tests), so this test is the only thing that hits anyone.
// dbg: [58] knife flights started, [59] characters hit by a flight, [60] flights stopped by the scene first, [61] last
// hit's height over his feet cm, [62] its distance from his middle cm, [63] frames followed in the last flight;
// [18] / [19] / [20] / [21] = victim, zone, 47-to-hit distance, side offset as in stage 2.
#[derive(Clone, Copy)]
struct KFlight { w: usize, gref: usize, t0: f32, prev: [f32; 3], have: bool, still: u32, dir: [f32; 3] }
static mut TA_KF: KFlight = KFlight { w: 0, gref: 0, t0: 0.0, prev: [0.0; 3], have: false, still: 0, dir: [0.0; 3] };
const KF_END_CM: f32 = 15.0;
/// Tests (diagnosis): [0] segments tested, [1] scene ray hits, [2] / [3] last hit distance / segment length cm, [4] why
/// the last flight ended at the scene (1 a wall before the end, 2 bounced)
#[no_mangle]
pub static mut c47menu_kf: [u32; 8] = [0; 8];
static mut TA_KFLIGHT: bool = true;                         // [Throw] KnifeFlight
static mut TA_HIT_R: f32 = 40.0;                            // [Throw] HitRadiusCm
static mut TA_HEAD_CM: f32 = 150.0;                         // [Throw] HeadCm
static mut TA_HEAD_R: f32 = 20.0;                           // [Throw] HeadRadiusCm
static mut TA_LEGTOP_CM: f32 = 90.0;                        // [Throw] LegCm
unsafe fn item_world(item: usize) -> Option<[f32; 3]> {
    if !ok(item, 4) || !ok(u32at(item), 0x194) { return None; }
    let mut m = [0f32; 16]; let mut p = [0f32; 4];
    let f: unsafe extern "thiscall" fn(usize, *mut f32, *mut f32) = core::mem::transmute(u32at(u32at(item) + 0x190));
    f(item, m.as_mut_ptr(), p.as_mut_ptr());
    if p.iter().take(3).any(|v| !v.is_finite() || v.abs() > 1.0e6) { None } else { Some([p[0], p[1], p[2]]) }
}
/// A zero SetVelocity to the knife's woken body (previous = position for every particle): it falls straight down.
unsafe fn kf_stop(nv: &Nav, w: usize) {
    let rb = TA_DROP_RB.0;
    if rb == 0 || !ok(w - 4, 4) || TA_DROP_RB.1 != u32at(w - 4) || !ok(rb, 0x40) || !ok(u32at(rb), 0x10) { return; }
    let id = msg_id(nv, b"SetVelocity\0");
    if id == 0 { return; }
    let mut arg = [0.0f32; 25];
    for i in 0..3 { arg[i * 4] = 1.0; arg[9 + i * 4] = 1.0; }
    arg[24] = 1.0 / 30.0;
    let ev: unsafe extern "thiscall" fn(usize, u32, usize, usize) = core::mem::transmute(u32at(u32at(rb) + 0xc));
    ev(rb, 0x80, arg.as_ptr() as usize, id);
}
unsafe fn kf_frame(nv: &Nav, now: f32) {
    let f = TA_KF;
    if f.w == 0 { return; }
    if now < f.t0 || now > f.t0 + 5.0 { TA_KF.w = 0; return; }
    let h = hero(nv);
    if h == 0 || !ok(h, 0x8f4) { return; }
    // still in his hand, or the launch velocity not sent yet (fly_frame clears TA_FLY once it has sent it)
    if u32at(h + 0x4c) == f.w || TA_FLY.0 == f.w { return; }
    let cur = match item_world(f.w) { Some(c) => c, None => return };
    TA_KF.prev = cur;
    if !f.have { TA_KF.have = true; *dbg(63) = 0; return; }
    *dbg(63) += 1;
    let a = f.prev;
    let d = [cur[0] - a[0], cur[1] - a[1], cur[2] - a[2]];
    let len = sqrt(d[0] * d[0] + d[1] * d[1] + d[2] * d[2]);
    if len < 0.5 { TA_KF.still += 1; if TA_KF.still > 15 { TA_KF.w = 0; } return; }
    TA_KF.still = 0;
    let hd2 = d[0] * d[0] + d[2] * d[2];
    // the first character the segment passes through (fraction along it, victim, closest point, distance from his axis)
    let (mut best, mut vic, mut at, mut side) = (2.0f32, 0usize, [0.0f32; 3], 0.0f32);
    let mut feet = 0.0f32;
    for_objects(nv, &mut |t| {
        if t == h || !alive_char(nv, t) { return; }
        let q = match pos_of(t) { Some(q) => q, None => return };
        let s = if hd2 > 0.01 { (((q[0] - a[0]) * d[0] + (q[2] - a[2]) * d[2]) / hd2).max(0.0).min(1.0) } else { 0.0 };
        let c = [a[0] + d[0] * s, a[1] + d[1] * s, a[2] + d[2] * s];
        let r = sqrt((c[0] - q[0]) * (c[0] - q[0]) + (c[2] - q[2]) * (c[2] - q[2]));
        let up = c[1] - q[1];
        // his shape: a head HeadRadiusCm round up to 185 cm (test 2026-12-08: a 40 cm column to 195 cm "hit" a knife
        // passing 37 cm off at 191 cm, over his head), torso + arms HitRadiusCm, legs 60 % of it
        let rad = if up >= TA_HEAD_CM { TA_HEAD_R } else if up >= TA_LEGTOP_CM { TA_HIT_R } else { TA_HIT_R * 0.6 };
        // diagnosis: the closest pass of this flight to anyone (c47menu_kf [5] distance, [6] height over his feet)
        let kd = &mut *core::ptr::addr_of_mut!(c47menu_kf);
        if (r as u32) < kd[5] { kd[5] = r as u32; kd[6] = up as i32 as u32; }
        if r > rad || up < -10.0 || up > 185.0 || s >= best { return; }
        // the zone's "side" is how far his middle is off the knife's line (test 2026-12-08: a knife flying 3 cm off
        // his middle met his 40 cm torso column 28 cm in front of him; that is a chest hit, not an arm)
        let lat = if hd2 > 0.01 { ((q[0] - a[0]) * d[2] - (q[2] - a[2]) * d[0]).abs() / sqrt(hd2) } else { r };
        best = s; vic = t; at = c; side = lat; feet = q[1];
    });
    // the scene first (a wall / the floor before him): the rigid body takes it from here; a hit within 30 cm of the
    // victim's point is his own body (the ray sees characters: knives.rs, 47 at 57-63 cm)
    // A ray hit at the segment's end is the knife itself (test 2026-12-08: every first segment "hit" there), so only a
    // hit KfEndCm or more before the end counts. A knife the body bounced back off a wall / the floor (its step turned
    // more than 60 deg from the last one) is done too: it lies where the engine drops it.
    let scene = first_hit(nv, a, cur);
    let kd = &mut *core::ptr::addr_of_mut!(c47menu_kf);
    kd[0] += 1;
    if let Some(sd) = scene { kd[1] += 1; kd[2] = sd as u32; kd[3] = len as u32; }
    let bounced = f.dir != [0.0; 3] && (d[0] * f.dir[0] + d[1] * f.dir[1] + d[2] * f.dir[2]) / len < 0.5;
    TA_KF.dir = [d[0] / len, d[1] / len, d[2] / len];
    let wall = match scene { Some(sd) => sd < len - KF_END_CM && (vic == 0 || sd < best * len - 30.0), None => false };
    if wall || (bounced && vic == 0) {
        TA_KF.w = 0; *dbg(60) += 1; kd[4] = wall as u32 | (bounced as u32) << 1;
        if TA_NOISE.0 > now { TA_NOISE = (now, cur); }       // it met the wall / floor now: the landing sound and noise here
        return;
    }
    if vic == 0 { return; }
    TA_KF.w = 0;
    let up = at[1] - feet;
    let zone = if up >= TA_HEAD_CM { ZONE_CHEST } else if up >= TA_LEGTOP_CM { if side > TA_LAT_CHEST { ZONE_ARM } else { ZONE_CHEST } } else { ZONE_LEG };
    let dir = [d[0] / len, d[1] / len, d[2] / len];
    let hit = Hit { t: vic, at: now, zone, knife: true, gref: f.gref, pos: at, dir, w: f.w, spot: at };
    *dbg(18) = vic as u32; *dbg(19) = zone;
    let p = [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)];
    *dbg(20) = sqrt((at[0] - p[0]) * (at[0] - p[0]) + (at[2] - p[2]) * (at[2] - p[2])) as u32;
    *dbg(21) = side as u32; *dbg(59) += 1; *dbg(61) = up.max(0.0) as u32; *dbg(62) = side as u32;
    send_hit(nv, &hit);
    kf_stop(nv, f.w);
    TA_NOISE = (now, at); TA_SND = SND_FLESH; TA_VICTIM = (vic, now);
}

/// Test export (test_knife_flight wall case): on the next game frame, cast the scene ray from 47's chest in 72
/// headings, 250..900 cm out, and keep the nearest hit with no character within 150 cm of it (the ray sees people).
/// c47menu_throw_scan = [requested/done (1 = asked, 2 = done), hit x, hit z, distance cm] (f32 after [0]).
static TA_SCAN_REQ: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub static mut c47menu_throw_scan: [f32; 4] = [0.0; 4];
#[no_mangle]
pub extern "system" fn c47menu_throw_test_scan() -> usize { unsafe { c47menu_throw_scan = [1.0, 0.0, 0.0, 0.0]; } TA_SCAN_REQ.store(1, SeqCst); TA_ON.load(SeqCst) }
unsafe fn scan_frame(nv: &Nav) {
    if TA_SCAN_REQ.swap(0, SeqCst) == 0 { return; }
    let h = hero(nv);
    if h == 0 || !ok(h, 0x8f4) { return; }
    let p = [f32at(h + 0x8e8), f32at(h + 0x8ec) + TA_LAUNCH_H, f32at(h + 0x8f0)];
    let (mut bx, mut bz, mut bd) = (0.0f32, 0.0f32, 0.0f32);
    for i in 0..72 {
        let (s, c) = crate::meter::sincos(i as f32 * 5.0 * core::f32::consts::PI / 180.0);
        let a = [p[0] + c * 60.0, p[1], p[2] + s * 60.0];
        let b = [p[0] + c * 900.0, p[1], p[2] + s * 900.0];
        let d = match first_hit(nv, a, b) { Some(d) => d + 60.0, None => continue };
        if d < 250.0 || (bd != 0.0 && d >= bd) { continue; }
        let (hx, hz) = (p[0] + c * d, p[2] + s * d);
        let mut person = false;
        for_objects(nv, &mut |t| {
            if person || u32at(t) != rl(nv, VT_TLO) || !ok(t, 0xa48) { return; }
            if let Some(q) = pos_of(t) { if (q[0] - hx) * (q[0] - hx) + (q[2] - hz) * (q[2] - hz) < 150.0 * 150.0 { person = true; } }
        });
        if !person { bx = hx; bz = hz; bd = d; }
    }
    c47menu_throw_scan = [2.0, bx, bz, bd];
}

/// The rigid-body component 47's drop just woke. Not item vfunc 0x248("ZGEOM_QRigidBody", 1): that ADDS a new one
/// (debugger 2026-12-07: a SetVelocity sent to it never reached the dropped body), and a dropped knife held two
/// QRigidBody components. So the drop's epilogue at 0x0fd9e8cf (`pop edi; pop esi; pop ebx; mov esp, ebp; pop ebp`,
/// right after its last rb message SetSndInfo, then `ret 4`) jumps to a stub that tells ta_drop_rb edi = that
/// component; the stub then runs those 6 bytes and the `ret 4`. TA_DROP_RB = (component, its geom ref [+0x38] = the
/// item's ref). dbg[46] = drops seen.
const TA_EPI_SITE: usize = 0x0fd9_e8cf;
const TA_EPI_ORIG: [u8; 9] = [0x5f, 0x5e, 0x5b, 0x8b, 0xe5, 0x5d, 0xc2, 0x04, 0x00];
static mut TA_DROP_RB: (usize, usize) = (0, 0);
unsafe extern "C" fn ta_drop_rb(rb: usize) {
    *dbg(46) += 1;
    if ok(rb, 0x3c) { TA_DROP_RB = (rb, u32at(rb + 0x38)); }
}
pub(crate) unsafe fn ta_install(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = rb(TA_EPI_SITE, PREF_BASE, dlc);
    if !same(site as *const u8, &TA_EPI_ORIG) { return false; }
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x60]);                                                 // pushad
    c.put(&[0x57]);                                                 // push edi = the component
    c.put(&[0xb8]); c.u32(ta_drop_rb as usize);                     // mov eax, ta_drop_rb
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04]);                         // call eax ; add esp, 4
    c.put(&[0x61]);                                                 // popad
    c.put(&TA_EPI_ORIG);                                            // the epilogue + ret 4
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let mut jmp = [0xe9, 0, 0, 0, 0, 0x90];                         // jmp stub ; nop
    jmp[1..5].copy_from_slice(&((mem as i32) - (site as i32 + 5)).to_le_bytes());
    let done = write(site as *mut u8, &jmp, vprot, fic);
    if done { *dbg(47) = 1; }
    done
}

// Die fallback (knives.rs check_kill's), only for a chest hit the guard's script swallowed (send_hit; the "idle C1_2
// door guard" of 2026-12-07 was a BlueLotusNegotiator still in the limo state sLeaveCar: tasks/notes/bm-throw-log.md
// 2026-12-08) -> the scripts' Die native 0x0fe009c0 (thiscall(tlo); death clip, +0x76e = 1; no ragdoll, no kill
// credit) on the next frame. [Throw] DieMs 0 = no fallback. dbg[31] = Die fallbacks used.
const DIE_NATIVE: usize = 0x0fe0_09c0;
static mut TA_DIE_CHECK: (usize, f32) = (0, 0.0);
unsafe fn die_check(nv: &Nav, now: f32) {
    let (t, at) = TA_DIE_CHECK;
    if t == 0 || stale_or_wait(now, at, core::ptr::addr_of_mut!(TA_DIE_CHECK.0)) { return; }
    TA_DIE_CHECK.0 = 0;
    if !alive_char(nv, t) { return; }
    let die: unsafe extern "thiscall" fn(usize) = core::mem::transmute(rl(nv, DIE_NATIVE));
    die(t);
    *dbg(31) += 1;
}

/// Test export (test_one_investigator): a thrown knife's landing at (x, y, z) (f32 bits) on the next frame - exactly
/// what noise_frame does when a real throw lands (the impact sound, then Msg_Sound 21 to everyone within NoiseCm).
/// `victim` != 0: as if the item hit that character (TA_VICTIM, noise.rs victim_drop) at the landing.
static mut TA_TEST_VICTIM: usize = 0;
#[no_mangle]
pub extern "system" fn c47menu_throw_test_noise(x: u32, y: u32, z: u32, victim: u32) -> usize {
    unsafe { TA_SND = SND_METAL; TA_NOISE = (0.0, [f32::from_bits(x), f32::from_bits(y), f32::from_bits(z)]); TA_TEST_VICTIM = victim as usize; }
    TA_ON.load(SeqCst)
}
/// Test export (test_throw_hits case load): as if the game clock had gone back `secs` seconds under the pending events
/// (an F9 load / a respawn while a throw flies restarts the level's game time): the pending hit, Die check, drop retry
/// and knives.rs's kill check are moved `secs` later. Returns bit 0 hit, 1 Die check, 2 drop retry, 3 knife check moved.
#[no_mangle]
pub extern "system" fn c47menu_throw_test_rewind(secs: u32) -> usize {
    unsafe {
        let d = secs as f32; let mut m = 0;
        if TA_HIT.t != 0 { TA_HIT.at += d; m |= 1; }
        if TA_DIE_CHECK.0 != 0 { TA_DIE_CHECK.1 += d; m |= 2; }
        if TA_RETRY.0 != 0 { TA_RETRY.1 += d; m |= 4; }
        if crate::knives::kn_test_rewind(d) { m |= 8; }
        m
    }
}
/// Test export: shift the next throw's line `cm` sideways (+ = 47's left), as if he aimed past the target's middle.
#[no_mangle]
pub extern "system" fn c47menu_throw_test_lat(cm: i32) -> usize { TA_TEST_LAT.store(cm as u32 as usize, SeqCst); TA_ON.load(SeqCst) }
/// Test export: 47 picks the last thrown item up again (MSG_PICKUPITEM with its ref, saves.rs hero_item_msg). Game
/// thread next frame; returns 1 when queued.
static TA_PICK_REQ: AtomicUsize = AtomicUsize::new(0);
#[no_mangle]
pub extern "system" fn c47menu_throw_test_pickup() -> usize { TA_PICK_REQ.store(1, SeqCst); unsafe { (TA_LAST_REF != 0) as usize } }
unsafe fn pick_frame(nv: &Nav) {
    if TA_PICK_REQ.swap(0, SeqCst) == 0 || TA_LAST_REF == 0 { return; }
    let h = hero(nv);
    if h != 0 && hero_ids_ok(nv, h) && hero_item_msg(nv, h, b"MSG_PICKUPITEM\0", TA_LAST_REF) { *dbg(25) += 1; }
}

/// At start: ini [Throw].
pub(crate) unsafe fn ta_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let g = |key: &[u8], d: i32| f(b"Throw\0".as_ptr(), key.as_ptr(), d, ini);
    TA_DROP_STALE.store((g(b"DropStale\0", 1) != 0) as usize, SeqCst);    // read even when off: knives.rs uses it too
    if g(b"Enabled\0", 0) == 0 { return; }
    TA_FOCUS_RESET.store((g(b"FocusReset\0", 1) != 0) as usize, SeqCst);
    TA_KEY.store(g(b"Key\0", 71).clamp(1, 254) as usize, SeqCst);
    TA_TAP_MS = g(b"TapMs\0", 200).clamp(50, 1000) as u32;
    TA_CHARGE_MS = g(b"ChargeMs\0", 800).clamp(100, 5000) as u32;
    TA_MIN_CM = g(b"MinCm\0", 150).clamp(50, 3000) as f32;
    TA_MAX_CM = (g(b"MaxCm\0", 750).clamp(50, 5000) as f32).max(TA_MIN_CM);
    TA_WALL_BACK = g(b"WallBackCm\0", 60).clamp(0, 300) as f32;
    TA_LOS_MASK = g(b"LosMask\0", 2) as i32;
    TA_ANIM = g(b"Anim\0", 1) != 0;
    TA_RAISE_FROM = g(b"RaiseFrom\0", 49).clamp(0, 200) as f64;
    TA_RAISE_TO = g(b"RaiseTo\0", 57).clamp(0, 200) as f64;
    TA_RAISE_SPEED = g(b"RaisePct\0", 25).clamp(1, 400) as f64 / 100.0;
    TA_HOLD_POSE = g(b"HoldPose\0", 1) != 0;
    TA_HOLD_AFTER = g(b"HoldAfterMs\0", 250).clamp(0, 5000) as f32 / 1000.0;
    TA_HOLD_SPAN = g(b"HoldFrames\0", 1).clamp(0, 20) as f64;
    TA_PITCH = g(b"Pitch\0", 1) != 0;
    TA_LIFT = (g(b"LiftDeg\0", 12) as i32).clamp(-45, 60) as f32;
    TA_RETRY_S = g(b"DropRetryMs\0", 1200).clamp(0, 10_000) as f32 / 1000.0;
    TA_SPEED = g(b"SpeedCmS\0", 2000).clamp(200, 10000) as f32;
    TA_ARC = g(b"Arc\0", 1) != 0;
    TA_REACH = g(b"ReachCm\0", 60).clamp(0, 300) as f32;
    TA_LAT_ARM = g(b"ArmCm\0", 60).clamp(10, 150) as f32;
    TA_LAT_CHEST = (g(b"ChestCm\0", 25).clamp(0, 150) as f32).min(TA_LAT_ARM);
    TA_LEG_FRAC = g(b"LegPct\0", 80).clamp(0, 100) as f32 / 100.0;
    TA_NOISE_CM = g(b"NoiseCm\0", 1500).clamp(0, 5000) as f32;
    TA_DIE_S = g(b"DieMs\0", 300).clamp(0, 30_000) as f32 / 1000.0;
    TA_WAKE = g(b"WakeIdle\0", 1) != 0;
    TA_NOISE_TYPE = g(b"NoiseType\0", crate::coin::COIN_TYPE as i32).clamp(0, 255) as u32;
    TA_KFLIGHT = g(b"KnifeFlight\0", 1) != 0;
    TA_SOUND = g(b"Sound\0", 1) != 0;
    crate::coin::lure_ini(f, ini);
    TA_HIT_R = g(b"HitRadiusCm\0", 40).clamp(5, 150) as f32;
    TA_HEAD_R = g(b"HeadRadiusCm\0", 20).clamp(5, 100) as f32;
    TA_HEAD_CM = g(b"HeadCm\0", 150).clamp(0, 250) as f32;
    TA_LEGTOP_CM = (g(b"LegCm\0", 90).clamp(0, 250) as f32).min(TA_HEAD_CM);
    *dbg(8) = 1;
    TA_ON.store(1, SeqCst);
}
