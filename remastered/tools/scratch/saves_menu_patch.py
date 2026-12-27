"""Scratch (saves-menu, Q51 / Q52): apply the saves.rs + checkpoint.rs part of the saves-menu work AFTER sw-saves is
merged (those files belonged to sw-saves until then). Anchored text replacements; every anchor must match exactly once.
    python tools/scratch/saves_menu_patch.py [--check DIR]   (--check: only test the anchors against DIR/saves.rs and
                                                              DIR/checkpoint.rs, write nothing)
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(ROOT, "plugins", "c47menu", "src")

SAVES = [
# ---- constants and statics
("const ROWS: usize = 8;                                    // rows shown at once\n",
 "const ROWS: usize = 8;                                    // rows shown at once\n"
 "const QUICK_TAG: u32 = 0x1_0000;                           // Head.used: made by F5 (Q51); the save count is the low 16 bits\n"
 "const LIST_MAX: usize = 200;                               // rows of the all-missions list (main menu, Q52)\n"
 "static SV_QUICK_NEW: AtomicUsize = AtomicUsize::new(1);    // [Saves] QuickNewSlot: F5 = a new save every time (0: the old slot 99)\n"
 "static SV_SAVE_QUICK: AtomicUsize = AtomicUsize::new(0);   // the save being written is F5's\n"
 "static SV_ALL: AtomicUsize = AtomicUsize::new(0);          // the screen lists every mission's saves (main menu, Q52)\n"
 "static SV_LOAD_ONLY: AtomicUsize = AtomicUsize::new(0);    // the screen offers loads only (the game-over screen, Q50)\n"
 "static SV_MENU_DIFF: AtomicUsize = AtomicUsize::new(0);    // a main-menu load: the save's difficulty + 1, set when it is done\n"
 "static mut LIST_MI: [u8; LIST_MAX] = [0xff; LIST_MAX];     // all-missions list: each row's mission (saves_menu MISSIONS, 0xff unknown)\n"
 "static mut SV_MOUSE: (i32, i32, u32) = (-1, -1, 0);        // the pointer over the screen (client x, y; tick of its last move)\n"
 "static mut ROW_GEO: [f32; 6] = [0.0; 6];                   // the drawn rows: x0, x1, first row's y (GL, up), row height, client height, rows drawn\n"),
("static mut LIST: [Head; MAX_SLOTS] = [HEAD0; MAX_SLOTS];", "static mut LIST: [Head; LIST_MAX] = [HEAD0; LIST_MAX];"),
# ---- ini
("    SV_RESUME.store((int(b\"PatrolResume\\0\", 1) != 0) as usize, SeqCst);\n",
 "    SV_RESUME.store((int(b\"PatrolResume\\0\", 1) != 0) as usize, SeqCst);\n"
 "    SV_QUICK_NEW.store((int(b\"QuickNewSlot\\0\", 1) != 0) as usize, SeqCst);   // Q51 (0 = F5 overwrites one quicksave, as before)\n"),
# ---- tests: all-missions / load-only bits
("        | unsafe { LIST_N & 0xff } << 16 | (SV_LOADING.load(SeqCst) & 0xf) << 28",
 "        | unsafe { LIST_N & 0xff } << 16 | (SV_LOAD_ONLY.load(SeqCst) & 1) << 26 | (SV_ALL.load(SeqCst) & 1) << 27 | (SV_LOADING.load(SeqCst) & 0xf) << 28"),
# ---- messages
("const MSG_FALLING: usize = 16; const MSG_LOAD_NOT_YET: usize = 17; const MSG_ELEVATOR: usize = 18;",
 "const MSG_FALLING: usize = 16; const MSG_LOAD_NOT_YET: usize = 17; const MSG_ELEVATOR: usize = 18; const MSG_UNKNOWN: usize = 19;"),
("        MSG_ELEVATOR => b\"Can't save while the elevator is moving\\0\",\n",
 "        MSG_ELEVATOR => b\"Can't save while the elevator is moving\\0\",\n"
 "        MSG_UNKNOWN => b\"Unknown mission - load this save from inside its mission\\0\",\n"),
("MSG_NO_QUICK => b\"No quicksave in this mission\\0\"", "MSG_NO_QUICK => b\"No save to load in this mission\\0\""),
# ---- save: the quick tag, the mission index
("h.diff = SV_DIFF.load(SeqCst) as u32; h.used = used as u32;",
 "h.diff = SV_DIFF.load(SeqCst) as u32;\n    h.used = used as u32 | if SV_SAVE_QUICK.load(SeqCst) != 0 { QUICK_TAG } else { 0 };   // Q51: listed as a quicksave"),
("    if !written { return false; }\n    if sv_path(&mut path, level, slot, b\"bmp\", false) != 0 { bmp_write(&path); }\n",
 "    if !written { return false; }\n"
 "    crate::saves_menu::sm_note_level(nv, level, &path);         // levels.ini: which mission this fingerprint is (main-menu list)\n"
 "    if sv_path(&mut path, level, slot, b\"bmp\", false) != 0 { bmp_write(&path); }\n"),
("    SV_LOAD_USED.store(h.used as usize, SeqCst);", "    SV_LOAD_USED.store((h.used & 0xffff) as usize, SeqCst);"),
# ---- load: from any level (main menu)
(("unsafe fn sv_load_as(hwnd: usize, slot: usize, dead: bool) -> bool {\n    let nv = match &NAV { Some(n) => n, None => return false };\n    let level = level_print(nv) as u32;\n",
  "unsafe fn sv_load_as(hwnd: usize, slot: usize, dead: bool) -> bool {\n"
  "    let nv = match &NAV { Some(n) => n, None => return false };\n"
  "    sv_load_from(hwnd, level_print(nv) as u32, slot, dead as usize)\n"
  "}\n"
  "/// Read save `slot` of mission fingerprint `level` and start loading it. `how`: 0 in its mission, 1 47 dead there (a\n"
  "/// respawn), 2 + MISSIONS index = from the main menu (checkpoint.rs ck_menu_start: the menus into that mission first).\n"
  "unsafe fn sv_load_from(hwnd: usize, level: u32, slot: usize, how: usize) -> bool {\n"
  "    let dead = how == 1;\n"
  "    SV_MENU_DIFF.store(0, SeqCst);\n"),
 # with gameover (Q50) merged: sv_load_as already wraps sv_load_in(level, ...)
 ("unsafe fn sv_load_in(level: u32, hwnd: usize, slot: usize, dead: bool) -> bool {\n    let nv = match &NAV { Some(n) => n, None => return false };\n",
  "unsafe fn sv_load_in(level: u32, hwnd: usize, slot: usize, dead: bool) -> bool { sv_load_from(hwnd, level, slot, dead as usize) }\n"
  "/// Read save `slot` of mission fingerprint `level` and start loading it. `how`: 0 in its mission, 1 47 dead there (a\n"
  "/// respawn), 2 + MISSIONS index = from the main menu (checkpoint.rs ck_menu_start: the menus into that mission first).\n"
  "unsafe fn sv_load_from(hwnd: usize, level: u32, slot: usize, how: usize) -> bool {\n"
  "    let dead = how == 1;\n"
  "    SV_MENU_DIFF.store(0, SeqCst);\n")),
("    if !(if !dead && crate::checkpoint::ck_soft_ok() { crate::checkpoint::ck_soft_start(hwnd) } else { ck_start(hwnd, !dead) }) {",
 "    if !(if how >= 2 { crate::checkpoint::ck_menu_start(hwnd, how - 1) }\n"
 "         else if !dead && crate::checkpoint::ck_soft_ok() { crate::checkpoint::ck_soft_start(hwnd) } else { ck_start(hwnd, !dead) }) {"),
# ---- the load done: a main-menu load takes its save's difficulty
("        SV_DEFER.store(0, SeqCst); SV_MENU_ESC.store(0, SeqCst);\n        SV_LOADING.store(0, SeqCst); sv_place_living();\n",
 "        SV_DEFER.store(0, SeqCst); SV_MENU_ESC.store(0, SeqCst);\n        SV_LOADING.store(0, SeqCst); sv_place_living();\n"
 "        // a main-menu load (Q52): the save's difficulty from now on (the mission's start set the profile's)\n"
 "        let md = SV_MENU_DIFF.swap(0, SeqCst);\n"
 "        if md != 0 { crate::respawn::rp_set_difficulty(md - 1); }\n"),
# ---- F5: a new slot each time
("        if SV_UP.load(SeqCst) == 0 && pointer(nv).is_none() && !laptop_up() && can_save() {\n            if sv_save(QUICK) { say(MSG_QUICK); } else { say(block_msg(MSG_FAILED)); }\n        }\n",
 "        if SV_UP.load(SeqCst) == 0 && pointer(nv).is_none() && !laptop_up() && can_save() {\n"
 "            // Q51 (owner 12-22): every F5 is a NEW save in the first free slot - nothing is overwritten; all 98 used =\n"
 "            // \"slots full\" (delete one in the F6 screen). QuickNewSlot=0: the old one quicksave slot.\n"
 "            let slot = if SV_QUICK_NEW.load(SeqCst) != 0 { free_slot(level_print(nv) as u32) } else { Some(QUICK) };\n"
 "            match slot {\n"
 "                None => { say(MSG_FULL); SV_F5.store(7, SeqCst); }\n"
 "                Some(s) => {\n"
 "                    SV_SAVE_QUICK.store(1, SeqCst);\n"
 "                    let ok = sv_save(s);\n"
 "                    SV_SAVE_QUICK.store(0, SeqCst);\n"
 "                    if ok { say(MSG_QUICK); } else { say(block_msg(MSG_FAILED)); }\n"
 "                }\n"
 "            }\n"
 "        }\n"),
# ---- F9: the newest save
("        } else if slot_head(level_print(nv) as u32, QUICK).is_some() {\n            SV_PEND.store(QUICK + 1, SeqCst);",
 "        } else if let Some(slot) = newest_slot(level_print(nv) as u32) {\n            SV_PEND.store(slot + 1, SeqCst);"),
# ---- list helpers, rows
("unsafe fn rows() -> usize { (can_save() as usize) + LIST_N }\n/// The save behind row `r` (None = the \"New save\" row).\nunsafe fn row_save(r: usize) -> Option<Head> {\n    let cs = can_save() as usize;\n",
 "/// 1 = the \"+ New save\" row is shown (in a mission; not in the main menu's or the game-over screen's list).\n"
 "unsafe fn new_row() -> usize { (SV_ALL.load(SeqCst) == 0 && SV_LOAD_ONLY.load(SeqCst) == 0 && can_save()) as usize }\n"
 "unsafe fn rows() -> usize { new_row() + LIST_N }\n"
 "/// The save behind row `r` (None = the \"New save\" row).\nunsafe fn row_save(r: usize) -> Option<Head> {\n    let cs = new_row();\n"),
# ---- actions
("                let ow = can_save() && row_save(sel).map_or(false, |hd| hd.slot != 0 && hd.slot as usize != QUICK);\n                let ops: &[usize] = if ow { &[0, 1, 2] } else { &[0, 2] };\n",
 "                let ow = new_row() == 1 && row_save(sel).map_or(false, |hd| hd.slot != 0 && hd.slot as usize != QUICK);\n"
 "                let ops: &[usize] = if SV_LOAD_ONLY.load(SeqCst) != 0 { &[0] } else if ow { &[0, 1, 2] } else { &[0, 2] };\n"),
("                    if op == 0 {\n                        close_screen();\n                        SV_PEND.store(hd.slot as usize + 1, SeqCst);",
 "                    if op == 0 && SV_ALL.load(SeqCst) != 0 {\n"
 "                        let mi = (*core::ptr::addr_of!(LIST_MI))[sel - new_row()];\n"
 "                        if sv_menu_load(h, &hd, mi) { close_screen(); } \n"
 "                        return true;\n"
 "                    }\n"
 "                    if op == 0 && SV_LOAD_ONLY.load(SeqCst) != 0 {\n"
 "                        close_screen();\n"
 "{LO_LOAD}"
 "                        return true;\n"
 "                    }\n"
 "                    if op == 0 {\n                        close_screen();\n                        SV_PEND.store(hd.slot as usize + 1, SeqCst);"),
("                        say(MSG_DELETED);\n                    }\n                    sv_list(level_print(nv) as u32); select(sel);\n",
 "                        say(MSG_DELETED);\n                    }\n                    relist(nv); select(sel);\n"),
# ---- open / close
("unsafe fn open_screen() {\n    let nv = match &NAV { Some(n) => n, None => return };\n    gaks_install();\n",
 "unsafe fn open_screen() {\n    let nv = match &NAV { Some(n) => n, None => return };\n    SV_ALL.store(0, SeqCst); SV_LOAD_ONLY.store(0, SeqCst);\n    gaks_install();\n"),
("unsafe fn close_screen() {\n",
 "/// The main menu's \"Load game\" (saves_menu.rs, Q52; game thread): the screen over the main menu with every mission's\n"
 "/// saves of this profile, all difficulties, newest first; loads (and deletes) only.\n"
 "pub(crate) unsafe fn sv_open_all() {\n"
 "    if SV_ON.load(SeqCst) == 0 || SV_UP.load(SeqCst) != 0 || SV_LOADING.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 { return; }\n"
 "    gaks_install();\n"
 "    SV_ALL.store(1, SeqCst); SV_LOAD_ONLY.store(0, SeqCst);\n"
 "    sv_list_all();\n"
 "    SV_TOP.store(0, SeqCst); select(0); SV_HELD.store(0, SeqCst); SV_MOUSE = (-1, -1, 0);\n"
 "    SV_UP.store(1, SeqCst);\n"
 "}\n"
 "/// The game-over screen's \"Load save\" (death.rs, Q50; game thread): 47 dead with the failed end held - the screen with\n"
 "/// this mission's saves, loads only (without Q50's SV_DEATH_LEVEL: a load counts as a respawn). true = opened.\n"
 "pub(crate) unsafe fn sv_open_load_list(h: usize) -> bool {\n"
 "    if SV_ON.load(SeqCst) == 0 || SV_UP.load(SeqCst) != 0 || {LO_REFUSE} { return false; }\n"
 "    if SV_LOADING.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || RS_STATE.load(SeqCst) != 0 { return false; }\n"
 "    let nv = match &NAV { Some(n) => n, None => return false };\n"
 "    SV_HWND.store(h, SeqCst);\n"
 "    gaks_install();\n"
 "    SV_ALL.store(0, SeqCst); SV_LOAD_ONLY.store(1, SeqCst);\n"
 "    sv_list({LO_LEVEL});\n"
 "    SV_TOP.store(0, SeqCst); select(0); SV_HELD.store(0, SeqCst); SV_MOUSE = (-1, -1, 0);\n"
 "    SV_UP.store(1, SeqCst);\n"
 "    true\n"
 "}\n"
 "/// The list again after a delete (the screen's own mode).\n"
 "unsafe fn relist(nv: &Nav) {\n"
 "    if SV_ALL.load(SeqCst) != 0 { sv_list_all(); } else if SV_LOAD_ONLY.load(SeqCst) != 0 { sv_list({LO_LEVEL}); }\n"
 "    else { sv_list(level_print(nv) as u32); }\n"
 "}\n"
 "/// The newest save of this mission and difficulty (F5, the screen or the autosave: F9's pick, Q51), or the old\n"
 "/// quicksave slot with QuickNewSlot=0.\n"
 "unsafe fn newest_slot(level: u32) -> Option<usize> {\n"
 "    if SV_QUICK_NEW.load(SeqCst) == 0 { return slot_head(level, QUICK).map(|_| QUICK); }\n"
 "    sv_list(level);\n"
 "    if LIST_N > 0 { Some((*core::ptr::addr_of!(LIST))[0].slot as usize) } else { None }\n"
 "}\n"
 "/// Main menu (Q52): load `hd` of mission `mi` - the game's menus into that mission (checkpoint.rs menu route), then the\n"
 "/// save as any load; its difficulty when it is done. false = not started (the message says why).\n"
 "unsafe fn sv_menu_load(h: usize, hd: &Head, mi: u8) -> bool {\n"
 "    if mi as usize >= crate::saves_menu::MISSIONS.len() { say_long(MSG_UNKNOWN); return false; }\n"
 "    SV_HWND.store(h, SeqCst);\n"
 "    SV_USED.store(0, SeqCst); SV_RESP_USED.store(0, SeqCst);       // a fresh run of that mission (not the last one played)\n"
 "    c47menu_sv_set_difficulty(hd.diff as usize);\n"
 "    if !sv_load_from(h, hd.level, hd.slot as usize, 2 + mi as usize) { say_long(MSG_FAILED); return false; }\n"
 "    SV_MENU_DIFF.store(hd.diff as usize + 1, SeqCst);\n"
 "    ls_show();\n"
 "    say(MSG_LOADING);\n"
 "    true\n"
 "}\n"
 "/// Every save of this profile's folder, all missions and difficulties, into LIST newest first (+ LIST_MI).\n"
 "unsafe fn sv_list_all() {\n"
 "    let list = &mut *core::ptr::addr_of_mut!(LIST);\n"
 "    let mi = &mut *core::ptr::addr_of_mut!(LIST_MI);\n"
 "    let mut n = 0usize;\n"
 "    let mut base = [0u8; 300];\n"
 "    if sv_path(&mut base, 0, 0, b\"sav\", false) == 0 { LIST_N = 0; return; }\n"
 "    let hexv = |s: &[u8]| -> Option<u32> {\n"
 "        let mut v = 0u32;\n"
 "        for &c in s { v = v << 4 | match c { b'0'..=b'9' => c - b'0', b'a'..=b'f' => c - b'a' + 10, b'A'..=b'F' => c - b'A' + 10, _ => return None } as u32; }\n"
 "        Some(v)\n"
 "    };\n"
 "    crate::saves_menu::sm_each_file(&base, b\"m*_*.sav\\0\", &mut |name: &[u8]| {\n"
 "        // m<8 hex>_<2 digits>.sav (sv_path): 16 characters\n"
 "        if n >= LIST_MAX || name.len() != 16 || (name[0] | 0x20) != b'm' || name[9] != b'_' { return; }\n"
 "        let Some(level) = hexv(&name[1..9]) else { return };\n"
 "        if !name[10].is_ascii_digit() || !name[11].is_ascii_digit() { return; }\n"
 "        let slot = ((name[10] - b'0') * 10 + (name[11] - b'0')) as usize;\n"
 "        let mut path = [0u8; 300];\n"
 "        if sv_path(&mut path, level, slot, b\"sav\", false) == 0 { return; }\n"
 "        let mut h = HEAD0;\n"
 "        if !file_io(&path, false, &[(&mut h as *mut Head as *mut u8, core::mem::size_of::<Head>())]) || !head_ok(&h, level) || h.slot as usize != slot { return; }\n"
 "        list[n] = h; mi[n] = crate::saves_menu::sm_mission_of(level, &path).map_or(0xff, |m| m as u8); n += 1;\n"
 "    });\n"
 "    for i in 1..n {                                              // insertion sort, newest first\n"
 "        let mut j = i;\n"
 "        while j > 0 && time_key(&list[j - 1]) < time_key(&list[j]) { list.swap(j - 1, j); mi.swap(j - 1, j); j -= 1; }\n"
 "    }\n"
 "    LIST_N = n;\n"
 "}\n"
 "fn time_key(h: &Head) -> u64 {\n"
 "    let t = &h.time;\n"
 "    ((t[0] as u64) << 40) | ((t[1] as u64) << 36) | ((t[3] as u64) << 31) | ((t[4] as u64) << 26) | ((t[5] as u64) << 20)\n"
 "        | ((t[6] as u64) << 14) | (t[7] as u64 & 0x3fff)\n"
 "}\n"
 "/// The screen's row under client point (x, y) (the rows as drawn last), if any.\n"
 "unsafe fn row_at(x: i32, y: i32) -> Option<usize> {\n"
 "    let g = &*core::ptr::addr_of!(ROW_GEO);\n"
 "    if g[3] <= 0.0 { return None; }\n"
 "    let (fx, fy) = (x as f32, g[4] - y as f32);                  // GL y goes up\n"
 "    if fx < g[0] || fx > g[1] { return None; }\n"
 "    for k in 0..g[5] as usize {\n"
 "        let yr = g[2] - k as f32 * g[3];\n"
 "        if fy >= yr - g[3] * 0.35 && fy < yr + g[3] * 0.65 { return Some(SV_TOP.load(SeqCst) + k); }\n"
 "    }\n"
 "    None\n"
 "}\n"
 "/// Mouse over the screen in its menu modes (main menu, game over; Q52): hover picks a row, a left click does it, a right\n"
 "/// click is Back, the wheel scrolls. Clicks never reach the menu underneath. Some(eaten) for a mouse message.\n"
 "unsafe fn sv_mouse(h: usize, msg: u32, wp: usize, lp: isize) -> Option<bool> {\n"
 "    if SV_ALL.load(SeqCst) == 0 && SV_LOAD_ONLY.load(SeqCst) == 0 { return None; }\n"
 "    let (x, y) = ((lp & 0xffff) as i16 as i32, ((lp >> 16) & 0xffff) as i16 as i32);\n"
 "    match msg {\n"
 "        0x0200 => {                                                // move: the game's pointer moves too (it is hidden under the screen; ours is drawn)\n"
 "            SV_MOUSE = (x, y, now());\n"
 "            if let Some(r) = row_at(x, y) { if r < rows() && r != SV_SEL.load(SeqCst) { select(r); } }\n"
 "            Some(false)\n"
 "        }\n"
 "        0x0201 | 0x0203 | 0x0204 | 0x0206 => Some(true),\n"
 "        0x0202 => {\n"
 "            if let Some(r) = row_at(x, y) { if r < rows() { if r != SV_SEL.load(SeqCst) { select(r); } sv_action(h, Action::Accept, false); } }\n"
 "            Some(true)\n"
 "        }\n"
 "        0x0205 => { sv_action(h, Action::Back, false); Some(true) }\n"
 "        0x020A => { let d = (wp >> 16) as u16 as i16; sv_action(h, if d > 0 { Action::Up } else { Action::Down }, false); Some(true) }\n"
 "        _ => None,\n"
 "    }\n"
 "}\n"
 "unsafe fn close_screen() {\n"),
# ---- sv_key: the mouse while the screen is up
("    let down = msg == 0x0100 || msg == 0x0104;\n    let up = msg == 0x0101 || msg == 0x0105;\n    if !down && !up { return false; }\n",
 "    if SV_UP.load(SeqCst) != 0 && (0x0200..=0x020A).contains(&msg) { if let Some(r) = sv_mouse(h, msg, wp, lp) { return r; } }\n"
 "    let down = msg == 0x0100 || msg == 0x0104;\n    let up = msg == 0x0101 || msg == 0x0105;\n    if !down && !up { return false; }\n"),
# ---- drawing
("    tt.s(b\"SAVE / LOAD    \");\n    match diff {\n",
 "    tt.s(if SV_ALL.load(SeqCst) != 0 || SV_LOAD_ONLY.load(SeqCst) != 0 { &b\"LOAD GAME    \"[..] } else { b\"SAVE / LOAD    \" });\n"
 "    if SV_ALL.load(SeqCst) != 0 { tt.s(b\"every mission, newest first\"); } else {\n    match diff {\n"),
("        _ => { tt.s(b\"Professional: no saves\"); }\n    }\n    text(g, l + lh * 0.6, t - lh * 1.1, &tt, white);\n",
 "        _ => { tt.s(b\"Professional: no saves\"); }\n    }\n    }\n    text(g, l + lh * 0.6, t - lh * 1.1, &tt, white);\n"),
("    if n == 0 { let mut e = Txt::new(); e.s(b\"No saves in this mission yet\"); text(g, lx, y, &e, grey); }\n",
 "    if n == 0 { let mut e = Txt::new(); e.s(if SV_ALL.load(SeqCst) != 0 { &b\"No saves yet\"[..] } else { b\"No saves in this mission yet\" }); text(g, lx, y, &e, grey); }\n"
 "    *core::ptr::addr_of_mut!(ROW_GEO) = [lx - lh * 0.3, rx - lh * 0.4, y, lh, hh, ((top + ROWS).min(n) - top.min(n)) as f32];\n"),
("                if hd.slot == 0 { tx.s(b\"Autosave   \"); } else if hd.slot as usize == QUICK { tx.s(b\"Quicksave   \"); }\n                else { tx.s(b\"Save \").num(hd.slot as usize, 2).s(b\"   \"); }\n",
 "                if SV_ALL.load(SeqCst) != 0 {                    // the main menu: the mission first (its title under the picture)\n"
 "                    let mi = (*core::ptr::addr_of!(LIST_MI))[r - new_row()] as usize;\n"
 "                    tx.s(if mi < crate::saves_menu::MISSIONS.len() { crate::saves_menu::MISSIONS[mi].0 } else { &b\"????\"[..] }).s(b\"  \");\n"
 "                }\n"
 "                if SV_ALL.load(SeqCst) != 0 {                    // short: the row must fit left of the picture at 640x480\n"
 "                    if hd.slot == 0 { tx.s(b\"Auto  \"); } else if hd.slot as usize == QUICK || hd.used & QUICK_TAG != 0 { tx.s(b\"Quick \"); }\n"
 "                    else { tx.s(b\"Save  \"); }\n"
 "                    if hd.slot != 0 { tx.num(hd.slot as usize, 2); } else { tx.s(b\"  \"); }\n"
 "                    tx.s(b\"  \").num(hd.time[1] as usize, 2).s(b\"-\").num(hd.time[3] as usize, 2).s(b\" \")\n"
 "                        .num(hd.time[4] as usize, 2).s(b\":\").num(hd.time[5] as usize, 2);\n"
 "                } else {\n"
 "                if hd.slot == 0 { tx.s(b\"Autosave   \"); } else if hd.slot as usize == QUICK { tx.s(b\"Quicksave   \"); }\n"
 "                else if hd.used & QUICK_TAG != 0 { tx.s(b\"Quicksave \").num(hd.slot as usize, 2).s(b\"   \"); }\n"
 "                else { tx.s(b\"Save \").num(hd.slot as usize, 2).s(b\"   \"); }\n"),
("                time_txt(&mut tx, &hd.time);\n                if r == sel {\n",
 "                time_txt(&mut tx, &hd.time);\n                }\n"
 "                if r == sel && !(op == 0 && (SV_ALL.load(SeqCst) != 0 || SV_LOAD_ONLY.load(SeqCst) != 0)) {\n"),
("                    tx.s(match op { 0 => &b\"     < Load >\"[..], 1 => b\"     < Overwrite >\", _ => b\"     < Delete >\" });\n",
 "                    tx.s(match op { 0 => &b\"   < Load >\"[..], 1 => b\"   < Overwrite >\", _ => b\"   < Delete >\" });\n"),
("    let mut hint = Txt::new();\n    hint.s(b\"Up/Down pick   Left/Right: load, overwrite, delete   Enter: do it   Esc: back\");\n",
 "    // the picked save's mission and difficulty under the picture (the main menu's list)\n"
 "    if SV_ALL.load(SeqCst) != 0 { if let Some(hd) = row_save(sel) {\n"
 "        let mi = (*core::ptr::addr_of!(LIST_MI))[sel - new_row()] as usize;\n"
 "        let t = if mi < crate::saves_menu::MISSIONS.len() { crate::saves_menu::MISSIONS[mi].1 } else { &b\"Unknown mission\"[..] };\n"
 "        // long titles on two lines, split at the last space before 26 characters (the picture's width at 640x480)\n"
 "        let cut = if t.len() <= 26 { t.len() } else { (1..26).rev().find(|&i| t[i] == b' ').unwrap_or(t.len()) };\n"
 "        let mut a = Txt::new(); a.s(&t[..cut]); text(g, rx, py - lh * 2.2, &a, white);\n"
 "        let mut dy = 3.2;\n"
 "        if cut < t.len() { let mut a2 = Txt::new(); a2.s(&t[cut + 1..]); text(g, rx, py - lh * 3.2, &a2, white); dy = 4.2; }\n"
 "        let mut d = Txt::new(); d.s(match hd.diff { 0 => &b\"Easy\"[..], 1 => b\"Normal\", _ => b\"Professional\" }).s(b\"   \"); time_txt(&mut d, &hd.time);\n"
 "        text(g, rx, py - lh * dy, &d, grey);\n"
 "    } }\n"
 "    let mut hint = Txt::new();\n"
 "    if SV_ALL.load(SeqCst) != 0 || SV_LOAD_ONLY.load(SeqCst) != 0 { hint.s(b\"Up/Down, mouse: pick   Enter, click: load   Right: delete   Esc: back\"); }\n"
 "    else { hint.s(b\"Up/Down pick   Left/Right: load, overwrite, delete   Enter: do it   Esc: back\"); }\n"),
("        let mut m = Txt::new(); m.s(msg_text(id)); text(g, rx, py - lh * 1.2, &m, red);\n    }\n",
 "        let mut m = Txt::new(); m.s(msg_text(id)); text(g, rx, py - lh * 1.2, &m, red);\n    }\n"
 "    // our pointer (the game's is under the screen) in the menu modes, while the mouse is in use\n"
 "    let ms = *core::ptr::addr_of!(SV_MOUSE);\n"
 "    if (SV_ALL.load(SeqCst) != 0 || SV_LOAD_ONLY.load(SeqCst) != 0) && ms.0 >= 0 && now().wrapping_sub(ms.2) < 5000 {\n"
 "        let (mx, my) = (ms.0 as f32, hh - ms.1 as f32);\n"
 "        let s = (fh as f32 * 0.9).max(10.0);\n"
 "        (g.color)(0.0, 0.0, 0.0, 1.0); (x.rect)(mx - 1.0, my - s - 1.0, mx + s * 0.45 + 1.0, my + 1.0);\n"
 "        (g.color)(0.95, 0.95, 0.92, 1.0); (x.rect)(mx, my - s, mx + s * 0.45, my);\n"
 "    }\n"),
]

CHECKPOINT = [
("        if n >= 32 || u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }\n",
 "        if n >= 32 || u32at(b) != vt || u32at(b + 0x3c) & SHOWN == 0 { return; }\n"
 "        if u32at(b + 0xb4) as usize == crate::saves_menu::SM_ID { return; }   // the main menu's Load game (saves_menu.rs): not a stock button\n"),
("/// A QuitLevel load (bit 31) and the count of _Pre scenes pushed when it started.",
 "/// saves.rs, the main menu's \"Load game\" (Q52): a load that starts in the main menu - straight into the menu route\n"
 "/// (phase 5: Start game -> the profile -> level-list row `row` (LEVEL_ROWS index + 1) -> Ok), then the replay as for any\n"
 "/// load. No 47 to end, no restart.\n"
 "pub(crate) unsafe fn ck_menu_start(h: usize, row: usize) -> bool {\n"
 "    if !(*core::ptr::addr_of!(CK)).valid || RS_STATE.load(SeqCst) != 0 || CK_PHASE.load(SeqCst) != 0 || row == 0 || row > LEVEL_ROWS.len() { return false; }\n"
 "    let now = match TICKS { Some(t) => t(), None => return false };\n"
 "    crate::loadscreen::ls_load_start();\n"
 "    CK_OLD_HERO.store(0, SeqCst); CK_HERO_GONE.store(1, SeqCst); CK_WHY.store(0, SeqCst); CK_OPT_ESC.store(0, SeqCst); CK_OPT_AT.store(0, SeqCst);\n"
 "    CK_SEQ0.store(crate::airport::am_seq(), SeqCst); CK_QL_PRE0.store(0, SeqCst);\n"
 "    CK_ROW.store(row, SeqCst); CK_MR_N.store(0, SeqCst); CK_MR_STEP.store(0, SeqCst); RS_HWND.store(h, SeqCst);\n"
 "    CK_MR_AT.store(now.wrapping_add(500) as usize, SeqCst); CK_AT.store(now.wrapping_add(RS_BUDGET_MS) as usize, SeqCst);\n"
 "    CK_END.store(0, SeqCst); CK_S2_AT.store(0, SeqCst); CK_MENU_ROUTES.fetch_add(1, SeqCst);\n"
 "    CK_PHASE.store(5, SeqCst); CK_RUN_SINCE.store(0, SeqCst); CK_LOAD_AT.store(now as usize | 1, SeqCst); CK_STEP1.store(0, SeqCst);\n"
 "    ck_trace_reset(); ck_trace(1, 2);\n"
 "    true\n"
 "}\n"
 "/// A QuitLevel load (bit 31) and the count of _Pre scenes pushed when it started."),
]

# The load-only list (death.rs's "Load save"): with gameover (Q50) merged, the death laptop's level print is
# SV_DEATH_LEVEL (level_print there hashes the laptop scene) and its load uses no respawn (sv_gameover_load's way);
# without it, the old respawn route.
LO = {
    False: {"LO_REFUSE": "DH_HELD.load(SeqCst) == 0 || respawns_left() == 0",
            "LO_LEVEL": "level_print(nv) as u32",
            "LO_LOAD": "                        SV_DEATH_SLOT.store(hd.slot as usize + 1, SeqCst); SV_DEATH_FOR.store(DH_HELD.load(SeqCst), SeqCst);\n"
                       "                        if !sv_respawn(h) { say(MSG_FAILED); }\n"},
    True: {"LO_REFUSE": "SV_DEATH_LEVEL.load(SeqCst) == 0",
           "LO_LEVEL": "match SV_DEATH_LEVEL.load(SeqCst) { 0 => level_print(nv) as u32, l => l as u32 }",
           "LO_LOAD": "                        SV_HWND.store(h, SeqCst);\n"
                      "                        if sv_load_in(SV_DEATH_LEVEL.load(SeqCst) as u32, h, hd.slot as usize, true) { SV_KEEP.store(1, SeqCst); say(MSG_LOADING); }\n"
                      "                        else { say(MSG_FAILED); }\n"},
}

def apply(text, edits, name):
    bad = []
    lo = LO["static SV_DEATH_LEVEL" in text]
    for e in edits:
        alts = e if isinstance(e[0], tuple) else (e,)     # alternatives: the first whose anchor matches once
        for old, new in alts:
            if text.count(old) == 1: break
        else:
            bad.append((text.count(alts[0][0]), alts[0][0][:90])); continue
        for k, v in lo.items(): new = new.replace("{" + k + "}", v)
        text = text.replace(old, new)
    for c, o in bad: print("%s: anchor found %d times: %r" % (name, c, o))
    return text, not bad

def main():
    d = sys.argv[sys.argv.index("--check") + 1] if "--check" in sys.argv else SRC
    ok = True
    out = {}
    for fn, edits in (("saves.rs", SAVES), ("checkpoint.rs", CHECKPOINT)):
        t, good = apply(open(os.path.join(d, fn), encoding="utf-8").read(), edits, fn)
        ok &= good; out[fn] = t
    if not ok: sys.exit("anchors missing: nothing written")
    if "--check" in sys.argv: print("all anchors match once"); return
    for fn, t in out.items(): open(os.path.join(SRC, fn), "w", encoding="utf-8", newline="").write(t)
    print("patched", ", ".join(out))

if __name__ == "__main__":
    main()
