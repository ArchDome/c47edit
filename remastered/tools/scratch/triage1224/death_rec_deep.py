"""death_rec.py with 700 stack dwords per exception (startup-death helper, 12-24): who calls hitmandlc+0xe5254.
    python tools/scratch/triage1224/death_rec_deep.py [loadsave] [late]"""
import os, sys, functools
D = os.path.dirname(os.path.abspath(__file__)); T = os.path.dirname(os.path.dirname(D))
sys.path.insert(0, os.path.join(T, "re")); sys.path.insert(0, D)
import watch
watch.catch_crash = functools.partial(watch.catch_crash, stack=700)
import runpy
runpy.run_path(os.path.join(D, "death_rec.py"), run_name="__main__")
