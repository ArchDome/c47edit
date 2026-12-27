from fast import *
import pickle
o=np.asarray(Image.open(S+'Sign_07.png').convert('RGBA')).astype(float)
red=np.clip(o[...,0]-(o[...,1]+o[...,2])/2,0,None)*(o[...,3]>100)
np.set_printoptions(linewidth=200)
for nm,b in [('1',(11,3,22,12)),('2',(11,14,21,23)),('3',(11,25,21,33)),('4',(11,35,21,43)),('5',(11,45,21,53))]:
    t=red[b[1]:b[3],b[0]:b[2]];B=bank(['kai','hei'],b[2]-b[0],b[3]-b[1]);print('Sign_07 #'+nm,' '.join('%s%.2f'%x for x in rank(B,t,14)),flush=True)
g=np.asarray(Image.open(S+'Sign_04.png').convert('L')).astype(float);ink=np.clip(170-g,0,None)
print(ink[3:60,8:24].sum(1).astype(int))
res={}
for h in range(5,9):
    B=bank(['hei','kai'],14,h)
    for y in range(3,60-h):
        r=rank(B,ink[y:y+h,9:23],8);res[y,h]=r
pickle.dump(res,open('s4.pkl','wb'))
# DP
best={4:(0,[])};
for s in range(3,60):
    if s not in best and s!=4:continue
    if s not in best:continue
    for h in range(5,9):
        for gap in (0,1):
            y=s+gap
            if (y,h) in res:
                v=best[s][0]+(res[y,h][0][1]-.5)*h-0.1*gap;e=y+h
                if e not in best or best[e][0]<v:best[e]=(v,best[s][1]+[(y,h)])
for e in (57,58,59):
    if e in best:
        print(e,best[e][0])
        for y,h in best[e][1]:print('  y%d h%d'%(y,h),' '.join('%s%.2f'%x for x in res[y,h]))
