"""Capture OutputDebugString messages from all processes (the DBWIN protocol), write them to a file.
python dbwin.py OUT.txt SECONDS
"""
import ctypes, sys, time
from ctypes import wintypes
k32 = ctypes.windll.kernel32
k32.CreateEventW.restype = wintypes.HANDLE
k32.CreateFileMappingW.restype = wintypes.HANDLE
k32.MapViewOfFile.restype = ctypes.c_void_p
k32.MapViewOfFile.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, wintypes.DWORD, ctypes.c_size_t]
k32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
k32.SetEvent.argtypes = [wintypes.HANDLE]
out, secs = sys.argv[1], float(sys.argv[2])
ready = k32.CreateEventW(None, False, False, "DBWIN_BUFFER_READY")
data = k32.CreateEventW(None, False, False, "DBWIN_DATA_READY")
mapping = k32.CreateFileMappingW(wintypes.HANDLE(-1), None, 4, 0, 4096, "DBWIN_BUFFER")
view = k32.MapViewOfFile(mapping, 4, 0, 0, 4096)
if not (ready and data and mapping and view): sys.exit("could not open DBWIN objects (another debugger listening?)")
f = open(out, "w", encoding="latin-1"); t0 = time.time(); n = 0
k32.SetEvent(ready)
while time.time() - t0 < secs:
    if k32.WaitForSingleObject(data, 200) == 0:
        pid = ctypes.c_uint32.from_address(view).value
        msg = ctypes.string_at(view + 4).decode("latin-1", "replace")
        f.write("%7.2f [%d] %s\n" % (time.time() - t0, pid, msg.rstrip())); f.flush(); n += 1
        k32.SetEvent(ready)
f.close(); print("captured", n, "messages")
