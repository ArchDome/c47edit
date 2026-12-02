//! Feeds the running level's chapter (1..5) to c47gfx for its per-chapter colour grade ("Modern" preset / LevelGrade=1).
//! Inert unless c47gfx is loaded and has that mode on (c47gfx_post_count(10) != 0): then, about once a second, it checks
//! whether the hero object is still the same one; a new hero (a level was loaded) triggers one lookup of the level name
//! from the object names ("<Dir>/C1_2-Facade.zip" -> chapter 1), retried a few times when nothing is found yet.
//! The lookup walks the object table, so it runs once per level load, never every second (see tasks/notes/graphics.md:
//! per-second probing made the game crawl under a debugger).
use crate::*;

static mut NEXT: u32 = 0;
static mut LAST_HERO: usize = 0;
static mut TRIES: u32 = 0;
static mut CHAPTER: usize = 0;
static mut SENT: usize = usize::MAX;

unsafe fn gfx_call(name: &[u8], a: usize) -> usize {
    let m = module(b"c47gfx.asi");
    if m.is_null() { return 0; }
    let f = export(m, name);
    if f == 0 { return 0; }
    (core::mem::transmute::<usize, unsafe extern "system" fn(usize) -> usize>(f))(a)
}

pub(crate) unsafe fn lvl_tick(now: u32) {
    if now.wrapping_sub(NEXT) < 1000 { return; }
    NEXT = now;
    let nv = match &NAV { Some(n) => n, None => return };
    if gfx_call(b"c47gfx_post_count\0", 10) == 0 { return; }          // c47gfx absent, or the per-chapter grade is off
    let h = hero(nv);
    if h == 0 { return; }                                            // menus: keep the last chapter
    if h != LAST_HERO { LAST_HERO = h; TRIES = 0; CHAPTER = 0; }
    if CHAPTER == 0 && TRIES < 4 {
        TRIES += 1;
        let mut lvl = [0u8; 24];
        let mut found = false;
        for_objects(nv, &mut |p| {
            if found { return; }
            let nm = u32at(p + 0x34);
            if nm > 0x10000 && nm < 0x7fff_0000 && level_from(nm, &mut lvl) { found = true; }
        });
        if found && lvl[1].is_ascii_digit() { CHAPTER = (lvl[1] - b'0') as usize; }
    }
    if CHAPTER != SENT { SENT = CHAPTER; gfx_call(b"c47gfx_post_level\0", CHAPTER); }
}
