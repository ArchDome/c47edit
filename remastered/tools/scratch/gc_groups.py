import sys,collections
sys.path.insert(0,'tools'); import c47spk as S
for z in sys.argv[1:]:
    lv=S.Level(z)
    by={id(o.chunk):o for o in lv.objects}
    cand=[o for o in lv.objects if o.name in('Items_Group','Items')]
    for ig in cand:
        kids=[by[id(c)] for c in ig.chunk.subchunks if id(c) in by]
        if len(kids)<5: continue
        m=collections.OrderedDict()
        for k in kids:
            for c in {by[id(c)].name for c in k.chunk.subchunks if id(c) in by}: m.setdefault(c,[]).append(k.name)
        print('##',z[-30:],ig.name,len(kids)); 
        for c,v in m.items():
            if len(v)>1: print('   model',c,v)
