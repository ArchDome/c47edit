//! c47menu: notoriety carried over between missions (feature `notoriety`, ini [Notoriety] Enabled=1, default off;
//! tasks/notes/notoriety.md). Blood Money style: a messy mission makes the next one harder.
//!
//! Per profile (profiles.rs, C47Saves\<key>\notoriety.ini) and per difficulty: a value 0..Max.
//!   - a mission that ends well (rating.rs rt_screen_begin, the frozen statistics) adds
//!     bodies x WBody + alarms x WAlarm + witnesses x WWitness + times spotted x WSpotted + civilians x WCivKill +
//!     guards x WGuardKill, then subtracts DecayPerMission; a Silent Assassin mission subtracts CleanDecay instead
//!     (the mission's own additions are 0 then).
//!   - at the next mission: the suspicion meter rises x (1 + value x SusPerPoint / 1000) (suspicion.rs) and the alert
//!     level (alert.rs, feature alert_levels) starts at 1 from Level1At, at 2 from Level2At.
//!   - the rating screen shows "Notoriety: N (+d)" (rt_panel -> nt_panel).
//! Without a profile (profiles off or none picked) nothing is stored and nothing changes.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static NT_ON: AtomicUsize = AtomicUsize::new(0);
static mut CFG: [i32; 13] = [10, 15, 5, 3, 8, 2, 15, 5, 100, 5, 50, 90, 1];
// indices
const W_BODY: usize = 0; const W_ALARM: usize = 1; const W_WIT: usize = 2; const W_SPOT: usize = 3; const W_CIV: usize = 4;
const W_GUARD: usize = 5; const CLEAN: usize = 6; const DECAY: usize = 7; const MAX: usize = 8; const SUS: usize = 9;
const L1: usize = 10; const L2: usize = 11; const SHOW: usize = 12;
const KEYS: [&[u8]; 13] = [b"WBody\0", b"WAlarm\0", b"WWitness\0", b"WSpotted\0", b"WCivKill\0", b"WGuardKill\0",
    b"CleanDecay\0", b"DecayPerMission\0", b"Max\0", b"SusPerPoint\0", b"Level1At\0", b"Level2At\0", b"Show\0"];

static NT_VALUE: AtomicUsize = AtomicUsize::new(0);          // the current profile + difficulty's value (cached)
static NT_CACHE_KEY: AtomicUsize = AtomicUsize::new(usize::MAX);
static NT_FRAMES: AtomicUsize = AtomicUsize::new(0);
static mut LAST: (bool, i32, i32) = (false, 0, 0);            // shown on the rating screen: (valid, new value, delta)

/// For tests: [0] value now, [1] last mission delta, [2] missions recorded, [3] alert floor offered, [4] suspicion x1000
#[no_mangle]
pub static mut c47menu_notoriety: [i32; 8] = [0; 8];
unsafe fn dbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_notoriety) as *mut i32).add(i) }

fn key_for(diff: usize) -> [u8; 8] { let mut k = *b"Value_0\0"; k[6] = b'0' + diff.min(2) as u8; k }

unsafe fn load(diff: usize) -> i32 {
    let k = key_for(diff);
    pf_ini_get(b"notoriety.ini\0", b"Notoriety\0", &k, 0) as i32
}

/// suspicion.rs rate(): the notoriety multiplier.
pub(crate) fn nt_suspicion_factor() -> f32 {
    if NT_ON.load(SeqCst) == 0 { return 1.0; }
    let v = NT_VALUE.load(SeqCst) as f32;
    1.0 + v * unsafe { CFG[SUS] } as f32 / 1000.0
}

/// Game thread (SwapBuffers hook): keep the cached value current (profile / difficulty changes) and offer the alert floor.
pub(crate) unsafe fn nt_frame() {
    if NT_ON.load(SeqCst) == 0 { return; }
    if NT_FRAMES.fetch_add(1, SeqCst) % 60 != 0 { return; }
    let diff = SUS_DIFF.load(SeqCst).min(2);
    let key = pf_key_hash() ^ (diff << 28);
    if pf_key_hash() == 0 { NT_VALUE.store(0, SeqCst); al_set_floor(0); return; }
    if NT_CACHE_KEY.swap(key, SeqCst) != key { NT_VALUE.store(load(diff).max(0) as usize, SeqCst); }
    let v = NT_VALUE.load(SeqCst) as i32;
    let floor = if v >= CFG[L2] { 2 } else if v >= CFG[L1] { 1 } else { 0 };
    al_set_floor(floor);
    *dbg(0) = v; *dbg(3) = floor as i32; *dbg(4) = (nt_suspicion_factor() * 1000.0) as i32;
}

/// rating.rs, a mission ended well (stats frozen): add this mission's notoriety.
pub(crate) unsafe fn nt_mission_done(s: &Stats, rating: usize) {
    LAST.0 = false;
    if NT_ON.load(SeqCst) == 0 || pf_key_hash() == 0 { return; }
    let c = &*core::ptr::addr_of!(CFG);
    let diff = SUS_DIFF.load(SeqCst).min(2);
    let old = load(diff);
    let add = s.bodies * c[W_BODY] + s.alarms * c[W_ALARM] + s.witnesses * c[W_WIT] + s.spotted * c[W_SPOT]
        + s.k_civ * c[W_CIV] + s.k_guard * c[W_GUARD];
    let delta = if rating == 0 && add == 0 { -c[CLEAN] } else { add - c[DECAY] };
    let new = (old + delta).clamp(0, c[MAX]);
    let mut v = Buf::new(); v.u(new as u32);
    let k = key_for(diff);
    pf_ini_put(b"notoriety.ini\0", b"Notoriety\0", &k, &v);
    NT_VALUE.store(new as usize, SeqCst);
    NT_CACHE_KEY.store(pf_key_hash() ^ (diff << 28), SeqCst);
    LAST = (true, new, new - old);
    *dbg(1) = new - old; *dbg(2) += 1; *dbg(0) = new;
}

/// rating.rs rt_panel: the notoriety line at (x, y): the right column's last row.
pub(crate) unsafe fn nt_panel(g: &Gl, hdc: usize, x: f32, y: f32) {
    let l = &*core::ptr::addr_of!(LAST);
    if NT_ON.load(SeqCst) == 0 || !l.0 || CFG[SHOW] == 0 { return; }
    let mut b = Buf::new();
    b.s(b"Notoriety: ").u(l.1 as u32);
    if l.2 > 0 { b.s(b" (+").u(l.2 as u32).s(b")"); } else if l.2 < 0 { b.s(b" (-").u((-l.2) as u32).s(b")"); }
    let col = if l.2 > 0 { (0.98, 0.55, 0.25) } else { (0.55, 0.85, 0.55) };
    crate::sa_font::sf_draw(g, hdc, &b.b, Some(x), y, col, 0.9, crate::sa_font::SHADOW | crate::sa_font::TIGHT);
}

/// Test export: set this profile + difficulty's value (as if earned); returns the value now.
#[no_mangle]
pub extern "system" fn c47menu_notoriety_set(v: u32) -> u32 {
    unsafe {
        if NT_ON.load(SeqCst) == 0 || pf_key_hash() == 0 { return u32::MAX; }
        let diff = SUS_DIFF.load(SeqCst).min(2);
        let mut b = Buf::new(); b.u(v);
        pf_ini_put(b"notoriety.ini\0", b"Notoriety\0", &key_for(diff), &b);
        NT_CACHE_KEY.store(usize::MAX, SeqCst);
        v
    }
}

/// At start: ini [Notoriety].
pub(crate) unsafe fn nt_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Notoriety\0".as_ptr(), b"Enabled\0".as_ptr(), 0, ini) == 0 { return; }
    for i in 0..13 { CFG[i] = f(b"Notoriety\0".as_ptr(), KEYS[i].as_ptr(), CFG[i], ini) as i32; }
    // a negative Max made nt_mission_done's clamp(0, Max) panic (min > max) = the panic handler's endless loop, a hung
    // rating screen; a negative SusPerPoint made every suspicion rate <= 0 (bughunt-ai.md 8)
    CFG[MAX] = CFG[MAX].max(0); CFG[SUS] = CFG[SUS].max(0);
    NT_ON.store(1, SeqCst);
}
