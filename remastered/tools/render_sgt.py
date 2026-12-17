"""Render Hitman: Codename 47 DirectMusic segments (.sgt) to WAV with a small software synth.

usage: python tools/render_sgt.py <file.sgt> [more.sgt ...] [--all] [--out DIR] [--max SECONDS]

Why a software synth: dmime.dll is only installed as 32-bit on this machine and only 64-bit Python exists, so
DirectMusic itself is not reachable. The segments here are plain: a sequence track (note-ons), a tempo track and a
band track naming the DLS bank. We play those notes through the DLS wavetable (PCM16 samples, regions, loops,
volume envelope, pan). Pitch bend/CC curves, filters and LFOs are not modelled (these tracks use none).

Reads game data from the clean install (read-only). Output goes to J:\\GameDev\\C47\\music-preview\\<folder>\\<name>.wav
(git-ignored: game data, never commit or upload).
"""
import argparse, os, struct, sys, wave
import numpy as np

SR = 44100
PPQ = 768
GM_DLS = r"C:\Windows\System32\drivers\gm.dls"  # fallback bank (read-only)
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CLEAN_MUSIC = None


def find_clean_music():
    for base in (REPO, os.path.dirname(os.path.dirname(REPO)) + os.sep + "C47", r"J:\GameDev\C47"):
        p = os.path.join(base, "Hitman Codename 47 GOG FRESH", "Music")
        if os.path.isdir(p):
            return p
    raise SystemExit("clean install Music folder not found")


def default_out():
    # worktrees live in C47-wt\<name>; the shared output lives next to the main checkout
    return r"J:\GameDev\C47\music-preview"


# ---------------------------------------------------------------- RIFF
def chunks(d, o, end):
    """yield (id, type_or_None, data_start, data_end)"""
    while o + 8 <= end:
        cid = d[o:o + 4]
        sz = struct.unpack_from('<I', d, o + 4)[0]
        if cid in (b'RIFF', b'LIST'):
            yield cid, d[o + 8:o + 12], o + 12, o + 8 + sz
        else:
            yield cid, None, o + 8, o + 8 + sz
        o += 8 + sz + (sz & 1)


def u16s(b):
    return b.decode('utf-16le', 'ignore').rstrip('\0')


# ---------------------------------------------------------------- DLS
class Region:
    pass


class DLS:
    def __init__(self, path):
        d = open(path, 'rb').read()
        self.waves = {}   # offset -> (np float32 samples, rate)
        self.cues = []
        self.instruments = []   # (bank, prog, regions, instr_art)
        top = list(chunks(d, 0, len(d)))[0]
        wvpl_start = 0
        for cid, ty, s, e in chunks(d, top[2], top[3]):
            if cid == b'ptbl':
                n = struct.unpack_from('<I', d, s + 4)[0]
                self.cues = list(struct.unpack_from('<%dI' % n, d, s + 8))
            elif ty == b'wvpl':
                wvpl_start = s
                for c2, t2, s2, e2 in chunks(d, s, e):
                    if t2 == b'wave':
                        self.waves[s2 - 12 - s] = self._wave(d, s2, e2)
        for cid, ty, s, e in chunks(d, top[2], top[3]):
            if ty == b'lins':
                for c2, t2, s2, e2 in chunks(d, s, e):
                    if t2 == b'ins ':
                        self._instrument(d, s2, e2)

    @staticmethod
    def _wave(d, s, e):
        rate, data, wsmp = 22050, None, None
        for cid, ty, s2, e2 in chunks(d, s, e):
            if cid == b'fmt ':
                tag, ch, rate, _, _, bits = struct.unpack_from('<HHIIHH', d, s2)
                if tag != 1 or bits != 16 or ch != 1:
                    raise ValueError('unsupported wave format %r' % ((tag, ch, bits),))
            elif cid == b'data':
                data = np.frombuffer(d, dtype='<i2', count=(e2 - s2) // 2, offset=s2).astype(np.float32) / 32768.0
            elif cid == b'wsmp':
                wsmp = DLS._wsmp(d, s2)
        return data, rate, wsmp

    @staticmethod
    def _wsmp(d, s):
        cb, unity, fine, atten, opts, nloops = struct.unpack_from('<IHhiII', d, s)
        loop = None
        if nloops:
            _, ltype, lstart, llen = struct.unpack_from('<IIII', d, s + cb)
            loop = (lstart, llen)
        return unity, fine, atten, loop

    @staticmethod
    def _art(d, s, e, art):
        for cid, ty, s2, e2 in chunks(d, s, e):
            if cid in (b'art1', b'art2'):
                cb, n = struct.unpack_from('<II', d, s2)
                for k in range(n):
                    src, ctl, dst, tr, scale = struct.unpack_from('<HHHHi', d, s2 + cb + k * 12)
                    if src == 0 and ctl == 0:
                        art[dst] = scale

    def _instrument(self, d, s, e):
        regions, art, bank, prog = [], {}, 0, 0
        for cid, ty, s2, e2 in chunks(d, s, e):
            if cid == b'insh':
                _, bank, prog = struct.unpack_from('<III', d, s2)
            elif ty == b'lrgn':
                for c3, t3, s3, e3 in chunks(d, s2, e2):
                    if t3 in (b'rgn ', b'rgn2'):
                        r = Region()
                        r.art, r.wsmp, r.link = {}, None, None
                        for c4, t4, s4, e4 in chunks(d, s3, e3):
                            if c4 == b'rgnh':
                                r.klo, r.khi, r.vlo, r.vhi = struct.unpack_from('<HHHH', d, s4)
                            elif c4 == b'wsmp':
                                r.wsmp = self._wsmp(d, s4)
                            elif c4 == b'wlnk':
                                r.link = struct.unpack_from('<HHII', d, s4)[3]
                            elif t4 == b'lart' or t4 == b'lar2':
                                self._art(d, s4, e4, r.art)
                        regions.append(r)
            elif ty in (b'lart', b'lar2'):
                self._art(d, s2, e2, art)
        self.instruments.append((bank, prog, regions, art))

    def find(self, bank, prog, drums):
        want = (bank & 0x7f7f) | (0x80000000 if drums else 0)
        best = None
        for b, p, regs, art in self.instruments:
            if p != prog:
                continue
            key = (b & 0x7f7f) | (b & 0x80000000)
            if key == want:
                return regs, art
            if bool(b & 0x80000000) == drums and best is None:
                best = (regs, art)   # right program, other bank
        return best

    def wave_for(self, r):
        cue = self.cues[r.link]
        return self.waves[cue]


def tc_seconds(v):
    return 2.0 ** (v / (1200.0 * 65536.0))


# ---------------------------------------------------------------- segment
class Segment:
    def __init__(self, path):
        d = open(path, 'rb').read()
        self.path = path
        self.length = None
        self.tempos = [(0, 120.0)]
        self.events = []     # (tick, dur, pchannel, note, vel)
        self.band = {}       # pchannel -> dict(patch, vol, pan, transpose, flags, dlsfile)
        top = list(chunks(d, 0, len(d)))[0]
        for cid, ty, s, e in chunks(d, top[2], top[3]):
            if cid == b'segh':
                _, self.length = struct.unpack_from('<II', d, s)
            elif ty == b'trkl':
                for c2, t2, s2, e2 in chunks(d, s, e):
                    if t2 == b'DMTK':
                        self._track(d, s2, e2)
        if not self.length:
            self.length = max((t + du for t, du, *_ in self.events), default=PPQ * 4)
        self.tempos.sort()

    def _track(self, d, s, e):
        for cid, ty, s2, e2 in chunks(d, s, e):
            if cid == b'tetr':
                cb = struct.unpack_from('<I', d, s2)[0]
                n = (e2 - s2 - 4) // 12 if cb == 12 else (e2 - s2 - 4) // cb
                item = 12 if cb == 12 else cb
                self.tempos = []
                for k in range(n):
                    t, = struct.unpack_from('<i', d, s2 + 4 + k * item)
                    bpm, = struct.unpack_from('<d', d, s2 + 4 + k * item + (4 if item == 12 else 8))
                    self.tempos.append((t, bpm))
            elif cid == b'seqt':
                for c3, t3, s3, e3 in chunks(d, s2, e2):
                    if c3 == b'evtl':
                        cb = struct.unpack_from('<I', d, s3)[0]
                        for p in range(s3 + 4, e3 - cb + 1, cb):
                            t, du, ch, off, st, b1, b2 = struct.unpack_from('<iiIhBBB', d, p)
                            if st & 0xf0 == 0x90 and b2:
                                self.events.append((t + off, max(du, 1), ch, b1, b2))
            elif ty == b'DMBT':
                for c3, t3, s3, e3 in chunks(d, s2, e2):
                    if t3 == b'lbdl':
                        for c4, t4, s4, e4 in chunks(d, s3, e3):
                            if t4 == b'lbnd':
                                self._band(d, s4, e4)

    def _band(self, d, s, e):
        for cid, ty, s2, e2 in chunks(d, s, e):
            if ty == b'DMBD':
                for c3, t3, s3, e3 in chunks(d, s2, e2):
                    if t3 == b'lbil':
                        for c4, t4, s4, e4 in chunks(d, s3, e3):
                            if t4 == b'lbin':
                                self._instr(d, s4, e4)

    def _instr(self, d, s, e):
        info = {'dls': None}
        for cid, ty, s2, e2 in chunks(d, s, e):
            if cid == b'bins':
                patch, assign = struct.unpack_from('<II', d, s2)
                pch, flags = struct.unpack_from('<II', d, s2 + 24)
                pan, vol, trans = struct.unpack_from('<BBh', d, s2 + 32)
                info.update(patch=patch, pch=pch, flags=flags,
                            pan=pan if flags & 0x20 else 64, vol=vol if flags & 0x10 else 100,
                            trans=trans if flags & 0x80 else 0)
            elif ty == b'DMRF':
                for c3, t3, s3, e3 in chunks(d, s2, e2):
                    if c3 == b'file':
                        info['dls'] = u16s(d[s3:e3])
        if 'pch' in info:
            self.band[info['pch']] = info

    def tick_to_sec(self, tick):
        t, acc, last_t, bpm = 0.0, 0.0, 0, self.tempos[0][1]
        for tt, b in self.tempos:
            if tt >= tick:
                break
            acc += (tt - last_t) * 60.0 / (bpm * PPQ)
            last_t, bpm = tt, b
        return acc + (tick - last_t) * 60.0 / (bpm * PPQ)


# ---------------------------------------------------------------- synth
_dls_cache = {}


def load_dls(path):
    if path not in _dls_cache:
        _dls_cache[path] = DLS(path)
    return _dls_cache[path]


def dls_path_for(seg_dir, name):
    if name:
        for cand in (os.path.join(seg_dir, name), os.path.join(os.path.dirname(seg_dir), name)):
            if os.path.isfile(cand):
                return cand
    return GM_DLS


def render_note(dls, regs, iart, note, vel, dur_s, gain, pan):
    reg = None
    for r in regs:
        if r.klo <= note <= r.khi and r.vlo <= vel <= r.vhi:
            reg = r
            break
    if reg is None:
        return None
    data, rate, wwsmp = dls.wave_for(reg)
    unity, fine, atten, loop = reg.wsmp or wwsmp
    art = dict(iart)
    art.update(reg.art)
    ratio = (rate / SR) * 2.0 ** ((note - unity - fine / 100.0 * 0 + fine / 100.0) / 12.0)
    atk = tc_seconds(art.get(0x206, -0x80000000 + 0)) if 0x206 in art else 0.002
    dec = tc_seconds(art[0x207]) if 0x207 in art else 0.0
    sus = max(0.0, min(1.0, art.get(0x20A, 1000 * 65536) / 65536.0 / 1000.0))
    rel = tc_seconds(art[0x209]) if 0x209 in art else 0.05
    atk = max(0.002, min(atk, 20.0)) if 0x206 in art else 0.002
    rel = max(0.01, min(rel, 4.0))
    dec = min(dec, 30.0)
    total_s = dur_s + rel
    n = int(total_s * SR) + 1
    pos = np.arange(n, dtype=np.float64) * ratio
    ln = len(data)
    if loop and loop[1] > 8:
        ls, ll = loop
        m = pos >= ls + ll
        pos[m] = ls + (pos[m] - ls) % ll
        valid = n
    else:
        valid = int(np.searchsorted(pos, ln - 1))
        pos = pos[:valid]
    if valid <= 1:
        return None
    i0 = np.floor(pos).astype(np.int64)
    fr = (pos - i0).astype(np.float32)
    i1 = np.minimum(i0 + 1, ln - 1)
    y = data[i0] * (1 - fr) + data[i1] * fr
    t = np.arange(len(y)) / SR
    env = np.minimum(1.0, t / atk)
    if sus < 1.0 and dec > 0:
        env = env * np.where(t > atk, np.maximum(sus, 10 ** (-3 * np.clip(t - atk, 0, None) / max(dec, 1e-3)) * (1 - sus) + sus), 1.0)
    on = int(dur_s * SR)
    if on < len(y):
        rt = np.arange(len(y) - on) / SR
        env[on:] = env[on - 1 if on else 0] * np.clip(1 - rt / rel, 0, 1) ** 2
        y = y[:on + int(rel * SR)]
        env = env[:len(y)]
    vg = (vel / 127.0) ** 2
    wave_gain = 10 ** (-(atten / 65536.0) / 20.0) if atten else 1.0   # wsmp gain is 1/65536 dB
    art_atten = 10 ** (-(art.get(0x1, 0) / 65536.0 / 10.0) / 20.0) if art.get(0x1, 0) else 1.0
    pan_art = art.get(0x4, 0) / 65536.0 / 1000.0   # +-0.5
    p = min(1.0, max(0.0, pan / 127.0 + pan_art))
    y = y * env * vg * gain * wave_gain * art_atten
    return y, p


def render(seg, max_seconds=90.0):
    seg_dir = os.path.dirname(os.path.abspath(seg.path))
    length_s = min(seg.tick_to_sec(seg.length), max_seconds)
    total = int((length_s + 3.0) * SR)
    mix = np.zeros((total, 2), np.float32)
    missing = set()
    inst = {}
    for pch, info in seg.band.items():
        dls = load_dls(dls_path_for(seg_dir, info['dls']))
        patch = info['patch']
        bank = ((patch >> 16) & 0x7f) << 8 | ((patch >> 8) & 0x7f)
        drums = bool(patch & 0x80000000) or ((patch >> 16) & 0xff) == 0x80 or (pch % 16 == 9 and 0)
        found = dls.find(bank, patch & 0x7f, drums)
        if found is None:
            found = dls.find(0, patch & 0x7f, drums) or (dls.instruments[0][2:] if dls.instruments else None)
        inst[pch] = (dls, found, info)
    for t, du, ch, note, vel in seg.events:
        s0 = seg.tick_to_sec(t)
        if s0 >= length_s:
            continue
        if ch not in inst or inst[ch][1] is None:
            missing.add(ch)
            continue
        dls, (regs, iart), info = inst[ch]
        n = note + info['trans']
        dur = max(0.02, seg.tick_to_sec(t + du) - s0)
        res = render_note(dls, regs, iart, n, vel, dur, (info['vol'] / 127.0) ** 2 * 0.5, info['pan'])
        if res is None:
            continue
        y, p = res
        a = int(s0 * SR)
        y = y[:max(0, total - a)]
        mix[a:a + len(y), 0] += y * np.cos(p * np.pi / 2)
        mix[a:a + len(y), 1] += y * np.sin(p * np.pi / 2)
    end = int((length_s + 3.0) * SR)
    # trim tail of silence
    peak_env = np.abs(mix).max(axis=1)
    nz = np.nonzero(peak_env > 1e-4)[0]
    end = min(total, (nz[-1] + 1) if len(nz) else total)
    end = min(end, int((length_s + 3.0) * SR))
    mix = mix[:end]
    if end / SR > length_s + 0.01:   # the part after the segment end is the release tail: fade it
        k = int(length_s * SR)
    pk = np.abs(mix).max() if len(mix) else 0
    if pk > 0:
        mix *= 0.89 / pk
    return mix, missing


def write_wav(path, mix):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    pcm = (np.clip(mix, -1, 1) * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='*')
    ap.add_argument('--all', action='store_true', help='render every .sgt under the clean install Music folder (not Low/)')
    ap.add_argument('--low', action='store_true', help='with --all: also the Low/ duplicates')
    ap.add_argument('--out', default=default_out())
    ap.add_argument('--max', type=float, default=90.0)
    a = ap.parse_args()
    music = find_clean_music()
    files = list(a.files)
    if a.all:
        for root, dirs, fs in os.walk(music):
            rel = os.path.relpath(root, music)
            if rel.split(os.sep)[0] == 'Low' and not a.low:
                continue
            files += [os.path.join(root, f) for f in sorted(fs) if f.lower().endswith('.sgt')]
    if not files:
        ap.error('give .sgt files or --all')
    for f in files:
        f = os.path.abspath(f)
        folder = os.path.basename(os.path.dirname(f))
        if os.path.normpath(os.path.dirname(os.path.dirname(f))) != os.path.normpath(music):
            folder = os.path.relpath(os.path.dirname(f), music).replace(os.sep, '_') if f.startswith(music) else folder
        out = os.path.join(a.out, folder, os.path.splitext(os.path.basename(f))[0] + '.wav')
        try:
            seg = Segment(f)
            mix, missing = render(seg, a.max)
            write_wav(out, mix)
            peak = float(np.abs(mix).max()) if len(mix) else 0.0
            print('%-60s %6.1fs notes=%d peak=%.2f%s' % (out, len(mix) / SR, len(seg.events), peak,
                  ' MISSING pchannels %s' % sorted(missing) if missing else ''))
        except Exception as ex:
            print('FAILED', f, repr(ex))


if __name__ == '__main__':
    main()
