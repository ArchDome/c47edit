"""Record one process's own sound output (WASAPI process loopback, Windows 10 2004+): what the game plays, whichever
DirectSound path it takes (system dsound or DSOAL / OpenAL Soft), and nothing else on the PC. Used by the fair-audio
tests (Q56: footstep loudness against distance, left / right balance) and the headphone A/B recordings.

    rec = ProcLoop(pid); rec.start(); ...; pcm = rec.stop()     # float32 array (frames, 2), RATE Hz
    write_wav(path, pcm)

The capture runs in its own thread (COM MTA). The recording is taken after the session's mute: the target's sessions
are un-muted while it records (unmute=True), and headless's muter leaves the process alone for that time (muteaudio.hold;
before 2026-12-24 only C47_TEST_AUDIBLE=1 did that, and without it the recording had a 0.3 s hole every 0.5 s: holes()). Nothing here touches the mouse or keyboard; nothing is written except where write_wav is asked to.
"""
import ctypes, os, struct, sys, threading, time
from ctypes import POINTER, byref, c_void_p, c_uint32, c_uint64, c_int32, c_wchar_p, HRESULT
import numpy as np
import comtypes
from comtypes import GUID, IUnknown, COMMETHOD, COMObject
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "re"))
import muteaudio

RATE = 48000
CH = 2

class IActivateAudioInterfaceAsyncOperation(IUnknown):
    _iid_ = GUID("{72A22D78-CDE4-431D-B8CC-843A71199B6D}")
    _methods_ = [COMMETHOD([], HRESULT, "GetActivateResult",
                           (["out"], POINTER(HRESULT), "hr"), (["out"], POINTER(POINTER(IUnknown)), "unk"))]

class IActivateAudioInterfaceCompletionHandler(IUnknown):
    _iid_ = GUID("{41D949AB-9862-444A-80F6-C261334DA5EB}")
    _methods_ = [COMMETHOD([], HRESULT, "ActivateCompleted", (["in"], POINTER(IActivateAudioInterfaceAsyncOperation), "op"))]

class IAgileObject(IUnknown):
    _iid_ = GUID("{94ea2b94-e9cc-49e0-c0ff-ee64ca8f5b90}")
    _methods_ = []

class IAudioClient(IUnknown):
    _iid_ = GUID("{1CB9AD4C-DBFA-4c32-B178-C2F568A703B2}")
    _methods_ = [
        COMMETHOD([], HRESULT, "Initialize", (["in"], c_int32, "mode"), (["in"], c_uint32, "flags"), (["in"], ctypes.c_int64, "dur"),
                  (["in"], ctypes.c_int64, "period"), (["in"], c_void_p, "fmt"), (["in"], c_void_p, "session")),
        COMMETHOD([], HRESULT, "GetBufferSize", (["out"], POINTER(c_uint32), "n")),
        COMMETHOD([], HRESULT, "GetStreamLatency", (["out"], POINTER(ctypes.c_int64), "lat")),
        COMMETHOD([], HRESULT, "GetCurrentPadding", (["out"], POINTER(c_uint32), "n")),
        COMMETHOD([], HRESULT, "IsFormatSupported", (["in"], c_int32, "mode"), (["in"], c_void_p, "fmt"), (["in"], c_void_p, "closest")),
        COMMETHOD([], HRESULT, "GetMixFormat", (["in"], c_void_p, "fmt")),
        COMMETHOD([], HRESULT, "GetDevicePeriod", (["in"], c_void_p, "a"), (["in"], c_void_p, "b")),
        COMMETHOD([], HRESULT, "Start"),
        COMMETHOD([], HRESULT, "Stop"),
        COMMETHOD([], HRESULT, "Reset"),
        COMMETHOD([], HRESULT, "SetEventHandle", (["in"], c_void_p, "h")),
        COMMETHOD([], HRESULT, "GetService", (["in"], POINTER(GUID), "iid"), (["out"], POINTER(c_void_p), "obj")),
    ]

class IAudioCaptureClient(IUnknown):
    _iid_ = GUID("{C8ADBD64-E71E-48a0-A4DE-185C395CD317}")
    _methods_ = [
        COMMETHOD([], HRESULT, "GetBuffer", (["in"], POINTER(c_void_p), "data"), (["in"], POINTER(c_uint32), "frames"),
                  (["in"], POINTER(c_uint32), "flags"), (["in"], POINTER(c_uint64), "devpos"), (["in"], POINTER(c_uint64), "qpc")),
        COMMETHOD([], HRESULT, "ReleaseBuffer", (["in"], c_uint32, "frames")),
        COMMETHOD([], HRESULT, "GetNextPacketSize", (["out"], POINTER(c_uint32), "n")),
    ]

class _Done(COMObject):
    _com_interfaces_ = [IActivateAudioInterfaceCompletionHandler, IAgileObject]
    def __init__(self):
        super().__init__(); self.ev = threading.Event()
    def ActivateCompleted(self, op):
        self.ev.set(); return 0

class _Blob(ctypes.Structure):
    _fields_ = [("cb", c_uint32), ("p", c_void_p)]
class _PropVariant(ctypes.Structure):
    _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort), ("r3", ctypes.c_ushort), ("blob", _Blob)]

def _fmt():
    # WAVEFORMATEX, IEEE float, RATE Hz, CH channels
    return struct.pack("<HHIIHHH", 3, CH, RATE, RATE * CH * 4, CH * 4, 32, 0)

class ProcLoop:
    def __init__(self, pid, include_tree=True, unmute=True):
        """unmute: keep the target's audio sessions un-muted while recording (the recording is taken after the session's
        mute, and Windows remembers a mute per program between runs)."""
        self.pid = pid; self.tree = include_tree; self.unmute = unmute; self.unmuted = 0
        self.chunks = []; self.err = None; self.started = threading.Event(); self.stopping = threading.Event()
        self.t0 = None; self.frames = 0

    def start(self, timeout=10):
        self.th = threading.Thread(target=self._run, daemon=True); self.th.start()
        if not self.started.wait(timeout) or self.err:
            raise OSError("process loopback did not start: %s" % (self.err,))
        return self

    def now(self):
        """Seconds of audio recorded so far (the position a sound starting now lands at)."""
        return self.frames / float(RATE)

    def stop(self):
        self.stopping.set(); self.th.join(10)
        if self.err: raise OSError("process loopback: %s" % self.err)
        return np.concatenate(self.chunks) if self.chunks else np.zeros((0, CH), np.float32)

    def _run(self):
        if self.unmute: muteaudio.hold(self.pid)
        try:
            comtypes.CoInitializeEx(comtypes.COINIT_MULTITHREADED)
            params = struct.pack("<III", 1, self.pid, 0 if self.tree else 1)   # PROCESS_LOOPBACK, pid, include / exclude tree
            pbuf = ctypes.create_string_buffer(params, len(params))
            pv = _PropVariant(); pv.vt = 65; pv.blob.cb = len(params); pv.blob.p = ctypes.cast(pbuf, c_void_p)  # VT_BLOB
            done = _Done()
            op = POINTER(IActivateAudioInterfaceAsyncOperation)()
            act = ctypes.WinDLL("Mmdevapi.dll").ActivateAudioInterfaceAsync
            act.argtypes = [c_wchar_p, POINTER(GUID), c_void_p, c_void_p, c_void_p]; act.restype = HRESULT
            handler = done.QueryInterface(IActivateAudioInterfaceCompletionHandler)
            act("VAD\\Process_Loopback", byref(IAudioClient._iid_), ctypes.addressof(pv), handler, byref(op))
            if not done.ev.wait(10): raise OSError("activation timed out")
            hr, unk = op.GetActivateResult()
            if hr: raise OSError("activation failed %#x" % (hr & 0xffffffff))
            ac = unk.QueryInterface(IAudioClient)
            fmt = ctypes.create_string_buffer(_fmt(), 18)
            ac.Initialize(0, 0x00020000 | 0x00040000 | 0x80000000 | 0x08000000, 2000000, 0, ctypes.addressof(fmt), None)
            ev = ctypes.windll.kernel32.CreateEventW(None, False, False, None)
            ac.SetEventHandle(ev)
            p = ac.GetService(byref(IAudioCaptureClient._iid_))
            cap = ctypes.cast(c_void_p(p), POINTER(IAudioCaptureClient))
            ac.Start(); self.t0 = time.time(); self.started.set()
            data = c_void_p(); n = c_uint32(); fl = c_uint32(); dp = c_uint64(); qp = c_uint64()
            last_um = 0.0
            while not self.stopping.is_set():
                ctypes.windll.kernel32.WaitForSingleObject(ev, 100)
                if self.unmute and time.time() - last_um > 0.5:          # a session appears with the first sound
                    last_um = time.time()
                    try: self.unmuted += muteaudio.unmute_pid(self.pid)
                    except Exception: pass
                while True:
                    if cap.GetNextPacketSize() == 0: break
                    cap.GetBuffer(byref(data), byref(n), byref(fl), byref(dp), byref(qp))
                    k = n.value
                    if k:
                        if fl.value & 2 or not data.value: a = np.zeros((k, CH), np.float32)      # AUDCLNT_BUFFERFLAGS_SILENT
                        else: a = np.frombuffer(ctypes.string_at(data.value, k * CH * 4), np.float32).reshape(k, CH).copy()
                        self.chunks.append(a); self.frames += k
                    cap.ReleaseBuffer(k)
            ac.Stop()
        except Exception as e:
            self.err = repr(e); self.started.set()
        finally:
            if self.unmute: muteaudio.hold(self.pid, False)

def holes(pcm, min_s=0.05, rate=RATE):
    """[(start s, length s)] of digital silence (exact zeros, both channels) of min_s or longer after the first sound. A
    level with an ambience never has any: they mean the session was muted in between or the sound broke off."""
    z = np.all(np.asarray(pcm) == 0, axis=1)
    if z.all(): return [(0.0, len(z) / float(rate))]
    d = np.diff(np.concatenate([[0], z.astype(np.int8), [0]])); a = np.where(d == 1)[0]; b = np.where(d == -1)[0]
    return [(float(s) / rate, float(e - s) / rate) for s, e in zip(a, b) if s > 0 and e - s >= min_s * rate]

def session_muted(pid):
    """muteaudio.is_muted(pid) on a thread of its own (comtypes made this thread STA; muteaudio wants MTA)."""
    out = []
    th = threading.Thread(target=lambda: out.append(muteaudio.is_muted(pid))); th.start(); th.join(10)
    return out[0] if out else None

def write_wav(path, pcm, rate=RATE):
    """16-bit PCM wav of a float (frames, ch) array."""
    a = np.clip(pcm, -1, 1); i16 = (a * 32767).astype("<i2"); ch = a.shape[1] if a.ndim > 1 else 1
    d = i16.tobytes()
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(d)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, ch, rate, rate * ch * 2, ch * 2, 16)
                + b"data" + struct.pack("<I", len(d)) + d)

def db(x):
    return 20 * np.log10(max(float(x), 1e-9))

if __name__ == "__main__":
    import sys
    pid = int(sys.argv[1]); secs = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
    r = ProcLoop(pid).start(); time.sleep(secs); pcm = r.stop()
    print("%d frames, peak %.4f, rms L %.1f dB R %.1f dB" % (len(pcm), np.abs(pcm).max() if len(pcm) else 0,
          db(np.sqrt((pcm[:, 0] ** 2).mean())) if len(pcm) else -180, db(np.sqrt((pcm[:, 1] ** 2).mean())) if len(pcm) else -180))
