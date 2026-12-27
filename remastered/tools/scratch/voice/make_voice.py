"""Speak our own lines with ElevenLabs. The key is never in a file or a chat: it is read from the Windows user variable C47_VOICE_KEY
(NOT named ELEVENLABS_API_KEY: the Premiere tool would start uploading when it sees that name).
  python make_voice.py lines.txt                      only counts letters, sends nothing
  python make_voice.py lines.txt --go VOICE_ID        makes out/<name>.mp3 for every [name] block that is not there yet"""
import json, os, re, sys, urllib.request
def key():
    if os.environ.get("C47_VOICE_KEY"): return os.environ["C47_VOICE_KEY"]
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k: return winreg.QueryValueEx(k, "C47_VOICE_KEY")[0]
    except OSError: sys.exit("C47_VOICE_KEY is not set")
here = os.path.dirname(os.path.abspath(__file__)); src = sys.argv[1]
blocks = [(n, " ".join(t.split())) for n, t in re.findall(r"^\[([\w-]+)\]\n(.*?)(?=^\[|\Z)", open(src, encoding="utf-8").read(), re.S | re.M)]
print(len(blocks), "lines,", sum(len(t) for _, t in blocks), "letters")
if "--go" in sys.argv:
    voice = sys.argv[sys.argv.index("--go") + 1]; k = key(); os.makedirs(os.path.join(here, "out"), exist_ok=True)
    if not re.fullmatch(r"\w{10,40}", voice): sys.exit("that is not a voice id")
    for n, t in blocks:
        p = os.path.join(here, "out", n + ".mp3")
        if os.path.exists(p): continue
        body = json.dumps({"text": t, "model_id": "eleven_multilingual_v2", "voice_settings": {"stability": 0.6, "similarity_boost": 0.75, "style": 0.1}})
        r = urllib.request.Request("https://api.elevenlabs.io/v1/text-to-speech/%s?output_format=mp3_44100_128" % voice, body.encode(),
                                   {"xi-api-key": k, "Content-Type": "application/json"})
        try: d = urllib.request.urlopen(r, timeout=60).read()
        except urllib.error.HTTPError as e: sys.exit("%s: refused, code %d" % (n, e.code))
        open(p, "wb").write(d); print(n, len(d), "bytes")
