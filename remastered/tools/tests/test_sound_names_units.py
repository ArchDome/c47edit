"""Static test (no game, instant): every test game with Sound.dll gets stream events of its own (re/headless.py stream_names,
stream_name_patches). Sound.dll waits on three events with fixed names that all programs of the Windows session share; a test
game's "StartStream" crashed another game at sound.dll+0x764a, and could have been the owner's (tasks/notes/sound-names.md).

  1. two games never get the same names; each name is as long as the stock one, so nothing behind it in the DLL is touched;
  2. the clean install's Sound.dll, with the patches written into its image, holds none of the three stock names any more,
     and the code that makes each event points at exactly the patched places;
  3. a DLL without the names is refused (the game must not start with shared events unnoticed);
  4. headless.Game asks for the patches by the SoundDll line of the ini it writes, not by sound=True alone.
`--stock`: the names left as they are: FAIL.   exit 0 = pass
"""
import os, re, shutil, struct, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless as H
FRESH = os.path.join(C47, "Hitman Codename 47 GOG FRESH")

def main():
    import pefile
    stock = "--stock" in sys.argv; bad = []
    def say(ok, what): print("  %-92s %s" % (what, "ok" if ok else "<- FAIL")); ok or bad.append(what)
    a, b = H.stream_names(), H.stream_names()
    if stock: a = {n: n for n in a}; b = dict(a)
    say(not set(a.values()) & set(b.values()) and len(set(a.values())) == 3, "two games: six different names")
    say(all(len(o) == len(n) and o != n for n, o in a.items()), "each name as long as the stock one")
    pe = pefile.PE(os.path.join(FRESH, "Sound.dll")); im = bytearray(pe.get_memory_mapped_image()); base = pe.OPTIONAL_HEADER.ImageBase
    pt = H.stream_name_patches(a, FRESH)
    for mod, rva, data in pt: im[rva:rva + len(data)] = data
    say(len(pt) == 3 and all(m == "sound.dll" for m, _, _ in pt), "three patches, all for sound.dll")
    say(not any(b"\0" + n + b"\0" in im for n in H.STREAM_NAMES), "no stock name left in the DLL")
    say(all(im.count(b"\x68" + struct.pack("<I", base + rva)) == 1 for _, rva, _ in pt), "each patched name is the one an event is made with (push)")
    os.makedirs(H.RUNS, exist_ok=True); d = tempfile.mkdtemp(dir=H.RUNS)
    try:
        raw = open(os.path.join(FRESH, "Sound.dll"), "rb").read().replace(b"\0StartStream\0", b"\0StartStreaX\0")
        open(os.path.join(d, "Sound.dll"), "wb").write(raw)
        try: H.stream_name_patches(H.stream_names(), d); say(False, "a Sound.dll without the names is refused")
        except RuntimeError: say(True, "a Sound.dll without the names is refused")
    finally: shutil.rmtree(d, ignore_errors=True)
    src = open(os.path.join(TOOLS, "re", "headless.py"), encoding="utf-8").read()
    say(re.search(r'if any\(l\.strip\(\)\.lower\(\)\.startswith\("sounddll"\) for l in lines\):\s+self\.stream_names = .*\s+self\.patches \+= stream_name_patches', src)
        is not None, "headless.Game goes by the SoundDll line of the ini")
    print("PASS" if not bad else "FAIL: " + "; ".join(bad)); sys.exit(1 if bad else 0)

if __name__ == "__main__": main()
