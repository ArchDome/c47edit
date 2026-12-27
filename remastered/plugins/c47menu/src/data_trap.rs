//! A write trap on two pages of HitmanDlc's data (PlaytestDebug builds only; [Menu] DataTrap=0 = off, nothing protected).
//! The Jade Figurine crash (playtests 030, 042) comes from one of three spots there being overwritten, by whom is unknown
//! (tasks/notes/minigun-jade-1224.md). The engine never writes to these pages, so they are made read-only; the first
//! write is caught, noted and LET THROUGH, so the game goes on exactly as it would have:
//!   trap_veh   a vectored handler, not the unhandled-exception filter: the filter only runs when no __except of the game took
//!              the fault. On the writer's thread, possibly with the loader's or the log's lock held: so no lock, no
//!              file, no allocation. It notes the write in a static ring, makes the page writable and retries the instruction.
//!   trap_tick  the plugin's worker, 10 ms later: logs it (writer, stack, what changed) and makes the page read-only again.
//! Not seen as a fault: writes by Windows itself into the page (ReadFile into it fails instead). Memory made writable
//! by someone else first is found by the half-second check, without the writer's address.
use super::*;

pub(super) const TRAP_PAGES: [usize; 2] = [0x22_0000, 0x23_c000];
const NREC: usize = 16;
const NSTK: usize = 96;
#[derive(Clone, Copy)]
struct Rec { eip: usize, target: usize, line: [u8; 16], nstk: usize, stk: [usize; NSTK] }
static mut RECS: [Rec; NREC] = [Rec { eip: 0, target: 0, line: [0; 16], nstk: 0, stk: [0; NSTK] }; NREC];
static READY: [AtomicUsize; NREC] = [const { AtomicUsize::new(0) }; NREC];     // record number + 1, stored last
static RN: AtomicUsize = AtomicUsize::new(0);
static DONE: AtomicUsize = AtomicUsize::new(0);
static BASE: AtomicUsize = AtomicUsize::new(0);                  // HitmanDlc, while the trap is installed
static RAW_VP: AtomicUsize = AtomicUsize::new(0);                // the real VirtualProtect: vprot.rs's never takes write access away
static OPEN: [AtomicUsize; 2] = [const { AtomicUsize::new(0) }; 2];
static HITS: [AtomicUsize; 2] = [const { AtomicUsize::new(0) }; 2];
static STATE_T: AtomicUsize = AtomicUsize::new(0);               // 0 not looked at yet, 1 installed, 2 off
static mut COPY: [[u8; 4096]; 2] = [[0; 4096]; 2];               // the pages as they were when last made read-only
static mut WRITERS: [(usize, usize, usize); 64] = [(0, 0, 0); 64];   // writer address, target, times
static mut SEEN: usize = 0;
static mut TN: usize = 0;
static mut LINES: usize = 0;
/// For tests: [0] pages read-only now (bit 0, 1), [1] writes caught, [2] writes logged, [3] last writer's address,
/// [4] last target rva, [5] state (1 installed, 2 off), [6] times a page was found writable without a caught write
#[no_mangle]
pub static mut c47menu_trap: [i32; 8] = [0; 8];
unsafe fn td(i: usize, v: usize) { (core::ptr::addr_of_mut!(c47menu_trap) as *mut i32).add(i).write_volatile(v as i32); }

unsafe fn protect(page: usize, prot: u32) -> bool {
    let f = RAW_VP.load(SeqCst);
    if f == 0 { return false; }
    let f: FnVirtualProtect = core::mem::transmute(f);
    let mut old = 0u32;
    f(page as *mut u8, 4096, prot, &mut old) != 0
}

unsafe extern "system" fn trap_veh(info: *const usize) -> i32 {
    let base = BASE.load(SeqCst);
    if base == 0 || info.is_null() { return 0; }
    let (rec, ctx) = (*info, *info.add(1));
    if u32at(rec) != 0xC000_0005 || u32at(rec + 0x10) < 2 || u32at(rec + 0x14) != 1 { return 0; }     // a write
    let target = u32at(rec + 0x18);
    let p = match TRAP_PAGES.iter().position(|&r| target >= base + r && target < base + r + 4096) { Some(p) => p, None => return 0 };
    let page = base + TRAP_PAGES[p];
    let i = RN.fetch_add(1, SeqCst);
    READY[i % NREC].store(0, SeqCst);
    let r = &mut (*core::ptr::addr_of_mut!(RECS))[i % NREC];
    r.eip = u32at(rec + 0x0c); r.target = target;
    for k in 0..16 { r.line[k] = (((target & !15) + k) as *const u8).read_volatile(); }
    let (top, low): (usize, usize);
    core::arch::asm!("mov {}, fs:[4]", "mov {}, fs:[8]", out(reg) top, out(reg) low);
    let esp = u32at(ctx + 0xC4);
    let mut n = 0;
    if esp >= low { while n < NSTK && esp + 4 * n + 4 <= top { r.stk[n] = u32at(esp + 4 * n); n += 1; } }
    r.nstk = n;
    READY[i % NREC].store(i + 1, SeqCst);
    HITS[p].fetch_add(1, SeqCst);
    // open it (another thread may have done so already): the instruction runs again and gets through. On an image page
    // READWRITE means copy-on-write, as the loader had it.
    if !protect(page, 0x04) && !protect(page, 0x40) { return 0; }
    OPEN[p].store(1, SeqCst);
    -1                                                              // EXCEPTION_CONTINUE_EXECUTION
}

fn hexb<const N: usize>(b: &mut Buf<N>, v: &[u8]) {
    for &c in v { for d in [c >> 4, c & 15] { b.s(&[if d < 10 { b'0' + d } else { b'a' + d - 10 }]); } b.s(b" "); }
}
fn hexn<const N: usize>(b: &mut Buf<N>, v: usize) {
    b.s(b"0x"); for i in (0..8).rev() { let d = ((v >> (4 * i)) & 15) as u8; b.s(&[if d < 10 { b'0' + d } else { b'a' + d - 10 }]); }
}
unsafe fn place<const N: usize>(b: &mut Buf<N>, addr: usize) {
    let mut m: Buf<48> = Buf::new();
    let off = module_of(addr, &mut m);
    if m.n > 0 { b.s(&m.b[..m.n]); b.s(b"+"); hexn(b, off); } else { hexn(b, addr); }
}
/// The crash's known spot that rva .. rva+len touches.
fn spot(rva: usize, len: usize) -> Option<&'static [u8]> {
    CR_SPOTS.iter().find(|(at, _, clean)| rva < at + clean.len() && rva + len > *at).map(|x| x.1)
}
unsafe fn describe<const N: usize>(b: &mut Buf<N>, r: &Rec, base: usize) {
    let rva = r.target - base;
    place(b, r.eip); b.s(b" wrote to HitmanDlc+"); hexn(b, rva);
    if let Some(s) = spot(rva, 1) { b.s(b" = KNOWN SPOT "); b.s(s); }
}
/// For the crash report: the last writes caught (the worker may not have come to logging them).
pub(super) unsafe fn trap_report(b: &mut Buf<4096>) {
    let base = BASE.load(SeqCst);
    if base == 0 { return; }
    let n = RN.load(SeqCst);
    b.s(b"data trap: "); b.int(n as i64); b.s(b" writes caught\n");
    for i in n.saturating_sub(3)..n {
        if READY[i % NREC].load(SeqCst) != i + 1 { continue; }
        let r = (*core::ptr::addr_of!(RECS))[i % NREC];
        b.s(b"  "); describe(b, &r, base); b.s(b", line before: "); hexb(b, &r.line); b.s(b"\n   from");
        stack_refs(b, &r, 6); b.s(b"\n");
    }
}
unsafe fn stack_refs<const N: usize>(b: &mut Buf<N>, r: &Rec, max: usize) {
    let mut k = 0;
    for &v in &r.stk[..r.nstk] { if v > 0x10000 && in_module(v) { b.s(b" "); place(b, v); k += 1; if k >= max { break; } } }
}
/// What changed in page p since it was made read-only: into b; true = one of the known spots is among it.
unsafe fn changes(b: &mut Buf<400>, base: usize, p: usize) -> bool {
    let c = &(*core::ptr::addr_of!(COPY))[p];
    let a = base + TRAP_PAGES[p];
    let now = |i: usize| ((a + i) as *const u8).read_volatile();
    let (mut lo, mut hi, mut n) = (4096usize, 0usize, 0i64);
    for i in 0..4096 { if now(i) != c[i] { if lo == 4096 { lo = i; } hi = i; n += 1; } }
    if n == 0 { b.s(b"nothing changed"); return false; }
    b.int(n); b.s(b" bytes changed from +"); hexn(b, TRAP_PAGES[p] + lo); b.s(b" to +"); hexn(b, TRAP_PAGES[p] + hi);
    let m = (hi - lo + 1).min(20);
    let mut t = [0u8; 20];
    for i in 0..m { t[i] = now(lo + i); }
    b.s(b": "); hexb(b, &c[lo..lo + m]); b.s(b"-> "); hexb(b, &t[..m]);
    let mut hit = false;
    for (at, name, clean) in CR_SPOTS.iter() {
        if at & !4095 == TRAP_PAGES[p] && (0..clean.len()).any(|i| now((at & 4095) + i) != c[(at & 4095) + i]) { b.s(b"= KNOWN SPOT CHANGED: "); b.s(name); hit = true; }
    }
    hit
}
unsafe fn arm(base: usize, p: usize) {
    let c = &mut (*core::ptr::addr_of_mut!(COPY))[p];
    OPEN[p].store(0, SeqCst);
    let done = protect(base + TRAP_PAGES[p], 0x02);
    for i in 0..4096 { c[i] = ((base + TRAP_PAGES[p] + i) as *const u8).read_volatile(); }
    let m = (core::ptr::addr_of!(c47menu_trap) as *const i32).read_volatile() as usize;
    td(0, if done { m | 1 << p } else { m & !(1 << p) });
}
/// data_heal.rs put a known spot's shipped bytes back (same thread as trap_tick): COPY gets them too, else the next caught
/// write on that page is logged with the repair as part of what it changed (KNOWN SPOT CHANGED, a wrong writer named).
/// Only the spot, not the page: any other change is still the trap's to report.
pub(crate) unsafe fn trap_healed(rva: usize, clean: &[u8]) {
    if let Some(p) = TRAP_PAGES.iter().position(|&r| rva & !4095 == r) {
        let c = &mut (*core::ptr::addr_of_mut!(COPY))[p];
        c[rva & 4095..(rva & 4095) + clean.len()].copy_from_slice(clean);
    }
}
/// The page's protection now (0 = can't be asked).
unsafe fn protection(a: usize) -> u32 {
    let q = export(module(b"kernel32.dll"), b"VirtualQuery");
    if q == 0 { return 0; }
    let q: unsafe extern "system" fn(usize, *mut u32, usize) -> usize = core::mem::transmute(q);
    let mut mbi = [0u32; 7];
    if q(a, mbi.as_mut_ptr(), 28) == 0 { 0 } else { mbi[5] }
}
unsafe fn install() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    let off = gpi == 0 || { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        f(b"Menu\0".as_ptr(), b"DataTrap\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) == 0 };
    if off { STATE_T.store(2, SeqCst); td(5, 2); return; }
    let base = module(b"hitmandlc.dlc") as usize;
    if base == 0 { return; }                                        // not loaded yet: asked again
    // ntdll's name: kernel32 only forwards to it, and export() does not follow forwards (it gave the text's address)
    let (vp, add) = (export(k, b"VirtualProtect"), export(module(b"ntdll.dll"), b"RtlAddVectoredExceptionHandler"));
    let pe = base + u32at(base + 0x3c);
    if vp == 0 || add == 0 || u32at(pe + 8) != DLC_STAMP { STATE_T.store(2, SeqCst); td(5, 2); pt_event(b"trap", b"data trap off: another HitmanDlc"); return; }
    RAW_VP.store(vp, SeqCst);
    BASE.store(base, SeqCst);
    let add: unsafe extern "system" fn(u32, usize) -> usize = core::mem::transmute(add);
    if add(1, trap_veh as usize) == 0 { BASE.store(0, SeqCst); STATE_T.store(2, SeqCst); td(5, 2); return; }   // no handler: never protect
    let clean = CR_SPOTS.iter().all(|(at, _, c)| (0..c.len()).all(|i| ((base + at + i) as *const u8).read_volatile() == c[i]));
    for p in 0..2 { arm(base, p); }
    STATE_T.store(1, SeqCst); td(5, 1);
    pt_event(b"trap", if clean { b"data trap on, known spots as shipped" } else { b"data trap on, a known spot is CHANGED already" });
}
/// Worker, every 10 ms, PlaytestDebug on.
pub(crate) unsafe fn trap_tick() {
    TN = TN.wrapping_add(1);
    let half = TN % 50 == 0;
    match STATE_T.load(SeqCst) { 0 => { if half { install(); } return; } 1 => {} _ => return }
    let base = BASE.load(SeqCst);
    if half && module(b"hitmandlc.dlc") as usize != base { BASE.store(0, SeqCst); STATE_T.store(2, SeqCst); td(0, 0); td(5, 2); return; }
    let n = RN.load(SeqCst);
    if n != SEEN { SEEN = n; return; }                              // one tick later, so that the write itself is done
    let from = DONE.load(SeqCst).max(n.saturating_sub(NREC));
    for i in from..n {
        if READY[i % NREC].load(SeqCst) != i + 1 { continue; }
        let r = (*core::ptr::addr_of!(RECS))[i % NREC];
        let rva = r.target - base;
        let p = if rva & !4095 == TRAP_PAGES[0] { 0 } else { 1 };
        td(1, n); td(3, r.eip); td(4, rva);
        let mut t: Buf<400> = Buf::new();
        describe(&mut t, &r, base);
        t.s(b", line before: "); hexb(&mut t, &r.line);
        let mut c: Buf<400> = Buf::new();
        let hit = changes(&mut c, base, p) || spot(rva, 1).is_some();
        // the same writer and target twice, then only counted (100 writes at most); a known spot always (up to 200 in all)
        let w = &mut *core::ptr::addr_of_mut!(WRITERS);
        let times = match w.iter_mut().find(|x| (x.0 == r.eip && x.1 == rva) || x.0 == 0) { Some(x) => { *x = (r.eip, rva, x.2 + 1); x.2 } None => 1 };
        if (times <= 2 && LINES < 100) || (hit && LINES < 200) {
            LINES += 1; td(2, LINES);
            pt_event(b"trap", &t.b[..t.n]);
            pt_event(b"trapbytes", &c.b[..c.n]);
            let mut s: Buf<400> = Buf::new();
            stack_refs(&mut s, &r, 8);
            pt_event(b"trapstack", &s.b[..s.n]);
        }
    }
    DONE.store(n, SeqCst);
    for p in 0..2 {
        // read-only again: at the next tick; a page written all the time only every half second
        if OPEN[p].load(SeqCst) != 0 { if half || HITS[p].load(SeqCst) < 50 { arm(base, p); } continue; }
        if half && protection(base + TRAP_PAGES[p]) & 0xcc != 0 {   // made writable by someone else
            let k = (core::ptr::addr_of!(c47menu_trap) as *const i32).add(6).read_volatile() as usize + 1;
            td(6, k);
            if k <= 5 {
                let mut t: Buf<400> = Buf::new();
                t.s(b"page HitmanDlc+"); hexn(&mut t, TRAP_PAGES[p]); t.s(b" was made writable by someone: "); changes(&mut t, base, p);
                pt_event(b"trap", &t.b[..t.n]);
            }
            arm(base, p);
        }
    }
}
