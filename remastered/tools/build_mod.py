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
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")
HANDMADE = os.path.join(C47, "mod", "handmade")
SETUP = os.path.join(C47, "mod", "setup")             # your preferred setup ("c47 best set up": widescreen fix etc.)
TEST_SETUP = os.path.join(C47, "mod", "test-setup")   # test install only: windowed Hitman.ini + your save
ASSETS = os.path.join(C47, "mod", "assets")
FEATURES = os.path.join(C47, "mod", "features.ini")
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
SILVERBALLER_PARTS = ["Items/GunHardBaller/Hardballer", "Items/GunHardBaller/Hardballer_Slide",
                      "Items/GunHardBaller/Hardballer_Slide_MatPos_Activate",
                      "Items/GunBeretta92_Silenced/Beretta92Silenced", "Items/GunBeretta92_Silenced/Beretta92Silenced_Slide",
                      "Items/GunBeretta92_Silenced/Beretta92Silenced_SlideMatPos_Activate"]
HANDMADE_SILVERBALLER = {"C0_1", "C1_1", "C1_2", "C1_3"}   # have it from c47edit; others get it transplanted
MODELS = os.path.join(ASSETS, "models")
SILVERBALLER_GLB = [("Items/GunHardBaller/Hardballer", os.path.join(MODELS, "Silverballer.glb"), "Silencer"),
                    ("Items/GunHardBaller/Hardballer_Slide", os.path.join(MODELS, "Silverballer Slide.glb"), None),
                    ("Items/GunHardBaller/Hardballer_Slide_MatPos_Activate", os.path.join(MODELS, "Silverballer Slide.glb"), None)]
KNIVES = ("CloseCombatKnifeKitchen", "CloseCombatKnifeMeatCleaver", "CloseCombatKnifeOyabun", "CloseCombatKnifePentagon")

F = {}
def on(key): return F.get(key, True) is True

def load_features(path):
    cp = configparser.ConfigParser(inline_comment_prefixes=(";",)); cp.read(path)
    out = {}
    for sec in cp.sections():
        for k, v in cp.items(sec):
            out[k] = v.strip() if k == "skip_levels" else v.strip().lower() in ("yes", "true", "1", "on")
    return out

LOG = []
def log(msg): LOG.append(msg); print(msg)

# ------------------------------------------------------------------ graphics
# Labels for scripts\c47gfx.asi's Options > Graphics screen: new keys in the locale's Laptop/Options/Display folder
# (the plugin points the screen at them), so without the plugin the original labels and meanings stay.
GFX_LOCALE = [("RRScreen", "Screen"), ("RRTexturesFull", "Uncompressed textures"),
              ("RRPaletteFull", "Full-colour textures"), ("RRLightMaps", "Detailed light maps"),
              ("RRTrilinear", "Trilinear filtering")]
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

def patch_level(src, dst, tag, from_handmade):
    notes = []
    sb = silverballer()
    has_sb = sb and from_handmade and tag in HANDMADE_SILVERBALLER
    if on("model_all_levels") and not has_sb:
        # one pistol set into every level: the Silverballer (+ SD), or the original hi-res Hardballer (+ Beretta 92SD)
        tmp = os.path.join(tempfile.gettempdir(), "c47_build_%s.zip" % tag); quiet = []
        if transplant(SILVERBALLER_DONOR if sb else HARDBALLER_DONOR, src, tmp, SILVERBALLER_PARTS, log=quiet.append,
                      skip_missing=True) is not None:
            src = tmp; has_sb = sb
            notes.append("%s model (%d parts)" % ("Silverballer" if sb else "hi-res Hardballer", sum(1 for q in quiet if "verts" in q)))
    if on("final_model") and has_sb:
        # the base without its slide + the slide as the moving part (the c47edit import's base kept a static slide)
        import c47_glb
        tmp = os.path.join(tempfile.gettempdir(), "c47_glb_%s.zip" % tag)
        c47_glb.apply(src, tmp, SILVERBALLER_GLB, log=lambda m: None)
        src = tmp; notes.append("final Silverballer model")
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
            # x15: knife ammo 3 x 15 = 45 vs 20 hitpoints. Playtest 006: with x4 (12) a kill took 6-7 stabs = ~3 a
            # stab, so stabs land on torso parts (factor 0.15-0.3), not the chest (0.6-1.2) -> x15: 6.75-13.5 a stab =
            # 2-3 stabs, a chest stab kills
            for o in weapons(lv, k): o.set("DamageMul", 15.0); notes.append(k.replace("CloseCombat", "") + " x15")
    if tag == "C1_4" and on("tzun_deagle"):
        deagle = [o for o in lv.objects if o.classname == "ZITEMGROUPWEAPON" and o.name == "GunDeserteagle"]
        for o in lv.objects:
            if o.name == "Ground" and o.path[:1] == ["Characters"] and o.path[-1:] == ["ZunTheBodyguard"] and deagle:
                o.set("Weapon", deagle[0].id); notes.append("Tzun Deagle")
    if tag == "C1_4" and on("skip_smith_cutscene"):     # Esc skips the free-the-agent cut sequence (MustFinish 0)
        import rr_skip_cutscene
        if rr_skip_cutscene.apply(lv): notes.append("skippable agent cutscene")
    if tag == "C1_4" and on("skip_lei_cutscenes"):      # Esc skips Lei Ling's ladder + goodbye sequences
        import rr_skip_cutscene
        if rr_skip_cutscene.apply(lv, rr_skip_cutscene.LEI) + rr_skip_cutscene.add_lei_refs(lv): notes.append("skippable Lei cutscenes")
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
    if lv.dirty: lv.save(dst)
    else: shutil.copy2(src, dst)
    if tag == "C1_4" and on("brothel_patdown"):        # the pimp (Skeleton 03) gets the guards' Frisk_Search clips
        import rr_frisk_anim
        n = rr_frisk_anim.apply_zip(dst, REPEAT_DIR or FRESH)
        if n: notes.append(n)
    if on("sd_sounds"):                                 # the silenced pistol: the owner's shot / reload / empty sounds
        import rr_sd_sounds
        d = os.path.join(ASSETS, "sounds", "sd")        # the installer's data/assets copy first
        if d not in rr_sd_sounds.SRC_DIRS: rr_sd_sounds.SRC_DIRS.insert(0, d)
        n = rr_sd_sounds.apply_zip(dst, REPEAT_DIR or FRESH)
        if n: notes.append(n)
    if on("loud_shot_sound"):                           # the loud Silverballer / Hardballer: the owner's unsilenced shot
        import rr_sd_sounds
        d = os.path.join(ASSETS, "sounds", "sd")
        if d not in rr_sd_sounds.SRC_DIRS: rr_sd_sounds.SRC_DIRS.insert(0, d)
        n = rr_sd_sounds.apply_zip(dst, REPEAT_DIR or FRESH, gun=rr_sd_sounds.LOUD_GUN, sounds=rr_sd_sounds.LOUD_SOUNDS)
        if n: notes.append("loud pistol shot (%s)" % n.split("(", 1)[-1].rstrip(")"))
    # scripts: the game runs precompiled scripts (PSCR); a script missing from PSCR is compiled from the zip's .sdl
    swap = {}
    zr = zipfile.ZipFile(dst)
    # hand-made C1_1-C1_3 carry another mod's script sources (renamed events, GuardDog, InitMod...) next to the
    # ORIGINAL precompiled code; anything recompiled must use the original sources, so put the fresh ones back
    restore = fresh_sources(tag, zr) if from_handmade else {}
    read = lambda n: swap[n] if n in swap else restore[n] if n in restore else zr.read(n)
    if restore: notes.append("original script sources x%d" % len(restore))
    if tag == "C1_4" and on("tzun_warnings"):          # restored cut dialog: replace Tzun's script
        swap["Scripts/C1_HongKong/C1_4_Zun.sdl"] = open(os.path.join(ASSETS, "scripts", "C1_4_Zun.sdl"), "rb").read()
        notes.append("Tzun warnings")
    if tag == "C1_4" and on("guard_escort"):           # WoA-style trespass warnings + escort out
        import rr_trespass
        out, _ = rr_trespass.patch(read); swap.update(out); notes.append("guard escort")
    if tag == "C1_4" and on("dinner_paths"):           # Tzun no longer walks through a pole to dinner (after tzun_warnings)
        import rr_dinner_paths
        swap.update(rr_dinner_paths.patch(read)); notes.append("dinner paths")
    if tag == "C1_4" and on("poison_cut_voice") and on("tzun_warnings"):   # the poisoned-soup cut sequence gets its cut lines
        import rr_poison_cut
        swap.update(rr_poison_cut.patch(read)); notes.append("poison cut voice")
    if tag == "C1_4" and on("leehong_voice") and voice_ready():   # Lee Hong taunts in a fight, shouts as he runs from Tzun's poisoning
        import rr_voice
        out = rr_voice.patch(read, zr.namelist())
        if out: swap.update(out); notes.append("Lee Hong voice")
    if tag == "C1_4" and on("waiter_chat"):            # the two waiters' cut gossip about the American in the basement
        import rr_waiter_chat
        swap.update(rr_waiter_chat.patch(read, zr.namelist())); notes.append("waiter chat")
    if tag == "C1_4" and on("smith_escape"):           # Agent Smith runs off before he disappears
        import rr_smith_escape
        swap.update(rr_smith_escape.patch(read)); notes.append("Smith escape")
    if tag == "C1_4" and on("skip_lei_cutscenes"):     # a skipped ladder sequence puts 47 and Lei on the ground
        import rr_skip_cutscene
        swap.update(rr_skip_cutscene.patch_lei(read))
    if tag == "C1_4" and on("door_guard_teeth") and on("guard_escort"):   # door guards act on their warning (HUD lines: guard_escort)
        import rr_door_guard
        swap.update(rr_door_guard.patch(read)); notes.append("door guard teeth")
    if tag == "C1_4" and on("brothel_patdown"):        # the pimp searches 47 at the brothel door (C1_3's patdown)
        import rr_patdown
        swap.update(rr_patdown.patch(read)); notes.append("brothel patdown")
    if tag == "C1_4" and on("disguise_enforcers"):     # WoA-style enforcers: Lee Hong's guards see through disguises
        import rr_enforcers
        swap.update(rr_enforcers.patch(read)); notes.append("enforcers")
    if on("free_speech_guards"):                       # guard warnings without the dialog cutscene
        import rr_free_speech
        want = set(n.lower() for n in rr_free_speech.TARGETS.get(tag, []))
        if not BIG_SCRIPTS: want -= TOO_BIG
        if tag == "C1_4" and on("tzun_warnings"): want.add("c1_4_zun.sdl")
        k = 0
        for n in zr.namelist():
            if os.path.basename(n).lower() in want:
                t, c = rr_free_speech.transform(read(n).decode("latin-1"), full=BIG_SCRIPTS)
                if c: swap[n] = t.encode("latin-1"); k += 1
        if k: notes.append("free speech x%d" % k)
    if on("guard_small_talk") and BIG_SCRIPTS:         # cut guard barks (Provocation / Repel / GoAway)
        import rr_small_talk
        out = rr_small_talk.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("small talk x%d" % len(out))
        if on("enforcers_all"):                        # WoA "colleagues": same-outfit guards see through disguises
            import rr_enforcers_all
            out2 = rr_enforcers_all.patch_texts({n: b.decode("latin-1") for n, b in out.items()})
            if out2: swap.update({n: t.encode("latin-1") for n, t in out2.items()}); notes.append("enforcers (all) x%d" % len(out2))
    if on("noise_lure") and BIG_SCRIPTS:               # silenced shot impacts lure idle guards over (WoA "coin")
        import rr_lure
        out = rr_lure.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("noise lure")
    if on("body_blame") and BIG_SCRIPTS:               # 47 found standing by a body gets the blame; known targets cool down
        import rr_body_blame
        out = rr_body_blame.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("body blame")
    if on("rating") and BIG_SCRIPTS:                   # mission statistics counters (scene ints RR_St*) for the rating system
        import rr_stats
        out = rr_stats.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("rating stats")
    if on("garrote_drag") and BIG_SCRIPTS:             # fibre-wire kill -> 47 drags the body at once
        import rr_garrote_drag
        out = rr_garrote_drag.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("garrote drag")
    if tag == "C2_1" and (on("ivan_lines") or on("ivan_body_reaction")):   # Ivan's cut lines / his dead-body reaction (typo)
        import rr_ivan
        out = rr_ivan.patch(read, zr.namelist(), lines=on("ivan_lines"), body=on("ivan_body_reaction"))
        if out: swap.update(out); notes.append("Ivan" + (" lines" if on("ivan_lines") else "") + (" body reaction" if on("ivan_body_reaction") else ""))
    if on("dialog_variants"):                          # unused alternative takes: dentist sauna chats, Professor's final line
        import rr_dialog_variants
        out = rr_dialog_variants.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("dialog variants")
    if on("clone_orders"):                             # C5_2: the Professor's orders to his clones (after dialog_variants)
        import rr_clone_orders
        out = rr_clone_orders.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("clone orders")
    if on("guard_curses") and BIG_SCRIPTS:             # C4: Colombian soldiers' cut Spanish curses as attack barks
        import rr_guard_curses
        out = rr_guard_curses.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("guard curses")
    if on("guard_chat") and on("guard_small_talk") and BIG_SCRIPTS:   # C4_1: soldiers' cut two-man banter (rides on small talk's hooks)
        import rr_guard_chat
        out = rr_guard_chat.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("guard chat x%d" % len(out))
    if on("intro_lines"):                              # C1_1 / C4_1: 47's cut mission-start monologue
        import rr_intro_lines
        out = rr_intro_lines.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("intro line")
    if on("small_lines"):                              # single cut lines: 47's soup quip, Lee Hong's dinner threat, "And stay out!", antidote
        import rr_small_lines
        out = rr_small_lines.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("small lines x%d" % len(out))
    if on("dog_lines"):                                # 47's cut lines to a guard dog going for him
        import rr_dog_lines
        out = rr_dog_lines.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("dog lines")
    if on("training_tips"):                            # C0_1: tips that explain the controls (tasks/notes/training-tips.md)
        import rr_training_tips
        out = rr_training_tips.patch(tag, read, zr.namelist())
        if out: swap.update(out); notes.append("training tips")
    if on("hitman_oneliners") and BIG_SCRIPTS:         # 47's cut combat one-liners (OnelineFight / OnelineAfterFight)
        import rr_hitman_oneliners
        out = rr_hitman_oneliners.patch(tag, read, zr.namelist(), pain=on("hitman_pain_voice"))
        if out: swap.update(out); notes.append("47 one-liners" + (" + pain" if on("hitman_pain_voice") else ""))
    if swap or restore: notes.append("recompiled %d scripts" % replace_scripts(dst, swap, zr, restore))
    else: zr.close()
    if tag == "C4_3" and on("fence_shortcut"):          # adds an object, so done last on the saved file
        tmp = dst + ".tmp"; os.replace(dst, tmp)
        c47_fence.apply(FENCE_MOD, tmp, dst, log=lambda m: None); os.remove(tmp); notes.append("fence shortcut")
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
    if on("graphics_menu"):
        anchor = b'<folder id="Display">'
        extra = b"".join(b'<resource id="%s">\n<string>%s</string>\n</resource>\n' % (k.encode(), v.encode()) for k, v in GFX_LOCALE)
        if x.count(anchor) == 1: edits.append((anchor, anchor + extra))
    if on("leehong_voice") and voice_ready():
        import rr_voice
        x2 = rr_voice.locale_xml(x)
        if x2: x = x2; restored = True; log("  locale: Lee Hong's voice lines")
    if on("training_tips"):
        import rr_training_tips
        x2 = rr_training_tips.locale_xml(x)
        if x2: x = x2; restored = True; log("  locale: training tips")
    for old, new in edits:
        n = x.count(old); x = x.replace(old, new); log("  locale: %d x %s" % (n, new.decode()[:60].replace(chr(10), " ")))
    if not edits and not restored: shutil.copy2(src, dst); return
    with zipfile.ZipFile(dst, "w") as zout:
        for info in zin.infolist():
            zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
            zout.writestr(zi, x if info.filename == "resources.xml" else zin.read(info.filename))

def patch_intro(src, dst):
    import c47_menu_logo
    log("  Intro.zip: " + c47_menu_logo.apply(src, dst, -360.0))

def is_mission(rel):
    b = os.path.basename(rel)
    return len(b) == 8 and b.endswith(".zip") and b[0] == "C" and b[1].isdigit() and b[2] == "_"

def is_laptop(rel): return os.path.basename(rel).lower().endswith("_laptop.zip")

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
    if on("laptop_hires_previews") or on("mercers_label") or on("silverballer_shop_model") or on("syringe"):   # laptops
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
        elif is_laptop(rel) and (on("laptop_hires_previews") or on("mercers_label") or on("silverballer_shop_model") or on("syringe")):
            added = add_hires(src, dst, FRESH, log=lambda m: None) if on("laptop_hires_previews") else None
            notes = ["hi-res previews: " + ", ".join(added)] if added else []
            if not added and (hm or on("mercers_label") or on("silverballer_shop_model") or on("syringe")): shutil.copy2(src, dst)
            if on("silverballer_shop_model") and silverballer():  # the shop's (i) Silverballer = the in-game model
                import rr_laptop_silverballer
                if rr_laptop_silverballer.apply_zip(dst, dst, preview_donor(), FRESH): notes.append("Silverballer preview model")
                else: notes.append("Silverballer preview: no Hardballer_Hires")
            if on("mercers_label"):
                import rr_laptop_mercers
                n = rr_laptop_mercers.apply_zip(dst, dst, FRESH)
                notes.append("money label MERCERS" if n else "money label: LaptopFrame_03 not found")
            if on("syringe"):                                    # the syringe in the shop where the laptop has the item
                import rr_syringe
                r = rr_syringe.shop_zip(dst, dst)
                if r == "set": notes.append("syringe in the shop")
            if notes or hm: log("%s [%s] %s" % (rel, base, ", ".join(notes) or "copied"))
        else:
            shutil.copy2(src, dst); log("%s [%s] copied" % (rel, base))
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
                        "; SteadyHead=1: when 47 turns on the spot he keeps his standing pose - no head and shoulder\n"
                        ";   rocking from the turn animation (0 = the original turn animation). While sneaking or crouching\n"
                        ";   he turns in his sneak / crouch pose (Contracts' turn animations when ported, see CrouchKey).\n"
                        "; SprintModifier=1: the run key works like modern Hitman - hold it with forward, back, left or right\n"
                        ";   (or a diagonal) to run that way; on its own it does nothing (0 = the original: run key alone\n"
                        ";   runs forward). With Contracts' run animations ported (as for crouch) 47 really runs backwards,\n"
                        ";   back-diagonally and straight sideways. Dragging a body always stays at dragging speed.\n"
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
                        "; [Camera] FreeLook=1: in the CLASSIC mode and in first person the mouse always turns the camera at\n"
                        ";   once - during animations, falls, actions and bullet time too - and 47 turns to face that way as\n"
                        ";   soon as he can (0 = the original: the camera only follows 47's body).\n"
                        "; [Physics] RagdollTime=1: falling bodies are simulated in game time - they fall the same at any frame\n"
                        ";   rate and in bullet time and come to rest on the ground, never frozen in mid-air (0 = the original:\n"
                        ";   tied to the frame rate). RagdollSmooth=1: they are drawn smoothly between simulation steps.\n"
                        "; [Physics] DecalSeconds=300: bullet holes stay that many seconds before they fade (the original: 5;\n"
                        ";   0 = the original). Up to 127 on one surface (was 50).\n"
                        "[Turn]\nSteadyHead=1\nStayDown=1\n[Move]\nSprintModifier=1\nDisguiseNoSkip=1\nDisguiseFull=1\nDisguiseHold=50\n[Garrote]\nFreeCamera=1\nNoActionBreak=1\nPlayThrough=1\n"
                        "[Camera]\nUnlocked=1\nFreeLook=1\n[Physics]\nRagdollTime=1\nRagdollSmooth=1\nDecalSeconds=300\n")
            log("scripts/c47turn.asi (steady turning on the spot, sprint modifier, disguise can't be skipped, fibre-wire camera + no break-out, unlocked camera orbit)")
        else:
            log("  steady_turn: mod/assets/plugins/c47turn.asi missing (run tools/build_plugins.py)")
    if on("graphics_menu"):                              # Rust plugin (plugins/c47gfx): an honest Options > Graphics
        asi = os.path.join(ASSETS, "plugins", "c47gfx.asi")
        if os.path.exists(asi):
            os.makedirs(os.path.join(RELEASE, "scripts"), exist_ok=True)
            shutil.copy2(asi, os.path.join(RELEASE, "scripts", "c47gfx.asi"))
            with open(os.path.join(RELEASE, "scripts", "c47gfx.ini"), "w", newline="\r\n") as f:
                f.write("; c47gfx (Remastered and Restored): window and screen settings. 1 = on, 0 = off.\n"
                        "; FocusFix=1: the game never pulls Windows focus or the mouse back while another program is in\n"
                        ";   front, lets go of the mouse when you switch away, and ignores keys / mouse until you come back.\n"
                        "; RunInBackground=1: keep playing and drawing while another program is in front, at most\n"
                        ";   BackgroundFps frames a second (30 = about 7 % of one CPU core; 0 = no limit).\n"
                        "; ConsoleScale: console text size (0 = by screen height: x2 at 1080p, x3 at 1440p; 1 = original).\n"
                        "; ScreenSway=1: the camera's gentle handheld sway (the \"screen shake\") at the same speed at any\n"
                        ";   frame rate (it ran faster the higher the frame rate); 0 = no sway at all.\n"
                        "; SwayStrength: its size, 0-100 % of the original (50 = half).\n"
                        "[Window]\nFocusFix=1\nRunInBackground=1\nBackgroundFps=30\nConsoleScale=0\n"
                        + "ScreenSway=%d\nSwayStrength=50\n" % on("camera_sway") +
                        "\n; Post-processing (OpenGL only; needs a graphics card with OpenGL 2.0). All 0 = original graphics.\n"
                        "; ColorGrade=1: a film-like colour grade (GradeStrength 0-100). LutFile: your own grade as a .bmp\n"
                        ";   LUT strip next to this file (e.g. LutFile=mylut.bmp; 1024x32 or 256x16, ReShade's LUT layout).\n"
                        "; FilmGrain=1: fine film grain (GrainStrength 0-100).\n"
                        "; Bloom=1: bright lights glow (BloomStrength 0-100; BloomThreshold 0-95 = how bright, in %).\n"
                        "; Antialias=1: smooths jagged edges (FXAA).\n"
                        "; AmbientOcclusion=1: soft shadows in corners and where things meet (AOStrength 0-100;\n"
                        ";   AORadius 10-400, bigger = wider shadows; AOContact 0-100 = extra darkness right where objects touch).\n"
                        ";   The HUD and menus are never changed by [Post].\n"
                        "; DepthHaze=1 (test): distant surfaces fade toward a cool grey-blue (HazeStrength 0-100; needs the post layer's FBO; the sky is left alone).\n"
                        "; Tonemap=1 (test): a soft highlight shoulder + gentle contrast curve (TonemapStrength 0-100). Both are opt-in looks, off in Original and Modern.\n"
                        "; Sharpen=1: a light sharpen after the edge smoothing (SharpenStrength 0-100). Vignette=1: darker corners\n"
                        ";   (VignetteStrength 0-100). LevelGrade=1: the built-in colour grade follows the chapter (Hong Kong, Rotterdam,\n"
                        ";   Budapest, Colombia, Sanitarium; needs ColorGrade=1 and the menu plugin).\n"
                        "; Preset: 0 = Original (the switches above decide), 1 = Modern (grade per chapter + smoothing + sharpen + vignette),\n"
                        ";   2 = Custom (set by the Options > Graphics > Post FX page when you change a single effect).\n"
                        "[Post]\nColorGrade=0\nGradeStrength=100\nLutFile=\nFilmGrain=0\nGrainStrength=30\n"
                        "Bloom=0\n"
                        "BloomStrength=60\n"
                        "BloomThreshold=50\n"
                        "Antialias=0\n"
                        "AmbientOcclusion=0\nAOStrength=70\nAORadius=100\nAOContact=0\n"
                        "Sharpen=0\nSharpenStrength=40\nVignette=0\nVignetteStrength=35\nLevelGrade=0\nPreset=0\n"
                        "DepthHaze=0\nHazeStrength=50\nTonemap=0\nTonemapStrength=50\n"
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
                        + "[Render]\nTextureReplace=%d\nTextureFolder=textures\nTextureLog=0\nBetterDepth=0\nMSAA=0\nSoftTextures=\nSoftRadius=2\nTextureFilter=1\nAniso=8\n" % on("hd_textures"))
            tex = os.path.join(ASSETS, "textures")           # tools/c47_textures.py fills it from the upscaled PNGs
            if on("hd_textures") and os.path.isdir(tex):
                dst = os.path.join(RELEASE, "scripts", "textures")
                os.makedirs(dst, exist_ok=True)
                n = 0
                for fn in os.listdir(tex):
                    if fn.lower().endswith(".png"): shutil.copy2(os.path.join(tex, fn), os.path.join(dst, fn)); n += 1
                log("scripts/textures: %d upscaled textures (hd_textures; the original textures stay as the fallback)" % n)
            elif on("hd_textures"):
                log("  hd_textures: mod/assets/textures missing (run tools/c47_textures.py)")
            log("scripts/c47gfx.asi + c47gfx.ini (graphics menu: all screen sizes, honest checkboxes, max-quality default,"
                " OpenGL recommended, restart question on top, DPI aware; no focus grab, run in background,"
                " bigger console text, camera sway half size + frame-rate independent (or off: camera_sway))")
        else:
            log("  graphics_menu: mod/assets/plugins/c47gfx.asi missing (run tools/build_plugins.py)")
    if on("ingame_graphics") or on("laptop_keys") or on("menu_keys") or on("first_person") or on("quick_items") or on("fast_forward") or on("first_shot_accuracy") or on("debris_gravity") or on("water_walls") or on("suspicion") or on("rating") or on("playtest_debug"):     # Rust plugin (plugins/c47menu): menu + laptop tweaks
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
                        "; FirstPerson=1: the camera keys in a mission (rebindable in Options > Mouse & Keyboard):\n"
                        ";   FirstPersonKey (112 = F1): first person on / off (back to the mode, distance, shoulder it left).\n"
                        ";   CameraModeKey (113 = F2): over the shoulder -> classic centred -> cinematic (the classic view,\n"
                        ";   A / D turn 47 - tank controls; the level's own trigger cameras where it has them).\n"
                        ";   ThirdPersonMode = 0 / 1 / 2 at start (1 = classic centred, the default). (F2 is the stock ShowStatus key: it no longer reaches the game.)\n"
                        ";   CameraDistanceKey (86 = V): close / medium / far (far: all of 47 with room around him);\n"
                        ";   CameraDistance = 0..2 at start. ShoulderSwapKey (72 = H): the other shoulder (ShoulderRight=1/0).\n"
                        ";   LaptopInventoryKey (73 = I): the laptop (the game's ShowLaptop key, which F1 was).\n"
                        ";   Shoulder*: the close shoulder view, cm behind / to the right / below; ShoulderDistances /\n"
                        ";   ShoulderOffsets: medium and far (0 = the close one's); CameraDistances: the classic views.\n"
                        ";   FirstPersonTurnSpeed: mouse left/right in first person, degrees per 100 mouse counts (8 = as\n"
                        ";   fast as PitchSpeed's up/down; the game's own rate was 3.2 at mouse speed 4; 0 = the game's).\n"
                        "; KeepMouseControl=1: the mouse always turns 47, in every view (the game's ToggleMouseControl key,\n"
                        ";   F1 in some key set-ups, could switch it off for good - it is restored from the save).\n"
                        "; CameraMode=1: the classic views are UNLOCKED (the mouse orbits the camera round 47; he turns to\n"
                        ";   the camera's way when he walks). Needs c47turn.asi ([Camera] Unlocked=1).\n"
                        "; ScopeWheel=1: binoculars - a wheel notch up zooms in until the next notch, a notch down zooms out;\n"
                        ";   sniper scope - one zoom step per notch. W / S no longer zoom (ZoomUp / ZoomDown keys still do).\n"
                        "; ScopeMove=1: WASD keeps moving 47 while looking through the binoculars or the scope.\n"
                        ";   FirstPersonPitch=1: mouse up/down looks up/down in first person (shots follow);\n"
                        ";   PitchSpeed = degrees per 100 mouse counts, PitchMax = limit in degrees.\n"
                        ";   FirstPersonForward / FirstPersonDrop: camera cm ahead of / below the stock eye point\n"
                        ";   (less forward or drop can show the inside of 47's head while he walks).\n"
                        ";   FirstPersonAnchor=1: the eye rides on 47 himself (the game's camera trails him by ~60 cm\n"
                        ";   while he walks or runs, which put the eye inside his head).\n"
                        ";   FirstPersonDownForward=15: looking down, the eye slides back to this many cm ahead of 47 so\n"
                        ";   you see his arms and body below you (less than ~8 looks out from inside his chest).\n"
                        "; FireModeLabel=1: (auto) / (semi-auto) above the weapon box for FireModeLabelMs after X (the\n"
                        ";   game's fire-mode key) or a weapon change, for guns that can fire auto (UZI, MP5, ...).\n"
                        "; DrawDistance=150: how far you see, in percent of each level's camera range (100 = the game's;\n"
                        ";   60 m in Hong Kong -> 90 m: distant buildings stop fading and popping down the street).\n"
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
                        ";   virtual key code, 164 = Left Alt; 0 = off; speed 2-8).\n"
                        "; DragKey (66 = B): drag the nearest body in reach, press again to let go (B no longer opens the\n"
                        ";   laptop; F1 does). BulletTimeKey (70 = F): bullet time on / off, like Scroll Lock. DualKey (9 =\n"
                        ";   Tab): hold it in the item menu and pick two pistols to dual wield (Ctrl still works too).\n"
                        ";   Windows virtual key codes, 0 = off.\n"
                        "; FirstShotAccurate=1: 47's first shot after FirstShotPauseMs (ms) without firing has no spread.\n"
                        "; Messages=1: short text on screen (\"Fast forward x4\" while held, a quick key with nothing of\n"
                        ";   its kind, the camera view V picked). OpenGL display driver only.\n"
                        "; CheckpointSaveKey / CheckpointLoadKey (116 = F5 / 120 = F9; 0 = off): save a checkpoint in a\n"
                        ";   mission (47's spot, health, armour, disguise, items + spare ammo and who is dead where) and load it\n"
                        ";   (the mission restarts, start it from the laptop, then everything is put back; the gun's clip is full).\n"
                        ";   Living guards start their routines again. Saved in c47_checkpoint.bin (per mission). Needs LaptopKeys=1.\n"
                        "; CrouchKey (17 = Ctrl; 0 = off): HOLD to crouch-walk - separate from the stock sneak walk (Space).\n"
                        ";   Needs the crouch animations ported from your own Hitman: Contracts (no Contracts = the key does nothing).\n"
                        "; QuickRestartKey: press it twice in a mission to restart the mission (Windows virtual key\n"
                        ";   code, 122 = F11; 0 = off). Needs LaptopKeys=1. Shift+Esc (the game's own level restart) is off.\n"
                        "; MouseTurn=1: mouse button 4 / 5 (the side buttons) turn 47 left / right like the TurnLeft /\n"
                        ";   TurnRight keys of your Hitman.cfg (so 1 / 2 can go to weapons). 0 = off.\n"
                        "; FocusGraceMs=1500: a focus loss shorter than this (a screenshot tool: up to 60 s while it is in front)\n"
                        ";   does not reach the game, so its pause menu does not open. 0 = off.\n"
                        "; WaitAfterDeath=1: when 47 dies the game waits for you (Enter, Space, E, a click or the pad's A)\n"
                        ";   instead of going to the mission-failed laptop by itself after ~20 s. 0 = the game's own timer.\n"
                        "; DeathJingle=1: 47\'s death plays Sounds\\DeathJingle.wav (stops when the mission is left). 0 = off.\n"
                        "; Respawns=0: respawns per mission by difficulty (RespawnsEasy -1 = unlimited / RespawnsNormal 5 / RespawnsPro 0;\n"
                        ";   Space on the death screen = 47 stands up again). Off: unfinished (a death after a respawn).\n"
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
                        ";   Stick=1: the left stick moves too (DeadZone 0-32767). RepeatDelay / RepeatRate: ms before\n"
                        ";   a held direction repeats / between repeats.\n"
                        ";   Gameplay=1: in missions the controller plays too - left stick walk, right stick look, RT\n"
                        ";   fire, RB run (hold), LT half = sneak / full = crouch (LTSneakAt / LTCrouchAt, 0-255), A action,\n"
                        ";   X reload, B drop, LB tap = holster / hold = weapon wheel (HoldMs; WeaponWheel=1), D-pad\n"
                        ";   left/right = lean, D-pad up/down = step the context menu / item list, LS click = drag, RS click\n"
                        ";   = camera, Start = Esc, View = laptop. Every button: [ControllerMap] or Options > Controller\n"
                        ";   buttons. Keys follow your Hitman.cfg. LookSpeed (50) = turn speed, RunAt (0 = off) = run by\n"
                        ";   pushing the stick fully. Rumble=1: a short buzz on every shot.\n"
                        "[Menu]\nInGameGraphics=%d\nLaptopKeys=%d\nMenuKeys=%d\nFirstPerson=%d\n"
                        "FirstPersonForward=30\n"
                        "FirstPersonDrop=40\n"
                        "ShoulderDistance=110\n"
                        "ShoulderSide=35\n"
                        "ShoulderDrop=40\n"
                        "FirstPersonPitch=1\n"
                        "PitchSpeed=8\n"
                        "PitchMax=75\n"
                        "FirstPersonAnchor=1\n"
                        "FirstPersonDownForward=15\n"
                        "FireModeLabel=1\n"
                        "FireModeLabelMs=3000\n"
                        "DrawDistance=150\n"
                        "FirstPersonTurnSpeed=8\n"
                        "KeepMouseControl=1\n"
                        "FirstPersonKey=112\n"
                        "CameraModeKey=113\n"
                        "CameraDistanceKey=86\n"
                        "ShoulderSwapKey=72\n"
                        "LaptopInventoryKey=73\n"
                        "ThirdPersonMode=1\n"
                        "ShoulderRight=1\n"
                        "CameraMode=0\n"
                        "CameraDistances=150,260,420\n"
                        "ShoulderDistances=0,200,380\n"
                        "ShoulderOffsets=0,42,48\n"
                        "CameraDistance=0\n"
                        "ScopeWheel=1\n"
                        "ScopeMove=1\n"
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
                        "WheelItems=1\n"
                        "WheelTakeMs=0\n"
                        "FastForwardKey=%d\n"
                        "FastForwardSpeed=4\n"
                        "DragKey=66\n"
                        "TakeClothesKey=84\n"
                        "BulletTimeKey=70\n"
                        "DualKey=9\n"
                        "FirstShotAccurate=%d\n"
                        "FirstShotPauseMs=800\n"
                        "Messages=1\n"
                        "QuickRestartKey=122\n"
                        "CheckpointSaveKey=116\n"
                        "CheckpointLoadKey=120\n"
                        "CrouchKey=17\n"
                        "MouseTurn=1\n"
                        "HoldContext=1\n"
                        "HoldContextMs=200\n"
                        "KeyHints=1\n"
                        "OptionsRows=1\n"
                        "FocusGraceMs=1500\n"
                        "WaitAfterDeath=1\n"
                        "DeathJingle=1\n"
                        "NewGameRules=1\n"
                        "DifficultyFromProfile=1\n"
                        "Respawns=0\n"
                        "RespawnsEasy=-1\n"
                        "RespawnsNormal=5\n"
                        "RespawnsPro=0\n"
                        "MaxAnisotropy=16\n"
                        "DamageMulAllRanges=1\n"
                        "DebrisGravity=%d\n"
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
                        "Difficulty=1\n"
                        "SuspicionMeter=1\n"
                        "; Rating=1: mission statistics + the Silent Assassin circle (bottom left: green while you are a\n"
                        ";   Silent Assassin, red once lost - a non-target killed, a body found, a guard saw you, an alarm).\n"
                        ";   RatingCircle=0 hides the circle (the statistics still count); it stays on screen whatever the\n"
                        ";   HUD mode is. RatingScreen=1: a successful mission ends with the rating + statistics screen\n"
                        ";   (Enter goes on to the debriefing).\n"
                        "Rating=1\n"
                        "RatingCircle=1\n"
                        "RatingScreen=1\n"
                        "; PlaytestDebug=1: playtest debug mode - F12 saves a snapshot (screenshot + state) to the Feedback folder,\n"
                        ";   Ctrl+F12 shows names / states above the characters, a session log is written next to them.\n"
                        "PlaytestDebug=%d\n"
                        "SnapshotKey=123\n"
                        "; OptionsRows=1: the stock Options screens show the mod's settings - Sound & Music: Subtitles;\n"
                        ";   Graphics: HUD size, HUD (auto-hide / always on), Centre dot; Mouse & Keyboard: Item keys (the\n"
                        ";   number keys, Drag body, Take clothes: click a slot, press a key). Changes apply and are saved at\n"
                        ";   once. Controller / keyboard: RB or Tab jumps onto these rows, LB or Tab back. Graphics > 'Post FX &\n"
                        ";   camera' and Mouse & Keyboard > 'More settings' open pages for c47gfx.ini / the gameplay switches.\n"
                        "; TakeClothesKey=84 (T): at a body, opens the context menu and takes the clothes; elsewhere the key\n"
                        ";   does what it did.\n"
                        "; [HUD] HUDMode=1: the HUD hides itself - in a mission only the centre dot is on screen. The\n"
                        ";   health box shows while 47 is hurt or anyone fires, and CombatHoldMs (ms) after the last of it;\n"
                        ";   the weapon box shows while the item menu is open and WeaponHoldMs after 47 changes the item in\n"
                        ";   hand or fires. 0 = the game's own HUD, always up. CenterDot=0 hides the centre dot too.\n"
                        "[HUD]\nHUDMode=1\nCenterDot=1\nCombatHoldMs=6000\nWeaponHoldMs=3000\n"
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
                        "[Controller]\nEnabled=1\nStick=1\nDeadZone=8000\nRepeatDelay=400\nRepeatRate=120\nGameplay=1\nLookSpeed=50\nRunAt=0\nRumble=1\n"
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
                        % (on("ingame_graphics"), on("laptop_keys"), on("menu_keys"), on("first_person"), on("quick_items"),
                           164 if on("fast_forward") else 0, on("first_shot_accuracy"), on("debris_gravity"), on("water_walls"), on("suspicion"), on("lean"),
                           on("playtest_debug"), on("saves"), ("WeaponWheel=%d\n" % on("weapon_wheel")) + __import__("rating_targets").ini_text()
                           + "[Syringe]\nEnabled=%d\nUses=2\nName=\nTargetPolicy=0\n" % on("syringe")))
            log("scripts/c47menu.asi + c47menu.ini (%s)" % ", ".join(
                n for n, k in (("in-game graphics", "ingame_graphics"), ("laptop keys", "laptop_keys"), ("menu keys", "menu_keys"), ("first person", "first_person"), ("quick items", "quick_items"), ("fast forward", "fast_forward")) if on(k)))
        else:
            log("  ingame_graphics / laptop_keys: mod/assets/plugins/c47menu.asi missing (run tools/build_plugins.py)")
    if on("leehong_voice") and voice_ready():
        import rr_voice
        n = rr_voice.pack_speech(FRESH, RELEASE)
        log("Sounds/Speech/English.idx + .bin: %d Lee Hong lines added" % n if n else "Sounds/Speech: Lee Hong lines already there or no source")
    if on("death_jingle") and voice_ready():
        import rr_voice
        jp = rr_voice.jingle_path()
        if jp:
            os.makedirs(os.path.join(RELEASE, "Sounds"), exist_ok=True)
            shutil.copy2(jp, os.path.join(RELEASE, "Sounds", "DeathJingle.wav")); log("Sounds/DeathJingle.wav (death jingle)")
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
