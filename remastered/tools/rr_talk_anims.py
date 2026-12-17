"""Remastered and Restored: speakers move their mouths in in-world speech - PROTOTYPE (switch `talk_anims`, off).

Playtest 007: "mouths should move during ambient (non-cutscene) dialogue". How the engine does mouths (2026-12-02):
  - Faces are morph targets on each character's Head mesh: Worlds/Characters/Anims/Skeleton NN/Skeleton_NN.mor lists,
    per body animation (ANIMATION / OBJECTS / OBJNAME Head / KEYS / FRAME / TARGETS / TARGETNAME / WEIGHT), weights for
    the targets Blink, blowing, Happy, Normal, pain, Rage, Sniping, Stern, Talk01, Talk02, Talk03, DEFAULT. The mouth
    shapes (Talk01-03) are keyed in the upper-body talk animations UB_Talking01-04 (every skeleton has them). No
    phoneme / lip-sync data: the mouth moves while a talk animation plays, whatever is said.
  - Dialog scenes get them from Dialog.ShowText: with BOTH dialog actors set, gsc.dll 0xfbf2f89 calls actor vfunc
    0x6f4 (UB_Talking0x loop) on the speaker and 0x6f0 (listening loop) on the other; only Dialog.Leave (after Dialog.Enter)
    stops them. Our in-world lines (free speech, small talk, trespass warnings, waiter / guard chats, Ivan, Smith's
    curse, ...) set only the speaker as actor (two actors left a talk loop running on 47), so no talk animation and a
    still mouth.
  - Scripts can play the talk animations themselves: shipped C1_1 negotiators use PlayAnimWait("UB_Talking01..04").

Prototype: before each of our in-world lines (they all print "RRSAY <resource>" just before Dialog.ShowText) the speaker
starts one upper-body talk animation (TrackLinkObj.PlayAnim, not waiting; it ends by itself, so a line longer than the
animation goes on with a still mouth). Not for lines spoken over a cut sequence (the cut sequence animates them).
Not checked in game: the talk animation may lower a raised gun for its length, and may look odd on a walking guard.
"""
import re

# "<indent>System.print("RRSAY ...");" followed by the line's ShowText
RRSAY = re.compile(r'(?m)^([ \t]*)(System\.print\("RRSAY [^\r\n]*\r?\n)')
SKIP = ("ZunPoisonCut",)                 # lines spoken over a cut sequence
ANIMS = ["UB_Talking01", "UB_Talking02", "UB_Talking03", "UB_Talking04"]

def _own_line(text, m):
    """Is this line spoken by the script's own character? Only Dialog.ShowText lines (OneLiners here are 47's lines
    hosted by someone else: one-liners, intro voice-over, dog lines, the soup quip), not when the script just set
    actor A to 0 (the other one speaks: waiter / guard chat B lines), not 47's replies (DialogPostfixB)."""
    after = text[m.end():m.end() + 200].lstrip()
    if not re.match(r"(float\s+)?\w+\s*=\s*Dialog\.ShowText\(", after): return False
    before = text[max(0, m.start() - 1200):m.start()]
    if "SetActorA(0)" in before[-120:]: return False
    if "DialogPostfixB" in before.split("System.print(")[-1]: return False
    return True

def transform(text):
    """Returns (new_text, number of lines given a talk animation)."""
    n = [0]
    def sub(m):
        if any(s in m.group(2) for s in SKIP) or not _own_line(text, m): return m.group(0)
        a = ANIMS[n[0] % len(ANIMS)]; n[0] += 1
        nl = "\r\n" if m.group(2).endswith("\r\n") else "\n"
        return m.group(1) + m.group(2) + m.group(1) + 'TrackLinkObj.PlayAnim("%s");' % a + nl
    return RRSAY.sub(sub, text), n[0]

def patch_swap(swap):
    """Apply to every patched script in a level's swap dict (bytes). Returns lines changed."""
    k = 0
    for name, b in list(swap.items()):
        if not name.lower().endswith(".sdl"): continue
        t, c = transform(b.decode("latin-1"))
        if c: swap[name] = t.encode("latin-1"); k += c
    return k
