from PIL import Image,ImageDraw,ImageFont
FD='C:/Windows/Fonts/'; F=lambda s,b=1:ImageFont.truetype(FD+('arialbd.ttf' if b else 'arial.ttf'),s)
BG=(6,16,13); G=(120,235,180); D=(62,128,102); L=(18,44,35); W=(225,245,235); im=Image.new('RGB',(1280,1470),(3,8,6)); d=ImageDraw.Draw(im)
def frame(y,t,sub):
    d.rectangle((20,y,1260,y+700),fill=BG,outline=D,width=2); d.rectangle((20,y,1260,y+58),fill=L); d.text((44,y+13),t,font=F(28),fill=G); d.text((1236-d.textlength(sub,font=F(19,0)),y+19),sub,font=F(19,0),fill=D)
def box(x,y,w,h,on): d.rectangle((x,y,x+w,y+h),fill=(14,40,31) if on else (9,24,19),outline=G if on else D,width=3 if on else 1)
frame(20,'CHOOSE YOUR GAME','Profile: Tester')
for i,(t,a,b) in enumerate((('CAMPAIGN','Go on: "Quiet hands"','Mission 5 of 12'),('FREE PLAY','Any mission you have finished','4 open'),('ONE LIFE','(working name)','Best run: 6 contracts'))):
    x=60+i*395; box(x,120,370,330,i==0); d.text((x+26,y0:=300),t,font=F(34),fill=G if i==0 else (150,200,178)); d.text((x+26,y0+56),a,font=F(21,0),fill=W); d.text((x+26,y0+88),b,font=F(21,0),fill=D); d.line((x+26,y0-12,x+344,y0-12),fill=D)
    if i==0: d.rectangle((x+130,160,x+240,240),outline=G,width=4); d.text((x+168,178),'47',font=F(32),fill=G); 
    if i==1: [d.rectangle((x+110+k*52,170,x+150+k*52,230),outline=D,width=3) for k in range(3)]
    if i==2: d.ellipse((x+145,155,x+225,235),outline=D,width=4); d.text((x+176,174),'1',font=F(34),fill=D)
box(60,490,565,80,0); d.text((86,515),'Go to the hideout',font=F(24),fill=(150,200,178)); box(655,490,565,80,0); d.text((681,515),'Change profile',font=F(24),fill=(150,200,178)); d.text((60,640),'Enter: choose     Esc: back',font=F(18,0),fill=D)
frame(750,'CAMPAIGNS','3 of 6 used')
R=[('Quiet hands','Normal','Mission 5: Find the U\'wa Tribe','4 of 12','27 Dec 2026, 00:41','$ 61,400',4,1),('Loud and proud','Easy','Mission 9: Gunrunner\'s Paradise','8 of 12','22 Dec 2026, 21:10','$ 8,250',8,0),('No witnesses','Professional','Mission 2: Ambush at the Wang Fou Restaurant','1 of 12','18 Dec 2026, 19:32','$ 14,900',1,0)]
for i,(n,df,m,p,t,mo,k,on) in enumerate(R):
    y=828+i*142; box(50,y,1180,128,on); d.text((76,y+14),n,font=F(28),fill=G if on else (150,200,178)); d.text((76,y+54),m,font=F(20,0),fill=W); d.text((640,y+18),df,font=F(21),fill=W); d.text((640,y+54),'Last save: '+t,font=F(19,0),fill=D); d.text((1206-d.textlength(mo,font=F(22)),y+17),mo,font=F(22),fill=W)
    for j in range(12): d.rectangle((76+j*63,y+92,131+j*63,y+108),fill=G if j<k else (18,44,35),outline=D)
    d.text((850,y+88),p+' missions',font=F(20,0),fill=W)
box(50,1262,1180,72,0); d.text((76,1284),'+  Create new campaign',font=F(25),fill=G); d.text((50,1396),'Enter: continue     N: new     R: rename     Del: delete (asks first)     Esc: back',font=F(18,0),fill=D)
im.save('hub/mode_and_campaigns.png')
