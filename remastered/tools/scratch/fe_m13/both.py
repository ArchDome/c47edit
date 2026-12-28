import sys,zipfile
sys.path.insert(0,"J:/GameDev/C47-wt/fire-escape/tools"); import rr_fire_escape as F
sys.path.insert(0,"J:/GameDev/C47-wt/shift-join/tools"); import rr_heli_hunt as H
z=zipfile.ZipFile("J:/GameDev/C47/Hitman Codename 47 GOG FRESH/C1_HongKong/C1_1.zip"); a=F.patch(z.read)
print("mine:",sorted(a)); b=H.patch(lambda m:a.get(m) or z.read(m)); print("hunt after mine:",sorted(b))
t=b[F.HELI].decode("latin-1"); print("wait kept:", "Sleep(8.94);" in t, "| scene start kept:", t.count("CutSequence_Start"))
i=t.find("state AttackHitmanFirstTime()"); print(t[i:i+1100])
