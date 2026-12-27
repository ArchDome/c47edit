//! Puts the Jade Figurine crash's known spots in HitmanDlc's data back when they are found overwritten
//! ([Menu] DataHeal=1, the default; 0 = off). Every build, not only playtest builds.
//!
//! The crash (playtests 030, 042: HitmanDlc+0x1c1238) comes long after the damage: the item code looks up the type
//! letter of "rItem" in a table, and the string or its table row was overwritten at some earlier time by a writer nobody has
//! found (tasks/notes/jade-fable.md, minigun-jade-1224.md). Both are constants that nothing may change, so the
//! plugin's worker compares them every 10 ms and writes the shipped bytes back. A spot must be found changed on 3 ticks
//! running first: by then the write trap (data_trap.rs, playtest builds) has logged the writer and what it wrote.
//! Not covered: a lookup in the few ms between the damage and the repair.
use super::*;

/// For tests: [0] state (0 not looked at yet, 1 on, 2 off), [1] repairs done, [2] rva of the last one, [3] repairs that failed
#[no_mangle]
pub static mut c47menu_heal: [i32; 4] = [0; 4];
unsafe fn hd(i: usize, v: usize) { (core::ptr::addr_of_mut!(c47menu_heal) as *mut i32).add(i).write_volatile(v as i32); }
unsafe fn hg(i: usize) -> usize { (core::ptr::addr_of!(c47menu_heal) as *const i32).add(i).read_volatile() as usize }

static mut HL_BASE: usize = 0;
static mut HL_VP: usize = 0;
static mut HL_BAD: [u8; 2] = [0; 2];                                // ticks in a row each spot was found changed

unsafe fn look() {
    let k = module(b"kernel32.dll");
    let gpi = export(k, b"GetPrivateProfileIntA");
    let off = gpi == 0 || { let f: FnGetPrivateProfileIntA = core::mem::transmute(gpi);
        f(b"Menu\0".as_ptr(), b"DataHeal\0".as_ptr(), 1, core::ptr::addr_of!(INI) as *const u8) == 0 };
    if off { hd(0, 2); return; }
    let base = module(b"hitmandlc.dlc") as usize;
    if base == 0 { return; }                                        // not loaded yet: asked again
    let vp = export(k, b"VirtualProtect");
    let pe = base + u32at(base + 0x3c);
    if vp == 0 || u32at(pe + 8) != DLC_STAMP { hd(0, 2); return; }     // another HitmanDlc: other addresses
    HL_VP = vp; HL_BASE = base;
    hd(0, 1);
}

/// Worker, every 10 ms.
pub(crate) unsafe fn heal_tick(n: u32) {
    match hg(0) { 0 => { if n % 50 == 7 { look(); } return; } 1 => {} _ => return }
    let base = HL_BASE;
    if n % 50 == 7 && module(b"hitmandlc.dlc") as usize != base { hd(0, 2); return; }
    for (k, (rva, name, clean)) in CR_SPOTS.iter().enumerate() {
        let a = base + rva;
        let same = (0..clean.len()).all(|i| ((a + i) as *const u8).read_volatile() == clean[i]);
        if same { HL_BAD[k] = 0; continue; }
        HL_BAD[k] = HL_BAD[k].saturating_add(1);
        if HL_BAD[k] < 3 { continue; }
        let mut t: Buf<400> = Buf::new();
        t.s(b"put back "); t.s(name); t.s(b", it was: ");
        for i in 0..clean.len() { let c = ((a + i) as *const u8).read_volatile(); for d in [c >> 4, c & 15] { t.s(&[if d < 10 { b'0' + d } else { b'a' + d - 10 }]); } t.s(b" "); }
        // the real VirtualProtect: the page may be read-only (the trap); READWRITE on an image page = copy-on-write
        let f: FnVirtualProtect = core::mem::transmute(HL_VP);
        let (mut old, mut tmp) = (0u32, 0u32);
        // a spot never crosses a page (0x22074c + 8, 0x23c4a4 + 20)
        if f(a as *mut u8, clean.len(), 0x04, &mut old) == 0 && f(a as *mut u8, clean.len(), 0x40, &mut old) == 0 {
            hd(3, hg(3) + 1); HL_BAD[k] = 0; continue;
        }
        // can't fault if the loader / another patcher takes the page back right now (vprot.rs, startup-death-1224)
        let done = crate::vprot::write_nofault(a as *mut u8, clean);
        f(a as *mut u8, clean.len(), old, &mut tmp);
        HL_BAD[k] = 0;
        if !done { hd(3, hg(3) + 1); continue; }
        trap_healed(*rva, clean);
        hd(2, *rva); hd(1, hg(1) + 1);
        if hg(1) <= 50 { pt_event(b"heal", &t.b[..t.n]); }
    }
}
