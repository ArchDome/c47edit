exec(open("J:/GameDev/C47/tools/scratch/fe_m13/edit.py").read().split('sub("tests/fire_escape_drive.py"')[0])
sub("tests/fire_escape_drive.py",
('''    from the briefing''','''    from the briefing''') if False else ("is lost (12-27: 6 of 6 games stood\n    still).","is lost (12-27: 4 of 4 games stood\n    still; that the arrival ate the key is the likely reason, not seen)."),
('''def after_limousines(d, secs=200.0):
    """Waits until both limousine scenes are over (each holds 47 for 15 s and refuses a save). True: both seen."""
    n0 = len(d.locks); end = d.g.time() + secs
    while d.g.time() < end and not (len(d.locks) - n0 >= 2 and d.locks[-1][1] is not None): d.tick(30)
    return len(d.locks) - n0 >= 2 and d.locks[-1][1] is not None
''','''def after_limousines(d, free=100.0):
    """Waits until both limousine scenes are over (each holds 47 for 15 s and refuses a save): two seen, or `free` seconds
    without one (the first can be over already; from a level's own start they came at 81 and 116 s)."""
    n0 = n = len(d.locks); t = d.clock()
    while len(d.locks) - n0 < 2 and d.clock() - t < free:
        d.tick(30)
        if len(d.locks) > n: n = len(d.locks); t = d.clock()
'''))
sub("tests/test_fire_escape_saves.py",('''            c["both limousine scenes are over (they refuse a save)"] = STOCK or D.after_limousines(d)
''','''            D.after_limousines(d)                                   # their scenes refuse a save: he would stand still by the time it came
'''))
