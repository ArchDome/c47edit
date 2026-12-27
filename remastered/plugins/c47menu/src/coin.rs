//! c47menu: the coin (Blood Money style distraction; feature `coin`, ini [Coin] Enabled=1, default off;
//! tasks/notes/coin-shop.md, re-weapons-syringe-coin.md).
//!
//! Infinite coins: the coin key ([Coin] Key, VK, default 89 = Y; unbound in the stock Hitman.cfg and in c47menu) throws one.
//! When it lands every character with a script brain
//! within RadiusCm of the spot gets the script event Msg_Sound exactly the way the engine sends heard sounds
//! (HitmanDlc 0xfdfda59: [[sysi]+0x38fd] vfunc 0x64(script object [tlo+0xa43], "Msg_Sound", &event); event = fx fy
//! fz, iSoundType, fDistance in m, rOwner, 2 more), with the coin's own sound type 21. Guard.sdl (build_mod rr_coin.py)
//! answers it: an idle guard who can't see 47 walks over to look (the noise lure's approach); a guard who sees 47
//! when it lands is not fooled (he looks at 47 instead). Other characters' scripts ignore an unknown type.
//!
//! The throw (2026-12-25; before, the coin was simply heard 9 m ahead, behind walls too): the coin leaves 47's hand the way
//! the camera looks. The key held for HoldMs = ThrowCm far (on a flat floor), a short press = NearCm. It flies under
//! FallCmS2, step by step with the engine's own ray (the camera's: what the camera cannot pass stops the coin, 47 himself too when
//! it comes back at him). A wall throws it back with WallBounce % of its speed; a floor leaves it FloorBounce % upward and FloorSlide % along.
//! It is HEARD WHERE IT FIRST TOUCHES A FLOOR, at that moment: that is the loud clink, and it is what people would turn to;
//! the hops after it end about a metre further on. A wall it hits first makes no noise for the guards. Whether a wall stands
//! between that spot and a guard is not asked (as before): RadiusCm all round, 4 m up or down.
//!
//! The shop ([Coin] Shop=1; owner 2026-12-25): the coin is an item sold in the laptop shop (shop_rows.rs,
//! tools/rr_coin_item.py). With the item "Coin" in 47's inventory he throws as many as he likes; without it the key does
//! nothing but say so. [Coin] Price = what the laptop asks. [Coin] Visible=1 (needs the built levels): the coin is seen
//! from the hand to the floor, lies there LIE_S seconds, and clinks where it is heard.
#![allow(unused_imports)]
use crate::*;
#[path = "coin_pure.rs"] mod coin_pure;                     // the same mission? the key, the range (unit tests)
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const SND_NAME: usize = 0x0fef_2d90;                        // "Msg_Sound" (the engine's own string)
pub(crate) const COIN_TYPE: u32 = 21;
pub(crate) static CO_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CO_KEY: AtomicUsize = AtomicUsize::new(89);
static CO_ENABLED: AtomicUsize = AtomicUsize::new(0);
/// The coin key while the coin is on (keys_page.rs), else 0.
pub(crate) fn coin_bound_key() -> usize { if CO_ENABLED.load(SeqCst) != 0 { CO_KEY.load(SeqCst) } else { 0 } }
static mut CO_THROW_CM: f32 = 900.0;                        // [Coin] ThrowCm: a long hold
static mut CO_NEAR_CM: f32 = 900.0;                         // [Coin] NearCm: a short press (missing = ThrowCm)
static mut CO_HOLD_S: f32 = 0.8;                            // [Coin] HoldMs
static mut CO_RADIUS_CM: f32 = 1500.0;
static mut CO_LIFT: f32 = 0.268;                            // tan of [Coin] LiftDeg
static mut CO_FALL: f32 = 981.0;                            // [Coin] FallCmS2
static mut CO_WALL: f32 = 0.5;                              // [Coin] WallBounce, FloorBounce, FloorSlide (%)
static mut CO_FLOOR: f32 = 0.3;
static mut CO_SLIDE: f32 = 0.2;
const HAND_Y: f32 = 130.0;                                  // the hand: this high, this far in front of him
const HAND_AHEAD: f32 = 30.0;
const COIN_R: f32 = 2.0;                                    // kept off what it hits
const DT: f32 = 1.0 / 60.0;                                 // the flight's own step: the same throw at any frame rate
const RAY_MASK: i32 = 5;                                    // the camera's own (0x0fce7dcc): from inside 47 it does not see him
const MAX_FALL: f32 = 2000.0;                               // fell out of the level: gone, nobody hears it
const MAX_AIR_S: f32 = 8.0;

static CO_DOWN: AtomicUsize = AtomicUsize::new(0);          // the key (coin_pure.rs UP ..)
static mut CO_DOWN_AT: f32 = -1.0;                          // game time it went down
static CO_TEST_CM: AtomicUsize = AtomicUsize::new(0);       // a throw asked for by a test: how far
static mut CO_VIEW: ([f32; 2], u32) = ([0.0; 2], 0);        // the camera's forward (x, z), frames seen (co_view)
struct Air { on: bool, heard: bool, p: [f32; 3], v: [f32; 3], t: f32, t0: f32, y0: f32, hits: u32 }
static mut CO_AIR: Air = Air { on: false, heard: false, p: [0.0; 3], v: [0.0; 3], t: 0.0, t0: 0.0, y0: 0.0, hits: 0 };
static mut CO_AWAY: [f32; 2] = [0.0, 1.0];                  // the throw's direction (x, z)
static mut CO_COPY: coin_pure::Copy = coin_pure::Copy::new();   // the mission copy all this belongs to
static mut CO_RAY: [u8; 0x100] = [0; 0x100];

static CO_SHOP: AtomicUsize = AtomicUsize::new(0);          // [Coin] Shop: only with the bought item
static CO_PRICE: AtomicUsize = AtomicUsize::new(usize::MAX);   // [Coin] Price (MAX = the item's own)
static CO_VISIBLE: AtomicUsize = AtomicUsize::new(0);       // [Coin] Visible
static CO_FILL_ORIG: AtomicUsize = AtomicUsize::new(0);
static CO_STATE: AtomicUsize = AtomicUsize::new(0);         // the shop last filled (tests)
pub(crate) const TOAST_NO_COIN: usize = 47;
const VT_EQUIP: usize = 0x0feb_69b0;                        // the laptop's StateEquipment
const COIN_ROW: u32 = 0x0080_0100;                          // shop_rows.rs COIN
const ITEM: &[u8] = b"Coin\0";
const FLY: &[u8] = b"RRCoinFly\0";                          // the loose coin (rr_coin_item.py)
const G_DROP_SOUND: usize = 0xd4;                           // ZITEMGROUP: the DropSound ref (its loader 0x0fdae040)
const ROOM_ADD: usize = 0x0fd6_c230;                        // ZROOM vfunc 0x43c(object, 0, 0): take a child
const ROOM_SOUND: usize = 0x0fd6_fb40;                      // ZROOM vfunc 0x3a0(mtx, pos, sound ref): a 3D sound, room space
const LIE_S: f32 = 10.0;
static mut CO_FLY: (usize, usize, u32, f32) = (0, 0, 0, 0.0);   // (47 it was looked up for, its ref, looks, next look)
static mut CO_QUIET: f32 = -1.0;                            // game time since which no load / laptop held the look off (-1 = not yet)
static mut CO_THROW_LOOK: f32 = -1.0;                       // game time of the last look for a throw
static mut CO_SHOWN: f32 = -1.0;                            // game time the shown coin goes away (-1 = not shown)
static mut CO_SND: usize = 0;                               // the landing sound of the coin in the air
static mut CO_ROOM: usize = 0;                              // ref of the room it was thrown in

/// Tests: [0] throws, [1] landings (heard), [2] characters told, [3] last told count, [4..7] last spot heard x,y,z
/// (f32 bits), [7] installed
#[no_mangle]
pub static mut c47menu_coin: [u32; 8] = [0; 8];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_coin) as *mut u32).add(i) }
/// Tests: [0] 1 = the shop rule is on | 2 price hook in | 4 visible, [1] presses refused (no coin), [2] frames the coin was
/// moved, [3] landing sounds played, [4] prices set, [5] the price the last fill found in the row (before ours),
/// [6] walls hit, [7] 1 = RRCoinFly found | 2 shown now
#[no_mangle]
pub static mut c47menu_coin_shop: [u32; 8] = [0; 8];
unsafe fn sdbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_coin_shop) as *mut u32).add(i) }
/// Tests, the last throw: [0..3] where the coin is, [3..6] its speed, [6] how far it was thrown for (f32 bits), [7] camera
/// frames seen (0 = thrown the way 47 faces), [8] presses dropped (dead, a menu, the laptop, a cutscene)
#[no_mangle]
pub static mut c47menu_coin_air: [u32; 9] = [0; 9];
unsafe fn adbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_coin_air) as *mut u32).add(i) }

/// The view hook (first_person.rs fp_record, every camera set, game thread): `m` = the camera's matrix, row 0 forward.
pub(crate) unsafe fn co_view(m: *const f32) {
    let (x, z) = (*m, *m.add(2));
    if x * x + z * z > 0.01 { CO_VIEW.0 = [x, z]; CO_VIEW.1 = CO_VIEW.1.wrapping_add(1); }
}
/// Window hook: the coin key goes down (not a repeat) and up again. Never eats the key.
pub(crate) unsafe fn co_key(msg: u32, wp: usize, lp: isize) {
    if CO_ON.load(SeqCst) == 0 || wp != CO_KEY.load(SeqCst) { return; }
    if msg == 0x0100 && lp & (1 << 30) == 0 { CO_DOWN.store(coin_pure::key_msg(CO_DOWN.load(SeqCst), true), SeqCst); }
    if msg == 0x0101 { CO_DOWN.store(coin_pure::key_msg(CO_DOWN.load(SeqCst), false), SeqCst); }
}
/// The window lost the focus (window.rs): a held key's release will not come.
pub(crate) fn co_focus_lost() { CO_DOWN.store(0, SeqCst); }
/// Test export: throw a coin ThrowCm far now.
#[no_mangle]
pub extern "system" fn c47menu_coin_throw() -> usize { unsafe { CO_TEST_CM.store(CO_THROW_CM as usize, SeqCst); } CO_ON.load(SeqCst) }
/// Test export: throw one `cm` far now.
#[no_mangle]
pub extern "system" fn c47menu_coin_throw_cm(cm: u32) -> usize { CO_TEST_CM.store(cm.clamp(50, 3000) as usize, SeqCst); CO_ON.load(SeqCst) }

/// Game thread, every frame: the key, the flight, the landing (tell everyone in range).
pub(crate) unsafe fn co_frame() {
    if CO_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let now = sus_now(nv);
    if TA_ON.load(SeqCst) == 0 { lure_frame(nv, now); }        // (else ta_frame runs it)
    let h = hero(nv);
    let loads = if crate::airport::am_hooked() { Some((crate::airport::am_seq(), crate::airport::am_last_level())) } else { None };
    let loading = crate::checkpoint::CK_PHASE.load(SeqCst) != 0 || crate::saves::SV_LOADING.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0;
    if (*core::ptr::addr_of_mut!(CO_COPY)).changed(h, loads, loading, now) {
        // another copy of the mission: nothing of the old one's coin is touched again (its object may be freed)
        CO_AIR.on = false; CO_FLY = (h, 0, 0, now); CO_SHOWN = -1.0; CO_ROOM = 0; CO_SND = 0; CO_QUIET = -1.0; CO_THROW_LOOK = -1.0;
        CO_DOWN.store(0, SeqCst); CO_TEST_CM.store(0, SeqCst);
        *sdbg(7) = 0;
    }
    cs_playing();                                                 // (its count is read every frame, or an old cutscene looks new at the key)
    let (k, test) = (CO_DOWN.load(SeqCst), CO_TEST_CM.swap(0, SeqCst));
    let mut far = 0.0;
    if k != 0 || test != 0 {
        // alive, no cutscene, nothing over the mission: the pause hub, a menu, the laptop, the console (asked only with a key)
        let free = !crate::suspicion::clock_held() && crate::keyhole::prompt_ok(nv, h);
        let (k2, at, held) = coin_pure::key_frame(k, CO_DOWN_AT, free, now);
        CO_DOWN_AT = at;
        let _ = CO_DOWN.compare_exchange(k, k2, SeqCst, SeqCst);
        if let Some(t) = held { far = coin_pure::range(t, CO_NEAR_CM, CO_THROW_CM, CO_HOLD_S); }
        if test != 0 && free { far = test as f32; }
        if !free && (k == coin_pure::PRESSED || k == coin_pure::LET_GO || k == coin_pure::TAPPED || test != 0) { *adbg(8) += 1; }
    }
    if CO_VISIBLE.load(SeqCst) != 0 { fly_find(nv, h, now, loading || crate::load_lock::load_running()); }
    if far > 0.0 && (!CO_AIR.on || CO_AIR.heard) {                // one in the air at a time
        if h != 0 && ok(h, 0x8f4) && may_throw(nv, h) { throw_it(nv, h, far, now); }
    }
    air_frame(nv, now);
}

// ---------------------------------------------------------------- the flight
/// The scene's ray a -> b (vfunc 0x3c0, as first_person.rs fp_clamp_ray): the hit point, or None.
unsafe fn ray(nv: &Nav, a: [f32; 3], b: [f32; 3]) -> Option<[f32; 3]> {
    let iat = rl(nv, SYS_IAT);
    if !ok(iat, 4) { return None; }
    let si = u32at(u32at(iat));
    if !ok(si, 0x60) { return None; }
    let x = u32at(si + 0x59);
    if !ok(x, 0x110) { return None; }
    let scene = u32at(x + 0x10a);
    if !ok(scene, 4) || !ok(u32at(scene), 0x3c4) { return None; }
    let r = core::ptr::addr_of_mut!(CO_RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(a[i]);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(b[i] - a[i]);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: unsafe extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 = core::mem::transmute(u32at(u32at(scene) + 0x3c0));
    if cast(scene, r, RAY_MASK, -1) & 0xff == 0 { return None; }
    let f = |o: usize| (r.add(o) as *const f32).read_unaligned();
    Some([f(0x2c), f(0x30), f(0x34)])
}
fn sub(a: [f32; 3], b: [f32; 3]) -> [f32; 3] { [a[0] - b[0], a[1] - b[1], a[2] - b[2]] }
fn dot(a: [f32; 3], b: [f32; 3]) -> f32 { a[0] * b[0] + a[1] * b[1] + a[2] * b[2] }
fn cross(a: [f32; 3], b: [f32; 3]) -> [f32; 3] { [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]] }
fn unit(a: [f32; 3]) -> Option<[f32; 3]> { let l = sqrt(dot(a, a)); if l > 1e-3 { Some([a[0] / l, a[1] / l, a[2] / l]) } else { None } }

/// What the coin meets from `p` along `d` (unit) within `len`: (the point, the surface's normal towards the coin).
unsafe fn meet(nv: &Nav, p: [f32; 3], d: [f32; 3], len: f32) -> Option<([f32; 3], [f32; 3])> {
    let along = |o: [f32; 3], l: f32| [o[0] + d[0] * l, o[1] + d[1] * l, o[2] + d[2] * l];
    let q = ray(nv, p, along(p, len))?;
    // the surface's normal: two more rays a centimetre beside this one, the plane through the three points
    let u = unit(cross(d, if d[1].abs() < 0.9 { [0.0, 1.0, 0.0] } else { [1.0, 0.0, 0.0] })).unwrap_or([1.0, 0.0, 0.0]);
    let w = cross(d, u);
    let beside = |s: [f32; 3]| {
        let one = |k: f32| { let o = [p[0] + s[0] * k, p[1] + s[1] * k, p[2] + s[2] * k]; ray(nv, o, along(o, len + 40.0)) };
        one(1.0).or_else(|| one(-1.0))
    };
    let mut n = [-d[0], -d[1], -d[2]];                            // an edge: straight back
    if let (Some(a), Some(b)) = (beside(u), beside(w)) {
        if let Some(c) = unit(cross(sub(a, q), sub(b, q))) {
            let f = dot(c, d);
            if f.abs() > 0.02 { let s = if f > 0.0 { -1.0 } else { 1.0 }; n = [c[0] * s, c[1] * s, c[2] * s]; }
        }
    }
    Some((q, n))
}
/// The coin's place against a surface met at `q`: COIN_R off it. Never through anything: if that place cannot be seen from
/// `p`, it stays at `p`.
unsafe fn rest(nv: &Nav, p: [f32; 3], q: [f32; 3], n: [f32; 3]) -> [f32; 3] {
    let c = [q[0] + n[0] * COIN_R, q[1] + n[1] * COIN_R, q[2] + n[2] * COIN_R];
    if ray(nv, p, c).is_some() { p } else { c }
}
/// The coin leaves the hand: the way the camera looks (no camera seen: the way 47 faces), just fast enough to come down
/// `far` cm from him on a flat floor.
unsafe fn throw_it(nv: &Nav, h: usize, far: f32, now: f32) {
    // 47's matrix (+0x8c4) row 0 points backwards along his facing (test_syringe place_live)
    let (mut x, mut z) = (-f32at(h + 0x8c4), -f32at(h + 0x8cc));
    if CO_VIEW.1 != 0 { x = CO_VIEW.0[0]; z = CO_VIEW.0[1]; }
    let l = sqrt(x * x + z * z);
    if !(l > 0.01) { return; }
    let d = [x / l, z / l];
    CO_AWAY = d;
    let p = [f32at(h + 0x8e8), f32at(h + 0x8ec) + HAND_Y, f32at(h + 0x8f0)];
    let run = (far - HAND_AHEAD).max(20.0);
    let s = run * sqrt(CO_FALL / (2.0 * (HAND_Y + CO_LIFT * run)));
    // from his middle to his hand first: a wall closer than that stops the hand
    let mut from = [p[0] + d[0] * HAND_AHEAD, p[1], p[2] + d[1] * HAND_AHEAD];
    if let Some((q, n)) = meet(nv, p, [d[0], 0.0, d[1]], HAND_AHEAD + COIN_R) { from = rest(nv, p, q, n); }
    CO_AIR = Air { on: true, heard: false, p: from, v: [d[0] * s, CO_LIFT * s, d[1] * s],
                   t: now, t0: now, y0: p[1], hits: 0 };
    *dbg(0) += 1;
    *adbg(6) = far.to_bits(); *adbg(7) = CO_VIEW.1;
    if CO_VISIBLE.load(SeqCst) != 0 { show(nv, h, now); }
}
/// The flight up to `now`, in steps of DT.
unsafe fn air_frame(nv: &Nav, now: f32) {
    let a = &mut *core::ptr::addr_of_mut!(CO_AIR);
    if a.on {
        let mut k = 0;
        while a.on && a.t + DT <= now && k < 30 { step(nv, a); k += 1; }
        if a.on && k == 30 { a.t = now; }                           // a hitch: it waits, it does not jump
        for i in 0..3 { *adbg(i) = a.p[i].to_bits(); *adbg(3 + i) = a.v[i].to_bits(); }
    }
    if CO_VISIBLE.load(SeqCst) != 0 { fly_show(nv, now); }
}
unsafe fn step(nv: &Nav, a: &mut Air) {
    a.t += DT;
    a.v[1] -= CO_FALL * DT;
    let v = a.v;
    if let Some(d) = unit(v) {
        let go = sqrt(dot(v, v)) * DT;
        match meet(nv, a.p, d, go + COIN_R) {
            None => for i in 0..3 { a.p[i] += d[i] * go; },
            Some((q, n)) => {
                a.p = rest(nv, a.p, q, n);
                a.hits += 1;
                let vn = dot(v, n);
                if n[1] > 0.5 {                                     // a floor
                    for i in 0..3 { a.v[i] = (v[i] - n[i] * vn) * CO_SLIDE - n[i] * vn * CO_FLOOR; }
                    land(nv, a);
                    if vn.abs() * CO_FLOOR < 50.0 { a.on = false; }    // it lies
                } else {
                    for i in 0..3 { a.v[i] = (v[i] - 2.0 * n[i] * vn) * CO_WALL; }
                    *sdbg(6) += 1;
                }
            }
        }
    }
    if a.on && (a.hits > 40 || a.t - a.t0 > MAX_AIR_S) {               // wedged somewhere: down to the floor under it
        if let Some((q, n)) = meet(nv, a.p, [0.0, -1.0, 0.0], 400.0) { a.p = rest(nv, a.p, q, n); land(nv, a); }
        a.on = false;
    }
    if a.on && a.p[1] < a.y0 - MAX_FALL { a.on = false; }
}
/// The first floor it touches: heard here.
unsafe fn land(nv: &Nav, a: &mut Air) {
    if a.heard { return; }
    a.heard = true;
    for i in 0..3 { *dbg(4 + i) = a.p[i].to_bits(); }
    *dbg(1) += 1;
    if CO_VISIBLE.load(SeqCst) != 0 { land_sound(nv, a.p); }
    let told = sound_event(nv, a.p, CO_RADIUS_CM, COIN_TYPE);
    *dbg(2) += told; *dbg(3) = told;
}

// ---------------------------------------------------------------- the shop item
/// The level's "Coin" item (0 = a level built without it, the training).
unsafe fn coin_template(nv: &Nav) -> usize {
    let grp = crate::checkpoint::items_group(nv);
    if grp == 0 { return 0; }
    let find: unsafe extern "thiscall" fn(usize, *const u8, usize) -> usize = core::mem::transmute(u32at(u32at(grp) + 0x3fc));
    let t = find(grp, ITEM.as_ptr(), 0);
    if ok(t, 0xdd) { t } else { 0 }
}
/// Shop off: always (as before). Shop on: 47 carries the bought coin. Notes its landing sound.
unsafe fn may_throw(nv: &Nav, h: usize) -> bool {
    CO_SND = 0;
    let shop = CO_SHOP.load(SeqCst) != 0;
    if !shop && CO_VISIBLE.load(SeqCst) == 0 { return true; }
    let t = coin_template(nv);
    if t != 0 { CO_SND = u32at(t + G_DROP_SOUND); }
    if !shop { return true; }
    if t != 0 && crate::checkpoint::hero_ids_ok(nv, h) {
        let grp = crate::checkpoint::items_group(nv);
        let mut ws = [0usize; 64];
        let n = crate::checkpoint::inventory(nv, h, &mut ws);
        if ws[..n].iter().any(|&w| crate::checkpoint::template_of(grp, w) == t) { return true; }
        toast(TOAST_NO_COIN);
    }
    *sdbg(1) += 1;
    false
}
unsafe extern "thiscall" fn co_fill(this: usize, a: usize, b: usize) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, usize, usize) -> usize = core::mem::transmute(CO_FILL_ORIG.load(SeqCst));
    let r = orig(this, a, b);
    CO_STATE.store(this, SeqCst);
    if let Some(nv) = &NAV {
        // the row's price, before the laptop ticks what the profile remembers and charges for it (0x0fd31840, later)
        let e = crate::dual_buy::entry(nv, this, COIN_ROW);
        if e != 0 && *((this + 0x4b) as *const u8) != 0 && *((e + 0x2c) as *const u8) == 0 {
            *sdbg(5) = u32at(e + 4) as u32;
            *((e + 4) as *mut u32) = CO_PRICE.load(SeqCst) as u32;
            *sdbg(4) += 1;
        }
    }
    r
}
/// Test export: the coin's row in the open shop into `out`: price, ticked, 47's money. Returns 0 = no such row.
#[no_mangle]
pub unsafe extern "system" fn c47menu_coin_row(out: *mut i32) -> usize {
    let nv = match &NAV { Some(n) => n, None => return 0 };
    let st = CO_STATE.load(SeqCst);
    let e = if st != 0 { crate::dual_buy::entry(nv, st, COIN_ROW) } else { 0 };
    if e == 0 || out.is_null() { return 0; }
    let money: unsafe extern "thiscall" fn(usize, u32, u32) -> f64 = core::mem::transmute(u32at(u32at(st) + 0xbc));   // (add 0.0)
    *out = u32at(e + 4) as i32; *out.add(1) = *((e + 0x2c) as *const u8) as i32; *out.add(2) = money(st, 0, 0) as i32;
    1
}
/// At start, after armory.rs ar_init (which wants the stock function in this slot): the shop's fill sets our price.
pub(crate) unsafe fn co_shop_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    if CO_SHOP.load(SeqCst) == 0 || CO_PRICE.load(SeqCst) == usize::MAX || NAV.is_none() { return; }
    let slot = rb(VT_EQUIP + 0x8, PREF_BASE, dlc);
    let orig = u32at(slot);
    if !ok(orig, 1) { return; }
    CO_FILL_ORIG.store(orig, SeqCst);
    if write(slot as *mut u8, &(co_fill as usize as u32).to_le_bytes(), vprot, fic) { *sdbg(0) |= 2; }
}

// ---------------------------------------------------------------- the coin that is seen
/// The loose coin into 47's room, at the hand.
unsafe fn show(nv: &Nav, h: usize, now: f32) {
    CO_SHOWN = -1.0; CO_ROOM = 0;
    let f: unsafe extern "thiscall" fn(usize, usize) -> usize = core::mem::transmute(u32at(u32at(h) + 0x10c));
    let room = f(h, 0);
    if room < 0x10000 || !ok(room - 4, 0x80) || !ok(u32at(room), 0x460) || u32at(u32at(room) + 0x43c) != rl(nv, ROOM_ADD) { return; }
    CO_ROOM = u32at(room - 4);
    // the look after the start / load found none (or it is gone): once more, for this throw, at most one a second
    // (never while a load / restart runs: the walk over a half-built object table, coordinator 12-26)
    if fly_obj(nv) == 0 && !crate::load_lock::load_running() && !(now >= CO_THROW_LOOK && now - CO_THROW_LOOK < 1.0) {
        CO_THROW_LOOK = now; CO_FLY.1 = 0; fly_look(nv);
    }
    let o = fly_obj(nv);
    if o == 0 { return; }
    if u32at(o + 0x44) != room {
        let add: unsafe extern "thiscall" fn(usize, usize, usize, usize) = core::mem::transmute(u32at(u32at(room) + 0x43c));
        add(room, o, 0, 0);
    }
    put(o, CO_AIR.p, 0.0);
    hide(o, false);
    CO_SHOWN = f32::MAX;                                          // until it lies
}
unsafe fn fly_obj(nv: &Nav) -> usize {
    let o = crate::checkpoint::obj_of(nv, CO_FLY.1);
    if ok(o, 0x78) && u32at(o + 0x44) != 0 { o } else { 0 }
}
unsafe fn hide(o: usize, h: bool) {
    let f: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(o) + 0x214));
    f(o, h as usize);
}
/// World place + a turn about the throw's cross axis (`a` rad; 0 = flat).
unsafe fn put(o: usize, p: [f32; 3], a: f32) {
    let (s, c) = turn(a);
    let (x, z) = (CO_AWAY[0], CO_AWAY[1]);
    // rows: the coin's x (along the throw), y (its axis), z = x cross y
    let m: [f32; 13] = [x * c, s, z * c, -x * s, c, -z * s, -z, 0.0, x, 0.0, 0.0, 0.0, 0.0];
    let q = [p[0], p[1], p[2], 0.0f32];
    let f: unsafe extern "thiscall" fn(usize, *const f32, *const f32) = core::mem::transmute(u32at(u32at(o) + 0x160));
    f(o, m.as_ptr(), q.as_ptr());
    *sdbg(2) += 1;
}
/// sin, cos of any angle (the x87's fsincos).
fn turn(a: f32) -> (f32, f32) {
    let (mut s, mut c) = (0.0f32, 1.0f32);
    unsafe {
        core::arch::asm!("fld dword ptr [{a}]", "fsincos", "fstp dword ptr [{c}]", "fstp dword ptr [{s}]",
            a = in(reg) &a, s = in(reg) &mut s, c = in(reg) &mut c, out("st(0)") _, out("st(1)") _, options(nostack));
    }
    (s, c)
}
/// ONE look per mission copy (co_frame clears CO_FLY for each), FLY_SETTLE_S of game time after the last load / restart /
/// respawn has ended and the laptop is gone; a coin found and then gone is looked for again only at a throw (show).
/// Round 2 (12-26) looked up to 10 times, every 0.5 s, from the first frame the laptop was down, and again 10 times
/// whenever the found one was gone (after every F9): each look is a full for_objects walk on the game thread, with up
/// to three IsBadReadPtr per object and ~1900 of them faulting. test_saves_c1_4's F9 froze on Linux 2 of 2 and the
/// laptop 1 of 1 (step 2: none) with the game thread standing in IsBadReadPtr during the level load, beside the
/// worker's own walk (checkpoint.rs, the laptop's buttons): two threads faulting in IsBadReadPtr at once is the
/// suspect, so any other game-thread walk in a load can do the same (not changed here).
const FLY_SETTLE_S: f32 = 3.0;
unsafe fn fly_find(nv: &Nav, h: usize, now: f32, loading: bool) {
    if loading || h == 0 || laptop_up() { CO_QUIET = -1.0; return; }  // (under the briefing laptop the level may not be there yet)
    if CO_QUIET < 0.0 || now < CO_QUIET { CO_QUIET = now; return; }    // (also a clock that started again)
    if CO_FLY.1 != 0 && fly_obj(nv) == 0 { CO_FLY.1 = 0; CO_SHOWN = -1.0; *sdbg(7) = 0; }   // gone: the next throw looks
    if CO_FLY.1 != 0 || CO_FLY.2 >= 1 || now - CO_QUIET < FLY_SETTLE_S { return; }
    CO_FLY.2 += 1;
    fly_look(nv);
}
/// Through the objects: the scene's name table (vfunc 0x9c) does not know this one, so the thrown coin was never drawn
/// (tools/scratch/coin_fly_probe.py, 2026-12-26).
/// The walk asks each memory page once (`seen`): an object's -4..0x78 and its name. Names lie in a few pools, and the
/// ~1900 +0x34 words a level holds that are no pointer repeat the same few values, so most IsBadReadPtr calls (and their
/// faults) of the old per-object asks are gone; FLY itself is compared byte by byte, not asked.
unsafe fn fly_look(nv: &Nav) {
    let mut r = 0usize;
    let mut seen = [(0usize, false); 512];
    for_objects(nv, &mut |o| {
        if r != 0 || !page_ok(o - 4, 0x7c, &mut seen) || u32at(o + 0x44) == 0 { return; }
        let a = u32at(o + 0x34);
        if !page_ok(a, FLY.len(), &mut seen) { return; }
        if (0..FLY.len()).all(|i| *((a + i) as *const u8) == FLY[i]) { r = u32at(o - 4); }
    });
    if !ok(crate::checkpoint::obj_of(nv, r), 0x78) { return; }
    CO_FLY.1 = r;
    let o = fly_obj(nv);
    if o == 0 { CO_FLY.1 = 0; return; }
    hide(o, true);
    *sdbg(7) = 1;
}
/// `p..p+n` readable, a page asked once per walk (a span over two pages: asked as it is).
unsafe fn page_ok(p: usize, n: usize, seen: &mut [(usize, bool); 512]) -> bool {
    if !(p >= 0x10000 && p < 0x8000_0000) { return false; }
    let pg = p >> 12;
    if pg != (p + n - 1) >> 12 { return ok(p, n); }
    let e = &mut seen[pg & 511];
    if e.0 == pg { return e.1; }
    let v = ok(p, n);
    *e = (pg, v);
    v
}
/// Every frame: the loose coin is where the coin is; LIE_S after it came to rest it goes away.
unsafe fn fly_show(nv: &Nav, now: f32) {
    if CO_SHOWN < 0.0 { return; }
    let o = fly_obj(nv);
    if o == 0 { CO_SHOWN = -1.0; return; }
    let a = &*core::ptr::addr_of!(CO_AIR);
    if a.on { put(o, a.p, (a.t - a.t0) * 25.0); *sdbg(7) = 3; }
    else if CO_SHOWN == f32::MAX {
        put(o, [a.p[0], a.p[1] - COIN_R + 0.5, a.p[2]], 0.0);       // flat on the floor
        CO_SHOWN = now + LIE_S;
    } else if now >= CO_SHOWN { hide(o, true); CO_SHOWN = -1.0; *sdbg(7) = 1; }
}
/// The clink, where it landed: a 3D sound in the room it was thrown in.
unsafe fn land_sound(nv: &Nav, at: [f32; 3]) {
    let room = crate::checkpoint::obj_of(nv, CO_ROOM);
    if CO_SND == 0 || !ok(room, 0x80) || !ok(u32at(room), 0x460) || u32at(u32at(room) + 0x3a0) != rl(nv, ROOM_SOUND) { return; }
    let mut p = [at[0], at[1] + 5.0, at[2], 0.0f32];
    let local: unsafe extern "thiscall" fn(usize, *mut f32) = core::mem::transmute(u32at(u32at(room) + 0x1b0));
    local(room, p.as_mut_ptr());
    let m: [f32; 13] = [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0];
    let play: unsafe extern "thiscall" fn(usize, *const f32, *const f32, usize) -> usize = core::mem::transmute(u32at(u32at(room) + 0x3a0));
    if play(room, m.as_ptr(), p.as_ptr(), CO_SND) != 0 { *sdbg(3) += 1; }
}

/// A heard sound at `sp`: every living character with a script brain within `radius` cm (and 4 m up or down) gets
/// Msg_Sound (sound type `typ`, distance in m), as the engine sends heard sounds. Returns how many were told.
/// Also throw_any.rs' landing noise.
///
/// One investigator per sound (owner, FIXES "one thrown knife drew ~4 guards"; tasks/notes/one-investigator.md):
/// with [Throw] OneInvestigator=1 the listeners are told NEAREST FIRST, so the first idle guard who can't see 47 -
/// the nearest such one - claims the spot (Guard.sdl RRLureFree, rr_lure.py) and walks over; every later idle guard
/// finds it taken and only turns his head to the claimer (RRGlance: LookAt + scene int RR_Glanced = 1). The post runs
/// the script handler at once, so RR_Glanced is read back after each guard: those glancers get Msg_Sound type 28
/// ("stop looking", LookAt(0)) GlanceMs later (lure_frame).
pub(crate) unsafe fn sound_event(nv: &Nav, sp: [f32; 3], radius: f32, typ: u32) -> u32 {
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return 0; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return 0; }
    let post: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    let name = rl(nv, SND_NAME);
    let vt = rl(nv, VT_TLO);
    let r2 = radius * radius;
    // the listeners, nearest first (up to MAXL; any beyond are told last, in object order)
    let mut l: [(f32, usize); MAXL] = [(0.0, 0); MAXL];
    let mut n = 0usize;
    let mut extra = 0u32;
    let one = LU_ONE.load(SeqCst) != 0;
    // the character a thrown item just hit is not a listener of its landing: he is nearest (distance ~0) but not dead
    // yet that frame, and must not claim the spot (coordinator review 2026-12-20: the test only covered floor landings)
    let (vic, vic_at) = crate::throw_any::ta_victim();
    let vic = if vic != 0 && (sus_now(nv) - vic_at).abs() < 1.0 { vic } else { 0 };
    for_objects(nv, &mut |t| {
        if u32at(t) != vt || !ok(t, 0xa48) || *((t + 0x76e) as *const u8) == 1 || t == vic { return; }
        let brain = u32at(t + 0xa43);
        if brain == 0 { return; }
        let p = match crate::sedative::world_spot(t) { Some(p) => p, None => return };   // world spot (vfunc 0x190): his group's +8 is parent-space (C1_4's CenterRoom men, ~22 m off; Antigravity 12-25)
        let (dx, dy, dz) = (p[0] - sp[0], p[1] - sp[1], p[2] - sp[2]);
        let d2 = dx * dx + dz * dz;
        if d2 > r2 || dy.abs() > 400.0 { return; }
        if n < MAXL { l[n] = (d2, t); n += 1; }
        else {                                                  // more than MAXL in range: tell him now, unsorted
            let ev: [u32; 8] = [sp[0].to_bits(), sp[1].to_bits(), sp[2].to_bits(), typ, (sqrt(d2) * 0.01).to_bits(), 0, 0, 0];
            post(mgr, brain, name, ev.as_ptr());
            extra += 1;
        }
    });
    if one { for i in 1..n { let mut j = i; while j > 0 && l[j - 1].0 > l[j].0 { l.swap(j - 1, j); j -= 1; } } }
    let lure = one && typ == COIN_TYPE;
    if typ == COIN_TYPE { set_scene_int(nv, b"RR_NoGlance\0", (!one) as i32); }   // Guard.sdl RRGlance: off = no glance
    if lure { set_scene_int(nv, b"RR_Glanced\0", 0); }
    let mut glancers = 0usize;
    for &(d2, t) in &l[..n] {
        let brain = u32at(t + 0xa43);
        if brain == 0 { continue; }
        let ev: [u32; 8] = [sp[0].to_bits(), sp[1].to_bits(), sp[2].to_bits(), typ, (sqrt(d2) * 0.01).to_bits(), 0, 0, 0];
        post(mgr, brain, name, ev.as_ptr());
        if lure && scene_int(nv, b"RR_Glanced\0") != 0 {
            set_scene_int(nv, b"RR_Glanced\0", 0);
            if glancers < MAXL { LU_GLANCE[glancers] = t; glancers += 1; }
        }
    }
    if lure {
        let ld = &mut *core::ptr::addr_of_mut!(c47menu_lure);
        ld[0] += 1; ld[1] = n as u32 + extra; ld[2] = glancers as u32; ld[3] += glancers as u32;
        if n > 0 { ld[4] = sqrt(l[0].0) as u32; }
        // a glance still running from an earlier sound: end it now (its guards may be told again below)
        if LU_N > 0 && glancers > 0 { lure_release(nv); }
        if glancers > 0 { LU_N = glancers; LU_UNTIL = sus_now(nv) + LU_GLANCE_S; }
    }
    n as u32 + extra
}

const MAXL: usize = 32;
const STOP_LOOK_TYPE: u32 = 28;                             // Guard.sdl (rr_lure.py): LookAt(0) after a glance
static LU_ONE: AtomicUsize = AtomicUsize::new(1);           // [Throw] OneInvestigator
static mut LU_GLANCE_S: f32 = 4.0;                          // [Throw] GlanceMs
static mut LU_GLANCE: [usize; MAXL] = [0; MAXL];            // the guards turning their heads now
static mut LU_N: usize = 0;
static mut LU_UNTIL: f32 = -1.0;
/// Tests: [0] lure sounds sent (one investigator on), [1] listeners told by the last, [2] glancers by the last,
/// [3] glancers in all, [4] nearest listener cm (last), [5] "stop looking" sent, [6] OneInvestigator, [7] GlanceMs
#[no_mangle]
pub static mut c47menu_lure: [u32; 8] = [0; 8];

unsafe fn set_scene_int(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}

/// The glancers stop looking: Msg_Sound type 28 to each one still alive (checked against the live object list).
unsafe fn lure_release(nv: &Nav) {
    let n = LU_N;
    LU_N = 0; LU_UNTIL = -1.0;
    if n == 0 { return; }
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3901) { return; }
    let mgr = u32at(si + 0x38fd);
    if !ok(mgr, 4) || !ok(u32at(mgr), 0x68) { return; }
    let post: unsafe extern "thiscall" fn(usize, usize, usize, *const u32) = core::mem::transmute(u32at(u32at(mgr) + 0x64));
    let (name, vt) = (rl(nv, SND_NAME), rl(nv, VT_TLO));
    let list = LU_GLANCE;
    for_objects(nv, &mut |t| {
        if !list[..n].contains(&t) || u32at(t) != vt || !ok(t, 0xa48) || *((t + 0x76e) as *const u8) == 1 { return; }
        let brain = u32at(t + 0xa43);
        if brain == 0 { return; }
        let ev: [u32; 8] = [0, 0, 0, STOP_LOOK_TYPE, 0, 0, 0, 0];
        post(mgr, brain, name, ev.as_ptr());
        c47menu_lure[5] += 1;
    });
}

/// Game thread, every frame (co_frame / ta_frame): end the glances when GlanceMs is up.
pub(crate) unsafe fn lure_frame(nv: &Nav, now: f32) {
    if LU_N == 0 { return; }
    if now >= LU_UNTIL || now + 5.0 < LU_UNTIL - LU_GLANCE_S { lure_release(nv); }   // (or the clock went back: a load)
}

/// [Throw] OneInvestigator / GlanceMs (read by co_init and ta_init; shared by the coin and thrown items).
pub(crate) unsafe fn lure_ini(f: FnGetPrivateProfileIntA, ini: *const u8) {
    LU_ONE.store((f(b"Throw\0".as_ptr(), b"OneInvestigator\0".as_ptr(), 1, ini) != 0) as usize, SeqCst);
    LU_GLANCE_S = f(b"Throw\0".as_ptr(), b"GlanceMs\0".as_ptr(), 4000, ini).clamp(0, 30_000) as f32 / 1000.0;
    c47menu_lure[6] = LU_ONE.load(SeqCst) as u32; c47menu_lure[7] = (LU_GLANCE_S * 1000.0) as u32;
}

/// At start: ini [Coin].
pub(crate) unsafe fn co_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Coin\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) == 0 { return; }
    CO_KEY.store(f(b"Coin\0".as_ptr(), b"Key\0".as_ptr(), 89, ini).clamp(1, 254) as usize, SeqCst);
    CO_ENABLED.store(1, SeqCst);
    lure_ini(f, ini);
    CO_THROW_CM = f(b"Coin\0".as_ptr(), b"ThrowCm\0".as_ptr(), 900, ini).clamp(100, 3000) as f32;
    CO_RADIUS_CM = f(b"Coin\0".as_ptr(), b"RadiusCm\0".as_ptr(), 1500, ini).clamp(100, 3000) as f32;
    CO_NEAR_CM = f(b"Coin\0".as_ptr(), b"NearCm\0".as_ptr(), CO_THROW_CM as i32, ini).clamp(50, 3000) as f32;
    let num = |k: &[u8], d: i32, lo: i32, hi: i32| f(b"Coin\0".as_ptr(), k.as_ptr(), d, ini).clamp(lo as u32, hi as u32) as f32;
    CO_HOLD_S = num(b"HoldMs\0", 800, 0, 5000) / 1000.0;
    let (sn, cs) = turn(num(b"LiftDeg\0", 15, 0, 60) * 0.017_453_292);
    CO_LIFT = sn / cs;
    CO_FALL = num(b"FallCmS2\0", 981, 100, 5000);
    CO_WALL = num(b"WallBounce\0", 50, 0, 100) / 100.0;
    CO_FLOOR = num(b"FloorBounce\0", 30, 0, 90) / 100.0;
    CO_SLIDE = num(b"FloorSlide\0", 20, 0, 100) / 100.0;
    let shop = num(b"Shop\0", 0, 0, 1) != 0.0;
    CO_SHOP.store(shop as usize, SeqCst);
    let price = f(b"Coin\0".as_ptr(), b"Price\0".as_ptr(), -1, ini);
    if (price as i32) >= 0 { CO_PRICE.store(price.min(1_000_000) as usize, SeqCst); }
    let vis = num(b"Visible\0", shop as i32, 0, 1) != 0.0;
    CO_VISIBLE.store(vis as usize, SeqCst);
    *sdbg(0) = shop as u32 | (vis as u32) << 2;
    *dbg(7) = 1;
    CO_ON.store(1, SeqCst);
}
