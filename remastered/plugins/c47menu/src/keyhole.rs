//! c47menu: peek through a keyhole (owner 2026-12-23: "look through keyholes ... move the camera around a little bit
//! so you can see through"). [Keyhole] Enabled=1, Key (75 = K; 0 = off). Our own feature and our own mask.
//!
//! - The door: Doors.cpp objects (vtables 0xfeb0320 / 0xfeb0370 / 0xfeb0450; saves.rs doors_scan has the same scan),
//!   +0x7d status (3 = closed), +0x91 its geometry; the geometry's world matrix + position by vfunc 0x190(&m, &p) (as
//!   suspicion.rs geom_world). The level's doors are scanned once per 47 (a new level / restart: a new hero). A door
//!   qualifies when it is closed, its plane is 0..Range cm in front of 47 and its pivot within Side cm sideways. The
//!   door's normal is whichever horizontal axis of its matrix lines up best with 47's facing (doors are thin boxes: one
//!   of the two horizontal axes is the panel's normal), signed to point away from 47.
//! - The camera: the camera set call hook (first_person.rs FP_HOOK 0xfce7ea1) calls kh_view in every view (fp_record
//!   outside first person, at the end of fp_clamp in it - once per frame): the view matrix at [ebp-0x104] (rows forward, up, right)
//!   and the position at [ebp-0x68] are replaced by the peek's: Past cm beyond the door plane on 47's line through it,
//!   Eye cm above his feet, looking along the door normal turned by the peek's yaw / pitch. Stopping the override gives
//!   the camera back: the stock / first-person camera underneath was never changed.
//! - The look: while peeking, the window hook lets the game take each WM_MOUSEMOVE, reads what it added to the mouse
//!   accumulators (sysinterface +0xa95 x / +0xa99 y) and puts them back, so neither 47's turn nor c47turn's free look
//!   sees the mouse (47 keeps his heading, the camera heading is the same afterwards); the delta turns the peek instead,
//!   clamped to YawMax / PitchMax degrees.
//! - The angle: fov.rs's SetFov hook (Camera01) passes Fov degrees while peeking.
//! - The mask: kh_draw (overlay.rs, every frame): a keyhole-shaped hole (a circle over a narrowing slot) in a black
//!   screen, with a soft edge.
//! - Ending: the key again, any movement key, 47 moving away (> 20 cm: pushed, a script), his death or a menu. Guards who see
//!   or shoot him do NOT end it (owner 12-25: "why can't he just be peeking through and guards can still shoot him and detect
//!   him like normal? ... I dont like having to force the player to exit the keyhole") and nothing is written on the screen ("respect
//!   the players intelligence. You should hear the guard shooting and 47s pain grunts").
//!   SpottedPercent / EndOnHurt=1 bring the old forced ends back.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static KH_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static KH_KEY: AtomicUsize = AtomicUsize::new(0);
static mut KH_FOV: f32 = 40.0;
static mut KH_YAW_MAX: f32 = 25.0;
static mut KH_PITCH_MAX: f32 = 15.0;
static mut KH_PAST: f32 = 30.0;              // cm beyond the door plane
static mut KH_EYE: f32 = 107.0;              // cm above hero+0x8ec, which is ~13 cm over the floor: 120 cm, halfway up the game's
                                             // usual 230-250 cm door (705 door leaves measured, notes owner-1225.md)
static mut KH_RANGE: f32 = 110.0;            // cm: the door plane at most this far in front of 47
static mut KH_SIDE: f32 = 160.0;             // cm: the door pivot at most this far sideways (the pivot is a hinge edge)
static mut KH_K: f32 = 0.08;                 // degrees per mouse count (first person's pitch speed)
static mut KH_CROUCH: bool = true;           // crouch while peeking
static mut KH_SUS_END: f32 = 0.50;           // a watcher's suspicion RISING by this much (or to full) ends the peek (0 = never)
static mut KH_SUS_ABS: bool = false;         // SpottedAbsolute=1: the old rule, any suspicion above it (tests' MUTATE)
const P_N: usize = 48;                       // suspicion.rs N
static mut P_SUS: [(usize, f32); P_N] = [(0, 0.0); P_N];   // (guard, his suspicion when the peek began, following it down)
static mut WHY_AT: u32 = 0;                  // tick a guard / a hit ended the last peek (0 = no line to show)
static mut WHY: u32 = 0;
const WHY_MS: u32 = 2000;
static mut KH_SABOTAGE: bool = false;        // tests' MUTATE: [Keyhole] Sabotage=1 never moves the camera
// tests' MUTATE switches for the review fixes (each on by default; 0 brings the old behaviour back)
static mut KH_WALL: bool = true;             // WallCheck: a ray keeps the camera in front of a wall behind the door
static mut KH_HURT_END: bool = true;         // EndOnHurt: health / armour going down ends the peek
static mut KH_LOAD_END: bool = true;         // EndOnLoad: a load / restart / new 47 ends the peek
static mut KH_CFG_KEYS: bool = true;         // MoveKeysFromCfg: the movement keys come from Hitman.cfg (else W A S D)
static mut KH_HIDE_HUD: bool = true;         // HideHud: the HUD is hidden while peeking
pub(crate) static mut KH_FP_TWICE: bool = false;  // FpTwice=1: fp_record calls kh_view in first person too (the old double call)
static mut KH_PROMPT_CLEAR: bool = true;    // PromptClear=0: the old prompt that stayed up over menus (Antigravity review)
static mut KH_DIAG_ANY: bool = false;        // Diagonals=1: the old 8-direction snap for every door (review item 1)

const DOOR_VTS: [usize; 3] = [0x0feb_0320, 0x0feb_0370, 0x0feb_0450];
const GEO_GET: usize = 0x0fd6_2120;          // geometry vfunc 0x190(&matrix, &pos) get
const MAX_DOORS: usize = 1024;               // before the live check, so freed doors count too (C1_4 alone has 88 live ones)
static mut DOORS: [usize; MAX_DOORS] = [0; MAX_DOORS];
static mut DOOR_GEO: [usize; MAX_DOORS] = [0; MAX_DOORS];   // each one's geometry at the scan (it was a live object then)
static mut KH_LIVE: bool = true;             // LiveDoors=0: the old list, freed doors included (tests' MUTATE)
static mut NDOORS: usize = 0;
static mut DOORS_HERO: usize = 0;            // the 47 the list was made for
static mut SCAN_AT: u32 = 0;
static mut KEY_SCAN: bool = false;             // kh_start: an empty list is scanned at once
static mut EMPTY_SCANS: u32 = 0;               // scans in a row that found no door
const EMPTY_MAX: u32 = 4;                      // the first ones 1 s apart (47 can exist before the level's doors do), then
const EMPTY_WAIT_MS: [u32; 3] = [5_000, 15_000, 60_000];    // longer each time, then none: a level without doors
const KEY_WAIT_MS: u32 = 10_000;               // key presses in such a level: at most one scan (~80 ms, game thread) per this
static mut KEY_AT: u32 = 0;
// The walk through the heap runs on a thread of its own (up to 12-25 it ran on the game thread: one frame of 73-87 ms
// every 30 s in C4_1, which has no doors); the game thread only checks what it found.
static W_STATE: AtomicUsize = AtomicUsize::new(0);           // 0 = no walk, 1 = running, 2 = done, W_CAND is ours again
static mut W_STALE: bool = false;              // the running walk began before the present 47: drop what it finds
static mut W_CAND: [usize; MAX_DOORS] = [0; MAX_DOORS];
static mut W_N: usize = 0;
static mut W_VTS: [u32; 3] = [0; 3];
static mut W_BUF: [u32; 0x4000] = [0; 0x4000];
static mut DOORS_SEQ: usize = 0;               // airport.rs am_level_seq the list was made for (a load can put the new 47 where the old one was)
static mut W_SLOW: u32 = 0;                    // tests: ms to sleep before every 16th read (a load then falls into the walk)
/// Tests: walks [0] started, [1] ended, [2] dropped (47 / the level changed meanwhile), [3] taken over; [4] scans on the game thread.
#[no_mangle]
pub static mut c47menu_door_walks: [u32; 8] = [0; 8];
unsafe fn wdbg(i: usize) { let p = (core::ptr::addr_of_mut!(c47menu_door_walks) as *mut u32).add(i); *p = (*p).wrapping_add(1); }
static mut KH_THREAD: bool = true;             // SearchThread=0: the walk on the game thread (tests' MUTATE)
static mut SCAN: [u32; 0x4000] = [0; 0x4000];

// the peek (game thread)
static mut PEEK: bool = false;
static mut P_POS: [f32; 3] = [0.0; 3];
static mut P_DIR: [f32; 2] = [0.0; 2];       // the door normal (x, z), away from 47
static mut P_SIGN: f32 = 1.0;                // which perpendicular is "right" in the engine's view matrix
static mut P_YAW: f32 = 0.0;                 // radians, + = right
static mut P_PITCH: f32 = 0.0;               // radians, + = up
static mut P_HERO: [f32; 3] = [0.0; 3];
static mut P_WE_CROUCHED: bool = false;
static mut P_EAT_UP: bool = false;
static mut P_HERO_PTR: usize = 0;            // the 47 who peeks (another one = a load / restart: end)
static mut P_HP: [i32; 2] = [0; 2];          // his health / armour at the start
static mut P_HID_HUD: bool = false;          // we hid the HUD (F4's switch) for the peek
static mut P_WALL: f32 = -1.0;               // tests: the wall ray's hit distance past the door (-1 = none)
// the movement keys (scan codes, bit 8 = extended): Hitman.cfg's WalkForward / WalkBackWard / WalkLeft / WalkRight /
// TurnLeft / TurnRight (the last <Mapping> of each, all its keys), read at each peek start (the keys page can change them)
const MOVE_MAX: usize = 24;
static mut MOVE_SC: [u16; MOVE_MAX] = [0; MOVE_MAX];
static mut MOVE_N: usize = 0;
// the prompt: a door in range now (checked every PROMPT_MS)
static mut CAN: usize = 0;
static mut CAN_AT: u32 = 0;
const PROMPT_MS: u32 = 200;

/// Tests: [0] peeking, [1..4] the camera position set (f32), [4] yaw, [5] pitch (f32 degrees), [6] peeks started,
/// [7] peeks ended, [8] last end reason (1 key, 2 movement key, 3 moved, 4 dead / menu, 5 spotted, 6 test),
/// [9] frames the camera was set, [10] doors in the list, [11] the door peeked through, [12] a door in range now,
/// [13] door normal x, [14] z (f32), [15] mouse moves taken, [16..19] the camera position the set call carried this frame
/// (after the peek's change: the peek's, else the game's own), [19] camera set calls seen, [20] kh_draw frames, [21] 1 = on,
/// [22] frames in a mission with 47, [23] prompt checks, [24] door scans, [25] movement keys read from Hitman.cfg,
/// [26] the wall ray's hit distance past the door (f32, -1 none), [27] the camera's distance past the door plane (f32),
/// [28] 1 = the HUD is hidden by the peek, [29] the door geometry's vtable (preferred base), [30] empty scans in a row,
/// [31] frames the prompt was drawn.
/// End reasons [8]: 1 key, 2 movement key, 3 moved, 4 dead / menu, 5 spotted, 6 test, 7 cutscene, 8 hurt, 9 load.
#[no_mangle]
pub static mut c47menu_keyhole: [u32; 32] = [0; 32];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_keyhole) as *mut u32).add(i) }

type FnGpi = unsafe extern "system" fn(*const u8, *const u8, i32, *const u8) -> u32;
pub(crate) unsafe fn kh_init(gpi: usize) {
    if gpi == 0 { return; }
    let f: FnGpi = core::mem::transmute(gpi);
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let int = |k: &[u8], d: i32| f(b"Keyhole\0".as_ptr(), k.as_ptr(), d, ini) as i32;
    if int(b"Enabled\0", 0) == 0 { return; }
    KH_KEY.store(int(b"Key\0", 0x4b) as usize & 0xff, SeqCst);
    KH_FOV = int(b"Fov\0", 40).clamp(15, 90) as f32;
    KH_YAW_MAX = int(b"YawMax\0", 25).clamp(0, 80) as f32;
    KH_PITCH_MAX = int(b"PitchMax\0", 15).clamp(0, 60) as f32;
    KH_PAST = int(b"Past\0", 30).clamp(5, 150) as f32;
    KH_EYE = int(b"Eye\0", 107).clamp(30, 200) as f32;
    KH_RANGE = int(b"Range\0", 110).clamp(30, 300) as f32;
    KH_SIDE = int(b"Side\0", 160).clamp(30, 400) as f32;
    KH_CROUCH = int(b"Crouch\0", 1) != 0;
    KH_SUS_ABS = int(b"SpottedAbsolute\0", 0) != 0;
    KH_SUS_END = int(b"SpottedPercent\0", 0).clamp(0, 100) as f32 / 100.0;
    KH_SABOTAGE = int(b"Sabotage\0", 0) != 0;
    KH_WALL = int(b"WallCheck\0", 1) != 0;
    KH_HURT_END = int(b"EndOnHurt\0", 0) != 0;
    KH_LOAD_END = int(b"EndOnLoad\0", 1) != 0;
    KH_CFG_KEYS = int(b"MoveKeysFromCfg\0", 1) != 0;
    KH_HIDE_HUD = int(b"HideHud\0", 1) != 0;
    KH_DIAG_ANY = int(b"Diagonals\0", 0) != 0;
    KH_FP_TWICE = int(b"FpTwice\0", 0) != 0;
    KH_PROMPT_CLEAR = int(b"PromptClear\0", 1) != 0;
    KH_LIVE = int(b"LiveDoors\0", 1) != 0;
    KH_THREAD = int(b"SearchThread\0", 1) != 0;
    KH_ON.store(1, SeqCst);
    *dbg(21) = 1;
}

/// fov.rs: the angle for Camera01 while peeking.
pub(crate) fn kh_fov() -> Option<f64> { unsafe { if PEEK && !KH_SABOTAGE { Some(KH_FOV as f64) } else { None } } }

// ---------------------------------------------------------------- doors
#[repr(C)]
struct Mbi { base: usize, alloc_base: usize, alloc_prot: u32, size: usize, state: u32, prot: u32, kind: u32 }
type FnVQ = unsafe extern "system" fn(usize, *mut Mbi, usize) -> usize;
type FnRPM = unsafe extern "system" fn(isize, usize, *mut u8, usize, *mut usize) -> i32;

/// Walk the private heap for the three door vtables; reads through ReadProcessMemory only (a page freed meanwhile is an
/// error code, not a crash), so any thread may do it. The words found are only candidates.
unsafe fn walk(vts: [u32; 3], buf: *mut u32, out: *mut usize, slow: u32) -> usize {
    let mut reads = 0usize;
    let k = module(b"kernel32.dll");
    let (vq, rpm) = (export(k, b"VirtualQuery"), export(k, b"ReadProcessMemory"));
    if vq == 0 || rpm == 0 { return 0; }
    let vq: FnVQ = core::mem::transmute(vq); let rpm: FnRPM = core::mem::transmute(rpm);
    let mut n = 0usize;
    let mut a = 0x10000usize;
    let mut m = Mbi { base: 0, alloc_base: 0, alloc_prot: 0, size: 0, state: 0, prot: 0, kind: 0 };
    while a < 0x7fff_0000 && n < MAX_DOORS {
        if vq(a, &mut m, core::mem::size_of::<Mbi>()) == 0 || m.size == 0 { break; }
        let (base, size) = (m.base, m.size);
        if m.state == 0x1000 && m.kind == 0x20000 && m.prot == 0x04 {
            let mut off = 0usize;
            while off < size && n < MAX_DOORS {
                let len = (size - off).min(0x10000);
                let mut got = 0usize;
                reads += 1;
                if slow != 0 && reads & 15 == 0 { let f = export(k, b"Sleep"); if f != 0 { let f: crate::FnSleep = core::mem::transmute(f); f(slow); } }
                if rpm(-1, base + off, buf as *mut u8, len, &mut got) != 0 {
                    for i in 0..got / 4 {
                        let v = *buf.add(i);
                        if v != vts[0] && v != vts[1] && v != vts[2] { continue; }
                        // the state word must be a door's (0..3) already here, or stray words would fill the list
                        let d = base + off + 4 * i; let (mut st, mut g1) = (0u32, 0usize);
                        if rpm(-1, d + 0x7d, &mut st as *mut u32 as *mut u8, 4, &mut g1) == 0 || st > 3 { continue; }
                        if n < MAX_DOORS { *out.add(n) = d; n += 1; }
                    }
                }
                off += len;
            }
        }
        a = base + size;
    }
    n
}
unsafe extern "system" fn walk_thread(_: *mut u8) -> u32 {
    W_N = walk(*core::ptr::addr_of!(W_VTS), core::ptr::addr_of_mut!(W_BUF) as *mut u32, core::ptr::addr_of_mut!(W_CAND) as *mut usize, W_SLOW);
    wdbg(1);
    W_STATE.store(2, SeqCst);
    0
}
unsafe fn door_vts(nv: &Nav) -> [u32; 3] { [rl(nv, DOOR_VTS[0]) as u32, rl(nv, DOOR_VTS[1]) as u32, rl(nv, DOOR_VTS[2]) as u32] }
/// Start a walk on its own thread; false = no thread to be had (the caller scans itself).
unsafe fn walk_start(nv: &Nav) -> bool {
    let k = module(b"kernel32.dll");
    let (ct, ch, sp) = (export(k, b"CreateThread"), export(k, b"CloseHandle"), export(k, b"SetThreadPriority"));
    if ct == 0 || ch == 0 { return false; }
    W_VTS = door_vts(nv); W_STALE = false; wdbg(0); W_STATE.store(1, SeqCst);
    let ct: crate::FnCreateThread = core::mem::transmute(ct);
    let t = ct(core::ptr::null_mut(), 0, walk_thread, core::ptr::null_mut(), 0, core::ptr::null_mut());
    if t.is_null() { W_STATE.store(0, SeqCst); return false; }
    if sp != 0 { let f: unsafe extern "system" fn(*mut u8, i32) -> i32 = core::mem::transmute(sp); f(t as *mut u8, -1); }
    let f: unsafe extern "system" fn(*mut u8) -> i32 = core::mem::transmute(ch); f(t as *mut u8);
    true
}
/// The whole scan now, on the game thread (a key press; or no thread).
unsafe fn doors_scan(nv: &Nav) {
    let n = walk(door_vts(nv), core::ptr::addr_of_mut!(SCAN) as *mut u32, core::ptr::addr_of_mut!(DOORS) as *mut usize, 0);
    wdbg(4);
    doors_check(nv, n);
}
/// Game thread: DOORS[..n] are candidates; keep the real, live doors.
unsafe fn doors_check(nv: &Nav, n: usize) {
    let doors = &mut *core::ptr::addr_of_mut!(DOORS);
    NDOORS = 0;
    for i in 0..n {
        let d = doors[i];
        if !is_door(nv, d) || u32at(d + 0x7d) > 3 { continue; }
        let geo = u32at(d + 0x91);
        if !ok(geo, 0x48) || !ok(u32at(geo), 0x194) { continue; }
        doors[NDOORS] = d; NDOORS += 1;
    }
    // The heap also holds the doors of a level that was freed (a load, a restart): vtable and all still there, but their
    // geometry's parents are gone, and geom_world's call through them crashed the game right after a load (HitmanDlc
    // +0xa575a / +0xa1fb8, test_saves_c1_4 12-24). Keep only doors whose geometry is one of the engine's live objects.
    if KH_LIVE {
        let mut live = [false; MAX_DOORS]; let n = NDOORS;
        let geos = &mut *core::ptr::addr_of_mut!(DOOR_GEO);
        for i in 0..n { geos[i] = u32at(doors[i] + 0x91); }
        if n != 0 { for_objects(nv, &mut |o| { for i in 0..n { if geos[i] == o { live[i] = true; } } }); }
        NDOORS = 0;
        for i in 0..n { if live[i] { doors[NDOORS] = doors[i]; geos[NDOORS] = geos[i]; NDOORS += 1; } }
    }
    *dbg(10) = NDOORS as u32;
    *dbg(24) = (*dbg(24)).wrapping_add(1);
    EMPTY_SCANS = if NDOORS == 0 { EMPTY_SCANS.saturating_add(1) } else { 0 };
    *dbg(30) = EMPTY_SCANS;
}
unsafe fn is_door(nv: &Nav, d: usize) -> bool {
    if !ok(d, 0x95) { return false; }
    let v = u32at(d);
    DOOR_VTS.iter().any(|&x| rl(nv, x) == v)
}

unsafe fn geom_world(nv: &Nav, o: usize, m: &mut [f32; 16], p: &mut [f32; 4]) -> bool {
    if !ok(o, 0x48) || !ok(u32at(o), 0x194) { return false; }
    let get = u32at(u32at(o) + 0x190);
    // The engine's plain geometry getter, which a door's geometry has, and nothing else. After a load a freed door's geometry
    // address can hold another LIVE object (so the scan's live check passes): a QRigidBody component (vtable 0x0febc95c), whose
    // short table ends before +0x190 - the word there is the next class's SetMatrix, crash HitmanDlc +0xa28d8 (044 run, C5_1 F9).
    if KH_LIVE && get != rl(nv, GEO_GET) { return false; }
    let f: unsafe extern "thiscall" fn(usize, *mut f32, *mut f32) = core::mem::transmute(get);
    f(o, m.as_mut_ptr(), p.as_mut_ptr());
    p.iter().take(3).all(|v| v.is_finite() && v.abs() < 1.0e6) && m.iter().take(9).all(|v| v.is_finite())
}

/// The closed door 47 stands in front of: (door, normal x, normal z, distance of its plane ahead of 47).
unsafe fn door_ahead(nv: &Nav, h: usize) -> Option<(usize, f32, f32, f32)> {
    // a new 47 (level / restart) searches again; so does an empty list: 1 s apart at first (47 can exist before the level's
    // doors do), then EMPTY_WAIT_MS, then no more. A key press scans at once.
    let now = match TICKS { Some(t) => t(), None => 0 };
    let seq = crate::airport::am_level_seq();
    let new = h != DOORS_HERO || seq != DOORS_SEQ;
    if new { DOORS_SEQ = seq; EMPTY_SCANS = 0; NDOORS = 0; *dbg(10) = 0; DOORS_HERO = h; W_STALE = true; }
    if W_STATE.load(SeqCst) == 2 {
        if !W_STALE && NDOORS == 0 {
            let n = W_N; let (from, to) = (core::ptr::addr_of!(W_CAND) as *const usize, core::ptr::addr_of_mut!(DOORS) as *mut usize);
            for i in 0..n { *to.add(i) = *from.add(i); }
            doors_check(nv, n); SCAN_AT = now; wdbg(3);
        } else { wdbg(2); }
        W_STATE.store(0, SeqCst);
    }
    if NDOORS == 0 {
        let e = EMPTY_SCANS;
        let due = new || if e < EMPTY_MAX { now.wrapping_sub(SCAN_AT) > 1000 }
            else { EMPTY_WAIT_MS.get((e - EMPTY_MAX) as usize).map_or(false, |&w| now.wrapping_sub(SCAN_AT) > w) };
        if KEY_SCAN && (e < EMPTY_MAX || KEY_AT == 0 || now.wrapping_sub(KEY_AT) > KEY_WAIT_MS) {
            KEY_AT = now.max(1); W_STALE = true; doors_scan(nv); SCAN_AT = now;
        } else if due || (W_STALE && !KEY_SCAN && e < EMPTY_MAX) {
            if W_STATE.load(SeqCst) == 0 { SCAN_AT = now; if !KH_THREAD || !walk_start(nv) { doors_scan(nv); } }
        }
    }
    let (hx, hy, hz) = (f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0));
    // his facing: matrix row 0 points BACKWARDS (coin.rs, stungun.rs). Read as it stands until 12-24: the peek worked only
    // with his back to the door (test_keyhole's angles had the same mistake)
    let (fx, fz) = (-f32at(h + 0x8c4), -f32at(h + 0x8cc));
    let fl = sqrt_f(fx * fx + fz * fz); if fl < 0.1 { return None; }
    let (fx, fz) = (fx / fl, fz / fl);
    let mut best: Option<(usize, f32, f32, f32)> = None;
    for i in 0..NDOORS {
        let d = DOORS[i];
        if !is_door(nv, d) || u32at(d + 0x7d) != 3 { continue; }    // (freed / reused memory: not a door any more)
        let geo = u32at(d + 0x91);
        if KH_LIVE && geo != DOOR_GEO[i] { continue; }
        let (mut m, mut p) = ([0f32; 16], [0f32; 4]);
        if !geom_world(nv, geo, &mut m, &mut p) { continue; }
        if (p[1] - hy).abs() > 400.0 { continue; }          // (the pivot sits near the door top: C1_4 266 cm over the floor)
        let (vx, vz) = (p[0] - hx, p[2] - hz);
        if vx * vx + vz * vz > (KH_RANGE + KH_SIDE) * (KH_RANGE + KH_SIDE) { continue; }
        // the door's normal: one of its horizontal axes (rows 0 and 2 of the 3x3, both signs), whichever is closest to his
        // facing, and he must face it within ~23 deg. The 45 deg diagonals between them only when the rows themselves lie
        // near 45 deg in world space: C1_4's meeting-room DDoor12_03 sits in a wall along z with rows (-0.71, 0, 0.71) /
        // (0.71, 0, 0.71) (test_keyhole). Always allowing them (the first prototype) made an ordinary axis-aligned door,
        // approached 30-45 deg off its normal, pick a diagonal: the camera skewed or in the wall (review 12-23).
        let (x0, z0) = (m[0], m[2]);
        let l0 = sqrt_f(x0 * x0 + z0 * z0);
        let (x0, z0) = if l0 > 0.3 { (x0 / l0, z0 / l0) } else {
            let (x2, z2) = (m[6], m[8]); let l2 = sqrt_f(x2 * x2 + z2 * z2);
            if l2 < 0.3 { continue; } (z2 / l2, -x2 / l2)
        };
        let diag = KH_DIAG_ANY || (x0.abs() - z0.abs()).abs() < 0.15;          // rows at 45 +- ~6 deg to the world axes
        let (mut nx, mut nz, mut dot) = (0.0f32, 0.0f32, -2.0f32);
        for k in 0..8 {
            if k % 2 == 1 && !diag { continue; }
            let (s8, c8) = sin_cos_any(k as f32 * 0.785_398);
            let (cx, cz) = (x0 * c8 - z0 * s8, x0 * s8 + z0 * c8);
            let d8 = cx * fx + cz * fz;
            if d8 > dot { nx = cx; nz = cz; dot = d8; }
        }
        if dot < 0.92 { continue; }                                               // facing it within ~23 deg
        let ahead = vx * nx + vz * nz;                                             // his distance to the door plane
        let side = (vx - ahead * nx) * (vx - ahead * nx) + (vz - ahead * nz) * (vz - ahead * nz);
        if ahead < -10.0 || ahead > KH_RANGE || side > KH_SIDE * KH_SIDE { continue; }
        if best.map_or(true, |b| ahead < b.3) { best = Some((d, nx, nz, ahead)); }
    }
    best
}

// ---------------------------------------------------------------- start / end
unsafe fn in_mission(nv: &Nav) -> bool {
    pointer(nv).is_none() && !laptop_up() && CONSOLE.load(SeqCst) == 0
}

unsafe fn kh_start() -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    if !in_mission(nv) { return false; }
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3040) || !prompt_ok(nv, h) { return false; }   // no peek in a cutscene / load / death (it would
    KEY_SCAN = true;                                                    // show for one frame before kh_check ends it)
    let found = door_ahead(nv, h);
    KEY_SCAN = false;
    let (d, nx, nz, ahead) = match found { Some(x) => x, None => return false };
    let (hx, hy, hz) = (f32at(h + 0x8e8), f32at(h + 0x8ec), f32at(h + 0x8f0));
    let a = ahead.max(0.0);
    let past = wall_past(nv, [hx + nx * a, hy + KH_EYE, hz + nz * a], nx, nz);
    let go = a + past;
    P_POS = [hx + nx * go, hy + KH_EYE, hz + nz * go];
    P_DIR = [nx, nz]; P_YAW = 0.0; P_PITCH = 0.0; P_HERO = [hx, hy, hz];
    P_HERO_PTR = h;
    P_HP = [((h + 0x3024) as *const i32).read_unaligned(), ((h + 0x3028) as *const i32).read_unaligned()];
    sus_start(); WHY_AT = 0;
    read_move_keys();
    P_WE_CROUCHED = false;
    if KH_CROUCH && CROUCH_ON.load(SeqCst) == 0 { P_WE_CROUCHED = crouch_set(true); }
    P_HID_HUD = false;
    if KH_HIDE_HUD && HUD_OFF.load(SeqCst) == 0 {                  // F4's switch (hud_hide.rs): the HUD and the centre dot go
        let k = HUD_KEY.load(SeqCst);
        if k == 0 || !hud_key(k) { HUD_OFF.store(1, SeqCst); }    // (hud_key: flips it and looks at once)
        P_HID_HUD = true;
    }
    *dbg(28) = P_HID_HUD as u32;
    *dbg(26) = P_WALL.to_bits(); *dbg(27) = past.to_bits();
    let geo = u32at(d + 0x91);
    if ok(geo, 4) { *dbg(29) = (u32at(geo) as usize).wrapping_sub(nv.dlc).wrapping_add(PREF_BASE) as u32; }
    PEEK = true;
    *dbg(0) = 1; *dbg(6) = (*dbg(6)).wrapping_add(1); *dbg(11) = d as u32;
    *dbg(13) = nx.to_bits(); *dbg(14) = nz.to_bits();
    for i in 0..3 { *dbg(1 + i) = P_POS[i].to_bits(); }
    *dbg(4) = 0f32.to_bits(); *dbg(5) = 0f32.to_bits();
    true
}

pub(crate) unsafe fn kh_end(why: u32) {
    if !PEEK { return; }
    PEEK = false;
    if why == 5 || why == 8 { WHY = why; WHY_AT = match TICKS { Some(t) => t().max(1), None => 0 }; }
    if P_WE_CROUCHED { crouch_set(false); P_WE_CROUCHED = false; }
    hud_back();
    *dbg(0) = 0; *dbg(7) = (*dbg(7)).wrapping_add(1); *dbg(8) = why;
}
/// A load / restart / another 47 (review 12-23: F5 then F9 resumed the peek, and our crouch flag outlived the load):
/// end without touching 47 - his crouch slots belong to the old one, crouch.rs sees a new 47 as stale itself.
unsafe fn kh_end_quiet() {
    if !PEEK { return; }
    PEEK = false; P_WE_CROUCHED = false;
    hud_back();
    *dbg(0) = 0; *dbg(7) = (*dbg(7)).wrapping_add(1); *dbg(8) = 9;
}
unsafe fn hud_back() {
    if P_HID_HUD && HUD_OFF.load(SeqCst) == 1 {
        let k = HUD_KEY.load(SeqCst);
        if k == 0 || !hud_key(k) { HUD_OFF.store(0, SeqCst); }
    }
    P_HID_HUD = false; *dbg(28) = 0;
}
/// Every camera frame and overlay frame while peeking: the reasons to stop that need no window message.
/// true = the peek ended.
unsafe fn kh_check(nv: &Nav) -> bool {
    if !PEEK { return true; }
    let busy = CK_PHASE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0;
    let h = hero(nv);
    if KH_LOAD_END && (busy || (h != 0 && h != P_HERO_PTR)) { kh_end_quiet(); return true; }
    if cs_playing() { kh_end(7); return true; }
    if h == 0 || !ok(h, 0x3040) || ((h + 0x3024) as *const i32).read_unaligned() <= 0 { kh_end(4); return true; }
    if KH_HURT_END {
        let (hp, ar) = (((h + 0x3024) as *const i32).read_unaligned(), ((h + 0x3028) as *const i32).read_unaligned());
        if hp < P_HP[0] || ar < P_HP[1] { kh_end(8); return true; }
    }
    false
}

// ---------------------------------------------------------------- the wall behind the door
static mut RAY: [u8; 0x100] = [0; 0x100];
/// The game's camera ray (scene vfunc 0x3c0(ray, mask, -1), as first_person.rs fp_clamp_ray) from p0 along delta d:
/// the hit distance (cm) or None.
unsafe fn ray(p0: [f32; 3], d: [f32; 3]) -> Option<f32> {
    if FP_SCENE_IAT == 0 { return None; }
    let si = *((*(FP_SCENE_IAT as *const usize)) as *const usize);
    if si < 0x10000 { return None; }
    let x = *((si + 0x59) as *const usize);
    if x < 0x10000 { return None; }
    let scene = *((x + 0x10a) as *const usize);
    if scene < 0x10000 { return None; }
    let r = core::ptr::addr_of_mut!(RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(p0[i]);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(d[i]);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 =
        core::mem::transmute(*((*(scene as *const usize) + 0x3c0) as *const usize));
    if cast(scene, r, FP_MASK, -1) & 0xff == 0 { return None; }
    let h = [(r.add(0x2c) as *const f32).read_unaligned(), (r.add(0x30) as *const f32).read_unaligned(),
             (r.add(0x34) as *const f32).read_unaligned()];
    let (a, b, c) = (h[0] - p0[0], h[1] - p0[1], h[2] - p0[2]);
    Some(sqrt_f(a * a + b * b + c * c))
}
const WALL_MARGIN: f32 = 15.0;               // cm kept in front of a wall (first person's FP_MARGIN)
const DOOR_THICK: f32 = 25.0;                // hits nearer the door plane than this are the door's own panel / frame
                                             // (C1_4 DDoor12_03: the ray from 3 cm hit at 12 cm, test run 12-23)
/// How far past the door plane (point `at` on it, eye height) the camera may go along the normal: Past, or less when a
/// wall / closet is closer (a ray from just past the door; a start inside the door's own panel - a hit within 1 cm -
/// tries again a little further on).
unsafe fn wall_past(_nv: &Nav, at: [f32; 3], nx: f32, nz: f32) -> f32 {
    P_WALL = -1.0;
    if !KH_WALL { return KH_PAST; }
    let mut off = 3.0f32;
    while off < DOOR_THICK + 1.0 {
        if off >= KH_PAST { break; }
        let p0 = [at[0] + nx * off, at[1], at[2] + nz * off];
        let reach = KH_PAST - off + WALL_MARGIN;
        let o = off; off += 5.0;
        match ray(p0, [nx * reach, 0.0, nz * reach]) {
            Some(hd) if hd < 1.0 || o + hd < DOOR_THICK => continue,
            Some(hd) => { P_WALL = o + hd; return (o + hd - WALL_MARGIN).clamp(o, KH_PAST); }
            None => return KH_PAST,
        }
    }
    KH_PAST
}

// ---------------------------------------------------------------- the movement keys (Hitman.cfg)
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnReadFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;
type FnGetModuleFileNameA = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
static mut CFG: [u8; 16384] = [0; 16384];
/// <game>\Hitman.cfg's movement actions (the folder of hitman.exe, else two folders above the plugin ini) (as lean.rs lean_read_cfg: the last <Mapping> of an action is the one the game
/// uses), every key in it. W A S D + arrows when the file can't be read or MoveKeysFromCfg=0.
unsafe fn read_move_keys() {
    MOVE_N = 0;
    let dflt: [u16; 8] = [0x11, 0x1e, 0x1f, 0x20, 0x148, 0x14b, 0x14d, 0x150];
    let fallback = || { for (i, &c) in dflt.iter().enumerate() { MOVE_SC[i] = c; } MOVE_N = dflt.len(); };
    if !KH_CFG_KEYS { fallback(); return; }
    let k = module(b"kernel32.dll");
    let (cf, rf, ch) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"CloseHandle"));
    if cf == 0 || rf == 0 || ch == 0 { fallback(); return; }
    let cf: FnCreateFileA = core::mem::transmute(cf); let rf: FnReadFile = core::mem::transmute(rf);
    let ch: FnCloseHandle = core::mem::transmute(ch);
    let mut hf = -1isize;
    for src in 0..2 {
        let mut path = [0u8; 300];
        let mut n = 0usize;
        if src == 0 {                                            // GetModuleFileNameA(NULL): the game's own exe
            let gm = export(k, b"GetModuleFileNameA");
            if gm == 0 { continue; }
            let gm: FnGetModuleFileNameA = core::mem::transmute(gm);
            n = (gm(0, path.as_mut_ptr(), 260) as usize).min(260);
        } else {
            let ini = core::ptr::addr_of!(INI) as *const u8;
            while n < 260 && *ini.add(n) != 0 { path[n] = *ini.add(n); n += 1; }
        }
        let want = if src == 0 { 1 } else { 2 };                 // path components to cut
        let mut cut = 0; let mut seen = 0;
        let mut i = n; while i > 0 { i -= 1; if path[i] == b'\\' || path[i] == b'/' { seen += 1; if seen == want { cut = i + 1; break; } } }
        if cut == 0 { continue; }
        for (j, c) in b"Hitman.cfg\0".iter().enumerate() { path[cut + j] = *c; }
        hf = cf(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);
        if hf != -1 { break; }
    }
    if hf == -1 { fallback(); return; }
    let buf = &mut *core::ptr::addr_of_mut!(CFG);
    let mut got = 0u32;
    let okr = rf(hf, buf.as_mut_ptr(), (buf.len() - 1) as u32, &mut got, 0); ch(hf);
    if okr == 0 { fallback(); return; }
    let text = &buf[..got as usize];
    let find = |hay: &[u8], needle: &[u8], from: usize| -> Option<usize> {
        if needle.len() > hay.len() || from > hay.len() - needle.len() { return None; }
        (from..=hay.len() - needle.len()).find(|&i| &hay[i..i + needle.len()] == needle)
    };
    let names: [&[u8]; 6] = [b"WalkForward", b"WalkBackWard", b"WalkLeft", b"WalkRight", b"TurnLeft", b"TurnRight"];
    // per action: the key range of its last mapping
    let mut last: [(usize, usize); 6] = [(0, 0); 6];
    let mut p = 0;
    while let Some(m) = find(text, b"<Mapping Action=\"", p) {
        let a0 = m + 17; let a1 = match find(text, b"\"", a0) { Some(x) => x, None => break };
        let end = find(text, b"</Mapping>", a1).unwrap_or(text.len());
        if let Some(idx) = names.iter().position(|nm| nm.eq_ignore_ascii_case(&text[a0..a1])) { last[idx] = (a1, end); }
        p = end;
    }
    for &(a, end) in last.iter() {
        if end == 0 { continue; }
        let mut q = a;
        while let Some(s0) = find(text, b"SCode=\"", q) {
            if s0 > end { break; }
            let mut v = 0u32; let mut i = s0 + 7;
            while i < text.len() && text[i].is_ascii_digit() { v = v * 10 + (text[i] - b'0') as u32; i += 1; }
            if v > 0 && v < 0x200 && MOVE_N < MOVE_MAX { MOVE_SC[MOVE_N] = v as u16; MOVE_N += 1; }
            q = i;
        }
    }
    *dbg(25) = MOVE_N as u32;
    if MOVE_N == 0 { fallback(); }
}
/// A key-down message is one of the movement keys (its scan code, bit 8 = extended).
unsafe fn is_move_key(lp: isize) -> bool {
    let sc = ((lp >> 16) & 0xff) as u16 | (((lp >> 24) & 1) as u16) << 8;
    (0..MOVE_N).any(|i| MOVE_SC[i] == sc)
}

/// Tests: 1 = start a peek now (as the key), 2 = end it, 1000 + cm = set Past; returns c47menu_keyhole[0] afterwards.
/// Game thread (headless game_thread_call).
#[no_mangle]
pub extern "system" fn c47menu_keyhole_do(op: u32) -> u32 {
    unsafe {
        if op == 1 && !PEEK { kh_start(); } else if op == 2 { kh_end(6); } else if op == 3 { DOORS_HERO = 0; NDOORS = 0; *dbg(10) = 0; }   // 3 = search again
        else if op >= 5_000_000 { W_SLOW = op - 5_000_000; }                      // tests: a slow walk
        else if op >= 3_000_000 { T_SUS[1] = (op - 3_000_000).min(1000) as f32 / 1000.0; }
        else if op >= 2_000_000 { T_SUS[0] = (op - 2_000_000).min(1001) as f32 / 1000.0; }  // tests: the suspicion spotted() sees (1001 = the real one)
        else if op >= 1000 { KH_PAST = (op - 1000).clamp(5, 5000) as f32; }       // 1000 + cm: Past (the wall-ray test)
        *dbg(0)
    }
}

// ---------------------------------------------------------------- window hook

/// Window hook (game thread). Some(r) = handled.
pub(crate) unsafe fn kh_msg(h: usize, msg: u32, wp: usize, lp: isize) -> Option<isize> {
    if KH_ON.load(SeqCst) == 0 { return None; }
    let key = KH_KEY.load(SeqCst);
    if msg == 0x0008 || (msg == 0x001C && wp == 0) { kh_end(4); return None; }       // focus lost
    if key != 0 && wp == key && CONSOLE.load(SeqCst) == 0 {
        if msg == 0x0100 && lp & (1 << 30) == 0 {
            if PEEK { kh_end(1); P_EAT_UP = true; return Some(0); }
            if kh_start() { P_EAT_UP = true; return Some(0); }
            return None;                                                           // no door: the key goes on
        }
        if msg == 0x0100 && P_EAT_UP { return Some(0); }                           // its repeats
        if msg == 0x0101 && P_EAT_UP { P_EAT_UP = false; return Some(0); }
    }
    if !PEEK { return None; }
    if msg == 0x0100 && is_move_key(lp) { kh_end(2); return None; }                 // the key moves him as usual
    if msg == 0x0100 && wp != 0 && wp == SV_KEY.load(SeqCst) { kh_end(4); return None; }   // the save screen (saves.rs) opens
    if msg == 0x0200 {
        let nv = match &NAV { Some(n) => n, None => return None };
        let si = u32at(nv.sysi_var);
        if !ok(si, 0x37e8) { return None; }
        let (px, py) = ((si + 0xa95) as *mut f32, (si + 0xa99) as *mut f32);
        let (bx, by) = (px.read_unaligned(), py.read_unaligned());
        let r = (CALL_PROC.unwrap())(OLD_PROC.load(SeqCst), h, msg, wp, lp);
        let (dx, dy) = (px.read_unaligned() - bx, py.read_unaligned() - by);
        px.write_unaligned(bx); py.write_unaligned(by);
        if dx == dx && dy == dy && dx.abs() < 5000.0 && dy.abs() < 5000.0 {
            let (ym, pm) = (KH_YAW_MAX * DEG, KH_PITCH_MAX * DEG);
            P_YAW = (P_YAW + dx * KH_K * DEG).clamp(-ym, ym);
            P_PITCH = (P_PITCH - dy * KH_K * DEG).clamp(-pm, pm);
            *dbg(4) = (P_YAW / DEG).to_bits(); *dbg(5) = (P_PITCH / DEG).to_bits();
            *dbg(15) = (*dbg(15)).wrapping_add(1);
        }
        return Some(r);
    }
    None
}
const DEG: f32 = 0.017_453_292;

// ---------------------------------------------------------------- the camera
/// The camera set call (first_person.rs fp_record / fp_clamp), every view: the peek's view.
pub(crate) unsafe fn kh_view(ebp: usize) {
    let m = (ebp - 0x104) as *mut f32; let pos = (ebp - 0x68) as *mut f32;
    kh_seen(pos);
    if !PEEK || KH_SABOTAGE { return; }
    if let Some(nv) = &NAV { if kh_check(nv) { return; } }
    if cs_playing() { return; }
    // which perpendicular of the forward row the engine's right row (row 2) is, from its own matrix
    let s = *m * *m.add(8) - *m.add(2) * *m.add(6);
    if s.abs() > 0.05 { P_SIGN = if s > 0.0 { 1.0 } else { -1.0 }; }
    let right = |dx: f32, dz: f32| (-P_SIGN * dz, P_SIGN * dx);
    let (dx, dz) = (P_DIR[0], P_DIR[1]);
    let (sy, cy) = sin_cos(P_YAW);
    let (rx, rz) = right(dx, dz);
    let (fx, fz) = (dx * cy + rx * sy, dz * cy + rz * sy);                        // turned by the yaw
    let (rx, rz) = right(fx, fz);
    let (sp, cp) = sin_cos(P_PITCH);
    let rows = [fx * cp, sp, fz * cp, -fx * sp, cp, -fz * sp, rx, 0.0, rz];
    for i in 0..9 { *m.add(i) = rows[i]; }
    for i in 0..3 { *pos.add(i) = P_POS[i]; }
    *dbg(9) = (*dbg(9)).wrapping_add(1);
    kh_seen(pos);
}
unsafe fn kh_seen(pos: *const f32) {
    for i in 0..3 { *dbg(16 + i) = (*pos.add(i)).to_bits(); }
    *dbg(19) = (*dbg(19)).wrapping_add(1);
}

// ---------------------------------------------------------------- every frame: end rules, prompt, mask
static mut KH_GL: [usize; 5] = [0; 5];                   // glBegin glEnd glVertex2f glEnable glBlendFunc

unsafe fn spotted() -> bool {
    if KH_SUS_END <= 0.0 || (SUS_ON.load(SeqCst) == 0 && T_SUS[0] > 1.0) { return false; }
    // Playtest 043 (F12 001 / 002, C1_4): guards were already alerted, so their suspicion stood above the old fixed 5 % and
    // every peek ended on its first frame (a flash). Only what happens during the peek counts, for EACH guard by himself (one
    // who was alarmed before must not hide a new one: review 12-25): a rise by KH_SUS_END, or (from below 80 %) to full.
    // Already hunted at the start: being hit still ends it.
    if KH_SUS_ABS { let mut top = 0.0f32; sus_each(|_, s| if s > top { top = s; }); return top > KH_SUS_END; }
    let old = P_SUS; let mut new = [(0usize, 0.0f32); P_N]; let mut n = 0; let mut hit = false;
    sus_each(|id, s| {
        let from = old.iter().find(|o| o.0 == id).map_or(0.0, |o| o.1).min(s);      // follows him down; new to the list = from 0
        if s >= from + KH_SUS_END || (from < 0.8 && s >= 0.999) { hit = true; }
        if n < P_N { new[n] = (id, from); n += 1; }
    });
    P_SUS = new;
    hit
}
/// The start of a peek: every watcher's suspicion now is what his rise is counted from.
unsafe fn sus_start() {
    let mut new = [(0usize, 0.0f32); P_N]; let mut n = 0;
    sus_each(|id, s| if n < P_N { new[n] = (id, s); n += 1; });
    P_SUS = new;
}
// tests: two made-up guards instead of the real ones, c47menu_keyhole_do(2000000 + permille) and (3000000 + permille); [0] > 1 = off
static mut T_SUS: [f32; 2] = [1.001, 0.0];
unsafe fn sus_each(mut f: impl FnMut(usize, f32)) {
    if T_SUS[0] <= 1.0 { f(1, T_SUS[0]); f(2, T_SUS[1]); return; }
    let w = &*core::ptr::addr_of!(WATCH);
    for x in w.iter() { if x.tlo != 0 { f(x.tlo, x.s); } }
}

/// The prompt may show: 47 in the mission, no cutscene, no load or restart, alive.
pub(crate) unsafe fn prompt_ok(nv: &Nav, h: usize) -> bool {
    if h == 0 || !in_mission(nv) || cs_playing() { return false; }
    if CK_PHASE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 { return false; }
    ok(h, 0x3040) && ((h + 0x3024) as *const i32).read_unaligned() > 0
}
/// overlay.rs, every frame (game thread, SwapBuffers).
pub(crate) unsafe fn kh_draw(g: &Gl, hdc: usize) {
    if KH_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let now = match TICKS { Some(t) => t(), None => 0 };
    let h = hero(nv);
    *dbg(20) = (*dbg(20)).wrapping_add(1);
    if h != 0 && in_mission(nv) { *dbg(22) = (*dbg(22)).wrapping_add(1); }
    if PEEK && !kh_check(nv) {
        if !in_mission(nv) { kh_end(4); }
        else {
            let (dx, dz) = (f32at(h + 0x8e8) - P_HERO[0], f32at(h + 0x8f0) - P_HERO[2]);
            if dx * dx + dz * dz > 20.0 * 20.0 { kh_end(3); }
            else if spotted() { kh_end(5); }
        }
    } else if KH_PROMPT_CLEAR && !prompt_ok(nv, h) {
        CAN = 0; *dbg(12) = 0;                                   // a menu, the laptop, the console, a cutscene, a load
        // a load / restart frees the level's doors, and the new 47 can get the old one's address: door_ahead then kept the
        // old list and called a freed door's geometry (crash HitmanDlc +0xa575a, test_saves_c1_4 12-24). Scan again after it.
        if KH_LIVE && (h == 0 || CK_PHASE.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0) { DOORS_HERO = 0; NDOORS = 0; *dbg(10) = 0; }
    } else if h != 0 && in_mission(nv) && now.wrapping_sub(CAN_AT) >= PROMPT_MS {
        CAN_AT = now;
        *dbg(23) = (*dbg(23)).wrapping_add(1);
        CAN = door_ahead(nv, h).map_or(0, |x| x.0);
        *dbg(12) = CAN as u32;
    }
    if !PEEK && CAN != 0 && KH_KEY.load(SeqCst) != 0 { *dbg(31) = (*dbg(31)).wrapping_add(1); prompt(g, hdc); }
    if !PEEK && WHY_AT != 0 {                                    // say why it ended: without it the end looks like a fault
        if now.wrapping_sub(WHY_AT) > WHY_MS || !prompt_ok(nv, h) { WHY_AT = 0; }
        else { why_line(g, hdc); }
    }
    if !PEEK || KH_SABOTAGE { return; }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    mask(g, r[2] as f32, r[3] as f32);
}

/// "Peek through keyhole (K)" while a door is in range: centred, a little under the middle.
static mut PROMPT: [u8; 40] = [0; 40];
static mut PROMPT_VK: usize = 0;
unsafe fn prompt(g: &Gl, hdc: usize) {
    let vk = KH_KEY.load(SeqCst);
    let t = &mut *core::ptr::addr_of_mut!(PROMPT);
    if PROMPT_VK != vk {
        let base = b"Peek through keyhole (";
        let mut nm = [0u8; 12]; vk_name(vk, &mut nm);
        let mut n = 0;
        for &c in base.iter() { t[n] = c; n += 1; }
        for &c in nm.iter() { if c == 0 || n >= 37 { break; } t[n] = c; n += 1; }
        t[n] = b')'; t[n + 1] = 0;
        PROMPT_VK = vk;
    }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[3] < 48 { return; }
    ov_draw_pos(g, hdc, &t[..], None, Some(r[3] as f32 * 0.68), (1.0, 1.0, 1.0), 0.8);
}

/// A line under the prompt for WHY_MS after a guard or a hit ended the peek.
unsafe fn why_line(g: &Gl, hdc: usize) {
    let t: &[u8] = if WHY == 8 { b"You were hit\0" } else { b"A guard is watching you\0" };
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[3] < 48 { return; }
    ov_draw_pos(g, hdc, t, None, Some(r[3] as f32 * 0.74), (1.0, 0.75, 0.4), 0.8);
}

/// The keyhole: a circle of radius R over a slot that widens downwards, centred a little above the middle; black
/// outside with a soft inner edge. Star-shaped about the circle's centre, so it is drawn as rings round that centre.
unsafe fn mask(g: &Gl, fw: f32, fh: f32) {
    if KH_GL[0] == 0 {
        let gl = module(b"opengl32.dll");
        let names: [&[u8]; 5] = [b"glBegin", b"glEnd", b"glVertex2f", b"glEnable", b"glBlendFunc"];
        for i in 0..5 { KH_GL[i] = export(gl, names[i]); }
        if KH_GL.iter().any(|&f| f == 0) { KH_GL[0] = 0; return; }
    }
    let begin: unsafe extern "system" fn(u32) = core::mem::transmute(KH_GL[0]);
    let end: unsafe extern "system" fn() = core::mem::transmute(KH_GL[1]);
    let v: unsafe extern "system" fn(f32, f32) = core::mem::transmute(KH_GL[2]);
    let enable: unsafe extern "system" fn(u32) = core::mem::transmute(KH_GL[3]);
    let blend: unsafe extern "system" fn(u32, u32) = core::mem::transmute(KH_GL[4]);
    (g.push_attrib)(0x000f_ffff);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, fw as f64, 0.0, fh as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0b44, 0x0b90, 0x0c11, 0x0de0, 0x0bc0] { (g.disable)(cap); }   // + GL_ALPHA_TEST
    enable(0x0be2); blend(0x0302, 0x0303);
    let u = fh * 0.30;                                       // the circle's radius
    let (cx, cy) = (fw * 0.5, fh * 0.5 + u * 0.55);           // its centre (GL y up)
    let (top_w, bot_w, len) = (u * 0.55, u * 1.10, u * 2.05); // the slot: half widths at the centre / bottom, length
    let soft = u * 0.18;
    let far = fw + fh;                                       // past every screen corner
    const N: usize = 96;
    // the edge distance along the ray at angle a (0 = right, counter-clockwise; screen y up)
    let edge = |a: f32| -> f32 {
        let (s, c) = sin_cos_any(a);
        let down = -s;                                       // + = towards the bottom of the screen
        let mut r = u;
        if down > 0.0 {
            let ax = c.abs();
            let b = (bot_w - top_w) / len * 0.5;             // the slot's half width grows b per unit down
            let tb = len / down;                             // through the bottom edge
            let den = ax - b * down;
            let ts = if den > 1.0e-4 { top_w * 0.5 / den } else { f32::MAX };
            let t = if ts < tb { ts } else { tb };
            if t > r { r = t; }
        }
        r
    };
    begin(8);                                                // GL_QUAD_STRIP: the soft edge (clear -> black)
    for i in 0..=N {
        let a = i as f32 * (6.283_185 / N as f32);
        let (s, c) = sin_cos_any(a);
        let e = edge(a);
        (g.color)(0.0, 0.0, 0.0, 0.0); v(cx + c * e, cy + s * e);
        (g.color)(0.0, 0.0, 0.0, 1.0); v(cx + c * (e + soft), cy + s * (e + soft));
    }
    end();
    begin(8);                                                // the black outside
    for i in 0..=N {
        let a = i as f32 * (6.283_185 / N as f32);
        let (s, c) = sin_cos_any(a);
        let e = edge(a) + soft;
        (g.color)(0.0, 0.0, 0.0, 1.0); v(cx + c * e, cy + s * e); v(cx + c * far, cy + s * far);
    }
    end();
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
}

/// sin / cos of any angle (the x87's fsincos).
fn sin_cos_any(a: f32) -> (f32, f32) {
    let (mut s, mut c) = (0.0f32, 0.0f32);
    unsafe {
        core::arch::asm!("fld dword ptr [{a}]", "fsincos", "fstp dword ptr [{c}]", "fstp dword ptr [{s}]",
            a = in(reg) &a, s = in(reg) &mut s, c = in(reg) &mut c, out("st(0)") _, out("st(1)") _, options(nostack));
    }
    (s, c)
}
