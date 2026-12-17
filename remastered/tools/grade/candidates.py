"""Candidate colour grades per chapter, from the owner's brief (tasks/notes/color-grade.md). grade_lib.grade_rgb params.

Every chapter also gets "current" (post.rs builtin tones(ch), what LevelGrade does today) and "none" (identity LUT).
"""
CHAPTERS = {1: "Hong Kong", 2: "Rotterdam", 3: "Budapest", 4: "Colombia", 5: "Romania (Sanitarium)"}

BRIEF = {
    1: "a nice warm green ... mix blue but also warm tones",
    2: "dark purple kind of colour tint, or grey",
    3: "maybe like a sunny feel ... maybe something light blue, we could try a couple things",
    4: "nice green and orange, but mostly green haze",
    5: "a blue colour tint",
}

CANDIDATES = {
    1: [
        ("jade", "Jade night: green mids, teal-blue shadows, warm amber lights",
         dict(wb=[1.0, 1.04, 0.98], gamma=[0.98, 1.05, 1.0], contrast=0.25, sat=0.95,
              shadows=[-0.03, 0.02, 0.06], highs=[0.06, 0.03, -0.05])),
        ("warmgreen", "Warm green: the whole picture leans warm green, cool blue only in the deep shadows",
         dict(wb=[1.04, 1.06, 0.92], contrast=0.2, sat=0.92,
              shadows=[-0.02, 0.01, 0.05], highs=[0.05, 0.04, -0.03])),
        ("tealgold", "Teal and gold: blue shadows, green mid-tones, golden highlights (stronger split)",
         dict(gamma=[0.97, 1.04, 1.02], contrast=0.3, sat=0.9,
              shadows=[-0.05, 0.02, 0.09], highs=[0.09, 0.05, -0.07])),
    ],
    2: [
        ("purple", "Dark purple: purple shadows and mids, a little darker, less colour",
         dict(exposure=-0.15, gamma=[1.0, 0.95, 1.02], contrast=0.25, sat=0.75,
              shadows=[0.04, -0.02, 0.07], highs=[0.02, 0.0, 0.03])),
        ("grey", "Grey harbour: mostly grey, cool and flat-contrast overcast",
         dict(wb=[0.98, 1.0, 1.03], contrast=0.3, sat=0.5,
              shadows=[-0.01, 0.0, 0.02], highs=[0.0, 0.0, 0.01])),
        ("purplegrey", "Purple-grey: grey picture with a dusky purple cast in the shadows",
         dict(exposure=-0.08, contrast=0.25, sat=0.6,
              shadows=[0.035, -0.015, 0.06], highs=[0.01, 0.0, 0.015])),
    ],
    3: [
        ("sunny", "Sunny: warm white balance, golden highlights, a touch brighter",
         dict(wb=[1.06, 1.02, 0.92], exposure=0.1, contrast=0.2, sat=1.05,
              shadows=[0.0, 0.0, 0.02], highs=[0.06, 0.04, -0.04])),
        ("lightblue", "Light blue: cool, airy, soft blacks lifted toward pale blue",
         dict(wb=[0.95, 1.0, 1.07], exposure=0.05, lift=[0.02, 0.035, 0.06], contrast=0.1, sat=0.9,
              highs=[0.0, 0.01, 0.03])),
        ("skysun", "Blue sky and sun: blue shadows, warm sunny highlights, bright",
         dict(exposure=0.08, contrast=0.22, sat=1.0,
              shadows=[-0.03, 0.0, 0.07], highs=[0.07, 0.045, -0.03])),
    ],
    4: [
        ("junglehaze", "Jungle haze: a green veil over everything, soft contrast, orange in the lights",
         dict(wb=[1.0, 1.05, 0.95], contrast=0.1, sat=0.9,
              highs=[0.05, 0.02, -0.05], haze=[0.42, 0.55, 0.38, 0.14])),
        ("humid", "Humid green: strong green tint, low contrast, warm orange highlights",
         dict(wb=[0.98, 1.08, 0.93], lift=[0.01, 0.03, 0.01], contrast=0.05, sat=0.92,
              highs=[0.06, 0.02, -0.04])),
        ("greenorange", "Green and orange: green shadows and mids, orange highlights, light haze",
         dict(wb=[1.0, 1.04, 0.96], contrast=0.22, sat=1.0,
              shadows=[-0.02, 0.05, 0.0], highs=[0.08, 0.03, -0.06], haze=[0.40, 0.52, 0.36, 0.07])),
        # playtest 032 (owner: "I want the jungle levels to look more green"): greenorange at 85 % moved mid grey only
        # 130/138/116. This one: grey 0.5 -> 109/141/115, skin 204/153/122 -> 183/167/108 (still warm), red stays red.
        ("jungle", "Jungle green: a clear overall green tint, red pulled down, skin still warm (playtest 032)",
         dict(wb=[0.93, 1.07, 0.96], contrast=0.2, sat=1.05,
              shadows=[-0.03, 0.07, 0.0], highs=[0.0, 0.03, -0.02], haze=[0.20, 0.45, 0.26, 0.12])),
    ],
    5: [
        ("coldblue", "Cold blue: blue white balance, less colour",
         dict(wb=[0.92, 0.98, 1.1], contrast=0.2, sat=0.72,
              shadows=[-0.01, 0.01, 0.05], highs=[0.0, 0.01, 0.03])),
        ("moonlit", "Moonlit: deep blue shadows, darker, grey-blue lights",
         dict(wb=[0.94, 0.98, 1.06], exposure=-0.15, contrast=0.28, sat=0.6,
              shadows=[-0.02, 0.0, 0.08], highs=[-0.01, 0.01, 0.03])),
        ("steel", "Steel blue: a subtle blue tint, crisper contrast",
         dict(wb=[0.96, 1.0, 1.05], contrast=0.32, sat=0.8,
              shadows=[-0.015, 0.005, 0.04], highs=[0.0, 0.01, 0.02])),
    ],
}

def all_candidates(ch):
    """[(id, label, params or None, kind)] kind: 'grade' | 'current' | 'none'."""
    out = [(c, l, p, "grade") for c, l, p in CANDIDATES[ch]]
    out.append(("current", "Current: today's built-in LevelGrade tones for this chapter", None, "current"))
    out.append(("none", "None: the game's own colours (no grade)", None, "none"))
    return out

def lut_for(ch, cid):
    import grade_lib
    for c, l, p, kind in all_candidates(ch):
        if c == cid:
            if kind == "current": return grade_lib.builtin_lut(ch)
            return grade_lib.lut_from_grade(p if kind == "grade" else None)
    raise KeyError(cid)
