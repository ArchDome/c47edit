//! c47menu: the stock Options screens show the mod's settings (owner's playtest 005 notes, 007;
//! tasks/SPEC_OPTIONS_AND_HUD.md sections 1-3, the parts that fit the stock screens):
//!   Sound & Music        "Subtitles" checkbox under "Enable speech"            c47menu.ini [Menu] Subtitles
//!   Graphics             "HUD size" (Auto, 1.00 .. 3.00), "HUD" (Shown /        c47hud.ini [HUD] Scale (c47hud_set_scale)
//!                        Hidden = F4, this session), "Centre dot" (On / Off)        c47menu.ini [HUD] CenterDot
//!   Mouse & Keyboard     "Item keys" panel right of the key list: the quick-key  c47menu.ini [Menu] Quick1Key..Quick7Key,
//!                        slots 1-7, Drag body, Take clothes (hints.rs follows)   DragKey, TakeClothesKey
//!                        slots 1-7; click one, press a key (Esc = keep, Backspace = none); a key another slot has is swapped
//! The screens are found by their sliders (SliderNrBuffers / SliderResolution / SliderMouseSpeed, vtable 0xfebbab0;
//! scratch/options_probe.py): the slider's place on screen against its stock 640x480 place gives where the rows go
//! (the widescreen fix centres the menus). Rows are drawn in the overlay's SwapBuffers hook (OpenGL; under D3D the ini
//! still works) in the stock look; clicks are tested against the game's own mouse pointer (what the player sees).
//! A change applies at once and is saved at once (the screen's Ok / Cancel are the game's own settings).
//! Left click = next value, right click = previous. Keyboard / controller: the arrows / D-pad reach the rows like
//! the stock buttons (menu.rs nav_step takes them as targets), RB / LB or Tab jump onto them and back, Accept = the
//! click, Left / Right on a value row = previous / next. ini [Menu] OptionsRows=1 (0 = off).
#![allow(unused_imports)]
use crate::*;
use core::sync::atomic::{AtomicUsize, AtomicIsize, Ordering::SeqCst};

static OP_ON: AtomicUsize = AtomicUsize::new(0);
pub(crate) static OP_SCREEN: AtomicUsize = AtomicUsize::new(0);                // 0 none, 1 sound, 2 graphics, 3 mouse & keyboard
static OP_SLIDER: AtomicUsize = AtomicUsize::new(0);
static OP_NEXT: AtomicUsize = AtomicUsize::new(0);
static OP_HOVER: AtomicUsize = AtomicUsize::new(0);                 // row id + 1
static OP_CAPTURE: AtomicUsize = AtomicUsize::new(0);               // quick-key slot + 1 waiting for a key
static OP_EAT_UP: AtomicUsize = AtomicUsize::new(0);                // the button-up message to swallow (0x202 / 0x205)
static OP_FRAMES: AtomicUsize = AtomicUsize::new(0);
static OP_CHANGES: AtomicUsize = AtomicUsize::new(0);
static OP_SCALE: AtomicIsize = AtomicIsize::new(-2);                // HUD scale x100 shown (0 auto, -1 no c47hud, -2 unread)
static mut OP_OFF: (f32, f32) = (0.0, 0.0);                         // menu (640x480) -> layout units
static mut OP_WPPS: usize = 0;
static mut OP_CTX: usize = 0;
static mut OP_FH: i32 = 0;
static mut OP_FONT: usize = 0;
static mut OP_LISTS: u32 = 0;
static mut OP_GLRECT: usize = 0;
static mut OP_GLBLEND: usize = 0;
static mut OP_GLENABLE: usize = 0;
static mut OP_GLBEGIN: usize = 0;
static mut OP_GLEND: usize = 0;
static mut OP_GLVERTEX: usize = 0;
static mut OP_GLLINEW: usize = 0;

// row ids
const R_SUBS: usize = 1;
const R_HUDSIZE: usize = 2;
const R_HUDMODE: usize = 3;
const R_DOT: usize = 4;
const R_SLOT0: usize = 10;                                          // 10..26: quick-key slots 0..6, Drag, Take clothes, FF, restart, camera keys, binoculars
const SLOTS_SHOWN: usize = 17;                                      // rebindable entries (the swap rule runs over all)
const PANEL_SHOWN: usize = 11;                                      // the Item keys panel: slots, Drag, Take, FF, restart
                                                                    // (16 rows ran over the stock Ok / Cancel; the camera keys
                                                                    // are rebound on the All mod keys page, keys_page.rs)
pub(crate) const E_DRAG: usize = 7;
pub(crate) const E_TAKE: usize = 8;
pub(crate) const E_FF: usize = 9;
pub(crate) const E_RESTART: usize = 10;
pub(crate) const E_CAM0: usize = 11;                                           // 11..15: first person, camera mode, distance, shoulder, laptop (camera.rs)
pub(crate) const E_BINO: usize = 16;                                           // binoculars = quick slot 8 (Quick8Key; playtest 018)
const SLOT_NAMES: [&[u8]; SLOTS_SHOWN] = [b"Melee\0", b"Pistols\0", b"SMGs\0", b"Shotguns\0", b"Rifles\0",
                                         b"Sniper rifles\0", b"Other items\0", b"Drag body\0", b"Take clothes\0",
                                         b"Fast forward\0", b"Restart (twice)\0", b"First person\0", b"Camera mode\0",
                                         b"Camera distance\0", b"Switch shoulder\0", b"Laptop\0", b"Binoculars\0"];
const CAM_INI: [&[u8]; 5] = [b"FirstPersonKey\0", b"CameraModeKey\0", b"CameraDistanceKey\0", b"ShoulderSwapKey\0",
                             b"LaptopInventoryKey\0"];
fn cam_key_var(i: usize) -> &'static AtomicUsize {
    match i { 0 => &FP_KEY, 1 => &CAM_MODE_KEY, 2 => &CAM_DIST_KEY, 3 => &SHOULDER_KEY, _ => &INV_KEY }
}
const SCALES: [isize; 8] = [0, 100, 125, 150, 175, 200, 250, 300];
// the screens' anchor sliders and their stock places
const ANCHORS: [(&[u8], f32, f32); 3] = [(b"SliderNrBuffers\0", 30.0, 230.0), (b"SliderResolution\0", 30.0, 130.0),
                                         (b"SliderMouseSpeed\0", 220.0, 100.0)];
// panel of the item keys (menu coordinates)
const KP: (f32, f32, f32) = (462.0, 632.0, 96.0);                   // left, right, top
const KROW: f32 = 19.0;

// ---------------------------------------------------------------- pages (spec 2.1 / 2.4): Post FX & camera (from
// Graphics), Mod & controller (from Mouse & Keyboard). A page covers the screen; while it is up the arrows / D-pad
// and clicks only reach its rows, Esc / B / its Back row close it.
const R_POSTPAGE: usize = 5;                                        // Graphics: "Post FX & camera"
const R_MODPAGE: usize = 30;                                        // Mouse & Keyboard panel: "More settings"
const R_BACK: usize = 99;
const R_ITEM0: usize = 100;                                         // 100.. the page's items
const R_PADPAGE: usize = 31;                                        // Mod & controller: "Controller buttons >"
const R_KEYSPAGE: usize = 32;                                       // Mod & controller: "All mod keys >" (keys_page.rs)
const R_KEY0: usize = 200;                                          // 200..: the All mod keys page's rows (read-only)
const R_PAD0: usize = 60;                                           // 60..74: the controls of the Controller buttons page
static OP_PAGE: AtomicUsize = AtomicUsize::new(0);                  // 0 none, 1 Post FX & camera, 2 Mod & controller, 3 Controller buttons, 4 All mod keys
static OP_PADCAP: AtomicUsize = AtomicUsize::new(0);                // control + 1 waiting for a pad button (pad_game.rs PADG_CAP)
static OP_PADCAP_AT: AtomicUsize = AtomicUsize::new(0);             // when the capture started (GetTickCount)
const PADCAP_MS: u32 = 6000;                                        // no button within this: keep the old one
const F_MENU: u8 = 0; const F_GFX: u8 = 1; const F_TURN: u8 = 2;
// live: how a change applies now (0 = from the next start)
const L_START: u8 = 0; const L_POST: u8 = 1; const L_SWAY: u8 = 2; const L_SUSMETER: u8 = 3; const L_QUICKTAKE: u8 = 4;
const L_RTSCR: u8 = 10; const L_RTCIR: u8 = 11; const L_PRESET: u8 = 12; const L_CHARLIGHT: u8 = 14; const L_SHADOW: u8 = 15;
const L_WHEEL: u8 = 5; const L_SQUARES: u8 = 6; const L_LOOK: u8 = 7; const L_DEAD: u8 = 8; const L_RUMBLE: u8 = 9;
const L_LIVETIME: u8 = 16; const L_LIVESTATS: u8 = 17; const L_SLOWMO: u8 = 18;   // badass.rs live HUD, slowmo.rs
const L_PERF: u8 = 21;                                   // perf.rs PerfOverlay (performance readout)
const L_CROUCHTG: u8 = 20;                              // crouch.rs CrouchToggle
const L_CRTHUD: u8 = 19;                                 // c47gfx CrtOnHud (playtest 022)
const L_GLYPH: u8 = 13;                                  // (was 10 = L_RTSCR after the controller + rating merges: the row set the rating screen)
#[derive(Clone, Copy)]
struct Opt {
    label: &'static [u8], file: u8, sec: &'static [u8], key: &'static [u8], key2: &'static [u8], def: (i32, i32),
    ch: &'static [(&'static [u8], i32, i32)], live: u8, bit: usize, param: isize, col: u8,
}
const OFF_ON: &[(&[u8], i32, i32)] = &[(b"Off\0", 0, 0), (b"On\0", 1, 0)];
const PAGE_POST: [Opt; 17] = [
    Opt { label: b"Graphics preset\0", file: F_GFX, sec: b"Post\0", key: b"Preset\0", key2: b"", def: (0, 0),
          ch: &[(b"Original\0", 0, 0), (b"Modern\0", 1, 0), (b"Custom\0", 2, 0)], live: L_PRESET, bit: 0, param: -1, col: 0 },
    Opt { label: b"Antialiasing (FXAA)\0", file: F_GFX, sec: b"Post\0", key: b"Antialias\0", key2: b"", def: (0, 0),
          ch: OFF_ON, live: L_POST, bit: 8, param: -1, col: 0 },
    Opt { label: b"Ambient occlusion\0", file: F_GFX, sec: b"Post\0", key: b"AmbientOcclusion\0", key2: b"AOStrength\0", def: (0, 70),
          ch: &[(b"Off\0", 0, 70), (b"Low\0", 1, 40), (b"Medium\0", 1, 70), (b"High\0", 1, 100)], live: L_POST, bit: 16, param: 4, col: 0 },
    Opt { label: b"Bloom\0", file: F_GFX, sec: b"Post\0", key: b"Bloom\0", key2: b"BloomStrength\0", def: (0, 60),
          ch: &[(b"Off\0", 0, 60), (b"Subtle\0", 1, 35), (b"Medium\0", 1, 60), (b"Strong\0", 1, 90)], live: L_POST, bit: 4, param: 2, col: 0 },
    Opt { label: b"Colour grade\0", file: F_GFX, sec: b"Post\0", key: b"ColorGrade\0", key2: b"GradeStrength\0", def: (0, 100),
          ch: &[(b"Off\0", 0, 100), (b"Half\0", 1, 50), (b"Full\0", 1, 100), (b"Strong 150%\0", 1, 150), (b"Max 200%\0", 1, 200)], live: L_POST, bit: 1, param: 0, col: 0 },
    Opt { label: b"Film grain\0", file: F_GFX, sec: b"Post\0", key: b"FilmGrain\0", key2: b"GrainStrength\0", def: (0, 30),
          ch: &[(b"Off\0", 0, 30), (b"Subtle\0", 1, 15), (b"Medium\0", 1, 30), (b"Heavy\0", 1, 60)], live: L_POST, bit: 2, param: 1, col: 0 },
    Opt { label: b"Sharpen\0", file: F_GFX, sec: b"Post\0", key: b"Sharpen\0", key2: b"SharpenStrength\0", def: (0, 40),
          ch: &[(b"Off\0", 0, 40), (b"Light\0", 1, 20), (b"Medium\0", 1, 40), (b"Strong\0", 1, 70)], live: L_POST, bit: 0x20, param: 6, col: 0 },
    Opt { label: b"Vignette\0", file: F_GFX, sec: b"Post\0", key: b"Vignette\0", key2: b"VignetteStrength\0", def: (0, 35),
          ch: &[(b"Off\0", 0, 35), (b"Subtle\0", 1, 20), (b"Medium\0", 1, 35), (b"Strong\0", 1, 60)], live: L_POST, bit: 0x100, param: 7, col: 0 },
    Opt { label: b"Depth haze (test)\0", file: F_GFX, sec: b"Post\0", key: b"DepthHaze\0", key2: b"HazeStrength\0", def: (0, 50),
          ch: &[(b"Off\0", 0, 50), (b"Light\0", 1, 25), (b"Medium\0", 1, 50), (b"Heavy\0", 1, 90)], live: L_POST, bit: 0x200, param: 9, col: 0 },
    Opt { label: b"Tonemap (test)\0", file: F_GFX, sec: b"Post\0", key: b"Tonemap\0", key2: b"TonemapStrength\0", def: (0, 50),
          ch: &[(b"Off\0", 0, 50), (b"Soft\0", 1, 30), (b"Medium\0", 1, 50), (b"Strong\0", 1, 80)], live: L_POST, bit: 0x400, param: 10, col: 0 },
    Opt { label: b"Character light (test)\0", file: F_GFX, sec: b"Light\0", key: b"CharLight\0", key2: b"", def: (0, 0),
          ch: &[(b"Original\0", 0, 0), (b"Soft\0", 1, 0), (b"Bright\0", 2, 0)], live: L_CHARLIGHT, bit: 0, param: -1, col: 0 },
    Opt { label: b"Character shadows (test)\0", file: F_GFX, sec: b"Light\0", key: b"ShadowSoft\0", key2: b"ShadowAlpha\0", def: (0, 60),
          ch: &[(b"Original\0", 0, 60), (b"Lighter\0", 1, 60), (b"Faint\0", 1, 30)], live: L_SHADOW, bit: 0, param: -1, col: 0 },
    Opt { label: b"Display mode (restart)\0", file: F_GFX, sec: b"Window\0", key: b"DisplayMode\0", key2: b"", def: (0, 0),
          ch: &[(b"Fullscreen\0", 0, 0), (b"Borderless window\0", 1, 0)], live: L_START, bit: 0, param: -1, col: 1 },
    Opt { label: b"CRT on HUD\0", file: F_GFX, sec: b"Post\0", key: b"CrtOnHud\0", key2: b"", def: (1, 0),
          ch: OFF_ON, live: L_CRTHUD, bit: 0, param: -1, col: 1 },
    Opt { label: b"Camera sway\0", file: F_GFX, sec: b"Window\0", key: b"ScreenSway\0", key2: b"SwayStrength\0", def: (1, 50),
          ch: &[(b"Off\0", 0, 50), (b"25%\0", 1, 25), (b"50%\0", 1, 50), (b"75%\0", 1, 75), (b"Full\0", 1, 100)], live: L_SWAY, bit: 0, param: -1, col: 0 },
    Opt { label: b"First-person eye back\0", file: F_MENU, sec: b"Menu\0", key: b"FirstPersonBack\0", key2: b"", def: (0, 0),
          ch: &[(b"Stock\0", 0, 0), (b"5 cm\0", 5, 0), (b"10 cm\0", 10, 0), (b"15 cm\0", 15, 0)], live: L_START, bit: 0, param: -1, col: 1 },
    Opt { label: b"Performance readout\0", file: F_MENU, sec: b"Menu\0", key: b"PerfOverlay\0", key2: b"", def: (0, 0), ch: OFF_ON, live: L_PERF, bit: 0, param: -1, col: 1 },
];
const PAGE_MOD: [Opt; 24] = [
    Opt { label: b"First-shot accuracy\0", file: F_MENU, sec: b"Menu\0", key: b"FirstShotAccurate\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 0 },
    Opt { label: b"Suspicion system\0", file: F_MENU, sec: b"Menu\0", key: b"Suspicion\0", key2: b"", def: (0, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 0 },
    Opt { label: b"Suspicion meter\0", file: F_MENU, sec: b"Menu\0", key: b"SuspicionMeter\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_SUSMETER, bit: 0, param: -1, col: 0 },
    Opt { label: b"Wait on death screen\0", file: F_MENU, sec: b"Menu\0", key: b"WaitAfterDeath\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 0 },
    Opt { label: b"Number key\0", file: F_MENU, sec: b"Menu\0", key: b"QuickTake\0", key2: b"", def: (0, 0),
          ch: &[(b"Highlight\0", 0, 0), (b"Take at once\0", 1, 0)], live: L_QUICKTAKE, bit: 0, param: -1, col: 0 },
    Opt { label: b"Wheel scrolls items\0", file: F_MENU, sec: b"Menu\0", key: b"WheelItems\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_WHEEL, bit: 0, param: -1, col: 0 },
    Opt { label: b"Item number badges\0", file: F_MENU, sec: b"Menu\0", key: b"KeySquares\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_SQUARES, bit: 0, param: -1, col: 0 },
    Opt { label: b"Steady turning\0", file: F_TURN, sec: b"Turn\0", key: b"SteadyHead\0", key2: b"", def: (0, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 0 },
    Opt { label: b"Sprint any direction\0", file: F_TURN, sec: b"Move\0", key: b"SprintModifier\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 0 },
    Opt { label: b"Free look in actions\0", file: F_TURN, sec: b"Camera\0", key: b"FreeLook\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 0 },
    Opt { label: b"Controller in missions\0", file: F_MENU, sec: b"Controller\0", key: b"Gameplay\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 1 },
    Opt { label: b"Look speed\0", file: F_MENU, sec: b"Controller\0", key: b"LookSpeed\0", key2: b"", def: (50, 0),
          ch: &[(b"Slow\0", 25, 0), (b"Normal\0", 50, 0), (b"Fast\0", 75, 0), (b"Fastest\0", 100, 0)], live: L_LOOK, bit: 0, param: -1, col: 1 },
    Opt { label: b"Stick dead zone\0", file: F_MENU, sec: b"Controller\0", key: b"DeadZone\0", key2: b"", def: (8000, 0),
          ch: &[(b"10%\0", 3300, 0), (b"25%\0", 8000, 0), (b"35%\0", 11500, 0)], live: L_DEAD, bit: 0, param: -1, col: 1 },
    Opt { label: b"Rumble\0", file: F_MENU, sec: b"Controller\0", key: b"Rumble\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_RUMBLE, bit: 0, param: -1, col: 1 },
    Opt { label: b"Rating stats screen\0", file: F_MENU, sec: b"Menu\0", key: b"RatingScreen\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_RTSCR, bit: 0, param: -1, col: 1 },
    Opt { label: b"Silent Assassin circle\0", file: F_MENU, sec: b"Menu\0", key: b"RatingCircle\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_RTCIR, bit: 0, param: -1, col: 1 },
    Opt { label: b"Live mission timer\0", file: F_MENU, sec: b"Menu\0", key: b"LiveTimer\0", key2: b"", def: (0, 0), ch: OFF_ON, live: L_LIVETIME, bit: 0, param: -1, col: 1 },
    Opt { label: b"Live mission stats\0", file: F_MENU, sec: b"Menu\0", key: b"LiveStats\0", key2: b"", def: (0, 0), ch: OFF_ON, live: L_LIVESTATS, bit: 0, param: -1, col: 1 },
    Opt { label: b"Focus meter\0", file: F_MENU, sec: b"SlowMo\0", key: b"Meter\0", key2: b"", def: (0, 0), ch: OFF_ON, live: L_SLOWMO, bit: 0, param: -1, col: 1 },
    Opt { label: b"Button pictures\0", file: F_MENU, sec: b"Controller\0", key: b"GlyphStyle\0", key2: b"", def: (0, 0),
          ch: &[(b"Xbox\0", 0, 0), (b"PlayStation\0", 1, 0), (b"Names\0", 2, 0)], live: L_GLYPH, bit: 0, param: -1, col: 1 },
    Opt { label: b"Crouch key\0", file: F_MENU, sec: b"Menu\0", key: b"CrouchToggle\0", key2: b"", def: (0, 0),
          ch: &[(b"Hold\0", 0, 0), (b"Toggle\0", 1, 0)], live: L_CROUCHTG, bit: 0, param: -1, col: 1 },
    Opt { label: b"Cinematic cursor aim\0", file: F_MENU, sec: b"Menu\0", key: b"CinematicCursor\0", key2: b"", def: (0, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 0 },
    Opt { label: b"Steady turn (body holds)\0", file: F_TURN, sec: b"Camera\0", key: b"HeadFollow\0", key2: b"", def: (1, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 0 },
    Opt { label: b"Head follows camera (pickup)\0", file: F_TURN, sec: b"Camera\0", key: b"PickupHeadFollow\0", key2: b"", def: (0, 0), ch: OFF_ON, live: L_START, bit: 0, param: -1, col: 0 },
];
static mut PG_IDX: [usize; 32] = [0; 32];                          // >= the longest page (PAGE_MOD has 24 items; 16 here panicked = hung the game on opening it)
static mut PG_FILE: [[u8; 300]; 3] = [[0; 300]; 3];                 // c47menu.ini, c47gfx.ini, c47turn.ini
static mut PG_GPI: usize = 0;
static mut PG_GMFN: usize = 0;
const PG_ROW: f32 = 16.0;                                           // (21: the GAMEPLAY column ran into Back)
const PG_L: f32 = 6.0;                                              // the page's left / right edge: wide enough to cover the
const PG_R: f32 = 634.0;                                            // stock slider knobs (x 14) and Apply (to 627), not cut them
const PG_FOOT: f32 = 308.0;                                         // Back / the footer line (row top); the page ends 30 below,
                                                                    // clear of the stock Apply / Ok / Cancel (y 405+)
const PG_TOP: f32 = 90.0;                                           // first row (menu coordinates)
const PG_Y0: f32 = 38.0;                                            // the page's top: over the big OPTIONS logo (the page
                                                                    // has its own title); its bottom PG_FOOT + 24 = 332 stays
                                                                    // clear of the stock controls below it (Graphics' Full
                                                                    // screen box 335, Apply 350, Ok, Cancel, Load default,
                                                                    // Suggest settings: owner, playtest 016). The stock
                                                                    // controls under the page are hidden while it is up
                                                                    // (op_hide_under): nothing peeks out at its edges.

fn page_items(p: usize) -> &'static [Opt] { match p { 1 => &PAGE_POST, 2 => &PAGE_MOD, _ => &[] } }

/// The ini of file f (c47gfx / c47turn: next to their .asi); false = that plugin is not loaded.
unsafe fn pg_path(f: u8) -> bool {
    if f == F_MENU { return true; }
    let name: &[u8] = if f == F_GFX { b"c47gfx.asi" } else { b"c47turn.asi" };
    let m = module(name);
    if m.is_null() || PG_GMFN == 0 { return false; }
    let g: unsafe extern "system" fn(*const u8, *mut u8, u32) -> u32 = core::mem::transmute(PG_GMFN);
    let p = &mut *core::ptr::addr_of_mut!(PG_FILE[f as usize]);
    let n = g(m, p.as_mut_ptr(), 290) as usize;
    if n < 4 || n > 290 { return false; }
    p[n - 3..n].copy_from_slice(b"ini"); p[n] = 0;
    true
}
unsafe fn pg_file(f: u8) -> *const u8 {
    if f == F_MENU { core::ptr::addr_of!(INI) as *const u8 } else { core::ptr::addr_of!(PG_FILE[f as usize]) as *const u8 }
}
unsafe fn pg_avail(o: &Opt) -> bool { o.file == F_MENU || PG_FILE[o.file as usize][0] != 0 }

/// Open page p: read every item's value from its ini, the pointer onto the first row.
// ---------------------------------------------------------------- the stock controls under an open page
// The page is opaque, but a stock control larger than it (the key list's scrollbar, 150..360) showed below its edge.
// While a page is up, every shown direct child of the screen's window whose box meets the page is hidden with its own
// vfunc 0x214(1) (the Sound page's Sliders / Labels groups, Graphics' sliders and boxes, the key list) and shown
// again (0x214(0)) when the page closes. The stock bottom bar (y 330 down) never meets the page.
static mut OP_HID: [(usize, usize); 48] = [(0, 0); 48];             // (object, its vtable)
static OP_HID_N: AtomicUsize = AtomicUsize::new(0);
unsafe fn op_hide_under(hide: bool) {
    let Some(nv) = &NAV else { return };
    let hid = &mut *core::ptr::addr_of_mut!(OP_HID);
    if !hide {
        for i in 0..OP_HID_N.swap(0, SeqCst).min(48) {
            let (o, vt) = hid[i];
            if o == 0 || !ok(o, 0x48) || u32at(o) != vt { continue; }
            let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(vt + 0x214));
            f(o, 0);
        }
        return;
    }
    if OP_HID_N.load(SeqCst) != 0 { return; }                          // (already: page 3 / 4 -> back to page 2)
    let a = OP_SLIDER.load(SeqCst);
    if a == 0 || !ok(a, 0x48) { return; }
    // the screen's window: up from its anchor slider to the first "State..." window
    let (mut win, mut n) = (u32at(a + 0x44), 0);
    while win != 0 && n < 6 && ok(win, 0x48) && !{ let nm = u32at(win + 0x34); ok(nm, 5) && core::slice::from_raw_parts(nm as *const u8, 5) == b"State" } {
        win = u32at(win + 0x44); n += 1;
    }
    if win == 0 || !ok(win, 0x48) { return; }
    let (y0, y1) = (PG_Y0, PG_FOOT + 24.0);
    let mut k = 0usize;
    // a direct child of the window, or a child of a direct child that has no shown flag of its own (the key list's
    // rows in "ControlsScroller" (flags 0x80000): hiding that container did nothing, its rows peeked out below the page)
    for_objects(nv, &mut |o| {
        if k >= 48 || !ok(o, 0x48) || u32at(o + 0x3c) & SHOWN == 0 { return; }
        let p = u32at(o + 0x44);
        let (mut x, mut y, hx, hy) = (f32at(o + 8), f32at(o + 0xc), f32at(o + 0x20), f32at(o + 0x24));
        if p != win {
            if p == 0 || !ok(p, 0x48) || u32at(p + 0x44) != win || u32at(p + 0x3c) & SHOWN != 0 { return; }
            x += f32at(p + 8); y += f32at(p + 0xc);
        }
        if !(x < PG_R && x + 2.0 * hx > PG_L && y < y1 && y + 2.0 * hy > y0) || y >= 330.0 { return; }
        if hx > 300.0 && hy > 220.0 { return; }                       // the page's own backdrop picture
        hid[k] = (o, u32at(o)); k += 1;
    });
    OP_HID_N.store(k, SeqCst);                                         // first: op_tick (worker) takes a hidden anchor for a closed screen
    for i in 0..k {
        let (o, vt) = hid[i];
        let f: unsafe extern "thiscall" fn(usize, u32) = core::mem::transmute(u32at(vt + 0x214));
        f(o, 1);
    }
}

unsafe fn page_open(p: usize) {
    PG_FILE[1][0] = 0; PG_FILE[2][0] = 0;
    if !pg_path(F_GFX) { PG_FILE[1][0] = 0; }
    if !pg_path(F_TURN) { PG_FILE[2][0] = 0; }
    page_load_values(p);
    OP_PAGE.store(p, SeqCst);
    OP_CAPTURE.store(0, SeqCst);
    op_hide_under(true);
    op_jump(true);
}

/// Every item of page p: its choice index from the ini values.
unsafe fn page_load_values(p: usize) {
    let gpi: Option<FnGetPrivateProfileIntA> = if PG_GPI != 0 { Some(core::mem::transmute(PG_GPI)) } else { None };
    for (i, o) in page_items(p).iter().enumerate() {
        let mut idx = 0;
        if let (Some(f), true) = (gpi, pg_avail(o)) {
            let v1 = f(o.sec.as_ptr(), o.key.as_ptr(), o.def.0, pg_file(o.file)) as i32;
            let v2 = if o.key2.is_empty() { 0 } else { f(o.sec.as_ptr(), o.key2.as_ptr(), o.def.1, pg_file(o.file)) as i32 };
            let mut best = i32::MAX;
            for (j, c) in o.ch.iter().enumerate() {
                if c.1 != v1 { continue; }
                let d = if o.key2.is_empty() || v1 == 0 { 0 } else { (c.2 - v2).abs() };
                if d < best { best = d; idx = j; }
            }
            if best == i32::MAX {                                    // an odd value: the nearest choice
                for (j, c) in o.ch.iter().enumerate() { let d = (c.1 - v1).abs(); if d < best { best = d; idx = j; } }
            }
        }
        PG_IDX[i] = idx;
    }
}

unsafe fn page_close() {
    pad_cap_cancel();
    if matches!(OP_PAGE.load(SeqCst), 3 | 4) { page_open(2); return; }   // Controller buttons / All mod keys: back to Mod & controller
    let p = OP_PAGE.swap(0, SeqCst);
    op_hide_under(false);
    let Some(nv) = &mut NAV else { return };
    let Some((_, px, py, root)) = pointer(nv) else { return };
    // back onto the row that opened the page
    let (tx, ty) = if p == 1 { (131.0, 373.0) } else { (547.0, KP.2 + 26.0 + KROW * PANEL_SHOWN as f32 + 11.0) };
    put_cursor(nv, root, px, py, tx + OP_OFF.0, ty + OP_OFF.1);
}

unsafe fn gfx_fn(name: &[u8]) -> usize { let m = module(b"c47gfx.asi"); if m.is_null() { 0 } else { export(m, name) } }

/// Item i of the open page: the next / previous choice, saved and applied.
unsafe fn page_change(i: usize, dir: isize) {
    let items = page_items(OP_PAGE.load(SeqCst));
    if i >= items.len() { return; }
    let o = &items[i];
    if !pg_avail(o) { return; }
    let n = o.ch.len() as isize;
    let idx = (((PG_IDX[i] as isize + dir) % n + n) % n) as usize;
    PG_IDX[i] = idx;
    let (_, v1, v2) = o.ch[idx];
    pg_write(o.sec, o.key, v1, pg_file(o.file));
    if !o.key2.is_empty() && v1 != 0 { pg_write(o.sec, o.key2, v2, pg_file(o.file)); }
    match o.live {
        L_PRESET => {
            // Original = every [Post] switch off; Modern = grade per chapter + FXAA + sharpen + vignette (the rest off)
            let f = pg_file(o.file);
            if v1 != 2 {
                let on = (v1 == 1) as i32;
                for k in [&b"ColorGrade\0"[..], b"Antialias\0", b"Sharpen\0", b"Vignette\0", b"LevelGrade\0"] { pg_write(b"Post\0", k, on, f); }
                for k in [&b"FilmGrain\0"[..], b"Bloom\0", b"AmbientOcclusion\0", b"DepthHaze\0", b"Tonemap\0"] { pg_write(b"Post\0", k, 0, f); }
                let pre = gfx_fn(b"c47gfx_preset");
                if pre != 0 { let pre: unsafe extern "system" fn(usize) -> usize = core::mem::transmute(pre); pre(v1 as usize); }
                page_load_values(OP_PAGE.load(SeqCst));
                PG_IDX[i] = idx;
            }
        }
        L_POST => {
            if i != 0 && OP_PAGE.load(SeqCst) == 1 && PG_IDX[0] != 2 {          // a single effect changed: the preset is Custom now
                pg_write(b"Post\0", b"Preset\0", 2, pg_file(F_GFX)); PG_IDX[0] = 2;
            }
            let (cnt, set, par) = (gfx_fn(b"c47gfx_post_count"), gfx_fn(b"c47gfx_post_set"), gfx_fn(b"c47gfx_post_param"));
            if cnt != 0 && set != 0 {
                let cnt: unsafe extern "system" fn(usize) -> usize = core::mem::transmute(cnt);
                let set: unsafe extern "system" fn(usize) -> usize = core::mem::transmute(set);
                if v1 != 0 && o.param >= 0 && par != 0 {
                    let par: unsafe extern "system" fn(usize, usize) -> usize = core::mem::transmute(par);
                    par(o.param as usize, v2 as usize);
                }
                let m = cnt(0);
                set(if v1 != 0 { m | o.bit } else { m & !o.bit });
            }
        }
        L_CRTHUD => { let f = gfx_fn(b"c47gfx_post_crt_hud");
            if f != 0 { (core::mem::transmute::<usize, unsafe extern "system" fn(usize) -> usize>(f))((v1 != 0) as usize); } }
        L_CHARLIGHT => { let f = gfx_fn(b"c47gfx_rast_set");
                    if f != 0 { let f: unsafe extern "system" fn(usize, usize) -> usize = core::mem::transmute(f); f(1, v1 as usize); } }
        L_SHADOW => { let f = gfx_fn(b"c47gfx_rast_set");
                    if f != 0 { let f: unsafe extern "system" fn(usize, usize) -> usize = core::mem::transmute(f); f(7, v2 as usize); f(2, v1 as usize); } }
        L_SWAY => { let f = gfx_fn(b"c47gfx_sway_set");
                    if f != 0 { let f: unsafe extern "system" fn(usize, usize) -> usize = core::mem::transmute(f); f(v1 as usize, v2 as usize); } }
        L_SUSMETER => SUS_METER.store(v1 as usize, SeqCst),
        L_QUICKTAKE => QI_TAKE.store(v1 as usize, SeqCst),
        L_WHEEL => WHEEL_ON.store(v1 as usize, SeqCst),
        L_SQUARES => SQ_ON.store(v1 as usize, SeqCst),
        L_RTSCR => RT_SCREEN.store(v1 as usize, SeqCst),
        L_RTCIR => RT_CIRCLE.store(v1 as usize, SeqCst),
        L_LIVETIME => BA_LIVE_TIME.store(v1 as usize, SeqCst),
        L_LIVESTATS => BA_LIVE_STATS.store(v1 as usize, SeqCst),
        L_SLOWMO => SM_ON.store(v1 as usize, SeqCst),
        L_LOOK => PADG_LOOK = v1 as f32,
        L_DEAD => PAD_DEAD = v1,
        L_RUMBLE => PADG_RUMBLE = v1 != 0,
        L_PERF => crate::perf::po_set(v1 != 0),
        L_CROUCHTG => { CROUCH_TOGGLE.store(v1 as usize, SeqCst); crouch_set(false); }
        L_GLYPH => GLYPH_STYLE.store(v1 as usize, SeqCst),
        _ => {}
    }
    OP_CHANGES.fetch_add(1, SeqCst);
}

unsafe fn pg_write(sec: &[u8], key: &[u8], v: i32, file: *const u8) {
    if OP_WPPS == 0 { return; }
    let mut s = [0u8; 12]; let mut n = 0; let mut t = [0u8; 12]; let mut k = 0; let mut x = v.unsigned_abs();
    if v < 0 { s[0] = b'-'; n = 1; }
    loop { t[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 { break; } }
    while k > 0 { k -= 1; s[n] = t[k]; n += 1; }
    let w: unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32 = core::mem::transmute(OP_WPPS);
    w(sec.as_ptr(), key.as_ptr(), s.as_ptr(), file);
}

/// Room for the rows of any screen / page: the All mod keys page has up to KP_MAX key rows + Back (the old fixed 32
/// overflowed with 32 key rows - lean + PlaytestDebug - and the index panic hung the game: bughunt-menus.md 1).
pub(crate) const OP_ROWS: usize = KP_MAX + 8;

/// The open page's rows: items in two columns, then Back.
fn page_rows(p: usize, out: &mut [(usize, f32, f32, f32, f32); OP_ROWS]) -> usize {
    let items = page_items(p);
    let mut per = [0usize; 2];
    let mut n = 0;
    if p == 3 {                                                      // Controller buttons: 8 controls left, 7 right
        for i in 0..NCTRL {
            let c = if i < 13 { 0 } else { 1 };
            let y = PG_TOP + 16.0 * per[c] as f32;                   // 25 controls: smaller rows than the other pages
            let (x0, x1) = if c == 0 { (36.0, 312.0) } else { (332.0, 604.0) };
            out[n] = (R_PAD0 + i, x0, y, x1, y + 16.0); n += 1; per[c] += 1;
        }
    }
    for (i, o) in items.iter().enumerate() {
        let c = o.col as usize;
        let y = PG_TOP + PG_ROW * per[c] as f32;
        let (x0, x1) = if c == 0 { (36.0, 312.0) } else { (332.0, 604.0) };
        out[n] = (R_ITEM0 + i, x0, y, x1, y + PG_ROW); n += 1; per[c] += 1;
    }
    if p == 2 {                                                      // under the controller column: the buttons page, the keys
        let y = PG_TOP + PG_ROW * per[1] as f32;
        out[n] = (R_PADPAGE, 332.0, y, 604.0, y + PG_ROW); n += 1;
        out[n] = (R_KEYSPAGE, 332.0, y + PG_ROW, 604.0, y + 2.0 * PG_ROW); n += 1;
    }
    if p == 4 {                                                      // All mod keys: two columns, read-only
        let mut rows: [KeyRow; KP_MAX] = [(b"\0", [0; 16], usize::MAX); KP_MAX];
        let k = unsafe { kp_rows(&mut rows) };
        let half = (k + 1) / 2;
        // 16 px rows while a column fits above Back / the footer (13 rows); more rows get shorter ones (28 rows since
        // the Performance readout row, d80ed59: the 14th ran into Back, test_menu_overlap)
        let h = if half > 0 { ((PG_FOOT - PG_TOP) / half as f32).min(16.0) } else { 16.0 };
        for i in 0..k {
            let c = if i < half { 0 } else { 1 };
            let y = PG_TOP + h * (if c == 0 { i } else { i - half }) as f32;
            let (x0, x1) = if c == 0 { (36.0, 312.0) } else { (332.0, 604.0) };
            out[n] = (R_KEY0 + i, x0, y, x1, y + h); n += 1;
        }
    }
    out[n] = (R_BACK, 520.0, PG_FOOT, 604.0, PG_FOOT + 22.0); n + 1
}

/// menu.rs nav_step: a page is up (only its rows are targets).
pub(crate) fn op_page_up() -> bool { OP_PAGE.load(SeqCst) != 0 && OP_SCREEN.load(SeqCst) != 0 }

pub(crate) unsafe fn op_init(on: bool) {
    if !on { return; }
    let k = module(b"kernel32.dll");
    OP_WPPS = export(k, b"WritePrivateProfileStringA");
    PG_GPI = export(k, b"GetPrivateProfileIntA"); PG_GMFN = export(k, b"GetModuleFileNameA");
    if PG_GPI != 0 {
        let f: FnGetPrivateProfileIntA = core::mem::transmute(PG_GPI);
        let v = f(b"Controller\0".as_ptr(), b"GlyphStyle\0".as_ptr(), 0, core::ptr::addr_of!(INI) as *const u8) as usize;
        GLYPH_STYLE.store(v.min(2), SeqCst);
    }
    OP_ON.store(1, SeqCst);
}

/// The rows of a screen: (id, x0, y0, x1, y1) in menu coordinates.
fn rows(screen: usize, out: &mut [(usize, f32, f32, f32, f32); OP_ROWS]) -> usize {
    let p = OP_PAGE.load(SeqCst);
    if p != 0 && screen != 0 { return page_rows(p, out); }
    match screen {
        1 if op_native_subs() => 0,                                  // the native row (native_rows.rs) instead
        2 if OP_NATIVE_GFX.load(SeqCst) != 0 => 0,                   // the native rows (native_rows.rs) instead
        1 => { out[0] = (R_SUBS, 258.0, 217.0, 420.0, 237.0); 1 }
        2 => {
            out[0] = (R_HUDSIZE, 28.0, 288.0, 234.0, 310.0);
            out[1] = (R_HUDMODE, 28.0, 313.0, 234.0, 335.0);
            out[2] = (R_DOT, 28.0, 338.0, 234.0, 360.0);
            out[3] = (R_POSTPAGE, 28.0, 363.0, 234.0, 383.0);
            4
        }
        3 => {
            for i in 0..PANEL_SHOWN {
                let y = KP.2 + 26.0 + KROW * i as f32;
                out[i] = (R_SLOT0 + i, KP.0, y, KP.1, y + KROW);
            }
            let y = KP.2 + 26.0 + KROW * PANEL_SHOWN as f32;
            out[PANEL_SHOWN] = (R_MODPAGE, KP.0, y, KP.1, y + KROW);
            PANEL_SHOWN + 1
        }
        _ => 0,
    }
}

/// Worker: which options screen is up (while a menu pointer is shown; a scan at most every 250 ms).
pub(crate) unsafe fn op_tick(now: u32) {
    if OP_ON.load(SeqCst) == 0 { return; }
    pad_cap_poll(now);
    let Some(nv) = &NAV else { return };
    let vt = rl(nv, VT_SLIDER);
    let cur = OP_SLIDER.load(SeqCst);
    if cur != 0 && ok(cur, 0x120) && u32at(cur) == vt && (u32at(cur + 0x3c) & SHOWN != 0 || OP_HID_N.load(SeqCst) != 0) {   // (hidden by us under a page)
        let s = OP_SCREEN.load(SeqCst);
        if s != 0 { let (ox, oy, _) = ancestry(nv, cur); let a = ANCHORS[s - 1];
                    OP_OFF = (ox + f32at(cur + 8) - a.1, oy + f32at(cur + 0xc) - a.2); }
        return;
    }
    // (OP_HID_N too: the controls hidden under a page went with the screen, page_close must not call them later)
    if OP_SCREEN.load(SeqCst) != 0 { OP_SCREEN.store(0, SeqCst); OP_SLIDER.store(0, SeqCst); OP_HID_N.store(0, SeqCst); OP_CAPTURE.store(0, SeqCst); OP_PAGE.store(0, SeqCst); pad_cap_cancel(); }
    if now.wrapping_sub(OP_NEXT.load(SeqCst) as u32) >= 0x8000_0000 { return; }
    OP_NEXT.store(now.wrapping_add(250) as usize, SeqCst);
    if pointer(nv).is_none() { return; }                            // no menu up (a mission): no scan
    let (mut hit, mut which) = (0usize, 0usize);
    for_objects(nv, &mut |p| {
        if hit != 0 || u32at(p) != vt || u32at(p + 0x3c) & SHOWN == 0 { return; }
        let nm = u32at(p + 0x34);
        for (i, a) in ANCHORS.iter().enumerate() {
            if ok(nm, a.0.len()) && core::slice::from_raw_parts(nm as *const u8, a.0.len()) == a.0 { hit = p; which = i + 1; }
        }
    });
    if hit == 0 { return; }
    let (ox, oy, _) = ancestry(nv, hit); let a = ANCHORS[which - 1];
    OP_OFF = (ox + f32at(hit + 8) - a.1, oy + f32at(hit + 0xc) - a.2);
    if which == 2 { OP_SCALE.store(hud_scale_read(), SeqCst); }
    OP_SLIDER.store(hit, SeqCst); OP_SCREEN.store(which, SeqCst); OP_HOVER.store(0, SeqCst);
}

unsafe fn hud_fn(name: &[u8]) -> usize { let m = module(b"c47hud.asi"); if m.is_null() { 0 } else { export(m, name) } }
unsafe fn hud_scale_read() -> isize {
    let f = hud_fn(b"c47hud_scale_x100");
    if f == 0 { return -1; }
    let f: unsafe extern "system" fn() -> i32 = core::mem::transmute(f);
    let v = f() as isize;
    if v < 0 { 0 } else { v }
}

/// The row under the game's mouse pointer (id), if any.
unsafe fn row_at_pointer() -> usize {
    let s = OP_SCREEN.load(SeqCst);
    let Some(nv) = &NAV else { return 0 };
    let Some((_, px, py, _)) = pointer(nv) else { return 0 };
    let (mx, my) = (px - OP_OFF.0, py - OP_OFF.1);
    let mut r = [(0usize, 0.0f32, 0.0f32, 0.0f32, 0.0f32); OP_ROWS];
    let n = rows(s, &mut r);
    for i in 0..n { let (id, x0, y0, x1, y1) = r[i]; if mx >= x0 && mx <= x1 && my >= y0 && my <= y1 { return id; } }
    0
}

// ---------------------------------------------------------------- Graphics: the native rows' side (native_rows.rs)
/// The Graphics page's mod rows, now native ZBUTTON rows: (native command id, overlay row id, label, y on the page).
pub(crate) const GFX_ROWS: [(usize, usize, &[u8], f32); 4] = [(0x5247, R_HUDSIZE, b"HUD size\0", 291.0),
    (0x5248, R_HUDMODE, b"HUD\0", 316.0), (0x5249, R_DOT, b"Centre dot\0", 341.0), (0x524a, R_POSTPAGE, b"Post FX & camera\0", 366.0)];
/// The native rows are up: the overlay draws none on the Graphics screen.
pub(crate) static OP_NATIVE_GFX: AtomicUsize = AtomicUsize::new(0);
/// A row's value text (zero-terminated) into `out`.
pub(crate) unsafe fn op_gfx_value(r: usize, out: &mut [u8; 16]) {
    *out = [0; 16];
    let mut v = [0u8; 12];
    let t: &[u8] = match r {
        R_HUDSIZE => { let sc = OP_SCALE.load(SeqCst);
                       if sc == -1 { v[..3].copy_from_slice(b"n/a"); } else { scale_name(sc, &mut v); } &v }
        R_HUDMODE => if HUD_OFF.load(SeqCst) == 1 { b"Hidden" } else { b"Shown" },
        R_DOT => if HUD_DOT.load(SeqCst) == 1 { b"On" } else { b"Off" },
        _ => b">",
    };
    let n = t.iter().position(|&c| c == 0).unwrap_or(t.len()).min(15);
    out[..n].copy_from_slice(&t[..n]);
}
/// The native Graphics rows are about to be (re)built: the HUD size read again every time (Antigravity 12-25: only the
/// first read counted, so a size changed in the mission with Ctrl + '=' / '-' showed the old value on the row).
pub(crate) unsafe fn op_gfx_prepare() { OP_SCALE.store(hud_scale_read(), SeqCst); }
/// A native row clicked (Enter / A too): what the overlay row did (left click = next value / open the page).
pub(crate) unsafe fn op_gfx_click(r: usize) { act(r, 1); }

/// Subtitles on <-> off, saved (the overlay row's click; native_rows.rs' native row).
pub(crate) unsafe fn op_toggle_subs() { let v = SUBS_ON.load(SeqCst) ^ 1; SUBS_ON.store(v, SeqCst); write_ini(b"Menu\0", b"Subtitles\0", v); }

/// The key's line out of the ini.
pub(crate) unsafe fn del_ini(sec: &[u8], key: &[u8]) {
    if OP_WPPS == 0 { return; }
    let w: unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32 = core::mem::transmute(OP_WPPS);
    w(sec.as_ptr(), key.as_ptr(), core::ptr::null(), core::ptr::addr_of!(INI) as *const u8);
}

pub(crate) unsafe fn write_ini(sec: &[u8], key: &[u8], v: usize) {
    if OP_WPPS == 0 { return; }
    let mut s = [0u8; 12]; let mut n = 0; let mut t = [0u8; 12]; let mut k = 0; let mut x = v;
    loop { t[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 { break; } }
    while k > 0 { k -= 1; s[n] = t[k]; n += 1; }
    let w: unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32 = core::mem::transmute(OP_WPPS);
    w(sec.as_ptr(), key.as_ptr(), s.as_ptr(), core::ptr::addr_of!(INI) as *const u8);
}

const QKEYS: [&[u8]; 8] = [b"Quick1Key\0", b"Quick2Key\0", b"Quick3Key\0", b"Quick4Key\0", b"Quick5Key\0",
                           b"Quick6Key\0", b"Quick7Key\0", b"Quick8Key\0"];

/// A row clicked (dir +1 left button, -1 right button).
unsafe fn act(id: usize, dir: isize) {
    match id {
        R_SUBS => { op_toggle_subs(); }
        R_HUDMODE => {                                              // "HUD: Shown / Hidden" = F4 (hud_hide.rs HUD_OFF);
            HUD_OFF.fetch_xor(1, SeqCst);
        }
        R_DOT => { let v = HUD_DOT.load(SeqCst) ^ 1; HUD_DOT.store(v, SeqCst); write_ini(b"HUD\0", b"CenterDot\0", v); }
        R_HUDSIZE => {
            let f = hud_fn(b"c47hud_set_scale");
            if f == 0 { return; }
            let cur = OP_SCALE.load(SeqCst);
            let i = SCALES.iter().position(|&s| s >= cur).unwrap_or(0) as isize;
            let n = SCALES.len() as isize;
            let next = SCALES[(((i + dir) % n + n) % n) as usize];
            let f: unsafe extern "system" fn(i32) -> i32 = core::mem::transmute(f);
            if f(next as i32) >= 0 { OP_SCALE.store(next, SeqCst); }
        }
        _ if id >= R_SLOT0 && id < R_SLOT0 + SLOTS_SHOWN => { OP_CAPTURE.store(id - R_SLOT0 + 1, SeqCst); return; }
        R_POSTPAGE => { page_open(1); return; }
        R_MODPAGE => { page_open(2); return; }
        R_PADPAGE => { page_open(3); return; }
        R_KEYSPAGE => { page_open(4); return; }
        _ if (R_KEY0..R_KEY0 + KP_MAX).contains(&id) => {             // a rebindable row: wait for its key; others read-only
            let mut rows: [KeyRow; KP_MAX] = [(b"\0", [0; 16], usize::MAX); KP_MAX];
            let k = kp_rows(&mut rows);
            let i = id - R_KEY0;
            if i < k && rows[i].2 < SLOTS_SHOWN { OP_CAPTURE.store(rows[i].2 + 1, SeqCst); }
            return;
        }
        _ if id >= R_PAD0 && id < R_PAD0 + NCTRL => { pad_cap_start(id - R_PAD0); return; }
        R_BACK => { page_close(); return; }
        _ if (R_ITEM0..R_KEY0).contains(&id) => { page_change(id - R_ITEM0, dir); return; }
        _ => return,
    }
    OP_CHANGES.fetch_add(1, SeqCst);
}

/// The captured key for quick-key slot `s` (0 = none); a slot that had it gets the old key (swap).
unsafe fn set_slot_key(s: usize, vk: usize) {
    let old = entry_key(s);
    if vk != 0 {
        for j in 0..SLOTS_SHOWN { if j != s && entry_key(j) == vk { put_entry_key(j, old); } }
    }
    put_entry_key(s, vk);
    OP_CHANGES.fetch_add(1, SeqCst);
}

/// Panel entry e's key: the quick-key slots 0..6, then Drag (DragKey) and Take clothes (TakeClothesKey; it may
/// share its key with FastForwardKey, which is not in the panel: that key holds fast forward where no take is offered).
unsafe fn entry_key(e: usize) -> usize {
    match e { E_DRAG => DRAG_KEY.load(SeqCst), E_TAKE => TAKE_KEY.load(SeqCst), E_FF => FF_KEY.load(SeqCst),
              E_RESTART => RS_KEY.load(SeqCst), E_BINO => QI_KEY[7], _ if e >= E_CAM0 => cam_key_var(e - E_CAM0).load(SeqCst), _ => QI_KEY[e] }
}
pub(crate) unsafe fn put_entry_key(e: usize, vk: usize) {
    match e {
        E_DRAG => { DRAG_KEY.store(vk, SeqCst); write_ini(b"Menu\0", b"DragKey\0", vk); KH_GEN.fetch_add(1, SeqCst); }
        E_TAKE => { TAKE_KEY.store(vk, SeqCst); write_ini(b"Menu\0", b"TakeClothesKey\0", vk); KH_GEN.fetch_add(1, SeqCst); }
        E_FF => {                                                    // hold for fast forward (window.rs)
            FF_KEY.store(vk, SeqCst); write_ini(b"Menu\0", b"FastForwardKey\0", vk);
            if vk != 0 && FF_ON.load(SeqCst) == 0 { if !(FF_SPEED > 1.0) { FF_SPEED = 4.0; } FF_ON.store(1, SeqCst); }
            if vk == 0 { FF_ON.store(0, SeqCst); }
        }
        E_RESTART => { RS_KEY.store(vk, SeqCst); write_ini(b"Menu\0", b"QuickRestartKey\0", vk); KH_GEN.fetch_add(1, SeqCst); }   // hints.rs: the "Mission failed" text
        E_BINO => { QI_KEY[7] = vk; write_ini(b"Menu\0", QKEYS[7], vk); }
        _ if e >= E_CAM0 => { cam_key_var(e - E_CAM0).store(vk, SeqCst); write_ini(b"Menu\0", CAM_INI[e - E_CAM0], vk); }
        _ => { QI_KEY[e] = vk; write_ini(b"Menu\0", QKEYS[e], vk); }
    }
    crate::native_keys::nk_panel_key(e, vk);                         // Hitman.cfg's RR mapping follows (native_keys.rs)
}

// ---------------------------------------------------------------- Controller buttons page (re-controller.md stage 2)
// A row = one control of pad_game.rs CTRLS. Accept / click on a row arms the capture (pad_game PADG_CAP); the worker
// waits until every button is up, then the next button pressed is the control's new button. A button another control
// has is swapped onto it (the Item keys panel's rule); pressing the button the row already has (alone) clears it. The
// keyboard: Esc keeps, Backspace / Delete clears; no button within PADCAP_MS keeps. Saved at once to [ControllerMap].
unsafe fn now_ms() -> u32 { match TICKS { Some(t) => t(), None => 0 } }
unsafe fn pad_cap_start(i: usize) {
    if i >= NCTRL { return; }
    PADG_CAP_RES.store(0, SeqCst);
    OP_PADCAP_AT.store(now_ms() as usize, SeqCst);
    OP_PADCAP.store(i + 1, SeqCst);
    PADG_CAP.store(1, SeqCst);
}
unsafe fn pad_cap_cancel() {
    OP_PADCAP.store(0, SeqCst); PADG_CAP.store(0, SeqCst); PADG_CAP_RES.store(0, SeqCst);
}
/// Worker (op_tick): a button arrived, or the wait ran out.
unsafe fn pad_cap_poll(now: u32) {
    let pc = OP_PADCAP.load(SeqCst);
    if pc == 0 { return; }
    if OP_PAGE.load(SeqCst) != 3 { pad_cap_cancel(); return; }
    let r = PADG_CAP_RES.load(SeqCst);
    if r & (1 << 31) != 0 {
        set_pad_btn(pc - 1, (r & 0x7fff_ffff) as u32, false);
        pad_cap_cancel();
        return;
    }
    if now.wrapping_sub(OP_PADCAP_AT.load(SeqCst) as u32) > PADCAP_MS { pad_cap_cancel(); }
}
/// Control i gets `bit` (0 = none). `clear` = set exactly that (Backspace); otherwise the same lone button again
/// clears, and a control that had the button takes i's old buttons (swap) or just loses that button.
unsafe fn set_pad_btn(i: usize, bit: u32, clear: bool) {
    if i >= NCTRL { return; }
    let old = PADG_MAP[i];
    let new = if clear || (bit != 0 && old == bit) { 0 } else { bit };
    if new != 0 {
        for j in 0..NCTRL {
            if j == i || PADG_MAP[j] & new == 0 { continue; }
            PADG_MAP[j] = if PADG_MAP[j] == new { old } else { PADG_MAP[j] & !new };
            save_pad_btn(j);
        }
    }
    PADG_MAP[i] = new;
    save_pad_btn(i);
    PADG_MAP_GEN.fetch_add(1, SeqCst);
    OP_CHANGES.fetch_add(1, SeqCst);
}
unsafe fn save_pad_btn(i: usize) {
    if OP_WPPS == 0 { return; }
    let mut t = [0u8; 32];
    btn_text(PADG_MAP[i], &mut t);
    let w: unsafe extern "system" fn(*const u8, *const u8, *const u8, *const u8) -> i32 = core::mem::transmute(OP_WPPS);
    w(b"ControllerMap\0".as_ptr(), CTRLS[i].0.as_ptr(), t.as_ptr(), core::ptr::addr_of!(INI) as *const u8);
}
// ---------------------------------------------------------------- button pictures (re-controller.md stage 3)
// Procedural: no image files. Style 0 = Xbox (A green, B red, X blue, Y yellow discs with the letter), 1 = PlayStation
// (cross blue, circle red, square pink, triangle green outlines on a dark disc; L1 R1 L2 R2 Share Options L3 R3),
// 2 = names (text only). Shoulders / triggers / Back / Start / sticks = dark rounded plates with their name; the D-pad =
// a cross with the pressed arm lit. Drawn with the options page's GL state (2D ortho, blend on, y down).
pub(crate) static GLYPH_STYLE: AtomicUsize = AtomicUsize::new(0);   // [Controller] GlyphStyle (read in op_init)
unsafe fn gl_fan(cx: f32, cy: f32, r: f32, c: (f32, f32, f32, f32), g: &Gl) {
    let begin: FnGl1 = core::mem::transmute(OP_GLBEGIN);
    let end: unsafe extern "system" fn() = core::mem::transmute(OP_GLEND);
    let v: unsafe extern "system" fn(f32, f32) = core::mem::transmute(OP_GLVERTEX);
    (g.color)(c.0, c.1, c.2, c.3);
    begin(6); v(cx, cy);                                               // GL_TRIANGLE_FAN
    for k in 0..=24 { let a = k as f32 * (6.2831853 / 24.0); v(cx + r * cos_approx(a), cy + r * sin_approx(a)); }
    end();
}
unsafe fn gl_loop(pts: &[(f32, f32)], close: bool, wid: f32, c: (f32, f32, f32), g: &Gl) {
    let begin: FnGl1 = core::mem::transmute(OP_GLBEGIN);
    let end: unsafe extern "system" fn() = core::mem::transmute(OP_GLEND);
    let v: unsafe extern "system" fn(f32, f32) = core::mem::transmute(OP_GLVERTEX);
    if OP_GLLINEW != 0 { let lw: unsafe extern "system" fn(f32) = core::mem::transmute(OP_GLLINEW); lw(wid); }
    (g.color)(c.0, c.1, c.2, 1.0);
    begin(if close { 2 } else { 3 });                                  // GL_LINE_LOOP / GL_LINE_STRIP
    for p in pts { v(p.0, p.1); }
    end();
}
fn sin_approx(a: f32) -> f32 {                                         // no libm: a short series on [-pi, pi]
    let mut x = a; while x > 3.14159265 { x -= 6.2831853; } while x < -3.14159265 { x += 6.2831853; }
    let x2 = x * x;
    x * (1.0 - x2 / 6.0 * (1.0 - x2 / 20.0 * (1.0 - x2 / 42.0 * (1.0 - x2 / 72.0))))
}
fn cos_approx(a: f32) -> f32 { sin_approx(a + 1.5707963) }
/// Playtest 007: "More settings: mouse pointer not visible when hovering" - the page panel is drawn over the game's pointer
/// (which was drawn before our SwapBuffers pass), so a page draws a pointer of its own on top: a white arrow with a black
/// edge at the pointer's tip (x, y in screen pixels), `s` = pixels per layout unit.
unsafe fn gl_arrow(x: f32, y: f32, s: f32, g: &Gl) {
    if OP_GLBEGIN == 0 { return; }
    let begin: FnGl1 = core::mem::transmute(OP_GLBEGIN);
    let end: unsafe extern "system" fn() = core::mem::transmute(OP_GLEND);
    let v: unsafe extern "system" fn(f32, f32) = core::mem::transmute(OP_GLVERTEX);
    let tri: [(f32, f32); 6] = [(0.0, 0.0), (0.0, 16.0), (11.0, 11.5),      // the head
                                (3.5, 12.0), (7.0, 20.0), (9.5, 18.8)];     // the tail (with the head's corner it makes the notch)
    let shape = |ox: f32, oy: f32| {
        begin(4);                                                          // GL_TRIANGLES
        for k in 0..6 { v(x + (tri[k].0 + ox) * s, y + (tri[k].1 + oy) * s); }
        // the tail's third corner closes onto the head's edge
        v(x + (3.5 + ox) * s, y + (12.0 + oy) * s); v(x + (9.5 + ox) * s, y + (18.8 + oy) * s); v(x + (6.0 + ox) * s, y + (11.8 + oy) * s);
        end();
    };
    (g.color)(0.0, 0.0, 0.0, 1.0);
    for (ox, oy) in [(-1.2f32, 0.0f32), (1.2, 0.0), (0.0, -1.2), (0.0, 1.2), (-0.9, -0.9), (0.9, 0.9), (-0.9, 0.9), (0.9, -0.9)] { shape(ox, oy); }
    (g.color)(1.0, 1.0, 1.0, 1.0);
    shape(0.0, 0.0);
}
/// One button's picture centred at (cx, cy), height h (pixels). `rect` = glRectf.
unsafe fn glyph(g: &Gl, hdc: usize, cx: f32, cy: f32, h: f32, bit: u32, style: usize,
                rect: unsafe extern "system" fn(f32, f32, f32, f32)) {
    let r = h * 0.5;
    let white = (1.0, 1.0, 1.0);
    let label = |t: &[u8], col: (f32, f32, f32)| {
        let w = width(g, hdc, t);
        text(g, cx - w * 0.5, cy + OP_FH as f32 * 0.32, t, col);
    };
    let face = match bit { 0x1000 => Some(0), 0x2000 => Some(1), 0x4000 => Some(2), 0x8000 => Some(3), _ => None };
    if let Some(f) = face {
        if style == 0 {
            let col = [(0.24, 0.66, 0.25), (0.80, 0.18, 0.16), (0.16, 0.42, 0.85), (0.92, 0.72, 0.10)][f];
            gl_fan(cx, cy, r, (col.0, col.1, col.2, 1.0), g);
            label([&b"A\0"[..], b"B\0", b"X\0", b"Y\0"][f], white);
        } else {
            gl_fan(cx, cy, r, (0.16, 0.17, 0.20, 1.0), g);
            let s = r * 0.5; let w = (h / 9.0).max(1.5);
            match f {
                0 => { let c = (0.45, 0.62, 0.95);                         // cross
                       gl_loop(&[(cx - s, cy - s), (cx + s, cy + s)], false, w, c, g);
                       gl_loop(&[(cx - s, cy + s), (cx + s, cy - s)], false, w, c, g); }
                1 => { let c = (0.95, 0.35, 0.38);                         // circle
                       let pts: [(f32, f32); 20] = core::array::from_fn(|k| { let a = k as f32 * 0.3141593;
                           (cx + s * cos_approx(a), cy + s * sin_approx(a)) });
                       gl_loop(&pts, true, w, c, g); }
                2 => gl_loop(&[(cx - s, cy - s), (cx + s, cy - s), (cx + s, cy + s), (cx - s, cy + s)], true, w, (0.92, 0.50, 0.80), g),
                _ => gl_loop(&[(cx, cy - s * 1.1), (cx + s, cy + s * 0.7), (cx - s, cy + s * 0.7)], true, w, (0.35, 0.80, 0.62), g),
            }
        }
        return;
    }
    if bit & 0xf != 0 {                                                // D-pad: a cross, the pressed arm lit
        let (a, t) = (r * 0.95, r * 0.34);
        (g.color)(0.16, 0.17, 0.20, 1.0);
        rect(cx - t, cy - a, cx + t, cy + a); rect(cx - a, cy - t, cx + a, cy + t);
        (g.color)(0.95, 0.95, 0.95, 1.0);
        match bit { 0x1 => rect(cx - t * 0.6, cy - a * 0.95, cx + t * 0.6, cy - t), 0x2 => rect(cx - t * 0.6, cy + t, cx + t * 0.6, cy + a * 0.95),
                    0x4 => rect(cx - a * 0.95, cy - t * 0.6, cx - t, cy + t * 0.6), _ => rect(cx + t, cy - t * 0.6, cx + a * 0.95, cy + t * 0.6) }
        return;
    }
    // plates with a name
    let name: &[u8] = match (bit, style) {
        (0x100, 0) => b"LB\0", (0x200, 0) => b"RB\0", (BTN_LT, 0) => b"LT\0", (BTN_RT, 0) => b"RT\0",
        (0x100, _) => b"L1\0", (0x200, _) => b"R1\0", (BTN_LT, _) => b"L2\0", (BTN_RT, _) => b"R2\0",
        (0x20, 0) => b"View\0", (0x10, 0) => b"Menu\0", (0x20, _) => b"Share\0", (0x10, _) => b"Options\0",
        (0x40, 0) => b"LS\0", (0x80, 0) => b"RS\0", (0x40, _) => b"L3\0", (0x80, _) => b"R3\0",
        _ => b"?\0",
    };
    let w = width(g, hdc, name).max(h * 0.8) + h * 0.35;
    (g.color)(0.16, 0.17, 0.20, 1.0);
    rect(cx + r - w, cy - r * 0.8, cx + r, cy + r * 0.8);                // right-aligned like the text it replaces
    let tw = width(g, hdc, name);
    text(g, cx + r - w * 0.5 - tw * 0.5, cy + OP_FH as f32 * 0.32, name, white);
    let _ = label;
}

/// Test export: control waiting for a pad button + 1 (0 = none) | pad_game capture state << 8.
#[no_mangle]
pub extern "system" fn c47menu_padcap() -> usize { OP_PADCAP.load(SeqCst) | PADG_CAP.load(SeqCst) << 8 }

/// menu.rs nav_step: the rows as targets for the arrows / D-pad - (centre x, centre y, half w, half h) in layout units.
pub(crate) unsafe fn op_nav_rows(out: &mut [(f32, f32, f32, f32); OP_ROWS]) -> usize {
    let s = OP_SCREEN.load(SeqCst);
    if s == 0 { return 0; }
    let mut r = [(0usize, 0.0f32, 0.0f32, 0.0f32, 0.0f32); OP_ROWS];
    let n = rows(s, &mut r);
    for i in 0..n {
        let (_, x0, y0, x1, y1) = r[i];
        out[i] = ((x0 + x1) * 0.5 + OP_OFF.0, (y0 + y1) * 0.5 + OP_OFF.1, (x1 - x0) * 0.5, (y1 - y0) * 0.5);
    }
    n
}

/// input.rs do_action (keyboard arrows / controller): Left / Right on a value row = previous / next value (Accept
/// clicks the row through the normal pointer click = next); while a slot waits for its key, Back cancels and the
/// other pad actions are swallowed (the key itself comes from the keyboard).
pub(crate) unsafe fn op_action(a: Action, repeat: bool) -> bool {
    if OP_SCREEN.load(SeqCst) == 0 { return false; }
    if OP_CAPTURE.load(SeqCst) != 0 {
        if a == Action::Back && !repeat { OP_CAPTURE.store(0, SeqCst); }
        return true;
    }
    // RB / LB (PageNext / PagePrev; Tab on the keyboard) jump onto the mod's rows / back to the stock ones - the
    // arrows' nearest-button rule rarely crosses columns (and Left / Right on a slider knob moves the knob)
    if op_page_up() {                                               // a page: B closes it, Left / Right change a value
        match a {
            Action::Back | Action::Menu => { if !repeat { page_close(); } return true; }
            Action::PageNext | Action::PagePrev => { if !repeat { op_jump(true); } return true; }
            Action::Left | Action::Right => {
                let id = row_at_pointer();
                if (R_ITEM0..R_KEY0).contains(&id) { if !repeat { page_change(id - R_ITEM0, if a == Action::Right { 1 } else { -1 }); } return true; }
                return id != 0;                                     // on Back: nothing sideways
            }
            _ => return false,
        }
    }
    if matches!(a, Action::PageNext | Action::PagePrev) {
        if !repeat { op_jump(a == Action::PageNext); }
        return true;
    }
    if !matches!(a, Action::Left | Action::Right) { return false; }
    // a native Graphics row under the pointer (native_rows.rs): Left / Right = previous / next value, as before
    if OP_SCREEN.load(SeqCst) == 2 && OP_NATIVE_GFX.load(SeqCst) != 0 {
        if let Some(nv) = &NAV {
            if let Some((_, px, py, _)) = pointer(nv) {
                if let Some(r) = nr_gfx_at(px - OP_OFF.0, py - OP_OFF.1) {
                    if r != R_POSTPAGE && (!repeat || r == R_HUDSIZE) { act(r, if a == Action::Right { 1 } else { -1 }); nr_gfx_retext(); }
                    return r != R_POSTPAGE;
                }
            }
        }
    }
    let id = row_at_pointer();
    if !matches!(id, R_SUBS | R_HUDSIZE | R_HUDMODE | R_DOT) { return false; }
    if !repeat || id == R_HUDSIZE { act(id, if a == Action::Right { 1 } else { -1 }); }
    true
}

/// The pointer onto the screen's first mod row (into = true) or back onto a stock row.
unsafe fn op_jump(into: bool) {
    let Some(nv) = &mut NAV else { return };
    let Some((_, px, py, root)) = pointer(nv) else { return };
    let s = OP_SCREEN.load(SeqCst);
    let mut r = [(0usize, 0.0f32, 0.0f32, 0.0f32, 0.0f32); OP_ROWS];
    if rows(s, &mut r) == 0 { return; }
    let (tx, ty) = if into { ((r[0].1 + r[0].3) * 0.5, (r[0].2 + r[0].4) * 0.5) }
                   else { match s { 1 => (130.0, 246.0), 2 => (130.0, 146.0), _ => (270.0, 160.0) } };   // a stock row
    put_cursor(nv, root, px, py, tx + OP_OFF.0, ty + OP_OFF.1);
    SLIDER_SEL.store(0, SeqCst);
}

/// Window hook (menu_proc): clicks on the rows; the key for a quick-key slot.
pub(crate) unsafe fn op_msg(_h: usize, msg: u32, wp: usize, _lp: isize) -> Option<isize> {
    if OP_SCREEN.load(SeqCst) == 0 { OP_CAPTURE.store(0, SeqCst); return None; }
    let pc = OP_PADCAP.load(SeqCst);
    if pc != 0 {                                                     // waiting for a pad button: Esc keeps, Backspace / Delete clears
        match msg {
            0x0100 | 0x0104 => {
                if wp == 0x08 || wp == 0x2e { set_pad_btn(pc - 1, 0, true); }
                pad_cap_cancel();
                return Some(0);
            }
            0x0101 | 0x0105 | 0x0102 | 0x0106 => return Some(0),
            0x0201 | 0x0204 => { pad_cap_cancel(); OP_EAT_UP.store(msg as usize + 1, SeqCst); return Some(0); }
            _ => {}
        }
    }
    let cap = OP_CAPTURE.load(SeqCst);
    if cap != 0 {
        match msg {
            0x0100 | 0x0104 => {                                    // WM_KEYDOWN / WM_SYSKEYDOWN
                OP_CAPTURE.store(0, SeqCst);
                match wp {
                    0x1b => {}                                      // Esc: keep the key
                    0x08 | 0x2e => set_slot_key(cap - 1, 0),        // Backspace / Delete: none
                    0x5b | 0x5c | 0x2c => OP_CAPTURE.store(cap, SeqCst),   // Win / PrintScreen: ignored
                    _ => set_slot_key(cap - 1, norm_vk(wp, _lp) & 0xff),   // Left / Right Alt, Ctrl, Shift told apart
                }
                return Some(0);
            }
            0x0101 | 0x0105 | 0x0102 | 0x0106 => return Some(0),    // its key up / char
            0x0201 | 0x0204 => { OP_CAPTURE.store(0, SeqCst); OP_EAT_UP.store(msg as usize + 1, SeqCst); return Some(0); }
            _ => {}
        }
    }
    if op_page_up() {
        if wp == 0x1b && (msg == 0x0100 || msg == 0x0101) {        // Esc: close the page (not the screen)
            if msg == 0x0100 && _lp & (1 << 30) == 0 { page_close(); }
            return Some(0);
        }
        if wp == 0x09 && (msg == 0x0100 || msg == 0x0101) { if msg == 0x0100 { op_jump(true); } return Some(0); }
        if (msg == 0x0202 || msg == 0x0205) && OP_EAT_UP.load(SeqCst) == msg as usize { OP_EAT_UP.store(0, SeqCst); return Some(0); }
        if msg == 0x0201 || msg == 0x0204 {                         // a click: a row, or nothing (never the screen below)
            let id = row_at_pointer();
            if id != 0 { act(id, if msg == 0x0201 { 1 } else { -1 }); }
            OP_EAT_UP.store(msg as usize + 1, SeqCst);
            return Some(0);
        }
        if msg == 0x020A { return Some(0); }                        // the wheel: not the stock list below
        return None;
    }
    if wp == 0x09 && (msg == 0x0100 || msg == 0x0101) {           // Tab: onto the mod rows / back
        if msg == 0x0100 && _lp & (1 << 30) == 0 { op_jump(row_at_pointer() == 0); }
        return Some(0);
    }
    if (msg == 0x0202 || msg == 0x0205) && OP_EAT_UP.load(SeqCst) == msg as usize { OP_EAT_UP.store(0, SeqCst); return Some(0); }
    // the native Subtitles row (native_rows.rs): the engine's own click never reaches it on the Sound page, so the
    // click (a pad A / Enter posts one at the pointer too) is tested here against the row's box
    // the native Graphics rows (native_rows.rs): the stock groups' boxes on that page catch the engine's click above
    // y ~360 (only Post FX & camera and the FOV row got theirs), so the click is tested here too
    if (msg == 0x0201 || msg == 0x0204) && OP_SCREEN.load(SeqCst) == 2 && OP_NATIVE_GFX.load(SeqCst) != 0 {
        if let Some(nv) = &NAV {
            if let Some((_, px, py, _)) = pointer(nv) {
                if let Some(r) = nr_gfx_at(px - OP_OFF.0, py - OP_OFF.1) {
                    // left click = next value, right click = previous (as the overlay rows did)
                    act(r, if msg == 0x0201 { 1 } else { -1 }); nr_gfx_retext(); nr_gfx_count();
                    OP_EAT_UP.store(msg as usize + 1, SeqCst); return Some(0);
                }
            }
        }
    }
    if msg == 0x0201 && OP_SCREEN.load(SeqCst) == 1 && op_native_subs() {
        if let Some(nv) = &NAV {
            if let Some((_, px, py, _)) = pointer(nv) {
                if ns_click(px - OP_OFF.0, py - OP_OFF.1) { OP_EAT_UP.store(0x0202, SeqCst); return Some(0); }
            }
        }
    }
    if msg == 0x0201 || msg == 0x0204 {
        let id = row_at_pointer();
        if id != 0 {
            act(id, if msg == 0x0201 { 1 } else { -1 });
            OP_EAT_UP.store(msg as usize + 1, SeqCst);
            return Some(0);
        }
    }
    None
}

unsafe fn font(g: &Gl, hdc: usize, fh: i32) -> bool {
    let ctx = (g.get_ctx)();
    if ctx == 0 { return false; }
    if ctx == OP_CTX && fh == OP_FH && OP_LISTS != 0 { return true; }
    if OP_LISTS != 0 && ctx == OP_CTX { (g.delete_lists)(OP_LISTS, 96); }
    if OP_FONT != 0 { (g.delete_obj)(OP_FONT); }
    OP_FONT = (g.create_font)(-fh, 0, 0, 0, 400, 0, 0, 0, 0, 0, 0, 4, 0, b"Times New Roman\0".as_ptr());   // the stock look: serif
    OP_LISTS = (g.gen_lists)(96);
    OP_CTX = ctx; OP_FH = fh;
    if OP_FONT == 0 || OP_LISTS == 0 { OP_LISTS = 0; return false; }
    (g.push_cattrib)(1);
    for (p, v) in [(0x0cf5u32, 4i32), (0x0cf2, 0), (0x0cf3, 0), (0x0cf4, 0), (0x0cf1, 0), (0x0cf0, 0)] { (g.pixel_store)(p, v); }
    let old = (g.select)(hdc, OP_FONT);
    let made = (g.use_font)(hdc, 32, 96, OP_LISTS);
    (g.select)(hdc, old);
    (g.pop_cattrib)();
    if made == 0 { (g.delete_lists)(OP_LISTS, 96); OP_LISTS = 0; return false; }
    true
}

fn clen(t: &[u8]) -> usize { t.iter().position(|&b| b == 0).unwrap_or(t.len()) }

/// Tests (overlap check): rows whose drawn label runs into its value (less than 6 px apart at the real screen size),
/// counted per frame drawn; OP_OVF_LAST = the last frame's count, OP_OVF_ROW = the last such row's id.
static OP_OVF: AtomicUsize = AtomicUsize::new(0);
static OP_OVF_LAST: AtomicUsize = AtomicUsize::new(0);
static OP_OVF_ROW: AtomicUsize = AtomicUsize::new(0);
/// A label at x0 (px) and a value right-aligned at x1 (px) on one row: drawn, and checked for a collision.
unsafe fn lv(g: &Gl, hdc: usize, id: usize, x0: f32, yb: f32, label: &[u8], cl: (f32, f32, f32), x1: f32, val: &[u8], cv: (f32, f32, f32)) {
    let (lw, vw) = (width(g, hdc, label), width(g, hdc, val));
    text(g, x0, yb, label, cl);
    text(g, x1 - vw, yb, val, cv);
    if vw > 0.0 && x0 + lw + 6.0 > x1 - vw { OP_OVF.fetch_add(1, SeqCst); OP_OVF_ROW.store(id, SeqCst); }
}

unsafe fn width(g: &Gl, hdc: usize, t: &[u8]) -> f32 {
    let n = clen(t);
    if n == 0 { return 0.0; }
    let old = (g.select)(hdc, OP_FONT);
    let mut e = [0i32; 2];
    (g.extent)(hdc, t.as_ptr(), n as i32, &mut e);
    (g.select)(hdc, old);
    e[0] as f32
}

unsafe fn text(g: &Gl, x: f32, y: f32, t: &[u8], c: (f32, f32, f32)) {
    let n = clen(t);
    if n == 0 { return; }
    (g.color)(c.0, c.1, c.2, 1.0); (g.raster)(x, y); (g.call_lists)(n as i32, 0x1401, t.as_ptr());
}

/// A key's short name for the item-keys panel.
pub(crate) fn vk_name(vk: usize, out: &mut [u8; 12]) {
    *out = [0; 12];
    let put = |o: &mut [u8; 12], s: &[u8]| { o[..s.len()].copy_from_slice(s); };
    match vk {
        0 => put(out, b"-"),
        0x04 => put(out, b"MMB"),                 // middle mouse; at 640x480 the Item keys panel has 64 px after "Fast forward" ("Mouse 3" = 65)
        0x30..=0x39 | 0x41..=0x5a => out[0] = vk as u8,
        0x60..=0x69 => { put(out, b"Num "); out[4] = b'0' + (vk - 0x60) as u8; }
        0x70..=0x78 => { out[0] = b'F'; out[1] = b'1' + (vk - 0x70) as u8; }
        0x79..=0x7b => { put(out, b"F1"); out[2] = b'0' + (vk - 0x79) as u8; }
        0x09 => put(out, b"Tab"), 0x20 => put(out, b"Space"), 0x10 => put(out, b"Shift"), 0xa0 => put(out, b"L Shift"),
        0xa1 => put(out, b"R Shift"), 0x11 => put(out, b"Ctrl"), 0xa2 => put(out, b"L Ctrl"), 0xa3 => put(out, b"R Ctrl"),
        0x12 => put(out, b"Alt"), 0xa4 => put(out, b"L Alt"), 0xa5 => put(out, b"R Alt"), 0x0d => put(out, b"Enter"),
        0x25 => put(out, b"Left"), 0x26 => put(out, b"Up"), 0x27 => put(out, b"Right"), 0x28 => put(out, b"Down"),
        0xbd => put(out, b"-"), 0xbb => put(out, b"="), 0xc0 => put(out, b"`"), 0xdb => put(out, b"["), 0xdd => put(out, b"]"),
        0xba => put(out, b";"), 0xde => put(out, b"'"), 0xbc => put(out, b","), 0xbe => put(out, b"."), 0xbf => put(out, b"/"),
        _ => { put(out, b"Key "); let mut x = vk; let mut t = [0u8; 3]; let mut k = 0;
               loop { t[k] = b'0' + (x % 10) as u8; k += 1; x /= 10; if x == 0 || k == 3 { break; } }
               let mut n = 4; while k > 0 { k -= 1; out[n] = t[k]; n += 1; } }
    }
}

fn scale_name(v: isize, out: &mut [u8; 12]) {
    *out = [0; 12];
    if v <= 0 { out[..4].copy_from_slice(b"Auto"); return; }
    let v = v as usize;
    out[0] = b'0' + (v / 100) as u8; out[1] = b'.'; out[2] = b'0' + (v / 10 % 10) as u8; out[3] = b'0' + (v % 10) as u8; out[4] = b'x';
}

/// overlay.rs SwapBuffers hook: the rows of the options screen that is up.
pub(crate) unsafe fn op_draw(g: &Gl, hdc: usize) {
    let s = OP_SCREEN.load(SeqCst);
    if s == 0 { return; }
    OP_OVF_LAST.store(OP_OVF.swap(0, SeqCst), SeqCst);              // the previous frame's collisions (tests)
    let Some(nv) = &NAV else { return };
    if OP_GLRECT == 0 {
        let gl = module(b"opengl32.dll");
        if gl.is_null() { return; }
        OP_GLRECT = export(gl, b"glRectf"); OP_GLBLEND = export(gl, b"glBlendFunc"); OP_GLENABLE = export(gl, b"glEnable");
        OP_GLBEGIN = export(gl, b"glBegin"); OP_GLEND = export(gl, b"glEnd"); OP_GLVERTEX = export(gl, b"glVertex2f");
        OP_GLLINEW = export(gl, b"glLineWidth");
        if OP_GLRECT == 0 || OP_GLBLEND == 0 || OP_GLENABLE == 0 { OP_GLRECT = 0; return; }
    }
    let rect: unsafe extern "system" fn(f32, f32, f32, f32) = core::mem::transmute(OP_GLRECT);
    let blend: unsafe extern "system" fn(u32, u32) = core::mem::transmute(OP_GLBLEND);
    let enable: FnGl1 = core::mem::transmute(OP_GLENABLE);
    let mut rc = [0i32; 4];
    let w = (g.win_from_dc)(hdc);
    if w == 0 || (g.client_rect)(w, &mut rc) == 0 || rc[2] < 64 || rc[3] < 48 { return; }
    let (cw, ch) = (rc[2] as f32, rc[3] as f32);
    let si = u32at(nv.sysi_var);
    let (lw, lh) = if ok(si, 0x30) { (u32at(si + 0x19) as i32 as f32, u32at(si + 0x1d) as i32 as f32) } else { (640.0, 480.0) };
    if lw < 320.0 || lh < 200.0 { return; }
    let (kx, ky) = (cw / lw, ch / lh);
    let off = OP_OFF;
    let px = |mx: f32| (mx + off.0) * kx;
    let py = |my: f32| (my + off.1) * ky;
    let fh = (19.0 * ky) as i32;
    if fh < 8 || !font(g, hdc, fh) { return; }
    // hover (the game's pointer)
    let hover = row_at_pointer();
    OP_HOVER.store(hover, SeqCst);
    (g.push_attrib)(0x000f_ffff);
    (g.push_cattrib)(1);
    (g.matrix_mode)(0x1701); (g.push_matrix)(); (g.load_identity)();
    (g.ortho)(0.0, cw as f64, ch as f64, 0.0, -1.0, 1.0);             // y down
    (g.matrix_mode)(0x1700); (g.push_matrix)(); (g.load_identity)();
    (g.viewport)(0, 0, rc[2], rc[3]);
    for cap in [0x0de1u32, 0x0b71, 0x0b50, 0x0b60, 0x0bc0, 0x0b44, 0x0b90, 0x0c11, 0x0de0] { (g.disable)(cap); }
    enable(0x0be2); blend(0x0302, 0x0303);
    (g.list_base)(OP_LISTS - 32);
    let grey = (0.60, 0.64, 0.70); let dark = (0.22, 0.25, 0.30); let red = (0.72, 0.10, 0.10);
    let base = |y0: f32, y1: f32| py(y0) + (py(y1) - py(y0)) * 0.5 + fh as f32 * 0.32;   // text baseline in a row
    let mut r = [(0usize, 0.0f32, 0.0f32, 0.0f32, 0.0f32); OP_ROWS];
    let n = rows(s, &mut r);
    let cap = OP_CAPTURE.load(SeqCst);
    let page = OP_PAGE.load(SeqCst);
    if page != 0 {                                                   // a page over the screen
        (g.color)(0.97, 0.97, 0.97, 1.0); rect(px(PG_L), py(PG_Y0), px(PG_R), py(PG_FOOT + 24.0));
        (g.color)(0.72, 0.10, 0.10, 1.0); rect(px(PG_L), py(PG_Y0), px(PG_R), py(PG_Y0 + 2.0));
        let title: &[u8] = match page { 1 => b"Post FX & camera\0", 3 => b"Controller buttons\0", 4 => b"All mod keys\0", _ => b"Mod & controller\0" };
        text(g, px(36.0), base(PG_Y0 + 6.0, PG_Y0 + 28.0), title, dark);
        if page == 4 {
            text(g, px(36.0), base(PG_Y0 + 28.0, PG_Y0 + 48.0), b"Click a key to change it (Esc: keep, Backspace: none); the game's own keys: its list\0", grey);
        } else if page == 3 {
            text(g, px(36.0), base(PG_Y0 + 28.0, PG_Y0 + 48.0), b"A / click a row, then press the new button (sticks: walk / look)\0", grey);
        } else if page == 2 {
            text(g, px(36.0), base(PG_Y0 + 28.0, PG_Y0 + 48.0), b"GAMEPLAY\0", red);
            text(g, px(332.0), base(PG_Y0 + 28.0, PG_Y0 + 48.0), b"CONTROLLER\0", red);
        } else {
            text(g, px(36.0), base(PG_Y0 + 28.0, PG_Y0 + 48.0), b"OpenGL only - all off = the original look\0", grey);
        }
        let items = page_items(page);
        if page == 4 {
            let f: &[u8] = if cap != 0 { b"Press a key (Esc: keep)\0" } else { b"Esc / B: back\0" };
            text(g, px(36.0), base(PG_FOOT, PG_FOOT + 22.0), f, if cap != 0 { red } else { grey });
        } else if page == 3 {
            let f: &[u8] = if OP_PADCAP.load(SeqCst) != 0 { b"Press a button (Esc: keep, Backspace: none)\0" }
                           else { b"Applies at once      Esc / B: back\0" };
            text(g, px(36.0), base(PG_FOOT, PG_FOOT + 22.0), f, if OP_PADCAP.load(SeqCst) != 0 { red } else { grey });
        } else if items.iter().any(|o| o.live == L_START) {
            text(g, px(36.0), base(PG_FOOT, PG_FOOT + 22.0), b"* from the next start      Esc / B: back\0", grey);
        } else {
            text(g, px(36.0), base(PG_FOOT, PG_FOOT + 22.0), b"Applies at once      Esc / B: back\0", grey);
        }
    } else if s == 3 {                                               // the item-keys panel
        let (l, rr, t) = KP;
        let bottom = t + 26.0 + KROW * (PANEL_SHOWN + 1) as f32 + 24.0;
        (g.color)(1.0, 1.0, 1.0, 0.82); rect(px(l - 6.0), py(t - 4.0), px(rr + 4.0), py(bottom));
        (g.color)(0.72, 0.10, 0.10, 1.0); rect(px(l - 6.0), py(t - 4.0), px(rr + 4.0), py(t - 2.0));
        text(g, px(l), base(t, t + 22.0), b"Item keys\0", dark);
        let f: &[u8] = if cap != 0 { b"Press a key (Esc: keep)\0" } else { b"Tab / RB: in, out\0" };
        text(g, px(l), base(bottom - 24.0, bottom - 2.0), f, if cap != 0 { red } else { grey });
    }
    for i in 0..n {
        let (id, x0, y0, x1, y1) = r[i];
        let c = if hover == id { dark } else { grey };
        let yb = base(y0, y1);
        match id {
            R_POSTPAGE | R_MODPAGE | R_PADPAGE | R_KEYSPAGE => {
                let t: &[u8] = match id { R_POSTPAGE => b"Post FX & camera\0", R_PADPAGE => b"Controller buttons\0",
                                          R_KEYSPAGE => b"All mod keys\0", _ => b"More settings\0" };
                text(g, px(if id == R_PADPAGE || id == R_KEYSPAGE { x0 } else { x0 + 2.0 }), yb, t, c);
                text(g, px(x1 - 4.0) - width(g, hdc, b">\0"), yb, b">\0", c);
            }
            _ if id >= R_PAD0 && id < R_PAD0 + NCTRL => {
                let i = id - R_PAD0;
                let mut v = [0u8; 32];
                let waiting = OP_PADCAP.load(SeqCst) == i + 1;
                let m = PADG_MAP[i];
                let style = GLYPH_STYLE.load(SeqCst);
                text(g, px(x0), yb, CTRLS[i].1, c);
                if !waiting && style < 2 && m != 0 && m & (m - 1) == 0 && OP_GLBEGIN != 0 {
                    let h = (py(y1) - py(y0)) * 0.86;
                    glyph(g, hdc, px(x1 - 4.0) - h * 0.75, (py(y0) + py(y1)) * 0.5, h, m, style, rect);
                } else {
                    if waiting { v[..3].copy_from_slice(b"..."); } else { btn_text(m, &mut v); }
                    if px(x0) + width(g, hdc, CTRLS[i].1) + 6.0 > px(x1 - 4.0) - width(g, hdc, &v) { OP_OVF.fetch_add(1, SeqCst); OP_OVF_ROW.store(id, SeqCst); }
                    text(g, px(x1 - 4.0) - width(g, hdc, &v), yb, &v, if waiting { red } else { c });
                }
            }
            R_BACK => { text(g, px(x1 - 4.0) - width(g, hdc, b"Back\0"), yb, b"Back\0", c); }
            _ if (R_KEY0..R_KEY0 + KP_MAX).contains(&id) => {
                let mut rows: [KeyRow; KP_MAX] = [(b"\0", [0; 16], usize::MAX); KP_MAX];
                let k = kp_rows(&mut rows);
                if id - R_KEY0 < k {
                    let (lab, mut key, e) = rows[id - R_KEY0];
                    let waiting = e < SLOTS_SHOWN && cap == e + 1;
                    if waiting { key = [0; 16]; key[..3].copy_from_slice(b"..."); }
                    lv(g, hdc, id, px(x0), yb, lab, c, px(x1 - 4.0), &key, if waiting { red } else { c });
                }
            }
            _ if (R_ITEM0..R_KEY0).contains(&id) => {
                let Some(o) = page_items(page).get(id - R_ITEM0) else { continue };   // (the worker closed the page since rows())
                let mut lab = [0u8; 40];
                let ln = clen(o.label); lab[..ln].copy_from_slice(&o.label[..ln]);
                if o.live == L_START && ln + 2 < 40 { lab[ln] = b' '; lab[ln + 1] = b'*'; }
                let val: &[u8] = if pg_avail(o) { o.ch[PG_IDX[id - R_ITEM0]].0 } else { b"n/a\0" };
                lv(g, hdc, id, px(x0), yb, &lab, c, px(x1 - 4.0), val, c);
            }
            R_SUBS => {
                let (bx, by) = (px(260.0), py(219.0)); let (bw, bh) = (16.0 * kx, 16.0 * ky);
                (g.color)(grey.0, grey.1, grey.2, 1.0); rect(bx + 2.0 * kx, by + 2.0 * ky, bx + bw - 2.0 * kx, by + bh - 2.0 * ky);
                (g.color)(1.0, 1.0, 1.0, 1.0); rect(bx + 3.5 * kx, by + 3.5 * ky, bx + bw - 3.5 * kx, by + bh - 3.5 * ky);
                if SUBS_ON.load(SeqCst) != 0 { (g.color)(red.0, red.1, red.2, 1.0); rect(bx + 5.0 * kx, by + 5.0 * ky, bx + bw - 5.0 * kx, by + bh - 5.0 * ky); }
                text(g, px(280.0), yb, b"Subtitles\0", c);
            }
            R_HUDSIZE | R_HUDMODE | R_DOT => {
                let mut v = [0u8; 12];
                let (label, val): (&[u8], &[u8]) = match id {
                    R_HUDSIZE => { let sc = OP_SCALE.load(SeqCst);
                                   if sc == -1 { v[..3].copy_from_slice(b"n/a"); } else { scale_name(sc, &mut v); }
                                   (b"HUD size\0", &v) }
                    R_HUDMODE => (b"HUD\0", if HUD_OFF.load(SeqCst) == 1 { b"Hidden\0" } else { b"Shown\0" }),
                    _ => (b"Centre dot\0", if HUD_DOT.load(SeqCst) == 1 { b"On\0" } else { b"Off\0" }),
                };
                lv(g, hdc, id, px(x0 + 2.0), yb, label, c, px(x1 - 4.0), val, c);
            }
            _ => {
                let slot = id - R_SLOT0;
                let mut v = [0u8; 12];
                if cap == slot + 1 { v[..3].copy_from_slice(b"..."); } else { vk_name(entry_key(slot), &mut v); }
                lv(g, hdc, id, px(x0), yb, SLOT_NAMES[slot], c, px(x1 - 4.0), &v, if cap == slot + 1 { red } else { c });
            }
        }
    }
    if page != 0 {                                                   // the page hides the game's own pointer: draw one on top
        if let Some((_, ptx, pty, _)) = pointer(nv) { gl_arrow(ptx * kx, pty * ky, ky, g); }
    }
    (g.matrix_mode)(0x1700); (g.pop_matrix)();
    (g.matrix_mode)(0x1701); (g.pop_matrix)();
    (g.pop_cattrib)();
    (g.pop_attrib)();
    OP_FRAMES.fetch_add(1, SeqCst);
}

/// Test export: screen (0 none, 1 sound, 2 graphics, 3 keys) | hovered row << 4 | capturing slot + 1 << 12
/// | changes << 16 | frames drawn (low 8 bits) << 24.
#[no_mangle]
pub extern "system" fn c47menu_options() -> usize {
    OP_SCREEN.load(SeqCst) | (OP_HOVER.load(SeqCst) & 0xff) << 4 | (OP_CAPTURE.load(SeqCst) & 0xf) << 12
        | (OP_CHANGES.load(SeqCst) & 0xff) << 16 | (OP_FRAMES.load(SeqCst) & 0xff) << 24
}
/// Test export (overlap check): the overlay's rows now, as (id, x0, y0, x1, y1) in menu 640x480 units, 5 floats each
/// (the id as a float) into `out` (`cap` rows); then the backgrounds: id 1000 = a page's panel, 1001 = the Item keys
/// panel. Returns the count. `ovf` (2 u32): [0] the last frame's label / value collisions, [1] the last such row id.
#[no_mangle]
pub extern "system" fn c47menu_op_rows(out: *mut f32, cap: usize, ovf: *mut u32) -> usize {
    unsafe {
        let s = OP_SCREEN.load(SeqCst);
        let mut r = [(0usize, 0.0f32, 0.0f32, 0.0f32, 0.0f32); OP_ROWS];
        let mut n = if s != 0 { rows(s, &mut r) } else { 0 };
        let mut all = [(0usize, 0.0f32, 0.0f32, 0.0f32, 0.0f32); OP_ROWS + 2];
        all[..n].copy_from_slice(&r[..n]);
        if s != 0 && OP_PAGE.load(SeqCst) != 0 { all[n] = (1000, PG_L, PG_Y0, PG_R, PG_FOOT + 24.0); n += 1; }
        else if s == 3 { let (l, rr, t) = KP; all[n] = (1001, l - 6.0, t - 4.0, rr + 4.0, t + 26.0 + KROW * (PANEL_SHOWN + 1) as f32 + 24.0); n += 1; }
        if !out.is_null() {
            for i in 0..n.min(cap) {
                let (id, a, b, c, d) = all[i];
                for (k, v) in [id as f32, a, b, c, d].iter().enumerate() { *out.add(i * 5 + k) = *v; }
            }
        }
        if !ovf.is_null() { *ovf = OP_OVF_LAST.load(SeqCst) as u32; *ovf.add(1) = OP_OVF_ROW.load(SeqCst) as u32; }
        n
    }
}
/// Test export: quick-key slot i's key.
#[no_mangle]
pub extern "system" fn c47menu_quick_key(i: usize) -> usize { unsafe { if i < QI_SLOTS { QI_KEY[i] } else { 0 } } }
/// Test export: Subtitles | HUD hidden (F4 / the Graphics "HUD" row) << 1 | CenterDot << 2 | the HUD
/// scale shown (x100) << 8.
#[no_mangle]
pub extern "system" fn c47menu_mod_settings() -> usize {
    SUBS_ON.load(SeqCst) | HUD_OFF.load(SeqCst) << 1 | HUD_DOT.load(SeqCst) << 2 | (OP_SCALE.load(SeqCst).max(0) as usize) << 8
}
/// Test export: the game's menu pointer (x << 16 | y, layout units; 0 = none shown).
#[no_mangle]
pub extern "system" fn c47menu_pointer() -> usize {
    unsafe { match &NAV { Some(nv) => match pointer(nv) { Some((_, x, y, _)) => ((x.max(0.0) as usize) << 16) | (y.max(0.0) as usize & 0xffff), None => 0 }, None => 0 } }
}/// Test export: the open page (0 none, 1 Post FX & camera, 2 Mod & controller) | each item's choice index, 2 bits
/// each from bit 4 (item i at bits 4 + 2i).
#[no_mangle]
pub extern "system" fn c47menu_page() -> usize {
    unsafe { let mut v = OP_PAGE.load(SeqCst); for i in 0..14 { v |= (PG_IDX[i] & 3) << (4 + 2 * i); } v }
}