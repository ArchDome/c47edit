import sys; sys.path.insert(0,'.')
RW={"C1_2":(9000,6000,4300),"C1_3":(10000,7500,6000),"C1_4":(12000,8000,7000),"jungle":(26000,19500,15500),"C3_1":(16000,12000,10000),"C2_1":(18000,14000,9000),"C2_2":(22000,18000,15000)}
EST={"C1_2":6,"C1_3":5,"C1_4":15,"jungle":29,"C3_1":6,"C2_1":14,"C2_2":16}
PAR={k:max(8,v) for k,v in EST.items()}
# usual kit before the job, and a pistol + knife (game prices); C2_1 must buy the 4000 transmitter
KIT={"C1_2":110+775+900,"C1_3":110+775+900,"C1_4":110+550+900+750,"jungle":110+700+900+80,"C3_1":110+550+900,"C2_1":4000+110+775+900,"C2_2":110+475+2200+900}
POOR={"C2_1":4000+600}
def guards(d,x,ba=False):
    if d==0: v=75*x/(x+2.75)
    else:
        a,c=((30,30),(40,50))[d-1]; v=a*x+c*max(0,x-1)**2
    return v/2 if ba else v
MESS=((.5,.5,1),(1,1,2),(1.5,1.5,3)); CIV=(5,15,25)
def cost(d,x,b=0,w=0,a=0,c=0,ba=False):
    v=guards(d,x,ba)+MESS[d][0]*b+MESS[d][1]*w+MESS[d][2]*a+CIV[d]*c
    return min(v,80) if d==0 else v
if __name__=='__main__':
    print('PAR',PAR)
    for d in range(3): print('ENP'[d],'guards cost %:',[(x,round(guards(d,x))) for x in (.25,.5,1,1.25,1.5,1.75,2,2.5,3,4)],'BA',[(x,round(guards(d,x,True))) for x in (1,2,3)])
    for d in range(3):
        print('== campaign','ENP'[d],'(balance after each job, every job played the same way)')
        for x,(b,w,a) in ((0,(0,0,0)),(.5,(1,1,0)),(1,(2,2,1)),(1.5,(3,3,2)),(2,(4,4,3)),(3,(6,6,4)),(5,(8,8,5))):
            bal=13000-2410; out=[]
            for j in RW:
                poor=POOR.get(j,600); need=poor; kit=KIT[j]
                spend=kit if bal>=kit*1.3 else min(bal-1,poor)
                bal=bal-spend+RW[j][d]*(100-cost(d,x,b,w,a))/100
                out.append(round(bal))
                if bal<=0: out[-1]=str(round(bal))+' BANKRUPT'; break
            print('  x%.1f'%x,out)
    print('one job alone, kept Normal/Prof at par, 1.5, 2 (no other mess):',{j:[[round(RW[j][d]*(100-cost(d,x))/100) for x in (1,1.5,2)] for d in (1,2)] for j in RW})
