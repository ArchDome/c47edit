"""Scratch: c47menu quick items - do the selection jump on the game thread, like the game's own step.

The item menu's step (selection object vtable 0xfeb3a3c slot +0x7c, 0xfd16a90) un-highlights the old row
(old->vfunc 0x268(color [this+0xd8], 0, 0)), sets this+0x50, highlights the new row (new->vfunc 0x268(color, 1, 0))
and calls this->vfunc 0xa4. The monitor picture under the weapon box follows the row highlight, so writing +0x50
from the worker left the opening row's picture on screen. Now the worker only posts a request (QI_REQ = target
button) and the stub in slot +0x1c (the menu's per-frame update, game thread, ecx = the selection object) performs
those calls."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugins", "c47menu", "src", "lib.rs")
s = open(p, encoding="utf-8").read()

def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:70], s.count(old))
    s = s.replace(old, new)

# 1. request variable
rep("static QI_CTL: AtomicUsize = AtomicUsize::new(0);\n",
    "static QI_CTL: AtomicUsize = AtomicUsize::new(0);\n"
    "static QI_REQ: AtomicUsize = AtomicUsize::new(0);                 // jump request: target row button (0 = none)\n")

# 2. the stub
old_stub = """    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x89, 0x0d]); c.u32(QI_CTL.as_ptr() as usize);
    c.put(&[0xe9]); let at = mem as usize + c.n; c.u32(0);"""
new_stub = """    let req = QI_REQ.as_ptr() as usize;
    let mut c = Code { b: [0; 512], n: 0 };
    c.put(&[0x89, 0x0d]); c.u32(QI_CTL.as_ptr() as usize);           // mov [QI_CTL],ecx
    c.put(&[0x83, 0x3d]); c.u32(req); c.put(&[0x00]);                // cmp dword [QI_REQ],0
    c.put(&[0x74, 0x00]); let j_none = c.n;                          // je orig
    c.put(&[0x56, 0x8b, 0xf1]);                                      // push esi ; mov esi,ecx
    c.put(&[0x80, 0x7e, 0x24, 0x00]);                                // cmp byte [esi+0x24],0  (menu active, as the step checks)
    c.put(&[0x74, 0x00]); let j_off = c.n;                           // je done (request stays pending)
    c.put(&[0x8b, 0x4e, 0x50, 0x85, 0xc9]);                          // mov ecx,[esi+0x50] ; test ecx,ecx
    c.put(&[0x74, 0x00]); let j_noold = c.n;                         // je set
    c.put(&[0x8b, 0x01, 0x6a, 0x00, 0x6a, 0x00]);                    // mov eax,[ecx] ; push 0 ; push 0
    c.put(&[0xff, 0xb6, 0xd8, 0x00, 0x00, 0x00]);                    // push dword [esi+0xd8]
    c.put(&[0xff, 0x90, 0x68, 0x02, 0x00, 0x00]);                    // call [eax+0x268]   old row off
    c.b[j_noold - 1] = (c.n - j_noold) as u8;
    c.put(&[0x8b, 0x0d]); c.u32(req);                                // mov ecx,[QI_REQ]
    c.put(&[0x89, 0x4e, 0x50]);                                      // mov [esi+0x50],ecx
    c.put(&[0x8b, 0x01, 0x6a, 0x00, 0x6a, 0x01]);                    // mov eax,[ecx] ; push 0 ; push 1
    c.put(&[0xff, 0xb6, 0xd8, 0x00, 0x00, 0x00]);                    // push dword [esi+0xd8]
    c.put(&[0xff, 0x90, 0x68, 0x02, 0x00, 0x00]);                    // call [eax+0x268]   new row on
    c.put(&[0x8b, 0x06, 0x8b, 0xce]);                                // mov eax,[esi] ; mov ecx,esi
    c.put(&[0xff, 0x90, 0xa4, 0x00, 0x00, 0x00]);                    // call [eax+0xa4]    (as the step ends)
    c.put(&[0xc7, 0x05]); c.u32(req); c.u32(0);                      // mov dword [QI_REQ],0
    c.b[j_off - 1] = (c.n - j_off) as u8;
    c.put(&[0x8b, 0xce, 0x5e]);                                      // done: mov ecx,esi ; pop esi
    c.b[j_none - 1] = (c.n - j_none) as u8;
    c.put(&[0xe9]); let at = mem as usize + c.n; c.u32(0);           // orig: jmp original"""
rep(old_stub, new_stub)

# 3. worker: request the jump instead of writing +0x50
a = s.index("            // fast path: point the selection at the target and click at once (no visible stepping).")
b = s.index("            QI_PHASE.store(3, SeqCst);\n        }\n        3 => {")
s = s[:a] + """            // fast path: ask the stub to move the selection to the target on the game thread (what a PageDown step
            // does, in one go), then click. Only if the selection object looks right: its vtable, and +0x50 holding
            // one of this menu's rows. Target = item in hand: no jump, the click below takes it.
            let c = QI_CTL.load(SeqCst);
            if target != held && QI_HOOKED.load(SeqCst) == 1 && c != 0 && ok(c, 0x60) && u32at(c) == rl(nv, VT_SELCTL) {
                let cur = u32at(c + 0x50);
                if (0..QI_NROWS).any(|i| QI_ROWS[i].1 == cur) {
                    QI_REQ.store(QI_ROWS[target].1, SeqCst);
                    QI_REQ_UNTIL.store(now.wrapping_add(500) as usize, SeqCst);
                    QI_PHASE.store(6, SeqCst); QI_AT.store(now.wrapping_add(10) as usize, SeqCst);
                    return;
                }
            }
""" + s[b:]

# 4. phase 6: wait for the stub, then bar + highlight onto the target (as stepping leaves them) and click
rep("""        _ => {                                                   // release the click""",
"""        6 => {                                                   // jump done on the game thread? then click
            if QI_REQ.load(SeqCst) != 0 {
                if !open || now.wrapping_sub(QI_REQ_UNTIL.load(SeqCst) as u32) < 0x8000_0000 {
                    QI_REQ.store(0, SeqCst);                         // not taken: step the bar instead
                    QI_PHASE.store(if open { 3 } else { 0 }, SeqCst);
                    if !open { stop(false); }
                    return;
                }
                QI_AT.store(now.wrapping_add(10) as usize, SeqCst); return;
            }
            let ty = f32::from_bits(QI_TARGET.load(SeqCst) as u32);
            let ti = (0..QI_NROWS).find(|&i| QI_ROWS[i].0 == ty).unwrap_or(0);
            let by = QI_ROWS[ti].0 + 4.0;
            ((list + 0xd4) as *mut f32).write_unaligned(by);
            if QI_SELBAR != 0 && ok(QI_SELBAR, 0x10) { ((QI_SELBAR + 0xc) as *mut f32).write_unaligned(by); }
            let mut r = [0i32; 4]; (nv.rect.unwrap())(h, &mut r);
            let cc = (((r[3] / 2) as isize) << 16) | (r[2] / 2) as isize;
            (nv.post.unwrap())(h, 0x0201, 1, cc); CLICK_AT.store(cc as usize, SeqCst);
            QI_LAST.store(QI_NROWS | (ti << 8) | 0x4000_0000 | 0x8000_0000, SeqCst);   // bit 30 = jumped
            QI_PHASE.store(5, SeqCst); QI_AT.store(now.wrapping_add(50) as usize, SeqCst);
        }
        _ => {                                                   // release the click""")

# 5. QI_HOOKED + QI_REQ_UNTIL statics, hooked flag at setup
rep("static QI_REQ: AtomicUsize = AtomicUsize::new(0);                 // jump request: target row button (0 = none)\n",
    "static QI_REQ: AtomicUsize = AtomicUsize::new(0);                 // jump request: target row button (0 = none)\n"
    "static QI_REQ_UNTIL: AtomicUsize = AtomicUsize::new(0);           // give the stub until then\n"
    "static QI_HOOKED: AtomicUsize = AtomicUsize::new(0);              // 1 = the stub is in place\n")
rep("            if !mem.is_null() && qi_hook(mem, dlc, vprot) { state |= 64; }",
    "            if !mem.is_null() && qi_hook(mem, dlc, vprot) { QI_HOOKED.store(1, SeqCst); state |= 64; }")
open(p, "w", encoding="utf-8").write(s)
print("ok", s.count(chr(0)))
