//! c47menu: a load's re-dropped world item lands at its saved spot (saves.rs witems_restore; tasks/notes/re-weapons.md).
//!
//! 47's drop (HitmanDlc 0xfd9e2a0, hero vfunc 0x628) releases the item from his hand a few seconds after
//! MSG_DROPITEM: it re-parents the item to the level (0xfd9e516), sets its world transform ONCE with item vfunc
//! 0x160(&matrix3x3, &pos) at 0xfd9e5c9, and only then wakes its rigid body (ZGEOM_QRigidBody events 1 / 2 +
//! "Activate"), which simulates from that spot. That is why writing +8 / calling 0x160 on a resting item did nothing.
//! So the 6-byte call at 0xfd9e5c9 (`call [edx+0x160]`) is replaced by a call into a stub: if the item being dropped
//! is one saves.rs registered (ds_expect: wrapper + saved world position, kept DS_MS), its position argument is
//! replaced by the saved one; then the original vfunc runs as before. Any other drop is untouched.
//! Assumption (not yet measured): 0x160's position is in world coordinates (the drop computes it from 47's hand's
//! world transform); test_saves_items prints the distance.
use crate::*;

const DS_SITE: usize = 0x0fd9_e5c9;
const DS_ORIG: [u8; 6] = [0xff, 0x92, 0x60, 0x01, 0x00, 0x00];   // call dword ptr [edx+0x160]
const DS_N: usize = 32;
const DS_MS: u32 = 20_000;                                          // a registered drop older than this is forgotten
static mut DS: [(usize, [f32; 3], u32); DS_N] = [(0, [0.0; 3], 0); DS_N];

/// For tests: [0] hook installed, [1] drops seen, [2] drops placed at a saved spot, [3] registered
#[no_mangle]
pub static mut c47menu_ds: [u32; 4] = [0; 4];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_ds) as *mut u32).add(i) }

/// saves.rs, game thread, right before it sends MSG_DROPITEM for wrapper `w`: put it at world `pos` when it falls.
pub(crate) unsafe fn ds_expect(w: usize, pos: [f32; 3]) {
    let now = match TICKS { Some(t) => t(), None => return };
    let slot = (0..DS_N).find(|&i| DS[i].0 == w)
        .or_else(|| (0..DS_N).find(|&i| DS[i].0 == 0 || now.wrapping_sub(DS[i].2) > DS_MS));
    if let Some(i) = slot { DS[i] = (w, pos, now); *dbg(3) += 1; }
}

/// From the stub (game thread, inside 47's drop): `item` = the item being dropped, `pos` = the world position the
/// engine is about to set.
unsafe extern "C" fn ds_note(item: usize, pos: *mut f32) {
    *dbg(1) += 1;
    let now = match TICKS { Some(t) => t(), None => 0 };
    for i in 0..DS_N {
        if DS[i].0 != 0 && DS[i].0 == item {
            let fresh = now.wrapping_sub(DS[i].2) <= DS_MS;
            if fresh && ok(pos as usize, 12) {
                for k in 0..3 { pos.add(k).write_unaligned(DS[i].1[k]); }
                *dbg(2) += 1;
            }
            DS[i].0 = 0;
        }
    }
}

pub(crate) unsafe fn ds_install(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = rb(DS_SITE, PREF_BASE, dlc);
    if !same(site as *const u8, &DS_ORIG) { return false; }
    // stub: [esp] = return to site+5, [esp+4] = &matrix, [esp+8] = &pos, ecx = esi = the item, edx = its vtable
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x60]);                                                 // pushad (32 bytes)
    c.put(&[0xff, 0x74, 0x24, 0x28]);                               // push [esp+0x28] = &pos
    c.put(&[0x51]);                                                 // push ecx = item
    c.put(&[0xb8]); c.u32(ds_note as usize);                        // mov eax, ds_note
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x08]);                         // call eax ; add esp,8
    c.put(&[0x61]);                                                 // popad
    c.put(&[0xff, 0xa2, 0x60, 0x01, 0x00, 0x00]);                   // jmp [edx+0x160] (its ret 8 returns to site+5)
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let mut call = [0xe8, 0, 0, 0, 0, 0x90];                        // call stub ; nop (site+5 -> the next instruction)
    call[1..5].copy_from_slice(&((mem as i32) - (site as i32 + 5)).to_le_bytes());
    let done = write(site as *mut u8, &call, vprot, fic);
    if done { *dbg(0) = 1; }
    done
}
