"""Build the "Remastered and Restored" mod from FRESH game files, reproducibly, with feature switches.

python build_mod.py                         # build with ../mod/features.ini
python build_mod.py --features my.ini       # build with another feature set
python build_mod.py --no-test-install       # only the release folder

Layers (later wins):
  1. Hitman Codename 47 GOG FRESH        untouched GOG install (never modified)
  2. C47/mod/handmade/                   your hand-made files (c47edit work), if [base] handmade_levels = yes
  3. scripted features below             each one switched by mod/features.ini
Outputs:
  C47/build/release/                     only the mod's files
  C47/build/Hitman Codename 47 TEST/     fresh copy + release + mod/setup + mod/test-setup, for testing
"""
import argparse, configparser, glob, re, copy, hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S
import c47_fence
from c47_icon_patch import encode_like
from c47_transplant import transplant
from rr_laptop_hires import add_hires
from PIL import Image

C47 = os.path.normpath(os.path.join(HERE, ".."))
# Work files go on this checkout's own build\tmp (J:), never the system temp on C:, and parallel
# builds in other worktrees can't clash over the same c47_*.zip names (2026-12-17).
tempfile.tempdir = os.path.join(C47, "build", "tmp")
os.makedirs(tempfile.tempdir, exist_ok=True)
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
HANDMADE = os.path.join(C47, "mod", "handmade")
SETUP = os.path.join(C47, "mod", "setup")             # your preferred setup ("c47 best set up": widescreen fix etc.)
TEST_SETUP = os.path.join(C47, "mod", "test-setup")   # test install only: windowed Hitman.ini + your save
ASSETS = os.path.join(C47, "mod", "assets")
FEATURES = os.path.join(C47, "mod", "features.ini")
VERSION_FILE = os.path.join(C47, "mod", "VERSION")   # the main menu version text (installer: its data\VERSION)
OUT = os.path.join(C47, "build")
RELEASE = os.path.join(OUT, "release")
TEST = os.path.join(OUT, "Hitman Codename 47 TEST")

LOUD_ICON = os.path.join(ASSETS, "icons", "Weapons_Monitor_Silverballer.png")
SD_ICON = os.path.join(ASSETS, "icons", "Weapons_Monitor_SilverballerSilenced.png")
FENCE_MOD = os.path.join(ASSETS, "fence", "C4_3.zip")      # source of the broken-fence mesh
SILVERBALLER_DONOR = os.path.join(HANDMADE, "C1_HongKong", "C1_3.zip")   # your c47edit Silverballer import
# gun choice "original" (switch silverballer = no, the default): your hi-res Hardballer + Beretta 92SD (the hand-made
# C1_4's item meshes - hires_weapons leaves these parts out, the build puts one pistol set into every level)
HARDBALLER_DONOR = os.path.join(HANDMADE, "C1_HongKong", "C1_4.zip")
def silverballer(): return F.get("silverballer", False) is True     # missing switch = the original Hardballer
_PREVIEW = []
def preview_donor():
    """The level the shop's Silverballer preview copies its meshes from: C1_3 with the final model (final_model)."""
    if not on("final_model"): return SILVERBALLER_DONOR
    if not _PREVIEW:
        import c47_glb
        out = os.path.join(tempfile.gettempdir(), "c47_sb_preview_donor.zip")
        c47_glb.apply(SILVERBALLER_DONOR, out, SILVERBALLER_GLB, log=lambda m: None); _PREVIEW.append(out)
    return _PREVIEW[0]
_SD_PREVIEW = []
def sd_preview_donor():
    """The same with the Silverballer's silencer kept (new_silverballers: the shop's Silverballer SD preview takes its
    Hardballer parts - C1_3's own GunBeretta92_Silenced is the Beretta 92SD, playtest 030)."""
    if not _SD_PREVIEW:
        import c47_glb
        out = os.path.join(tempfile.gettempdir(), "c47_sbsd_preview_donor.zip")
        c47_glb.apply(SILVERBALLER_DONOR, out, [(n, g, None) for n, g, x in SILVERBALLER_GLB], log=lambda m: None)
        _SD_PREVIEW.append(out)
    return _SD_PREVIEW[0]
SILVERBALLER_PARTS = ["Items/GunHardBaller/Hardballer", "Items/GunHardBaller/Hardballer_Slide",
                      "Items/GunHardBaller/Hardballer_Slide_MatPos_Activate",
                      "Items/GunBeretta92_Silenced/Beretta92Silenced", "Items/GunBeretta92_Silenced/Beretta92Silenced_Slide",
                      "Items/GunBeretta92_Silenced/Beretta92Silenced_SlideMatPos_Activate"]
# the hi-res Desert Eagle (the donor's: C1_4's frame is triangle-only, its slide a separate object). The armory brings
# the clean install's low-res Deagle into C1_1 / C2_1 / C2_2 (own slide modelled into the frame: two slides on a shot,
# playtest 035); armory_pistol_models gives it these parts when armory_hires_deagle = yes
DEAGLE_PARTS = ["Items/GunDeserteagle/DesertEagle", "Items/GunDeserteagle/DesertEagle_Slide",
                "Items/GunDeserteagle/DesertEagle_SlideMatPos"]
HANDMADE_SILVERBALLER = {"C0_1", "C1_1", "C1_2", "C1_3"}   # have it from c47edit; others get it transplanted
MODELS = os.path.join(ASSETS, "models")
SILVERBALLER_GLB = [("Items/GunHardBaller/Hardballer", os.path.join(MODELS, "Silverballer.glb"), "Silencer"),
                    ("Items/GunHardBaller/Hardballer_Slide", os.path.join(MODELS, "Silverballer Slide.glb"), None),
                    ("Items/GunHardBaller/Hardballer_Slide_MatPos_Activate", os.path.join(MODELS, "Silverballer Slide.glb"), None)]
# tzun_golden_deagle: the owner's golden Desert Eagle (source-art HiRes/Desert Eagle, modelled in the stock Deagle's
# frame) on C1_4's Deagle item (Tzun's gun with tzun_deagle, also what 47 picks up from him) and on the poison cut
# sequence's own copy (the gun Tzun draws on 47 there). Base model + slide as the moving part, like the Silverballer.
GOLDEN_DEAGLE = os.path.join(MODELS, "Golden Deagle.glb"); GOLDEN_SLIDE = os.path.join(MODELS, "Golden Deagle Slide.glb")
TZUN_GOLDEN_GLB = [("Items/GunDeserteagle/DesertEagle", GOLDEN_DEAGLE, None),
                   ("Items/GunDeserteagle/DesertEagle_Slide", GOLDEN_SLIDE, None),
                   ("Items/GunDeserteagle/DesertEagle_SlideMatPos", GOLDEN_SLIDE, None),
                   ("C1_4_Poison_Zun/MatPos_DesertEagle", GOLDEN_DEAGLE, None),
                   ("C1_4_Poison_Zun/MatPos_DesertEagle_Slide", GOLDEN_SLIDE, None)]
def rebase_models():
    """The installer moves ASSETS (its data/assets copy): the model paths above follow it (lists changed in place)."""
    global MODELS, GOLDEN_DEAGLE, GOLDEN_SLIDE
    MODELS = os.path.join(ASSETS, "models")
    for lst in (SILVERBALLER_GLB, TZUN_GOLDEN_GLB):
        lst[:] = [(n, os.path.join(MODELS, os.path.basename(p)), x) for n, p, x in lst]
    GOLDEN_DEAGLE = os.path.join(MODELS, "Golden Deagle.glb"); GOLDEN_SLIDE = os.path.join(MODELS, "Golden Deagle Slide.glb")

KNIVES = ("CloseCombatKnifeKitchen", "CloseCombatKnifeMeatCleaver", "CloseCombatKnifeOyabun", "CloseCombatKnifePentagon")

F = {}
def on(key): return F.get(key, True) is True

def music_preview(*parts):
    """A file in music-preview/ (git-ignored renders; only the main checkout has the folder): this checkout's, else the
    main checkout's (git common dir - any worktree location, e.g. .claude/worktrees/x, not only ..\\C47-wt\\x)."""
    src = os.path.join(C47, "music-preview", *parts)
    if os.path.exists(src): return src
    try:
        common = subprocess.run(["git", "-C", C47, "rev-parse", "--path-format=absolute", "--git-common-dir"],
                                capture_output=True, text=True, check=True).stdout.strip()
        return os.path.join(os.path.dirname(os.path.normpath(common)), "music-preview", *parts)
    except Exception:                                  # no git (the player's installer): not there
        return src

def load_features(path):
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(path)
    out = {}
    for sec in cp.sections():
        for k, v in cp.items(sec):
            out[k] = v.strip() if k in ("skip_levels", "jungle_suit_range", "jungle_radio_range") else v.strip().lower() in ("yes", "true", "1", "on")
    import c47_transplant                               # off: transplant(bake_slide=...) bakes no slide into the frames
    c47_transplant.BAKE = out.get("bake_pistol_slides", True) is True      # (pistol_slide_at_rest; playtest 035)
    return out

LOG = []
def log(msg): LOG.append(msg); print(msg)

# ------------------------------------------------------------------ graphics
# Labels for scripts\c47gfx.asi's Options > Graphics screen: new keys in the locale's Laptop/Options/Display folder
# (the plugin points the screen at them), so without the plugin the original labels and meanings stay.
GFX_LOCALE = [("RRScreen", "Screen"), ("RRTexturesFull", "Uncompressed textures"),
              ("RRPaletteFull", "Full-colour textures"), ("RRLightMaps", "Detailed light maps"),
              ("RRTrilinear", "Trilinear filtering")]
# Labels for the mod's keys as rows of Options > Mouse & Keyboard (c47menu native_keys.rs: actions "RR..." added to the
# game's key list; the page reads the label from Laptop/Options/ActionNames/<action>). Unused without the plugin.
NK_LOCALE = [("RRFirstPerson", "First person"), ("RRCameraMode", "Camera mode"), ("RRCameraUnlock", "Camera unlock"),
             ("RRCameraDistance", "Camera distance"), ("RRSwitchShoulder", "Switch shoulder"),
             ("RRHideHUD", "Show / hide HUD"), ("RRLaptopInventory", "Laptop inventory"), ("RRQuicksave", "Quicksave"),
             ("RRQuickload", "Quickload"), ("RRSaveScreen", "Save / load screen"), ("RRRestart", "Restart (press twice)"),
             ("RRCrouch", "Crouch"), ("RRCrouchMode", "Crouch key"), ("RRDragBody", "Drag body"),
             ("RRTakeClothes", "Take clothes"), ("RRBulletTime", "Focus (slow-mo)"), ("RRFastForward", "Fast forward (hold)"),
             ("RRCoin", "Throw a coin"), ("RRDualWield", "Dual weapons (with a slot)"),
             ("RRSlot1", "Slot 1: melee"), ("RRSlot2", "Slot 2: pistols"), ("RRSlot3", "Slot 3: SMGs"),
             ("RRSlot4", "Slot 4: shotguns"), ("RRSlot5", "Slot 5: rifles"), ("RRSlot6", "Slot 6: sniper rifles"),
             ("RRSlot7", "Slot 7: other items"), ("RRBinoculars", "Binoculars (quick key)"),
             ("RRGradeToggle", "Colour grade on / off"), ("RRGradeStrength", "Grade strength / CRT"),
             ("RRSnapshot", "Playtest snapshot"), ("RRDebugOverlay", "Debug overlay (Ctrl+Shift)"),
             ("RRJump", "Jump"), ("RRDrawLess", "Draw distance: less"), ("RRDrawMore", "Draw distance: more")]
# How far 47 sees at the start, per level, in percent of the level's own range (c47menu draw_dist.rs; written to c47menu.ini
# [DrawDistance]; 50 to 400). DRAW_DEFAULT counts for every level not named in DRAW_LEVELS. THE one place for these numbers.
# Measured 12-25 (quiet PC, average fps at 100 / 150 / 200 / 250 %; the owner's cap is 165): C2_1 283 / 190 / 133 / 96,
# C4_1 jungle 242 / 166 / 110 / 82, its camp 257 / 165 / 110 / 85, C1_4 street 269 / - / - / 184. The other levels were measured 12-26: C2_2, C4_2 and C4_3 to 150 too, the rest keep 250.
DRAW_DEFAULT = 250
DRAW_LEVELS = {"C2_1": 150,
               "C2_2": 150,
               "C4_1": 150,
               "C4_2": 150,
               "C4_3": 150}
def draw_distance_ini():
    return ("[DrawDistance]\n; the levels' defaults in percent of their own range, 50 to 400; a level without a line takes [Menu]\n"
            "; DrawDistance. What [ and ] choose in the game is kept under [DrawDistanceMine] and wins; back at the default the\n"
            "; line there goes away\n" + "".join("%s=%d\n" % (k, v) for k, v in sorted(DRAW_LEVELS.items())))
# The page's two Load default buttons (locale LoadDefault1 / 2) = native_keys.rs' presets (Q54, owner 2026-12-22)
NK_PRESET_LABELS = [(b'<string>Load default "numpad"</string>', b'<string>WASD (recommended)</string>'),
                    (b'<string>Load default "WSAD"</string>', b'<string>IOI original</string>')]
# Maximum quality in Hitman.ini (system.dll keys; checked in tools/tests/test_graphics_menu.py): OpenGL (the mod's
# 16x anisotropy, trilinear filtering and on-screen messages are OpenGL features), 32-bit colour, full texture
# resolution (TextureResolution 0 = no mip levels dropped), shadows for every character (ShadowDetail 2), anisotropic
# (Anisotropy 2 = the menu's "on"), trilinear mipmaps, no DXT / 256-colour palette compression, light maps (no
# DisableLight line = no vertex lighting).
MAX_GRAPHICS = ["DrawDll RenderOpenGL.dll", "ColorDepth 32", "TextureResolution 0", "ShadowDetail 2", "Anisotropy 2",
                "TrilinearFiltering", "DisableDXT", "DisablePAL"]
_GFX_KEYS = ("drawdll", "colordepth", "textureresolution", "shadowdetail", "anisotropy", "trilinearfiltering",
             "disabledxt", "disablepal", "disablelight", "antialias")

def max_graphics_ini(text):
    """Hitman.ini text with the graphics keys set to MAX_GRAPHICS (other lines kept; other renderers stay as
    commented-out DrawDll lines)."""
    out, renderers = [], set()
    for line in text.splitlines():
        key = line.strip().split(None, 1)[0].lower() if line.strip() else ""
        bare = key[2:] if key.startswith("//") else key
        if bare == "drawdll":
            dll = line.strip().split(None, 1)[1].strip() if len(line.strip().split(None, 1)) > 1 else ""
            if dll and dll.lower() != "renderopengl.dll" and dll.lower() not in renderers:
                renderers.add(dll.lower()); out.append("//DrawDll " + dll)
            continue
        if key in _GFX_KEYS: continue
        out.append(line)
    while out and not out[-1].strip(): out.pop()
    return "\r\n".join(out + MAX_GRAPHICS) + "\r\n"

# Sound channels (playtest 004: "audio cut out when the VIP room by the fountain got busy"): Hitman.cfg
# <Sound ... NumBuffers="8"/> is how many sounds play at once (GOG default 8). EngineData's config reader clamps it to
# 3..16 (0xff61f30: < 3 -> 3, > 16 -> 16) and hands it to the sound system ([sysi+0x38f5] vfunc 0x3c(UseHW,
# UseStreaming, NumBuffers)); the Options > Sound slider (SliderNrBuffers) offers 3..min(16, the driver's count).
# Switch sound_channels: the installer sets 16, the engine's maximum (tests/test_sound_channels.py).
SOUND_CHANNELS = 16
import re as _re
def numbuffers(text):
    m = _re.search(r'NumBuffers="(\d+)"', text); return int(m.group(1)) if m else None
def sound_channels_cfg(text, n=SOUND_CHANNELS):
    """Hitman.cfg text with <Sound NumBuffers> raised to n (left alone when already >= n or missing)."""
    cur = numbuffers(text)
    if cur is None or cur >= n: return text
    return _re.sub(r'NumBuffers="\d+"', 'NumBuffers="%d"' % n, text, count=1)

# ------------------------------------------------------------------ helpers
def replace_picture(lv, name, png):
    objs = [o for o in lv.objects if o.classname in ("ZPICOBJ", "ZWINOBJ") and o.name == name]
    if len(objs) != 1: return False
    o = objs[0]
    img = Image.open(png).convert("RGBA")
    if img.size != (o.get("PicSize[0]"), o.get("PicSize[1]")) or o.get("PictureFormat") != 2: return False
    o.set("Squares", encode_like(o.get("Squares"), img, o.get("Opacity")))
    return True

_donor = None
def small_crosshair_donor():
    """Your small HUD crosshair pictures, taken from a hand-made level that has them (C4_2)."""
    global _donor
    if _donor is None:
        lv = S.Level(os.path.join(HANDMADE, "C4_ColombianRainForest", "C4_2.zip")); _donor = {}
        for o in lv.objects:
            if o.classname == "ZPICOBJ" and o.path[-1:] == ["CrossHair"] and o.get("PictureFormat") == 0:
                _donor[o.name] = o.dbl.entries
        assert set(_donor) == {"CrossHair_02-Normal", "CrossHair_02-Normal+Context"}, _donor.keys()
    return _donor

def weapons(lv, name):
    return [o for o in lv.objects if o.classname == "ZITEMGROUPWEAPON" and o.name == name]

# ------------------------------------------------------------------ level features
HANDMADE_GROUPS = ("hires_weapons", "hires_suit", "restored_crosswalks", "no_invisible_walls", "level_edits")
REPEAT_DIR = None        # folder with the global Repeat.PAL/.DXT (default FRESH; the installer sets the game folder)

def split_base(rel, src, skip):
    """Mission levels start from FRESH: the hand-made change groups that are switched on are grafted in, and the
    level's texture index is expanded into full Pack.PAL/.DXT (needed by the mesh transplants)."""
    import c47_handmade_split as H
    H.FRESH, H.HANDMADE = FRESH, HANDMADE
    H.REPEAT_DIR = REPEAT_DIR or FRESH
    enabled = [g for g in HANDMADE_GROUPS if on(g)] if os.path.exists(os.path.join(HANDMADE, rel)) and os.path.basename(rel)[:4] not in skip else []
    tmp = os.path.join(tempfile.gettempdir(), "c47_split_%s" % os.path.basename(rel))
    return tmp, H.apply(rel, enabled, src, tmp, log=lambda m: None)

_ARMORY = {}
def armory_zip(dst, only=None):
    """Armory stages 1 + 4 (rr_armory_groups.py) on a built level zip, in place. Donors: the clean install's missions.
    only: just these weapon groups (the syringe without the armory: {"PoisonInjection"})."""
    import rr_armory_groups as RA
    if not _ARMORY:
        _ARMORY["d"] = RA.donor_map(FRESH); _ARMORY["b"] = RA.button_donors(_ARMORY["d"])
    src = dst[:-4] + "_armorysrc.zip"                      # c47lvl.save refuses to write the zip it read: read a copy (next to dst, not %TEMP% on C:)
    shutil.copy2(dst, src)
    try:
        # repeat_dir: a PackRepeat level (C1_3's laptop) maps imported textures through the global Repeat packs, which
        # are not in the build folder (the syringe alone, armory = no, imports there without new_silverballers' own packs)
        add = RA.apply_zip(src, dst, _ARMORY["d"], only=only, log=lambda m: None, buttons=_ARMORY["b"],
                           repeat_dir=REPEAT_DIR or FRESH)
    finally:
        try: os.remove(src)
        except OSError: pass                                # (still open after a failed import: the error above is the one to see)
    g = [a for a in add if a[0].isupper()]; b = [a for a in add if a.startswith("+button")]
    return ("%s: %d weapon groups, %d buttons" % ("armory" if only is None else "+".join(sorted(only)), len(g), len(b))) if add else ""

def armory_previews(dst):
    """Armory stage 4 (rr_armory_previews.py): the laptop (i) previews for the Derringer, the kitchen knife and the
    Chinese sword, in place. The preview groups are made in a copy of the clean C1_3 laptop next to dst."""
    import rr_armory_previews as RP
    donor = dst[:-4] + "_armorypv.zip"; src = dst[:-4] + "_armorysrc.zip"
    try:
        RP.build_donor(FRESH, donor)
        shutil.copy2(dst, src)
        add = RP.apply_zip(src, dst, donor)
    finally:
        for f in (donor, src):
            if os.path.exists(f): os.remove(f)
    return ("armory previews: " + ", ".join(add)) if add else ""

def armory_pistol_models(dst, tag):
    """model_all_levels after the armory (in place): a pistol group the armory imported from the clean install (C1_1,
    C4_1, C4_2, C5_1, C5_2, C0_1 had no Beretta 92SD: playtest 030 found the stock 41-vertex one there) gets the
    hi-res parts the other levels got at the start (HARDBALLER_DONOR, as patch_level's first step). Parts that
    already have the donor's vertex count are left alone."""
    from c47_transplant import transplant, find_by_suffix
    import c47mesh
    D, T = S.Level(HARDBALLER_DONOR), S.Level(dst)
    def nv(lv, suf):
        try: o = find_by_suffix(lv, suf)
        except SystemExit: return None
        return lv.header(o.hoff)[10] if c47mesh.has_mesh(lv, o) else None
    frames = {}                                          # item group -> its parts, if its frame is not the donor's
    for suf in SILVERBALLER_PARTS + (DEAGLE_PARTS if on("armory_hires_deagle") else []):
        frames.setdefault(suf.split("/")[1], []).append(suf)
    parts = []
    for grp, sufs in frames.items():
        t = nv(T, sufs[0])
        if t is not None and t != nv(D, sufs[0]) + (nv(D, sufs[1]) or 0) and t != nv(D, sufs[0]): parts += sufs
    if not parts: return ""
    tmp = os.path.join(tempfile.gettempdir(), "c47_armorypistol_%s.zip" % tag); quiet = []
    if transplant(HARDBALLER_DONOR, dst, tmp, parts, log=quiet.append, skip_missing=True, bake_slide=True) is None: return ""
    shutil.move(tmp, dst)
    return "hi-res model on the armory's %s" % "+".join(sorted({p.split("/")[1] for p in parts}))

# Level-script patchers (patch_level's got() keys) -> {level: the script files, lower case, each must change there}. A
# patcher called on one of these levels that leaves one of them as it was (None, {}, the same text: an anchor not found
# once) gets a NOT APPLIED note + a build log line. Measured on the clean levels with every script feature on
# (tests/test_patch_anchors.py --table prints it; the test fails when a patch changes a file not listed here).
# Not listed: rr_enforcers (owned elsewhere 12-24), rr_talk_anims (no anchors: it rewrites the lines the others added).
SCRIPT_LEVELS = ("C0_1", "C1_1", "C1_2", "C1_3", "C1_4", "C2_1", "C2_2", "C3_1", "C4_1", "C4_2", "C4_3", "C5_1", "C5_2")
_EVERY = lambda *files: dict.fromkeys(SCRIPT_LEVELS, files)
_GUARD_TALK = {"C1_1": ("c1_1_bluelotuspatrolguard.sdl", "guard.sdl"), "C1_2": ("guard.sdl", "patrolguard.sdl"),
               "C1_3": ("c1_3_asianbartender.sdl", "guard.sdl", "patrolguard.sdl"), "C1_4": ("c1_4_restaurantguard.sdl", "guard.sdl"),
               "C2_1": ("guard.sdl", "patrolguard.sdl"), "C2_2": ("guard.sdl",), "C3_1": ("guard.sdl", "patrolguard.sdl"),
               "C4_1": ("guard.sdl",), "C4_2": ("guard.sdl", "patrolguard.sdl"), "C4_3": ("guard.sdl", "patrolguard.sdl"),
               "C5_1": ("guard.sdl", "sp_guard.sdl"), "C5_2": ("guard.sdl",)}      # rr_small_talk's guard scripts (no C0 voice)
SCRIPT_PATCHES = {
    "rr_trespass": {"C1_4": ("c1_4_alarmguard.sdl", "c1_4_patrolbodyguard.sdl", "c1_4_patrolreddragon.sdl", "c1_4_reddragonguard.sdl",
                             "c1_4_restaurantguard.sdl")},
    "rr_dinner_paths": {"C1_4": ("c1_4_zun.sdl",)},
    "rr_mansion_patrols": {"C1_4": ("c1_4_triadleaderguard.sdl", "c1_4_leehong.sdl")},
    "rr_house_open": {"C1_4": ("c1_4_patrolguardleader.sdl", "c1_4_alarmguard.sdl")},
    "rr_own_car": {"C1_4": ("c1_4_hitman.sdl",)},
    "rr_poison_cut": {"C1_4": ("c1_4_zun.sdl",)},
    "rr_voice": {"C1_4": ("c1_4_leehong.sdl",)},
    "rr_waiter_chat": {"C1_4": ("c1_4_waiter.sdl",)},
    "rr_kitchen_doors": {"C1_4": ("c1_4_lei.sdl",)},
    "rr_lei_gate": {"C1_4": ("c1_4_lei.sdl", "c1_4_reddragonmemberroof.sdl")},
    "rr_smith_escape": {"C1_4": ("c1_4_ciaagent.sdl",)},
    "rr_basement_shift": {"C1_4": ("c1_4_doorguardcia.sdl", "c1_4_patrolreddragon.sdl", "c1_4_ciaagent.sdl")},
    "rr_basement_shift.patch_way": {"C1_4": ("c1_4_reddragonguard.sdl", "c1_4_doorguard.sdl")},
    "rr_basement_shift.patch_door_attack": {"C1_4": ("c1_4_alarmguard.sdl",)},
    "rr_skip_cutscene.patch_lei": {"C1_4": ("c1_4_lei.sdl",)},
    "rr_door_guard": {"C1_4": ("c1_4_doorguard.sdl",)},
    "rr_portier_line": {"C5_1": ("sp_portier.sdl",)},
    "rr_swat": {"C5_1": ("swatbase.sdl", "swatmember.sdl", "teamctrl.sdl")},
    "rr_swat_ids": {"C5_1": ("swatbase.sdl", "swatmember.sdl", "teamctrl.sdl")},
    "rr_cut_chats.patch_swat": {"C5_1": ("swatactivate.sdl",)},
    "rr_gate_lines": {"C2_2": ("enemy.sdl",)},
    "rr_patdown": {"C1_4": ("c1_4_pimp.sdl",)},
    # what patch_level wants of rr_free_speech is its TARGETS (got(want=...)); this is the all-on result, for the test
    "rr_free_speech": {"C1_1": ("c1_1_bluelotusmembergate.sdl", "c1_1_bluelotusmemberpark.sdl", "c1_1_bluelotusmemberstairs.sdl"),
                       "C1_2": ("c1_2_bluelotusmember.sdl", "c1_2_reddragonmember.sdl"),
                       "C1_4": ("c1_4_doorguard.sdl", "c1_4_doorguardcia.sdl", "c1_4_restaurantguard.sdl", "c1_4_safeguard.sdl", "c1_4_zun.sdl"),
                       "C2_1": ("dutchgangmemberguard01.sdl",), "C2_2": ("enemy.sdl",), "C3_1": ("terroristguard01.sdl",),
                       "C4_1": ("c4_1_indianpairedguard.sdl",), "C4_3": ("mansionguard.sdl", "towerguard.sdl")},
    "rr_free_speech.druglord": {"C4_3": ("druglord.sdl",)},
    "rr_small_talk": _GUARD_TALK, "rr_enforcers_all": _GUARD_TALK, "rr_alert_levels": _GUARD_TALK,
    "rr_lure": _EVERY("guard.sdl"), "rr_coin": _EVERY("guard.sdl"), "rr_hear_bark": _EVERY("guard.sdl"),
    "rr_secure": _EVERY("guard.sdl"),
    "rr_witness_report": dict.fromkeys(("C1_1", "C1_2", "C1_3", "C1_4", "C2_1", "C3_1", "C5_1"), ("neutral.sdl",)),   # the levels with a Neutral.sdl
    "rr_recognize": _EVERY("guard.sdl"),
    "rr_jungle_hostile": {"C4_1": ("c4_1_columbianguard.sdl",)},
    "rr_hunt_ai": dict(_EVERY("guard.sdl"), C4_1=("c4_1_columbianguard.sdl", "c4_1_columbianpairedguard.sdl", "c4_1_columbianpatrolofficer.sdl",
                                                  "c4_1_columbianpatrolsoldier.sdl", "guard.sdl")),
    "rr_close_hunt": {"C4_1": ("guard.sdl",)},
    "rr_jungle_radio": dict.fromkeys(("C4_1", "C4_2", "C4_3"), ("guard.sdl",)),
    "rr_pair_death": {"C4_1": ("c4_1_columbianpairedguard.sdl", "c4_1_indianpairedguard.sdl")},
    "rr_dodge": {"C4_1": ("guard.sdl",)},
    "rr_body_blame": _EVERY("guard.sdl"),
    "rr_stats": _EVERY("being.sdl", "guard.sdl"),
    "rr_sleep": _EVERY("being.sdl"),
    "rr_ivan": {"C2_1": ("ivan.sdl",)},
    "rr_dialog_variants": {"C3_1": ("fritzfuchs.sdl",), "C5_2": ("scientist.sdl",)},
    "rr_clone_orders": {"C5_2": ("scientist.sdl",)},
    "rr_load_wake": {"C3_1": ("hotelguest.sdl",), "C5_2": ("clone.sdl",)},
    "rr_guard_curses": dict.fromkeys(("C4_1", "C4_2", "C4_3"), ("guard.sdl",)),
    "rr_guard_chat": {"C4_1": ("guard.sdl",)},
    "rr_poison_cut.patch_guards": {"C1_4": ("c1_4_restaurantguard.sdl", "guard.sdl")},
    "rr_intro_lines": {"C1_1": ("pedestrian.sdl",)},
    "rr_small_lines": {"C1_4": ("c1_4_chef.sdl", "c1_4_leehong.sdl"), "C3_1": ("terroristguard01.sdl",), "C5_1": ("ciaagent.sdl",)},
    "rr_cut_chats": {"C3_1": ("bartender.sdl",)},
    "rr_dog_lines": {"C2_1": ("guarddog.sdl",), "C2_2": ("guarddog.sdl",)},
    "rr_training_tips": {"C0_1": ("dummy.sdl", "missioncontrol.sdl")},
    "rr_hitman_oneliners": _EVERY("guard.sdl"),
    # C5_2's personel01.sdl has no PullWeapon of its own (C0_1's has): nothing to gate there
    "rr_disarm": dict(_EVERY("armed.sdl", "being.sdl", "guard.sdl", "man.sdl"), C0_1=("armed.sdl", "being.sdl", "guard.sdl", "man.sdl", "personel01.sdl"),
                      C5_2=("armed.sdl", "being.sdl", "guard.sdl", "man.sdl", "scientist.sdl")),
}
SCRIPT_CHANGED = {}       # level -> script patch -> the script files it changed (the last patch_level; tests/test_patch_anchors.py)

def patch_level(src, dst, tag, from_handmade):
    notes = []
    sb = silverballer()
    has_sb = sb and from_handmade and tag in HANDMADE_SILVERBALLER
    if on("model_all_levels") and not has_sb:
        # one pistol set into every level: the Silverballer (+ SD), or the original hi-res Hardballer (+ Beretta 92SD)
        tmp = os.path.join(tempfile.gettempdir(), "c47_build_%s.zip" % tag); quiet = []
        if transplant(SILVERBALLER_DONOR if sb else HARDBALLER_DONOR, src, tmp, SILVERBALLER_PARTS, log=quiet.append,
                      skip_missing=True, bake_slide=not sb) is not None:
            src = tmp; has_sb = sb
            notes.append("%s model (%d parts)" % ("Silverballer" if sb else "hi-res Hardballer", sum(1 for q in quiet if "verts" in q)))
    if on("final_model") and has_sb:
        # the base without its slide + the slide as the moving part (the c47edit import's base kept a static slide)
        import c47_glb
        tmp = os.path.join(tempfile.gettempdir(), "c47_glb_%s.zip" % tag)
        c47_glb.apply(src, tmp, SILVERBALLER_GLB, log=lambda m: None)
        src = tmp; notes.append("final Silverballer model")
    if tag == "C1_4" and on("tzun_golden_deagle"):
        import c47_glb
        tmp = os.path.join(tempfile.gettempdir(), "c47_golden_%s.zip" % tag)
        c47_glb.apply(src, tmp, TZUN_GOLDEN_GLB, log=lambda m: None)
        src = tmp; notes.append("golden Deagle")
    lv = S.Level(src)
    if on("icons") and has_sb:
        if replace_picture(lv, "Weapons_Monitor_Hardballer", LOUD_ICON): notes.append("loud icon")
        if replace_picture(lv, "Weapons_Monitor_Beretta92Silenced", SD_ICON): notes.append("SD icon")
    if on("silenced_stats") and has_sb:
        for o in weapons(lv, "GunBeretta92_Silenced"):
            for k, v in (("ProjectilesPerMagazine", 7), ("DamageMul", 1.5), ("Precision(deg)", 0.6), ("NearRange(m)", 10.0)):
                o.set(k, v)
            notes.append("SD stats")
    if on("small_crosshair_all_levels"):
        donor = small_crosshair_donor()
        for o in lv.objects:
            if o.classname == "ZPICOBJ" and o.name in donor and o.path[-1:] == ["CrossHair"] and o.get("PictureFormat") == 2:
                o.dbl.entries = copy.deepcopy(donor[o.name]); lv.dirty.add(o); notes.append("small crosshair " + o.name[-7:])
    if on("items_use_small_crosshair"):
        moved = 0
        for pic, field in (("CrossHair_02-Normal", "rPointerPicture"), ("CrossHair_02-Normal+Context", "rPointerContextPicture")):
            objs = [o for o in lv.objects if o.classname == "ZPICOBJ" and o.name == pic]
            stock = [o for o in objs if o.get("PictureFormat") == 2]; small = [o for o in objs if o.get("PictureFormat") == 0]
            if len(stock) == 1 and len(small) == 1:
                for o in lv.objects:
                    if o.classname.startswith("ZITEMGROUP") and o.get(field) == stock[0].id:
                        o.set(field, small[0].id); moved += 1
        if moved: notes.append("item crosshair x%d" % moved)
    if on("one_hit_sniper"):
        # x3 (with c47menu's DamageMulAllRanges, which makes DamageMul count below NearRange): sniper ammo 12 x 3 = 36
        # x chest factor 0.6-1.2 >= 20 = every guard's MaxHitpoints -> one chest shot kills
        for r in ("RifleR93Tactical", "RifleWaltherWA2000"):
            for o in weapons(lv, r): o.set("DamageMul", 3.0); notes.append(r.replace("Rifle", "") + " x3")
    if on("one_hit_knives"):
        for k in KNIVES:
            # x3 = knife damage 9 x body-part factor vs 20 hitpoints. A stab only counts its knife's damage with
            # c47menu KnifeWeaponDamage=1 (damage.rs: the game gave knives the body-part factor alone, so x4 / x15 did
            # nothing - 6-7 stabs). Measured 2026-12-02 (test_knife_damage): x15 = 1 stab, x3 = 2 stabs (1 sometimes)
            for o in weapons(lv, k): o.set("DamageMul", 3.0); notes.append(k.replace("CloseCombat", "") + " x3")
    if tag == "C1_4" and on("tzun_deagle"):
        deagle = [o for o in lv.objects if o.classname == "ZITEMGROUPWEAPON" and o.name == "GunDeserteagle"]
        for o in lv.objects:
            if o.name == "Ground" and o.path[:1] == ["Characters"] and o.path[-1:] == ["ZunTheBodyguard"] and deagle:
                o.set("Weapon", deagle[0].id); notes.append("Tzun Deagle")
    if tag == "C1_2" and on("detonator_grip"):          # the car bomb detonator lies along 47's grip, not across his leg
        import rr_detonator_grip
        if rr_detonator_grip.apply(lv): notes.append("detonator grip")
    if tag == "C1_4" and on("wide_sea"):               # the sea's open edges go 400 m further out (draw distance 250)
        import rr_wide_sea
        if rr_wide_sea.apply(lv): notes.append("wide sea")
    if tag == "C1_4" and on("skip_smith_cutscene"):     # Esc skips the free-the-agent cut sequence (MustFinish 0)
        import rr_skip_cutscene
        if rr_skip_cutscene.apply(lv): notes.append("skippable agent cutscene")
    if tag == "C1_4" and on("skip_lei_cutscenes"):      # Esc skips Lei Ling's ladder + goodbye sequences
        import rr_skip_cutscene
        if rr_skip_cutscene.apply(lv, rr_skip_cutscene.LEI) + rr_skip_cutscene.add_lei_refs(lv): notes.append("skippable Lei cutscenes")
    if tag == "C1_4" and F.get("furniture_break", False) is True:   # stage 1: restaurant tables / chairs break into pieces when shot (default off; before furniture_physics)
        import c47_furniture_break
        fb = c47_furniture_break.apply(lv)
        if fb: lv.dirty.add(lv.objects[0]); notes.append("breakable furniture x%d" % len(fb))
    if tag == "C1_4" and on("furniture_physics"):       # prototype: the dining-room chairs are physics bodies (default off)
        import rr_furniture_break
        nf = rr_furniture_break.apply(lv)
        if nf: notes.append("rigid chairs x%d" % nf)
    if on("smooth_head"):                               # 47's bald head: edge-split + butterfly smoothing (default off; see c47_smooth_head.py)
        import c47_smooth_head
        sh = c47_smooth_head.apply(lv, levels=2 if F.get("smooth_head_2", False) is True else 1, limbs=F.get("smooth_limbs", False) is True)
        if sh: lv.dirty.add(lv.objects[0]); notes.append("smooth head x%d" % len(sh))
    if on("water_walls"):                               # invisible walls by water gone (47 drowns: c47menu Drown)
        import rr_water_walls
        nw = rr_water_walls.apply(lv, tag)
        if nw: notes.append("water walls x%d" % nw)
        if tag == "C1_4" and on("garden_route"):       # the jump route from the garden drain to Lee Hong's dock (needs water_walls)
            import rr_garden_route
            nr = rr_garden_route.apply(lv, tag)
            if nr: notes.append(nr)
    if F.get("eax_tuning", False) is True:             # EAX reverb numbers of every room: mod/eax_tuning.ini (default off; tools/c47_eax.py)
        import c47_eax
        ne = c47_eax.apply(lv, variant=os.environ.get("C47_EAX_VARIANT") or None)
        if ne: lv.dirty.add(lv.objects[0]); notes.append("EAX rooms tuned x%d" % ne)
    if tag == "C1_4" and on("lei_gate"):               # the way in through Lei Ling's gate: roadblock further back, gate, fire ladder
        import rr_lei_gate
        note = rr_lei_gate.apply(lv, tag)
        if note: notes.append(note)
    if tag == "C1_4" and on("roof_view"):              # the town and the painted city go on all round, seen from the roofs
        import rr_roof_view
        note = rr_roof_view.apply(lv, tag)
        if note: notes.append(note)
    if tag == "C2_2" and on("pier_ladder"):             # the pier's second ladder gets the climb guide the first one has (playtest 030 / 015)
        import rr_pier_ladder
        if rr_pier_ladder.apply(lv, tag): notes.append("pier ladder guide")
    if tag == "C2_2" and on("water_splash"):           # harbour water is no floor: 47 falls in and drowns, items and bodies sink (playtest 030 / 014)
        import rr_water_walls
        nf = rr_water_walls.open_floor(lv, tag)
        if nf: notes.append("harbour water sheets opened x%d" % nf)
    if on("water_splash"):                              # Q48: water surfaces of every water level stop holding guns (BlockSight 0)
        import rr_water_walls
        nc = rr_water_walls.clear_water(lv, tag)
        if nc: notes.append("water surfaces let items through x%d" % nc)
    if on("fog_colours"):                               # per-level distance fog colour: the ZDEF CameraBackColor (playtest 032:
        import rr_fog_colour                            # C2_1 black; the jungle green is c47gfx's, with the grade: 034)
        nf = rr_fog_colour.apply(lv, tag)
        if nf: notes.append(nf)
    if on("no_swat_radio"):                             # C1_2's gangs broadcast C5's SWAT radio in a fight (owner 041; rr_extra_sounds.py)
        import rr_extra_sounds
        nf = rr_extra_sounds.no_swat_radio(lv, tag)
        if nf: notes.append(nf)
    if on("step_even") or on("step_reach"):             # fair footsteps (owner 12-23, Q56; rr_steps.py): even step variants,
        import rr_steps                                 # guards' steps carry further (p2 near distance 1.7 -> 3.5 m)
        if on("step_even"):
            nf = rr_steps.even_steps(lv)
            if nf: notes.append(nf)
        if on("step_reach"):
            nf = rr_steps.step_reach(lv)
            if nf: notes.append(nf)
    if lv.dirty: lv.save(dst)
    else: shutil.copy2(src, dst)
    if tag == "C1_4" and on("brothel_patdown"):        # the pimp (Skeleton 03) gets the guards' Frisk_Search clips
        import rr_frisk_anim
        n = rr_frisk_anim.apply_zip(dst, REPEAT_DIR or FRESH)
        if n: notes.append(n)
    if tag == "C1_4" and on("street_civilians"):       # C1_1's brown-suit civilians walk C1_4's streets (level editor journal)
        import rr_street_civilians
        n = rr_street_civilians.apply_zip(dst, FRESH, REPEAT_DIR or FRESH)   # C1_1 from the clean install
        if n: notes.append(n)
    if tag == "C1_4" and on("own_car_exit"):           # 47's own car (from C1_2) beside his start, with an exit box round it
        import rr_own_car
        notes.append(rr_own_car.apply_zip(dst, FRESH, REPEAT_DIR or FRESH))
    # the owner's Silverballer sounds only with the Silverballer (playtest 021: "Beretta SD and the hardballer back
    # their original sound effects" - gun choice "original" keeps the game's own sounds)
    if on("sd_sounds") and sb:                          # the silenced pistol: the owner's shot / reload / empty sounds
        import rr_sd_sounds
        d = os.path.join(ASSETS, "sounds", "sd")        # the installer's data/assets copy first
        if d not in rr_sd_sounds.SRC_DIRS: rr_sd_sounds.SRC_DIRS.insert(0, d)
        n = rr_sd_sounds.apply_zip(dst, REPEAT_DIR or FRESH)
        if n: notes.append(n)
    if on("loud_shot_sound") and sb:                    # the loud Silverballer / Hardballer: the owner's unsilenced shot
        import rr_sd_sounds
        d = os.path.join(ASSETS, "sounds", "sd")
        if d not in rr_sd_sounds.SRC_DIRS: rr_sd_sounds.SRC_DIRS.insert(0, d)
        n = rr_sd_sounds.apply_zip(dst, REPEAT_DIR or FRESH, gun=rr_sd_sounds.LOUD_GUN, sounds=rr_sd_sounds.LOUD_SOUNDS)
        if n: notes.append("loud pistol shot (%s)" % n.split("(", 1)[-1].rstrip(")"))
    if on("armory"):                                    # Armory stage 1 + 4: every mission's weapon groups (+ item-menu
        n = armory_zip(dst)                             # buttons) in every mission; the Taser / Blowpipe / sword pickable
        if n: notes.append(n)
        if on("model_all_levels") and not has_sb:       # a pistol the armory brought from the clean install has the
            n = armory_pistol_models(dst, tag)          # stock model: the same hi-res one as everywhere else
            if n: notes.append(n)
    elif on("syringe"):                                 # the syringe without the armory: its item group (+ item-menu button)
        n = armory_zip(dst, only={"PoisonInjection"})   # in every mission, so a bought one is there (stock: C5_1 only)
        if n: notes.append(n)
    if on("new_silverballers"):                         # the Silverballer + SD as NEW items next to the originals,
        # after the armory: it brings the Hardballer / Beretta SD they are cloned from into every mission (playtest 030)
        import rr_new_pistols
        n = rr_new_pistols.apply_zip(dst, dst, SILVERBALLER_DONOR, SILVERBALLER_GLB, REPEAT_DIR or FRESH,
                                     icons={"GunSilverballer": LOUD_ICON, "GunSilverballerSD": SD_ICON})
        if n: notes.append(n)
    if on("m60_hires"):                                 # the shop's 35-piece hi-res M60 as ONE mesh on Items/RifleM60/M60
        import rr_m60_model                             # (Q35), after the armory: it brings the stock M60 to more missions
        n = rr_m60_model.apply_zip(dst, dst, FRESH, REPEAT_DIR or FRESH)
        if n: notes.append(n)
    if on("derringer_sounds"):                          # the Derringer: shot, break-open reload, dry fire (rr_extra_sounds.py)
        import rr_extra_sounds
        n = rr_extra_sounds.apply_derringer(dst, REPEAT_DIR or FRESH, fresh=FRESH,   # shot: the stock Beretta's, pitched up
                                            shot="python" if F.get("derringer_python_shot", False) is True else "beretta")
        if n: notes.append(n)
    if on("dual_pistols"):                              # a hidden second copy of every pistol (the shop's 2x box),
        import rr_second_pistols                        # after the new Silverballers and the Derringer sounds
        n = rr_second_pistols.apply_zip(dst, dst)
        if n: notes.append(n)
    if on("weapon_sounds"):                             # after every step that adds weapons: a weapon new to the mission
        import rr_weapon_sounds                         # gets the sound objects its states name (it was silent; playtest 035)
        n = rr_weapon_sounds.apply_zip(dst, REPEAT_DIR or FRESH, FRESH, log=log)
        if n: notes.append(n)
    if on("bake_pistol_slides"):                        # every pistol frame carries its slide (drawn only after the 1st shot
        import c47_transplant                           # otherwise: Silverballer, Desert Eagle, clones; playtest 031)
        n = c47_transplant.bake_all_slides(dst)
        if n: notes.append("slide baked into %d pistol frame(s)" % n)
    if on("pistol_slide_at_rest"):                      # one slide, the moving one, drawn from the start; none in the frame
        import c47_transplant                           # (owner playtest 035: "you see two slides"; tasks/notes/pistol-slides.md)
        st, sh = c47_transplant.slides_at_rest(dst, log=lambda m: None)
        if st or sh: notes.append("pistol slides: %d frame(s) without a slide copy, %d moving slide(s) shown at rest" % (st, sh))
    if on("hero_voice"):                                # 47 grunts when hit again in C1_1 / C1_4 / C2_1 / C4_3 / C5_1 (rr_extra_sounds.py)
        import rr_extra_sounds
        n = rr_extra_sounds.apply_hero(dst, REPEAT_DIR or FRESH, FRESH)
        if n: notes.append(n)
    if on("sleep_sounds") and on("syringe"):            # sedated bodies snore: the sound RR_Snore (played by rr_sleep's state)
        import rr_extra_sounds
        n = rr_extra_sounds.apply_snore(dst, REPEAT_DIR or FRESH)
        if n: notes.append(n)
    if on("coin"):                                      # the coin as an item (rr_coin_item.py): sold in the laptop, seen in flight,
        import rr_coin_item                             # its landing sound; after every step that adds item-menu buttons (its own is last)
        n = rr_coin_item.mission_zip(dst, dst, REPEAT_DIR or FRESH)
        if n: notes.append(n)
    if on("jungle_radio") and on("hunt_ai"):            # jungle radio: walkie-talkie versions of the soldiers' barks (rr_jungle_radio.py)
        import rr_jungle_radio
        if tag in rr_jungle_radio.LEVELS:
            try: rm = float(F.get("jungle_radio_range") or rr_jungle_radio.RANGE_M)
            except ValueError: rm = rr_jungle_radio.RANGE_M
            if not (0 < rm < 1e6): rm = rr_jungle_radio.RANGE_M   # 0 / negative / nan / inf: the default (a3-review 12-24)
            n = rr_jungle_radio.apply_sounds(dst, REPEAT_DIR or FRESH, range_m=rm)
            if n: notes.append(n)
    if on("disarm") and BIG_SCRIPTS:                    # 47's floor pick-up on every humanoid NPC skeleton (RR_PickUp_Gun)
        import rr_pickup_anim
        n = rr_pickup_anim.apply_zip(dst, REPEAT_DIR or FRESH)
        if n: notes.append(n)
    # scripts: the game runs precompiled scripts (PSCR); a script missing from PSCR is compiled from the zip's .sdl
    swap = {}
    zr = zipfile.ZipFile(dst)
    # hand-made C1_1-C1_3 carry another mod's script sources (renamed events, GuardDog, InitMod...) next to the
    # ORIGINAL precompiled code; anything recompiled must use the original sources, so put the fresh ones back
    restore = fresh_sources(tag, zr) if from_handmade else {}
    read = lambda n: swap[n] if n in swap else restore[n] if n in restore else zr.read(n)
    if restore: notes.append("original script sources x%d" % len(restore))
    def got(out, key, label, want=None):
        """A script patcher's result into swap (as before); its label in the notes when it changed a script. On a level it
        is meant for (SCRIPT_PATCHES[key], or `want`: script file names) every script it should change must have changed:
        None, {} or the text as it was (an anchor not found once: rr_hunt_ai drops the whole hunt AI then) is a NOT APPLIED
        note + a build log line, never silence (tests/test_patch_anchors.py: none on the clean levels)."""
        out = out or {}
        def was(n):                                    # the text before this patch; a new file counts as changed
            try: return read(n)
            except KeyError: return None
        ch = sorted(set(os.path.basename(n.replace("\\", "/")).lower() for n, b in out.items() if b != was(n)))
        swap.update(out)
        SCRIPT_CHANGED.setdefault(tag, {})[key] = ch
        if ch: notes.append(label % len(ch) if "%d" in label else label)
        miss = sorted(set(SCRIPT_PATCHES.get(key, {}).get(tag, ()) if want is None else want) - set(ch))
        if miss:
            notes.append("NOT APPLIED %s (%s)" % (key, " ".join(miss)))
            log("  %s: script patch %s changed nothing in %s - an anchor not found? (tests/test_patch_anchors.py)" % (tag, key, " ".join(miss)))
        return out
    if tag == "C1_4" and on("tzun_warnings"):          # restored cut dialog: replace Tzun's script
        swap["Scripts/C1_HongKong/C1_4_Zun.sdl"] = open(os.path.join(ASSETS, "scripts", "C1_4_Zun.sdl"), "rb").read()
        notes.append("Tzun warnings")
    if tag == "C1_4" and on("guard_escort"):           # WoA-style trespass warnings + escort out
        import rr_trespass
        out, _ = rr_trespass.patch(read); got(out, "rr_trespass", "guard escort")
    if tag == "C1_4" and on("dinner_paths"):           # Tzun no longer walks through a pole to dinner (after tzun_warnings)
        import rr_dinner_paths
        got(rr_dinner_paths.patch(read), "rr_dinner_paths", "dinner paths")
    if tag == "C1_4" and on("poison_cut_voice") and on("tzun_warnings"):   # the poisoned-soup cut sequence gets its cut lines
        import rr_poison_cut
        got(rr_poison_cut.patch(read), "rr_poison_cut", "poison cut voice")
    if tag == "C1_4" and on("leehong_voice") and voice_ready():   # Lee Hong taunts in a fight, shouts as he runs from Tzun's poisoning
        import rr_voice
        got(rr_voice.patch(read, zr.namelist()), "rr_voice", "Lee Hong voice")
    if tag == "C1_4" and on("waiter_chat"):            # the two waiters' cut gossip about the American in the basement
        import rr_waiter_chat
        got(rr_waiter_chat.patch(read, zr.namelist()), "rr_waiter_chat", "waiter chat")
    if tag == "C1_4" and on("kitchen_doors_open"):     # the kitchen back-exit doors are never locked
        import rr_kitchen_doors
        got(rr_kitchen_doors.patch(read), "rr_kitchen_doors", "kitchen doors open")
    if tag == "C1_4" and on("smith_escape"):           # Agent Smith runs off before he disappears
        import rr_smith_escape
        got(rr_smith_escape.patch(read), "rr_smith_escape", "Smith escape")
    if tag == "C1_4" and on("skip_lei_cutscenes"):     # a skipped ladder sequence puts 47 and Lei on the ground
        import rr_skip_cutscene
        got(rr_skip_cutscene.patch_lei(read), "rr_skip_cutscene.patch_lei", "skippable Lei ladder (script)")
    if tag == "C1_4" and on("lei_gate"):               # her ladder scene only when 47 is up there; she runs round the moved roadblock; the yard guard stops
        import rr_lei_gate
        got(rr_lei_gate.patch(read), "rr_lei_gate", "Lei's gate (scripts)")
    if tag == "C1_4" and on("door_guard_teeth") and on("guard_escort"):   # door guards act on their warning (HUD lines: guard_escort)
        import rr_door_guard
        got(rr_door_guard.patch(read), "rr_door_guard", "door guard teeth")
    if tag == "C5_1" and (on("portier_line") or os.environ.get("RR_PORTIER_PROBE")):           # the orderly's "go across the operating theatre" line plays out
        import rr_portier_line
        got(rr_portier_line.patch(read), "rr_portier_line", "portier line")
    if tag == "C5_1" and on("swat_fair_search"):       # the hospital SWAT search what they saw / heard, not 47's true position (Q57)
        import rr_swat
        got(rr_swat.patch(tag, read, zr.namelist()), "rr_swat", "SWAT fair search")
        if on("swat_id_checks"):                       # SWAT men check 47's ID by disguise (orderly, Kovacs, patient, SWAT; Q57 B)
            import rr_swat_ids
            got(rr_swat_ids.patch_swap(swap, yell=on("swat_yell"), on=on), "rr_swat_ids", "SWAT ID checks")
    if tag == "C5_1" and on("swat_walkie"):            # the dispatcher's radio description of 47 after the raid starts (cut lines)
        import rr_cut_chats
        got({n: rr_cut_chats.patch_swat(read(n).decode("latin-1")).encode("latin-1") for n in zr.namelist()
             if n.lower().endswith("/swatactivate.sdl")}, "rr_cut_chats.patch_swat", "SWAT walkie")
    if tag == "C2_2" and on("gate_lines"):             # the gate guards' "leave" line is no longer silenced by the shared shout clock (owner 041)
        import rr_gate_lines
        got(rr_gate_lines.patch(read), "rr_gate_lines", "gate lines")
    if tag == "C1_4" and on("brothel_patdown"):        # the pimp searches 47 at the brothel door (C1_3's patdown)
        import rr_patdown
        got(rr_patdown.patch(read, on), "rr_patdown", "brothel patdown")
    if tag == "C1_4" and on("disguise_enforcers"):     # WoA-style enforcers: Lee Hong's guards see through disguises
        import rr_enforcers
        swap.update(rr_enforcers.patch(read)); notes.append("enforcers")
    if tag == "C1_4" and on("mansion_patrols"):        # Lee Hong's guards walk rounds on one clock: a way in for 47's own suit (after disguise_enforcers)
        import rr_mansion_patrols
        got(rr_mansion_patrols.patch(read, dock=on("hunt_ai") and BIG_SCRIPTS), "rr_mansion_patrols", "mansion patrols")
    if tag == "C1_4" and on("house_stays_open"):       # Lee Hong's death never locks his house; a lock from before it ends with him
        import rr_house_open
        got(rr_house_open.patch(read), "rr_house_open", "house stays open")
    if tag == "C1_4" and on("own_car_exit"):           # the car's exit box asks for the same four objectives as the boat
        import rr_own_car
        got(rr_own_car.patch(read), "rr_own_car", "own car exit")
    if on("free_speech_guards"):                       # guard warnings without the dialog cutscene
        import rr_free_speech
        want = set(n.lower() for n in rr_free_speech.TARGETS.get(tag, []))
        if not BIG_SCRIPTS: want -= TOO_BIG
        if tag == "C1_4" and on("tzun_warnings"): want.add("c1_4_zun.sdl")
        fs = {}
        for n in zr.namelist():
            if os.path.basename(n).lower() in want:
                t, c = rr_free_speech.transform(read(n).decode("latin-1"), full=BIG_SCRIPTS)
                if c: fs[n] = t.encode("latin-1")
        got(fs, "rr_free_speech", "free speech x%d", want=want)
    if tag == "C4_3" and on("druglord_taunts"):        # the drug lord's mocking lines while 47 shoots him: in the world
        import rr_free_speech
        dm = [n for n in zr.namelist() if os.path.basename(n).lower() == "druglord.sdl"]
        fs = {}
        if dm:
            t, c = rr_free_speech.transform(read(dm[0]).decode("latin-1"), full=BIG_SCRIPTS, keep_line=BIG_SCRIPTS)
            if c: fs[dm[0]] = t.encode("latin-1")
        got(fs, "rr_free_speech.druglord", "drug lord taunts in the world")
    if on("guard_small_talk") and BIG_SCRIPTS:         # cut guard barks (Provocation / Repel / GoAway)
        import rr_small_talk
        out = got(rr_small_talk.patch(tag, read, zr.namelist()), "rr_small_talk", "small talk x%d")
        if on("enforcers_all"):                        # WoA "colleagues": same-outfit guards see through disguises
            import rr_enforcers_all
            out2 = rr_enforcers_all.patch_texts({n: b.decode("latin-1") for n, b in out.items()}) or {}
            got({n: t.encode("latin-1") for n, t in out2.items()}, "rr_enforcers_all", "enforcers (all) x%d")
        if on("alert_levels"):                         # alert levels: guards check disguises once bodies / alarms happened
            import rr_alert_levels
            out3 = rr_alert_levels.patch_texts({n: swap[n].decode("latin-1") for n in out}) or {}
            got({n: t.encode("latin-1") for n, t in out3.items()}, "rr_alert_levels", "alert levels x%d")
    if on("noise_lure") and BIG_SCRIPTS:               # silenced shot impacts lure idle guards over (WoA "coin")
        import rr_lure
        got(rr_lure.patch(tag, read, zr.namelist()), "rr_lure", "noise lure")
    if (on("coin") or on("throw_any")) and BIG_SCRIPTS:  # the coin / a thrown item: guards who hear it land come to look (coin.rs, throw_any.rs)
        import rr_coin
        got(rr_coin.patch(tag, read, zr.namelist()), "rr_coin", "coin")
        if on("hear_bark"):                              # the first guard who goes to look says "what was that?" (rr_hear_bark.py)
            import rr_hear_bark
            got(rr_hear_bark.patch(tag, read, zr.namelist()), "rr_hear_bark", "hear bark")
        if on("throw_any"):                              # a loose gun in an idle guard's sight: he secures it (secure_gun.rs)
            import rr_secure
            got(rr_secure.patch(tag, read, zr.namelist()), "rr_secure", "secure gun")
    if on("witness_reports") and BIG_SCRIPTS:          # civilians report a gun in hand even in a disguise (BM)
        import rr_witness_report
        got(rr_witness_report.patch(tag, read, zr.namelist()), "rr_witness_report", "witness reports")
    if on("recognise_disguise") and BIG_SCRIPTS:       # a same-outfit guard whose disguise meter is full attacks 47 (suspicion.rs recog)
        import rr_recognize
        got(rr_recognize.patch(tag, read, zr.namelist()), "rr_recognize", "recognised")
    if tag == "C4_1" and on("jungle_suit_hostile") and BIG_SCRIPTS:   # C4_1 soldiers attack 47 in his jungle suit on sight (as C4_2 / C4_3 do)
        import rr_jungle_hostile
        try: jr = float(F.get("jungle_suit_range") or 0)
        except ValueError: jr = 0.0
        got(rr_jungle_hostile.patch(tag, read, zr.namelist(), range_m=jr), "rr_jungle_hostile", "jungle suit hostile" + (" (%g m)" % jr if jr > 0 else ""))
    if on("hunt_ai") and BIG_SCRIPTS:                  # guards who lose 47 call others, flank, search his last known spot (c47menu hunt.rs)
        import rr_hunt_ai
        got(rr_hunt_ai.patch(tag, read, zr.namelist()), "rr_hunt_ai", "hunt AI")
        if tag == "C4_1":                              # Q32: a guard who loses 47 a few m away closes in around the root (rr_close_hunt.py)
            import rr_close_hunt
            got(rr_close_hunt.patch(tag, read, zr.namelist()), "rr_close_hunt", "close hunt")
        if on("jungle_radio"):                         # patrols radio 47's zone, others move in to secure it (c47menu radio.rs)
            import rr_jungle_radio
            got(rr_jungle_radio.patch(tag, read, zr.namelist()), "rr_jungle_radio", "jungle radio")
    if tag == "C4_1" and on("pair_death") and BIG_SCRIPTS:   # a soldier whose talking partner dies goes to look at the body (rr_pair_death.py)
        import rr_pair_death
        got(rr_pair_death.patch(tag, read, zr.namelist()), "rr_pair_death", "pair death")
    if tag == "C4_1" and on("dodge_cooldown") and BIG_SCRIPTS:   # aiming at a guard close by no longer keeps him from shooting (rr_dodge.py)
        import rr_dodge
        got(rr_dodge.patch(tag, read, zr.namelist()), "rr_dodge", "dodge cooldown")
    if on("body_blame") and BIG_SCRIPTS:               # 47 found standing by a body gets the blame; known targets cool down
        import rr_body_blame
        got(rr_body_blame.patch(tag, read, zr.namelist()), "rr_body_blame", "body blame")
    if on("rating") and BIG_SCRIPTS:                   # mission statistics counters (scene ints RR_St*) for the rating system
        import rr_stats
        got(rr_stats.patch(tag, read, zr.namelist()), "rr_stats", "rating stats")
    if on("syringe") and BIG_SCRIPTS:                  # a syringe victim sleeps until shot (deaths reported then: objectives wait)
        import rr_sleep
        got(rr_sleep.patch(tag, read, zr.namelist(), snore=on("sleep_sounds")), "rr_sleep", "syringe sleep")
    if tag == "C2_1" and (on("ivan_lines") or on("ivan_body_reaction")):   # Ivan's cut lines / his dead-body reaction (typo)
        import rr_ivan
        got(rr_ivan.patch(read, zr.namelist(), lines=on("ivan_lines"), body=on("ivan_body_reaction")), "rr_ivan",
            "Ivan" + (" lines" if on("ivan_lines") else "") + (" body reaction" if on("ivan_body_reaction") else ""))
    if on("dialog_variants"):                          # unused alternative takes: dentist sauna chats, Professor's final line
        import rr_dialog_variants
        got(rr_dialog_variants.patch(tag, read, zr.namelist()), "rr_dialog_variants", "dialog variants")
    if on("clone_orders"):                             # C5_2: the Professor's orders to his clones (after dialog_variants)
        import rr_clone_orders
        got(rr_clone_orders.patch(tag, read, zr.namelist()), "rr_clone_orders", "clone orders")
    if tag in ("C3_1", "C5_2") and on("load_wake"):    # hotel guests, clones: no long sleep left over after a load
        import rr_load_wake
        got(rr_load_wake.patch(tag, read), "rr_load_wake", "awake after a load")
    if on("guard_curses") and BIG_SCRIPTS:             # C4: Colombian soldiers' cut Spanish curses as attack barks
        import rr_guard_curses
        got(rr_guard_curses.patch(tag, read, zr.namelist()), "rr_guard_curses", "guard curses")
    if on("guard_chat") and on("guard_small_talk") and BIG_SCRIPTS:   # C4_1: soldiers' cut two-man banter (rides on small talk's hooks)
        import rr_guard_chat
        got(rr_guard_chat.patch(tag, read, zr.namelist()), "rr_guard_chat", "guard chat x%d")
    if tag == "C1_4" and on("poison_cut_voice") and on("tzun_warnings") and on("guard_small_talk") and BIG_SCRIPTS:
        import rr_poison_cut                           # a guard says the cut lines (Tzun is frozen in the cut sequence)
        got(rr_poison_cut.patch_guards(tag, read, zr.namelist()), "rr_poison_cut.patch_guards", "poison cut lines x%d")
    if on("intro_lines"):                              # C1_1: 47's cut mission-start monologue (C4_1 plays its own)
        import rr_intro_lines
        got(rr_intro_lines.patch(tag, read, zr.namelist()), "rr_intro_lines", "intro line")
    if on("small_lines"):                              # single cut lines: 47's soup quip, Lee Hong's dinner threat, "And stay out!", antidote
        import rr_small_lines
        got(rr_small_lines.patch(tag, read, zr.namelist()), "rr_small_lines", "small lines x%d")
    if on("cut_chats"):                                # C3_1 barman's greeting (cut voiced lines; C5_1's SWAT radio is swat_walkie)
        import rr_cut_chats
        got(rr_cut_chats.patch(tag, read, zr.namelist()), "rr_cut_chats", "cut chats")
    if on("dog_lines"):                                # 47's cut lines to a guard dog going for him
        import rr_dog_lines
        got(rr_dog_lines.patch(tag, read, zr.namelist()), "rr_dog_lines", "dog lines")
    if on("training_tips"):                            # C0_1: tips that explain the controls (tasks/notes/training-tips.md)
        import rr_training_tips
        got(rr_training_tips.patch(tag, read, zr.namelist()), "rr_training_tips", "training tips")
    if on("hitman_oneliners") and BIG_SCRIPTS:         # 47's cut combat one-liners (OnelineFight / OnelineAfterFight)
        import rr_hitman_oneliners
        got(rr_hitman_oneliners.patch(tag, read, zr.namelist(), pain=on("hitman_pain_voice")), "rr_hitman_oneliners",
            "47 one-liners" + (" + pain" if on("hitman_pain_voice") else ""))
    if tag == "C1_4" and on("basement_shift") and on("guard_escort") and BIG_SCRIPTS:   # the guard at Smith's door is relieved every minute
        import rr_basement_shift
        got(rr_basement_shift.patch(read, way=on("basement_way")), "rr_basement_shift", "basement shift",
            want=None if on("basement_way") else ("c1_4_doorguardcia.sdl", "c1_4_patrolreddragon.sdl"))   # Smith's own script: only with the way
        if on("basement_way"):                         # the two standing men on the way there stretch their legs once a minute
            got(rr_basement_shift.patch_way(read), "rr_basement_shift.patch_way", "basement way")
        if on("basement_door_attack"):                 # and he attacks 47 when he sees him at that door in his suit
            got(rr_basement_shift.patch_door_attack(read), "rr_basement_shift.patch_door_attack", "basement door attack")
    # disarm LAST of the guard-script edits: it inserts a line at the top of AttackTarget / Guard / GuardAlert /
    # Attacked, which other patches use as anchors (rr_stats "guard AttackTarget" asserted, playtest 017); its own
    # anchors ("state X() {", functions, members) don't care what the others added (tests/test_guard_patch_stack.py)
    if on("disarm") and BIG_SCRIPTS:                   # an arm hit makes a guard drop his gun; he fetches it (c47menu disarm.rs)
        import rr_disarm
        got(rr_disarm.patch(tag, read, zr.namelist()), "rr_disarm", "disarm")
    if on("talk_anims") and swap:                      # prototype: in-world speakers play a talk animation (mouths move)
        import rr_talk_anims
        ta = dict(swap); k = rr_talk_anims.patch_swap(ta)
        got({n: b for n, b in ta.items() if b != swap.get(n)}, "rr_talk_anims", "talk animations x%d" % k, want=())
    if swap or restore: notes.append("recompiled %d scripts" % replace_scripts(dst, swap, zr, restore))
    else: zr.close()
    if tag == "C4_3" and on("fence_shortcut"):          # adds an object, so done last on the saved file
        tmp = dst + ".tmp"; os.replace(dst, tmp)
        c47_fence.apply(FENCE_MOD, tmp, dst, log=lambda m: None); os.remove(tmp); notes.append("fence shortcut")
    if on("inventory_rows"):                           # every weapon here gets an item menu row (C1_3 kitchen knife)
        import rr_inventory_rows
        n = rr_inventory_rows.apply_zip(dst, dst)
        if n: notes.append(n)
    if on("banana_cheat"):                             # the hidden banana model the "go bananas" cheat swaps in
        import rr_banana
        rr_banana.GLB = os.path.join(ASSETS, "models", "Banana.glb")   # the installer's assets copy (ASSETS is rebased)
        n = rr_banana.apply_zip(dst, dst)
        if n: notes.append(n)
    return notes

# scripts whose compiled image is already at the compiler's size limit (~39.6 KB): recompiling them on top of the
# escort changes in their parent fails ("cannot allocate segment space") and leaves them without AI, so they keep
# their original precompiled code (each PSCR entry is a fully linked image, so that is safe)
# (only without the script_size_limit patch)
TOO_BIG = {"c1_4_restaurantguard.sdl"}

# gsc.dll (script compiler): each script gets a fixed 30000-byte code segment ("mov edi, 0x7530" before the two
# segment constructors). Bytecode jumps/calls use 32-bit operands, so a bigger segment is safe.
GSC_PATCH_AT = 0x14771
GSC_STOCK = bytes([0xBF, 0x30, 0x75, 0x00, 0x00])            # mov edi, 30000
GSC_RAISED = bytes([0xBF, 0x00, 0x00, 0x02, 0x00])           # mov edi, 131072
BIG_SCRIPTS = False

def patch_gsc(src, dst):
    """Raise the script compiler's code segment limit. Returns True if dst now has the raised limit."""
    d = bytearray(open(src, "rb").read())
    at = GSC_PATCH_AT                                            # GOG; Steam's gsc.dll has it 3 bytes later (0x14774):
    if bytes(d[at:at + 5]) not in (GSC_STOCK, GSC_RAISED):      # then the file's only "mov edi, 30000" (or raised)
        hits = [i for i in range(len(d) - 4) if d[i] == 0xBF and bytes(d[i:i + 5]) in (GSC_STOCK, GSC_RAISED)]
        if len(hits) == 1: at = hits[0]
    cur = bytes(d[at:at + 5])
    if cur == GSC_RAISED: shutil.copy2(src, dst); return True
    if cur != GSC_STOCK: log("  gsc.dll: unknown version, size limit not raised"); return False
    d[at:at + 5] = GSC_RAISED; open(dst, "wb").write(d)
    log("  gsc.dll: script code limit 30000 -> 131072 bytes"); return True

def fresh_sources(tag, zr):
    """{member: fresh GOG .sdl bytes} for script members of zr that differ from the fresh level's (case-insensitive)."""
    hits = glob.glob(os.path.join(FRESH, "C*", tag + ".zip"))
    if not hits: return {}
    fz = zipfile.ZipFile(hits[0]); fresh = {n.lower(): n for n in fz.namelist() if n.lower().endswith(".sdl")}
    out = {}
    for n in zr.namelist():
        f = fresh.get(n.lower())
        if f and n.lower().endswith(".sdl"):
            d = fz.read(f)
            if d != zr.read(n): out[n] = d
    return out

def replace_scripts(dst, swap, zr, restore=None):
    """Replace .sdl members in a level zip and drop the PSCR entries of every script that is or includes one of
    them, so the game compiles those from the zip at load. Returns how many PSCR entries were dropped."""
    import pscr
    names = [n for n in zr.namelist() if n.lower().endswith(".sdl")]
    inc = {}
    for n in names:
        t = (swap.get(n) or (restore or {}).get(n) or zr.read(n)).decode("latin-1")
        inc[os.path.basename(n).lower()] = [os.path.basename(m.replace(chr(92), "/")).lower()
                                            for m in re.findall(r'#include\s+"([^"]+)"', t)]
    changed = set(os.path.basename(n).lower() for n in swap)
    def touches(b, seen=()):
        return b in changed or any(touches(i, seen + (b,)) for i in inc.get(b, []) if i not in seen)
    zr.close()
    lvp = S.Level(dst); c = lvp.root.find("RCSP"); ver, ents = pscr.split(c.maindata)
    keep = [e for e in ents if not touches(e[0].replace(chr(92), "/").split("/")[-1].lower())
            or (not BIG_SCRIPTS and e[0].replace(chr(92), "/").split("/")[-1].lower() in TOO_BIG)]
    c.maindata = pscr.join(ver, keep); lvp.dirty.add(lvp.objects[0])
    t0 = dst + ".p.zip"; lvp.save(t0); os.replace(t0, dst)
    tmp = dst + ".tmp"; os.replace(dst, tmp)
    zi = zipfile.ZipFile(tmp)
    with zipfile.ZipFile(dst, "w") as zo:
        for info in zi.infolist():
            z = zipfile.ZipInfo(info.filename, info.date_time); z.compress_type = info.compress_type
            zo.writestr(z, swap.get(info.filename) or (restore or {}).get(info.filename) or zi.read(info.filename))
    zi.close(); os.remove(tmp)
    return len(ents) - len(keep)

# ------------------------------------------------------------------ other files
def voice_ready():
    """rr_voice's source wavs (mod/assets/voice, or the installer's data/assets/voice) are there."""
    import rr_voice
    d = os.path.join(ASSETS, "voice")
    if d not in rr_voice.VOICE_DIRS: rr_voice.VOICE_DIRS.insert(0, d)
    return rr_voice.available()

def patch_locale(src, dst):
    zin = zipfile.ZipFile(src); x = zin.read("resources.xml")
    edits = []; restored = False
    if not silverballer():
        # gun choice "original": the hand-made locale named both pistols Silverballer in both of its folders (item
        # names: "Unsilenced Silverballer" / "Loud Silverballer", "Silverballer" x2) - each string back to the game's
        # own at the same place ("AMT 1911 'Hardballer'" / "Hardballer", "Beretta 92, silenced" / "Beretta 92SD")
        fx = zipfile.ZipFile(os.path.join(FRESH, "Setup", "locale.zip")).read("resources.xml")
        for rid in (b"GunHardBaller", b"GunBeretta92_Silenced"):
            pat = re.compile(rb'(<resource id="' + rid + rb'">\s*<string>)(.*?)(</string>)', re.S)
            orig = [m.group(2) for m in pat.finditer(fx)]
            if len(orig) != len(pat.findall(x)): log("  locale: %s - other folder layout, names left" % rid.decode()); continue
            at = iter(orig)
            def back(m):
                o = next(at)
                return m.group(1) + (o if b"ilverballer" in m.group(2) else m.group(2)) + m.group(3)
            x2 = pat.sub(back, x)
            if x2 != x: log("  locale: %s back to the game's names" % rid.decode()); x = x2; restored = True
    elif on("loud_name"):
        # playtest 004: the loud one is just "Silverballer" (shop and game); the silenced one, which held that name,
        # becomes "Silverballer SD" (the stock pistols' own style: "Hardballer SD", "Beretta 92SD")
        edits.append((b'<resource id="GunBeretta92_Silenced">\n<string>Silverballer</string>',
                      b'<resource id="GunBeretta92_Silenced">\n<string>Silverballer SD</string>'))
        edits.append((b"<string>Unsilenced Silverballer</string>", b"<string>Silverballer</string>"))
        edits.append((b"<string>Loud Silverballer</string>", b"<string>Silverballer</string>"))
    if on("new_silverballers"):
        # the new items (rr_new_pistols.py): a name next to each stock pistol's, in every folder that has one (the long
        # names: inventory / shop, and the short ones: HUD)
        import rr_new_pistols
        for rid, new, name in rr_new_pistols.LOCALE:
            pat = re.compile(rb'(<resource id="' + rid + rb'">.*?</resource>\n?)', re.S)
            if b'<resource id="' + new + b'">' in x: continue
            x2, n = pat.subn(lambda m: m.group(1) + b'<resource id="' + new + b'">\n<string>' + name + b'</string>\n</resource>\n', x)
            if n: x = x2; log("  locale: %s x%d" % (new.decode(), n))
    if on("armory"):
        # the Chinese sword's name (rr_armory_groups.py LOCALE: its LocaleID, next to the cleaver's, long and short)
        import rr_armory_groups
        for rid, new, name in rr_armory_groups.LOCALE:
            pat = re.compile(rb'(<resource id="' + rid + rb'">.*?</resource>\n?)', re.S)
            if b'<resource id="' + new + b'">' in x: continue
            x2, n = pat.subn(lambda m: m.group(1) + b'<resource id="' + new + b'">\n<string>' + name + b'</string>\n</resource>\n', x)
            if n: x = x2; log("  locale: %s x%d" % (new.decode(), n))
    if on("dual_pistols"):
        # the second copies (rr_second_pistols.py): each resource of the first copy repeated as <id>2 with the same name (SUFFIX, empty since playtest 030)
        import rr_second_pistols
        for rid, new, _, _ in rr_second_pistols.SECOND:
            rid, new = rid.encode(), new.encode()
            if b'<resource id="' + new + b'">' in x: continue
            # case-blind id: the Deagle's resource is "GunDesertEagle" (item group GunDeserteagle)
            pat = re.compile(rb'(<resource id="' + rid + rb'">\s*<string>)(.*?)(</string>\s*</resource>\n?)', re.S | re.I)
            x2, n = pat.subn(lambda m: m.group(0) + b'<resource id="' + new + b'">\n<string>' + m.group(2) +
                             rr_second_pistols.SUFFIX + b'</string>\n</resource>\n', x)
            if n: x = x2; log("  locale: %s x%d" % (new.decode(), n))
    if on("coin"):                                      # the coin's names and its (i) page
        import rr_coin_item
        x, n = rr_coin_item.locale(x)
        if n: log("  locale: Coin x%d" % n)
    if on("c4_1_typo"): edits.append((b"one of his planes crashed few days ago", b"one of his planes crashed a few days ago"))
    if on("tzun_warnings"):
        anchor = b'<resource id="Recievedsafecombination">'
        NL = b"\n"
        extra = NL.join([b'<resource id="ZunSuspicious">', b'<string>Tzun is watching you closely.</string>', b'</resource>',
                         b'<resource id="ZunWarning1">', b'<string>Tzun: leave this area.</string>', b'</resource>',
                         b'<resource id="ZunWarning2">', b'<string>Tzun: final warning!</string>', b'</resource>',
                         b'<resource id="ZunAttacks">', b'<string>Tzun is attacking!</string>', b'</resource>', b''])
        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))
    if on("guard_escort"):
        import rr_trespass
        anchor = b'<resource id="Recievedsafecombination">'
        extra = b"".join(b'<resource id="%s">\n<string>%s</string>\n</resource>\n' % (k.encode(), v.encode()) for k, v in rr_trespass.LOCALE)
        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))
    if on("disguise_enforcers"):
        import rr_enforcers
        anchor = b'<resource id="Recievedsafecombination">'
        extra = b"".join(b'<resource id="%s">\n<string>%s</string>\n</resource>\n' % (k.encode(), v.encode()) for k, v in rr_enforcers.LOCALE)
        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))
    if on("swat_fair_search") and on("swat_id_checks"):   # C5_1 has no Info folder: one for the SWAT ID check HUD lines
        import rr_swat_ids
        anchor = b'<folder id="Letters"><resource id="ProfessorLetter">'
        extra = b'<folder id="Info">' + b"".join(b'<resource id="%s">\n<string>%s</string>\n</resource>\n' % (k.encode(), v.encode()) for k, v in rr_swat_ids.LOCALE) + b"</folder>\n"
        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))
        else: log("  locale: C5_1 Letters folder not found - no SWAT ID HUD lines")
    if on("brothel_patdown"):
        import rr_patdown
        anchor = b'<resource id="Recievedsafecombination">'
        extra = b"".join(b'<resource id="%s">\n<string>%s</string>\n</resource>\n' % (k.encode(), v.encode()) for k, v in rr_patdown.LOCALE)
        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))
    if on("enforcers_all"):
        import rr_enforcers_all
        anchor = rr_enforcers_all.LOCALE_ANCHOR
        extra = b"".join(b'<resource id="%s">\n<string>%s</string>\n</resource>\n' % (k.encode(), v.encode()) for k, v in rr_enforcers_all.LOCALE)
        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))
    if on("alert_levels"):
        import rr_alert_levels
        anchor = rr_alert_levels.LOCALE_ANCHOR
        extra = b"".join(b'<resource id="%s">\n<string>%s</string>\n</resource>\n' % (k.encode(), v.encode()) for k, v in rr_alert_levels.LOCALE)
        if x.count(anchor) == 1: edits.append((anchor, extra + anchor))
    anchor = b'<folder id="ActionNames">'                # the mod's key rows (native_keys.rs), always: harmless without the plugin
    extra = b"".join(b'<resource id="%s">\n<string>%s</string>\n</resource>\n' % (k.encode(), v.encode()) for k, v in NK_LOCALE)
    if x.count(anchor) == 1: edits.append((anchor, anchor + extra))
    for old, new in NK_PRESET_LABELS:                    # the key list's Load default buttons (native_keys.rs, Q54)
        if x.count(old) == 1: edits.append((old, new))
    if on("graphics_menu"):
        anchor = b'<folder id="Display">'
        extra = b"".join(b'<resource id="%s">\n<string>%s</string>\n</resource>\n' % (k.encode(), v.encode()) for k, v in GFX_LOCALE)
        if x.count(anchor) == 1: edits.append((anchor, anchor + extra))
    if on("leehong_voice") and voice_ready():
        import rr_voice
        x2 = rr_voice.locale_xml(x)
        if x2: x = x2; restored = True; log("  locale: Lee Hong's voice lines")
    if on("hear_bark"):
        import rr_hear_bark
        if rr_hear_bark.available():
            x2 = rr_hear_bark.locale_xml(x)
            if x2: x = x2; restored = True; log("  locale: guards' hear barks")
    if on("training_tips"):
        import rr_training_tips
        x2 = rr_training_tips.locale_xml(x)
        if x2: x = x2; restored = True; log("  locale: training tips")
    x2 = kill_labels(x)
    if x2 != x: x = x2; restored = True; log("  locale: debrief kill labels (C1_4 guards)")
    for old, new in edits:
        n = x.count(old); x = x.replace(old, new); log("  locale: %d x %s" % (n, new.decode()[:60].replace(chr(10), " ")))
    if not edits and not restored: shutil.copy2(src, dst); return
    with zipfile.ZipFile(dst, "w") as zout:
        for info in zin.infolist():
            zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
            zout.writestr(zi, x if info.filename == "resources.xml" else zin.read(info.filename))

# Debrief "Unnecessary kills" labels the stock locale lacks: the laptop printed the raw key ("C1_4/Post_laptop/Kills/2")
# for a guard (Guard.sdl DNACode 2) and charged the engine's default 3000. Same fee, now with a name (owner, playtest 031).
KILL_LABELS = [("C1_4", "2", "Red Dragon members", "3000")]

def kill_labels(x):
    for level, rid, name, fee in KILL_LABELS:
        i = x.find(b'<folder id="%s"' % level.encode())
        j = x.find(b'<folder id="Post_laptop"', i) if i >= 0 else -1
        k = x.find(b'<folder id="Kills">', j) if j >= 0 else -1
        if k < 0: continue
        end = x.find(b'</folder>', k)
        if b'<resource id="%s">' % rid.encode() in x[k:end]: continue
        nl = b"\r\n" if x[k:end].count(b"\r\n") else b"\n"
        res = b'<resource id="%s">%s<string>%s</string>%s<metainfo>%s</metainfo>%s</resource>%s' % (
            rid.encode(), nl, name.encode(), nl, fee.encode(), nl, nl)
        x = x[:end] + res + x[end:]
    return x

def patch_intro(src, dst):
    import c47_menu_logo
    log("  Intro.zip: " + c47_menu_logo.apply(src, dst, -360.0))

def is_mission(rel):
    b = os.path.basename(rel)
    return len(b) == 8 and b.endswith(".zip") and b[0] == "C" and b[1].isdigit() and b[2] == "_"

def is_laptop(rel): return os.path.basename(rel).lower().endswith("_laptop.zip")

# Q23: C47's OWN animation clips in every mission level, as the installer's crouch step adds them with or without the
# player's Contracts (since 013463c): RR_Mir_UB_Reload_Gun / RR_Mir_Ub_Reload_Gun02 (dual pistols' left-gun reload),
# RR_Walk_Right_Shift (c47turn StrafeRightClip=3) and the generated RR_SideStep_Left / Right (tools/anm_crouch_port.py
# --own-only). Before, the release and TEST levels lacked them (C1_1 Pack.ANM 4097959 vs installed 4143207), so headless
# tests never saw them unless they ported the level themselves. The installer sets OWN_CLIPS = False: its crouch_step
# adds them right after this build, together with Contracts' clips when the player has Contracts.
OWN_CLIPS = True
OWN_CLIPS_CACHE = os.path.join(OUT, "own_clips_cache")   # ~10 s a level cold; keyed by the level's member contents + the port's sources
OWN_CLIPS_TOOLS = ("anm_crouch_port.py", "anm_mirror.py", "anm_sidestep.py", "anm_expand.py", "c47spk.py",
                   os.path.join("scratch", "anm_decode.py"))

def _zip_digest(path):
    """md5 of the sorted (member name, member md5) list: the same for a level rebuilt with other zip timestamps."""
    z = zipfile.ZipFile(path); h = hashlib.md5()
    for i in sorted(z.infolist(), key=lambda i: i.filename):
        h.update(i.filename.encode("latin-1")); h.update(hashlib.md5(z.read(i)).digest())
    return h.hexdigest()

def own_clips(levels):
    """Adds C47's own clips (see OWN_CLIPS) to each mission level zip in place; returns the log line."""
    import concurrent.futures, time
    here = os.path.dirname(os.path.abspath(__file__))
    tool = hashlib.md5(b"".join(open(os.path.join(here, f), "rb").read() for f in OWN_CLIPS_TOOLS
                                if os.path.exists(os.path.join(here, f)))).hexdigest()[:10]
    os.makedirs(OWN_CLIPS_CACHE, exist_ok=True)
    def one(dst):
        if not any(m.upper().endswith(".ANM") for m in zipfile.ZipFile(dst).namelist()): return "no animations"
        stem = os.path.basename(dst)[:-4]
        cached = os.path.join(OWN_CLIPS_CACHE, "%s_%s_%s.zip" % (stem, _zip_digest(dst)[:16], tool))
        if os.path.exists(cached): shutil.copy2(cached, dst); return "cached"
        tmp = cached[:-4] + ".tmp.zip"
        r = subprocess.run([sys.executable, os.path.join(here, "anm_crouch_port.py"), dst, tmp, "--own-only",
                            "--game", REPEAT_DIR or FRESH], capture_output=True, text=True)
        if r.returncode or not os.path.exists(tmp) or "ALL CHECKS: PASS" not in r.stdout:
            return "FAILED: " + ((r.stdout + r.stderr).strip().splitlines() or ["?"])[-1][:120]
        os.replace(tmp, cached)
        for old in glob.glob(os.path.join(OWN_CLIPS_CACHE, stem + "_*.zip")):
            if old != cached: os.remove(old)
        shutil.copy2(cached, dst); return "ported"
    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(4) as ex: res = dict(zip(levels, ex.map(one, levels)))
    bad = ["%s %s" % (os.path.basename(k), v) for k, v in res.items() if v.startswith("FAILED")]
    return "own animation clips (mirrored reloads, RR_Walk_Right_Shift, side steps): %d levels (%d ported, %d cached) in %.0f s%s" % (
        sum(v in ("ported", "cached") for v in res.values()), sum(v == "ported" for v in res.values()),
        sum(v == "cached" for v in res.values()), time.time() - t0, ("; " + "; ".join(bad)) if bad else "")

def file_md5(p): return hashlib.md5(open(p, "rb").read()).hexdigest()

# ------------------------------------------------------------------ main
def main():
    global F
    ap = argparse.ArgumentParser(); ap.add_argument("--no-test-install", action="store_true")
    ap.add_argument("--features", default=FEATURES); a = ap.parse_args()
    F = load_features(a.features)
    off = [k for k, v in F.items() if v is False]
    log("features: " + ("all on" if not off else "OFF: " + ", ".join(off)))
    skip = set((F.get("skip_levels") or "").split())
    assert os.path.isdir(FRESH), FRESH
    if os.path.isdir(RELEASE): shutil.rmtree(RELEASE)
    os.makedirs(RELEASE)
    global BIG_SCRIPTS
    BIG_SCRIPTS = on("script_size_limit") and patch_gsc(os.path.join(FRESH, "gsc.dll"), os.path.join(RELEASE, "gsc.dll"))
    log("script size: " + ("raised (full in-world speech, all guards recompiled)" if BIG_SCRIPTS else "stock (cut-down speech, C1_4 RestaurantGuard left as is)"))

    def use_handmade(rel):
        if not os.path.exists(os.path.join(HANDMADE, rel)): return False
        if rel == "Setup/locale.zip": return on("handmade_locale")
        if os.path.basename(rel)[:4] in skip: return False
        return on("handmade_levels")

    rels = set()
    for d, ds, fs in os.walk(HANDMADE):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), HANDMADE).replace("\\", "/")
            if use_handmade(rel): rels.add(rel)
    for d, ds, fs in os.walk(FRESH):                     # every mission level gets the scripted features
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), FRESH).replace("\\", "/")
            if rel.count("/") == 1 and is_mission(rel): rels.add(rel)
    rels |= {"Intro.zip", "Setup/locale.zip"}
    if on("laptop_hires_previews") or on("mercers_label") or on("silverballer_shop_model") or on("syringe") or on("new_silverballers") or on("armory") or on("coin"):   # laptops
        rels |= {os.path.relpath(z, FRESH).replace("\\", "/") for z in glob.glob(os.path.join(FRESH, "C*", "*_Lap[tT]op.zip"))}

    for rel in sorted(rels):
        hm = use_handmade(rel)
        src = os.path.join(HANDMADE if hm else FRESH, rel)
        dst = os.path.join(RELEASE, rel); os.makedirs(os.path.dirname(dst), exist_ok=True)
        base = "handmade" if hm else "fresh"
        if rel == "Setup/locale.zip": log("%s [%s]" % (rel, base)); patch_locale(src, dst)
        elif rel == "Intro.zip":
            if on("menu_label_fix"): log("%s [%s]" % (rel, base)); patch_intro(src, dst)
        elif is_mission(rel):
            src, split_notes = split_base(rel, os.path.join(FRESH, rel), skip)     # fresh + hand-made groups
            notes = split_notes + patch_level(src, dst, os.path.basename(rel)[:4], False)
            os.remove(src); log("%s [fresh] %s" % (rel, ", ".join(notes) or "unchanged"))
        elif is_laptop(rel) and (on("laptop_hires_previews") or on("mercers_label") or on("silverballer_shop_model") or on("syringe") or on("new_silverballers") or on("armory") or on("coin")):
            added = add_hires(src, dst, FRESH, log=lambda m: None, extra=("PoisonInjection",) if on("syringe") else ()) if on("laptop_hires_previews") else None
            notes = ["hi-res previews: " + ", ".join(added)] if added else []
            if not added and (hm or on("mercers_label") or on("silverballer_shop_model") or on("syringe") or on("new_silverballers") or on("armory") or on("coin")): shutil.copy2(src, dst)
            if on("silverballer_shop_model") and silverballer():  # the shop's (i) Silverballer = the in-game model
                import rr_laptop_silverballer
                if rr_laptop_silverballer.apply_zip(dst, dst, preview_donor(), FRESH): notes.append("Silverballer preview model")
                else: notes.append("Silverballer preview: no Hardballer_Hires")
            if hm:                                               # C1_2's hand-made silenced pistol is a Silverballer too:
                import rr_laptop_silverballer                    # the shop reads its UVs by face number (see texture_all_faces)
                if not silverballer() and rr_laptop_silverballer.stock_pistols(dst, os.path.join(FRESH, rel), FRESH):
                    notes.append("the game's own pistol previews")
                if rr_laptop_silverballer.texture_all_faces(dst, [rr_laptop_silverballer.SD_HIRES]): notes.append("hand-made SD preview UVs")
            if on("mercers_label"):
                import rr_laptop_mercers
                n = rr_laptop_mercers.apply_zip(dst, dst, FRESH)
                notes.append("money label MERCERS" if n else "money label: LaptopFrame_03 not found")
            if on("new_silverballers"):                          # the new pistols' item groups + shop bits (before
                # the armory: preview_zip gives a Repeat-pack laptop its own packs, which the armory's imports need;
                # the missions clone them after the armory, so every mission has whatever a shop sells)
                import rr_new_pistols
                n = rr_new_pistols.apply_zip(dst, dst)
                if n: notes.append(n)
                if n and rr_new_pistols.preview_zip(dst, preview_donor(), FRESH, sd_preview_donor()): notes.append("new pistols' previews")
            if on("armory"):                                     # the weapon groups the laptop lacks (price, name, ammo)
                n = armory_zip(dst)
                if n: notes.append(n)
                n = armory_previews(dst)                         # + the Derringer / kitchen knife / sword (i) previews
                if n: notes.append(n)
            if on("syringe"):                                    # the syringe in the shop where the laptop has the item:
                # after the armory, whose import gives every laptop the PoisonInjection group; with the armory off the
                # group is imported here alone (playtest 042: only C5_1's own laptop sold it)
                import rr_syringe
                if not on("armory"):                             # (the armory off: import that one group here)
                    n = armory_zip(dst, only={"PoisonInjection"})
                    if n: notes.append(n)
                r = rr_syringe.shop_zip(dst, dst)
                if r == "set": notes.append("syringe in the shop")
            if on("coin"):                                       # the coin's row: item, (i) picture model, shop bit
                import rr_coin_item
                n = rr_coin_item.laptop_zip(dst, dst, REPEAT_DIR or FRESH)
                if n: notes.append(n)
            if notes or hm: log("%s [%s] %s" % (rel, base, ", ".join(notes) or "copied"))
        else:
            shutil.copy2(src, dst); log("%s [%s] copied" % (rel, base))
    if OWN_CLIPS:                                        # Q23: what the installer's crouch step adds (see OWN_CLIPS)
        log(own_clips([os.path.join(RELEASE, r) for r in sorted(rels) if is_mission(r) and os.path.exists(os.path.join(RELEASE, r))]))
    if on("settings_launcher"):                          # tools/launcher/c47_settings.py (owner 2026-12-12): the mod's own
        exe = os.path.join(ASSETS, "launcher", "C47Settings.exe")   # settings window replaces Setup.exe, which Steam's
        if os.path.exists(exe):                          # launch prompt opens; the installer backs up the original
            shutil.copy2(exe, os.path.join(RELEASE, "Setup.exe"))
            log("Setup.exe = C47 Settings window (resolution, display mode, effects, reset to safe defaults)")
        else:
            log("  settings_launcher: mod/assets/launcher/C47Settings.exe missing (run tools/build_launcher.py)")
    if on("hud_scale"):                                  # Rust plugin (plugins/c47hud), loaded by the ASI loader
        asi = os.path.join(ASSETS, "plugins", "c47hud.asi")
        if os.path.exists(asi):
            os.makedirs(os.path.join(RELEASE, "scripts"), exist_ok=True)
            shutil.copy2(asi, os.path.join(RELEASE, "scripts", "c47hud.asi"))
            with open(os.path.join(RELEASE, "scripts", "c47hud.ini"), "w", newline="\r\n") as f:
                f.write("; Remastered and Restored HUD scaling (needs the Ultimate ASI Loader, e.g. from the widescreen fix)\n"
                        "; Scale = auto (screen height / 480) or a number such as 1.5; 1 = original size.\n"
                        "; In game: Ctrl+= / Ctrl+- (main keyboard row): resizes at once, boxes settle into their corners at the next level load.\n[HUD]\nScale=auto\n")
            log("scripts/c47hud.asi + c47hud.ini (HUD scaling)")
        else:
            log("  hud_scale: mod/assets/plugins/c47hud.asi missing (run tools/build_plugins.py)")
    if on("steady_turn"):                                # Rust plugin (plugins/c47turn): no sway when turning on the spot
        asi = os.path.join(ASSETS, "plugins", "c47turn.asi")
        if os.path.exists(asi):
            os.makedirs(os.path.join(RELEASE, "scripts"), exist_ok=True)
            shutil.copy2(asi, os.path.join(RELEASE, "scripts", "c47turn.asi"))
            with open(os.path.join(RELEASE, "scripts", "c47turn.ini"), "w", newline="\r\n") as f:
                f.write("; Remastered and Restored steady turning (needs the Ultimate ASI Loader)\n"
                        "; SteadyHead=0 (owner: off from playtest 020): 47 turns on the spot with his own turn animation, his\n"
                        ";   feet stepping round (1 = he spins round in his standing pose, no steps). While sneaking or crouching\n"
                        ";   he turns in his sneak / crouch pose either way (Contracts' turn animations when ported, see CrouchKey).\n"
                        "; SprintBreaksDrag=10: holding the run key this many frames while dragging a body lets go of it (0 = off)\n"
                        "; SprintModifier=1: the run key works like modern Hitman - hold it with forward, back, left or right\n"
                        ";   (or a diagonal) to run that way; on its own it does nothing (0 = the original: run key alone\n"
                        ";   runs forward). With Contracts' run animations ported (as for crouch) 47 really runs backwards,\n"
                        ";   back-diagonally and straight sideways. Dragging a body always stays at dragging speed.\n"
                        "; WalkDirections=1 (owner: on from playtest 020): with Contracts' walks ported (as for crouch) 47 walks in 8 directions\n"
                        ";   like Contracts - W+A / W+D / S+A / S+D turn his hips into the step, S is a real walk back (A / D:\n"
                        ";   StrafeLeftClip / StrafeRightClip below); the hold-Ctrl crouch walks its\n"
                        ";   diagonals with Contracts' 45-degree crouch clips too (0 = the original walk clips).\n"
                        "; ContractsSneak=1: the Space sneak plays Contracts' sneak walk in 8 directions instead of\n"
                        ";   C47's (132 cm/s forward, as in Contracts, against C47's 60) (0 = C47's slow sneak everywhere).\n"
                        "; SlotRecalc=1: Contracts' side steps get the engine's own step analysis, so the feet stay put (0 =\n"
                        ";   the stock clip's step data: the feet slid when strafing).\n"
                        "; Which clip each move plays (owner 2026-12-20: C47's own where it looks good at the right speed):\n"
                        ";   0 = C47's original clip, 1 = Contracts', 2 = Contracts' other side mirrored (StrafeRightClip and\n"
                        ";   SneakFwdRightClip only), 3 = C47's own clip started on its other foot (StrafeRightClip only:\n"
                        ";   C47's Walk_Right as it is slides its leading foot; started like Walk_Left the feet stay put).\n"
                        ";   StrafeLeftClip / StrafeRightClip = walking with A / D alone (0: C47's side steps). Sneak (Space):\n"
                        ";   SneakFwdClip, SneakBackClip, SneakLeftClip, SneakRightClip (0: C47's slower\n"
                        ";   sneak strafes, about 50 cm/s), SneakFwdLeftClip, SneakFwdRightClip, SneakBackLeftClip,\n"
                        ";   SneakBackRightClip. (The older StrafeRight / SneakFwdRight = 1 meant 2 here; they count only when\n"
                        ";   the new key is missing.)\n"
                        "; Pace: the game plays every move clip about 1.24x faster than its file (31 frames a second against\n"
                        ";   25); Contracts plays its sneak, strafe and crouch clips at 25. Percent of the clip's own pace, the\n"
                        ";   legs follow: SneakPace=81 = Contracts' sneak speeds (100 = the old, faster sneak; C47's own sneak\n"
                        ";   clips are never changed). StrafeLeftPace / StrafeRightPace = the A / D walk, whichever clip plays\n"
                        ";   (C47's side steps are not the same speed: these bring both to Contracts' 129 cm/s).\n"
                        "; SideStep=0: 1 = a generated side-step both ways instead (lead foot reaches out, the other closes in,\n"
                        ";   hips square; experimental, overrides StrafeLeftClip / StrafeRightClip); SideStepSpeed=110 = percent of its pace.\n"
                        "; CrouchClipData=1: the Ctrl crouch walk moves at its Contracts clips' own pace, feet matching the\n"
                        ";   ground (0 = the sneak's speed, feet sliding); CrouchSpeed=85 = percent of that pace (85 = Contracts'\n"
                        ";   in-game 33-37 cm/s; 100 = the old pace, ~20 %% faster). CrouchSteps=1: the legs step at the crouch\n"
                        ";   clip's own rate for that speed (0 = the stock sneak's step lengths: legs ~1.5x too slow).\n"
                        "; CrouchLegs=1: crouch-walking, 47's legs are the Contracts clip's own (the half kneel, right shin on the\n"
                        ";   floor) and step with the ground he covers (0 = the engine's leg IK: knee up, feet slide).\n"
                        "; SneakLegs=1: sneaking with a Contracts sneak clip, 47's legs are the clip's own and step with the\n"
                        ";   ground he covers (0 = the engine's leg IK: feet pulled up and back, short strides).\n"
                        "; SneakLookAhead=1: sneaking forward, 47's head looks where he faces (Contracts' sneak clips turn it\n"
                        ";   9-12 degrees aside, most on the front-right diagonal) (0 = the clips' own head).\n"
                        "; DisguiseNoSkip=1: taking clothes can't be cut short by walking until the suit is on (first half);\n"
                        "; DisguiseFull=1: ... and the pat-down after it can't be skipped until DisguiseHold percent of the\n"
                        ";   change has played (50 = about halfway, then moving ends it; 100 = the whole change plays out)\n"
                        ";   (DisguiseFull=0 = skippable right after the suit swap; DisguiseNoSkip=0 = the original: any move cancels).\n"
                        "; FreeCamera=1: while 47 strangles someone with the fibre wire, the mouse turns the camera around\n"
                        ";   him so you can look any way; afterwards it swings back behind him (0 = the original locked view;\n"
                        ";   with [Camera] FreeLook=1 the camera stays where you look and 47 turns that way afterwards).\n"
                        "; NoActionBreak=1: the action key (take clothes, pick up the victim's gun) can't cut a fibre-wire\n"
                        ";   strangle short; do it once he has finished (0 = the original: the strangle breaks off).\n"
                        "; PlayThrough=1: the strangle animation plays to its very end before 47 is free again (0 = the\n"
                        ";   original: its last 1.8 s can be cut short by any action).\n"
                        "; StayDown=1: while sneaking or crouching 47 keeps that pose where the game would put him in his\n"
                        ";   standing pose (turning with the mouse, reloading) - he stays down behind cover.\n"
                        "; [Camera] Unlocked=1: the UNLOCKED camera mode (c47menu.ini CameraMode=1):\n"
                        ";   the mouse orbits the camera round 47 (look at his face); while he walks he turns to face\n"
                        ";   the camera's way, so W walks into the screen like Blood Money (0 = the mode does nothing).\n"
                        ";   UnlockedMove=1 (owner, 023): every key walks 47 FORWARD the camera's way - W away from the camera,\n"
                        ";   S towards it, A / D to its left / right - turning him there at UnlockedTurnSpeed deg/s (360), no\n"
                        ";   strafe or back-pedal (0 = Blood Money: he faces the camera's way, A / D strafe, S backs up).\n"
                        "; [Camera] FreeLook=1: in the CLASSIC mode and in first person the mouse always turns the camera at\n"
                        ";   once - during animations, falls, actions and bullet time too - and 47 turns to face that way as\n"
                        ";   soon as he can (0 = the original: the camera only follows 47's body).\n"
                        "; [Camera] HeadFollow=1 (owner: on from playtest 020): standing, armed or not, 47's chest and legs hold still while\n"
                        ";   the camera looks round and only his head turns to look; past HeadFollowAngle (40 deg) his body turns after\n"
                        ";   it in one turn at BodyTurnSpeed (120 deg a second); his head never twists more than HeadNeckLimit (60 deg) off his\n"
                        ";   chest - past it the body keeps up with the camera (moving, aiming or shooting he follows at once; 0 = off).\n"
                        "; [Camera] HeadPitch=1 (owner 12-23): with HeadFollow, his head also tilts up / down after the camera, at most\n"
                        ";   LookDownBody=1: first person, looking down: the body turns with the view at once (0 = it waits, then follows).\n"
                        ";   HeadPitchUp (30 deg) up and HeadPitchDown (40 deg) down - the head only, the chest stays (0 = off).\n"
                        "; [Camera] PickupHeadFollow=0 (test, off): while 47 reaches down for an item his head keeps looking where the camera looks.\n"
                        "; [Physics] RagdollTime=1: falling bodies are simulated in game time - they fall the same at any frame\n"
                        ";   rate and in bullet time and come to rest on the ground, never frozen in mid-air (0 = the original:\n"
                        ";   tied to the frame rate). RagdollSmooth=1: they are drawn smoothly between simulation steps.\n"
                        "; [Physics] DecalSeconds=300: bullet holes stay that many seconds before they fade (the original: 5;\n"
                        ";   0 = the original). Up to 127 on one surface (was 50).\n"
                        "; HeavyWalk=1: with the minigun in hand 47 walks forward, back and sideways with C47's own slow heavy\n"
                        ";   walk, as the original game (0 = the 8-direction walk clips, as with any other weapon).\n"
                        "; HeavyDiagonal=1: with the minigun, W+A / W+D / S+A / S+D walk diagonally (hips into the step) at the\n"
                        ";   same slow pace (0 = the original: he walks forward and slides sideways).\n"
                        "[Turn]\nSteadyHead=0\nStayDown=1\n[Move]\nSprintModifier=1\nSprintBreaksDrag=10\nWalkDirections=1\nContractsSneak=1\nSneakLookAhead=1\nSlotRecalc=1\n"
                        "StrafeLeftClip=0\n"
                        "StrafeRightClip=3\n"
                        "StrafeLeftPace=100\n"
                        "StrafeRightPace=105\n"
                        "HeavyWalk=1\n"
                        "HeavyDiagonal=1\n"
                        "SneakFwdClip=1\n"
                        "SneakBackClip=1\n"
                        "SneakLeftClip=0\n"
                        "SneakRightClip=0\n"
                        "SneakFwdLeftClip=1\n"
                        "SneakFwdRightClip=1\n"
                        "SneakBackLeftClip=1\n"
                        "SneakBackRightClip=1\n"
                        "SneakPace=81\n"
                        "SideStep=0\nSideStepSpeed=110\nCrouchClipData=1\n"
                        "CrouchSpeed=85\n"
                        "CrouchSteps=1\n"
                        "CrouchLegs=1\n"
                        "SneakLegs=1\n"
                        "DisguiseNoSkip=1\nDisguiseFull=1\nDisguiseHold=50\n[Garrote]\nFreeCamera=1\nNoActionBreak=1\nPlayThrough=1\n"
                        "[Camera]\nUnlocked=1\nUnlockedMove=1\nUnlockedTurnSpeed=360\nFreeLook=1\nHeadFollow=1\nHeadFollowAngle=40\nBodyTurnSpeed=120\nHeadNeckLimit=60\nLookDownBody=1\nHeadPitch=1\nHeadPitchUp=30\nHeadPitchDown=40\nPickupHeadFollow=0\n[Physics]\nRagdollTime=1\nRagdollSmooth=1\nDecalSeconds=300\n")
            log("scripts/c47turn.asi (steady turning on the spot, sprint modifier, disguise can't be skipped, fibre-wire camera + no break-out, unlocked camera orbit)")
        else:
            log("  steady_turn: mod/assets/plugins/c47turn.asi missing (run tools/build_plugins.py)")
    if on("graphics_menu"):                              # Rust plugin (plugins/c47gfx): an honest Options > Graphics
        asi = os.path.join(ASSETS, "plugins", "c47gfx.asi")
        if os.path.exists(asi):
            os.makedirs(os.path.join(RELEASE, "scripts"), exist_ok=True)
            shutil.copy2(asi, os.path.join(RELEASE, "scripts", "c47gfx.asi"))
            # per-chapter colour grades (tools/grade/apply_picks.py -> mod/assets/grades/c<ch>.bmp): scripts/grades/
            gsrc = os.path.join(ASSETS, "grades"); gdst = os.path.join(RELEASE, "scripts", "grades")
            if os.path.isdir(gdst): shutil.rmtree(gdst)
            if os.path.isdir(gsrc): shutil.copytree(gsrc, gdst)
            glut = lambda ch: ("grades\\c%d.bmp" % ch) if os.path.exists(os.path.join(gsrc, "c%d.bmp" % ch)) else ""
            with open(os.path.join(RELEASE, "scripts", "c47gfx.ini"), "w", newline="\r\n") as f:
                f.write("; c47gfx (Remastered and Restored): window and screen settings. 1 = on, 0 = off.\n"
                        "; FocusFix=1: the game never pulls Windows focus or the mouse back while another program is in\n"
                        ";   front, lets go of the mouse when you switch away, and ignores keys / mouse until you come back.\n"
                        "; RunInBackground=1: keep playing and drawing while another program is in front, at most\n"
                        ";   BackgroundFps frames a second (30 = about 7 % of one CPU core; 0 = no limit).\n"
                        "; ConsoleScale: console text size (0 = by screen height: x2 at 1080p, x3 at 1440p; 1 = original).\n"
                        "; MSAA2D (in [Render]): 0 = the HUD, menus and laptop are drawn without MSAA (clean text edges); 1 = MSAA on them too.\n"
                        "; CloudSpeed (in [Render]): scrolling textures (the sky's clouds, water ...) as a percent of their original speed (50 = half, 100 = original).\n"
                        "; ScreenSway=1: the camera's gentle handheld sway (the \"screen shake\") at the same speed at any\n"
                        ";   frame rate (it ran faster the higher the frame rate); 0 = no sway at all.\n"
                        "; SwayStrength: its size, 0-100 % of the original (50 = half).\n"
                        "; DisplayMode: 0 = the game's own (exclusive fullscreen: the monitor changes to the game's resolution),\n"
                        ";   1 = borderless window (no display mode switch, the window centred on the monitor with a black\n"
                        ";   surround when it is smaller; alt-tab like any window). Takes effect at the next start.\n"
                        "; FullscreenFallback=1: when Windows refuses the switch to fullscreen, this run starts as a borderless window\n"
                        ";   instead of stopping with \"Unable to switch to fullscreen\". 0 = the message, as the original game.\n"
                        "; NoGhosting=1: a long level load never turns the window into Windows' \"Not responding\" copy (whose\n"
                        ";   click offers to close the game). 0 = Windows' default.\n"
                        "[Window]\nFocusFix=1\nRunInBackground=1\nBackgroundFps=30\nConsoleScale=0\nDisplayMode=0\n"
                        "NoGhosting=1\n"
                        "FullscreenFallback=0\n"
                        + "ScreenSway=%d\nSwayStrength=50\n" % on("camera_sway") +
                        "\n; Post-processing (OpenGL only; needs a graphics card with OpenGL 2.0). All 0 = original graphics.\n"
                        "; ColorGrade=1: a film-like colour grade (GradeStrength 0-200; above 100 pushes it further). LutFile: your own grade as a .bmp\n"
                        ";   LUT strip next to this file (e.g. LutFile=mylut.bmp; 1024x32 or 256x16, ReShade's LUT layout).\n"
                        "; FilmGrain=1: fine film grain (GrainStrength 0-100).\n"
                        "; Bloom=1: bright lights glow (BloomStrength 0-100; BloomThreshold 0-95 = how bright, in %).\n"
                        "; Antialias=1: smooths jagged edges (FXAA).\n"
                        "; AmbientOcclusion=1: soft shadows in corners and where things meet (AOStrength 0-100;\n"
                        ";   AORadius 10-400, bigger = wider shadows; AOContact 0-100 = extra darkness right where objects touch).\n"
                        ";   AODistance 0-500: metres at which the shadows have faded out (far-off AO only shimmers; 0 = no fade).\n"
                        "; FogFollowsGrade=1: in the jungle the distance fog turns greener as the colour grade gets stronger (0 = stock fog).\n"
                        ";   The HUD and menus are never changed by [Post].\n"
                        "; DepthHaze=1 (test): distant surfaces fade toward a cool grey-blue (HazeStrength 0-100; needs the post layer's FBO; the sky is left alone).\n"
                        "; Tonemap=1 (test): a soft highlight shoulder + gentle contrast curve (TonemapStrength 0-100). Both are opt-in looks, off in Original and Modern.\n"
                        "; CRT=0|1|2|3 (experiment, 0 = off): 1 Clean monitor (scanlines), 2 Arcade (scanlines + RGB mask + slight curve +\n"
                        ";   glow), 3 Old TV (more curve and glow). Antialias (FXAA) is skipped while it is on.\n"
                        "; CrtOnHud=1: the CRT look covers the HUD and the in-game overlays too (0 = under the HUD only).\n"
                        "; AlphaDepth=1: cut-out surfaces (hanging banners, fences) block what is behind them for AO / haze and\n"
                        ";   for each other (0 = the original renderer: they can look see-through with AO on).\n"
                        "; AlphaCoverage=1: with MSAA on, cut-out edges (tree leaves, banners, fences) are smoothed by the multisampling\n"
                        ";   instead of flipping whole pixels on and off as the view sways (0 = hard cut-out edges).\n"
                        "; Sharpen=1: a light sharpen after the edge smoothing (SharpenStrength 0-100). Vignette=1: darker corners\n"
                        ";   (VignetteStrength 0-100). LevelGrade=1: the built-in colour grade follows the chapter (Hong Kong, Rotterdam,\n"
                        ";   Budapest, Colombia, Sanitarium; needs ColorGrade=1 and the menu plugin).\n"
                        ";   LutFile0..LutFile5: the grade of each chapter as a LUT strip (0 Training, 1 Hong Kong, 2 Rotterdam,\n"
                        ";   3 Budapest, 4 Colombia, 5 Sanitarium; the grades folder holds the mod's own); empty = built-in.\n"
                        "; Preset: 0 = Original (the switches above decide), 1 = Modern (grade per chapter + smoothing + sharpen + vignette),\n"
                        ";   2 = Custom (set by the Options > Graphics > Post FX page when you change a single effect).\n"
                        "; FocusLook=1: while bullet time (Focus) runs the picture fades to a cool, drained look with a short trail\n"
                        ";   (1 Cool, 2 Drained: greyer, darker edges, zoom blur, 3 Dream: light tint, long trail; 0 = off).\n"
                        ";   FocusFadeMs: how long it fades in / out (milliseconds).\n"
                        "[Post]\nColorGrade=0\nGradeStrength=100\nLutFile=\nFilmGrain=0\nGrainStrength=30\n"
                        "FocusLook=1\n"
                        "FocusFadeMs=200\n"
                        "Bloom=0\n"
                        "BloomStrength=60\n"
                        "BloomThreshold=50\n"
                        "Antialias=0\n"
                        "AmbientOcclusion=0\nAOStrength=70\nAORadius=100\nAOContact=0\n"
                        "AODistance=40\n"
                        "FogFollowsGrade=1\n"
                        "Sharpen=0\nSharpenStrength=40\nVignette=0\nVignetteStrength=35\nLevelGrade=0\nPreset=0\n"
                        "DepthHaze=0\nHazeStrength=50\nTonemap=0\nTonemapStrength=50\nCRT=0\nCrtOnHud=1\nAlphaDepth=1\nAlphaCoverage=1\n"
                        + "LutFile0=%s\n" % glut(0)
                        + "LutFile1=%s\n" % glut(1)
                        + "LutFile2=%s\n" % glut(2)
                        + "LutFile3=%s\n" % glut(3)
                        + "LutFile4=%s\n" % glut(4)
                        + "LutFile5=%s\n" % glut(5) +
                        "\n; Rendering (OpenGL only). TextureReplace=1: textures found as <name>.png in TextureFolder (next to this file)\n"
                        ";   replace the game's own, at any power-of-two size (upscaled textures); the originals are used for the rest.\n"
                        "; BetterDepth=1: ask for a 24-bit depth + stencil pixel format when the driver has one (cleaner ambient occlusion).\n"
                        "; TextureLog=1: write c47gfx_textures.log (every texture the game loads, replaced or not).\n"
                        "; SoftTextures=name,name: textures whose name contains one of these words are blurred a little when loaded\n"
                        ";   (SoftRadius 1-4 texels); meant for the character shadows. Empty = off.\n"
                        "; TextureFilter=1: replaced textures get trilinear mip-mapping + Aniso (1-16, default 8) anisotropic filtering\n"
                        ";   (stops shimmer on sharp high-resolution textures at a distance); 0 = the engine's own filtering.\n"
                        "; MSAA=2/4/8: real multisample edge smoothing (needs a restart; the driver's closest supported level is used;\n"
                        ";   0 = off). It also picks a 24-bit depth + stencil format. Costs speed on slow cards.\n"
                        + "; TextureFilterAll=1: trilinear + anisotropy on EVERY world texture (feature texture_filter_all).\n"
                        + "; TextureCache=1: each replacement PNG is decoded once and its pixels kept in TextureFolder\\cache\\*.c47t\n"
                        + ";   (re-made when the PNG changes); later level loads read those instead (5-7 s faster per load). 0 = decode every time.\n"
                        + "[Render]\nTextureCache=1\n"
                        + "TextureReplace=%d\nTextureFolder=textures\nTextureLog=0\nBetterDepth=%d\nMSAA=0\nSoftTextures=\nSoftRadius=2\nTextureFilter=1\nTextureFilterAll=%d\nAniso=8\nCloudSpeed=50\n" % (on("hd_textures") or F.get("squid_head", False) is True, 1 if on("stencil_shadows") else 0, 1 if on("texture_filter_all") else 0)
                        + "MSAA2D=0\n"
                        + "\n; Rasteriser table (rast.rs; tasks/notes/graphics-research.md section 12). CharLight: how 47 and the guards (the CPU vertex-lit polygons) are lit:\n"
                        "; 0 = the game's own, 1 = soft (flatter, lifted shadows), 2 = bright, 3 = custom from CharAmbient (0-90 %% floor), CharGain (30-300 %%),\n"
                        "; CharSoften (0-100 %%: toward the polygon's mean), CharSaturation (0-200 %%). Probe=1 counts polygons per rasteriser key (dev only).\n"
                        "; ShadowSoft=1 scales the vertex alpha of the projected character shadows (rasteriser key 0x2321) to ShadowAlpha %% (lighter shadows).\n"
                        "[Light]\nCharLight=%d\nCharAmbient=%d\nCharGain=100\nCharSoften=0\nCharSaturation=100\nProbe=0\nShadowSoft=0\nShadowAlpha=60\nShadowVolume=%d\nShadowVolumeAlpha=45\n"
                        % (3 if F.get("char_light", False) is True else 0, 15 if F.get("char_light", False) is True else 0, 1 if on("stencil_shadows") else 0))
            tex = os.path.join(ASSETS, "textures")           # tools/c47_textures.py fills it from the upscaled PNGs
            if on("hd_textures") and os.path.isdir(tex):
                import c47_tex_options                       # + fine_dirt, smooth_signs, sharp_theatre_walls
                for line in c47_tex_options.fill(tex, os.path.join(RELEASE, "scripts", "textures"), F): log("scripts/textures: " + line)
            elif on("hd_textures"):
                log("  hd_textures: mod/assets/textures missing (run tools/c47_textures.py)")
            if F.get("squid_head", False) is True:           # JOKE for a video, not for release (default off): 47's skin light blue
                import c47_squid_head
                c47_squid_head.write(os.path.join(RELEASE, "scripts", "textures"))
                log("scripts/textures/Hitman_Head_01.png: light-blue skin (squid_head joke; TextureReplace=1, OpenGL only)")
            log("scripts/c47gfx.asi + c47gfx.ini (graphics menu: all screen sizes, honest checkboxes, max-quality default,"
                " OpenGL recommended, restart question on top, DPI aware; no focus grab, run in background,"
                " bigger console text, camera sway half size + frame-rate independent (or off: camera_sway))")
        else:
            log("  graphics_menu: mod/assets/plugins/c47gfx.asi missing (run tools/build_plugins.py)")
    if on("ingame_graphics") or on("laptop_keys") or on("menu_keys") or on("first_person") or on("quick_items") or on("fast_forward") or on("first_shot_accuracy") or on("debris_gravity") or on("doors_stay_open") or on("water_walls") or on("suspicion") or on("detection_tuning") or on("noise_stance") or on("alert_levels") or on("notoriety") or on("rating") or on("second_wind") or on("midair_trophy") or on("playtest_debug"):     # Rust plugin (plugins/c47menu): menu + laptop tweaks
        asi = os.path.join(ASSETS, "plugins", "c47menu.asi")
        if os.path.exists(asi):
            os.makedirs(os.path.join(RELEASE, "scripts"), exist_ok=True)
            shutil.copy2(asi, os.path.join(RELEASE, "scripts", "c47menu.asi"))
            with open(os.path.join(RELEASE, "scripts", "c47menu.ini"), "w", newline="\r\n") as f:
                f.write("; Remastered and Restored menu tweaks (needs the Ultimate ASI Loader, e.g. from the widescreen fix)\n"
                        "; InGameGraphics=1: Options > Graphics also works during a mission (light settings apply and are\n"
                        ";   saved; resolution, colour depth and display driver still change from the main menu only).\n"
                        "; LaptopKeys=1: on the laptop Backspace = the back button, Esc = the power button (start the mission),\n"
                        ";   both clicked like the mouse does (with their sounds); the mouse wheel zooms the map.\n"
                        "; MenuKeys=1: arrow keys move between the buttons of any menu / laptop screen, Enter clicks.\n"
                        "; CameraHooks=1: 0 = the stock camera, for troubleshooting: no camera keys (F1 / F2 / F3 / V / H are the\n"
                        ";   game's own again), first person, free look, field of view, draw distance, scope wheel or keyhole.\n"
                        "; FirstPerson=1: F1 turns first person on / off (0 = F1 does nothing). The camera keys work either\n"
                        ";   way, in a mission (rebindable in Options > Mouse & Keyboard):\n"
                        ";   FirstPersonKey (112 = F1): first person on / off (back to the mode, distance, shoulder it left).\n"
                        ";   CameraModeKey (113 = F2): over the shoulder -> classic centred -> cinematic (the classic view,\n"
                        ";   A / D turn 47 - tank controls; the level's own trigger cameras where it has them).\n"
                        ";   ThirdPersonMode = 0 / 1 / 2 at start (1 = classic centred, the default). (F2 is the stock ShowStatus key: it no longer reaches the game.)\n"
                        ";   CameraUnlockKey (114 = F3): the unlocked camera on / off: the mouse orbits 47 (0 = off).\n"
                        ";   CameraDistanceKey (86 = V): close / medium / far (far: all of 47 with room around him);\n"
                        ";   CameraDistance = 0..2 at start. ShoulderSwapKey (72 = H): the other shoulder (ShoulderRight=1/0).\n"
                        ";   LaptopInventoryKey (73 = I): the laptop (the game's ShowLaptop key, which F1 was).\n"
                        ";   Shoulder*: the close shoulder view, cm behind / to the right / below; ShoulderDistances /\n"
                        ";   ShoulderOffsets: medium and far (0 = the close one's); CameraDistances: the classic views.\n"
                        ";   FirstPersonTurnSpeed: mouse left/right in first person, degrees per 100 mouse counts (8 = as\n"
                        ";   fast as PitchSpeed's up/down; the game's own rate was 3.2 at mouse speed 4; 0 = the game's).\n"
                        "; KeepMouseControl=1: the mouse always turns 47, in every view (the game's ToggleMouseControl key,\n"
                        ";   F1 in some key set-ups, could switch it off for good - it is restored from the save).\n"
                        "; CameraMode=1: the classic views are UNLOCKED (the mouse orbits the camera round 47; the keys walk\n"
                        ";   him the camera's way: W away, S towards it, A / D left / right). Needs c47turn.asi ([Camera] Unlocked=1).\n"
                        "; ScopeWheel=1: binoculars - a wheel notch up zooms in until the next notch, a notch down zooms out;\n"
                        ";   sniper scope - one zoom step per notch. W / S no longer zoom (ZoomUp / ZoomDown keys still do).\n"
                        "; ScopeMove=1: WASD keeps moving 47 while looking through the binoculars or the scope.\n"
                        "; BinoDistance=0: 1 = the binoculars add an \"m\" after their distance number (off: misplaced, playtest 041).\n"
                        ";   FirstPersonPitch=1: mouse up/down looks up/down in first person (shots follow);\n"
                        ";   PitchSpeed = degrees per 100 mouse counts; PitchMaxUp / PitchMaxDown = limits in degrees (60: further up\n"
                        ";   shows the inside of 47's head, further down skews the view when turning); PitchMaxLadderDown = the\n"
                        ";   down limit on a ladder (25: further swings the head through the ladder and the wall).\n"
                        ";   FirstPersonForward / FirstPersonDrop: camera cm ahead of / below the stock eye point\n"
                        ";   (less forward or drop can show the inside of 47's head while he walks).\n"
                        "; CinematicCursor=1 (test, off): in the cinematic camera mode (F2) the mouse is a free cursor, 47 keeps facing and his\n"
                        ";   shots go where the cursor points (Options > Mouse & Keyboard > More settings: Cinematic cursor aim).\n"
                        ";   First person is playtest 006's again (owner, 013): the eye on the game's own smooth camera, stock view width.\n"
                        ";   FirstPersonBack=0: eye cm further back (the reload animation shows up close with e.g. 5).\n"
                        ";   FirstPersonAnchor=0: 1 = the eye rides on 47 himself (the game's camera trails him by 25-50 cm walking, up to\n"
                        ";   1 m running: in his head when sprinting), smoothed by FirstPersonSmooth=2: the eye moves with the game's camera\n"
                        ";   and eases onto 47 over FirstPersonSmoothMs (1 = the older filter on his position, 0 = raw position).\n"
                        ";   FirstPersonLadderBack=25: on a ladder the first-person eye sits this many cm further back from the rungs.\n"
                        ";   FirstPersonLadderThirdPerson=0: 1 = switch to third person while on a ladder.\n"
                        ";   FirstPersonThirdPerson=0: 1 = third person during a pickup (ThirdPersonPickupMs).\n"
                        ";   FirstPersonAlwaysAim=1: in first person 47 holds a gun in the aim pose (0 = only after a shot).\n"
                        ";   FirstPersonDraw=350: a gun drawn in first person comes up from below in that many ms (0 = in one\n"
                        ";   frame). Pressing fire finishes it at once, so it never delays a shot.\n"
                        ";   FirstPersonWireBack=35, FirstPersonWireDrop=-20: while the fibre wire is primed (fire held) the\n"
                        ";   first-person eye moves this many cm back and down (negative = up) so the hands and wire show.\n"
                        "; HolsterTwoHanded=0: Q / Holster on a rifle or other two-handed item does the game's own move (to the\n"
                        ";   left hand, right hand free: a design choice, rifles stay visible); 1 = put them away too.\n"
                        ";   FirstPersonDownForward=15: looking down, the eye slides back to this many cm ahead of 47 so\n"
                        ";   you see his arms and body below you (less than ~8 looks out from inside his chest).\n"
                        "; FireModeLabel=1: a gun that can fire auto (UZI, MP5, ...) shows its mode in its name in the weapon box,\n"
                        ";   e.g. UZI (auto) / UZI (semi-auto); X (the game's fire-mode key) switches it. 0 = the name only.\n"
                        "; DrawDistance=250: how far you see, in percent of each level's camera range (100 = the game's;\n"
                        ";   60 m in Hong Kong -> 150 m: far buildings fade into the fog instead of popping at a hard edge; owner 2026-12-07,\n"
                        ";   no frame-time cost measured at 250 or 300). The widescreen fix's own far plane (h47.ini\n"
                        ";   Draw_Distance, a fixed 82 m) is switched off so this one counts (playtest 022: far buildings popped when turning).\n"
                        ";   A level's line under [DrawDistance] wins, the player's under [DrawDistanceMine] most. DrawDistanceKeys=1: [ sees less far, ] further in the game,\n"
                        ";   50 to 400 %%, kept per level there (DrawDistanceLessKey / DrawDistanceMoreKey: virtual-key codes, 219 / 221 =\n"
                        ";   the two keys right of P on any keyboard; 0 = none; also in the game's key list).\n"
                        "; QuickItems=1: number keys pick items in a mission like the later Hitman games: 1 melee / fibre\n"
                        ";   wire, 2 pistols, 3 SMGs, 4 shotguns, 5 assault rifles, 6 sniper rifles, 0 everything else.\n"
                        ";   The item menu opens with that item highlighted (again = the next one of that kind); click\n"
                        ";   to take it (QuickTake=1: the key takes it at once). KeySquares=1: each row shows its number in a\n"
                        ";   small square on the left (OpenGL, needs Messages=1).\n"
                        ";   QuickNKey = Windows virtual key code (49 = '1' ... 54 = '6', 48 = '0'; 0 = off), QuickN = item\n"
                        ";   object names in order ('*' at the end = any name starting so, '-' = never, '?' = any item\n"
                        ";   no other key takes). WheelItems=1: the mouse wheel steps through the\n"
                        ";   items in a mission; click the left mouse button to take the highlighted one (pad: LB/RB,\n"
                        ";   then Fire). WheelTakeMs = take it by itself that many ms after the last notch (0 = off).\n"
                        "; FastForwardKey: hold it in a mission and time runs FastForwardSpeed times faster (Windows\n"
                        ";   virtual key code, 4 = the middle mouse button, 164 = Left Alt; 0 = off; speed 2-8).\n"
                        "; JumpKey (164 = Left Alt): hold it and 47 bends his knees, deeper the longer it is held (full in\n"
                        ";   about 1/4 s), let go and he jumps that high (the engine's own jump; Alt+Tab and Alt + another key\n"
                        ";   never jump; 0 = off). JumpPower: percent of the full jump (20-150, 100 = about 2.3 m up).\n"
                        "; NoAltBeep (1): Alt + a letter makes no Windows beep (the window has no menu for it; 0 = as stock).\n"
                        "; DragKey (66 = B): drag the nearest body in reach, press again to let go (B no longer opens the\n"
                        ";   laptop; I does). BulletTimeKey (70 = F): bullet time on / off, like Scroll Lock. DualKey (9 =\n"
                        ";   Tab): hold it in the item menu and pick two pistols to dual wield (Ctrl still works too).\n"
                        "; GradeToggleKey (118 = F7): colour grade on / off (Ctrl + it: LevelGrade, the chapter's own grade,\n"
                        ";   on / off). GradeStrengthKey (119 = F8): grade strength +10 %%, Shift + it: -10 %%, Ctrl + it: the\n"
                        ";   CRT filter experiment, next preset (off, Clean monitor, Arcade, Old TV). Debug keys for tuning\n"
                        ";   the look (c47gfx [Post]; strength 0-200 %%, above 100 pushes the grade further); not saved, the ini\n"
                        ";   values are back at the next start.\n"
                        ";   Windows virtual key codes, 0 = off.\n"
                        "; FirstShotAccurate=1: 47's first shot after FirstShotPauseMs (ms) without firing has no spread.\n"
                        "; Messages=1: short text on screen (\"Fast forward x4\" while held, a quick key with nothing of\n"
                        ";   its kind, the camera key picked). OpenGL display driver only.\n"
                        "; CheckpointSaveKey / CheckpointLoadKey (116 = F5 / 120 = F9; 0 = off): save a checkpoint in a\n"
                        ";   mission (47's spot, health, armour, disguise, items + spare ammo and who is dead where) and load it\n"
                        ";   (the mission restarts, start it from the laptop, then everything is put back; the gun's clip is full).\n"
                        ";   Living guards start their routines again. Saved in c47_checkpoint.bin (per mission). Needs LaptopKeys=1.\n"
                        "; CrouchKey (17 = Ctrl; 0 = off): HOLD to crouch-walk - separate from the stock sneak walk (Space).\n"
                        ";   Needs the crouch animations ported from your own Hitman: Contracts (no Contracts = the key does nothing).\n"
                        "; CrouchToggle=0: 1 = one press of the crouch key (or the controller's crouch button) toggles crouch on / off\n"
                        ";   instead of holding it. Also in the in-game Options (Mod & controller, 'Crouch key').\n"
                        "; CrouchSlotData=1: crouching also swaps the engine's measured foot data of each movement slot\n"
                        ";   (measured from the crouch clips once per mission). 0 = only the clip handles (as before).\n"
                        "; QuickRestartKey: press it twice in a mission to restart the mission (Windows virtual key\n"
                        ";   code, 122 = F11; 0 = off). Needs LaptopKeys=1. Shift+Esc (the game's own level restart) is off.\n"
                        "; MouseTurn=1: mouse button 4 / 5 (the side buttons) turn 47 left / right like the TurnLeft /\n"
                        ";   TurnRight keys of your Hitman.cfg (so 1 / 2 can go to weapons). 0 = off.\n"
                        "; FocusGraceMs=1500: a focus loss shorter than this (a screenshot tool: up to 60 s while it is in front)\n"
                        ";   does not reach the game, so its pause menu does not open. 0 = off.\n"
                        "; WaitAfterDeath=1: when 47 dies the game waits for you (Enter, Space, E, a click or the pad's A)\n"
                        ";   instead of going to the mission-failed laptop by itself after ~20 s. 0 = the game's own timer.\n"
                        "; DeathCamSecs=4: with WaitAfterDeath, the camera on 47's body runs this many seconds (Enter or a click ends\n"
                        ";   it sooner), then the respawn / mission-failed prompt shows. 0 = the game's own ~19 s.\n"
                        "; DeathCamNoSaveSecs=0: the same for a death that has no save to respawn at. 0 = the game's whole death scene.\n"
                        "; GameOverScreen=1: a death with no respawn (and C2_2's nuke) goes straight to the laptop's mission-failed\n"
                        ";   page, sped up (GameOverSpeed=200, percent; 100 = the game's own ~8 s), and GameOverReadMs after \"Failed\"\n"
                        ";   is written come the Load save / Restart mission buttons. 0 = wait on the body with a prompt.\n"
                        "; AirportMission=0: in airport mode, Budapest's scenes load C3_BudapestHotel\\Airport*.zip instead (work in\n"
                        ";   progress; AirportMissionActive=1 = airport mode from the start, for tests). 0 = off.\n"
                        "; DeathJingle=1: 47\'s death plays Sounds\\DeathJingle.wav (stops when the mission is left). 0 = off.\n"
                        "; NativeVersionText=1: the main menu shows VersionText bottom left (a real engine text object, the\n"
                        ";   menu's own font; 0 = off). VersionText comes from mod/VERSION at build time.\n"
                        "; PauseDifficulty=1: Esc in a mission (the Options page) shows 'Difficulty: ...'; a click changes it\n"
                        ";   at once (saves, suspicion, respawns) and in your profile. 0 = off.\n"
                        "; FieldOfView=100 / FirstPersonFov=100: the view angle in %% of each level's own (80..140, any renderer),\n"
                        ";   third person / first person. Options > Graphics 'FOV, third person' / 'FOV, first person' set them\n"
                        ";   (a click = +5 %%).\n"
                        "; NewGameRules=1: the new-game screen lists each difficulty's rules and has a Permadeath switch\n"
                        ";   (Tab, LB / RB or a click; kept in c47campaign.ini, its effect comes later).\n"
                        "; DifficultyFromProfile=1: each mission uses your profile's difficulty (saves, suspicion);\n"
                        ";   0 = the Difficulty value below.\n"
                        "; HoldContext=1: hold the action key (E) HoldContextMs (200) to open the context menu (the right\n"
                        ";   mouse button still does); the mouse wheel scrolls it, a left click chooses. A short E tap does\n"
                        ";   the default action as before.\n"
                        "; DamageMulAllRanges=1: weapon damage multipliers count at close range too (the game only\n"
                        ";   applied them beyond a weapon's NearRange - why the sniper / knife buffs did nothing).\n"
                        "; DebrisGravity=1: broken glass / bottles / vases keep falling at high frame rates (the engine\n"
                        ";   counted their settle time in frames: at 60+ fps pieces froze in mid-air).\n"
                        "; DoorsStayOpen=1: an open door stays open until someone closes it (the game shut most doors by\n"
                        ";   themselves a few seconds after 47 or a guard opened them). 0 = as the game.\n"
                        "; Drown=1: 47 drowns in deep water (the walls along quays, rivers and the sea are gone; the game\n"
                        ";   had no water, he fell through the world). 0 = he keeps falling.\n"
                        "; Subtitles=0: no subtitles at all (voices still play). 1 = as the game shows them.\n"
                        "; Suspicion=1: guards don't spot you in one frame - each one's suspicion fills while he sees you\n"
                        ";   do something suspicious, and he reacts when it is full (a yellow meter at the top of the screen).\n"
                        ";   Difficulty: 0 Easy (slower) / 1 Normal / 2 Professional (faster, no meter). SuspicionMeter=0 hides\n"
                        ";   the meter on any difficulty.\n"
                        "; MaxAnisotropy: texture sharpness at low angles when Options > Graphics > Anisotropic\n"
                        ";   filtering is ticked (the game itself only used 2; 16 = most cards' maximum; 0 = game's own).\n"
                        "; [Controller] Enabled=1: an Xbox-style (XInput) controller drives the menus and the laptop\n"
                        ";   (needs MenuKeys=1). Each action lists the buttons that do it,\n"
                        ";   comma-separated, empty = none: A B X Y LB RB LS RS Start View DpadUp DpadDown DpadLeft\n"
                        ";   DpadRight. Up/Down/Left/Right move between buttons, Accept clicks, Back = back (a laptop\n"
                        ";   page), Menu = the laptop's power button (elsewhere Esc), PageNext/PagePrev = PageDown/Up.\n"
                        ";   Stick=1: the left stick moves too (DeadZone 1000-30000). RepeatDelay / RepeatRate: ms before\n"
                        ";   a held direction repeats / between repeats.\n"
                        ";   Gameplay=1: in missions the controller plays (with Enabled=0 too) - left stick walk, right stick look, RT\n"
                        ";   fire, RB run (hold), LT half = sneak / full = crouch (LTSneakAt 1-254 / LTCrouchAt up to 255), A action,\n"
                        ";   X reload, B drop, LB tap = holster / hold = weapon wheel (HoldMs; WeaponWheel=1), D-pad\n"
                        ";   left/right = lean, D-pad up/down = step the context menu / item list, LS click = drag, View\n"
                        ";   tap = next camera zoom (close, medium, far, first person), View hold = unlocked camera, RS click\n"
                        ";   = camera side (left, right, centred), Start = Esc (pause), laptop = none (I key).\n"
                        ";   Every button: [ControllerMap] or Options > Controller\n"
                        ";   buttons. Keys follow your Hitman.cfg. RunAt (0 = off) = run by pushing the left stick past\n"
                        ";   this (0-32767). Rumble=1: a short buzz on every shot. Right stick: LookTurnDps / LookPitchDps\n"
                        ";   = degrees per second at full push (left-right / up-down), times LookSpeed / 50 (50 = as\n"
                        ";   given); RightDeadZone (1000-30000, round); LookCurve=2 squared (fine aim near the centre), 1 linear.\n"
                        "[Menu]\nInGameGraphics=%d\nLaptopKeys=%d\nLaptopSpace=%d\nMenuKeys=%d\nFirstPerson=%d\n"
                        "CameraHooks=1\n"
                        "FirstPersonForward=30\n"
                        "FirstPersonDrop=40\n"
                        "ShoulderDistance=110\n"
                        "ShoulderSide=35\n"
                        "ShoulderDrop=40\n"
                        "FirstPersonPitch=1\n"
                        "PitchSpeed=8\n"
                        "PitchMaxUp=60\n"
                        "PitchMaxDown=60\n"
                        "PitchMaxLadderDown=25\n"
                        "; Recoil=1: in first person each shot kicks the view up and a little sideways, by the kind of gun\n"
                        ";   (recoil.rs; RecoilDeg / 10 = degrees up for a pistol, x0.5 Easy, x1.5 Pro); in third person it\n"
                        ";   bumps the camera the same way.\n"
                        "Recoil=@RECOIL@\n"
                        "RecoilDeg=15\n"
                        "FirstPersonAnchor=0\n"
                        "FirstPersonSmooth=2\n"
                        "FirstPersonSmoothMs=150\n"
                        "FirstPersonBack=0\n"
                        "FirstPersonFov=100\n"
                        "FirstPersonLadderBack=25\n"
                        "FirstPersonLadderThirdPerson=0\n"
                        "FirstPersonThirdPerson=0\n"
                        "FirstPersonAlwaysAim=1\n"
                        "FirstPersonDraw=@FPDRAW@\n"
                        "FirstPersonWireBack=35\n"
                        "FirstPersonWireDrop=-20\n"
                        "; HolsterDirect=1: Q holsters through the game's own Holster call, without opening the item bar.\n"
                        "HolsterDirect=1\n"
                        "HolsterTwoHanded=0\n"
                        "CinematicCursor=0\n"
                        "FirstPersonDownForward=15\n"
                        "FireModeLabel=1\n"
                        "; FireModeClick=1: a click when X switches the gun's mode (Sounds\\FireModeClick.wav if present,\n"
                        ";   else a made one); FireModeClickVolume in percent.\n"
                        "FireModeClick=1\n"
                        "FireModeClickVolume=45\n"
                        "; FireModeToggleFix=1: X switches every time (stock dropped an X until a shot or a weapon change).\n"
                        "FireModeToggleFix=1\n"
                        "DrawDistance=%d\n"
                        "FirstPersonTurnSpeed=8\n"
                        "KeepMouseControl=1\n"
                        "FirstPersonKey=112\n"
                        "CameraModeKey=113\n"
                        "CameraUnlockKey=114\n"
                        "CameraDistanceKey=86\n"
                        "ShoulderSwapKey=72\n"
                        "LaptopInventoryKey=73\n"
                        "ThirdPersonMode=1\n"
                        "ShoulderRight=1\n"
                        "CameraMode=0\n"
                        "CameraDistances=150,260,420\n"
                        "; CameraGround=1: medium / far never dip under the pavement or into a kerb (camera.rs).\n"
                        "CameraGround=1\n"
                        "ShoulderDistances=0,200,380\n"
                        "ShoulderOffsets=0,42,48\n"
                        "CameraDistance=0\n"
                        "ScopeWheel=1\n"
                        "ScopeMove=1\n"
                        "BinoDistance=0\n"
                        "QuickItems=%d\n"
                        "QuickTake=0\n"
                        "KeySquares=1\n"
                        "Quick1Key=49\n"
                        "Quick1=CloseCombatPianoWire,CloseCombat*,Shuriken*\n"
                        "Quick2Key=50\n"
                        "Quick2=GunBeretta92Silenced,GunBeretta92_Silenced,GunHardBaller,-GunSawnOff*,Gun*\n"
                        "Quick3Key=51\n"
                        "Quick3=Sub*\n"
                        "Quick4Key=52\n"
                        "Quick4=GunSawnOff*,RifleFranchi*,RiflePersuader*\n"
                        "Quick5Key=53\n"
                        "Quick5=RifleM16*,RifleKala*,RifleM60*,RifleMinigun*,-RifleFranchi*,-RiflePersuader*,-RifleR93*,-RifleWalther*,-RifleBlowgun*,Rifle*\n"
                        "Quick6Key=54\n"
                        "Quick6=RifleR93*,RifleWalther*,RifleBlowgun*,SuitcaseSniper*\n"
                        "Quick7Key=48\n"
                        "Quick7=?\n"
                        "Quick8Key=57\n"
                        "Quick8=Binoculars*\n"
                        "WheelItems=1\n"
                        "WheelTakeMs=0\n"
                        "FastForwardKey=%d\n"
                        "FastForwardSpeed=4\n"
                        "JumpKey=%d\n"
                        "JumpPower=100\n"
                        "DrawDistanceKeys=%d\n"
                        "DrawDistanceLessKey=219\n"
                        "DrawDistanceMoreKey=221\n"
                        "DragKey=66\n"
                        "TakeClothesKey=84\n"
                        "BulletTimeKey=70\n"
                        "DualKey=9\n"
                        "GradeToggleKey=118\n"
                        "GradeStrengthKey=119\n"
                        "FirstShotAccurate=%d\n"
                        "FirstShotPauseMs=800\n"
                        "Messages=1\n"
                        "QuickRestartKey=122\n"
                        "CheckpointSaveKey=116\n"
                        "CheckpointLoadKey=120\n"
                        "CrouchKey=17\n"
                        "CrouchToggle=0\n"
                        "; DualReloadBoth=1: with two guns in hand (dual wield) the reload plays twice: right gun, then the left gun\n"
                        ";   (second reload only if the left clip is not full; stock: only the right hand's gun). 0 = stock.\n"
                        "DualReloadBoth=1\n"
                        "; DualKeepFiring=1: when one of two guns runs dry, keep firing the other; a click reloads when both are empty.\n"
                        "DualKeepFiring=1\n"
                        "CrouchSlotData=0\n"
                        "MouseTurn=1\n"
                        "HoldContext=1\n"
                        "HoldContextMs=200\n"
                        "KeyHints=1\n"
                        "OptionsRows=1\n"
                        "FocusGraceMs=1500\n"
                        "WaitAfterDeath=1\n"
                        "DeathCamSecs=4\n"
                        "DeathCamNoSaveSecs=0\n"
                        "GameOverScreen=1\nGameOverSpeed=200\nGameOverReadMs=1500\n"
                        "AirportMission=0\n"
                        "AirportMissionActive=0\n"
                        "DeathJingle=1\n"
                        "NewGameRules=1\n"
                        "NativeVersionText=1\n"
                        "; NativeKeys=1: the mod's keys are rows of the game's own key list (Options > Mouse & Keyboard), rebound\n"
                        ";   there the stock way and saved in Hitman.cfg (actions RR...); the key there wins over the ...Key\n"
                        ";   lines here (these stay the defaults). Its row 'Crouch key' = Hold / Toggle (CrouchToggle). 0 = off.\n"
                        "NativeKeys=1\n"
                        "; KeyPresets=1: that list's Load default buttons are 'WASD (recommended)' and 'IOI original' (the\n"
                        ";   game's own WSAD set), and the stock actions the mod replaces (binoculars, mouse control, turn\n"
                        ";   keys, laptop) leave the list. 0 = the stock rows and buttons.\n"
                        "KeyPresets=1\n"
                        "; PointerStart=1: the menu pointer starts over Start game on the main menu and over Ok in the profile\n"
                        ";   box (only the game's own pointer moves). 0 = off (off since 031: it moved the keyboard selection in menus).\n"
                        "PointerStart=0\n"
                        "PauseDifficulty=1\n"
                        "; PauseSaves=1: with saves on, a 'Save / Load' row under 'Exit to main menu' opens the save screen (F6)\n"
                        "PauseSaves=1\n"
                        "FieldOfView=100\n"
                        "VersionText=@VERSION@\n"
                        "DifficultyFromProfile=1\n"
                        "MaxAnisotropy=16\n"
                        "DamageMulAllRanges=1\n"
                        "; KnifeWeaponDamage=1: a knife stab = the knife's damage x body part, like a shot (the game: body part only = 6-7 stabs)\n"
                        "KnifeWeaponDamage=1\n"
                        "; CasingLifeMul=4: spent shell casings stay 4x as long (and 4x as many at once); 1 = as the game (max 12)\n"
                        "CasingLifeMul=4\n"
                        "DebrisGravity=%d\n"
                        "DoorsStayOpen=%d\n"
                        "Subtitles=1\n"
                        "Drown=%d\n"
                        "Suspicion=%d\n"
                        "; Lean=1: first person follows the game's own lean (LeanOutLeft / LeanOutRight in Hitman.cfg): the eye\n"
                        ";   moves LeanSide cm sideways, LeanDrop cm down and the view rolls LeanRoll degrees over LeanMs,\n"
                        ";   never into a wall. Actions Lean_Left / Lean_Right for the controller.\n"
                        "Lean=%d\n"
                        "LeanSide=30\n"
                        "LeanDrop=6\n"
                        "LeanRoll=8\n"
                        "LeanMs=180\n"
                        "LeanStepSide=55\n"
                        "; LeanWallCheck=1 (the Hitman 2 rule): no lean when a wall is within LeanWallDist cm on that side,\n"
                        ";   measured LeanWallHeight cm over 47's feet - he only leans out past a corner, the gun never through a wall.\n"
                        "LeanWallCheck=1\n"
                        "LeanWallDist=75\n"
                        "LeanWallHeight=120\n"
                        "Difficulty=1\n"
                        "SuspicionMeter=1\n"
                        "; LoadScreen=1: loading a save (F9 / the save screen / respawn) hides the mission restart behind a black\n"
                        ";   curtain with a spinning pistol and a quiet track (Sounds\\LoadScreen.wav, or LoadScreenTrack=path).\n"
                        "LoadScreen=1\n"
                        "; LoadBar=1: the load screen goes on with the game's red loading bar (bottom edge) after the level's\n"
                        ";   loading picture. 0 = off.\n"
                        "LoadBar=1\n"
                        "; LoadSpin=1: the load screen's spinning object is a pre-rendered turntable, a random one of\n"
                        ";   LoadScreen\\*.c47tt (LoadSpinDir=folder); LoadSpinMs = one turn in ms, LoadSpinSize = percent of the\n"
                        ";   screen height. 0 (or no file) = the old spinning pistol shape.\n"
                        "LoadSpin=1\n"
                        "LoadSpinMs=4000\n"
                        "LoadSpinSize=22\n"
                        "; Rating=1: mission statistics + the Silent Assassin circle (bottom left: green while you are a\n"
                        ";   Silent Assassin, red once lost - a non-target killed, a body found, a guard saw you, an alarm).\n"
                        ";   RatingCircle=0 hides the circle (the statistics still count); it stays on screen whatever the\n"
                        ";   HUD mode is. RatingScreen=1: a successful mission ends with the rating + statistics screen\n"
                        ";   (Enter goes on to the debriefing).\n"
                        "Rating=1\n"
                        "RatingCircle=1\n"
                        "RatingScreen=1\n"
                        "; StatsFont=1: the statistics in their own font, New Rocker (SIL Open Font License); 0 = Arial\n"
                        "StatsFont=1\n"
                        "; LiveTimer=1: the mission time live in game, top centre (Options: Live mission timer). LiveStats=1:\n"
                        ";   the rating's numbers (kills, headshots, shots, accuracy, spotted, alarms, bodies) under it.\n"
                        "LiveTimer=0\n"
                        "LiveStats=0\n"
                        "; PerfOverlay=1: performance readout top right (FPS, frame time, 1%% low, worst frame, hitches, aim\n"
                        ";   smoothness, a frame-time graph; Options > Graphics > Post FX & camera). PerfOverlayKey=80 (P) shows /\n"
                        ";   hides it in game (0 = no key). PerfLog=1: the same numbers once a second into Feedback\\perf_*.csv\n"
                        ";   (always written while the readout is shown).\n"
                        "PerfOverlay=0\n"
                        "PerfOverlayKey=%d\n"
                        "PerfLog=%d\n"
                        "; PlaytestDebug=1: playtest debug mode - F12 saves a snapshot (screenshot + state) to the Feedback folder,\n"
                        ";   Ctrl+Shift+F12 (OverlayKey=123, the F12 key; 0 = off) shows names / states above the characters, a session log is\n"
                        ";   written next to them.\n"
                        "PlaytestDebug=%d\n"
                        "; DataTrap=1 (only with PlaytestDebug=1): the session log names whoever overwrites the item type\n"
                        ";   table (the Jade Figurine crash); the write itself goes through. 0 = off.\n"
                        "DataTrap=1\n"
                        "; DataHeal=1 (every build): if the item type table or the name rItem is found overwritten (the Jade\n"
                        ";   Figurine crash), the mod puts the shipped bytes back within 30 ms. 0 = off.\n"
                        "DataHeal=1\n"
                        "SnapshotKey=123\n"
                        "OverlayKey=123\n"
                        "; OptionsRows=1: the stock Options screens show the mod's settings - Sound & Music: Subtitles;\n"
                        ";   Graphics: HUD size, HUD (auto-hide / always on), Centre dot; Mouse & Keyboard: Item keys (the\n"
                        ";   number keys, Drag body, Take clothes: click a slot, press a key). Changes apply and are saved at\n"
                        ";   once. Controller / keyboard: RB or Tab jumps onto these rows, LB or Tab back. Graphics > 'Post FX &\n"
                        ";   camera' and Mouse & Keyboard > 'More settings' open pages for c47gfx.ini / the gameplay switches.\n"
                        "; TakeClothesKey=84 (T): at a body, opens the context menu and takes the clothes; elsewhere the key\n"
                        ";   does what it did.\n"
                        "; [HUD] The game's own HUD is always up. HUDToggleKey=115 (F4) hides / shows the whole HUD in a\n"
                        ";   mission (0 = no key); each start begins with it shown. CenterDot=0 hides the centre dot.\n"
                        "[HUD]\nHUDToggleKey=115\nCenterDot=1\n"
                        "; [Saves] Enabled=1: save / load screen (SaveMenuKey, 117 = F6) in a mission (the game stands still\n"
                        ";   while it is up) - save the mission now, load any of its saves (the mission restarts behind a black\n"
                        ";   screen, then 47, his items, the dead and the living are put back). Saves per mission:\n"
                        ";   Difficulty 0 = Easy unlimited + an autosave every AutosaveMinutes, 1 = Normal 5, 2 =\n"
                        ";   Professional none. Files in the game folder, C47Saves\\ (with a thumbnail .bmp each).\n"
                        ";   F5 / F9 = the quicksave slot. Dead: Enter = respawn at the newest save (Easy unlimited,\n"
                        ";   Normal RespawnsNormal, Professional none). Members / TimeRebase / ExactStates: guards' script\n"
                        ";   variables, the scripts' clock and their exact state come back with a load (0 = off).\n"
                        "[Saves]\nEnabled=%d\nSaveMenuKey=117\nDifficulty=1\nAutosaveMinutes=5\nThumbEveryMs=2000\n"
                        "RespawnsNormal=5\n"
                        "Members=1\n"
                        "TimeRebase=1\n"
                        "ExactStates=1\n"
                        "IntMembers=1\n"
                        "PatrolResume=1\n"
                        "AutoBriefing=1\n"
                        "QuitLevelRestart=1\n"
                        "SavesRagdollPose=1\n"
                        "[Controller]\nEnabled=1\nStick=1\nDeadZone=8000\nRepeatDelay=400\nRepeatRate=120\nGameplay=1\nLookSpeed=50\nRunAt=0\nRumble=1\n"
                        "LookTurnDps=160\n"
                        "LookPitchDps=125\n"
                        "RightDeadZone=9830\n"
                        "LookCurve=2\n"
                        "Up=DpadUp\n"
                        "Down=DpadDown\n"
                        "Left=DpadLeft\n"
                        "Right=DpadRight\n"
                        "Accept=A\n"
                        "Back=B\n"
                        "Menu=Start\n"
                        "PageNext=RB\n"
                        "PagePrev=LB\n"
                        "%s"
                        % (on("ingame_graphics"), on("laptop_keys"), on("laptop_space") and on("laptop_keys"), on("menu_keys"), on("first_person"), DRAW_DEFAULT, on("quick_items"),
                           4 if on("fast_forward") else 0, 164 if on("jump") else 0, on("draw_distance_keys"), on("first_shot_accuracy"), on("debris_gravity"), on("doors_stay_open"), on("water_walls"), on("suspicion"), on("lean"),
                           80 if on("perf_readout") else 0, on("playtest_debug"), on("playtest_debug"), on("saves"), ("WeaponWheel=%d\n" % on("weapon_wheel")) + __import__("rating_targets").ini_text()
                           + ("[SecondWind]\n; a fatal gunshot in combat: time slows to TimeScalePercent, the screen fades red, Seconds to land Headshots on\n; NPCs; success = revived at ReviveHealth (once per mission), failure = dies. Enabled=0 by default.\nEnabled=%d\nSeconds=10\nHeadshots=3\nTimeScalePercent=25\nReviveHealth=40\nRedPercent=55\n" % on("second_wind"))
                           + ("[Cheats]\n; typed cheats in the mission laptop (cheats.rs; feature cheats)\nEnabled=%d\n" % on("cheats"))
                           + ("[Trophies]\n; MidairGrab: kill a guard and take his weapon before it lands (MidairMs = how long after it left his hand). Off by default.\nMidairGrab=%d\nMidairMs=900\n" % on("midair_trophy"))
                           + "[Syringe]\nEnabled=%d\nUses=2\nName=\n; TargetPolicy: 2 = everyone can be put to sleep, a shot finishes him (a target's objective waits for that\n; shot; needs the level scripts from build_mod, rr_sleep.py); 0 = refuse the syringe on targets; 1 = sedating a target counts as killing him\nTargetPolicy=2\n; SedateMs: how long after a hit the victim may take to go down (ms)\nSedateMs=10000\n" % on("syringe")
                           + "[Profiles]\n; player profiles = the game's own profile names (profiles.rs): data in C47Saves\\<name>\\, the profile\n"
                             "; list first at game start (PickAtStart), best times + time trophies on the rating screen. Enabled also when\n"
                             "; armory / notoriety are on (they store per profile; 028 shipped armory with no storage); PickAtStart only\n"
                             "; with the profiles switch\nEnabled=%d\nPickAtStart=%d\n"
                             "ListState=StateLoadGame\n" % (on("profiles") or on("armory") or on("notoriety"), on("profiles"))
                           + __import__("profile_trophies").ini_text()
                           + "[FightMusic]\n; fight / low-health music (c47menu fight_music.rs; feature fight_music): loops\n"
                             "; Sounds\\FightMusic.wav (the unused Mellow Fighting track, pre-rendered) while 47's health is below\n"
                             "; LowHealth percent of his most this life, or he was hit within HitSecs s (0 = low health only); stops\n"
                             "; StopSecs s after. Plays over the level music.\nEnabled=%d\nLowHealth=35\nHitSecs=0\nStopSecs=4\n" % on("fight_music")
                           + ("[Stungun]\n; the stun gun (stungun.rs): the nearest man within RangeCm and ConeDeg either side of 47's facing falls\n"
                              "; asleep like a syringe victim (WallCheck=1: not through a wall); needs [Syringe] Enabled=1 and TargetPolicy=2\n"
                              "Enabled=%d\n" % (on("stun_gun") and on("syringe") and bool(BIG_SCRIPTS))
                              + "RangeCm=300\n"
                              "ConeDeg=45\n"
                              "WallCheck=1\n")
                           + draw_distance_ini()
                           + ("[Coin]\n; the coin (coin.rs, tasks/notes/coin-shop.md): Key = virtual-key code (89 = Y). It leaves 47's hand the way\n"
                              "; the camera looks: a short press throws it NearCm far, held for HoldMs ThrowCm. Walls stop it. It is heard where\n"
                              "; it first touches a floor: characters within RadiusCm of that spot (guards: rr_coin.py)\nEnabled=%d\n" % on("coin")
                              + "Key=89\n"
                              "ThrowCm=1200\n"
                              "NearCm=500\n"
                              "HoldMs=800\n"
                              "RadiusCm=1500\n"
                              "; the flight: LiftDeg = how steeply it leaves the hand, FallCmS2 = gravity, in % of its speed: WallBounce = thrown\n"
                              "; back by a wall, FloorBounce = up again from a floor, FloorSlide = along it\n"
                              "LiftDeg=15\n"
                              "FallCmS2=981\n"
                              "WallBounce=50\n"
                              "FloorBounce=30\n"
                              "FloorSlide=20\n"
                              "; Shop=1: only with the coin bought in the laptop shop (once a mission, then as many throws as you like), for Price\n"
                              "; Visible=1: it is seen flying and clinks where it lands\n"
                              + "Shop=%d\n" % on("coin")
                              + "Price=25\n"
                              + "Visible=%d\n" % on("coin"))
                           + ("[Knives]\n; throwing knives (knives.rs, tasks/notes/throwing-knives.md). Player: Key (VK, 84 = T) with a knife in hand\n"
                              "; (NeedKnife=1) kills the character nearest 47's facing within RangeCm / ConeDeg after the flight (SpeedCmS).\n"
                              "; Enemy: a level script sets scene int RR_KnifeThrower = iRefThis; he throws every CadenceMs while 47 is\n"
                              "; EnemyMinCm..EnemyMaxCm away, Damage per hit, Count knives (-1 = endless), dodged by moving DodgeCm sideways\n"
                              "Enabled=%d\n" % on("knives")
                              + "Key=84\n"
                              "NeedKnife=1\n"
                              "RangeCm=1500\n"
                              "ConeDeg=10\n"
                              "SpeedCmS=2000\n"
                              "EnemyMinCm=150\n"
                              "EnemyMaxCm=1500\n"
                              "CadenceMs=1600\n"
                              "Damage=35\n"
                              "Count=6\n"
                              "DodgeCm=100\n"
                              "; LineOfSight=1: no throw through walls (the scene ray, mask LosMask); DieFallback=1: a victim the\n"
                              "; script event left standing dies by the engine's Die\n"
                              "LineOfSight=1\n"
                              "LosMask=2\n"
                              "DieFallback=1\n"
                              "; Visible=1: the thrown knife leaves 47's hand and lands at the victim (pick it up again);\n"
                              "; ThrowAnim=1: 47's knife swing plays at the throw; Sound=1: the throw sound (actors with a sound list)\n"
                              "Visible=1\n"
                              "ThrowAnim=1\n"
                              "Sound=1\n")
                           + ("[Disarm]\n; disarm by shooting (disarm.rs + rr_disarm.py, tasks/notes/disarm-pickup.md): Chance = percent of\n"
                              "; gun-arm hits on an armed character that make him drop his gun (LeftArm=1: the left arm counts too);\n"
                              "; he gets it back if it is within PickupCm of him when he crouches for it (and not more than DeepCm\n"
                              "; under his feet: a gun that fell into the water or off a ledge is gone)\n"
                              "Enabled=%d\n" % on("disarm")
                              + "Chance=100\n"
                              "LeftArm=0\n"
                              "PickupCm=250\n"
                              "DeepCm=250\n")
                           + ("[WallBlood]\n; blood on the wall behind a man who is shot (wall_blood.rs, tasks/notes/wall-blood.md): ReachCm = how\n"
                              "; far behind him the wall may be, Size = percent, Max = most marks at a time (8-256; the oldest goes first),\n"
                              "; Floor=1: with no wall near enough the blood lands on the floor behind him\n"
                              "Enabled=%d\n" % on("wall_blood")
                              + "ReachCm=250\n"
                              "Size=100\n"
                              "Max=96\n"
                              "Floor=1\n")
                           + ("[Throw]\n; Blood Money throwing (throw_any.rs, tasks/notes/bm-throw.md): hold Key (VK, 71 = G) to raise the item in hand,\n"
                              "; release to throw it MinCm..MaxCm ahead (full after ChargeMs); a tap under TapMs is the stock drop.\n"
                              "; WallBackCm: lands that far short of a wall. Anim=1: 47's knife-swing frames RaiseFrom..RaiseTo at RaisePct percent speed\n"
                              "Enabled=%d\n" % on("throw_any")
                              + "Key=71\n"
                              "TapMs=200\n"
                              "ChargeMs=800\n"
                              "MinCm=150\n"
                              "MaxCm=750\n"   # halved after playtest 019 (owner: too far by default)
                              "WallBackCm=60\n"
                              "LosMask=2\n"
                              "Anim=1\n"
                              "RaiseFrom=49\n"
                              "RaiseTo=57\n"
                              "RaisePct=25\n"
                              "; the raise starts once the key is held TapMs (a tap = the stock drop only). HoldPose=1: the raised arm\n"
                              "; stays while the key is held (its last HoldFrames frames replayed from HoldAfterMs after the raise).\n"
                              "HoldPose=1\n"
                              "HoldAfterMs=250\n"
                              "HoldFrames=1\n"
                              "; Pitch=1: the throw follows the camera's up/down look, LiftDeg above it (0 = always LiftDeg). The charge\n"
                              "; sets the speed that carries MinCm..MaxCm on flat ground at LiftDeg; looking up lobs it higher and further.\n"
                              "Pitch=1\n"
                              "LiftDeg=12\n"
                              "; a throw's drop 47 ignored (the item still in his hand) is sent again after DropRetryMs (0 = never)\n"
                              "DropRetryMs=1200\n"
                              "; hits: the first character within ArmCm of the throw line, up to ReachCm past the landing spot, after the\n"
                              "; flight (SpeedCmS). A knife within ChestCm of his middle kills (the engine knife kill, it stays at the body);\n"
                              "; further out = an arm, past LegPct percent of the throw = a leg: damage only. Other items: no damage.\n"
                              "SpeedCmS=2000\n"
                              "ReachCm=60\n"
                              "ArmCm=60\n"
                              "ChestCm=25\n"
                              "LegPct=80\n"
                              "; KnifeFlight=1 (playtest 019): a knife is not aimed at anyone; it flies the arc and hits the first\n"
                              "; character it passes within HitRadiusCm of: at HeadCm or higher = head, LegCm..HeadCm = torso (an arm\n"
                              "; when further than ChestCm from his middle), lower = a leg. Head / torso kill, limbs damage only.\n"
                              "KnifeFlight=1\n"
                              "HitRadiusCm=40\n"
                              "HeadRadiusCm=20\n"
                              "HeadCm=150\n"
                              "LegCm=90\n"
                              "; a chest kill the guard's script state swallowed (e.g. a latent wait): WakeIdle=1 puts the script in\n"
                              "; Being.Idle and sends the hit again (the engine's death: ragdoll, kill credit). Still alive after that,\n"
                              "; within DieMs: the Die native (death clip; no ragdoll or kill credit). 0 = never.\n"
                              "WakeIdle=1\n"
                              "DieMs=300\n"
                              "; noise: when it lands, everyone within NoiseCm hears it (the coin's sound type 21: an idle guard who can't\n"
                              "; see 47 walks over to look). 0 = silent.\n"
                              "NoiseCm=1500\n"
                              "; Sound=1: the landing / hit plays a 3D impact sound there (knife / gun = Impact_Metal, bottle = Impact_Glass_small,\n"
                              "; other items = Impact_Wood, a hit on a person = Impact_Flesh)\n"
                              "Sound=1\n"
                              "NoiseType=21\n"
                              "; one investigator per sound (coin and thrown items; tasks/notes/one-investigator.md): guards are told\n"
                              "; nearest first, the first idle one who can't see 47 walks over, the others only turn their heads to him\n"
                              "; for GlanceMs. OneInvestigator=0: told in object order, no head turn (the Guard.sdl claim still holds).\n"
                              "OneInvestigator=1\n"
                              "GlanceMs=4000\n"
                              "; secure the gun (secure_gun.rs + rr_secure.py): an idle guard with a gun of his own who sees a loose gun within\n"
                              "; SeeCm walks to it, carries it to the level's storage spot (else his post) and puts it there. Secure=0 = off.\n"
                              "; Off since playtest 018 (owner: guards crowd a gun but can't pick it up; revisit later).\n"
                              "Secure=0\n"
                              "SeeCm=800\n"
                              "SecPickupCm=200\n"
                              "CarryS=60\n"
                              "SecCoolS=20\n"
                              "SecWalkS=45\n")
                           + ("[Keyhole]\n; keyhole.rs (feature keyhole, owner 12-23): facing a closed door within ~1 m, Key (75 = K) puts the camera\n"
                              "; behind its keyhole: Fov degrees, the mouse looks round +-YawMax / +-PitchMax; the key again, a movement key,\n"
                              "; moving or dying ends it. Guards see and shoot 47 as always (owner 12-25), with no text about it. EndOnHurt=1: a hit\n"
                              "; ends it too; SpottedPercent=50: also a guard's suspicion rising that much. Past / Eye / Range / Side in cm.\n"
                              "Enabled=%d\n" % on("keyhole")
                              + "Key=75\n"
                              "Fov=40\n"
                              "YawMax=25\n"
                              "PitchMax=15\n"
                              "Past=30\n"
                              "Eye=107\n"
                              "Range=110\n"
                              "Side=160\n"
                              "Crouch=1\n"
                              "SpottedPercent=0\n"
                              "EndOnHurt=0\n")
                           + ("[Elevator]\n; elevator.rs (feature elevator_body_ride, tasks/notes/elevator-drag.md): a body 47 drags comes over the car's\n"
                              "; sill and rides the car with him (the panel press no longer drops it for good); no save while a car moves.\n"
                              "; Off until played.\n"
                              "BodyRide=%d\n" % on("elevator_body_ride")
                              + "; feature elevator_knife_exit (re-elevator.md plan A): a knife thrown out of a resting car's door flies out\n"
                              "; and lands outside (stock: it drops at his feet in the car). Needs throw_any. Off until played.\n"
                              "KnifeExit=%d\n" % on("elevator_knife_exit"))
                           + "[Noise]\n"
                             "; noise by stance (c47menu noise.rs; feature noise_stance). Radii in cm per difficulty (easy,normal,pro; one\n"
                             "; number = all): how far guards hear 47's footsteps (stock: 10 m whatever he does; Blood Money's walk 2 / 3 / 4 m,\n"
                             "; run x1.5, crouch silent), his loud shots (Shot; stock: no limit) and strangling / silenced shots (stock 7 m).\n"
                             "; Heard*: suspicion added to a guard who hears 47 (needs Suspicion=1), in thousandths of a full meter, at\n"
                             "; distance 0 (30 %% at the edge of the radius); FootstepGapMs: at most one footstep rise per guard per that.\n"
                             "Enabled=%d\nFootCrouch=0\nFootSneak=150\nFootWalk=200,300,400\nFootRun=300,450,600\nShot=2000,2500,3000\n"
                             "Strangle=500,700,900\nSilentShot=500,700,900\n"
                             "HeardFootstep=80\nHeardShot=1000\nHeardImpact=300\nHeardStrangle=600\nHeardSilentShot=500\nHeardDoor=0\n"
                             "FootstepGapMs=500\n" % on("noise_stance")
                           + "; footsteps behind a calm guard (footstep_turn.rs; feature footstep_turn): he stops for PauseMs, turns his whole\n"
                             "; body to the spot of the step at TurnSpeedDps degrees a second, looks LookMs, then goes back to what he did.\n"
                             "; The spot is fixed, he does not follow 47; a new step gives a new spot, at most one per AgainMs. Uses FootWalk\n"
                             "; and FootRun above for how near 47 must be (also with Enabled=0); sneaking and crouching make no turn.\n"
                             "FootstepTurn=%d\n" % on("footstep_turn")
                           + "; TurnSpeedDps=0: set by how fast 47 sneaks on this install, so that slipping round behind him is possible but tight\n"
                             "; (about 80 with the Contracts sneak, about 42 with the original one). Any other number is used as it is.\n"
                             "TurnSpeedDps=0\n"
                             "LookMs=2500\n"
                             "PauseMs=300\n"
                             "AgainMs=1000\n"
                             "; behind a calm guard (more than BehindDeg degrees off the way he faces) he notices 47 only within BehindCm\n"
                             "; (the game: 200 cm all round). FootstepTurnAll=1: also where nobody minds 47 (0 = hostile places only).\n"
                             "BehindCm=60\n"
                             "BehindDeg=110\n"
                             "FootstepTurnAll=0\n"
                           + "[Alert]\n"
                             "; alert levels (c47menu alert.rs + guard scripts rr_alert_levels.py; feature alert_levels): 0 calm, 1 on edge\n"
                             "; (bodies found / a disguise doubted / a shot heard), 2 alarm. LevelN* = the counts that raise it; LevelNCoolS =\n"
                             "; seconds without a new event before it drops one step (0 = never). Range cm / SpotMs: a guard who sees 47 in a\n"
                             "; disguise this close for this long sees through it (level 2 numbers only with Lockdown=1). Blown: an outfit a\n"
                             "; guard saw through stays known all mission. *Suspicion: x1000 on the suspicion meter's rise (needs Suspicion=1).\n"
                             "Enabled=%d\nLevel1Bodies=1\nLevel2Bodies=3\nLevel2Alarms=1\nLevel1HeardShots=1\nLevel2HeardShots=3\n"
                             "Level2CoolS=120\nLevel1CoolS=300\nLockdown=1\nLevel1Range=500\nLevel1SpotMs=4000\nLevel2Range=800\n"
                             "Level2SpotMs=1500\nBlownSpotMs=800\nBlowOnWitness=1\nLevel1Suspicion=1400\nLevel2Suspicion=2000\n"
                             "BlownSuspicion=3000\nMessages=1\n"
                             "; WitnessRange cm: a civilian who sees 47 with a gun out in a disguise this close reports him (witness_reports)\n"
                             "WitnessRange=1200\n" % on("alert_levels")
                                                      + "[Notoriety]\n"
                             "; notoriety carried between missions (c47menu notoriety.rs; feature notoriety; needs profiles): per profile and\n"
                             "; difficulty, 0..Max. A mission that ends well adds bodies x WBody + alarms x WAlarm + witnesses x WWitness +\n"
                             "; spotted x WSpotted + civilians killed x WCivKill + guards killed x WGuardKill - DecayPerMission; a Silent\n"
                             "; Assassin mission takes CleanDecay off. Next missions: suspicion rises x (1 + value x SusPerPoint / 1000);\n"
                             "; the alert level (alert_levels) starts at 1 from Level1At, at 2 from Level2At. Show=1: on the rating screen.\n"
                             "Enabled=%d\nWBody=10\nWAlarm=15\nWWitness=5\nWSpotted=3\nWCivKill=8\nWGuardKill=2\nCleanDecay=15\n"
                             "DecayPerMission=5\nMax=100\nSusPerPoint=5\nLevel1At=50\nLevel2At=90\nShow=1\n" % on("notoriety")
                           + "[Npc]\n"
                             "; NPC world collision (c47menu npc_collide.rs; feature npc_collision): characters are put back / slid along when a step\n"
                             "; would end inside solid scenery. Box half extents HalfX / HalfY / HalfZ cm centred BoxY cm above the feet; TeleportCm:\n"
                             "; a bigger step in one frame is a teleport and accepted; FarCm: not checked farther from 47.\n"
                             "; NpcDrawnWhereHeld=1: a guard whom a wall holds back is drawn there, not on through the wall; he may then stand still\n"
                             "; for up to 3 seconds. 0: as in playtest 042. Read when the game starts.\n"
                             "Collide=%d\nNpcDrawnWhereHeld=%d\n" % (on("npc_collision"), on("guards_drawn_where_held"))
                           + "[Hunt]\n"
                             "; hunting AI (c47menu hunt.rs + Guard.sdl rr_hunt_ai.py; feature hunt_ai): a guard who loses sight of 47 calls the\n"
                             "; characters within JoinCm (nearest first, at most Ask); up to Allies who already know 47 as the threat join, the\n"
                             "; first three via a flank point FlankCm left / right / behind his last known spot. Everyone searches around the\n"
                             "; spot (RadiusCm, growing) for SearchS s; 47 heard walking within SenseCm (running: RunSenseCm) moves the search there and adds\n"
                             "; time up to MaxS; 47 farther than LoseCm ends it within 6 s. ChaseDirect=1: where the pathfinder has no path\n"
                             "; (jungle, off the trails) they close in on straight runs instead of standing still; 1 = in the C4 jungle levels only (a\n"
                             "; straight run goes through walls), 2 = everywhere, 0 = nowhere.\n"
                             "Enabled=%d\n" % on("hunt_ai")
                           + "Allies=3\n"
                             "Ask=10\n"
                             "JoinCm=4000\n"
                             "FlankCm=1200\n"
                             "SearchS=30\n"
                             "MaxS=90\n"
                             "SenseCm=800\n"
                             "RunSenseCm=2000\n"
                             "LoseCm=5000\n"
                             "RadiusCm=600\n"
                             "ChaseDirect=1\n"
                           + "[Spotting]\n"
                             "; warning before a guard attacks on sight (c47menu spotting.rs; needs Suspicion=1; tasks/notes/detection-warning.md):\n"
                             "; a gun out, a body, or a hostile outfit (the jungle suit in C4) fills the guard's meter first; he attacks when it\n"
                             "; is full. Ms2m..Ms30m = ms to fill at that distance (walking, middle of his view, Normal); closer than InstantCm\n"
                             "; = at once. *Percent = x rate (100 = as is): running, crouched, sneak walk, standing still, the edge of his view,\n"
                             "; and per reason (Armed / Body / Suit). Enabled=0 = the old gates (a gun within [Detection] WeaponCm at once).\n"
                             "Enabled=1\n"
                             "InstantCm=150\n"
                             "Ms2m=300\n"
                             "Ms5m=900\n"
                             "Ms10m=1800\n"
                             "Ms20m=3500\n"
                             "Ms30m=6000\n"
                             "RunPercent=170\n"
                             "CrouchPercent=50\n"
                             "SneakPercent=70\n"
                             "StillPercent=80\n"
                             "PeripheryPercent=35\n"
                             "ArmedPercent=150\n"
                             "BodyPercent=250\n"
                             "SuitPercent=100\n"
                             "; outfits guards attack on sight (name prefixes); watchers who never do (the U'wa, C4_2's natives, pigs)\n"
                             "HostileSuits=Jungle\n"
                             "SpareWatchers=Tribe,Indian,Jaguar,Pig\n"
                             "; blending in (C5_1): in a patient's clothes (PatientSuits) the staff (PatientStaff) examine 47 (PatientWatched=1); within\n"
                             "; BlendCm of another calm living patient every rise is x BlendPercent (\"BLENDING IN\")\n"
                             "PatientSuits=Madman,Madchild,MadRun,CIA_Agent_Madman\n"
                             "PatientWatched=1\n"
                             "PatientStaff=SP_,Police SWAT\n"
                             "BlendCm=200\n"
                             "BlendPercent=30\n"
                             "; jungle camo (CamoSuits): still within CamoTreeCm of a tree x CamoStill, crouched (or sneak walk) within CamoLeafCm of\n"
                             "; undergrowth x CamoCrouch (percent); fades in over CamoFadeMs below CamoSpeed cm/s, gone when he moves or fires\n"
                             "CamoSuits=Jungle\n"
                             "CamoStill=15\n"
                             "CamoCrouch=25\n"
                             "CamoTreeCm=120\n"
                             "CamoLeafCm=150\n"
                             "CamoFadeMs=1000\n"
                             "CamoSpeed=40\n"
                             "CamoTrees=BigTree,TreeBig,Tree,ThinTree,SmallTree,FallenTree,TreeCluster\n"
                             "CamoLeaves=Leaves,Fern,Plant,ParaPlant,ParaSiteBush,Bush\n"
                             "CamoSkip=TreeTop,Tree_Top,TreeTops\n"
                             "; jungle sight (playtest 041): in these levels (level-code prefixes) a guard's meter only fills within JungleFarCm and\n"
                             "; the curve above is squeezed into that distance (its 30 m point lands there); 0 = off (tasks/notes/sw-jungle.md)\n"
                             "JungleLevels=C4_1\n"
                             "JungleFarCm=2000\n"
                           + __import__("rr_jungle_radio").ini_text(on("jungle_radio") and on("hunt_ai"), FRESH)
                           + "[Takedowns]\n; Contracts takedown clips per close kill (installer's takedown step; Knife=1 also the knife /\n"
                             "; cleaver - their victims keep the stock death clip)\nEnabled=%d\nKnife=0\n" % on("takedown_anims")
                           + "[Knife]\n; the knife stab (knife_aim.rs, tasks/notes/knife-aim.md): WalkStab=1 plays it on the upper body (RR_Stab_UB)\n"
                             "; while 47 keeps walking; AimStab=1 turns him to the camera at the start and while it plays\n"
                             "WalkStab=1\n"
                             "AimStab=1\n"
                             "; ReachCm: when the upper-body blade hits nobody, the living character on the aim line within 60 + ReachCm cm\n"
                             "; (and 35 cm of it) is stabbed instead - never through a wall (the full-body lunge the upper-body clip lacks)\n"
                             "ReachCm=30\n"
                           + __import__("detection_tuning").ini_text(on("detection_tuning"))))
            # the version shown on the main menu (native_ui.rs) comes from ONE place: mod/VERSION (e.g. "0.14"; packaged as data\VERSION)
            ini_p = os.path.join(RELEASE, "scripts", "c47menu.ini")
            ver = open(VERSION_FILE, encoding="ascii").read().strip() if os.path.exists(VERSION_FILE) else ""
            txt = open(ini_p, encoding="latin-1", newline="").read()
            open(ini_p, "w", encoding="latin-1", newline="").write(
                txt.replace("@VERSION@", ("Remastered and Restored v" + ver) if ver else "Remastered and Restored")
                .replace("@RECOIL@", "%d" % on("recoil")).replace("@FPDRAW@", "350" if on("first_person_draw") else "0")
                .replace("[Menu]\r\n", "[Menu]\r\n; the new Silverballer / SD rows in the laptop shop (shop_rows.rs; feature new_silverballers)\r\n"
                         "ShopSilverballers=%d\r\nDualBuy=%d\r\n" % (on("new_silverballers"), on("dual_pistols")), 1))
            log("  main menu version text: v%s (mod/VERSION)" % (ver or "?"))
            hunt_cells = __import__("rr_hunt_ai").ini_text(on("hunt_ai"), FRESH)   # [Hunt_<level>] walkable flank points: their own file next to
            if hunt_cells:                                                         # c47menu.ini (127 KB; hunt.rs load_cells reads scripts\c47hunt.ini)
                with open(os.path.join(RELEASE, "scripts", "c47hunt.ini"), "w", encoding="latin-1", newline="\r\n") as f:
                    f.write("; generated by build_mod (rr_hunt_ai.ini_text): walkable points of the levels for the hunt AI flank slots; not for editing\n" + hunt_cells)
                log("scripts/c47hunt.ini (hunt AI flank points)")
            if on("armory"):                           # Armory (armory.rs): weapons carried out of a mission unlock in later shops
                import armory_lists                    # [Armory] <mission tag> = the BUILT mission zip's weapon groups (the shop only
                txt = open(ini_p, encoding="latin-1", newline="").read()   # adds an unlocked weapon the mission can hand over)
                open(ini_p, "w", encoding="latin-1", newline="").write(txt.rstrip("\r\n") + "\r\n" + armory_lists.ini_text(RELEASE))
                log("  [Armory] Enabled=1 + weapon lists for %d missions" % armory_lists.LAST_COUNT)
            log("scripts/c47menu.asi + c47menu.ini (%s)" % ", ".join(
                n for n, k in (("in-game graphics", "ingame_graphics"), ("laptop keys", "laptop_keys"), ("menu keys", "menu_keys"), ("first person", "first_person"), ("quick items", "quick_items"), ("fast forward", "fast_forward")) if on(k)))
        else:
            log("  ingame_graphics / laptop_keys: mod/assets/plugins/c47menu.asi missing (run tools/build_plugins.py)")
    if on("leehong_voice") and voice_ready():
        import rr_voice
        n = rr_voice.pack_speech(FRESH, RELEASE)
        log("Sounds/Speech/English.idx + .bin: %d Lee Hong lines added" % n if n else "Sounds/Speech: Lee Hong lines already there or no source")
    if on("hear_bark"):                                  # after rr_voice: appends to the release's English.bin if it made one
        import rr_hear_bark
        n = rr_hear_bark.pack_speech(FRESH, RELEASE)
        log("Sounds/Speech/English.idx + .bin: %d hear-bark lines added" % n if n else "Sounds/Speech: hear-bark lines already there or no source (Blood Money audio)")
    if on("death_jingle") and voice_ready():
        import rr_voice
        jp = rr_voice.jingle_path()
        if jp:
            os.makedirs(os.path.join(RELEASE, "Sounds"), exist_ok=True)
            shutil.copy2(jp, os.path.join(RELEASE, "Sounds", "DeathJingle.wav")); log("Sounds/DeathJingle.wav (death jingle)")
    if on("fight_music"):                              # prototype: the pre-rendered Mellow Fighting (music-preview/, not in git)
        src = music_preview("Romania", "Mellow Fighting.wav")        # this checkout or the main one
        if os.path.exists(src):
            os.makedirs(os.path.join(RELEASE, "Sounds"), exist_ok=True)
            shutil.copy2(src, os.path.join(RELEASE, "Sounds", "FightMusic.wav")); log("Sounds/FightMusic.wav (fight music prototype)")
        else:
            log("  fight_music: music-preview/Romania/Mellow Fighting.wav missing (render the .sgt there) - no fight music")
    # owner 2026-12-10 (playtest 022): the load screen's spinning object = pre-rendered turntables (tools/blender_turntable.py
    # + tools/turntable_pack.py), one picked at random per load from LoadScreen\*.c47tt; shipped: the owner's Silverballer
    tt = os.path.join(ASSETS, "turntables")          # ASSETS: the installer points it at its own data copy
    if os.path.isdir(tt):
        os.makedirs(os.path.join(RELEASE, "LoadScreen"), exist_ok=True)
        for f in sorted(os.listdir(tt)):
            if f.lower().endswith(".c47tt"):
                shutil.copy2(os.path.join(tt, f), os.path.join(RELEASE, "LoadScreen", f)); log("LoadScreen/%s (load screen turntable)" % f)
    if on("load_theme"):                               # owner 2026-12-10: the main menu theme plays during a load, fades out as play starts
        src = music_preview("Main", "Main.wav")        # this checkout or the main one
        if os.path.exists(src):
            os.makedirs(os.path.join(RELEASE, "Sounds"), exist_ok=True)
            shutil.copy2(src, os.path.join(RELEASE, "Sounds", "LoadScreen.wav")); log("Sounds/LoadScreen.wav (the main menu theme for loads)")
        else:
            log("  load_theme: music-preview/Main/Main.wav missing (render Music/Main's .sgt there) - loads play no track")
    if on("attract_demos"):                            # the menu's demo playback: our own recordings, if any (rr_demos.py)
        import rr_demos
        rr_demos.ship(RELEASE, log)
    # drop files identical to fresh (nothing to ship)
    for d, ds, fs in os.walk(RELEASE):
        for f in fs:
            p = os.path.join(d, f); rel = os.path.relpath(p, RELEASE); fp = os.path.join(FRESH, rel)
            if os.path.exists(fp) and file_md5(fp) == file_md5(p): os.remove(p); log("  (identical to fresh, dropped) " + rel)
    with open(os.path.join(RELEASE, "BUILD_LOG.txt"), "w") as f: f.write("\n".join(LOG) + "\n")

    if not a.no_test_install:
        man = os.path.join(TEST, "_c47_build_manifest.json")
        if not os.path.isdir(TEST):
            log("copying fresh install -> " + TEST); shutil.copytree(FRESH, TEST)
        else:  # reset every file the previous build wrote back to fresh
            for rel in (json.load(open(man)) if os.path.exists(man) else []):
                p, fp = os.path.join(TEST, rel), os.path.join(FRESH, rel)
                if os.path.exists(fp): shutil.copy2(fp, p)
                elif os.path.exists(p): os.remove(p)
        written = []
        for root in (RELEASE, SETUP, TEST_SETUP):
            for d, ds, fs in os.walk(root):
                for f in fs:
                    if f == "BUILD_LOG.txt": continue
                    p = os.path.join(d, f); rel = os.path.relpath(p, root); dst = os.path.join(TEST, rel)
                    os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(p, dst); written.append(rel)
        cfg = os.path.join(TEST, "Hitman.cfg")             # what the installer does to the player's Hitman.cfg
        if on("sound_channels") and os.path.exists(cfg):
            t = open(cfg, encoding="latin-1").read(); t2 = sound_channels_cfg(t)
            if t2 != t: open(cfg, "w", encoding="latin-1", newline="").write(t2); written.append("Hitman.cfg")
        json.dump(sorted(set(written)), open(man, "w"), indent=0)
        log("test install ready: " + TEST)

if __name__ == "__main__":
    main()
