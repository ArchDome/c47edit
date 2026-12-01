//! c47menu: DamageMul at every range (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- DamageMul at every range (balance fix)
// A weapon's damage for a hit (HitmanDlc 0xfdaf9b0, ZItems.cpp; weapon vfunc 0x4e0(distance), called by the hit
// handler 0xfddf800): distance <= NearRange (+0x144) -> the ammo's NearDamage (ammo vfunc 0x4ac) AS IS; between Near
// and FarRange -> interpolated NearDamage..FarDamage x DamageMul (+0x14c); beyond -> 0.1. So DamageMul (the mod's
// sniper / knife buffs) never counted at close range - and the R93's NearRange is 50 m, knives are always "near".
// The near branch's `call [edx+0x4ac]` (0xfdafa0f) now goes through a stub that also multiplies by DamageMul
// (edi = the weapon there). Weapons keep DamageMul 1.0 unless the mod sets it, so nothing else changes.
pub(crate) const DM_SITE: usize = 0x0fda_fa0f;
pub(crate) const DM_ORIG: [u8; 6] = [0xff, 0x92, 0xac, 0x04, 0x00, 0x00];

pub(crate) unsafe fn dm_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = (rb(DM_SITE, PREF_BASE, dlc)) as *mut u8;
    if !same(site, &DM_ORIG) { return false; }
    let stub: [u8; 13] = [0xff, 0x92, 0xac, 0x04, 0x00, 0x00,       // call [edx+0x4ac]  (ammo NearDamage)
                          0xd8, 0x8f, 0x4c, 0x01, 0x00, 0x00,       // fmul dword [edi+0x14c]  (weapon DamageMul)
                          0xc3];                                    // ret
    for (i, b) in stub.iter().enumerate() { *mem.add(i) = *b; }
    let rel = (mem as i32 - (site as usize + 5) as i32).to_le_bytes();
    write(site, &[0xe8, rel[0], rel[1], rel[2], rel[3], 0x90], vprot, fic)
}
