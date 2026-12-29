import sys,collections; sys.path.insert(0,'tools')
import c47spk as S
lv=S.Level('Hitman Codename 47 GOG FRESH/C2_RotterdamHarbor/C2_2.zip')
nm=lambda i:(lv.byid[i].path[-1]+'/' if lv.byid[i].path and lv.byid[i].name=='Ground' else '')+lv.byid[i].name if i in lv.byid else i
gat=[o for o in lv.objects if o.name=='GatGuards'][0]
print('GatGuards ->',[nm(x) for x in gat.get('GeomList')])
first=True; by=collections.defaultdict(list)
for o in lv.objects:
    if o.classname!='ZTRACKLNKOBJ': continue
    d=o.get('ZTrackLinkScript'); e=[x[2] for x in d.entries]
    if first: print([str(x)[:200] for x in e]); first=False
    names=[]
    for x in e:
        if isinstance(x,str) and 'ZGEOMREF' in x: names+= [q.split()[-1] for q in x.split(';') if q.strip()]
    for k,x in enumerate(e):
        if isinstance(x,int) and x in lv.byid and lv.byid[x].classname=='ZLIST': by[(k,nm(x))].append(nm(o.id))
for k,v in sorted(by.items()): print(k,len(v),v)
