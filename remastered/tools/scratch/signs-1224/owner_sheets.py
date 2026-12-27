"""The owner's comparison sheets of the redrawn signs (1080 px wide, for a phone): python owner_sheets.py OUTFOLDER"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
T = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0, T)
import c47_tex_upscale as U
NEW = os.path.join(T, "..", "mod", "assets", "textures_redraw"); OUT = sys.argv[1]; W = 1080; BG = (28, 28, 30); WALL = (92, 90, 84)
F = lambda z, b=False: ImageFont.truetype(r"C:\Windows\Fonts\%s.ttc" % ("msjhbd" if b else "msjh"), z)
def pic(n, size, new, wall=WALL):
    im = Image.open(os.path.join(NEW if new else U.SRC, n + ".png")).convert("RGBA")
    a = im.getchannel("A"); im = im.convert("RGB")
    if new: im = im.resize(size, Image.LANCZOS); a = a.resize(size, Image.LANCZOS)
    else: im = im.resize(size, Image.BILINEAR); a = a.resize(size, Image.BILINEAR)        # the game's own filter
    b = Image.new("RGB", size, wall); b.paste(im, (0, 0), a); return b
def board(ns, s, new):
    b = Image.new("RGB", (s * len(ns), s))
    for i, n in enumerate(ns): b.paste(pic(n, (s, s), new), (i * s, 0))
    return b
class Sheet:
    def __init__(self, title): self.im = Image.new("RGB", (W, 6000), BG); self.d = ImageDraw.Draw(self.im); self.y = 24; self.text(title, 46, True, (255, 214, 120)); self.y += 6
    def text(self, t, z=30, b=False, c=(235, 235, 235), x=30, w=W - 60):
        f = F(z, b)
        for para in t.split("\n"):
            line = ""
            for word in para.split(" "):
                if self.d.textlength((line + " " + word).strip(), font=f) > w: self.d.text((x, self.y), line, font=f, fill=c); self.y += int(z * 1.32); line = word
                else: line = (line + " " + word).strip()
            self.d.text((x, self.y), line, font=f, fill=c); self.y += int(z * 1.32)
    def row(self, items, gap=20):
        """items = (label, picture); centred, labels above."""
        tot = sum(i.width for _, i in items) + gap * (len(items) - 1); x = (W - tot) // 2; assert x >= 0, tot; f = F(28, True); h = max(i.height for _, i in items)
        for l, i in items: self.d.text((x + i.width / 2, self.y + 18), l, font=f, fill=(170, 205, 255), anchor="mm"); self.im.paste(i, (x, self.y + 42)); x += i.width + gap
        self.y += h + 62
    def game(self, items, gap=40): self.text("About the size you see it in the game (not a game picture):", 30, True); self.y += 6; self.row(items, gap)
    def save(self, n): p = os.path.join(OUT, n); self.im.crop((0, 0, W, self.y + 20)).save(p); print(p, W, self.y + 20)

B = ["C1_Sign_01", "C1_Sign_01a", "C1_Sign_01b", "C1_Sign_01c"]
s = Sheet("1. Restaurant sign and banner")
s.row([("Original", board(B, 255, 0))]); s.row([("New", board(B, 255, 1))])
s.game([("original", board(B, 110, 0)), ("new", board(B, 110, 1))])
s.text("王福飯店 = \"Wong Fook Restaurant\". All four characters can be read in the original, so this is what it really says."); s.y += 24
s.row([("Original", pic("Calligraphy_01", (300, 1458), 0)), ("New", pic("Calligraphy_01", (300, 1458), 1))], 60)
s.game([("original", pic("Calligraphy_01", (82, 400), 0)), ("new", pic("Calligraphy_01", (82, 400), 1))], 160)
s.text("瑞景瓊樓開錦繡 = roughly \"a lucky view: the jade tower opens in splendour\". All seven can be read in the original.")
s.save("signs_new_1_restaurant.png")

s = Sheet("2. Street, door and traffic sign"); V = [("Original", "Sign_04", 0), ("New A", "Sign_04", 1), ("New B", "Sign_04_b", 1), ("New C", "Sign_04_c", 1)]
s.row([(l, pic(n, (245, 852), v)) for l, n, v in V], 14); s.game([(l.replace("New ", ""), pic(n, (80, 278), v)) for l, n, v in V], 120)
s.text("A  綾瀬幼稚園通り商店会 = \"Ayase Kindergarten Street, shopkeepers' association\". Very likely what the original really says (\"Kindergarten\" is the least sure part). It is Japanese, not Chinese: probably from a photo of a street in Japan.")
s.text("B and C are guesses that fit Hong Kong better:\nB  跌打醫館專治筋骨痛症 = \"Bone-setter's clinic, treats muscle and bone pain\"\nC  永興堂參茸海味藥材行 = \"Wing Hing Tong, ginseng, dried seafood, herbs\""); s.y += 26
s.row([("Original", pic("C3_SignNotice_04", (1000, 500), 0))]); s.row([("New", pic("C3_SignNotice_04", (1000, 500), 1))]); s.game([("original", pic("C3_SignNotice_04", (300, 150), 0)), ("new", pic("C3_SignNotice_04", (300, 150), 1))], 80)
s.text("Same words as the original, letters and figure drawn new."); s.y += 24
s.row([("Original", pic("C3_TrafficSign_03", (510, 510), 0)), ("New", pic("C3_TrafficSign_03", (510, 510), 1))]); s.game([("original", pic("C3_TrafficSign_03", (150, 150), 0)), ("new", pic("C3_TrafficSign_03", (150, 150), 1))], 120)
s.text("No lorries longer than 8 metres. No white lines round the shapes any more.")
s.save("signs_new_2_street_door_traffic.png")

s = Sheet("3. Red wall poster: three ideas"); V = [("Original", "Posters_01", 0), ("New A", "Posters_01", 1), ("New B", "Posters_01_b", 1), ("New C", "Posters_01_c", 1)]
s.row([(l, pic(n, (500, 1000), v)) for l, n, v in V[:2]]); s.row([(l, pic(n, (500, 1000), v)) for l, n, v in V[2:]]); s.game([(l.replace("New ", ""), pic(n, (120, 240), v)) for l, n, v in V], 90)
s.text("What the white shape was can NOT be told for sure. To my eye A comes closest. On the yellow strip only the first character 中 is likely; the rest is a guess.")
s.text("A  福 = \"good fortune\", 恭賀新禧 = \"Happy New Year\". Strip: bone-setter's advert.\nB  Hong Kong's bauhinia flower, 1997. Strip: \"Celebrate Hong Kong's return\", Central and Western district neighbours' association.\nC  Leaping carp, a lucky picture. Strip: \"Wishing everyone a happy Mid-Autumn Festival\".")
s.save("signs_new_3_red_poster.png")

s = Sheet("4. The other wall posters")
V = [("Original", "Posters_02", 0), ("New A", "Posters_02", 1), ("New B", "Posters_02_b", 1), ("New C", "Posters_02_c", 1)]
s.row([(l, pic(n, (500, 1000), v)) for l, n, v in V[:2]]); s.row([(l, pic(n, (500, 1000), v)) for l, n, v in V[2:]]); s.game([(l.replace("New ", ""), pic(n, (120, 240), v)) for l, n, v in V], 90)
s.text("Yellow and white sheet: probably a small copy of another sign in the game (\"Authorization is required to open this file\"). The words in its two boxes are made up.")
s.text("Violet sheet: can NOT be read. A = \"Room to let\", B = \"Neighbourhood notice\" (street opera for the gods), C = \"Workers wanted\".")
s.save("signs_new_4_other_posters.png")

