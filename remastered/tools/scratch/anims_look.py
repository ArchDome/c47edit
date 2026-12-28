import zipfile,re,sys,collections
B="J:/SteamLibrary/steamapps/common/"
for g in ("Hitman 2 Silent Assassin/Scenes/C2-1/C2-1__MAIN.ZIP","Hitman Contracts/Scenes/C02-1/C02-1_MAIN.ZIP"):
    z=zipfile.ZipFile(B+g); print("==",g)
    for i in z.infolist(): print("  ",i.filename,i.file_size)
    for i in z.infolist():
        if i.file_size>150_000_000: continue
        d=z.read(i)
        w=set(m.group().decode() for m in re.finditer(rb"[A-Za-z0-9_\-/\\\. ]{5,70}",d) if re.search(rb"(?i)chin|susp|scratch|think|wonder|lookaround|confus|gestur|investig|curio",m.group()))
        if w: print("  >>",i.filename,len(w),sorted(w)[:60])
