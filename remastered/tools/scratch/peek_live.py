"""Read only: 47's object, a hooked instruction and a table slot in a running TEST game (ReadProcessMemory, nothing written)."""
import ctypes as C, struct, sys, os
from ctypes import wintypes as W
k=C.WinDLL('kernel32',use_last_error=True); ps=C.WinDLL('psapi'); k.OpenProcess.restype=W.HANDLE
pid=int(sys.argv[1]); h=W.HANDLE(k.OpenProcess(0x0410,False,pid))
if not h.value: sys.exit('cannot open')
mods=(W.HMODULE*512)(); need=W.DWORD(); ps.EnumProcessModulesEx(h,mods,C.sizeof(mods),C.byref(need),3)
M={}
class MI(C.Structure): _fields_=[('b',C.c_void_p),('s',W.DWORD),('e',C.c_void_p)]
for i in range(need.value//C.sizeof(W.HMODULE)):
    n=C.create_unicode_buffer(260); ps.GetModuleBaseNameW(h,W.HMODULE(mods[i]),n,260); mi=MI(); ps.GetModuleInformation(h,W.HMODULE(mods[i]),C.byref(mi),C.sizeof(mi)); M[n.value.lower()]=(mi.b,mi.s)
def r(a,n):
    b=C.create_string_buffer(n); g=C.c_size_t(); k.ReadProcessMemory(h,C.c_void_p(a),b,C.c_size_t(n),C.byref(g)); return b.raw[:g.value]
u=lambda a:(struct.unpack('<I',r(a,4)) or [0])[0] if len(r(a,4))==4 else 0
who=lambda a:next((n for n,(b,s) in M.items() if b<=a<b+s),'heap / own block')
dlc=M['hitmandlc.dlc'][0]; at=lambda va:va-0x0fcc0000+dlc
print('modules'); [print('  %08x %6dK %s'%(b,s//1024,n)) for n,(b,s) in sorted(M.items(),key=lambda x:x[1][0]) if n.endswith(('.dlc','.asi')) or n in('hitman.exe','gsc.dll','system.dll','enginedata.dll','sound.dll','renderopengl.dll','renderd3d.dll')]
s=at(0x0fce7ea9); b=r(s,12); print('site %08x: %s'%(s,b.hex(' ')))
if b[:1]==b'\xe9':
    t=(s+5+struct.unpack('<i',b[1:5])[0])&0xffffffff; print('  jumps to %08x (%s): %s'%(t,who(t),r(t,28).hex(' '))); c=struct.unpack('<I',r(t+3,4))[0]; print('  which calls %08x (%s)'%(c,who(c)))
v=at(0x0fec9eb4); sl=u(v+0x8e4); print('47 class table %08x, slot 0x8e4 -> %08x (%s), stock %08x'%(v,sl,who(sl),at(0x0fdeb5a0)))
class MB(C.Structure): _fields_=[('b',C.c_void_p),('ab',C.c_void_p),('ap',W.DWORD),('pi',W.WORD),('s',C.c_size_t),('st',W.DWORD),('p',W.DWORD),('t',W.DWORD)]
a=0; heap=0; blocks=0; hits=[]; pat=struct.pack('<I',v)
while a<0xffff0000:
    m=MB()
    if not k.VirtualQueryEx(h,C.c_void_p(a),C.byref(m),C.sizeof(m)): break
    if m.st==0x1000 and m.t==0x20000 and m.p&0xcc and not m.p&0x100:
        heap+=m.s; blocks+=1; d=r(a,m.s); i=d.find(pat)
        while i>=0: hits.append(a+i); i=d.find(pat,i+1)
    a=(m.b or 0)+m.s
print('writable private memory %d MB in %d blocks; objects of 47\'s class: %s'%(heap>>20,blocks,[hex(x) for x in hits[:6]]))
for o in hits[:4]:
    d=r(o,0x3040)
    if len(d)<0x3040: continue
    hp,ar=struct.unpack_from('<ii',d,0x3024); pos=struct.unpack_from('<3f',d,0x8e8); vel=struct.unpack_from('<3f',d,0x2eda)
    if not 0<=hp<100000: continue
    print('47 at %08x hp %d armour %d pos %s vel %s state %08x number %08x'%(o,hp,ar,['%.1f'%x for x in pos],['%.1f'%x for x in vel],struct.unpack_from('<I',d,0x3034)[0],u(o-4)))
    for q in (0,0x8e0,0x3020): print('  +%04x  %s'%(q,d[q:q+32].hex(' ')))
