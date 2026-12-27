//! Draw distance and its keys (owner, 2026-12-25: "lets bring back [ and ] keys adjusting draw distance"; percent of the
//! level camera's range since 007: "distant grey objects pop in and out down the street"). Notes: tasks/notes/draw-keys.md.
//!
//! The gameplay camera (the "MouseConCam" ZCAMERA) has the level's Far plane at +0x186 (double; C1_2 / C1_4: 6000 cm)
//! and the renderer derives its distance fog from it (scratch/mv_drawdist.py: Far 1500 fogs the street grey and drops the
//! buildings beyond it). The worker finds that camera (object table scan, at most every ~0.5 s while none is known) and
//! the level's percent; the camera hook (fp_clamp, game thread) keeps Far at level value x percent. Cutscene cameras are
//! other objects: never touched. dd_pure.rs marks what we write, so the level's own value is never lost.
//! c47menu.ini: [Menu] DrawDistance = every level's default, [DrawDistance] C2_1=150 = that level's default (the shipped
//! table, build_mod.py DRAW_LEVELS), [DrawDistanceMine] C2_1=200 = the player's choice (wins; only the keys write there,
//! and back at the default they take the line out again, so later defaults reach him). [Menu] DrawDistanceKeys=0: no keys. DrawDistanceLessKey / MoreKey: virtual-key codes (0 = none).
#![allow(static_mut_refs)]
use crate::*;
use crate::dd_pure::*;
use core::sync::atomic::{AtomicU32, AtomicUsize, Ordering::SeqCst};

pub(crate) const TOAST_DD: usize = 71;
pub(crate) const SC_LESS: usize = 0x1a;                    // the two keys right of P, whatever the layout prints on them
pub(crate) const SC_MORE: usize = 0x1b;
const VK_LESS: usize = 0xdb;                               // the ini's defaults (US names): taken by position
const VK_MORE: usize = 0xdd;
const REPEAT_MS: u32 = 350;
const DD_FAR: usize = 0x186;

/// CameraHooks=0: the stock camera, nothing here runs.
pub(crate) static DD_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static DD_KEYS: AtomicUsize = AtomicUsize::new(0);
pub(crate) static LESS_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static MORE_KEY: AtomicUsize = AtomicUsize::new(0);
static DD_DEF: AtomicU32 = AtomicU32::new(250);
static DD_PCT: AtomicU32 = AtomicU32::new(250);
static LVL_DEF: AtomicU32 = AtomicU32::new(250);           // the level's default
pub(crate) static DD_CAM: AtomicUsize = AtomicUsize::new(0);
static mut LEVEL: [u8; 24] = [0; 24];                      // the level DD_PCT belongs to
static SAVE: AtomicU32 = AtomicU32::new(0);                // percent to write for SAVE_LVL (0 = nothing, DROP = take the line out)
const DROP: u32 = u32::MAX;
static mut SAVE_LVL: [u8; 24] = [0; 24];
static LAST: AtomicU32 = AtomicU32::new(0);
pub(crate) static mut DD_TEXT: [u8; 32] = [0; 32];
/// Tests: [0] camera, [1] its level Far, [2] the Far set (f32 bits), [3] writes.
#[no_mangle]
pub static mut c47menu_drawdist: [u32; 4] = [0; 4];
/// Tests: [0] percent, [1] steps taken by the keys, [2] ini writes, [3] less key, [4] more key (VK), [5..8] level code.
#[no_mangle]
pub static mut c47menu_dd_state: [u32; 8] = [0; 8];

/// Worker, once, after the ini path and the key helpers are there.
pub(crate) unsafe fn dd_init(gpi: FnGetPrivateProfileIntA, cams: bool) {
    let ini = |k: &[u8], d: i32| gpi(b"Menu\0".as_ptr(), k.as_ptr(), d, core::ptr::addr_of!(INI) as *const u8) as i32;
    let d = clamp(ini(b"DrawDistance\0", 250).max(0) as u32);
    DD_DEF.store(d, SeqCst); DD_PCT.store(d, SeqCst);
    DD_ON.store(cams as usize, SeqCst);
    if !cams || ini(b"DrawDistanceKeys\0", 1) == 0 { return; }
    let at = |vk: usize, def: usize, sc: usize| if vk == def { let v = crate::native_keys::sc_to_vk(sc); if v != 0 { v } else { vk } } else { vk };
    LESS_KEY.store(at(ini(b"DrawDistanceLessKey\0", VK_LESS as i32) as usize & 0xff, VK_LESS, SC_LESS), SeqCst);
    MORE_KEY.store(at(ini(b"DrawDistanceMoreKey\0", VK_MORE as i32) as usize & 0xff, VK_MORE, SC_MORE), SeqCst);
    DD_KEYS.store(1, SeqCst);
}

const MINE: &[u8] = b"DrawDistanceMine\0";
static mut OBJ_LVL: [u8; 24] = [0; 24];                    // no scene seen (loaded late, a test's direct start): named by an object, as playtest.rs
unsafe fn code() -> [u8; 24] {
    if let Some(l) = crate::playtest::level_from_scene() { return l; }
    if OBJ_LVL[0] != 0 { return OBJ_LVL; }
    let mut o = [0u8; 24]; o[..5].copy_from_slice(b"Other"); o
}

unsafe fn is_cam(p: usize) -> bool {
    if !ok(p, DD_FAR + 8) { return false; }
    let nm = u32at(p + 0x34);
    ok(nm, 12) && core::slice::from_raw_parts(nm as *const u8, 12) == b"MouseConCam\0"
}

unsafe fn flush() {
    let p = SAVE.swap(0, SeqCst);
    if p == 0 { return; }
    let lv = SAVE_LVL;
    if p == DROP { crate::options::del_ini(MINE, &lv); } else { crate::options::write_ini(MINE, &lv, p as usize); }
    c47menu_dd_state[2] += 1;
}

/// Worker (n = its tick counter, 10 ms each): the level's percent, the ini, the gameplay camera.
pub(crate) unsafe fn dd_tick(n: u32) {
    if DD_ON.load(SeqCst) == 0 { return; }
    flush();
    if n % 5 == 0 {
        let lv = code();
        if lv != LEVEL {
            if let Some(f) = GPI {
                let get = |sec: &[u8], or: u32| { let v = f(sec.as_ptr(), lv.as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) as i32;
                                                  if v > 0 { clamp(v as u32) } else { or } };
                let d = get(b"DrawDistance\0", DD_DEF.load(SeqCst));
                LVL_DEF.store(d, SeqCst);
                DD_PCT.store(get(MINE, d), SeqCst);
            }
            LEVEL = lv;
            for i in 0..3 { c47menu_dd_state[5 + i] = u32::from_le_bytes([lv[4 * i], lv[4 * i + 1], lv[4 * i + 2], lv[4 * i + 3]]); }
        }
        c47menu_dd_state[0] = DD_PCT.load(SeqCst);
        c47menu_dd_state[3] = LESS_KEY.load(SeqCst) as u32; c47menu_dd_state[4] = MORE_KEY.load(SeqCst) as u32;
    }
    let c = DD_CAM.load(SeqCst);
    if c != 0 && is_cam(c) { return; }
    if n % 50 != 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let mut found = 0;
    let look = crate::playtest::level_from_scene().is_none();
    let mut l = [0u8; 24]; let mut have = false;
    for_objects(nv, &mut |p| {
        if found == 0 && is_cam(p) { found = p; }
        if look && !have { let nm = u32at(p + 0x34); have = nm > 0x10000 && nm < 0x7fff_0000 && crate::playtest::level_from(nm, &mut l); }
    });
    if found != 0 { OBJ_LVL = if have { l } else { [0; 24] }; }
    DD_CAM.store(found, SeqCst);
}
pub(crate) static mut GPI: Option<FnGetPrivateProfileIntA> = None;

/// Game thread (camera hook): the camera's Far = the level's own x the percent.
pub(crate) unsafe fn dd_apply() {
    let c = DD_CAM.load(SeqCst);
    if DD_ON.load(SeqCst) == 0 || c == 0 || !is_cam(c) { return; }
    let p = (c + DD_FAR) as *mut f64;
    let far = p.read_unaligned();
    let pct = DD_PCT.load(SeqCst);
    let (base, has) = base_of(far);
    if has == pct || !(base > 100.0 && base < 1.0e6) { return; }
    let v = far_for(base, pct);
    p.write_unaligned(v);
    let d = core::ptr::addr_of_mut!(c47menu_drawdist) as *mut u32;
    *d = c as u32; *d.add(1) = (base as f32).to_bits(); *d.add(2) = (v as f32).to_bits(); *d.add(3) = (*d.add(3)).wrapping_add(1);
}

/// Window hook (game thread): the two keys. true = taken.
pub(crate) unsafe fn dd_key(msg: u32, wp: usize, lp: isize) -> bool {
    if DD_KEYS.load(SeqCst) == 0 || !(msg == 0x0100 || msg == 0x0101) { return false; }
    let up = crate::window::key_hit(MORE_KEY.load(SeqCst), msg, wp, lp);
    if !up && !crate::window::key_hit(LESS_KEY.load(SeqCst), msg, wp, lp) { return false; }
    if CONSOLE.load(SeqCst) != 0 || laptop_up() || crate::window::keys_screen_up() || crate::skip_hint::cs_playing() { return false; }
    if match &NAV { Some(nv) => pointer(nv).is_some(), None => true } { return false; }
    let c = DD_CAM.load(SeqCst);
    if c == 0 || !is_cam(c) || code() != LEVEL { return false; }    // no mission, or its percent is not read yet
    if msg == 0x0101 { return true; }
    let now = match TICKS { Some(t) => t(), None => return true };
    if !due(lp & (1 << 30) != 0, now, LAST.load(SeqCst), REPEAT_MS) { return true; }
    LAST.store(now, SeqCst);
    let cur = DD_PCT.load(SeqCst);
    let def = LVL_DEF.load(SeqCst);
    let p = step(cur, up, def);
    if p != cur {
        DD_PCT.store(p, SeqCst);
        SAVE_LVL = LEVEL;
        SAVE.store(match keep(p, def) { 0 => DROP, k => k }, SeqCst);
        c47menu_dd_state[1] += 1;
    }
    text(p, def, &mut DD_TEXT);
    toast(TOAST_DD);
    true
}

/// Test export: the address of the line on screen while it is ours, 0 = none.
#[no_mangle]
pub extern "system" fn c47menu_dd_toast() -> usize {
    unsafe { let t = core::ptr::addr_of!(DD_TEXT) as usize; match crate::overlay::ov_text() { Some(s) if s.as_ptr() as usize == t => t, _ => 0 } }
}
