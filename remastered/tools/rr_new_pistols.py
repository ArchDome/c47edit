"""Remastered and Restored: the Silverballer and the Silverballer SD as NEW items next to the original Hardballer and
Beretta 92SD (owner, playtest 021: "add silverballer and silenced silverballer to the buy menu", "Keep my models";
feature `new_silverballers`, default off; tasks/notes/a2-buymenu.md).

Per level (mission or laptop) that has the stock item groups:
  1. clone_items: GunHardBaller -> GunSilverballer, GunBeretta92_Silenced -> GunSilverballerSD (c47spk clone_subtree:
     the whole item group with its states / models, as the last child of the same Items group; the clone's own
     LocaleID strings renamed). The engine finds an item by its group name; HitmanDlc's item table gets the two
     rows from c47menu shop_rows.rs ([Menu] ShopSilverballers=1).
  2. models: the loud clone gets the owner's final Silverballer GLBs (as build_mod's final_model), the SD clone the
     hand-made Silverballer SD parts of the c47edit donor (transplant with target_of).
  3. sounds: the owner's Silverballer sounds on the clones (rr_sd_sounds: SD shot / clip in / chamber / empty, loud
     shot); the original pistols keep the game's.
  4. laptops: StateEquipment's pistol mask |= 0x80 (GunSilverballer) | 0x20 (GunSilverballerSD), the bits shop_rows.rs
     gives the new rows.
Still missing (see the notes): locale names (/AllLevels/Items/LongNames|ShortNames/GunSilverballer*), inventory /
shop pictures. NOT game-verified yet (static only until game time).

python rr_new_pistols.py LEVEL.zip OUT.zip [REPEAT_DIR]
"""
import os, struct, sys, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import c47spk as S

CLONES = (("GunHardBaller", "GunSilverballer", 0x80), ("GunBeretta92_Silenced", "GunSilverballerSD", 0x20))
LOCALE = ((b"GunHardBaller", b"GunSilverballer", b"Silverballer"),           # build_mod patch_locale: (stock id, new id, name)
          (b"GunBeretta92_Silenced", b"GunSilverballerSD", b"Silverballer SD"))
PICS = {"GunSilverballer": "Weapons_Monitor_Silverballer", "GunSilverballerSD": "Weapons_Monitor_SilverballerSD"}
# the SD clone handles like the Silverballer (build_mod's silenced_stats for the old SD slot)
SD_STATS = (("ProjectilesPerMagazine", 7), ("DamageMul", 1.5), ("Precision(deg)", 0.6), ("NearRange(m)", 10.0))
# laptop (i) preview: the item table row names a hi-res clip group (shop_rows.rs gives the new rows these); the laptop
# gets a clone of the stock group under that name with the owner's model (rr_laptop_silverballer, retargeted)
HIRES_GROUPS = (("Hardballer_Hires", "Silverballer_Hires", "Hardballer_Hires/Hardballer_Hires"),
                ("Beretta92_Silenced_Hires", "SilverballerSD_Hires", "Beretta92_Silenced_Hires01/BerettaSilencedHires"))
PISTOL_MASK_INDEX = 4          # after "<end ZWINGROUP_StateEquipment>": money x3, close combat, PISTOLS, SMGs, ...
SD_PARTS = ["Items/GunBeretta92_Silenced/Beretta92Silenced", "Items/GunBeretta92_Silenced/Beretta92Silenced_Slide",
            "Items/GunBeretta92_Silenced/Beretta92Silenced_SlideMatPos_Activate"]
# The SD's model (playtest 030: "the Silverballer SD used the Beretta SD model" - the c47edit donor C1_3's
# GunBeretta92_Silenced is the hi-res Beretta 92SD, byte-identical to C1_4's): the owner's Silverballer.glb WITH its
# silencer + Silverballer Slide.glb, the loud Silverballer's own files. Those are modelled in the Hardballer objects'
# frame, so the SD clone's mesh objects take the Hardballer objects' position / rotation (header words 4 / 3) and
# the GLBs go on as on the loud clone: same grip in the hand, the same slide. The SD's own item properties, states
# and sounds stay. (SD part, its Hardballer twin) - the twin's suffix as in build_mod's SILVERBALLER_GLB.
SD_TWINS = (("Beretta92Silenced", "Hardballer"), ("Beretta92Silenced_Slide", "Hardballer_Slide"),
            ("Beretta92Silenced_SlideMatPos_Activate", "Hardballer_Slide_MatPos_Activate"),
            ("PosBox_CartridgeEject", "PosBox_CartridgeEject"))
# the muzzle boxes: the Hardballer's, moved forward along the barrel by the silencer's length (Silverballer.glb:
# the gun ends at z 27.96, the silencer at 43.96 - in the group that lands on the Beretta SD's own muzzle, x -28.2)
SD_MUZZLE = ("PosBox_MuzzleFlash", "PosBox_MuzzleSmoke", "PosBox_MuzzleExit", "PosBox_Light")
SILENCER_LEN = 16.0

def sd_frame(lv):
    """Give GunSilverballerSD's mesh parts and boxes the loud pistol's frame (GunHardBaller's object placement; see
    SD_TWINS). True if done (needs both groups in the level)."""
    import c47lvl as L
    sd, hb = item_group(lv, "GunSilverballerSD"), item_group(lv, "GunHardBaller")
    if sd is None or hb is None: return False
    def kid(g, name):
        k = [o for o in lv.objects if o.path == g.path + [g.name] and o.name == name]
        return k[0] if len(k) == 1 else None
    pairs = [(kid(sd, a), kid(hb, b)) for a, b in SD_TWINS]
    if not all(a and b for a, b in pairs): return False
    for a, b in pairs:
        hb_h = lv.header(b.hoff)
        L._set_hword(lv, a, 3, hb_h[3]); L._set_hword(lv, a, 4, hb_h[4])
        # word 1 = the PEXC extra chunk: on the slide parts the ZGEOM_MatPosAnim keys ("KEYS"), which hold the slide's
        # position in the group (the Beretta SD's: 16.13, 0.89, -0.51 vs the Hardballer's 15.79, -1.44, 0). With the
        # Beretta's keys the SD's slide jumped 2.3 up when fired and stayed there (owner playtest 035: "With the
        # silverballer SD the slide height position is too high"); take the Hardballer's keys with its placement.
        L._set_hword(lv, a, 1, hb_h[1])
    r = L.get_rot(lv, kid(hb, "Hardballer"))          # the barrel (local +z) in the group: row 2
    d = [SILENCER_LEN * r[2][k] for k in range(3)]
    sop = lv.root.find("SOPP").maindata
    for n in SD_MUZZLE:
        a, b = kid(sd, n), kid(hb, n)
        if a is None or b is None: continue
        hb_h = lv.header(b.hoff)
        p = struct.unpack_from("<3f", sop, hb_h[4])
        L._set_hword(lv, a, 3, hb_h[3]); L.set_pos(lv, a, [p[k] + d[k] for k in range(3)])
    return True

def sd_glb_jobs(glb_jobs):
    """build_mod's SILVERBALLER_GLB (Hardballer suffixes, the frame without its silencer) -> the SD clone's jobs:
    same files on the SD's parts, the silencer kept."""
    twin = {b: a for a, b in SD_TWINS}
    out = []
    for p, g, x in glb_jobs:
        head, name = p.rsplit("/", 1)
        if name in twin: out.append(("Items/GunSilverballerSD/" + twin[name], g, None))
    return out

def item_group(lv, name):
    g = [o for o in lv.objects if o.name == name and o.classname == "ZITEMGROUPWEAPON"]
    return g[0] if len(g) == 1 else None

def clone_items(lv):
    """Clone the stock item groups that are here and not cloned yet; returns the new names."""
    made = []
    for src, new, _ in CLONES:
        g = item_group(lv, src)
        if g is None or any(o.name == new for o in lv.objects): continue
        c = lv.clone_subtree(g, new)
        n = 0
        for e in c.dbl.entries:                       # LocaleID (and any other own-name string) -> the new name
            if isinstance(e[2], str) and e[2] == src: e[2] = new; n += 1
        lv.dirty.add(c); made.append(new)
    for src, new, _ in CLONES:                        # the item menu's row: a ZBUTTON per item (InventoryListItems)
        if new in made: clone_button(lv, src, new)
    return made

def clone_button(lv, src, new):
    """The item menu lists an item through its InventoryListItems ZBUTTON (ZWINGROUP_ZInvListItem: monitor picture
    ref, item name string, item group ref). Clone the stock item's button for the new item; True if made."""
    def link(o):                                      # (string entry index, ref entry index) after the class block
        es = o.dbl.entries
        for k in range(len(es) - 1):
            # entries: [type, flags, value]; case-blind: the Deagle's button says "GunDesertEagle" (group GunDeserteagle)
            if isinstance(es[k][2], str) and es[k][2].lower() == src.lower() and es[k + 1][0] == S.T_REF: return k, k + 1
        return None
    btn = [o for o in lv.objects if o.classname == "ZBUTTON" and o.path[-1:] == ["InventoryListItems"] and link(o)]
    if len(btn) != 1 or any(o.classname == "ZBUTTON" and o.name == new for o in lv.objects): return False
    pic_id = btn[0].dbl.entries[link(btn[0])[0] - 1][2]                  # the monitor picture ref, just before
    pic = next((o for o in lv.objects if o.id == pic_id), None)
    lv.clone_subtree(btn[0], new)
    pic_name = PICS.get(new)
    if pic is not None and pic_name and not any(o.name == pic_name for o in lv.objects):
        lv.clone_subtree(pic, pic_name)               # its own picture (the Squares data is in its own DBL copy)
    # ids shift with every insert: look everything up by name now
    c = [o for o in lv.objects if o.classname == "ZBUTTON" and o.name == new][0]
    k, r = link(c)
    c.dbl.entries[k][2] = new; c.dbl.entries[r][2] = item_group(lv, new).id
    p = [o for o in lv.objects if o.name == pic_name and o.classname == (pic.classname if pic else "")]
    if len(p) == 1: c.dbl.entries[k - 1][2] = p[0].id
    lv.dirty.add(c)
    return True

def set_picture(lv, name, png):
    """The owner's green icon on a monitor picture (as build_mod.replace_picture); True if set."""
    from PIL import Image
    from c47_icon_patch import encode_like
    objs = [o for o in lv.objects if o.classname in ("ZPICOBJ", "ZWINOBJ") and o.name == name]
    if len(objs) != 1 or not png or not os.path.exists(png): return False
    o = objs[0]; img = Image.open(png).convert("RGBA")
    if img.size != (o.get("PicSize[0]"), o.get("PicSize[1]")) or o.get("PictureFormat") != 2: return False
    o.set("Squares", encode_like(o.get("Squares"), img, o.get("Opacity"))); lv.dirty.add(o)
    return True

def laptop_mask(lv, bits):
    """StateEquipment's pistol mask |= bits (laptops only); True if changed."""
    for o in lv.objects:
        if o.name != "StateEquipment": continue
        names = [e[0] for e in o.props()]
        if "<end ZWINGROUP_StateEquipment>" not in names: continue
        k = names.index("<end ZWINGROUP_StateEquipment>") + 1 + PISTOL_MASK_INDEX
        old = o.dbl.entries[k][2]
        if not isinstance(old, int) or old | bits == old: return False
        o.dbl.entries[k][2] = old | bits; lv.dirty.add(o); return True
    return False

def preview_zip(path, donor, game_dir=None, sd_donor=None):
    """Laptops: clone the stock hi-res preview groups as Silverballer_Hires / SilverballerSD_Hires and put the owner's
    models in them (in place). Returns the number of previews made. donor: C1_3 with the loud Silverballer on its
    GunHardBaller parts; sd_donor: the same with the silencer kept (build_mod sd_preview_donor) - the SD preview
    takes ITS Hardballer parts, fitted into the Beretta SD hi-res box (the donor's own GunBeretta92_Silenced is the
    Beretta 92SD, playtest 030). Without sd_donor the SD preview is left out."""
    import rr_laptop_silverballer as L
    lv = S.Level(path); made = []
    for stock, new, _ in HIRES_GROUPS:
        if new == HIRES_GROUPS[1][1] and not sd_donor: continue
        g = [o for o in lv.objects if o.name == stock and o.classname == "ZGROUP" and o.path[-1:] == ["Weapons"]]
        if len(g) == 1 and not any(o.name == new for o in lv.objects):
            lv.clone_subtree(g[0], new); made.append(new)
    if not made: return 0
    lv.dirty.add(lv.objects[0]); tmp = path + ".pv.zip"; lv.save(tmp); shutil.move(tmp, path)
    n = 0
    (_, loud, lp), (_, sd, sp) = HIRES_GROUPS
    if loud in made:
        h = "%s/%s" % (loud, lp.split("/", 1)[1])
        if L.apply_zip(path, path, donor, game_dir, hires="Weapons/" + h, hires_slide="Weapons/" + h + "_Slide", silenced=False): n += 1
    if sd in made:
        h = "%s/%s" % (sd, sp)
        if L.apply_silenced(path, sd_donor, sd_hires=h, sd_hires_slide=h + "_Slide", frame=L.FRAME, slide=L.SLIDE): n += 1
    return n

def apply_zip(src, out, sd_donor=None, glb_jobs=None, repeat_dir=None, log=print, icons=None):
    """The whole chain for one level zip; returns a short note ('' = nothing to do). glb_jobs: build_mod's
    SILVERBALLER_GLB (paths under Items/GunHardBaller/, retargeted to the clone here)."""
    lv = S.Level(src)
    made = clone_items(lv)
    pics = 0
    for new, png in (icons or {}).items():
        if new in made and set_picture(lv, PICS[new], png): pics += 1
    is_laptop = "_laptop" in os.path.basename(src).lower()      # C5_1_LapTop.zip too (it got no shop bits before)
    sd_model = False
    if "GunSilverballerSD" in made:
        g = item_group(lv, "GunSilverballerSD")
        for k, v in SD_STATS: g.set(k, v)
        lv.dirty.add(g)
        sd_model = bool(glb_jobs) and not is_laptop and sd_frame(lv)
    bits = sum(b for s, n, b in CLONES if n in made or any(o.name == n for o in lv.objects))
    masked = laptop_mask(lv, bits) if is_laptop and bits else False
    if not made and not masked:
        if src != out: shutil.copy2(src, out)
        return ""
    lv.dirty.add(lv.objects[0])
    tmp = os.path.join(tempfile.gettempdir(), "c47_newpistols_%d.zip" % os.getpid())
    lv.save(tmp)
    notes = ["new items %s" % "+".join(made)] if made else []
    if masked: notes.append("shop bits %#x" % bits)
    if pics: notes.append("%d icons" % pics)
    if "GunSilverballerSD" in made: notes.append("SD stats")
    # models (laptops: none - the shop shows the hi-res preview groups, preview_zip). sd_donor (C1_3's hand-made
    # GunBeretta92_Silenced) is no longer used: it is the Beretta 92SD (playtest 030), see SD_TWINS.
    jobs = []
    if "GunSilverballer" in made and glb_jobs and not is_laptop:
        jobs += [(p.replace("Items/GunHardBaller/", "Items/GunSilverballer/"), g, x) for p, g, x in glb_jobs]
        notes.append("Silverballer model")
    if sd_model:
        jobs += sd_glb_jobs(glb_jobs); notes.append("SD model (Silverballer + silencer)")
    if jobs:
        import c47_glb
        t2 = tmp + ".glb.zip"
        c47_glb.apply(tmp, t2, jobs, log=lambda m: None)
        shutil.move(t2, tmp)
    if made and not is_laptop:
        import rr_sd_sounds as R
        if "GunSilverballerSD" in made and R.available():
            if R.apply_zip(tmp, repeat_dir, log=lambda m: None, gun="GunSilverballerSD"): notes.append("SD sounds")
        if "GunSilverballer" in made and R.available(R.LOUD_SOUNDS):
            if R.apply_zip(tmp, repeat_dir, log=lambda m: None, gun="GunSilverballer", sounds=R.LOUD_SOUNDS): notes.append("shot sound")
    shutil.move(tmp, out)
    return ", ".join(notes)

if __name__ == "__main__":
    if len(sys.argv) < 3: raise SystemExit(__doc__)
    print(apply_zip(sys.argv[1], sys.argv[2], repeat_dir=sys.argv[3] if len(sys.argv) > 3 else None) or "nothing to do")
