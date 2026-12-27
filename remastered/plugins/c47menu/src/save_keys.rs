//! c47menu: an F5 / F9 never vanishes without a word (12-25; the silent places are listed in tasks/notes/save-key-words.md).
//! - Pressed while a restart / load still runs, or while the input lock waits for its unlock marker (load_lock.rs): the
//!   key is remembered and carried out as soon as the game is free, if that is within KW_MS. Later than that: a line
//!   ("Not saved - ..."), shown once the loading curtain is down.
//! - An F9 pressed while a SAVE is being loaded asks for what is already happening: no second load (Q58: "an F9 loaded
//!   once more" was a bug report), and the loaded save is the answer.
//! - An F5 also waits for the load's last look at 47's items (saves.rs items_due, 1.5 s after the load, longer if it has
//!   to look again), however long that takes: a save before it holds a 47 not yet put right, and overwrote the very
//!   list that look reads. ini [Saves] SaveAfterItems=1 (0 = as before, MUTATE).
//! - Dropped, never carried out late: another key of ours (F6, Esc, Enter, Backspace, the restart key) or a newer F5 / F9
//!   since, 47 dead, another mission.
//! - A key made after the unlock is the player's own again, marker or not: it passes the lock.
//! ini [Saves] KeyWords=1 (0 = as before, all of it - the MUTATE switch).
#![allow(unused_imports)]
use crate::*;
use crate::saves::{sv_pure, SV_LOADING, SV_PEND};
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static KW_ON: AtomicUsize = AtomicUsize::new(1);
const KW_MS: u32 = 2_000;
const STAY_MS: u32 = 20_000;                                // an F5 waiting for the items check (15 s at most): never longer, wherever 47 is by then
pub(crate) const SAVE: usize = 1; pub(crate) const LOAD: usize = 2;
static KW: AtomicUsize = AtomicUsize::new(0);               // the remembered key: its tick & !3 | SAVE / LOAD; 0 = none
static KW_STAY: AtomicUsize = AtomicUsize::new(0);          // this press (its KW value) waits for the items: it does not grow too old
static KW_LEVEL: AtomicUsize = AtomicUsize::new(0);         // the mission it was pressed in
static KW_POSTED: AtomicUsize = AtomicUsize::new(0);        // WM_SV 15 is on its way: tick | 1 (after 1 s: lost, posted again)
static KW_WAS_LOAD: AtomicUsize = AtomicUsize::new(0);      // what ran last was a load (not a plain restart)
static KW_LATE: AtomicUsize = AtomicUsize::new(0);          // SAVE / LOAD: its line still to be shown
pub(crate) static KW_HERE: AtomicUsize = AtomicUsize::new(0);   // level_print of the mission in play (saves.rs, game thread)
// tests: remembered, carried out, too late, dropped, same wish (F9 during a load), passed the pending unlock
static KW_N: [AtomicUsize; 6] = [const { AtomicUsize::new(0) }; 6];
#[no_mangle]
pub extern "system" fn c47menu_sv_kw(i: usize) -> usize {
    if i == 100 { KW_POSTED.store(crate::saves::sv_now() as usize | 1, SeqCst); }     // tests: a WM_SV 15 that got lost
    if i < 6 { KW_N[i].load(SeqCst) } else { KW.load(SeqCst) & 3 } }
fn count(i: usize) { KW_N[i].fetch_add(1, SeqCst); }

fn on() -> bool { KW_ON.load(SeqCst) != 0 }
/// A save is being loaded (also in the hand-over between F9 and the load's start).
fn save_loading() -> bool {
    crate::saves::SV_PLACING.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 || SV_PEND.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || crate::load_lock::lk_bridged()
}

/// The remembered key is off. A lost F5 always gets its line: nobody may trust a save that is not there.
fn drop_it(line: bool) -> bool {
    let k = KW.swap(0, SeqCst) & 3;
    if k == 0 { return false; }
    if k == SAVE || line { KW_LATE.store(k, SeqCst); }
    count(3); true
}
/// Game thread: an F5 (`save`) / F9 is carried out: an older one's line is no longer news. An F5 still waiting when an
/// F9 comes is lost: its line.
pub(crate) fn kw_done(save: bool) { KW_LATE.store(0, SeqCst); if save { KW.store(0, SeqCst); } else { drop_it(false); } }

/// Game thread: `key` was pressed while the game was busy.
pub(crate) fn kw_note(key: usize) {
    if !on() { return; }
    // the newer key counts (a line about a lost F5 stays, unless this is another F5)
    if KW_LATE.load(SeqCst) == key { KW_LATE.store(0, SeqCst); }
    if KW.load(SeqCst) & 3 == key { KW.store(0, SeqCst); } else { drop_it(false); }
    let running = save_loading() || RS_STATE.load(SeqCst) != 0;
    if key == LOAD && if running { save_loading() } else { KW_WAS_LOAD.load(SeqCst) != 0 } {
        count(4); return;
    }
    KW_LEVEL.store(KW_HERE.load(SeqCst), SeqCst);
    KW.store(crate::saves::sv_now() as usize & !3 | key, SeqCst); count(0);
}
/// Game thread: any key down of the player's, swallowed by the lock or not. One of ours in between = the remembered
/// F5 / F9 is not carried out any more.
pub(crate) fn kw_other(wp: usize) {
    if KW.load(SeqCst) == 0 { return; }
    let ours = matches!(wp, 0x1b | 0x0d | 0x08) || (wp != 0 && (wp == crate::saves::SV_KEY.load(SeqCst) || wp == RS_KEY.load(SeqCst)));
    if ours { drop_it(false); }
}
/// Game thread: the lock is about to swallow a key down of the player's. `unlocked_at` = the unlock whose marker is
/// still on its way (no load runs), else None. true = made after that unlock: let it through.
pub(crate) unsafe fn kw_locked(h: usize, wp: usize, lp: isize, unlocked_at: Option<u32>) -> bool {
    if !on() || lp & (1 << 30) != 0 || wp == 0 { return false; }
    let save = wp == CK_SAVE_KEY.load(SeqCst); let load = wp == CK_LOAD_KEY.load(SeqCst);
    if !save && !load { kw_other(wp); return false; }
    if let Some(at) = unlocked_at {
        let f = export(module(b"user32.dll"), b"GetMessageTime");
        if f != 0 {
            let f: unsafe extern "system" fn() -> i32 = core::mem::transmute(f);
            if sv_pure::waited_over(f() as u32, at, 50) { count(5); return true; }
        }
    }
    crate::saves::sv_hwnd_note(h);
    kw_note(if save { SAVE } else { LOAD });
    false
}
/// Worker, every tick.
pub(crate) unsafe fn kw_tick(t: u32, hw: usize) {
    if save_loading() { KW_WAS_LOAD.store(1, SeqCst); } else if RS_STATE.load(SeqCst) != 0 || crate::laptop::laptop_up() { KW_WAS_LOAD.store(0, SeqCst); }   // (the quick restart by QuitLevel leaves RS_STATE 0, but goes through the briefing)
    let k = KW.load(SeqCst);
    if k != 0 {
        let free = hw != 0 && !save_loading() && RS_STATE.load(SeqCst) == 0 && !crate::load_lock::lk_holds();
        let stay = free && KW_STAY.load(SeqCst) == k;           // (a new load in between, a respawn: its age counts again)
        if free && k & 3 == SAVE && crate::saves::items_due() {
            // the game is the player's again, only the load's items check is still due
            if !stay && !sv_pure::waited_over(t, (k & !3) as u32, KW_MS) { KW_STAY.store(k, SeqCst); }
        } else if sv_pure::waited_over(t, (k & !3) as u32, if stay { STAY_MS } else { KW_MS }) {
            // (only this very press: the game thread may have put a newer one there)
            if KW.compare_exchange(k, 0, SeqCst, SeqCst).is_ok() { KW_LATE.store(k & 3, SeqCst); count(2); }
        } else if free {
            let at = KW_POSTED.load(SeqCst);
            if at == 0 || sv_pure::waited_over(t, at as u32, 1_000) {
                KW_POSTED.store(t as usize | 1, SeqCst);
                if let Some(nv) = &NAV { if let Some(p) = nv.post { p(hw, WM_SV, 15, 0); } }
            }
        }
    }
    let late = KW_LATE.load(SeqCst);
    // (not while anything still runs: between the key and the curtain the line came and went unseen, 12-26)
    if late != 0 && !save_loading() && RS_STATE.load(SeqCst) == 0 && !crate::loadscreen::ls_active() && !crate::saves::sv_msg_showing(t) && KW_LATE.swap(0, SeqCst) != 0 {
        crate::saves::sv_say_late(late);
    }
}
/// Game thread (WM_SV 15): the game was free when the worker looked. The key to carry out now, 0 = none.
/// The key is taken out here (swap), so a message that was only slow and was sent again finds nothing: one key, one act.
/// `alive`: None = no 47 yet (a restart still on its way): the key stays remembered until it is too old.
pub(crate) unsafe fn kw_take(level: usize, alive: Option<bool>) -> usize {
    KW_POSTED.store(0, SeqCst);
    if save_loading() || RS_STATE.load(SeqCst) != 0 { return 0; }           // busy again: it stays remembered (or grows too old)
    if KW.load(SeqCst) & 3 == SAVE && crate::saves::items_due() { return 0; }
    let alive = match alive { Some(a) => a, None => return 0 };
    if KW.load(SeqCst) == 0 { return 0; }
    if !alive { KW.store(0, SeqCst); count(3); return 0; }     // dead: the death screen has its own lines
    if !sv_pure::wish_stands(true, KW_LEVEL.load(SeqCst), level) { drop_it(true); return 0; }
    let key = KW.swap(0, SeqCst) & 3;                        // (0: the worker just found it too old)
    if key != 0 { count(1); }
    key
}
