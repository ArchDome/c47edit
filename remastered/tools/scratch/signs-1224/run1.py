from ocr import *
for i,b in enumerate([(3,2,28,15),(3,16,27,30)]):show('Sign_06 #%d'%(i+1),match(cell('Sign_06',b),['kai','wk'])[0])
o=np.asarray(Image.open(S+'Sign_08.png').convert('L')).astype(int)
B=[(24,2,34,29),(38,2,49,30),(54,2,66,30),(73,2,84,29),(89,1,102,31),(107,1,121,31)]
for i,b in enumerate(B):
    r,R=match(cell('Sign_08',b),['kai','wk']);show('Sign_08 #%d'%(i+1),r)
    for k,(s,c) in enumerate(R):
        if c in '科專膚皮康健':print('   ',c,k+1,'%.2f'%s)
