//! Shared by c47gfx / c47menu / c47turn (#[path] include): code and read-only data patching that cannot crash the game
//! at start-up (Q28).
//!
//! Playtest 041 (2026-12-22 12:14:28): the first launch after a crash died at 828 ms in c47gfx's memcpy (Windows event
//! 1000: c47gfx.asi+0x9cd2, a WRITE fault) while it patched HitmanDlc ("hitmandlc.dlc loader ready, patching" was the
//! last start-up line); the next launch worked. A patch was "VirtualProtect(RWX); write; VirtualProtect(old)", in 70
//! places over three plugins that patch HitmanDlc from their own threads at the same moment. Two plugins on one 4 KB
//! page: A unprotects, B unprotects (B's old = RWX), A writes and puts the page back to read-only, B writes -> access
//! violation. The loader re-protecting a page it just relocated does the same (12-06 note at c47gfx loader_done).
//!
//! The fix: every plugin's VirtualProtect is `safe_vp`, which makes pages writable on request (always keeping execute)
//! but never takes write access away again (a game code page left writable harms nothing). The central patch helpers
//! (`write_code`) write plainly once the page is writable (an aligned 4-byte value as one atomic store, else tail first,
//! first byte last), and only fall back to WriteProcessMemory - which can't fault - when the loader took the page
//! back meanwhile.
//! env C47_RAW_VP=1 (tests/mutate.py sabotage): the old behaviour, plain VirtualProtect and plain writes.
#![allow(dead_code)]
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

type FnVp = unsafe extern "system" fn(*mut u8, usize, u32, *mut u32) -> i32;
type FnWpm = unsafe extern "system" fn(isize, *mut u8, *const u8, usize, *mut usize) -> i32;
type FnGetEnv = unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32;
type FnSleep = unsafe extern "system" fn(u32);
type FnVq = unsafe extern "system" fn(*const u8, *mut u32, usize) -> usize;

static REAL_VP: AtomicUsize = AtomicUsize::new(0);
static WPM: AtomicUsize = AtomicUsize::new(0);
static SLEEP: AtomicUsize = AtomicUsize::new(0);
static VQ: AtomicUsize = AtomicUsize::new(0);
static RAW: AtomicUsize = AtomicUsize::new(0);
/// [0] restores skipped, [1] write_code retries, [2] write_code failures (test export reads these)
pub(crate) static COUNTS: [AtomicUsize; 3] = [AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0)];

/// kernel32 exports: VirtualProtect, WriteProcessMemory, GetEnvironmentVariableA, Sleep, VirtualQuery (0 = missing).
/// Call once, before the plugin's first patch.
pub(crate) unsafe fn init(vp: usize, wpm: usize, getenv: usize, sleep: usize, vq: usize) {
    REAL_VP.store(vp, SeqCst); WPM.store(wpm, SeqCst); SLEEP.store(sleep, SeqCst); VQ.store(vq, SeqCst);
    if getenv != 0 {
        let g: FnGetEnv = core::mem::transmute(getenv);
        let mut b = [0u8; 8];
        let n = g(b"C47_RAW_VP\0".as_ptr(), b.as_mut_ptr(), 8);
        RAW.store((n >= 1 && b[0] == b'1') as usize, SeqCst);
    }
}

/// A plugin path that looked VirtualProtect up itself, maybe before init: make sure safe_vp has the real one.
pub(crate) unsafe fn ensure(vp: usize) { if REAL_VP.load(SeqCst) == 0 { REAL_VP.store(vp, SeqCst); } }

pub(crate) fn raw() -> bool { RAW.load(SeqCst) != 0 }

/// PAGE_READWRITE, WRITECOPY, EXECUTE_READWRITE, EXECUTE_WRITECOPY
const WRITABLE: u32 = 0x04 | 0x08 | 0x40 | 0x80;

/// Is [p, p+n) writable right now (VirtualQuery; no VirtualQuery = assume yes)?
unsafe fn writable(p: *const u8, n: usize) -> bool {
    let vq = VQ.load(SeqCst);
    if vq == 0 { return true; }
    let vq: FnVq = core::mem::transmute(vq);
    let mut at = p as usize; let end = p as usize + n;
    while at < end {
        let mut mbi = [0u32; 7];                             // MEMORY_BASIC_INFORMATION (32-bit): Protect at [5]
        if vq(at as *const u8, mbi.as_mut_ptr(), 28) == 0 { return false; }
        if mbi[5] & WRITABLE == 0 || mbi[5] & 0x100 != 0 { return false; }
        at = (at & !0xfff) + 0x1000;
    }
    true
}

/// VirtualProtect, but a request that takes write access away (read-only / execute-read: the "put the old protection
/// back" call after a patch) is skipped: the page stays writable for the plugin that may be writing it right now.
/// PAGE_NOACCESS, guard / cache modifiers pass through.
pub(crate) unsafe extern "system" fn safe_vp(p: *mut u8, n: usize, prot: u32, old: *mut u32) -> i32 {
    let real = REAL_VP.load(SeqCst);
    if real == 0 { return 0; }
    let real: FnVp = core::mem::transmute(real);
    if RAW.load(SeqCst) == 0 && prot & WRITABLE == 0 && prot & 0x701 == 0 {
        COUNTS[0].fetch_add(1, SeqCst);
        if !old.is_null() { *old = 0x40; }
        return 1;
    }
    // a write request keeps execute (Antigravity, 12-22): 0x04 on a code page, with its "put back" skipped, would
    // leave the code non-executable. READWRITE -> EXECUTE_READWRITE, WRITECOPY -> EXECUTE_WRITECOPY.
    let prot = if RAW.load(SeqCst) != 0 { prot } else if prot & 0xff == 0x04 { (prot & !0xff) | 0x40 }
               else if prot & 0xff == 0x08 { (prot & !0xff) | 0x80 } else { prot };
    real(p, n, prot, old)
}

/// The VirtualProtect a plugin should use everywhere (safe_vp; the raw one under C47_RAW_VP=1).
pub(crate) unsafe fn vp_fn() -> FnVp {
    if RAW.load(SeqCst) != 0 { core::mem::transmute(REAL_VP.load(SeqCst)) } else { safe_vp }
}

/// Write `bytes` at `site` (code or read-only data). Unprotects with safe_vp (nobody takes it back now), then:
/// an aligned 4-byte write (a vtable slot, a rel32) is ONE atomic store; anything else is written tail first, the
/// first byte last (a jmp is never half there), as before. Only if the page is not writable at that moment (the
/// loader re-protected it) the bytes go through WriteProcessMemory, which can't fault; retried up to ~50 ms.
/// (Antigravity 12-22: two WriteProcessMemory calls tore 4-byte pointers and left jmps half-written ~1000x longer.)
/// C47_RAW_VP=1: plain writes and the old re-protect, as before Q28.
pub(crate) unsafe fn write_code(site: *mut u8, bytes: &[u8]) -> bool {
    if bytes.is_empty() { return true; }
    let mut old = 0u32;
    let raw = RAW.load(SeqCst) != 0;
    if vp_fn()(site, bytes.len(), 0x40, &mut old) == 0 { return false; }
    let plain = |site: *mut u8| {
        if bytes.len() == 4 && site as usize & 3 == 0 {
            core::ptr::write_volatile(site as *mut u32, u32::from_le_bytes([bytes[0], bytes[1], bytes[2], bytes[3]]));
        } else {
            for i in (1..bytes.len()).rev() { core::ptr::write_volatile(site.add(i), bytes[i]); }
            core::ptr::write_volatile(site, bytes[0]);
        }
    };
    if raw { plain(site); vp_fn()(site, bytes.len(), old, &mut old); return true; }
    let wpm = WPM.load(SeqCst);
    // startup-death-1224: "writable now? then a plain write" still has the gap the plain writers died in (the page taken
    // back between the look and the write), so with WriteProcessMemory at hand every patch goes through write_nofault.
    // The loop below is only for a kernel32 without WriteProcessMemory (never seen).
    if wpm != 0 { return write_nofault(site, bytes); }
    for k in 0..50u32 {
        if writable(site, bytes.len()) { plain(site); return true; }
        COUNTS[1].fetch_add(1, SeqCst);
        let mut o = 0u32; vp_fn()(site, bytes.len(), 0x40, &mut o);   // the loader took it back: again
        if k == 49 && wpm != 0 {                                       // last resort: can't fault
            let wpm: FnWpm = core::mem::transmute(wpm);
            let mut w = 0usize;
            if wpm(-1, site, bytes.as_ptr(), bytes.len(), &mut w) != 0 && w == bytes.len() { return true; }
        }
        let s = SLEEP.load(SeqCst);
        if s != 0 && k > 2 { let s: FnSleep = core::mem::transmute(s); s(1); }
    }
    COUNTS[2].fetch_add(1, SeqCst);
    false
}

/// Point an aligned 4-byte slot (a vtable entry in read-only data) at `value` in a way that cannot fault, whoever
/// takes the page's write access away meanwhile - a third-party plugin with its own "unprotect, write, put back"
/// (the widescreen fix h1w.asi patches HitmanDlc at the same moment), another process's WriteProcessMemory (which
/// restores the old protection when it is done), the loader. startup-death-1224: c47turn's foot / leg hooks did
/// "VirtualProtect ok; read the slot; write the slot" and the write faulted (c47turn.asi+0x5ee0, 1 start in 12 on a
/// busy PC: a thread is often switched out right after a system call, so "the next instruction" can be late).
/// Here: make the page writable (safe_vp, never put back), then write through WriteProcessMemory - the kernel does
/// the copy and returns an error instead of faulting; when the page is writable (the normal case) it changes no
/// protection - and read the slot back; up to ~50 ms of retries. No WriteProcessMemory (never seen): write_code's loop.
/// (Antigravity's 12-22 worry about WriteProcessMemory was a 4-byte pointer split over two calls and a jmp half
/// written for longer: here 4 bytes or fewer are ONE call, and a jmp goes in tail first, opcode last, as before.)
/// C47_RAW_VP=1: the old way (plain VirtualProtect, plain write, put back).
pub(crate) unsafe fn write_slot(slot: *mut usize, value: usize) -> bool {
    write_nofault(slot as *mut u8, &(value as u32).to_le_bytes())
}

/// The same for any patch (a jmp, a rel32, a constant): 4 bytes or fewer go in one call; a longer patch tail first and
/// its first byte last, so a jmp is never half there. Read back; retried up to ~50 ms.
pub(crate) unsafe fn write_nofault(site: *mut u8, bytes: &[u8]) -> bool {
    if bytes.is_empty() { return true; }
    let wpm = WPM.load(SeqCst);
    if RAW.load(SeqCst) != 0 || wpm == 0 { return write_code(site, bytes); }
    let wpm: FnWpm = core::mem::transmute(wpm);
    let n = bytes.len();
    for k in 0..50u32 {
        let mut old = 0u32; safe_vp(site, n, 0x40, &mut old);
        let mut w = 0usize;
        let ok = if n <= 4 { wpm(-1, site, bytes.as_ptr(), n, &mut w) != 0 && w == n }
                 else { wpm(-1, site.add(1), bytes.as_ptr().add(1), n - 1, &mut w) != 0 && w == n - 1
                        && wpm(-1, site, bytes.as_ptr(), 1, &mut w) != 0 && w == 1 };
        if ok && (0..n).all(|i| core::ptr::read_volatile(site.add(i)) == bytes[i]) { return true; }
        COUNTS[1].fetch_add(1, SeqCst);
        let s = SLEEP.load(SeqCst);
        if s != 0 && k > 2 { let s: FnSleep = core::mem::transmute(s); s(1); }
    }
    COUNTS[2].fetch_add(1, SeqCst);
    false
}

/// Test helper (c47gfx_vp_race): two threads patch the same page `iters` times each, as two plugins do at start-up
/// (unprotect, write, put the old protection back) through vp_fn(). With safe_vp both finish; with the raw
/// VirtualProtect (C47_RAW_VP=1) the game dies of an access violation. `page` = a committed page, made read-only
/// (execute-read) here first. Returns the loop count this thread ran.
pub(crate) unsafe fn race_loop(page: *mut u8, iters: usize, tag: u8) -> usize {
    let vp = vp_fn();
    let mut i = 0usize;
    while i < iters {
        let mut old = 0u32;
        if vp(page, 16, 0x40, &mut old) == 0 { break; }
        core::ptr::write_volatile(page.add((tag as usize & 1) * 8), tag);
        vp(page, 16, 0x20, &mut old);                       // "put it back" as every patch site did (execute-read)
        i += 1;
    }
    i
}
