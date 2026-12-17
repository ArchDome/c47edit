# fp-jitter (camera / first-person lane), 2026-12-02 night

## 1. First person very jittery (owner, playtest 007)

Bisect by reading, not by building every commit: the jitter reports start with 007 = FirstPersonAnchor (69168a8, "the eye
rides on 47, not on the trailing follow camera"). lean_eye (feature off), fp3_tick (only acts on edges), the ladder guide and
fp_clamp changes do not touch the eye every frame.

Measured (tools/tests/test_fp_jitter.py, C1_2, per-frame eye from the c47menu_fpview export, random 8..33 ms frame times
through the virtual clock): 47's position (hero +0x8e8) changes in LOGIC TICKS (~33 ms; 2.6 cm walking, 7.8 cm running): on one render
frame he moves one step, on the next none, after a long frame three. The eye was exactly his raw position, so at a real frame
rate (60+ fps) it stutters. The old follow camera eased after him (and sat 24-40 cm behind: the sprint-face clip), which hid it.
Lockstep tests at a constant 1/30 s per frame cannot show it (one tick per frame), which is why no test caught it.

Fix: first_person.rs `fp_hero_xz`: the eye's ground position follows 47 through two cascaded low-pass stages, tau 22 ms each
(game time, so frame rate does not matter). Lag behind him ~ 2 x tau x speed = ~3 cm walking, ~10 cm running (eye still 14+ cm ahead of his
position), exactly on him at rest, snaps on teleports / long frames (>200 ms) / jumps > 60 cm. ini `FirstPersonSmooth=1` (0 = raw position).
Eye speed per frame relative sd: raw 1.3 -> smoothed 0.6 (test limit 0.8).

Not reproduced: jitter while LOOKING. With random frame times the yaw rate per frame follows the frame time (mouse counts are
applied per game time) and has no steps; the mouse look is as smooth as the engine's own. If the owner still sees it when
turning on the spot, the next suspects are the mouse counts per frame (focus_hold / overlay cursor re-centring) - an F12 snapshot
log during a turn would show it.

The existing test_first_person_run checks 20..35 cm ahead of 47 while running: the smoothing's lag makes that 14..25, so its
lower bound is now 12.

## 2. Cinematic mode with a free mouse cursor (feature cursor_aim, option CinematicCursor, default OFF)

plugins/c47menu/src/cursor_aim.rs; Options > Mouse & Keyboard > More settings: "Cinematic cursor aim" (takes effect at the next
start, like the other L_START rows); ini [Menu] CinematicCursor=0. Test: tools/tests/test_cinematic_cursor.py (PASS).

What it does, in cinematic mode (F2) with the option on and no menu / laptop: the mouse no longer turns 47 (hero+0x900 = 0, kept
by fp_mouse_on), the OS cursor is shown (ShowCursor + WM_SETCURSOR arrow), the cursor position comes from the mouse messages, and
every shot of 47's goes to the point under the cursor.

RE of the shot ray (decompile, local only):
- Bullets are projectiles; HitmanDlc 0xfdd6f50 is their per-frame update (ecx = projectile): dir = vector from the projectile's own
  rotation (vfunc 0x180 -> 0xfe78770 -> [ebp-0x44]), pos += dir x speed(+0xb4) x dt, then the scene raycast (vfunc 0x3c0, flags 2 / -1)
  over the step. Start position = +8/+0xc/+0x10, "launched" flag +0xcc.
- The camera object (MouseConCam) holds only its position (+8), no matrix: the camera is not where the shot gets its direction.
- Hook: stub at 0xfdd6fc1 (9 bytes: fld qword [ebp-0x2c] ; fmul qword [esi+0xb4]) calls ca_proj(esi, ebp). On a projectile's first
  update within 400 ms of a hero shot (shot.rs SHOT_HERO), starting < 250 cm from 47, the direction becomes muzzle -> the world point
  under the cursor (scene ray from just past 47 along the cursor ray; the same cast and struct as fp_clamp_ray; hit point at +0x2c),
  remembered per projectile pointer (16-entry table) for its later updates. 47's heading is never touched.
- The cursor ray: camera view (c47menu_fpview rows forward / up / right) + the first glFrustum of the frame (right / top / near, a
  small IAT hook on RenderOpenGL's glFrustum, only with the option on) + the client size.
- Test (headless, C1_2, Silverballer): bullet directions traced like test_first_person_aim; clicks at the centre / 200 px right / 120 px
  up: bullet = (hit point - muzzle) within 0.00 deg, 20.3 / 12.3 deg away from the straight shot, 47's yaw unchanged, mouse-control byte 0.

NOT verified in the real game (headless stubs the window): (a) that the game stops re-centring the OS cursor every frame once
hero+0x900 = 0 (if it does not, the cursor stays in the middle and shots go straight ahead = no harm); (b) the visible arrow cursor
(ShowCursor count + WM_SETCURSOR). F12 snapshot / the owner's report will tell. The bullet model is not turned with its direction
(only the movement vector is), the damage and the hit follow the flight.

## 3. Look-jitter evidence in the F12 snapshot (debug mode)

playtest.rs `pt_look` (called from fp_record / fp_clamp = every final camera set) keeps the last ~512 frames: game time (ms), view yaw /
pitch, eye ground position. The snapshot JSON now has `look_last_2s`: frames, fps, dt_ms_min / max, max_dyaw_cdeg / max_dpitch_cdeg
(1/100 deg), max_eye_step_cm and `per_frame` = [dt_ms, dyaw_cdeg, dpitch_cdeg, eye_step_mm x... (eye step in 1/10 cm)]. How to read it:
take F12 while turning on the spot or walking; even dt_ms with an uneven dyaw / eye step = jitter in the view; dt_ms itself uneven =
the game's frame pacing. test_playtest_debug checks the field is there and well formed (PASS).

Test group on the tip before this commit (first_person, fp_jitter, fp_third_person, cinematic_cursor, lean, camera, free_look, scope, options_pages):
15 of 15 passed (test_options_pages flaky once under load, passed alone).

## 4. First-person eye pull-back + wider view (2026-12-03)

ini [Menu] `FirstPersonBack` (cm, default 0; shipped ini 5) moves the eye further back along the heading (first_person.rs `fp_anchor`),
`FirstPersonFov` (% of the stock frustum width / height, default 100; shipped 110, clamped 80..140) scales the first 3D glFrustum of a
frame while FP_ON == 2 (cursor_aim.rs `ca_frustum`; the hook is installed when the option is not 100 even with the cursor option off).
Options > Mouse & Keyboard > More settings: "First-person eye back" (Stock / 5 / 10 / 15 cm), "First-person view width" (Stock / Wide 110 / Wider 120);
both L_START (next start). Test: tools/tests/test_fp_back_fov.py (Back 10, Fov 120: eye = Forward - 2.7 - 10 cm ahead of 47, frustum x1.20;
export c47menu_fov) PASS. The old 20..35 cm run test still passes with the shipped 5 cm (bounds 14..45).

## 5. Steady turn, Contracts style: `HeadFollow` (c47turn.ini [Camera], default 0; Options row "Steady turn (body holds)")

(Not the existing [Turn] SteadyHead: that removes the head rocking of the turn-in-place animation.)

Body: c47turn camera.rs `follow_input` (free look already keeps the camera heading CH and turns 47 to it). With HeadFollow=1, standing
(no movement key) and with no gun in hand, 47 does not turn until the camera is more than HeadFollowAngle (50) deg round; then he catches up
smoothly (0.2 x the gap per input frame, 0.3..1.5 units = 1.5..7.5 deg) until within 6 deg. Moving, or a gun in hand: he follows at once as
before (bullets leave along his heading in third person, so an armed 47 must face the camera). "Gun in hand" = c47menu firemode.rs fm_gun
(weapon item in hero+0x4c), published in c47menu_cam[13] by `fm_armed_tick` each worker tick.

Head: found by reading the per-frame deform HitmanDlc 0xfdb4520 (re-model-fidelity.md) and probing it (scratch/cc_probe_head.py):
- ecx of the deform for 47 IS the player object (hero); other characters have 25 bones, 47's skin has 29.
- skin = [model+0x1f6]; bone count = [skin]; the pose array = [skin+0x18], 12 floats a bone: translation x y z, then a 3x3 used as
  out_k = p2*m[3+k] + p1*m[6+k] + p0*m[9+k]. Model space, y up, units cm; bone 5 Neck (y 35.3), bone 6 Head (y 42.0), bone 0 Ground (y -115).
- the animation rewrites the array every frame (a marker written from outside was gone in 2 frames), so a hook at the deform entry never
  compounds: stub at 0xfdb4520 (8 bytes: push ebp; mov ebp,esp; mov eax,0xc2c4) calls `camera::head_pose(ecx)`.
- head_pose turns the head's three columns about the vertical (m[9-3j], m[11-3j] pairs) by the camera-minus-body gap, eased 0.35 a frame,
  at most 80 deg; the translation (the neck joint) stays. Export c47turn_head: [0] frames turned, [1] angle now, [2] hook installed, [3] gap.
Direction CHECKED (screenshots from scratch/cc_probe_head_shot.py, camera ~50 deg round, body held): his torso shows at an angle while the back
of his head faces the camera: HEAD_SIGN = +1 is right. Test notes: hero_yaw() is already in degrees; the view row of c47menu_fpview points 180 deg from CH.
Tests: tools/tests/test_head_follow.py (body stays at 25 deg, follows past 50, catches up smoothly, stays again, follows when walking).

## 6. PickupHeadFollow (c47turn.ini [Camera], default 0; Options row "Head follows camera (pickup)")

While the pickup animation runs (ThirdPersonPickupMs after the pickup request) the head follows the camera as in HeadFollow (same hook,
gap up to 80 deg, eased). c47menu publishes "pickup running" in c47menu_cam[14] (first_person.rs fp3_tick); c47turn head_pose reads it.
Test: tools/tests/test_pickup_head_follow.py (c47turn + c47menu loaded together).
BUG FOUND on the way: c47turn (NoActionBreak, GP_SITE) and c47menu (fpq_install) patch the same 7 bytes at 0xfd9b030. With c47turn installed
first, c47menu's byte check failed and the pickup -> third person switch (and now PickupHeadFollow) never ran. fpq_install now chains in front
of c47turn's jmp (re-points it, ends with a jmp to c47turn's stub). If c47menu installs first, c47turn's own check (garrote NoActionBreak) fails
instead: it has no chaining - not seen in tests (c47turn is first), noted for whoever touches c47turn's GP_SITE.

## 7. Owner's playtest list: camera / first person (what to switch, what to look at)

Keys (Options > Mouse & Keyboard rebinds them): F1 first person, F2 camera mode (over the shoulder -> classic -> cinematic), V distance
(close / medium / far), H other shoulder. All switches below are in Options > Mouse & Keyboard > More settings unless noted; "(next start)" = L_START.
Shipped defaults are in the ini template (tools/build_mod.py).

| # | feature / switch | how to test | look at |
|---|---|---|---|
| 1 | First person (F1) + FirstPersonSmooth=1 (c47menu.ini, no row) | F1, walk, run (Shift), strafe, back up, in a corridor and outside | the picture stays smooth walking and running (no stutter every few frames). Eye is just ahead of 47; no face clipping while sprinting and shooting. Compare FirstPersonSmooth=0: stutter should return (only if you need to compare) |
| 2 | F12 look snapshot (debug mode on) | F1, turn on the spot, then F12; later also walk and F12 | in the snapshot JSON `look_last_2s`: even dt_ms with an uneven dyaw_cdeg / eye step = view jitter; uneven dt_ms = the game's frame pacing. Send the playtest folder |
| 3 | FirstPersonBack / FirstPersonFov rows (next start) | F1, draw a gun, reload; also weapon at rest, crouch, look down | the reload animation visible up close; Stock = old eye; 5 cm back + Wide is the shipped preset. Nothing clipping the lens; weapon not too far to the side on Wider (120) |
| 4 | Looking down (FirstPersonDownForward) | F1, mouse down to the limit | 47's body / arms show; eye slides back smoothly |
| 5 | Pitch (FirstPersonPitch, PitchMax 75) | F1, look up / down hard, shoot | shots follow the crosshair; limit at 75 degrees; no flip |
| 6 | Lean (Lean=1) | F1, lean left / right at a wall and in the open | eye moves aside and rolls; never into a wall |
| 7 | Pickup / ladder third person (FirstPersonThirdPerson) | F1, walk to an item, pick it up; use a ladder if there is one | camera goes third person for the animation, back to first person after ~2 s (ThirdPersonPickupMs); F2 / V / H settings unchanged afterwards. Works together with the turning plugin (fixed this session, section 6) |
| 8 | PickupHeadFollow (row "Head follows camera (pickup)", next start) | third person, start a pickup, move the mouse during it | his head keeps looking where the camera looks while he reaches down, then returns |
| 9 | Steady turn: HeadFollow (row "Steady turn (body holds)", next start) | classic view, unarmed, stand still, turn the mouse ~30 deg then past ~50 deg; then walk; then draw a gun and turn | body stays put under ~50 deg while his head turns to the camera; past 50 he turns after it smoothly; moving or with a gun in hand he follows the camera at once (shots must still go where the camera points). Compare with the row off |
| 10 | Cinematic cursor aim (row "Cinematic cursor aim", next start) | F2 until cinematic, draw a gun, move the mouse, click | an arrow cursor shows and moves (NOT verified in the real game); 47 keeps facing; each shot goes to the point under the cursor; no cursor in menus / on the laptop. If the cursor stays centred or the mouse still turns 47, tell me |
| 11 | Free look (c47turn.ini [Camera] FreeLook=1) | classic view, turn the mouse during actions / falls / bullet time | the camera always follows the mouse; 47 turns to it when he can |
| 12 | Camera distances / shoulder (V / H, CameraDistances) | V through close / medium / far, H swaps shoulder, walk into walls | no clipping through walls; shoulder swap smooth |
| 13 | Unlocked camera (CameraMode=1, c47turn Unlocked=1; ini only) | classic view, mouse orbits round 47 | W walks into the screen; leaving the mode eases the camera behind him |
| 14 | Scope (ScopeWheel, ScopeMove) | binoculars / sniper rifle: wheel up / down, WASD | wheel zooms; 47 can still walk while looking through (ScopeMove) |
| 15 | DrawDistance=150 | look down a long street | far buildings visible; no stutter |
| 16 | Camera sway (Options > Graphics) | walk / stand | the handheld sway is smooth at any frame rate |

Report per row: works / looks wrong / not reachable, plus the playtest folder if anything feels off. Rows 8, 9, 10 are new this session and default off.

## 8. Plugin patch-address collisions (2026-12-03)

Scan (every `0x0f..` address that appears outside comments in more than one of plugins/*/src, plus patch sites within 12 bytes of each other;
script idea below): real collisions of CODE patches between c47menu and c47turn:
1. 0xfd9b030 (pickup queue entry, 7 bytes): c47turn NoActionBreak (GP_SITE) and c47menu pickup hook (fpq_install). Now BOTH chain: the
   plugin that installs second finds `e9 rel32 90 90`, puts its stub in front and ends it with a jmp to the first plugin's stub. Test:
   tools/tests/test_plugin_patch_order.py (forces both orders with ini InstallDelayMs: c47turn.ini [Turn] / c47menu.ini [Menu], tests only; PASS).
2. 0xfde817b / 0xfde8198 (the `push imm` of the strangle end frames): c47turn PlayThrough replaces them with `jmp stub` (stub: push dword
   [c47turn_ge_end + 4 k] ; jmp next; k 0 Carrot / wire at 0xfde8198, 1 Carrot_Dummy at 0xfde7d33, 2 Poison / syringe at 0xfde817b), c47menu
   takedown.rs (Takedowns Enabled=1, default OFF) used to rewrite the immediate around each strike. Now they cooperate (done 2026-12-03):
   c47turn exports the end-frame array `c47turn_ge_end`; takedown.rs accepts either site form at start (td_init: `push imm` with the original
   value, or a jmp whose stub starts `push dword [mem]`), and in with_takedown, when the site is a jump, writes the strike's unlock frames into
   that exported float and puts the old value back afterwards (immediate sites as before). Either install order. The knife site (0xfde88a9) is
   not touched by c47turn. Test: tools/tests/test_takedown_garrote_coop.py (both features on, both orders: takedown installed, c47turn hooks in,
   c47menu_td_unlock writes land in c47turn_ge_end); the real strike swap needs the Contracts clips and was not run.
Everything else shared is data: HitmanDlc base 0xfcc0000, import slot 0xfeb000c, vtables 0xfec9eb4 / 0xfeca998, function addresses in comments.
c47gfx and c47menu both hook RenderOpenGL IAT slots (glFrustum, SwapBuffers): those chain by reading the slot's current value.
Load order: c47load loads `*.asi` in FindFirstFile order (NTFS: alphabetical: c47gfx, c47hud, c47menu, c47turn) but every plugin then waits for
HitmanDlc in its own thread, so the install order is a race (c47turn usually first). Nothing may depend on it; the chain code above makes both work.
Lint idea for tools/lint_plugins.py (A2's file; not sent): parse each plugin's `const X: usize = 0x0f...` site tables and `rb(0x0f..., PREF_BASE, ...)`
calls that are followed by `write` / `put_jmp` / a stub installer, list addresses (and ranges +-8 bytes) patched by more than one plugin, and fail on
any that is not on an allow-list of chained sites (now: 0xfd9b030 chained; 0xfde817b / 0xfde8198 cooperating through c47turn_ge_end).
