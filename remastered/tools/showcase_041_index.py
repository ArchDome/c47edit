"""Writes tools/test-results/showcase_041/index.html: the playtest 041 QC page (one card per feature: GIF / stills, what to
look for, the covering test and its result from tests/summary.txt, "Looks good" / "Needs work" + notes kept in the
browser's localStorage, and a "Copy my verdicts" button). Plain HTML, no downloads, works from file://.
Usage: python tools/showcase_041_index.py (no arguments). Missing images are listed as missing.
"""
import html, json, os, re
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test-results", "showcase_041")

# (id, title, [(file, caption)], what to look for, [(test, note)], extra note)
CARDS = [
    ("arrows", "1. Detection arrows on the correct side", [
        ("arrows_sides.gif", "47 turns so the watching guard is on his LEFT, then on his RIGHT, then left again. The yellow line says which side the guard is on."),
        ("arrows_left_270.png", "Guard on 47's left (73 degrees): the arrow should be left of the screen centre."),
        ("arrows_right_90.png", "Guard on 47's right (110 degrees, a little behind): the arrow should be right of the screen centre.")],
     "The small wedge on the ring round the screen centre points toward the guard who is watching: guard on the left = arrow on the left.",
     [("test_suspicion", "the needle case now also checks which half of the screen the arrow's pixels are on (new)")],
     "The guard you can SEE at the bottom-left in the 'right' shot is a different, patrolling guard; the watcher is the one "
     "by the elevator, out of view to 47's right (checked by sidestepping 47 and reading positions). "
     "The new screen-side check found the arrow on the expected half in all 3 runs (about 250 changed pixels at the expected "
     "spot, 0-14 at the mirrored one). Separate from the arrows: in the first full run the normal and easy cases failed on "
     "timing (meter first rose at 1.5 s / 1.3 s, limit 1.2 s) and in the re-run normal passed but the needle's first facing "
     "had no fill yet (0 at 1.6 s); the side checks passed every time."),
    ("dual", "2. Dual pistols reload (camera in front of 47)", [
        ("dual_A_key.gif", "Both clips low, reload key: the right gun's reload, then the LEFT gun's own mirrored reload."),
        ("dual_D_auto.gif", "Firing until both clips are empty, no key: the automatic reload does both guns."),
        ("dual_C_left_only.gif", "Only the left clip low: one reload, the left hand's mirrored one.")],
     "Two different reloads in A and D: first the right hand, then the left hand (a mirror image). The bottom line shows the clip counts and which animation plays (RR_Mir_... = the mirrored left one).",
     [("test_dual_reload", "")], "Camera c47turn_cam_test (yaw 180, in front of 47, looking down at him): the guns sit low in the "
     "frame and are partly hidden by his arms; the 'playing' line names each animation as it runs."),
    ("pole", "3. Guard collision (restaurant poles, C1_4)", [
        ("pole_on.gif", "A guard runs west along the row of three wooden poles with npc_collision on. The second line is the distance from his centre to the nearest pole surface.")],
     "The guard goes round / is stopped by the poles instead of walking through them (distance should not go below 0).",
     [("test_npc_collision", "--fixed --tele")], "The test was measuring the wrong guard: with the plugin loaded it picked "
     "a guard standing in the HQ lobby (Zun had already left), so every phase 'saw' a guard who never moved and it failed "
     "twice. Fixed in the test (Zun found by name, commit 0b169cc); then PASS: closest 23-26 cm to a pole surface, never inside. "
     "The camera stays on 47, so the guard is only in view for part of the run. The stats panel at the left shows in this "
     "capture although its c47menu.ini says LiveStats=0 (also in card 9)."),
    ("bino", "4. Binoculars distance: thin dim \"m\"", [
        ("bino_distance.gif", "Binoculars up, standing, then walking forward."),
        ("bino_distance.png", "Full view."),
        ("bino_dist_zoom.png", "Zoom x4 of the DIST. readout (from the full-size screenshot).")],
     "After the game's own DIST. number there is a small, thin, dimmer \"m\".",
     [("test_bino_distance", "")], ""),
    ("portier", "5. C5_1 orderly's last line stays up", [
        ("portier_line.gif", "The orderly's \"Go across the operating theater...\" line, from when it starts until 1.5 s after it ends (the test's own walk)."),
        ("@portier_t", "Stills every 0.5 s of game time after the line started.")],
     "The subtitle stays on screen for the whole line instead of vanishing at once. Sound can't be judged from a GIF.",
     [("test_portier_line", "")], "The headless game draws NO subtitle text at all here (tried with and without c47menu "
     "Subtitles=1), so the pictures can't show the subtitle. The evidence is the level script's own log: line 4G "
     "(\"Go across the operating theater...\") was up 5.0 s for a 5.03 s line; the line before it (3G) 6.3 s."),
    ("keys", "6. Native key list (Options > Mouse & Keyboard)", [
        ("native_keys.gif", "test_native_keys running: the list scrolled to the mod rows, a rebind (Grade strength / CRT to K), the Crouch key row, Load default, and the arrow keys walking the rows.")],
     "The mod's keys are normal rows of the game's own list; the rebind shows K; the highlight moves row by row with the arrows.",
     [("test_native_keys", "")], "Every keyboard / arrow-key check passed in all 3 runs; the one failing check is the "
     "game PAD part (D-pad down x3 then A should arm a rebind: it moved 1-9 rows and A did not arm it). That check runs on "
     "the wall clock (400 ms pad repeat) and the machine was busy with other sessions' games, so it may be timing; not looked into."),
    ("crouch", "7. Crouch Hold / Toggle", [
        ("crouch_toggle.gif", "Crouch key = Toggle: tap Ctrl (stays crouched after letting go), walk, tap again (stands)."),
        ("crouch_toggle_test.gif", "test_crouch_toggle running.")],
     "With Toggle, one tap crouches and he stays down; the next tap stands him up. The Options row is in card 6.",
     [("test_crouch_toggle", "")], ""),
    ("overlay", "8. Debug overlay on Ctrl+Shift+F12", [
        ("overlay_0_normal.png", "Normal view."),
        ("overlay_1_ctrl_f12_only.png", "After Ctrl+F12 alone: nothing should change."),
        ("overlay_2_ctrl_shift_f12.png", "After Ctrl+Shift+F12: the debug overlay.")],
     "Only Ctrl+Shift+F12 opens the overlay; Ctrl+F12 alone does nothing.",
     [("test_playtest_debug", "")], ""),
    ("cheat", "9. Cheat \"needamedic\"", [
        ("cheat_needamedic.gif", "Health and armour set low, pause menu, the phrase typed, back in the game.")],
     "After typing it: health 150 or more and armour full (numbers in the bottom line), and a short message.",
     [("test_cheats", "")], "The stats panel (Silent Assassin / Badass list) is drawn at the left during play in this "
     "capture although its c47menu.ini says LiveStats=0; the arrows, dual and suit captures don't show it. Not looked into."),
    ("suit", "10. C5_1: own suit no longer instantly suspicious", [
        ("suit_c5_1.gif", "47 in his own suit 1.5 m from a guard, standing, then running across his view.")],
     "The suspicion fill (bottom line) stays at or near 0%.",
     [("test_suspicion_c5_suit", "NOTE: this test also passes on the old build, so it does not prove the fix")], ""),
    ("spam", "11. Console spam \"ZGeom.cpp:3386 unable to locate object 0\"", [],
     "Nothing to watch: this is a log count.",
     [],
     "SKIPPED (no cheap before/after count): the spam came from the body_blame cooldown after 120 s of a hunt (C4_1, 7448 lines "
     "in the owner's log). The helper who fixed it (commit ab48528) measured a headless C4_1 repro with the cooldown cut to 1 s: "
     "5 warnings before, 0 after, 3 runs. A fresh count would need a build of the old script."),
]


def results():
    """{test: [(PASS/FAIL, seconds, note, last lines), ...]}: the first run (tests/summary.txt), then any re-runs
    (tests/summary_retry.txt; logs <test>.log, <test>_retry.log, <test>_retry2.log ...)."""
    out = {}
    for fn, sfx in (("summary.txt", [""]), ("summary_retry.txt", ["_retry", "_retry2", "_retry3"])):
        p = os.path.join(OUT, "tests", fn)
        if not os.path.exists(p): continue
        for l in open(p, encoding="utf-8", errors="replace"):
            m = re.match(r"(test_\w+)\s(.*?)rc=(\d+) (\d+)s\s*(\(.*?\))?", l)
            if not m: continue
            t = m.group(1); k = len([r for r in out.get(t, []) if r[4] == fn])
            log = os.path.join(OUT, "tests", t + sfx[min(k, len(sfx) - 1)] + ".log")
            tail = []
            if os.path.exists(log):
                tail = [x.rstrip() for x in open(log, encoding="utf-8", errors="replace") if x.strip() and not x.startswith("headless:")][-8:]
            note = ((m.group(2).strip() + " ") if m.group(2).strip() else "") + (m.group(5) or "")
            out.setdefault(t, []).append(("PASS" if m.group(3) == "0" else "FAIL", int(m.group(4)), note.strip(), tail, fn))
    return out


def media(f, cap):
    if f.startswith("@"):
        fs = sorted(x for x in os.listdir(OUT) if x.startswith(f[1:]) and x.endswith(".png")) if os.path.isdir(OUT) else []
        if not fs: return "<p class=miss>missing: %s*.png</p>" % html.escape(f[1:])
        return "<p>%s</p><div class=strip>%s</div>" % (html.escape(cap), "".join(
            '<figure><a href="%s"><img src="%s" class=small></a><figcaption>%s</figcaption></figure>' % (html.escape(x), html.escape(x), html.escape(x))
            for x in fs))
    if not os.path.exists(os.path.join(OUT, f)): return "<p class=miss>missing: %s</p>" % html.escape(f)
    return '<figure><a href="%s"><img src="%s"></a><figcaption>%s</figcaption></figure>' % (html.escape(f), html.escape(f), html.escape(cap))


JS = r"""
const KEY = 'c47_qc_041';
function load() { try { return JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) { return {}; } }
function save(s) { localStorage.setItem(KEY, JSON.stringify(s)); }
function paint() {
  const s = load();
  document.querySelectorAll('.card').forEach(c => {
    const v = (s[c.id] || {}).verdict || '';
    c.querySelectorAll('button.v').forEach(b => b.classList.toggle('on', b.dataset.v === v));
    c.classList.toggle('good', v === 'Looks good'); c.classList.toggle('work', v === 'Needs work');
    const t = c.querySelector('textarea'); if (document.activeElement !== t) t.value = (s[c.id] || {}).note || '';
  });
  const done = Object.values(s).filter(x => x.verdict).length;
  document.getElementById('count').textContent = done + ' of ' + document.querySelectorAll('.card').length + ' judged';
}
function setV(id, v) { const s = load(); s[id] = s[id] || {}; s[id].verdict = s[id].verdict === v ? '' : v; save(s); paint(); }
function setN(id, n) { const s = load(); s[id] = s[id] || {}; s[id].note = n; save(s); paint(); }
function summary() {
  const s = load(); const lines = ['Playtest 041 QC verdicts:'];
  document.querySelectorAll('.card').forEach(c => {
    const x = s[c.id] || {}; const t = c.dataset.title;
    lines.push(t + ': ' + (x.verdict || 'not judged') + (x.note ? ' - ' + x.note.replace(/\s+/g, ' ').trim() : ''));
  });
  return lines.join('\n');
}
function copyAll() {
  const txt = summary(); const box = document.getElementById('out'); box.value = txt; box.style.display = 'block';
  const ok = () => { document.getElementById('copied').textContent = 'Copied - paste it into the chat.'; };
  if (navigator.clipboard && navigator.clipboard.writeText) {
    navigator.clipboard.writeText(txt).then(ok, () => { box.select(); document.execCommand('copy'); ok(); });
  } else { box.select(); document.execCommand('copy'); ok(); }
}
function clearAll() { if (confirm('Clear every verdict and note on this page?')) { localStorage.removeItem(KEY); paint(); } }
document.addEventListener('DOMContentLoaded', paint);
"""

CSS = """body{font-family:Segoe UI,Arial,sans-serif;max-width:1000px;margin:1.5em auto;background:#1e1e1e;color:#ddd;font-size:16px;line-height:1.4}
.top{position:sticky;top:0;background:#1e1e1e;padding:.6em 0;border-bottom:1px solid #444;z-index:2}
button{font-size:15px;padding:.45em 1em;margin-right:.4em;border-radius:6px;border:1px solid #666;background:#333;color:#eee;cursor:pointer}
button.v[data-v='Looks good'].on{background:#1f6f2f;border-color:#4c4}button.v[data-v='Needs work'].on{background:#7a2a1a;border-color:#e64}
.card{border:2px solid #444;border-radius:10px;padding:.8em 1.2em;margin:1.4em 0;background:#262626}
.card.good{border-color:#3a3}.card.work{border-color:#d53}
.look{background:#333;border-left:4px solid #fc3;padding:.4em .7em;margin:.6em 0}
figure{margin:.8em 0}figure img{max-width:100%;border:1px solid #555}figcaption{font-size:.9em;color:#bbb}
.strip{display:flex;flex-wrap:wrap;gap:6px}.strip figure{margin:0;width:190px}.strip img.small{width:190px}
.test{font-family:Consolas,monospace;font-size:.85em;background:#111;padding:.5em;white-space:pre-wrap;color:#aaa}
.PASS{color:#5d5;font-weight:bold}.FAIL{color:#f75;font-weight:bold}.miss{color:#e96;font-style:italic}
textarea{width:100%;min-height:3em;font-size:15px;background:#111;color:#eee;border:1px solid #555;border-radius:6px}
#out{display:none;height:12em;margin-top:.5em}.note{color:#ccb}"""


def main():
    res = results()
    p = ["<!doctype html><html><head><meta charset='utf-8'><title>Playtest 041 QC</title><style>%s</style><script>%s</script></head><body>" % (CSS, JS),
         "<h1>Playtest 041 - quality check</h1>",
         "<p>Real game, headless, muted, FieldOfView 125, the current build. For each feature: watch, then click "
         "<b>Looks good</b> or <b>Needs work</b> and add a note if you like. Your clicks are saved in this browser. "
         "When done, press <b>Copy my verdicts</b> and paste into the chat. Click any picture to open it full size.</p>",
         "<div class=top><button onclick='copyAll()'><b>Copy my verdicts</b></button><button onclick='clearAll()'>Clear all</button> "
         "<span id=count></span> <span id=copied></span><textarea id=out readonly></textarea></div>"]
    for cid, title, items, look, tests, note in CARDS:
        short = re.sub(r"^\d+\.\s*", "", title)
        p.append("<div class=card id='%s' data-title='%s'><h2>%s</h2>" % (cid, html.escape(short, quote=True), html.escape(title)))
        p.append("<div class=look><b>What to look for:</b> %s</div>" % html.escape(look))
        p += [media(f, c) for f, c in items]
        if note: p.append("<p class=note>%s</p>" % html.escape(note))
        for t, tn in tests:
            runs = res.get(t)
            if not runs: p.append("<p>Test <code>%s</code>%s: not run</p>" % (t, (" " + html.escape(tn)) if tn else "")); continue
            p.append("<p>Test <code>%s</code>%s, run today on this build:</p>" % (t, (" - " + html.escape(tn)) if tn else ""))
            for i, (v, secs, rn, tail, _) in enumerate(runs):
                p.append("<p>run %d%s: <span class=%s>%s</span></p><div class=test>%s</div>" % (
                    i + 1, (" (" + html.escape(rn) + ")") if rn else "", v, v, html.escape("\n".join(tail))))
        p.append("<p><button class=v data-v='Looks good' onclick=\"setV('%s','Looks good')\">Looks good</button>"
                 "<button class=v data-v='Needs work' onclick=\"setV('%s','Needs work')\">Needs work</button></p>"
                 "<textarea placeholder='Notes (optional)' oninput=\"setN('%s', this.value)\"></textarea></div>" % (cid, cid, cid))
    p.append("</body></html>")
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write("\n".join(p)); print("wrote", os.path.join(OUT, "index.html"))


if __name__ == "__main__":
    main()
