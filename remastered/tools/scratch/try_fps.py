"""Scratch: lockstep frames per wall second at different window resolutions."""
import os, sys, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "re"))
import headless
for res in sys.argv[1:] or ["640x480", "320x240", "160x120"]:
    try:
        g = headless.Game("C1_4", cmds=["god 1"], lock=True, res=res)
    except Exception as e:
        print(res, "failed:", e); continue
    try:
        g.step(30); t = time.time(); g.step(600); w = time.time() - t
        print("%-8s %5.0f fps  (%.1fx real time)" % (res, 600 / w, 600 / w / 30))
    finally:
        g.close()
