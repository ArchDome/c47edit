//! c47menu: training tips bookkeeping (feature training_tips; texts and triggers: tasks/notes/training-tips.md, script
//! side: tools/rr_training_tips.py patches C0_1's MissionControl.sdl).
//!
//! The script shows a tip <id> unless scene int RR_Tip_<id> is set, and sets it when it shows it. This makes that
//! last across visits: when a level whose script set RR_TipsLevel = 1 is running, c47menu sets RR_Tip_<id> = 1 for
//! every id in c47menu.ini [TrainingTips] Seen=Id1,Id2,... and then RR_TipsReady = 1 (the script waits up to 3 s for
//! it); afterwards it walks the scene store for RR_Tip_* entries the script set and appends new ids to Seen. It also
//! keeps scene int RR_InputPad = 1 while the controller was the last input device (the script then shows the pad
//! text); see tt_input_pad. Runs on the game thread (SwapBuffers hook, like rating.rs: OpenGL renderer), ~2x a second.
//! ini [Menu] TrainingTips=1 (0 = off: tips show once per visit, keyboard texts).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

static TT_ON: AtomicUsize = AtomicUsize::new(0);
static TT_STORE: AtomicUsize = AtomicUsize::new(0);         // the scene store the seen tips were loaded into
static TT_NEXT: AtomicUsize = AtomicUsize::new(0);
static TT_SAVED: AtomicUsize = AtomicUsize::new(0);         // tests: ids appended to Seen
static mut TT_GPS: usize = 0;                               // GetPrivateProfileStringA
static mut TT_WPS: usize = 0;                               // WritePrivateProfileStringA
static mut TT_SEEN: [u8; 512] = [0; 512];                   // "Id1,Id2,..." as in the ini
static mut TT_PAD: i32 = -1;                                // RR_InputPad last written

pub(crate) unsafe fn tt_init(on: bool) {
    if !on { return; }
    let k = module(b"kernel32.dll");
    TT_GPS = export(k, b"GetPrivateProfileStringA"); TT_WPS = export(k, b"WritePrivateProfileStringA");
    if TT_GPS != 0 && TT_WPS != 0 { TT_ON.store(1, SeqCst); }
}

/// The controller was the last input device. On this branch there is no last-device tracking yet: the controller
/// branch has it (input.rs LAST_PAD, set by pad_tick / window.rs dev_msg). MERGE: return LAST_PAD != 0 there.
unsafe fn tt_input_pad() -> bool { false }

unsafe fn set_int(nv: &Nav, name: &[u8], v: i32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let set_i: unsafe extern "thiscall" fn(usize, *const u8, i32, u32) = core::mem::transmute(u32at(u32at(st) + 0x68));
    set_i(st, name.as_ptr(), v, 2);
}

unsafe fn seen_len() -> usize { let s = &*core::ptr::addr_of!(TT_SEEN); s.iter().position(|&c| c == 0).unwrap_or(s.len()) }

/// Is `id` in the Seen list?
unsafe fn seen_has(id: &[u8]) -> bool {
    let s = &(&*core::ptr::addr_of!(TT_SEEN))[..seen_len()];
    s.split(|&c| c == b',').any(|p| p == id)
}

/// "RR_Tip_" + id + NUL into `out`; false if it does not fit.
fn tip_name(id: &[u8], out: &mut [u8; 48]) -> bool {
    const P: &[u8] = b"RR_Tip_";
    if id.is_empty() || P.len() + id.len() + 1 > out.len() { return false; }
    *out = [0; 48]; out[..P.len()].copy_from_slice(P); out[P.len()..P.len() + id.len()].copy_from_slice(id);
    true
}

unsafe fn load_seen() {
    let g: FnGetPrivateProfileStringA = core::mem::transmute(TT_GPS);
    let s = &mut *core::ptr::addr_of_mut!(TT_SEEN);
    *s = [0; 512];
    g(b"TrainingTips\0".as_ptr(), b"Seen\0".as_ptr(), b"\0".as_ptr(), s.as_mut_ptr(), 511, core::ptr::addr_of!(INI) as *const u8);
}

unsafe fn append_seen(id: &[u8]) {
    let n = seen_len();
    let s = &mut *core::ptr::addr_of_mut!(TT_SEEN);
    let need = id.len() + if n > 0 { 1 } else { 0 };
    if n + need + 1 > s.len() { return; }
    let mut p = n;
    if n > 0 { s[p] = b','; p += 1; }
    s[p..p + id.len()].copy_from_slice(id); s[p + id.len()] = 0;
    let w: unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32 = core::mem::transmute(TT_WPS);
    w(b"TrainingTips\0".as_ptr(), b"Seen\0".as_ptr(), s.as_ptr(), core::ptr::addr_of!(INI) as *const u8);
    TT_SAVED.fetch_add(1, SeqCst);
}

/// Game thread, every frame (overlay SwapBuffers hook).
pub(crate) unsafe fn tt_frame(now: u32) {
    if TT_ON.load(SeqCst) == 0 { return; }
    if now.wrapping_sub(TT_NEXT.load(SeqCst) as u32) >= 0x8000_0000 { return; }
    TT_NEXT.store(now.wrapping_add(500) as usize, SeqCst);
    let nv = match &NAV { Some(n) => n, None => return };
    let st = scene_store(nv);
    if st == 0 || scene_int(nv, b"RR_TipsLevel\0") != 1 { if st != TT_STORE.load(SeqCst) { TT_STORE.store(0, SeqCst); } return; }
    if st != TT_STORE.load(SeqCst) || scene_int(nv, b"RR_TipsReady\0") == 0 {
        // the training started (or was reloaded): hand the script the tips already seen
        TT_STORE.store(st, SeqCst); TT_PAD = -1;
        load_seen();
        let s = *core::ptr::addr_of!(TT_SEEN);
        for id in s[..seen_len()].split(|&c| c == b',') {
            let mut nm = [0u8; 48];
            if tip_name(id, &mut nm) { set_int(nv, &nm, 1); }
        }
        set_int(nv, b"RR_TipsReady\0", 1);
    }
    let pad = tt_input_pad() as i32;
    if pad != TT_PAD { TT_PAD = pad; set_int(nv, b"RR_InputPad\0", pad); }
    // tips the script showed since: RR_Tip_<id> = 1 not in Seen yet
    let mut new: [[u8; 40]; 16] = [[0; 40]; 16]; let mut k = 0;
    scene_walk(nv, &mut |name: &[u8], kind: u32, v: u32| {
        if kind != 1 || v != 1 || !name.starts_with(b"RR_Tip_") || k >= 16 { return; }
        let id = &name[7..];
        if id.is_empty() || id.len() >= 40 || seen_has(id) { return; }
        new[k][..id.len()].copy_from_slice(id); k += 1;
    });
    for i in 0..k {
        let n = new[i].iter().position(|&c| c == 0).unwrap_or(40);
        append_seen(&new[i][..n]);
    }
}

/// Tests: how many tip ids were saved to the ini since start.
#[no_mangle]
pub extern "system" fn c47menu_training_tips() -> usize { TT_SAVED.load(SeqCst) }
