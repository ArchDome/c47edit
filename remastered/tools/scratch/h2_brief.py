import zipfile,re,sys,glob,os
D=sys.argv[1]
for f in sorted(glob.glob(D+'/*/*riefing.ZIP')):
    z=zipfile.ZipFile(f); n=[i for i in z.namelist() if i.upper().endswith('.LOC')]
    if not n: continue
    b=z.read(n[0]); t=[m.decode('latin1') for m in re.findall(rb'[\x20-\x7e\xa0-\xff\r\n]{60,}',b)]
    dur=[]
    whd=f[:-3]+'WHD'; s=open(whd,'rb').read()
    w=[m.decode() for m in re.findall(rb'[\x20-\x7e]{6,}\.wav',s,re.I)]
    print(os.path.basename(f),'texts',len(t),'words',sum(len(x.split()) for x in t),'| briefing waves',[x[-50:] for x in w if re.search('brief',x,re.I)][:6])
