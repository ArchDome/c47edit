//! c47menu: FastForward (hold T) (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- FastForward: hold a key to speed time up
// Like Phantom Pain's cigar: while the key is held in a mission, the game runs FF_SPEED times faster (the engine scales
// every frame's time step by the float at ZSysInterface +0x398d, normally 1.0; one step is capped at 0.1 s, so very
// low frame rates get less). Released, focus lost, or a menu / laptop / console comes up -> normal speed again.
// Only ever writes 1.0 back, and only if it set the speed itself.
pub(crate) static FF_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static FF_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static FF_ACTIVE: AtomicUsize = AtomicUsize::new(0);
pub(crate) static mut FF_SPEED: f32 = 4.0;

pub(crate) unsafe fn ff_set(active: bool) {
    let nv = match &NAV { Some(n) => n, None => return };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3991) { return; }
    let f = (si + 0x398d) as *mut f32;
    if active {
        if FF_ACTIVE.load(SeqCst) == 0 && f.read_unaligned() == 1.0 { f.write_unaligned(FF_SPEED); FF_ACTIVE.store(1, SeqCst); }
    } else if FF_ACTIVE.swap(0, SeqCst) != 0 {
        f.write_unaligned(1.0);
    }
}
