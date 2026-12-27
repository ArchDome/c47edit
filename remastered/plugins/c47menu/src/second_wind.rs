//! c47menu: SECOND WIND (feature `second_wind`, ini [SecondWind] Enabled=1, default off).
//!
//! 47 would die from a gunshot in combat: instead the time slows down, the screen fades red and he has Seconds (10) to
//! land Headshots (3) on NPCs; success = back to normal speed and revived at ReviveHealth, once per mission; failure = he dies the
//! normal way. More gunshots meanwhile don't kill him; any other death (a fall) does.
//!
//! Hooks (vtable slots, checked against this game version):
//!   - hero class (0x0fec9eb4) slot 0x920 = 0x0fddb7d0: "the hero dies" (the bullet-hit handler 0x0fddf965 sets health 0,
//!     then calls it; restart.rs calls it the same way). The wrapper keeps him alive (health 1, no death) when the call
//!     comes from the bullet handler (its return address), no restart / respawn is running, and the window is not used up.
//!   - slot 0x57c = 0x0fdb4d90 of the hero and track-link (NPC) classes: the hit-zone function of the damage code
//!     (returns the zone 1 left shoulder, 2 right shoulder, 3 left leg, 4 right leg, 5 torso, 6 head: see the hit animation
//!     chooser 0x0fd9c1f0 / the zone multiplier 0x0fd9c3d0). A zone-6 result for an NPC while the window is open = a
//!     headshot (one per NPC per 150 ms, as the function runs for the damage and the reaction).
//! Not verified in the game: that 0x57c runs once per bullet hit and only for hits (tasks/notes/second-wind.md).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const SLOT_DIE: usize = 0x920;
const DIE_FN: usize = 0x0fdd_b7d0;
const BULLET_RET: usize = 0x0fdd_f96b;           // behind the call in 47's bullet handler 0x0fddf6f0
const SLOT_ZONE: usize = 0x57c;
const ZONE_FN: usize = 0x0fdb_4d90;
const ZONE_HEAD: i32 = 6;

pub(crate) static SW_ON: AtomicUsize = AtomicUsize::new(0);
static mut SW_SECS: u32 = 10;
static mut SW_NEED: u32 = 3;
static mut SW_SCALE: f32 = 0.25;
static mut SW_REVIVE: i32 = 25;
static mut SW_RED: f32 = 0.55;                 // strongest red (alpha)
static mut SW_ORIG_DIE: usize = 0;
static mut SW_ORIG_ZONE: usize = 0;
static SW_STATE: AtomicUsize = AtomicUsize::new(0);      // 0 ready, 1 the window is open, 2 used this mission
static SW_HEADS: AtomicUsize = AtomicUsize::new(0);
static SW_UNTIL: AtomicUsize = AtomicUsize::new(0);      // GetTickCount the window closes at
static SW_CUI: AtomicUsize = AtomicUsize::new(0);        // the mission it belongs to
static SW_RET: AtomicUsize = AtomicUsize::new(0);        // who called the die slot last (return address)
static SW_FORCE: AtomicUsize = AtomicUsize::new(0);      // test: treat the next death as a gunshot
static SW_TOTAL: AtomicUsize = AtomicUsize::new(0);      // test: windows opened | revives << 8 | fails << 16
static SW_ZN: [AtomicUsize; 8] = [AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0), AtomicUsize::new(0)];   // test: zone results seen (hero + NPCs)
static SW_ZH: AtomicUsize = AtomicUsize::new(0);         // test: zone calls on the hero
static mut SW_LAST_THIS: usize = 0;
static mut SW_LAST_AT: u32 = 0;
static mut SW_SCALE_SET: f32 = 0.0;
static mut SW_SCALE_OLD: f32 = 1.0;
static mut SWF: [usize; 3] = [0; 3];                     // glBegin glEnd glVertex2f
// The window counts down in wall ms but must stand still while the mission does (Esc pause hub, laptop, a menu): sw_draw
// runs on every swap, those screens included (a3-hunt 12-24: 47 died behind the pause menu after 10 s). A mission frame
// is drawn when items.rs CUI_FRAMES moves; no move for SW_STALL_MS = not playing: the close time is pushed on by the
// wall time that passes, and nothing is drawn over the screen.
static mut SW_SEEN_F: usize = 0;                         // CUI_FRAMES at the last draw
static mut SW_SEEN_T: u32 = 0;                           // wall ms CUI_FRAMES last moved
static mut SW_DRAW_T: u32 = 0;                           // wall ms of the last sw_draw
static mut SW_HELD: bool = false;                        // the hold is on (its first draw gives back the whole stall)
const SW_STALL_MS: u32 = 250;

unsafe fn now_ms() -> u32 { match TICKS { Some(t) => t(), None => 0 } }

unsafe fn scale_ptr(nv: &Nav) -> Option<*mut f32> {
    let si = u32at(nv.sysi_var);
    if ok(si, 0x3994) { Some((si + 0x398d) as *mut f32) } else { None }
}
unsafe fn slow_on(nv: &Nav) {
    if SW_SCALE_SET != 0.0 { return; }
    if let Some(f) = scale_ptr(nv) {
        // bullet time (0.1) and the weapon wheel's slow motion (0.25) are left alone: sw_draw calls this again every frame, so the
        // window's own slow motion comes as soon as they end. Normal speed and fast forward (T held) are taken over at once
        if f.read_unaligned() < 0.99 { return; }
        SW_SCALE_OLD = 1.0; SW_SCALE_SET = SW_SCALE; f.write_unaligned(SW_SCALE);
    }
}
unsafe fn slow_off(nv: &Nav) {
    if SW_SCALE_SET == 0.0 { return; }
    if let Some(f) = scale_ptr(nv) { if (f.read_unaligned() - SW_SCALE_SET).abs() < 0.001 { f.write_unaligned(SW_SCALE_OLD); } }
    SW_SCALE_SET = 0.0;
}

/// The window is open and 47 plays: keep the slow motion. The wheel closing, an empty Focus bar and T let go all write 1.0, and
/// each of them ended (or, opened first, kept off) the slow motion for the rest of the window (read 2026-12-25, all-on).
unsafe fn slow_keep(nv: &Nav) {
    if let Some(f) = scale_ptr(nv) { if f.read_unaligned() >= 0.99 { SW_SCALE_SET = 0.0; slow_on(nv); } }
}
/// saves.rs: the window is open (47 at 1 health, his death only put off): no save now.
pub(crate) fn sw_open() -> bool { SW_STATE.load(SeqCst) == 1 }

unsafe fn is_hero(nv: &Nav, this: usize) -> bool { this != 0 && this == hero(nv) }

// The slot points here: notes who calls (the return address), then sw_die as if called directly.
core::arch::global_asm!(".globl _c47_sw_die_entry", "_c47_sw_die_entry:", "mov eax, dword ptr [esp]", "mov dword ptr [{ret}], eax", "jmp {die}",
    ret = sym SW_RET, die = sym sw_die);
extern "C" { fn c47_sw_die_entry(); }

/// Slot 0x920: the hero dies. The original answers in al: 1 = he died, 0 = he did not (its own way out when dying is
/// switched off, 0x0ff05bf0). A death caught here = 0. No call site in the game reads it (hook-returns, 2026-12-25).
unsafe extern "thiscall" fn sw_die(this: usize, a: i32) -> usize {
    let orig: unsafe extern "thiscall" fn(usize, i32) -> usize = core::mem::transmute(SW_ORIG_DIE);
    if let Some(nv) = &NAV {
        let st = SW_STATE.load(SeqCst);
        // a bullet: the call came from 47's bullet handler. (Was: any shot in the last 0.5 s, which took a fall or an explosion
        // in a firefight for a gunshot too.) Falls / explosions come from 0x0fddfb20, scripted deaths from elsewhere
        let gun = SW_FORCE.swap(0, SeqCst) != 0 || SW_RET.load(SeqCst) == rl(nv, BULLET_RET);
        if SW_ON.load(SeqCst) != 0 && st == 0 && gun && RS_STATE.load(SeqCst) == 0 && is_hero(nv, this) && ok(this, 0x3030) {
            ((this + 0x3024) as *mut i32).write_unaligned(1);     // alive, on the edge
            SW_STATE.store(1, SeqCst); SW_HEADS.store(0, SeqCst); SW_CUI.store(CUI_PTR.load(SeqCst), SeqCst);
            SW_UNTIL.store((now_ms().wrapping_add(SW_SECS * 1000) | 1) as usize, SeqCst);
            SW_TOTAL.fetch_add(1, SeqCst);
            slow_on(nv);
            return 0;
        }
        // still in the window: more bullets don't end it. A guard's next one came 0.1 s after the one that opened it (measured 2026-12-25,
        // C1_2, tests/test_second_wind_real.py --survive), so nobody ever had his Seconds. The clock ends it, or another kind of death
        if st == 1 && gun && RS_STATE.load(SeqCst) == 0 && is_hero(nv, this) && ok(this, 0x3030) {
            ((this + 0x3024) as *mut i32).write_unaligned(1);
            return 0;
        }
        if st == 1 && is_hero(nv, this) { slow_off(nv); SW_STATE.store(2, SeqCst); SW_TOTAL.fetch_add(1 << 16, SeqCst); }   // not a gunshot (a fall ...): it is over
    }
    orig(this, a)
}

/// Slot 0x57c: the hit zone of a hit. Read 2026-12-25: its one caller is slot 0x6c0 (0x0fd9c130), and that is only called by the two
/// hit handlers (hero 0x0fddf6f0, everybody else 0x0fdfe170), never per frame. The second one asks twice for one bullet: first for the
/// blood, BEFORE it looks whether he is dead (+0x76e), then for the damage. So the 150 ms below make one hit of the two calls, and a
/// dead man has to be left out here: three shots into one dead head brought 47 back.
unsafe extern "thiscall" fn sw_zone(this: usize, p: usize) -> i32 {
    let orig: unsafe extern "thiscall" fn(usize, usize) -> i32 = core::mem::transmute(SW_ORIG_ZONE);
    let z = orig(this, p);
    if (0..8).contains(&z) { SW_ZN[z as usize].fetch_add(1, SeqCst); }
    if let Some(nv) = &NAV { if is_hero(nv, this) { SW_ZH.fetch_add(1, SeqCst); } }
    if z == ZONE_HEAD && SW_STATE.load(SeqCst) == 1 {
        if let Some(nv) = &NAV {
            let t = now_ms();
            let dead = ok(this, 0x770) && *((this + 0x76e) as *const u8) == 1;
            if !dead && !is_hero(nv, this) && !(this == SW_LAST_THIS && t.wrapping_sub(SW_LAST_AT) < 150) {
                SW_LAST_THIS = this; SW_LAST_AT = t;
                SW_HEADS.fetch_add(1, SeqCst);
            }
        }
    }
    z
}

/// Test export: state | heads << 8 | windows << 16 | revives << 24 (low 7 bits each) | hooks in << 31.
#[no_mangle]
pub extern "system" fn c47menu_sw() -> usize {
    let t = SW_TOTAL.load(SeqCst);
    SW_STATE.load(SeqCst) | (SW_HEADS.load(SeqCst) & 0xff) << 8 | (t & 0x7f) << 16 | ((t >> 8) & 0x7f) << 24 | SW_ON.load(SeqCst) << 31
}
/// Test hook: 1 = the next death counts as a gunshot, 2 = one headshot, 3 = fails so far (windows lost).
#[no_mangle]
pub extern "system" fn c47menu_sw_test(op: usize) -> usize {
    match op {
        1 => { SW_FORCE.store(1, SeqCst); 1 }
        2 => { if SW_STATE.load(SeqCst) == 1 { SW_HEADS.fetch_add(1, SeqCst); } SW_HEADS.load(SeqCst) }
        3 => (SW_TOTAL.load(SeqCst) >> 16) & 0xff,
        4 => SW_ZH.load(SeqCst),
        10..=17 => SW_ZN[op - 10].load(SeqCst),
        _ => 0,
    }
}

/// Game thread, every frame (overlay swap): the window's clock, the red fade and the hint.
pub(crate) unsafe fn sw_draw(g: &Gl, hdc: usize) {
    if SW_ON.load(SeqCst) == 0 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    let t = now_ms();
    let st = SW_STATE.load(SeqCst);
    if st == 0 { SW_DRAW_T = 0; SW_HELD = false; return; }
    if CUI_PTR.load(SeqCst) != SW_CUI.load(SeqCst) {                  // another mission / a load: start clean
        slow_off(nv); SW_STATE.store(0, SeqCst); return;
    }
    if st == 2 { SW_DRAW_T = 0; SW_HELD = false; return; }
    let f = crate::items::CUI_FRAMES.load(SeqCst);
    if SW_DRAW_T == 0 || f != SW_SEEN_F { SW_SEEN_F = f; SW_SEEN_T = t; }
    let gap = if SW_DRAW_T == 0 { 0 } else { t.wrapping_sub(SW_DRAW_T) };
    SW_DRAW_T = t;
    // no CUI ever seen (items.rs cui_hook not in, e.g. an unknown game version, so CUI_FRAMES never moves): no frame clock, the
    // window runs on wall time as before a3-hunt (else it held for good: 47 at 1 HP and 25 % speed) (a3-review 12-24)
    if CUI_PTR.load(SeqCst) != 0 && t.wrapping_sub(SW_SEEN_T) > SW_STALL_MS {   // paused / laptop / menu: hold the window
        // the first held draw gives back all the time since the last mission frame (the SW_STALL_MS that had to pass
        // before the hold is seen included: each pause took up to 0.25 s off the window), later ones their gap (a3-review)
        let back = if SW_HELD { gap } else { t.wrapping_sub(SW_SEEN_T) };
        SW_HELD = true;
        SW_UNTIL.store((SW_UNTIL.load(SeqCst) as u32).wrapping_add(back) as usize, SeqCst);
        return;
    }
    SW_HELD = false;
    let h = hero(nv);
    let left = (SW_UNTIL.load(SeqCst) as u32).wrapping_sub(t) as i32;
    let heads = SW_HEADS.load(SeqCst) as u32;
    if h == 0 || !ok(h, 0x3030) || ((h + 0x3024) as *const i32).read_unaligned() <= 0 { slow_off(nv); SW_STATE.store(2, SeqCst); return; }
    if heads < SW_NEED && ((h + 0x3024) as *const i32).read_unaligned() > 1 {   // health from elsewhere: a load without a new level (checkpoint.rs
        slow_off(nv); SW_STATE.store(0, SeqCst); return;                         // soft load) - else the old window killed the loaded 47 at its end
    }
    slow_keep(nv);
    if heads >= SW_NEED {                                            // success
        slow_off(nv);
        ((h + 0x3024) as *mut i32).write_unaligned(SW_REVIVE);
        SW_STATE.store(2, SeqCst); SW_TOTAL.fetch_add(1 << 8, SeqCst);
        return;
    }
    if left <= 0 {                                                   // failure: the normal death
        slow_off(nv); SW_STATE.store(2, SeqCst); SW_TOTAL.fetch_add(1 << 16, SeqCst);
        ((h + 0x3024) as *mut i32).write_unaligned(0);
        let orig: unsafe extern "thiscall" fn(usize, i32) = core::mem::transmute(SW_ORIG_DIE);
        orig(h, 1);
        return;
    }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    if SWF[0] == 0 {
        let gl = module(b"opengl32.dll");
        let names: [&[u8]; 3] = [b"glBegin", b"glEnd", b"glVertex2f"];
        for i in 0..3 { SWF[i] = export(gl, names[i]); }
        if SWF.iter().any(|&f| f == 0) { SWF[0] = 0; return; }
    }
    let begin: unsafe extern "system" fn(u32) = core::mem::transmute(SWF[0]);
    let end: FnGl0 = core::mem::transmute(SWF[1]);
    let v: unsafe extern "system" fn(f32, f32) = core::mem::transmute(SWF[2]);
    let done = 1.0 - (left as f32 / (SW_SECS as f32 * 1000.0)).clamp(0.0, 1.0);   // 0 -> 1 over the window: the slow fade
    (g.push_attrib)(0x000f_ffff);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, r[2], r[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    let enable: FnGl1 = core::mem::transmute(export(module(b"opengl32.dll"), b"glEnable"));
    let blend: unsafe extern "system" fn(u32, u32) = core::mem::transmute(export(module(b"opengl32.dll"), b"glBlendFunc"));
    enable(0x0be2); blend(0x0302, 0x0303);
    (g.color)(0.75, 0.0, 0.0, SW_RED * (0.25 + 0.75 * done));
    begin(7); v(0.0, 0.0); v(cw, 0.0); v(cw, ch); v(0.0, ch); end();
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
    // the hint: SECOND WIND, three pips (one per headshot needed), seconds left
    let mut b = [0u8; 64]; let mut n = 0usize;
    let put = |b: &mut [u8; 64], n: &mut usize, s: &[u8]| { b[*n..*n + s.len()].copy_from_slice(s); *n += s.len(); };
    put(&mut b, &mut n, b"HEADSHOTS ");
    for i in 0..SW_NEED.min(8) { put(&mut b, &mut n, if i < heads { b"[X]" } else { b"[ ]" }); }
    put(&mut b, &mut n, b"  ");
    let secs = ((left + 999) / 1000).max(0);
    if secs >= 10 { b[n] = b'0' + (secs / 10 % 10) as u8; n += 1; }
    b[n] = b'0' + (secs % 10) as u8; n += 1; put(&mut b, &mut n, b" s");
    ov_draw_pos(g, hdc, b"SECOND WIND\0", None, Some(ch * 0.10), (1.0, 0.85, 0.80), 1.5);
    ov_draw_pos(g, hdc, &b, None, Some(ch * 0.17), (1.0, 1.0, 1.0), 1.2);
}

/// At start: ini [SecondWind], then the vtable slots (checked: they still hold this game version's functions).
pub(crate) unsafe fn sw_init(dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    if gpi == 0 { return; }
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let q = |key: &[u8], d: i32| f(b"SecondWind\0".as_ptr(), key.as_ptr(), d, ini) as i32;
    if q(b"Enabled\0", 0) == 0 { return; }
    SW_SECS = q(b"Seconds\0", 10).clamp(2, 60) as u32;
    SW_NEED = q(b"Headshots\0", 3).clamp(1, 8) as u32;
    SW_SCALE = (q(b"TimeScalePercent\0", 25).clamp(5, 100) as f32) / 100.0;
    SW_REVIVE = q(b"ReviveHealth\0", 40).clamp(1, 100);
    SW_RED = (q(b"RedPercent\0", 55).clamp(0, 100) as f32) / 100.0;
    let die = rb(VT_PLAYER + SLOT_DIE, PREF_BASE, dlc);
    let zp = rb(VT_PLAYER + SLOT_ZONE, PREF_BASE, dlc);
    let zt = rb(VT_TLO + SLOT_ZONE, PREF_BASE, dlc);
    let (od, oz, oz2) = ((die as *const u32).read_unaligned() as usize, (zp as *const u32).read_unaligned() as usize, (zt as *const u32).read_unaligned() as usize);
    if od != rb(DIE_FN, PREF_BASE, dlc) || oz != rb(ZONE_FN, PREF_BASE, dlc) || oz2 != oz { return; }   // unknown version
    SW_ORIG_DIE = od; SW_ORIG_ZONE = oz;
    let (sd, sz) = (c47_sw_die_entry as usize as u32, sw_zone as usize as u32);
    if !write(die as *mut u8, &sd.to_le_bytes(), vprot, fic) { return; }
    if !write(zp as *mut u8, &sz.to_le_bytes(), vprot, fic) { write(die as *mut u8, &(od as u32).to_le_bytes(), vprot, fic); return; }
    if !write(zt as *mut u8, &sz.to_le_bytes(), vprot, fic) { SW_ORIG_ZONE = oz; }
    SW_ON.store(1, SeqCst);
}
