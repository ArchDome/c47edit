//! c47menu: the slow-mo meter (owner, playtest 022; [SlowMo] Meter=1, default off; needs [Menu] Rating=1).
//!
//! Bullet time itself is the engine's "SlowMotion" action (Scroll Lock; keys.rs passes F on as it, pad_game.rs pad Y):
//! its handler toggles the time scale ZSysInterface +0x398d between 1.0 and 0.1. With the meter on, bullet time costs
//! the bar: while the scale is 0.1 the bar drains in real time (a full bar = [SlowMo] Seconds of real time), and at
//! empty the scale goes back to 1.0 (pressing the key with an empty bar gives at most one slow frame). Other scales
//! (weapon wheel 0.25, second wind, fast forward, the frozen load screen) are not bullet time and cost nothing.
//!
//! The bar refills from what 47 does (percent of the bar, [SlowMo] table, read at each level load):
//!   Kill=30       a kill by 47's gun that was not a headshot (badass.rs: the victim 47 last shot died)
//!   Headshot=70   a kill by a headshot (RR_StHsKill), instead of Kill
//!   Takedown=60   any other kill (wire, knife, syringe kill, unarmed, pushed) and a non-target put to sleep
//!   Objective=120 an objective flipped to done (rating.rs objective list; over 100 = a full bar)
//!   Start=100     the bar at the start of a mission
//! (owner 12-23: refills doubled from 15 / 35 / 30 / 60; the bar is called "Focus" in everything the player reads.)
//! Passive refill (owner 12-23), by the mission's difficulty (respawn.rs rp_difficulty_now: 0 Easy, 1 Normal,
//! 2 Professional; the engine keeps it in the profile, +0x14 of the current savegame entry): an empty bar fills on its
//! own in RegenEasy=45 / RegenNormal=150 / RegenPro=0 seconds (0 = no passive refill). Counted in GAME time
//! (sus_now: the engine's clock, so the fps doesn't matter and fast forward speeds it up) and only in played frames;
//! it pauses while Focus is in use (the bar drains then). Combat doesn't pause it (kept simple).
//! The look: each frame sm_frame tells c47gfx whether bullet time runs (c47gfx_post_focus: a cool tint + trail blur).

//! Counted as running totals against the numbers when this mission copy began (a load: the saved stats are not new
//! deeds), so a kill the rating polls later than its headshot still pays once. The bar is the scene int RR_SlowFill
//! (fill x10 + 1; 0 = a new mission), so saves.rs saves and restores it. Drawn bottom left, right of the Silent
//! Assassin circle, in the HUD's green boxed look.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static SM_ON: AtomicUsize = AtomicUsize::new(0);         // [SlowMo] Meter
pub(crate) static SM_INF: AtomicUsize = AtomicUsize::new(0);        // cheat "bullet time" (cheats.rs): the bar never drains
static mut SECS: f32 = 3.0;
static mut V_KILL: f32 = 30.0;
static mut V_HEAD: f32 = 70.0;
static mut V_TAKE: f32 = 60.0;
static mut V_OBJ: f32 = 120.0;
static mut REGEN_S: [f32; 3] = [45.0, 150.0, 0.0];                 // RegenEasy / RegenNormal / RegenPro: empty -> full, s (0 = none)
static mut LAST_GT: f32 = -1.0;                                     // game time at the last played frame (sus_now)
static mut REGEN_ACC: f32 = 0.0;                                    // tests: percent refilled passively
static GFX_FN: AtomicUsize = AtomicUsize::new(0);                  // c47gfx_post_focus (1 = looked, none)
static mut GFX_SENT: i32 = -1;
static mut V_START: f32 = 100.0;
const BULLET: f32 = 0.1;
const GRACE_MS: u32 = 2000;                                         // after a new 47 / a load: the counts settle first

static mut FILL: f32 = 100.0;
static mut WROTE: i32 = -1;                                         // RR_SlowFill as last written here
static mut BASE: [i32; 5] = [0; 5];                                 // kills, headshot kills, gun kills, sedated, objectives
static mut PAID: [i32; 4] = [0; 4];                                 // head, body, takedown, objective paid since BASE
static mut GRACE_UNTIL: u32 = 0;
static mut LAST_T: u32 = 0;
static mut ACTIVE: bool = false;                                    // bullet time running (last played frame)
static mut FLASH_UNTIL: u32 = 0;                                    // the bar flashes after a refill
/// Tests: [0] frames run, [1] fill x10, [2] bullet-time frames drained, [3] times bullet time was stopped (empty),
/// [4] refills, [5] last refill x10, [6] frames drawn, [7] the time scale x1000 at the last look,
/// [8] passive refill x1000 (percent), [9] the difficulty regen used (0..2), [10] frames the look was asked on.
#[no_mangle]
pub static mut c47menu_slowmo: [i32; 11] = [0; 11];
unsafe fn d(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_slowmo) as *mut i32).add(i) }
unsafe fn now_ms() -> u32 { match TICKS { Some(t) => t(), None => 0 } }
unsafe fn scale_ptr(nv: &Nav) -> Option<*mut f32> {
    let si = u32at(nv.sysi_var);
    if ok(si, 0x3994) { Some((si + 0x398d) as *mut f32) } else { None }
}

/// rating.rs load_weights: the [SlowMo] keys (Meter, Seconds, Kill, Headshot, Takedown, Objective, Start).
pub(crate) unsafe fn sm_settings(get: &mut dyn FnMut(&[u8]) -> Option<i32>) {
    if let Some(v) = get(b"Meter\0") { SM_ON.store((v != 0) as usize, SeqCst); }
    if let Some(v) = get(b"Seconds\0") { SECS = (v as f32).clamp(1.0, 60.0); }
    if let Some(v) = get(b"Kill\0") { V_KILL = v.clamp(0, 200) as f32; }
    if let Some(v) = get(b"Headshot\0") { V_HEAD = v.clamp(0, 200) as f32; }
    if let Some(v) = get(b"Takedown\0") { V_TAKE = v.clamp(0, 200) as f32; }
    if let Some(v) = get(b"Objective\0") { V_OBJ = v.clamp(0, 200) as f32; }
    if let Some(v) = get(b"RegenEasy\0") { REGEN_S[0] = v.clamp(0, 3600) as f32; }
    if let Some(v) = get(b"RegenNormal\0") { REGEN_S[1] = v.clamp(0, 3600) as f32; }
    if let Some(v) = get(b"RegenPro\0") { REGEN_S[2] = v.clamp(0, 3600) as f32; }
    if let Some(v) = get(b"Start\0") { V_START = v.clamp(0, 100) as f32; }
}

/// rating.rs: a new 47 (new mission / a load).
pub(crate) unsafe fn sm_reset() { GRACE_UNTIL = now_ms().wrapping_add(GRACE_MS) | 1; WROTE = -1; ACTIVE = false; LAST_GT = -1.0; gfx_focus(false); }

/// Tell c47gfx (if loaded) whether bullet time runs: its Focus look fades in / out (post.rs c47gfx_post_focus).
unsafe fn gfx_focus(on: bool) {
    if GFX_SENT == on as i32 { return; }
    let mut f = GFX_FN.load(SeqCst);
    if f == 0 {
        let m = module(b"c47gfx.asi");
        if m.is_null() { return; }
        let e = export(m, b"c47gfx_post_focus");
        f = if e == 0 { 1 } else { e };
        GFX_FN.store(f, SeqCst);
    }
    GFX_SENT = on as i32;
    if f > 1 { (core::mem::transmute::<usize, unsafe extern "system" fn(usize) -> usize>(f))(on as usize); }
}

/// rating.rs rt_draw, every frame of a rated mission, after badass.rs ba_frame (`s` = this frame's stats).
pub(crate) unsafe fn sm_frame(nv: &Nav, s: &Stats) {
    let t = now_ms();
    let dt = t.wrapping_sub(LAST_T).min(100) as f32;
    LAST_T = t;
    if !ba_playing() { ACTIVE = false; LAST_GT = -1.0; gfx_focus(false); return; }
    if SM_ON.load(SeqCst) == 0 {                                    // no meter: the look still follows bullet time
        ACTIVE = false; LAST_GT = -1.0;
        let bt = match scale_ptr(nv) { Some(p) => (p.read_unaligned() - BULLET).abs() < 0.002, None => false };
        if bt { *d(10) += 1; }
        gfx_focus(bt);
        return;
    }
    *d(0) += 1;
    let gt = sus_now(nv);
    let gdt = if LAST_GT >= 0.0 && gt > LAST_GT && gt - LAST_GT < 0.5 { gt - LAST_GT } else { 0.0 };
    LAST_GT = gt;
    // the bar: the scene int is the truth (a load puts the saved one back)
    let v = scene_int(nv, b"RR_SlowFill\0");
    if v != WROTE { FILL = if v > 0 { ((v - 1) as f32 / 10.0).clamp(0.0, 100.0) } else { V_START }; }
    // refills: running totals since this copy began
    // (headshot kills raw: Stats caps them at the kills, which the rating polls up to 0.5 s later)
    let cur = [s.kills(), scene_int(nv, b"RR_StHsKill\0"), ba_gun_kills(), s.sedated, rt_objectives_done()];
    if GRACE_UNTIL != 0 && (t.wrapping_sub(GRACE_UNTIL) as i32) < 0 {
        BASE = cur; PAID = [0; 4];
    } else {
        GRACE_UNTIL = 0;
        let k = (cur[0] - BASE[0]).max(0);
        let h = (cur[1] - BASE[1]).max(0);
        let gk = (cur[2] - BASE[2]).max(0).max(h);
        let sed = (cur[3] - BASE[3]).max(0);
        let obj = (cur[4] - BASE[4]).max(0);
        let want = [h, gk - h, (k - gk).max(0) + sed, obj];
        let vals = [V_HEAD, V_KILL, V_TAKE, V_OBJ];
        let mut add = 0.0;
        for i in 0..4 { if want[i] > PAID[i] { add += (want[i] - PAID[i]) as f32 * vals[i]; PAID[i] = want[i]; } }
        if add > 0.0 { FILL = (FILL + add).min(100.0); *d(4) += 1; *d(5) = (add * 10.0) as i32; FLASH_UNTIL = t.wrapping_add(600) | 1; }
    }
    // bullet time drains the bar; an empty bar ends it
    ACTIVE = false;
    if SM_INF.load(SeqCst) != 0 { FILL = 100.0; }                  // the endless slow-mo cheat: always full
    if let Some(p) = scale_ptr(nv) {
        let sc = p.read_unaligned();
        *d(7) = (sc * 1000.0) as i32;
        if (sc - BULLET).abs() < 0.002 {
            if SM_INF.load(SeqCst) != 0 { FILL = 100.0; *d(2) += 1; ACTIVE = true; }   // the endless slow-mo cheat
            else if FILL > 0.0 { FILL = (FILL - dt / (SECS * 1000.0) * 100.0).max(0.0); *d(2) += 1; ACTIVE = true; }
            if FILL <= 0.0 { p.write_unaligned(1.0); *d(3) += 1; ACTIVE = false; }
        }
    }
    // passive refill (game time, by difficulty), not while Focus is in use
    let diff = rp_difficulty_now().min(2);
    *d(9) = diff as i32;
    let rs = REGEN_S[diff];
    if !ACTIVE && rs > 0.0 && gdt > 0.0 && FILL < 100.0 && SM_INF.load(SeqCst) == 0 {
        let add = (gdt / rs * 100.0).min(100.0 - FILL);
        FILL += add; REGEN_ACC += add; *d(8) = (REGEN_ACC * 1000.0) as i32;
    }
    if ACTIVE { *d(10) += 1; }
    gfx_focus(ACTIVE);
    *d(1) = (FILL * 10.0) as i32;
    let nvv = (FILL * 10.0) as i32 + 1;
    if nvv != v { set_scene_int(nv, b"RR_SlowFill\0", nvv); }
    WROTE = nvv;
}

// ---- drawing (OpenGL, y down) ----
type FnGlBegin = unsafe extern "system" fn(u32);
type FnGlV2 = unsafe extern "system" fn(f32, f32);
type FnGlBlend = unsafe extern "system" fn(u32, u32);
type FnGlWidth = unsafe extern "system" fn(f32);
static mut GF: [usize; 6] = [0; 6];                                 // glBegin glEnd glVertex2f glEnable glBlendFunc glLineWidth
pub(crate) const HUD_FILL: (f32, f32, f32, f32) = (0.06, 0.16, 0.10, 0.72);   // the stock HUD boxes: dark green, see-through
pub(crate) const HUD_EDGE: (f32, f32, f32) = (0.32, 0.64, 0.44);              // their bright green frame
pub(crate) const HUD_TEXT: (f32, f32, f32) = (0.72, 0.95, 0.76);              // their pale green labels

/// Boxes in the HUD's look, in window pixels (y down). `rects`: (x0, y0, x1, y1, fill rgba, frame).
pub(crate) unsafe fn hud_rects(g: &Gl, hdc: usize, rects: &[(f32, f32, f32, f32, (f32, f32, f32, f32), bool)]) {
    if GF[0] == 0 {
        let gl = module(b"opengl32.dll");
        let names: [&[u8]; 6] = [b"glBegin", b"glEnd", b"glVertex2f", b"glEnable", b"glBlendFunc", b"glLineWidth"];
        for i in 0..6 { GF[i] = export(gl, names[i]); }
        if GF.iter().any(|&f| f == 0) { GF[0] = 0; return; }
    }
    let begin: FnGlBegin = core::mem::transmute(GF[0]);
    let end: FnGl0 = core::mem::transmute(GF[1]);
    let v: FnGlV2 = core::mem::transmute(GF[2]);
    let enable: FnGl1 = core::mem::transmute(GF[3]);
    let blend: FnGlBlend = core::mem::transmute(GF[4]);
    let width: FnGlWidth = core::mem::transmute(GF[5]);
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    (g.push_attrib)(0x000f_ffff);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, ch as f64, 0.0, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, r[2], r[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2); blend(0x0302, 0x0303);
    width((ch / 600.0).max(1.0));
    for &(x0, y0, x1, y1, f, frame) in rects {
        if f.3 > 0.0 { (g.color)(f.0, f.1, f.2, f.3); begin(7); v(x0, y0); v(x1, y0); v(x1, y1); v(x0, y1); end(); }
        if frame { (g.color)(HUD_EDGE.0, HUD_EDGE.1, HUD_EDGE.2, 1.0); begin(2); v(x0, y0); v(x1, y0); v(x1, y1); v(x0, y1); end(); }
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_attrib)();
}
pub(crate) unsafe fn win_size(g: &Gl, hdc: usize) -> Option<(f32, f32)> {
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return None; }
    Some((r[2] as f32, r[3] as f32))
}

/// rating.rs rt_draw, in the game (not a menu, the laptop or F4 HUD off): the bar bottom left, right of the circle.
pub(crate) unsafe fn sm_draw(g: &Gl, hdc: usize) {
    if SM_ON.load(SeqCst) == 0 { return; }
    let Some((_cw, ch)) = win_size(g, hdc) else { return };
    let t = now_ms();
    // playtest 030: the bar was horizontal and the suspicion bar ran over it - both are now vertical, side by side
    // right of the SA circle (hud_bar_slot: suspicion first, this one second), filling bottom up
    let (x0, y0, x1, y1) = hud_bar_slot(ch, 1, 1.0);
    let pad = (ch / 300.0).max(2.0);
    let fy = y1 - pad - (y1 - y0 - 2.0 * pad) * (FILL / 100.0);
    let flash = FLASH_UNTIL != 0 && (t.wrapping_sub(FLASH_UNTIL) as i32) < 0;
    let bar = if ACTIVE { (1.0, 0.78, 0.30, 0.95) } else if flash { (0.75, 1.0, 0.75, 0.95) }
              else if FILL >= 100.0 { (0.40, 0.86, 0.52, 0.92) } else { (0.30, 0.66, 0.42, 0.90) };
    let mut rects = [(x0, y0, x1, y1, HUD_FILL, true), (x0 + pad, fy, x1 - pad, y1 - pad, bar, false)];
    if FILL <= 0.0 { rects[1].4.3 = 0.0; }
    hud_rects(g, hdc, &rects);
    let ty = y0 - ch * 0.008;
    ov_draw_pos(g, hdc, b"FOCUS\0", Some(x0), Some(ty), HUD_TEXT, 0.55);
    // the label's box, as ov_draw_pos sizes it (font height max(14, ch / 24) x scale; ~0.56 of that per character)
    let fh = (ch / 24.0).max(14.0) * 0.55;
    hud_bar_note(2, [x0, y0, x1, y1]);
    hud_bar_note(3, [x0, ty - fh, x0 + 5.0 * fh * 0.56, ty]);
    *d(6) += 1;
}

/// Test export: op 0 = read c47menu_slowmo[`v`], 1 = set the bar to `v` percent, 2 = the time scale x1000,
/// 3 = set the time scale to `v` / 1000 (as the SlowMotion key does), 4 = the switch on (`v` = 1) / off,
/// 5 = zero the passive-refill counter.
#[no_mangle]
pub extern "system" fn c47menu_slowmo_test(op: usize, v: usize) -> isize {
    unsafe {
        let nv = match &NAV { Some(n) => n, None => return -1 };
        match op {
            0 => if v < 11 { *d(v) as isize } else { -1 },
            1 => { FILL = (v as f32).min(100.0); let x = (FILL * 10.0) as i32 + 1; set_scene_int(nv, b"RR_SlowFill\0", x); WROTE = x; 1 }
            2 => match scale_ptr(nv) { Some(p) => (p.read_unaligned() * 1000.0) as isize, None => -1 },
            3 => match scale_ptr(nv) { Some(p) => { p.write_unaligned(v as f32 / 1000.0); 1 } None => -1 },
            4 => { SM_ON.store((v != 0) as usize, SeqCst); 1 }
            5 => { REGEN_ACC = 0.0; *d(8) = 0; 1 }
            _ => -1,
        }
    }
}
