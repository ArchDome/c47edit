import zipfile,re,sys
D=sys.argv[1]
for lv in('C1-1/C1-1_CUT_MissionBriefing','C2-1/C2-1_Briefing','C4-1/C4-1_Briefing'):
    z=zipfile.ZipFile(f'{D}/{lv}.ZIP'); b=z.read([i for i in z.namelist() if i.upper().endswith('.LOC')][0])
    i=b.lower().find(b'missionbriefing'); print('==',lv,hex(i)); 
    t=[m.decode('latin1') for m in re.findall(rb'[\x20-\x7e\x91-\x97\xa0-\xff\r\n]{40,}',b[i:i+9000])] if i>=0 else []
    for x in t[:16]: print(len(x.split()),'|',x[:260].replace('\r\n',' '))
