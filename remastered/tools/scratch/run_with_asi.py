"""Run a test module's main() with another c47menu.asi (e.g. an older build, to show a test fails without a fix).
usage: python tools/scratch/run_with_asi.py <path to .asi> <test module name, e.g. test_map_zoom_anchor> [test args]
"""
import importlib, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re")); sys.path.insert(0, os.path.join(TOOLS, "tests"))
asi, mod = os.path.abspath(sys.argv[1]), sys.argv[2]
sys.argv = [mod] + sys.argv[3:]
m = importlib.import_module(mod)
m.ASI = asi
m.main()
