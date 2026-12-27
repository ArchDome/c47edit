//! c47menu: the fire mode in the weapon's own name (owner's FIXES "Fire mode (X): ... the weapon name shows
//! (semi-auto) / (auto)"; playtest 041, Q34: not a separate HUD element, "just text in the weapon text in your
//! inventory, next to the weapon name").
//!
//! The game's own ToggleWeaponMode key (X; HitmanDlc 0xfde7102 sends the item in hand state message 0xb) already
//! switches an auto-capable gun between single shots and auto. Found statically (tasks/notes/re-weapons.md):
//! - the mode lives on the item in hand (hero+0x4c, an 'Item' object): item+0xfe = 0 manual, 1 semi-auto, 2 auto
//!   (set from the weapon's Operation by the item's init 0xfdacd00, flipped by the group's handler 0xfdaf150 case 0xb
//!   through group vfunc 0x4ec = 0xfdaf920, which only toggles when Operation is Fullauto / Fullauto3);
//! - the weapon group = obj_of(item+0xb9) (item vfunc 0x464 = 0xfdac8d0), a ZITEMGROUPWEAPON (vtable 0xfec827c,
//!   class id 0x100069) with Operation {Manual, Semiauto, Fullauto, Fullauto3} at +0x138.
//! The HUD's weapon box is the ZWindows group "ActiveGroup" (in "NEWWeaponDisplay", hud_edges.rs): one ZBUTTON per
//! inventory item (named after the item, e.g. "SubHKMP5"), each with a ZCHAROBJ "ZTEXT" holding the item's display
//! name (text pointer at +0x10b, e.g. "MP5"); HitmanDlc 0xfd163b0 shows the one of the item in hand (window vfunc 0x214)
//! and hides the rest (found with a probe, tasks/notes/sw-firemode.md). So for a gun whose Operation is 2 or 3 (UZI,
//! MP5, ...) this sets that ZTEXT to "<name> (auto)" / "<name> (semi-auto)" through its own SetText (vfunc 0x4e0,
//! copies the text), and gives the previous one back its own name when another item comes into the box. The game
//! draws it in its own font and box: nothing extra on screen. ini [Menu] FireModeLabel=1 (0 = the stock name only).
//! Called from overlay.rs ov_swap (game thread).
use crate::*;
use core::sync::atomic::Ordering::SeqCst;

pub(crate) static mut FM_ON: bool = true;                          // ini FireModeLabel
const VT_WEAPON_GROUP: usize = 0x0fec827c;                         // ZITEMGROUPWEAPON (ctor 0xfdae920)
const VT_CHAROBJ: usize = 0x0feb_4b48;                             // ZCHAROBJ (the box's "ZTEXT")
const ITEM_MODE: usize = 0xfe;
const ITEM_GROUP_REF: usize = 0xb9;
const GROUP_OPERATION: usize = 0x138;
static mut FM_HERO: usize = 0;
static mut FM_WAIT: u32 = 0;
static mut FM_ITEM: usize = 0;
static mut FM_MODE: u32 = 0xffff_ffff;

/// For tests: [0] times the weapon box's name was set with the mode, [1] item in hand, [2] its mode (item+0xfe),
/// [3] the gun's Operation (-1 = not a weapon), [4] mode changes seen, [5] 1 = " (auto)" was the last set, 2 =
/// " (semi-auto)", [6] the weapon box ZTEXT we set (0 = none now), [7] the ActiveGroup it is in
#[no_mangle]
pub static mut c47menu_fm: [i32; 8] = [0, 0, 0, -1, 0, 0, 0, 0];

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

// ---------------------------------------------------------------- X every time (playtest 042: "jammed")
// Owner 042 (12:34): auto -> semi works, then after a couple of switches X stops switching back. Cause: X goes to the
// item as state message 0xb through item vfunc 0x4a8 = HitmanDlc 0xfdad3e0, which returns at once when the item's
// state (+0xcd) already IS the one asked for - except 5 (fire) and 0xc (release trigger), which always run. The toggle
// leaves the state at 0xb, so the next X without a shot in between is dropped; a shot (5, then 0xc) let it work
// again - the "jam that fixes itself" of FIXES. Fix: at 0xfdad40b (`cmp [esi+0xcd],ebx ; jne 0xfdad429`) a stub makes
// 0xb run every time too (on to 0xfdad429, the normal path, as for a new state). The handler's case 0xb only flips
// item+0xfe (group vfunc 0x4ec), so a repeat is a repeat toggle and nothing else.
// ini [Menu] FireModeToggleFix=1 (0 = stock). Tests: c47menu_fm_fix() = repeat X presses let through.
const TG_SITE: usize = 0x0fda_d40b;
const TG_ORIG: [u8; 8] = [0x39, 0x9e, 0xcd, 0x00, 0x00, 0x00, 0x75, 0x16];
const TG_NEW: usize = 0x0fda_d429;                                  // the normal path (the state handler runs)
const TG_SAME: usize = 0x0fda_d413;                                 // same state: return 1
static TG_FIXED: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(0);
static TG_ON: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(0);
static TG_CALLS: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(0);
/// Tests: X state messages (0xb) that reached the item (0xfdad3e0), repeats or not.
#[no_mangle]
pub extern "system" fn c47menu_fm_calls() -> usize { TG_CALLS.load(SeqCst) }
/// Tests: repeat X presses the stub let through | 1 << 31 when the patch is in.
#[no_mangle]
pub extern "system" fn c47menu_fm_fix() -> usize { TG_FIXED.load(SeqCst) & 0x7fff_ffff | TG_ON.load(SeqCst) << 31 }

pub(crate) unsafe fn fm_toggle_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect, fic: usize, gpi: usize) -> bool {
    if gpi == 0 || mem.is_null() { return false; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    if f(b"Menu\0".as_ptr(), b"FireModeToggleFix\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) == 0 { return false; }
    let site = rb(TG_SITE, PREF_BASE, dlc);
    if !same(site as *const u8, &TG_ORIG) { return false; }            // unknown game version
    let code = mem as usize;
    let mut c = Code { b: [0; 512], n: 0 };
    let rel = |c: &Code, to: usize| (to as i32 - (code + c.n + 4) as i32).to_le_bytes();
    c.put(&[0x83, 0xfb, 0x0b]);                                      // cmp ebx,0xb  (ToggleWeaponMode)
    c.put(&[0x75, 0x00]); let j1 = c.n;                              // jne stock
    c.put(&[0xff, 0x05]); c.u32(TG_CALLS.as_ptr() as usize);         // inc [TG_CALLS]
    c.put(&[0x39, 0x9e, 0xcd, 0x00, 0x00, 0x00]);                    // cmp [esi+0xcd],ebx
    c.put(&[0x0f, 0x85]); let r = rel(&c, rb(TG_NEW, PREF_BASE, dlc)); c.put(&r);   // jne new (a first X: as stock)
    c.put(&[0xff, 0x05]); c.u32(TG_FIXED.as_ptr() as usize);         // inc [TG_FIXED]  (a repeat X: stock dropped it)
    c.put(&[0xe9]); let r = rel(&c, rb(TG_NEW, PREF_BASE, dlc)); c.put(&r);         // jmp new
    let stock = c.n; c.b[j1 - 1] = (stock - j1) as u8;
    c.put(&[0x39, 0x9e, 0xcd, 0x00, 0x00, 0x00]);                    // cmp [esi+0xcd],ebx
    c.put(&[0x0f, 0x85]); let r = rel(&c, rb(TG_NEW, PREF_BASE, dlc)); c.put(&r);   // jne new
    c.put(&[0xe9]); let r = rel(&c, rb(TG_SAME, PREF_BASE, dlc)); c.put(&r);        // jmp same
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    let mut j = [0xe9, 0, 0, 0, 0, 0x90, 0x90, 0x90];
    j[1..5].copy_from_slice(&((code as i32) - (site as i32 + 5)).to_le_bytes());
    let ok = write(site as *mut u8, &j, vprot, fic);
    if ok { TG_ON.store(1, SeqCst); }
    ok
}

// ---------------------------------------------------------------- the box's name text
static mut FT_GROUP: usize = 0;                                     // ActiveGroup
static mut FT_OBJ: usize = 0;                                       // the ZTEXT we set (the item in hand's)
static mut FT_ITEM: usize = 0;                                      // the item it was found for
static mut FT_ORIG: [u8; 64] = [0; 64];                             // its own text
static mut FT_BUF: [u8; 96] = [0; 96];
static mut FT_FRAME: u32 = 0;                                       // frames drawn (fm_draw calls)
static mut FT_FIND_AT: u32 = 0;

unsafe fn ft_name_is(p: usize, s: &[u8]) -> bool {                  // window name (+0x34) == s (s without the 0)
    let nm = u32at(p + 0x34);
    ok(nm, s.len() + 1) && core::slice::from_raw_parts(nm as *const u8, s.len()) == s && *((nm + s.len()) as *const u8) == 0
}

/// The C string at the ZTEXT's text pointer (empty if unreadable).
unsafe fn ft_text(o: usize) -> &'static [u8] {
    let t = u32at(o + 0x10b);
    if !ok(t, 1) { return &[]; }
    let mut n = 0;
    while n < 63 && ((t + n) & 0xfff != 0 || ok(t + n, 1)) && *((t + n) as *const u8) != 0 { n += 1; }   // ok() again only on a new page
    core::slice::from_raw_parts(t as *const u8, n)
}

unsafe fn ft_set(o: usize, s: &[u8]) {
    let b = &mut *core::ptr::addr_of_mut!(FT_BUF);
    let n = s.len().min(b.len() - 1);
    b[..n].copy_from_slice(&s[..n]); b[n] = 0;
    let f: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u8 = core::mem::transmute(u32at(u32at(o) + 0x4e0));
    f(o, b.as_ptr(), 0);
}

/// Our ZTEXT still there: a ZCHAROBJ whose button is shown in the weapon box.
unsafe fn ft_valid(nv: &Nav, o: usize) -> bool {
    if o == 0 || !ok(o, 0x10f) || u32at(o) != rl(nv, VT_CHAROBJ) { return false; }
    let b = u32at(o + 0x44);
    ok(b, 0x48) && u32at(b + 0x44) == FT_GROUP && u32at(b + 0x3c) & SHOWN != 0
}

/// The shown item's ZTEXT in the weapon box (one object-table scan; at most every 8 frames while it isn't there - in
/// frames, not ms: a probe in lockstep drew 60 frames inside one 250 ms wait and the name stayed plain).
unsafe fn ft_find(nv: &Nav) -> usize {
    if FT_FIND_AT != 0 && FT_FRAME.wrapping_sub(FT_FIND_AT) < 8 { return 0; }
    FT_FIND_AT = FT_FRAME | 1;
    if FT_GROUP == 0 || !ok(FT_GROUP, 0x48) || !ft_name_is(FT_GROUP, b"ActiveGroup") {
        FT_GROUP = 0;
        let mut g = 0usize;
        for_objects(nv, &mut |p| {
            if g == 0 && ft_name_is(p, b"ActiveGroup") {
                let par = u32at(p + 0x44);
                if ok(par, 0x48) && ft_name_is(par, b"NEWWeaponDisplay") { g = p; }
            }
        });
        if g == 0 { return 0; }
        FT_GROUP = g;
    }
    let vt = rl(nv, VT_CHAROBJ);
    let mut found = 0usize;
    for_objects(nv, &mut |o| {
        if found == 0 && u32at(o) == vt && ft_valid(nv, o) { found = o; }
    });
    found
}

/// The item's own name back (the text we set, else leave whatever the game put there since).
unsafe fn ft_restore(nv: &Nav) {
    let o = FT_OBJ; FT_OBJ = 0; *dbg(6) = 0;
    if o == 0 || !ok(o, 0x10f) || u32at(o) != rl(nv, VT_CHAROBJ) { return; }
    let orig = &*core::ptr::addr_of!(FT_ORIG);
    let n = orig.iter().position(|&c| c == 0).unwrap_or(0);
    let cur = ft_text(o);
    if cur.len() > n && cur[..n] == orig[..n] && (cur[n..] == *b" (auto)" || cur[n..] == *b" (semi-auto)") { ft_set(o, &orig[..n]); }
}

/// Every frame with an auto-capable gun in hand: its name in the weapon box carries the mode.
unsafe fn ft_update(nv: &Nav, it: usize, mode: u32) {
    if FT_OBJ != 0 && (FT_ITEM != it || !ft_valid(nv, FT_OBJ)) { ft_restore(nv); }
    if FT_OBJ == 0 {
        let o = ft_find(nv);
        if o == 0 { return; }
        // its own name: the text now, without a mode we added before (a restore that couldn't run)
        let mut cur = ft_text(o);
        for sfx in [&b" (auto)"[..], &b" (semi-auto)"[..]] {
            if cur.len() > sfx.len() && cur.ends_with(sfx) { cur = &cur[..cur.len() - sfx.len()]; }
        }
        if cur.is_empty() || cur.len() > 60 { return; }
        let orig = &mut *core::ptr::addr_of_mut!(FT_ORIG);
        orig[..cur.len()].copy_from_slice(cur); orig[cur.len()] = 0;
        FT_OBJ = o; FT_ITEM = it;
    }
    let orig = &*core::ptr::addr_of!(FT_ORIG);
    let n = orig.iter().position(|&c| c == 0).unwrap_or(0);
    let (sfx, id): (&[u8], i32) = if mode == 2 { (b" (auto)", 1) } else { (b" (semi-auto)", 2) };
    let mut want = [0u8; 80];
    want[..n].copy_from_slice(&orig[..n]); want[n..n + sfx.len()].copy_from_slice(sfx);
    let want = &want[..n + sfx.len()];
    *dbg(6) = FT_OBJ as i32; *dbg(7) = FT_GROUP as i32;
    if ft_text(FT_OBJ) != want {                                    // only on a change (X, a new gun, the game reset it)
        ft_set(FT_OBJ, want);
        *dbg(0) += 1; *dbg(5) = id;
    }
}

pub(crate) unsafe fn fm_draw(_g: &Gl, _hdc: usize) {
    if !FM_ON && FM_PLAY.is_none() { return; }                     // the click works with the name text off too
    let nv = match &NAV { Some(n) => n, None => return };
    if TICKS.is_none() { return; }
    FT_FRAME = FT_FRAME.wrapping_add(1);
    let gun = fm_gun(nv);
    let (it, mode, op) = match gun { Some(x) => x, None => { FM_ITEM = 0; *dbg(3) = -1; if FM_ON { ft_restore(nv); } return; } };
    *dbg(1) = it as i32; *dbg(2) = mode as i32; *dbg(3) = op as i32;
    if op < 2 || op > 3 { FM_ITEM = it; if FM_ON { ft_restore(nv); } return; }   // single-shot guns: nothing to toggle
    if it != FM_ITEM || mode != FM_MODE {
        if it == FM_ITEM && FM_MODE != 0xffff_ffff { *dbg(4) += 1; fm_click(); }   // X on the same gun: the click
        FM_ITEM = it; FM_MODE = mode;
    }
    if FM_ON { ft_update(nv, it, mode); }
}
