//! c47menu: TROPHY "Midair Grab" (feature `midair_trophy`, ini [Trophies] MidairGrab=1, default off): kill a guard and take
//! his weapon before it lands.
//!
//! No engine hook: the NPC's weapon release and 47's pickup are seen from the outside, from the item wrapper's parent.
//! An 'Item' wrapper (class 0xfec78fc) held by a character is parented (+0x44) to that character's track-link object; when
//! the character dies the engine re-parents it to a level group and the rigid body drops it (tasks/notes/re-weapons.md,
//! saves.rs witems). 47's pickup (MSG_PICKUPITEM) re-parents it to ROOT / his group. So:
//!   - once a second the object table is scanned for wrappers held by a character (cheap: a handful);
//!   - every ~30 ms those wrappers' parents are read: character -> level group = "released" (time and spot noted);
//!   - released and then taken by 47 (parent ROOT / Hero / him) within MidairMs (default 900 ms, the fall of a gun from
//!     a standing guard) = the trophy. Also: 47's pickup request (key 0x2000 queued for him, first_person.rs c47menu_pq)
//!     while a weapon was released less than MidairMs ago counts (the real pickup may re-parent only after its animation).
//! Kept per profile in trophies.ini [Trophies] MidairGrab = how many times; the rating screen shows "Midair Grab" when it
//! happened in this mission. Not verified in the game: the real pickup's timing (tasks/notes/second-wind.md).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const N: usize = 24;
const VT_ITEM_W: usize = 0x0fec_78fc;

pub(crate) static AIR_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static AIR_THIS: AtomicUsize = AtomicUsize::new(0);      // awarded in this mission
static mut AIR_MS: u32 = 900;
static AIR_CUI: AtomicUsize = AtomicUsize::new(0);
static AIR_DBG: AtomicUsize = AtomicUsize::new(0);                  // awarded | released << 8 | tracked << 16 | scans << 24
static AIR_TOTAL: AtomicUsize = AtomicUsize::new(0);                // test: profile count after the last award
static AIR_MOVED: AtomicUsize = AtomicUsize::new(0);                // test: biggest displacement seen after a release (cm)
static AIR_SEEN: AtomicUsize = AtomicUsize::new(0);
static AIR_SCANS: AtomicUsize = AtomicUsize::new(0);
#[derive(Clone, Copy)]
struct Tr { w: usize, par: usize, chr: bool, rel: u32, at: [f32; 3] }
static mut TR: [Tr; N] = [Tr { w: 0, par: 0, chr: false, rel: 0, at: [0.0; 3] }; N];
static mut CH: [usize; 96] = [0; 96];                              // the characters' groups (a track-link object's parent)
static mut NCH: usize = 0;
static mut SCAN_AT: u32 = 0;
static mut GAME_AT: u32 = 0;                                       // the game clock at the last frame
static mut AIR_CLOCK: u32 = 1;                                     // game time added up here, see air_draw
static mut POLL_AT: u32 = 0;
static mut PQ_SEEN: u32 = 0;

unsafe fn now_ms() -> u32 { match TICKS { Some(t) => t(), None => 0 } }
unsafe fn named(o: usize, want: &[u8]) -> bool {
    let nm = u32at(o + 0x34);
    ok(nm, want.len()) && core::slice::from_raw_parts(nm as *const u8, want.len()) == want
}
unsafe fn pos3(a: usize) -> [f32; 3] { [f32at(a), f32at(a + 4), f32at(a + 8)] }
unsafe fn world_pos(w: usize, par: usize) -> [f32; 3] {
    let (a, b) = (pos3(w + 8), if ok(par, 0x48) { pos3(par + 8) } else { [0.0; 3] });
    [a[0] + b[0], a[1] + b[1], a[2] + b[2]]
}
fn far(a: &[f32; 3], b: &[f32; 3]) -> f32 { let (x, y, z) = (a[0] - b[0], a[1] - b[1], a[2] - b[2]); let v = x * x + y * y + z * z; let mut s = v; if v > 0.0 { for _ in 0..16 { s = 0.5 * (s + v / s); } } else { s = 0.0 } s }

/// Is `par` something 47 holds things under (his group, ROOT = his inventory)?
unsafe fn is_mine(nv: &Nav, par: usize) -> bool {
    if !ok(par, 0x48) { return false; }
    let h = hero(nv);
    par == h || (h != 0 && ok(h, 0x48) && par == u32at(h + 0x44)) || named(par, b"ROOT\0") || named(par, b"Hero\0")
}
unsafe fn is_char(_nv: &Nav, par: usize) -> bool { par != 0 && (0..NCH).any(|i| CH[i] == par) }

unsafe fn award() {
    if AIR_THIS.swap(1, SeqCst) != 0 { return; }
    AIR_DBG.fetch_add(1, SeqCst);
    let n = pf_ini_get(b"trophies.ini\0", b"Trophies\0", b"MidairGrab\0", 0) + 1;
    let mut v = Buf::new(); v.u(n);
    pf_ini_put(b"trophies.ini\0", b"Trophies\0", b"MidairGrab\0", &v);
    AIR_TOTAL.store(n as usize, SeqCst);
}

/// Game thread, every frame (overlay swap).
pub(crate) unsafe fn air_draw(_g: &Gl, _hdc: usize) {
    if AIR_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let t = now_ms();
    // the fall is measured in GAME time: in bullet time (0.1) or second wind (0.25) the gun falls that much slower, and 900 ms of wall
    // time were over long before it landed - the grab could not be made there (read 2026-12-25, all-on)
    // added up frame by frame: the pause menu sets the game's own clock back to 0, and "now - released" then wrapped round and
    // dropped the falling gun (review 2026-12-25). A step back or a jump counts as no time
    let now = lean_ms().unwrap_or(t); let d = now.wrapping_sub(GAME_AT); GAME_AT = now;
    if d <= 1000 { AIR_CLOCK = AIR_CLOCK.wrapping_add(d); }
    let g = AIR_CLOCK;
    if CUI_PTR.load(SeqCst) != AIR_CUI.load(SeqCst) {                  // another mission / a load: start clean
        AIR_CUI.store(CUI_PTR.load(SeqCst), SeqCst); AIR_THIS.store(0, SeqCst);
        TR = [Tr { w: 0, par: 0, chr: false, rel: 0, at: [0.0; 3] }; N]; PQ_SEEN = (*core::ptr::addr_of!(c47menu_pq))[4]; return;
    }
    if t.wrapping_sub(SCAN_AT) >= 1000 {                                // which weapons are held by a character
        SCAN_AT = t;
        let vt = rl(nv, VT_ITEM_W);
        let (tlo, h) = (rl(nv, VT_TLO), hero(nv));
        let hg = if h != 0 && ok(h, 0x48) { u32at(h + 0x44) } else { 0 };
        NCH = 0;
        for_objects(nv, &mut |t| {
            if u32at(t) != tlo || !ok(t, 0x48) || NCH >= CH.len() { return; }
            let par = u32at(t + 0x44);
            if par != 0 && par != hg && !(0..NCH).any(|i| CH[i] == par) { CH[NCH] = par; NCH += 1; }
        });
        let mut seen = 0usize;
        for_objects(nv, &mut |w| {
            if u32at(w) != vt || !ok(w, 0x74) { return; }
            let par = u32at(w + 0x44);
            if !is_char(nv, par) { return; }
            seen += 1;
            if (0..N).any(|i| TR[i].w == w) { return; }
            if let Some(i) = (0..N).find(|&i| TR[i].w == 0 || (TR[i].rel != 0 && g.wrapping_sub(TR[i].rel) > 8000)) {
                TR[i] = Tr { w, par, chr: true, rel: 0, at: [0.0; 3] };
            }
        });
        AIR_SEEN.store(seen, SeqCst); AIR_SCANS.fetch_add(1, SeqCst);
    }
    if t.wrapping_sub(POLL_AT) < 30 { return; }
    POLL_AT = t;
    let pq = (*core::ptr::addr_of!(c47menu_pq))[4];
    let req = pq != PQ_SEEN; PQ_SEEN = pq;
    for i in 0..N {
        let e = TR[i];
        if e.w == 0 { continue; }
        if !ok(e.w, 0x74) { TR[i].w = 0; continue; }
        let par = u32at(e.w + 0x44);
        if par != e.par {
            if e.chr && !is_mine(nv, par) && !is_char(nv, par) && ok(par, 0x48) {   // dropped by the dead character
                TR[i] = Tr { w: e.w, par, chr: false, rel: g.max(1), at: world_pos(e.w, par) };
                AIR_DBG.fetch_add(1 << 8, SeqCst);
                continue;
            }
            if e.rel != 0 && is_mine(nv, par) {                         // 47 took it
                if g.wrapping_sub(e.rel) <= AIR_MS { award(); }
                TR[i].w = 0; continue;
            }
            TR[i].par = par; TR[i].chr = is_char(nv, par);
            if !TR[i].chr && e.rel == 0 { TR[i].w = 0; }              // someone else's / the level's: not tracked
            continue;
        }
        if e.rel != 0 {
            let d = far(&world_pos(e.w, par), &e.at) as usize;
            if d > AIR_MOVED.load(SeqCst) && d < 100_000 { AIR_MOVED.store(d, SeqCst); }
            if req && g.wrapping_sub(e.rel) <= AIR_MS { award(); }       // 47's pickup request while it was still falling
            if g.wrapping_sub(e.rel) > 8000 { TR[i].w = 0; }
        }
    }
}

/// Test export: awarded | released << 8 | held by characters << 16 | scans << 24.
#[no_mangle]
pub extern "system" fn c47menu_air() -> usize { (AIR_DBG.load(SeqCst) & 0xffff) | (AIR_SEEN.load(SeqCst) & 0xff) << 16 | (AIR_SCANS.load(SeqCst) & 0x7f) << 24 | AIR_ON.load(SeqCst) << 31 }
/// Test export: 0 = the profile's total after the last award, 1 = biggest displacement of a released weapon (cm).
#[no_mangle]
pub extern "system" fn c47menu_air_test(op: usize) -> usize {
    match op { 0 => AIR_TOTAL.load(SeqCst), 1 => AIR_MOVED.load(SeqCst), _ => 0 }
}

pub(crate) unsafe fn air_init() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Trophies\0".as_ptr(), b"MidairGrab\0".as_ptr(), 0, ini) == 0 { return; }
    AIR_MS = (f(b"Trophies\0".as_ptr(), b"MidairMs\0".as_ptr(), 900, ini) as i32).clamp(200, 5000) as u32;
    AIR_ON.store(1, SeqCst);
}
