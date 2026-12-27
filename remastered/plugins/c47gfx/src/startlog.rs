//! c47gfx: start-up stage log (coordinator, after the playtest 016/017 first-launch crashes, which left no crash file).
//! <game>\Feedback\startup_<hhmmss>.txt, one line per stage: "<ms since the worker started> <stage>". The file is
//! opened, appended and closed for every line, so a crash keeps all lines written before it. Only when the Feedback
//! folder exists (playtest builds: made here when c47menu.ini has PlaytestDebug=1, else by c47menu), so players' installs get no file. c47gfx's worker is the first
//! plugin code that runs (ASI loader order), so this sees the earliest stages.
//! env C47GFX_STARTLOG_DIR=<folder>: the file goes there instead (tests: no copy of the install with a Feedback folder).
//!
//! The process's own end (Q40, sw-gfx 12-22). Playtest 041, 12:24:38: hitman.exe vanished 9 s after "game window in
//! front" with no crash file and no Windows event 1000 - a quiet ExitProcess (or TerminateProcess of itself) by somebody.
//! So while the record is on, kernel32!ExitProcess and kernel32!TerminateProcess are hooked (their first 5 bytes become
//! a jmp to ours, only when they are one of the known prologues below; otherwise a line says so and nothing is touched):
//!   "<ms> ExitProcess code 0x0000002a from hitman.exe+0x1a2b3 < msvcrt.dll+0x4c5d6 < ..."
//! "from" is the first return address on the stack above the hook (the caller of ExitProcess), then up to 3 more return
//! addresses found further up (a stack scan: values inside a loaded module that follow a call instruction - a hint, not
//! an exact unwind). Then the real thing runs: ExitProcess = ntdll!RtlExitUserProcess(code) (what kernel32's does,
//! Windows 10 / 11: `push ebp; mov ebp,esp; push -1; push x; push [ebp+8]; call [RtlExitUserProcess]`), TerminateProcess
//! = kernelbase!TerminateProcess (kernel32's is `mov edi,edi; push ebp; mov ebp,esp; pop ebp; jmp [kernelbase's]`).
//! TerminateProcess is logged only when it ends this process (the crash handler's own end shows up too: after its file).
//! Also DLL_PROCESS_DETACH with a process exit writes "process exit (DLL detach)": an exit that missed the hook still
//! leaves a line. env C47GFX_EXITHOOK=0: no hooks (tests/mutate.py sabotage).
#![allow(dead_code)]
use crate::*;
use core::sync::atomic::{AtomicUsize, Ordering::SeqCst};

type FnCreateFile = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnWrite = unsafe extern "system" fn(isize, *const u8, u32, *mut u32, usize) -> i32;
type FnClose = unsafe extern "system" fn(isize) -> i32;
type FnTicks = unsafe extern "system" fn() -> u32;
type FnLocalTime = unsafe extern "system" fn(*mut u16);
type FnGetEnv = unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32;
type FnModFromAddr = unsafe extern "system" fn(u32, usize, *mut usize) -> i32;     // GetModuleHandleExA
type FnVQuery = unsafe extern "system" fn(usize, *mut u32, usize) -> usize;        // VirtualQuery
type FnExit = unsafe extern "system" fn(u32) -> !;
type FnTerm = unsafe extern "system" fn(isize, u32) -> i32;
type FnPid = unsafe extern "system" fn() -> u32;
type FnPidOf = unsafe extern "system" fn(isize) -> u32;

static ON: AtomicUsize = AtomicUsize::new(0);                 // 1 = path ready, 2 = off (no Feedback folder / no API)
static T0: AtomicUsize = AtomicUsize::new(0);
static ONCE: AtomicUsize = AtomicUsize::new(0);               // stage bits already logged (stage_once)
static mut PATH: [u8; 300] = [0; 300];
static mut F: [usize; 4] = [0; 4];                            // CreateFileA, WriteFile, CloseHandle, GetTickCount
static HOOKS: AtomicUsize = AtomicUsize::new(0);              // tests: 1 ExitProcess hooked, 2 TerminateProcess hooked, 4 ExitProcess bytes unknown, 8 TerminateProcess bytes unknown, 16 off (env)
static NOTES: AtomicUsize = AtomicUsize::new(0);              // tests: DestroyWindow / PostQuitMessage / WM_CLOSE / WM_QUIT lines written
static EXITS: AtomicUsize = AtomicUsize::new(0);              // tests: exits logged by the hooks
static mut XF: [usize; 7] = [0; 7];                           // RtlExitUserProcess, kernelbase TerminateProcess, GetModuleHandleExA, GetModuleFileNameA, VirtualQuery, GetCurrentProcessId, GetProcessId

/// Worker start (after api()): find the exe folder, name the file. Returns false = no log.
pub(crate) unsafe fn init() -> bool {
    if ON.load(SeqCst) != 0 { return ON.load(SeqCst) == 1; }
    ON.store(2, SeqCst);
    let k = module(b"kernel32.dll");
    let f = [export(k, b"CreateFileA"), export(k, b"WriteFile"), export(k, b"CloseHandle"), export(k, b"GetTickCount")];
    let lt = export(k, b"GetLocalTime");
    if f.iter().any(|&x| x == 0) || lt == 0 || GMFN.is_none() { return false; }
    F = f;
    T0.store((core::mem::transmute::<usize, FnTicks>(f[3]))() as usize, SeqCst);
    let p = &mut *core::ptr::addr_of_mut!(PATH);
    let ge = export(k, b"GetEnvironmentVariableA");
    let mut i = 0usize;
    if ge != 0 {                                              // C47GFX_STARTLOG_DIR: the folder (tests)
        let n = (core::mem::transmute::<usize, FnGetEnv>(ge))(b"C47GFX_STARTLOG_DIR\0".as_ptr(), p.as_mut_ptr(), 200) as usize;
        if n > 0 && n < 200 { i = n; if p[i - 1] != b'\\' && p[i - 1] != b'/' { p[i] = b'\\'; i += 1; } }
    }
    if i == 0 {
        let n = (GMFN.unwrap())(0, p.as_mut_ptr(), 200) as usize;
        i = n; while i > 0 && p[i - 1] != b'\\' && p[i - 1] != b'/' { i -= 1; }
        if i == 0 { return false; }
        for &c in b"Feedback\\" { p[i] = c; i += 1; }
    }
    // a playtest's very first start: c47menu makes the folder only after the renderer is up, so a start that failed before
    // left no record (042, 12:19: "Unable to switch to fullscreen"). Make it here (fails harmlessly when it exists).
    let mk = export(k, b"CreateDirectoryA");
    if mk != 0 && playtest() {
        p[i] = 0;
        (core::mem::transmute::<usize, unsafe extern "system" fn(*const u8, usize) -> i32>(mk))(p.as_ptr(), 0);
    }
    let mut st = [0u16; 8];
    (core::mem::transmute::<usize, FnLocalTime>(lt))(st.as_mut_ptr());
    let mut w = i;
    for &c in b"startup_" { p[w] = c; w += 1; }
    for v in [st[4], st[5], st[6]] { p[w] = b'0' + (v / 10 % 10) as u8; p[w + 1] = b'0' + (v % 10) as u8; w += 2; }
    for &c in b".txt\0" { p[w] = c; w += 1; }
    ON.store(1, SeqCst);
    true
}

/// A line being built (up to 250 bytes; the rest is cut).
pub(crate) struct Line { b: [u8; 256], n: usize }
impl Line {
    pub(crate) fn new() -> Line { Line { b: [0; 256], n: 0 } }
    pub(crate) fn s(&mut self, t: &[u8]) { for &c in t { if c == 0 || self.n >= 250 { break; } self.b[self.n] = c; self.n += 1; } }
    pub(crate) fn int(&mut self, v: i32) { if v < 0 { self.s(b"-"); } self.dec(v.unsigned_abs() as usize); }
    pub(crate) fn dec(&mut self, v: usize) {
        let mut d = [0u8; 10]; let mut k = 0; let mut x = v;
        loop { d[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 { break; } }
        while k > 0 { k -= 1; self.s(&[d[k]]); }
    }
    fn hex(&mut self, v: usize, digits: usize) {
        self.s(b"0x");
        for s in (0..digits).rev() { let h = (v >> (s * 4)) & 0xf; self.s(&[if h < 10 { b'0' + h as u8 } else { b'a' + h as u8 - 10 }]); }
    }
}

/// "<ms> " at the start of a line.
pub(crate) unsafe fn head(l: &mut Line) {
    let ms = ((core::mem::transmute::<usize, FnTicks>(F[3]))() as usize).wrapping_sub(T0.load(SeqCst));
    l.dec(ms); l.s(b" ");
}

/// Append the line + CRLF to the file (opened and closed for this line).
pub(crate) unsafe fn emit(l: &mut Line) {
    l.b[l.n] = b'\r'; l.b[l.n + 1] = b'\n'; l.n += 2;
    // FILE_APPEND_DATA, share read/write, OPEN_ALWAYS (fails when the Feedback folder is missing -> log off)
    let h = (core::mem::transmute::<usize, FnCreateFile>(F[0]))(core::ptr::addr_of!(PATH) as *const u8, 4, 3, 0, 4, 0x80, 0);
    if h == -1 { ON.store(2, SeqCst); return; }
    let mut wr = 0u32;
    (core::mem::transmute::<usize, FnWrite>(F[1]))(h, l.b.as_ptr(), l.n as u32, &mut wr, 0);
    (core::mem::transmute::<usize, FnClose>(F[2]))(h);
}

/// Is the record being written?
pub(crate) fn on() -> bool { ON.load(SeqCst) == 1 }

/// A playtest build (c47menu.ini next to this plugin: [Menu] PlaytestDebug=1)?
unsafe fn playtest() -> bool {
    let Some(gp) = GPPI else { return false };
    let mut q = INI;
    let mut i = 0; let mut name = 0;
    while i < q.len() && q[i] != 0 { if q[i] == b'\\' { name = i + 1; } i += 1; }
    let f = b"c47menu.ini\0";
    if name == 0 || name + f.len() > q.len() { return false; }
    q[name..name + f.len()].copy_from_slice(f);
    gp(b"Menu\0".as_ptr(), b"PlaytestDebug\0".as_ptr(), 0, q.as_ptr()) != 0
}

/// Append "<ms> <text> <value as hex>" (value printed when `v` is Some).
pub(crate) unsafe fn stage(text: &[u8], v: Option<usize>) {
    if ON.load(SeqCst) != 1 { return; }
    let mut l = Line::new();
    head(&mut l);
    for &c in text.iter().take(80) { if c == 0 { break; } l.s(&[c]); }
    if let Some(v) = v { l.s(b" "); l.hex(v, 8); }
    emit(&mut l);
}

/// stage() only the first time `bit` is seen (polled stages: first frame, window in front).
pub(crate) unsafe fn stage_once(bit: usize, text: &[u8], v: Option<usize>) {
    if ONCE.fetch_or(bit, SeqCst) & bit == 0 { stage(text, v); }
}

/// Worker, right after init(): hook ExitProcess / TerminateProcess (only while the record is on).
pub(crate) unsafe fn hook_exit() {
    if ON.load(SeqCst) != 1 { return; }
    let k = module(b"kernel32.dll");
    let ge = export(k, b"GetEnvironmentVariableA");
    if ge != 0 {
        let mut v = [0u8; 4];
        if (core::mem::transmute::<usize, FnGetEnv>(ge))(b"C47GFX_EXITHOOK\0".as_ptr(), v.as_mut_ptr(), 4) == 1 && v[0] == b'0' {
            HOOKS.store(16, SeqCst); stage(b"exit hooks off (C47GFX_EXITHOOK=0)", None); return;
        }
    }
    let kb = module(b"kernelbase.dll");
    let x = [export(module(b"ntdll.dll"), b"RtlExitUserProcess"), export(kb, b"TerminateProcess"), export(k, b"GetModuleHandleExA"),
             export(k, b"GetModuleFileNameA"), export(k, b"VirtualQuery"), export(k, b"GetCurrentProcessId"), export(k, b"GetProcessId")];
    if x.iter().any(|&f| f == 0) { stage(b"exit hooks: an API is missing, not hooked", None); return; }
    XF = x;
    let jmp = |site: usize, to: usize| { let r = (to as u32).wrapping_sub(site as u32 + 5).to_le_bytes(); [0xe9, r[0], r[1], r[2], r[3]] };
    let ep = export(k, b"ExitProcess");
    let tp = export(k, b"TerminateProcess");
    let mut h = 0;
    // known prologues (5 whole instructions, nothing jumps into them): Windows 10 / 11 kernel32 (SysWOW64), and hotpatch
    for orig in [[0x55u8, 0x8b, 0xec, 0x6a, 0xff], [0x8b, 0xff, 0x55, 0x8b, 0xec]] {
        if ep != 0 && h & 1 == 0 && patch(ep, &orig, &jmp(ep, exit_hook as usize)) { h |= 1; }
        if tp != 0 && h & 2 == 0 && patch(tp, &orig, &jmp(tp, term_hook as usize)) { h |= 2; }
    }
    if h & 1 == 0 { h |= 4; } if h & 2 == 0 { h |= 8; }
    HOOKS.store(h, SeqCst);
    let mut l = Line::new(); head(&mut l);
    l.s(b"exit hooks: ExitProcess "); l.s(if h & 1 != 0 { b"in" } else { b"NOT in (unknown bytes)" });
    l.s(b", TerminateProcess "); l.s(if h & 2 != 0 { b"in" } else { b"NOT in (unknown bytes)" });
    emit(&mut l);
}

/// Are the n bytes from a committed and readable (VirtualQuery; one region after another when they cross into the next)?
unsafe fn readable(a: usize, n: usize) -> bool {
    let end = a + n;
    let mut p = a;
    while p < end {
        let mut mbi = [0u32; 7];                                   // MEMORY_BASIC_INFORMATION (32-bit)
        if (core::mem::transmute::<usize, FnVQuery>(XF[4]))(p, mbi.as_mut_ptr(), 28) == 0 { return false; }
        let prot = mbi[5];
        // MEM_COMMIT; PAGE_READONLY / READWRITE / WRITECOPY / EXECUTE_READ / _READWRITE / _WRITECOPY; no PAGE_GUARD
        if mbi[4] != 0x1000 || prot & 0xee == 0 || prot & 0x100 != 0 { return false; }
        let next = mbi[0] as usize + mbi[3] as usize;
        if next <= p { return false; }
        p = next;
    }
    true
}

/// Is v a return address: inside a loaded module, right after a call instruction? Its module base, or 0.
unsafe fn ret_addr(v: usize) -> usize {
    if v < 0x10000 { return 0; }
    let mut m = 0usize;
    // GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | UNCHANGED_REFCOUNT
    if (core::mem::transmute::<usize, FnModFromAddr>(XF[2]))(6, v, &mut m) == 0 || m == 0 || v < m + 0x1000 { return 0; }
    if !readable(v - 7, 7) { return 0; }                          // the bytes read below, v-7 .. v-1 (may cross a page)
    let b = |i: usize| *((v - i) as *const u8);
    let call = b(5) == 0xe8                                        // call rel32
        || (b(6) == 0xff && b(5) & 0x38 == 0x10)                   // call [disp32] / [reg+disp32]
        || (b(2) == 0xff && b(1) & 0xf8 == 0xd0)                   // call reg
        || (b(3) == 0xff && b(2) & 0x38 == 0x10 && b(2) & 0xc0 == 0x40)   // call [reg+disp8]
        || (b(7) == 0xff && b(6) & 0x38 == 0x10 && b(6) & 0x07 == 0x04);  // call [sib+disp32]
    if call { m } else { 0 }
}

/// "<ms> <what> code 0x... from mod+0x... < mod+0x... ..." - the stack scanned from `sp` up (at most 4 KB, inside its region).
unsafe fn record(what: &[u8], code: u32, sp: usize) {
    EXITS.fetch_add(1, SeqCst);
    callers(what, code, sp, 4);
}

/// The same line for a call that is not an exit but leads to one (startup-death-1224): System.dll's DestroyWindow and
/// PostQuitMessage (focus.rs hooks its two import slots). A game that quits through its own main loop (exit(1) from
/// System.dll+0x13b2d, as after WM_CLOSE) only said THAT it quit; with these two lines the record says who destroyed the
/// window: user32's DefWindowProc (a WM_CLOSE from outside) or game code. Up to 8 callers. No-op while the record is off
/// or the exit hooks' API table is empty (C47GFX_EXITHOOK=0).
pub(crate) unsafe fn note_call(what: &[u8], v: usize, sp: usize) {
    if ON.load(SeqCst) != 1 || XF[2] == 0 || XF[3] == 0 || XF[4] == 0 { return; }
    NOTES.fetch_add(1, SeqCst);
    callers(what, v as u32, sp, 8);
}

/// With the ExitProcess line: why System.dll's main loop (0xffad1f0) stopped. It runs a frame only while its message pump
/// (0xffb0b50) returns 1 and neither "quit asked" (sysinterface +6, set by Quit() 0xffb0bf0 and the engine restart
/// 0xffadf10) nor "engine reload" (+0x3bca, console command reloadengine) is set; else it calls exit(1) (0xffadff0). The
/// pump sets +0x3a44 on entry and clears it on its normal way out, so 1 here = it left through GetMessage's WM_QUIT (the
/// window's WM_DESTROY posts it, 0xffb0ebe, unless fixed step +0x38f1 is on). +0x3ac6 counts "Exception caught in main
/// loop". The window (+0xa89) is gone after a WM_DESTROY.
unsafe fn quit_facts() {
    if ON.load(SeqCst) != 1 { return; }
    let s = module(b"system.dll");
    if s == 0 { return; }
    let p = crate::u32at(crate::rl(0x0ffd_3024, 0x0ffa_0000, s));   // System.dll's import slot of Globals' g_pSysInterface (its WndProc reads it)
    if p < 0x0040_0000 || !crate::ok(p, 4) { return; }
    let si = crate::u32at(p);
    if !crate::ok(si, 0x3bcc) { return; }
    let b = |o: usize| *((si + o) as *const u8) as usize;
    let mut l = Line::new(); head(&mut l);
    l.s(b"quit facts: quit asked "); l.dec(b(6));
    l.s(b", engine reload "); l.dec(b(0x3bca));
    l.s(b", pump left by WM_QUIT "); l.dec(b(0x3a44));
    l.s(b", fixed step "); l.dec(b(0x38f1));
    l.s(b", focus count "); l.dec(crate::u32at(si + 0x3991));
    l.s(b", main loop exceptions "); l.dec(crate::u32at(si + 0x3ac6));
    let hw = crate::u32at(si + 0xa89);
    let iw = export(module(b"user32.dll"), b"IsWindow");
    l.s(b", game window ");
    if hw == 0 { l.s(b"none"); }
    else if iw != 0 && (core::mem::transmute::<usize, unsafe extern "system" fn(usize) -> i32>(iw))(hw) == 0 { l.s(b"destroyed"); }
    else { l.s(b"still there"); }
    emit(&mut l);
}

unsafe fn callers(what: &[u8], code: u32, sp: usize, depth: usize) {
    if ON.load(SeqCst) != 1 { return; }
    let mut l = Line::new(); head(&mut l);
    l.s(what); l.s(b" code "); l.hex(code as usize, 8);
    let mut mbi = [0u32; 7];                                       // MEMORY_BASIC_INFORMATION (32-bit)
    let mut top = sp + 4096;
    if (core::mem::transmute::<usize, FnVQuery>(XF[4]))(sp, mbi.as_mut_ptr(), 28) != 0 {
        top = top.min(mbi[0] as usize + mbi[3] as usize);
    }
    let mut a = sp & !3; let mut found = 0;
    while a + 4 <= top && found < depth {
        let v = *(a as *const u32) as usize;
        let m = ret_addr(v);
        if m != 0 {
            l.s(if found == 0 { b" from " } else { b" < " });
            let mut name = [0u8; 264];
            let n = (core::mem::transmute::<usize, FnGetModuleFileNameA>(XF[3]))(m, name.as_mut_ptr(), 260) as usize;
            let mut s = n.min(260); while s > 0 && name[s - 1] != b'\\' && name[s - 1] != b'/' { s -= 1; }
            if n > s { l.s(&name[s..n.min(260)]); } else { l.hex(m, 8); }
            l.s(b"+"); l.hex(v - m, 5);
            found += 1;
        }
        a += 4;
    }
    if found == 0 { l.s(b" (no caller found on the stack)"); }
    emit(&mut l);
}

/// kernel32!ExitProcess, jumped to from its first bytes: [esp] = the caller's return address.
unsafe extern "system" fn exit_hook(code: u32) -> ! {
    let mark = 0usize;
    record(b"ExitProcess", code, core::ptr::addr_of!(mark) as usize);
    quit_facts();
    (core::mem::transmute::<usize, FnExit>(XF[0]))(code)
}

/// kernel32!TerminateProcess: logged when it ends this process (the pseudo handle -1 or a handle to us).
unsafe extern "system" fn term_hook(h: isize, code: u32) -> i32 {
    let mark = 0usize;
    if h == -1 || (core::mem::transmute::<usize, FnPidOf>(XF[6]))(h) == (core::mem::transmute::<usize, FnPid>(XF[5]))() {
        record(b"TerminateProcess (this game)", code, core::ptr::addr_of!(mark) as usize);
    }
    (core::mem::transmute::<usize, FnTerm>(XF[1]))(h, code)
}

/// DllMain, DLL_PROCESS_DETACH at a process exit (the loader lock is held: a file append only).
pub(crate) unsafe fn detach() { stage(b"process exit (DLL detach)", None); }

/// Test export: 1 = logging to a file, 2 = off, 0 = not started.
#[no_mangle]
pub extern "system" fn c47gfx_startlog() -> usize { ON.load(SeqCst) }
/// Test export (Q40): 0 the hook bits (1 ExitProcess, 2 TerminateProcess, 4 / 8 their bytes unknown, 16 off by env),
/// 1 exits logged by the hooks.
#[no_mangle]
pub extern "system" fn c47gfx_exit_hooks(i: usize) -> usize { match i { 0 => HOOKS.load(SeqCst), 1 => EXITS.load(SeqCst), _ => NOTES.load(SeqCst) } }
/// A message that ends the game came out of its queue (focus.rs g_getmsg): one line, counted like note_call.
pub(crate) unsafe fn note_msg(text: &[u8], v: usize) {
    if ON.load(SeqCst) != 1 { return; }
    NOTES.fetch_add(1, SeqCst);
    stage(text, Some(v));
}
/// Test export (Q40): this game calls ExitProcess(code) now - as any game code would (through kernel32).
#[no_mangle]
pub unsafe extern "system" fn c47gfx_test_exit(code: usize) -> usize {
    let ep = export(module(b"kernel32.dll"), b"ExitProcess");
    if ep == 0 { return 0; }
    (core::mem::transmute::<usize, unsafe extern "system" fn(u32)>(ep))(code as u32);
    1
}
