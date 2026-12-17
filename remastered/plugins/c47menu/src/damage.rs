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

// ---------------------------------------------------------------- knife stabs (2026-12-02, playtest 007 "knife buff STILL not")
// An NPC's hit reaches its script as SE_ProjectileHit (iHitPoints -= damage); the track-link's conversion (0xfdfe170)
// picks the damage by the weapon's type (+0xd9): guns = weapon vfunc 0x4e0(distance) x body-part factor (char vfunc
// 0x6c8) - where DamageMul and dm_hook count - but type 6 (the knives) = ftol(body-part factor) ALONE (0xfdfe3f1): no
// weapon damage at all, so no DamageMul / NearDamage change ever reached a stab (measured in game: knife DamageMul x1,
// x15 and x1000 and AmmoKnife NearDamage 10 all took the same stabs). Here the factor call goes through a stub that
// multiplies the factor by the knife's own damage like a gun's: vfunc 0x4e0(0) = NearDamage x DamageMul (dm_hook) =
// 3 x 15 (one_hit_knives) = 45 -> torso 6.75-13.5 a stab = 2-3 stabs. edi = the weapon there (read at 0xfdfe29c).
// The instant kills (from behind / unaware: damage -2, no hit info) are untouched. [Menu] KnifeWeaponDamage=0 = stock.
pub(crate) const KD_SITE: usize = 0x0fdf_e3f1;
pub(crate) const KD_ORIG: [u8; 6] = [0xff, 0x92, 0xc8, 0x06, 0x00, 0x00];   // call [edx+0x6c8]
#[no_mangle]
pub static mut c47menu_knife_hits: u32 = 0;                                    // tests: stabs through the stub

pub(crate) unsafe fn kd_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize, gpi: usize) -> bool {
    if gpi != 0 {
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        if f(b"Menu\0".as_ptr(), b"KnifeWeaponDamage\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) == 0 { return false; }
    }
    let site = rb(KD_SITE, PREF_BASE, dlc) as *mut u8;
    if !same(site, &KD_ORIG) { return false; }
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0xff, 0x05]); c.u32(core::ptr::addr_of!(c47menu_knife_hits) as usize);  // inc dword [c47menu_knife_hits]
    // reached by `call stub` with the factor call's one argument under our return address: push it again; `ret 4`
    // at the end takes it off as the original thiscall would have
    c.put(&[0xff, 0x74, 0x24, 0x04]);                                         // push [esp+4]
    c.put(&KD_ORIG);                                                          // call [edx+0x6c8]  (st0 = factor)
    c.put(&[0x83, 0xec, 0x04, 0xd9, 0x1c, 0x24]);                             // sub esp,4 ; fstp [esp]
    c.put(&[0x6a, 0x00, 0x8b, 0xcf, 0x8b, 0x07]);                             // push 0.0 ; mov ecx,edi ; mov eax,[edi]
    c.put(&[0xff, 0x90, 0xe0, 0x04, 0x00, 0x00]);                             // call [eax+0x4e0]  (st0 = knife damage)
    c.put(&[0xd8, 0x0c, 0x24, 0x83, 0xc4, 0x04]);                             // fmul dword [esp] ; add esp,4
    c.put(&[0xc2, 0x04, 0x00]);                                               // ret 4 (the game's ftol follows)
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let rel = (mem as i32 - (site as usize + 5) as i32).to_le_bytes();
    write(site, &[0xe8, rel[0], rel[1], rel[2], rel[3], 0x90], vprot, fic)
}
