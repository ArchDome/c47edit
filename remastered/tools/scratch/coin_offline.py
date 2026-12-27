"""every laptop / mission from the clean files: apply, validate, compare, reopen (args: parallel slice i n)"""
import sys,os,glob,time; sys.path.insert(0,'tools')
import rr_coin_item as C, c47lvl as L, c47lvl_check as K, c47spk as S, zipfile
F='Hitman Codename 47 GOG FRESH'; O='build/tmp/coin'; os.makedirs(O,exist_ok=True)
z=sorted(glob.glob(F+'/C*/*.zip')); import re
z=[p for p in z if re.fullmatch(r'C\d_\d(_[Ll]ap[tT]op)?\.zip',os.path.basename(p))]
i,n=int(sys.argv[1]),int(sys.argv[2])
for p in z[i::n]:
    b=os.path.basename(p); t=time.time(); out=O+'/'+b; lap='lap' in b.lower()
    try: note=(C.laptop_zip if lap else C.mission_zip)(p,out)
    except Exception as e:
        import traceback; traceback.print_exc(); print(b,'FAILED',e); continue
    if not note: print(b,'nothing to do'); continue
    base=set(K.validate(p,game_dir=F)); bad=[e for e in K.validate(out,game_dir=F) if e not in base]
    try: cmpe=K.compare(p,out)
    except Exception as e: cmpe=['compare: %r'%e]
    a=S.Level(p); lv=S.Level(out)
    A=[(o.classname,o.name,tuple(o.path)) for o in a.objects]; B=[(o.classname,o.name,tuple(o.path)) for o in lv.objects]
    from collections import Counter
    extra=Counter(B)-Counter(A); lost=Counter(A)-Counter(B)
    g=C.group(lv); models=[o for o in lv.objects if o.name in (C.MODEL,C.STATE,C.FLY)]
    r=dict(new=[k[1] for k in extra], lost=len(lost), price=g.get('Price'), loc=g.get('LocaleID'), snd=L.sounds(lv).get(g.get('DropSound')))
    if lap: o,e=C.mask(lv); r['mask']=hex(e[2]) if e else None
    else:
        items=[o for o in lv.objects if o.path[-1:]==['InventoryListItems']]; r['last']=items[-1].name; 
        fl=[o for o in lv.objects if o.name==C.FLY]; r['fly']=(fl[0].path[-1:],L.get_pos(lv,fl[0])) if fl else None
    print(b,note,r,'NEW ERR' if bad else 'valid',bad[:3],cmpe[:3],'%d->%d KB %.0fs'%(os.path.getsize(p)//1024,os.path.getsize(out)//1024,time.time()-t),flush=True)
