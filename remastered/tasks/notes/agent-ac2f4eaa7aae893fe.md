# npc_collision: guard through a pole (2026-12-19)
Cause: not 47's position as such. In C1_4 the guard was held at a pole for 0.3 s, then the engine snapped him 146-166 cm
forward in ONE frame (anti-stuck / jump-down off a ledge) to the far side, landing INSIDE the pole. npc_collide.rs treated
any step over TeleportCm (150, including the y part) as a teleport: free = new spot, and a landing inside geometry = "left
alone" for good. Teleporting 47 only shifted the timing so the snap went over 150 (without it: 127 cm, handled as a move).
Fix: teleport test uses xz only; a jump of < 4 m that lands blocked within 2 s of the last hold-back is an engine snap and
is undone like a move (Npc.held). test_npc_collision.py --fixed --tele: before B/C centre inside pole (-25 cm), after
B 8..34 cm / C 26 cm outside. Test pick of Zun is timing-flaky with the plugin loaded (a few runs followed another guard).
