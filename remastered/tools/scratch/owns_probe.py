"""One game: C1_4 giveall: each inventory wrapper's model and the Items_Group template found for it (as checkpoint.rs template_of), and what key 7 does."""
import sys,os,shutil; sys.path[:0]=['tools/tests','tools/re','tools']
import headless,test_quick_items as Q,test_checkpoint as tc
os.makedirs(Q.PLUG,exist_ok=True); A=os.path.join(Q.PLUG,'c47menu.asi'); shutil.copy2(Q.ASI,A)
open(os.path.join(Q.PLUG,'c47menu.ini'),'w').write("[Menu]\nQuick8Key=55\nQuick8=NoSuchItem*\n")
with headless.cfg_keys({"RRBinoculars":0x37}):
    g=headless.Game("C1_HongKong/C1_4.zip",lock=True,cmds=["god 1","invisible 1","giveall"],plugins=[A])
    try:
        g.advance(1.5)
        name=lambda o:(g.p.cstr(g.p.u32(o+0x34),60) if o and g.p.u32(o+0x34) else '')
        mgr=g.p.u32(g.sysinterface()+0x59); db=g.remote.call(tc._vf(g,mgr,0x30),(),this=mgr); out=g.remote.alloc(bytes(4))
        g.remote.call(tc._vf(g,db,0x9c),(g.remote.alloc(b"Items_Group\0"),out),this=db); grp=g.obj(g.p.u32(out))
        T={}; t=g.p.u32(grp+0x70); n=0
        while t and n<256:
            c=g.p.u32(t+0x70); k=0
            while c and k<256: T.setdefault(name(c),name(t)); c=g.p.u32(c+0x48); k+=1
            t=g.p.u32(t+0x48); n+=1
        inv=tc.inventory(g); print(len(inv),'items,',n,'templates')
        for w,m,_ in inv: print('  %-28s wrapper %-24s -> %s'%(m,name(w),T.get(m,'NONE')))
        # as the plugin sees them: every wrapper, the raw first child
        h=g.hero(); lst=g.remote.alloc(bytes(1024)); g.remote.call(0x0fe7e8f0+tc._rb(g),(),this=lst)
        g.remote.call(tc._vf(g,h,0x268),(tc._msg(g,"MSG_GETINVENTORYLIST"),lst,0),this=h)
        ws=[g.obj(r) for r in tc.list_refs(g,lst)]; raw=[(name(g.p.u32(w+0x70)) if g.p.u32(w+0x70) else '(no model)') if w else '(stale)' for w in ws]
        print('raw:',len(raw),[(i,r) for i,r in enumerate(raw) if r not in T])
        print('coin at',[i for i,r in enumerate(raw) if T.get(r)=='Coin'],'bare templates',[k for k in ['Envelope01'] if k in T.values()])
        for i in range(3):
            q0=g.plugin_call(A,'c47menu_quick_none',()); g.press('7'); Q.settle(g,1.5); q1=g.plugin_call(A,'c47menu_quick_none',())
            lst,_=Q.menu(g); print('key 7: quick_none %#x -> %#x, menu open %d'%(q0,q1,bool(g.p.u32(lst+0x3c)&0x100000)),flush=True)
            if g.p.u32(lst+0x3c)&0x100000: Q.click(g)
    finally: g.close()
