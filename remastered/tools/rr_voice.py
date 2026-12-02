"""Remastered and Restored: Lee Hong's voice lines (Hitman: Contracts, mission 8-4) + the death jingle.

Source audio is the owner's own (HitmanAudioTool folder "Sounds from contracts for C47" and the "Cool Sounds" folder);
copies live in mod/assets/voice (gitignored with every *.wav: game data stays local).

  speech: C1_4_LeeHong_Taunt_01..03.wav / _Escape_01.wav are converted to the game's speech format (IMA ADPCM, mono,
    22050 Hz, 512-byte blocks, 1017 samples per block - the same as Sounds/Speech/English.bin's entries) and appended to
    English.bin; English.idx is a text listing ("-rw-rw-r--   1 zope  <size> Oct 17 14:25 <name>.wav", CRLF) whose order
    and sizes locate the entries (the sizes add up to the .bin: 840 files before). A resource C1_4/Dialogs_1/LeeHong/X is
    the entry C1_4_Dialogs_1_LeeHong_X.wav; its subtitle text is in Setup/locale.zip's resources.xml (LOCALE below).
  script: C1_4_LeeHong.sdl - a taunt now and then while he fights 47 (in-world, he keeps fighting), the escape line
    when Tzun's poisoning cut sequence ends and he runs back to his HQ (Zun sends him SpawnHQ).
  death jingle: Sounds/DeathJingle.wav (11025 Hz mono, as given), played by c47menu's death_music.rs.
"""
import glob
import os, re, shutil, struct

HERE = os.path.dirname(os.path.abspath(__file__)); C47 = os.path.dirname(HERE)
VOICE_DIRS = [os.path.join(C47, "mod", "assets", "voice"),
              os.path.join(C47, "editors", "HitmanAudioTool_v1.0.1", "Sounds from contracts for C47"),
              r"J:\GameDev\C47\editors\HitmanAudioTool_v1.0.1\Sounds from contracts for C47",
              ] + sorted(glob.glob(os.path.join(C47, "editors", "HitmanAudioTool_v1.0.1", "Cool Sounds*")))

# (resource, source wav, subtitle) - the subtitle texts are placeholders until the lines are transcribed
LINES = [("Taunt1", "C08-4_LeeHong_Taunt_01.wav", "..."),
         ("Taunt2", "C08-4_LeeHong_Taunt_02.wav", "..."),
         ("Taunt3", "C08-4_LeeHong_Taunt_03.wav", "..."),
         ("Escape1", "C08-4_LeeHong_Escape_01.wav", "...")]
PREFIX = "C1_4/Dialogs_1/LeeHong/"
LOCALE_ANCHOR = re.compile(rb'(<folder id="LeeHong">.*?)(</folder>)', re.S)
JINGLE = "Full Death Jingle.wav"

def find(name):
    for d in VOICE_DIRS:
        p = os.path.join(d, name)
        if os.path.isfile(p): return p
    return None

def available():
    return all(find(w) for _, w, _ in LINES)

# ------------------------------------------------------------------ IMA ADPCM (Microsoft layout)
STEPS = [7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130,
         143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282,
         1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630,
         9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767]
INDEX = [-1, -1, -1, -1, 2, 4, 6, 8]
BLOCK = 512; PER_BLOCK = (BLOCK - 4) * 2 + 1

def _enc(sample, pred, idx):
    step = STEPS[idx]; diff = sample - pred; code = 0
    if diff < 0: code = 8; diff = -diff
    d = step >> 3
    if diff >= step: code |= 4; diff -= step; d += step
    if diff >= step >> 1: code |= 2; diff -= step >> 1; d += step >> 1
    if diff >= step >> 2: code |= 1; d += step >> 2
    pred = pred - d if code & 8 else pred + d
    pred = max(-32768, min(32767, pred))
    idx = max(0, min(88, idx + INDEX[code & 7]))
    return code, pred, idx

def adpcm_encode(samples):
    """samples: list of ints (16 bit mono). Returns (blocks bytes, number of samples)."""
    out = bytearray(); n = len(samples); i = 0
    while i < n:
        chunk = samples[i:i + PER_BLOCK]
        if len(chunk) < PER_BLOCK: chunk = list(chunk) + [chunk[-1]] * (PER_BLOCK - len(chunk))
        pred = chunk[0]; idx = 0
        out += struct.pack("<hBB", pred, idx, 0)
        nib = []
        for s in chunk[1:]:
            c, pred, idx = _enc(s, pred, idx); nib.append(c)
        for k in range(0, len(nib), 2): out.append(nib[k] | (nib[k + 1] << 4))
        i += PER_BLOCK
    return bytes(out), n

def adpcm_decode(data):
    out = []
    for b in range(0, len(data), BLOCK):
        blk = data[b:b + BLOCK]
        pred, idx = struct.unpack_from("<hB", blk, 0); out.append(pred)
        for byte in blk[4:]:
            for code in (byte & 15, byte >> 4):
                step = STEPS[idx]; d = step >> 3
                if code & 4: d += step
                if code & 2: d += step >> 1
                if code & 1: d += step >> 2
                pred = max(-32768, min(32767, pred - d if code & 8 else pred + d))
                idx = max(0, min(88, idx + INDEX[code & 7])); out.append(pred)
    return out

def read_wav(path):
    """16-bit PCM mono wav -> (samples, rate)."""
    import wave
    w = wave.open(path); assert w.getsampwidth() == 2
    ch = w.getnchannels(); rate = w.getframerate(); raw = w.readframes(w.getnframes()); w.close()
    import array
    a = array.array("h"); a.frombytes(raw)
    if ch > 1: a = array.array("h", a[0::ch])
    return list(a), rate

def to_22050(samples, rate):
    if rate == 22050: return samples
    import numpy as np
    x = np.asarray(samples, dtype=np.float64)
    if rate % 22050 == 0:                                            # 44100: a windowed-sinc low-pass, then every 2nd
        r = rate // 22050; taps = 8 * r + 1; n = np.arange(taps) - taps // 2
        h = np.sinc(n / r * 0.92) * np.hamming(taps); h /= h.sum()
        x = np.convolve(x, h, mode="same")[::r]
    else:
        t = np.arange(int(len(x) * 22050 / rate)) * rate / 22050.0
        x = np.interp(t, np.arange(len(x)), x)
    return [int(max(-32768, min(32767, round(v)))) for v in x]

def speech_wav(path):
    s, rate = read_wav(path); s = to_22050(s, rate)
    data, n = adpcm_encode(s)
    fmt = struct.pack("<HHIIHHHH", 17, 1, 22050, 11100, BLOCK, 4, 2, PER_BLOCK)
    body = b"WAVE" + b"fmt " + struct.pack("<I", 20) + fmt + b"fact" + struct.pack("<II", 4, n) + b"data" + struct.pack("<I", len(data)) + data
    return b"RIFF" + struct.pack("<I", len(body)) + body

# ------------------------------------------------------------------ English.idx / .bin
def entry_name(res): return (PREFIX + res).replace("/", "_") + ".wav"

def idx_line(size, name): return "-rw-rw-r--   1 zope        %d Oct 17 14:25 %s\r\n" % (size, name)

def pack_speech(fresh_dir, out_dir):
    """Append the lines to English.idx / English.bin (from fresh_dir/Sounds/Speech into out_dir/Sounds/Speech).
    Returns the number of entries added (0 = nothing to do)."""
    src = os.path.join(fresh_dir, "Sounds", "Speech"); dst = os.path.join(out_dir, "Sounds", "Speech")
    idx = open(os.path.join(src, "English.idx"), "rb").read().decode("latin-1")
    names = {m.group(1) for m in re.finditer(r"\s(\S+\.wav)\s*$", idx, re.M)}
    new = [(entry_name(r), find(w)) for r, w, _ in LINES if entry_name(r) not in names]
    if not new or any(p is None for _, p in new): return 0
    os.makedirs(dst, exist_ok=True)
    shutil.copy2(os.path.join(src, "English.bin"), os.path.join(dst, "English.bin"))
    add_idx = ""
    with open(os.path.join(dst, "English.bin"), "ab") as f:
        for name, p in new:
            w = speech_wav(p); f.write(w); add_idx += idx_line(len(w), name)
    if not idx.endswith("\r\n"): idx += "\r\n"
    open(os.path.join(dst, "English.idx"), "wb").write((idx + add_idx).encode("latin-1"))
    return len(new)

def locale_xml(x):
    """resources.xml bytes with the LeeHong lines added (None = anchor not found / already there)."""
    if b'<resource id="Taunt1">' in x: return None
    m = list(LOCALE_ANCHOR.finditer(x))
    if len(m) != 1: return None
    extra = b"".join(b'<resource id="%s">\n<string>%s</string>\n<file/>\n</resource>\n' % (r.encode(), t.encode()) for r, _, t in LINES)
    return x[:m[0].end(1)] + extra + x[m[0].start(2):]

def jingle_path(): return find(JINGLE)

# ------------------------------------------------------------------ C1_4_LeeHong.sdl
MEMBERS = """	// R&R: Lee Hong's voice (rr_voice.py)
	float	fRRTauntNext = 0.0;
	float	fRRTauntOff = 0.0;
"""

FUNCTION = """	// R&R: a taunt now and then while he fights 47 (in-world, no dialog camera; he keeps fighting)
	function RRTaunt()
	{
		float fRRNow = System.GetTime();
		if (fRRTauntOff > 0.0 && fRRNow >= fRRTauntOff)
		{
			fRRTauntOff = 0.0;
			if (Com.GetSceneInt("RR_SubOwner") == iRefThis)
			{
				Com.SetSceneInt("RR_SubOwner", 0);
				Dialog.RemoveText();
			}
		}
		if (!bHitmanVisible || fRRNow < fRRTauntNext || fRRNow < Com.GetSceneFloat("RR_SpeechUntil"))
			return;
		int iRRN;
		iRRN = System.random() * 3.0;
		iRRN = iRRN + 1;
		string sRRLine = "C1_4/Dialogs_1/LeeHong/Taunt" # iRRN;
		if (!Dialog.ResourceExists(sRRLine))
			return;
		Dialog.SetActorA(TrackLinkObj.Ref());
		Dialog.SetActorB(0);
		System.print("RRSAY " # sRRLine);
		float fRRT = Dialog.ShowText(sRRLine);
		float fRRUntil = fRRNow + fRRT;
		Com.SetSceneFloat("RR_SpeechUntil", fRRUntil);
		Com.SetSceneInt("RR_SubOwner", iRefThis);
		fRRTauntOff = fRRNow + fRRT + 1.5;
		fRRTauntNext = fRRNow + fRRT + 8.0 + System.random() * 8.0;
	}

"""

STATE = """	// R&R: Tzun is poisoned (the cut sequence is over): Lee Hong shouts and runs back to his HQ
	state RREscape()
	{
		string sRRLine = "C1_4/Dialogs_1/LeeHong/Escape1";
		float fRRT = 0.0;
		if (Dialog.ResourceExists(sRRLine))
		{
			Dialog.SetActorA(TrackLinkObj.Ref());
			Dialog.SetActorB(0);
			System.print("RRSAY " # sRRLine);
			fRRT = Dialog.ShowText(sRRLine);
			float fRRUntil = System.GetTime() + fRRT;
			Com.SetSceneFloat("RR_SpeechUntil", fRRUntil);
			Com.SetSceneInt("RR_SubOwner", iRefThis);
		}
		float fRRStart = System.GetTime();
		RunToRefLocationWait(refPosHQ_2);
		float fRRLeft = fRRT + 1.5 - (System.GetTime() - fRRStart);
		if (fRRLeft > 0.0)
			sleep(fRRLeft);
		if (Com.GetSceneInt("RR_SubOwner") == iRefThis)
		{
			Com.SetSceneInt("RR_SubOwner", 0);
			Dialog.RemoveText();
		}
		SwitchState( Idle );
	}

"""

def patch_leehong(text):
    """Returns (new text, ok)."""
    nl = "\r\n" if "\r\n" in text else "\n"
    fix = lambda s: s.replace("\n", nl)
    if "RRTaunt" in text: return text, False
    a = re.search(r"\n\tbool\s+bAtHQ;[^\n]*\n", text)
    b = re.search(r"\n\tstate StartingPoint\(\)", text)
    c = re.search(r"(state AttackHitman\(\)\s*\{)", text)
    d = re.search(r"(SpawnHQ:\s*\{.*?)SwitchState\(\s*Idle\s*\);", text, re.S)
    e = re.search(r"\n\tHandleEvent\(InEvent ev\)", text, re.I)
    if not (a and b and c and d and e): return text, False
    # apply from the end so the offsets stay valid
    text = text[:d.end(1)] + "SwitchState( RREscape );" + text[d.end():]
    text = text[:e.start() + 1] + fix(STATE) + text[e.start() + 1:]
    text = text[:c.end()] + nl + "\t\tRRTaunt();" + text[c.end():]
    text = text[:b.start() + 1] + fix(FUNCTION) + text[b.start() + 1:]
    text = text[:a.end()] + fix(MEMBERS) + text[a.end():]
    return text, True

def patch(read, names):
    """Level C1_4: {member name: new bytes} for the Lee Hong script."""
    out = {}
    for n in names:
        if os.path.basename(n).lower() == "c1_4_leehong.sdl":
            t, ok = patch_leehong(read(n).decode("latin-1"))
            if ok: out[n] = t.encode("latin-1")
    return out
