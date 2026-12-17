//! Feeds the running level's chapter (1..5) to c47gfx for its per-chapter colour grade ("Modern" preset / LevelGrade=1),
//! and whether a menu is up (c47gfx_post_menu: no post pass there): no hero = the main menu (playtest 016), and in a
//! mission the laptop, the Esc pause menu / options and any other screen with the menu pointer (owner, playtest 017:
//! "the colour grade off in ALL menus, the laptop too"); checked every 100 ms, so it switches with the menu.
//! Inert unless c47gfx is loaded and has that mode on (c47gfx_post_count(10) != 0): then, about once a second, it checks
//! whether the hero object is still the same one; a new hero (a level was loaded) triggers one lookup of the level name
//! from the last pushed level scene, else the object names ("<Dir>/C1_2-Facade.zip" -> chapter 1, or a chapter pack name
//! "C4_<Dir>/C4_Sound.zip" -> 4), retried for up to 30 s when nothing is found yet (playtest 032: C3 / C4 were never found).
//! The lookup walks the object table, so it runs at most every 3 s and only until found (once per level load normally) (see tasks/notes/graphics.md:
//! per-second probing made the game crawl under a debugger).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

static mut NEXT: u32 = 0;
static mut LAST_HERO: usize = 0;
static mut TRIES: u32 = 0;
static mut CHAPTER: usize = 0;
static mut SENT: usize = usize::MAX;
static mut SENT_MENU: usize = usize::MAX;
static mut MENU_NEXT: u32 = 0;
static MENU_DBG: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(0);
/// Test export: the menu flag last sent (bit 0) | sends << 8 | checks << 16.
#[no_mangle]
pub extern "system" fn c47menu_menu_flag() -> usize { unsafe { (SENT_MENU & 1) | MENU_DBG.load(core::sync::atomic::Ordering::SeqCst) } }

static CRT_FRAME_FN: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(0);   // 1 = looked up, none
/// SwapBuffers hook (overlay.rs ov_swap), after the overlays: c47gfx's end-of-frame CRT pass (CrtOnHud; playtest 022
/// "the whole HUD goes through the CRT"). The export is looked up once (c47gfx loads before the first frame).
pub(crate) unsafe fn crt_frame() {
    let mut f = CRT_FRAME_FN.load(SeqCst);
    if f == 0 {
        let m = module(b"c47gfx.asi");
        f = if m.is_null() { 1 } else { let e = export(m, b"c47gfx_post_crt_frame"); if e == 0 { 1 } else { e } };
        if m.is_null() { return; }                                   // not loaded (yet): look again next frame
        CRT_FRAME_FN.store(f, SeqCst);
    }
    if f > 1 { (core::mem::transmute::<usize, unsafe extern "system" fn(usize) -> usize>(f))(0); }
}
unsafe fn gfx_call(name: &[u8], a: usize) -> usize {
    let m = module(b"c47gfx.asi");
    if m.is_null() { return 0; }
    // export() wants the bare name (it checks the byte after it is the NUL): the callers' b"...\0" never matched, so
    // the menu flag and the chapter never reached c47gfx (since playtest 016)
    let name = if name.last() == Some(&0) { &name[..name.len() - 1] } else { name };
    let f = export(m, name);
    if f == 0 { return 0; }
    (core::mem::transmute::<usize, unsafe extern "system" fn(usize) -> usize>(f))(a)
}

/// A menu is up: no level (the main menu, its screens), or in a mission the laptop or a screen with the menu pointer.
unsafe fn menu_up(nv: &Nav, h: usize) -> bool { h == 0 || laptop_up() || pointer(nv).is_some() }
static mut LAST_H: usize = 0;

pub(crate) unsafe fn lvl_tick(now: u32) {
    let nv = match &NAV { Some(n) => n, None => return };
    if now.wrapping_sub(MENU_NEXT) >= 100 {
        MENU_NEXT = now;
        if now.wrapping_sub(NEXT) >= 1000 { LAST_H = hero(nv); }      // (the hero lookup: once a second, as before)
        let menu = menu_up(nv, LAST_H) as usize;
        MENU_DBG.fetch_add(1 << 16, core::sync::atomic::Ordering::SeqCst);
        // (sent only once c47gfx is there: loaded after c47menu, the first message was lost and never repeated)
        if menu != SENT_MENU && !module(b"c47gfx.asi").is_null() { SENT_MENU = menu; gfx_call(b"c47gfx_post_menu\0", menu); MENU_DBG.fetch_add(1 << 8, core::sync::atomic::Ordering::SeqCst); }   // menus stay ungraded (016, 017)
    }
    if now.wrapping_sub(NEXT) < 1000 { return; }
    NEXT = now;
    let h = LAST_H;
    if gfx_call(b"c47gfx_post_count\0", 10) == 0 { return; }          // c47gfx absent, or the per-chapter grade is off
    if h == 0 { return; }                                            // menus: keep the last chapter
    if h != LAST_HERO { LAST_HERO = h; TRIES = 0; CHAPTER = 0; }
    // playtest 032 ("no level tints"): the object-name scan alone never found C3_1 or C4_1..C4_3 - their packs have no
    // "<Dir>/C4_1-*.zip" names (only e.g. "C4_ColombianRainForest/C4_Sound.zip") - so Budapest and Colombia always got
    // chapter 0 (the built-in default tones, not grades\c3 / c4.bmp; test_fog_grade). Now: the level scene the engine
    // pushed last first (airport.rs, as playtest.rs since 030), then the level-name scan, then a chapter-only match on a
    // chapter pack name ("C4_<Dir>/C4_*"); retried for 30 s (intro cutscenes).
    if CHAPTER == 0 && TRIES < 30 {
        TRIES += 1;
        let mut lvl = [0u8; 24];
        let mut found = false;
        if let Some(l) = crate::playtest::level_from_scene() { lvl = l; found = true; }
        if !found && TRIES % 3 == 1 {                                  // the object walk: every 3 s at most
            for_objects(nv, &mut |p| {
                if found { return; }
                let nm = u32at(p + 0x34);
                if nm > 0x10000 && nm < 0x7fff_0000 && level_from(nm, &mut lvl) { found = true; }
            });
        }
        let mut ch_only = 0usize;
        if !found && TRIES % 3 == 1 {
            for_objects(nv, &mut |p| {
                if ch_only != 0 { return; }
                let nm = u32at(p + 0x34);
                if nm > 0x10000 && nm < 0x7fff_0000 { ch_only = chapter_from(nm); }
            });
        }
        if found && lvl[1].is_ascii_digit() { CHAPTER = (lvl[1] - b'0') as usize; }
        else if ch_only != 0 { CHAPTER = ch_only; }
        // playtest 030: C2_1's far haze is black (its far skyline is black; the grey-blue haze washed the rest out)
        if found { gfx_call(b"c47gfx_post_haze_black\0", (&lvl[..4] == b"C2_1") as usize); }
    }
    if CHAPTER != SENT { SENT = CHAPTER; gfx_call(b"c47gfx_post_level\0", CHAPTER); }
}

/// "C4_ColombianRainForest/C4_Sound.zip" -> 4: a chapter folder "C<d>_..." then "/C<d>_" with the same digit; else 0.
unsafe fn chapter_from(nm: usize) -> usize {
    if !ok(nm, 40) { return 0; }
    let c = |k: usize| *((nm + k) as *const u8);
    if !(c(0) == b'C' && (b'1'..=b'5').contains(&c(1)) && c(2) == b'_') { return 0; }
    let mut i = 3usize;
    while i < 36 && c(i) != b'/' { if c(i) == 0 { return 0; } i += 1; }
    if c(i) == b'/' && c(i + 1) == b'C' && c(i + 2) == c(1) && c(i + 3) == b'_' { (c(1) - b'0') as usize } else { 0 }
}

// ---------------------------------------------------------------- colour grade debug keys (playtest 021)
// Owner: "colour grade debug toggle on/off in game + in-game intensity adjust". [Menu] GradeToggleKey (118 = F7):
// the grade on / off; Ctrl + it: LevelGrade (the chapter's own grade) on / off. GradeStrengthKey (119 = F8):
// strength +10 %, Shift + it: -10 % (0..200, GradeStrength's scale; playtest 032: above 100 pushes past the grade). Each press shows the state for 1.5 s. Nothing
// is saved: the ini's ColorGrade / GradeStrength / LevelGrade are back at the next start. 0 = off. Needs c47gfx
// (OpenGL); without it the keys go on to the game. Ctrl + GradeStrengthKey (Ctrl+F8): the CRT filter experiment, next
// preset (Off -> Clean monitor -> Arcade -> Old TV -> Off; c47gfx CRT=, not saved either).
pub(crate) static GRADE_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static GRADE_STR_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) const TOAST_GRADE: usize = 60;
pub(crate) static mut GRADE_TEXT: [u8; 64] = [0; 64];
/// Window hook, a first key-down outside the console: true = a grade key (taken).
pub(crate) unsafe fn grade_key(wp: usize) -> bool {
    if wp == 0 || module(b"c47gfx.asi").is_null() { return false; }
    let ctrl = *(core::ptr::addr_of!(crate::keys::c47menu_keys) as *const u32).add(3) != 0;
    let shift = crate::window::SHIFT_DOWN.load(SeqCst) != 0;
    let cmd = if wp == GRADE_KEY.load(SeqCst) { if ctrl { 4 } else { 1 } }
              else if wp == GRADE_STR_KEY.load(SeqCst) { if ctrl { 9 } else if shift { 3 } else { 2 } }
              else { return false };
    if cmd == 9 { crt_text(gfx_call(b"c47gfx_post_crt_cycle\0", 1)); toast(TOAST_GRADE); return true; }
    let s = gfx_call(b"c47gfx_post_grade\0", cmd);
    grade_text(s);
    toast(TOAST_GRADE);
    true
}
/// "CRT: Arcade" from c47gfx_post_crt_cycle's answer.
unsafe fn crt_text(n: usize) {
    let t = &mut *core::ptr::addr_of_mut!(GRADE_TEXT);
    let s: &[u8] = match n { 1 => b"CRT: Clean monitor", 2 => b"CRT: Arcade", 3 => b"CRT: Old TV", _ => b"CRT: off" };
    t[..s.len()].copy_from_slice(s); t[s.len()] = 0;
}
/// Test export: the CRT key (cmd 1 = next preset, 0 = read) with its text; returns the preset in use.
#[no_mangle]
pub extern "system" fn c47menu_crt(cmd: usize) -> usize {
    unsafe { let n = gfx_call(b"c47gfx_post_crt_cycle\0", cmd); if cmd != 0 { crt_text(n); toast(TOAST_GRADE); } n }
}
/// "Colour grade ON  70 %  (chapter grade)" from c47gfx_post_grade's answer.
unsafe fn grade_text(s: usize) {
    let t = &mut *core::ptr::addr_of_mut!(GRADE_TEXT);
    let mut n = 0usize;
    let mut put = |b: &[u8]| { for &c in b { if n < 62 { t[n] = c; n += 1; } } };
    put(if s & 1 != 0 { b"Colour grade ON  " } else { b"Colour grade OFF  " });
    let k = (s >> 8) & 0xff;
    if k >= 100 { put(&[b'0' + (k / 100) as u8, b'0' + (k / 10 % 10) as u8, b'0' + (k % 10) as u8]); } else if k >= 10 { put(&[b'0' + (k / 10) as u8, b'0' + (k % 10) as u8]); } else { put(&[b'0' + k as u8]); }
    put(b" %  ");
    put(if (s >> 16) & 1 != 0 { b"(chapter grade)" } else { b"(one grade)" });
    t[n] = 0;
}
/// Test export: press a grade key's action (cmd as c47gfx_post_grade; 0 = read) and show its text; returns the state.
#[no_mangle]
pub extern "system" fn c47menu_grade(cmd: usize) -> usize {
    unsafe { let s = gfx_call(b"c47gfx_post_grade\0", cmd); if cmd != 0 { grade_text(s); toast(TOAST_GRADE); } s }
}
