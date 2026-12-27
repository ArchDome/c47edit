//! c47menu: Messages overlay (SwapBuffers) and anisotropic filtering (glTexParameteri) (split out of lib.rs - see lib.rs for the feature list).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicIsize, AtomicUsize, Ordering::SeqCst};

// ---------------------------------------------------------------- Messages: short text on screen (OpenGL renderer)
// The game has no way for a plugin to show HUD text (see tasks/FIXES.md, "HUD messages"), so the plugin draws its own:
// RenderOpenGL.dll's import of GDI32 SwapBuffers is pointed at ov_swap, which draws the current message with the
// game's GL context (GDI font -> wglUseFontBitmaps display lists, all GL state pushed and popped) and then swaps.
// Other renderers: no messages. Shown: "Fast forward xN" while T is held; a quick key with nothing of its kind.
pub(crate) type FnGl0 = unsafe extern "system" fn();
pub(crate) type FnGl1 = unsafe extern "system" fn(u32);
pub(crate) type FnGl2i = unsafe extern "system" fn(u32, i32);
pub(crate) type FnGl2f = unsafe extern "system" fn(f32, f32);
pub(crate) type FnGl4f = unsafe extern "system" fn(f32, f32, f32, f32);
pub(crate) type FnGl4i = unsafe extern "system" fn(i32, i32, i32, i32);
pub(crate) type FnGlOrtho = unsafe extern "system" fn(f64, f64, f64, f64, f64, f64);
pub(crate) type FnGlCallLists = unsafe extern "system" fn(i32, u32, *const u8);
pub(crate) type FnGlGenLists = unsafe extern "system" fn(i32) -> u32;
pub(crate) type FnGlDeleteLists = unsafe extern "system" fn(u32, i32);
pub(crate) type FnUseFont = unsafe extern "system" fn(usize, u32, u32, u32) -> i32;
pub(crate) type FnGetCtx = unsafe extern "system" fn() -> usize;
pub(crate) type FnSwap = unsafe extern "system" fn(usize) -> i32;
pub(crate) type FnCreateFontA = unsafe extern "system" fn(i32, i32, i32, i32, i32, u32, u32, u32, u32, u32, u32, u32, u32, *const u8) -> usize;
pub(crate) type FnSelectObject = unsafe extern "system" fn(usize, usize) -> usize;
pub(crate) type FnDeleteObject = unsafe extern "system" fn(usize) -> i32;
pub(crate) type FnTextExtent = unsafe extern "system" fn(usize, *const u8, i32, *mut [i32; 2]) -> i32;
pub(crate) type FnWindowFromDC = unsafe extern "system" fn(usize) -> usize;

pub(crate) struct Gl {
    pub(crate) push_attrib: FnGl1, pub(crate) pop_attrib: FnGl0, pub(crate) push_cattrib: FnGl1, pub(crate) pop_cattrib: FnGl0, pub(crate) matrix_mode: FnGl1,
    pub(crate) push_matrix: FnGl0, pub(crate) pop_matrix: FnGl0, pub(crate) load_identity: FnGl0, pub(crate) ortho: FnGlOrtho, pub(crate) disable: FnGl1,
    pub(crate) color: FnGl4f, pub(crate) raster: FnGl2f, pub(crate) list_base: FnGl1, pub(crate) call_lists: FnGlCallLists, pub(crate) gen_lists: FnGlGenLists,
    pub(crate) delete_lists: FnGlDeleteLists, pub(crate) viewport: FnGl4i, pub(crate) pixel_store: FnGl2i, pub(crate) use_font: FnUseFont, pub(crate) get_ctx: FnGetCtx,
    pub(crate) create_font: FnCreateFontA, pub(crate) select: FnSelectObject, pub(crate) delete_obj: FnDeleteObject, pub(crate) extent: FnTextExtent,
    pub(crate) win_from_dc: FnWindowFromDC, pub(crate) client_rect: FnGetClientRect,
}
pub(crate) static mut GL: Option<Gl> = None;
pub(crate) static mut OV_REAL: usize = 0;                                     // the real SwapBuffers
pub(crate) static mut OV_CTX: usize = 0;                                      // context + font height the lists were made for
pub(crate) static mut OV_FH: i32 = 0;
pub(crate) static mut OV_FONT: usize = 0;
pub(crate) static mut OV_LISTS: u32 = 0;
const OV_N: usize = 4;                                                         // font sizes kept (ov_draw_pos)
static mut OV_SIZES: [(usize, i32, usize, u32); OV_N] = [(0, 0, 0, 0); OV_N];   // (context, font height, HFONT, lists)
static mut OV_NEXT: usize = 0;
pub(crate) static OV_FRAMES: AtomicUsize = AtomicUsize::new(0);              // frames a message was drawn on (tests)
pub(crate) static TOAST: AtomicUsize = AtomicUsize::new(0);                   // message id (index into toast_text)
pub(crate) static TOAST_UNTIL: AtomicUsize = AtomicUsize::new(0);             // GetTickCount when it goes away
pub(crate) static mut FF_TEXT: [u8; 24] = *b"Fast forward x4\0\0\0\0\0\0\0\0\0";
pub(crate) const TOAST_MS: u32 = 1500;
pub(crate) const TOAST_CK_SAVED: usize = 7;
pub(crate) const TOAST_CK_NONE: usize = 10;

pub(crate) unsafe fn toast(id: usize) {
    if let Some(t) = TICKS { TOAST_UNTIL.store(t().wrapping_add(TOAST_MS) as usize, SeqCst); TOAST.store(id, SeqCst); }
}

/// For tests: show message `id` (7 = "Checkpoint saved"); returns frames drawn with a message so far.
#[no_mangle]
pub extern "system" fn c47menu_toast(id: usize) -> usize { unsafe { if id != 0 { toast(id); } } OV_FRAMES.load(SeqCst) }

/// The text to draw now (zero-terminated), if any.
pub(crate) unsafe fn ov_text() -> Option<&'static [u8]> {
    if FF_ACTIVE.load(SeqCst) != 0 { return Some(&*core::ptr::addr_of!(FF_TEXT)); }
    if let Some(t) = dh_text() { return Some(t); }                  // mission failed: waiting (death.rs)
    if let Some(t) = cs_text() { return Some(t); }                  // a cutscene plays and a key was pressed (skip_hint.rs)
    let id = TOAST.load(SeqCst);
    if id == 0 { return crate::laptop::lsp_hint(); }                  // the briefing laptop: "Space: start the mission" (laptop.rs)
    if let Some(t) = TICKS {
        if t().wrapping_sub(TOAST_UNTIL.load(SeqCst) as u32) < 0x8000_0000 { TOAST.store(0, SeqCst); return crate::laptop::lsp_hint(); }
    }
    match id { TOAST_RS_ARM if pad_name_for(C_RESTART).is_some() => Some(press_text_for(3, C_RESTART, b"\0", b"Press ", b" again to restart the mission")),
               TOAST_RS_ARM => Some(match RS_KEY.load(SeqCst) { 0x7a => &b"Press F11 again to restart the mission\0"[..], 0x79 => b"Press F10 again to restart the mission\0",
                   0x78 => b"Press F9 again to restart the mission\0", _ => b"Press the key again to restart the mission\0" }), TOAST_RS_GO => Some(b"Restarting the mission\0"),
               TOAST_CK_SAVED => Some(b"Checkpoint saved\0"), TOAST_CK_NONE => Some(b"No checkpoint saved yet (F5)\0"),
               TOAST_SYR_EMPTY => Some(b"The syringe is empty\0"), TOAST_SYR_LAST => Some(b"One dose left in the syringe\0"),
               TOAST_SYR_TARGET => Some(b"A target must be eliminated, not put to sleep\0"),
               43 => Some(b"Alert: the guards are on edge and checking disguises\0"),
               44 => Some(b"Alarm: lockdown - the guards see through disguises quickly\0"),
               45 => Some(b"The alert has died down\0"),
               46 => Some(b"Your disguise is blown - this outfit is known now\0"),
               crate::coin::TOAST_NO_COIN => Some(b"You have no coin\0"),
               crate::cheats::TOAST_CHEAT => Some(&*core::ptr::addr_of!(crate::cheats::CH_TEXT)),   // cheats.rs
               crate::modern::TOAST_GRADE => Some(&*core::ptr::addr_of!(crate::modern::GRADE_TEXT)),   // F7 / F8 (modern.rs)
               crate::draw_dist::TOAST_DD => Some(&*core::ptr::addr_of!(crate::draw_dist::DD_TEXT)),   // [ and ] (draw_dist.rs)
               _ => None }
}

pub(crate) unsafe fn ov_draw(g: &Gl, hdc: usize, text: &[u8]) {
    if text.contains(&b'|') { ov_draw_prompt(g, hdc, text); return; }
    if cs_is(text) || crate::laptop::lsp_is(text) {                   // "Esc to skip" (playtest 007), "Space: start the mission": small, bottom left
        let mut r = [0i32; 4];
        let w = (g.win_from_dc)(hdc);
        if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
        ov_draw_pos(g, hdc, text, Some(r[2] as f32 / 40.0), Some(r[3] as f32 * 0.95), (1.0, 1.0, 1.0), 0.85);
        return;
    }
    ov_draw_pos(g, hdc, text, None, None, (0.92, 0.92, 0.88), 1.0);
}

/// Playtest 006 (owner: the death screen's prompts were tiny white text on a white screen): a message whose lines are
/// separated by '|' is drawn big (1.35x), white with a thick black outline (the same text drawn black at the eight
/// neighbours first), one line under the other, so it reads on any background. death.rs / saves.rs make such lines.
pub(crate) static mut OV_OFF: (f32, f32) = (0.0, 0.0);                       // pixel offset added by ov_draw_pos (the outline pass)
pub(crate) unsafe fn ov_draw_prompt(g: &Gl, hdc: usize, text: &[u8]) {
    let n = text.iter().position(|&c| c == 0).unwrap_or(text.len());
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let line_h = (if r[3] / 24 < 14 { 14 } else { r[3] / 24 }) as f32 * 1.35;
    let d = (line_h / 14.0 + 1.0) as i32 as f32;                                   // outline width in pixels
    for (i, line) in text[..n].split(|&c| c == b'|').enumerate() {
        let mut buf = [0u8; 128]; let m = line.len().min(127); buf[..m].copy_from_slice(&line[..m]);
        let y = r[3] as f32 / 6.0 + i as f32 * line_h * 1.25;                // from the top, like ov_draw
        for (dx, dy) in [(-d, -d), (d, -d), (-d, d), (d, d), (-d, 0.0), (d, 0.0), (0.0, -d), (0.0, d)] {
            OV_OFF = (dx, -dy);
            ov_draw_pos(g, hdc, &buf, None, Some(y), (0.0, 0.0, 0.0), 1.35);
        }
        OV_OFF = (0.0, 0.0);
        ov_draw_pos(g, hdc, &buf, None, Some(y), (1.0, 1.0, 1.0), 1.35);
    }
}

/// The same line of text anywhere: x = left edge in pixels (None = centred), y = baseline from the TOP in pixels
/// (None = the usual 1/6 down), colour, and a size factor (1.0 = the usual font; the font lists are made per size).
pub(crate) unsafe fn ov_draw_pos(g: &Gl, hdc: usize, text: &[u8], x: Option<f32>, y: Option<f32>, rgb: (f32, f32, f32), scale: f32) {
    let n = text.iter().position(|&c| c == 0).unwrap_or(text.len());
    if n == 0 { return; }
    let mut r = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut r) == 0 || r[2] < 64 || r[3] < 48 { return; }
    let (cw, ch) = (r[2], r[3]);
    let fh = (if ch / 24 < 14 { 14 } else { ch / 24 }) as f32;
    let fh = (fh * scale) as i32;
    let ctx = (g.get_ctx)();
    if ctx == 0 { return; }
    // load-speed lane (2026-12-08): font lists for up to OV_N sizes are kept. With one, a frame that drew two sizes (the
    // laptop rating: header + lines, rating.rs rt_mini) rebuilt the 96 glyph bitmaps through GDI (wglUseFontBitmaps ->
    // GetDIBits) twice every swap - also on every swap while a level loads (tools/re/thread_sampler.py).
    if ctx != OV_CTX || fh != OV_FH || OV_LISTS == 0 {
        let cache = &mut *core::ptr::addr_of_mut!(OV_SIZES);
        if let Some(e) = cache.iter().find(|e| e.0 == ctx && e.1 == fh && e.3 != 0) {
            OV_CTX = e.0; OV_FH = e.1; OV_FONT = e.2; OV_LISTS = e.3;
        }
    }
    if ctx != OV_CTX || fh != OV_FH || OV_LISTS == 0 {             // new context or size: make its font lists (in the oldest slot)
        let cache = &mut *core::ptr::addr_of_mut!(OV_SIZES);
        let slot = OV_NEXT % OV_N; OV_NEXT = OV_NEXT.wrapping_add(1);
        let old_e = cache[slot];
        if old_e.3 != 0 && old_e.0 == ctx { (g.delete_lists)(old_e.3, 96); }
        if old_e.2 != 0 { (g.delete_obj)(old_e.2); }
        cache[slot] = (0, 0, 0, 0);
        OV_FONT = (g.create_font)(-fh, 0, 0, 0, 700, 0, 0, 0, 0, 0, 0, 4, 0, b"Arial\0".as_ptr());
        OV_LISTS = (g.gen_lists)(96);
        OV_CTX = ctx; OV_FH = fh;
        cache[slot] = (ctx, fh, OV_FONT, OV_LISTS);
        if OV_FONT == 0 || OV_LISTS == 0 { cache[slot].3 = 0; return; }
        (g.push_cattrib)(1);                                        // GL_CLIENT_PIXEL_STORE_BIT
        for (p, v) in [(0x0cf5u32, 4i32), (0x0cf2, 0), (0x0cf3, 0), (0x0cf4, 0), (0x0cf1, 0), (0x0cf0, 0)] { (g.pixel_store)(p, v); }
        let old = (g.select)(hdc, OV_FONT);
        let made = (g.use_font)(hdc, 32, 96, OV_LISTS);
        (g.select)(hdc, old);
        (g.pop_cattrib)();
        if made == 0 { (g.delete_lists)(OV_LISTS, 96); OV_LISTS = 0; cache[slot].3 = 0; return; }
    }
    let mut ext = [0i32; 2];
    let old = (g.select)(hdc, OV_FONT);
    (g.extent)(hdc, text.as_ptr(), n as i32, &mut ext);
    (g.select)(hdc, old);
    let x = match x { Some(v) => v, None => ((cw - ext[0]) / 2) as f32 } + OV_OFF.0;
    let y = match y { Some(v) => ch as f32 - v, None => (ch - ch / 6) as f32 } + OV_OFF.1;                                   // baseline 1/6 down from the top
    (g.push_attrib)(0x000f_ffff);                                   // GL_ALL_ATTRIB_BITS
    (g.push_cattrib)(1);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, 0.0, ch as f64, -1.0, 1.0);
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, cw, ch);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0be2, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    (g.list_base)(OV_LISTS - 32);
    let sh = (fh / 12 + 1) as f32;
    (g.color)(0.0, 0.0, 0.0, 1.0); (g.raster)(x + sh, y - sh); (g.call_lists)(n as i32, 0x1401, text.as_ptr());
    (g.color)(rgb.0, rgb.1, rgb.2, 1.0); (g.raster)(x, y); (g.call_lists)(n as i32, 0x1401, text.as_ptr());
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)();
    (g.pop_attrib)();
    OV_FRAMES.fetch_add(1, SeqCst);
}

pub(crate) unsafe extern "system" fn ov_swap(hdc: usize) -> i32 {
    crate::perf::po_frame();                                        // frame timing first, before our own work (perf.rs)
    sd_frame();                                                     // syringe sleep: finishing hits (sedative.rs)
    kn_frame();                                                     // knife throws (knives.rs)
    da_frame();                                                     // disarm by shooting: drops / pickups (disarm.rs)
    crate::wall_blood::wb_frame();                                  // blood on the wall behind a man who is shot (wall_blood.rs)
    crate::first_person::rc_yaw_frame();                            // first-person recoil's sideways part
    fh_frame();                                                     // 47's hands: two-handed holster, always-aim (fp_hands.rs)
    co_frame();                                                     // coin throws / landings (coin.rs)
    hu_frame();                                                     // hunting AI: a guard lost 47 -> call the others (hunt.rs)
    crate::npc_collide::nc_frame();                                 // NPCs cannot walk into solid scenery (npc_collide.rs)
    crate::radio::rd_frame();                                       // jungle radio: reports, answers, patrols sent (radio.rs)
    sg_frame();                                                     // guards secure loose guns (secure_gun.rs)
    ta_frame();                                                     // hold-G throws of any item (throw_any.rs)
    crate::elevator::el_frame();                                    // a dragged body rides the elevator (elevator.rs)
    crate::bomb_save::bs_frame();                                   // C2_2: the bomb armed again after a load (bomb_save.rs)
    dh_frame();                                                     // shorter death camera (death.rs DeathCamSecs)
    hud_frame();                                                    // HUD auto-hide: game thread, mission frames only (hud_hide.rs)
    ca_tick();                                                      // cinematic cursor shown / hidden: the window's own thread (cursor_aim.rs)
    crate::save_state::ss_frame();                                  // scene bools mirrored, C4_3's plane (save_state.rs)
    if let Some(t) = TICKS { tt_frame(t()); }                       // training tips: seen list + input device (training_tips.rs)
    if let Some(g) = &GL { pt_swap(g, hdc); if !(ls_draw(g, hdc) || ck_curtain(g, hdc)) { sv_swap(g, hdc); crate::saves_menu::sm_frame(); crate::keyhole::kh_draw(g, hdc); sq_draw(g, hdc); sus_draw(g, hdc); ww_draw(g, hdc); ww_arrows(g, hdc); pf_frame(); crate::cheats::ch_frame(); nt_frame(); al_frame(); lp_frame(); fm_draw(g, hdc); rt_draw(g, hdc); crate::death::go_draw(g, hdc); crate::markers::mk_draw(g, hdc); crate::radio::rd_draw(g, hdc); map_pad_draw(g, hdc); sw_draw(g, hdc); air_draw(g, hdc); ng_draw(g, hdc); op_draw(g, hdc); crate::bino_dist::bd_draw(g, hdc); if let Some(t) = ov_text() { ov_draw(g, hdc, t); } pt_grab(g, hdc, false); pt_draw(g, hdc); crate::perf::po_draw(g, hdc); } else { pt_grab(g, hdc, true); } }   // checkpoint.rs curtain hides the rest; pt_grab: F12 snapshots get the HUD (playtest.rs)
    crate::modern::crt_frame();                                     // c47gfx: the CRT over the HUD + these overlays (CrtOnHud)
    let real: FnSwap = core::mem::transmute(OV_REAL);
    real(hdc)
}

/// The import slot `dll!func` of module `base` (0 = none).
pub(crate) unsafe fn iat_slot(base: *const u8, dll: &[u8], func: &[u8]) -> usize {
    let pe = base.add(rd32(base.add(0x3c)) as usize);
    let rva = rd32(pe.add(0x80)) as usize;
    if rva == 0 { return 0; }
    let mut d = base.add(rva);
    while rd32(d.add(12)) != 0 {
        let nm = base.add(rd32(d.add(12)) as usize);
        let mut same_dll = true;
        for i in 0..dll.len() { if (*nm.add(i)).to_ascii_lowercase() != dll[i] { same_dll = false; break; } }
        if same_dll && *nm.add(dll.len()) == 0 {
            let oft = rd32(d) as usize; let ft = rd32(d.add(16)) as usize;
            let names = base.add(if oft != 0 { oft } else { ft });
            let mut i = 0;
            loop {
                let e = rd32(names.add(4 * i)) as usize;
                if e == 0 { break; }
                if e & 0x8000_0000 == 0 {
                    let s = base.add(e + 2);
                    let mut j = 0; let mut m = true;
                    while j < func.len() { if *s.add(j) != func[j] { m = false; break; } j += 1; }
                    if m && *s.add(func.len()) == 0 { return base as usize + ft + 4 * i; }
                }
                i += 1;
            }
        }
        d = d.add(20);
    }
    0
}

// Anisotropic filtering: the Graphics menu's checkbox is the ini's Anisotropy (system.dll clamps it to 0..2) and
// RenderOpenGL passes that number straight on as glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAX_ANISOTROPY_EXT, n)
// (0xfb724cf) - so "on" meant 2x. RenderOpenGL's glTexParameteri import goes through af_tex: any anisotropy above 1
// becomes MaxAnisotropy (ini, default 16; the driver clamps it to what the card supports).
pub(crate) type FnTexParami = unsafe extern "system" fn(u32, u32, i32);
pub(crate) static mut AF_REAL: usize = 0;
pub(crate) static AF_MAX: AtomicUsize = AtomicUsize::new(16);
pub(crate) static AF_SEEN: AtomicUsize = AtomicUsize::new(0);                // for tests: last anisotropy asked for / set (lo/hi)
pub(crate) static AF_SYSI: AtomicUsize = AtomicUsize::new(0);               // &g_pSysInterface (its +0x45 = the menu setting)
pub(crate) unsafe extern "system" fn af_tex(target: u32, pname: u32, param: i32) {
    let real: FnTexParami = core::mem::transmute(AF_REAL);
    let m = AF_MAX.load(SeqCst) as i32;
    if pname == 0x84fe && param > 1 {
        let v = if m > param { m } else { param };
        AF_SEEN.store((param as usize & 0xffff) | ((v as usize & 0xffff) << 16), SeqCst);
        return real(target, pname, v);
    }
    real(target, pname, param);
    // the setter above only runs when the setting is applied (on the texture bound then); every texture gets its
    // filter set when it is created - add the anisotropy there, while the menu's setting is on
    if pname == 0x2801 {
        let sv = AF_SYSI.load(SeqCst);
        let si = if sv != 0 { u32at(sv) } else { 0 };
        if si != 0 && ok(si, 0x50) && ((si + 0x45) as *const i32).read_unaligned() > 0 {
            real(target, 0x84fe, m);
            AF_SEEN.store((AF_SEEN.load(SeqCst) & 0xffff) | ((m as usize & 0xffff) << 16) | (1 << 31), SeqCst);
        }
    }
}
#[no_mangle]
pub extern "system" fn c47menu_af() -> usize { AF_SEEN.load(SeqCst) }

pub(crate) unsafe fn af_install(vprot: FnVirtualProtect) -> bool {
    let rgl = module(b"renderopengl.dll");
    if rgl.is_null() { return false; }
    let slot = iat_slot(rgl, b"opengl32.dll", b"glTexParameteri");
    if slot == 0 { return false; }
    let p = slot as *mut usize;
    if p.read() == af_tex as usize { return true; }
    AF_REAL = p.read();
    // startup-death-1224: can't fault if the loader / another patcher takes the page back (vprot.rs write_nofault)
    let _ = vprot;
    crate::vprot::write_slot(p, af_tex as usize)
}

/// Once RenderOpenGL.dll is loaded: resolve the GL / GDI functions and redirect its SwapBuffers import.
pub(crate) unsafe fn ov_install(vprot: FnVirtualProtect) -> bool {
    let rgl = module(b"renderopengl.dll");
    let (gl, gdi, user) = (module(b"opengl32.dll"), module(b"gdi32.dll"), module(b"user32.dll"));
    if rgl.is_null() || gl.is_null() || gdi.is_null() || user.is_null() { return false; }
    let slot = iat_slot(rgl, b"gdi32.dll", b"SwapBuffers");
    if slot == 0 { return false; }
    let f = |m: *const u8, n: &[u8]| export(m, n);
    let names: [(*const u8, &[u8]); 26] = [(gl, b"glPushAttrib"), (gl, b"glPopAttrib"), (gl, b"glPushClientAttrib"),
        (gl, b"glPopClientAttrib"), (gl, b"glMatrixMode"), (gl, b"glPushMatrix"), (gl, b"glPopMatrix"),
        (gl, b"glLoadIdentity"), (gl, b"glOrtho"), (gl, b"glDisable"), (gl, b"glColor4f"), (gl, b"glRasterPos2f"),
        (gl, b"glListBase"), (gl, b"glCallLists"), (gl, b"glGenLists"), (gl, b"glDeleteLists"), (gl, b"glViewport"),
        (gl, b"glPixelStorei"), (gl, b"wglUseFontBitmapsA"), (gl, b"wglGetCurrentContext"), (gdi, b"CreateFontA"),
        (gdi, b"SelectObject"), (gdi, b"DeleteObject"), (gdi, b"GetTextExtentPoint32A"), (user, b"WindowFromDC"),
        (user, b"GetClientRect")];
    let mut a = [0usize; 26];
    for i in 0..26 { a[i] = f(names[i].0, names[i].1); if a[i] == 0 { return false; } }
    let t = |i: usize| a[i];
    GL = Some(Gl { push_attrib: core::mem::transmute(t(0)), pop_attrib: core::mem::transmute(t(1)),
        push_cattrib: core::mem::transmute(t(2)), pop_cattrib: core::mem::transmute(t(3)),
        matrix_mode: core::mem::transmute(t(4)), push_matrix: core::mem::transmute(t(5)),
        pop_matrix: core::mem::transmute(t(6)), load_identity: core::mem::transmute(t(7)),
        ortho: core::mem::transmute(t(8)), disable: core::mem::transmute(t(9)), color: core::mem::transmute(t(10)),
        raster: core::mem::transmute(t(11)), list_base: core::mem::transmute(t(12)),
        call_lists: core::mem::transmute(t(13)), gen_lists: core::mem::transmute(t(14)),
        delete_lists: core::mem::transmute(t(15)), viewport: core::mem::transmute(t(16)),
        pixel_store: core::mem::transmute(t(17)), use_font: core::mem::transmute(t(18)),
        get_ctx: core::mem::transmute(t(19)), create_font: core::mem::transmute(t(20)),
        select: core::mem::transmute(t(21)), delete_obj: core::mem::transmute(t(22)),
        extent: core::mem::transmute(t(23)), win_from_dc: core::mem::transmute(t(24)),
        client_rect: core::mem::transmute(t(25)) });
    let p = slot as *mut usize;
    OV_REAL = p.read();
    if OV_REAL == ov_swap as usize { return true; }
    // startup-death-1224: can't fault if the loader / another patcher takes the page back (vprot.rs write_nofault)
    let _ = vprot;
    if !crate::vprot::write_slot(p, ov_swap as usize) { GL = None; return false; }
    true
}
