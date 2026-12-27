//! c47menu: ride an elevator with a dragged body (feature `elevator_body_ride`, ini [Elevator] BodyRide=1, default off;
//! tasks/notes/re-elevator.md plan B, tasks/notes/elevator-drag.md).
//!
//! Stock (also the original game): 47 drags a body into a car, uses the panel, and the car leaves without it. Two causes
//! (re-elevator.md): the button press ends the drag (47's action handler 0x0fddeec0: MSG_PUSHBUTTON while dragging ->
//! vfunc 0x8c8, then 0x934(0) = the drag toggle 0x0fddec70), and a ragdoll is a world-space particle system: the car's
//! move (ZGEOM_ElevatorHouse 0x0fccb1a0, state 1: geom vfunc 0x178 get / 0x14c set position) carries the car room's
//! children - 47 rides - but never the particles, so the body hangs where it was (scratch/elev_drag_probe.py, C1_4
//! Shaft04: car down 1010 cm, 47 with it, the body's particles stayed at y 724 although its group's parent WAS the car
//! room; re-parenting the group alone would not move it).
//!
//! What this does, every frame on the game thread (overlay.rs ov_swap), without engine patches:
//! - Cars: each ElevatorHouse object (0x5c bytes, vtable 0x0feb0598: +4 its component record, +8 the car room geom,
//!   +0x4c state 0 idle / 2 waiting for the doors / 1 moving, +0x54 target height) is found through its component
//!   record (vtable 0x0febc95c, +8 = the house), which IS in the engine's object table (the house is not;
//!   scratch/elev_link_probe.py). Scanned once per 47 (a new level / load) and every 3 s while none were found.
//! - Keep the drag: when the car 47 stands in (47's group's parent = the car room) leaves its stop and his drag ended
//!   within GRAB_MS (game time) of that - before or after: the press and the drop come in either order - he takes the
//!   same body again (vfunc 0x934(body), as c47turn's drag key). Once per ride: a later drop is the player's own.
//!   The dragged body = the dead character whose CRagDoll +0x50 is set (MSG_DRAGSTART sets it, MSG_DRAGEND clears it;
//!   elev_drag_probe.py --who). Only a body lying in the car (in_car: beside 47, at his floor's height) rides.
//! - Carry (kinematic): at the car's first moving frame the body's particles are taken relative to the car; every
//!   moving frame they are SET to that pose at the car's height (position, previous and old alike = no velocity,
//!   awake), going up one frame ahead. The ride ends when the car stops: the body lies where it lay on the car floor.
//!   (A body more than LEFT_CM from 47 when the car starts moving is not carried.)
//! - Saves (saves.rs sv_save): no save while any car is moving or waiting for its doors (el_moving) - a body or a
//!   character saved mid-shaft is restored in the shaft (owner rule 2026-12-09: refuse and say why).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_HOUSE: usize = 0x0feb_0598;                        // ZGEOM_ElevatorHouse's object (0x0fcca960 allocates it)
const VT_COMPONENT: usize = 0x0feb_c95c;                    // a geom's component record (+8 = its object)
const VT_SDOOR: usize = 0x0feb_04f4;                        // ZGROUP_SlidingDoor's object (+8 its geom, +0xc open/close s)
// C5_1's elevator door closes in 0.35 s, not 0.78 (owner, playtest 030: 47 sent the car up and stepped out before the
// doors shut - the stairway under the shaft opened without the CIA agent). The door's +0xc is its slide time in
// seconds (HitmanDlc 0xfcca753: countdown = +0xc * 10 ticks of 0.1 s; scratch/c5_1_doors_probe.py: SDoor01 in LiftA, 0.78).
const C5_1_DOOR_S: f32 = 0.35;
const MAX_CARS: usize = 16;
const GRAB_MS: u32 = 1500;                                  // drag ended this close to the car leaving = the button press
const DRAG_BIT: usize = 0x20_0000;                          // hero +0x3034: dragging a body
const RAGDOLL: &[u8] = b"RagDoll\0";
const CAR_CM: f32 = 220.0;                                  // a body in the car: its middle this close to 47 sideways,
const CAR_DOWN: f32 = 60.0;                                 // no lower than this under his feet
const CAR_UP: f32 = 180.0;                                  // and no higher than this above them
const LEFT_CM: f32 = 300.0;                                 // further than this from 47 mid-ride: left behind, not carried
const ARRIVE_LIFT: f32 = 5.0;                               // cm: the body is set this high at the stop

pub(crate) static EL_ON: AtomicUsize = AtomicUsize::new(0);
static EL_KNIFE: AtomicUsize = AtomicUsize::new(0);         // [Elevator] KnifeExit (feature elevator_knife_exit)
static EL_MOVING: AtomicUsize = AtomicUsize::new(0);        // a car is moving or closing to move (game thread)
static mut CARS: [usize; MAX_CARS] = [0; MAX_CARS];         // house objects
static mut CAR_Y: [f32; MAX_CARS] = [0.0; MAX_CARS];        // car room height last frame
static mut CAR_ST: [usize; MAX_CARS] = [0; MAX_CARS];       // state last frame
static mut N_CARS: usize = 0;
static mut SCAN_AT: u32 = 0;
static mut HERO: usize = 0;
static mut HERO_AT: u32 = 0;
static mut WAS_DRAG: bool = false;
static mut DRAG_BODY: usize = 0;                            // the body 47 drags (or dragged last)
static mut DROP_AT: u32 = 0;                                // when that drag ended (game ms, min 1; 0 = none)
static mut RIDE_CAR: usize = 0;                             // index + 1 of the car carrying RIDE_BODY
static mut RIDE_BODY: usize = 0;
static mut RIDE_AT: u32 = 0;                                // when the ride's car left its stop (game ms)
static mut RIDE_GRABBED: bool = false;                      // this ride's one re-grab was made
static mut RIDE_REF: [[f32; 3]; 32] = [[0.0; 3]; 32];       // the body's particles at the first moving frame
static mut RIDE_N: usize = 0;                               // their count (0 = not taken yet)
static mut RIDE_REF_Y: f32 = 0.0;                           // the car room's height they belong to
static mut RIDE_HELD: bool = false;                         // 47 dragged the ride's body during the ride
static mut RIDE_KEYS: u32 = 0;                              // drag key presses (keys.rs c47menu_keys[0]) at the start

/// Tests: [0] cars found, [1] a car moving now, [2] re-grabs after a button press, [3] frames a body was carried,
/// [4] saves refused while a car moved (saves.rs), [5] drags ended, [6] rides started with a body,
/// [7] re-grabs at the stop (the engine let go mid-ride); knife (el_knife_out): [8] knives sent out of a car's door,
/// [9] throws from a car left stock (spot inside / car not at rest), [10] last planned spot's squared distance
/// from the car's middle (cm2); sill: [11] bodies lifted over a car's sill, [12] box test drop off (1 = patched now);
/// C5_1 door: [13] slide times written, [14] looks for the car doors by the current 47
#[no_mangle]
pub static mut c47menu_elev: [u32; 15] = [0; 15];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_elev) as *mut u32).add(i) }
/// Tests: switch the feature (1 on, 0 off) without the ini; returns the old value.
#[no_mangle]
pub extern "system" fn c47menu_el_set(on: usize) -> usize { EL_ON.swap((on != 0) as usize, SeqCst) }

/// saves.rs: a car is moving now (only while the feature is on).
pub(crate) fn el_moving() -> bool { EL_ON.load(SeqCst) != 0 && EL_MOVING.load(SeqCst) != 0 }
pub(crate) unsafe fn el_refused() { *dbg(4) += 1; }

pub(crate) unsafe fn el_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    EL_ON.store((f(b"Elevator\0".as_ptr(), b"BodyRide\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0) as usize, SeqCst);
    EL_KNIFE.store((f(b"Elevator\0".as_ptr(), b"KnifeExit\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0) as usize, SeqCst);
}

unsafe fn house_ok(nv: &Nav, h: usize) -> bool { ok(h, 0x5c) && u32at(h) == rl(nv, VT_HOUSE) && ok(u32at(h + 8), 0x48) }

unsafe fn scan_cars(nv: &Nav) {
    let (vc, vh) = (rl(nv, VT_COMPONENT), rl(nv, VT_HOUSE));
    let cars = &mut *core::ptr::addr_of_mut!(CARS);
    let mut n = 0usize;
    for_objects(nv, &mut |p| {
        if n >= MAX_CARS || u32at(p) != vc || !ok(p, 0x18) { return; }
        let h = u32at(p + 8);
        if !ok(h, 0x5c) || u32at(h) != vh || !ok(u32at(h + 8), 0x48) || cars[..n].contains(&h) { return; }
        cars[n] = h; n += 1;
    });
    for i in 0..n { CAR_Y[i] = f32at(u32at(cars[i] + 8) + 0xc); CAR_ST[i] = u32at(cars[i] + 0x4c); }
    N_CARS = n; RIDE_CAR = 0; RIDE_BODY = 0; RIDE_N = 0;
    *dbg(0) = n as u32;
}

/// The character's CRagDoll (routine lookup by name, as ragdoll_pose.rs), or 0.
unsafe fn ragdoll(t: usize) -> usize {
    let Some(nv) = &NAV else { return 0 };
    // DRAG_BODY / RIDE_BODY are kept after the drag: a body removed since is no character any more
    if !ok(t, 0x900) || u32at(t) != rl(nv, VT_TLO) { return 0; }
    let state: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(u32at(u32at(t) + 0x240));
    let rd = state(t, RAGDOLL.as_ptr());
    if !ok(rd, 0x58) || u32at(rd + 8) != t { return 0; }
    rd
}
/// The middle of a body's ragdoll particles (CRagDoll +0x14 = the particle system: +0xf array, +0x28 count, particle
/// 0x39 bytes, pos at +0xc; ragdoll_pose.rs). None: no ragdoll / not finite.
unsafe fn body_mid(t: usize) -> Option<[f32; 3]> {
    let rd = ragdoll(t);
    if rd == 0 { return None; }
    let cps = u32at(rd + 0x14);
    if !ok(cps, 0x2c) { return None; }
    let n = ((cps + 0x28) as *const i32).read_unaligned();
    let arr = u32at(cps + 0xf);
    if n <= 0 || n > 32 || !ok(arr, n as usize * 0x39) { return None; }
    let mut c = [0f32; 3];
    for i in 0..n as usize { for k in 0..3 { c[k] += f32at(arr + i * 0x39 + 0xc + 4 * k); } }
    for k in 0..3 { c[k] /= n as f32; if !c[k].is_finite() { return None; } }
    Some(c)
}
/// The body's particle system (count 1..32, array readable), or 0.
unsafe fn cps_of(t: usize) -> usize {
    let rd = ragdoll(t);
    if rd == 0 { return 0; }
    let cps = u32at(rd + 0x14);
    if !ok(cps, 0x2c) { return 0; }
    let n = ((cps + 0x28) as *const i32).read_unaligned();
    if n <= 0 || n > 32 || !ok(u32at(cps + 0xf), n as usize * 0x39) { return 0; }
    cps
}
/// The ride's reference: the body's particles now, belonging to car height `car_y`.
unsafe fn take_ref(t: usize, car_y: f32) -> bool {
    let cps = cps_of(t);
    if cps == 0 { return false; }
    let n = u32at(cps + 0x28); let arr = u32at(cps + 0xf);
    let r = &mut *core::ptr::addr_of_mut!(RIDE_REF);
    for i in 0..n { for k in 0..3 {
        r[i][k] = f32at(arr + i * 0x39 + 0xc + 4 * k);
        if !r[i][k].is_finite() { return false; }
    } }
    RIDE_N = n; RIDE_REF_Y = car_y;
    true
}
/// Every used particle to its reference + `dy` up: position, previous and old alike (no velocity), forces cleared,
/// the system awake (its CalcMats sets the skeleton from the particles) - the writes of ragdoll_pose.rs write_body.
unsafe fn place(t: usize, dy: f32) -> bool {
    let cps = cps_of(t);
    if cps == 0 || u32at(cps + 0x28) != RIDE_N || !dy.is_finite() { return false; }
    let arr = u32at(cps + 0xf);
    let r = &*core::ptr::addr_of!(RIDE_REF);
    for i in 0..RIDE_N {
        let p = arr + i * 0x39;
        if *((p + 0x38) as *const u8) == 0 { continue; }
        let v = [r[i][0], r[i][1] + dy, r[i][2]];
        for off in [0x00usize, 0x0c, 0x18] { for k in 0..3 { ((p + off + 4 * k) as *mut f32).write_unaligned(v[k]); } }
        for k in 0..3 { ((p + 0x24 + 4 * k) as *mut f32).write_unaligned(0.0); }
    }
    *((cps + 4) as *mut u8) = 0;
    true
}
/// 47's feet (world, +0x8e8).
unsafe fn feet(h: usize) -> [f32; 3] { [f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0)] }
/// The body lies in the car 47 stands in: beside him (CAR_CM) at his floor's height.
unsafe fn in_car(h: usize, t: usize) -> bool {
    let (m, p) = match body_mid(t) { Some(m) => (m, feet(h)), None => return false };
    let (dx, dz) = (m[0] - p[0], m[2] - p[2]);
    dx * dx + dz * dz <= CAR_CM * CAR_CM && m[1] >= p[1] - CAR_DOWN && m[1] <= p[1] + CAR_UP
}
unsafe fn near_hero(h: usize, t: usize, cm: f32) -> bool {
    let (m, p) = match body_mid(t) { Some(m) => (m, feet(h)), None => return false };
    let d = [m[0] - p[0], m[1] - p[1], m[2] - p[2]];
    d[0] * d[0] + d[1] * d[1] + d[2] * d[2] <= cm * cm
}
/// The body 47 drags now: a dead character whose ragdoll has the dragged flag (+0x50).
unsafe fn dragged_body(nv: &Nav) -> usize {
    let vt = rl(nv, VT_TLO);
    let mut out = 0usize;
    for_objects(nv, &mut |t| {
        if out != 0 || u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) == 0 { return; }
        let rd = ragdoll(t);
        if rd != 0 && *((rd + 0x50) as *const u8) != 0 { out = t; }
    });
    out
}

/// Game thread, every frame.
// Over the sill (playtest 022, owner: "some kind of invisible barrier stops bodies from being dragged into elevators";
// scratch/elev_sill_probe.py, C1_4 Shaft04, 47 walking backwards from the landing into the car with a body):
// 1. The drag ends the frame 47's room becomes the car room: hero vfunc 0x820 = 0x0fdf13e0 tests a 30x90x30 box at
//    him (scene vfunc 0x468) and, when it meets geometry and vfunc 0x704 != 0 (his room can move: any car), lets go
//    (0x934(0)). It does nothing else, so while the feature is on its `je` at 0x0fdf147b is a `jmp` (box_switch;
//    the original byte is put back when the feature is switched off). Also ends the mid-ride drops seen before.
// 2. With that off, the body still stops at the landing's gate (Gate12, x -5005): its particles never pass x -5011
//    (a knife's rigid body crosses it; moving the body's group into the car room alone did not help), and once 47
//    is 200 cm ahead the leash (0x0fe59660) lets go. So when 47 drags a body, stands in a car at rest and the body
//    is not in that car room and lags more than STUCK_CM behind him, the body is lifted over that line once per
//    drag: every particle moves towards him by the body's length along that line + SILL_PAST_CM (its front was on
//    the line, so its back ends just past it), to his floor's height + 5 cm, at rest; and its group goes into the
//    car room (room vfunc 0x43c, as 47's drop does). It then lies on the car floor and follows the drag.
const STUCK_CM: f32 = 165.0;
const SILL_PAST_CM: f32 = 20.0;
const BOX_SITE: usize = 0x0fdf_147b;                       // je (0x74 0x23) after the box test's hit check
static mut SILL_DONE: usize = 0;                           // the body already lifted in this drag
static mut BOX: (usize, usize, usize, bool) = (0, 0, 0, false);   // site, VirtualProtect, FlushInstructionCache, patched
pub(crate) unsafe fn el_install(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let site = rb(BOX_SITE, PREF_BASE, dlc);
    if same(site as *const u8, &[0x74, 0x23]) { BOX = (site, vprot as usize, fic, false); }
}
unsafe fn box_switch(on: bool) {
    let (site, vp, fic, now) = BOX;
    if site == 0 || on == now { return; }
    let vprot: FnVirtualProtect = core::mem::transmute(vp);
    if write(site as *mut u8, &[if on { 0xeb } else { 0x74 }], vprot, fic) { BOX.3 = on; *dbg(12) = on as u32; }
}
unsafe fn sill(h: usize, room: usize, t: usize) {
    let cars = &*core::ptr::addr_of!(CARS);
    if !(0..N_CARS).any(|i| u32at(cars[i] + 8) == room && u32at(cars[i] + 0x4c) == 0) { return; }
    let bg = u32at(t + 0x44);
    if !ok(bg, 0x48) || u32at(bg + 0x44) == room { return; }
    let (m, p) = match body_mid(t) { Some(m) => (m, feet(h)), None => return };
    let (ux, uz) = (p[0] - m[0], p[2] - m[2]);
    let gap = crate::suspicion::sqrt(ux * ux + uz * uz);
    if !(gap > STUCK_CM && gap < 600.0) { return; }
    let (ux, uz) = (ux / gap, uz / gap);
    let cps = cps_of(t);
    if cps == 0 { return; }
    let n = u32at(cps + 0x28);
    let arr = u32at(cps + 0xf);
    let (mut lead, mut trail, mut low) = (f32::MIN, f32::MAX, f32::MAX);
    for i in 0..n {
        let q = arr + i * 0x39;
        if *((q + 0x38) as *const u8) == 0 { continue; }
        let a = f32at(q + 0xc) * ux + f32at(q + 0x14) * uz;
        lead = lead.max(a); trail = trail.min(a); low = low.min(f32at(q + 0x10));
    }
    let along = lead - trail + SILL_PAST_CM;
    let dy = p[1] - low + 5.0;
    if !(along > 0.0 && along < 300.0 && dy.abs() < 100.0) { return; }
    let d = [ux * along, dy, uz * along];
    for i in 0..n {
        let q = arr + i * 0x39;
        if *((q + 0x38) as *const u8) == 0 { continue; }
        let v = [f32at(q + 0xc) + d[0], f32at(q + 0x10) + d[1], f32at(q + 0x14) + d[2]];
        for off in [0x00usize, 0x0c, 0x18] { for k in 0..3 { ((q + off + 4 * k) as *mut f32).write_unaligned(v[k]); } }
        for k in 0..3 { ((q + 0x24 + 4 * k) as *mut f32).write_unaligned(0.0); }
    }
    *((cps + 4) as *mut u8) = 0;
    if ok(u32at(room), 0x440) {
        let add: unsafe extern "thiscall" fn(usize, usize, u32, u32) = core::mem::transmute(u32at(u32at(room) + 0x43c));
        add(room, bg, 0, 0);
    }
    SILL_DONE = t;
    *dbg(11) += 1;
}

/// C5_1's elevator door: faster (always on, not part of the body ride). Once per 47 (a mission start / load):
/// every SlidingDoor whose geom sits in an elevator car room under "C5-1_Elevator" gets C5_1_DOOR_S.
/// A look that finds no car door yet (47 there before the elevator's records: full run 12-24, a busy PC) is tried again
/// every 2 s; done for this 47 once a car door was found, or after DOOR_TRIES looks (any other level: no such rooms).
/// A new copy of the mission can hand the new 47 the old one's address (C5_1 restarted twice, 12-24: the same 47 three
/// times, new doors at 0.78 that nobody looked for): the game clock going back starts the look over (rating.rs rt_draw).
/// Test switches (env, read once): C47MENU_DOOR_EARLY=1 = each 47's first look sees no rooms (the early look on
/// purpose); C47MENU_DOOR_ONCE=1 = the old way, one look per 47 whatever it found (MUTATE: red with DOOR_EARLY);
/// C47MENU_DOOR_KEEP=1 = a clock going back is ignored, as before 12-24 (MUTATE of test_c5_1_elevator_restart).
static mut DOOR_CLOCK: f32 = -1.0;                                 // the game clock last frame
static mut DOOR_HERO: usize = 0;
static mut DOOR_AT: u32 = 0;
static mut DOOR_LOOK: (usize, u32) = (0, 0);                       // (47 being looked for, looks so far)
static mut DOOR_ENV: u8 = 0xff;                                    // bit 1 DOOR_EARLY, bit 2 DOOR_ONCE, bit 4 DOOR_KEEP; 0xff = not read
const DOOR_TRIES: u32 = 15;
unsafe fn door_env() -> u8 {
    if DOOR_ENV == 0xff {
        DOOR_ENV = 0;
        let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
        if ge != 0 {
            let ge: unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32 = core::mem::transmute(ge);
            let mut b = [0u8; 4];
            if ge(b"C47MENU_DOOR_EARLY\0".as_ptr(), b.as_mut_ptr(), 4) > 0 && b[0] == b'1' { DOOR_ENV |= 1; }
            b = [0u8; 4];
            if ge(b"C47MENU_DOOR_ONCE\0".as_ptr(), b.as_mut_ptr(), 4) > 0 && b[0] == b'1' { DOOR_ENV |= 2; }
            b = [0u8; 4];
            if ge(b"C47MENU_DOOR_KEEP\0".as_ptr(), b.as_mut_ptr(), 4) > 0 && b[0] == b'1' { DOOR_ENV |= 4; }
        }
    }
    DOOR_ENV
}
unsafe fn c5_doors(nv: &Nav, now: u32) {
    let gt = sus_now(nv);                                              // every frame: a short load fits between two looks
    if gt > 0.0 {                                                     // (0 = no clock to read: no signal)
        if gt + 0.5 < DOOR_CLOCK && door_env() & 4 == 0 { DOOR_HERO = 0; DOOR_LOOK = (0, 0); }
        DOOR_CLOCK = gt;
    }
    if now.wrapping_sub(DOOR_AT) < 2000 { return; }
    DOOR_AT = now;
    let h = hero(nv);
    if h == 0 || h == DOOR_HERO { return; }
    let env = door_env();
    if DOOR_LOOK.0 != h { DOOR_LOOK = (h, 0); }
    DOOR_LOOK.1 += 1;
    if env & 2 != 0 || DOOR_LOOK.1 >= DOOR_TRIES { DOOR_HERO = h; }
    *dbg(14) = DOOR_LOOK.1;
    if env & 1 != 0 && DOOR_LOOK.1 == 1 { return; }               // test: the early look
    let (vc, vh, vd) = (rl(nv, VT_COMPONENT), rl(nv, VT_HOUSE), rl(nv, VT_SDOOR));
    let mut rooms = [0usize; MAX_CARS]; let mut n = 0usize;
    for_objects(nv, &mut |p| {
        if n >= MAX_CARS || u32at(p) != vc || !ok(p, 0x18) { return; }
        let x = u32at(p + 8);
        if !ok(x, 0x5c) || u32at(x) != vh || !ok(u32at(x + 8), 0x48) { return; }
        let room = u32at(x + 8);
        let par = u32at(room + 0x44); let pn = if ok(par, 0x38) { u32at(par + 0x34) } else { 0 };
        if pn != 0 && ok(pn, 4) && core::slice::from_raw_parts(pn as *const u8, 4) == b"C5-1" && !rooms[..n].contains(&room) { rooms[n] = room; n += 1; }
    });
    if n == 0 { return; }
    let mut found = false;
    for_objects(nv, &mut |p| {
        if u32at(p) != vc || !ok(p, 0x18) { return; }
        let d = u32at(p + 8);
        if !ok(d, 0x10) || u32at(d) != vd { return; }
        let geo = u32at(d + 8);
        if !ok(geo, 0x48) || !rooms[..n].contains(&u32at(geo + 0x44)) { return; }
        let tp = (d + 0xc) as *mut f32;
        let s = tp.read_unaligned();
        found = true;
        if s > C5_1_DOOR_S && s < 10.0 { tp.write_unaligned(C5_1_DOOR_S); *dbg(13) += 1; }
    });
    if found { DOOR_HERO = h; }
}

pub(crate) unsafe fn el_frame() {
    if let (Some(nv), Some(t)) = (&NAV, TICKS) { c5_doors(nv, t()); }
    box_switch(EL_ON.load(SeqCst) != 0);
    if EL_ON.load(SeqCst) == 0 { EL_MOVING.store(0, SeqCst); return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let now = match TICKS { Some(t) => t(), None => return };
    // the drop / car-leave window in GAME time (ms): a lockstep test runs faster than the wall clock, a slow PC slower
    let gt = sus_now(nv);
    let gms = if gt.is_finite() && gt > 0.0 { (gt * 1000.0) as u64 as u32 } else { now };
    // 47 (a full table scan: once a second, or when the cached one is gone)
    if HERO == 0 || !ok(HERO, 0x3038) || u32at(HERO) != rl(nv, VT_PLAYER) || now.wrapping_sub(HERO_AT) >= 1000 {
        HERO_AT = now;
        let h = hero(nv);
        let h = if ok(h, 0x3038) { h } else { 0 };
        if h != HERO { HERO = h; N_CARS = 0; SCAN_AT = 0; WAS_DRAG = false; DRAG_BODY = 0; DROP_AT = 0; }
    }
    let h = HERO;
    if h == 0 { EL_MOVING.store(0, SeqCst); return; }
    if N_CARS == 0 && (SCAN_AT == 0 || now.wrapping_sub(SCAN_AT) >= 3000) { SCAN_AT = now.max(1); scan_cars(nv); }
    let cars = &*core::ptr::addr_of!(CARS);
    // 47's room: hero -> his "Hero" group -> the room it is in (the car room while he stands in a car)
    let hg = u32at(h + 0x44);
    let room = if ok(hg, 0x48) { u32at(hg + 0x44) } else { 0 };
    // the drag: start (find the body once), end (remember when)
    let drag = u32at(h + 0x3034) & DRAG_BIT != 0;
    if drag && !WAS_DRAG { DRAG_BODY = dragged_body(nv); DROP_AT = 0; SILL_DONE = 0; }
    if !drag && WAS_DRAG { DROP_AT = gms.max(1); *dbg(5) += 1; }
    WAS_DRAG = drag;
    if drag && DRAG_BODY != 0 && SILL_DONE != DRAG_BODY && room != 0 { sill(h, room, DRAG_BODY); }
    let mut moving = 0usize;
    for i in 0..N_CARS {
        let c = cars[i];
        if !house_ok(nv, c) { N_CARS = 0; SCAN_AT = now.max(1); break; }   // the level went away: scan again later
        let geom = u32at(c + 8);
        let st = u32at(c + 0x4c);
        let y = f32at(geom + 0xc);
        let dy = y - CAR_Y[i];
        CAR_Y[i] = y;
        if st != 0 { moving = 1; }
        let left = CAR_ST[i] == 0 && st != 0;                  // the car leaves a stop this frame
        CAR_ST[i] = st;
        if left && geom == room {
            // 47 rides this car: the body he drags now - or let go of just before (the button press) - rides along
            RIDE_CAR = i + 1; RIDE_AT = gms; RIDE_GRABBED = false; RIDE_N = 0; RIDE_BODY = 0; RIDE_HELD = false;
            RIDE_KEYS = *(core::ptr::addr_of!(crate::keys::c47menu_keys) as *const u32);
        }
        if RIDE_CAR != i + 1 { continue; }
        if st == 0 {                                                // arrived: the last step, then it lies on the car floor
            // ARRIVE_LIFT cm up: resting particles sit a little into the floor when the pose is taken, and set there
            // after an up ride the body slipped through it (1 run in 4); from just above it settles onto the floor
            if RIDE_BODY != 0 && RIDE_N != 0 && place(RIDE_BODY, y - RIDE_REF_Y + ARRIVE_LIFT) { *dbg(3) += 1; }
            // the engine lets go mid-ride: 0x0fdf13e0 drops the drag while 47 counts as moving (vfunc 0x704) and a
            // 30x90x30 box at him meets scene geometry - the shaft's landings pass through it. The body rode anyway
            // (the carry needs no drag); at the stop 47 takes it again, unless the player pressed the drag key
            if RIDE_BODY != 0 && RIDE_HELD && !drag && *(core::ptr::addr_of!(crate::keys::c47menu_keys) as *const u32) == RIDE_KEYS
                && in_car(h, RIDE_BODY) {
                let toggle: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(h) + 0x934));
                toggle(h, RIDE_BODY);
                WAS_DRAG = u32at(h + 0x3034) & DRAG_BIT != 0;
                if WAS_DRAG { *dbg(7) += 1; DRAG_BODY = RIDE_BODY; DROP_AT = 0; }
            }
            RIDE_CAR = 0; RIDE_BODY = 0; RIDE_N = 0; continue;
        }
        let early = gms.wrapping_sub(RIDE_AT) <= GRAB_MS;
        if RIDE_BODY == 0 && early && DRAG_BODY != 0 && in_car(h, DRAG_BODY) {
            // dragging it as the car left, or let go of it within GRAB_MS before / after
            let dropped_near = DROP_AT != 0 && DROP_AT.wrapping_add(GRAB_MS).wrapping_sub(RIDE_AT) < 0x8000_0000;
            if drag || dropped_near { RIDE_BODY = DRAG_BODY; *dbg(6) += 1; }
        }
        // the press's drop: 47 takes the same body again, once per ride
        if RIDE_BODY != 0 && !drag && !RIDE_GRABBED && early && DROP_AT != 0
            && DROP_AT.wrapping_add(GRAB_MS).wrapping_sub(RIDE_AT) < 0x8000_0000 && ragdoll(RIDE_BODY) != 0 {
            RIDE_GRABBED = true; DROP_AT = 0;
            let toggle: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(u32at(u32at(h) + 0x934));
            toggle(h, RIDE_BODY);
            WAS_DRAG = u32at(h + 0x3034) & DRAG_BIT != 0;
            if WAS_DRAG { *dbg(2) += 1; DRAG_BODY = RIDE_BODY; }
        }
        if drag && RIDE_BODY != 0 && DRAG_BODY == RIDE_BODY { RIDE_HELD = true; }
        // a body that fell behind (out of the car) before the car moved is not carried
        if RIDE_BODY != 0 && RIDE_N == 0 && !near_hero(h, RIDE_BODY, LEFT_CM) { RIDE_BODY = 0; }
        if RIDE_BODY == 0 || dy == 0.0 || !dy.is_finite() || dy.abs() >= 200.0 { continue; }
        // Kinematic carry. Adding each frame's dy to the particles (rg_shift) let the physics fight it: going down the
        // body stuck at the old stop's height in 2 of 4 runs (a static collider there pushed it back up each step, then
        // the 200 cm leash ended the drag), going up the rising floor overlapped it every frame and it fell down the
        // shaft now and then. So at the first moving frame the particles are taken relative to the car (the car has
        // already moved this frame's dy, the body not), and every frame they are SET to that pose at the car's height.
        // Going up one frame ahead (+dy): this runs after the frame's update, and the floor rises dy in the next.
        if RIDE_N == 0 && !take_ref(RIDE_BODY, y - dy) { RIDE_BODY = 0; continue; }
        if place(RIDE_BODY, y - RIDE_REF_Y + if dy > 0.0 { dy } else { 0.0 }) {
            *dbg(3) += 1;
        }
    }
    EL_MOVING.store(moving, SeqCst);
    *dbg(1) = moving as u32;
}

// Knife out of a car (feature `elevator_knife_exit`, ini [Elevator] KnifeExit=1, default off; re-elevator.md plan A,
// tasks/notes/elevator-drag.md). Stock: 47's drop 0x0fd9e2a0 re-parents the item into his room (hero vfunc 0x10c(0),
// room vfunc 0x43c(item, 0, 0) at 0x0fd9e516) - in a car, the car room - and when hero vfunc 0x704 != 0 (he stands in
// a car: his room moves) it only lays the item flat on the floor under the drop point (scene vfunc 0x3c0, 300 cm
// down) and returns BEFORE waking its rigid body. So throw_any's SetVelocity (fly_frame) had no body to go to and the
// knife lay at his feet (scratch/elev_knife_probe.py: no SetVelocity sent, the knife never moved). Not the car's
// invisible doors, not the room: once its body is awake, a knife in the car room flies out of the door and the engine
// moves it into the landing's room by itself (C1_4 Shaft04: it came to rest in C1-4_GuardLobby; re-parenting it to
// the lobby by hand froze it in the air).
// So: the first frame the thrown knife is out of his hand, if its parent is a car room at rest (house state 0) and the
// throw's planned spot (throw_any's trace) is more than EXIT_CM from the car's middle (out of the door), the knife is
// put back at the launch point and its body is woken as the drop's other path does (item vfunc 0x248
// ("ZGEOM_QRigidBody", 1), events 1 and 2, Activate, SetSndInfo); throw_any sends the SetVelocity on the next frame.
// A throw at the car's own walls stays stock (it lies in the car and rides with it).
const EXIT_CM: f32 = 160.0;
/// Tests: switch the knife exit (1 on, 0 off) without the ini; returns the old value.
#[no_mangle]
pub extern "system" fn c47menu_el_knife_set(on: usize) -> usize { EL_KNIFE.swap((on != 0) as usize, SeqCst) }

unsafe fn geom_world(o: usize, m: &mut [f32; 16], p: &mut [f32; 4]) -> Option<[f32; 3]> {
    if !ok(o, 0x48) || !ok(u32at(o), 0x194) { return None; }
    let f: unsafe extern "thiscall" fn(usize, *mut f32, *mut f32) = core::mem::transmute(u32at(u32at(o) + 0x190));
    f(o, m.as_mut_ptr(), p.as_mut_ptr());
    if p.iter().take(3).any(|v| !v.is_finite() || v.abs() > 1.0e6) { None } else { Some([p[0], p[1], p[2]]) }
}
unsafe fn house_of(nv: &Nav, room: usize) -> usize {
    let (vc, vh) = (rl(nv, VT_COMPONENT), rl(nv, VT_HOUSE));
    let mut out = 0usize;
    for_objects(nv, &mut |p| {
        if out != 0 || u32at(p) != vc || !ok(p, 0x18) { return; }
        let h = u32at(p + 8);
        if ok(h, 0x5c) && u32at(h) == vh && u32at(h + 8) == room { out = h; }
    });
    out
}

/// throw_any fly_frame: the thrown item `w` just left 47's hand and the drop woke no rigid body for it. `from` = the
/// launch point, `spot` = the planned landing, `t0` = when the throw was made (one look per throw: fly_frame asks every
/// frame until its body shows up). Returns the body this woke (0 = left stock).
static mut KX_SEEN: (usize, f32) = (0, 0.0);
pub(crate) unsafe fn el_knife_out(nv: &Nav, w: usize, t0: f32, from: [f32; 3], spot: [f32; 3]) -> usize {
    if EL_KNIFE.load(SeqCst) == 0 || !ok(w, 0x48) || !ok(u32at(w), 0x4a4) || KX_SEEN == (w, t0) { return 0; }
    KX_SEEN = (w, t0);
    let room = u32at(w + 0x44);
    if !ok(room, 0x48) { return 0; }
    let house = house_of(nv, room);
    if house == 0 { return 0; }
    let (mut m, mut p) = ([0f32; 16], [0f32; 4]);
    let c = match geom_world(room, &mut m, &mut p) { Some(c) => c, None => return 0 };
    let d2 = (spot[0] - c[0]) * (spot[0] - c[0]) + (spot[2] - c[2]) * (spot[2] - c[2]);
    *dbg(10) = d2 as u32;
    if u32at(house + 0x4c) != 0 || d2 < EXIT_CM * EXIT_CM { *dbg(9) += 1; return 0; }
    // the drop laid it on the car floor: back to the launch point (where the drop's other path leaves it)
    if geom_world(w, &mut m, &mut p).is_none() { return 0; }
    let set: unsafe extern "thiscall" fn(usize, *const f32, *const f32) = core::mem::transmute(u32at(u32at(w) + 0x160));
    let q = [from[0], from[1], from[2], p[3]];
    set(w, m.as_ptr(), q.as_ptr());
    let get: unsafe extern "thiscall" fn(usize, *const u8, u32) -> usize = core::mem::transmute(u32at(u32at(w) + 0x248));
    let rb = get(w, b"ZGEOM_QRigidBody\0".as_ptr(), 1);
    if !ok(rb, 0x3c) || !ok(u32at(rb), 0x10) { return 0; }
    let ev: unsafe extern "thiscall" fn(usize, u32, usize, usize) = core::mem::transmute(u32at(u32at(rb) + 0xc));
    ev(rb, 1, 0, 0);
    ev(rb, 2, 0, 0);
    let act = crate::checkpoint::msg_id(nv, b"Activate\0");
    if act != 0 { ev(rb, 0x80, 0, act); }
    let snd = crate::checkpoint::msg_id(nv, b"SetSndInfo\0");
    if snd != 0 {
        let info: unsafe extern "thiscall" fn(usize) -> u32 = core::mem::transmute(u32at(u32at(w) + 0x4a0));
        let arg = [info(w), 1u32];
        ev(rb, 0x80, arg.as_ptr() as usize, snd);
    }
    *dbg(8) += 1;
    rb
}
