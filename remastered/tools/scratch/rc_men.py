import sys,collections; sys.path.insert(0,'tools')
import c47spk as S, rr_sd_sounds as R, rr_extra_sounds as X
lv=S.Level('Hitman Codename 47 GOG FRESH/C2_RotterdamHarbor/C2_2.zip')
_,types,_=R.audio(lv); st={i:n for _,i,n,_ in X.sets_of(types['SETC'])}
gat=[o for o in lv.objects if o.name=='GatGuards'][0]
print('GatGuards',[(p[0],[lv.byid[x].name if isinstance(x,int) and x in lv.byid else x for x in (p[2] if isinstance(p[2],(list,tuple)) else [p[2]])]) for p in gat.props()][:12])
rows=collections.defaultdict(list); shown=False
for o in lv.objects:
    try: v=o.get('SoundSet')
    except KeyError: continue
    pr=o.props()
    if not shown and o.classname=='ZTRACKLNKOBJ': print(o.name,[(p[0],str(p[2])[:40]) for p in pr]); shown=True
    scr=[p[2] for p in pr if isinstance(p[2],str) and p[2].lower().endswith(('.sdl','.sdl\0')) or p[0]=='Script']
    def ref(n):
        x=[p[2] for p in pr if p[0]==n]; return lv.byid[x[-1]].name if x and x[-1] in lv.byid else 0
    rows[(st.get(v,v),str(scr),ref('rPiggyBacks')or'-',ref('rGateGuards')or'-')].append(o.path[-1]+'/'+o.name if o.path else o.name)
for k,v in sorted(rows.items(),key=str): print(k,len(v),v)
