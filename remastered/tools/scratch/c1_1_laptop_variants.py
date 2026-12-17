"""Probe (saves): C1_1_Laptop.zip with each laptop build step alone, on the hand-made laptop (bisect the C1_1 crash)."""
import os, sys, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); sys.path.insert(0, TOOLS)
import build_mod as B
from rr_laptop_hires import add_hires
src = os.path.join(B.HANDMADE, "C1_HongKong", "C1_1_Laptop.zip"); FR = r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH"
out = os.path.join(B.C47, "build", "c1_1_lap")
def v(name, fn):
    d = os.path.join(out, name + ".zip"); shutil.copy2(src, d); r = fn(d); print(name, r)
v("hires", lambda d: add_hires(src, d, FR, log=print))
import rr_laptop_silverballer; v("silver", lambda d: rr_laptop_silverballer.apply_zip(d, d, B.preview_donor(), FR))
import rr_laptop_mercers; v("mercers", lambda d: rr_laptop_mercers.apply_zip(d, d, FR))
import rr_syringe; v("syringe", lambda d: rr_syringe.shop_zip(d, d))
