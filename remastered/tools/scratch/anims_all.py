import zipfile,re,glob,collections
B="J:/SteamLibrary/steamapps/common/"
for g in ("Hitman 2 Silent Assassin","Hitman Contracts"):
    N=collections.Counter(); files=glob.glob(B+g+"/Scenes/*/*MAIN*.ZIP")
    for f in files:
        z=zipfile.ZipFile(f)
        for i in z.infolist():
            if i.filename.upper().endswith(".ANM"):
                d=z.read(i)
                for n in set(m.group().decode().strip() for m in re.finditer(rb"[A-Za-z0-9_\- ]{4,60}(?=\x00)",d)): N[n]+=1
    A=[n for n in N if re.match(r"(?i)(FA|UB|LB|ST|Stand|Sit|Lean)_?",n)]
    print("==",g,len(files),"levels,",len(N),"names")
    for p in ("FA_","UB_"):
        print(p,", ".join("%s(%d)"%(n[3:],N[n]) for n in sorted(N) if n.upper().startswith(p)))
    print("other:",", ".join(sorted(n for n in N if N[n]>=max(2,len(files)//3) and n[:3].upper() not in("FA_","UB_") and re.search(r"(?i)stand|look|idle|talk|point|guard|alert|call|wave|arm|smok|yawn|grumb|scare|warn|bor|think",n)))[:2500])
