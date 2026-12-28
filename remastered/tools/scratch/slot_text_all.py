import sys, os
sys.path.insert(0, r"J:\GameDev\C47-wt\scene-crash\tools\re")
from slot_text_owner import Pe
F=r"J:\GameDev\C47\Hitman Codename 47 GOG FRESH"
for f in ("system.dll","gsc.dll","HitmanDlc.dlc","EngineData.dll","Sound.dll","RenderOpenGL.dll","RenderD3D.dll","Globals.dll","Locale.dll","hitman.exe","EAX.dll","a3d.dll"):
    p=Pe(os.path.join(F,f))
    for at in p.places(0x74616420):
        t=at-0x46c
        print(f, "text at %08x"%at, "T=%08x"%t, "[T]=%s"%hex(p.u32(t) or 0), "code" if p.code(p.u32(t) or 0) else "", ["%08x"%w for w in list(p.places(t))[:6]])
