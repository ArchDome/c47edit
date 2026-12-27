"""Q56 fair audio: the footstep waves of a level as float arrays (decoded from its Pack.WAV / PackRepeat.WAV + the game's
Repeat.WAV), and a matched filter that finds those steps in a recording of the game's output (tools/procloop.py) with
their level and left / right balance - below the ambience too. Game data is only read in memory, never written.

    waves = step_waves(level_zip, game_dir)          # {sound name: (float32 mono at 22050 Hz, SNDC volume, p2)}
    hits = find_steps(pcm, rate, waves)              # [(t, name, level dB re the wave at full scale, L-R dB, score)]
"""
import os, struct, sys, zipfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import c47spk as S, rr_sd_sounds as R, rr_voice as V

def _pcm(maindata):
    """A WPCM subchunk (a whole RIFF file) -> (float32 mono, rate)."""
    d = bytes(maindata); fmt = d.find(b"fmt "); tag, ch, rate = struct.unpack_from("<HHI", d, fmt + 8)
    bits = struct.unpack_from("<H", d, fmt + 22)[0]; dp = d.find(b"data"); n = struct.unpack_from("<I", d, dp + 4)[0]
    raw = d[dp + 8:dp + 8 + n]
    if tag == 0x11: a = np.array(V.adpcm_decode(raw), np.float32) / 32768.0         # IMA ADPCM (512-byte blocks, mono)
    elif tag == 1 and bits == 16: a = np.frombuffer(raw[:len(raw) // 2 * 2], "<i2").astype(np.float32) / 32768.0
    else: raise ValueError("wave format %#x/%d" % (tag, bits))
    if ch == 2: a = a.reshape(-1, 2).mean(1)
    return a, rate

def step_waves(zpath, game_dir, prefix="Steps_"):
    lv = S.Level(zpath); ands, types, sndr = R.audio(lv)
    waves = R.parse(types["WAVC"], 0); snds = R.parse(types["SNDC"], 5)
    zr = zipfile.ZipFile(zpath); names = zr.namelist()
    if "Pack.WAV" in names: wav = S.read_chunk(zr.read("Pack.WAV"))
    else: wav = R.expand_wav(zr.read("PackRepeat.WAV"), open(os.path.join(game_dir, "Repeat.WAV"), "rb").read())
    by_wid = {wid: k for k, (wid, n, m) in enumerate(waves)}
    out = {}
    for sid, n, m in snds:
        if not n.startswith(prefix): continue
        wid = struct.unpack("<I", m[0])[0]
        if wid not in by_wid: continue
        a, rate = _pcm(wav.subchunks[by_wid[wid]].maindata)
        out[n] = (a, rate, struct.unpack("<f", m[1])[0], struct.unpack("<f", m[2])[0])
    return out

def _resample(a, r0, r1):
    n = int(round(len(a) * r1 / r0)); return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)

def _pre(x, times=3, c=0.97):
    """Pre-emphasis (first difference, `times` over): steps are clicks, the ambience is broadband rumble - without it
    the harbour's ambience correlates with a step about as well as a step 30 dB down does."""
    y = np.asarray(x, np.float64)
    for _ in range(times): y = np.concatenate([[y[0]], y[1:] - c * y[:-1]])
    return y

def find_steps(pcm, rate, waves, z_min=20.0, hop_s=0.15, attack_s=0.25):
    """Matched filter of every step wave against the recording (both pre-emphasised). For each wave the projection gain
    g(t) (the recording's amount of that wave; 1 = the wave as stored, full scale) is compared with its own noise over
    the whole recording: z = |g| / (1.4826 * median |g|). A hit = z >= z_min, the best wave per hop_s window.
    Level = 20 log10 |g| of the louder channel (dB re the stored wave), L-R = the two channels' gains (dB).
    Checked by injecting a stored step into a C2_2 harbour recording (-43 dBFS ambience): -30 / -40 / -50 dB ->
    z 62 / 21 / 6; the ambience alone reaches z 14."""
    n = len(pcm); best = {}; win = int(hop_s * rate)
    xm, xl, xr = _pre(pcm.mean(1)), _pre(pcm[:, 0]), _pre(pcm[:, 1])
    for name, (a, r0, vol, p2) in waves.items():
        t = _pre(_resample(a, r0, rate)[: int(attack_s * rate)])
        en = float((t ** 2).sum()); L = len(t)
        if en <= 0 or n <= L: continue
        m = 1 << int(np.ceil(np.log2(n + L))); T = np.fft.rfft(t[::-1], m)
        def gain(x): return np.fft.irfft(np.fft.rfft(x, m) * T, m)[L - 1:n] / en
        g = gain(xm); z = np.abs(g) / max(1.4826 * float(np.median(np.abs(g))), 1e-12)
        gl, gr = gain(xl), gain(xr)
        for k0 in range(0, len(z), win):
            seg = z[k0:k0 + win]
            if not len(seg): continue
            j = int(np.argmax(seg)); s_ = float(seg[j])
            if s_ < z_min: continue
            i = k0 + j; key = k0 // win
            if key not in best or best[key][4] < s_:
                best[key] = (i / rate, name, 20 * np.log10(max(abs(gl[i]), abs(gr[i]), 1e-9)),
                             20 * np.log10(max(abs(gl[i]), 1e-9) / max(abs(gr[i]), 1e-9)), s_)
    return [best[k] for k in sorted(best)]
