import sys,glob,os; sys.path.insert(0,'J:/GameDev/C47-wt/c51-status/tools')
import c47spk as S
def run(root,tags):
    for t in tags:
        lv=S.Level(glob.glob(root+'/C[0-5]_*/'+t+'.zip')[0])
        pics={o.id:(o.get('PictureFormat'),'/'.join(o.path[-2:])) for o in lv.objects if o.classname=='ZPICOBJ' and o.name.startswith('CrossHair_02-Normal')}
        for o in lv.objects:
            if o.classname.startswith('ZITEMGROUP'):
                for f in ('rPointerPicture','rPointerContextPicture'):
                    try: v=o.get(f)
                    except Exception: continue
                    if v in pics and pics[v][0]==2: print(t,o.name,'/'.join(o.path[-2:]),f,v,pics[v])
R='J:/GameDev/C47-wt/c51-status/build/release'; run(R,sys.argv[1:] or ['C0_1','C1_4','C2_2','C4_1','C4_2','C5_2'])
