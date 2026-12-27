"""Mock-up (no game): the shop picture of playtest 043's C1_4 with the coin's row under the binoculars, letters taken from the
same picture, and the coin's (i) picture beside it. -> tools/test-results/coin-shop/mockup_row.png"""
from PIL import Image
import numpy as np
SRC='J:/GameDev/C47/tools/test-results/shop_fixes_scrolled.png'; D='tools/test-results/coin-shop/'
im=Image.open(SRC).convert('RGB'); a=np.asarray(im).astype(int); o=a.copy()
R={'ber':206,'dea':251,'com':305,'bin':320}; Y=335
def put(row,x0,x1,x):
    s=a[R[row]-6:R[row]+7,x0:x1]; m=s[:,:,1:2]>62
    t=o[Y-6:Y+7,x:x+x1-x0]; t[:]=np.where(m,np.maximum(s,t),t); return x+x1-x0
# checkbox, info button, the lines under the price
for x0,x1 in ((60,107),(139,186)):
    t=o[Y-6:Y+10,x0:x1]; t[:]=np.maximum(t,a[R['bin']-6:R['bin']+10,x0:x1])
t=o[Y+4:Y+10,107:139]; t[:]=np.maximum(t,a[R['bin']+4:R['bin']+10,107:139])
put('com',114,121,114); put('dea',114,121,122); put('bin',122,129,130)
x=188
for row,x0,x1 in (('com',188,194),('com',196,202),('bin',196,197),('bin',199,205),('ber',254,257),(0,0,4),('bin',222,228),('bin',199,205),
                  ('ber',272,277),('ber',269,270),('com',204,211),('ber',269,270),('ber',215,221),('ber',278,283),('ber',306,312)):
    if row==0: x+=4; continue
    x=put(row,x0,x1,x)+2
Image.fromarray(o.clip(0,255).astype('uint8')).save(D+'mockup_row_640.png')
big=Image.fromarray(o.clip(0,255).astype('uint8')).resize((1280,960),Image.LANCZOS); big.save(D+'mockup_row.png')
big.crop((120,440,840,760)).resize((1440,640)).save(D+'mockup_crop.png')
