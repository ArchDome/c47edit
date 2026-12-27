import sys; sys.path.insert(0,'tools/re')
from pe_util import Bin
import glob
b=Bin(glob.glob('Hitman Codename 47 GOG FRESH/**/HitmanDlc.dlc',recursive=True)[0])
for a in sys.argv[1:]:
    s,n=a.split(':'); print('\n'.join(b.dis(int(s,16),int(n)))); print('---')
