import json,glob,re,sys,os
P=glob.glob(__import__('os').path.expanduser('~')+r'\.claude\projects\J--*\*.jsonl')
for f in P:
    for l in open(f,encoding='utf8',errors='replace'):
        if '"type":"user"' not in l: continue
        if not re.search(r'youtube|devlog|retirement in italy|making of',l,re.I): continue
        try: d=json.loads(l)
        except: continue
        c=d.get('message',{}).get('content')
        t=c if isinstance(c,str) else ' '.join(x.get('text','') for x in c if isinstance(x,dict) and x.get('type')=='text') if c else ''
        if not t or t.startswith(('This session is being','<task-not','Another Claude')) or d.get('isSidechain'): continue
        for m in re.finditer(r'youtube|devlog|retirement in italy|making of',t,re.I):
            print(os.path.basename(f)[:8],d.get('timestamp','')[:16],'|',t[max(0,m.start()-300):m.end()+300].replace('\n',' ')); break
