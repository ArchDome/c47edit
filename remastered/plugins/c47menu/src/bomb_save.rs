//! c47menu: C2_2's bomb survives a save (a3-bomb-save; tasks/notes/a3-bomb-save.md). The decisions are in bs_pure.rs.
//!
//! The fault (stock C2_2 with the mod's saves): Boris dead, the bomb ticking, F5, F9 -> the load is a fresh level. The bomb
//! control (BombControl2_2 on the TimerBox, HitmanDlc 0x0fcfd860) comes back unarmed, 240 s, its Disarm action hidden, no
//! countdown; Boris is killed again without his OnDead (checkpoint.rs lay_dead), and OnDead is the only stock script that
//! arms the bomb after his death. The objectives and LevelControl2_2's flags come back (saves.rs ms_restore: "Boris killed"
//! = 1, "Nuke disarmed" = 0), and the mission ends in success only with all three of killed, disarmed and ship secured
//! (HitmanDlc 0x0fcfb880). So the mission could not be finished any more: only aborted.
//!
//! The fix, without touching saves.rs: a mirror writes the bomb into two scene values (RR_BombState int, RR_BombLeft
//! float); the saves keep every scene value that differs from the level's start (saves.rs scene_capture), so no file
//! change. After a load (the values are back before the mission runs: saves.rs sv_place_living) the bomb is armed again
//! through its own messages: SetTimer(seconds left) then ArmBomb2 - armed, the action shown, the "Nuke disarmed"
//! objective, the ArmedNuke warning, the countdown on the counter (the tick). A save without the values loads as before,
//! except that a dead Boris with an unarmed, undisarmed bomb gets it armed on its fresh clock as his OnDead would.
//! With c2-2-suit's quiet way (sleeping_bomb.rs, scene int RR_QwSleep): its part shows the action and the objective after
//! a load; the clock is restored here only, and a sleeping bomb is never started here (bs_pure.rs want).
//!
//! Finding things the engine's way: 47's event "LevelControl2_2" and the TimerBox's event "BombControl2_2" through the
//! geom's vfunc 0x23c(name) (thiscall, ret 4; HitmanDlc 0x0fd63ea0 is the engine's own wrapper: slot +8 = the instance).
//! Messages as the bomb's handlers send them: geom vfunc 0x270(to object, id, data) / 0x26c(to ref, id, data); the data
//! lands at the message's +0x28 (SetTimer's fild [msg+0x28], HitmanDlc 0x0fcfec94; the Action event reads EnableAction's
//! string there too). The handlers push the data before asking the message manager for the id (0xf8 pops three), so
//! their calls read as two-argument ones in the decompile.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};
#[path = "bs_pure.rs"] mod bs_pure;
use bs_pure::*;

const VT_BOMB: usize = 0x0feb_2800;                 // BombControl2_2
const VT_LC: usize = 0x0feb_266c;                   // LevelControl2_2
const VT_ZSTDOBJ: usize = 0x0fec_46c8;              // the TimerBox's class
const WARN_IDX: usize = 0x0ff0_3c18;                // the tick's warning index (bs_pure.rs warn_index)
const B_LEFT: usize = 0x30; const B_ARMED: usize = 0x34; const B_DISARMED: usize = 0x37; const B_BLOWN: usize = 0x38;
const LC_SHOWN: usize = 0x214;                      // LevelControl2_2: "Nuke disarmed" shown, Boris killed, disarmed,
const LC_KILLED: usize = 0x215;                     // ship secured, mission over
const LC_DISARMED: usize = 0x216;
const N_STATE: &[u8] = b"RR_BombState\0";
const N_LEFT: &[u8] = b"RR_BombLeft\0";

static mut ST: St = St::NEW;
static BS_FRAMES: AtomicUsize = AtomicUsize::new(0);
static BS_HERO: AtomicUsize = AtomicUsize::new(0);  // the 47 the search below was made for
static BS_GEN: AtomicUsize = AtomicUsize::new(0);   // ... and the copy of the level (airport.rs am_level_seq): a load / restart
                                                    // whose 47 got the old address is a new copy all the same (review 12-25)
static BS_NEW_COPY: AtomicUsize = AtomicUsize::new(0);  // 1 = the warning index still to reset for this copy
static BS_COPIES: AtomicUsize = AtomicUsize::new(0);    // tests: new copies seen | warning index resets << 16
static BS_GEOM: AtomicUsize = AtomicUsize::new(0);  // the TimerBox (0 = none in this level copy)
static BS_CTL: AtomicUsize = AtomicUsize::new(0);   // its BombControl2_2
static BS_MUTE: AtomicUsize = AtomicUsize::new(0);  // tests: 1 = the mirror writes nothing (makes a save "from before")
static BS_OFF: AtomicUsize = AtomicUsize::new(0);   // tests: 1 = the fix does nothing (the game as before it; the snapshot still runs)
static BS_REQ: AtomicUsize = AtomicUsize::new(0);   // tests: messages asked for (bits, see c47menu_bomb_save)
static BS_SNAP: AtomicUsize = AtomicUsize::new(0);  // tests: the bomb and the level last seen
static BS_STORED: AtomicUsize = AtomicUsize::new(0);
static BS_RESTORED: AtomicUsize = AtomicUsize::new(0);  // armed again from a saved clock
static BS_OLD: AtomicUsize = AtomicUsize::new(0);       // armed by the rule for saves without the values
static BS_WRITES: AtomicUsize = AtomicUsize::new(0);

/// Tests. k: 0 = the bomb and the level: found | armed << 1 | disarmed << 2 | blown << 3 | seconds left (12 bits) << 4 |
/// LevelControl2_2 found << 16 | its +0x214 .. +0x218 (shown, killed, disarmed, ship secured, over) << 17 .. 21;
/// 1 = restores | old-save arms << 8 | mirror writes << 16; 2 = RR_BombState (0xff = none) | RR_BombLeft (s) << 8
/// as last read; 10 / 11 = mirror off / on; 20 = send what Boris' OnDead sends (ArmBomb2 to the bomb, BorisKilled to
/// 47), 21 = DisarmBomb (what the Disarm action sends), 22 = ShipSecured to 47 - each on the game thread, once;
/// 23 = SetTimer(3) + ArmBomb2 (the bomb goes off in 3 s); 3 = new level copies seen | warning index resets << 16;
/// 4 = the tick's warning index now (HitmanDlc DAT_0ff03c18); 5 = airport.rs am_level_seq (level scenes pushed).
#[no_mangle]
pub extern "system" fn c47menu_bomb_save(k: usize) -> usize {
    match k {
        0 => BS_SNAP.load(SeqCst),
        1 => BS_RESTORED.load(SeqCst) & 0xff | (BS_OLD.load(SeqCst) & 0xff) << 8 | (BS_WRITES.load(SeqCst) & 0xffff) << 16,
        2 => BS_STORED.load(SeqCst),
        3 => BS_COPIES.load(SeqCst),
        5 => crate::airport::am_level_seq(),
        4 => unsafe { match &NAV { Some(nv) => *(rl(nv, WARN_IDX) as *const u32) as usize, None => 0xffff } },
        10 | 11 => { BS_MUTE.store(11 - k, SeqCst); 1 }
        12 | 13 => { BS_OFF.store(13 - k, SeqCst); 1 }
        20 | 21 | 22 | 23 => { BS_REQ.fetch_or(1 << (k - 20), SeqCst); 1 }
        _ => 0,
    }
}

unsafe fn byte(p: usize) -> bool { *(p as *const u8) != 0 }
/// geom vfunc 0x23c(name) -> event slot; slot +8 = the event's instance (HitmanDlc 0x0fd63ea0).
unsafe fn event(geom: usize, name: &[u8]) -> usize {
    if !ok(geom, 0x74) || !ok(u32at(geom), 0x240) { return 0; }
    let f: unsafe extern "thiscall" fn(usize, *const u8) -> usize = core::mem::transmute(u32at(u32at(geom) + 0x23c));
    let slot = f(geom, name.as_ptr());
    if ok(slot, 0xc) { u32at(slot + 8) } else { 0 }
}
/// The TimerBox of this level copy and its bomb control (one scan of the object table per 47, C2_2 only).
unsafe fn find_bomb(nv: &Nav) -> (usize, usize) {
    let vt = rl(nv, VT_ZSTDOBJ);
    let mut geom = 0usize;
    for_objects(nv, &mut |o| {
        if geom == 0 && u32at(o) == vt && ok(o, 0x74) && cstr_eq(obj_name(o), b"TimerBox\0".as_ptr() as usize) { geom = o; }
    });
    let ctl = event(geom, b"BombControl2_2\0");
    if ok(ctl, 0x39) && u32at(ctl) == rl(nv, VT_BOMB) && u32at(ctl + 8) == geom { (geom, ctl) } else { (0, 0) }
}
/// The geom's message to an object (vfunc 0x270) or to a ref (vfunc 0x26c), as the bomb's own handlers send them.
unsafe fn send_obj(nv: &Nav, from: usize, to: usize, msg: &[u8], data: usize) {
    let id = msg_id(nv, msg);
    if id == 0 || to == 0 { return; }
    let f: unsafe extern "thiscall" fn(usize, usize, usize, usize) -> usize = core::mem::transmute(u32at(u32at(from) + 0x270));
    f(from, to, id, data);
}
unsafe fn send_ref(nv: &Nav, from: usize, to: usize, msg: &[u8], data: usize) {
    let id = msg_id(nv, msg);
    if id == 0 || to == 0 { return; }
    let f: unsafe extern "thiscall" fn(usize, usize, usize, usize) -> usize = core::mem::transmute(u32at(u32at(from) + 0x26c));
    f(from, to, id, data);
}
unsafe fn set_scene_float(nv: &Nav, name: &[u8], v: f32) {
    let st = scene_store(nv);
    if st == 0 { return; }
    let f: unsafe extern "thiscall" fn(usize, *const u8, f32, u32) = core::mem::transmute(u32at(u32at(st) + 0x64));
    f(st, name.as_ptr(), v, 3);
}

/// Game thread, every frame; works every 10th, in a running mission only.
pub(crate) unsafe fn bs_frame() {
    if BS_FRAMES.fetch_add(1, SeqCst) % 10 != 0 { return; }
    let Some(nv) = &NAV else { return };
    if SV_LOADING.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || laptop_up() { return; }
    let hero = sus_hero_ptr(nv);
    if hero == 0 || !hero_ids_ok(nv, hero) { return; }                // menus, 47 dead, between two scenes
    if items_group(nv) == 0 { return; }                                // the top scene is not the mission (a menu over it)
    // C2_2 = 47 carries LevelControl2_2 (any other level: one call, nothing else)
    let is_lc = |lc: usize| ok(lc, 0x220) && u32at(lc) == rl(nv, VT_LC) && u32at(lc + 8) == hero;
    let mut lc = event(hero, b"LevelControl2_2\0");
    if !is_lc(lc) { lc = crate::respawn::RP_ANY_MISSION.load(SeqCst); }    // the mission event handler's object (as sleeping_bomb.rs)
    if !is_lc(lc) { return; }
    let gen = crate::airport::am_level_seq();
    if (BS_HERO.swap(hero, SeqCst) != hero) | (BS_GEN.swap(gen, SeqCst) != gen) {
        let (g, c) = find_bomb(nv);
        BS_GEOM.store(g, SeqCst); BS_CTL.store(c, SeqCst);
        *core::ptr::addr_of_mut!(ST) = St::NEW;
        BS_NEW_COPY.store(1, SeqCst); BS_COPIES.fetch_add(1, SeqCst);
    }
    let (geom, ctl) = (BS_GEOM.load(SeqCst), BS_CTL.load(SeqCst));
    if !(geom != 0 && ok(ctl, 0x39) && u32at(ctl) == rl(nv, VT_BOMB) && u32at(ctl + 8) == geom && ok(u32at(geom), 0x274)) {
        BS_SNAP.store(1 << 16, SeqCst); return;
    }
    let c = Ctl { armed: byte(ctl + B_ARMED), disarmed: byte(ctl + B_DISARMED), blown: byte(ctl + B_BLOWN), left: f32at(ctl + B_LEFT) };
    let lcb = |o: usize| byte(lc + o) as usize;
    BS_SNAP.store(1 | (c.armed as usize) << 1 | (c.disarmed as usize) << 2 | (c.blown as usize) << 3
        | ((if c.left.is_finite() { c.left.clamp(0.0, 4095.0) } else { 0.0 }) as usize) << 4 | 1 << 16
        | (0..5).map(|i| lcb(LC_SHOWN + i) << (17 + i)).sum::<usize>(), SeqCst);

    // tests: what Boris' death / 47's Disarm / the ship's last guard would send
    let req = BS_REQ.swap(0, SeqCst);
    let ground = scene_int(nv, b"HitmanGround\0") as u32 as usize;
    if req & 1 != 0 { send_obj(nv, geom, geom, b"ArmBomb2\0", 0); send_ref(nv, geom, ground, b"BorisKilled\0", 0); }
    if req & 2 != 0 { send_obj(nv, geom, geom, b"DisarmBomb\0", 0); }
    if req & 4 != 0 { send_ref(nv, geom, ground, b"ShipSecured\0", 0); }
    if req & 8 != 0 { send_obj(nv, geom, geom, b"SetTimer\0", 3); send_obj(nv, geom, geom, b"ArmBomb2\0", 0); }
    if req != 0 { return; }
    if BS_OFF.load(SeqCst) != 0 { return; }                          // tests (--stock): no mirror, no re-arming
    // the tick's warning index is a DLL global the game only ever counts up (HitmanDlc 0x0fcfe... `if (idx < 5) idx++`):
    // after one bomb ran its warnings, the next copy of C2_2 (a restart, a load) gave none (review 12-25). A new copy
    // whose bomb is not ticking starts it at 0 again; a re-armed one gets its own below.
    if BS_NEW_COPY.swap(0, SeqCst) != 0 && !c.armed && !c.blown {
        *(rl(nv, WARN_IDX) as *mut u32) = 0; BS_COPIES.fetch_add(1 << 16, SeqCst);
    }

    let (mut stored, mut left, mut sleep, mut quiet) = (NONE, 0.0f32, 0i32, 0i32);
    scene_walk(nv, &mut |name, kind, bits| {
        if kind == 1 && name == &N_STATE[..N_STATE.len() - 1] { stored = bits as i32; }
        else if kind == 2 && name == &N_LEFT[..N_LEFT.len() - 1] { left = f32::from_bits(bits); }
        else if kind == 1 && name == b"RR_QwSleep" { sleep = bits as i32; }
        else if kind == 1 && name == b"RR_QwQuiet" { quiet = bits as i32; }
    });
    BS_STORED.store(stored as u32 as usize & 0xff
        | ((if left.is_finite() { left.clamp(0.0, 0xffffff as f32) } else { 0.0 }) as usize) << 8, SeqCst);
    let i = In { stored, stored_left: left, ctl: c, lc: true, killed: lcb(LC_KILLED) != 0, lc_disarmed: lcb(LC_DISARMED) != 0,
                 qw_sleep: sleep, qw_quiet: quiet };
    if let Act::Arm { secs } = step(&mut *core::ptr::addr_of_mut!(ST), &i, sus_now(nv)) {
        // SetTimer first (it also hides the action and clears armed), then the warning index for that clock, then ArmBomb2
        if secs > 0 { send_obj(nv, geom, geom, b"SetTimer\0", secs as usize); }
        let from = if secs > 0 { secs as f32 } else { f32at(ctl + B_LEFT) };
        *(rl(nv, WARN_IDX) as *mut u32) = warn_index(from);
        send_obj(nv, geom, geom, b"ArmBomb2\0", 0);
        if stored == NONE { BS_OLD.fetch_add(1, SeqCst); } else { BS_RESTORED.fetch_add(1, SeqCst); }
        return;
    }
    if BS_MUTE.load(SeqCst) != 0 { return; }
    if let Some((s, l)) = mirror(&c, stored, left) {
        if s != stored { set_scene_int(nv, N_STATE, s); }
        set_scene_float(nv, N_LEFT, l);
        BS_WRITES.fetch_add(1, SeqCst);
    }
}
