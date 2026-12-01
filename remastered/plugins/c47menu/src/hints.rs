//! c47menu: key hints in the context menu / ACTION panel texts (playtest 005: "Drag (B)", "Take clothes (T)" from
//! the current binds).
//!
//! The menu's entry texts are the level locale's: the nodes /AllLevels/Actions/TakeClothes and .../Drag are
//! {char*, length, 0x1f} with the chars in a pooled 48-byte block whose string header is 0x40000021 + 5 zero bytes
//! (room for 0x21 = 33 bytes; scratch/ctx_text_probe3.py, probe4.py). An action copies its text from there when it is
//! made - a body's "Take clothes" / "Drag" when the character dies - so the texts are rewritten in place once per
//! level, as soon as the mission's CUI shows up (the locale is loaded by then, nobody has died yet): new chars (fits the
//! block: <= 32), then the node's length. Found by the English text (other languages: no hint). The scan reads with
//! ReadProcessMemory on this process (a region freed meanwhile fails the read, never faults) over committed private
//! read-write regions; the writes go the same way. Keys: T = FastForwardKey (T at a context menu takes clothes,
//! ctx_hold.rs), B = DragKey; a key with no letter / digit name gets no hint. ini [Menu] KeyHints=1 (0 = off).
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

pub(crate) static KH_ON: AtomicUsize = AtomicUsize::new(0);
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

pub(crate) unsafe fn kh_init(on: bool) {
    if !on { return; }
    let k = module(b"kernel32.dll");
    VQ = export(k, b"VirtualQuery"); RPM = export(k, b"ReadProcessMemory"); WPM = export(k, b"WriteProcessMemory");
    if VQ != 0 && RPM != 0 && WPM != 0 { KH_ON.store(1, SeqCst); }
}

fn key_char(vk: usize) -> Option<u8> {
    if (0x41..=0x5a).contains(&vk) || (0x30..=0x39).contains(&vk) { Some(vk as u8) } else { None }
}

unsafe fn rd(a: usize, out: *mut u8, n: usize) -> bool {
    let f: FnRPM = core::mem::transmute(RPM); let mut got = 0usize;
    f(-1, a, out, n, &mut got) != 0 && got == n
}
unsafe fn wr(a: usize, p: *const u8, n: usize) -> bool {
    let f: FnWPM = core::mem::transmute(WPM); let mut got = 0usize;
    f(-1, a, p, n, &mut got) != 0 && got == n
}

/// Worker, every tick.
pub(crate) unsafe fn kh_tick(now: u32) {
    if KH_ON.load(SeqCst) == 0 { return; }
    let cui = CUI_PTR.load(SeqCst);
    if cui == 0 || cui == KH_CUI.load(SeqCst) { return; }
    let at = KH_AT.load(SeqCst);
    if at == 0 { KH_AT.store(now as usize | 1, SeqCst); return; }                // first seen: wait a little
    if now.wrapping_sub(at as u32) < 300 { return; }
    KH_AT.store(0, SeqCst);
    // texts: (old, new) - new = old + " (K)"
    let mut jobs: [([u8; 40], usize, usize); 2] = [([0; 40], 0, 0); 2];
    let mut nj = 0;
    for (old, vk) in [(&b"Take clothes"[..], if FF_ON.load(SeqCst) == 1 { FF_KEY.load(SeqCst) } else { 0 }),
                      (&b"Drag"[..], DRAG_KEY.load(SeqCst))] {
        let Some(c) = key_char(vk) else { continue };
        let j = &mut jobs[nj];
        j.0[..old.len()].copy_from_slice(old);
        j.0[old.len()..old.len() + 4].copy_from_slice(&[b' ', b'(', c, b')']);
        j.1 = old.len(); j.2 = old.len() + 4;
        nj += 1;
    }
    let done = if nj > 0 { scan(&jobs[..nj]) } else { 0 };
    KH_DONE.fetch_add(done | (1 << 16), SeqCst);
    // done (or tried 3 times on this CUI): wait for the next level's CUI
    if done == nj || KH_TRIES.fetch_add(1, SeqCst) >= 2 { KH_CUI.store(cui, SeqCst); KH_TRIES.store(0, SeqCst); }
}

/// Find each old text (header + chars + 0) in the committed private read-write regions, rewrite it and its node.
unsafe fn scan(jobs: &[([u8; 40], usize, usize)]) -> usize {
    let vq: FnVQ = core::mem::transmute(VQ);
    let mut done = 0usize;
    let mut left = [true; 2];
    let mut a = 0x10000usize;
    let mut mbi = [0usize; 7];
    while a < 0x7fff_0000 && left.iter().take(jobs.len()).any(|&l| l) {
        if vq(a, &mut mbi, 28) == 0 { break; }
        let (base, size, state, prot, typ) = (mbi[0], mbi[3], mbi[4], mbi[5], mbi[6]);
        if size == 0 { break; }
        if state == 0x1000 && prot == 0x04 && typ == 0x20000 && size <= 0x400_0000 {
            let mut off = 0usize;
            while off < size {
                let n = core::cmp::min(CHUNK + 64, size - off);
                let buf = core::ptr::addr_of_mut!(BUF) as *mut u8;
                if !rd(base + off, buf, n) { break; }
                let b = core::slice::from_raw_parts(buf, n);
                for (ji, j) in jobs.iter().enumerate() {
                    if !left[ji] { continue; }
                    let old = &j.0[..j.1];
                    let pat_len = 9 + old.len() + 1;
                    let mut i = 0;
                    while i + pat_len <= n && i < CHUNK {
                        if b[i] == 0x21 && b[i..i + 9] == HDR && &b[i + 9..i + 9 + old.len()] == old && b[i + 9 + old.len()] == 0 {
                            let t = base + off + i + 9;
                            if fix(base, size, t, j.1, &j.0[..j.2]) { left[ji] = false; done += 1; break; }
                        }
                        i += 1;
                    }
                }
                off += CHUNK;
            }
        }
        a = base + size;
    }
    done
}

/// The node {t, old_len} in the region: chars first (new + 0), then the length.
unsafe fn fix(base: usize, size: usize, t: usize, old_len: usize, new: &[u8]) -> bool {
    if new.len() + 1 > 0x21 { return false; }
    let mut want = [0u8; 8];
    want[..4].copy_from_slice(&(t as u32).to_le_bytes()); want[4..].copy_from_slice(&(old_len as u32).to_le_bytes());
    let mut chunk = [0u8; 4096 + 8];
    let mut off = 0usize;
    while off < size {
        let n = core::cmp::min(4096 + 8, size - off);
        if !rd(base + off, chunk.as_mut_ptr(), n) { return false; }
        let mut i = 0;
        while i + 8 <= n && i < 4096 {
            if chunk[i..i + 8] == want {
                let node = base + off + i;
                let mut s = [0u8; 34]; s[..new.len()].copy_from_slice(new);
                let len = (new.len() as u32).to_le_bytes();
                return wr(t, s.as_ptr(), new.len() + 1) && wr(node + 4, len.as_ptr(), 4);
            }
            i += 4;
        }
        off += 4096;
    }
    false
}

/// Test export: texts rewritten so far (low 16 bits) | scans << 16.
#[no_mangle]
pub extern "system" fn c47menu_key_hints() -> usize { KH_DONE.load(SeqCst) }
