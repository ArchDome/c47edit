"""Scratch: c47menu - hide the monitor picture a jumped quick pick leaves behind (see the comments inserted)."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "plugins", "c47menu", "src", "lib.rs")
s = open(p, encoding="utf-8").read()
BS = chr(92)

def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:60], s.count(old))
    s = s.replace(old, new)

rep("static QI_FAST: AtomicUsize = AtomicUsize::new(0);                // this pick jumped next to the target\n",
    "static QI_FAST: AtomicUsize = AtomicUsize::new(0);                // this pick jumped next to the target\n"
    "static QI_MPICS: AtomicUsize = AtomicUsize::new(0);               // the item menu's MonitorPics window\n"
    "static QI_CLEAN_AT: AtomicUsize = AtomicUsize::new(0);            // when to hide a picture a jump left behind\n")

sel = '            if ok(nm, 17) && core::slice::from_raw_parts(nm as *const u8, 17) == b"Inventory_Select' + BS + '0" { QI_SELBAR = b; }\n        }\n'
rep(sel, sel +
    "        if u32at(b + 0x44) == u32at(list + 0x44) && b != list {          // a sibling of the list\n"
    "            let nm = u32at(b + 0x34);\n"
    '            if ok(nm, 12) && core::slice::from_raw_parts(nm as *const u8, 12) == b"MonitorPics' + BS + '0" { QI_MPICS.store(b, SeqCst); }\n'
    "        }\n")

rep("    let slot = QI_SLOT.load(SeqCst);\n    if slot == 0 { return; }\n",
    "    // after a jumped pick: the game hides the monitor picture of the row it steps FROM, so the picture of the row\n"
    "    // the menu opened on stays up (under the weapon box) - hide MonitorPics and its pictures once the menu has\n"
    "    // closed, the state a stepped pick ends in. Atomic AND: the game thread may change other flag bits.\n"
    "    let clean = QI_CLEAN_AT.load(SeqCst);\n"
    "    if clean != 0 && now.wrapping_sub(clean as u32) < 0x8000_0000 {\n"
    "        QI_CLEAN_AT.store(0, SeqCst);\n"
    "        if let Some(nv) = &NAV {\n"
    "            let mp = QI_MPICS.load(SeqCst); let list = QI_LIST.load(SeqCst);\n"
    "            let closed = list != 0 && ok(list, 0x48) && u32at(list + 0x3c) & SHOWN == 0;\n"
    "            if mp != 0 && ok(mp, 0x48) && closed {\n"
    "                for_objects(nv, &mut |p| {\n"
    "                    if (p == mp || u32at(p + 0x44) == mp) && u32at(p + 0x3c) & SHOWN != 0 && (p + 0x3c) % 4 == 0 {\n"
    "                        (*((p + 0x3c) as *const core::sync::atomic::AtomicU32)).fetch_and(!(SHOWN as u32), SeqCst);\n"
    "                    }\n"
    "                });\n"
    "            }\n"
    "        }\n"
    "    }\n"
    "    let slot = QI_SLOT.load(SeqCst);\n    if slot == 0 { return; }\n")

rep("                QI_LAST.store(QI_NROWS | (ti << 8) | 0x8000_0000 | (QI_FAST.swap(0, SeqCst) << 30), SeqCst);   // bit 30 = jumped\n",
    "                let jumped = QI_FAST.swap(0, SeqCst);\n"
    "                QI_LAST.store(QI_NROWS | (ti << 8) | 0x8000_0000 | (jumped << 30), SeqCst);   // bit 30 = jumped\n"
    "                if jumped != 0 { QI_CLEAN_AT.store(now.wrapping_add(200) as usize | 1, SeqCst); }\n")
open(p, "w", encoding="utf-8").write(s)
print("ok", s.count(chr(0)))
