//! c47menu: a load's re-dropped world item lands at its saved spot (saves.rs witems_restore; tasks/notes/re-weapons.md).
//!
//! 47's drop (HitmanDlc 0xfd9e2a0, hero vfunc 0x628) releases the item from his hand a few seconds after
//! MSG_DROPITEM: it re-parents the item to the level (0xfd9e516), sets its world transform ONCE with item vfunc
//! 0x160(&matrix3x3, &pos) at 0xfd9e5c9, and only then wakes its rigid body (ZGEOM_QRigidBody events 1 / 2 +
//! "Activate"), which simulates from that spot. That is why writing +8 / calling 0x160 on a resting item did nothing.
//! So the 6-byte call at 0xfd9e5c9 (`call [edx+0x160]`) is replaced by a call into a stub: if the item being dropped
//! is one saves.rs registered (ds_expect: wrapper + saved world position, kept DS_MS), its position argument is
//! replaced by the saved one; then the original vfunc runs as before. Any other drop is untouched.
//! SILENT (owner, playtest 020: "after a load 47 seems to drop something - a drop sound, nothing visible"): a load's
//! re-dropped items (ds_expect_silent) land without their DropSound. The drop reads it from the item (item vfunc
//! 0x4a0, at 0xfd9e88c) and hands it to the woken rigid body as SetSndInfo {ref, count 1}, played at the first contact
//! (tasks/notes/knives.md). The 6-byte `mov ecx, [0xfeb000c]` right after that call (0xfd9e892) jumps to a stub that
//! zeroes eax (the ref) when esi (the item) is the silent drop ds_note just saw, then runs the 6 bytes and returns to
//! 0xfd9e898 (`mov [ebp-0x10], eax`). Other drops (47's own, knives.rs, throw_any.rs) keep their sound.
//! Assumption (not yet measured): 0x160's position is in world coordinates (the drop computes it from 47's hand's
//! world transform); test_saves_items prints the distance.
use crate::*;

const DS_SITE: usize = 0x0fd9_e5c9;
const DS_ORIG: [u8; 6] = [0xff, 0x92, 0x60, 0x01, 0x00, 0x00];   // call dword ptr [edx+0x160]
const DS_N: usize = 32;
const DS_LIFT: f32 = 40.0;                                          // cm over the saved resting spot
const DS_MS: u32 = 20_000;                                          // a registered drop older than this is forgotten
const DS_SND_SITE: usize = 0x0fd9_e892;                             // mov ecx, dword ptr [0xfeb000c]
const DS_SND_GLOBAL: usize = 0x0feb_000c;
static mut DS: [(usize, [f32; 3], u32, bool); DS_N] = [(0, [0.0; 3], 0, false); DS_N];
/// The item whose drop is running now and must not make its DropSound (set by ds_note, read by the stub).
static mut DS_SILENT: usize = 0;

/// For tests: [0] hook installed, [1] drops seen, [2] drops placed at a saved spot, [3] registered,
/// [4] drops silenced (DropSound zeroed), [5] the sound hook installed
#[no_mangle]
pub static mut c47menu_ds: [u32; 6] = [0; 6];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_ds) as *mut u32).add(i) }

/// saves.rs, game thread, right before it sends MSG_DROPITEM for wrapper `w`: put it at world `pos` when it falls.
pub(crate) unsafe fn ds_expect(w: usize, pos: [f32; 3]) { expect(w, pos, false); }
/// The same for a load's re-drop (saves.rs witems_restore): it also lands without its DropSound.
pub(crate) unsafe fn ds_expect_silent(w: usize, pos: [f32; 3]) { expect(w, pos, true); }
unsafe fn expect(w: usize, pos: [f32; 3], silent: bool) {
    let now = match TICKS { Some(t) => t(), None => return };
    let slot = (0..DS_N).find(|&i| DS[i].0 == w)
        .or_else(|| (0..DS_N).find(|&i| DS[i].0 == 0 || now.wrapping_sub(DS[i].2) > DS_MS));
    if let Some(i) = slot { DS[i] = (w, pos, now, silent); *dbg(3) += 1; }
}

/// From the stub (game thread, inside 47's drop): `item` = the item being dropped, `pos` = the world position the
/// engine is about to set.
unsafe extern "C" fn ds_note(item: usize, pos: *mut f32) {
    *dbg(1) += 1;
    DS_SILENT = 0;
    let now = match TICKS { Some(t) => t(), None => 0 };
    for i in 0..DS_N {
        if DS[i].0 != 0 && DS[i].0 == item {
            let fresh = now.wrapping_sub(DS[i].2) <= DS_MS;
            if fresh && ok(pos as usize, 12) {
                // DS_LIFT cm over where it lay: the saved spot is its RESTING height, and a rigid body woken there
                // starts in the floor and falls through the level (2026-12-02: y 6 -> -7970, under ROOT)
                for k in 0..3 { pos.add(k).write_unaligned(DS[i].1[k] + if k == 1 { DS_LIFT } else { 0.0 }); }
                *dbg(2) += 1;
                if DS[i].3 { DS_SILENT = item; }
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
    if done { *dbg(0) = 1; silent_install(mem.add(0x100), dlc, vprot, fic); }
    done
}

/// The DropSound stub (see the top): after item vfunc 0x4a0 returned the ref in eax, esi = the item.
unsafe fn silent_install(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = rb(DS_SND_SITE, PREF_BASE, dlc);
    let glob = rb(DS_SND_GLOBAL, PREF_BASE, dlc) as u32;
    let mut orig = [0x8b, 0x0d, 0, 0, 0, 0];                       // mov ecx, dword ptr [glob]
    orig[2..6].copy_from_slice(&glob.to_le_bytes());
    if !same(site as *const u8, &orig) { return false; }
    let silent = core::ptr::addr_of_mut!(DS_SILENT) as u32;
    let count = dbg(4) as u32;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x3b, 0x35]); c.u32(silent as usize);                  // cmp esi, [DS_SILENT]
    c.put(&[0x75, 0x12]);                                          // jne +18 (past the next 3 instructions)
    c.put(&[0x31, 0xc0]);                                          // xor eax, eax  (no DropSound)
    c.put(&[0xc7, 0x05]); c.u32(silent as usize); c.u32(0);        // mov dword ptr [DS_SILENT], 0  (10 bytes)
    c.put(&[0xff, 0x05]); c.u32(count as usize);                   // inc dword ptr [dbg 4]  (6 bytes)
    c.put(&orig);                                                  // mov ecx, dword ptr [glob]
    let back = site + 6;
    let at = mem as usize + c.n;
    c.put(&[0xe9]); c.u32(((back as i32) - (at as i32 + 5)) as u32 as usize);   // jmp site+6
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let mut jmp = [0xe9, 0, 0, 0, 0, 0x90];                        // jmp stub ; nop
    jmp[1..5].copy_from_slice(&((mem as i32) - (site as i32 + 5)).to_le_bytes());
    let done = write(site as *mut u8, &jmp, vprot, fic);
    if done { *dbg(5) = 1; }
    done
}
