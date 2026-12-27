//! c47menu: key hints in the context menu / ACTION panel texts (playtest 005: "Drag (B)", "Take clothes (T)" from
//! the current binds; 007: they follow a rebind in Options > Mouse & Keyboard).
//!
//! The menu's entry texts are the level locale's: the nodes /AllLevels/Actions/TakeClothes and .../Drag are
//! {char*, length, 0x1f} with the chars in a pooled 48-byte block whose string header is 0x40000021 + 5 zero bytes
//! (room for 0x21 = 33 bytes; scratch/ctx_text_probe3.py, probe4.py). An action copies its text from there when it is
//! made - a body's "Take clothes" / "Drag" when the character dies - so the texts are rewritten in place once per
//! level, as soon as the mission's CUI shows up (the locale is loaded by then, nobody has died yet): new chars (fits the
//! block: <= 32), then the node's length. Found by the English text (other languages: no hint). The scan reads with
//! ReadProcessMemory on this process (a region freed meanwhile fails the read, never faults) over committed private
//! read-write regions; the writes go the same way. Where each text and node are is kept (KH_SLOT), so a rebind
//! (KH_GEN, bumped by options.rs) rewrites them at once, no scan - checked first: the chars still start with the
//! plain text and the node still points at them with the length last written. Bodies already dead keep the text they
//! copied. Keys: TakeClothesKey (T), DragKey (B); names from options.rs vk_name ("Ctrl", "F1", "Num 4", ...); no key
//! = the plain text. ini [Menu] KeyHints=1 (0 = off).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static KH_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static KH_GEN: AtomicUsize = AtomicUsize::new(0);        // bumped when a hinted key changes
static KH_GEN_DONE: AtomicUsize = AtomicUsize::new(0);
static KH_CUI: AtomicUsize = AtomicUsize::new(0);           // the CUI the texts were done for
static KH_AT: AtomicUsize = AtomicUsize::new(0);
static KH_TRIES: AtomicUsize = AtomicUsize::new(0);
static KH_DONE: AtomicUsize = AtomicUsize::new(0);          // test export: texts rewritten (total) | scans << 16
type FnVQ = unsafe extern "system" fn(usize, *mut [usize; 7], usize) -> usize;
type FnRPM = unsafe extern "system" fn(isize, usize, *mut u8, usize, *mut usize) -> i32;
type FnWPM = unsafe extern "system" fn(isize, usize, *const u8, usize, *mut usize) -> i32;
static mut VQ: usize = 0;
static mut RPM: usize = 0;
static mut WPM: usize = 0;
const CHUNK: usize = 0x10000;
static mut BUF: [u8; CHUNK + 64] = [0; CHUNK + 64];
const HDR: [u8; 9] = [0x21, 0, 0, 0x40, 0, 0, 0, 0, 0];
const NJ: usize = 2;
const BASES: [&[u8]; NJ] = [b"Take clothes", b"Drag"];
// per text, every copy: (chars address, node address, length last written); 0 = not found (yet) in this level.
// 2026-12-20 (test_take_clothes): C1_2 holds TWO pooled "Take clothes" blocks, each with its node, before anybody dies
// (scratch take_scan.py: 0x026d55a5 and 0x026ec0cd); the scan used to stop at the first, and the body's action copied
// its text from the second - the entry read "Take clothes" while c47menu_hint_text said "Take clothes (T)". Which copy
// came first depended on the memory layout. Now every copy (up to NC) is rewritten.
const NC: usize = 4;
static mut KH_SLOT: [[(usize, usize, usize); NC]; NJ] = [[(0, 0, 0); NC]; NJ];

// playtest 035: the mission-failed info text is the locale's "Mission failed\r\nPress SHIFT+ESCAPE to restart", but the mod
// turns Shift+Esc off (window.rs) - the restart is QuickRestartKey pressed twice (restart.rs, rebindable in Options).
// The text is rewritten the same way as the hints (its pooled block's header byte 0 is the room, >= its length):
// "Mission failed\r\nPress F11 twice to restart", or "Mission failed" alone with no restart key.
const MF_OLD: &[u8] = b"Mission failed\nPress SHIFT+ESCAPE to restart";   // in memory the locale line break is \n alone
const MF_BASE: &[u8] = b"Mission failed";
static mut MF_SLOT: (usize, usize, usize, usize) = (0, 0, 0, 0);    // chars, node, length last written, room

unsafe fn mf_text(out: &mut [u8; 64], room: usize) -> usize {
    *out = [0; 64];
    out[..MF_BASE.len()].copy_from_slice(MF_BASE);
    let vk = RS_KEY.load(SeqCst);
    if vk == 0 { return MF_BASE.len(); }
    let mut nm = [0u8; 12]; vk_name(vk, &mut nm);
    let n = nm.iter().position(|&c| c == 0).unwrap_or(12);
    let (a, b) = (&b"\nPress "[..], &b" twice to restart"[..]);
    let total = MF_BASE.len() + a.len() + n + b.len();
    if n == 0 || total > room || total > 63 { return MF_BASE.len(); }
    let mut p = MF_BASE.len();
    out[p..p + a.len()].copy_from_slice(a); p += a.len();
    out[p..p + n].copy_from_slice(&nm[..n]); p += n;
    out[p..p + b.len()].copy_from_slice(b); p + b.len()
}
unsafe fn mf_write() -> bool {
    let (t, node, _, room) = MF_SLOT;
    let mut s = [0u8; 64]; let m = mf_text(&mut s, room);
    let len = (m as u32).to_le_bytes();
    if wr(t, s.as_ptr(), m + 1) && wr(node + 4, len.as_ptr(), 4) { MF_SLOT.2 = m; true } else { false }
}

pub(crate) unsafe fn kh_init(on: bool) {
    if !on { return; }
    let k = module(b"kernel32.dll");
    VQ = export(k, b"VirtualQuery"); RPM = export(k, b"ReadProcessMemory"); WPM = export(k, b"WriteProcessMemory");
    if VQ != 0 && RPM != 0 && WPM != 0 { KH_ON.store(1, SeqCst); }
}

unsafe fn rd(a: usize, out: *mut u8, n: usize) -> bool {
    let f: FnRPM = core::mem::transmute(RPM); let mut got = 0usize;
    f(-1, a, out, n, &mut got) != 0 && got == n
}
unsafe fn wr(a: usize, p: *const u8, n: usize) -> bool {
    let f: FnWPM = core::mem::transmute(WPM); let mut got = 0usize;
    f(-1, a, p, n, &mut got) != 0 && got == n
}

/// The hinted text for job i with the current key: base + " (Key)" (or the base alone without a key). Its length.
unsafe fn text_for(i: usize, out: &mut [u8; 34]) -> usize {
    *out = [0; 34];
    let base = BASES[i];
    out[..base.len()].copy_from_slice(base);
    let vk = if i == 0 { TAKE_KEY.load(SeqCst) } else { DRAG_KEY.load(SeqCst) };
    let mut nm = [0u8; 12];
    if let Some(pn) = pad_name_for(if i == 0 { C_TAKE } else { C_DRAG }) {   // the pad was used last: its button
        let k = pn.len().min(11); nm[..k].copy_from_slice(&pn[..k]);
    } else {
        if vk == 0 { return base.len(); }
        vk_name(vk, &mut nm);
    }
    let n = nm.iter().position(|&c| c == 0).unwrap_or(12);
    if n == 0 || base.len() + n + 3 > 32 { return base.len(); }
    let mut p = base.len();
    out[p] = b' '; out[p + 1] = b'('; p += 2;
    out[p..p + n].copy_from_slice(&nm[..n]); p += n;
    out[p] = b')'; p + 1
}

/// Worker, every tick.
pub(crate) unsafe fn kh_tick(now: u32) {
    if KH_ON.load(SeqCst) == 0 { return; }
    let cui = CUI_PTR.load(SeqCst);
    if cui == 0 { return; }
    if cui == KH_CUI.load(SeqCst) {
        let gen = KH_GEN.load(SeqCst);
        if gen != KH_GEN_DONE.load(SeqCst) { KH_GEN_DONE.store(gen, SeqCst); KH_DONE.fetch_add(rewrite(), SeqCst); }
        return;
    }
    let at = KH_AT.load(SeqCst);
    if at == 0 { KH_AT.store(now as usize | 1, SeqCst); return; }                // first seen: wait a little
    if (now.wrapping_sub(at as u32) as i32).max(0) < 300 { return; }    // Q55: at = tick | 1 - no wrap in its step
    KH_AT.store(0, SeqCst);
    if KH_TRIES.load(SeqCst) == 0 { KH_SLOT = [[(0, 0, 0); NC]; NJ]; MF_SLOT = (0, 0, 0, 0); }
    let done = scan();
    KH_DONE.fetch_add(done | (1 << 16), SeqCst);
    // done (or tried 3 times on this CUI): wait for the next level's CUI
    let all = (0..NJ).all(|i| KH_SLOT[i][0].0 != 0) && MF_SLOT.0 != 0;
    if all || KH_TRIES.fetch_add(1, SeqCst) >= 2 {
        KH_CUI.store(cui, SeqCst); KH_TRIES.store(0, SeqCst); KH_GEN_DONE.store(KH_GEN.load(SeqCst), SeqCst);
    }
}

/// A rebind in this level: write the kept texts again with the new keys. Returns texts rewritten (a text with several
/// copies counts once).
unsafe fn rewrite() -> usize {
    let mut done = 0;
    for i in 0..NJ {
        let mut any = false;
        for k in 0..NC {
            let (t, node, cur) = KH_SLOT[i][k];
            if t == 0 { continue; }
            let base = BASES[i];
            let mut chk = [0u8; 40];
            let mut nd = [0u8; 8];
            if !rd(t, chk.as_mut_ptr(), base.len()) || &chk[..base.len()] != base || !rd(node, nd.as_mut_ptr(), 8) { KH_SLOT[i][k].0 = 0; continue; }
            if u32::from_le_bytes([nd[0], nd[1], nd[2], nd[3]]) as usize != t || u32::from_le_bytes([nd[4], nd[5], nd[6], nd[7]]) as usize != cur {
                KH_SLOT[i][k].0 = 0; continue;                           // not ours any more (the level's locale moved)
            }
            let mut s = [0u8; 34]; let n = text_for(i, &mut s);
            let len = (n as u32).to_le_bytes();
            if wr(t, s.as_ptr(), n + 1) && wr(node + 4, len.as_ptr(), 4) { KH_SLOT[i][k].2 = n; any = true; }
        }
        if any { done += 1; }
    }
    let (t, node, cur, _) = MF_SLOT;
    if t != 0 {
        let mut chk = [0u8; 16]; let mut nd = [0u8; 8];
        let still = rd(t, chk.as_mut_ptr(), MF_BASE.len()) && &chk[..MF_BASE.len()] == MF_BASE && rd(node, nd.as_mut_ptr(), 8)
            && u32::from_le_bytes([nd[0], nd[1], nd[2], nd[3]]) as usize == t && u32::from_le_bytes([nd[4], nd[5], nd[6], nd[7]]) as usize == cur;
        if !still { MF_SLOT.0 = 0; } else if mf_write() { done += 1; }
    }
    done
}

/// Find each plain text (header + chars + 0) in the committed private read-write regions, rewrite it and its node.
/// Every copy of a hinted text (up to NC) is rewritten, so the whole memory is scanned. Returns texts rewritten (a text
/// with several copies counts once).
unsafe fn scan() -> usize {
    let vq: FnVQ = core::mem::transmute(VQ);
    let mut done = 0usize;
    let had: [bool; NJ] = core::array::from_fn(|i| KH_SLOT[i][0].0 != 0);
    let mut a = 0x10000usize;
    let mut mbi = [0usize; 7];
    // never this thread's own stack: find_node's read buffer leaves a copy of a found text there, a later scan (the next
    // load) took that copy for a text and find_node's own `want` for its node, and the length write then landed on
    // mf_write's return address - a jump to 0x29 = the new length (2026-12-24, tasks/notes/a3-wine-saves.md)
    let own = if vq(core::ptr::addr_of!(mbi) as usize, &mut mbi, 28) != 0 { mbi[1] } else { return 0; };
    while a < 0x7fff_0000 && ((0..NJ).any(|i| KH_SLOT[i][NC - 1].0 == 0) || MF_SLOT.0 == 0) {
        if vq(a, &mut mbi, 28) == 0 { break; }
        let (base, size, state, prot, typ) = (mbi[0], mbi[3], mbi[4], mbi[5], mbi[6]);
        if size == 0 { break; }
        if state == 0x1000 && prot == 0x04 && typ == 0x20000 && size <= 0x400_0000 && mbi[1] != own {
            let mut off = 0usize;
            while off < size {
                let n = core::cmp::min(CHUNK + 64, size - off);
                let buf = core::ptr::addr_of_mut!(BUF) as *mut u8;
                if !rd(base + off, buf, n) { break; }
                let b = core::slice::from_raw_parts(buf, n);
                for ji in 0..NJ {
                    let old = BASES[ji];
                    let pat_len = 9 + old.len() + 1;
                    let mut i = 0;
                    while i + pat_len <= n && i < CHUNK {
                        if b[i] == 0x21 && b[i..i + 9] == HDR && &b[i + 9..i + 9 + old.len()] == old && b[i + 9 + old.len()] == 0 {
                            let t = base + off + i + 9;
                            let free = (0..NC).find(|&k| KH_SLOT[ji][k].0 == 0);
                            let known = (0..NC).any(|k| KH_SLOT[ji][k].0 == t);    // no key: the text stays plain
                            if let (Some(k), false) = (free, known) {
                                if let Some(node) = find_node(base, size, t, old.len()) {
                                    KH_SLOT[ji][k] = (t, node, old.len());
                                    let mut s = [0u8; 34]; let m = text_for(ji, &mut s);
                                    let len = (m as u32).to_le_bytes();
                                    if wr(t, s.as_ptr(), m + 1) && wr(node + 4, len.as_ptr(), 4) { KH_SLOT[ji][k].2 = m; }
                                }
                            }
                        }
                        i += 1;
                    }
                }
                if MF_SLOT.0 == 0 {
                    let ol = MF_OLD.len();
                    let mut i = 9;
                    while i + ol + 1 <= n && i < CHUNK + 9 {
                        if b[i] == b'M' && &b[i..i + ol] == MF_OLD && b[i + ol] == 0 && b[i - 8..i] == HDR[1..]
                            && b[i - 9] as usize >= ol {
                            let t = base + off + i;
                            if let Some(node) = find_node(base, size, t, ol) {
                                MF_SLOT = (t, node, ol, b[i - 9] as usize);
                                if mf_write() { done += 1; }
                                break;
                            }
                        }
                        i += 1;
                    }
                }
                off += CHUNK;
            }
        }
        a = base + size;
    }
    for i in 0..NJ { if !had[i] && KH_SLOT[i][0].0 != 0 { done += 1; } }
    done
}

/// The node {t, old_len} in the region (4-byte steps).
unsafe fn find_node(base: usize, size: usize, t: usize, old_len: usize) -> Option<usize> {
    let mut want = [0u8; 8];
    want[..4].copy_from_slice(&(t as u32).to_le_bytes()); want[4..].copy_from_slice(&(old_len as u32).to_le_bytes());
    let mut chunk = [0u8; 4096 + 8];
    let mut off = 0usize;
    while off < size {
        let n = core::cmp::min(4096 + 8, size - off);
        if !rd(base + off, chunk.as_mut_ptr(), n) { return None; }
        let mut i = 0;
        while i + 8 <= n && i < 4096 {
            if chunk[i..i + 8] == want { return Some(base + off + i); }
            i += 4;
        }
        off += 4096;
    }
    None
}

/// Test export: the current mission-failed text copied to `out` (64 bytes); its length (0 = not found in this level).
#[no_mangle]
pub extern "system" fn c47menu_mf_text(out: *mut u8) -> usize {
    unsafe {
        let (t, _, n, _) = MF_SLOT;
        if t == 0 || out.is_null() || n > 63 || !rd(t, out, n + 1) { return 0; }
        n
    }
}

/// Test export: texts rewritten so far (low 16 bits) | scans << 16.
#[no_mangle]
pub extern "system" fn c47menu_key_hints() -> usize { KH_DONE.load(SeqCst) }
/// Test export: the current hinted text of job i (0 = Take clothes, 1 = Drag) copied to `out` (34 bytes); its length
/// (0 = not found in this level).
#[no_mangle]
pub extern "system" fn c47menu_hint_text(i: usize, out: *mut u8) -> usize {
    unsafe {
        if i >= NJ || out.is_null() { return 0; }
        let (t, _, n) = KH_SLOT[i][0];
        if t == 0 || n > 33 || !rd(t, out, n + 1) { return 0; }
        n
    }
}
