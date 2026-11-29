"""Scratch: add the first-person mode task to tasks/FIXES.md (Future goals)."""
import os
p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tasks", "FIXES.md")
s = open(p, encoding="utf-8").read()
anchor = "## Future goals (big, later)\n"
add = ("- [ ] **First-person mode (asked 2026-11-29)**: walk around and shoot in first person, with 47's gun visible in\n"
       "      his hand. Pieces: (1) camera - the follow camera's offset/target (the engine already has a scope camera,\n"
       "      ZDEF `ScopeCamera`, and debug cameras) moved to 47's head bone, yaw/pitch from the mouse; (2) hide 47's own\n"
       "      head/body meshes (or near-clip them) so they don't fill the view; (3) the gun: keep the third-person\n"
       "      weapon model in the hand bone and let the camera see it, or a separate view-model attached to the camera;\n"
       "      (4) aiming: crosshair at screen centre and shots along the camera ray (the scope camera path may already\n"
       "      do this); (5) toggle key (plugin window hook) and a features.ini switch. Tier: plugin (big). Start by\n"
       "      finding the camera update and the scope camera code with headless + re/watch.py.\n")
assert anchor in s
open(p, "w", encoding="utf-8").write(s.replace(anchor, anchor + add, 1))
print("added")
