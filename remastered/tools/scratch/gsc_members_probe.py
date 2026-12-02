"""Probe (saves, script member variables): a character's script members = gsc VM data block [vm+0xe0, vm+0xe4)
(the buffer object at vm+0xdb: flag, begin +5, end +9; filled from the class's initial image, gsc 0xfc1c6e8;
string members' offsets listed at vm+0xc2, count vm+0xca - the VM destructor 0xfc1c769).
Two fresh direct loads of C1_2, 4 s in: per character the block size, the string offsets, and which 4-byte words
differ between the two runs (= refs / times / random values). Writes tools/test-results/gsc_members_<run>.json.
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless

def dump(g):
    p = g.p; out = {}
    for t in g.characters():
        if t == g.hero(): continue
        try:
            nm = p.cstr(p.u32(p.u32(t + 0x44) + 0x34), 60); vm = p.u32(t + 0xa43)
            b, e = p.u32(vm + 0xe0), p.u32(vm + 0xe4)
            st = p.cstr(p.u32(vm + 0xb9), 60) if p.u32(vm + 0xb9) else None
            ns = p.u32(vm + 0xca); sl = p.u32(vm + 0xc2)
            n = e - b
            if not (0 < n < 0x4000): out[nm] = {"bad": [b, e]}; continue
            out[nm] = {"state": st, "size": n, "strings_hdr": p.read(vm + 0xc2, 12).hex(), "nstr": ns,
                       "data": p.read(b, n).hex(), "time": g.time()}
        except OSError as ex:
            out[nm if 'nm' in dir() else hex(t)] = {"err": str(ex)}
    return out

def main():
    runs = []
    for run in range(2):
        g = headless.Game("C1_HongKong/C1_2.zip", lock=True)
        try:
            g.advance(4); runs.append(dump(g))
        finally:
            g.close()
        json.dump(runs[-1], open(os.path.join(TOOLS, "test-results", "gsc_members_%d.json" % run), "w"), indent=1)
    a, b = runs
    for nm in sorted(a):
        x, y = a[nm], b.get(nm, {})
        if "data" not in x or "data" not in y: print(nm, x.get("bad") or x.get("err"), y.get("bad") or y.get("err")); continue
        da, db = bytes.fromhex(x["data"]), bytes.fromhex(y["data"])
        diff = [i for i in range(0, min(len(da), len(db)), 4) if da[i:i + 4] != db[i:i + 4]]
        print("%-28s %-26s size %4d strings %d hdr %s  words differing: %s" % (nm, x["state"], x["size"], x["nstr"], x["strings_hdr"],
              ["%#x:%s/%s" % (i, da[i:i + 4].hex(), db[i:i + 4].hex()) for i in diff[:8]] + (["+%d" % (len(diff) - 8)] if len(diff) > 8 else [])))

if __name__ == "__main__":
    main()
