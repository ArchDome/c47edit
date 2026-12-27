"""No game: coin.rs' flight (same numbers, same steps) over a flat floor, with an optional wall x cm ahead of 47's middle."""
import math
G,LIFT,WALL,FLOOR,SLIDE,HY,AH,R,DT=981,math.tan(math.radians(15)),.5,.3,.2,130,30,2,1/60
def fly(far,wall=None):
    run=max(far-AH,20); s=run*math.sqrt(G/(2*(HY+LIFT*run))); x,y=AH,HY
    if wall and wall<AH+R: x=wall-R
    vx,vy,t,heard,top=s,LIFT*s,0,None,y
    while t<8:
        t+=DT; vy-=G*DT; l=math.hypot(vx,vy); go=l*DT; hits=[]
        if vy<0 and y+vy/l*(go+R)<=0: hits.append((y/(-vy/l),'f'))
        if wall and vx>0 and x+vx/l*(go+R)>=wall: hits.append(((wall-x)/(vx/l),'w'))
        if hits:
            k,w=min(hits)
            if w=='f':
                x+=vx/l*k; y=R; heard=heard or (x,t); v=-vy; vx*=SLIDE; vy=v*FLOOR
                if v*FLOOR<50: break
            else: y+=vy/l*k; x=wall-R; vx,vy=-vx*WALL,vy*WALL
        else: x+=vx*DT; y+=vy*DT
        top=max(top,y)
    return "far %4d wall %s: speed %4.0f cm/s, top %3.0f cm, heard %4.0f cm from 47 after %.2f s, rests at %4.0f cm after %.2f s"%(far,wall,s*math.hypot(1,LIFT),top,*heard,x,t)
for f in (500,600,900,1200): print(fly(f))
for w in (25,60,100,300,600): print(fly(1200,w))
print(fly(500,100))
