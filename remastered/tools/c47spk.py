"""Read/modify/write Hitman: Codename 47 scene packs (Pack.SPK) and their DBL property lists.

Format knowledge from c47edit by AdrienTD (GPL-3.0): chunk.cpp, gameobj.cpp.

    from c47spk import Level
    lv = Level("C1_3.zip")                 # loads Pack.SPK from the zip
    o = lv.find("GunBeretta92_Silenced")   # first object with that name (or lv.objects list)
    print(o.props())                       # [(member name, type, value), ...] using classes.json
    o.set("Price", 900.0)                  # change a DBL member by name (any size: strings ok)
    lv.save("OUT.zip")                     # writes a new zip; other members copied unchanged

Only the DBL list (LBDP) is rebuilt; every other chunk is written back byte-identical.
"""
import json, os, re, struct, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
CLASSES = os.path.join(getattr(__import__("sys"), "_MEIPASS", HERE), "classes.json")   # from c47edit (AdrienTD, GPL-3.0)

def tag(s):
    v = 0
    for ch in s: v = (v << 8) | ord(ch)
    return v

# ------------------------------------------------------------------ chunks
class Chunk:
    __slots__ = ("tag", "maindata", "multidata", "subchunks", "has_sub", "has_multi")
    def find(self, t):
        t = tag(t) if isinstance(t, str) else t
        for c in self.subchunks:
            if c.tag == t: return c
        return None

def read_chunk(buf, off=0):
    c = Chunk()
    c.tag, info = struct.unpack_from("<II", buf, off)
    size = info & 0x3FFFFFFF
    c.has_sub = bool(info & 0x80000000); c.has_multi = bool(info & 0x40000000)
    p = off + 8; odat = 8
    if c.has_sub or c.has_multi:
        odat = struct.unpack_from("<I", buf, p)[0]; p += 4
    nsub = 0
    if c.has_sub:
        nsub = struct.unpack_from("<I", buf, p)[0]; p += 4
    lens = []
    if c.has_multi:
        n = struct.unpack_from("<I", buf, p)[0]; p += 4
        lens = list(struct.unpack_from("<%dI" % n, buf, p)); p += 4 * n
    c.subchunks = []
    for _ in range(nsub):
        sc = read_chunk(buf, p); c.subchunks.append(sc)
        p += struct.unpack_from("<I", buf, p + 4)[0] & 0x3FFFFFFF
    dp = off + odat
    c.multidata = []; c.maindata = b""
    if c.has_multi:
        for l in lens:
            c.multidata.append(bytes(buf[dp:dp + l])); dp += l
    else:
        c.maindata = bytes(buf[dp:off + size])
    return c

def write_chunk(c, out):
    beg = len(out)
    out += struct.pack("<II", c.tag, 0)
    if c.has_sub or c.has_multi: out += b"\0\0\0\0"
    if c.has_sub: out += struct.pack("<I", len(c.subchunks))
    if c.has_multi:
        out += struct.pack("<I", len(c.multidata))
        for d in c.multidata: out += struct.pack("<I", len(d))
    for sc in c.subchunks: write_chunk(sc, out)
    odat = len(out) - beg
    if c.has_multi:
        for d in c.multidata: out += d
    else:
        out += c.maindata
    info = (len(out) - beg) | (0x40000000 if c.has_multi else 0) | (0x80000000 if c.has_sub else 0)
    struct.pack_into("<I", out, beg + 4, info)
    if c.has_sub or c.has_multi: struct.pack_into("<I", out, beg + 8, odat)
    return out

# ------------------------------------------------------------------ DBL
T_UNDEF, T_DOUBLE, T_FLOAT, T_INT, T_STRING, T_FILE, T_END, T_DATA, T_REF, T_REFTAB, T_MSG, T_SND, T_SCRIPT = range(13)

class DBL:
    """A DBL list: flags byte + entries [type, flagbits, value]. SCRIPT entries hold a nested DBL."""
    def __init__(self): self.flags = 0; self.entries = []

    @staticmethod
    def parse(buf, off):
        d = DBL()
        hdr = struct.unpack_from("<I", buf, off)[0]
        ds = hdr & 0xFFFFFF; d.flags = hdr >> 24
        p = off + 4
        while p - off < ds:
            b = buf[p]
            if b == 0xFF: break
            t = b & 0x3F; fl = b & 0xC0; p += 1
            if t in (T_UNDEF, T_END): v = None
            elif t == T_DOUBLE: v = struct.unpack_from("<d", buf, p)[0]; p += 8
            elif t == T_FLOAT: v = struct.unpack_from("<f", buf, p)[0]; p += 4
            elif t in (T_INT, T_MSG, T_REF, T_SND): v = struct.unpack_from("<I", buf, p)[0]; p += 4
            elif t in (T_STRING, T_FILE):
                e = buf.index(b"\0", p); v = bytes(buf[p:e]).decode("latin-1"); p = e + 1
            elif t == T_DATA:
                n = struct.unpack_from("<I", buf, p)[0]; v = bytes(buf[p + 4:p + n]); p += n
            elif t == T_REFTAB:
                n = struct.unpack_from("<I", buf, p)[0]; v = list(struct.unpack_from("<%dI" % ((n - 4) // 4), buf, p + 4)); p += n
            elif t == T_SCRIPT:
                n = struct.unpack_from("<I", buf, p)[0] & 0xFFFFFF; v = DBL.parse(buf, p); p += n
            else: raise ValueError("unknown DBL type %d at %d" % (t, p))
            d.entries.append([t, fl, v])
        return d

    def serialize(self):
        out = bytearray(b"\0\0\0\0")
        for t, fl, v in self.entries:
            out.append(t | fl)
            if t in (T_UNDEF, T_END): pass
            elif t == T_DOUBLE: out += struct.pack("<d", v)
            elif t == T_FLOAT: out += struct.pack("<f", v)
            elif t in (T_INT, T_MSG, T_REF, T_SND): out += struct.pack("<I", v & 0xFFFFFFFF)
            elif t in (T_STRING, T_FILE): out += v.encode("latin-1") + b"\0"
            elif t == T_DATA: out += struct.pack("<I", len(v) + 4) + v
            elif t == T_REFTAB: out += struct.pack("<I", 4 * len(v) + 4) + struct.pack("<%dI" % len(v), *v)
            elif t == T_SCRIPT: out += v.serialize()
        if self.entries: out.append(0xFF)      # empty lists have no terminator (as c47edit)
        struct.pack_into("<I", out, 0, len(out) | (self.flags << 24))
        return bytes(out)

# ------------------------------------------------------------------ class members (names for DBL entries)
_classes = None
def classes():
    global _classes
    if _classes is None:
        j = json.load(open(CLASSES))
        comps = j.get("components", [])
        if isinstance(comps, dict): comps = [dict(name=k, **v) if isinstance(v, dict) else {"name": k, "members": v} for k, v in comps.items()]
        _classes = {"byid": {c["id"]: c for c in j["geoms"]}, "byname": {c["name"]: c for c in j["geoms"]},
                    "comps": {c["name"]: c for c in comps}}
    return _classes

def _split_members(s):
    """'long a=1;double b[3]={..};enum E={X,Y};' -> [name, name[0], name[1], ...] (arrays expanded)."""
    out = []; depth = 0; cur = ""
    for ch in s:
        if ch == "{": depth += 1
        elif ch == "}": depth -= 1
        if ch == ";" and depth == 0:
            out.append(cur); cur = ""
        else: cur += ch
    if cur.strip(): out.append(cur)
    names = []
    for m in out:
        decl = m.split("=")[0].strip()
        if not decl: continue
        nm = decl.split()[-1].lstrip("@*")
        arr = re.findall(r"\[(\d+)\]", nm)
        base = re.sub(r"\[.*?\]", "", nm)
        n = 1
        for x in arr: n *= int(x)
        names += [base] if n == 1 else ["%s[%d]" % (base, i) for i in range(n)]
    return names

def member_names(type_id, routs=""):
    """Names for each stored DBL entry, matching c47edit ClassInfo::GetMemberNames."""
    C = classes()
    names = ["Routs", "Create", "ZGeomScript", "<end>"]
    chain = []
    c = C["byid"].get(type_id)
    while c and c["name"] != "ZGEOM":
        chain.append(c); c = C["byname"].get(c["type"])
    for c in reversed(chain):
        names += _split_members(c["members"]) + ["<end %s>" % c["name"]]
    for part in (routs or "").split(","):
        cn = part.strip().split(" ")[0] if part.strip() else ""
        if cn:
            comp = C["comps"].get(cn) or C["byname"].get(cn)
            mem = comp.get("members", "") if comp else ""
            names += [cn + "." + n for n in _split_members(mem)] + ["<end %s>" % cn]
    return names

# ------------------------------------------------------------------ level
class Obj:
    def __init__(self, lv, chunk, path):
        self.lv = lv; self.chunk = chunk; self.path = path
        self.hoff = chunk.tag & 0xFFFFFF
        h = lv.header(self.hoff)
        self.dbloff = h[0]; self.type = h[5] & 0xFFFF; self.flags = h[5] >> 16
        e = lv.names.index(b"\0", h[2]); self.name = lv.names[h[2]:e].decode("latin-1")
        self.dbl = DBL.parse(lv.dblbuf, self.dbloff)
    @property
    def classname(self):
        c = classes()["byid"].get(self.type); return c["name"] if c else str(self.type)
    def _names(self):
        routs = self.dbl.entries[0][2] if self.dbl.entries and self.dbl.entries[0][0] == T_STRING else ""
        return member_names(self.type, routs)
    def props(self):
        names = self._names(); out = []; i = 0
        for t, fl, v in self.dbl.entries:
            out.append((names[i] if i < len(names) else "?", t, v)); i += 1
        return out
    def index_of(self, member):
        names = self._names()
        hits = [i for i, n in enumerate(names) if n == member]
        if not hits: raise KeyError("%s has no member %s" % (self.classname, member))
        return hits[-1]          # most-derived class wins
    def get(self, member): return self.dbl.entries[self.index_of(member)][2]
    def set(self, member, value):
        e = self.dbl.entries[self.index_of(member)]
        if e[0] in (T_DOUBLE, T_FLOAT): value = float(value)
        if e[0] in (T_INT, T_MSG, T_REF, T_SND) and not isinstance(value, int): raise TypeError("int member")
        e[2] = value; self.lv.dirty.add(self)

def remap_lgt(data, remaps):
    """Pack.LGT ("TGL\0", flags|size, size, chunk count, then ABGR + NLAP chunks {tag, size incl. header, object id,
    data}) holds per-object records keyed by the ABSOLUTE depth-first object id. An insert shifts ids, so the records
    must follow (else e.g. MouseConCam's record lands on another object and the level crashes in camera code)."""
    out = bytearray(data); p = 16
    while p < len(out):
        tag = bytes(out[p:p + 4]); sz = struct.unpack_from("<I", out, p + 4)[0]
        if sz < 8: raise ValueError("bad LGT chunk at %d" % p)
        if tag == b"NLAP":
            i = struct.unpack_from("<I", out, p + 8)[0]
            for m in remaps: i = m.get(i, i)
            struct.pack_into("<I", out, p + 8, i)
        p += sz
    return bytes(out)

class Level:
    def __init__(self, zpath):
        self.zpath = zpath
        z = zipfile.ZipFile(zpath)
        self.spkname = [n for n in z.namelist() if n.lower() == "pack.spk"][0]
        raw = z.read(self.spkname); z.close()
        self.root = read_chunk(raw)
        assert bytes(write_chunk(self.root, bytearray())) == raw, "chunk round-trip mismatch"
        self.phea = self.root.find("AEHP"); self.pnam = self.root.find("MANP"); self.pdbl = self.root.find("LBDP")
        self.names = self.pnam.maindata; self.dblbuf = self.pdbl.maindata
        self.objects = []; self.dirty = set()
        def visit(c, path):
            o = Obj(self, c, path); self.objects.append(o)
            o.id = len(self.objects)             # DBL object refs are these 1-based ids
            for sc in c.subchunks: visit(sc, path + [o.name])
        clp = self.root.find("PLCP")            # "clip" objects first, then the main tree (as c47edit)
        if clp is not None:
            for sc in clp.subchunks: visit(sc, ["<clip>"])
        for sc in self.root.find("TORP").subchunks: visit(sc, [])
        self.byid = {o.id: o for o in self.objects}
        self.id_remaps = []                     # one old->new id dict per insert (applied to Pack.LGT on save)
    def header(self, off):
        n = max(0, min(15, (len(self.phea.maindata) - off) // 4))
        return struct.unpack_from("<%dI" % n, self.phea.maindata, off) + (0,) * (15 - n)
    def append_object(self, name, header, dbl, pos, mtx16):
        """Append a new top-level object as the LAST object of the main tree (it gets the highest id, so
        no existing object reference shifts). header: 15 u32 (fields 0-4 are filled in here)."""
        R = lambda t: self.root.find(t)
        names = bytearray(R("MANP").maindata); noff = len(names); names += name.encode("latin-1") + b"\0"
        sopp = bytearray(R("SOPP").maindata); poff = len(sopp); sopp += struct.pack("<3f", *pos)
        xtmp = bytearray(R("XTMP").maindata); midx = len(xtmp) // 16; xtmp += mtx16
        dblb = bytearray(self.pdbl.maindata); doff = len(dblb); dblb += dbl.serialize()
        heads = bytearray(self.phea.maindata); hoff = len(heads)
        h = list(header); h[0], h[1], h[2], h[3], h[4] = doff, 0, noff, midx, poff
        heads += struct.pack("<15I", *h)
        R("MANP").maindata, R("SOPP").maindata, R("XTMP").maindata = bytes(names), bytes(sopp), bytes(xtmp)
        self.pdbl.maindata = bytes(dblb); self.phea.maindata = bytes(heads)
        self.names, self.dblbuf = self.pdbl and R("MANP").maindata, self.pdbl.maindata
        c = Chunk(); c.tag = hoff; c.has_sub = c.has_multi = False; c.subchunks = []; c.multidata = []; c.maindata = b""
        torp = self.root.find("TORP"); torp.subchunks.append(c)
        torp.maindata = struct.pack("<I", struct.unpack_from("<I", torp.maindata, 0)[0] + 1) + torp.maindata[4:]   # main-tree object count
        o = Obj(self, c, []); self.objects.append(o); o.id = len(self.objects); self.byid[o.id] = o
        return o
    def clone_subtree(self, src, name=None, parent=None):
        """Copy `src` and all its descendants (as c47edit's Duplicate: references keep pointing at the same targets;
        mesh data, PEXC extra chunks and textures are shared) as the last child of `parent` (default: src's parent).
        Positions/matrices are copied. Returns the new top Obj."""
        import copy as _copy
        def kids(o): return [x for x in self.objects if any(x.chunk is sc for sc in o.chunk.subchunks)]
        def parent_of(o): return [x for x in self.objects if any(sc is o.chunk for sc in x.chunk.subchunks)][0]
        def one(o, dst, nm):
            h = list(self.header(o.hoff))
            pos = struct.unpack_from("<3f", self.root.find("SOPP").maindata, h[4])
            mtx = self.root.find("XTMP").maindata[h[3] * 16: h[3] * 16 + 16]
            order = sorted(kids(o), key=lambda x: [sc for sc in o.chunk.subchunks].index(x.chunk))
            new = self.insert_object(dst, nm, h, _copy.deepcopy(o.dbl), pos, mtx, keep_exc=True)
            for k in order: one(k, new, k.name)
            return new
        return one(src, parent or parent_of(src), name or src.name)
    def unshare(self, o):
        """Give `o` its own copy of a DBL it shares with other objects (the stock levels share one property list
        among e.g. every gun's _Empty state), so a change to `o` leaves the others alone. Returns True if it copied."""
        if sum(1 for x in self.objects if x.dbloff == o.dbloff) < 2: return False
        buf = bytearray(self.pdbl.maindata); off = len(buf); buf += o.dbl.serialize()
        self.pdbl.maindata = self.dblbuf = bytes(buf)
        o.dbloff = off; o.dbl = DBL.parse(self.dblbuf, off); self.dirty.add(o)
        return True
    def insert_object(self, parent, name, header, dbl, pos, mtx16, keep_exc=False, index=None):
        """Insert a new object as the LAST child of `parent` (or at child position `index`) (anywhere in the clip or main tree). Object ids are
        depth-first, so every later object's id shifts by one: all object references (T_REF / T_REFTAB, also inside
        nested script DBLs) are renumbered, as c47edit does when it saves. `dbl` may hold refs in the OLD numbering
        (e.g. a copy of an existing object's DBL). Returns the new Obj."""
        R = lambda t: self.root.find(t)
        old = list(self.objects)
        names = bytearray(R("MANP").maindata); noff = len(names); names += name.encode("latin-1") + b"\0"
        sopp = bytearray(R("SOPP").maindata); poff = len(sopp); sopp += struct.pack("<3f", *pos)
        xtmp = bytearray(R("XTMP").maindata); midx = len(xtmp) // 16; xtmp += mtx16
        dblb = bytearray(self.pdbl.maindata); doff = len(dblb); dblb += dbl.serialize()
        heads = bytearray(self.phea.maindata); hoff = len(heads)
        h = list(header); h[0], h[2], h[3], h[4] = doff, noff, midx, poff
        if not keep_exc: h[1] = 0                    # PEXC extra-chunk offset (shared read-only when kept)
        heads += struct.pack("<15I", *h)
        R("MANP").maindata, R("SOPP").maindata, R("XTMP").maindata = bytes(names), bytes(sopp), bytes(xtmp)
        self.pdbl.maindata = bytes(dblb); self.phea.maindata = bytes(heads)
        self.names, self.dblbuf = R("MANP").maindata, self.pdbl.maindata
        # tag high byte = object state (c47edit: 1 = clip-tree object, 2 = from an included scene): like a sibling's,
        # else like the parent's - without it the engine exits while loading
        state = (parent.chunk.subchunks[-1].tag if parent.chunk.subchunks else parent.chunk.tag) & 0xFF000000
        c = Chunk(); c.tag = hoff | state; c.has_sub = c.has_multi = False; c.subchunks = []; c.multidata = []; c.maindata = b""
        if index is None: parent.chunk.subchunks.append(c)
        else: parent.chunk.subchunks.insert(index, c)
        parent.chunk.has_sub = True
        tree = R("PLCP") if parent.path[:1] == ["<clip>"] else R("TORP")
        if not getattr(self, "no_count_on_insert", False):
            tree.maindata = struct.pack("<I", struct.unpack_from("<I", tree.maindata, 0)[0] + 1) + tree.maindata[4:]
        # new depth-first order (same rule as __init__): keep the existing Obj instances, add the new one
        by_chunk = {id(o.chunk): o for o in old}
        new_obj = Obj(self, c, parent.path + [parent.name]); new_obj.dbl = dbl
        by_chunk[id(c)] = new_obj
        order = []
        def visit(ch, path):
            o = by_chunk[id(ch)]; o.path = path; order.append(o)
            for sc in ch.subchunks: visit(sc, path + [o.name])
        clp = R("PLCP")
        if clp is not None:
            for sc in clp.subchunks: visit(sc, ["<clip>"])
        for sc in R("TORP").subchunks: visit(sc, [])
        newid = {}                                   # old id -> new id
        for i, o in enumerate(order, 1):
            if o is not new_obj: newid[o.id] = i
        def remap(d):
            changed = False
            for e in d.entries:
                if e[0] == T_REF and e[2] in newid and newid[e[2]] != e[2]: e[2] = newid[e[2]]; changed = True
                elif e[0] == T_REFTAB:
                    v = [newid.get(x, x) for x in e[2]]
                    if v != e[2]: e[2] = v; changed = True
                elif e[0] == T_SCRIPT: changed = remap(e[2]) or changed
            return changed
        for o in order:
            if remap(o.dbl) or o is new_obj: self.dirty.add(o)
        # ZDEF = the scene's global settings (names list + a DBL): refs to HitmanGround, CrossHair, CameraControlList,
        # DialogCamera, MainCamera, CUI, Items_Group, ScopeCamera ... must follow too, or e.g. the engine's
        # SelectNotify routine runs on whatever object now has CameraControlList's old id (crash in camera code)
        zdef = R("FEDZ")
        if zdef is not None and len(zdef.multidata or []) > 1:
            zd = DBL.parse(bytes(zdef.multidata[1]), 0)
            if remap(zd): zdef.multidata[1] = zd.serialize()
        for i, o in enumerate(order, 1): o.id = i
        self.objects = order; self.byid = {o.id: o for o in order}
        self.id_remaps.append(newid)
        self._needs_reorder = getattr(self, "reorder_on_insert", False)
        return new_obj
    def add_ftx_faces(self, n):
        """Scene header word 1 = total textured faces (c47edit keeps it in sync); raise it for appended faces."""
        a, b = struct.unpack_from("<2I", self.root.maindata, 0)
        self.root.maindata = struct.pack("<2I", a, b + n) + self.root.maindata[8:]
    def find(self, name, cls=None):
        for o in self.objects:
            if o.name == name and (cls is None or o.classname == cls): return o
        return None
    def findall(self, pattern):
        return [o for o in self.objects if re.search(pattern, o.name)]
    def _reorder_headers(self):
        """Rewrite PHEA so headers follow the depth-first object order (as c47edit writes them; the engine expects
        it - a mid-tree insert with its header at the end of PHEA crashes the level). Header sizes vary (meshes have
        15 words, others fewer), so each header is moved as the byte range up to the next one."""
        heads = self.phea.maindata
        offs = sorted(set(o.hoff for o in self.objects))
        size = {a: (b - a) for a, b in zip(offs, offs[1:] + [len(heads)])}
        out = bytearray(); moved = {}
        for o in self.objects:
            if o.hoff not in moved:
                moved[o.hoff] = len(out); out += heads[o.hoff:o.hoff + size[o.hoff]]
        for o in self.objects:
            o.chunk.tag = (o.chunk.tag & ~0xFFFFFF) | moved[o.hoff]; o.hoff = moved[o.hoff]
        self.phea.maindata = bytes(out)
    def build_spk(self):
        if getattr(self, "_needs_reorder", False):
            self._reorder_headers(); self._needs_reorder = False
            self.dirty.add(self.objects[0])
        if not self.dirty: return bytes(write_chunk(self.root, bytearray()))
        # Rebuild LBDP: every object's DBL in original order (keeps shared offsets shared).
        old_to_new = {}; out = bytearray()
        by_off = {}
        for o in self.objects: by_off.setdefault(o.dbloff, o)
        for off in sorted(by_off):
            o = by_off[off]
            data = o.dbl.serialize() if o in self.dirty else self._raw_dbl(off)
            old_to_new[off] = len(out); out += data
        # keep any trailing bytes after the last DBL
        heads = bytearray(self.phea.maindata)
        for o in self.objects:
            struct.pack_into("<I", heads, o.hoff, old_to_new[o.dbloff])
        self.pdbl.maindata = bytes(out); self.phea.maindata = bytes(heads)
        return bytes(write_chunk(self.root, bytearray()))
    def _raw_dbl(self, off):
        ds = struct.unpack_from("<I", self.dblbuf, off)[0] & 0xFFFFFF
        return self.dblbuf[off:off + ds]
    def save(self, out_zip):
        assert os.path.abspath(out_zip) != os.path.abspath(self.zpath)
        spk = self.build_spk()
        zin = zipfile.ZipFile(self.zpath)
        with zipfile.ZipFile(out_zip, "w") as zout:
            for info in zin.infolist():
                zi = zipfile.ZipInfo(info.filename, info.date_time); zi.compress_type = info.compress_type
                zi.external_attr = info.external_attr
                data = spk if info.filename == self.spkname else zin.read(info.filename)
                if info.filename.lower() == "pack.lgt" and self.id_remaps: data = remap_lgt(data, self.id_remaps)
                zout.writestr(zi, data)
        zin.close()
