import sys,zipfile,struct
sys.path.insert(0,"J:/GameDev/C47/tools"); import anm_decode as A
B="J:/SteamLibrary/steamapps/common/"
z=zipfile.ZipFile(B+"Hitman 2 Silent Assassin/Scenes/C2-1/C2-1__MAIN.ZIP"); a=A.Anm(z.read([n for n in z.namelist() if n.endswith("ANM")][0]))
print("H2",len(a.sets),{t:[(len(s.maindata),len(s.multidata or []),len(s.subchunks)) for s in v][:3] for t,v in a.T.items() if t!=10})
s=a.sets[0]; print(s.maindata[:80],[(k.tag,len(k.maindata)) for k in s.subchunks][:4])
k=s.subchunks[0].maindata; o=struct.unpack("<%dI"%(len(k)//4),k); print(len(o),o[:6],[y-x for x,y in zip(o,o[1:])][:12])
for x in o[:3]: print(a.blob[x:x+64].hex(" ",4))
i=a.names4.find(b"UB_Grumble"); print("name off",i,hex(i),"in blob",[p for p in range(0,len(a.blob)-3,4) if struct.unpack_from("<I",a.blob,p)[0]==i][:6])
z=zipfile.ZipFile(B+"Hitman Contracts/Scenes/C02-1/C02-1_MAIN.ZIP"); a=A.Anm(z.read([n for n in z.namelist() if n.endswith("ANM")][0]))
for i in range(len(a.sets)):
    d=dict(a.records(i)); print(i,a.set_name(i)[-40:],len(d),"UB_Grumble" in d,"FA_State_suspicious" in d)
    if "UB_Grumble" in d and i<40:
        rec,b,r,p,_=A.decode(a,i,d["UB_Grumble"]); 
        if i<9: print("   ",len(r[0]),rec["fps"],[(a.name_at(x[0]),x[4][1],[round(v,1) for v in q[0]]) for x,q in zip(b,p)])
