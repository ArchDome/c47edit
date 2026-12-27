//! c47menu: Jump key (owner 2026-12-23: "in the console, enabling ip_debug 1 and then holding j allows 47 to jump! Lets
//! add this to the game. Lets bind jump to left alt"). [Menu] JumpKey (VK, default 164 = Left Alt; 0 = off).
//!
//! The engine's jump (HitmanDlc, preferred base; found 12-23, tasks/notes/jump-key.md):
//! - 47's class registers its actions from a table in .data; one entry is {"Jump", 0, "VK_J", "0"} at 0x0feefd70.
//!   Flag 0 = a debug action: the input manager only reports it while ip_debug (sysinterface +0xa75) is on. That is
//!   the whole "half-implemented" debug jump; the rest is real game code.
//! - The hero's physics update 0x0fde9c60 asks the input manager (sysinterface +0x37b1, vfunc 0x24 = 0x0ffa2380,
//!   thiscall (name, caller), ret 8) whether "Jump" is held, unless hero state [+0x3034] has 0x400:
//!     held and charge [+0x2f66] (f64) < 0.48: charge += (0.5 - charge) * 0.2 (per FRAME: ~15 frames to full);
//!     otherwise: if a foot / body contact ([+0x2ea9] / [+0x2ead] +0x100 bit 8) touches the ground, the vertical
//!     speed = charge * 120 * [+0x2f76] (f64, 1.0); then charge = 0.
//!   So the engine itself refuses a jump in mid-air, and lands it with its own code: state bit 0x2000 (in the air) and
//!   the height where he left the ground (+0x76e); on touching down, a drop of more than 500 cm kills him unless the
//!   floor is a _DisableFallDie_ area (as walking off a ledge), else Jump_Landing (hard) / Jump_Land_Soft plays.
//! - Probe (scratch probe_jump.py, stock C1_4, lockstep): charge = 0.5 written once -> 47 rose 234 cm in 8 frames,
//!   landed 17 frames later, health unchanged; state 0x100 -> 0x8100 (bit 0x8000: going up faster than 10).
//! The mod (owner 042, 12-23: "the jump feature is a lot smoother in the debug menu: the jump height is controlled by
//! holding down J, you see 47 bending his knees, and the longer you hold J, the deeper he bends"): a stub in front of
//! the engine's own query (the 5-byte `push "Jump"` at 0x0fde9d63 -> `call stub`) runs on the game thread inside that
//! update. While the key is held (and the guards below let it) it answers "held" for the engine, so the engine's own
//! charge runs - and with it the knee bend (0x0fdeb6d0: legs = (1 - charge) x their length, half at full charge).
//! On the release the stub stops answering and the engine's not-held branch jumps with the charge reached: the height
//! follows the hold time. The charge is set by GAME time like the engine's per-frame rule at 60 fps (charge = power x
//! (1 - 0.8^frames), ~0.25 s to full), so it feels the same at any frame rate; a press too short for the update to
//! see still gets one frame (a hop). The query is untouched otherwise (debug mode's J still works); ip_debug stays off.
//! Not when: a menu / the laptop / the console is up (the key is the menus'), a cutscene plays, 47 is dead, drags a
//! body (state 0x200000 / 0x400000), is crouched (the mod's crouch), or is in the air (0x2000 / 0x8000, no ground
//! contact); a refused hold charges nothing (and starts charging once the guard clears, e.g. on landing).
//! Alt (and the other modifier keys): a NEW press of another key or button while it is down, or the window losing
//! focus, drops the charge without a jump - Alt+Tab, Alt+F4 and Alt+Enter never jump; the key-up is eaten so the window
//! menu never opens.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const JP_SITE: usize = 0x0fde_9d63;                    // push 0x0fef0170 ("Jump")
const JP_NAME: usize = 0x0fef_0170;
const LN08: f32 = -0.223_143_55;                        // ln 0.8 (the engine's per-frame charge rule)

pub(crate) static JUMP_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static JUMP_ON: AtomicUsize = AtomicUsize::new(0);        // 1 = the stub is in
static JP_HOLD: AtomicUsize = AtomicUsize::new(0);                   // window: the key is down (a hold to charge)
static JP_PRESS: AtomicUsize = AtomicUsize::new(0);                  // window: a press the stub has not seen yet
static JP_CANCEL: AtomicUsize = AtomicUsize::new(0);                 // window: drop the charge, no jump (Alt+Tab ...)
static JP_FAIL: AtomicUsize = AtomicUsize::new(0);                   // stub: this hold's refusal counted
static JP_CHARGING: AtomicUsize = AtomicUsize::new(0);               // stub: "held" answered on the last update
static JP_HELD: AtomicUsize = AtomicUsize::new(0);                   // stub -> its asm: 1 = answer "held"
static mut JP_T0: f64 = 0.0;                                         // game time of the first charging update
static mut JP_FRAMES: u32 = 0;                                       // charging updates of this hold
static mut JP_LEVEL: f64 = 0.0;                                      // this hold's charge, 0..1 of full
const HOLD_MAX: f64 = 0.4799;                                        // the engine jumps by itself at 0.48 while held
static mut JP_POWER: f64 = 0.5;                                      // the charge set (engine full = 0.5)
static mut JP_PLAYER_VT: usize = 0;

/// For tests: [0] stub installed, [1] presses, [2] jumps started (released with a charge on the ground), [3] holds
/// refused by a guard, [4] the last refusal (1 cutscene, 2 dead, 3 dragging, 4 crouched, 5 in the air, 6 menu /
/// laptop), [5] holds started (first "held" answer), [6] holds cancelled (another key / focus loss), [7] stub runs,
/// [8] the last jump's charge x 1000, [9] the charge now x 1000, [10] charging updates of the last hold, [11] the
/// address of JP_T0 (test_jump 9 puts the hold's start into the clock's future: what a restarted clock looks like)
#[no_mangle]
pub static mut c47menu_jump: [u32; 12] = [0; 12];
unsafe fn dbg(i: usize) -> *mut u32 { (core::ptr::addr_of_mut!(c47menu_jump) as *mut u32).add(i) }
unsafe fn refuse(why: u32) { *dbg(3) += 1; *dbg(4) = why; }

/// Worker, after the other key statics: [Menu] JumpKey (VK), JumpPower (percent of the engine's full charge, 100).
pub(crate) unsafe fn jp_init(gpi: FnGetPrivateProfileIntA, mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) {
    let ini = core::ptr::addr_of!(INI) as *const u8;
    let k = gpi(b"Menu\0".as_ptr(), b"JumpKey\0".as_ptr(), 0xa4, ini) as usize & 0xff;
    let p = gpi(b"Menu\0".as_ptr(), b"JumpPower\0".as_ptr(), 100, ini) as i32;
    JP_POWER = 0.5 * (p.clamp(20, 150) as f64) / 100.0;
    JUMP_KEY.store(k, SeqCst);
    *dbg(11) = core::ptr::addr_of!(JP_T0) as u32;
    JP_PLAYER_VT = rb(crate::restart::VT_PLAYER, PREF_BASE, dlc);
    // JumpKey 0 is both "feature off" and "cleared on the keys page". Cleared also writes the Hitman.cfg mapping
    // as 511 (no key): install then too, so the Jump row stays and can be bound again (the stub does nothing
    // while JUMP_KEY is 0).
    let cleared = crate::mouse_turn::cfg_scan(b"\"RRJump\"") == 0x1ff;
    if (k != 0 || cleared) && !mem.is_null() && install(mem, dlc, vprot, fic) { JUMP_ON.store(1, SeqCst); }
}

unsafe fn install(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize) -> bool {
    let site = rb(JP_SITE, PREF_BASE, dlc);
    let name = rb(JP_NAME, PREF_BASE, dlc) as u32;
    let mut orig = [0x68u8, 0, 0, 0, 0];                            // push "Jump"
    orig[1..5].copy_from_slice(&name.to_le_bytes());
    if !same(site as *const u8, &orig) || !same(name as usize as *const u8, b"Jump\0") { return false; }
    // stub: [esp] = return to site+5 (the `call [eax+0x24]`), esi = the character being updated
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x60]);                                                 // pushad
    c.put(&[0x56]);                                                 // push esi
    c.put(&[0xb8]); c.u32(jp_note as usize);                        // mov eax, jp_note
    c.put(&[0xff, 0xd0, 0x83, 0xc4, 0x04]);                         // call eax ; add esp,4
    c.put(&[0xa3]); c.u32(JP_HELD.as_ptr() as usize);               // mov [JP_HELD], eax
    c.put(&[0x61]);                                                 // popad
    c.put(&[0x83, 0x3d]); c.u32(JP_HELD.as_ptr() as usize); c.put(&[0x00]);   // cmp dword [JP_HELD], 0
    c.put(&[0x75, 0x0c]);                                           // jne held
    c.put(&[0xff, 0x34, 0x24]);                                     // push dword [esp]      (the return address again)
    c.put(&[0xc7, 0x44, 0x24, 0x04]); c.u32(name as usize);         // mov dword [esp+4], "Jump" (the original push)
    c.put(&[0xc3]);                                                 // ret -> site+5 with "Jump" pushed
    // held: as if the query (thiscall, ret 8: the pushed ebx and "Jump") had answered 1 -> `test al,al` at site+8
    c.put(&[0x83, 0xc4, 0x08]);                                     // add esp,8   (our return address + the ebx arg)
    c.put(&[0xb8, 1, 0, 0, 0]);                                     // mov eax,1
    c.put(&[0x68]); c.u32(site + 8);                                // push site+8 (after `call [eax+0x24]`)
    c.put(&[0xc3]);                                                 // ret
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let mut call = [0xe8u8, 0, 0, 0, 0];
    call[1..5].copy_from_slice(&((mem as i32) - (site as i32 + 5)).to_le_bytes());
    let done = write(site as *mut u8, &call, vprot, fic);
    if done { *dbg(0) = 1; }
    done
}

/// Game thread, inside the hero update, right before the engine asks for "Jump". 1 = answer "held".
unsafe extern "C" fn jp_note(hero: usize) -> u32 {
    *dbg(7) = (*dbg(7)).wrapping_add(1);
    if hero == 0 || !ok(hero, 0x3040) || u32at(hero) != JP_PLAYER_VT { return 0; }
    // every update, not only on a press: cs_playing() dates a moved frame count when it LOOKS, so asked first long after
    // a cutscene it read "playing" for 300 ms - the first jump after C1_2's car cutscene was refused (test_jump 6)
    let cs = crate::skip_hint::cs_playing();
    let ch = (hero + 0x2f66) as *mut f64;
    *dbg(9) = (ch.read_unaligned().max(0.0) * 1000.0) as u32;
    let gt = game_time();
    let charging = JP_CHARGING.load(SeqCst) != 0;
    // The clock went back since the hold began: a load / restart, the hold belongs to the old scene. Drop it (else the
    // charge below goes negative - expf of a positive number - and a release jumps with the old hold); a key still
    // down starts a fresh one on the next update. (Antigravity review of ba3056b3; test_jump 9)
    if charging && gt < JP_T0 { ch.write_unaligned(0.0); JP_CHARGING.store(0, SeqCst); return 0; }
    if JP_CANCEL.swap(0, SeqCst) != 0 {
        if charging { ch.write_unaligned(0.0); JP_CHARGING.store(0, SeqCst); }
        return 0;
    }
    let pressed = JP_PRESS.swap(0, SeqCst) != 0;                    // (a tap the update never saw: one frame)
    let want = pressed || JP_HOLD.load(SeqCst) != 0;
    if !want {
        if charging {                                               // released: the engine's not-held branch jumps now
            JP_CHARGING.store(0, SeqCst);
            let c = JP_POWER * JP_LEVEL;                            // (JumpPower: the release may go past 0.48)
            ch.write_unaligned(c);
            if c > 0.0 && on_ground(hero) { *dbg(2) += 1; *dbg(8) = (c * 1000.0) as u32; }
        }
        return 0;
    }
    let why = guard(hero, cs);
    if why != 0 {
        if charging { ch.write_unaligned(0.0); JP_CHARGING.store(0, SeqCst); }
        if JP_FAIL.swap(1, SeqCst) == 0 { refuse(why); }
        return 0;
    }
    if !charging { JP_CHARGING.store(1, SeqCst); JP_T0 = gt; JP_FRAMES = 0; *dbg(5) += 1; }
    JP_FRAMES += 1; *dbg(10) = JP_FRAMES;
    // frames at 60 fps since the hold began (+1: the first update is the engine's first frame); per update without a clock
    let n = if gt > 0.0 { ((gt - JP_T0) * 60.0) as f32 + 1.0 } else { JP_FRAMES as f32 };
    JP_LEVEL = 1.0 - crate::camera::expf((LN08 * n).max(-10.0)) as f64;
    // the bend while held: the engine's own charge, kept under 0.48 - at 0.48 its "held and charge < 0.48" test fails
    // into the not-held branch and it jumps by itself (debug J does: full charge after ~15 frames = an automatic jump).
    // It adds (0.5 - c) * 0.2 (= 0.8 c + 0.1) when c < 0.48: leave the value it turns into `target`.
    let target = (0.5 * JP_LEVEL).min(HOLD_MAX);
    ch.write_unaligned((target - 0.1) / 0.8);
    1
}

unsafe fn on_ground(hero: usize) -> bool {
    let (c1, c2) = (u32at(hero + 0x2ea9), u32at(hero + 0x2ead));
    c1 != 0 && c2 != 0 && ok(c1, 0x104) && ok(c2, 0x104) && (u32at(c1 + 0x100) | u32at(c2 + 0x100)) & 8 != 0
}

/// 0 = may charge, else the refusal (c47menu_jump[4]).
unsafe fn guard(hero: usize, cs: bool) -> u32 {
    let st = u32at(hero + 0x3034);
    if cs { return 1; }
    if ((hero + 0x3024) as *const i32).read_unaligned() <= 0 { return 2; }
    if st & 0x60_0000 != 0 { return 3; }
    if CROUCH_ON.load(SeqCst) != 0 { return 4; }
    // in the air: the engine's own test (a foot / body contact touching ground), which it applies anyway; at the top
    // of a jump the state word already reads 0x100 again (test_jump 2)
    if st & 0xa000 != 0 || !on_ground(hero) { return 5; }
    0
}

/// The game clock (sysinterface +0x37c5, f64 s; 0 = none).
unsafe fn game_time() -> f64 {
    let nv = match &NAV { Some(n) => n, None => return 0.0 };
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x37d0) { return 0.0; }
    ((si + 0x37c5) as *const f64).read_unaligned()
}

fn is_modifier(vk: usize) -> bool { matches!(vk, 0x10 | 0x11 | 0x12 | 0xa0..=0xa5 | 0x5b | 0x5c) }

unsafe fn press() {
    JP_FAIL.store(0, SeqCst);
    JP_PRESS.store(1, SeqCst); JP_HOLD.store(1, SeqCst);
    *dbg(1) += 1;
}
unsafe fn cancel() {
    let (h, p) = (JP_HOLD.swap(0, SeqCst), JP_PRESS.swap(0, SeqCst));
    if h != 0 || p != 0 { JP_CANCEL.store(1, SeqCst); *dbg(6) += 1; }
}

/// Window hook (before keys.rs). Some(result) = taken here.
pub(crate) unsafe fn jp_msg(msg: u32, wp: usize, lp: isize) -> Option<isize> {
    let k = JUMP_KEY.load(SeqCst);
    if JUMP_ON.load(SeqCst) == 0 || k == 0 { return None; }
    if msg == 0x0008 || (msg == 0x001C && wp == 0) { cancel(); return None; }   // focus lost: an Alt+Tab is never a jump
    let hit = if k == 0x04 { msg == 0x0207 || msg == 0x0208 } else { key_hit(k, msg, wp, lp) };
    let up = matches!(msg, 0x0101 | 0x0105 | 0x0208);
    if hit && up { JP_HOLD.store(0, SeqCst); }                      // released, wherever the press went: the jump (if charging)
    if CONSOLE.load(SeqCst) != 0 { if hit && !up { cancel(); } return None; }
    let first = msg >= 0x0200 || lp & (1 << 30) == 0;               // (a mouse message's lParam is the cursor point)
    // a NEW press of another key or button (not a held key's repeats: running on and jumping is the point)
    let down = matches!(msg, 0x0100 | 0x0104 | 0x0201 | 0x0204 | 0x0207 | 0x020B) && first;
    if !hit {
        if down && is_modifier(k) { cancel(); }                     // Alt + another key: a shortcut, not a jump
        return None;
    }
    let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => true };
    if menu || laptop_up() {                                        // the key stays the menus' own
        if !up { cancel(); if first { refuse(6); } }
        return None;
    }
    if !up && first { press(); }
    Some(0)                                                         // (an Alt key-up never opens the window menu)
}
