//! c47menu: "Esc to skip" prompt in in-level cutscenes (playtest 006 owner note: "Any button during a cutscene: a small
//! prompt 'Esc to skip' pops up"). What Esc does is the engine's own (CutSequence.cpp: a FullScreen sequence enables the
//! action DropCutSequence, default VK_ESCAPE, and ends the sequence unless the list's MustFinish is set - rr_skip_cutscene.py
//! clears it for the C1_4 ones); this only tells the player.
//! A stub on the sequence's per-frame update (vtable slot 0xfecb7b0 -> 0xfe13820, fastcall, ecx = the sequence; byte
//! [this+0x7c] != 0 = it is running) counts the frames of a running sequence. "Playing" = the count moved within the last
//! 300 ms. Any key / mouse button / controller button while it plays shows the prompt for 4 s; the key named is the one
//! Hitman.cfg maps to DropCutSequence (Esc when it has no entry). Not shown for movies (the intro / mission videos).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const VT_CUTSEQ_UPDATE: usize = 0x0fec_b7b0;
const CUTSEQ_UPDATE: usize = 0x0fe1_3820;
pub(crate) static CS_CNT: AtomicUsize = AtomicUsize::new(0);                 // frames of running sequences
static CS_MUST: AtomicUsize = AtomicUsize::new(0);                          // MustFinish of the sequence updated last (1 = Esc does nothing)
static CS_SEEN_CNT: AtomicUsize = AtomicUsize::new(0);
static CS_SEEN_AT: AtomicUsize = AtomicUsize::new(0);                        // GetTickCount when CS_CNT last moved
static CS_UNTIL: AtomicUsize = AtomicUsize::new(0);                          // the prompt shows until
static CS_KEY: AtomicUsize = AtomicUsize::new(0x1_001b);                     // DropCutSequence: vk | scan code << 16 (Esc)
static CS_SHOWN: AtomicUsize = AtomicUsize::new(0);                          // tests: frames the prompt was wanted
static CS_PRESS_AT: AtomicUsize = AtomicUsize::new(0);                       // a press when no cutscene was seen yet (min 1)
static mut CS_TXT: [u8; 32] = [0; 32];
static mut CS_TXT_PAD: [u8; 32] = [0; 32];

/// Worker, at start: the stub on the update slot, the key's name.
pub(crate) unsafe fn cs_init(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect) {
    cs_key_init();
    cs_hook(mem, dlc, vprot);
}
/// The DropCutSequence key and the prompt's text (also mouse_turn.rs cfg_reload, after a rebind on the stock list).
pub(crate) unsafe fn cs_key_init() {
    let sc = cfg_scan(b"\"DropCutSequence\"");
    let mut name = [0u8; 12];
    let mut vk = 0x1b;
    if sc > 1 {
        let mv = export(module(b"user32.dll"), b"MapVirtualKeyA");
        if mv != 0 { vk = (core::mem::transmute::<usize, unsafe extern "system" fn(u32, u32) -> u32>(mv))(sc as u32 & 0xff, 1) as usize; }
    }
    vk_name(if vk == 0 { 0x1b } else { vk }, &mut name);
    if sc > 1 && vk != 0 { CS_KEY.store(vk | (sc & 0xff) << 16, SeqCst); }
    if name[0] == b'-' || name[0] == 0 { name = *b"Esc\0\0\0\0\0\0\0\0\0"; }
    if vk == 0x1b { name = *b"Esc\0\0\0\0\0\0\0\0\0"; }
    let n = name.iter().position(|&c| c == 0).unwrap_or(12);
    let (t, p) = (&mut *core::ptr::addr_of_mut!(CS_TXT), &mut *core::ptr::addr_of_mut!(CS_TXT_PAD));
    t[..n].copy_from_slice(&name[..n]); t[n..n + 9].copy_from_slice(b" to skip\0");
    p[..n].copy_from_slice(&name[..n]); p[n..n + 15].copy_from_slice(b" / Start to skip\0"[..15].as_ref());
    p[n + 15] = 0;
}
unsafe fn cs_hook(mem: *mut u8, dlc: usize, vprot: FnVirtualProtect) {
    if mem.is_null() { return; }
    let slot = rb(VT_CUTSEQ_UPDATE, PREF_BASE, dlc) as *mut u32;
    let orig = rb(CUTSEQ_UPDATE, PREF_BASE, dlc);
    if slot.read_unaligned() as usize != orig { return; }
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x80, 0x79, 0x7c, 0x00]);                                // cmp byte [ecx+0x7c],0   (running?)
    c.put(&[0x74, 0x11]);                                            // je orig (over the store + inc)
    c.put(&[0x50]);                                                  // push eax
    c.put(&[0x0f, 0xb6, 0x41, 0x5e]);                                // movzx eax, byte [ecx+0x5e]   (MustFinish)
    c.put(&[0xa3]); c.u32(CS_MUST.as_ptr() as usize);                // mov [CS_MUST], eax
    c.put(&[0x58]);                                                  // pop eax
    c.put(&[0xff, 0x05]); c.u32(CS_CNT.as_ptr() as usize);           // inc dword [CS_CNT]
    c.put(&[0xe9]); let at = mem as usize + c.n; c.u32(0);           // orig: jmp original
    let rel = (orig as i32).wrapping_sub((at + 4) as i32);
    c.b[c.n - 4..c.n].copy_from_slice(&rel.to_le_bytes());
    for i in 0..c.n { *mem.add(i) = c.b[i]; }
    write(slot as *mut u8, &(mem as u32).to_le_bytes(), vprot, 0);
}

/// A load (checkpoint.rs, waiting for the fresh mission): a skippable in-level cutscene plays (C5_1's intro played
/// over the restored mission, input blocked, and could move people after the replay) -> press DropCutSequence.
/// Returns whether one plays (skippable or not: must-finish ones are left alone, the caller just knows).
/// The key goes down now and up on a later call >= 150 ms on (cs_skip_release): the sequence polls the key state,
/// a down + up posted together was never seen (36 presses, the intro ran to its end).
pub(crate) unsafe fn cs_skip_for_load(h: usize) -> (bool, bool) {
    if !cs_playing() { return (false, false); }
    if CS_MUST.load(SeqCst) & 0xff != 0 { return (true, false); }
    let k = CS_KEY.load(SeqCst);
    if let (Some(nv), Some(t)) = (&NAV, TICKS) {
        let _ = nv; crate::load_lock::lk_post(h, 0x0100, k & 0xffff, (1 | ((k >> 16) & 0xff) << 16) as isize);
        CS_UP_AT.store(t().wrapping_add(150) as usize | 1, SeqCst);
    }
    (true, true)
}
static CS_UP_AT: AtomicUsize = AtomicUsize::new(0);
/// Worker, every tick of a load: the skip key's release once its time came.
pub(crate) unsafe fn cs_skip_release(h: usize) {
    let at = CS_UP_AT.load(SeqCst);
    if at == 0 { return; }
    let (Some(nv), Some(t)) = (&NAV, TICKS) else { return };
    if t().wrapping_sub(at as u32) >= 0x8000_0000 { return; }
    let k = CS_KEY.load(SeqCst);
    let _ = nv; crate::load_lock::lk_post(h, 0x0101, k & 0xffff, (1 | ((k >> 16) & 0xff) << 16 | 3 << 30) as isize);
    CS_UP_AT.store(0, SeqCst);
}

/// Is an in-level cutscene playing now (its frame count moved in the last 300 ms)?
pub(crate) unsafe fn cs_playing() -> bool {
    let Some(t) = TICKS else { return false };
    let now = t();
    let c = CS_CNT.load(SeqCst);
    if c != CS_SEEN_CNT.swap(c, SeqCst) { CS_SEEN_AT.store(now as usize, SeqCst); }
    c != 0 && now.wrapping_sub(CS_SEEN_AT.load(SeqCst) as u32) < 300
}

/// A key / mouse button / controller button was pressed: show the prompt if a cutscene plays.
/// Playtest 007: "no tooltip on the first press" - a press just before the sequence's first frame (or while the scene
/// around it is still starting) was lost; it is remembered for 2 s and shows the prompt as soon as a sequence plays.
pub(crate) unsafe fn cs_press() {
    let Some(t) = TICKS else { return };
    // a must-finish sequence (C1_2 PlaceBomb / CarArrival, C1_4 PoisonZun ...): Esc does nothing there, so no prompt
    // (playtest 007: the bomb-placing cutscene looked skippable)
    if CS_CNT.load(SeqCst) != 0 && CS_MUST.load(SeqCst) & 0xff != 0 { return; }
    let now = t();
    if CS_CNT.load(SeqCst) != 0 && cs_playing() { CS_UNTIL.store(now.wrapping_add(4000) as usize, SeqCst); }
    else { CS_PRESS_AT.store(now.max(1) as usize, SeqCst); }
}

/// Is this text the cutscene prompt (drawn bottom left)?
pub(crate) fn cs_is(t: &[u8]) -> bool {
    let p = t.as_ptr() as usize;
    p == core::ptr::addr_of!(CS_TXT) as usize || p == core::ptr::addr_of!(CS_TXT_PAD) as usize
}

/// The prompt text now (zero-terminated), if it is up.
pub(crate) unsafe fn cs_text() -> Option<&'static [u8]> {
    let t = TICKS?;
    let pa = CS_PRESS_AT.load(SeqCst);
    if pa != 0 {                                                     // a press came before the sequence did
        let age = t().wrapping_sub(pa as u32);
        if age > 2000 { CS_PRESS_AT.store(0, SeqCst); }
        else if CS_CNT.load(SeqCst) != 0 && cs_playing() { CS_PRESS_AT.store(0, SeqCst); CS_UNTIL.store(t().wrapping_add(4000) as usize, SeqCst); }
    }
    if CS_UNTIL.load(SeqCst) == 0 { return None; }
    if t().wrapping_sub(CS_UNTIL.load(SeqCst) as u32) < 0x8000_0000 || !cs_playing() { CS_UNTIL.store(0, SeqCst); return None; }
    CS_SHOWN.fetch_add(1, SeqCst);
    Some(if PAD_USED.load(SeqCst) != 0 { &*core::ptr::addr_of!(CS_TXT_PAD) } else { &*core::ptr::addr_of!(CS_TXT) })
}

/// Test export: frames of running sequences counted | prompt frames drawn << 16.
#[no_mangle]
pub extern "system" fn c47menu_cutscene() -> usize { CS_CNT.load(SeqCst) & 0xffff | (CS_SHOWN.load(SeqCst) & 0xffff) << 16 }
/// Test export: MustFinish of the sequence updated last (1 = not skippable).
#[no_mangle]
pub extern "system" fn c47menu_cutscene_must() -> usize { CS_MUST.load(SeqCst) & 0xff }
/// Test export: the same as a key press while it plays (the window hook calls cs_press).
#[no_mangle]
pub extern "system" fn c47menu_cutscene_press() -> usize { unsafe { cs_press(); cs_playing() as usize } }
