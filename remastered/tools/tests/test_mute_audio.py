"""Headless test games with sound=True are inaudible: headless.py mutes exactly the game's own Windows audio session
(tools/re/muteaudio.py: Core Audio through ctypes; env C47_TEST_AUDIBLE=1 turns it off). No listening needed.
  1. muteaudio --selftest: a child process plays a near-silent tone, the parent mutes only that pid and reads IsMuted = True
     (and its own session is untouched); one session query takes well under a second.
  2. a real headless game with sound=True: within 40 s its audio session appears (the menu music) and is muted
     (IsMuted True, set by the daemon thread, not by the test); the game's pid is the only one touched.
  3. with C47_TEST_AUDIBLE=1 no muter thread is started (the escape hatch works).
Never moves the real mouse or sends keys to a real window. About 1 minute. Sound-less machines (no render device): part 1/2
report SKIP and pass."""
import os, subprocess, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); TOOLS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(TOOLS, "re"))
import headless, muteaudio

ok = True
def check(name, cond, extra=""):
    global ok; ok &= bool(cond); print("%-4s %s %s" % ("ok" if cond else "FAIL", name, extra))


def main():
    r = subprocess.run([sys.executable, os.path.join(TOOLS, "re", "muteaudio.py"), "--selftest"], capture_output=True, text=True, timeout=90)
    print(r.stdout.strip())
    check("selftest: a pid's session muted, query fast", r.returncode == 0)
    g = headless.Game(None, lock=True, timeout=150, own_profile=True, sound=True)
    try:
        t0 = time.time(); state = None
        while time.time() - t0 < 40:
            g.advance(1.0)
            state = muteaudio.is_muted(g.pid)
            if state is not None: break
        dt = time.time() - t0
        print("game pid %d: audio session %s after %.1f s" % (g.pid, "never appeared" if state is None else "found, IsMuted=%s" % state, dt))
        if state is None:
            print("SKIP the live check (no audio session: no render device or the game made no sound)")
        else:
            time.sleep(1.0); state = muteaudio.is_muted(g.pid)
            check("the game's audio session is muted by headless.py", state is True)
        names = [t.name for t in threading.enumerate()]
        check("muter thread for this game", ("c47-mute-%d" % g.pid) in names or state is None, str([n for n in names if "mute" in n]))
        t1 = time.time(); muteaudio.mute_pid(g.pid); check("one mute pass takes < 1 s", time.time() - t1 < 1.0, "(%.3f s)" % (time.time() - t1))
    finally:
        g.close()
    os.environ["C47_TEST_AUDIBLE"] = "1"
    check("C47_TEST_AUDIBLE=1: no muter thread", muteaudio.start_muter(os.getpid(), 0) is None)
    print("PASS" if ok else "FAIL"); sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
