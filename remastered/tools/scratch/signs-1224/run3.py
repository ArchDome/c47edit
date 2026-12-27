from fast import *
o=np.asarray(Image.open(S+'Posters_01.png').convert('L')).astype(float)
ink=np.clip(200-o,0,None)
def spec(img,b,fs,want,nm,top=10):
    t=img[b[1]:b[3],b[0]:b[2]];B=bank(fs,b[2]-b[0],b[3]-b[1],bold=(0,5));r=rank(B,t,3000);d={c:(i+1,round(s,2)) for i,(c,s) in enumerate(r)}
    print(nm,' '.join('%s%.2f'%x for x in r[:top]),'|',{c:d.get(c) for c in want},flush=True)
F=['hei','song','kai']
for nm,b,w in [('L1',(5,5,10,9),'中'),('L2',(5,10,10,16),'醫西國華'),('L3',(5,17,10,21),'外跌治'),('L4',(5,22,10,26),'科打'),('L5',(5,28,10,32),''),('R1',(11,5,16,10),'專業華祖'),('R2',(10,11,16,15),'治醫'),('R3',(11,17,16,21),'理'),('R4',(11,22,16,27),'')]:spec(ink,b,F,w,'Posters_01 '+nm)
g=np.asarray(Image.open(S+'Sign_07.png').convert('RGBA')).astype(float)
red=np.clip(g[...,0]-(g[...,1]+g[...,2])/2,0,None)*(g[...,3]>100)
for nm,b,w in [('1',(11,3,22,12),'新大龍'),('3',(11,25,22,33),'國'),('4',(11,35,21,43),'賓貿酒菜食飯貨資'),('5',(11,45,21,53),'館樓公圖店廳')]:spec(red,b,['kai','hei'],w,'Sign_07 '+nm)
o=np.asarray(Image.open(S+'Sign_06.png').convert('L')).astype(float);i6=np.clip(190-o,0,None)
spec(i6,(3,2,28,15),['kai','wk'],'痔康廣','Sign_06 1');spec(i6,(3,16,27,30),['kai','wk'],'瘺瘡漏瘻廣膚商','Sign_06 2')
# phrases for the street sign, 10 cells
g=np.asarray(Image.open(S+'Sign_04.png').convert('L')).astype(float);k=np.clip(170-g,0,None)[:,9:23]
BB={h:dict() for h in (5,6)}
for h in BB:
    M,lab=bank(['hei','kai'],14,h)
    for v,c in zip(M,lab):BB[h].setdefault(c,[]).append(v)
def score(p):
    n=len(p);tot=[]
    for j,c in enumerate(p):
        y0=4+54.5*j/n;bst=-1
        for h in (5,6):
            for d in (-1,0,1):
                y=int(round(y0))+d
                if y<0 or y+h>63 or c not in BB[h]:continue
                t=k[y:y+h].ravel().astype(np.float32);t=t-t.mean();t/=np.linalg.norm(t)+1e-6
                bst=max(bst,max(float(v@t) for v in BB[h][c]))
        tot.append(bst)
    return sum(tot)/n
P=['永興堂參茸海味藥材行','此處不准停車違者必究','跌打醫館專醫筋骨痛症','中醫跌打專治筋骨痛症','祥興隆參茸藥材有限公司','新界貨倉碼頭有限公司','香港九龍貨運有限公司','此處嚴禁標貼違者必究','私家重地閒人不得內進','施工重地閒人免進敬告','瑞興隆金銀珠寶首飾店','龍鳳酒樓茶點粥麵飯店','華興隆海產參茸藥行','萬安堂中藥材批發零售','精裝修理鐘錶眼鏡公司','福記粉麵茶餐廳冰室','新華麗海鮮酒家有限公司','龍華麗海鮮大飯店','韓華藥蘭文會館','聯興當押金銀首飾珠寶']
rnd=np.random.default_rng(1);z=[score(''.join(rnd.choice(chars,10))) for _ in range(300)]
print('random text of 10: mean %.2f sd %.2f max %.2f'%(np.mean(z),np.std(z),max(z)))
for s,p in sorted(((score(p),p) for p in P),reverse=True):print('%.2f'%s,p,len(p))
