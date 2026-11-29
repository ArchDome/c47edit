import sys
from PIL import Image, ImageChops
a=Image.open(sys.argv[1]).convert("RGB"); b=Image.open(sys.argv[2]).convert("RGB")
if "--region" in sys.argv:
    i=sys.argv.index("--region"); box=tuple(int(v) for v in sys.argv[i+1:i+5]); a=a.crop(box); b=b.crop(box)
d=ImageChops.difference(a,b).convert("L").point(lambda v:255 if v>40 else 0)
print("diff bbox:", d.getbbox())
