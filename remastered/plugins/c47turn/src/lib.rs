//! c47turn: steady turning on the spot for Hitman: Codename 47 (load as scripts\c47turn.asi via the ASI loader).
//!
//! 47's position is pivot + (centre of the box around his two feet), rotated into the world (HitmanDlc 0xfde3120,
//! the "SetBox" code). While he turns on the spot the turn animation steps his feet, the box centre wanders and he -
//! and the follow camera - sway in a 3-4 cm loop about every 24 frames: the "jittery turn".
//! Fix: just before that sum (0xfde358f), for the player only (vtable 0xfec9eb4) and only while his velocity x/z
//! (+0x2eda / +0x2ee2) is exactly zero, keep the world-space offset x/z at the value it had when he stopped. Moving
//! -> the engine's value again. Measured headless: turn-in-place drift 8.1 cm -> 0.01 cm, walking unchanged.
//! SteadyHead (c47turn.ini [Turn], default 0 since owner 020; 1 = the old steady turn): the turn-in-place animation also rocks his head and shoulders from
//! side to side. 47's set-up caches his animations in 0xa4-byte slots on the player object; while he turns on the
//! spot the game reads the two turn slots (+0x20a9 left, +0x214d right; found with read watches, nothing else
//! reads them). The hook copies the standing-pose slot (+0xae1, Std_Pose) over both once per player object: he
//! turns in his standing pose, head upright. Measured: same turn rate, pistol / sneaking turns and walking off fine.
//! Sprint (c47turn.ini [Move] SprintModifier, default 1): the run key is a modifier like modern Hitman - run +
//! forward / back / left / right runs that way, run alone does nothing; dragging a body never runs (the playtest
//! bug "a body can be dragged by sideways sprint running" - fixed with SprintModifier=0 too). See the Sprint section.
//! Garrote (c47turn.ini [Garrote] FreeCamera / NoActionBreak, default 1): during a fibre-wire strangle the mouse
//! orbits the camera around 47, and the action key (take clothes, pick up the victim's gun) can't break the strangle
//! off. See the Garrote section.
//! Every patch site is checked byte for byte first; any other game version is left alone.
#![no_std]
#![no_main]

use core::arch::asm;
use core::panic::PanicInfo;

#[path = "../../common/build_map.rs"] mod build_map;          // per-build address shifts (GOG / Steam), generated
pub(crate) use build_map::rb;
#[path = "../../common/reloc.rs"] mod reloc;                // wait until HitmanDlc is relocated (real ASI loader)
#[path = "../../common/vprot.rs"] mod vprot;                // patching that can't crash at start-up (Q28)
mod camera;
mod sidestep;
mod feet;
mod crouch_legs;

#[panic_handler]
fn panic(_: &PanicInfo) -> ! { loop {} }

#[no_mangle] pub unsafe extern "C" fn memcpy(d: *mut u8, s: *const u8, n: usize) -> *mut u8 { let mut i = 0; while i < n { *d.add(i) = *s.add(i); i += 1; } d }
#[no_mangle] pub unsafe extern "C" fn memmove(d: *mut u8, s: *const u8, n: usize) -> *mut u8 {
    if (d as usize) < (s as usize) { memcpy(d, s, n) } else { let mut i = n; while i > 0 { i -= 1; *d.add(i) = *s.add(i); } d } }
#[no_mangle] pub unsafe extern "C" fn memset(d: *mut u8, c: i32, n: usize) -> *mut u8 { let mut i = 0; while i < n { *d.add(i) = c as u8; i += 1; } d }
#[no_mangle] pub unsafe extern "C" fn memcmp(a: *const u8, b: *const u8, n: usize) -> i32 {
    let mut i = 0; while i < n { let (x, y) = (*a.add(i), *b.add(i)); if x != y { return x as i32 - y as i32; } i += 1; } 0 }
#[no_mangle] pub static _fltused: i32 = 0;
#[no_mangle] pub extern "C" fn __register_frame_info(_a: *const u8, _b: *mut u8) {}
#[no_mangle] pub extern "C" fn __deregister_frame_info(_a: *const u8) -> *mut u8 { core::ptr::null_mut() }

// ---------------------------------------------------------------- Windows API without an import table
unsafe fn peb() -> *const u8 { let p: usize; asm!("mov {}, fs:[0x30]", out(reg) p); p as *const u8 }
unsafe fn rd32(p: *const u8) -> u32 { (p as *const u32).read_unaligned() }

/// The loader has finished with this module: its DllMain was called (LDR_DATA_TABLE_ENTRY +0x34 Flags bit 19,
/// ProcessAttachCalled; checked on a running game: every game DLL has it), or it has no entry point (+0x1c). A module is
/// in the PEB list as soon as it is MAPPED, before the loader binds its imports and restores page protection: playtests
/// 016 / 016b / 017 crashed on their first (cold, slow) launch in c47gfx sysi (HitmanDlc's g_pSysInterface import slot
/// still unbound) and c47menu write (VirtualProtect ok, then the loader re-protected the page) - no crash file, since
/// the crash logger installs later. Windows event log 1000, 2026-12-06.
unsafe fn loader_done(e: *const u8) -> bool { rd32(e.add(0x34)) & 0x8_0000 != 0 || rd32(e.add(0x1c)) == 0 }
unsafe fn rd16(p: *const u8) -> u16 { (p as *const u16).read_unaligned() }

unsafe fn module(name: &[u8]) -> *const u8 {
    let ldr = rd32(peb().add(0x0C)) as *const u8;
    let head = ldr.add(0x0C);
    let mut e = rd32(head) as *const u8;
    while e != head {
        let base = rd32(e.add(0x18)) as *const u8;
        let len = rd16(e.add(0x2C)) as usize / 2;
        let buf = rd32(e.add(0x30)) as *const u16;
        if len == name.len() {
            let mut ok = true;
            for i in 0..len { if (*buf.add(i) as u8).to_ascii_lowercase() != name[i].to_ascii_lowercase() { ok = false; break; } }
            if ok { if !name.ends_with(b".asi") && !loader_done(e) { break; } return base; }   // still loading: not there yet
        }
        e = rd32(e) as *const u8;
    }
    core::ptr::null()
}

unsafe fn export(base: *const u8, name: &[u8]) -> usize {
    if base.is_null() { return 0; }
    let pe = base.add(rd32(base.add(0x3C)) as usize);
    let dir = base.add(rd32(pe.add(0x78)) as usize);
    let n = rd32(dir.add(0x18)) as usize;
    let funcs = base.add(rd32(dir.add(0x1C)) as usize);
    let names = base.add(rd32(dir.add(0x20)) as usize);
    let ords = base.add(rd32(dir.add(0x24)) as usize);
    for i in 0..n {
        let s = base.add(rd32(names.add(4 * i)) as usize);
        let mut j = 0; let mut ok = true;
        while j < name.len() { if *s.add(j) != name[j] { ok = false; break; } j += 1; }
        if ok && *s.add(name.len()) == 0 {
            let o = rd16(ords.add(2 * i)) as usize;
            return base as usize + rd32(funcs.add(4 * o)) as usize;
        }
    }
    0
}

type FnSleep = unsafe extern "system" fn(u32);
type FnCreateThread = unsafe extern "system" fn(*mut u8, usize, unsafe extern "system" fn(*mut u8) -> u32, *mut u8, u32, *mut u32) -> *mut u8;
type FnVirtualAlloc = unsafe extern "system" fn(*mut u8, usize, u32, u32) -> *mut u8;
type FnVirtualProtect = unsafe extern "system" fn(*mut u8, usize, u32, *mut u32) -> i32;
type FnFlushIC = unsafe extern "system" fn(isize, *const u8, usize) -> i32;

// ---------------------------------------------------------------- the patch
const PREF_BASE: usize = 0x0fcc_0000;                 // HitmanDlc.dlc's preferred base (addresses below use it)
const SITE: usize = 0x0fde_358f;                      // lea edx,[ebp-0x24] ; lea eax,[esi+0x8e8]
const BACK: usize = 0x0fde_3598;
const HERO_VTABLE: usize = 0x0fec_9eb4;
const ORIG: [u8; 9] = [0x8d, 0x55, 0xdc, 0x8d, 0x86, 0xe8, 0x08, 0x00, 0x00];

/// Exported for tests: 1 = patched, 0 = not (yet), -1 = unknown game version (left alone).
static mut STATE: i32 = 0;
#[no_mangle]
pub extern "system" fn c47turn_state() -> i32 { unsafe { STATE } }

struct Code { b: [u8; 384], n: usize }
impl Code {
    fn put(&mut self, x: &[u8]) { for &c in x { self.b[self.n] = c; self.n += 1; } }
    fn u32(&mut self, v: usize) { self.put(&(v as u32).to_le_bytes()); }
    fn rel(&mut self, at: usize, target_off: usize) {            // rel32 at offset `at` to code offset target_off
        let v = target_off as i32 - (at as i32 + 4);
        self.b[at..at + 4].copy_from_slice(&v.to_le_bytes());
    }
}

const SLOT_STD: usize = 0xae1;                        // Std_Pose animation slot on the player object
const SLOT_TURN: [usize; 2] = [0x20a9, 0x214d];       // Turn*L* / Turn*R*
const SLOT_LEN: usize = 0xa4;
static mut INSTALL_DELAY: u32 = 0;                   // c47turn.ini [Turn] InstallDelayMs (tests: patch order against c47menu)
static mut HEAD_ON: bool = false;
static mut INI: [u8; 300] = [0; 300];
/// The path of c47menu.ini in our own folder (both plugins sit in scripts\).
unsafe fn menu_ini() -> [u8; 320] {
    let mut out = [0u8; 320];
    let p = core::ptr::addr_of!(INI) as *const u8;
    let (mut n, mut cut) = (0usize, 0usize);
    while n < 299 && *p.add(n) != 0 { out[n] = *p.add(n); n += 1; if out[n - 1] == b'\\' { cut = n; } }
    for i in cut..n { out[i] = 0; }
    for (i, c) in b"c47menu.ini\0".iter().enumerate() { out[cut + i] = *c; }
    out
}

// ---------------------------------------------------------------- 47's clips by name (R&R clips ported from Contracts)
// An animation slot's first dword is the clip handle = the address of the clip's record in 47's set (0x8c bytes each:
// the 132-byte file record + 8, name inline at +0; contiguous); writing only that dword switches what the slot plays
// (proven for crouch, c47menu crouch.rs). The R&R clips (tools/anm_crouch_port.py, from the player's own Contracts)
// are appended to the same set, so they are found by walking the record array from a known handle.
static mut VQ: usize = 0;                                     // kernel32 VirtualQuery
unsafe fn readable(a: usize, n: usize) -> bool {
    if VQ == 0 || a < 0x10000 { return false; }
    let f: unsafe extern "system" fn(usize, *mut u32, usize) -> usize = core::mem::transmute(VQ);
    let mut m = [0u32; 7];
    if f(a, m.as_mut_ptr(), 28) == 0 { return false; }
    let (base, size, state, prot) = (m[0] as usize, m[3] as usize, m[4], m[5]);
    state == 0x1000 && prot & 0x101 == 0 && prot & 0xee != 0 && a + n <= base + size
}

unsafe fn find_clip(anchor: usize, name: &[u8]) -> u32 {
    if !readable(anchor, 0x8c) { return 0; }
    for dir in [1isize, -1] {
        let mut p = anchor as isize;
        for _ in 0..1024 {
            let a = p as usize;
            if !readable(a, 0x8c) || !(*(a as *const u8)).is_ascii_alphabetic() { break; }
            let mut same = true;
            for (i, &c) in name.iter().enumerate() {
                if *((a + i) as *const u8) != c { same = false; break; }
                if c == 0 { break; }
            }
            if same { return a as u32; }
            p += dir * 0x8c;
        }
    }
    0
}

const SNEAK_BIT: u32 = 0x40000;
const SLOT_SNEAK_AMB: usize = 0x1001;
const SLOT_RUN_BACK: usize = 0x1a41;                  // Run*Backward* (C47's back-pedal)
const SLOT_RUN_SIDE: [usize; 2] = [0x18f9, 0x199d];   // Run*Str*Left / Right (C47's 45 deg forward runs)
// 47's walk slots (set-up 0x0fdddc60; the walk slot list +0x9c1 hands them out as ids 1-4 to the picker 0x0fdeae00):
// forward "Walk_Forward*", back "Run_Backward*" (C47 walks back with its back-pedal), left "Walk_Left*", right
// "Walk_Right*". The stairs slot +0x1f61 ("Walk_Stair_Up") is never rewritten: the set-up identity key.
const SLOT_WALK_FWD: usize = 0x1cd1;
const SLOT_WALK_BACK: usize = 0x1d75;
const SLOT_WALK_SIDE: [usize; 2] = [0x1e19, 0x1ebd];
const SLOT_KEY: usize = 0x1f61;
// 47's sneak slots (same set-up; the sneak slot list +0x9e5, ids 1-4): "Sneak_Forward*", "Sneak_Backward*",
// "Sneak_Left*", "Sneak_Right*". c47menu crouch.rs puts its RR_Crouch_* handles in them while Ctrl is held.
const SLOT_SNEAK: [usize; 4] = [0x2711, 0x27b5, 0x2859, 0x28fd];
/// Per 47 object: looked-up handles (0 = clip not in this level).
struct Clips { hero: usize, key: u32, std: u32, sneak_amb: u32, sneak_turn: [u32; 2], run_back: u32, run_back45: [u32; 2],
               run_strafe: [u32; 2], orig_back: u32, orig_side: [u32; 2],
               walk_fwd45: [u32; 2], walk_back: u32, walk_back45: [u32; 2], walk_strafe: [u32; 2], orig_walk: [u32; 4],
               crouch: [u32; 7], crouch_strafe: [u32; 2], sneak: [u32; 8], orig_sneak: [u32; 4], side_step: [u32; 2], strafe_mir: u32, sneak_mir: u32, wr_shift: u32 }
static mut CLIPS: Clips = Clips { hero: 0, key: 0, std: 0, sneak_amb: 0, sneak_turn: [0; 2], run_back: 0, run_back45: [0; 2],
                                  run_strafe: [0; 2], orig_back: 0, orig_side: [0; 2],
                                  walk_fwd45: [0; 2], walk_back: 0, walk_back45: [0; 2], walk_strafe: [0; 2], orig_walk: [0; 4],
                                  crouch: [0; 7], crouch_strafe: [0; 2], sneak: [0; 8], orig_sneak: [0; 4], side_step: [0; 2], strafe_mir: 0, sneak_mir: 0, wr_shift: 0 };
static mut STD_SWAP: bool = true;                     // [Turn] StayDown
// [Turn] StayDownSlot (test switch, missing = 1; 0 = the old whole-slot copy, tests/mutate.py): see head_fix (Q42)
static mut STD_SANE: bool = true;
static mut STD_SAVE: [u8; SLOT_LEN] = [0; SLOT_LEN];  // 47's real Std_Pose slot (copied at the clip lookup)
/// Stock slots saved at the clip lookup, in SWAP_SLOTS order: run-back, run-strafe L / R, walk fwd / back / L / R,
/// sneak fwd / back / L / R.
const SWAP_SLOTS: [usize; 11] = [SLOT_RUN_BACK, SLOT_RUN_SIDE[0], SLOT_RUN_SIDE[1], SLOT_WALK_FWD, SLOT_WALK_BACK,
                                 SLOT_WALK_SIDE[0], SLOT_WALK_SIDE[1], SLOT_SNEAK[0], SLOT_SNEAK[1], SLOT_SNEAK[2], SLOT_SNEAK[3]];
static mut RUN_SAVE: [u8; 11 * SLOT_LEN] = [0; 11 * SLOT_LEN];
static mut TURN_SAVE: [u8; 2 * SLOT_LEN] = [0; 2 * SLOT_LEN];   // 47's own turn slots (SLOT_TURN), saved at the clip lookup
static mut ORIG_TURN: [u32; 2] = [0; 2];                       // ... and their handles
static mut SIDE_STEP: bool = false;                   // [Move] SideStep: the walk side slots play RR_SideStep_* (walk_clips)
static mut SNEAK_MIRROR: bool = true;                 // [Move] SneakFwdRight=1: W+D sneak plays the mirrored W+A one
static mut STRAFE_MIRROR: bool = true;                // [Move] StrafeRight=1: the walk-right slot plays the mirrored strafe left
static mut SIDE_SPEED: u32 = 110;                     // [Move] SideStepSpeed: percent of the side-step clip's own speed (100 = 83 cm/s)
static mut SLOT_RECALC: bool = true;                  // [Move] SlotRecalc: the engine's step analysis on a swapped-in clip (swap_slot)
/// Tests: slots the engine re-analysed after a clip swap (SlotRecalc)
#[no_mangle]
pub static mut SLOT_RECALCS: u32 = 0;
static mut WALK_DIRS: bool = true;                    // [Move] WalkDirections (Contracts' 8-direction walk + crouch)
static mut SNEAK_HC: bool = true;                     // [Move] ContractsSneak (Space's sneak = Contracts' 8-direction sneak)
/// Clip source per movement slot (pace fix, owner 2026-12-20: "use a default C47 animation where appropriate ... so long
/// as it matches the speeds"): 0 = C47's stock clip, 1 = Contracts' (RR_*), 2 = Contracts' opposite side mirrored (only
/// where a mirror is ported: strafe right, sneak forward-right), 3 = C47's own clip started on the other foot (strafe right). [Move] StrafeLeftClip / StrafeRightClip and
/// SneakFwdClip, SneakBackClip, SneakLeftClip, SneakRightClip, SneakFwdLeftClip, SneakFwdRightClip, SneakBackLeftClip,
/// SneakBackRightClip (sneak order = Clips.sneak). Missing keys keep the older switches (StrafeRight / SneakFwdRight).
static mut WALK_SRC: [u32; 2] = [1, 2];
static mut SNEAK_SRC: [u32; 8] = [1, 1, 1, 1, 1, 2, 1, 1];
/// Clip pace, percent of +0x1c (the slot's root motion per clip frame: ground speed, and the legs follow it, as
/// SideStepSpeed / CrouchSpeed). C47's engine plays every slot at ~31 clip frames a second (walk-compare.md 6); Contracts
/// plays its sneak / strafe / crouch clips at the file's own 25, so 100 = the mod's old pace (+15..50 % over Contracts)
/// and 81 ~ 25 / 31 = Contracts' in-game speed. [Move] SneakPace: Contracts' sneak clips in the sneak slots (C47's stock
/// sneak keeps its own pace). [Move] StrafeLeftPace / StrafeRightPace: whatever clip the walk side slot plays.
static mut STRAFE_PACE: [u32; 2] = [100; 2];
static mut SNEAK_PACE: u32 = 100;
/// The minigun walk (owner 12-23, before 042: "we've broken the minigun walk cycle with our new walking animations. It's
/// important when we're carrying the minigun that we have to move slowly"). Stock C47 has no minigun walk clip for 47:
/// with RifleMiniGun in hand the engine plays his normal walk slots at ~0.7 (Walk_Forward 108 cm/s and 2.7 steps a
/// second against 155 / 4.0 unarmed; Run_Backward back-pedal 123; Walk_Left 83, Walk_Right 76; running blocked; measured
/// tools/tests/test_minigun_walk.py --stock, C2_2). The 8-direction walk (walk_clips) put Contracts' back walk and
/// diagonals and the shifted / paced strafe right in those slots, so the heavy walk looked like the normal one.
/// [Move] HeavyWalk=1: while the minigun is in hand the straight walk slots keep C47's own clips at their stock data
/// (no StrafeRightPace); 0 = the 8-direction clips as for any weapon (the 041 behaviour).
/// [Move] HeavyDiagonal=1: W+A / W+D / S+A / S+D keep the diagonal walks (hips into the step; the engine's heavy pace
/// slows them like the rest; stock slid Walk_Forward sideways), 0 = stock's diagonal (Walk_Forward / back-pedal).
static mut HEAVY_WALK: bool = true;
static mut HEAVY_DIAG: bool = true;
static mut HEAVY_NOW: bool = false;                   // set by walk_clips each step: swap_slot skips StrafeRightPace
/// Tests: [0] frames (walk_clips calls) with the minigun in hand seen, [1] 1 = in hand at the last one
#[no_mangle]
pub static mut c47turn_heavy: [u32; 2] = [0; 2];
const VT_WEAPON_GROUP: usize = 0x0fec827c;            // ZITEMGROUPWEAPON (c47menu firemode.rs)
const ITEM_GROUP_REF: usize = 0xb9;                   // item -> its weapon group's object ref (item vfunc 0x464 = 0xfdac8d0)
/// The minigun in 47's hand - the engine's own heavy check (HitmanDlc 0x0fda27c0: the right-hand item's weapon group
/// name == "RifleMiniGun", for the minigun aim pose). Hand item: hero vfunc 0x78c() (0 = none; c47menu disarm.rs /
/// dual_reload.rs); its group: the object of ref item+0xb9 in ZSysMem's table (what item vfunc 0x464 returns; read, not
/// called, so a prop or key in hand never runs a vfunc it lacks: firemode.rs's route), vtable checked; name at +0x34.
unsafe fn heavy_in_hand(hero: usize) -> bool {
    if GC_DLC == 0 || !readable(hero, 0x10) { return false; }
    if SYSMEM_VAR == 0 { SYSMEM_VAR = export(module(b"globals.dll"), b"?g_pSysMem@@3PAVZSysMem@@A"); }
    if SYSMEM_VAR == 0 { return false; }
    let vt = rd32(hero as *const u8) as usize;
    if !readable(vt + 0x78c, 4) { return false; }
    let hand: extern "thiscall" fn(usize) -> usize = core::mem::transmute(rd32((vt + 0x78c) as *const u8));
    let item = hand(hero);
    if !readable(item, ITEM_GROUP_REF + 4) { return false; }
    let r = rd32((item + ITEM_GROUP_REF) as *const u8) as usize;
    let sm = rd32(SYSMEM_VAR as *const u8) as usize;
    if r == 0 || !readable(sm, 0x11) { return false; }
    let (gen, tab, i) = (rd32((sm + 0x9) as *const u8) as usize, rd32((sm + 0xd) as *const u8) as usize, r & 0x3ffff);
    if !readable(gen, 0x40000 * 4) || !readable(tab, 0x40000 * 4) || rd32((gen + 4 * i) as *const u8) as usize != r >> 18 { return false; }
    let grp = rd32((tab + 4 * i) as *const u8) as usize;
    if !readable(grp, 0x38) || rd32(grp as *const u8) as usize != rb(VT_WEAPON_GROUP, PREF_BASE, GC_DLC) { return false; }
    let name = rd32((grp + 0x34) as *const u8) as usize;
    if !readable(name, 13) { return false; }
    let want = b"rifleminigun";
    for (i, &c) in want.iter().enumerate() {
        if (*((name + i) as *const u8)).to_ascii_lowercase() != c { return false; }
    }
    true
}

fn sqrt(x: f32) -> f32 {                              // Newton on f32 (no libm in no_std)
    let mut y = if x > 1.0 { x * 0.5 } else { 1.0 };
    for _ in 0..20 { y = 0.5 * (y + x / y); }
    y
}
/// Exported for tests: [0] hero the clips belong to, [1] sneak turn clips found (bits), [2] run clips found (bits),
/// [3] turn-slot writes while sneaking, [4] run-slot switches, [5] last +0x1a41 handle written, [6] Std_Pose slot swaps,
/// [7] clips found, bits: 0-6 walk (fwd45 L / R, back, back45 L / R, strafe L / R), 8-14 crouch (ambient, fwd, back,
/// fwd45 L / R, back45 L / R), 16-23 Contracts sneak (fwd, back, L, R, fwd45 L / R, back45 L / R), 24-25 side-step L / R,
/// 26 the mirrored strafe right (RR_Walk_Strafe_Right_Mir), 28 C47's Walk_Right started on the other foot (RR_Walk_Right_Shift).
#[no_mangle]
pub static mut c47turn_clips: [u32; 8] = [0; 8];

unsafe fn clips(hero: usize) -> &'static Clips {
    let c = &mut *core::ptr::addr_of_mut!(CLIPS);
    let s = rd32((hero + SLOT_SNEAK_AMB) as *const u8);
    let std = rd32((hero + SLOT_STD) as *const u8);
    // set-up identity: the stairs slot's handle (SLOT_KEY, nobody rewrites it; the Std_Pose and walk slots are swapped
    // by us) - the same 47 address after a restart gets a new set-up and new handles
    let key = rd32((hero + SLOT_KEY) as *const u8);
    if c.hero == hero && c.key == key { return c; }
    if s == 0 || std == 0 || key == 0 { return c; }               // not set up yet: try again next frame
    c.hero = hero; c.key = key; c.std = std; c.sneak_amb = s;
    // a new set-up has stock sneak slots: forget the crouch fix-ups of the last one (a crouch handle at the same address
    // in the new set-up was skipped, playing on the stock sneak data until Ctrl was let go; bughunt-c47turn #2)
    CROUCH_FIXED = [0; 4];
    crouch_legs::reset();
    let save = core::ptr::addr_of_mut!(STD_SAVE) as *mut u8;
    for i in 0..SLOT_LEN { *save.add(i) = *((hero + SLOT_STD + i) as *const u8); }
    let rs = core::ptr::addr_of_mut!(RUN_SAVE) as *mut u8;
    for (k, off) in SWAP_SLOTS.iter().enumerate() {
        for i in 0..SLOT_LEN { *rs.add(k * SLOT_LEN + i) = *((hero + off + i) as *const u8); }
    }
    let ts = core::ptr::addr_of_mut!(TURN_SAVE) as *mut u8;
    for (k, off) in SLOT_TURN.iter().enumerate() {
        for i in 0..SLOT_LEN { *ts.add(k * SLOT_LEN + i) = *((hero + off + i) as *const u8); }
        ORIG_TURN[k] = rd32((hero + off) as *const u8);
    }
    c.sneak_turn = [find_clip(s as usize, b"RR_Sneak_Turn90_Left\0"), find_clip(s as usize, b"RR_Sneak_Turn90_Right\0")];
    c.run_back = find_clip(s as usize, b"RR_Run_Backward\0");
    c.run_back45 = [find_clip(s as usize, b"RR_Run_Back45_Left\0"), find_clip(s as usize, b"RR_Run_Back45_Right\0")];
    c.run_strafe = [find_clip(s as usize, b"RR_Run_Strafe_Left\0"), find_clip(s as usize, b"RR_Run_Strafe_Right\0")];
    c.orig_back = rd32((hero + SLOT_RUN_BACK) as *const u8);
    c.orig_side = [rd32((hero + SLOT_RUN_SIDE[0]) as *const u8), rd32((hero + SLOT_RUN_SIDE[1]) as *const u8)];
    c.walk_fwd45 = [find_clip(s as usize, b"RR_Walk_Fwd45_Left\0"), find_clip(s as usize, b"RR_Walk_Fwd45_Right\0")];
    c.walk_back = find_clip(s as usize, b"RR_Walk_Backward\0");
    c.walk_back45 = [find_clip(s as usize, b"RR_Walk_Back45_Left\0"), find_clip(s as usize, b"RR_Walk_Back45_Right\0")];
    c.walk_strafe = [find_clip(s as usize, b"RR_Walk_Strafe_Left\0"), find_clip(s as usize, b"RR_Walk_Strafe_Right\0")];
    c.side_step = [find_clip(s as usize, b"RR_SideStep_Left\0"), find_clip(s as usize, b"RR_SideStep_Right\0")];
    c.strafe_mir = find_clip(s as usize, b"RR_Walk_Strafe_Right_Mir\0");
    c.sneak_mir = find_clip(s as usize, b"RR_Sneak_Fwd45_Right_Mir\0");     // the sneak forward-left mirrored (as strafe_mir)
    c.wr_shift = find_clip(s as usize, b"RR_Walk_Right_Shift\0");          // C47's Walk_Right, loop started 23 frames on (anm_crouch_port OWN_SHIFTED)
    for k in 0..4 { c.orig_walk[k] = rd32((hero + SWAP_SLOTS[3 + k]) as *const u8); }
    for k in 0..4 { c.orig_sneak[k] = rd32((hero + SLOT_SNEAK[k]) as *const u8); }
    // crouch: [0] ambient (crouch.rs puts it in +0x1001: "crouching"), [1] forward, [2] back, [3..5) fwd45 L / R,
    // [5..7) back45 L / R
    let cn: [&[u8]; 7] = [b"RR_Crouch_Ambient\0", b"RR_Crouch_Forward\0", b"RR_Crouch_Backwards\0", b"RR_Crouch_Fwd45_Left\0",
                          b"RR_Crouch_Fwd45_Right\0", b"RR_Crouch_Back45_Left\0", b"RR_Crouch_Back45_Right\0"];
    for (k, n) in cn.iter().enumerate() { c.crouch[k] = find_clip(s as usize, n); }
    c.crouch_strafe = [find_clip(s as usize, b"RR_Crouch_Strafe_Left\0"), find_clip(s as usize, b"RR_Crouch_Strafe_Right\0")];
    // sneak: [0] fwd, [1] back, [2] L, [3] R, [4..6) fwd45 L / R, [6..8) back45 L / R
    let sn: [&[u8]; 8] = [b"RR_Sneak_Forward\0", b"RR_Sneak_Backward\0", b"RR_Sneak_Left\0", b"RR_Sneak_Right\0",
                          b"RR_Sneak_Fwd45_Left\0", b"RR_Sneak_Fwd45_Right\0", b"RR_Sneak_Back45_Left\0", b"RR_Sneak_Back45_Right\0"];
    for (k, n) in sn.iter().enumerate() { c.sneak[k] = find_clip(s as usize, n); }
    garrote_ends(hero);
    let dbg = core::ptr::addr_of_mut!(c47turn_clips) as *mut u32;
    *dbg = hero as u32;
    *dbg.add(1) = (c.sneak_turn[0] != 0) as u32 | ((c.sneak_turn[1] != 0) as u32) << 1;
    let run = [c.run_back, c.run_back45[0], c.run_back45[1], c.run_strafe[0], c.run_strafe[1]];
    *dbg.add(2) = run.iter().enumerate().fold(0, |a, (i, &h)| a | ((h != 0) as u32) << i);
    let walk = [c.walk_fwd45[0], c.walk_fwd45[1], c.walk_back, c.walk_back45[0], c.walk_back45[1], c.walk_strafe[0], c.walk_strafe[1]];
    *dbg.add(7) = walk.iter().enumerate().fold(0, |a, (i, &h)| a | ((h != 0) as u32) << i)
        | c.crouch.iter().enumerate().fold(0, |a, (i, &h)| a | ((h != 0) as u32) << (8 + i))
        | c.sneak.iter().enumerate().fold(0, |a, (i, &h)| a | ((h != 0) as u32) << (16 + i))
        | c.side_step.iter().enumerate().fold(0, |a, (i, &h)| a | ((h != 0) as u32) << (24 + i))
        | ((c.strafe_mir != 0) as u32) << 26 | ((c.sneak_mir != 0) as u32) << 27
        | ((c.wr_shift != 0) as u32) << 28;
    c
}

/// Game thread, every player position step: turn slots = standing-pose slot (copied only when they differ).
/// While sneaking (state bit 0x40000) the turn slots play the sneak turn instead (RR_Sneak_Turn90_* from Contracts,
/// else 47's own Sneak_Ambient pose) - turning on the spot used to pop him up into the standing pose (playtest 003).
/// A handle that is neither ours nor the standing pose belongs to someone else (c47menu crouch.rs puts its crouch
/// turns there while Ctrl is held) and is left alone - this copy used to overwrite crouch's turns at once.
static mut STUB_MEM: usize = 0;                              // build(): the steady stub's data block (FROZEN at +0)
static mut STUB_GEN: u32 = 0;
unsafe extern "C" fn head_fix(hero: usize) {
    // a3-fix2: a new 47 (or a load) must not inherit the old one's frozen feet-box centre: FROZEN back to 0, so the
    // stub takes this 47's own values the next time he stands still
    let g = hero_gen(hero);
    if g != STUB_GEN { STUB_GEN = g; if STUB_MEM != 0 { *(STUB_MEM as *mut u8) = 0; } }
    let std = (hero + SLOT_STD) as *const u8;
    if rd32(std) == 0 { return; }                                 // not set up yet
    let c = clips(hero);
    let sneaking = rd32((hero + 0x3034) as *const u8) & SNEAK_BIT != 0 && c.hero == hero;
    // Turning with the MOUSE sets no turn bit (0x20/0x40): the picker (0xfdeae00) then plays the standing-pose slot
    // +0xae1 - 47 popped up while sneaking / crouching (playtest 003; screenshots scratch/mv_turn_probe.py). While the
    // sneak bit is set that slot plays the current sneak / crouch idle (+0x1001: Sneak_Ambient, or RR_Crouch_Ambient
    // while c47menu's crouch key is held); the real Std_Pose handle goes back as soon as he stops sneaking.
    // Q42 (2026-12-22): the sneak idle slot +0x1001 holds only its clip handle - the set-up never runs its step analysis
    // (hero vfunc 0x80c) on it, so the other 0xa0 bytes are whatever the heap held (raw dumps, scratch q42_slots /
    // q42_botslide: C1_3 straight from DefaultScene 7e-304 / frames 0x00ff0000; started through the menus and laptop,
    // texture-like bytes = step lengths 1e101 / 1e168). That never mattered for an idle he stands in, but Std_Pose is also
    // the slot a run-stop slide plays (velocity still ~19 cm a frame for ~15 frames): the position step 0xfde3120 scales
    // the move vector to the slot's step length (+0x34 / +0x3c) and the old whole-slot copy fed it the garbage -
    // Space while the slide ran (the C1_3 bot let go of W + run and pressed Space in the same frame) made 47's x / z NaN on
    // the 2nd frame (y kept, then he fell through the world), or with small garbage stopped the slide dead. Now the Std_Pose
    // slot keeps its own, analysed data (STD_SAVE) and only its handle becomes the sneak / crouch idle's, as the turn slots
    // below get it while sneaking. (2026-11-30 notes said writing only the handle "changed nothing on screen" and the whole
    // slot was copied; Q42 measured the handle + STD_SAVE way: +0x945 plays Sneak_Ambient through a reload as before and the
    // pose read by test_crouch_turn is the same number for number - tasks/notes/q42-sneak-nan.md.)
    if c.hero == hero && STD_SWAP {
        let d = (hero + SLOT_STD) as *mut u8;
        let save = core::ptr::addr_of!(STD_SAVE) as *const u8;
        let idle = rd32((hero + SLOT_SNEAK_AMB) as *const u8);
        if sneaking && STD_SANE {
            let mut same = rd32(d) == idle;
            for i in 4..12 { if *d.add(i) != *save.add(i) { same = false; break; } }
            if !same && idle != 0 {
                for i in 0..SLOT_LEN { *d.add(i) = *save.add(i); }
                (d as *mut u32).write_unaligned(idle);
                let dbg = core::ptr::addr_of_mut!(c47turn_clips) as *mut u32; *dbg.add(6) = (*dbg.add(6)).wrapping_add(1);
            }
        } else {
            let src = if sneaking { (hero + SLOT_SNEAK_AMB) as *const u8 } else { save };
            let mut same = true;
            for i in 0..12 { if *d.add(i) != *src.add(i) { same = false; break; } }
            if !same && rd32(src) != 0 {
                for i in 0..SLOT_LEN { *d.add(i) = *src.add(i); }
                let dbg = core::ptr::addr_of_mut!(c47turn_clips) as *mut u32; *dbg.add(6) = (*dbg.add(6)).wrapping_add(1);
            }
        }
    }
    let std = if c.hero == hero && STD_SWAP { core::ptr::addr_of!(STD_SAVE) as *const u8 } else { std };   // the real one
    // SteadyHead=0 (owner 020: "strange for 47 to turn on a dime" - the standing pose spun round with no steps): standing
    // he plays his own turn clips again (TURN_SAVE); the sneak turns below still apply.
    let steady = HEAD_ON || camera::fp_look_down(hero);                // looking down in first person: no turn clip (camera.rs)
    for (k, t) in SLOT_TURN.into_iter().enumerate() {
        let d = (hero + t) as *mut u8;
        let h = rd32(d);
        if h == 0 { return; }
        let st_h = if c.sneak_turn[k] != 0 { c.sneak_turn[k] } else { c.sneak_amb };
        let own = c.hero == hero && ORIG_TURN[k] != 0 && h == ORIG_TURN[k];
        if sneaking {
            if h == st_h { continue; }
            if h != c.std && h != c.sneak_amb && h != c.sneak_turn[0] && h != c.sneak_turn[1] && !own { continue; }   // crouch's
            if h != c.std { for i in 0..SLOT_LEN { *d.add(i) = *std.add(i); } }   // a full standing slot first
            (d as *mut u32).write_unaligned(st_h);
            let dbg = core::ptr::addr_of_mut!(c47turn_clips) as *mut u32; *dbg.add(3) = (*dbg.add(3)).wrapping_add(1);
            continue;
        }
        if !steady {
            if c.hero == hero && !own && (h == c.std || h == c.sneak_amb || h == c.sneak_turn[0] || h == c.sneak_turn[1]) {
                let ts = (core::ptr::addr_of!(TURN_SAVE) as *const u8).add(k * SLOT_LEN);
                for i in 0..SLOT_LEN { *d.add(i) = *ts.add(i); }
            }
            continue;
        }
        if !HEAD_ON && !own && h != c.std && h != c.sneak_amb && h != c.sneak_turn[0] && h != c.sneak_turn[1] { continue; }   // crouch's (Ctrl)
        let mut same = true;
        for i in 0..12 { if *d.add(i) != *std.add(i) { same = false; break; } }
        if !same { for i in 0..SLOT_LEN { *d.add(i) = *std.add(i); } }
    }
}

/// Stub layout (data block first: FROZEN, FX, FZ):
///   mov eax,[esi] ; cmp eax,HERO_VTABLE ; jne orig          - player only
///   pushad ; push esi ; call head_fix ; add esp,4 ; popad   - SteadyHead
///   mov eax,[esi+0x2eda] ; mov edx,[esi+0x2ee2] ; or eax,edx ; add eax,eax ; jnz moving   - velocity x/z == +-0 ?
///   cmp byte [FROZEN],0 ; jne apply
///   mov eax,[ebp-0x24] ; mov [FX],eax ; mov eax,[ebp-0x1c] ; mov [FZ],eax ; mov byte [FROZEN],1
/// apply: mov eax,[FX] ; mov [ebp-0x24],eax ; mov eax,[FZ] ; mov [ebp-0x1c],eax ; jmp orig
/// moving: mov byte [FROZEN],0
/// orig: (the 9 original bytes) ; jmp BACK
unsafe fn build(mem: *mut u8, dlc: usize) -> usize {
    let frozen = mem as usize; let fx = frozen + 4; let fz = frozen + 8;
    STUB_MEM = frozen;
    let code_at = frozen + 16;
    let mut c = Code { b: [0; 384], n: 0 };
    c.put(&[0x8b, 0x06, 0x3d]); c.u32(rb(HERO_VTABLE, PREF_BASE, dlc));
    c.put(&[0x0f, 0x85]); let j_orig1 = c.n; c.u32(0);
    c.put(&[0x60, 0x56, 0xb8]); c.u32(head_fix as usize);                 // pushad ; push esi ; mov eax,head_fix
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);                         // call eax ; add esp,4 ; popad
    c.put(&[0x8b, 0x86, 0xda, 0x2e, 0, 0, 0x8b, 0x96, 0xe2, 0x2e, 0, 0, 0x09, 0xd0, 0x01, 0xc0]);
    c.put(&[0x0f, 0x85]); let j_moving = c.n; c.u32(0);
    c.put(&[0x80, 0x3d]); c.u32(frozen); c.put(&[0x00]);
    c.put(&[0x0f, 0x85]); let j_apply = c.n; c.u32(0);
    c.put(&[0x8b, 0x45, 0xdc, 0xa3]); c.u32(fx);
    c.put(&[0x8b, 0x45, 0xe4, 0xa3]); c.u32(fz);
    c.put(&[0xc6, 0x05]); c.u32(frozen); c.put(&[0x01]);
    let apply = c.n;
    c.put(&[0xa1]); c.u32(fx); c.put(&[0x89, 0x45, 0xdc]);
    c.put(&[0xa1]); c.u32(fz); c.put(&[0x89, 0x45, 0xe4]);
    c.put(&[0xe9]); let j_orig2 = c.n; c.u32(0);
    let moving = c.n;
    c.put(&[0xc6, 0x05]); c.u32(frozen); c.put(&[0x00]);
    let orig = c.n;
    c.put(&ORIG);
    c.put(&[0xe9]); let j_back = c.n; c.u32(0);
    c.rel(j_orig1, orig); c.rel(j_moving, moving); c.rel(j_apply, apply); c.rel(j_orig2, orig);
    let back = rb(BACK, PREF_BASE, dlc);
    let v = back as i32 - (code_at + j_back + 4) as i32;
    c.b[j_back..j_back + 4].copy_from_slice(&v.to_le_bytes());
    for i in 0..16 { *mem.add(i) = 0; }
    for i in 0..c.n { *mem.add(16 + i) = c.b[i]; }
    code_at
}

// ---------------------------------------------------------------- Sprint: the run key as a modifier
// 47's input handler (HitmanDlc ~0xfdf0c80, reads the key actions by name every input frame) clears his movement
// state word [hero+0x3034] and ORs in: Run 0x10002 (2 = run; walk forward 1 instead while byte +0x77a is set),
// WalkForward 1, RunBackward 6, WalkBackward 5 (1|4), WalkLeft 8, WalkRight 0x10, TurnLeft/Right 0x20/0x40.
// The animation / direction picker (0xfdeae00) then tests bit 1 (walk forward/back) BEFORE bit 2 (run), and for run
// + left/right it plays Run*Str*Left/Right (slots +0x18f9 / +0x199d) but still adds "forward" to the strafe
// direction. Measured stock (scratch/fp_probe7.py, C1_4): run alone = run forward 573 cm/s; W+run = walk 152; S+run
// = walk back; A+run = run diagonally (44 deg) 541; while dragging a body (bit 0x200000) A+run = 560 cm/s with the
// body sliding along at 267 (the playtest bug; scratch/drag_probe.py), run alone drops the body.
// Fix, just after the handler's last write (0xfdf118b, before "no movement bit -> standing 0x100"):
//   dragging: run bits cleared - drag speed whatever the run key does, the body stays in hand;
//   run + forward / back: walk bit cleared -> Run / Run*Backward (back keeps bit 4); diagonals keep bit 8 / 0x10;
//   run + left / right only: RUN_SIDE set -> the picker hook (0xfdeb148, the run branch's "dir -= forward row")
//     skips the forward part: a straight sideways run;
//   run alone: nothing (SprintModifier=1, the modern way; 0 = stock input apart from the drag fix).
const IN_SITE: usize = 0x0fdf_118b;                   // mov eax,[esi+0x3034]
const IN_ORIG: [u8; 6] = [0x8b, 0x86, 0x34, 0x30, 0x00, 0x00];
const RUNDIR_SITE: usize = 0x0fde_b148;               // mov ecx,[ebp+0x10] ; mov edx,[ebp+8]
const RUNDIR_ORIG: [u8; 6] = [0x8b, 0x4d, 0x10, 0x8b, 0x55, 0x08];
const RUNDIR_SKIP: usize = 0x0fde_b17c;               // after the "dir -= forward" block
static mut SPRINT_MOD: bool = true;
static mut RUN_RATE_FIX: bool = true;                 // test switch (env-free: ini [Move] RunRateFix, default 1)
static mut RUN_SIDE: u32 = 0;
static mut DRAG_BREAK: u32 = 10;                      // ini [Move] SprintBreaksDrag: frames of run held while dragging (0 = off)
static mut DRAG_RUN: u32 = 0;
/// Exported for tests: [0] state word before, [1] after the fix, [2] RUN_SIDE, [3] input frames seen.
#[no_mangle]
pub static mut c47turn_sprint: [u32; 4] = [0; 4];

unsafe extern "C" fn sprint_fix(hero: usize) {
    let p = (hero + 0x3034) as *mut u32;
    let mut st = p.read_unaligned();
    let dbg = core::ptr::addr_of_mut!(c47turn_sprint) as *mut u32;
    *dbg = st; *dbg.add(3) = (*dbg.add(3)).wrapping_add(1);
    RUN_SIDE = 0;
    let rel = camera::rel_keys(st);                                  // unlocked camera: keys -> forward + a heading
    if rel != st { st = rel; p.write_unaligned(st); }
    if st & 2 == 0 { DRAG_RUN = 0; }
    if st & 2 != 0 {
        if st & 0x20_0000 != 0 && DRAG_BREAK > 0 && { DRAG_RUN += 1; DRAG_RUN >= DRAG_BREAK } {
            // playtest 007: "hold sprint should break out of dragging a body": the run key held DRAG_BREAK frames
            // while dragging lets go (hero vfunc 0x934(0), as the drag key's drop) and 47 runs from the next frame
            DRAG_RUN = 0;
            let toggle: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(rd32((rd32(hero as *const u8) + 0x934) as *const u8));
            toggle(hero, 0);
            let d = core::ptr::addr_of_mut!(c47turn_drag) as *mut u32;
            *d.add(6) = (*d.add(6)).wrapping_add(1);
            st = p.read_unaligned();                                 // the drop cleared the drag bits
        } else if st & 0x20_0000 != 0 {                              // dragging a body: never run
            st &= !0x1_0002;
        } else if st & 0x1d == 0 {                                   // run key alone
            if SPRINT_MOD { st &= !0x1_0002; }
        } else if SPRINT_MOD {
            if st & 0x5 == 0 { RUN_SIDE = 1; }                       // left / right only: straight sideways
            st &= !1;                                                // run wins over walk (back keeps bit 4)
        }
        p.write_unaligned(st);
    }
    *dbg.add(1) = st; *dbg.add(2) = RUN_SIDE;
    if SPRINT_MOD { run_clips(hero, st); }
    if WALK_DIRS || SNEAK_HC { walk_clips(hero, st); }
    camera::orbit_input(hero);                                       // unlocked camera mode (camera.rs)
    drag_key(hero);
}

// ---------------------------------------------------------------- Drag key (playtest 004: "B = drag a nearby body")
// c47menu (keys.rs, DragKey = B) counts presses in its export c47menu_keys[0]; here, on the game thread, each new
// press toggles a drag: dragging (state 0x600000) -> hero vfunc 0x934(0) lets go (0xfddec70: clears the bits,
// MSG_DRAGEND); else the nearest dead body within DRAG_REACH of 47 -> vfunc 0x934(body) (MSG_DRAGSTART, 47's drag state
// 0x200000 - what the action list's "drag" entry ends in: message [hero+0x971] -> vfunc 0x934, ZT1Obj handler).
// Bodies: the scripted characters' track-link objects (vtable 0x0feca998) in ZSysMem's object table ([sysmem+0xd]),
// dead = [obj+0x76e] == 1 (the IsDeadBody native 0xfdfe840 tests exactly that), position = [[obj+0x44]+8].
// (scratch/mv_drag_call.py: vfunc 0x934(track-link object) and (its geometry) both drag - the body follows 47.)
const TLO_VTABLE: usize = 0x0feca998;
const DRAG_REACH: f32 = 160.0;                                 // cm, 47 to the body's root, horizontally
static mut MENU_KEYS: usize = 0;
static mut KEYS_TRIES: u32 = 0;
static mut DRAG_SEEN: u32 = 0;
static mut SYSMEM_VAR: usize = 0;
/// Exported for tests: [0] drag presses handled, [1] drags started, [2] drops, [3] presses with no body in reach,
/// [4] bodies looked at (dead, last press), [5] distance of the body taken (f32 cm), [6] drags let go by holding run.
#[no_mangle]
pub static mut c47turn_drag: [u32; 8] = [0; 8];

unsafe fn drag_key(hero: usize) {
    if MENU_KEYS == 0 {
        KEYS_TRIES = KEYS_TRIES.wrapping_add(1);
        if KEYS_TRIES % 120 == 1 { MENU_KEYS = export(module(b"c47menu.asi"), b"c47menu_keys"); }
        if MENU_KEYS == 0 { return; }
        DRAG_SEEN = rd32(MENU_KEYS as *const u8);
    }
    let n = rd32(MENU_KEYS as *const u8);
    if n == DRAG_SEEN { return; }
    DRAG_SEEN = n;
    let d = core::ptr::addr_of_mut!(c47turn_drag) as *mut u32;
    *d = (*d).wrapping_add(1);
    let toggle: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(rd32((rd32(hero as *const u8) + 0x934) as *const u8));
    let st = rd32((hero + 0x3034) as *const u8);
    if st & 0x60_0000 != 0 { toggle(hero, 0); *d.add(2) = (*d.add(2)).wrapping_add(1); return; }
    if st & (STRANGLE | 0x2000) != 0 { return; }                     // strangling / falling
    let body = nearest_body(hero);
    if body.0 == 0 { *d.add(3) = (*d.add(3)).wrapping_add(1); return; }
    *d.add(5) = body.1.to_bits();
    toggle(hero, body.0);
    *d.add(1) = (*d.add(1)).wrapping_add(1);
}

/// A character's world x, z: vfunc 0x190(&matrix, &pos) as c47menu's sedative::world_spot reads it; his group's +8 is
/// his spot inside its PARENT group (C1_4's men under CenterRoom, ~22 m off; Antigravity 12-25), only the fallback.
unsafe fn world_xz(p: usize) -> Option<(f32, f32)> {
    let good = |x: f32, z: f32| x.is_finite() && z.is_finite() && x.abs() < 1.0e7 && z.abs() < 1.0e7;
    let vt = rd32(p as *const u8) as usize;
    if readable(vt + 0x190, 4) {
        let f = rd32((vt + 0x190) as *const u8) as usize;
        if f >= 0x10000 {
            let (mut m, mut q) = ([0u8; 52], [0f32; 4]);
            let get: unsafe extern "thiscall" fn(usize, *mut u8, *mut f32) = core::mem::transmute(f);
            get(p, m.as_mut_ptr(), q.as_mut_ptr());
            if good(q[0], q[2]) { return Some((q[0], q[2])); }
        }
    }
    let g = rd32((p + 0x44) as *const u8) as usize;
    if !readable(g + 8, 12) { return None; }
    let gp = (g + 8) as *const f32;
    let (x, z) = (gp.read_unaligned(), gp.add(2).read_unaligned());
    if good(x, z) { Some((x, z)) } else { None }
}

/// The nearest dead scripted character within DRAG_REACH (0 = none) and its distance.
unsafe fn nearest_body(hero: usize) -> (usize, f32) {
    if SYSMEM_VAR == 0 { SYSMEM_VAR = export(module(b"globals.dll"), b"?g_pSysMem@@3PAVZSysMem@@A"); }
    if SYSMEM_VAR == 0 || GC_DLC == 0 { return (0, 0.0); }
    let sm = rd32(SYSMEM_VAR as *const u8) as usize;
    if !readable(sm, 0x11) { return (0, 0.0); }
    let table = rd32((sm + 0xd) as *const u8) as usize;
    if !readable(table, 0x40000 * 4) { return (0, 0.0); }
    let vt = rb(TLO_VTABLE, PREF_BASE, GC_DLC);
    let hp = (hero + 0x8e8) as *const f32;
    let (hx, hz) = (hp.read_unaligned(), hp.add(2).read_unaligned());
    let (mut best, mut best_d, mut seen) = (0usize, DRAG_REACH, 0u32);
    // object pointers cluster in a few heap regions: one VirtualQuery per region, not per object
    let (mut rb, mut re) = (0usize, 0usize);
    for i in 0..0x40000usize {
        let p = rd32((table + 4 * i) as *const u8) as usize;
        if p < 0x10000 || p == 0xffff_ffff { continue; }
        if !(p >= rb && p + 0x780 <= re) {
            if VQ == 0 { return (0, 0.0); }
            let f: unsafe extern "system" fn(usize, *mut u32, usize) -> usize = core::mem::transmute(VQ);
            let mut m = [0u32; 7];
            if f(p, m.as_mut_ptr(), 28) == 0 { continue; }
            let (base, size, state, prot) = (m[0] as usize, m[3] as usize, m[4], m[5]);
            if !(state == 0x1000 && prot & 0x101 == 0 && prot & 0xee != 0) { rb = 0; re = 0; continue; }
            rb = base; re = base + size;
            if p + 0x780 > re { continue; }
        }
        // the dead flag is ONE byte (c47menu reads it so; the old 32-bit read missed a body whose next bytes were set)
        if rd32(p as *const u8) as usize != vt || *((p + 0x76e) as *const u8) != 1 { continue; }
        seen += 1;
        let (bx, bz) = match world_xz(p) { Some(v) => v, None => continue };
        let (dx, dz) = (bx - hx, bz - hz);
        let dist = sqrt(dx * dx + dz * dz);
        if dist < best_d { best = p; best_d = dist; }
    }
    *(core::ptr::addr_of_mut!(c47turn_drag) as *mut u32).add(4) = seen;
    (best, best_d)
}


/// A slot caches its clip's data next to the handle (scratch/mv_slot_dump.py): +0x24 = last - first frame,
/// +0x28/+0x2c/+0x30 = the record's root motion (rec +0x70), +0x34 / +0x3c doubles that scale with it. Swapping
/// only the handle played the RR clip at the stock clip's speed and direction, so: the stock slot (saved at the
/// lookup) with the RR clip's handle, frames and root motion, the two doubles scaled by the root-motion ratio.
unsafe fn swap_slot(hero: usize, k: usize, h: u32) {
    let off = SWAP_SLOTS[k];
    if h == 0 { return; }
    let p = (hero + off) as *mut u8;
    let save = (core::ptr::addr_of!(RUN_SAVE) as *const u8).add(k * SLOT_LEN);
    if rd32(p) == h {
        // the minigun in hand wants the stock slot as it was: a stock side clip paced in place (below) gets its data back
        if HEAVY_NOW && h == rd32(save)
            && ((p as usize + 0x1c) as *const f64).read_unaligned() != ((save as usize + 0x1c) as *const f64).read_unaligned() {
            for i in 0..SLOT_LEN { *p.add(i) = *save.add(i); }
            return;
        }
        // the stock clip was never swapped out (it sits there from the level load): pace it once (StrafeLeftPace / Right)
        if (k == 5 || k == 6) && STRAFE_PACE[k - 5] != 100 && !HEAVY_NOW && h == rd32(save)
            && ((p as usize + 0x1c) as *const f64).read_unaligned() == ((save as usize + 0x1c) as *const f64).read_unaligned() {
            let d = (p as usize + 0x1c) as *mut f64; d.write_unaligned(d.read_unaligned() * STRAFE_PACE[k - 5] as f64 / 100.0);
        }
        return;
    }
    for i in 0..SLOT_LEN { *p.add(i) = *save.add(i); }
    if h != rd32(save) && readable(h as usize, 0x84) {
        let r = h as usize;
        let rm = |q: usize| [((q + 0) as *const f32).read_unaligned(), ((q + 4) as *const f32).read_unaligned(),
                             ((q + 8) as *const f32).read_unaligned()];
        let len = |v: [f32; 3]| { let s = v[0] * v[0] + v[1] * v[1] + v[2] * v[2]; if s > 0.0 { sqrt(s) } else { 0.0 } };
        let new = rm(r + 0x70); let old = rm(p as usize + 0x28);
        (p as *mut u32).write_unaligned(h);
        ((p as usize + 0x24) as *mut u32).write_unaligned(rd32((r + 0x64) as *const u8).wrapping_sub(rd32((r + 0x60) as *const u8)));
        for i in 0..3 { ((p as usize + 0x28 + 4 * i) as *mut f32).write_unaligned(new[i]); }
        let (ln, lo) = (len(new), len(old));
        // +0x1c (double) = root motion per clip frame: the picker (0xfdeae00) scales 47's move vector to it
        // (0xfe76e80) - stock Run_Backward 146.2 / 25 = 5.85 = his 175 cm/s. Left at the stock value, the RR clips
        // (RR_Run_Backward 214.8 cm / 16 frames) moved at the back-pedal's speed and their legs played at about
        // half rate (playtest 004: "sprint-backwards animations play too slowly").
        let fr = rd32((r + 0x64) as *const u8).wrapping_sub(rd32((r + 0x60) as *const u8));
        if fr > 0 && fr < 2000 && ln > 1.0 && RUN_RATE_FIX {
            ((p as usize + 0x1c) as *mut f64).write_unaligned(ln as f64 / fr as f64);
        }
        if lo > 1.0 {
            for o in [0x34usize, 0x3c] {
                let d = (p as usize + o) as *mut f64; d.write_unaligned(d.read_unaligned() * (ln / lo) as f64);
            }
        }
        // The rest of the slot is the engine's step analysis of the STOCK clip: hero vfunc 0x80c (0xfddc320, the
        // set-up's per-slot pass, thiscall (slot, 1), ret 8) samples the clip in slot+0 and fills both step lengths
        // (+0x34 / +0x3c), the plant points (+0x44.., +0x68.., +0x98..), the speed (+0x1c) and the root motion. Left
        // stale, the engine planned the feet for the stock clip: Contracts' side steps slid (owner 021: "strafe-right
        // looks broken; strafe-left may slide"). [Move] SlotRecalc=1 runs the engine's own pass on the RR clip.
        // Only the walk side steps (k 5 / 6): on the forward slot's 45-degree walks the pass made the feet slide more
        // (test_walk_feet --ported diagonal 95 % 0.41 -> 1.08 cm a frame), so the others keep the scaled stock data.
        if SLOT_RECALC && (k == 5 || k == 6) {
            let f: extern "thiscall" fn(usize, *mut u8, u32) -> u32 = core::mem::transmute(
                ((hero as *const usize).read_unaligned() as *const usize).add(0x80c / 4).read_unaligned());
            f(hero, p, 1);
            SLOT_RECALCS = SLOT_RECALCS.wrapping_add(1);
        }
        // [Move] SideStepSpeed: percent of the side-step's own speed (the legs play at it too, so the feet stay put)
        if (k == 5 || k == 6) && SIDE_SPEED != 100 && CLIPS.side_step.contains(&h) {
            let d = (p as usize + 0x1c) as *mut f64; d.write_unaligned(d.read_unaligned() * SIDE_SPEED as f64 / 100.0);
        }
        // [Move] SneakPace: Contracts' sneak at Contracts' pace (after the recalc, which rewrites +0x1c)
        if k >= 7 && SNEAK_PACE != 100 {
            let d = (p as usize + 0x1c) as *mut f64; d.write_unaligned(d.read_unaligned() * SNEAK_PACE as f64 / 100.0);
        }
    }
    // [Move] StrafeLeftPace / StrafeRightPace: the walk side slots at the pace asked for, whichever clip plays there
    // (C47's Walk_Left / Walk_Right included: stock 135 / 114 cm/s in game, Contracts 129) - not the side-step
    if (k == 5 || k == 6) && STRAFE_PACE[k - 5] != 100 && !HEAVY_NOW && !CLIPS.side_step.contains(&h) {
        let d = (p as usize + 0x1c) as *mut f64; d.write_unaligned(d.read_unaligned() * STRAFE_PACE[k - 5] as f64 / 100.0);
    }
    let dbg = core::ptr::addr_of_mut!(c47turn_clips) as *mut u32;
    *dbg.add(4) = (*dbg.add(4)).wrapping_add(1);
    if off == SLOT_RUN_BACK { *dbg.add(5) = h; }
}

/// Omnidirectional sprint (playtest 003): with the Contracts run clips in the level (tools/anm_crouch_port.py), the
/// picker's run slots play them - run + back = RR_Run_Backward (C47's own is the 141 cm/s back-pedal), run + back +
/// left / right = RR_Run_Back45_* (the picker moves 47 back + sideways there), run + left / right alone (straight, the
/// RUN_SIDE skip) = RR_Run_Strafe_* (C47's Run*Str* clips run 45 deg forward; they stay for forward diagonals).
/// Anything else puts the stock handles back. Writes only when the handle changes.
/// Put clip `h` into the slot SWAP_SLOTS[k] of 47 (0 = leave it; the stock handle = the saved stock slot back).
unsafe fn run_clips(hero: usize, st: u32) {
    let c = clips(hero);
    if c.hero != hero { return; }
    let run = st & 2 != 0 && st & 0x20_0000 == 0;
    let back = if !run || st & 4 == 0 { c.orig_back }
        else if st & 8 != 0 && c.run_back45[0] != 0 { c.run_back45[0] }
        else if st & 0x10 != 0 && c.run_back45[1] != 0 { c.run_back45[1] }
        else if st & 0x18 == 0 && c.run_back != 0 { c.run_back }
        else { c.orig_back };
    swap_slot(hero, 0, back);
    for k in 0..2 {
        let side = if run && RUN_SIDE != 0 && c.run_strafe[k] != 0 { c.run_strafe[k] } else { c.orig_side[k] };
        swap_slot(hero, 1 + k, side);
    }
}

/// Contracts walk in 8 directions ([Move] WalkDirections; tasks/notes/contracts-walk.md): C47's picker gives walking
/// only 4 slots and, for W+A / W+D, plays Walk_Forward while the move vector goes 45 degrees sideways (hips and chest
/// face ahead, the legs slide). With Contracts' walks ported (anm_crouch_port: RR_Walk_*), while walking (no run, no
/// drag) the forward slot plays RR_Walk_Fwd45_* for W+A / W+D, the back slot RR_Walk_Back45_* for S+A / S+D and
/// RR_Walk_Backward for S (a real walk back, not the back-pedal), the side slots Contracts' straight strafes (hips
/// turned all the way; 149 cm a cycle against C47's 115 - the owner kept Contracts' speed). Stock handles otherwise.
unsafe fn walk_clips(hero: usize, st: u32) {
    let c = clips(hero);
    if c.hero != hero { return; }
    if !WALK_DIRS { sneak_clips(hero, c, st); return; }
    let walk = st & 2 == 0 && st & 0x20_0000 == 0;
    let (l, r) = (st & 8 != 0, st & 0x10 != 0);
    // the minigun in hand: C47's own straight walks (HeavyWalk), diagonals as HeavyDiagonal says
    let heavy = HEAVY_WALK && heavy_in_hand(hero);
    let hd = core::ptr::addr_of_mut!(c47turn_heavy) as *mut u32;
    if heavy { *hd = (*hd).wrapping_add(1); }
    *hd.add(1) = heavy as u32;
    HEAVY_NOW = heavy;
    let diag = !heavy || HEAVY_DIAG;
    let pick = |h: u32, stock: u32| if h != 0 { h } else { stock };
    let fwd = if !walk || st & 1 == 0 { c.orig_walk[0] }
        else if l && diag { pick(c.walk_fwd45[0], c.orig_walk[0]) }
        else if r && diag { pick(c.walk_fwd45[1], c.orig_walk[0]) }
        else { c.orig_walk[0] };
    swap_slot(hero, 3, fwd);
    let back = if !walk || st & 4 == 0 { c.orig_walk[1] }
        else if l && diag { pick(c.walk_back45[0], c.orig_walk[1]) }
        else if r && diag { pick(c.walk_back45[1], c.orig_walk[1]) }
        else if heavy { c.orig_walk[1] }
        else { pick(c.walk_back, c.orig_walk[1]) };
    swap_slot(hero, 4, back);
    // A / D alone: Contracts' strafe left; strafe right = that one mirrored (owner 023: "the strafe left animation is
    // already looking pretty good. So when it comes to strafe right, use that as a baseline"; tools/anm_mirror.py,
    // [Move] StrafeRight=1; 0 = Contracts' own strafe right). [Move] SideStep=1: the generated side-step both ways
    // (owner 022 "a little hop with both legs"; tools/anm_sidestep.py + sidestep.rs) - off by default since 023.
    // [Move] StrafeLeftClip / StrafeRightClip (WALK_SRC): 0 = C47's Walk_Left / Walk_Right, 1 = Contracts', 2 = mirror,
    // 3 (right only) = C47's own Walk_Right started on the other foot (RR_Walk_Right_Shift): the stock one is Walk_Left
    // mirrored frame for frame, so the engine's step analysis holds its leading foot ~15 frames late and the clip drags
    // it back at ~2x the ground speed meanwhile, whatever the pace (test_walk_feet strafe_r, the same with no plugins)
    let side = |k: usize| if SIDE_STEP && c.side_step[k] != 0 { c.side_step[k] }
        else if WALK_SRC[k] == 0 { c.orig_walk[2 + k] }
        else if k == 1 && WALK_SRC[k] == 3 { if c.wr_shift != 0 { c.wr_shift } else { c.orig_walk[3] } }
        else if k == 1 && WALK_SRC[k] == 2 && c.strafe_mir != 0 { c.strafe_mir }
        else { pick(c.walk_strafe[k], c.orig_walk[2 + k]) };
    for k in 0..2 { swap_slot(hero, 5 + k, if walk && !heavy { side(k) } else { c.orig_walk[2 + k] }); }
    HEAVY_NOW = false;
    sneak_clips(hero, c, st);
}

/// Sneak slots (contracts-walk stage 3). Crouching (c47menu crouch.rs: Ctrl held, RR_Crouch_Ambient in +0x1001):
/// W+A / W+D put RR_Crouch_Fwd45_* and S+A / S+D RR_Crouch_Back45_* in the sneak forward / back slot, the handle
/// only, as crouch.rs does (its straight clips keep the stock sneak slots' data; the diagonals match them), and the
/// straight crouch clip goes back when the diagonal ends - crouch.rs puts the sneak handles back only where it finds
/// its own. Not crouching: with [Move] ContractsSneak the sneak slots play Contracts' sneak in 8 directions (the full
/// slot swap, Contracts' speeds); otherwise the stock sneak clips (also clears a crouch diagonal left behind when Ctrl
/// was let go during one).
unsafe fn sneak_clips(hero: usize, c: &Clips, st: u32) {
    sneak_pick(hero, c, st);
    crouch_slots(hero, c);
}

static mut CROUCH_DATA: bool = true;                   // [Move] CrouchClipData (missing = 1, coordinator 2026-12-10): crouch_slots
static mut CROUCH_SPEED: u32 = 100;                     // [Move] CrouchSpeed: percent of the crouch clips' own speed
static mut CROUCH_STEPS: bool = false;                 // [Move] CrouchSteps (default 0 = off, experimental): scale the slot's step lengths with the crouch clip (legs at the clip's rate; fewer pops, more planted-toe slide)
static mut CROUCH_PASS: bool = false;                  // [Move] CrouchStepPass (test switch): engine step analysis on crouch slots
static mut CROUCH_FIXED: [u32; 4] = [0; 4];              // crouch clip each sneak slot was last fixed up for (0 = none)
static mut CROUCH_REL_SWAP: bool = true;                // [Move] CrouchReleaseSwap (test switch, missing = 1; 0 = the old release, tests/mutate.py)

/// Crouch slot data (owner 020 item 4: "harsh loop reset", "diagonals point one foot down"). c47menu crouch.rs (and the
/// crouch diagonals above) put only an RR_Crouch_* HANDLE in the sneak slots; the slot kept the stock sneak clip's
/// frame count (45 for all four, the crouch clips have 46 / 48 / 41 / 43: the loop cut or ran past the clip), root
/// motion and step analysis. While a crouch clip is in a slot: its frames and root motion and, with [Move] SlotRecalc,
/// the engine's own step analysis (hero vfunc 0x80c, as swap_slot). When the stock handle is back: the stock slot as
/// saved at the lookup.
unsafe fn crouch_slots(hero: usize, c: &Clips) {
    if !CROUCH_DATA { return; }
    for k in 0..4 {
        let p = (hero + SLOT_SNEAK[k]) as *mut u8;
        let h = rd32(p);
        let crouch = h != 0 && (c.crouch[1..].contains(&h) || c.crouch_strafe.contains(&h));
        if crouch && h != CROUCH_FIXED[k] && readable(h as usize, 0x84) {
            let r = h as usize;
            if CROUCH_PASS {                                  // the engine's step analysis first (then ours on top)
                let f: extern "thiscall" fn(usize, *mut u8, u32) -> u32 = core::mem::transmute(
                    ((hero as *const usize).read_unaligned() as *const usize).add(0x80c / 4).read_unaligned());
                f(hero, p, 1);
            }
            ((p as usize + 0x24) as *mut u32).write_unaligned(rd32((r + 0x64) as *const u8).wrapping_sub(rd32((r + 0x60) as *const u8)));
            let old = [0usize, 4, 8].map(|o| ((p as usize + 0x28 + o) as *const f32).read_unaligned());
            for i in 0..3 { ((p as usize + 0x28 + 4 * i) as *mut u32).write_unaligned(rd32((r + 0x70 + 4 * i) as *const u8)); }
            // +0x34 / +0x3c (doubles) = the step lengths the engine syncs the legs to the ground with: they scale with the
            // root motion (swap_slot). They kept the stock sneak's (108 cm a cycle), so the body moved at the crouch
            // clip's pace while the legs played ~1.5x too slow (cycle 2.4 s against the clip's 1.5 s: feet slid).
            if CROUCH_STEPS {
                let nw = [0usize, 4, 8].map(|o| ((r + 0x70 + o) as *const f32).read_unaligned());
                let (ln, lo) = (sqrt(nw[0] * nw[0] + nw[1] * nw[1] + nw[2] * nw[2]), sqrt(old[0] * old[0] + old[1] * old[1] + old[2] * old[2]));
                if lo > 1.0 && ln > 1.0 {
                    for o in [0x34usize, 0x3c] { let d = (p as usize + o) as *mut f64; d.write_unaligned(d.read_unaligned() * (ln / lo) as f64); }
                }
            }
            // +0x1c = root motion per clip frame (as swap_slot's RUN_RATE_FIX): the engine moves him at +0x1c a frame and
            // plays the legs at that speed over the root motion, so a stale stock value made the crouch legs run 57 %
            // fast (or slide, with the stock root motion): now the ground speed is the clip's own (Contracts' crouch).
            let fr = rd32((r + 0x64) as *const u8).wrapping_sub(rd32((r + 0x60) as *const u8));
            let rm = [0usize, 4, 8].map(|o| ((r + 0x70 + o) as *const f32).read_unaligned());
            let ln = sqrt(rm[0] * rm[0] + rm[1] * rm[1] + rm[2] * rm[2]);
            // [Move] CrouchSpeed percent of the clip's own speed (100 = Contracts' ~46 cm/s forward; the legs play at the
            // same rate, so the feet still match the ground at any value)
            if fr > 0 && fr < 2000 && ln > 1.0 { ((p as usize + 0x1c) as *mut f64).write_unaligned(ln as f64 / fr as f64 * CROUCH_SPEED as f64 / 100.0); }
            CROUCH_FIXED[k] = h;
            SLOT_RECALCS = SLOT_RECALCS.wrapping_add(1);
        } else if !crouch && CROUCH_FIXED[k] != 0 {
            // Ctrl let go: the slot still holds the crouch clip's frames, root motion and +0x1c under whatever handle
            // crouch.rs put back (CrouchSlotData=0: the handle only). The stock image always comes back, then the clip
            // now in the slot is swapped in with its own data. Restoring only when the stock handle came back left a
            // Space sneak (Contracts' RR_Sneak_Forward, whose handle swap_slot found already in place and skipped)
            // on the crouch's data: ~37 instead of ~133 cm/s, the crouch's loop length (bughunt-c47turn #1).
            let save = (core::ptr::addr_of!(RUN_SAVE) as *const u8).add((7 + k) * SLOT_LEN);
            let stock = rd32(save);
            if h == stock || (CROUCH_REL_SWAP && h != 0) { for i in 0..SLOT_LEN { *p.add(i) = *save.add(i); } }
            CROUCH_FIXED[k] = 0;
            if CROUCH_REL_SWAP && h != 0 && h != stock { swap_slot(hero, 7 + k, h); }
        }
    }
}

unsafe fn sneak_pick(hero: usize, c: &Clips, st: u32) {
    let (l, r) = (st & 8 != 0, st & 0x10 != 0);
    let (f, b) = (st & 1 != 0, st & 4 != 0);
    let cr = &c.crouch;
    if cr[0] != 0 && rd32((hero + SLOT_SNEAK_AMB) as *const u8) == cr[0] {
        if !WALK_DIRS { return; }
        for (k, (straight, diag)) in [(cr[1], [cr[3], cr[4]]), (cr[2], [cr[5], cr[6]])].iter().enumerate() {
            let p = (hero + SLOT_SNEAK[k]) as *mut u32;
            let now = p.read_unaligned();
            if straight == &0 || (now != *straight && now != diag[0] && now != diag[1]) { continue; }   // not crouch's
            let held = if k == 0 { f } else { b };
            let want = if held && l && diag[0] != 0 { diag[0] } else if held && r && diag[1] != 0 { diag[1] } else { *straight };
            if now != want { p.write_unaligned(want); }
        }
        return;
    }
    let sneak = SNEAK_HC && st & SNEAK_BIT != 0 && st & 0x20_0000 == 0;
    let sn = &c.sneak;
    // [Move] Sneak*Clip (SNEAK_SRC, Clips.sneak order): 0 = C47's stock sneak for that slot, 1 = Contracts', 2 = mirror
    // (W+D only: Contracts' W+A sneak mirrored, owner 023 - the older [Move] SneakFwdRight=1)
    let pick = |i: usize, stock: u32| {
        let h = if SNEAK_SRC[i] == 2 && i == 5 && c.sneak_mir != 0 { c.sneak_mir } else { sn[i] };
        if sneak && SNEAK_SRC[i] != 0 && h != 0 { h } else { stock }
    };
    let fwd = if f && l { pick(4, c.orig_sneak[0]) } else if f && r { pick(5, c.orig_sneak[0]) }
              else { pick(0, c.orig_sneak[0]) };
    let back = if b && l { pick(6, c.orig_sneak[1]) } else if b && r { pick(7, c.orig_sneak[1]) }
               else { pick(1, c.orig_sneak[1]) };
    for (k, h) in [fwd, back, pick(2, c.orig_sneak[2]), pick(3, c.orig_sneak[3])].into_iter().enumerate() {
        swap_slot(hero, 7 + k, h);
    }
}

/// Input stub: mov eax,[esi] ; cmp eax,HERO ; jne orig ; pushad ; push esi ; call sprint_fix ; add esp,4 ; popad
/// orig: mov eax,[esi+0x3034] ; jmp back
unsafe fn build_input(mem: *mut u8, dlc: usize) -> usize {
    let code_at = mem as usize;
    let mut c = Code { b: [0; 384], n: 0 };
    c.put(&[0x8b, 0x06, 0x3d]); c.u32(rb(HERO_VTABLE, PREF_BASE, dlc));
    c.put(&[0x75, 0x00]); let j = c.n;
    c.put(&[0x60, 0x56, 0xb8]); c.u32(sprint_fix as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);
    c.b[j - 1] = (c.n - j) as u8;
    c.put(&IN_ORIG);
    c.put(&[0xe9]); let jb = c.n; c.u32(0);
    let v = (rb(IN_SITE + 6, PREF_BASE, dlc)) as i32 - (code_at + jb + 4) as i32;
    c.b[jb..jb + 4].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    code_at
}

/// Picker stub (eax is free here: the code after the block reloads it):
///   cmp dword [RUN_SIDE],0 ; je orig ; mov eax,[esi] ; cmp eax,HERO ; jne orig ; test byte [esi+0x3034],0x18 ;
///   je orig ; jmp SKIP
/// orig: (6 original bytes) ; jmp site+6
unsafe fn build_rundir(mem: *mut u8, dlc: usize) -> usize {
    let code_at = mem as usize;
    let mut c = Code { b: [0; 384], n: 0 };
    c.put(&[0x83, 0x3d]); c.u32(core::ptr::addr_of!(RUN_SIDE) as usize); c.put(&[0x00]);
    c.put(&[0x74, 0x00]); let j1 = c.n;
    c.put(&[0x8b, 0x06, 0x3d]); c.u32(rb(HERO_VTABLE, PREF_BASE, dlc));
    c.put(&[0x75, 0x00]); let j2 = c.n;
    c.put(&[0xf6, 0x86, 0x34, 0x30, 0x00, 0x00, 0x18]);
    c.put(&[0x74, 0x00]); let j3 = c.n;
    c.put(&[0xe9]); let js = c.n; c.u32(0);
    let orig = c.n;
    for j in [j1, j2, j3] { c.b[j - 1] = (orig - j) as u8; }
    c.put(&RUNDIR_ORIG);
    c.put(&[0xe9]); let jb = c.n; c.u32(0);
    let v = (rb(RUNDIR_SKIP, PREF_BASE, dlc)) as i32 - (code_at + js + 4) as i32;
    c.b[js..js + 4].copy_from_slice(&v.to_le_bytes());
    let v = (rb(RUNDIR_SITE + 6, PREF_BASE, dlc)) as i32 - (code_at + jb + 4) as i32;
    c.b[jb..jb + 4].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    code_at
}

/// `push imm32` whose immediate is an address in HitmanDlc (written at the preferred base): the bytes as they are in
/// memory when the DLL loaded at `dlc` (the loader's relocation added the difference).
fn reloc5(orig: &[u8; 5], dlc: usize) -> [u8; 5] {
    let a = rb(u32::from_le_bytes([orig[1], orig[2], orig[3], orig[4]]) as usize, PREF_BASE, dlc);
    let b = (a as u32).to_le_bytes();
    [orig[0], b[0], b[1], b[2], b[3]]
}

/// jmp site -> stub, the rest of the overwritten bytes NOPs (rel32 + NOPs first, the opcode last).
unsafe fn put_jmp(site: *mut u8, len: usize, stub: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    // startup-death-1224: through vprot::write_nofault (the plain write after VirtualProtect faulted in 4 menu starts of 57)
    let _ = vprot;
    let rel = (stub as i32 - (site as usize + 5) as i32).to_le_bytes();
    let mut b = [0x90u8; 16]; b[0] = 0xe9; b[1..5].copy_from_slice(&rel);
    if len > 16 || !vprot::write_nofault(site, &b[..len]) { return false; }
    if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, site, len); }
    true
}

/// Exported for tests: 1 = sprint hooks in, 0 = not (yet / switched off), -1 = unknown game version.
static mut SPRINT_STATE: i32 = 0;
#[no_mangle]
pub extern "system" fn c47turn_sprint_state() -> i32 { unsafe { SPRINT_STATE } }

unsafe fn sprint_install(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) {
    let a = (rb(IN_SITE, PREF_BASE, dlc)) as *mut u8; let b = (rb(RUNDIR_SITE, PREF_BASE, dlc)) as *mut u8;
    for i in 0..6 { if *a.add(i) != IN_ORIG[i] || *b.add(i) != RUNDIR_ORIG[i] { SPRINT_STATE = -1; return; } }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return; }
    let s1 = build_input(mem, dlc); let s2 = build_rundir(mem.add(0x200), dlc);
    if put_jmp(b, 6, s2, vprot, fic) && put_jmp(a, 6, s1, vprot, fic) { SPRINT_STATE = 1; }
}

// ---------------------------------------------------------------- Disguise: the change can't be skipped (first half)
// Taking clothes plays "Change_Clothes" (HitmanDlc 0xfdd97e0 / 0xfdd9ec0) and registers a callback at animation
// frame 60 (0xfdb2800(60.0, thunk)): the thunks 0xfdf2260 / 0xfdf2200 call 47's vfunc 0x954 / 0x95c = the suit swap.
// The input handler cancels the animation whenever a movement bit is set (0xfdf1320: state & 0x380007f and
// "Change_Clothes" playing -> stop it), so walking skipped the whole change. Now: the start sites clear a flag, the
// frame-60 thunks set it, and while it is clear the cancel check drops the movement bits instead (47 stands still
// until the swap); after the swap moving cancels as before - the pat-down half stays skippable.
const CL_START: [usize; 2] = [0x0fdd_9908, 0x0fdd_9f0f];       // push "Change_Clothes"
const CL_START_ORIG: [u8; 5] = [0x68, 0x30, 0x02, 0xef, 0x0f];
const CL_THUNK: [(usize, u32); 2] = [(0x0fdf_2260, 0x954), (0x0fdf_2200, 0x95c)];   // mov eax,[ecx]; jmp [eax+X]
const CL_CANCEL: usize = 0x0fdf_133d;                           // test al,al ; je +0x23 ; mov eax,[esi]
const CL_CANCEL_ORIG: [u8; 6] = [0x84, 0xc0, 0x74, 0x23, 0x8b, 0x06];
const CL_STRING: usize = 0x0fef_0230;                           // "Change_Clothes"
static mut CL_SWAPPED: u8 = 1;
static mut CL_ON: bool = true;
static mut CL_FULL: u8 = 1;                                     // [Move] DisguiseFull: the pat-down half can't be skipped either
// [Move] DisguiseHold (percent of the clip, default 50; 007 notes: "take clothes skippable about halfway with movement"):
// with DisguiseFull, moving is held off until this share of Change_Clothes has played (100 = the whole clip, as
// playtest 003 asked; the suit swap is at frame 60 of 238 = 25 %, so it always happens first).
static mut CL_HOLD: f64 = 0.5;
static mut CL_STATE: i32 = 0;
/// Exported for tests (read from memory): [0] changes started, [1] suit swaps (frame-60 thunk), [2] input frames whose
/// movement was dropped while Change_Clothes played, [3] bodies let go of at the start of a change (was dragging),
/// [4] ms since the change started (at the last movement check), [5] the clip length used (ms).
#[no_mangle]
pub static mut c47turn_disguise: [u32; 8] = [0; 8];
static mut CL_T0: f64 = 0.0;                                   // game time the change started
static mut CL_LEN: f64 = 9.52;                                  // Change_Clothes length (s): 238 frames at 25 fps

/// a3-fix2: which copy of 47 this is. Bumped when the player object changes or the game clock goes back (a load or a
/// restart starts the level's clock again and can put the new 47 at the old address). Game thread only; state that
/// belongs to one 47 (the steady-turn freeze, the held feet) keeps the generation it was made in and drops itself
/// when it differs.
static mut HG_HERO: usize = 0;
static mut HG_T: f64 = -1.0;
static mut HG_GEN: u32 = 0;
pub(crate) unsafe fn hero_gen(hero: usize) -> u32 {
    let t = game_time();
    if hero != HG_HERO || (t > 0.0 && t + 0.5 < HG_T) { HG_HERO = hero; HG_GEN = HG_GEN.wrapping_add(1); }
    if t > 0.0 { HG_T = t; }                                  // 0 = the clock could not be read: no signal
    HG_GEN
}
/// Tests (a3-clock): hero_gen's generation now (bumped on a new 47 / a clock drop; read-only).
#[no_mangle]
pub extern "system" fn c47turn_hero_gen() -> u32 { unsafe { HG_GEN } }

pub(crate) unsafe fn game_time() -> f64 {
    if GC_DLC == 0 { return 0.0; }
    let si = rd32(rd32((rb(SYS_IAT, PREF_BASE, GC_DLC)) as *const u8) as *const u8) as usize;
    if si < 0x10000 { 0.0 } else { ((si + 0x37c5) as *const f64).read_unaligned() }
}

/// Game thread, a clothes change starts (47 in `hero`). If he drags a body he lets go of it first: vfunc 0x934(0)
/// (0xfddec70, ret 4) ends the drag (MSG_DRAGEND) - while dragging, the drag pose covered Change_Clothes and taking the
/// clothes looked instant (playtest 003). Notes the start time and the clip's length (its record, found by name).
unsafe extern "C" fn cl_start(hero: usize) {
    let dbg = core::ptr::addr_of_mut!(c47turn_disguise) as *mut u32;
    *dbg = (*dbg).wrapping_add(1);
    CL_T0 = game_time();
    let r = find_clip(rd32((hero + SLOT_SNEAK_AMB) as *const u8) as usize, b"Change_Clothes\0") as usize;
    if r != 0 {
        let (f0, f1, fps) = (rd32((r + 0x60) as *const u8), rd32((r + 0x64) as *const u8), rd32((r + 0x6c) as *const u8));
        if fps > 0 && f1 > f0 && f1 - f0 < 10_000 { CL_LEN = (f1 - f0 + 1) as f64 / fps as f64; }
    }
    if CL_FULL != 0 && rd32((hero + 0x3034) as *const u8) & 0x60_0000 != 0 {
        *dbg.add(3) = (*dbg.add(3)).wrapping_add(1);
        let drag: unsafe extern "thiscall" fn(usize, usize) = core::mem::transmute(rd32((rd32(hero as *const u8) + 0x934) as *const u8));
        drag(hero, 0);
    }
}

/// Game thread, Change_Clothes playing and a movement key down: 1 = hold 47 still (drop the movement bits), 0 = let the
/// game cancel the animation as stock. Until the suit swap: always held (DisguiseNoSkip). With DisguiseFull: held until
/// DisguiseHold % of the clip has played (100 = its end - the engine reports it "playing" for ever after that).
unsafe extern "C" fn cl_block(_hero: usize) -> u32 {
    let dbg = core::ptr::addr_of_mut!(c47turn_disguise) as *mut u32;
    let el = game_time() - CL_T0;
    *dbg.add(4) = (el * 1000.0) as u32;
    *dbg.add(5) = (CL_LEN * 1000.0) as u32;
    let hold = CL_SWAPPED == 0 || (CL_FULL != 0 && el >= 0.0 && el < CL_LEN * CL_HOLD);
    if hold { *dbg.add(2) = (*dbg.add(2)).wrapping_add(1); }
    hold as u32
}

/// For tests: 1 = disguise hooks in, 0 = off / not yet, -1 = unknown game version; +2 = the swap flag is set.
#[no_mangle]
pub extern "system" fn c47turn_disguise_state() -> i32 { unsafe { CL_STATE + if CL_SWAPPED != 0 && CL_STATE == 1 { 2 } else { 0 } } }

unsafe fn disguise_install(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) {
    let at = |va: usize| (rb(va, PREF_BASE, dlc)) as *mut u8;
    let same = |p: *mut u8, o: &[u8]| (0..o.len()).all(|i| *p.add(i) == o[i]);
    let thunk_ok = |va: usize, disp: u32| { let p = at(va); same(p, &[0x8b, 0x01, 0xff, 0xa0]) && (p.add(4) as *const u32).read_unaligned() == disp };
    // `push "Change_Clothes"` holds an absolute address: relocated when HitmanDlc doesn't load at its preferred base
    // (players' games often rebase it - playtest 004: this check failed there and the disguise hooks stayed off)
    let start_orig = reloc5(&CL_START_ORIG, dlc);
    if !CL_START.iter().all(|&s| same(at(s), &start_orig)) || !same(at(CL_CANCEL), &CL_CANCEL_ORIG)
        || !CL_THUNK.iter().all(|&(s, d)| thunk_ok(s, d)) { CL_STATE = -1; return; }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return; }
    let flag = core::ptr::addr_of_mut!(CL_SWAPPED) as usize;
    let dbg = core::ptr::addr_of_mut!(c47turn_disguise) as usize;
    let rel = |from_end: usize, to: usize| (to as i32 - from_end as i32).to_le_bytes();
    let emit = |off: usize, c: &Code| { for i in 0..c.n { *mem.add(off + i) = c.b[i]; } mem as usize + off };
    // start stubs (called instead of `push "Change_Clothes"`; 47 is in ebx at the first site, esi at the second):
    // flag = 0, cl_start(47), then leave the string pushed under the return.
    //   mov byte [flag],0 ; pushad ; push ebx|esi ; mov eax,cl_start ; call eax ; add esp,4 ; popad ;
    //   push dword [esp] ; mov dword [esp+4],str ; ret
    let mut s_start = [0usize; 2];
    for (k, push_this) in [0x53u8, 0x56].iter().enumerate() {
        let mut c = Code { b: [0; 384], n: 0 };
        c.put(&[0xc6, 0x05]); c.u32(flag); c.put(&[0x00]);
        c.put(&[0x60, *push_this, 0xb8]); c.u32(cl_start as usize);
        c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);
        c.put(&[0xff, 0x34, 0x24]);
        c.put(&[0xc7, 0x44, 0x24, 0x04]); c.u32(rb(CL_STRING, PREF_BASE, dlc));
        c.put(&[0xc3]);
        s_start[k] = emit(0x200 + 0x40 * k, &c);
    }
    // frame-60 thunk stubs: mov byte [flag],1 ; mov eax,[ecx] ; jmp [eax+X]
    let mut s_thunk = [0usize; 2];
    for (k, &(_, disp)) in CL_THUNK.iter().enumerate() {
        let mut c = Code { b: [0; 384], n: 0 };
        c.put(&[0xc6, 0x05]); c.u32(flag); c.put(&[0x01]);
        c.put(&[0xff, 0x05]); c.u32(dbg + 4);
        c.put(&[0x8b, 0x01, 0xff, 0xa0]); c.u32(disp as usize);
        s_thunk[k] = emit(0x40 + 0x20 * k, &c);
    }
    // cancel stub (Change_Clothes playing + a movement bit set): test al,al ; jz skip ;
    //   pushad ; push esi ; mov eax,cl_block ; call eax ; add esp,4 ; mov [tmp],eax ; popad ;
    //   cmp byte [tmp],0 ; je cancel ; and dword [esi+0x3034],~0x380007f ;
    // skip: jmp site_after_cancel ; cancel: mov eax,[esi] ; jmp cancel_path
    let base = mem as usize + 0x100;
    let tmp = mem as usize + 0x3f0;
    let mut c = Code { b: [0; 384], n: 0 };
    c.put(&[0x84, 0xc0, 0x74, 0x00]); let j_skip = c.n;
    c.put(&[0x60, 0x56, 0xb8]); c.u32(cl_block as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0xa3]); c.u32(tmp);
    c.put(&[0x61, 0x80, 0x3d]); c.u32(tmp); c.put(&[0x00]);
    c.put(&[0x74, 0x00]); let j_cancel = c.n;
    c.put(&[0x81, 0xa6, 0x34, 0x30, 0x00, 0x00]); c.u32(!0x0380_007fu32 as usize);
    let skip = c.n; c.b[j_skip - 1] = (skip - j_skip) as u8;
    c.put(&[0xe9]); let r1 = c.n; c.u32(0);
    let cancel = c.n; c.b[j_cancel - 1] = (cancel - j_cancel) as u8;
    c.put(&[0x8b, 0x06, 0xe9]); let r2 = c.n; c.u32(0);
    let v = rel(base + r1 + 4, rb(CL_CANCEL + 0x27, PREF_BASE, dlc));       // 0xfdf1364
    c.b[r1..r1 + 4].copy_from_slice(&v);
    let v = rel(base + r2 + 4, rb(CL_CANCEL + 6, PREF_BASE, dlc));          // 0xfdf1343 (after mov eax,[esi])
    c.b[r2..r2 + 4].copy_from_slice(&v);
    let s_cancel = emit(0x100, &c);
    // patch: the cancel check and the thunks with jumps, the start sites with calls
    let ok = put_jmp(at(CL_CANCEL), 6, s_cancel, vprot, fic)
        && CL_THUNK.iter().enumerate().all(|(k, &(s, _))| put_jmp(at(s), 8, s_thunk[k], vprot, fic));
    if !ok { return; }
    for (k, &s) in CL_START.iter().enumerate() {
        let p = at(s);
        let r = rel(p as usize + 5, s_start[k]);
        if !vprot::write_nofault(p, &[0xe8, r[0], r[1], r[2], r[3]]) { return; }
        if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, p, 5); }
    }
    CL_STATE = 1;
}

// ---------------------------------------------------------------- Garrote: free camera + no action break-out
// The strangle (HitmanDlc 0xfde7db0) sets bit 0x8000000 in 47's state word [hero+0x3034], plays the strangle animation
// (slot +0x2e25 / +0x2e21) and registers an animation callback (frame 40 / 100: 0xfdb2800(.., 0xfdf2250)) that ends
// it (0xfde7d70 clears the bit). Measured stock (scratch/wire_probe.py, the real kill of tests/garrote_setup.py): the bit is
// set for ~120 frames after the fire button is released; mouse X does nothing meanwhile (camera and 47 identical with
// and without 300 px/10 frames), the camera just follows the animated body.
// FreeCamera: the follow camera (MouseConCam update 0xfce6f20) builds its whole orbit from 47's matrix (vfunc 0x190 at
// 0xfce7253 -> [ebp-0x14c], target object in [ebp-0x20]). Just after that call (0xfce7259) the hook rotates that matrix
// about world Y by YAW: while strangling, mouse X (sysinterface +0xa95, scaled like 47's own mouse turn: delta x
// mouse speed +0x37dd x 0.02 = 47's turn, x 5 deg per unit -> 0.032 deg/px with the test profile's speed 0.32) adds
// to YAW; afterwards it eases back to 0 so the camera returns behind 47. 47 himself is untouched (the camera's wall
// checks use the rotated orbit too).
// NoActionBreak: the action key during the strangle started another animation on 47, which replaced the strangle and
// fired its end callback early (write watch: 0xfde7d70 <- 0xfdb26b0 <- play-animation 0xfdb5536). Stock the strangle
// lasted 26 frames instead of 119 (the victim's script still died). Two ways in (call traces scratch/wire_watch.py,
// pick_trace.py):
//   take clothes (the action list's default next to the victim): 47's message handler 0xfddeec0, message [hero+0x96d]
//     tested at 0xfddf3fb -> vfunc 0x950 / 0x958 (0xfdd97e0 / 0xfdd9ec0, "Change_Clothes") - dropped whole while the
//     bit is set (the handler returns at 0xfddf6d5);
//   pick up an item (the victim drops his AK ~10 frames in): another message, passed on to the base handler 0xfda51c0,
//     which queues it with 47's vfunc 0x5b0 (0xfd9b030(0x2000, item); the queue runs via vfunc 0x5b8 -> pickup
//     animation) - 47's requests are refused at its entry while the bit is set.
// PlayThrough (playtest 004: "mid-strangle you could pick up the victim's pistol and skip the rest"): the strangle
// registers its end callback (0xfdf2250 -> 0xfde7d70 clears the bit) at clip frame 100 of "Carrot" (slot +0x2e21,
// clip frames 110..255 = 145 frames at 25 fps; scratch/mv_clip_info.py), so the last 45 frames (1.8 s) play with 47
// free: any action, pickup or move replaces them. The drag set-up of the earlier tests hid it (the auto-drag, removed
// 2026-12-20, started the drag right there). The other two variants alike: Carrot_Dummy (+0x2e1d, 115 frames, callback
// 80, 0xfde7d33) and Poison (+0x2e25, 64 frames, callback 40, 0xfde817b). Each `push <frame>` becomes a jump to
// `push dword [END_k] ; jmp next`, END_k = the clip's last frame - 2 (read from 47's slot when his clips are looked
// up; the original frame until then). Nothing else changes: the bit just lasts to the clip's end, so NoActionBreak's
// refusals and the engine's own strangle lock cover the whole animation. If something cuts the clip short, the
// engine flushes its callbacks (0xfdb26b0) and the bit is cleared as before.
const GE_SITES: [(usize, u32, usize, usize); 3] = [                 // push site, original frame, slot, next instruction
    (0x0fde_8198, 0x42c8_0000, 0x2e21, 0x0fde_819d),                   // Carrot (fibre wire)
    (0x0fde_7d33, 0x42a0_0000, 0x2e1d, 0x0fde_7d38),                   // Carrot_Dummy
    (0x0fde_817b, 0x4220_0000, 0x2e25, 0x0fde_8180),                   // Poison
];
static mut GE_ON: bool = true;
/// The end frames the patched `push` sites use (Carrot, Carrot_Dummy, Poison). Exported: c47menu's takedown.rs sets them for the
/// length of a strike (and puts the old value back) when this plugin's jumps replaced the immediates it used to rewrite.
#[no_mangle]
pub static mut c47turn_ge_end: [f32; 3] = [100.0, 80.0, 40.0];
/// Exported for tests: [0] 1 = end-frame hooks in (-1 unknown version), [1..4] the end frames used (f32 bits).
#[no_mangle]
pub static mut c47turn_garrote_end: [u32; 4] = [0; 4];

/// 47's clips looked up (clips()): the strangle end callbacks move to their clip's end.
unsafe fn garrote_ends(hero: usize) {
    let d = core::ptr::addr_of_mut!(c47turn_garrote_end) as *mut u32;
    for (k, &(_, orig, slot, _)) in GE_SITES.iter().enumerate() {
        let r = rd32((hero + slot) as *const u8) as usize;
        let mut end = f32::from_bits(orig);
        if readable(r, 0x70) {
            let (f0, f1) = (rd32((r + 0x60) as *const u8), rd32((r + 0x64) as *const u8));
            if f1 > f0 && f1 - f0 < 2000 && (f1 - f0) as f32 - 2.0 > end { end = (f1 - f0) as f32 - 2.0; }
        }
        c47turn_ge_end[k] = end;
        *d.add(1 + k) = end.to_bits();
    }
}

const GC_SITE: usize = 0x0fce_7259;                    // lea edx,[ebp-0x14c]
const GC_ORIG: [u8; 6] = [0x8d, 0x95, 0xb4, 0xfe, 0xff, 0xff];
const GA_SITE: usize = 0x0fdd_f3fb;                    // cmp ebx,[esi+0x96d] ; jne 0xfddf4ad
const GA_ORIG: [u8; 12] = [0x3b, 0x9e, 0x6d, 0x09, 0x00, 0x00, 0x0f, 0x85, 0xa6, 0x00, 0x00, 0x00];
const GA_NEXT: usize = 0x0fdd_f4ad;                    // the handler's next message test
const GA_DO: usize = 0x0fdd_f407;                      // the action branch
const GA_SKIP: usize = 0x0fdd_f6d5;                    // handler epilogue (message dropped)
const GP_SITE: usize = 0x0fd9_b030;                    // push -1 ; push 0xfead02b (vfunc 0x5b0 entry, ret 8)
const GP_ORIG: [u8; 7] = [0x6a, 0xff, 0x68, 0x2b, 0xd0, 0xea, 0x0f];
const SYS_IAT: usize = 0x0feb_000c;                    // HitmanDlc's import of g_pSysInterface
const STRANGLE: u32 = 0x0800_0000;
static mut GC_ON: bool = true;
static mut GA_ON: bool = true;
static mut GC_YAW: f32 = 0.0;                          // radians
static mut GC_PREV: f32 = 0.0;
static mut GC_HAVE: bool = false;                    // GC_PREV holds last frame's mouse x
static mut GC_DLC: usize = 0;
/// Exported for tests: [0] camera hook (1 in, -1 unknown version), [1] action hooks, [2] action messages dropped,
/// [3] camera yaw offset (f32 degrees), [4] camera frames seen while strangling, [5] camera frames,
/// [6] 47's interaction requests (pick up) refused.
#[no_mangle]
pub static mut c47turn_garrote: [u32; 8] = [0; 8];

/// Tests / captures only (tools/capture_gif.py): [0] extra camera yaw round 47 (f32 degrees, 180 = in front of him;
/// written by the test, 0 in the game), [1] the follow camera object (esi at the hook, written here: its +0x2d / +0x31
/// / +0x35 the camera's offset direction from 47), [2] distance scale (f32, written by the test; 0 = off): the
/// camera's distance (+0x51) is multiplied by it at this hook, so the capture sees his whole body.
#[no_mangle]
pub static mut c47turn_cam_test: [u32; 3] = [0; 3];

#[path = "angle.rs"] mod angle;                         // wrap_pi / sin_cos, pure (unit-tested: tools/tests/test_plugin_units.py)
use angle::{sin_cos, wrap_pi};

/// Game thread, every follow-camera update, right after it read its target's matrix into [ebp-0x14c].
unsafe extern "C" fn garrote_cam(target: usize, ebp: usize, _edi: usize, esi: usize) {   // + pushad's edi, esi
    let dbg = core::ptr::addr_of_mut!(c47turn_garrote) as *mut u32;
    *dbg.add(5) = (*dbg.add(5)).wrapping_add(1);
    if target < 0x10000 || rd32(target as *const u8) as usize != rb(HERO_VTABLE, PREF_BASE, GC_DLC) { return; }
    let si = rd32(rd32((rb(SYS_IAT, PREF_BASE, GC_DLC)) as *const u8) as *const u8) as usize;
    if si < 0x10000 { return; }
    let cur = ((si + 0xa95) as *const f32).read_unaligned();
    let speed = ((si + 0x37dd) as *const f64).read_unaligned() as f32;
    let st = rd32((target + 0x3034) as *const u8);
    let m = (ebp - 0x14c) as *mut f32;
    let orb = camera::orbit_frame(target, m, cur, GC_PREV, GC_HAVE, speed);   // unlocked mode / free look (camera.rs)
    if camera::following() { GC_YAW = 0.0; }                          // free look already turns the camera round him
    else if st & STRANGLE != 0 && GC_ON {
        *dbg.add(4) = (*dbg.add(4)).wrapping_add(1);
        let d = GC_PREV - cur;                                         // same sign as 47's turn (0xfdf106a)
        if GC_HAVE && d == d { GC_YAW = wrap_pi(GC_YAW - d * speed * 0.1 * 0.017_453_292); }
    } else if GC_YAW != 0.0 {
        GC_YAW *= 0.85;                                                // back behind 47 in ~0.5 s
        if GC_YAW.abs() < 0.002 { GC_YAW = 0.0; }
    }
    let ct = core::ptr::addr_of_mut!(c47turn_cam_test) as *mut u32;
    let t_yaw = f32::from_bits(core::ptr::read_volatile(ct)); *ct.add(1) = esi as u32;
    let t_scale = f32::from_bits(core::ptr::read_volatile(ct.add(2)));
    if esi >= 0x10000 && t_scale > 0.1 && t_scale < 10.0 {
        // +0x51 = the distance this frame (eased towards +0x55, the max the game sets every frame: 150 / 100), the
        // offset +0x2d.. only gives the direction; the wall check comes after this point
        let (d, mx) = ((esi + 0x51) as *mut f32, ((esi + 0x55) as *const f32).read_unaligned());
        let cur = d.read_unaligned();
        d.write_unaligned((if cur < mx { cur } else { mx }) * t_scale);
    }
    let yaw = wrap_pi(GC_YAW + orb + if t_yaw == t_yaw { t_yaw * 0.017_453_292 } else { 0.0 });
    GC_PREV = cur; GC_HAVE = true;
    *dbg.add(3) = (GC_YAW * 57.295_78).to_bits();
    if yaw == 0.0 { return; }
    let (s, c) = sin_cos(yaw);
    for r in 0..3 {                                                    // each row about world Y
        let (x, z) = (*m.add(3 * r), *m.add(3 * r + 2));
        *m.add(3 * r) = x * c + z * s;
        *m.add(3 * r + 2) = z * c - x * s;
    }
}

unsafe fn garrote_install(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) {
    let at = |va: usize| (rb(va, PREF_BASE, dlc)) as *mut u8;
    let same = |p: *mut u8, o: &[u8]| (0..o.len()).all(|i| *p.add(i) == o[i]);
    let dbg = core::ptr::addr_of_mut!(c47turn_garrote) as *mut u32;
    GC_DLC = dlc;
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return; }
    let jrel = |c: &mut Code, base: usize, to: usize| { c.put(&[0xe9]); let p = c.n; c.u32(0);
        let v = (to as i32 - (base + p + 4) as i32).to_le_bytes(); c.b[p..p + 4].copy_from_slice(&v); };
    if GC_ON || camera::ORB_ON || camera::FREE_LOOK {
        if !same(at(GC_SITE), &GC_ORIG) { *dbg = -1i32 as u32; } else {
            // pushad ; push ebp ; push dword [ebp-0x20] ; call garrote_cam ; add esp,8 ; popad ; (orig) ; jmp back
            let base = mem as usize;
            let mut c = Code { b: [0; 384], n: 0 };
            c.put(&[0x60, 0x55, 0xff, 0x75, 0xe0, 0xb8]); c.u32(garrote_cam as usize);
            c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x08, 0x61]);
            c.put(&GC_ORIG);
            jrel(&mut c, base, rb(GC_SITE + 6, PREF_BASE, dlc));
            for i in 0..c.n { *mem.add(i) = c.b[i]; }
            if put_jmp(at(GC_SITE), 6, base, vprot, fic) { *dbg = 1; }
        }
    }
    if GE_ON {
        let d = core::ptr::addr_of_mut!(c47turn_garrote_end) as *mut u32;
        if !GE_SITES.iter().all(|&(s, f, _, _)| *at(s) == 0x68 && (at(s).add(1) as *const u32).read_unaligned() == f) {
            *d = -1i32 as u32;
        } else {
            // push dword [END_k] ; jmp next
            let mut ok = true;
            for (k, &(s, _, _, next)) in GE_SITES.iter().enumerate() {
                let base = mem as usize + 0x400 + 0x20 * k;
                let mut c = Code { b: [0; 384], n: 0 };
                c.put(&[0xff, 0x35]); c.u32(core::ptr::addr_of!(c47turn_ge_end) as usize + 4 * k);
                jrel(&mut c, base, rb(next, PREF_BASE, dlc));
                for i in 0..c.n { *mem.add(0x400 + 0x20 * k + i) = c.b[i]; }
                ok &= put_jmp(at(s), 5, base, vprot, fic);
            }
            if ok { *d = 1; }
        }
    }
    if GA_ON {
        if !same(at(GA_SITE), &GA_ORIG) { *dbg.add(1) = -1i32 as u32; } else {
            // cmp ebx,[esi+0x96d] ; jne next ; test dword [esi+0x3034],STRANGLE ; jnz drop ; jmp do
            // drop: inc dword [count] ; jmp skip ; next: jmp NEXT
            let base = mem as usize + 0x200;
            let mut c = Code { b: [0; 384], n: 0 };
            c.put(&[0x3b, 0x9e, 0x6d, 0x09, 0x00, 0x00]);
            c.put(&[0x75, 0x00]); let j_next = c.n;
            c.put(&[0xf7, 0x86, 0x34, 0x30, 0x00, 0x00]); c.u32(STRANGLE as usize);
            c.put(&[0x75, 0x00]); let j_drop = c.n;
            jrel(&mut c, base, rb(GA_DO, PREF_BASE, dlc));
            c.b[j_drop - 1] = (c.n - j_drop) as u8;
            c.put(&[0xff, 0x05]); c.u32(dbg.add(2) as usize);
            jrel(&mut c, base, rb(GA_SKIP, PREF_BASE, dlc));
            c.b[j_next - 1] = (c.n - j_next) as u8;
            jrel(&mut c, base, rb(GA_NEXT, PREF_BASE, dlc));
            for i in 0..c.n { *mem.add(0x200 + i) = c.b[i]; }
            if !put_jmp(at(GA_SITE), 12, base, vprot, fic) { return; }
        }
        if *dbg.add(1) == -1i32 as u32 { return; }
        // push 0xfead02b is an absolute address (relocated when HitmanDlc is rebased - playtest 004)
        let mut gp = GP_ORIG; gp[2..7].copy_from_slice(&reloc5(&[0x68, GP_ORIG[3], GP_ORIG[4], GP_ORIG[5], GP_ORIG[6]], dlc));
        // c47menu's pickup hook (first_person.rs fpq_install) patches the same 7 bytes; whichever plugin installs second chains
        // in front of the first one's jmp (here: our stub ends with a jmp to its stub instead of replaying the 7 bytes)
        let chained = *at(GP_SITE) == 0xe9 && same(at(GP_SITE).add(5), &[0x90, 0x90]);
        if !chained && !same(at(GP_SITE), &gp) { *dbg.add(1) = -1i32 as u32; return; }
        // mov eax,[ecx] ; cmp eax,HERO ; jne orig ; test dword [ecx+0x3034],STRANGLE ; jz orig ; inc [count] ; ret 8
        // orig: push -1 ; push 0xfead02b (relocated) ; jmp site+7
        let base = mem as usize + 0x300;
        let mut c = Code { b: [0; 384], n: 0 };
        c.put(&[0x8b, 0x01, 0x3d]); c.u32(rb(HERO_VTABLE, PREF_BASE, dlc));
        c.put(&[0x75, 0x00]); let j1 = c.n;
        c.put(&[0xf7, 0x81, 0x34, 0x30, 0x00, 0x00]); c.u32(STRANGLE as usize);
        c.put(&[0x74, 0x00]); let j2 = c.n;
        c.put(&[0xff, 0x05]); c.u32(dbg.add(6) as usize);
        c.put(&[0xc2, 0x08, 0x00]);
        c.b[j1 - 1] = (c.n - j1) as u8; c.b[j2 - 1] = (c.n - j2) as u8;
        if chained {
            let t = (at(GP_SITE) as isize + 5 + (at(GP_SITE).add(1) as *const i32).read_unaligned() as isize) as usize;
            jrel(&mut c, base, t);
        } else {
            c.put(&[0x6a, 0xff, 0x68]); c.u32(rb(0x0fea_d02b, PREF_BASE, dlc));
            jrel(&mut c, base, rb(GP_SITE + 7, PREF_BASE, dlc));
        }
        for i in 0..c.n { *mem.add(0x300 + i) = c.b[i]; }
        if put_jmp(at(GP_SITE), 7, base, vprot, fic) { *dbg.add(1) = 1; }
    }
}

// ---------------------------------------------------------------- Ragdoll: bodies sleep by game time, not frames
// (playtest 004: "bodies shot in slow-mo freeze in mid-air", "high-fps bugs"). The body simulation (HitmanDlc
// 0xfe59660, the Verlet particle body of Engine\Dynamics: ragdolls and dragged bodies) ends each frame with (block
// 0xfe59f19..0xfe59f75, esi = the body, ebx = 0, the FPU stack empty, [ebp-0x30] = the frame's motion energy E =
// the step's motion / its dt, a speed):
//     a13 [+0x4c] = a13 * 0.9 + E;   if a13 < 10 * a12 [+0x48]: still [+0x1b4] += 1 else still = 0;   a12 *= 1.002
//     sleep (+0x43 = 1, actor +0x75e bit 0x2000000 off = frozen where it is) if still > 20 or steps [+0x44] == 0
// and the step count +0x44 (1000 when woken: 0xfe549db, 0xfe56eba, 0xfe5719a, 0xfe59ddc, 0xfe59e63; -1 = never)
// loses 1 per sub-step - one per frame from 40 fps up. All per FRAME: at 165 fps in bullet time (0.1) 1000 frames are
// 0.6 s of game time - measured (tests/test_ragdoll_slowmo.py): a body thrown up froze 400 cm in the air; at 300 fps
// the growing threshold stopped it 48 cm up.
// The step itself is tuned for 0.025 s (0xfe63ff0: a Verlet step of the frame's game dt, at most 0.025 s - longer
// frames step 0.025 and drop the rest; velocity = (pos - old) * (1 - [0xfef7b9c] = 0.01) PER STEP, and constraint
// corrections become velocity / step time). Smaller steps are a different simulation: measured (an upward push, see
// the test; scratch/mv_rd_minstep.py) peak 342 cm at 30 fps, but with 0.0125 / 0.0167 / 0.02 s steps 890 / 548 / 434
// cm, and with the stock damping per tiny step bodies floated down at 1 m/s in bullet time.
// Now, per body (rd_dt, hook at 0xfe59e7e where the frame's dt is stored):
//   - game time is gathered and the body is stepped only in whole 0.025 s steps, the rest carried to the next frame
//     (m steps when m * 0.025 has gathered; the engine's own loop splits them) - the 30-fps simulation at any frame
//     rate or time scale; the damping stays the stock 0.01;
//   - between steps the body is DRAWN interpolated between its last two step states (rd_tail writes the blend into
//     the particle positions after the update; rd_restore, a wrapper on the update's call at 0xfe54ae0, puts the true
//     positions back first) - else bodies would move in 40 Hz jumps at 165 fps, 4 Hz in bullet time;
//   - the sleep test (tail stub), with n = the frame's simulated time in 30-fps frames (m * 0.75; 0 without a step):
//     a13 = a13 * 0.9^n + E * 10 * (1 - 0.9^n);  still += round(256 n), sleep above 20 * 256;  a12 *= 1.002^n;
//     the five 1000s become 256000 and after the steps' own -m the stub takes off round(256 n) - m more.
const RD_TAIL: usize = 0x0fe5_9f19;                          // fld dword [esi+0x4c] ; fmul qword [0xfeb0558]
const RD_BACK: usize = 0x0fe5_9f75;                          // pop edi ; pop esi ; xor eax,eax
const RD_SETS: [usize; 5] = [0x0fe5_49db, 0x0fe5_6eba, 0x0fe5_719a, 0x0fe5_9ddc, 0x0fe5_9e63];   // mov [esi+0x44],1000
const RD_DT_SITE: usize = 0x0fe5_9e7e;                      // fst dword [ebp-0x20] ; xor edi,edi   (st0 = the frame's dt)
const RD_CALL: usize = 0x0fe5_4ae0;                          // call 0xfe59660 (the only call of the body update)
const RD_UPDATE: usize = 0x0fe5_9660;
const RD_STEP: f32 = 0.025;
const RD_K: u32 = 256;
const RD_MAXP: usize = 32;
static mut RD_ON: bool = true;
static mut RD_INTERP: bool = true;                          // [Physics] RagdollSmooth
/// Exported for tests: [0] 1 = hooks in (-1 unknown version), [1] frames run through the tail stub, [2] steps,
/// [3] frames drawn interpolated.
#[no_mangle]
pub static mut c47turn_ragdoll: [u32; 4] = [0; 4];
// constants and scratch for the tail stub: [0..6] constants, [6] T_N (f32), [7] T_P, [8] T_R (i32), [9] T_M (i32)
static mut RD_DATA: [f32; 16] = [0.05, 30.0, -0.152_003_09, 0.002_882_433, 10.0, RD_K as f32, 0.0, 0.0,
                                 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0];
static mut RD_BODY: usize = 0;                              // the body rd_dt last ran for (the tail checks it)
struct RdSlot { body: usize, acc: f32, have_prev: bool, interp: bool, np: usize, prev: [[f32; 3]; RD_MAXP], sim: [[f32; 3]; RD_MAXP] }
const RD_EMPTY: RdSlot = RdSlot { body: 0, acc: 0.0, have_prev: false, interp: false, np: 0, prev: [[0.0; 3]; RD_MAXP], sim: [[0.0; 3]; RD_MAXP] };
static mut RD_T: [RdSlot; 64] = [RD_EMPTY; 64];

// Slots are never freed (a body object gives no sign when it goes), so a long session fills the table. Playtest 006
// "slow motion + shooting: some guards still float": with a full table a new body took its hashed slot, so two live
// bodies on one slot reset each other every frame - each claim zeroed the gathered time, which in bullet time / at
// high fps never reached a 0.025 s step: both bodies stopped stepping and hung in the air. Now a full table reuses
// the slot that went longest without an update (a sleeping or deleted body's), and a slot keeps its body.
static mut RD_TICK: u32 = 0;
static mut RD_USED: [u32; 64] = [0; 64];
unsafe fn rd_slot(body: usize, claim: bool) -> Option<&'static mut RdSlot> {
    let t = &mut *core::ptr::addr_of_mut!(RD_T);
    let used = &mut *core::ptr::addr_of_mut!(RD_USED);
    for j in 0..64 { if t[j].body == body { if claim { used[j] = RD_TICK; } return Some(&mut t[j]); } }
    if !claim { return None; }
    let mut j = 0;
    for i in 0..64 {
        if t[i].body == 0 { j = i; break; }
        if RD_TICK.wrapping_sub(used[i]) > RD_TICK.wrapping_sub(used[j]) { j = i; }
    }
    t[j] = RD_EMPTY; t[j].body = body; used[j] = RD_TICK;
    Some(&mut t[j])
}
/// Tests: fill the table with 64 stale bodies (as a long session leaves it).
#[no_mangle]
pub unsafe extern "C" fn c47turn_ragdoll_fill() {
    for k in 0..64usize { let _ = rd_slot(0x7fff_0000 + 0x400 * k, true); RD_TICK = RD_TICK.wrapping_add(1); }
}

/// The body's particles: (array, count) - position of particle i at array + 0x39 i + 0xc.
unsafe fn rd_particles(body: usize) -> Option<(usize, usize)> {
    let ps = rd32((body + 0x14) as *const u8) as usize;
    if !readable(ps, 0x2c) { return None; }
    let (arr, n) = (rd32((ps + 0xf) as *const u8) as usize, rd32((ps + 0x28) as *const u8) as usize);
    if n == 0 || n > RD_MAXP || !readable(arr, n * 0x39) { return None; }
    Some((arr, n))
}
unsafe fn rd_pos(arr: usize, i: usize) -> *mut f32 { (arr + 0x39 * i + 0xc) as *mut f32 }

/// Game thread, before each body update: the true (simulated) positions back in place of the drawn blend.
unsafe extern "C" fn rd_restore(body: usize) {
    let s = match rd_slot(body, false) { Some(s) => s, None => return };
    if !s.interp { return; }
    s.interp = false;
    if let Some((arr, n)) = rd_particles(body) {
        if n == s.np { for i in 0..n { let p = rd_pos(arr, i); for k in 0..3 { p.add(k).write_unaligned(s.sim[i][k]); } } }
    }
}

/// Game thread, each body update with its frame's game dt: the time to step now (m x 0.025, or 0.0 = no step).
unsafe extern "C" fn rd_dt(body: usize, dt: f32) -> f32 {
    RD_BODY = body; RD_TICK = RD_TICK.wrapping_add(1);
    let d = core::ptr::addr_of_mut!(RD_DATA) as *mut f32;
    let (tn, tm) = (d.add(6), d.add(9) as *mut i32);
    *tn = 0.0; *tm = 0;
    if !(dt > 0.0) { return dt; }
    let s = match rd_slot(body, true) { Some(s) => s, None => return dt };
    let acc = s.acc + if dt > 0.25 { 0.25 } else { dt };                 // a hitch never runs more than 10 steps
    let mut m = 0;
    while (m as f32 + 1.0) * RD_STEP <= acc + 1e-6 && m < 10 { m += 1; }
    if m == 0 { s.acc = acc; return 0.0; }
    s.acc = acc - m as f32 * RD_STEP;
    if s.acc < 0.0 { s.acc = 0.0; }
    if let Some((arr, n)) = rd_particles(body) {                         // the state before these steps
        for i in 0..n { let p = rd_pos(arr, i); for k in 0..3 { s.prev[i][k] = p.add(k).read_unaligned(); } }
        s.np = n; s.have_prev = true;
    }
    *tn = m as f32 * RD_STEP * 30.0; *tm = m;
    let dbg = core::ptr::addr_of_mut!(c47turn_ragdoll) as *mut u32; *dbg.add(2) = (*dbg.add(2)).wrapping_add(m as u32);
    m as f32 * RD_STEP
}

/// Game thread, end of each body update (after the sleep test): draw the body between its last two step states.
unsafe extern "C" fn rd_tail(body: usize) {
    if !RD_INTERP { return; }
    let s = match rd_slot(body, false) { Some(s) => s, None => return };
    if !s.have_prev || *((body + 0x43) as *const u8) != 0 { return; }  // asleep: stays where the simulation left it
    let (arr, n) = match rd_particles(body) { Some(x) => x, None => return };
    if n != s.np { return; }
    let f = s.acc / RD_STEP;
    let f = if f < 0.0 { 0.0 } else if f > 1.0 { 1.0 } else { f };
    for i in 0..n {
        let p = rd_pos(arr, i);
        for k in 0..3 {
            let cur = p.add(k).read_unaligned();
            s.sim[i][k] = cur;
            p.add(k).write_unaligned(s.prev[i][k] + (cur - s.prev[i][k]) * f);
        }
    }
    s.interp = true;
    let dbg = core::ptr::addr_of_mut!(c47turn_ragdoll) as *mut u32; *dbg.add(3) = (*dbg.add(3)).wrapping_add(1);
}

/// HeadFollow: a stub in front of the per-frame mesh deform (0xfdb4520: push ebp ; mov ebp,esp ; mov eax,0xc2c4 = 8 bytes)
/// calls camera::head_pose(ecx) with every register kept, then runs the 8 bytes and goes on at 0xfdb4528.
unsafe fn head_install(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) {
    const SITE: usize = 0x0fdb_4520;
    const ORIG8: [u8; 8] = [0x55, 0x8b, 0xec, 0xb8, 0xc4, 0xc2, 0x00, 0x00];
    let site = (rb(SITE, PREF_BASE, dlc)) as *mut u8;
    if !(0..8).all(|i| *site.add(i) == ORIG8[i]) { return; }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return; }
    let mut c = Code { b: [0; 384], n: 0 };
    c.put(&[0x60, 0x51, 0xb8]); c.u32(camera::head_pose as usize);          // pushad ; push ecx ; mov eax,head_pose
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);                           // call eax ; add esp,4 ; popad
    c.put(&ORIG8); c.put(&[0xe9]);
    let at = mem as usize + c.n; c.u32(0);
    let v = (site as usize + 8) as i32 - (at + 4) as i32;
    c.b[c.n - 4..c.n].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let rel = (mem as i32 - (site as usize + 5) as i32).to_le_bytes();
    if !vprot::write_nofault(site, &[0xe9, rel[0], rel[1], rel[2], rel[3], 0x90, 0x90, 0x90]) { return; }
    if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, site, 8); }
    (*core::ptr::addr_of_mut!(camera::c47turn_head))[2] = 1;
}

unsafe fn ragdoll_install(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) {
    let at = |va: usize| (rb(va, PREF_BASE, dlc)) as *mut u8;
    let same = |p: *mut u8, o: &[u8]| (0..o.len()).all(|i| *p.add(i) == o[i]);
    let dbg = core::ptr::addr_of_mut!(c47turn_ragdoll) as *mut u32;
    let k = (rb(0x0feb_0558, PREF_BASE, dlc as usize)) as u32;                       // the 0.9 constant (relocated)
    let tail = [0xd9, 0x46, 0x4c, 0xdc, 0x0d, k as u8, (k >> 8) as u8, (k >> 16) as u8, (k >> 24) as u8];
    let set = [0xc7u8, 0x46, 0x44, 0xe8, 0x03, 0x00, 0x00];
    let call_ok = *at(RD_CALL) == 0xe8
        && ((at(RD_CALL).add(1) as *const i32).read_unaligned() as isize + at(RD_CALL) as isize + 5) as usize == at(RD_UPDATE) as usize;
    if !same(at(RD_TAIL), &tail) || !same(at(RD_BACK), &[0x5f, 0x5e, 0x33]) || !RD_SETS.iter().all(|&s| same(at(s), &set))
        || !same(at(RD_DT_SITE), &[0xd9, 0x55, 0xe0, 0x33, 0xff, 0xdc, 0x1d]) || !call_ok {
        *dbg = -1i32 as u32; return;
    }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return; }
    let d = core::ptr::addr_of_mut!(RD_DATA) as usize;
    let (l09, l1002, c10, ck, t_n, t_p, t_r, t_m) = (d + 8, d + 12, d + 16, d + 20, d + 24, d + 28, d + 32, d + 36);
    let base = mem as usize;
    let mut c = Code { b: [0; 384], n: 0 };
    let a = |c: &mut Code, x: usize| c.u32(x);
    c.put(&[0xff, 0x05]); a(&mut c, dbg as usize + 4);                          // inc dword [frames]
    // n = this body's step this frame in 30-fps frames (rd_dt set it; 0 = no step this frame, or not this body's)
    c.put(&[0xa1]); a(&mut c, core::ptr::addr_of!(RD_BODY) as usize);          // mov eax,[RD_BODY]
    c.put(&[0x39, 0xf0, 0x74, 0x0a]);                                           // cmp eax,esi ; je +10
    c.put(&[0xc7, 0x05]); a(&mut c, t_n); c.u32(0);                             // mov dword [T_N],0
    c.put(&[0xc7, 0x05]); a(&mut c, core::ptr::addr_of!(RD_BODY) as usize); c.u32(0);   // mov dword [RD_BODY],0
    c.put(&[0xd9, 0x05]); a(&mut c, t_n);                                       // fld [T_N]  (n)
    c.put(&[0xd8, 0x0d]); a(&mut c, l09);                                       // fmul log2(0.9)
    c.put(&[0xd9, 0xf0, 0xd9, 0xe8, 0xde, 0xc1]);                               // f2xm1; fld1; faddp -> p = 0.9^n
    c.put(&[0xd9, 0x15]); a(&mut c, t_p);                                       // fst [T_P]           (p)
    c.put(&[0xd9, 0xe8]);                                                       // fld1                (1, p)
    c.put(&[0xd8, 0x25]); a(&mut c, t_p);                                       // fsub [T_P]          (1-p, p)
    c.put(&[0xd8, 0x0d]); a(&mut c, c10);                                       // fmul 10
    c.put(&[0xd8, 0x4d, 0xd0]);                                                 // fmul dword [ebp-0x30] = E
    c.put(&[0xd9, 0xc9, 0xd8, 0x4e, 0x4c, 0xde, 0xc1]);                         // fxch; fmul [esi+0x4c]; faddp -> a13'
    c.put(&[0xd9, 0x56, 0x4c]);                                                 // fst [esi+0x4c]      (a13')
    c.put(&[0xd9, 0x46, 0x48]);                                                 // fld [esi+0x48]      (a12, a13')
    c.put(&[0xd8, 0x0d]); a(&mut c, c10);                                       // fmul 10
    c.put(&[0xdf, 0xf1, 0xdd, 0xd8]);                                           // fcomip st,st1; fstp st0   (empty)
    c.put(&[0x76, 0x00]); let j_moving = c.n;                                   // jbe moving (10*a12 <= a13')
    c.put(&[0xd9, 0x05]); a(&mut c, t_n);                                       // fld [T_N]
    c.put(&[0xd8, 0x0d]); a(&mut c, ck);                                        // fmul K
    c.put(&[0xdb, 0x1d]); a(&mut c, t_r);                                       // fistp [T_R]
    c.put(&[0xa1]); a(&mut c, t_r);                                             // mov eax,[T_R]
    c.put(&[0x01, 0x86, 0xb4, 0x01, 0x00, 0x00]);                               // add [esi+0x1b4],eax
    c.put(&[0xeb, 0x00]); let j_after = c.n;                                    // jmp after
    c.b[j_moving - 1] = (c.n - j_moving) as u8;
    c.put(&[0xc7, 0x86, 0xb4, 0x01, 0x00, 0x00, 0, 0, 0, 0]);                  // moving: mov [esi+0x1b4],0
    c.b[j_after - 1] = (c.n - j_after) as u8;
    c.put(&[0xd9, 0x05]); a(&mut c, t_n);                                       // after: fld [T_N]
    c.put(&[0xd8, 0x0d]); a(&mut c, l1002);                                     // fmul log2(1.002)
    c.put(&[0xd9, 0xf0, 0xd9, 0xe8, 0xde, 0xc1]);                               // f2xm1; fld1; faddp = 1.002^n
    c.put(&[0xd8, 0x4e, 0x48, 0xd9, 0x5e, 0x48]);                               // fmul [esi+0x48]; fstp [esi+0x48]
    // steps: the frame's loop took 1 (when it stepped, n > 0); take round(K n) - 1 more
    c.put(&[0x8b, 0x46, 0x44, 0x85, 0xc0, 0x7e, 0x00]); let j_check1 = c.n;    // mov eax,[esi+0x44]; test; jle check
    c.put(&[0x8b, 0x0d]); a(&mut c, t_n);                                       // mov ecx,[T_N]  (float bits)
    c.put(&[0x85, 0xc9, 0x7e, 0x00]); let j_check2 = c.n;                       // test ecx,ecx; jle check  (n == 0)
    c.put(&[0xd9, 0x05]); a(&mut c, t_n);                                       // fld [T_N]
    c.put(&[0xd8, 0x0d]); a(&mut c, ck);                                        // fmul K
    c.put(&[0xdb, 0x1d]); a(&mut c, t_r);                                       // fistp [T_R]
    c.put(&[0x03, 0x05]); a(&mut c, t_m);                                       // add eax,[T_M]  (the steps' own -1s)
    c.put(&[0x2b, 0x05]); a(&mut c, t_r);                                       // sub eax,[T_R]
    c.put(&[0x7f, 0x02, 0x31, 0xc0]);                                           // jg +2; xor eax,eax
    c.put(&[0x89, 0x46, 0x44]);                                                 // mov [esi+0x44],eax
    c.b[j_check1 - 1] = (c.n - j_check1) as u8; c.b[j_check2 - 1] = (c.n - j_check2) as u8;
    c.put(&[0x81, 0xbe, 0xb4, 0x01, 0x00, 0x00]); a(&mut c, (20 * RD_K) as usize);   // check: cmp [esi+0x1b4],20K
    c.put(&[0x7f, 0x00]); let j_sleep = c.n;                                    // jg sleep
    c.put(&[0x83, 0x7e, 0x44, 0x00, 0x75, 0x00]); let j_done = c.n;            // cmp [esi+0x44],0; jne done
    c.b[j_sleep - 1] = (c.n - j_sleep) as u8;
    c.put(&[0xc6, 0x46, 0x43, 0x01, 0x8b, 0x46, 0x08]);                         // sleep: mov byte [esi+0x43],1; mov eax,[esi+8]
    c.put(&[0x81, 0xa0, 0x5e, 0x07, 0x00, 0x00, 0xff, 0xff, 0xff, 0xfd]);       // and dword [eax+0x75e],~0x2000000
    c.b[j_done - 1] = (c.n - j_done) as u8;
    c.put(&[0x60, 0x56, 0xb8]); c.u32(rd_tail as usize);                        // done: pushad; push esi; call rd_tail
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);                               //       add esp,4; popad
    c.put(&[0xe9]); let jb = c.n; c.u32(0);                                     // jmp back (pop edi)
    let v = (rb(RD_BACK, PREF_BASE, dlc)) as i32 - (base + jb + 4) as i32;
    c.b[jb..jb + 4].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    // dt stub: sub esp,4 ; fstp dword [esp] ; push esi ; mov eax,rd_dt ; call eax ; add esp,8 ; (st0 = dt to step)
    //          fst dword [ebp-0x20] ; xor edi,edi ; jmp 0xfe59e83   (eax / ecx / edx are dead here)
    let dbase = base + 0x200;
    let mut c = Code { b: [0; 384], n: 0 };
    c.put(&[0x83, 0xec, 0x04, 0xd9, 0x1c, 0x24, 0x56, 0xb8]); c.u32(rd_dt as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x08, 0xd9, 0x55, 0xe0, 0x33, 0xff, 0xe9]);
    let jb = c.n; c.u32(0);
    let v = (rb(RD_DT_SITE + 5, PREF_BASE, dlc)) as i32 - (dbase + jb + 4) as i32;
    c.b[jb..jb + 4].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(0x200 + i) = c.b[i]; }
    // the call of the body update (0xfe54ae0, call 0xfe59660) -> wrapper: push ecx; push ecx; call rd_restore;
    // add esp,4; pop ecx; jmp 0xfe59660 (the true positions back before the update, see rd_restore)
    let wbase = base + 0x280;
    let mut c = Code { b: [0; 384], n: 0 };
    c.put(&[0x51, 0x51, 0xb8]); c.u32(rd_restore as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x59, 0xe9]);
    let jb = c.n; c.u32(0);
    let v = (rb(RD_UPDATE, PREF_BASE, dlc)) as i32 - (wbase + jb + 4) as i32;
    c.b[jb..jb + 4].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(0x280 + i) = c.b[i]; }
    // the counts x256 first, then the jumps in
    if !put_jmp(at(RD_DT_SITE), 5, dbase, vprot, fic) { return; }
    {
        let p = at(RD_CALL);
        if !vprot::write_nofault(p.add(1), &(wbase as i32 - (p as usize + 5) as i32).to_le_bytes()) { return; }
        if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, p, 5); }
    }
    for &s in RD_SETS.iter() {
        let p = at(s).add(3);
        if !vprot::write_nofault(p, &(1000 * RD_K).to_le_bytes()) { return; }
    }
    if put_jmp(at(RD_TAIL), 9, base, vprot, fic) { *dbg = 1; }
}

// ---------------------------------------------------------------- Decals: bullet holes stay much longer (playtest 004)
// EngineData's decal manager ([ZSysInterface+0x59] vfunc 4 = 0xff645d0 -> 0xff75530; a bullet hit registers its
// "BulletHole" there from HitmanDlc 0xfdd7cf2, other decals alike) keeps each entry's start time; its update
// (0xff75990..) fades an entry from 5 s on (fld/fsub qword [0xff90480] = 5.0 at 0xff75bcf / 0xff75bde, alpha = 255 -
// (t - 5) * [0xff904a0] (0.2) * 255) and deletes it at 10 s (fld qword [0xff90490] = 10.0 at 0xff75ac4); when one
// surface holds more than 50 (cmp eax,0x32 at 0xff7558e) the oldest is aged to start fading now (fsub [0xff90480] at
// 0xff755da). Those five operands now point at the plugin's own doubles: fade from DecalSeconds (c47turn.ini
// [Physics], default 300 s) over 10 s, and the per-surface limit is 127. The 5.0 / 10.0 constants themselves are
// shared with other code (0xff759e3, 0xff78128) and stay.
const ED_BASE: usize = 0x0ff6_0000;                         // EngineData.dll's preferred base
const DC_SITES: [(usize, usize, usize); 5] = [              // operand address, original target, our double (index)
    (0x0ff7_55dc, 0x0ff9_0480, 0), (0x0ff7_5bd1, 0x0ff9_0480, 0), (0x0ff7_5be0, 0x0ff9_0480, 0),
    (0x0ff7_5ac6, 0x0ff9_0490, 1), (0x0ff7_5be6, 0x0ff9_04a0, 2)];
const DC_CAP: usize = 0x0ff7_5590;                          // imm8 of cmp eax,0x32
static mut DC_ON: bool = true;
static mut DC_SECS: f64 = 300.0;
static mut DC_VALUES: [f64; 3] = [300.0, 310.0, 0.1];
/// Exported for tests: [0] 1 = patched (-1 unknown version, 0 off / not yet), [1] fade start (s), [2] removal (s),
/// [3] per-surface limit.
#[no_mangle]
pub static mut c47turn_decals: [u32; 4] = [0; 4];

unsafe fn decal_install(vprot: FnVirtualProtect, fic: usize) {
    let d = core::ptr::addr_of_mut!(c47turn_decals) as *mut u32;
    let mut ed = 0usize;
    for _ in 0..30_000 { ed = module(b"enginedata.dll") as usize; if ed != 0 { break; } }
    if ed == 0 { return; }
    let at = |va: usize| (rb(va, ED_BASE, ed)) as *mut u8;
    let ok = DC_SITES.iter().all(|&(s, t, _)| (at(s) as *const u32).read_unaligned() as usize == rb(t, ED_BASE, ed))
        && *at(DC_CAP - 2) == 0x83 && *at(DC_CAP - 1) == 0xf8 && *at(DC_CAP) == 0x32
        && (at(0x0ff9_0480) as *const f64).read_unaligned() == 5.0 && (at(0x0ff9_0490) as *const f64).read_unaligned() == 10.0;
    if !ok { *d = -1i32 as u32; return; }
    let v = core::ptr::addr_of_mut!(DC_VALUES) as *mut f64;
    let secs = if DC_SECS < 5.0 { 5.0 } else { DC_SECS };
    *v = secs; *v.add(1) = secs + 10.0; *v.add(2) = 0.1;
    for &(s, _, k) in DC_SITES.iter() {
        let p = at(s);
        if !vprot::write_nofault(p, &(v.add(k) as u32).to_le_bytes()) { return; }
        if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, p, 4); }
    }
    let p = at(DC_CAP);
    vprot::write_nofault(p, &[0x7f]);
    *d = 1; *d.add(1) = secs as u32; *d.add(2) = (secs + 10.0) as u32; *d.add(3) = *p as u32;
}

unsafe extern "system" fn worker(_: *mut u8) -> u32 {
    let k = module(b"kernel32.dll");
    let (sl, va, vp, fic) = (export(k, b"Sleep"), export(k, b"VirtualAlloc"), export(k, b"VirtualProtect"),
                             export(k, b"FlushInstructionCache"));
    if sl == 0 || va == 0 || vp == 0 { return 1; }
    let sleep: FnSleep = core::mem::transmute(sl);
    let gpi = export(k, b"GetPrivateProfileIntA");              // c47turn.ini [Turn] SteadyHead (missing = 0, owner 020)
    if gpi != 0 {
        let f: unsafe extern "system" fn(*const u8, *const u8, i32, *const u8) -> u32 = core::mem::transmute(gpi);
        INSTALL_DELAY = f(b"Turn\0".as_ptr(), b"InstallDelayMs\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8);
        HEAD_ON = f(b"Turn\0".as_ptr(), b"SteadyHead\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0;
        STD_SWAP = f(b"Turn\0".as_ptr(), b"StayDown\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        STD_SANE = f(b"Turn\0".as_ptr(), b"StayDownSlot\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        SPRINT_MOD = f(b"Move\0".as_ptr(), b"SprintModifier\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        RUN_RATE_FIX = f(b"Move\0".as_ptr(), b"RunRateFix\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        WALK_DIRS = f(b"Move\0".as_ptr(), b"WalkDirections\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        HEAVY_WALK = f(b"Move\0".as_ptr(), b"HeavyWalk\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        HEAVY_DIAG = f(b"Move\0".as_ptr(), b"HeavyDiagonal\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        SLOT_RECALC = f(b"Move\0".as_ptr(), b"SlotRecalc\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        SIDE_STEP = f(b"Move\0".as_ptr(), b"SideStep\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0;
        STRAFE_MIRROR = f(b"Move\0".as_ptr(), b"StrafeRight\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) == 1;
        SNEAK_MIRROR = f(b"Move\0".as_ptr(), b"SneakFwdRight\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) == 1;
        WALK_SRC = [f(b"Move\0".as_ptr(), b"StrafeLeftClip\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8).min(1),
                    f(b"Move\0".as_ptr(), b"StrafeRightClip\0".as_ptr(), if STRAFE_MIRROR { 2 } else { 1 }, core::ptr::addr_of!(INI) as *const u8).min(3)];
        for (i, key) in [&b"SneakFwdClip\0"[..], b"SneakBackClip\0", b"SneakLeftClip\0", b"SneakRightClip\0", b"SneakFwdLeftClip\0",
                         b"SneakFwdRightClip\0", b"SneakBackLeftClip\0", b"SneakBackRightClip\0"].iter().enumerate() {
            let d = if i == 5 && SNEAK_MIRROR { 2 } else { 1 };
            SNEAK_SRC[i] = f(b"Move\0".as_ptr(), key.as_ptr(), d, core::ptr::addr_of!(INI) as *const u8).min(if i == 5 { 2 } else { 1 });
        }
        STRAFE_PACE = [f(b"Move\0".as_ptr(), b"StrafeLeftPace\0".as_ptr(), 100, core::ptr::addr_of!(INI) as *const u8).clamp(30, 250),
                       f(b"Move\0".as_ptr(), b"StrafeRightPace\0".as_ptr(), 100, core::ptr::addr_of!(INI) as *const u8).clamp(30, 250)];
        SNEAK_PACE = f(b"Move\0".as_ptr(), b"SneakPace\0".as_ptr(), 100, core::ptr::addr_of!(INI) as *const u8).clamp(30, 250);
        SIDE_SPEED = f(b"Move\0".as_ptr(), b"SideStepSpeed\0".as_ptr(), 110, core::ptr::addr_of!(INI) as *const u8).clamp(50, 200);
        CROUCH_PASS = f(b"Move\0".as_ptr(), b"CrouchStepPass\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0;
        CROUCH_DATA = f(b"Move\0".as_ptr(), b"CrouchClipData\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        CROUCH_REL_SWAP = f(b"Move\0".as_ptr(), b"CrouchReleaseSwap\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        CROUCH_STEPS = f(b"Move\0".as_ptr(), b"CrouchSteps\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0;
        CROUCH_SPEED = f(b"Move\0".as_ptr(), b"CrouchSpeed\0".as_ptr(), 100, core::ptr::addr_of!(INI) as *const u8).clamp(30, 250);
        SNEAK_HC = f(b"Move\0".as_ptr(), b"ContractsSneak\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        DRAG_BREAK = f(b"Move\0".as_ptr(), b"SprintBreaksDrag\0".as_ptr(), 10, core::ptr::addr_of!(INI) as *const u8).min(300);
        CL_ON = f(b"Move\0".as_ptr(), b"DisguiseNoSkip\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        CL_FULL = (f(b"Move\0".as_ptr(), b"DisguiseFull\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0) as u8;
        let hp = f(b"Move\0".as_ptr(), b"DisguiseHold\0".as_ptr(), 50, core::ptr::addr_of!(INI) as *const u8) as i64;
        CL_HOLD = (if hp > 100 { 100 } else if hp < 0 { 0 } else { hp }) as f64 / 100.0;
        GC_ON = f(b"Garrote\0".as_ptr(), b"FreeCamera\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        GA_ON = f(b"Garrote\0".as_ptr(), b"NoActionBreak\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        GE_ON = f(b"Garrote\0".as_ptr(), b"PlayThrough\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::ORB_ON = f(b"Camera\0".as_ptr(), b"Unlocked\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::REL_MOVE = f(b"Camera\0".as_ptr(), b"UnlockedMove\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::REL_DPS = f(b"Camera\0".as_ptr(), b"UnlockedTurnSpeed\0".as_ptr(), 360, core::ptr::addr_of!(INI) as *const u8).clamp(60, 2000) as f32;
        camera::FREE_LOOK = f(b"Camera\0".as_ptr(), b"FreeLook\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::FOLLOW_LIVE = f(b"Camera\0".as_ptr(), b"FollowLive\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::HEAD_FOLLOW = f(b"Camera\0".as_ptr(), b"HeadFollow\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::HEAD_PITCH = f(b"Camera\0".as_ptr(), b"HeadPitch\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::PITCH_UP = (f(b"Camera\0".as_ptr(), b"HeadPitchUp\0".as_ptr(), 30, core::ptr::addr_of!(INI) as *const u8) as f32).max(0.0).min(60.0);
        camera::LOOK_DOWN_BODY = f(b"Camera\0".as_ptr(), b"LookDownBody\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::PITCH_DOWN = (f(b"Camera\0".as_ptr(), b"HeadPitchDown\0".as_ptr(), 40, core::ptr::addr_of!(INI) as *const u8) as f32).max(0.0).min(60.0);
        camera::PICKUP_HEAD = f(b"Camera\0".as_ptr(), b"PickupHeadFollow\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::SNEAK_LOOK = f(b"Move\0".as_ptr(), b"SneakLookAhead\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::HEAD_DEG = (f(b"Camera\0".as_ptr(), b"HeadFollowAngle\0".as_ptr(), 40, core::ptr::addr_of!(INI) as *const u8) as i32).clamp(0, 180) as f32;
        camera::BODY_DPS = (f(b"Camera\0".as_ptr(), b"BodyTurnSpeed\0".as_ptr(), 120, core::ptr::addr_of!(INI) as *const u8) as i32).clamp(10, 2000) as f32;   // a3-ini: a negative value read as 4e9
        camera::NECK_DEG = (f(b"Camera\0".as_ptr(), b"HeadNeckLimit\0".as_ptr(), 60, core::ptr::addr_of!(INI) as *const u8) as f32).max(10.0).min(85.0);
        // c47menu.ini [Menu] CameraHooks=0 (the ini beside ours; no file = 1): the stock camera, so no follow-camera hook here
        // either (GC_SITE: the fibre-wire camera, the unlocked orbit, free look; HeadFollow lives off free look)
        if f(b"Menu\0".as_ptr(), b"CameraHooks\0".as_ptr(), 1, menu_ini().as_ptr()) == 0 {
            GC_ON = false; camera::ORB_ON = false; camera::FREE_LOOK = false;
        }
        feet::ON = f(b"Move\0".as_ptr(), b"FootStance\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0;
        feet::DEBUG_FLOORS = f(b"Move\0".as_ptr(), b"FootStanceDebug\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0;
        crouch_legs::ON = f(b"Move\0".as_ptr(), b"CrouchLegs\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        crouch_legs::SNEAK_ON = f(b"Move\0".as_ptr(), b"SneakLegs\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        crouch_legs::PHASE_ON = f(b"Move\0".as_ptr(), b"CrouchLegPhase\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        crouch_legs::KEEP_CLIP = f(b"Move\0".as_ptr(), b"CrouchKeepClip\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        RD_ON = f(b"Physics\0".as_ptr(), b"RagdollTime\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        let ds = (f(b"Physics\0".as_ptr(), b"DecalSeconds\0".as_ptr(), 300, core::ptr::addr_of!(INI) as *const u8) as i32).clamp(0, 86400);   // negative: off (it was 4e9 s)
        DC_ON = ds != 0; DC_SECS = ds as f64;
        RD_INTERP = f(b"Physics\0".as_ptr(), b"RagdollSmooth\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
    }
    VQ = export(k, b"VirtualQuery");
    let valloc: FnVirtualAlloc = core::mem::transmute(va);
    vprot::init(vp, export(k, b"WriteProcessMemory"), export(k, b"GetEnvironmentVariableA"), sl, export(k, b"VirtualQuery"));   // Q28
    let vprot: FnVirtualProtect = vprot::vp_fn();          // never re-protects a page another plugin is writing
    // HitmanDlc loads after the ASI plugins: wait for it (up to ~2 minutes)
    let mut dlc = core::ptr::null();
    for _ in 0..120_000 { dlc = module(b"hitmandlc.dlc"); if !dlc.is_null() { break; } sleep(1); }
    if dlc.is_null() { return 1; }
    let dlc = dlc as usize;
    reloc::dlc_wait_relocated(dlc, PREF_BASE, 5000, sleep);   // listed before relocated under the real ASI loader (common/reloc.rs)
    if INSTALL_DELAY > 0 && INSTALL_DELAY < 20000 { sleep(INSTALL_DELAY); }   // tests: install later than c47menu
    GC_DLC = dlc;
    sprint_install(dlc, valloc, vprot, fic);
    if CL_ON { disguise_install(dlc, valloc, vprot, fic); }
    garrote_install(dlc, valloc, vprot, fic);
    if RD_ON { ragdoll_install(dlc, valloc, vprot, fic); }
    if camera::HEAD_FOLLOW || camera::PICKUP_HEAD || camera::SNEAK_LOOK || SIDE_STEP { head_install(dlc, valloc, vprot, fic); }
    if DC_ON { decal_install(vprot, fic); }
    if feet::ON { feet::install(dlc, vprot); }
    if crouch_legs::ON || crouch_legs::SNEAK_ON { crouch_legs::install(dlc, vprot); }
    let site = (rb(SITE, PREF_BASE, dlc)) as *mut u8;
    for i in 0..ORIG.len() { if *site.add(i) != ORIG[i] { STATE = -1; return 1; } }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return 1; }
    let stub = build(mem, dlc);
    let rel = (stub as i32 - (site as usize + 5) as i32).to_le_bytes();
    // the 4 trailing NOPs and the rel32 first, the jmp opcode last, so the site is never half a jump (write_nofault)
    if !vprot::write_nofault(site, &[0xe9, rel[0], rel[1], rel[2], rel[3], 0x90, 0x90, 0x90, 0x90]) { return 1; }
    if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, site, ORIG.len()); }
    STATE = 1;
    0
}

#[no_mangle]
pub extern "system" fn DllMainCRTStartup(_h: *mut u8, reason: u32, _r: *mut u8) -> i32 {
    if reason == 1 {
        unsafe {
            let gmfn = export(module(b"kernel32.dll"), b"GetModuleFileNameA");
            if gmfn != 0 {                                        // ini = this DLL's path with .ini
                let gmfn: unsafe extern "system" fn(*mut u8, *mut u8, u32) -> u32 = core::mem::transmute(gmfn);
                let p = core::ptr::addr_of_mut!(INI) as *mut u8;
                let n = gmfn(_h, p, 260) as usize;
                let mut dot = n; let mut i = n;
                while i > 0 { i -= 1; if *p.add(i) == b'.' { dot = i; break; } if *p.add(i) == b'\\' { break; } }
                for (j, c) in b".ini\0".iter().enumerate() { *p.add(dot + j) = *c; }
            }
            let ct = export(module(b"kernel32.dll"), b"CreateThread");
            if ct != 0 {                                          // no work under the loader lock
                let ct: FnCreateThread = core::mem::transmute(ct);
                ct(core::ptr::null_mut(), 0, worker, core::ptr::null_mut(), 0, core::ptr::null_mut());
            }
        }
    }
    1
}
