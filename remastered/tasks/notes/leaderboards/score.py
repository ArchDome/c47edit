"""Mission score (PROPOSAL, owner 2026-12-29): rating + time, x difficulty. python score.py = the table and its checks."""
RATING = {"Silent Assassin": 7000, "Badass Assassin": 7000, "Professional": 5500, "Hitman": 4000, "Butcher": 2500, "Mass Murderer": 1000}
TIME = 3000                                            # all of it at the gold time or faster, none at the bronze time or slower
DIFF = {"Mom": 50, "Easy": 100, "Normal": 150, "Professional": 200}      # %
GOLD = {"C1_1": (240, 720), "C1_2": (300, 900), "C1_4": (420, 1200), "C4_1": (240, 720)}   # tools/profile_trophies.py: first guesses, not timed

def score(mission, rating, secs, diff):
    g, b = GOLD[mission]
    t = TIME * max(0, min(b - g, b - secs)) // (b - g)
    return (RATING[rating] + t) * DIFF[diff] // 100

if __name__ == "__main__":
    for r in RATING: print("%-16s" % r, [score("C1_2", r, s, "Normal") for s in (300, 540, 720, 900)], "at 5:00 / 9:00 / 12:00 / 15:00")
    S = lambda r, s, d="Normal": score("C1_2", r, s, d)
    assert S("Professional", 300) > S("Silent Assassin", 900)            # speed can win one rating step ...
    assert S("Hitman", 300) <= S("Silent Assassin", 900)                 # ... never two (equal points: the better rating is ahead)
    assert S("Silent Assassin", 540) > S("Professional", 300)            # but not against a decent time
    assert S("Silent Assassin", 300, "Easy") < S("Silent Assassin", 900, "Professional")
