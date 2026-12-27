"""Remastered and Restored: which characters are a mission's TARGETS, for the rating system (rating.rs).

Data, not code: build_mod.py writes it into c47menu.ini as [RatingTargets] <level tag> = group-name prefixes (case
insensitive, comma separated) and [Rating] NoRating = level tags without a rating. The plugin matches the group name of
each dead character (the "RedDragonMember#door0" style name) against its level's list. Killing a target never costs
Silent Assassin; every other death does. Custom missions / other builds only need another line here (or in the ini).

Sources: the game's own objectives (Setup/locale.zip resources, <level>/post_laptop/objectives: "Eliminate ...") matched
to the characters present in each level (headless run, group names). Rules from the project owner's design:
- only REQUIRED kills are targets: an optional bodyguard kill counts as a non-target kill;
- C1_2's objective is "Eliminate all Blue Lotus members": every Blue Lotus character (and the limo driver) is a target;
- C1_1: the Blue Lotus negotiator must SURVIVE (a non-target: killing him fails the mission anyway);
- C1_3 has two kill objectives: the chief of police and the (single) Red Dragon member, the negotiator;
- C1_4 "TriadLeader" = Lee Hong; C2_2 Boris; C3_1 Frantz Fuchs; C4_3 the drug lord;
- C5_1 "Eliminate doctor Kovacs": no code completes it; the target is the ProfAss.sdl
  character (re-objectives notes), object name Scientist_Assistant (script side verified, name not read live);
- C0_1 (training) has no rating; C2_1, C4_1, C4_2, C5_2 have no kill objective (empty list: every kill counts).
"""
NO_RATING = ["C0_1"]
# C5_2: Scientist.sdl (Ort-Meyer, the target) and Clone.sdl (the 48 clones) override Dead, so the script counters never see
# them and the dead-flag poll would count all of them as guards (SA impossible). Default (owner may change): every death in
# these levels counts as a target kill, so the clones do not cost Silent Assassin. Object names not read live yet.
IGNORE_KILLS = ["C5_2"]
TARGETS = {
    "C1_1": ["RedDragon_ChiefNegotiator"],
    "C1_2": ["BlueLotus", "LimoDriver"],
    "C1_3": ["PoliceChief", "RedDragonMember"],
    "C1_4": ["TriadLeader"],
    "C2_2": ["Boris"],
    "C3_1": ["Frantz Fuchs"],
    "C4_3": ["Drug_Lord"],
    "C5_1": ["Scientist_Assistant"],
}

# the rating ladder (tasks/SPEC_RATING.md section 3): penalty = sum of weight x count; Silent Assassin first; then the
# first rung whose penalty maximum AND civilian maximum both hold; else Mass Murderer. Tune here or in c47menu.ini.
WEIGHTS_INI = ("WeightCivilian=20\nWeightGuard=4\nWeightBody=3\nWeightWitness=2\nWeightSpotted=6\nWeightAlarm=8\n"
               "ProfessionalMax=20\nProfessionalCivilians=0\nHitmanMax=50\nHitmanCivilians=1\nButcherMax=100\nButcherCivilians=4\n"
               "BadassSlips=1\n"
               "BadassMinKills=1\n")
# The slow-mo meter (c47menu slowmo.rs; owner, playtest 022): off by default. Refills are percent of the bar.
SLOWMO_INI = ("; [SlowMo] Meter=1: bullet time (F / Scroll Lock / pad Y) costs a bar, bottom left, called Focus; a full bar lasts\n"
              ";   Seconds of real time, an empty bar ends bullet time. Refills (percent of the bar, owner 12-23: twice the old\n"
              ";   15/35/30/60): Kill = a gun kill that was not a headshot, Headshot = a headshot kill, Takedown = any other kill\n"
              ";   or a sedated non-target, Objective = an objective done. Start = the bar at a mission start. Passive refill:\n"
              ";   an empty bar fills on its own in RegenEasy / RegenNormal / RegenPro seconds of game time at that difficulty\n"
              ";   (0 = none); it pauses while Focus is in use. Needs [Menu] Rating=1. Read at each level load.\n"
              "[SlowMo]\nMeter=0\nSeconds=3\n"
              "Kill=30\n"
              "Headshot=70\n"
              "Takedown=60\n"
              "Objective=120\n"
              "Start=100\n"
              "RegenEasy=45\n"
              "RegenNormal=150\n"
              "RegenPro=0\n")

def ini_text():
    t = SLOWMO_INI + ("; [Rating] NoRating: levels without a rating (no circle). [RatingTargets]: per level, the group-name prefixes of the\n"
         ";   characters whose death is a mission target (killing one keeps Silent Assassin). Written by build_mod.py from\n"
         ";   tools/rating_targets.py.\n"
         "[Rating]\nNoRating=%s\nIgnoreKills=%s\n" % (",".join(NO_RATING), ",".join(IGNORE_KILLS)) + WEIGHTS_INI + "[RatingTargets]\n")
    for k, v in TARGETS.items(): t += "%s=%s\n" % (k, ",".join(v))
    return t
