//! c47menu: fire-mode label (owner's FIXES "Fire mode (X): ... the weapon name shows (semi-auto) / (auto)").
//!
//! The game's own ToggleWeaponMode key (X; HitmanDlc 0xfde7102 sends the item in hand state message 0xb) already
//! switches an auto-capable gun between single shots and auto. Found statically (tasks/notes/re-weapons.md):
//! - the mode lives on the item in hand (hero+0x4c, an 'Item' object): item+0xfe = 0 manual, 1 semi-auto, 2 auto
//!   (set from the weapon's Operation by the item's init 0xfdacd00, flipped by the group's handler 0xfdaf150 case 0xb
//!   through group vfunc 0x4ec = 0xfdaf920, which only toggles when Operation is Fullauto / Fullauto3);
//! - the weapon group = obj_of(item+0xb9) (item vfunc 0x464 = 0xfdac8d0), a ZITEMGROUPWEAPON (vtable 0xfec827c,
//!   class id 0x100069) with Operation {Manual, Semiauto, Fullauto, Fullauto3} at +0x138.
//! So for a gun whose Operation is 2 or 3 (UZI, MP5, ...) this draws "(auto)" / "(semi-auto)" above the weapon box
//! while it is in hand. ini [Menu] FireModeLabel=1 (0 = off). Drawn from overlay.rs ov_swap (game thread).
use crate::*;
use core::sync::atomic::Ordering::SeqCst;

pub(crate) static mut FM_ON: bool = true;                          // ini FireModeLabel
const VT_WEAPON_GROUP: usize = 0x0fec827c;                         // ZITEMGROUPWEAPON (ctor 0xfdae920)
const ITEM_MODE: usize = 0xfe;
const ITEM_GROUP_REF: usize = 0xb9;
const GROUP_OPERATION: usize = 0x138;
static mut FM_HERO: usize = 0;
static mut FM_WAIT: u32 = 0;
static mut FM_ITEM: usize = 0;
static mut FM_MODE: u32 = 0xffff_ffff;

/// For tests: [0] frames the label was drawn, [1] item in hand, [2] its mode (item+0xfe), [3] the gun's Operation
/// (-1 = not a weapon), [4] mode changes seen, [5] 1 = "(auto)" was the last label, 2 = "(semi-auto)"
#[no_mangle]
pub static mut c47menu_fm: [i32; 6] = [0, 0, 0, -1, 0, 0];

unsafe fn dbg(i: usize) -> *mut i32 { (core::ptr::addr_of_mut!(c47menu_fm) as *mut i32).add(i) }

/// (item, mode, operation) of the gun in 47's hand, if it is a ZITEMGROUPWEAPON item.
unsafe fn fm_gun(nv: &Nav) -> Option<(usize, u32, u32)> {
    let vt = rl(nv, VT_PLAYER);
    if FM_HERO == 0 || !ok(FM_HERO, 0x3038) || u32at(FM_HERO) != vt {   // 47 (looked up again at most every 64 frames)
        FM_HERO = 0;
        if FM_WAIT > 0 { FM_WAIT -= 1; return None; }
        FM_WAIT = 64; FM_HERO = hero(nv);
        if FM_HERO == 0 { return None; }
    }
    let h = FM_HERO;
    let it = u32at(h + 0x4c);
    if !ok(it, 0x104) { return None; }
    let grp = obj_of(nv, u32at(it + ITEM_GROUP_REF));
    if grp == 0 || !ok(grp, 0x13c) || u32at(grp) != rl(nv, VT_WEAPON_GROUP) { return None; }
    Some((it, u32at(it + ITEM_MODE) as u32, u32at(grp + GROUP_OPERATION) as u32))
}

// ---------------------------------------------------------------- the click (owner's FIXES "Fire mode (X): a click sound")
// The game has no sound of its own for the toggle. On a mode change of the gun in hand (seen here, the frame after
// X) this plays <game folder>\Sounds\FireModeClick.wav if there is one (the owner's own sample), else a click made
// at start-up: two short transients 18 ms apart (the selector's press and catch), each a burst of noise plus a
// damped 3.2 kHz ring, 16-bit mono 22050 Hz, ~50 ms, at FireModeClickVolume percent (default 45).
// Through winmm's PlaySoundA (async, its own mixer voice; not 3D, not the game's volume slider). PlaySoundA plays
// one sound at a time, so there is no click while the death jingle plays (death_music.rs uses it too).
// ini [Menu] FireModeClick=1 (0 = off), FireModeClickVolume=45. Tests: c47menu_fm[4] counts the changes,
// c47menu_fm_click() the clicks played.
type FnPlaySoundFm = unsafe extern "system" fn(*const u8, usize, u32) -> i32;
type FnGetModuleFileNameFm = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
type FnGetFileAttributesFm = unsafe extern "system" fn(*const u8) -> u32;
const FM_RATE: u32 = 22050;
const FM_N: usize = 1100;                                            // samples (~50 ms)
static mut FM_PLAY: Option<FnPlaySoundFm> = None;
static mut FM_WAV: [u8; 44 + 2 * FM_N] = [0; 44 + 2 * FM_N];
static mut FM_FILE: [u8; 300] = [0; 300];
static mut FM_USE_FILE: bool = false;
static FM_CLICKS: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(0);
static FM_TRIES: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(0);

/// Tests: clicks asked for (mode changes with the click on) | clicks PlaySoundA started << 16 (a headless run without
/// an audio device may fail to start them) | 1 << 31 when the owner's FireModeClick.wav is used.
#[no_mangle]
pub extern "system" fn c47menu_fm_click() -> usize {
    FM_TRIES.load(SeqCst) & 0xffff | (FM_CLICKS.load(SeqCst) & 0x7fff) << 16 | if unsafe { FM_USE_FILE } { 1 << 31 } else { 0 }
}

/// Start-up (worker): [Menu] FireModeClick / FireModeClickVolume; PlaySoundA; the file or the made click.
pub(crate) unsafe fn fm_click_init(gpi: usize, k: *const u8) {
    if gpi == 0 { return; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let ini = core::ptr::addr_of!(INI) as *const u8;
    if f(b"Menu\0".as_ptr(), b"FireModeClick\0".as_ptr(), 1, ini) == 0 { return; }
    let vol = (f(b"Menu\0".as_ptr(), b"FireModeClickVolume\0".as_ptr(), 45, ini) as i32).clamp(0, 100) as f32 / 100.0;
    let mut m = module(b"winmm.dll");
    if m.is_null() {
        let ll = export(k, b"LoadLibraryA");
        if ll == 0 { return; }
        let ll: FnLoadLibraryA = core::mem::transmute(ll);
        m = ll(b"winmm.dll\0".as_ptr());
    }
    let p = export(m, b"PlaySoundA");
    if p == 0 { return; }
    // the owner's sample: <game folder>\Sounds\FireModeClick.wav
    let (g, ga) = (export(k, b"GetModuleFileNameA"), export(k, b"GetFileAttributesA"));
    if g != 0 && ga != 0 {
        let g: FnGetModuleFileNameFm = core::mem::transmute(g); let ga: FnGetFileAttributesFm = core::mem::transmute(ga);
        let out = &mut *core::ptr::addr_of_mut!(FM_FILE);
        let n = g(0, out.as_mut_ptr(), 260) as usize;
        let mut cut = 0; let mut i = n.min(260);
        while i > 0 { i -= 1; if out[i] == b'\\' || out[i] == b'/' { cut = i + 1; break; } }
        if cut != 0 && n < 260 {
            for (j, c) in b"Sounds\\FireModeClick.wav\0".iter().enumerate() { out[cut + j] = *c; }
            let a = ga(out.as_ptr());
            FM_USE_FILE = a != 0xffff_ffff && a & 0x10 == 0;
        }
    }
    fm_make_click(vol);
    FM_PLAY = Some(core::mem::transmute(p));
}

/// The made click: RIFF/WAVE header + FM_N 16-bit samples.
unsafe fn fm_make_click(vol: f32) {
    let w = &mut *core::ptr::addr_of_mut!(FM_WAV);
    let data = (2 * FM_N) as u32;
    let mut h = [0u8; 44];
    h[0..4].copy_from_slice(b"RIFF"); h[4..8].copy_from_slice(&(36 + data).to_le_bytes());
    h[8..16].copy_from_slice(b"WAVEfmt "); h[16..20].copy_from_slice(&16u32.to_le_bytes());
    h[20..22].copy_from_slice(&1u16.to_le_bytes()); h[22..24].copy_from_slice(&1u16.to_le_bytes());
    h[24..28].copy_from_slice(&FM_RATE.to_le_bytes()); h[28..32].copy_from_slice(&(FM_RATE * 2).to_le_bytes());
    h[32..34].copy_from_slice(&2u16.to_le_bytes()); h[34..36].copy_from_slice(&16u16.to_le_bytes());
    h[36..40].copy_from_slice(b"data"); h[40..44].copy_from_slice(&data.to_le_bytes());
    w[..44].copy_from_slice(&h);
    let (sn, cs) = sin_cos(2.0 * 3.14159265 * 3200.0 / FM_RATE as f32);   // 0.91 rad a sample
    let mut seed: u32 = 0x1234_5678;
    // two transients: at 0 (full) and 18 ms (0.6), each noise (decay ~1.2 ms) + ring (decay ~3 ms)
    let starts = [(0usize, 1.0f32), ((FM_RATE as usize * 18) / 1000, 0.6)];
    let (kn, kr) = (0.963f32, 0.985f32);                              // per-sample envelope factors
    let mut acc = [0f32; FM_N];
    for &(s0, amp) in starts.iter() {
        let (mut en, mut er) = (amp, amp * 0.8);
        let (mut x, mut y) = (0.0f32, 1.0f32);                        // ring phase (rotation)
        for i in s0..FM_N {
            seed = seed.wrapping_mul(1_664_525).wrapping_add(1_013_904_223);
            let noise = ((seed >> 9) as f32 / 4_194_304.0) - 1.0;      // -1..1
            acc[i] += noise * en + x * er;
            en *= kn; er *= kr;
            let nx = x * cs + y * sn; y = y * cs - x * sn; x = nx;
            if en < 1e-4 && er < 1e-4 { break; }
        }
    }
    for i in 0..FM_N {
        let fade = if i + 64 > FM_N { (FM_N - i) as f32 / 64.0 } else { 1.0 };
        let v = (acc[i] * vol * fade).clamp(-1.0, 1.0);
        let s = (v * 32000.0) as i16;
        w[44 + 2 * i..46 + 2 * i].copy_from_slice(&s.to_le_bytes());
    }
}

unsafe fn fm_click() {
    let p = match FM_PLAY { Some(p) => p, None => return };
    FM_TRIES.fetch_add(1, SeqCst);
    if DJ_PLAYING.load(SeqCst) != 0 || FT_PLAYING.load(SeqCst) != 0 { return; }
    const ASYNC_NODEFAULT: u32 = 0x1 | 0x2;
    let ok = if FM_USE_FILE { p(core::ptr::addr_of!(FM_FILE) as *const u8, 0, ASYNC_NODEFAULT | 0x2_0000) }
             else { p(core::ptr::addr_of!(FM_WAV) as *const u8, 0, ASYNC_NODEFAULT | 0x4) };   // SND_FILENAME / SND_MEMORY
    if ok != 0 { FM_CLICKS.fetch_add(1, SeqCst); }
}

/// Worker tick: c47menu_cam[13] = 1 while a gun is in 47's hand (c47turn's HeadFollow turns him fully to the camera then).
pub(crate) unsafe fn fm_armed_tick() {
    let v = match &NAV { Some(nv) => fm_gun(nv).is_some() as u32, None => 0 };
    *crate::camera::cam_slot(13) = v;
}

pub(crate) unsafe fn fm_draw(g: &Gl, hdc: usize) {
    if !FM_ON && FM_PLAY.is_none() { return; }                     // the click works with the label off too
    let nv = match &NAV { Some(n) => n, None => return };
    if TICKS.is_none() { return; }
    let (it, mode, op) = match fm_gun(nv) { Some(x) => x, None => { FM_ITEM = 0; *dbg(3) = -1; return; } };
    *dbg(1) = it as i32; *dbg(2) = mode as i32; *dbg(3) = op as i32;
    if op < 2 || op > 3 { FM_ITEM = it; return; }                  // single-shot guns: nothing to toggle
    if it != FM_ITEM || mode != FM_MODE {
        if it == FM_ITEM && FM_MODE != 0xffff_ffff { *dbg(4) += 1; fm_click(); }   // X on the same gun: the click
        FM_ITEM = it; FM_MODE = mode;
    }
    if !FM_ON { return; }
    if laptop_up() { return; }                                     // playtest 007: it showed over the laptop (C4_3)
    if HUD_OFF.load(SeqCst) == 1 { return; }                       // F4: HUD off
    let (text, id): (&[u8], i32) = if mode == 2 { (b"(auto)\0", 1) } else { (b"(semi-auto)\0", 2) };
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2] as f32, r[3] as f32);
    // the weapon box is laid out at x = width - 175 of the HUD's 640x480-style frame (c47hud), bottom right:
    // the label goes just above it, right side of the screen
    let s = ch / 480.0;
    ov_draw_pos(g, hdc, text, Some(cw - 175.0 * s), Some(ch - 96.0 * s), (0.92, 0.92, 0.88), 0.8);
    *dbg(0) += 1; *dbg(5) = id;
}
