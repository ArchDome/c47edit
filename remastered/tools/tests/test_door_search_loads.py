r"""The keyhole's door search (keyhole.rs) runs on a thread of its own; a load or restart frees the level under it.

C1_4 from the menu (88 doors), 47 put in front of the meeting-room door. Per round: the search is slowed down so that it
lasts for seconds (c47menu_keyhole_do 5000000 + ms), started again (3), and while it runs F9 (even rounds) or F11 F11
(odd rounds) is pressed. Each round then needs: the game alive, the interrupted search's result dropped, the doors found
again by the search thread (not by a scan on the game thread), and K at the door peeks through it.
python tests/test_door_search_loads.py [--rounds 20]
"""
import os, struct, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(TOOLS, "re"), TOOLS, HERE]
import headless, test_checkpoint as tc, test_keyhole as tk, test_quick_restart as qr, test_saves_c1_4 as sc
RUN_ALONE = True
ROUNDS = int(sys.argv[sys.argv.index("--rounds") + 1]) if "--rounds" in sys.argv else 20

def main():
    asi = tk.plugin(); bad = []; done = [0, 0]
    g = headless.Game(None, lock=True, timeout=240, own_profile=True, plugins=[asi])
    call = lambda nm, *a: g.plugin_call(asi, nm, a)
    try:
        g.KEYS["k"] = (0x4B, 0x25)
        k = g.p.modules()["kernel32.dll"] + headless.Game._k32["GetProcAddress"]
        ex = lambda n: g.remote.call(k, (g.plugin_handles[asi], g.remote.alloc(n + b"\0")))
        kh, wk = ex(b"c47menu_keyhole"), ex(b"c47menu_door_walks")
        st = lambda: struct.unpack("<32I", g.p.read(kh, 128)); walks = lambda: struct.unpack("<8I", g.p.read(wk, 32))
        sc.to_level(g); tc.wait_ready(g, False); call("c47menu_sv_set_difficulty", 0); g.cmd("god 1"); g.cmd("invisible 1"); tc.run(g, 2)
        def at_door():
            """doors listed, and K at the door peeks; -> (doors, peek, seconds until the doors were there)"""
            g._hero = 0; tc.move(g, g.hero(), tk.START); tc.run(g, 0.8); tk.face(g, 0.0); tc.run(g, 0.8); t = time.time()
            while st()[10] == 0 and time.time() - t < 45: tc.run(g, 0.25)
            w = time.time() - t; tc.run(g, 0.6); n = st()[10]; g.press("k"); tc.run(g, 0.4); on = st()[0]
            if on: g.press("k"); tc.run(g, 0.4)
            return n, on, w
        r = at_door(); print("start: doors %d, peek %d, %.1f s, walks %s" % (r + (walks()[:5],)), flush=True)
        if not (r[0] and r[1]): bad.append("start")
        g.press("f5"); tc.run(g, 2)
        for i in range(ROUNDS):
            how = "F9" if i % 2 == 0 else "restart"; call("c47menu_keyhole_do", 5_000_000 + 60); w0 = walks(); call("c47menu_keyhole_do", 3)
            t = time.time()
            while walks()[0] == w0[0] and time.time() - t < 20: tc.run(g, 0.1)
            tc.run(g, 0.5); w1 = walks(); running = w1[0] > w0[0] and w1[1] < w1[0]; g.take_log()
            if how == "F9":
                loads0 = (call("c47menu_sv_dbg") >> 8) & 0xff; g.press("f9"); ok = sc.wait_load(g, call, loads0, "round %d" % i)
            else:
                qr.f10(g); g.advance(1.0); qr.f10(g); ok = False; seen = []; t = time.time()
                while time.time() - t < 240 and g.alive():
                    tc.run(g, 0.25); seen += [l for l in g.take_log() if "cene" in l]
                    if any("Prescene push" in s for s in seen) and seen[-1].rstrip().endswith("C1_4_Laptop"): ok = True; break
                if ok: g.advance(2); g.briefing_power(); g.advance(4); tc.wait_ready(g, False)
            if not g.alive(): bad.append("round %d (%s): the game is gone" % (i, how)); break
            call("c47menu_keyhole_do", 5_000_000); w2 = walks()
            if how == "restart": g.cmd("god 1"); g.cmd("invisible 1"); tc.run(g, 2)
            n, on, w = at_door(); w3 = walks()
            good = ok and running and w3[2] > w1[2] and n > 0 and on == 1 and w3[4] == w0[4]
            done[i % 2] += 1; print("round %2d %-7s search running %d, load %d, dropped +%d, doors %d after %.1f s, peek %d, game-thread scans +%d  %s"
                                    % (i, how, running, ok, w3[2] - w1[2], n, w, on, w3[4] - w0[4], "ok" if good else "BAD"), flush=True)
            if not good: bad.append("round %d (%s)" % (i, how))
    finally: g.close()
    print("%d F9, %d restarts; faults: %s" % (done[0], done[1], bad or "none")); print("FAIL" if bad else "PASS"); sys.exit(1 if bad else 0)

if __name__ == "__main__": main()
