from PIL import Image,ImageDraw,ImageFont
B=lambda z:ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf",z)
BG=(16,17,20);G=(52,56,64);Y=(232,196,78);W=(255,255,255);D=(150,155,165);K=(20,20,20)
def cap(d,x,y,w,h,key,what,new):
    d.rounded_rectangle([x,y,x+w,y+h],10,fill=Y if new else (G if what else (30,32,37)))
    d.text((x+10,y+6),key,font=B(20),fill=K if new else D)
    for i,l in enumerate(what.split("\n") if what else []): d.text((x+10,y+34+i*24),l,font=B(20),fill=K if new else W)
im=Image.new("RGB",(1800,990),BG); d=ImageDraw.Draw(im); d.text((40,24),"Keyboard and mouse",font=B(52),fill=W); d.text((640,42),"yellow = changes you asked for",font=B(32),fill=Y)
u=112;h=108;x0=40;y0=120
R=[[("Esc",1,"Menu"),("F1",1,"First\nperson"),("F2",1,"Laptop",1),("F3",1,"Unlock\ncamera"),("F4",1,"Hide\nHUD"),("F5",1,"Save"),("F6",1,"Saves\nlist"),("F7",1,"Colors\non / off"),("F8",1,"Colors\nstrength"),("F9",1,"Load"),("F10",1,""),("F11",1,"Restart\n(2 x)"),("F12",1,"Snap-\nshot")],
[("`",.8,""),("1",1,"Knife,\nwire"),("2",1,"Pistols"),("3",1,"SMGs"),("4",1,"Shot-\nguns"),("5",1,"Rifles"),("6",1,"Snipers"),("7",1,"Coin"),("8",1,""),("9",1,"Binoc-\nulars"),("0",1,"Other\nitems"),("-",1,""),("=",1.2,"")],
[("Tab",1.5,"Inventory\nhold: wheel",1),("Q",1,"Holster"),("W",1,"Forward"),("E",1,"Use (hold:\nblend in)"),("R",1,"Reload"),("T",1,"Take\nclothes"),("Y",1,"Coin"),("U",1,""),("I",1,"Laptop",1),("O",1,""),("P",1,"Frame\nrate"),("[",1,"See\nless far"),("]",1,"See\nfarther")],
[("Caps",1.8,""),("A",1,"Left"),("S",1,"Back"),("D",1,"Right"),("F",1,"Instinct"),("G",1,"Drop\nor throw"),("H",1,"Shoulder\nhold: mid",1),("J",1,""),("K",1,"Keyhole"),("L",1,""),(";",1,""),("Enter",2,"")],
[("Shift",2.3,"Run"),("Z",1,"Lean\nleft"),("X",1,"Fire\nmode"),("C",1,"Lean\nright"),("V",1,"Camera\ndistance"),("B",1,"Drag\nbody"),("N",1,""),("M",1,"Map"),(",",1,""),(".",1,""),("Shift",2,"")],
[("Ctrl",1.6,"Crouch"),("Win",1.1,""),("Left Alt",1.5,"Jump (hold,\nlet go)"),("Space",5.2,"Sneak"),("Alt",1.3,""),("Ctrl",1.6,"")]]
for r,row in enumerate(R):
    x=x0
    for c in row: w=int(c[1]*u); cap(d,x,y0+r*(h+8),w-8,h,c[0],c[2],len(c)>3); x+=w
y=y0+6*(h+8)+24
for i,(k,t,n) in enumerate([("Left button","Shoot",0),("Right button","Aim",0),("Wheel","Next item",0),("Middle button","Second gun,\nleft hand",1),("Mouse 4 (hold)","Time 4 x",1),("Mouse 5 (hold)","Time 8 x",1)]): cap(d,40+i*288,y,278,120,k,t,n)
im.save("keyboard.png")
im=Image.new("RGB",(1200,1500),BG); d=ImageDraw.Draw(im); d.text((40,24),"Controller (being built)",font=B(52),fill=W); d.text((40,96),"yellow = different from now",font=B(32),fill=Y)
P=[("Left stick","Walk","","",0),("Left stick, click","Sneak on / off","full: hunched, half: crouch","",1),("Right stick","Camera","","",0),("Right stick, click","Other shoulder","","",0),
("LT","Aim","","was: sneak, crouch",1),("RT","Shoot","","",0),("LB","Holster","Weapon wheel","",0),("RB","","Run","",0),
("A","Use","Actions, blend in","",0),("B","Crouch on / off","Drop or throw item","was: drop only",1),("X","Reload","Take clothes","hold is new",1),("Y","Instinct","Jump (let go to jump)","hold is new",1),
("D-pad left / right","","Lean","",0),("D-pad up","Next item","Time 4 x, then 8 x","hold is new",1),("D-pad down","Item before","Fire mode","hold is new",1),
("View","Map and laptop","Change camera","was: camera only",1),("Start","Menu, save, load","","",0)]
d.text((330,150),"Tap",font=B(30),fill=D); d.text((620,150),"Hold",font=B(30),fill=D)
for i,(k,a,b,c,n) in enumerate(P):
    y=194+i*70; d.rounded_rectangle([40,y,1160,y+62],10,fill=(38,41,48)); d.text((56,y+13),k,font=B(28),fill=Y if n else W); d.text((330,y+13),a,font=B(28),fill=W); d.text((620,y+13),b,font=B(28),fill=W); d.text((935,y+18),c,font=B(22),fill=D)
d.multiline_text((40,1398),"Second gun, coin and other items: pick them in the wheel (X = left hand).\nDrag a body and keyhole: in the A menu.",font=B(28),fill=D,spacing=8)
im.save("controller.png")
