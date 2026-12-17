//! c47gfx dev aid (env C47GFX_TRACE=1 only): records every call through RenderOpenGL's device vtable (0xfb9f340,
//! 0x70 slots) as (slot offset, return address, first stack arg, 7th stack arg) so a test can see the order of a
//! frame's draw calls (where the 3D scene ends and the HUD starts). Off by default: nothing is patched.
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

const RGL_PREF: usize = 0x0fb7_0000;
const VTBL: usize = 0x0fb9_f340;
const SLOTS: usize = 0x70;
const CAP: usize = 16384;
static ON: AtomicUsize = AtomicUsize::new(0);
static DONE: AtomicUsize = AtomicUsize::new(0);
static ARMED: AtomicUsize = AtomicUsize::new(0);
static N: AtomicUsize = AtomicUsize::new(0);
static mut LOG: [u32; CAP * 4] = [0; CAP * 4];
static mut ORIG: [usize; SLOTS] = [0; SLOTS];

type FnVirtualAlloc = unsafe extern "system" fn(usize, usize, u32, u32) -> *mut u8;

unsafe extern "C" fn record(slot: u32, sp: *const u32) {
    if ARMED.load(SeqCst) == 0 { return; }
    let i = N.fetch_add(1, SeqCst);
    if i >= CAP { return; }
    let sp = sp.add(9);                              // past pushfd + pushad: [sp] = return address
    let l = core::ptr::addr_of_mut!(LOG) as *mut u32;
    l.add(i * 4).write(slot);
    l.add(i * 4 + 1).write(*sp);
    l.add(i * 4 + 2).write(*sp.add(1));
    l.add(i * 4 + 3).write(*sp.add(7));
}

pub(crate) unsafe fn setup() {
    let ge = export(module(b"kernel32.dll"), b"GetEnvironmentVariableA");
    let mut b = [0u8; 4];
    if ge != 0 && (core::mem::transmute::<usize, FnGetEnvA>(ge))(b"C47GFX_TRACE\0".as_ptr(), b.as_mut_ptr(), 4) != 0 {
        ON.store(1, SeqCst);
    }
}

pub(crate) unsafe fn tick() {
    if ON.load(SeqCst) == 0 || DONE.load(SeqCst) != 0 { return; }
    let base = module(b"renderopengl.dll");
    if base == 0 { return; }
    let va = export(module(b"kernel32.dll"), b"VirtualAlloc");
    if va == 0 { return; }
    let code = (core::mem::transmute::<usize, FnVirtualAlloc>(va))(0, SLOTS * 32, 0x3000, 0x40);
    if code.is_null() { return; }
    let vt = rl(VTBL, RGL_PREF, base);
    let mut old = 0u32;
    let Some(vp) = VPROT else { return };
    if vp(vt as *mut u8, SLOTS * 4, 0x40, &mut old) == 0 { return; }
    for s in 0..SLOTS {
        let o = core::ptr::addr_of_mut!(ORIG) as *mut usize;
        o.add(s).write(u32at(vt + s * 4));
        let st = code.add(s * 32);
        // pushad; pushfd; push esp; push slot*4; call record; add esp,8; popfd; popad; jmp [orig]
        let mut c: [u8; 25] = [0x60, 0x9c, 0x54, 0x68, 0, 0, 0, 0, 0xe8, 0, 0, 0, 0, 0x83, 0xc4, 0x08, 0x9d, 0x61,
            0xff, 0x25, 0, 0, 0, 0, 0xcc];
        c[4..8].copy_from_slice(&((s * 4) as u32).to_le_bytes());
        let rel = (record as usize).wrapping_sub(st as usize + 13) as u32;
        c[9..13].copy_from_slice(&rel.to_le_bytes());
        c[20..24].copy_from_slice(&(o.add(s) as u32).to_le_bytes());
        for (k, v) in c.iter().enumerate() { st.add(k).write(*v); }
        // the stub's esp at "push esp" = entry esp - 36; record gets that, so fix it up in record's caller view
        ((vt + s * 4) as *mut u32).write_volatile(st as u32);
    }
    vp(vt as *mut u8, SLOTS * 4, old, &mut old);
    DONE.store(1, SeqCst);
}

/// Test export: arm(1) clears and starts recording; returns the LOG address. c47gfx_trace_n() = entries.
#[no_mangle]
pub extern "system" fn c47gfx_trace_arm(on: usize) -> usize {
    if on != 0 { N.store(0, SeqCst); }
    ARMED.store(on, SeqCst);
    core::ptr::addr_of!(LOG) as usize
}
#[no_mangle]
pub extern "system" fn c47gfx_trace_n() -> usize { N.load(SeqCst).min(CAP) | (DONE.load(SeqCst) << 31) }
