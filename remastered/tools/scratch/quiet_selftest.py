import subprocess, sys, time, threading
import quiet_tests as q
q.is_test = lambda p: p.lower().endswith("python.exe")
tone = "import winsound,io,wave,struct,math\nb=io.BytesIO();w=wave.open(b,'wb');w.setnchannels(1);w.setsampwidth(2);w.setframerate(11025)\nw.writeframes(b''.join(struct.pack('<h',int(20*math.sin(i/8))) for i in range(22050)));w.close()\nwinsound.PlaySound(b.getvalue(),winsound.SND_MEMORY)"
with q.M._Com():
    q.listen()
    for k in range(2):
        c = subprocess.Popen([sys.executable, "-c", tone]); time.sleep(1.2)
        print("run", k, "session muted now:", q.M.is_muted(c.pid)); c.wait()
    print("\n".join(q.LOG) or "NO NOTICE CAME")
    c = subprocess.Popen([sys.executable, "-c", tone]); time.sleep(0.8); q.M.unmute_pid(c.pid); c.wait(); print("python left unmuted again")
