//! c47menu: lean / peek round corners, stage 1 (feature `lean`, [Menu] Lean=1; OFF by default). tasks/notes/re-lean.md.
//! The game already has a lean: the hero's input handler (HitmanDlc 0xfdf0c60) reads the Hitman.cfg actions
//! LeanOutLeft / LeanOutRight (stock keys Q / E; the mod's set-up Z / C and numpad 7 / 9) while 47's controls are
//! free (hero +0x8a1), sets bit 0x800000 / 0x1000000 of his state word hero +0x3034 (0x2000000 with
//! LeanOutLeftShoot / RightShoot), plays LeanOut_L_ / LeanOut_R_ (animation slots hero +0x2339 / +0x23dd) and the
//! follow camera (MouseConCam update 0xfce6f20, also 0xfcea780) slides sideways by its +0x5d offset towards
//! -/+100 cm (60 with +0x92). Our first-person eye is re-anchored on 47 (first_person.rs fp_anchor), which drops that
//! slide, so in first person nothing showed. This stage:
//!  - first person: while the hero's lean bit is set, the eye moves LeanSide cm along the view's right row, LeanDrop
//!    cm down, and the view rolls LeanRoll degrees (eased over LeanMs); first_person.rs's wall ray then runs from
//!    over 47 to the leaned eye, so the eye never ends up in or behind a wall;
//!  - actions Lean_Left / Lean_Right for other inputs (the controller's D-pad left / right, controller branch): they
//!    hold the player's own LeanOutLeft / LeanOutRight key (first key in Hitman.cfg), so the game's own lean runs.
//! Third person keeps the game's own camera slide and animation.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static LEAN_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut LEAN_SIDE: f32 = 30.0;                 // cm along the view's right row at full lean
pub(crate) static mut LEAN_DROP: f32 = 6.0;                  // cm lower at full lean (the head bends down a little)
pub(crate) static mut LEAN_ROLL: f32 = 8.0;                  // degrees of view roll at full lean
pub(crate) static mut LEAN_MS: f32 = 180.0;                  // ms from upright to full lean
static mut LEAN_CUR: f32 = 0.0;                              // eye cm along the right row: - left, + right (game thread)
static mut LEAN_AT: u32 = 0;
/// The player's LeanOutLeft / LeanOutRight scan codes (defaults: the stock GOG Hitman.cfg, Q / E).
pub(crate) static mut LEAN_SCAN: [u16; 2] = [16, 18];
static mut LEAN_VK: [usize; 2] = [0x51, 0x45];
pub(crate) static LEAN_HWND: AtomicUsize = AtomicUsize::new(0);
static LEAN_HELD: AtomicUsize = AtomicUsize::new(0);         // bit 0 Lean_Left, bit 1 Lean_Right (keys we hold down)
static LEAN_POSTS: AtomicUsize = AtomicUsize::new(0);
/// The actions other inputs can bind (index = lean_action's `i`).
pub(crate) const LEAN_ACTIONS: [&[u8]; 2] = [b"Lean_Left", b"Lean_Right"];
const ST_LEAN_L: u32 = 0x80_0000;
const ST_LEAN_R: u32 = 0x100_0000;

type FnGetPrivateProfileIntA = unsafe extern "system" fn(*const u8, *const u8, i32, *const u8) -> u32;
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnReadFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;
type FnMapVirtualKeyA = unsafe extern "system" fn(u32, u32) -> u32;

/// [Menu] Lean (default 0), LeanSide / LeanDrop / LeanRoll / LeanMs; the lean keys from <game>\Hitman.cfg.
pub(crate) unsafe fn lean_init(gpi: usize, k: *const u8) {
    if gpi == 0 { return; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let int = |key: &[u8], def: i32| f(b"Menu\0".as_ptr(), key.as_ptr(), def, ini) as i32;
    if int(b"Lean\0", 0) == 0 { return; }
    LEAN_SIDE = int(b"LeanSide\0", 30) as f32;
    LEAN_DROP = int(b"LeanDrop\0", 6) as f32;
    LEAN_ROLL = int(b"LeanRoll\0", 8).clamp(0, 30) as f32;
    LEAN_MS = int(b"LeanMs\0", 180).max(1) as f32;
    LEAN_STEP_SIDE = int(b"LeanStepSide\0", 55) as f32;
    LEAN_WALL = int(b"LeanWallCheck\0", 1) != 0;
    LEAN_WALL_DIST = int(b"LeanWallDist\0", 75).clamp(10, 300) as f32;
    LEAN_WALL_H = int(b"LeanWallHeight\0", 120).clamp(20, 200) as f32;
    lean_read_cfg(k);
    let mv = export(module(b"user32.dll"), b"MapVirtualKeyA");
    if mv != 0 {
        let mv: FnMapVirtualKeyA = core::mem::transmute(mv);
        for i in 0..2 { let v = mv(LEAN_SCAN[i] as u32, 1); if v != 0 { LEAN_VK[i] = v as usize; } }
    }
    LEAN_ON.store(1, SeqCst);
}

/// First keyboard scan code (< 256) of LeanOutLeft / LeanOutRight in <game>\Hitman.cfg (as pad_game.rs read_cfg).
unsafe fn lean_read_cfg(k: *const u8) {
    let (cf, rf, ch) = (export(k, b"CreateFileA"), export(k, b"ReadFile"), export(k, b"CloseHandle"));
    if cf == 0 || rf == 0 || ch == 0 { return; }
    let mut path = [0u8; 300];
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let mut n = 0; while n < 299 && *ini.add(n) != 0 { path[n] = *ini.add(n); n += 1; }
    let mut cut = 0; let mut seen = 0;
    let mut i = n; while i > 0 { i -= 1; if path[i] == b'\\' || path[i] == b'/' { seen += 1; if seen == 2 { cut = i + 1; break; } } }
    if cut == 0 { return; }
    for (j, c) in b"Hitman.cfg\0".iter().enumerate() { path[cut + j] = *c; }
    let cf: FnCreateFileA = core::mem::transmute(cf); let rf: FnReadFile = core::mem::transmute(rf);
    let ch: FnCloseHandle = core::mem::transmute(ch);
    let hf = cf(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0);
    if hf == -1 { return; }
    let mut buf = [0u8; 8192]; let mut got = 0u32;
    let ok = rf(hf, buf.as_mut_ptr(), 8191, &mut got, 0); ch(hf);
    if ok == 0 { return; }
    let text = &buf[..got as usize];
    let find = |hay: &[u8], needle: &[u8], from: usize| -> Option<usize> {
        if needle.len() > hay.len() || from > hay.len() - needle.len() { return None; }
        (from..=hay.len() - needle.len()).find(|&i| &hay[i..i + needle.len()] == needle)
    };
    let names: [&[u8]; 2] = [b"LeanOutLeft", b"LeanOutRight"];
    let mut found = [false; 2];
    let mut p = 0;
    while let Some(m) = find(text, b"<Mapping Action=\"", p) {
        let a0 = m + 17; let a1 = match find(text, b"\"", a0) { Some(x) => x, None => break };
        let end = find(text, b"</Mapping>", a1).unwrap_or(text.len());
        if let Some(idx) = names.iter().position(|nm| *nm == &text[a0..a1]) {
            // a later <Mapping> of the same action replaces an earlier one: the game uses the last (2026-12-02: the
            // test install's cfg maps LeanOutLeft to numpad 7 and again to Z, and only Z leans), first key in it
            let mut q = a1; let mut got = false;
            while let Some(s) = find(text, b"SCode=\"", q) {
                if s > end { break; }
                let mut v = 0u32; let mut i = s + 7;
                while i < text.len() && text[i].is_ascii_digit() { v = v * 10 + (text[i] - b'0') as u32; i += 1; }
                if !got && v > 0 && v < 256 { LEAN_SCAN[idx] = v as u16; found[idx] = true; got = true; }
                q = i;
            }
        }
        p = end;
    }
}

/// Worker, every tick: the window the lean keys go to.
pub(crate) unsafe fn lean_tick(h: usize) {
    if LEAN_ON.load(SeqCst) == 0 { return; }
    if h != LEAN_HWND.load(SeqCst) {
        if h == 0 { lean_release(); }
        LEAN_HWND.store(h, SeqCst);
    }
}

/// Action Lean_Left (i 0) / Lean_Right (i 1) pressed (`down`) or let go: holds / releases the player's own
/// LeanOutLeft / LeanOutRight key. Repeats of the same state post nothing. false = lean off or no window yet.
pub(crate) unsafe fn lean_action(i: usize, down: bool) -> bool {
    if LEAN_ON.load(SeqCst) == 0 || i > 1 { return false; }
    let h = LEAN_HWND.load(SeqCst);
    let post = match &NAV { Some(nv) => match nv.post { Some(p) => p, None => return false }, None => return false };
    if h == 0 { return false; }
    let bit = 1usize << i;
    let was = if down { LEAN_HELD.fetch_or(bit, SeqCst) } else { LEAN_HELD.fetch_and(!bit, SeqCst) } & bit != 0;
    if was == down { return true; }
    let lp = 1 | ((LEAN_SCAN[i] as isize) << 16) | if down { 0 } else { 3 << 30 } | PAD_TAG;
    post(h, if down { 0x0100 } else { 0x0101 }, LEAN_VK[i], lp);
    LEAN_POSTS.fetch_add(1, SeqCst);
    true
}

/// Let go of both lean keys (a menu came up, the window went away).
pub(crate) unsafe fn lean_release() { lean_action(0, false); lean_action(1, false); }

/// Action by name (LEAN_ACTIONS), for input tables that bind by name.
pub(crate) unsafe fn lean_action_named(name: &[u8], down: bool) -> bool {
    match LEAN_ACTIONS.iter().position(|a| *a == name) { Some(i) => lean_action(i, down), None => false }
}

/// For tests and other plugins: dir -1 = Lean_Left down, +1 = Lean_Right down, 0 = both up, anything else = only
/// read. Returns held actions (bits 0-1) | the hero's lean bits (bit 2 left, bit 3 right) | on (bit 4) |
/// key messages posted << 8 | (eye cm + 100) << 20.
#[no_mangle]
pub extern "system" fn c47menu_lean(dir: i32) -> u32 {
    unsafe {
        match dir { -1 => { lean_action(1, false); lean_action(0, true); }, 1 => { lean_action(0, false); lean_action(1, true); },
                    0 => lean_release(), _ => {} }
        let st = hero_lean_bits();
        (LEAN_HELD.load(SeqCst) as u32 & 3) | if st < 0 { 4 } else if st > 0 { 8 } else { 0 }
            | (LEAN_ON.load(SeqCst) as u32 & 1) << 4 | (LEAN_POSTS.load(SeqCst) as u32 & 0xfff) << 8
            | ((LEAN_CUR as i32 + 100) as u32 & 0xfff) << 20
    }
}

/// -1 / +1 while the game has 47 leaning left / right (hero +0x3034), -2 / +2 while he steps out of cover (a double
/// tap of the lean key = LeanOutLeftShoot / RightShoot: state 0x2800000 / 0x3000000), else 0.
unsafe fn hero_lean_bits() -> i32 {
    let h = FP_HERO;
    let nv = match &NAV { Some(n) => n, None => return 0 };
    if h == 0 || !ok(h, 0x3038) || u32at(h) != rl(nv, VT_PLAYER) { return 0; }
    let s = u32at(h + 0x3034) as u32;
    let k = if s & ST_STEP != 0 { 2 } else { 1 };
    if s & ST_LEAN_L != 0 { -k } else if s & ST_LEAN_R != 0 { k } else { 0 }
}
const ST_STEP: u32 = 0x600_0000;   // LeanOut*Shoot: 0x4000000 (seen in game 2026-12-02: 0x4800000) or 0x2000000 (decompile)

// ---------------------------------------------------------------- stage 2: no leaning into walls (the Hitman 2 rule)
// Hitman 2 (hitman2.exe, the memory dump's decompile; tasks/notes/re-lean.md): the hero's "may I enter this state"
// check 0x528a60 calls 0x529770 for the lean states: a scene ray from 47 75 cm along his side row (+75 / -75 for the
// two lean bits, mask 0x200002); a hit refuses the lean (+0x368 = blocked). So 47 only leans into open space - past a
// corner, never into the wall beside him - and the gun he leans out with cannot end up in or through a wall. The
// camera sweeps a box from 47 to itself on top (0x4c65b0); ours is the wall ray of stage 1b.
// Here: the hero input handler's two "LeanOutLeft / LeanOutRight down?" calls (0xfdf0ddd / 0xfdf0e3a, each
// `push 0 ; push name ; call [eax+0x24]`, 10 bytes) go through lean_gate: the key down and 47 not already leaning
// that way last frame (+0x3030) -> a ray from LeanWallHeight cm over his feet, LeanWallDist cm to that side; a hit
// = the key reads as up (no lean bit, no animation, no camera slide, and so no step-out: LeanOut*Shoot needs it).
// The side: the row of 47's matrix (+0x8c4) that lies along the camera's right row, signed by it (the camera hook
// stores it every frame); with no camera row yet the lean is allowed (stock). Keyboard and the controller's
// Lean_Left / Lean_Right (the same keys) both pass here.
pub(crate) const LW_SITES: [(usize, [u8; 10]); 2] = [
    (0x0fdf_0ddd, [0x6a, 0x00, 0x68, 0x60, 0x22, 0xee, 0x0f, 0xff, 0x50, 0x24]),   // push 0 ; push LeanOutLeft ; call [eax+0x24]
    (0x0fdf_0e3a, [0x6a, 0x00, 0x68, 0x50, 0x22, 0xee, 0x0f, 0xff, 0x50, 0x24]),   // push 0 ; push LeanOutRight ; ...
];
pub(crate) static mut LEAN_WALL: bool = true;                // [Menu] LeanWallCheck (with Lean=1)
pub(crate) static mut LEAN_WALL_DIST: f32 = 75.0;            // cm to the side (Hitman 2's 75)
pub(crate) static mut LEAN_WALL_H: f32 = 120.0;              // cm over his feet (hero +0x8ec): chest / gun height
static LEAN_REFUSED: AtomicUsize = AtomicUsize::new(0);      // tests: leans refused at a wall
static LEAN_GATED: AtomicUsize = AtomicUsize::new(0);        // tests: key-down reads through the gate
static mut LEAN_CAM_R: [f32; 3] = [0.0; 3];                  // the camera's right row, levelled (game thread)
static mut LEAN_CAM_AT: u32 = 0;
static mut LEAN_SCENE_IAT: usize = 0;
static mut LEAN_RAY: [u8; 0x100] = [0; 0x100];

/// Install the gate at both reads (only with Lean=1 and LeanWallCheck=1). The stub keeps the original call, so with
/// the check off nothing changes.
pub(crate) unsafe fn lean_wall_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    if LEAN_ON.load(SeqCst) == 0 || !LEAN_WALL || mem.is_null() { return false; }
    LEAN_SCENE_IAT = rb(SYS_IAT, PREF_BASE, dlc);
    let mut all = true;
    for (k, (va, orig)) in LW_SITES.iter().enumerate() {
        let site = rb(*va, PREF_BASE, dlc);
        // the name's address is relocated when HitmanDlc loads at another base: compare it rebased
        let name = rb(u32::from_le_bytes([orig[3], orig[4], orig[5], orig[6]]) as usize, PREF_BASE, dlc);
        if !same(site as *const u8, &orig[..3]) || !same((site + 7) as *const u8, &orig[7..])
            || ((site + 3) as *const u32).read_unaligned() as usize != name { all = false; continue; }
        let code = mem as usize + 0x80 * k;
        let mut c = Code { b: [0; 512], n: 0 };
        c.put(&orig[..2]);                                            // push 0
        c.put(&[0x68]); c.u32(name);                                  // push name
        c.put(&orig[7..]);                                            // call [eax+0x24]  -> al = key down
        c.put(&[0x84, 0xc0, 0x74, 0x0d]);                             // test al,al ; jz ret (13 bytes on)
        c.put(&[0x6a, k as u8, 0x56]);                                // push side ; push esi (the hero)
        c.put(&[0xb8]); c.u32(lean_gate as usize);                    // mov eax,lean_gate
        c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x08]);                       // call eax ; add esp,8   (al = allowed)
        c.put(&[0xc3]);                                               // ret (ecx / edx are free here: the code reloads them)
        for i in 0..c.n { *((code + i) as *mut u8) = c.b[i]; }
        let mut j = [0x90u8; 10]; j[0] = 0xe8;                        // call stub ; 5 x nop
        j[1..5].copy_from_slice(&((code as i32) - (site as i32 + 5)).to_le_bytes());
        if !write(site as *mut u8, &j, vprot, fic) { all = false; }
    }
    all
}

/// Game thread, from the stub: the lean key `side` (0 left, 1 right) is down; 1 = let the game lean, 0 = refuse.
static LW_WHY: [AtomicUsize; 6] = [AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0)];
/// Tests: the gate's last ray: start (3 f32), reach vector (3 f32), the camera's right row (3 f32).
#[no_mangle]
pub static mut c47menu_lean_last: [f32; 9] = [0.0; 9];
fn lw_why(k: usize) { LW_WHY[k].fetch_add(1, SeqCst); }
/// Tests: lean_gate exits, 5 bits each (saturating view): [0] off / no hero, [1] already leaning, [2] no clock,
/// [3] camera row stale, [4] ray clear, [5] refused (a wall).
#[no_mangle]
pub extern "system" fn c47menu_lean_why() -> u32 {
    let mut r = 0u32; for k in 0..6 { r |= (LW_WHY[k].load(SeqCst).min(31) as u32) << (5 * k); } r
}
pub(crate) unsafe extern "C" fn lean_gate(h: usize, side: u32) -> u32 {
    LEAN_GATED.fetch_add(1, SeqCst);
    if !LEAN_WALL || h == 0 || !ok(h, 0x3038) { lw_why(0); return 1; }
    let bit = if side == 0 { ST_LEAN_L } else { ST_LEAN_R };
    if u32at(h + 0x3030) as u32 & bit != 0 { lw_why(1); return 1; }             // already leaning that way: Hitman 2 checks on entry
    let now = match lean_ms() { Some(t) => t, None => { lw_why(2); return 1 } };
    let age = now.wrapping_sub(LEAN_CAM_AT) as i32;
    if LEAN_CAM_AT == 0 || !(0..=500).contains(&age) { lw_why(3); return 1; }
    let cr = LEAN_CAM_R;
    // 47's own side row: the one of his matrix's rows that lies along the camera's right (signed by it)
    let mut dir = cr; let mut best = 0.5f32;
    for r in 0..3 {
        let v = [f32at(h + 0x8c4 + 12 * r), f32at(h + 0x8c8 + 12 * r), f32at(h + 0x8cc + 12 * r)];
        let l = sqrt_f(v[0] * v[0] + v[2] * v[2]);
        if !(l > 0.7 && l < 1.3) { continue; }
        let d = (v[0] * cr[0] + v[2] * cr[2]) / l;
        if d.abs() > best { best = d.abs(); let s = d.signum() / l; dir = [v[0] * s, 0.0, v[2] * s]; }
    }
    let k = if side == 0 { -LEAN_WALL_DIST } else { LEAN_WALL_DIST };
    let p0 = [f32at(h + 0x8e8), f32at(h + 0x8ec) + LEAN_WALL_H, f32at(h + 0x8f0)];
    { let g = core::ptr::addr_of_mut!(c47menu_lean_last) as *mut f32;
      for i in 0..3 { *g.add(i) = p0[i]; *g.add(3 + i) = dir[i] * k; *g.add(6 + i) = cr[i]; } }
    if lean_ray(p0, [dir[0] * k, 0.0, dir[2] * k]) { LEAN_REFUSED.fetch_add(1, SeqCst); lw_why(5); return 0; }
    lw_why(4); 1
}

/// Scene ray (as first_person.rs fp_clamp_ray: scene vfunc 0x3c0, mask FirstPersonWallMask) from p0 along d: hit?
unsafe fn lean_ray(p0: [f32; 3], d: [f32; 3]) -> bool {
    if LEAN_SCENE_IAT == 0 { return false; }
    let si = *((*(LEAN_SCENE_IAT as *const usize)) as *const usize);
    if si < 0x10000 { return false; }
    let x = *((si + 0x59) as *const usize);
    if x < 0x10000 { return false; }
    let scene = *((x + 0x10a) as *const usize);
    if scene < 0x10000 { return false; }
    let r = core::ptr::addr_of_mut!(LEAN_RAY) as *mut u8;
    for i in 0..0x100 { *r.add(i) = 0; }
    for i in 0..3 {
        (r.add(4 * i) as *mut f32).write_unaligned(p0[i]);
        (r.add(0xc + 4 * i) as *mut f32).write_unaligned(d[i]);
    }
    (r.add(0x38) as *mut f64).write_unaligned(1.0);
    *r.add(0x44) = 1;
    let cast: extern "thiscall" fn(usize, *mut u8, i32, i32) -> u32 =
        core::mem::transmute(*((*(scene as *const usize) + 0x3c0) as *const usize));
    cast(scene, r, FP_MASK, -1) & 0xff != 0
}

/// Milliseconds of GAME time (sysinterface +0x37c5, as camera.rs game_ms; restarts each level), else wall ticks.
/// Game time so the easing and the gate's "camera row is fresh" match the frames (lockstep tests stretch wall time:
/// 2026-12-02 the eye only got 5 of its 30 cm and the gate saw a stale camera row on every first frame).
pub(crate) unsafe fn lean_ms() -> Option<u32> {
    if let Some(nv) = &NAV {
        let si = u32at(nv.sysi_var);
        if ok(si, 0x37d0) { return Some((((si + 0x37c5) as *const f64).read_unaligned() * 1000.0) as u32); }
    }
    TICKS.map(|t| t())
}

/// Tests: cm > 0 sets LeanWallDist live (test_lean: 3000 = surely a wall -> refused). Returns leans refused at a wall
/// | key-down reads through the gate << 16.
#[no_mangle]
pub extern "system" fn c47menu_lean_wall(cm: i32) -> u32 {
    if cm > 0 { unsafe { LEAN_WALL_DIST = cm as f32; } }
    (LEAN_REFUSED.load(SeqCst) as u32 & 0xffff) | (LEAN_GATED.load(SeqCst) as u32 & 0xffff) << 16
}
/// Tests: the gate's scene ray from p (3 floats) along d (3 floats, its length = the reach): 1 = hit.
#[no_mangle]
pub extern "system" fn c47menu_lean_ray(p: *const f32, d: *const f32) -> u32 {
    if p.is_null() || d.is_null() { return 0; }
    unsafe { lean_ray([*p, *p.add(1), *p.add(2)], [*d, *d.add(1), *d.add(2)]) as u32 }
}
pub(crate) static mut LEAN_STEP_SIDE: f32 = 55.0;           // cm sideways while stepped out of cover (double tap)
static mut LEAN_TP_UNTIL: u32 = 0;                           // third person: wall-cap the game's slide until then

/// Game thread, camera hook (first_person.rs fp_clamp), after fp_anchor and before the wall ray. ebp = the camera
/// update's frame: view 3x3 at ebp-0x104 (row 0 forward, 1 up, 2 right), position at ebp-0x68.
/// First person: lean the eye. Third person (F2 views, any distance): the game's own lean slides the camera up to
/// 1 m sideways with no wall check (that is how you could peek - and aim - through walls); while 47 leans (and 1 s
/// after, while the slide eases back) the wall ray starts over 47 himself, so the camera stops in front of a wall.
/// First person: a lean is under way (held, or the eye still easing back). first_person.rs anchors the eye on 47 then even
/// with FirstPersonAnchor=0 (006's camera): the game's own lean slides the stock camera ~1 m sideways (test_lean, 2026-12-05).
pub(crate) unsafe fn lean_engaged() -> bool { LEAN_ON.load(SeqCst) != 0 && (LEAN_CUR != 0.0 || hero_lean_bits() != 0) }

pub(crate) unsafe fn lean_eye(ebp: usize) {
    if LEAN_ON.load(SeqCst) == 0 { return; }
    let now = match lean_ms() { Some(t) => t, None => return };
    let dt = (now.wrapping_sub(LEAN_AT) as i32).clamp(0, 100) as f32; LEAN_AT = now;
    {   // the camera's right row for lean_gate (before this frame's roll)
        let m = (ebp - 0x104) as *const f32;
        let (rx, rz) = (*m.add(6), *m.add(8)); let l = sqrt_f(rx * rx + rz * rz);
        if l > 0.3 { LEAN_CAM_R = [rx / l, 0.0, rz / l]; LEAN_CAM_AT = now.max(1); }
    }
    let fp = FP_ON.load(SeqCst) == 2;
    if !fp {
        fp_mouse_on();                                       // keeps FP_HERO current (and the mouse on, as fp_clamp does)
        if hero_lean_bits() != 0 { LEAN_TP_UNTIL = now.wrapping_add(1000) | 1; }
        if LEAN_TP_UNTIL != 0 && (LEAN_TP_UNTIL.wrapping_sub(now) as i32) > 0 {
            let h = FP_HERO;
            if h != 0 && ok(h, 0x8f4) { FP_P0[0] = f32at(h + 0x8e8); FP_P0[2] = f32at(h + 0x8f0); }
        } else { LEAN_TP_UNTIL = 0; }
    }
    let b = if fp { hero_lean_bits() } else { 0 };
    let tgt = (b.signum() as f32) * if b.abs() == 2 { LEAN_STEP_SIDE } else if b != 0 { LEAN_SIDE } else { 0.0 };
    let step = dt * LEAN_SIDE.max(1.0) / LEAN_MS;            // cm this frame
    if LEAN_CUR < tgt { LEAN_CUR = (LEAN_CUR + step).min(tgt); } else if LEAN_CUR > tgt { LEAN_CUR = (LEAN_CUR - step).max(tgt); }
    if LEAN_CUR == 0.0 || !fp { return; }
    let a = (LEAN_CUR.abs() / LEAN_SIDE.max(1.0)).min(1.0); let e = (a * a * (3.0 - 2.0 * a)) * LEAN_CUR.signum();   // smoothstep
    let m = (ebp - 0x104) as *mut f32; let pos = (ebp - 0x68) as *mut f32;
    for i in 0..3 { *pos.add(i) += *m.add(6 + i) * LEAN_CUR; }
    *pos.add(1) -= a * LEAN_DROP;
    // roll round the forward row: leaning left tips the up row towards the left (-right)
    let (s, c) = sin_cos(e * LEAN_ROLL * 0.017453292);
    for i in 0..3 {
        let (u, r) = (*m.add(3 + i), *m.add(6 + i));
        *m.add(3 + i) = u * c + r * s;
        *m.add(6 + i) = r * c - u * s;
    }
}
