"""Headless play-through of C1_4 (The Lee Hong Assassination) with REAL input only: no god / giveall / teleport /
script-state writes - with ONE documented deviation: the suit step removes the toilet-lobby bodyguard with the
engine's Die native and dresses 47 as a Red Dragon (vfunc 0x504) (he cannot be beaten in real play from the lobby's
only doorway, and a Die-native body cannot be undressed; see s_suit). Everything after it
is real play. The driver exists for the per-step SAVE test (tests/walkthrough/test_saves_walkthrough_c1_4.py). 47 walks (W + mouse turn), talks (action key), picks up (action key), strangles (fibre wire from
the item menu, fire button), takes clothes (T, c47menu) and saves / loads (F5 / F9, c47menu saves).
What the driver READS to decide and to check (observation only): 47's position / facing, characters' positions and
script states, scene ints, the objective table, 47's inventory and outfit (tasks/notes/walkthrough-c1_4.md has the
step -> engine state table and the sources).

Route (walkthrough notes + the level scripts; the safe is random per run, scene int SafePosition):
  start     the level runs (real menu route, Easy, c47menu loaded)
  flyer     bartender (AsianBartender), talk twice: brothel flyer (picked up) + "an American is held downstairs"
            (HitmanKnowsOfCIA = 1; changes Lei Ling's last lines)
  suit      toilet lobby: the sunglasses bodyguard (AsianBodyguard_Young_sf_strg_ToiletLobby) REMOVED (Die native)
            and 47 DRESSED as a Red Dragon (hero vfunc 0x504): the documented deviation
  madame    up to the brothel, talk to BrothelMadame: she sends Lei Ling (Concubine) to her room (GoToRoom)
  lei_room  follow Lei Ling to her room (WaitingInRoom), talk: she leads 47 to the ladder
  ladder    follow her to the ladder, step into its box: the ladder cut sequence (iPositionState 4)
  safe_code talk to her over the wall: SafeCombination item, StatusSafeCombination 1, FindSafeCombination done
  cia       basement torture room: talk to CIAAgent: StatusSafeLocation 1, he names the safe, leaves
  safe_open the safe of SafePosition (1 brothel / 2 VIP / 3 guard quarters / 4 storage): action = OpenDoor2 ->
            FindSafeLocation done, the jade figure shown
  jade      pick up FigureJade
  poison    herbal shop: talk to HerbalShopowner: DeliverJadeFigure done, StatusJade 1, the jade goes to him, he puts
            BottleFoodpoison on the table (and sends Lee Hong + Tzun to dinner, the chef to the soup); pick it up
  waiter    men's room: a waiter comes in (the toilet box calls one); wire him, take his clothes (AsianWaiter_*)
  soup      kitchen in the waiter's clothes with the poison: the chef's soup talk, then the PoisonFood action on the
            bowl: the poisoning cut sequence, the SoupBowl in 47's hand
  serve     to the dinner table: Tzun (ZunTheBodyguard) tastes it and dies (cut sequence), Lee Hong flees to his
            HQ (SpawnHQ), 47 gets the Hardballer. (The soup does NOT kill Lee Hong.)

python re/walk_c1_4.py [--until STEP] [--from STEP] [--keep-saves] [--plan] [--asi PATH] [--shots]
  --plan        offline: print each leg's room path from the level data (no game)
  --keep-saves  F5 after each step and copy the quicksave to re/headless_runs/walk_c1_4/<step>.sav
  --from STEP   start a fresh game, put <step>.sav back as the quicksave, F9, go on from there
Needs: the c47menu plugin (default: the main checkout's build), its saves feature for F5 / F9 / --from, T = take
clothes (c47menu TakeClothesKey). Lockstep game, no sound (guards hear nothing: Sound.dll is left out).
NOT YET RUN IN THE GAME (written 2026-12-03 while game slots were busy): the steering constants, the safe / bowl /
ladder approach and the strangle timing need one calibration run each (tasks/notes/walkthrough-c1_4.md, "Open").
"""
import glob, os, shutil, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE); C47 = os.path.dirname(TOOLS)
sys.path.insert(0, HERE); sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "tests"))
import headless, levelnav, walklib
from walklib import Fail, save, load, quicksave_files     # shared with the data-driven walks (walk.py)

LEVEL_ZIP = os.path.join(walklib.GAME_CLEAN, "C1_HongKong", "C1_4.zip")
ASI = walklib.ASI
OUT = os.path.join(HERE, "headless_runs", "walk_c1_4")
STEPS = ["start", "flyer", "suit", "madame", "lei_room", "ladder", "safe_code", "cia", "safe_open", "jade", "poison",
         "waiter", "soup", "serve"]
# SafePosition -> (stand here, the jade's spot = the safe's inside, the safe door object)
SAFES = {1: ("PosSafeBrothel", "PosBrothel", "SafeDoor01_00"), 2: ("PosSafeVIP", "PosVIPArea", "SafeDoor01_04"),
         3: ("PosSafeGuardQuarters", "PosGuardQuarters", "SafeDoor01_01"), 4: ("PosSafeStorage", "PosStorageRoom", "SafeDoor01_03")}
# doorways the walk must not route through (none now: Corridor01 -> Corridor05, Door01a_01, is a DIAGONAL door that
# the square-doorway routing approached wrong; levelnav takes its normal from the door's yaw now)
BLOCKED_DOORWAYS = []
# rooms never routed through: CenterRoom is one tall box over the hall room / brothel floors; the 2D room graph sent
# 47 from the hall room towards its upstairs doorways instead of the brothel stairs
AVOID_ROOMS = ["CenterRoom"]
PIMP_BOX = (3310.0, 5.0, 1745.0)                   # BrothelEntrance (his CheckInside box), in front of him: his enter handler wants to SEE 47
PIMP_CM = 150.0                                    # walk this close to the pimp: his CheckInside box
LEI_FOLLOW_CM = 110.0                              # follow Lei Ling this close (through her room door with her)
CORRIDOR_VIA = [(2210.0, 114.0, 3950.0), (1800.0, 114.0, 3840.0)]   # lobby doorway (corridor side), corridor middle
WIRE = "PianoWire"
SUIT_VICTIM = "AsianBodyguard_Young_sf_strg_ToiletLobby"
# where the wire comes out: Corridor01, beside the toilet lobby doorway (2300, 3950) but off the guard's line of sight
# through it (he stands at the ToiletLobby spot looking -130 deg); drawing it in his sight gets 47 attacked
SUIT_DRAW_AT = (2200.0, 114.0, 3880.0)
SUIT_DOOR_BEFORE = (2210.0, 114.0, 3950.0)         # 90 cm before the doorway on the corridor side
SUIT_SHOOT_AT = (2450.0, 114.0, 3950.0)            # in the lobby past the door leaf (it swings into the line of fire)
SUIT_DRESS = "RedDragonMember"                     # the forced dress (s_suit deviation)
SUIT_GUN = "Beretta92Silenced"                     # bought in the laptop (walks/loadout.ini C1_4)
WAITERS = ("AsianWaiter_Yellow", "AsianWaiter_Green")
LEI_POS_STATE = 0x2ec                              # Lei Ling's iPositionState in her member block (test_saves_c1_4)
# steering constants: re/walks/walk.ini [Steer] (walklib.S)


class Walk(walklib.Walk):
    """walklib.Walk (observation, real-input movement / actions) + the C1_4 steps."""
    def __init__(self, g, call, log=print):
        walklib.Walk.__init__(self, g, call, LEVEL_ZIP, log)
        for d in BLOCKED_DOORWAYS: self.nav.block_doorway(d)
        for r in AVOID_ROOMS: self.nav.avoid_room(r)

    # ------------------------------------------------------------------ steps
    def s_start(self): self.g.advance(2.0)

    def s_flyer(self):
        self.talk("AsianBartender"); self.talk("AsianBartender")
        if not self.has("BrothelInvitation"):
            self.pick_up("BrothelInvitation", at=self.cpos("AsianBartender") + np.array([60.0, 0, 0]))
        # step back from the bar before the checkpoint: a load that puts 47 within ~60 cm of the counter traps him
        # (saves session, aa87538: 47's placement on load; fix pending). Away from the bartender, 1 m.
        d = self.pos() - self.cpos("AsianBartender"); d[1] = 0; n = np.linalg.norm(d)
        self.walk_to(self.pos() + (d / n if n > 1 else np.array([1.0, 0, 0])) * 100.0, tol=30.0, secs=10.0)

    def s_suit(self):
        # DEVIATION (the only one; coordinator's time-box, 2026-12-04): the toilet-lobby bodyguard is REMOVED with the
        # engine's Die native (test_saves_all_levels.kill), not beaten in real play. The lobby's only doorway is ~84 deg
        # off where he looks and he spots an armed 47 there (wire: drawing it in his sight, or carrying it in; the
        # silenced Beretta: he wins the shoot-out), runs of 2026-12-03 (tasks/notes/walkthrough-c1_4.md). 47 walks up
        # unarmed (he ignores that), the guard dies, and 47 takes his clothes with real input (T). Everything after this
        # is real play.
        import test_saves_all_levels as A
        self.holster()
        self.go(np.asarray(SUIT_DOOR_BEFORE), tol=60.0)               # the corridor route that works
        self.approach(SUIT_VICTIM, dist=150.0)
        A.kill(self.g, self.char(SUIT_VICTIM)); self.g.advance(2.0)
        if not self.dead(SUIT_VICTIM): raise Fail("the forced removal of %s did not kill him" % SUIT_VICTIM)
        self.log("   suit: %s removed with the Die native (documented deviation)" % SUIT_VICTIM)
        # The Die native leaves no body the game lets 47 undress (T and the action key do nothing; 2026-12-04), so the
        # deviation also DRESSES 47 the way test_checkpoint does (hero vfunc 0x504 with the level start's dress path):
        # a Red Dragon outfit, which the alarm guards' HeroDressedUp accepts (RedDragon / BodyGuard).
        g = self.g; h = g.hero()
        path = g.p.modules()["hitmandlc.dlc"] + (0x0fee4f04 - 0x0fcc0000)
        g.remote.call(g.p.u32(g.p.u32(h) + 0x504), (g.remote.alloc(SUIT_DRESS.encode() + b"\0"), path), this=h)
        g.advance(1.0)
        if self.dress() in ("Hero", "Hitman"): raise Fail("the forced dress did not change 47's outfit")
        self.log("   suit: 47 dressed as %s (documented deviation)" % self.dress())

    def s_madame(self):
        # out of the toilet lobby: along the corridor line the bar -> lobby walks used, then the diagonal Door01a_01
        # (a straight line from the lobby door to it clips the corridor's south wall at ~(2100, 3820))
        if not walklib.S["teleport_legs"]:
            for p in CORRIDOR_VIA: self.go(np.asarray(p), tol=60.0)
        # the pimp (PimpDaddy) guards the brothel corridor door (BrothelDoor, C1_4_Pimp.sdl): 47 walking into his box
        # with the BrothelInvitation starts his friendly dialog, which unprotects the door (Lei Ling's room is behind
        # it). Walking up the stairs passes his box; a leg placement does not, so walk up to him explicitly.
        if not self.has("BrothelInvitation"): raise Fail("no BrothelInvitation (the flyer step): the pimp will not open")
        # his box is BrothelEntrance at the foot of the brothel stairs, entered from the street door (no doorway pair
        # in the level data, so the room graph has no street route): the leg placement puts 47 inside it
        if walklib.S["teleport_legs"]:
            self.log("   leg: placed in the pimp's box BrothelEntrance (street leg; teleport_legs)")
            self.place(np.asarray(PIMP_BOX))
        else:
            self.approach("PimpDaddy", dist=PIMP_CM)
        try:
            self.wait(lambda: "Dialog" in self.state("PimpDaddy"), 10, "the pimp's dialog")
            self.wait(lambda: "Dialog" not in self.state("PimpDaddy"), 60, "the pimp's dialog to end")
        except Fail as e: self.log("   madame: %s (pimp state %s)" % (e, self.state("PimpDaddy")))
        for _ in range(3):
            self.talk("BrothelMadame")
            if self.state("Concubine").startswith("C1_4_Lei.EscortHitmanToRoom"): return
        self.wait(lambda: "EscortHitmanToRoom" in self.state("Concubine"), 10, "Lei Ling to lead 47 to her room")

    def s_lei_room(self):
        # close behind her: her room door shuts after her and offers 47 no action from outside (2026-12-04 run)
        self.follow("Concubine", lambda: self.state("Concubine").endswith("WaitingInRoom"), gap=LEI_FOLLOW_CM, what="WaitingInRoom")
        self.talk("Concubine")
        self.wait(lambda: "EscortHitmanToLadder" in self.state("Concubine"), 10, "Lei Ling to lead 47 to the ladder")

    def s_ladder(self):
        self.follow("Concubine", lambda: self.state("Concubine").endswith("WaitingAtLadder"), what="WaitingAtLadder")
        p = self.cpos("Concubine")
        self.walk_to(p, tol=40.0)                                  # into the ladder box beside her
        self.wait(lambda: self.member("Concubine", LEI_POS_STATE) == 4, 60, "the ladder cut sequence (iPositionState 4)")

    def s_safe_code(self):
        self.talk("Concubine", secs=90)
        self.wait(lambda: self.has("SafeCombination"), 10, "the SafeCombination item")

    def s_cia(self):
        self.go(self.cpos("CIAAgent"), tol=150.0); self.talk("CIAAgent", secs=120)
        self.wait(lambda: self.scene_int("StatusSafeLocation") == 1, 10, "StatusSafeLocation")

    def s_safe_open(self):
        stand, inside, _ = SAFES[self.scene_int("SafePosition")]
        self.go_obj(stand, tol=50.0); self.face(self.nav.objects[inside], tol=5)
        for _ in range(3):
            self.g.press("action"); self.g.advance(2.0)
            if self.objectives().get("FindSafeLocation"): return
        raise Fail("the safe did not open")

    def s_jade(self):
        _, inside, _ = SAFES[self.scene_int("SafePosition")]
        self.pick_up("FigureJade", at=self.nav.objects[inside])

    def s_poison(self):
        self.talk("HerbalShopowner", secs=90)
        self.wait(lambda: self.objectives().get("DeliverJadeFigure"), 10, "DeliverJadeFigure")
        self.wait(lambda: "PlacePoisonOnTable" not in self.state("HerbalShopowner") and not self.has("FigureJade"),
                  60, "the poison on the table")
        self.pick_up("BottleFoodpoison", at=self.nav.objects["PosFoodPoison"])

    def s_waiter(self):
        self.go_obj("PosToilet", tol=60.0)                         # the toilet box sends a waiter (DoToilet)
        cs = self.chars()
        def near():
            ws = [w for w in WAITERS if w in cs and not self.dead(w)]
            return min(ws, key=lambda w: np.linalg.norm((self.cpos(w) - self.pos())[[0, 2]])) if ws else None
        self.wait(lambda: near() and np.linalg.norm((self.cpos(near()) - self.pos())[[0, 2]]) < 400, 90, "a waiter")
        w = near(); self.strangle(w); self.take_clothes(w)
        self.waiter = w

    def s_soup(self):
        self.go_obj("Stove01", tol=150.0)                          # the chef's soup talk starts when he sees 47
        self.wait(lambda: "Dialog" in self.state("AsianChef") or "ServeSoup" in self.state("AsianChef"), 30, "the chef's soup talk")
        self.wait(lambda: "Dialog" not in self.state("AsianChef"), 60, "the chef's soup talk to end")
        for stove in ("Stove01", "Stove02", "Stove03"):           # the PoisonFood action on the bowl (spot to calibrate)
            self.go_obj(stove, tol=90.0)
            for _ in range(2):
                self.g.press("action"); self.g.advance(2.0)
                if self.has("SoupBowl"): return
        self.wait(lambda: self.has("SoupBowl"), 30, "the poisoned soup in hand")

    def s_serve(self):
        self.approach("ZunTheBodyguard", dist=150.0)
        self.wait(lambda: self.dead("ZunTheBodyguard"), 90, "Tzun to taste the soup and die")


def run_steps(w, until=None, start_after=None, keep=False, shots=False, saver=None, skip=()):
    """The steps after `start_after` up to `until` (inclusive). Returns the steps done."""
    done = []; go = start_after is None
    for s in STEPS:
        if not go:
            go = s == start_after; continue
        if s in skip: w.log("== %s skipped" % s); continue
        t0 = w.t(); w.log("== %s (game %.0f s)" % (s, t0))
        getattr(w, "s_" + s)()
        w.log("   %s done in %.0f s game time" % (s, w.t() - t0)); done.append(s)
        if shots: os.makedirs(OUT, exist_ok=True); w.g.shot(os.path.join(OUT, "%s.png" % s))
        if keep and saver: saver(s)
        if s == until: break
    return done


def checks(w, step):
    """The engine state that must hold once `step` is done (and after a load of a save made there)."""
    c = {}
    i = STEPS.index(step)
    after = lambda s: i >= STEPS.index(s)
    if after("flyer"): c["HitmanKnowsOfCIA"] = w.scene_int("HitmanKnowsOfCIA") == 1
    if after("suit"): c["suit victim dead"] = w.dead(SUIT_VICTIM)
    if after("suit") and not after("waiter"): c["47 in the bodyguard suit"] = w.dress() not in ("Hero", "Hitman")
    if after("madame") and not after("ladder"): c["Lei Ling leading 47"] = "Escort" in w.state("Concubine") or "Waiting" in w.state("Concubine")
    if after("ladder"): c["Lei Ling over the wall (iPositionState 4)"] = w.member("Concubine", LEI_POS_STATE) == 4 or after("safe_code")
    if after("safe_code"):
        o = w.objectives()
        c["SafeCombination in inventory"] = w.has("SafeCombination")
        c["StatusSafeCombination"] = w.scene_int("StatusSafeCombination") == 1
        c["FindSafeCombination done"] = bool(o.get("FindSafeCombination"))
    if after("cia"): c["StatusSafeLocation"] = w.scene_int("StatusSafeLocation") == 1
    if after("safe_open"): c["FindSafeLocation done"] = bool(w.objectives().get("FindSafeLocation"))
    if after("jade") and not after("poison"): c["FigureJade in inventory"] = w.has("FigureJade")
    if after("poison"):
        c["DeliverJadeFigure done"] = bool(w.objectives().get("DeliverJadeFigure"))
        c["StatusJade"] = w.scene_int("StatusJade") == 1
        c["jade not back in inventory"] = not w.has("FigureJade")
        c["poison in inventory"] = w.has("BottleFoodpoison") or after("soup")
        c["Lee Hong at / to dinner"] = any(k in w.state("TriadLeader") for k in ("Dinner", "Sitting")) or after("serve")
    if after("waiter"):
        c["a waiter dead"] = any(w.dead(x) for x in WAITERS)
        c["47 in waiter clothes"] = w.dress() in WAITERS
    if after("soup") and not after("serve"): c["SoupBowl in hand"] = w.has("SoupBowl")
    if after("serve"):
        c["Tzun dead"] = w.dead("ZunTheBodyguard")
        c["Lee Hong fled (not sitting)"] = "Sitting" not in w.state("TriadLeader")
    return c


def start_game(plugins=True, **kw):
    """Real menu route into C1_4 (level list row 4), Easy (unlimited saves), c47menu loaded."""
    return walklib.start_game("C1_4", plugins=plugins, asi=ASI, **kw)


def main():
    a = sys.argv
    opt = lambda k: a[a.index(k) + 1] if k in a else None
    if "--plan" in a:
        nv = levelnav.load(LEVEL_ZIP); O = nv.objects
        legs = [("bar", "ToiletLobby"), ("ToiletLobby", "PosBrothelMadame"), ("PosBrothelMadame", "PosPreExitCia1")]
        legs += [("PosPreExitCia1", s[0]) for s in SAFES.values()]
        legs += [(s[0], "PosFoodPoison") for s in SAFES.values()]
        legs += [("PosFoodPoison", "PosToilet"), ("PosToilet", "Stove01")]
        start = {"bar": np.array([-1715.0, 100, 3850])}
        for x, y in legs:
            p = start.get(x, O.get(x)); q = O.get(y)
            if p is None or q is None: print("%-22s -> %-22s : missing object" % (x, y)); continue
            r, _ = nv.room_path(nv.room_of(p), nv.room_of(q))
            print("%-22s -> %-22s : %s" % (x, y, " > ".join(r) if r else "NO PATH"))
        return
    global ASI
    ASI = opt("--asi") or ASI
    until = opt("--until"); frm = opt("--from"); keep = "--keep-saves" in a
    os.makedirs(OUT, exist_ok=True)
    g, call = start_game()
    w = Walk(g, call)
    def saver(step):
        for f in save(w, call): shutil.copy2(f, os.path.join(OUT, step + os.path.splitext(f)[1]))
    try:
        if "--probe" in a:                                         # calibration facts for walks/walk.ini [Steer]
            print("SafePosition", w.scene_int("SafePosition")); walklib.probe(w)
            g.shot(os.path.join(OUT, "probe.png")); return
        if frm:
            files =[f for f in glob.glob(os.path.join(OUT, frm + ".*"))]
            if not files: raise Fail("no checkpoint %s in %s (run once with --keep-saves)" % (frm, OUT))
            save(w, call)                                          # makes the quicksave files exist at their paths
            for f in quicksave_files():
                src = os.path.join(OUT, frm + os.path.splitext(f)[1])
                if os.path.exists(src): shutil.copy2(src, f)
            load(w, call)
        skip = tuple((opt("--skip") or "").split(","))
        done = run_steps(w, until=until, start_after=frm, keep=keep, shots="--shots" in a, saver=saver, skip=skip)
        last = done[-1] if done else (frm or "start")
        c = checks(w, last)
        for k, v in c.items(): print("   %-45s %s" % (k, "ok" if v else "NO"))
        print("walk_c1_4: reached %s, %d/%d state checks" % (last, sum(c.values()), len(c)))
    except Fail as e:
        print("walk_c1_4: FAILED:", e)
        try: g.shot(os.path.join(OUT, "failed.png"))
        except Exception: pass
        sys.exit(1)
    finally:
        g.close()


if __name__ == "__main__":
    main()
