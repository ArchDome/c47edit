"""Remastered and Restored: alternative takes of shipped conversations that no script picks (switch `dialog_variants`).

C3_1 Fritz Fuchs (the dentist), FritzFuchs.sdl DialogInit: in the sauna (iDialog 1) he always used Dentist/1. Sets
  Dentist/2 and /3 are complete sauna/bath chats (4 lines each, all with subtitles) -> one of 1, 2, 3 at random.
  (Dentist/6, a casino chat, has a deprecated subtitle line and Dentist/4, /8 are deprecated: left out.)
C5_2 the Professor, Scientist.sdl FinalBattle: always says Professor/7/1P as he walks up to 47 (in a clone suit: he
  takes him for one of his sons). The developers' commented-out random pick and ScientistMonologues.sdl's note ("while
  he walks towards 47: 5/1P or 7/1P") point to Professor/5, /6, /8 1P as the same moment's variants (all with
  subtitles; their 2H replies are deprecated and stay unused) -> one of 5, 6, 7, 8 at random.
"""
import re

FRITZ_HEAD = "state DialogInit() {\n"
FRITZ_DECL = "\t\tint iRRPick = System.random() * 3.0;\t// R&R dialog_variants: sauna chat 1, 2 or 3\n"
FRITZ_OLD = '\t\t\tDialogPrefix="C3_1/Dialog/Dentist/1/";\n'
FRITZ_NEW = ('\t\t\tDialogPrefix="C3_1/Dialog/Dentist/1/";\n'
             '\t\t\tif (iRRPick == 1) {\n\t\t\t\tDialogPrefix="C3_1/Dialog/Dentist/2/";\n\t\t\t}\n'
             '\t\t\tif (iRRPick == 2) {\n\t\t\t\tDialogPrefix="C3_1/Dialog/Dentist/3/";\n\t\t\t}\n'
             '\t\t\tSystem.print("RRVARIANT " # DialogPrefix);\n')

PROF_OLD = '\t\tfloat fDiaTime=Dialog.ShowText("C5_2/Dialog/Professor/7/1P");\n'
PROF_NEW = ('\t\t// R&R dialog_variants: one of the four takes for this moment (5, 6, 7, 8)\n'
            '\t\tint iRRPick = System.random() * 4.0;\n'
            '\t\tstring sRRProf = "C5_2/Dialog/Professor/7/1P";\n'
            '\t\tif (iRRPick == 0) {\n\t\t\tsRRProf = "C5_2/Dialog/Professor/5/1P";\n\t\t}\n'
            '\t\tif (iRRPick == 1) {\n\t\t\tsRRProf = "C5_2/Dialog/Professor/6/1P";\n\t\t}\n'
            '\t\tif (iRRPick == 2) {\n\t\t\tsRRProf = "C5_2/Dialog/Professor/8/1P";\n\t\t}\n'
            '\t\tSystem.print("RRSAY " # sRRProf);\n'
            '\t\tfloat fDiaTime=Dialog.ShowText(sRRProf);\n')

def _fix(t, pairs):
    nl = "\r\n" if "\r\n" in t else "\n"
    t = t.replace("\r\n", "\n")
    if "iRRPick" in t: return t.replace("\n", nl)
    for old, new in pairs:
        assert t.count(old) == 1, "not as expected: " + old.strip()[:60]
        t = t.replace(old, new)
    return t.replace("\n", nl)

def patch_fritz(t):
    nl = "\r\n" if "\r\n" in t else "\n"
    t2 = t.replace("\r\n", "\n")
    if "iRRPick" in t2: return t
    assert t2.count(FRITZ_HEAD) == 1 and t2.count(FRITZ_OLD) == 1, "FritzFuchs.sdl DialogInit not as expected"
    i = t2.index(FRITZ_HEAD) + len(FRITZ_HEAD)        # declaration first in the state
    t2 = t2[:i] + FRITZ_DECL + t2[i:]
    return t2.replace(FRITZ_OLD, FRITZ_NEW).replace("\n", nl)

def patch_prof(t):
    return _fix(t, [(PROF_OLD, PROF_NEW)])

TARGETS = {"C3_1": ("fritzfuchs.sdl", patch_fritz), "C5_2": ("scientist.sdl", patch_prof)}

def patch(tag, read, names):
    """read(member) -> bytes. Returns {member: bytes}."""
    if tag not in TARGETS: return {}
    base, fn = TARGETS[tag]; out = {}
    for n in names:
        if n.lower().endswith("/" + base):
            out[n] = fn(read(n).decode("latin-1")).encode("latin-1")
    return out
