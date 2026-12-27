import zipfile,glob,re,os
G='J:/GameDev/C47/Hitman Codename 47 GOG FRESH'; pat=re.compile(rb'(?:briefing|your target|Mr\. ?47|client)',re.I)
for f in glob.glob(G+'/**/*',recursive=True):
    if os.path.isdir(f) or os.path.getsize(f)>80e6: continue
    try:
        items=[(n,zipfile.ZipFile(f).read(n)) for n in zipfile.ZipFile(f).namelist() if not re.search(r'\.(wav|spk|tga|bmp|anm|pal)$',n,re.I)] if zipfile.is_zipfile(f) else [(os.path.basename(f),open(f,'rb').read())]
    except Exception: continue
    for n,b in items:
        t=[m for m in re.findall(rb'[\x20-\x7e\x91-\x97\r\n]{120,}',b) if pat.search(m) and m.count(b' ')>18]
        if t: print(os.path.relpath(f,G),n,len(t),t[0][:160].replace(b'\r\n',b' ').decode('latin1'))
