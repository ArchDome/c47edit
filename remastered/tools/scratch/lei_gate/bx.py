"""Do the new room boxes lie over another room?  (boxes that share more than 5 cm in every direction)"""
import sys; sys.argv=["x","new"]
from geo import *
import holes
mine=[b for b in holes.B if b[2].startswith("RR_LeiGate_Bound")]
for m in mine:
    for b in holes.B:
        if b[0]!=m[0] and (np.minimum(b[4],m[4])-np.maximum(b[3],m[3])>5).all(): print(m[2],"over",b[1],b[2],(np.minimum(b[4],m[4])-np.maximum(b[3],m[3])).round())
