//! c47menu: a mission's scene teardown survives a geom whose extension block is not its own (Q27, playtest 041
//! crash_121419 in C2_2 after a Doberman killed 47; the same fault as playtest 018 crash_203236 in C1_4 at "Exit to main
//! menu"). ini [Menu] GeomGuard=1 (0 = the game's own destructor, unchecked).
//!
//! The crash (HitmanDlc at 0x0fcc0000, tasks/notes/sw-crash-c22.md): Terminatelevel -> "Execute Pop Scene" deletes the
//! scene tree (ZGROUP dtor 0x0fd6b090: `while (c = this[0x1c]) c->vfunc 0x368(1)`, nested groups), and the ZSTDOBJ dtor
//! 0x0fd83780 runs the ZGEOM base dtor 0x0fd5f6d0, which reads [[geom+0x50]+0xc]+0x6c at 0x0fd5f710. geom+0x50 is the
//! geom's own 0x20-byte extension block (alloc 0x0fd5f880, freed only by that same dtor via 0x0fd5f8d0, which zeroes
//! +0x50); ext+0xc is its controller: 0x7c bytes, vtable 0x0febeca0, +0x78 = the geom it belongs to (its only three
//! makers, 0x0fd5f140 / 0x0fd5f3d0 / 0x0fd63570, all set both). In both crashes ext+0xc held a FLOAT (46.0 = 0x42380000
//! in 041, 14.0 in 018): the block at +0x50 was no longer this geom's (freed and reused). The dtor then dies on it, and
//! had it got past, 0x0fd5f8d0 would have freed the stranger's pointers (+8, +0xc, +0x1c) and the block itself.
//! Who leaves the stale +0x50 is not known yet (no headless repro: dog death, shots + casings, the owner's quick keys
//! all tore down clean).
//!
//! Guard: the base dtor's first instruction after its vtable store (0x0fd5f6d9, `mov eax,[g_pSysInterface import]`, 5
//! bytes) jumps to a stub that calls gg_check(geom) first. When +0x50 is set but its block is unreadable, or its
//! controller is set and is not a readable 0x0febeca0 controller pointing back at this geom, +0x50 is cleared: the
//! stranger is left alone (a leak of 0x20 bytes at a level end) and the rest of the destructor runs as for a geom
//! without an extension. A geom whose controller is 0 keeps the stock path. Every drop is counted and the first few are
//! written to the session log with the geom's name ([geom+0x34]), so the next playtest names the culprit.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const SITE: usize = 0x0fd5_f6d9;              // mov eax, [SYS_IAT]  (a1 + abs32, relocated; lib.rs SYS_IAT)
const NEXT: [u8; 8] = [0x8b, 0x08, 0x8b, 0x89, 0xfd, 0x38, 0x00, 0x00];   // 0x0fd5f6de: mov ecx,[eax]; mov ecx,[ecx+0x38fd]
const VT_CTRL: usize = 0x0feb_eca0;
static GG_VT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static GG_ON: AtomicUsize = AtomicUsize::new(0);
static GG_DROPS: AtomicUsize = AtomicUsize::new(0);        // tests: extension links dropped
static GG_CHECKS: AtomicUsize = AtomicUsize::new(0);       // tests: geoms with an extension looked at
static GG_LOGGED: AtomicUsize = AtomicUsize::new(0);
static GG_VQ: AtomicUsize = AtomicUsize::new(0);
// Session-log summary (Q44 / J4, 2026-12-24: playtest 042's log had no guard line, and a quiet log could not tell
// "checked N geoms, dropped none" from "guard not installed"). gg_tick writes one "guard" event with the install state
// once the log is on, and one per level teardown (a burst of gg_check calls, then GG_QUIET ms without one) with that
// teardown's counts. A teardown inside ExitProcess is not reported (the worker does not tick again).
static GG_STATE: AtomicUsize = AtomicUsize::new(0);        // 0 gg_install not run (GeomGuard=0), 1 installed, 2 refused
static GG_LAST: AtomicUsize = AtomicUsize::new(0);         // tick (ms) of the last gg_check with an extension
static GG_REP: AtomicUsize = AtomicUsize::new(0);          // checks | drops << 20 already reported
static GG_SAID: AtomicUsize = AtomicUsize::new(0);         // the install-state line is written
static GG_T0: AtomicUsize = AtomicUsize::new(0);           // first gg_tick with the log on (max 1: Q55)
const GG_QUIET: u32 = 1500;
const GG_MIN_BURST: usize = 50;                // fewer checks than this (and no drop) are not a teardown

/// Readable `n` bytes at `p`: VirtualQuery (no exception, no Nav needed: this runs while a scene is torn down), asked
/// every time - no cached region: Pop Scene frees and decommits heap segments during the teardown, so a region that was
/// readable a moment ago may not be now (review of Q27). Only geoms with an extension get here: well under 1 ms a level.
unsafe fn readable(p: usize, n: usize) -> bool {
    if p < 0x10000 || p >= 0x8000_0000 { return false; }
    let f = GG_VQ.load(SeqCst);
    if f == 0 { return true; }
    let q: unsafe extern "system" fn(usize, *mut u32, usize) -> usize = core::mem::transmute(f);
    let mut m = [0u32; 7];      // BaseAddress, AllocationBase, AllocationProtect, RegionSize, State, Protect, Type
    if q(p, m.as_mut_ptr(), 28) == 0 { return false; }
    if !(m[4] == 0x1000 && m[5] & 0x101 == 0 && m[5] & 0xee != 0) { return false; }
    p + n <= m[0] as usize + m[3] as usize
}

/// Is this geom's extension block (+0x50) its own? Clears the link when not (see the module text).
unsafe extern "stdcall" fn gg_check(geom: usize) {
    let ext = u32at(geom + 0x50);
    if ext == 0 { return; }
    GG_CHECKS.fetch_add(1, SeqCst);
    if let Some(t) = TICKS { GG_LAST.store(t() as usize, SeqCst); }
    let ok_ext = readable(ext, 0x20);
    let ctrl = if ok_ext { u32at(ext + 0xc) } else { 0 };
    let bad = !ok_ext || (ctrl != 0 && !(readable(ctrl, 0x7c) && u32at(ctrl) == GG_VT.load(SeqCst) && u32at(ctrl + 0x78) == geom));
    if !bad { return; }
    *((geom + 0x50) as *mut u32) = 0;
    GG_DROPS.fetch_add(1, SeqCst);
    if GG_LOGGED.fetch_add(1, SeqCst) < 4 {
        let mut b = [0u8; 160]; let mut n = 0usize;
        let mut put = |x: &[u8]| { for &ch in x { if n < b.len() { b[n] = ch; n += 1; } } };
        put(b"teardown: dropped a stale extension link of geom ");
        let nm = u32at(geom + 0x34);
        if readable(nm, 1) {
            let mut i = 0;
            while i < 48 && readable(nm + i, 1) { let ch = *((nm + i) as *const u8); if ch < 32 || ch > 126 { break; } put(&[ch]); i += 1; }
        } else { put(b"?"); }
        let hex = |v: usize, out: &mut [u8; 10]| { out[0] = b'0'; out[1] = b'x';
            for k in 0..8 { let d = (v >> (28 - 4 * k)) & 0xf; out[2 + k] = if d < 10 { b'0' + d as u8 } else { b'a' + d as u8 - 10 }; } };
        let (mut h1, mut h2) = ([0u8; 10], [0u8; 10]); hex(ext, &mut h1); hex(ctrl, &mut h2);
        put(b" (ext "); put(&h1); put(b", controller "); put(&h2); put(b")");
        pt_event(b"guard", &b[..n]);
    }
}

/// Install (worker, once HitmanDlc is relocated). `mem`: an executable page.
pub(crate) unsafe fn gg_install(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = rb(SITE, PREF_BASE, dlc) as *mut u8;
    let imm = rb(SYS_IAT, PREF_BASE, dlc) as u32;
    let mut orig = [0xa1u8, 0, 0, 0, 0];
    orig[1..5].copy_from_slice(&imm.to_le_bytes());
    GG_STATE.store(2, SeqCst);                                     // refused until the jump is written
    if !same(site, &orig) || !same(site.add(5), &NEXT) { return false; }
    GG_VQ.store(export(module(b"kernel32.dll"), b"VirtualQuery"), SeqCst);
    GG_VT.store(rb(VT_CTRL, PREF_BASE, dlc), SeqCst);
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x60, 0x56]);                                          // pushad ; push esi (the geom)
    c.put(&[0xe8]); let at = mem as usize + c.n + 4;
    c.u32((gg_check as *const () as usize).wrapping_sub(at));                // call gg_check (stdcall, ret 4)
    c.put(&[0x61]);                                                // popad
    c.put(&[0xa1]); c.u32(imm as usize);                           // mov eax, [g_pSysInterface import] (the replaced one)
    c.put(&[0xe9]); let at = mem as usize + c.n + 4;
    c.u32((site as usize + 5).wrapping_sub(at));                   // jmp 0x0fd5f6de
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let rel = ((mem as usize).wrapping_sub(site as usize + 5) as u32).to_le_bytes();
    if !write(site, &[0xe9, rel[0], rel[1], rel[2], rel[3]], vprot, fic) { return false; }
    GG_ON.store(1, SeqCst);
    GG_STATE.store(1, SeqCst);
    true
}

fn gg_dec(v: usize, put: &mut dyn FnMut(&[u8])) {
    let mut d = [0u8; 10]; let mut n = 0; let mut x = v;
    loop { d[n] = b'0' + (x % 10) as u8; n += 1; x /= 10; if x == 0 { break; } }
    while n > 0 { n -= 1; put(&[d[n]]); }
}

/// Worker tick (lib.rs): the guard's session-log summary lines (see GG_STATE above).
pub(crate) unsafe fn gg_tick(now: u32) {
    if PT_ON.load(SeqCst) == 0 { return; }
    if GG_SAID.load(SeqCst) == 0 {
        if GG_T0.load(SeqCst) == 0 { GG_T0.store((now as usize).max(1), SeqCst); }
        let st = GG_STATE.load(SeqCst);
        // (state 0 can still turn into 1 while c47menu patches HitmanDlc: wait up to 20 s before calling it off)
        if st == 0 && now.wrapping_sub(GG_T0.load(SeqCst) as u32) < 20_000 { return; }
        GG_SAID.store(1, SeqCst);
        pt_event(b"guard", match st {
            1 => &b"geom guard: installed"[..],
            2 => &b"geom guard: NOT installed (unknown HitmanDlc bytes at the destructor)"[..],
            _ => &b"geom guard: off ([Menu] GeomGuard=0)"[..],
        });
    }
    let (c, d) = (GG_CHECKS.load(SeqCst) & 0xfffff, GG_DROPS.load(SeqCst) & 0xfff);
    let rep = GG_REP.load(SeqCst);
    let (rc, rd) = (rep & 0xfffff, rep >> 20);
    // (a geom deleted in play, e.g. a spent casing, also passes gg_check: small bursts wait for the next teardown's line)
    if c == rc || now.wrapping_sub(GG_LAST.load(SeqCst) as u32) < GG_QUIET { return; }
    if c.wrapping_sub(rc) & 0xfffff < GG_MIN_BURST && d == rd { return; }
    GG_REP.store(c | d << 20, SeqCst);
    let mut b = [0u8; 96]; let mut n = 0usize;
    let mut put = |x: &[u8]| { for &ch in x { if n < b.len() { b[n] = ch; n += 1; } } };
    put(b"geom guard: level teardown checked ");
    gg_dec(c.wrapping_sub(rc) & 0xfffff, &mut put);
    put(b" geoms with an extension, dropped ");
    gg_dec(d.wrapping_sub(rd) & 0xfff, &mut put);
    put(b" stale links");
    pt_event(b"guard", &b[..n]);
}

/// Test export: installed | drops << 8 | geoms with an extension checked << 16 (both 16 bits... checks saturate).
#[no_mangle]
pub extern "system" fn c47menu_geom_guard() -> usize {
    GG_ON.load(SeqCst) & 1 | (GG_DROPS.load(SeqCst) & 0xff) << 8 | GG_CHECKS.load(SeqCst).min(0xffff) << 16
}
