//! c47menu: menu and laptop tweaks for Hitman: Codename 47 (load as scripts\c47menu.asi via the ASI loader).
//!
//! Each tweak is a switch in c47menu.ini next to the DLL ([Menu], 1 = on; a missing ini or key = on):
//!   InGameGraphics  the Options screen's "Graphics" entry works during a mission. The game greys it out whenever
//!                   a scene sits under the options (HitmanDlc 0xfd2bf8d: "scene count > 1 -> disable button");
//!                   the jle there becomes a jmp. Measured: Ok mid-mission keeps the mission running and saves the
//!                   light settings (shadows, texture quality, filtering, vertex lighting) to the game's ini in place;
//!                   resolution / colour depth / display driver only apply from the main menu, as before.
//!   LaptopKeys      on the laptop (briefing, or F2 in a mission): Backspace = back a page (was Esc) and Esc = the
//!                   power button (closes the laptop; before a mission that starts it) - both click the on-screen
//!                   buttons (their sounds play; laptop.rs); the mouse wheel zooms the map page.
//!                   How: the laptop main state's per-frame update (vtable +0x8c, 0xfd39970) - the main menu runs the
//!                   same class, so it only counts while more than one scene is loaded (the laptop sits on its
//!                   mission; the main menu is alone) - stamps "laptop active" (GetTickCount) and, when the window
//!                   hook asked for it, does what the power button's handler does (0xfd39900:
//!                   [this+0x16]->vfunc 0x49c("StateExit")). The window hook (game window subclass), while the
//!                   laptop is active: Esc is swallowed and asks for the power button; Backspace is passed on as Esc
//!                   (virtual key and scan code), the game's own back-a-page key.
//!   MenuKeys        arrow keys move the menu cursor to the nearest shown button in that direction (main menu,
//!                   level list rows, options, laptop - generic, from the engine's object table), Enter clicks it
//!                   (button down on key-down, up on key-up). Only while a menu pointer is shown, so arrows still
//!                   reach the game in missions. Enter without a fresh arrow choice works as before.
//!   FirstPerson     F1 in a mission toggles a first-person camera (the gameplay camera's follow distance 150/100 cm
//!                   -> 0, live; the game eases between them). Ignored while a menu pointer is shown. 0 = F1 does
//!                   nothing; the other camera keys (camera.rs: F2 / V / H / F3 / I) work either way.
//!   QuickItems      number keys in a mission (Quick1..4 / Quick1Key..4; default 3 = wire / knives, 4 = pistols,
//!                   6 = SMGs / rifles / shotguns) pick the next carried item of that kind through the item menu
//!                   (PageDown, then the selection set directly - or the bar stepped - and a click; see
//!                   the QuickItems section). WheelItems: the mouse wheel steps through the item menu and takes
//!                   the highlighted item 0.7 s after the last notch.
//!   Messages        short text drawn by the plugin itself (OpenGL renderer): "Fast forward xN" while the key is
//!                   held, checkpoint / save / restart notes (see the Messages section).
//!   QuickRestartKey F10 twice in a mission = restart it the game's own way (see QuickRestart).
//!   Controller      ([Controller] section) an XInput pad drives the menus and the laptop through the same input
//!                   actions as the keys (input.rs): D-pad / left stick move, A clicks, B back, Start = menu /
//!                   laptop power, LB/RB = PageUp/PageDown. Only while a menu pointer is shown or the laptop is up
//!                   (Enabled=1, needs MenuKeys). Gameplay=1: the pad plays missions (pad_game.rs), with or without
//!                   Enabled.
//!   MaxAnisotropy   "Anisotropic filtering" in Options > Graphics gives 16x instead of the game's 2x.
//! Every patch site is checked byte for byte first; any other game version is left alone.
#![no_std]
#![no_main]

use core::arch::asm;
use core::panic::PanicInfo;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// feature modules (each `use crate::*`; everything is pub(crate) and re-exported here)
#[path = "../../common/build_map.rs"] mod build_map;          // per-build address shifts (GOG / Steam), generated
pub(crate) use build_map::rb;
#[path = "../../common/reloc.rs"] mod reloc;                // wait until HitmanDlc is relocated (real ASI loader)
#[path = "../../common/vprot.rs"] pub(crate) mod vprot;     // patching that can't crash at start-up (Q28)
#[path = "../../common/clock.rs"] pub(crate) mod clock;     // the mission's clock through the pause hub (a3-clock)
mod laptop;
mod save_keys;
pub(crate) use laptop::*;
mod hud_hide;
pub(crate) use hud_hide::*;
mod hud_edges;
pub(crate) use hud_edges::*;
mod options;
pub(crate) use options::*;
mod menu;
pub(crate) use menu::*;
mod items;
pub(crate) use items::*;
mod shot;
pub(crate) use shot::*;
mod ffwd;
pub(crate) use ffwd::*;
mod jump;                                         // Jump key: the engine's own (debug) jump (jump.rs)
mod first_person;
pub(crate) use first_person::*;
mod damage;
pub(crate) use damage::*;
mod debris;
pub(crate) use debris::*;
mod geom_guard;                                     // scene teardown survives a stale geom extension link (Q27; [Menu] GeomGuard)
pub(crate) use geom_guard::*;
mod restart;
pub(crate) use restart::*;
mod window;
pub(crate) use window::*;
mod overlay;
pub(crate) use overlay::*;
mod input;
pub(crate) use input::*;
mod pad_game;
pub(crate) use pad_game::*;
mod sedative;
pub(crate) use sedative::*;
mod stungun;                                       // the stun gun puts people to sleep (stungun.rs; [Stungun])
mod second_wind;
pub(crate) use second_wind::*;
mod dual_reload;
pub(crate) use dual_reload::*;
mod trophy_air;
mod native_ui;
pub(crate) use native_ui::*;
mod pause_diff;
pub(crate) use pause_diff::*;
pub(crate) mod fov;
pub(crate) use fov::*;
mod keys_page;
pub(crate) use keys_page::*;
mod native_rows;
pub(crate) use native_rows::*;
mod native_keys;
pub(crate) use trophy_air::*;
mod coin;
pub(crate) use coin::*;
mod knives;
pub(crate) use knives::*;
mod throw_any;
pub(crate) use throw_any::*;
mod secure_gun;
pub(crate) use secure_gun::*;
mod profiles;
pub(crate) use profiles::*;
mod markers;                                      // level list SA / BA markers (meta progression phase 2)
pub(crate) use markers::*;
mod wheel;
pub(crate) use wheel::*;
mod lappage;
pub(crate) use lappage::*;
mod takedown;
mod knife_aim;
pub(crate) use takedown::*;
mod checkpoint;
pub(crate) use checkpoint::*;
mod subtitles;
pub(crate) use subtitles::*;
mod drown;
pub(crate) use drown::*;
mod suspicion;
pub(crate) use suspicion::*;
mod spotting;                                     // warning before attack-on-sight, the distance curve, blending in, jungle camo
pub(crate) use spotting::*;
mod detection;
pub(crate) use detection::*;
mod footstep_turn;                                // footsteps behind a guard make him turn round ([Noise] FootstepTurn)
mod noise;
pub(crate) use noise::*;
mod alert;
pub(crate) use alert::*;
mod notoriety;
pub(crate) use notoriety::*;
mod hunt;                                         // hunting AI: guards call others to 47's last known spot (hunt_ai)
pub(crate) use hunt::*;
mod npc_collide;                                  // guards / NPCs cannot walk into solid scenery (npc_collision)
mod radio;                                        // jungle radio: patrols report 47's zone, others move in (jungle_radio)
mod meter;
pub(crate) use meter::*;
mod rating;
pub(crate) use rating::*;
mod badass;
pub(crate) use badass::*;
mod slowmo;
pub(crate) use slowmo::*;
mod crouch;
pub(crate) use crouch::*;
mod camera;
mod recoil;                                           // how hard each kind of gun kicks (recoil.rs; [Menu] Recoil)
pub(crate) use camera::*;
mod modern;
pub(crate) use modern::*;
mod keys;
pub(crate) use keys::*;
mod mouse_turn;
pub(crate) use mouse_turn::*;
mod inv_squares;
pub(crate) use inv_squares::*;
mod ctx_hold;
pub(crate) use ctx_hold::*;
mod hints;
pub(crate) use hints::*;
mod death;
mod airport; pub(crate) use airport::*;        // airport mission scene names (airport.rs; [Menu] AirportMission=0)
pub(crate) use death::*;
mod respawn;
pub(crate) use respawn::*;
mod newgame;
pub(crate) use newgame::*;
mod saves;
mod saves_menu;                                   // main menu "Load game" (Q52; [Saves] MainMenuLoad)
mod load_lock;
pub(crate) use saves::*;
mod playtest;
pub(crate) use playtest::*;
mod focus_hold;
pub(crate) use focus_hold::*;
mod death_music;
pub(crate) use death_music::*;
mod fight_music;
pub(crate) use fight_music::*;
mod firemode;
pub(crate) use firemode::*;
mod drop_spot;
pub(crate) use drop_spot::*;
mod lean;
mod cursor_aim;
use cursor_aim::*;
pub(crate) use lean::*;
mod caps_run; pub(crate) use caps_run::*;
mod loadscreen; pub(crate) use loadscreen::*;
mod dsmute; pub(crate) use dsmute::*;
mod turntable; pub(crate) use turntable::*;
mod skip_hint;
pub(crate) use skip_hint::*;
mod training_tips;
pub(crate) use training_tips::*;
mod save_state;                                         // what the saves did not keep: scene bools, C4_1 chief, C4_3 plane
mod ragdoll_pose;
pub(crate) use ragdoll_pose::*;
mod disarm;
pub(crate) use disarm::*;
mod wall_math;
mod wall_blood;                                        // blood on the wall behind a man who is shot (wall_blood.rs; [WallBlood])
mod fp_hands;
pub(crate) use fp_hands::*;
mod elevator;
mod keyhole;
mod doors;
pub(crate) use doors::*;
mod shop_rows;
mod dual_buy;
mod ammo_fill;
mod mouse_start;                                       // the menu pointer starts on Start game / Ok (mouse_start.rs; [Menu] PointerStart)
mod armory;
mod cheats;
#[path = "dd_pure.rs"]
mod dd_pure;
mod draw_dist;                                         // draw distance per level, [ and ] (draw_dist.rs; [Menu] DrawDistance)
mod perf;                                              // performance readout + CSV (perf.rs; [Menu] PerfOverlay)
mod bino_dist;                                         // binoculars: distance in metres ([Menu] BinoDistance)
mod sa_font;                                           // the statistics' own font, New Rocker (sa_font.rs; [Menu] StatsFont)
mod bomb_save;                                         // C2_2: the bomb's clock survives a save (bomb_save.rs, bs_pure.rs)
pub(crate) use shop_rows::*;

#[panic_handler]
pub(crate) fn panic(_: &PanicInfo) -> ! { loop {} }

#[no_mangle] pub unsafe extern "C" fn memcpy(d: *mut u8, s: *const u8, n: usize) -> *mut u8 { let mut i = 0; while i < n { *d.add(i) = *s.add(i); i += 1; } d }
#[no_mangle] pub unsafe extern "C" fn memmove(d: *mut u8, s: *const u8, n: usize) -> *mut u8 {
    if (d as usize) < (s as usize) { memcpy(d, s, n) } else { let mut i = n; while i > 0 { i -= 1; *d.add(i) = *s.add(i); } d } }
#[no_mangle] pub unsafe extern "C" fn memset(d: *mut u8, c: i32, n: usize) -> *mut u8 { let mut i = 0; while i < n { *d.add(i) = c as u8; i += 1; } d }
#[no_mangle] pub unsafe extern "C" fn memcmp(a: *const u8, b: *const u8, n: usize) -> i32 {
    let mut i = 0; while i < n { let (x, y) = (*a.add(i), *b.add(i)); if x != y { return x as i32 - y as i32; } i += 1; } 0 }
#[no_mangle] pub static _fltused: i32 = 0;
#[no_mangle] pub extern "C" fn __register_frame_info(_a: *const u8, _b: *mut u8) {}
#[no_mangle] pub extern "C" fn __deregister_frame_info(_a: *const u8) -> *mut u8 { core::ptr::null_mut() }

// ---------------------------------------------------------------- Windows API without an import table
pub(crate) unsafe fn peb() -> *const u8 { let p: usize; asm!("mov {}, fs:[0x30]", out(reg) p); p as *const u8 }
pub(crate) unsafe fn rd32(p: *const u8) -> u32 { (p as *const u32).read_unaligned() }

/// The loader has finished with this module: its DllMain was called (LDR_DATA_TABLE_ENTRY +0x34 Flags bit 19,
/// ProcessAttachCalled; checked on a running game: every game DLL has it), or it has no entry point (+0x1c). A module is
/// in the PEB list as soon as it is MAPPED, before the loader binds its imports and restores page protection: playtests
/// 016 / 016b / 017 crashed on their first (cold, slow) launch in c47gfx sysi (HitmanDlc's g_pSysInterface import slot
/// still unbound) and c47menu write (VirtualProtect ok, then the loader re-protected the page) - no crash file, since
/// the crash logger installs later. Windows event log 1000, 2026-12-06.
unsafe fn loader_done(e: *const u8) -> bool { rd32(e.add(0x34)) & 0x8_0000 != 0 || rd32(e.add(0x1c)) == 0 }
pub(crate) unsafe fn rd16(p: *const u8) -> u16 { (p as *const u16).read_unaligned() }

pub(crate) unsafe fn module(name: &[u8]) -> *const u8 {
    let ldr = rd32(peb().add(0x0C)) as *const u8;
    let head = ldr.add(0x0C);
    let mut e = rd32(head) as *const u8;
    while e != head {
        let base = rd32(e.add(0x18)) as *const u8;
        let len = rd16(e.add(0x2C)) as usize / 2;
        let buf = rd32(e.add(0x30)) as *const u16;
        if len == name.len() {
            let mut ok = true;
            for i in 0..len { if (*buf.add(i) as u8).to_ascii_lowercase() != name[i].to_ascii_lowercase() { ok = false; break; } }
            if ok { if !name.ends_with(b".asi") && !loader_done(e) { break; } return base; }   // still loading: not there yet
        }
        e = rd32(e) as *const u8;
    }
    core::ptr::null()
}

pub(crate) unsafe fn export(base: *const u8, name: &[u8]) -> usize {
    if base.is_null() { return 0; }
    let pe = base.add(rd32(base.add(0x3C)) as usize);
    let dir = base.add(rd32(pe.add(0x78)) as usize);
    let n = rd32(dir.add(0x18)) as usize;
    let funcs = base.add(rd32(dir.add(0x1C)) as usize);
    let names = base.add(rd32(dir.add(0x20)) as usize);
    let ords = base.add(rd32(dir.add(0x24)) as usize);
    for i in 0..n {
        let s = base.add(rd32(names.add(4 * i)) as usize);
        let mut j = 0; let mut ok = true;
        while j < name.len() { if *s.add(j) != name[j] { ok = false; break; } j += 1; }
        if ok && *s.add(name.len()) == 0 {
            let o = rd16(ords.add(2 * i)) as usize;
            return base as usize + rd32(funcs.add(4 * o)) as usize;
        }
    }
    0
}

pub(crate) type FnSleep = unsafe extern "system" fn(u32);
pub(crate) type FnCreateThread = unsafe extern "system" fn(*mut u8, usize, unsafe extern "system" fn(*mut u8) -> u32, *mut u8, u32, *mut u32) -> *mut u8;
pub(crate) type FnVirtualAlloc = unsafe extern "system" fn(*mut u8, usize, u32, u32) -> *mut u8;
pub(crate) type FnVirtualProtect = unsafe extern "system" fn(*mut u8, usize, u32, *mut u32) -> i32;
pub(crate) type FnFlushIC = unsafe extern "system" fn(isize, *const u8, usize) -> i32;
pub(crate) type FnGetModuleFileNameA = unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32;
pub(crate) type FnGetPrivateProfileIntA = unsafe extern "system" fn(*const u8, *const u8, i32, *const u8) -> u32;
pub(crate) type FnGetTickCount = unsafe extern "system" fn() -> u32;
pub(crate) type FnGetPrivateProfileStringA = unsafe extern "system" fn(*const u8, *const u8, *const u8, *mut u8, u32, *const u8) -> u32;
pub(crate) type FnLoadLibraryA = unsafe extern "system" fn(*const u8) -> *const u8;
pub(crate) type EnumProc = unsafe extern "system" fn(usize, isize) -> i32;
pub(crate) type FnEnumWindows = unsafe extern "system" fn(EnumProc, isize) -> i32;
pub(crate) type FnGetWindowThreadProcessId = unsafe extern "system" fn(usize, *mut u32) -> u32;
pub(crate) type FnGetClassNameA = unsafe extern "system" fn(usize, *mut u8, i32) -> i32;
pub(crate) type FnSetWindowLongA = unsafe extern "system" fn(usize, i32, isize) -> isize;
pub(crate) type FnGetWindowLongA = unsafe extern "system" fn(usize, i32) -> isize;
pub(crate) type FnCallWindowProcA = unsafe extern "system" fn(isize, usize, u32, usize, isize) -> isize;
pub(crate) type FnIsWindow = unsafe extern "system" fn(usize) -> i32;
pub(crate) type FnGetCurrentProcessId = unsafe extern "system" fn() -> u32;

// ---------------------------------------------------------------- patch sites (HitmanDlc preferred base)
pub(crate) const PREF_BASE: usize = 0x0fcc_0000;
pub(crate) const GFX_SITE: usize = 0x0fd2_bf90;                  // jle +0x0c (skip "disable Graphics button")
pub(crate) const GFX_ORIG: [u8; 2] = [0x7e, 0x0c];
pub(crate) const LAP_FUNC: usize = 0x0fd3_9970;                  // push esi ; mov esi,ecx ; mov eax,[esi+0x3e]
pub(crate) const LAP_ORIG: [u8; 6] = [0x56, 0x8b, 0xf1, 0x8b, 0x46, 0x3e];
pub(crate) const SYS_IAT: usize = 0x0feb_000c;                   // import slot: Globals.dll g_pSysInterface
pub(crate) const STATE_EXIT: usize = 0x0fee_7e68;                // "StateExit"
pub(crate) const ACTIVE_MS: u32 = 400;                           // laptop counts as up this long after its last frame

/// Exported for tests: bit 0 = graphics patched, bit 1 = laptop keys patched, bit 2 = window hooked,
/// bit 14 (16384) = laptop map wheel zoom hooked;
/// -1 = unknown game version (left alone).
pub(crate) static mut STATE: i32 = 0;
#[no_mangle]
pub extern "system" fn c47menu_state() -> i32 { unsafe { STATE } }

pub(crate) static mut INI: [u8; 300] = [0; 300];
// shared with the stub (its data block): [0] last laptop frame (GetTickCount), [1] power requested, [2] GetTickCount
pub(crate) static mut DATA: *mut u32 = core::ptr::null_mut();
pub(crate) static mut TICKS: Option<FnGetTickCount> = None;

pub(crate) struct Code { pub(crate) b: [u8; 512], pub(crate) n: usize }       // stubs are built here; overflow = panic = a stuck worker
impl Code {
    pub(crate) fn put(&mut self, x: &[u8]) { for &c in x { self.b[self.n] = c; self.n += 1; } }
    pub(crate) fn u32(&mut self, v: usize) { self.put(&(v as u32).to_le_bytes()); }
}

pub(crate) unsafe fn write(site: *mut u8, bytes: &[u8], vprot: FnVirtualProtect, fic: usize) -> bool {
    // a jmp: trailing bytes and the rel32 first, the opcode last, so the site is never half a jump (vprot.rs write_code;
    // Q28: through WriteProcessMemory, never re-protected - the passed vprot is only the late-lookup fallback)
    vprot::ensure(vprot as usize);
    if !vprot::write_code(site, bytes) { return false; }
    if fic != 0 { let f: FnFlushIC = core::mem::transmute(fic); f(-1, site, bytes.len()); }
    true
}

pub(crate) unsafe fn same(site: *const u8, orig: &[u8]) -> bool {
    for i in 0..orig.len() { if *site.add(i) != orig[i] { return false; } }
    true
}


pub(crate) unsafe extern "system" fn worker(_: *mut u8) -> u32 {
    let k = module(b"kernel32.dll");
    let (sl, va, vp, fic, gpi, gtc) = (export(k, b"Sleep"), export(k, b"VirtualAlloc"), export(k, b"VirtualProtect"),
        export(k, b"FlushInstructionCache"), export(k, b"GetPrivateProfileIntA"), export(k, b"GetTickCount"));
    if sl == 0 || va == 0 || vp == 0 { return 1; }
    let sleep: FnSleep = core::mem::transmute(sl);
    let valloc: FnVirtualAlloc = core::mem::transmute(va);
    vprot::init(vp, export(k, b"WriteProcessMemory"), export(k, b"GetEnvironmentVariableA"), sl, export(k, b"VirtualQuery"));   // Q28
    let vprot: FnVirtualProtect = vprot::vp_fn();          // never re-protects a page another plugin is writing
    let on = |key: &[u8]| -> bool {
        if gpi == 0 { return true; }
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        f(b"Menu\0".as_ptr(), key.as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0
    };
    // HitmanDlc loads after the ASI plugins: wait for it (up to ~2 minutes)
    let mut dlc = core::ptr::null();
    for _ in 0..120_000 { dlc = module(b"hitmandlc.dlc"); if !dlc.is_null() { break; } sleep(1); }
    if dlc.is_null() { return 1; }
    let dlc = dlc as usize;
    reloc::dlc_wait_relocated(dlc, PREF_BASE, 5000, sleep);   // listed before relocated under the real ASI loader (common/reloc.rs)
    sr_init(dlc, vprot, gpi);                                     // shop_rows.rs: new item rows ([Menu] ShopSilverballers, default off)
    if gpi != 0 {                                                 // tests: install later than c47turn (plugin patch-order test)
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        let d = f(b"Menu\0".as_ptr(), b"InstallDelayMs\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8);
        if d > 0 && d < 20000 { sleep(d); }
    }
    let at = |va: usize| (rb(va, PREF_BASE, dlc)) as *mut u8;
    let mut state = 0;
    if on(b"InGameGraphics\0") {
        if !same(at(GFX_SITE), &GFX_ORIG) { STATE = -1; return 1; }
        if write(at(GFX_SITE), &[0xeb], vprot, fic) { state |= 1; }
    }
    let laptop = on(b"LaptopKeys\0") && gtc != 0;
    if laptop {
        if !same(at(LAP_FUNC), &LAP_ORIG) { STATE = -1; return 1; }
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        if !mem.is_null() {
            TICKS = Some(core::mem::transmute(gtc));
            let d = mem as *mut u32; *d = 0; *d.add(1) = 0; *d.add(2) = gtc as u32;
            DATA = d;
            let stub = build_laptop(mem, dlc);
            let mut j = [0xe9, 0, 0, 0, 0, 0x90];
            let rel = (stub as i32 - (at(LAP_FUNC) as usize + 5) as i32).to_le_bytes();
            j[1..5].copy_from_slice(&rel);
            if write(at(LAP_FUNC), &j, vprot, fic) { state |= 2; }
            let map_mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
            if !map_mem.is_null() && build_map_zoom(map_mem, dlc, vprot, gtc) { state |= 16384; }
        }
    }
    let w = match win_api(k) { Some(w) => w, None => { STATE = state; return 0 } };
    if on(b"MenuKeys\0") {
        let g = module(b"globals.dll");
        let user = module(b"user32.dll");
        let (si, sm) = (export(g, b"?g_pSysInterface@@3PAVZSysInterface@@A"), export(g, b"?g_pSysMem@@3PAVZSysMem@@A"));
        let (bad, post, rect) = (export(k, b"IsBadReadPtr"), export(user, b"PostMessageA"), export(user, b"GetClientRect"));
        // the three vtables must look like vtables of this game version (first entries point into HitmanDlc)
        let vt_ok = [VT_POINTER, VT_WINDOWS, VT_BUTTON].iter().all(|&v| {
            let e = rd32(at(v)) as usize; e > dlc && e < dlc + 0x300000 });
        if si != 0 && sm != 0 && bad != 0 && post != 0 && rect != 0 && vt_ok {
            NAV = Some(Nav { dlc, sysi_var: si, sysmem_var: sm, bad: Some(core::mem::transmute(bad)),
                             post: Some(core::mem::transmute(post)), rect: Some(core::mem::transmute(rect)),
                             tx: 0.0, ty: 0.0, valid: false, k: (0.0, 0.0) });
            state |= 8;
        }
    }
    pad_init(k, gpi, export(k, b"GetPrivateProfileStringA"), dlc);   // controller source (input.rs; menus need MenuKeys)
    // The camera (a3-camkeys): the hook below is every view's (fp_hook: over the shoulder, classic distances, mouse
    // control, draw distance), F2 / V / H / F3 / I and the pad's camera buttons go through it. [Menu] FirstPerson=0
    // only keeps F1 (and the pad's View cycle) out of first person (camera.rs FP_ALLOWED); it used to skip all of this.
    FP_ALLOWED.store(on(b"FirstPerson\0") as usize, SeqCst);
    // [Menu] CameraHooks=0: the stock camera, for troubleshooting (what FirstPerson=0 used to be): none of the block
    // below, no SetFov hook (fov.rs), no keyhole; c47turn reads the same key for its follow-camera hook. FP_READY stays 0:
    // F1 / F2 / F3 / V / H reach the game as its own keys. I (the laptop) is not a camera key: it keeps working.
    let cams = on(b"CameraHooks\0");
    if gpi != 0 { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi); crate::draw_dist::GPI = Some(f); crate::draw_dist::dd_init(f, cams); }
    if !cams {
        if gpi != 0 { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
            INV_KEY.store(f(b"Menu\0".as_ptr(), b"LaptopInventoryKey\0".as_ptr(), 0x49, core::ptr::addr_of!(INI) as *const u8) as usize & 0xff, SeqCst); }
    }
    if cams && FP_SITES.iter().all(|(va, orig)| same(at(*va), orig)) {
        FP_DLC = dlc;
        // the camera keys need to know whether a menu is up: set up the menu pointer lookup even when MenuKeys is off
        if NAV.is_none() {
            let g = module(b"globals.dll"); let user = module(b"user32.dll");
            let (si, sm, bad) = (export(g, b"?g_pSysInterface@@3PAVZSysInterface@@A"),
                                 export(g, b"?g_pSysMem@@3PAVZSysMem@@A"), export(k, b"IsBadReadPtr"));
            let (post, rect) = (export(user, b"PostMessageA"), export(user, b"GetClientRect"));
            if si != 0 && sm != 0 && bad != 0 && post != 0 && rect != 0 { NAV_LOOKUP_ONLY.store(1, SeqCst);
                NAV = Some(Nav { dlc, sysi_var: si, sysmem_var: sm, bad: Some(core::mem::transmute(bad)),
                                 post: Some(core::mem::transmute(post)),
                                 rect: Some(core::mem::transmute(rect)),
                                 tx: 0.0, ty: 0.0, valid: false, k: (0.0, 0.0) }); }
        }
        let ini_int = |key: &[u8], def: i32| -> f32 {
            if gpi == 0 { return def as f32; }
            let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
            f(b"Menu\0".as_ptr(), key.as_ptr(), def, core::ptr::addr_of!(INI) as *const u8) as i32 as f32
        };
        // placement measured headless (tools/scratch/try_fps_combo.py): 30 cm ahead / 40 cm down (eye ~141 cm) =
        // no head or body in view while walking, running, strafing, sneaking; 47's hand and pistol show at the
        // bottom with the gun drawn and when firing (20/25 shows the gun only when firing; 15/15 clips the head).
        // View matrix row 0 = forward (scratch/fps_axis_measure.py).
        // Over the shoulder (view row 2 = right, measured; scratch/try_shoulder.py): 110 cm behind, 35 cm to the right (45 at 4:3 is too far left at 16:9),
        // 40 cm lower = 47's head and shoulders on the left third (raising it pushes him out of frame: the view
        // direction is computed before the offset).
        VIEWS[2] = (FP_FOLLOW, ini_int(b"FirstPersonForward\0", 30) + FP_FOLLOW, 0.0, ini_int(b"FirstPersonDrop\0", 40));   // FP_FOLLOW: first_person.rs
        VIEWS[1] = (ini_int(b"ShoulderDistance\0", 110), 0.0, ini_int(b"ShoulderSide\0", 35), ini_int(b"ShoulderDrop\0", 40));
        SHOULDER = ini_int(b"ShoulderView\0", 1) != 0.0;
        PITCH_ON = ini_int(b"FirstPersonPitch\0", 1) != 0.0;
        FP3_ON = ini_int(b"FirstPersonThirdPerson\0", 0) != 0.0;          // third person during pickups (off: owner, 015)
        FP3_LADDER_TP = ini_int(b"FirstPersonLadderThirdPerson\0", 0) != 0.0;   // ... and on ladders (off: owner, 013)
        FP_LADDER_BACK = ini_int(b"FirstPersonLadderBack\0", 25).max(0.0).min(80.0);   // first person on a ladder: eye cm back from the rungs
        FP3_GUIDE = ini_int(b"FirstPersonLadderGuide\0", 0) != 0.0;     // ladder span by +0x2efe (unverified: off)
        FP3_PICK_MS = ini_int(b"ThirdPersonPickupMs\0", 2000) as u32;
        FM_ON = ini_int(b"FireModeLabel\0", 1) != 0.0;                    // "UZI (auto)" / "UZI (semi-auto)" in the weapon box (firemode.rs)
        FH_DIRECT = ini_int(b"HolsterDirect\0", 1) != 0.0;               // 1 = Q holsters without the item menu (fp_hands.rs)
        FH_HOLSTER = ini_int(b"HolsterTwoHanded\0", 0) != 0.0;           // 1 = Q puts a rifle away too (fp_hands.rs; off by design)
        FH_AIM = ini_int(b"FirstPersonAlwaysAim\0", 1) != 0.0;         // first person: gun held in the aim pose (fp_hands.rs)
        crate::fp_hands::FH_DRAW = ini_int(b"FirstPersonDraw\0", 0).max(0.0).min(1000.0) as f64 / 1000.0;   // ms from the hip to the aim after a draw (fp_hands.rs)
        FH_WIRE_BACK = ini_int(b"FirstPersonWireBack\0", 35).max(0.0).min(100.0);   // wire primed: eye cm back (fp_hands.rs)
        FH_WIRE_DROP = ini_int(b"FirstPersonWireDrop\0", -20).max(-60.0).min(60.0);   // ... and cm down (< 0 = up)
        FP_ANCHOR = ini_int(b"FirstPersonAnchor\0", 1) != 0.0;           // the eye on 47, not the trailing camera
        FP_SMOOTH = ini_int(b"FirstPersonSmooth\0", 2).max(0.0).min(2.0) as u32;   // 2 = camera follow, 1 = low-pass, 0 = raw
        FP_SMOOTH_MS = ini_int(b"FirstPersonSmoothMs\0", 150).max(10.0).min(1000.0);
        FP_BACK = ini_int(b"FirstPersonBack\0", 0).max(0.0).min(40.0);          // cm further back (reload animation)
        ca_init(ini_int(b"CinematicCursor\0", 0) != 0.0);                  // cinematic mode with a free cursor + aim (cursor_aim.rs)
        FP_DOWN_AHEAD = ini_int(b"FirstPersonDownForward\0", 15);         // cm ahead of 47 looking fully down
        FP_DOWN_NODE = ini_int(b"FirstPersonDownNode\0", 1) != 0.0;       // first_person.rs fp_anchor: pinned to his mesh, not his position
        FP_DOWN_PIN = ini_int(b"FirstPersonDownPin\0", 1) != 0.0;         // first_person.rs fp_down_pin: the eye stays put looking down
        PITCH_K = ini_int(b"PitchSpeed\0", 8) / 100.0;
        RC_ON = ini_int(b"Recoil\0", 0) != 0.0;                          // first-person recoil (first_person.rs pitch_tick)
        RC_DEG = ini_int(b"RecoilDeg\0", 15).max(0.0).min(100.0) / 10.0;  // degrees x10 per shot (Normal)                   // degrees per 100 mouse counts
        PITCH_UP = ini_int(b"PitchMaxUp\0", 60).max(5.0).min(85.0);     // first-person look limits (first_person.rs pitch_tick)
        PITCH_DOWN = ini_int(b"PitchMaxDown\0", 60).max(5.0).min(85.0);
        PITCH_LADDER_DOWN = ini_int(b"PitchMaxLadderDown\0", 25).max(5.0).min(85.0);
        PITCH_DOWN_SIN = sin_cos(PITCH_DOWN * 0.017_453_292).0;
        FP_MASK = ini_int(b"FirstPersonWallMask\0", 5) as i32;
        if same(at(FP_HOOK), &FP_HOOK_ORIG) {
            let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
            if !mem.is_null() { fp_hook(mem, dlc, vprot, fic); }
        }
        { let m3 = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40); if !m3.is_null() { fpq_install(m3, dlc, vprot, fic); } }   // first_person.rs: animation starts
        { let m4 = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40); if !m4.is_null() { ca_install(m4, dlc, vprot, fic); } }   // cursor_aim.rs: bullet direction
        cam_init(gpi, export(k, b"GetPrivateProfileStringA"));   // camera modes / distance (camera.rs)
        if ini_int(b"CameraGround\0", 1) != 0.0 { cg_install(dlc, valloc, vprot, fic); }                                          // camera.rs: the lowered camera stays above the ground
        if ini_int(b"ScopeWheel\0", 1) != 0.0 && scope_install(dlc, valloc, vprot, fic) & 3 == 3 { state |= 0x1_0000; }
        crate::bino_dist::BD_ON.store((ini_int(b"BinoDistance\0", 0) != 0.0) as usize, SeqCst);
        if ini_int(b"ScopeMove\0", 1) != 0.0 && scope_move_install(dlc, vprot, fic) { state |= 0x2_0000; }
        FP_READY.store(1, SeqCst); state |= 16;
    }
    RT_ON.store(on(b"Rating\0") as usize, SeqCst);             // rating.rs: statistics + the Silent Assassin circle
    RT_CIRCLE.store(on(b"RatingCircle\0") as usize, SeqCst);
    RT_SCREEN.store(on(b"RatingScreen\0") as usize, SeqCst);
    crate::sa_font::SF_ON.store(on(b"StatsFont\0") as usize, SeqCst);      // sa_font.rs: 0 = the statistics in Arial
    RT_GPS.store(export(k, b"GetPrivateProfileStringA"), SeqCst);
    SUBS_ON.store(on(b"Subtitles\0") as usize, SeqCst);       // subtitles.rs: 0 = no subtitles
    DROWN_ON.store(on(b"Drown\0") as usize, SeqCst);          // drown.rs: deep water is fatal
    lean_init(gpi, k);                                            // lean.rs: first-person lean + Lean_Left / Lean_Right (off unless the ini says so)
    if LEAN_ON.load(SeqCst) != 0 { let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40); lean_wall_hook(mem, dlc, vprot, fic); }   // lean.rs: no leaning into walls
    fm_click_init(gpi, k);                                        // firemode.rs: the fire-mode click (X)
    { let m = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40); fm_toggle_hook(m, dlc, vprot, fic, gpi); }   // firemode.rs: X switches every time (042)
    sp_init(k);                                                   // spotting.rs: [Spotting]
    dtn_init(dlc, vprot, fic as usize);                           // detection.rs: [Detection] numbers + engine sites (before the suspicion hook)
    if gpi != 0 {                                                 // suspicion.rs: off unless the ini says so
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        let ini = core::ptr::addr_of!(INI) as *const u8;
        if f(b"Menu\0".as_ptr(), b"Suspicion\0".as_ptr(), 0, ini) != 0 {
            SUS_DIFF.store(f(b"Menu\0".as_ptr(), b"Difficulty\0".as_ptr(), 1, ini).min(2) as usize, SeqCst);
            SUS_METER.store(f(b"Menu\0".as_ptr(), b"SuspicionMeter\0".as_ptr(), 1, ini) as usize, SeqCst);
            SUS_ARROWS.store(f(b"Menu\0".as_ptr(), b"DetectionArrows\0".as_ptr(), 1, ini) as usize, SeqCst);
            if sus_install(dlc, valloc, vprot, fic as usize) { SUS_ON.store(1, SeqCst); }
        }
    }
    al_init();
    nt_init();                                                    // notoriety.rs: carry-over per profile ([Notoriety])                                                    // alert.rs: alert levels + blown outfits ([Alert])
    ns_init(dlc, valloc, vprot, fic as usize);                   // noise.rs: hearing by stance + heard -> suspicion ([Noise]; after suspicion)
    let gps = export(k, b"GetPrivateProfileStringA");
    // (both vtables must look like vtables of this game version: first entries point into HitmanDlc)
    if on(b"QuickItems\0") && gps != 0 && gpi != 0 && gtc != 0
        && [VT_INVLIST, VT_BUTTON].iter().all(|&v| { let e = rd32(at(v)) as usize; e > dlc && e < dlc + 0x300000 }) {
        if NAV.is_none() {
            let g = module(b"globals.dll"); let user = module(b"user32.dll");
            let (si, sm, bad) = (export(g, b"?g_pSysInterface@@3PAVZSysInterface@@A"),
                                 export(g, b"?g_pSysMem@@3PAVZSysMem@@A"), export(k, b"IsBadReadPtr"));
            let (post, rect) = (export(user, b"PostMessageA"), export(user, b"GetClientRect"));
            if si != 0 && sm != 0 && bad != 0 && post != 0 && rect != 0 { NAV_LOOKUP_ONLY.store(1, SeqCst);
                NAV = Some(Nav { dlc, sysi_var: si, sysmem_var: sm, bad: Some(core::mem::transmute(bad)),
                                 post: Some(core::mem::transmute(post)),
                                 rect: Some(core::mem::transmute(rect)),
                                 tx: 0.0, ty: 0.0, valid: false, k: (0.0, 0.0) }); }
        }
        let gps: FnGetPrivateProfileStringA = core::mem::transmute(gps);
        let gpi: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        let ini = core::ptr::addr_of!(INI) as *const u8;
        // defaults (playtest 004, the later Hitman games' numbering): 1 melee / fibre wire, 2 pistols (silenced
        // first), 3 SMGs, 4 shotguns, 5 assault rifles / machine guns, 6 sniper rifles, 0 everything else ("?" = any
        // row no other slot takes: keys, poison, bombs, ...), 9 binoculars (playtest 018; slot 8, the old spare).
        // Item names: HitmanDlc's item table.
        const KEYS: [&[u8]; QI_SLOTS] = [b"Quick1Key\0", b"Quick2Key\0", b"Quick3Key\0", b"Quick4Key\0",
            b"Quick5Key\0", b"Quick6Key\0", b"Quick7Key\0", b"Quick8Key\0"];
        const NAMES: [&[u8]; QI_SLOTS] = [b"Quick1\0", b"Quick2\0", b"Quick3\0", b"Quick4\0", b"Quick5\0",
            b"Quick6\0", b"Quick7\0", b"Quick8\0"];
        const DEF_KEY: [i32; QI_SLOTS] = [0x31, 0x32, 0x33, 0x34, 0x35, 0x36, 0x30, 0x39];
        const DEF: [&[u8]; QI_SLOTS] = [b"CloseCombatPianoWire,CloseCombat*,Shuriken*\0",
            b"GunBeretta92Silenced,GunBeretta92_Silenced,GunHardBaller,-GunSawnOff*,Gun*\0",
            b"Sub*\0",
            b"GunSawnOff*,RifleFranchi*,RiflePersuader*\0",
            b"RifleM16*,RifleKala*,RifleM60*,RifleMinigun*,-RifleFranchi*,-RiflePersuader*,-RifleR93*,-RifleWalther*,-RifleBlowgun*,Rifle*\0",
            b"RifleR93*,RifleWalther*,RifleBlowgun*,SuitcaseSniper*\0",
            b"?\0", b"Binoculars*\0"];
        for i in 0..QI_SLOTS {
            QI_KEY[i] = gpi(b"Menu\0".as_ptr(), KEYS[i].as_ptr(), DEF_KEY[i], ini) as usize & 0xff;
            gps(b"Menu\0".as_ptr(), NAMES[i].as_ptr(), DEF[i].as_ptr(), QI_PAT[i].as_mut_ptr(), 255, ini);
            if QI_PAT[i][0] == 0 { QI_KEY[i] = 0; }
        }
        if NAV.is_some() {
            QI_READY.store(1, SeqCst); state |= 32; holster_init();
            if gpi(b"Menu\0".as_ptr(), b"WheelItems\0".as_ptr(), 1, ini) != 0 { WHEEL_ON.store(1, SeqCst); state |= 128; }
            QI_TAKE.store((gpi(b"Menu\0".as_ptr(), b"QuickTake\0".as_ptr(), 0, ini) != 0) as usize, SeqCst);
            let wt = gpi(b"Menu\0".as_ptr(), b"WheelTakeMs\0".as_ptr(), 0, ini); WHEEL_TAKE_MS.store(if wt > 0 { wt as usize } else { 0 }, SeqCst);
            TAKE_KEY.store(gpi(b"Menu\0".as_ptr(), b"TakeClothesKey\0".as_ptr(), 0x54, ini) as usize & 0xff, SeqCst);  // T (ctx_hold.rs)
            let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);      // fast path (else the bar is stepped)
            if !mem.is_null() && qi_hook(mem, dlc, vprot) { QI_HOOKED.store(1, SeqCst); state |= 64; }
            if !on(b"BarViaEngine\0") { QI_BAR_POKE.store(1, SeqCst); }   // Q44: 0 = the old raw bar write too (items.rs)
            cs_init(valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40), dlc as usize, vprot);   // "Esc to skip" (skip_hint.rs)
        }
    }
    // keys that need NAV but not the item hooks (a3-ini): QuickItems=0 used to switch off drag B, bullet time F,
    // dual Tab, F7 / F8 and fast forward too. TakeClothesKey stays above: ctx_hold.rs needs the context-menu hook.
    if gpi != 0 && NAV.is_some() {
        let gpi: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        let ini = core::ptr::addr_of!(INI) as *const u8;
        DRAG_KEY.store(gpi(b"Menu\0".as_ptr(), b"DragKey\0".as_ptr(), 0x42, ini) as usize & 0xff, SeqCst);        // B (keys.rs)
        BT_KEY.store(gpi(b"Menu\0".as_ptr(), b"BulletTimeKey\0".as_ptr(), 0x46, ini) as usize & 0xff, SeqCst);    // F
        DUAL_KEY.store(gpi(b"Menu\0".as_ptr(), b"DualKey\0".as_ptr(), 0x09, ini) as usize & 0xff, SeqCst);         // Tab
        modern::GRADE_KEY.store(gpi(b"Menu\0".as_ptr(), b"GradeToggleKey\0".as_ptr(), 0x76, ini) as usize & 0xff, SeqCst);     // F7 (modern.rs)
        modern::GRADE_STR_KEY.store(gpi(b"Menu\0".as_ptr(), b"GradeStrengthKey\0".as_ptr(), 0x77, ini) as usize & 0xff, SeqCst); // F8
        let ffk = gpi(b"Menu\0".as_ptr(), b"FastForwardKey\0".as_ptr(), 0x04, ini) as usize & 0xff;   // middle mouse (12-23)
        let ffs = gpi(b"Menu\0".as_ptr(), b"FastForwardSpeed\0".as_ptr(), 4, ini);
        if ffk != 0 && ffs > 1 { FF_KEY.store(ffk, SeqCst); FF_SPEED = (if ffs > 8 { 8 } else { ffs }) as f32; FF_ON.store(1, SeqCst); state |= 256;
            FF_TEXT[14] = b'0' + FF_SPEED as u8; }
    }
    // HUD (hud_hide.rs): [HUD] CenterDot=1, HUDToggleKey=F4
    let hud = if gpi != 0 { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        let ini = core::ptr::addr_of!(INI) as *const u8;
        [f(b"HUD\0".as_ptr(), b"CenterDot\0".as_ptr(), 1, ini), f(b"HUD\0".as_ptr(), b"HUDToggleKey\0".as_ptr(), 0x73, ini)]
    } else { [1, 0x73] };
    let fsa = on(b"FirstShotAccurate\0");
    if fsa || RT_ON.load(SeqCst) != 0 {
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        let gap = if !fsa { 1.0e9 } else if gpi != 0 { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
            f(b"Menu\0".as_ptr(), b"FirstShotPauseMs\0".as_ptr(), 800, core::ptr::addr_of!(INI) as *const u8) as f32 / 1000.0 } else { 0.8 };
        if !mem.is_null() && fs_hook(mem, dlc, vprot, fic, gap) { state |= 512; }
    }
    if on(b"HudFixedMargins\0") {                                  // hud_edges.rs: the scaled HUD keeps the stock edge gaps
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        if !mem.is_null() { he_install(mem, dlc, vprot, fic); }
    }
    if on(b"DamageMulAllRanges\0") {
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        if !mem.is_null() && dm_hook(mem, dlc, vprot, fic) { state |= 8192; }
        if !mem.is_null() { kd_hook(mem.add(0x100), dlc, vprot, fic, gpi); }   // damage.rs: knife stabs
    }
    if on(b"DoorsStayOpen\0") { do_hook(dlc, vprot, fic); }          // doors.rs: open doors stay open
    if gpi != 0 {                                                 // debris.rs CasingLife: spent casings live N times longer
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        let n = f(b"Menu\0".as_ptr(), b"CasingLifeMul\0".as_ptr(), 4, core::ptr::addr_of!(INI) as *const u8);
        cl_hook(dlc, vprot, fic, n as i32);
    }
    if on(b"DebrisGravity\0") {                                   // debris.rs (bit 0x100000)
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        if !mem.is_null() && dg_hook(mem, dlc, vprot, fic) { state |= 0x100000; }
    }
    if on(b"GeomGuard\0") {                                       // geom_guard.rs (Q27: crash at a level end, +0x9f710)
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        if !mem.is_null() { gg_install(mem, dlc, vprot, fic); }
    }
    // LaptopKeys clicks the laptop's own buttons: it needs the object lookups even when MenuKeys is off
    if state & 2 != 0 && NAV.is_none() {
        let g = module(b"globals.dll"); let user = module(b"user32.dll");
        let (si, sm, bad) = (export(g, b"?g_pSysInterface@@3PAVZSysInterface@@A"),
                             export(g, b"?g_pSysMem@@3PAVZSysMem@@A"), export(k, b"IsBadReadPtr"));
        let vt_ok = [VT_POINTER, VT_WINDOWS, VT_BUTTON].iter().all(|&v| {
            let e = rd32(at(v)) as usize; e > dlc && e < dlc + 0x300000 });
        let (post, rect) = (export(user, b"PostMessageA"), export(user, b"GetClientRect"));
        if si != 0 && sm != 0 && bad != 0 && post != 0 && rect != 0 && vt_ok { NAV_LOOKUP_ONLY.store(1, SeqCst);
            NAV = Some(Nav { dlc, sysi_var: si, sysmem_var: sm, bad: Some(core::mem::transmute(bad)),
                             post: Some(core::mem::transmute(post)),
                             rect: Some(core::mem::transmute(rect)),
                             tx: 0.0, ty: 0.0, valid: false, k: (0.0, 0.0) }); }
    }
    if NAV.is_some() { hud_init(hud[0], hud[1]); }
    // playtest debug mode (playtest.rs): snapshots, session log, overlay; needs the object lookups (NAV)
    let pt_on = gpi != 0 && { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        f(b"Menu\0".as_ptr(), b"PlaytestDebug\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0 };
    if pt_on {
        if NAV.is_none() {
            let g = module(b"globals.dll"); let user = module(b"user32.dll");
            let (si, sm, bad) = (export(g, b"?g_pSysInterface@@3PAVZSysInterface@@A"),
                                 export(g, b"?g_pSysMem@@3PAVZSysMem@@A"), export(k, b"IsBadReadPtr"));
            let (post, rect) = (export(user, b"PostMessageA"), export(user, b"GetClientRect"));
            if si != 0 && sm != 0 && bad != 0 && post != 0 && rect != 0 { NAV_LOOKUP_ONLY.store(1, SeqCst);
                NAV = Some(Nav { dlc, sysi_var: si, sysmem_var: sm, bad: Some(core::mem::transmute(bad)),
                                 post: Some(core::mem::transmute(post)),
                                 rect: Some(core::mem::transmute(rect)),
                                 tx: 0.0, ty: 0.0, valid: false, k: (0.0, 0.0) }); }
        }
        if TICKS.is_none() && gtc != 0 { TICKS = Some(core::mem::transmute(gtc)); }
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        PT_OVL_KEY.store(f(b"Menu\0".as_ptr(), b"OverlayKey\0".as_ptr(), 0x7b, core::ptr::addr_of!(INI) as *const u8) as usize & 0xff, SeqCst);
        if NAV.is_some() && pt_init(true, f(b"Menu\0".as_ptr(), b"SnapshotKey\0".as_ptr(), 0x7b, core::ptr::addr_of!(INI) as *const u8) as usize & 0xff) { state |= 0x40_0000; }
    }
    if NAV.is_some() {
        // items.rs CUI_PTR / CUI_FRAMES (the mission's UI and its frames): the rating's play time, checkpoint.rs, alert, death,
        // hints, hud_hide, sedative and markers read them too. It was installed with QuickItems=1 only: without it F9
        // waited for mission frames that never came and the slow-motion meter never drained (test_quick_items_off).
        let mem = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40);
        if !mem.is_null() { cui_hook(mem, dlc, vprot); }
    }
    let msgs = on(b"Messages\0");
    if msgs && on(b"KeySquares\0") { SQ_ON.store(1, SeqCst); }       // item-menu number squares (inv_squares.rs)
    let af = if gpi != 0 { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        f(b"Menu\0".as_ptr(), b"MaxAnisotropy\0".as_ptr(), 16, core::ptr::addr_of!(INI) as *const u8) as usize } else { 16 };
    if af > 1 { AF_MAX.store(if af > 16 { 16 } else { af }, SeqCst);
        AF_SYSI.store(export(module(b"globals.dll"), b"?g_pSysInterface@@3PAVZSysInterface@@A"), SeqCst); }
    // QuickRestart needs the laptop's Esc = power (LaptopKeys) and the object lookups (NAV)
    if state & 2 != 0 && NAV.is_some() && gpi != 0 {
        let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        let k = f(b"Menu\0".as_ptr(), b"QuickRestartKey\0".as_ptr(), 0x7a, core::ptr::addr_of!(INI) as *const u8) as usize & 0xff;
        if k != 0 { RS_KEY.store(k, SeqCst); state |= 2048; }
        // checkpoints (checkpoint.rs) load through the same restart route
        let ks = f(b"Menu\0".as_ptr(), b"CheckpointSaveKey\0".as_ptr(), 0x74, core::ptr::addr_of!(INI) as *const u8) as usize & 0xff;
        let kl = f(b"Menu\0".as_ptr(), b"CheckpointLoadKey\0".as_ptr(), 0x78, core::ptr::addr_of!(INI) as *const u8) as usize & 0xff;
        if ks != 0 && kl != 0 { CK_SAVE_KEY.store(ks, SeqCst); CK_LOAD_KEY.store(kl, SeqCst); state |= 0x4000; }
        // hold-to-crouch (crouch.rs): 17 = Ctrl, 0 = off
        let kc = f(b"Menu\0".as_ptr(), b"CrouchKey\0".as_ptr(), 0x11, core::ptr::addr_of!(INI) as *const u8) as usize & 0xff;
        if kc != 0 { CROUCH_KEY.store(kc, SeqCst); state |= 0x8000; }
        CROUCH_TOGGLE.store(f(b"Menu\0".as_ptr(), b"CrouchToggle\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) as usize, SeqCst);
        CROUCH_SLOT_DATA.store(f(b"Menu\0".as_ptr(), b"CrouchSlotData\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) as usize, SeqCst);
        // Mouse 4 / 5 = TurnLeft / TurnRight (mouse_turn.rs)
        mt_init(f(b"Menu\0".as_ptr(), b"MouseTurn\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0, module(b"user32.dll"));
        // hold E = context menu, W/S scroll it (ctx_hold.rs; needs items.rs cui_hook)
        hc_init(f(b"Menu\0".as_ptr(), b"HoldContext\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0,
                f(b"Menu\0".as_ptr(), b"HoldContextMs\0".as_ptr(), 200, core::ptr::addr_of!(INI) as *const u8) as i32);
        // key hints in the context menu texts: "Take clothes (T)", "Drag (B)" (hints.rs)
        kh_init(f(b"Menu\0".as_ptr(), b"KeyHints\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0);
        // the in-mission laptop reopens on the last page (lappage.rs)
        lp_init(f(b"Menu\0".as_ptr(), b"LaptopRemember\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0);
        // the briefing laptop: Space starts the mission, Esc does nothing (laptop.rs LaptopSpace; feature laptop_space)
        crate::laptop::lsp_init(f(b"Menu\0".as_ptr(), b"LaptopSpace\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0);
        // mission failed waits for the player (death.rs; needs the restart route's NAV for its own restart check)
        dh_init(f(b"Menu\0".as_ptr(), b"WaitAfterDeath\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0,
                dlc, vprot, fic);
        DH_CAM_SECS.store(f(b"Menu\0".as_ptr(), b"DeathCamSecs\0".as_ptr(), 4, core::ptr::addr_of!(INI) as *const u8).clamp(0, 60) as usize, SeqCst);   // shorter death camera (death.rs)
        DH_CAM_NOSAVE.store(f(b"Menu\0".as_ptr(), b"DeathCamNoSaveSecs\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8).clamp(0, 60) as usize, SeqCst);
        crate::death::GO_SPEED = f(b"Menu\0".as_ptr(), b"GameOverSpeed\0".as_ptr(), 200, core::ptr::addr_of!(INI) as *const u8).clamp(100, 600) as f32 / 100.0;
        crate::death::GO_READ_MS = f(b"Menu\0".as_ptr(), b"GameOverReadMs\0".as_ptr(), 1500, core::ptr::addr_of!(INI) as *const u8).clamp(0, 10_000) as u32;
        go_init(f(b"Menu\0".as_ptr(), b"GameOverScreen\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0);   // game over: the death laptop's buttons (death.rs)
        am_init(f(b"Menu\0".as_ptr(), b"AirportMission\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0, f(b"Menu\0".as_ptr(), b"AirportMissionActive\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0, true, vprot, fic);   // airport.rs (the hook always: loadscreen.rs reads the scene names)
        pf_init(dlc, vprot, fic);                              // player profiles (profiles.rs; [Profiles])
        kn_init();                                             // throwing knives (knives.rs; [Knives])
        da_init();                                             // disarm by shooting (disarm.rs; [Disarm])
        co_init();                                             // the coin distraction (coin.rs; [Coin])
        hu_init();                                             // hunting AI: backup calls (hunt.rs; [Hunt])
        crate::npc_collide::nc_init();                         // NPC world collision (npc_collide.rs; [Npc] Collide)
        crate::radio::rd_init();                               // jungle radio (radio.rs; [Radio])
        ta_init();
        if cams { crate::keyhole::kh_init(export(module(b"kernel32.dll"), b"GetPrivateProfileIntA")); }   // keyhole peeking (keyhole.rs; [Keyhole])
        crate::elevator::el_init();                            // ride an elevator with a dragged body (elevator.rs; [Elevator] BodyRide)
        sg_init();                                             // guards secure loose guns (secure_gun.rs; [Throw] Secure)                                             // throw any item, hold G (throw_any.rs; [Throw])
        sd_init(dlc, vprot, fic);                              // sedative syringe: uses + sedated marker (sedative.rs; [Syringe])
        crate::stungun::st_init(dlc, vprot, fic);              // stun gun: the man in front falls asleep (stungun.rs; [Stungun]; after sd_init)
        if RT_ON.load(SeqCst) != 0 { sd_hit_hook(dlc, vprot, fic); }   // badass.rs: 47's hits and headshots ride the same hit hook
        crate::saves::sv_lc_init(dlc, vprot, fic);                // saves.rs: C1_4 LevelControl flags (poison action)
        crate::wall_blood::wb_init(dlc, vprot, fic);           // blood on the wall behind a man who is shot (wall_blood.rs; [WallBlood])
        crate::save_state::ss_init(dlc, vprot, fic);              // save_state.rs: C2_1 / C1_4 keep the save's start roll
        dr_init(dlc, vprot, fic);                              // dual pistols: one reload refills both guns (dual_reload.rs; [Menu] DualReloadBoth)
        sw_init(dlc, vprot, fic);                              // second wind: a fatal gunshot -> 10 s slow time, 3 headshots (second_wind.rs; [SecondWind])
        nv_init(dlc, vprot, fic);                              // native UI prototype: version text on the main menu (native_ui.rs; [Menu] NativeVersionText=0)
        crate::saves_menu::sm_init(dlc, vprot, fic,             // main menu "Load game" (saves_menu.rs; [Saves] MainMenuLoad)
            f(b"Saves\0".as_ptr(), b"MainMenuLoad\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0);
        pd_init(dlc, vprot, fic);
        if cams { fv_init(dlc, vprot, fic); }                              // field of view + its Graphics row (fov.rs; [Menu] FieldOfView)
        nr_init(dlc, vprot, fic);                              // native option rows: Options > Sound Subtitles (native_rows.rs)
        crate::dual_buy::db_init(dlc, vprot, fic,              // the laptop shop's 2x box (dual_buy.rs; [Menu] DualBuy, default off)
            f(b"Menu\0".as_ptr(), b"DualBuy\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0);
        crate::ammo_fill::af_init(dlc, vprot, fic,             // the laptop shop's [FILL]: max ammo for the ticked guns (ammo_fill.rs; after db_init)
            f(b"Menu\0".as_ptr(), b"AmmoFill\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0);
        crate::mouse_start::MS_ON.store((f(b"Menu\0".as_ptr(), b"PointerStart\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0) as usize, SeqCst);
        crate::armory::ar_init(dlc, vprot, fic,                // Armory: weapons carried out unlock in the shop (armory.rs; [Armory], default off)
            f(b"Armory\0".as_ptr(), b"Enabled\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0);
        crate::coin::co_shop_init(dlc, vprot, fic);           // the coin's price in the shop (coin.rs; [Coin] Shop, Price; after ar_init)
        air_init();                                            // trophy: kill a guard, take his weapon midair (trophy_air.rs; [Trophies])
        td_init(dlc, vprot, fic);                              // Contracts takedown clips per strike (takedown.rs; [Takedowns]; after sd_init)
        crate::fp_hands::fh_draw_init(dlc, vprot, fic);       // first person: the gun comes up from the hip (fp_hands.rs)
        crate::knife_aim::ka_init(dlc, vprot, fic);            // knife stab: walk during it, aimed by the camera (knife_aim.rs; [Knife]; after td_init)
        crate::menu::PTR_SWEEP_ON.store((f(b"Menu\0".as_ptr(), b"PointerSweep\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0) as usize, SeqCst);   // menu.rs: no full scans with no menu up (Q7)
        // the engine's own respawn off for good, the mission's difficulty from the profile (respawn.rs)
        RP_ZERO_ON.store((f(b"Menu\0".as_ptr(), b"EngineRespawnOff\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0) as usize, SeqCst);
        rp_init(f(b"Menu\0".as_ptr(), b"DifficultyFromProfile\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0,
                dlc, vprot, fic);
        // the new-game screen: the difficulties' rules + Permadeath (newgame.rs)
        ng_init(f(b"Menu\0".as_ptr(), b"NewGameRules\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0, f);
        // the mod's settings on the stock Options screens (options.rs)
        op_init(f(b"Menu\0".as_ptr(), b"OptionsRows\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0);
        sv_init(f);                                                 // discrete saves (saves.rs; load = the checkpoint route)
        crate::window::NO_ALT_BEEP.store((f(b"Menu\0".as_ptr(), b"NoAltBeep\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0) as usize, SeqCst);   // Alt + letter: no beep (window.rs)
        crate::jump::jp_init(f, valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40), dlc, vprot, fic);   // Jump key (jump.rs; before the key rows)
        crate::native_keys::nk_init(f(b"Menu\0".as_ptr(), b"NativeKeys\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0, f(b"Menu\0".as_ptr(), b"KeyPresets\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0, dlc, vprot, fic);   // mod keys in the game's key list (native_keys.rs; after every key static)
        if SV_ON.load(SeqCst) != 0 || KN_VISIBLE_ON.load(SeqCst) != 0 || TA_ON.load(SeqCst) != 0 { let m = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40); if !m.is_null() { ds_install(m, dlc, vprot, fic); } }   // drop_spot.rs: re-dropped items at their saved spot
        if TA_ON.load(SeqCst) != 0 { let m = valloc(core::ptr::null_mut(), 0x1000, 0x3000, 0x40); if !m.is_null() { crate::throw_any::ta_install(m, dlc, vprot, fic); } }   // throw_any.rs: the flight arc
        crate::elevator::el_install(dlc, vprot, fic);          // elevator.rs: the box test's drag drop (patched only while BodyRide is on)
        // a brief focus loss (a screenshot tool) does not pause the game (focus_hold.rs)
        fh_init(f(b"Menu\0".as_ptr(), b"FocusGraceMs\0".as_ptr(), 1500, core::ptr::addr_of!(INI) as *const u8));
        // the death jingle (death_music.rs)
        dj_init(f(b"Menu\0".as_ptr(), b"DeathJingle\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0, module(b"kernel32.dll"));
        // fight / low-health music, prototype (fight_music.rs; [FightMusic], default off)
        ft_init(f(b"FightMusic\0".as_ptr(), b"Enabled\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0,
                f(b"FightMusic\0".as_ptr(), b"LowHealth\0".as_ptr(), 35, core::ptr::addr_of!(INI) as *const u8),
                f(b"FightMusic\0".as_ptr(), b"HitSecs\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8),
                f(b"FightMusic\0".as_ptr(), b"StopSecs\0".as_ptr(), 4, core::ptr::addr_of!(INI) as *const u8), module(b"kernel32.dll"));
        // the loading curtain (loadscreen.rs; the saves session calls ls_show / ls_hide), default off
        {
            let mut tb = [0u8; 260];
            if gps != 0 {
                let g: FnGetPrivateProfileStringA = core::mem::transmute(gps);
                g(b"Menu\0".as_ptr(), b"LoadScreenTrack\0".as_ptr(), b"\0".as_ptr(), tb.as_mut_ptr(), 259, core::ptr::addr_of!(INI) as *const u8);
            }
            let n = tb.iter().position(|&c| c == 0).unwrap_or(0);
            ls_init(f(b"Menu\0".as_ptr(), b"LoadScreen\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0, module(b"kernel32.dll"), &tb[..n]);
            LS_MUTE_ON.store(f(b"Menu\0".as_ptr(), b"LoadScreenMute\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) as usize, SeqCst);
            {
                let mut td = [0u8; 128];
                if gps != 0 {
                    let g: FnGetPrivateProfileStringA = core::mem::transmute(gps);
                    g(b"Menu\0".as_ptr(), b"LoadSpinDir\0".as_ptr(), b"\0".as_ptr(), td.as_mut_ptr(), 120, core::ptr::addr_of!(INI) as *const u8);
                }
                let dn = td.iter().position(|&c| c == 0).unwrap_or(0);
                tn_init(f(b"Menu\0".as_ptr(), b"LoadSpin\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0, &td[..dn],
                        f(b"Menu\0".as_ptr(), b"LoadSpinMs\0".as_ptr(), 4000, core::ptr::addr_of!(INI) as *const u8) as u32,
                        f(b"Menu\0".as_ptr(), b"LoadSpinSize\0".as_ptr(), 22, core::ptr::addr_of!(INI) as *const u8) as u32);
            }
            crate::loadscreen::LS_BAR_ON.store((f(b"Menu\0".as_ptr(), b"LoadBar\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0) as usize, core::sync::atomic::Ordering::SeqCst);
        }
        // the training tips' seen list and input device (training_tips.rs)
        tt_init(f(b"Menu\0".as_ptr(), b"TrainingTips\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) != 0);
    }
    STATE = state;
    if state & (2 | 8 | 16 | 32 | 0x40_0000) == 0 { return 0; }
    if TICKS.is_none() && gtc != 0 { TICKS = Some(core::mem::transmute(gtc)); }
    // keep the window hooked (it can be recreated, e.g. on a resolution or driver change); run slider drags
    let mut hooked = 0usize;
    let mut n = 0u32;
    loop {
        if n % 50 == 0 { if hook_window(&w, &mut hooked) { STATE |= 4; } else { STATE &= !4; } }
        if msgs && n % 50 == 25 && STATE & 1024 == 0 && ov_install(vprot) { STATE |= 1024; }
        if af > 1 && n % 5 == 2 && STATE & 4096 == 0 && af_install(vprot) { STATE |= 4096; }
        if state & 0x40_0000 != 0 && n % 50 == 40 && STATE & 0x80_0000 == 0 && pt_hooks_install() { STATE |= 0x80_0000; }
        heal_tick(n);                                                   // data_heal.rs: the Jade Figurine crash's known spots are put back
        if state & 0x40_0000 != 0 { trap_tick(); }                      // data_trap.rs: who overwrites HitmanDlc's data
        if n % 50 == 41 { ca_hooks_install(vprot); }
        if n % 50 == 43 { crate::load_lock::lk_install(vprot); }       // load_lock.rs: the game's key polling
        if state & 0x40_0000 != 0 && n % 50 == 47 { crate::playtest::pt_music_install(vprot); }   // the music mood log (playtest 042)
        if state & 0x40_0000 != 0 && n % 50 == 45 && STATE & 0x100_0000 == 0 && pt_late_install() { STATE |= 0x100_0000; }
        if let Some(t) = TICKS { slide_tick(t()); qi_tick(t()); wheel_tick(t()); sq_tick(t()); he_tick(t()); hc_tick(t()); kh_tick(t()); lp_tick(t()); sd_tick(t()); rs_tick(t()); crate::restart::ql_tick(t()); crate::load_lock::lk_tick(t()); lap_tick(t()); pad_tick(hooked, t()); rumble_tick(t()); ck_tick(t()); rg_tick(t()); pd_tick(hooked, t()); ng_tick(t()); sv_tick(t()); sub_tick(hooked, t()); drown_tick(hooked, t()); map_hand_pump(hooked); op_tick(t()); dh_tick(); fh_tick(hooked, t()); cam_tick(t()); dj_tick(t()); ds_tick(); ft_tick(t()); fp3_tick(t()); crate::firemode::fm_armed_tick(); lean_tick(hooked); lvl_tick(t()); am_tick(); crate::dual_buy::db_tick(t()); crate::ammo_fill::af_tick(t()); crate::mouse_start::ms_tick(hooked, t()); gg_tick(t()); }
        if FF_ACTIVE.load(SeqCst) != 0 && n % 10 == 0 {
            let menu = match &NAV { Some(nv) => pointer(nv).is_some(), None => false };
            if menu || laptop_up() || CONSOLE.load(SeqCst) != 0 { ff_set(false); }
        }
        pitch_tick();
        crate::draw_dist::dd_tick(n as u32);
        n = n.wrapping_add(1);
        sleep(10);
    }
}

#[no_mangle]
pub extern "system" fn DllMainCRTStartup(h: *mut u8, reason: u32, _r: *mut u8) -> i32 {
    if reason == 0 && !_r.is_null() { unsafe { playtest::pt_exit(); } }   // process exit (ExitProcess): the clean-exit marker
    if reason == 1 {
        unsafe {
            let k = module(b"kernel32.dll");
            let gmfn = export(k, b"GetModuleFileNameA");
            if gmfn != 0 {                                        // ini = this DLL's path with .ini
                let gmfn: FnGetModuleFileNameA = core::mem::transmute(gmfn);
                let p = core::ptr::addr_of_mut!(INI) as *mut u8;
                let n = gmfn(h, p, 260) as usize;
                let mut dot = n;
                let mut i = n; while i > 0 { i -= 1; if *p.add(i) == b'.' { dot = i; break; } if *p.add(i) == b'\\' { break; } }
                for (j, c) in b".ini\0".iter().enumerate() { *p.add(dot + j) = *c; }
            }
            let ct = export(k, b"CreateThread");
            if ct != 0 {                                          // no work under the loader lock
                let ct: FnCreateThread = core::mem::transmute(ct);
                ct(core::ptr::null_mut(), 0, worker, core::ptr::null_mut(), 0, core::ptr::null_mut());
            }
        }
    }
    1
}
