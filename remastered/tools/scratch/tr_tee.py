"""Run a test with every log line and every looked-up SWAT text (time-stamped) in test-results/tee_<tag>.txt.
argv: TAG TEST_FILE [test args]. V=yell: C5_1's give-up call always comes (not 1 in 2) and prints its length and whether 47 is in a dialog."""
import os, runpy, sys
HERE = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(T, "re"), T, os.path.join(T, "tests")]
tag, test = sys.argv[1:3]; V = os.environ.get("V", "")
import headless, testcopy, zipfile
f = open(os.path.join(T, "test-results", "tee_%s.txt" % tag), "w", encoding="utf-8")
old = headless.Game.take_log
def take(self, *a, **k):
    r = old(self, *a, **k)
    for l in r: f.write("%7.1f %s\n" % (self.time(), l.strip()))
    if not getattr(self, "tr_text", 0):
        try: self.capture_text(); self.tr_text = 1
        except Exception as e: self.tr_text = 2; f.write("no text hook: %r\n" % e)
    if self.tr_text == 1:
        for x in self.take_text():
            if "swat" in str(x).lower() or V: f.write("%7.1f TEXT %s\n" % (self.time(), x))
    f.flush(); return r
headless.Game.take_log = take
if V == "yell":
    mk = testcopy.make
    def make(src, dst, drop=("",), scripts=None, **k):
        z = zipfile.ZipFile(src); sw = dict(scripts or {})
        for base, a, b in (("swatmember.sdl", "if (System.Random() < 0.5) {   // R&R (swat_yell)", "if (System.Random() < 2.0) {   // R&R (swat_yell)"),
                           ("swatbase.sdl", "fRRTime = Dialog.ShowText(sRRLine);", "fRRTime = Dialog.ShowText(sRRLine);\r\n\t\tint iRRTd = Com.GetSceneInt(\"HitmanDisabled\");\r\n\t\tSystem.print(\"RRT said secs \" # fRRTime # \" dialog \" # iRRTd);")):
            n = [x for x in z.namelist() if x.lower().endswith("/" + base)][0]
            t = (sw.get(n) or z.read(n)).decode("latin-1"); assert t.count(a) == 1, base
            sw[n] = t.replace(a, b).encode("latin-1")
        return mk(src, dst, drop=drop, scripts=sw, **k)
    testcopy.make = make
    cl = headless.cached_level
    headless.cached_level = lambda c, b, key, depends=(): cl(c, b, key=(key, V), depends=depends)
sys.argv = [test] + sys.argv[3:]
runpy.run_path(os.path.join(T, "tests", test), run_name="__main__")
