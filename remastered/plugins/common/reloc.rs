//! Shared by c47gfx / c47menu / c47turn (#[path] include): wait until HitmanDlc is relocated before patching it.
//!
//! Under the real ASI loader the module is already listed (and loader_done: ProcessAttachCalled) while its data still
//! holds PREFERRED-base addresses (A2, 2026-12-12, tools/scratch/probe_h1w_state.py: 3 of 6 starts read the
//! StateConfigDisplay vtable slot +0xe0 = 0x0fd29eb0 with the module at 0x166b0000; c47gfx then skipped its Graphics
//! screen hooks and repoints - state 0x173 / 0x3fe instead of 0x3ff). Harness-injected plugins come later and never saw it.
#![allow(dead_code)]
use crate::build_map::rb;

/// Wait (up to `ms` x Sleep(1)) until HitmanDlc loaded at `base` is relocated: its StateConfigDisplay
/// vtable slot +0xe0 no longer holds the unrelocated value (by then it may hold c47gfx's hook). Returns the steps
/// waited (0 = at once; at the preferred base there is nothing to wait for).
pub(crate) unsafe fn dlc_wait_relocated(base: usize, pref: usize, ms: usize, sleep: unsafe extern "system" fn(u32)) -> usize {
    if base == 0 || base == pref { return 0; }
    let slot = rb(0x0feb_5b88 + 0xe0, pref, base);
    let unrel = rb(0x0fd2_9eb0, pref, base) - base + pref;
    for i in 0..ms {
        if (slot as *const u32).read_volatile() as usize != unrel { return i; }
        sleep(1);
    }
    ms
}
