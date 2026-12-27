//! c47menu: typed cheats (feature `cheats`, default off; c47menu.ini [Cheats] Enabled=1). Spec:
//! tasks/SPEC_DIFFICULTY_AND_PROGRESSION.md "Cheats" (owner 2026-11-30): phrases from the game, spaces optional,
//! case-insensitive, a short on-screen confirmation, phrases to be hidden in the levels as graffiti.
//!
//! WHERE they are typed: in a mission with the Esc pause menu up (the spec's "pause-menu cheat box", without a box).
//! Typed during play the letters are game keys (B = laptop, E / G / Q / R act, V / H / I camera...), so "is it
//! bulletproof" opened the laptop half way; in the pause menu letters do nothing. Key-downs are only watched, never
//! taken. A match queues the engine console command (ZSysCom vtable[14] AddCmdText, what the ~ console does) and shows
//! "Cheat on: ..." / "Cheat off: ..."; toggles remember their state per game session.
//! CH_USED: one bit per cheat used since the level started (the trophies / challenges code reads it: spec "cheats used =
//! no trophies or challenges for that run").
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

static CH_ON: AtomicUsize = AtomicUsize::new(2);              // 2 = ini not read yet
pub(crate) static CH_USED: AtomicUsize = AtomicUsize::new(0);
static CH_DBG: AtomicUsize = AtomicUsize::new(0);              // tests: letters seen | matches << 16 | queued ok << 24
static CH_LAST: AtomicUsize = AtomicUsize::new(0);             // tests: last cheat matched + 1
static mut BUF: [u8; 24] = [0; 24];                            // last letters typed (lowercase), newest at the end
static mut ST: [bool; 16] = [false; 16];                         // toggles: on now
pub(crate) static mut CH_TEXT: [u8; 64] = [0; 64];
pub(crate) const TOAST_CHEAT: usize = 70;

struct Cheat { phrase: &'static [u8], name: &'static [u8], on: &'static [u8], off: &'static [u8] }   // off "" = one-shot
const CHEATS: [Cheat; 9] = [
    Cheat { phrase: b"prodigalson", name: b"Give all", on: b"giveall\0", off: b"" },
    Cheat { phrase: b"isitbulletproof", name: b"God mode", on: b"god 1\0", off: b"god 0\0" },
    Cheat { phrase: b"tobiasrieper", name: b"Invisible", on: b"invisible 1\0", off: b"invisible 0\0" },
    Cheat { phrase: b"sayhello", name: b"Infinite ammo", on: b"infammo\0", off: b"" },
    Cheat { phrase: b"somethingtotakeout", name: b"Turbo x2", on: b"#turbo\0", off: b"#normal\0" },   // the time scale (below)
    Cheat { phrase: b"kimbokastekniv", name: b"Debug mode", on: b"ip_debug 1\0", off: b"ip_debug 0\0" },
    Cheat { phrase: b"gobananas", name: b"Banana pistol", on: b"#banana\0", off: b"#nobanana\0" },   // below
    Cheat { phrase: b"bullettime", name: b"Endless focus", on: b"#slowinf\0", off: b"#slowfin\0" },   // slowmo.rs SM_INF (playtest 035)
    Cheat { phrase: b"needamedic", name: b"Health and armour restored", on: b"#heal\0", off: b"" },   // one-shot refill (below)
];

unsafe fn enabled() -> bool {
    let s = CH_ON.load(SeqCst);
    if s != 2 { return s == 1; }
    let gpi = export(module(b"kernel32.dll"), b"GetPrivateProfileIntA");
    if gpi == 0 { return false; }
    let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
    let on = f(b"Cheats\0".as_ptr(), b"Enabled\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) != 0;
    CH_ON.store(on as usize, SeqCst);
    on
}

/// The engine console: ZSysCom vtable[14] AddCmdText(this, text), cdecl. "#turbo" / "#normal": the time scale
/// ZSysInterface +0x398d (bullet time's float, slowmo.rs) = 2 / 1 - `ip_timemultiplier 2` changed neither it nor the
/// game time per frame (headless check 2026-12-12). Bullet time sets it back to 1 when it ends.
unsafe fn console(text: &[u8]) -> bool {
    if text[0] == b'#' {                                                   // applied by ch_frame
        match text[1] { b'h' => { heal(); return true; }
                        b's' => { crate::slowmo::SM_INF.store((text[5] == b'i') as usize, SeqCst); return true; }
                        b't' => TURBO.store(1, SeqCst), b'b' => BANANA.store(1, SeqCst), b'n' if text[3] == b'b' => BANANA.store(0, SeqCst),
                        _ => TURBO.store(0, SeqCst) }
        BN_NEXT.store(0, SeqCst);
        return true;
    }
    let var = export(module(b"globals.dll"), b"?g_pSysCom@@3PAVZSysCom@@A");
    if var == 0 { return false; }
    let sc = u32at(var);
    if !ok(sc, 4) { return false; }
    let vt = u32at(sc);
    if !ok(vt, 15 * 4) { return false; }
    let f: unsafe extern "C" fn(usize, *const u8) = core::mem::transmute(u32at(vt + 14 * 4));
    f(sc, text.as_ptr());
    true
}

/// "need a medic": health back to full and armour to its full (once; no god mode). Hero +0x3024 health (150 at the start,
/// HitmanDlc 0xc09 = 0x96), +0x3028 armour with its full value at +0x302c (set together when armour is picked up).
unsafe fn heal() {
    let nv = match &NAV { Some(n) => n, None => return };
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3030) { return; }
    let hp = (h + 0x3024) as *mut i32;
    if hp.read_unaligned() <= 0 { return; }                                // dead: nothing to restore
    if hp.read_unaligned() < 150 { hp.write_unaligned(150); }
    let (ar, full) = ((h + 0x3028) as *mut i32, ((h + 0x302c) as *const i32).read_unaligned());
    if full > 1 && full > ar.read_unaligned() { ar.write_unaligned(full); }
}

static TURBO: AtomicUsize = AtomicUsize::new(0);

/// Every frame (game thread, SwapBuffers): Turbo keeps the time scale at 2 while in play - leaving the laptop puts it
/// back to 1, and bullet time (slowmo.rs) owns it while it runs (only a scale of exactly 1 / 2 is touched).
pub(crate) unsafe fn ch_frame() {
    if CH_ON.load(SeqCst) != 1 { return; }
    let nv = match &NAV { Some(n) => n, None => return };
    bn_frame(nv);
    bn_publish();
    if pointer(nv).is_some() { return; }
    let si = u32at(nv.sysi_var);
    if !ok(si, 0x3994) { return; }
    let p = (si + 0x398d) as *mut f32;
    let (now, want) = (p.read_unaligned(), if TURBO.load(SeqCst) != 0 { 2.0f32 } else { 1.0 });
    if now != want && (now == 1.0 || now == 2.0) { p.write_unaligned(want); }
}

/// Window hook (game thread), every message. In a mission with the laptop / a menu up (Esc), letter key-downs are the
/// cheat box: watched AND taken (letters press laptop buttons - 'o' opened Options mid-phrase). Elsewhere never taken.
/// true = taken.
pub(crate) unsafe fn ch_msg(msg: u32, wp: usize, lp: isize) -> bool {
    if !matches!(msg, 0x0100 | 0x0101 | 0x0102) || lp & crate::pad_game::PAD_TAG != 0 { return false; }
    if !(0x41..=0x5a).contains(&wp) && msg != 0x0102 || CONSOLE.load(SeqCst) != 0 || !enabled() { return false; }
    let nv = match &NAV { Some(n) => n, None => return false };
    if pointer(nv).is_none() || sus_hero_ptr(nv) == 0 { return false; }   // the laptop / menus in a mission only
    if crate::window::keys_screen_up() { return false; }                // not where a key is bound or typed (Options...)
    if msg == 0x0102 { return (wp as u8).is_ascii_alphabetic(); }       // their WM_CHAR too
    if msg == 0x0101 || lp & (1 << 30) != 0 { return true; }           // key-up / auto-repeat: taken, not typed
    CH_DBG.fetch_add(1, SeqCst); publish();
    let b = &mut *core::ptr::addr_of_mut!(BUF);
    for i in 0..b.len() - 1 { b[i] = b[i + 1]; }
    b[b.len() - 1] = (wp as u8) | 0x20;
    for (i, c) in CHEATS.iter().enumerate() {
        let n = c.phrase.len();
        if b[b.len() - n..] != *c.phrase { continue; }
        *b = [0; 24];
        let st = &mut *core::ptr::addr_of_mut!(ST);
        let turn_on = c.off.is_empty() || !st[i];
        let queued = console(if turn_on { c.on } else { c.off });
        if !c.off.is_empty() { st[i] = turn_on; }
        if turn_on { CH_USED.fetch_or(1 << i, SeqCst); }
        CH_LAST.store(i + 1, SeqCst);
        CH_DBG.fetch_add((1 << 16) | ((queued as usize) << 24), SeqCst);
        let t = &mut *core::ptr::addr_of_mut!(CH_TEXT);
        *t = [0; 64];
        let mut k = 0;
        for &ch in (if turn_on { &b"Cheat on: "[..] } else { &b"Cheat off: "[..] }).iter().chain(c.name.iter()) { if k < 63 { t[k] = ch; k += 1; } }
        toast(TOAST_CHEAT);
        publish();
        return true;
    }
    true
}

/// Tests, read from memory (a plugin_call between key presses loses the next press): [0] letters seen in the pause
/// menu, [1] matches, [2] commands queued, [3] last cheat matched + 1 | used bits << 8.
#[no_mangle]
pub static mut c47menu_cheat_state: [u32; 4] = [0; 4];
unsafe fn publish() {
    let d = CH_DBG.load(SeqCst);
    c47menu_cheat_state = [(d & 0xffff) as u32, (d >> 16 & 0xff) as u32, (d >> 24) as u32,
                           (CH_LAST.load(SeqCst) | CH_USED.load(SeqCst) << 8) as u32];
}

/// Tests: letters seen | matches << 16 | queued << 24; i = 1: the last cheat matched + 1 | used bits << 8.
#[no_mangle]
pub extern "system" fn c47menu_cheats(i: usize) -> usize {
    if i == 1 { CH_LAST.load(SeqCst) | CH_USED.load(SeqCst) << 8 } else { CH_DBG.load(SeqCst) }
}

// ---------------------------------------------------------------- "go bananas" (owner idea 2026-12-12)
// The Beretta 92 (and its silenced kit) becomes a banana that does no damage. The banana model ships in each mission
// level as the unused item group "RR_Banana" (tools/rr_banana.py: a GunBeretta92 clone whose "Beretta92" mesh got
// mod/assets/models/Banana.glb). On: every Beretta92 / Beretta92Silenced mesh object gets the banana's 7 mesh fields
// (vertex count / data / texture binding / faces - all 7 needed, +0x68 or it wears the gun texture), the slide
// parts get zero vertex / face counts (hidden; firing still animates them harmlessly), and the GunBeretta92* weapon
// objects (the real ones: the Items template's vtable - InventoryList UI objects share the names) get DamageMul 0
// and FarRange 1e6 (beyond FarRange the game deals a flat 0.1). Originals are kept per object and put back on off.
// Re-applied every 2 s (new instances, a level change). Missions without RR_Banana: nothing happens.
static BANANA: AtomicUsize = AtomicUsize::new(0);
static BN_NEXT: AtomicUsize = AtomicUsize::new(0);                 // GetTickCount of the next pass (0 = now)
static BN_DONE: AtomicUsize = AtomicUsize::new(0);                 // tests: objects changed by the last pass | restored << 16
const BN_FIELDS: [usize; 7] = [0x5c, 0x60, 0x64, 0x68, 0x74, 0x78, 0x88];
const BN_MESH: [&[u8]; 2] = [b"Beretta92\0", b"Beretta92Silenced\0"];
const BN_SLIDE: [&[u8]; 4] = [b"Beretta92_Slide\0", b"Beretta92_SlideMatPos_Activate\0", b"Beretta92Silenced_Slide\0",
                              b"Beretta92Silenced_SlideMatPos_Activate\0"];
const BN_GUN: [&[u8]; 2] = [b"GunBeretta92\0", b"GunBeretta92_Silenced\0"];
#[derive(Clone, Copy)]
struct BnObj { o: usize, kind: u8, orig: [u32; 7], set: [u32; 7] }    // kind 0 mesh, 1 slide, 2 weapon (+0x148, +0x14c)
static mut BN_TAB: [BnObj; 96] = [BnObj { o: 0, kind: 0, orig: [0; 7], set: [0; 7] }; 96];
static mut BN_N: usize = 0;

unsafe fn cstr_is(nm: usize, s: &[u8]) -> bool { ok(nm, s.len()) && core::slice::from_raw_parts(nm as *const u8, s.len()) == s }
unsafe fn parent_name_starts(o: usize, s: &[u8]) -> bool {
    let par = u32at(o + 0x44);
    ok(par, 0x48) && ok(u32at(par + 0x34), s.len()) && core::slice::from_raw_parts(u32at(par + 0x34) as *const u8, s.len()) == s
}
unsafe fn bn_offs(kind: u8) -> &'static [usize] { match kind { 0 => &BN_FIELDS, 1 => &[0x5c, 0x74], _ => &[0x148, 0x14c] } }
unsafe fn bn_read(o: usize, kind: u8) -> [u32; 7] {
    let mut v = [0u32; 7];
    for (k, &f) in bn_offs(kind).iter().enumerate() { v[k] = ((o + f) as *const u32).read_unaligned(); }
    v
}
unsafe fn bn_write(o: usize, kind: u8, v: &[u32; 7]) {
    for (k, &f) in bn_offs(kind).iter().enumerate() { ((o + f) as *mut u32).write_unaligned(v[k]); }
}

/// `o` still has a name of its kind's list: a level change frees the objects in BN_TAB, and a slide's `set` (all zeros)
/// matches any zeroed memory that took their place.
unsafe fn bn_named(o: usize, kind: u8) -> bool {
    let l: &[&[u8]] = match kind { 0 => &BN_MESH, 1 => &BN_SLIDE, _ => &BN_GUN };
    let nm = u32at(o + 0x34);
    l.iter().any(|s| cstr_is(nm, s))
}

unsafe fn bn_frame(nv: &Nav) {
    let want = BANANA.load(SeqCst) != 0;
    let tab = &mut *core::ptr::addr_of_mut!(BN_TAB);
    let n = &mut *core::ptr::addr_of_mut!(BN_N);
    if !want && *n == 0 { return; }
    let gtc = export(module(b"kernel32.dll"), b"GetTickCount");
    if gtc == 0 { return; }
    let now = (core::mem::transmute::<usize, unsafe extern "system" fn() -> u32>(gtc))() as usize;
    let next = BN_NEXT.load(SeqCst);
    if next != 0 && now.wrapping_sub(next) > 0x8000_0000 { return; }
    BN_NEXT.store(now.wrapping_add(2000) | 1, SeqCst);
    if !want {                                                     // off: put back what is still ours
        let mut back = 0;
        for e in tab[..*n].iter() {
            let size = if e.kind == 2 { 0x150 } else { 0x8c };
            if ok(e.o, size) && bn_named(e.o, e.kind) && bn_read(e.o, e.kind) == e.set { bn_write(e.o, e.kind, &e.orig); back += 1; }
        }
        *n = 0;
        BN_DONE.store(back << 16, SeqCst);
        return;
    }
    // the banana mesh and the real weapon vtable (the GunBeretta92 template under "Items")
    let (mut ban, mut wvt) = (0usize, 0usize);
    for_objects(nv, &mut |o| {
        let nm = u32at(o + 0x34);
        if ban == 0 && cstr_is(nm, BN_MESH[0]) && parent_name_starts(o, b"RR_Banana") && ok(o, 0x8c) { ban = o; }
        if wvt == 0 && cstr_is(nm, BN_GUN[0]) && parent_name_starts(o, b"Items\0") && ok(o, 0x150) { wvt = u32at(o); }
    });
    if ban == 0 { BN_DONE.store(0, SeqCst); return; }
    let bset = bn_read(ban, 0);
    let mut changed = 0;
    for_objects(nv, &mut |o| {
        if o == ban { return; }
        let nm = u32at(o + 0x34);
        let kind = if BN_MESH.iter().any(|s| cstr_is(nm, s)) { 0u8 }
                   else if BN_SLIDE.iter().any(|s| cstr_is(nm, s)) { 1 }
                   else if wvt != 0 && u32at(o) == wvt && BN_GUN.iter().any(|s| cstr_is(nm, s)) { 2 }
                   else { return };
        if !ok(o, if kind == 2 { 0x150 } else { 0x8c }) { return; }
        let set = match kind { 0 => bset, 1 => [0; 7], _ => { let mut v = [0u32; 7]; v[0] = 1.0e6f32.to_bits(); v } };
        let cur = bn_read(o, kind);
        if cur == set { return; }                                  // already a banana
        match tab[..*n].iter_mut().find(|e| e.o == o) {
            Some(e) => { e.kind = kind; e.orig = cur; e.set = set; } // the old entry is stale (a level change)
            None => { if *n >= tab.len() { return; } tab[*n] = BnObj { o, kind, orig: cur, set }; *n += 1; }
        }
        bn_write(o, kind, &set);
        changed += 1;
    });
    BN_DONE.store(changed, SeqCst);
}

/// Tests: objects changed by the last banana pass | objects restored << 16 | table size << 24.
#[no_mangle]
pub static mut c47menu_banana_state: u32 = 0;
pub(crate) unsafe fn bn_publish() { c47menu_banana_state = (BN_DONE.load(SeqCst) | BN_N << 24) as u32; }
