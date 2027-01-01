p='tasks/AUTOPILOT.md'; t=open(p,encoding='utf-8',newline='').read()
def sub(o,n):
    global t
    assert t.count(o)==1,(t.count(o),o); t=t.replace(o,n)
sub("(WAITS FOR THE OWNER: choice of storyboard (coordinator 12-31); claim of the shift 20:26 dropped, measurements on branch boat-film)","(WAITS FOR THE OWNER: choice of storyboard (coordinator 12-31); stopped by the shift 20:26, branch boat-film de4eb5ddd, switches off, UNFINISHED. Boat, solid deck and ladder do not depend on the storyboard: climbed down and up by keys in the game, 8 of 8; not proven: save / load on the deck, a build with the switch on. The film has never played: both starts crashed (HitmanDlc+0x121c5f), cause unknown. notes/boat-film.md there)")
sub("(shift 12-31 20:26, helper, branch tranq-gun: only rounded off, switch off; its look WAITS FOR THE OWNER, the rifle comes after the hideout week (coordinator 12-31))","(parked by the shift 12-31 20:26, no live claim: branch tranq-gun 77a9dc353, switch off; the look and what a dart does to a person WAIT FOR THE OWNER, the rifle comes after the hideout week. One game: jaguar and pig asleep in 5 s, alive, no fee, Silent Assassin kept. Never run: picking it up, dart count, save / load, a build with it on. RED before any join: test_scene_budget_static 230 of 227 (b11 itself passes), its own names must get out of the save. notes/tranq-gun-build.md there)")
t=t.replace("- [>] (parked by the shift 12-31 20:26","- [!] (parked by the shift 12-31 20:26")
open(p,'w',encoding='utf-8',newline='').write(t)
