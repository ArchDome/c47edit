//! c47turn: steady turning on the spot for Hitman: Codename 47 (load as scripts\c47turn.asi via the ASI loader).
//!
//! 47's position is pivot + (centre of the box around his two feet), rotated into the world (HitmanDlc 0xfde3120,
//! the "SetBox" code). While he turns on the spot the turn animation steps his feet, the box centre wanders and he -
//! and the follow camera - sway in a 3-4 cm loop about every 24 frames: the "jittery turn".
//! Fix: just before that sum (0xfde358f), for the player only (vtable 0xfec9eb4) and only while his velocity x/z
//! (+0x2eda / +0x2ee2) is exactly zero, keep the world-space offset x/z at the value it had when he stopped. Moving
//! -> the engine's value again. Measured headless: turn-in-place drift 8.1 cm -> 0.01 cm, walking unchanged.
//! SteadyHead (c47turn.ini [Turn], default 1): the turn-in-place animation also rocks his head and shoulders from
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

mod camera;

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
            if ok { return base; }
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

struct Code { b: [u8; 256], n: usize }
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
static mut HEAD_ON: bool = true;
static mut INI: [u8; 300] = [0; 300];

/// Game thread, every player position step: turn slots = standing-pose slot (copied only when they differ).
unsafe extern "C" fn head_fix(hero: usize) {
    if !HEAD_ON { return; }
    let std = (hero + SLOT_STD) as *const u8;
    if rd32(std) == 0 { return; }                                 // not set up yet
    for t in SLOT_TURN {
        let d = (hero + t) as *mut u8;
        if rd32(d) == 0 { return; }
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
    let code_at = frozen + 16;
    let mut c = Code { b: [0; 256], n: 0 };
    c.put(&[0x8b, 0x06, 0x3d]); c.u32(HERO_VTABLE - PREF_BASE + dlc);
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
    let back = BACK - PREF_BASE + dlc;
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
static mut RUN_SIDE: u32 = 0;
/// Exported for tests: [0] state word before, [1] after the fix, [2] RUN_SIDE, [3] input frames seen.
#[no_mangle]
pub static mut c47turn_sprint: [u32; 4] = [0; 4];

unsafe extern "C" fn sprint_fix(hero: usize) {
    let p = (hero + 0x3034) as *mut u32;
    let mut st = p.read_unaligned();
    let dbg = core::ptr::addr_of_mut!(c47turn_sprint) as *mut u32;
    *dbg = st; *dbg.add(3) = (*dbg.add(3)).wrapping_add(1);
    RUN_SIDE = 0;
    if st & 2 != 0 {
        if st & 0x20_0000 != 0 {                                     // dragging a body: never run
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
    camera::orbit_input(hero);                                       // unlocked camera mode (camera.rs)
}

/// Input stub: mov eax,[esi] ; cmp eax,HERO ; jne orig ; pushad ; push esi ; call sprint_fix ; add esp,4 ; popad
/// orig: mov eax,[esi+0x3034] ; jmp back
unsafe fn build_input(mem: *mut u8, dlc: usize) -> usize {
    let code_at = mem as usize;
    let mut c = Code { b: [0; 256], n: 0 };
    c.put(&[0x8b, 0x06, 0x3d]); c.u32(HERO_VTABLE - PREF_BASE + dlc);
    c.put(&[0x75, 0x00]); let j = c.n;
    c.put(&[0x60, 0x56, 0xb8]); c.u32(sprint_fix as usize);
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04, 0x61]);
    c.b[j - 1] = (c.n - j) as u8;
    c.put(&IN_ORIG);
    c.put(&[0xe9]); let jb = c.n; c.u32(0);
    let v = (IN_SITE + 6 - PREF_BASE + dlc) as i32 - (code_at + jb + 4) as i32;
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
    let mut c = Code { b: [0; 256], n: 0 };
    c.put(&[0x83, 0x3d]); c.u32(core::ptr::addr_of!(RUN_SIDE) as usize); c.put(&[0x00]);
    c.put(&[0x74, 0x00]); let j1 = c.n;
    c.put(&[0x8b, 0x06, 0x3d]); c.u32(HERO_VTABLE - PREF_BASE + dlc);
    c.put(&[0x75, 0x00]); let j2 = c.n;
    c.put(&[0xf6, 0x86, 0x34, 0x30, 0x00, 0x00, 0x18]);
    c.put(&[0x74, 0x00]); let j3 = c.n;
    c.put(&[0xe9]); let js = c.n; c.u32(0);
    let orig = c.n;
    for j in [j1, j2, j3] { c.b[j - 1] = (orig - j) as u8; }
    c.put(&RUNDIR_ORIG);
    c.put(&[0xe9]); let jb = c.n; c.u32(0);
    let v = (RUNDIR_SKIP - PREF_BASE + dlc) as i32 - (code_at + js + 4) as i32;
    c.b[js..js + 4].copy_from_slice(&v.to_le_bytes());
    let v = (RUNDIR_SITE + 6 - PREF_BASE + dlc) as i32 - (code_at + jb + 4) as i32;
    c.b[jb..jb + 4].copy_from_slice(&v.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    code_at
}

/// jmp site -> stub, the rest of the overwritten bytes NOPs (rel32 + NOPs first, the opcode last).
unsafe fn put_jmp(site: *mut u8, len: usize, stub: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let mut old = 0u32;
    if vprot(site, len, 0x40, &mut old) == 0 { return false; }
    let rel = (stub as i32 - (site as usize + 5) as i32).to_le_bytes();
    for i in 5..len { *site.add(i) = 0x90; }
    for i in 0..4 { *site.add(1 + i) = rel[i]; }
    *site = 0xe9;
    vprot(site, len, old, &mut old);
    if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, site, len); }
    true
}

/// Exported for tests: 1 = sprint hooks in, 0 = not (yet / switched off), -1 = unknown game version.
static mut SPRINT_STATE: i32 = 0;
#[no_mangle]
pub extern "system" fn c47turn_sprint_state() -> i32 { unsafe { SPRINT_STATE } }

unsafe fn sprint_install(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) {
    let a = (IN_SITE - PREF_BASE + dlc) as *mut u8; let b = (RUNDIR_SITE - PREF_BASE + dlc) as *mut u8;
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
static mut CL_STATE: i32 = 0;
/// For tests: 1 = disguise hooks in, 0 = off / not yet, -1 = unknown game version; +2 = the swap flag is set.
#[no_mangle]
pub extern "system" fn c47turn_disguise_state() -> i32 { unsafe { CL_STATE + if CL_SWAPPED != 0 && CL_STATE == 1 { 2 } else { 0 } } }

unsafe fn disguise_install(dlc: usize, valloc: FnVirtualAlloc, vprot: FnVirtualProtect, fic: usize) {
    let at = |va: usize| (va - PREF_BASE + dlc) as *mut u8;
    let same = |p: *mut u8, o: &[u8]| (0..o.len()).all(|i| *p.add(i) == o[i]);
    let thunk_ok = |va: usize, disp: u32| { let p = at(va); same(p, &[0x8b, 0x01, 0xff, 0xa0]) && (p.add(4) as *const u32).read_unaligned() == disp };
    if !CL_START.iter().all(|&s| same(at(s), &CL_START_ORIG)) || !same(at(CL_CANCEL), &CL_CANCEL_ORIG)
        || !CL_THUNK.iter().all(|&(s, d)| thunk_ok(s, d)) { CL_STATE = -1; return; }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return; }
    let flag = core::ptr::addr_of_mut!(CL_SWAPPED) as usize;
    let rel = |from_end: usize, to: usize| (to as i32 - from_end as i32).to_le_bytes();
    let emit = |off: usize, c: &Code| { for i in 0..c.n { *mem.add(off + i) = c.b[i]; } mem as usize + off };
    // start stub (called instead of `push "Change_Clothes"`): flag = 0, then leave the string pushed under the return
    //   mov byte [flag],0 ; push dword [esp] ; mov dword [esp+4], str ; ret
    let mut c = Code { b: [0; 256], n: 0 };
    c.put(&[0xc6, 0x05]); c.u32(flag); c.put(&[0x00]);
    c.put(&[0xff, 0x34, 0x24]);
    c.put(&[0xc7, 0x44, 0x24, 0x04]); c.u32(CL_STRING - PREF_BASE + dlc);
    c.put(&[0xc3]);
    let s_start = emit(0, &c);
    // frame-60 thunk stubs: mov byte [flag],1 ; mov eax,[ecx] ; jmp [eax+X]
    let mut s_thunk = [0usize; 2];
    for (k, &(_, disp)) in CL_THUNK.iter().enumerate() {
        let mut c = Code { b: [0; 256], n: 0 };
        c.put(&[0xc6, 0x05]); c.u32(flag); c.put(&[0x01]);
        c.put(&[0x8b, 0x01, 0xff, 0xa0]); c.u32(disp as usize);
        s_thunk[k] = emit(0x40 + 0x20 * k, &c);
    }
    // cancel stub: test al,al ; jz skip ; cmp byte [flag],0 ; jne cancel ; and dword [esi+0x3034],~0x380007f ;
    // skip: jmp site_after_cancel ; cancel: mov eax,[esi] ; jmp cancel_path
    let base = mem as usize + 0x100;
    let mut c = Code { b: [0; 256], n: 0 };
    c.put(&[0x84, 0xc0, 0x74, 0x00]); let j_skip = c.n;
    c.put(&[0x80, 0x3d]); c.u32(flag); c.put(&[0x00]);
    c.put(&[0x75, 0x00]); let j_cancel = c.n;
    c.put(&[0x81, 0xa6, 0x34, 0x30, 0x00, 0x00]); c.u32(!0x0380_007fu32 as usize);
    let skip = c.n; c.b[j_skip - 1] = (skip - j_skip) as u8;
    c.put(&[0xe9]); let r1 = c.n; c.u32(0);
    let cancel = c.n; c.b[j_cancel - 1] = (cancel - j_cancel) as u8;
    c.put(&[0x8b, 0x06, 0xe9]); let r2 = c.n; c.u32(0);
    let v = rel(base + r1 + 4, CL_CANCEL + 0x27 - PREF_BASE + dlc);       // 0xfdf1364
    c.b[r1..r1 + 4].copy_from_slice(&v);
    let v = rel(base + r2 + 4, CL_CANCEL + 6 - PREF_BASE + dlc);          // 0xfdf1343 (after mov eax,[esi])
    c.b[r2..r2 + 4].copy_from_slice(&v);
    let s_cancel = emit(0x100, &c);
    // patch: the cancel check and the thunks with jumps, the start sites with calls
    let ok = put_jmp(at(CL_CANCEL), 6, s_cancel, vprot, fic)
        && CL_THUNK.iter().enumerate().all(|(k, &(s, _))| put_jmp(at(s), 8, s_thunk[k], vprot, fic));
    if !ok { return; }
    for &s in CL_START.iter() {
        let p = at(s); let mut old = 0u32;
        if vprot(p, 5, 0x40, &mut old) == 0 { return; }
        let r = rel(p as usize + 5, s_start);
        for i in 0..4 { *p.add(1 + i) = r[i]; }
        *p = 0xe8;
        vprot(p, 5, old, &mut old);
        if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, p, 5); }
    }
    CL_STATE = 1;
}

// ---------------------------------------------------------------- Garrote: free camera + no action break-out
// The strangle (HitmanDlc 0xfde7db0) sets bit 0x8000000 in 47's state word [hero+0x3034], plays the strangle animation
// (slot +0x2e25 / +0x2e21) and registers an animation callback (frame 40 / 100: 0xfdb2800(.., 0xfdf2250)) that ends
// it (0xfde7d70 clears the bit). Measured stock (scratch/wire_probe.py, the real kill of test_garrote_real): the bit is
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

fn wrap_pi(mut a: f32) -> f32 {
    const TAU: f32 = 6.283_185_3;
    while a > 3.141_592_7 { a -= TAU; }
    while a < -3.141_592_7 { a += TAU; }
    a
}

fn sin_cos(a: f32) -> (f32, f32) {                       // |a| <= pi: series on a/4, then two double-angle steps
    let x = a * 0.25; let x2 = x * x;
    let mut s = x * (1.0 - x2 / 6.0 * (1.0 - x2 / 20.0 * (1.0 - x2 / 42.0)));
    let mut c = 1.0 - x2 / 2.0 * (1.0 - x2 / 12.0 * (1.0 - x2 / 30.0));
    for _ in 0..2 { let (s2, c2) = (2.0 * s * c, c * c - s * s); s = s2; c = c2; }
    (s, c)
}

/// Game thread, every follow-camera update, right after it read its target's matrix into [ebp-0x14c].
unsafe extern "C" fn garrote_cam(target: usize, ebp: usize) {
    let dbg = core::ptr::addr_of_mut!(c47turn_garrote) as *mut u32;
    *dbg.add(5) = (*dbg.add(5)).wrapping_add(1);
    if target < 0x10000 || rd32(target as *const u8) as usize != HERO_VTABLE - PREF_BASE + GC_DLC { return; }
    let si = rd32(rd32((SYS_IAT - PREF_BASE + GC_DLC) as *const u8) as *const u8) as usize;
    if si < 0x10000 { return; }
    let cur = ((si + 0xa95) as *const f32).read_unaligned();
    let speed = ((si + 0x37dd) as *const f64).read_unaligned() as f32;
    let st = rd32((target + 0x3034) as *const u8);
    if st & STRANGLE != 0 && GC_ON {
        *dbg.add(4) = (*dbg.add(4)).wrapping_add(1);
        let d = GC_PREV - cur;                                         // same sign as 47's turn (0xfdf106a)
        if GC_HAVE && d == d { GC_YAW = wrap_pi(GC_YAW - d * speed * 0.1 * 0.017_453_292); }
    } else if GC_YAW != 0.0 {
        GC_YAW *= 0.85;                                                // back behind 47 in ~0.5 s
        if GC_YAW.abs() < 0.002 { GC_YAW = 0.0; }
    }
    let m = (ebp - 0x14c) as *mut f32;
    let yaw = wrap_pi(GC_YAW + camera::orbit_frame(m, cur, GC_PREV, GC_HAVE, speed));   // + unlocked camera mode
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
    let at = |va: usize| (va - PREF_BASE + dlc) as *mut u8;
    let same = |p: *mut u8, o: &[u8]| (0..o.len()).all(|i| *p.add(i) == o[i]);
    let dbg = core::ptr::addr_of_mut!(c47turn_garrote) as *mut u32;
    GC_DLC = dlc;
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return; }
    let jrel = |c: &mut Code, base: usize, to: usize| { c.put(&[0xe9]); let p = c.n; c.u32(0);
        let v = (to as i32 - (base + p + 4) as i32).to_le_bytes(); c.b[p..p + 4].copy_from_slice(&v); };
    if GC_ON || camera::ORB_ON {
        if !same(at(GC_SITE), &GC_ORIG) { *dbg = -1i32 as u32; } else {
            // pushad ; push ebp ; push dword [ebp-0x20] ; call garrote_cam ; add esp,8 ; popad ; (orig) ; jmp back
            let base = mem as usize;
            let mut c = Code { b: [0; 256], n: 0 };
            c.put(&[0x60, 0x55, 0xff, 0x75, 0xe0, 0xb8]); c.u32(garrote_cam as usize);
            c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x08, 0x61]);
            c.put(&GC_ORIG);
            jrel(&mut c, base, GC_SITE + 6 - PREF_BASE + dlc);
            for i in 0..c.n { *mem.add(i) = c.b[i]; }
            if put_jmp(at(GC_SITE), 6, base, vprot, fic) { *dbg = 1; }
        }
    }
    if GA_ON {
        if !same(at(GA_SITE), &GA_ORIG) { *dbg.add(1) = -1i32 as u32; } else {
            // cmp ebx,[esi+0x96d] ; jne next ; test dword [esi+0x3034],STRANGLE ; jnz drop ; jmp do
            // drop: inc dword [count] ; jmp skip ; next: jmp NEXT
            let base = mem as usize + 0x200;
            let mut c = Code { b: [0; 256], n: 0 };
            c.put(&[0x3b, 0x9e, 0x6d, 0x09, 0x00, 0x00]);
            c.put(&[0x75, 0x00]); let j_next = c.n;
            c.put(&[0xf7, 0x86, 0x34, 0x30, 0x00, 0x00]); c.u32(STRANGLE as usize);
            c.put(&[0x75, 0x00]); let j_drop = c.n;
            jrel(&mut c, base, GA_DO - PREF_BASE + dlc);
            c.b[j_drop - 1] = (c.n - j_drop) as u8;
            c.put(&[0xff, 0x05]); c.u32(dbg.add(2) as usize);
            jrel(&mut c, base, GA_SKIP - PREF_BASE + dlc);
            c.b[j_next - 1] = (c.n - j_next) as u8;
            jrel(&mut c, base, GA_NEXT - PREF_BASE + dlc);
            for i in 0..c.n { *mem.add(0x200 + i) = c.b[i]; }
            if !put_jmp(at(GA_SITE), 12, base, vprot, fic) { return; }
        }
        if *dbg.add(1) == -1i32 as u32 { return; }
        if !same(at(GP_SITE), &GP_ORIG) { *dbg.add(1) = -1i32 as u32; return; }
        // mov eax,[ecx] ; cmp eax,HERO ; jne orig ; test dword [ecx+0x3034],STRANGLE ; jz orig ; inc [count] ; ret 8
        // orig: push -1 ; push 0xfead02b (relocated) ; jmp site+7
        let base = mem as usize + 0x300;
        let mut c = Code { b: [0; 256], n: 0 };
        c.put(&[0x8b, 0x01, 0x3d]); c.u32(HERO_VTABLE - PREF_BASE + dlc);
        c.put(&[0x75, 0x00]); let j1 = c.n;
        c.put(&[0xf7, 0x81, 0x34, 0x30, 0x00, 0x00]); c.u32(STRANGLE as usize);
        c.put(&[0x74, 0x00]); let j2 = c.n;
        c.put(&[0xff, 0x05]); c.u32(dbg.add(6) as usize);
        c.put(&[0xc2, 0x08, 0x00]);
        c.b[j1 - 1] = (c.n - j1) as u8; c.b[j2 - 1] = (c.n - j2) as u8;
        c.put(&[0x6a, 0xff, 0x68]); c.u32(0x0fea_d02b - PREF_BASE + dlc);
        jrel(&mut c, base, GP_SITE + 7 - PREF_BASE + dlc);
        for i in 0..c.n { *mem.add(0x300 + i) = c.b[i]; }
        if put_jmp(at(GP_SITE), 7, base, vprot, fic) { *dbg.add(1) = 1; }
    }
}

unsafe extern "system" fn worker(_: *mut u8) -> u32 {
    let k = module(b"kernel32.dll");
    let (sl, va, vp, fic) = (export(k, b"Sleep"), export(k, b"VirtualAlloc"), export(k, b"VirtualProtect"),
                             export(k, b"FlushInstructionCache"));
    if sl == 0 || va == 0 || vp == 0 { return 1; }
    let sleep: FnSleep = core::mem::transmute(sl);
    let gpi = export(k, b"GetPrivateProfileIntA");              // c47turn.ini [Turn] SteadyHead (missing = 1)
    if gpi != 0 {
        let f: unsafe extern "system" fn(*const u8, *const u8, i32, *const u8) -> u32 = core::mem::transmute(gpi);
        HEAD_ON = f(b"Turn\0".as_ptr(), b"SteadyHead\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        SPRINT_MOD = f(b"Move\0".as_ptr(), b"SprintModifier\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        CL_ON = f(b"Move\0".as_ptr(), b"DisguiseNoSkip\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        GC_ON = f(b"Garrote\0".as_ptr(), b"FreeCamera\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        GA_ON = f(b"Garrote\0".as_ptr(), b"NoActionBreak\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
        camera::ORB_ON = f(b"Camera\0".as_ptr(), b"Unlocked\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0;
    }
    let valloc: FnVirtualAlloc = core::mem::transmute(va);
    let vprot: FnVirtualProtect = core::mem::transmute(vp);
    // HitmanDlc loads after the ASI plugins: wait for it (up to ~2 minutes)
    let mut dlc = core::ptr::null();
    for _ in 0..120_000 { dlc = module(b"hitmandlc.dlc"); if !dlc.is_null() { break; } sleep(1); }
    if dlc.is_null() { return 1; }
    let dlc = dlc as usize;
    sprint_install(dlc, valloc, vprot, fic);
    if CL_ON { disguise_install(dlc, valloc, vprot, fic); }
    garrote_install(dlc, valloc, vprot, fic);
    let site = (SITE - PREF_BASE + dlc) as *mut u8;
    for i in 0..ORIG.len() { if *site.add(i) != ORIG[i] { STATE = -1; return 1; } }
    let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
    if mem.is_null() { return 1; }
    let stub = build(mem, dlc);
    let mut old = 0u32;
    if vprot(site, ORIG.len(), 0x40, &mut old) == 0 { return 1; }
    let rel = (stub as i32 - (site as usize + 5) as i32).to_le_bytes();
    // write the 4 trailing NOPs and the rel32 first, the jmp opcode last, so the site is never half a jump
    for i in 5..9 { *site.add(i) = 0x90; }
    for i in 0..4 { *site.add(1 + i) = rel[i]; }
    *site = 0xe9;
    vprot(site, ORIG.len(), old, &mut old);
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
