//! c47menu: Checkpoint lite (tasks/FIXES.md "In-mission save / load", milestones c/d; prototype scratch/save_proto.py).
//!   F5 (CheckpointSaveKey) in a mission: remember 47 (position, facing, health, armour) and every dead character
//!       (its unique group name - the parent of its track-link object - plus body position and facing).
//!   F8 (CheckpointLoadKey): restart the mission the game's own way (QuickRestart's route: death screen -> briefing
//!       laptop -> power -> OK); once the mission runs again (the briefing laptop closed, no menu up for 1 s) the
//!       checkpoint is replayed on the game thread: 47 placed (vfunc 0x5a0(matrix, pos)) + health/armour, every dead
//!       one killed again (the scripts' Die native 0xfe009c0) and its body put back (vfunc 0x5a0) half a second later.
//! Also restored: 47's items (the laptop loadout the restart gives him is made the saved set) and each item's
//! reserve ammo (2026-11-30). Kept in memory and in <game>\c47_checkpoint.bin. Not restored (yet): clip ammo (full),
//! items with no template in the level's Items_Group, living NPCs' positions and routines, doors, alarms, scene values.
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

pub(crate) const VT_TLO: usize = 0x0fec_a998;                     // characters' track-link objects (headless TLO_VTABLE)
const DIE_NATIVE: usize = 0x0fe0_09c0;                 // thiscall, no args (scripts' Die)
pub(crate) const MAX_DEAD: usize = 64;
const DRESS_PATH: usize = 0x0fee_4f04;                 // "AllLevels/HitmanDress.zip\HitmanDress"
const MSG_CHANGED_CLOTHES: usize = 0x0fee_4eec;        // "Hitman_ChangedClothes"
const MSG_SRC_FILE: usize = 0x0fee_543c;               // the source-file string the level start passes with it
pub(crate) const WM_CK: u32 = 0x8000 + 0x0c48;          // WM_APP + x: wParam 1 = replay 47 + kills, 2 = place bodies

// 47's inventory (2026-11-30, scratch/inv_getlist.py + inv_add.py): the engine's own item messages, sent to 47 with
// hero vfunc 0x268(id, param) - ids from the message manager [sysi+0x59] vfunc 0xf8(name, file, line):
//   MSG_GETINVENTORYLIST(&list): list = 28-byte growable array (init HitmanDlc 0xfe7e8f0, fastcall; its own inline
//     storage follows the header); list+4 -> [?, ?, count, refs...] = 47's 'Item' wrappers (as Doors.cpp asks)
//   MSG_ADDITEMTOINVENTORY(template ref): what the level start does with the laptop loadout - template = child of
//     the "Items_Group" object ([sysi+0x59] vfunc 0x30 -> vfunc 0x9c(name, &ref)), by name via its vfunc 0x3fc
//   MSG_REMOVEITEMFROMINVENTORY(wrapper ref); a ref sits 4 bytes before its object
// A wrapper's first child (+0x70) is the item's model ("Uzi"); its template is the Items_Group child that has a child
// of that name ("SubUzi"). Reserve ammo per wrapper: hero vfunc 0x7d8(w) / 0x7dc(w, n). Clip ammo is not kept.
const LIST_INIT: usize = 0x0fe7_e8f0;
pub(crate) const MAX_ITEMS: usize = 24;
pub(crate) struct Item { pub(crate) tmpl: [u8; 48], pub(crate) ammo: i32 }
pub(crate) struct Dead { pub(crate) name: [u8; 48], pub(crate) pos: [f32; 3], pub(crate) mtx: [u8; 36] }
pub(crate) struct Ck {
    pub(crate) valid: bool, pub(crate) pos: [f32; 3], pub(crate) mtx: [u8; 36], pub(crate) hp: i32, pub(crate) ar: i32,
    pub(crate) dress: [u8; 48],                        // 47's outfit (vfunc 0x508: "Hero" = his own suit)
    pub(crate) n: usize, pub(crate) dead: [Dead; MAX_DEAD],
    pub(crate) ni: usize, pub(crate) items: [Item; MAX_ITEMS],   // ni = usize::MAX: inventory not read (keep loadout)
}
pub(crate) static mut CK: Ck = Ck { valid: false, pos: [0.0; 3], mtx: [0; 36], hp: 0, ar: 0, dress: [0; 48], n: 0,
    dead: [const { Dead { name: [0; 48], pos: [0.0; 3], mtx: [0; 36] } }; MAX_DEAD],
    ni: usize::MAX, items: [const { Item { tmpl: [0; 48], ammo: 0 } }; MAX_ITEMS] };
pub(crate) static CK_SAVE_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_LOAD_KEY: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_PHASE: AtomicUsize = AtomicUsize::new(0);  // 0 idle, 1 restarting, 2 waiting for the mission,
                                                                // 3 replayed 47 + kills (bodies due), 4 done
pub(crate) static CK_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_OLD_HERO: AtomicUsize = AtomicUsize::new(0);
static CK_STEP1: AtomicUsize = AtomicUsize::new(0);             // this load's step 1 (WM_CK 1) is done
pub(crate) static CK_DEFER: AtomicUsize = AtomicUsize::new(0);  // for tests: replay steps put off (hero_ids_ok)
#[no_mangle]
pub extern "system" fn c47menu_ck_defer() -> usize { CK_DEFER.load(SeqCst) }
pub(crate) static CK_RUN_SINCE: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_DBG: AtomicUsize = AtomicUsize::new(0);    // for tests: saves | loads << 8 | dead restored << 16

#[no_mangle]
pub extern "system" fn c47menu_checkpoint() -> usize { CK_DBG.load(SeqCst) | (CK_PHASE.load(SeqCst) << 28) }

// ---- the checkpoint file: <game>\c47_checkpoint.bin, so a checkpoint survives quitting the game.
// Stamped with a fingerprint of the level (FNV-1a over every character's group name, order-independent: XOR of the
// per-name hashes) - F8 only loads a file that belongs to the mission being played.
const CK_MAGIC: u32 = 0x4b43_3437;                     // "47CK"
pub(crate) static CK_LEVEL: AtomicUsize = AtomicUsize::new(0);   // fingerprint the checkpoint in memory belongs to
pub(crate) static CK_PRINT_HERE: AtomicUsize = AtomicUsize::new(0);
/// For tests: (fingerprint of the checkpoint in memory, fingerprint of the level at the last F8).
#[no_mangle]
pub extern "system" fn c47menu_ck_prints() -> u64 { ((CK_LEVEL.load(SeqCst) as u64) << 32) | CK_PRINT_HERE.load(SeqCst) as u64 }
type FnCreateFileA = unsafe extern "system" fn(*const u8, u32, u32, usize, u32, u32, usize) -> isize;
type FnRWFile = unsafe extern "system" fn(isize, *mut u8, u32, *mut u32, usize) -> i32;
type FnCloseHandle = unsafe extern "system" fn(isize) -> i32;

pub(crate) unsafe fn level_print(nv: &Nav) -> usize {
    let vt = rl(nv, VT_TLO);
    let mut acc: u32 = 0;
    for_objects(nv, &mut |t| {
        if u32at(t) != vt { return; }
        let nm = group_name(t);
        if !ok(nm, 1) { return; }
        let mut h: u32 = 0x811c_9dc5; let mut i = 0;
        while i < 64 { let c = *((nm + i) as *const u8); if c == 0 { break; } h = (h ^ c as u32).wrapping_mul(0x0100_0193); i += 1; }
        acc ^= h;
    });
    acc as usize
}

type FnGetModuleFileNameA2 = unsafe extern "system" fn(usize, *mut u8, u32) -> u32;
unsafe fn ck_path(out: &mut [u8; 300]) -> bool {
    // <folder of hitman.exe>\c47_checkpoint.bin (GetModuleFileNameA(NULL) = the game's own exe)
    let f = export(module(b"kernel32.dll"), b"GetModuleFileNameA");
    if f == 0 { return false; }
    let f: FnGetModuleFileNameA2 = core::mem::transmute(f);
    let n = f(0, out.as_mut_ptr(), 260) as usize;
    if n == 0 || n >= 260 { return false; }
    let mut cut = 0; let mut i = n;
    while i > 0 { i -= 1; if out[i] == b'\\' || out[i] == b'/' { cut = i + 1; break; } }
    if cut == 0 { return false; }
    for (j, c) in b"c47_checkpoint.bin\0".iter().enumerate() { out[cut + j] = *c; }
    true
}

unsafe fn ck_file(write: bool) -> bool {
    let k = module(b"kernel32.dll");
    let (cf, rw, ch) = (export(k, b"CreateFileA"), export(k, if write { &b"WriteFile"[..] } else { &b"ReadFile"[..] }), export(k, b"CloseHandle"));
    if cf == 0 || rw == 0 || ch == 0 { return false; }
    let mut path = [0u8; 300];
    if !ck_path(&mut path) { return false; }
    let cf: FnCreateFileA = core::mem::transmute(cf); let rw: FnRWFile = core::mem::transmute(rw);
    let ch: FnCloseHandle = core::mem::transmute(ch);
    let hf = if write { cf(path.as_ptr(), 0x4000_0000, 0, 0, 2, 0x80, 0) } else { cf(path.as_ptr(), 0x8000_0000, 1, 0, 3, 0x80, 0) };
    if hf == -1 { return false; }
    let ck = core::ptr::addr_of_mut!(CK) as *mut u8;
    let size = core::mem::size_of::<Ck>() as u32;
    let mut head = [CK_MAGIC, CK_LEVEL.load(SeqCst) as u32, size];
    let mut done = 0u32;
    let ok_ = if write {
        rw(hf, head.as_mut_ptr() as *mut u8, 12, &mut done, 0) != 0 && done == 12 && rw(hf, ck, size, &mut done, 0) != 0 && done == size
    } else {
        let mut tmp = [0u32; 3];
        let good = rw(hf, tmp.as_mut_ptr() as *mut u8, 12, &mut done, 0) != 0 && done == 12 && tmp[0] == CK_MAGIC && tmp[2] == size;
        good && { CK_LEVEL.store(tmp[1] as usize, SeqCst); rw(hf, ck, size, &mut done, 0) != 0 && done == size }
    };
    ch(hf);
    ok_
}

pub(crate) unsafe fn group_name(tlo: usize) -> usize { let p = u32at(tlo + 0x44); if ok(p, 0x40) { u32at(p + 0x34) } else { 0 } }
pub(crate) unsafe fn same_name(a: usize, b: &[u8; 48]) -> bool {
    if !ok(a, 1) { return false; }
    for i in 0..48 { let c = *((a + i) as *const u8); if c != b[i] { return false; } if c == 0 { return true; } }
    false
}

unsafe fn cstr_eq(a: usize, b: usize) -> bool {
    if !ok(a, 1) || !ok(b, 1) { return false; }
    for i in 0..64 { let (x, y) = (*((a + i) as *const u8), *((b + i) as *const u8)); if x != y { return false; } if x == 0 { return true; } }
    false
}
pub(crate) unsafe fn obj_name(o: usize) -> usize { if ok(o, 0x74) { u32at(o + 0x34) } else { 0 } }
/// Object pointer for a ref (index in the low 18 bits, generation above; headless.obj), 0 if stale.
pub(crate) unsafe fn obj_of(nv: &Nav, r: usize) -> usize {
    let sm = u32at(nv.sysmem_var);
    if r == 0 || !ok(sm, 0x20) { return 0; }
    let (gen, tab, i) = (u32at(sm + 0x9), u32at(sm + 0xd), r & 0x3ffff);
    if !ok(gen, 0x40000 * 4) || !ok(tab, 0x40000 * 4) || u32at(gen + 4 * i) != r >> 18 { return 0; }
    u32at(tab + 4 * i)
}
pub(crate) unsafe fn msg_mgr(nv: &Nav) -> usize { let si = u32at(nv.sysi_var); if ok(si, 0x60) { let m = u32at(si + 0x59); if ok(m, 4) { return m; } } 0 }
/// Message id for a NUL-terminated name (message manager vfunc 0xf8(name, file, line), ret 0xc).
pub(crate) unsafe fn msg_id(nv: &Nav, name: &[u8]) -> usize {
    let mgr = msg_mgr(nv);
    if mgr == 0 { return 0; }
    let f: unsafe extern "thiscall" fn(usize, *const u8, usize, u32) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0xf8));
    f(mgr, name.as_ptr(), rl(nv, MSG_SRC_FILE), 0)
}
/// Hero vfunc 0x268(id, param, param2) (HitmanDlc 0fd64810, `ret 0xc`): hand 47 a message. The engine's own
/// callers push the two params before asking 0xf8 for the id (the "0, 0" in the decompile).
/// Is the engine's message table the one 47 was made with? 47 keeps the ids he registered for his item messages
/// (MSG_PUSHBUTTON at +0x2f8, then MSG_DROPITEM .. MSG_RELOADWEAPON; HitmanDlc 0xfda5e80). While a load's restart
/// is between scenes (the briefing laptop / the Pre scene coming up, a busy PC) msg_id answers from another table:
/// the replay's MSG_REMOVEITEMFROMINVENTORY reached 47 as MSG_PUSHBUTTON with a bare ref for its parameter block
/// and ended the game (HitmanDlc 0xfda5254; test_saves_alert, 3 games at once, 2026-12-02). No message to 47 then.
pub(crate) unsafe fn hero_ids_ok(nv: &Nav, h: usize) -> bool {
    if h == 0 || !ok(h, 0x3030) { return false; }
    let id = msg_id(nv, b"MSG_PUSHBUTTON\0");
    id != 0 && id == u32at(h + 0x2f8)
}
pub(crate) unsafe fn send_hero(h: usize, id: usize, param: usize) {
    if id == 0 { return; }
    let f: unsafe extern "thiscall" fn(usize, usize, usize, usize) = core::mem::transmute(u32at(u32at(h) + 0x268));
    f(h, id, param, 0);
}
/// 47's inventory wrappers into `out`; returns how many.
pub(crate) unsafe fn inventory(nv: &Nav, h: usize, out: &mut [usize; 64]) -> usize {
    let mut lst = [0u32; 256];                                   // header + the list's inline storage
    let init: unsafe extern "fastcall" fn(*mut u32) = core::mem::transmute(rl(nv, LIST_INIT));
    init(lst.as_mut_ptr());
    send_hero(h, msg_id(nv, b"MSG_GETINVENTORYLIST\0"), lst.as_mut_ptr() as usize);
    let d = lst[1] as usize; let mut k = 0;
    if ok(d, 12) {
        let n = u32at(d + 8).min(64);
        if ok(d, 12 + 4 * n) { for i in 0..n { let w = obj_of(nv, u32at(d + 12 + 4 * i)); if ok(w, 0x74) { out[k] = w; k += 1; } } }
    }
    if d != 0 && d != lst.as_ptr() as usize + 0x1c && ok(lst[0] as usize, 4) {
        // the list outgrew its inline storage: let its destructor free the heap block (flag 0 = not the object itself)
        let dtor: unsafe extern "thiscall" fn(*mut u32, u32) = core::mem::transmute(u32at(lst[0] as usize));
        dtor(lst.as_mut_ptr(), 0);
    }
    k
}
/// The "Items_Group" object (item templates), 0 if the level has none.
pub(crate) unsafe fn items_group(nv: &Nav) -> usize {
    let mgr = msg_mgr(nv);
    if mgr == 0 { return 0; }
    let dbf: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(mgr) + 0x30));
    let db = dbf(mgr);
    if !ok(db, 4) { return 0; }
    let mut r: u32 = 0;
    let find: unsafe extern "thiscall" fn(usize, *const u8, *mut u32) -> usize = core::mem::transmute(u32at(u32at(db) + 0x9c));
    find(db, b"Items_Group\0".as_ptr(), &mut r);
    let g = obj_of(nv, r as usize);
    if ok(g, 0x74) { g } else { 0 }
}
/// The template (Items_Group child) whose children include the wrapper's model (+0x70).
pub(crate) unsafe fn template_of(grp: usize, w: usize) -> usize {
    let model = obj_name(u32at(w + 0x70));
    if model == 0 { return 0; }
    let mut t = u32at(grp + 0x70); let mut guard = 0;
    while ok(t, 0x74) && guard < 256 {
        let mut c = u32at(t + 0x70); let mut g2 = 0;
        while ok(c, 0x74) && g2 < 256 { if cstr_eq(obj_name(c), model) { return t; } c = u32at(c + 0x48); g2 += 1; }
        t = u32at(t + 0x48); guard += 1;
    }
    0
}
unsafe fn reserve(h: usize, w: usize) -> i32 {
    let f: unsafe extern "thiscall" fn(usize, usize) -> i32 = core::mem::transmute(u32at(u32at(h) + 0x7d8)); f(h, w)
}

pub(crate) static CK_ITEMS_DBG: AtomicUsize = AtomicUsize::new(0);  // for tests: saved items | added << 8 | removed << 16 | ammo set << 24
#[no_mangle]
pub extern "system" fn c47menu_ck_items() -> usize { CK_ITEMS_DBG.load(SeqCst) }

/// Load step 1: make 47's items the saved ones - remove what the restart gave him that he didn't have, add what's
/// missing from its template. Items with no template in this level's Items_Group are left alone.
unsafe fn ck_items(nv: &Nav, h: usize, ck: &Ck) {
    let ni = ck.ni.min(MAX_ITEMS);
    let grp = items_group(nv);
    if grp == 0 { return; }
    let mut ws = [0usize; 64];
    let n = inventory(nv, h, &mut ws);
    let mut have = [false; MAX_ITEMS];
    let (mut added, mut removed) = (0usize, 0usize);
    let rm = msg_id(nv, b"MSG_REMOVEITEMFROMINVENTORY\0");
    for &w in ws[..n].iter() {
        let tn = obj_name(template_of(grp, w));
        if tn == 0 { continue; }
        match (0..ni).find(|&i| !have[i] && same_name(tn, &ck.items[i].tmpl)) {
            Some(i) => have[i] = true,
            None => { if ok(w - 4, 4) { let r = u32at(w - 4); if r != 0 { send_hero(h, rm, r); removed += 1; } } }
        }
    }
    let add = msg_id(nv, b"MSG_ADDITEMTOINVENTORY\0");
    let find: unsafe extern "thiscall" fn(usize, *const u8, usize) -> usize = core::mem::transmute(u32at(u32at(grp) + 0x3fc));
    for i in 0..ni {
        if have[i] || ck.items[i].tmpl[0] == 0 { continue; }
        let t = find(grp, ck.items[i].tmpl.as_ptr(), 0);
        if ok(t - 4, 8) { let r = u32at(t - 4); if r != 0 { send_hero(h, add, r); added += 1; } }
    }
    CK_ITEMS_DBG.store(ni | (added << 8) | (removed << 16), SeqCst);
}

/// Load step 2 (half a second later): each item's reserve ammo as saved.
unsafe fn ck_ammo(nv: &Nav, h: usize, ck: &Ck) {
    let ni = ck.ni.min(MAX_ITEMS);
    let grp = items_group(nv);
    if grp == 0 { return; }
    let mut ws = [0usize; 64];
    let n = inventory(nv, h, &mut ws);
    let mut used = [false; MAX_ITEMS]; let mut set = 0usize;
    let put: unsafe extern "thiscall" fn(usize, usize, i32) = core::mem::transmute(u32at(u32at(h) + 0x7dc));
    for &w in ws[..n].iter() {
        let tn = obj_name(template_of(grp, w));
        if tn == 0 { continue; }
        if let Some(i) = (0..ni).find(|&i| !used[i] && same_name(tn, &ck.items[i].tmpl)) {
            used[i] = true;
            if reserve(h, w) != ck.items[i].ammo { put(h, w, ck.items[i].ammo); }
            set += 1;
        }
    }
    CK_ITEMS_DBG.fetch_or(set << 24, SeqCst);
}

/// Game thread (window hook): F5 in a mission.
pub(crate) unsafe fn ck_save() -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    if !ck_capture(nv, &mut *core::ptr::addr_of_mut!(CK)) { return false; }
    CK_LEVEL.store(level_print(nv), SeqCst);
    ck_file(true);                                    // also on disk: survives quitting the game
    CK_DBG.fetch_add(1, SeqCst);
    true
}

/// The checkpoint record of the mission now into `ck` (no file, no counters; saves.rs uses it for its slots).
pub(crate) unsafe fn ck_capture(nv: &Nav, ck: &mut Ck) -> bool {
    let h = hero(nv);
    if h == 0 || !ok(h, 0x3030) || ((h + 0x3024) as *const i32).read_unaligned() <= 0 { return false; }
    for i in 0..3 { ck.pos[i] = f32at(h + 0x8e8 + 4 * i); }
    for i in 0..36 { ck.mtx[i] = *((h + 0x8c4 + i) as *const u8); }
    ck.hp = ((h + 0x3024) as *const i32).read_unaligned(); ck.ar = ((h + 0x3028) as *const i32).read_unaligned();
    ck.dress = [0; 48];
    let get: unsafe extern "thiscall" fn(usize) -> usize = core::mem::transmute(u32at(u32at(h) + 0x508));
    let d = get(h);
    if ok(d, 1) { for i in 0..47 { let c = *((d + i) as *const u8); ck.dress[i] = c; if c == 0 { break; } } }
    // inventory: each item's template name + reserve ammo (an empty / failed read keeps the laptop loadout on F8)
    ck.ni = usize::MAX;
    let grp = items_group(nv);
    let mut ws = [0usize; 64];
    let nw = if grp != 0 { inventory(nv, h, &mut ws) } else { 0 };
    if nw > 0 {
        ck.ni = 0;
        for &w in ws[..nw].iter() {
            if ck.ni >= MAX_ITEMS { break; }
            let tn = obj_name(template_of(grp, w));
            if !ok(tn, 1) { continue; }
            let it = &mut ck.items[ck.ni];
            it.tmpl = [0; 48];
            for i in 0..47 { let c = *((tn + i) as *const u8); it.tmpl[i] = c; if c == 0 { break; } }
            it.ammo = reserve(h, w); ck.ni += 1;
        }
    }
    CK_ITEMS_DBG.store(if ck.ni == usize::MAX { 0xff } else { ck.ni }, SeqCst);
    ck.n = 0;
    let vt = rl(nv, VT_TLO);
    for_objects(nv, &mut |t| {
        if ck.n >= MAX_DEAD || u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) == 0 { return; }
        let nm = group_name(t); let par = u32at(t + 0x44);
        if nm == 0 || !ok(par, 0x20) { return; }
        let d = &mut ck.dead[ck.n];
        d.name = [0; 48];
        for i in 0..47 { let c = *((nm + i) as *const u8); d.name[i] = c; if c == 0 { break; } }
        for i in 0..3 { d.pos[i] = f32at(par + 8 + 4 * i); }
        for i in 0..36 { d.mtx[i] = *((t + 0x8c4 + i) as *const u8); }
        ck.n += 1;
    });
    ck.valid = true;
    true
}

/// Game thread: is there a checkpoint for THIS mission (in memory, else from the file)?
pub(crate) unsafe fn ck_available() -> bool {
    let nv = match &NAV { Some(n) => n, None => return false };
    let here = level_print(nv);
    if (*core::ptr::addr_of!(CK)).valid && CK_LEVEL.load(SeqCst) == here { return true; }
    let read = ck_file(false);
    CK_DBG.fetch_or(if read { 1 << 24 } else { 1 << 26 }, SeqCst);             // for tests: file read / not read
    if read && CK_LEVEL.load(SeqCst) == here { CK_DBG.fetch_or(1 << 25, SeqCst); }
    CK_PRINT_HERE.store(here, SeqCst);
    let ok_ = read && (*core::ptr::addr_of!(CK)).valid && CK_LEVEL.load(SeqCst) == here
        && (*core::ptr::addr_of!(CK)).n <= MAX_DEAD;
    if !ok_ { (*core::ptr::addr_of_mut!(CK)).valid = false; }
    ok_
}

/// vfunc 0x5a0(&matrix3x3 (+16 spare bytes), &pos (+4 spare)) - the scripts' SetAbsolutePosition / MoveHitman call.
pub(crate) unsafe fn place(obj: usize, mtx: &[u8; 36], pos: &[f32; 3]) {
    let mut m = [0u8; 52]; m[..36].copy_from_slice(mtx);
    let p = [pos[0], pos[1], pos[2], 0.0f32];
    let f: unsafe extern "thiscall" fn(usize, *const u8, *const f32) = core::mem::transmute(u32at(u32at(obj) + 0x5a0));
    f(obj, m.as_ptr(), p.as_ptr());
}

/// Game thread: F8 - start the restart (QuickRestart's state machine) with a replay pending.
pub(crate) unsafe fn ck_load(h: usize) -> bool { ck_start(h, true) }
/// `kill` false: 47 is already dead (saves.rs respawn from the death screen; the caller then lets the held failed
/// end run, which brings up the briefing laptop the restart presses through).
pub(crate) unsafe fn ck_start(h: usize, kill: bool) -> bool {
    if !(*core::ptr::addr_of!(CK)).valid || RS_STATE.load(SeqCst) != 0 { return false; }
    let nv = match &NAV { Some(n) => n, None => return false };
    let old = hero(nv);
    if kill && !rs_kill() { return false; }
    let now = match TICKS { Some(t) => t(), None => return false };
    CK_OLD_HERO.store(old, SeqCst);
    RS_HWND.store(h, SeqCst); RS_AT.store(now.wrapping_add(2500) as usize, SeqCst);
    RS_UNTIL.store(now.wrapping_add(60_000) as usize, SeqCst); RS_STATE.store(1, SeqCst);
    CK_PHASE.store(1, SeqCst); CK_RUN_SINCE.store(0, SeqCst); CK_LOAD_AT.store(now as usize | 1, SeqCst); CK_STEP1.store(0, SeqCst);
    true
}

// ---- the curtain (playtest 004: "loading a checkpoint must skip the death screen - confusing"): the load still goes
// the game's own way (47 dies -> death screen -> briefing laptop -> OK -> fresh level, see restart.rs: switching the
// scene directly ends the process), but from F8 until the replay is done (phases 1-3, at most CURTAIN_MS) every frame
// is cleared to black with "Loading the checkpoint" on it, drawn in the overlay's SwapBuffers hook (overlay.rs).
pub(crate) static CK_LOAD_AT: AtomicUsize = AtomicUsize::new(0);
pub(crate) static CK_CURTAIN_FRAMES: AtomicUsize = AtomicUsize::new(0);    // for tests
const CURTAIN_MS: u32 = 75_000;
static mut GL_CLEAR: usize = 0;
static mut GL_CLEAR_COLOR: usize = 0;
#[no_mangle]
pub extern "system" fn c47menu_ck_curtain() -> usize { CK_CURTAIN_FRAMES.load(SeqCst) }

/// SwapBuffers hook (render thread = game thread): true = the curtain was drawn (no other message this frame).
pub(crate) unsafe fn ck_curtain(g: &Gl, hdc: usize) -> bool {
    let ph = CK_PHASE.load(SeqCst);
    if ph == 0 || ph > 3 { return false; }
    let now = match TICKS { Some(t) => t(), None => return false };
    let at = CK_LOAD_AT.load(SeqCst);
    if at == 0 || now.wrapping_sub(at as u32) > CURTAIN_MS { return false; }
    if GL_CLEAR == 0 || GL_CLEAR_COLOR == 0 {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return false; }
        GL_CLEAR = export(gl, b"glClear"); GL_CLEAR_COLOR = export(gl, b"glClearColor");
        if GL_CLEAR == 0 || GL_CLEAR_COLOR == 0 { return false; }
    }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 { return false; }
    let clear: FnGl1 = core::mem::transmute(GL_CLEAR);
    let color: FnGl4f = core::mem::transmute(GL_CLEAR_COLOR);
    (g.push_attrib)(0x000f_ffff);                                  // GL_ALL_ATTRIB_BITS (clear colour, scissor, ...)
    (g.disable)(0x0c11);                                           // GL_SCISSOR_TEST
    (g.viewport)(0, 0, r[2], r[3]);
    color(0.0, 0.0, 0.0, 1.0);
    clear(0x4000 | 0x100);                                         // colour + depth
    (g.pop_attrib)();
    ov_draw(g, hdc, b"Loading\0");
    CK_CURTAIN_FRAMES.fetch_add(1, SeqCst);
    true
}

/// Worker, every tick: after the restart, wait until the mission runs, then have the game thread replay.
pub(crate) unsafe fn ck_tick(now: u32) {
    let ph = CK_PHASE.load(SeqCst);
    if ph == 0 || ph == 4 { return; }
    let nv = match &NAV { Some(n) => n, None => { CK_PHASE.store(0, SeqCst); return } };
    let h = RS_HWND.load(SeqCst);
    match ph {
        1 => { if RS_STATE.load(SeqCst) == 0 { CK_PHASE.store(2, SeqCst); CK_AT.store(now.wrapping_add(120_000) as usize, SeqCst); } }
        2 => {
            if now.wrapping_sub(CK_AT.load(SeqCst) as u32) < 0x8000_0000 { CK_PHASE.store(0, SeqCst); return; }   // gave up
            let hr = hero(nv);
            let running = hr != 0 && hr != CK_OLD_HERO.load(SeqCst) && ok(hr, 0x3030)
                && ((hr + 0x3024) as *const i32).read_unaligned() > 0 && !laptop_up() && !menu_up_worker(now);
            if !running { CK_RUN_SINCE.store(0, SeqCst); return; }
            let since = CK_RUN_SINCE.load(SeqCst);
            if since == 0 { CK_RUN_SINCE.store(now as usize | 1, SeqCst); return; }
            if now.wrapping_sub(since as u32) < 1000 { return; }
            (nv.post.unwrap())(h, WM_CK, 1, 0);
            CK_PHASE.store(3, SeqCst); CK_AT.store(now.wrapping_add(500) as usize, SeqCst);
        }
        3 => {
            if now.wrapping_sub(CK_AT.load(SeqCst) as u32) < 0x8000_0000 {
                (nv.post.unwrap())(h, WM_CK, 2, 0); CK_PHASE.store(4, SeqCst);
            }
        }
        _ => {}
    }
}

/// Game thread: WM_CK from the worker. 1 = 47 + kills, 2 = put the bodies back.
pub(crate) unsafe fn ck_message(wp: usize) {
    if wp == 3 { sub_hide(); return; }                          // subtitles.rs: a stale line
    if wp == 5 { drown_now(); return; }
    if wp == 6 { map_hand_click(); return; }                    // laptop.rs: the map's pan hand                         // drown.rs: 47 in a fall out of the world
    if wp == 7 { hud_dot_hide(); return; }                      // hud_hide.rs: CenterDot=0
    if wp == 8 { hud_dot_show(); return; }                      // hud_hide.rs: CenterDot back on
    let nv = match &NAV { Some(n) => n, None => return };
    let ck = &*core::ptr::addr_of!(CK);
    if !ck.valid { CK_PHASE.store(0, SeqCst); return; }           // (phase 4 would otherwise stay set)
    let vt = rl(nv, VT_TLO);
    if wp == 1 {
        let h = hero(nv);
        // not 47's scene yet (hero_ids_ok): back to waiting for the running mission (a minute more at most)
        if h != 0 && !hero_ids_ok(nv, h) {
            if let Some(t) = TICKS { CK_AT.store(t().wrapping_add(60_000) as usize, SeqCst); }
            CK_STEP1.store(0, SeqCst); CK_RUN_SINCE.store(0, SeqCst); CK_PHASE.store(2, SeqCst); CK_DEFER.fetch_add(1, SeqCst);
            return;
        }
        CK_STEP1.store(1, SeqCst);
        if h != 0 && ok(h, 0x3030) {
            place(h, &ck.mtx, &ck.pos);
            ((h + 0x3024) as *mut i32).write_unaligned(ck.hp); ((h + 0x3028) as *mut i32).write_unaligned(ck.ar);
            // a disguise: what the level start does with strHitmanDress (HitmanDlc 0xfd06840) - vfunc 0x504(dress,
            // "AllLevels/HitmanDress.zip\HitmanDress"), then the "Hitman_ChangedClothes" message for the scripts
            if ck.dress[0] != 0 && &ck.dress[..5] != b"Hero\0" {
                let set: unsafe extern "thiscall" fn(usize, *const u8, usize) -> u32 = core::mem::transmute(u32at(u32at(h) + 0x504));
                if set(h, ck.dress.as_ptr(), rl(nv, DRESS_PATH)) != 0 {
                    // (signatures checked 2026-11-30 by their `ret n`: see msg_id / send_hero; the old call here
                // passed 0xf8 five arguments and 0x268 one, leaving the stack off by 4)
                let name = rl(nv, MSG_CHANGED_CLOTHES) as *const u8;
                send_hero(h, msg_id(nv, core::slice::from_raw_parts(name, 22)), 0);
                }
            }
            if ck.ni != usize::MAX { ck_items(nv, h, ck); }
        }
        let die: unsafe extern "thiscall" fn(usize) = core::mem::transmute(rl(nv, DIE_NATIVE));
        let mut killed = 0usize;
        for_objects(nv, &mut |t| {
            if u32at(t) != vt || !ok(t, 0x900) || *((t + 0x76e) as *const u8) != 0 { return; }
            let nm = group_name(t);
            if (0..ck.n).any(|i| same_name(nm, &ck.dead[i].name)) { die(t); killed += 1; }
        });
        CK_DBG.fetch_add((1 << 8) | (killed << 16), SeqCst);
        toast(TOAST_CK_LOADED);
    } else if wp == 2 {
        if CK_STEP1.load(SeqCst) == 0 { return; }                  // a step 2 posted before step 1 was put off
        let h = hero(nv);
        if h != 0 && !hero_ids_ok(nv, h) {                        // not 47's scene: again in half a second
            if let Some(t) = TICKS { CK_AT.store(t().wrapping_add(500) as usize, SeqCst); CK_PHASE.store(3, SeqCst); }
            CK_DEFER.fetch_add(1 << 8, SeqCst);
            return;
        }
        CK_STEP1.store(0, SeqCst);
        if ck.ni != usize::MAX && h != 0 && ok(h, 0x3030) { ck_ammo(nv, h, ck); }
        for_objects(nv, &mut |t| {
            if u32at(t) != vt || !ok(t, 0x900) { return; }
            let nm = group_name(t);
            if let Some(i) = (0..ck.n).find(|&i| same_name(nm, &ck.dead[i].name)) { place(t, &ck.dead[i].mtx, &ck.dead[i].pos); }
        });
        CK_PHASE.store(0, SeqCst);
    }
}
