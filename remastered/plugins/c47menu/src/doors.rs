//! c47menu: open doors stay open (DoorsStayOpen; owner, playtest 023 - see lib.rs for the list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::AtomicU32;

// ---------------------------------------------------------------- DoorsStayOpen
// Doors (Z:\Hitman\Bkgnd\Source\Doors.cpp, HitmanDlc; vtables 0xfeb0320 / 0xfeb0370 / 0xfeb0450, fields in saves.rs)
// tick through vtable slot 0x48 = 0xfcc7380 while they are registered with the timer list at [door+0x8d]:
//     if (status [+0x7d] == 1 open && game time [sys+0x37c5] >= deadline (double) [+0x75]) {
//         if (byte [+0x1c] auto close) { if (!0xfcc4920 doorway blocked) close (vfunc 0x34, geometry [+0x91]);
//                                         deadline += 5.0 s; }                    // blocked: try again in 5 s
//         else timer [+0x8d]->vfunc 0x20(0x10);                                   // stop ticking, stay open
//     }
// So a door whose byte +0x1c is set shuts itself a few seconds after anyone (47 or an NPC) opened it.
// Fix: the "auto close?" branch at 0xfcc73ba (je 0xfcc73eb, 74 2f) becomes jmp (eb 2f): every open door takes the
// no-auto-close path. Opening / closing by 47, by the AI (ForceOpen71 / ForceClose71, ChangeOpenMsg / ChangeCloseMsg)
// and locking are other code paths and unchanged; the closing animation (status 2) is the same function's other branch.
pub(crate) const DO_SITE: usize = 0x0fcc_73b5;
// mov al,[esi+0x1c]; test al,al; je +0x2f
pub(crate) const DO_ORIG: [u8; 7] = [0x8a, 0x46, 0x1c, 0x84, 0xc0, 0x74, 0x2f];
pub(crate) static DO_STATE: AtomicU32 = AtomicU32::new(0);   // 1 = patched, 2 = bytes not the stock ones

/// For tests: 1 = DoorsStayOpen is active, 2 = HitmanDlc's bytes were not the expected ones, 0 = off.
#[no_mangle]
pub extern "system" fn c47menu_doors(_: u32) -> u32 { DO_STATE.load(SeqCst) }

pub(crate) unsafe fn do_hook(dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = rb(DO_SITE, PREF_BASE, dlc) as *mut u8;
    if !same(site, &DO_ORIG) { DO_STATE.store(2, SeqCst); return false; }
    let ok = write(site.add(5), &[0xeb], vprot, fic);
    DO_STATE.store(if ok { 1 } else { 2 }, SeqCst);
    ok
}
