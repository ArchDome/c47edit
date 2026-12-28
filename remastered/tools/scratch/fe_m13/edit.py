R="J:/GameDev/C47-wt/fire-escape/tools/"
def sub(f,*pairs):
    b=open(R+f,"rb").read(); crlf=b"\r\n" in b; t=b.decode("utf-8").replace("\r\n","\n")
    for a,c in pairs:
        assert t.count(a)==1,(f,t.count(a),a[:70]); t=t.replace(a,c)
    open(R+f,"wb").write((t.replace("\n","\r\n") if crlf else t).encode("utf-8")); print(f,"crlf" if crlf else "lf")
sub("tests/fire_escape_drive.py",
("self.min_hp = None; self.seen_hp = None; self.on_hit",
 "self.lost = 0.0                                         # seconds in which the game held 47: no part of a walk's time limit\n        self.min_hp = None; self.seen_hp = None; self.on_hit"),
('    def tick(self, n=1):\n',
 '''    def clock(self):
        """Game time in which 47 could move. A limousine scene holds him for 15.8 s, longer than go()'s 12: counted in, the
        limit ran out behind the scene and an open way read as "stuck" (12-27, landing 1600)."""
        return self.g.time() - self.lost

    def tick(self, n=1):
'''),
("            self.g.step(1); self.n += 1\n            if self.locked() and self.pos()[1] > -5000.0:\n",
 "            t0 = self.g.time(); self.g.step(1); self.n += 1\n            if self.locked() and self.pos()[1] > -5000.0:\n                self.lost += self.g.time() - t0\n"),
("self.face(x, z); end = self.g.time() + secs; best = 1e9; still = 0\n        while self.g.time() < end:",
 "self.face(x, z); end = self.clock() + secs; best = 1e9; still = 0\n        while self.clock() < end:"),
("        end = self.g.time() + secs; i = 0\n","        end = self.clock() + secs; i = 0\n"),
("                if self.g.time() > end:\n","                if self.clock() > end:\n"),
("self.w(True); end = self.g.time() + 8\n        while ok and self.g.time() < end and","self.w(True); end = self.clock() + 8\n        while ok and self.clock() < end and"),
("def place(g, pos, yaw=0.0):",
 '''def started(g):
    """The mission runs: the engine keeps 47's place. Under the briefing laptop it is still 0, 0, 0."""
    return float(np.abs(np.array(g.hero_pos())).sum()) > 1.0


def start_mission(g, state, wait, tries=8):
    """From the briefing laptop into the mission. state(): c47menu_sv_state; wait(secs). Its menu bit alone does not tell: C1_1's
    laptop plays the arrival behind it, shows no pointer then, and the Space pressed in it is lost (12-27: 6 of 6 games stood
    still). Raises when it does not start: with the laptop up, item messages sent to 47 crash the game (test_scope_zoom.give
    takes the message's number from the laptop's own table; hitmandlc+0xe5261)."""
    for _ in range(tries):
        if started(g) and not (state() >> 1) & 1: return
        print("the mission has not started yet"); g.briefing_power(); wait(4.0); g._hero = 0
    raise RuntimeError("the mission did not start: 47's place is %s, menu %d" % (tuple(g.hero_pos()), (state() >> 1) & 1))


def after_limousines(d, secs=200.0):
    """Waits until both limousine scenes are over (each holds 47 for 15 s and refuses a save). True: both seen."""
    n0 = len(d.locks); end = d.g.time() + secs
    while d.g.time() < end and not (len(d.locks) - n0 >= 2 and d.locks[-1][1] is not None): d.tick(30)
    return len(d.locks) - n0 >= 2 and d.locks[-1][1] is not None


def place(g, pos, yaw=0.0):'''))
sub("tests/test_fire_escape_saves.py",
('''        for i in range(6):                                          # the briefing laptop still up: saves are refused
            if not (call("c47menu_sv_state") >> 1) & 1: break
            print("a menu is still up: Esc"); g.press("esc"); tc.run(g, 5.0)
''','''        if not STOCK: D.start_mission(g, lambda: call("c47menu_sv_state"), lambda secs: tc.run(g, secs))
'''),
('''        if name == "walk":                                          # F5 on the steps, W held: the saved point leads his body
''','''        if name == "walk":                                          # F5 on the steps, W held: the saved point leads his body
            c["both limousine scenes are over (they refuse a save)"] = STOCK or D.after_limousines(d)
'''),
('''            if ts.quick_saves(): break
            if i % 10''','''            if ts.quick_saves():
                if name == "walk": c["saved at the first F5, still walking"] = i == 0
                break
            if i % 10'''))
sub("rr_fire_escape.py",
('''MSG_NEW = MSG_OLD + """''','''# The helicopter's arrival is a cut sequence (CutSequence03HeliArrive, 186 frames at 25 a second): it holds 47 for 7.4 s, 2.4 s after
# it he is shot. On this roof that is a sentence (12-27: held 3 m from the sniper's place, dead before the parapet), just
# after the screen told him to run. Here it is left out and the helicopter waits as long: it shoots no sooner, he can move.
HELD = (CAGE[0], ROOF[1], ROOF[2], ROOF[3], ROOF[4])    # the roof, the top landing and the first flight: where it can hit him
ARRIVE = 186 / 25.0 + 1.5                               # the sequence and the script's own sleep after it
ARRIVE_OLD = """			GeomObj.SendCommand(CutSequenceArrive, "CutSequence_Start");
"""
ARRIVE_NEW = """			// R&R: not while 47 is getting off the west roof: it would hold him there (rr_fire_escape.py)
			Vector vRRNow = GeomObj.GetObjectPos(iRefHitman);
			if (vRRNow.fy > %(hy).1f)
			{
				if (vRRNow.fx > %(hx0).1f && vRRNow.fx < %(hx1).1f && vRRNow.fz > %(hz0).1f && vRRNow.fz < %(hz1).1f)
				{
					Sleep(%(arrive).1f);
					SwitchState(AttackHitman);
				}
			}
""" + ARRIVE_OLD
_V.update(hx0=HELD[0], hx1=HELD[1], hz0=HELD[2], hz1=HELD[3], hy=HELD[4], arrive=ARRIVE)
MSG_NEW = MSG_OLD + """'''),
("         HELI: ((MSG_OLD, MSG_NEW % _V),)}","         HELI: ((MSG_OLD, MSG_NEW % _V), (ARRIVE_OLD, ARRIVE_NEW % _V))}"),
("the helicopter hits a 47 on the roof 18 s later, so he has to know at once. Only this\n",
 "the helicopter hits a 47 on the roof 18 s later, so he has to know at once; its arrival scene does not hold him there. Only this\n"))
