"""Writes tools/test-results/showcase_039/index.html from the files tools/showcase_039.py made (git-ignored game imagery).
A section whose images are missing says so instead of showing nothing. Usage: python tools/showcase_039_index.py (no arguments)."""
import html, os
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "test-results", "showcase_039")

SECTIONS = [
    ("1. Guard collision (feature npc_collision, [Npc] Collide)", [],
     "NOT SHOWN as a before/after GIF. The headless guard-through-a-pole test passes (guard centre stays 9 cm or more off the pole "
     "surface with Collide=1; with it off the guard walks through, centre inside the pole). But putting 47 into the restaurant "
     "to film it made the guard walk THROUGH the pole even with Collide=1 (centre inside by 25 cm, three runs), while with 47 "
     "left at his start the guard was kept out. Possible bug: the collision seems to depend on where 47 is. "
     "A jungle-tree-trunk GIF in C4_1 was not attempted."),
    ("2. Detection arrows ([Menu] DetectionArrows)", [
        ("arrows_on.gif", "ON: 47 turns 0, 90, 180, 270 degrees at a spot two guards watch. Look for the small arrow(s) round the screen centre pointing to the watching guard, white at low fill, turning red as the meter fills."),
        ("arrows_off.gif", "OFF: the same sequence without arrows (only the bar at the left edge).")], ""),
    ("3. Crouch toggle ([Menu] CrouchToggle)", [
        ("crouch_toggle.gif", "Crouch key = Toggle: tap Ctrl (47 crouches and stays crouched after release), walk W while crouched, tap Ctrl again (stands). The caption shows the plugin's crouch state."),
        ], "The Options row \"Crouch key\" (Hold / Toggle) on the Mouse & Keyboard > More settings page was NOT captured: the page opened (plugin says so) but the screenshot shows an empty Options screen, and my click did not change the ini."),
    ("4. Debug overlay now on Ctrl+Shift+F12", [
        ("overlay_0_normal.png", "Normal view."),
        ("overlay_1_ctrl_f12_only.png", "After Ctrl+F12 alone: nothing changes."),
        ("overlay_2_ctrl_shift_f12.png", "After Ctrl+Shift+F12: the overlay (position, level, health, labels on characters).")], ""),
    ("5. Dual pistols: one reload refills both guns", [
        ("dual_reload/reload_dual.gif", "Dual reload, camera in front. Look at both arms. The right clip refills at the end of the first reload, the left clip at the end of the second."),
        ("dual_reload/reload_single.gif", "Single gun reload for comparison.")],
     "FINDING: the two reloads look identical on screen (same arm and clip replayed), with a short drop to the hanging pose between them. "
     "The visible second reload (the left gun's own motion) is still being built. Frame sequences with the HUD clip numbers are in the dual_reload folder."),
    ("6. Binoculars distance readout ([Menu] BinoDistance)", [
        ("bino_distance.gif", "Binoculars up, standing then walking at a wall: the number in the middle of the view drops (13 m to 8 m); the caption is the plugin's own value.")], ""),
    ("7. Cheat \"need a medic\"", [
        ("cheat_needamedic.gif", "Health 40 / armour 10 (written for the test), pause menu, the phrase typed, the toast \"Health and armour restored\", then 150 / 100.")], ""),
    ("8. C4_1 console spam fix", [], "Not measured (no cheap before/after count), see the report."),
    ("9. C5_1 in his own suit near guards", [
        ("suit_c5_1.gif", "47 in his own suit 1.5 m from a guard, standing then running back and forth across his view: the suspicion fill stays at 0.0% (caption). The guard is only partly visible behind a grille in this spot.")], ""),
]

def media(f, cap):
    p = os.path.join(OUT, f)
    if not os.path.exists(p): return "<p><i>missing: %s</i></p>" % html.escape(f)
    return '<figure><img src="%s" style="max-width:640px"><figcaption>%s</figcaption></figure>' % (html.escape(f), html.escape(cap))

def main():
    parts = ["<!doctype html><html><head><meta charset='utf-8'><title>Playtest 039 showcase</title>"
             "<style>body{font-family:sans-serif;max-width:700px;margin:2em auto;background:#222;color:#ddd}"
             "figure{margin:1em 0}figcaption{font-size:.9em;color:#bbb}h2{border-top:1px solid #555;padding-top:.5em}</style></head><body>"
             "<h1>Playtest 039 features: simulated playtest</h1><p>Real game, headless, muted, FieldOfView 125. Local only, game imagery.</p>"]
    for title, items, note in SECTIONS:
        parts.append("<h2>%s</h2>" % html.escape(title))
        parts += [media(f, c) for f, c in items]
        if note: parts.append("<p>%s</p>" % html.escape(note))
    parts.append("</body></html>")
    open(os.path.join(OUT, "index.html"), "w", encoding="utf-8").write("\n".join(parts)); print("wrote index.html")

if __name__ == "__main__":
    main()
