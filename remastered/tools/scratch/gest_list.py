import sys,struct; sys.path.insert(0,"J:/GameDev/C47-wt/suspicion-gestures/tools/scratch/sg"); import sglib as G
B="J:/SteamLibrary/steamapps/common/"
P={"h2":B+"Hitman 2 Silent Assassin/Scenes/C2-1/C2-1__MAIN.ZIP","hc":B+"Hitman Contracts/Scenes/C02-1/C02-1_MAIN.ZIP"}
for g,p in P.items():
    a=G.load(g,p)
    for i in range(len(a.sets)):
        r=list(a.records(i)); n={x for x,_ in r}
        if "UB_Grumble" in n:
            print("==",g,i,a.set_name(i)[-34:],len(n)); print("  ",", ".join("%s %.1f"%(x,G.frames(g,a,m)/25) for x,m in sorted(r) if not x.startswith(("Reload","UB_Reload","UB_Hold","Hit","Die","UB_Hit","UB_Tighten","Death","Climb"))))
