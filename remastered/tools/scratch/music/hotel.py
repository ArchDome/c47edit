import sys; sys.path[:0]=['.','re','scratch/music']
import numpy as np,collections
import fight_layers as F
R=F.R; b=R.Segment('../Hitman Codename 47 GOG FRESH/Music/Hungary/Main.sgt')
if __name__=='__main__':
    ev=list(b.events); print(len(ev),ev[:3]); print([a for a in dir(b) if not a.startswith('__')])
    for a in('tempo','tempos','length','bpm','timesig'): print(a,str(getattr(b,a,None))[:200])
    c=collections.defaultdict(list)
    for e in ev: c[e[2]].append(e)
    N='C C# D D# E F F# G G# A A# B'.split()
    for k,v in sorted(c.items()): print('ch',k,len(v),'first',v[0][0],'last',v[-1][0],collections.Counter(N[e[3]%12]+str(e[3]//12-1) for e in v).most_common(9))
