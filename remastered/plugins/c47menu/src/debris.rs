//! c47menu: debris keeps falling at any frame rate (DebrisGravity; split out of lib.rs - see lib.rs for the list).
#![allow(unused_imports)]
use crate::*;

// ---------------------------------------------------------------- DebrisGravity (physics fix)
// Broken glass, bottles and vases are quasi-rigid bodies (Z:\Engine\Dynamics\Source\quasirigid..., HitmanDlc).
// Per body per frame 0xfe69a60 runs one simulation step of min(dt, 0.05) s (0xfe69c30, which returns the step's
// motion "energy" E, scaled per second) and then decides whether the body goes to sleep (byte [body+0xe0] = 0 =
// frozen where it is, also in mid-air):
//     a4 = a4 * 0.9 + E;   if (a4 < a8) sleep;   a8 = a8 * 1.004        (a4 starts at 4000, a8 at 500)
// and 0xfe69c30 counts [body+0xa0] down by one per step - sleep at 0. The count is set when a body is woken: 400 at
// creation (0xfe6685a), 1000 (0xfe67180, 0xfe677c5, 0xfe67822, 0xfe679e1) or 200 (0xfe67900, 0xfe679b3: what the
// skylight's pieces get - measured, tools/scratch/glass_sleep_probe.py: a hardware write watch on a piece's +0xe0
// caught 0xfe69c9d, the count reaching 0).
// All of that is per FRAME: tuned for ~30 fps. At 165 fps the 200 steps are gone after 1.2 s (6.7 s at 30 fps) and
// every piece of the C1_4 skylight is frozen at the same moment, several in mid-air (playtest 003); the energy
// threshold alone would also stop a piece that has only just started to fall within ~0.1 s.
// Fix: the block at 0xfe69bea (58 bytes, ends at 0xfe69c24 = the function's common exit) jumps to a stub doing the
// same with n = clamp(dt, 0, 0.05) * 30 "30-fps frames": a4 = a4 * 0.9^n + E * n, a8 = a8 * 1.004^n (powers by
// f2xm1: |n * log2 k| < 1). The step count becomes time: every stored count is x32 (DG_K) and the stub takes off
// round(32 n) - 1 more after the step's own -1 (sleep when it reaches 0), i.e. 32 per 30-fps frame at any frame
// rate (5.8 per frame at 165 fps; under 1/960 s frames a count stops shrinking - harmless, energy still decides).
// At 30 fps n = 1: exactly the stock numbers. Bodies at rest still go to sleep as before, so the cost is only the
// extra seconds a falling piece is simulated (as long as at 30 fps).
pub(crate) const DG_SITE: usize = 0x0fe6_9bea;
pub(crate) const DG_ORIG: [u8; 8] = [0xd9, 0x86, 0xa4, 0x00, 0x00, 0x00, 0xdc, 0x0d];   // fld [esi+0xa4]; fmul qword [..
pub(crate) const DG_BACK: usize = 0x0fe6_9c24;                                          // xor eax,eax; pop esi; ... ret 4
// mov dword [esi+0xa0], n (modrm 0x86; the constructor's is [ebp+0xa0], 0x85): site, modrm, stock count
pub(crate) const DG_STEPS: [(usize, u8, u32); 7] = [(0x0fe6_685a, 0x85, 400), (0x0fe6_7180, 0x86, 1000),
    (0x0fe6_77c5, 0x86, 1000), (0x0fe6_7822, 0x86, 1000), (0x0fe6_7900, 0x86, 200), (0x0fe6_79b3, 0x86, 200),
    (0x0fe6_79e1, 0x86, 1000)];
pub(crate) const DG_K: u32 = 32;

pub(crate) unsafe fn dg_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let at = |va: usize| (rb(va, PREF_BASE, dlc)) as *mut u8;
    let site = at(DG_SITE);
    if !same(site, &DG_ORIG) || !same(at(DG_BACK), &[0x33, 0xc0, 0x5e]) { return false; }
    let orig = |m: u8, n: u32| { let v = n.to_le_bytes(); [0xc7, m, 0xa0, 0x00, 0x00, 0x00, v[0], v[1], v[2], v[3]] };
    if !DG_STEPS.iter().all(|&(s, m, n)| same(at(s), &orig(m, n))) { return false; }
    // constants at mem+0x100
    let k = mem.add(0x100) as *mut f32;
    *k = 0.05; *k.add(1) = 30.0;
    *k.add(2) = -0.152_003_1;            // log2(0.9)
    *k.add(3) = 0.005_758_9;             // log2(1.004)
    *k.add(4) = DG_K as f32;
    let tmp = mem.add(0x120) as usize;   // round(n * K) (one game thread: a plain scratch dword)
    let ka = |i: usize| (k as usize + 4 * i) as u32;
    let mut c = Code { b: [0; 512], n: 0 };
    // st0 = E (this frame's step energy, or 0.0)
    c.put(&[0xa1]); c.u32(rb(SYS_IAT, PREF_BASE, dlc));            // mov eax, [import g_pSysInterface]
    c.put(&[0x8b, 0x00]);                                          // mov eax, [eax]
    c.put(&[0xdd, 0x80]); c.u32(0x37c5);                           // fld qword [eax+0x37c5]   game time
    c.put(&[0xdc, 0xa0]); c.u32(0x37cd);                           // fsub qword [eax+0x37cd]  - last frame's = dt
    c.put(&[0xd9, 0x05]); c.u32(ka(0) as usize);                   // fld 0.05          (.05, dt, E)
    c.put(&[0xdb, 0xf1]);                                          // fcomi st, st(1)
    c.put(&[0xdb, 0xc1]);                                          // fcmovnb st, st(1)  (.05 >= dt -> dt)
    c.put(&[0xdd, 0xd9]);                                          // fstp st(1)        (m, E)
    c.put(&[0xd9, 0xee]);                                          // fldz              (0, m, E)
    c.put(&[0xdb, 0xf1]);                                          // fcomi st, st(1)
    c.put(&[0xda, 0xc1]);                                          // fcmovb st, st(1)   (0 < m -> m)
    c.put(&[0xdd, 0xd9]);                                          // fstp st(1)        (m, E)
    c.put(&[0xd8, 0x0d]); c.u32(ka(1) as usize);                   // fmul 30.0         (n, E)
    // step count in time: count = count + 1 - round(n * K) (the step already took 1), 0 = sleep
    c.put(&[0xd9, 0xc0]);                                          // fld st(0)
    c.put(&[0xd8, 0x0d]); c.u32(ka(4) as usize);                   // fmul K
    c.put(&[0xdb, 0x1d]); c.u32(tmp);                              // fistp dword [tmp]   (round to nearest)
    c.put(&[0x8b, 0x86, 0xa0, 0x00, 0x00, 0x00]);                  // mov eax, [esi+0xa0]
    c.put(&[0x85, 0xc0, 0x7e, 0x1e]);                              // test eax,eax; jle skip (+30)
    c.put(&[0x8b, 0x15]); c.u32(tmp);                              // mov edx, [tmp]
    c.put(&[0x85, 0xd2, 0x7e, 0x14]);                              // test edx,edx; jle skip (+20)  (no time passed)
    c.put(&[0x40, 0x29, 0xd0, 0x7f, 0x09]);                        // inc eax; sub eax,edx; jg store (+9)
    c.put(&[0x31, 0xc0]);                                          // xor eax,eax
    c.put(&[0xc6, 0x86, 0xe0, 0x00, 0x00, 0x00, 0x00]);            // mov byte [esi+0xe0], 0   (sleep)
    c.put(&[0x89, 0x86, 0xa0, 0x00, 0x00, 0x00]);                  // store: mov [esi+0xa0], eax
    // skip:
    c.put(&[0xdc, 0xc9]);                                          // fmul st(1), st    (n, E*n)
    c.put(&[0xd9, 0xc0]);                                          // fld st(0)         (n, n, En)
    c.put(&[0xd8, 0x0d]); c.u32(ka(2) as usize);                   // fmul log2(0.9)
    c.put(&[0xd9, 0xf0, 0xd9, 0xe8, 0xde, 0xc1]);                  // f2xm1; fld1; faddp  (0.9^n, n, En)
    c.put(&[0xd8, 0x8e, 0xa4, 0x00, 0x00, 0x00]);                  // fmul dword [esi+0xa4]
    c.put(&[0xde, 0xc2]);                                          // faddp st(2), st   (n, a4')
    c.put(&[0xd8, 0x0d]); c.u32(ka(3) as usize);                   // fmul log2(1.004)
    c.put(&[0xd9, 0xf0, 0xd9, 0xe8, 0xde, 0xc1]);                  // f2xm1; fld1; faddp  (1.004^n, a4')
    c.put(&[0xd9, 0xc9]);                                          // fxch              (a4', g)
    c.put(&[0xd9, 0x96, 0xa4, 0x00, 0x00, 0x00]);                  // fst dword [esi+0xa4]
    c.put(&[0xd8, 0x9e, 0xa8, 0x00, 0x00, 0x00]);                  // fcomp dword [esi+0xa8]   (g)
    c.put(&[0xdf, 0xe0, 0xf6, 0xc4, 0x01, 0x74, 0x07]);            // fnstsw ax; test ah,1; jz +7
    c.put(&[0xc6, 0x86, 0xe0, 0x00, 0x00, 0x00, 0x00]);            // mov byte [esi+0xe0], 0   (sleep)
    c.put(&[0xd8, 0x8e, 0xa8, 0x00, 0x00, 0x00]);                  // fmul dword [esi+0xa8]
    c.put(&[0xd9, 0x9e, 0xa8, 0x00, 0x00, 0x00]);                  // fstp dword [esi+0xa8]
    let back = at(DG_BACK) as usize;
    let here = mem as usize + c.n + 5;
    c.put(&[0xe9]); c.u32(back.wrapping_sub(here));                // jmp 0xfe69c24
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    for &(s, _, n) in DG_STEPS.iter() { write(at(s).add(6), &(n * DG_K).to_le_bytes(), vprot, fic); }
    let rel = (mem as i32 - (site as usize + 5) as i32).to_le_bytes();
    write(site, &[0xe9, rel[0], rel[1], rel[2], rel[3]], vprot, fic)
}

// ---------------------------------------------------------------- CasingLife (spent shell casings stay longer)
// ShellDrop's runtime object (vtable 0xfecbef8, frame handler vfunc 0x1c = 0xfe20160; tasks/notes/flyer-casings-1219.md)
// removes a casing (vfunc 0x368 of its parent, arg 1) when (a) it is older than 3.0 s (`fcomp qword [0xfeb8590]`, a
// constant that eight other places share, so only THIS operand is re-pointed at our own double) or (b) it is not one of
// the 10 newest casings (`add eax, -10` twice: the object's serial [+0x98] against the global counter 0xff05ef0).
// [Menu] CasingLifeMul=N (default 4, 1 = stock, max 12): the time becomes 3.0 * N s and the count 10 * N.
pub(crate) const CL_TIME: usize = 0x0fe2_0181;          // fcomp qword ptr [0xfeb8590]  (dc 1d <abs32>)
pub(crate) const CL_TIME_ORIG: [u8; 6] = [0xdc, 0x1d, 0x90, 0x85, 0xeb, 0x0f];
pub(crate) const CL_CNT: [usize; 2] = [0x0fe2_01c3, 0x0fe2_01d6];   // add eax, -0xa  (83 c0 f6)
pub(crate) const CL_CNT_ORIG: [u8; 3] = [0x83, 0xc0, 0xf6];
static mut CL_LIFE: f64 = 3.0;
/// For tests: [0] installed, [1] multiplier, [2] address of the lifetime double (the casing code reads it there)
#[no_mangle]
pub static mut c47menu_casing: [u32; 4] = [0; 4];

pub(crate) unsafe fn cl_hook(dlc: usize, vprot: FnVirtualProtect, fic: usize, mul: i32) -> bool {
    let at = |va: usize| (rb(va, PREF_BASE, dlc)) as *mut u8;
    let mul = mul.clamp(1, 12);
    if mul == 1 { return false; }
    // the fcomp operand is an absolute address: HitmanDlc loaded off its preferred base (2026-12-21: about every other
    // start on the PC, also C2_1 / C5_1) holds it relocated, so compare against the relocated constant
    let mut orig = CL_TIME_ORIG;
    let k = rb(u32::from_le_bytes([orig[2], orig[3], orig[4], orig[5]]) as usize, PREF_BASE, dlc) as u32;
    orig[2..6].copy_from_slice(&k.to_le_bytes());
    if !same(at(CL_TIME), &orig) || !CL_CNT.iter().all(|&s| same(at(s), &CL_CNT_ORIG)) { return false; }
    CL_LIFE = 3.0 * mul as f64;
    let p = core::ptr::addr_of!(CL_LIFE) as usize as u32;
    let mut ok_ = write(at(CL_TIME).add(2), &p.to_le_bytes(), vprot, fic);
    for &s in CL_CNT.iter() { ok_ &= write(at(s).add(2), &[(-(10 * mul)) as i8 as u8], vprot, fic); }
    if ok_ { c47menu_casing[0] = 1; c47menu_casing[1] = mul as u32; c47menu_casing[2] = p; }
    ok_
}
