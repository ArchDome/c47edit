//! c47menu: silence the game's own sounds while the load curtain is up (owner, playtest 022: "a laptop beep or
//! text-typing sound for a split second on a load"). Feature of loadscreen.rs ([Menu] LoadScreen=1).
//!
//! Why not OpenAL's listener gain (loadscreen.rs ls_show): Sound.dll makes its device with
//! CoCreateInstance(CLSID_DirectSound), so COM loads the SYSTEM dsound.dll - with or without DSOAL in the game folder,
//! the game's sounds are not OpenAL sources and the listener gain reaches nothing.
//!
//! Here, once (47 alive in a mission): a tiny DirectSound device of our own from the same system dsound.dll, one plain
//! and one 3D secondary buffer; their vtables are the classes every game buffer shares. Four slots are patched in
//! each (Release, GetVolume, Play, SetVolume) so that:
//!   - every buffer the game plays or sets a volume on is in a table (removed when its last Release frees it), with
//!     the volume the game wants;
//!   - while muted, a buffer the game plays is set to -10000 (silence) first, SetVolume only records, GetVolume
//!     answers what the game asked for;
//!   - ds_mute(true) sets every buffer in the table to -10000, ds_mute(false) gives each its volume back.
//! Buffers without DSBCAPS_CTRLVOLUME can't be turned down (SetVolume fails) and play as before.
use crate::*;
use core::sync::atomic::{AtomicBool, AtomicI32, AtomicUsize, Ordering::SeqCst};

type FnDsCreate = unsafe extern "system" fn(*const u8, *mut usize, usize) -> i32;
type FnCall1 = unsafe extern "system" fn(usize) -> u32;
type FnGetVol = unsafe extern "system" fn(usize, *mut i32) -> i32;
type FnSetVol = unsafe extern "system" fn(usize, i32) -> i32;
type FnPlay = unsafe extern "system" fn(usize, u32, u32, u32) -> i32;
type FnCreateBuf = unsafe extern "system" fn(usize, *const u8, *mut usize, usize) -> i32;
type FnCoop = unsafe extern "system" fn(usize, usize, u32) -> i32;
type FnGetSysDir = unsafe extern "system" fn(*mut u8, u32) -> u32;
type FnDesktop = unsafe extern "system" fn() -> usize;

const SILENT: i32 = -10000;
const N: usize = 512;
const S_RELEASE: usize = 2; const S_GETVOL: usize = 6; const S_PLAY: usize = 12; const S_SETVOL: usize = 15;

static DS_STATE: AtomicUsize = AtomicUsize::new(0);   // 0 not tried, 1 hooked, 2 failed (step << 8)
static DS_MUTED: AtomicBool = AtomicBool::new(false);
// The level the game's buffers are turned down by (mB): 0 none, SILENT = muted (the load curtain), else a duck
// (death_music.rs: the jingle over a busy death scene, playtest 030). A duck is relative: each buffer plays at the
// volume the game wants + ATTEN. The curtain's mute wins over a duck; a duck never lifts the curtain's mute.
static ATTEN: AtomicI32 = AtomicI32::new(0);
static DS_DUCKS: AtomicUsize = AtomicUsize::new(0);   // tests: ducks started
fn applied(want: i32) -> i32 { let a = ATTEN.load(SeqCst); if a <= SILENT { SILENT } else { (want + a).max(SILENT) } }
static DS_LOCK: AtomicBool = AtomicBool::new(false);
static DS_HUSHED: AtomicUsize = AtomicUsize::new(0);  // tests: plays silenced while muted
static DS_MUTES: AtomicUsize = AtomicUsize::new(0);   // tests: ds_mute(true) calls | buffers turned down << 16 (last)
static mut VT: [usize; 2] = [0; 2];
static mut REAL: [[usize; 4]; 2] = [[0; 4]; 2];       // per vtable: release, getvol, play, setvol
static mut BUF: [usize; N] = [0; N];
static mut WANT: [i32; N] = [0; N];
static mut NB: usize = 0;

fn lock() { while DS_LOCK.compare_exchange(false, true, SeqCst, SeqCst).is_err() { core::hint::spin_loop(); } }
fn unlock() { DS_LOCK.store(false, SeqCst); }

unsafe fn real(this: usize, k: usize) -> usize {
    let vt = (this as *const usize).read();
    if vt == VT[0] { REAL[0][k] } else if vt == VT[1] { REAL[1][k] } else { 0 }
}
unsafe fn find(this: usize) -> Option<usize> { (0..NB).find(|&i| BUF[i] == this) }
/// The buffer's slot (added with `want` if new; None when the table is full). Call with the lock held.
unsafe fn slot(this: usize, want: i32) -> Option<usize> {
    if let Some(i) = find(this) { return Some(i); }
    if NB >= N { return None; }
    BUF[NB] = this; WANT[NB] = want; NB += 1;
    Some(NB - 1)
}
unsafe fn cur_vol(this: usize) -> i32 {
    let gv = real(this, 1);
    let mut v = 0i32;
    if gv != 0 { let gv: FnGetVol = core::mem::transmute(gv); if gv(this, &mut v) < 0 { v = 0; } }
    v
}

unsafe extern "system" fn h_release(this: usize) -> u32 {
    let f = real(this, 0);
    if f == 0 { return 0; }
    let f: FnCall1 = core::mem::transmute(f);
    lock();
    let r = f(this);
    if r == 0 { if let Some(i) = find(this) { NB -= 1; BUF[i] = BUF[NB]; WANT[i] = WANT[NB]; } }
    unlock();
    r
}
unsafe extern "system" fn h_getvol(this: usize, out: *mut i32) -> i32 {
    if DS_MUTED.load(SeqCst) && !out.is_null() {
        lock();
        let w = find(this).map(|i| WANT[i]);
        unlock();
        if let Some(w) = w { *out = w; return 0; }
    }
    let f = real(this, 1);
    if f == 0 { return -1; }
    let f: FnGetVol = core::mem::transmute(f);
    f(this, out)
}
unsafe extern "system" fn h_setvol(this: usize, v: i32) -> i32 {
    let f = real(this, 3);
    if f == 0 { return -1; }
    let f: FnSetVol = core::mem::transmute(f);
    lock();
    match slot(this, v) { Some(i) => WANT[i] = v, None => {} }
    unlock();
    if DS_MUTED.load(SeqCst) { let r = f(this, applied(v)); return if r < 0 { r } else { 0 }; }
    f(this, v)
}
unsafe extern "system" fn h_play(this: usize, r1: u32, prio: u32, flags: u32) -> i32 {
    let f = real(this, 2);
    if f == 0 { return -1; }
    let f: FnPlay = core::mem::transmute(f);
    let sv = real(this, 3);
    let v = { lock(); let known = find(this).is_some(); unlock(); if known { 0 } else { cur_vol(this) } };
    lock(); let want = slot(this, v).map(|i| WANT[i]).unwrap_or(v); unlock();
    if DS_MUTED.load(SeqCst) && sv != 0 {
        let sv: FnSetVol = core::mem::transmute(sv);
        if sv(this, applied(want)) >= 0 { DS_HUSHED.fetch_add(1, SeqCst); }
    }
    f(this, r1, prio, flags)
}

unsafe fn patch_vt(i: usize, vt: usize) -> bool {
    let vp = export(module(b"kernel32.dll"), b"VirtualProtect");
    if vp == 0 { return false; }
    let vp: FnVirtualProtect = core::mem::transmute(vp);
    let p = vt as *mut usize;
    let hooks = [h_release as usize, h_getvol as usize, h_play as usize, h_setvol as usize];
    let slots = [S_RELEASE, S_GETVOL, S_PLAY, S_SETVOL];
    let mut old = 0u32;
    if vp(p as *mut u8, (S_SETVOL + 1) * 4, 0x04, &mut old) == 0 { return false; }
    for k in 0..4 { REAL[i][k] = p.add(slots[k]).read(); }
    VT[i] = vt;
    for k in 0..4 { p.add(slots[k]).write(hooks[k]); }
    vp(p as *mut u8, (S_SETVOL + 1) * 4, old, &mut old);
    true
}

/// Once, from the game thread with 47 alive: hook the system DirectSound's buffer classes.
pub(crate) unsafe fn ds_hook() {
    if DS_STATE.load(SeqCst) != 0 || LS_ON.load(SeqCst) == 0 { return; }
    DS_STATE.store(2, SeqCst);
    let fail = |step: usize| DS_STATE.store(2 | step << 8, SeqCst);
    let k = module(b"kernel32.dll");
    let (gsd, ll) = (export(k, b"GetSystemDirectoryA"), export(k, b"LoadLibraryA"));
    if gsd == 0 || ll == 0 { return fail(1); }
    let (gsd, ll): (FnGetSysDir, FnLoadLibraryA) = (core::mem::transmute(gsd), core::mem::transmute(ll));
    let mut path = [0u8; 300];
    let n = gsd(path.as_mut_ptr(), 260) as usize;
    if n == 0 || n > 260 { return fail(2); }
    for (i, &c) in b"\\dsound.dll\0".iter().enumerate() { path[n + i] = c; }
    let m = ll(path.as_ptr());                              // the system one: what COM gives Sound.dll
    if m.is_null() { return fail(3); }
    let cr = export(m, b"DirectSoundCreate");
    if cr == 0 { return fail(4); }
    let cr: FnDsCreate = core::mem::transmute(cr);
    let mut ds = 0usize;
    if cr(core::ptr::null(), &mut ds, 0) < 0 || ds == 0 { return fail(5); }
    let dvt = (ds as *const usize).read() as *const usize;
    let coop: FnCoop = core::mem::transmute(dvt.add(6).read());
    let mk: FnCreateBuf = core::mem::transmute(dvt.add(3).read());
    let rel: FnCall1 = core::mem::transmute(dvt.add(2).read());
    let mut hw = crate::laptop::FOUND.load(SeqCst);
    if hw == 0 {
        let u = module(b"user32.dll");
        let d = if u.is_null() { 0 } else { export(u, b"GetDesktopWindow") };
        if d != 0 { let d: FnDesktop = core::mem::transmute(d); hw = d(); }
    }
    if coop(ds, hw, 1) < 0 { rel(ds); return fail(6); }     // DSSCL_NORMAL
    // WAVEFORMATEX: PCM mono 22050 Hz 16 bit
    let mut wf = [0u8; 18];
    wf[0] = 1; wf[2] = 1; wf[4..8].copy_from_slice(&22050u32.to_le_bytes()); wf[8..12].copy_from_slice(&44100u32.to_le_bytes());
    wf[12] = 2; wf[14] = 16;
    let mut nvt = 0usize;
    for flags in [0x80u32, 0x80 | 0x10] {                  // DSBCAPS_CTRLVOLUME, + DSBCAPS_CTRL3D
        let mut d = [0u8; 36];                              // DSBUFFERDESC
        d[0..4].copy_from_slice(&36u32.to_le_bytes()); d[4..8].copy_from_slice(&flags.to_le_bytes());
        d[8..12].copy_from_slice(&4096u32.to_le_bytes()); d[16..20].copy_from_slice(&(wf.as_ptr() as u32).to_le_bytes());
        let mut b = 0usize;
        if mk(ds, d.as_ptr(), &mut b, 0) < 0 || b == 0 { continue; }
        let bvt = (b as *const usize).read();
        let brel: FnCall1 = core::mem::transmute((bvt as *const usize).add(2).read());
        if nvt < 2 && VT[0] != bvt && VT[1] != bvt && patch_vt(nvt, bvt) { nvt += 1; }
        brel(b);                                            // (through the hook now: not in the table, nothing to do)
    }
    rel(ds);
    if nvt == 0 { return fail(7); }
    DS_STATE.store(1 | nvt << 4, SeqCst);
}

/// Every buffer in the table to `level` (0 = what the game wants). Returns how many were set.
unsafe fn set_level(level: i32) -> usize {
    lock();
    let was = ATTEN.swap(level, SeqCst);
    let mut n = 0usize;
    for i in 0..NB {
        let b = BUF[i];
        if was == 0 { WANT[i] = cur_vol(b); }                 // (turned down already: WANT holds the game's volume)
        let sv = real(b, 3);
        if sv != 0 { let sv: FnSetVol = core::mem::transmute(sv); if sv(b, if level == 0 { WANT[i] } else { applied(WANT[i]) }) >= 0 { n += 1; } }
    }
    DS_MUTED.store(level != 0, SeqCst);
    unlock();
    n
}
/// The curtain goes up (true) / comes down (false).
pub(crate) unsafe fn ds_mute(on: bool) {
    if DS_STATE.load(SeqCst) & 0xf != 1 { return; }
    if on {
        if ATTEN.load(SeqCst) == SILENT { return; }
        let n = set_level(SILENT);
        DS_MUTES.store((DS_MUTES.load(SeqCst) & 0xffff).wrapping_add(1) | n.min(0xffff) << 16, SeqCst);
    } else {
        if ATTEN.load(SeqCst) == 0 { return; }
        set_level(0);
    }
}
/// The game's sound down by `mb` (negative mB) while on; off lifts only this duck (not the curtain's mute).
pub(crate) unsafe fn ds_duck(on: bool, mb: i32) {
    if DS_STATE.load(SeqCst) & 0xf != 1 { return; }
    let a = ATTEN.load(SeqCst);
    if on { if a == 0 { set_level(mb); DS_DUCKS.fetch_add(1, SeqCst); } }
    else if a == mb { set_level(0); }
}
/// Tests: ducks started | the level now (mB, as u16) << 16.
#[no_mangle] pub extern "system" fn c47menu_ds_duck() -> usize { DS_DUCKS.load(SeqCst) & 0xffff | ((ATTEN.load(SeqCst) as u16) as usize) << 16 }

/// Tests: state (0 not tried, 1 hooked | vtables << 4, 2 failed | step << 8) | buffers in the table << 16.
#[no_mangle] pub extern "system" fn c47menu_dsm() -> usize { DS_STATE.load(SeqCst) & 0xffff | unsafe { NB } << 16 }
/// Tests: plays silenced while muted; and mutes | buffers turned down by the last mute << 16.
#[no_mangle] pub extern "system" fn c47menu_ds_hushed() -> usize { DS_HUSHED.load(SeqCst) }
#[no_mangle] pub extern "system" fn c47menu_ds_mutes() -> usize { DS_MUTES.load(SeqCst) }
/// Tests: 1 while muted.
#[no_mangle] pub extern "system" fn c47menu_ds_muted() -> usize { DS_MUTED.load(SeqCst) as usize }

/// Worker tick: hook once 47 is in a mission (Sound.dll's device exists by then).
pub(crate) unsafe fn ds_tick() {
    if DS_STATE.load(SeqCst) != 0 || LS_ON.load(SeqCst) == 0 { return; }
    if let Some(nv) = &NAV { if hero(nv) != 0 { ds_hook(); } }
}
