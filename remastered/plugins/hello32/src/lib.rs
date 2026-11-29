//! Test plugin: a 32-bit, import-free, no_std Rust DLL for hitman.exe.
//! Windows APIs are found at runtime (PEB -> kernel32 exports -> GetProcAddress), so it links with the
//! rust-lld that ships with rustup and needs no MinGW / MSVC import libraries.
#![no_std]
#![no_main]

use core::arch::asm;
use core::panic::PanicInfo;

#[panic_handler]
fn panic(_: &PanicInfo) -> ! { loop {} }

// ---------------------------------------------------------------- minimal libc for the compiler
#[no_mangle]
pub unsafe extern "C" fn memcpy(d: *mut u8, s: *const u8, n: usize) -> *mut u8 { let mut i = 0; while i < n { *d.add(i) = *s.add(i); i += 1; } d }
#[no_mangle]
pub unsafe extern "C" fn memmove(d: *mut u8, s: *const u8, n: usize) -> *mut u8 {
    if (d as usize) < (s as usize) { memcpy(d, s, n) } else { let mut i = n; while i > 0 { i -= 1; *d.add(i) = *s.add(i); } d }
}
#[no_mangle]
pub unsafe extern "C" fn memset(d: *mut u8, c: i32, n: usize) -> *mut u8 { let mut i = 0; while i < n { *d.add(i) = c as u8; i += 1; } d }
#[no_mangle]
pub unsafe extern "C" fn memcmp(a: *const u8, b: *const u8, n: usize) -> i32 {
    let mut i = 0; while i < n { let (x, y) = (*a.add(i), *b.add(i)); if x != y { return x as i32 - y as i32; } i += 1; } 0
}
#[no_mangle] pub static _fltused: i32 = 0;

// ---------------------------------------------------------------- API resolution without imports
unsafe fn peb() -> *const u8 { let p: usize; asm!("mov {}, fs:[0x30]", out(reg) p); p as *const u8 }
unsafe fn rd32(p: *const u8) -> u32 { (p as *const u32).read_unaligned() }
unsafe fn rd16(p: *const u8) -> u16 { (p as *const u16).read_unaligned() }

/// Base of a loaded module by name (case-insensitive ASCII, UTF-16 BaseDllName in the loader list).
pub unsafe fn module(name: &[u8]) -> *const u8 {
    let ldr = rd32(peb().add(0x0C)) as *const u8;            // PEB_LDR_DATA
    let head = ldr.add(0x0C);                               // InLoadOrderModuleList
    let mut e = rd32(head) as *const u8;
    while e != head {
        let base = rd32(e.add(0x18)) as *const u8;          // DllBase
        let len = rd16(e.add(0x2C)) as usize / 2;           // BaseDllName.Length
        let buf = rd32(e.add(0x30)) as *const u16;          // BaseDllName.Buffer
        if len == name.len() {
            let mut ok = true;
            for i in 0..len { let c = (*buf.add(i) as u8).to_ascii_lowercase(); if c != name[i].to_ascii_lowercase() { ok = false; break; } }
            if ok { return base; }
        }
        e = rd32(e) as *const u8;
    }
    core::ptr::null()
}

/// Exported function of a loaded module (no forwarders needed for the kernel32 functions used here).
pub unsafe fn export(base: *const u8, name: &[u8]) -> usize {
    let pe = base.add(rd32(base.add(0x3C)) as usize);
    let dir = base.add(rd32(pe.add(0x78)) as usize);         // export directory
    let n = rd32(dir.add(0x18)) as usize;
    let funcs = base.add(rd32(dir.add(0x1C)) as usize);
    let names = base.add(rd32(dir.add(0x20)) as usize);
    let ords = base.add(rd32(dir.add(0x24)) as usize);
    for i in 0..n {
        let s = base.add(rd32(names.add(4 * i)) as usize);
        let mut j = 0; let mut ok = true;
        while j < name.len() { if *s.add(j) != name[j] { ok = false; break; } j += 1; }
        if ok && *s.add(name.len()) == 0 {
            let o = rd16(ords.add(2 * i)) as usize;
            return base as usize + rd32(funcs.add(4 * o)) as usize;
        }
    }
    0
}

type GetTickCountFn = unsafe extern "system" fn() -> u32;

#[no_mangle]
pub extern "system" fn hello32_add(a: i32, b: i32) -> i32 { a + b }

#[no_mangle]
pub extern "system" fn hello32_ticks() -> u32 {
    unsafe {
        let k = module(b"kernel32.dll");
        let f = export(k, b"GetTickCount\0".split_last().unwrap().1);
        if f == 0 { return 0; }
        let f: GetTickCountFn = core::mem::transmute(f);
        f()
    }
}

/// DLL entry point (the name the MinGW link expects; stdcall -> _DllMainCRTStartup@12).
#[no_mangle]
pub extern "system" fn DllMainCRTStartup(_h: *mut u8, _reason: u32, _r: *mut u8) -> i32 { 1 }

// rsbegin.o registers DWARF unwind tables; with panic=abort there is nothing to register.
#[no_mangle] pub extern "C" fn __register_frame_info(_a: *const u8, _b: *mut u8) {}
#[no_mangle] pub extern "C" fn __deregister_frame_info(_a: *const u8) -> *mut u8 { core::ptr::null_mut() }
