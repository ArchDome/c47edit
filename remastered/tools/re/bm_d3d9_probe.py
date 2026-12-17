import ctypes,sys
from ctypes import wintypes
u32 = ctypes.WinDLL("user32", use_last_error=True); u32.OpenDesktopW.restype=wintypes.HANDLE; u32.CreateDesktopW.restype=wintypes.HANDLE
d=u32.OpenDesktopW("BMTests",0,False,0x10000000) or u32.CreateDesktopW("BMTests",None,None,0,0x10000000,None)
if not u32.SetThreadDesktop(wintypes.HANDLE(d)): sys.exit('abort')
u32.CreateWindowExW.restype = wintypes.HWND
u32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, wintypes.LPVOID]
hwnd=u32.CreateWindowExW(0,"STATIC","p",0x10CF0000,0,0,640,480,None,None,None,None)
d3d9=ctypes.WinDLL("d3d9"); ex=ctypes.c_void_p(); d3d9.Direct3DCreate9Ex(32,ctypes.byref(ex))
V=lambda o:ctypes.cast(o,ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
class PP(ctypes.Structure):
    _fields_ = [("w", ctypes.c_uint), ("h", ctypes.c_uint), ("fmt", ctypes.c_uint), ("cnt", ctypes.c_uint), ("ms", ctypes.c_uint),
                ("msq", ctypes.c_uint), ("swap", ctypes.c_uint), ("hwnd", wintypes.HWND), ("windowed", ctypes.c_int),
                ("ads", ctypes.c_int), ("adsf", ctypes.c_uint), ("flags", ctypes.c_uint), ("rr", ctypes.c_uint), ("pi", ctypes.c_uint)]
pp=PP(640,480,0,1,0,0,1,hwnd,1,1,75,0,0,0)
CD=ctypes.WINFUNCTYPE(ctypes.c_long,ctypes.c_void_p,ctypes.c_uint,ctypes.c_int,wintypes.HWND,wintypes.DWORD,ctypes.c_void_p,ctypes.POINTER(ctypes.c_void_p))(V(ex)[16])
dev=ctypes.c_void_p(); print('dev',hex(CD(ex,0,1,hwnd,0x40,ctypes.byref(pp),ctypes.byref(dev))&0xffffffff))
CT=ctypes.WINFUNCTYPE(ctypes.c_long,ctypes.c_void_p,ctypes.c_uint,ctypes.c_uint,ctypes.c_uint,wintypes.DWORD,ctypes.c_uint,ctypes.c_uint,ctypes.POINTER(ctypes.c_void_p),ctypes.c_void_p)(V(dev)[23])
for pool in (0,1,2):
  t=ctypes.c_void_p(); print('tex pool',pool,hex(CT(dev,256,256,1,0,21,pool,ctypes.byref(t),None)&0xffffffff))
PR=ctypes.WINFUNCTYPE(ctypes.c_long,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,wintypes.HWND,ctypes.c_void_p)(V(dev)[17])
print('present',hex(PR(dev,None,None,None,None)&0xffffffff))
TC=ctypes.WINFUNCTYPE(ctypes.c_long,ctypes.c_void_p)(V(dev)[3])
print('TestCooperativeLevel',hex(TC(dev)&0xffffffff))
class LR(ctypes.Structure): _fields_=[("pitch",ctypes.c_int),("bits",ctypes.c_void_p)]
for name,fmt in (("A8R8G8B8",21),("DXT1",0x31545844),("DXT3",0x33545844),("DXT5",0x35545844),("R5G6B5",23),("A4R4G4B4",26)):
  for lv in (1,0):
    t=ctypes.c_void_p(); hr=CT(dev,256,256,lv,0x200,fmt,0,ctypes.byref(t),None)&0xffffffff
    lk=None
    if hr==0:
      LockRect=ctypes.WINFUNCTYPE(ctypes.c_long,ctypes.c_void_p,ctypes.c_uint,ctypes.POINTER(LR),ctypes.c_void_p,wintypes.DWORD)(V(t)[19])
      lr=LR(); lk=hex(LockRect(t,1 if lv==0 else 0,ctypes.byref(lr),None,0)&0xffffffff)
    print(name,'levels',lv,'create',hex(hr),'lock',lk)
