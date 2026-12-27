"""Static test (no game): c47menu shop_rows.rs's assumptions about HitmanDlc's item / shop table hold for this install's
HitmanDlc.dlc (and the clean GOG one; Steam too when its copy is found).

  1. the table at 0x0feb63b0 starts with CloseCombatKnifePentagon and ends with an all-zero row (63 rows on GOG);
  2. every place in the file holding the table's start address is a HIGHLOW base relocation (shop_rows.rs finds the
     references through the relocation list: a reference outside it would keep reading the old table), and no
     relocated dword points INSIDE the table (all code indexes from the start);
  3. the rows the new ones copy (GunHardBaller, GunBeretta92_Silenced) exist, and the new pistol bits 0x80 / 0x20 are
     free in the pistol section; the new names are not in the table yet;
  4. the laptop shop's per-section loops stop on a row COUNT: the 25 `cmp eax, <rows>` (83 f8 nn) that shop_rows.rs
     raises sit 3..23 bytes before a start reference (24 section loops 0x0fd30c19..0x0fd312fd + 0x0fd31b7c).
  5. the coin's row (shop_rows.rs COIN, rr_coin_item.py): the compass it copies is there, "Coin" is not, its equipment
     bit 0x100 is free, and all rows together fit shop_rows.rs MAX_ROWS.
exit 0 = pass
"""
import os, re, struct, sys
import pefile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, TOOLS)
import headless

TABLE, ROW = 0x0feb63b0, 24
NEW = (("GunSilverballer", "GunHardBaller", 0x01020080), ("GunSilverballerSD", "GunBeretta92_Silenced", 0x01020020))

def check(path):
    pe = pefile.PE(path); base = pe.OPTIONAL_HEADER.ImageBase; img = pe.get_memory_mapped_image()
    rd = lambda va: struct.unpack_from("<I", img, va - base)[0]
    def cs(va):
        if not va: return ""
        o = va - base; return img[o:img.index(b"\0", o)].decode("latin-1")
    res = {}
    rows = []
    n = 0
    while rd(TABLE + n * ROW) or rd(TABLE + n * ROW + 4):
        rows.append((rd(TABLE + n * ROW), cs(rd(TABLE + n * ROW + 4)))); n += 1
        if n > 200: break
    res["table: Pentagon first, zero row after %d" % n] = bool(rows) and rows[0][1] == "CloseCombatKnifePentagon" and n < 200
    relocs = set()
    for blk in getattr(pe, "DIRECTORY_ENTRY_BASERELOC", []):
        for e in blk.entries:
            if e.type == 3: relocs.add(e.rva + base)
    raw = [base + m.start() for m in re.finditer(re.escape(struct.pack("<I", TABLE)), img)]
    to_start = [a for a in relocs if rd(a) == TABLE]
    inside = [a for a in relocs if TABLE < rd(a) < TABLE + (n + 1) * ROW]
    res["every start reference relocated (%d / %d)" % (len(set(raw) & relocs), len(raw))] = bool(raw) and set(raw) <= relocs
    res["%d relocated start refs, none inside" % len(to_start)] = len(to_start) > 10 and not inside
    counts = []
    for a in to_start:
        o = a - base
        for back in range(3, 24):
            if img[o - back] == 0x83 and img[o - back + 1] == 0xf8 and img[o - back + 2] == n: counts.append(a); break
    res["%d row-count compares (cmp eax, %d) before start refs" % (len(counts), n)] = len(counts) == 25
    names = {nm for _, nm in rows}
    pist = [f & 0xffff for f, _ in rows if f >> 16 == 0x0102]
    for new, like, flags in NEW:
        res["%s: copies %s, bit %#x free, name new" % (new, like, flags & 0xffff)] = (like in names and new not in names
                                                                                     and flags & 0xffff not in pist)
    # 5. the second copies (rr_second_pistols.SECOND = shop_rows.rs SECOND): their bits are free and unique, and each
    #    first copy is a stock row or one of the new ones
    import rr_second_pistols as P
    new_names = {n for n, _, _ in NEW}; used = set(pist) | {f & 0xffff for _, _, f in NEW}
    sb = [b2 for _, _, _, b2 in P.SECOND]
    res["%d second copies: bits free + unique, firsts known" % len(sb)] = (
        len(set(sb)) == len(sb) and not set(sb) & used and all(b < 0x10000 for b in sb)
        and all(s in names or s in new_names for s, _, _, _ in P.SECOND))
    import rr_coin_item as C
    equip = [f & 0xffff for f, _ in rows if f >> 16 == 0x0080]
    src = open(os.path.join(C47, "plugins", "c47menu", "src", "shop_rows.rs"), encoding="utf-8").read()
    most = int(re.search(r"const MAX_ROWS: usize = (\d+)", src).group(1))
    res["Coin: copies Compass, bit %#x free, name new" % C.BIT] = ("Compass" in names and C.ITEM not in names and C.BIT not in equip
        and 'b"Coin\\0", b"Compass\\0", 0x0080_%04x' % C.BIT in src)
    res["all rows fit (%d + %d of %d)" % (n, len(NEW) + len(sb) + 2, most)] = n + len(NEW) + len(sb) + 2 <= most
    print(os.path.basename(os.path.dirname(path)))
    for k, v in res.items(): print("  %-55s %s" % (k, "ok" if v else "FAIL"))
    return all(res.values())

def main():
    paths = [os.path.join(headless.GAME, "HitmanDlc.dlc"), os.path.join(C47, "Hitman Codename 47 GOG FRESH", "HitmanDlc.dlc")]
    for steam in (os.path.join(C47, "Hitman Codename 47 STEAM FRESH", "HitmanDlc.dlc"),
                  r"J:\GameDev\C47\Hitman Codename 47 STEAM FRESH\HitmanDlc.dlc"):    # worktrees: the main checkout's copy
        if os.path.exists(steam): paths.append(steam); break
    ok = all([check(p) for p in paths if os.path.exists(p)])
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
