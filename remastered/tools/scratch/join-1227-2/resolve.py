"""Settles the conflicts of the merge second-wind-cut -> join-1227-2. One use. python resolve.py <worktree>"""
import os, re, sys
W = sys.argv[1]
H = re.compile(r"<<<<<<< HEAD\r?\n(.*?)=======\r?\n(.*?)>>>>>>> second-wind-cut\r?\n", re.S)

def rd(f): return open(os.path.join(W, f), encoding="utf-8", newline="").read()
def wr(f, s): open(os.path.join(W, f), "w", encoding="utf-8", newline="").write(s)
def settle(f, picks, subs=()):
    s = rd(f); n = len(H.findall(s))
    if n != len(picks): sys.exit("%s: %d hunks, %d picks" % (f, n, len(picks)))
    it = iter(picks)
    s = H.sub(lambda m: next(it)(m.group(1), m.group(2)), s)
    for a, b in subs:
        nl = "\r\n" if "\r\n" in s else "\n"
        a, b = a.replace("\n", nl), b.replace("\n", nl)
        if s.count(a) != 1: sys.exit("%s: %d x %r" % (f, s.count(a), a[:90]))
        s = s.replace(a, b)
    wr(f, s); print("ok", f)

ours = lambda a, b: a
theirs = lambda a, b: b
both = lambda a, b: a + b
def cut(text, first, last):
    """text without the lines from the one holding `first` to the one holding `last`."""
    L = text.splitlines(True); i = next(k for k, l in enumerate(L) if first in l); j = next(k for k in range(i, len(L)) if last in L[k])
    return "".join(L[:i] + L[j + 1:])
def one(t):
    def f(a, b): return t.replace("\n", "\r\n") if "\r\n" in a + b else t
    return f

settle("mod/features.ini", [lambda a, b: b + cut(a, "second wind's own music", "wind_music = no")])

settle("plugins/c47menu/src/lib.rs",
       [lambda a, b: a.replace("crate::wind_music::wm_tick(t()); ", "").replace("ds_tick(); ft_tick(t());", "ds_tick(); crate::sw_beat::swb_tick(t());")],
       [("mod wind_music;\n", ""), ("mod wind_pure;\n", "mod why_pure;                                      // why second wind did not save him (the line over the body)\n"),
        (" crate::wind_music::wm_init();", "")])

settle("plugins/c47menu/src/second_wind.rs", [
    one("""            SW_STATE.store(1, SeqCst); SW_HEADS.store(0, SeqCst); (*core::ptr::addr_of_mut!(SW_KILLS)).clear(); SW_CLOCK = crate::sw_pure::Clock::new(); SW_CUI.store(CUI_PTR.load(SeqCst), SeqCst);
            // on the beat (sw_beat.rs): the song decides; the wall clock only as a net, 1.5 s after the song's own end
            let beat = crate::sw_beat::swb_open();
            SW_WIN_MS = match beat { Some(ms) => ms, None => SW_SECS * 1000 };
            let net = if beat.is_some() { 1500 } else { 0 };
            SW_UNTIL.store((now_ms().wrapping_add(SW_WIN_MS + net) | 1) as usize, SeqCst);
"""),
    lambda a, b: a.splitlines(True)[0] + b,
    one("""            // where the song is NOW goes with the hit: the death comes later (in slow motion much later), the beat is judged by the shot
            if !dead && !is_hero(nv, this) { (*core::ptr::addr_of_mut!(SW_KILLS)).hit_at(this, z == ZONE_HEAD, (*core::ptr::addr_of!(SW_CLOCK)).now(), crate::sw_beat::swb_place()); }
"""),
    lambda a, b: b + a.replace("    if kills > 0 { SW_HEADS.fetch_add(kills, SeqCst); }", """    if kills > 0 {
        let n = SW_HEADS.fetch_add(kills, SeqCst);
        // the needed one is among them: where the song was when it was shot (sw_beat.rs)
        if n < SW_NEED as usize && n + kills >= SW_NEED as usize { crate::sw_beat::swb_head_at((*core::ptr::addr_of!(SW_KILLS)).place(SW_NEED as usize - n - 1)); }
    }"""),
    theirs_lost := (lambda a, b: b.replace("    if lost {                                                        // failure: the normal death",
                                          "    if lost {                                                        // failure: the normal death\n        SW_WHY = crate::why_pure::Why::RanOut;")),
    both],
    [("/// wind_music.rs: revives so far (a window that closed with one more was won).\npub(crate) fn sw_revives() -> usize { (SW_TOTAL.load(SeqCst) >> 8) & 0xff }\n", ""),
     ("let beat = crate::sw_beat::swb_verdict(heads, SW_NEED);", "let beat = crate::sw_beat::swb_verdict(heads, SW_NEED, |by| (*core::ptr::addr_of!(SW_KILLS)).waiting(by) as u32);"),
     ])
s = rd("plugins/c47menu/src/second_wind.rs").replace("wind_pure", "why_pure"); wr("plugins/c47menu/src/second_wind.rs", s)

settle("tools/build_mod.py", [
    theirs, theirs,
    lambda a, b: "".join([a.splitlines(True)[0], a.splitlines(True)[1],
                          *b.splitlines(True)[2:],
                          a.splitlines(True)[4]]),
    theirs, theirs])
settle("tools/installer/c47rr_labels.py", [lambda a, b: "".join(l for l in a.splitlines(True) if '"wind_music"' not in l and '"fight_music"' not in l)])
settle("tools/playtest_preset.py", [theirs])
settle("tools/tests/test_plugin_units.py", [
    lambda a, b: re.sub(r"  plugins/c47menu/src/wind_pure\.rs .*?(\r?\n)  plugins/c47menu/src/map_pure",
                        r"  plugins/c47menu/src/why_pure.rs    second_wind.rs: the line over the dead 47 that says why it did not save him\1  plugins/c47menu/src/map_pure", a, flags=re.S) + b,
    lambda a, b: a.replace("wind_pure.rs", "why_pure.rs") + b])
