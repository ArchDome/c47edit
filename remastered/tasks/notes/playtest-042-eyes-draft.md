# Playtest 042 eyes-on list: DRAFT (account 3, J8, 2026-12-23)

Source: `git log --merges d21a6d7..main`. d21a6d7 = playtest 041's build (playtests/041 .../BUILD.txt "d21a6d7 built
2026-12-22 11:56"); main = 4fbcd268 (Merge focus). 38 merges. For the coordinator to copy into tasks/PLAYTEST NEXT.txt
(041's list ends at 197). One line per item: what to do, where, what should happen. If a merge after 4fbcd268 lands before the
build, add it. Lines marked (unsure) rest on a merge or queue note that I could not confirm in the code.

---

FOR PLAYTEST 042 (after 041)
FOCUS FIRST (the old slow-mo bar, owner 12-23):
198. The slow-mo bar is now called Focus: the HUD label says FOCUS, the Options row says Focus meter, the keys page says Focus (slow-mo).
199. Focus refills twice as fast from actions: a kill gives 30, a headshot 70, a takedown 60, an objective fills the whole bar. Does it feel too generous?
200. Focus also refills by itself, in game time and only while you are not using it: Easy empty to full in 45 s, Normal in 2.5 min, Professional not at all. Try one level on Easy and one on Professional.
201. Use Focus (bullet time): over 0.2 s the picture turns cool and drained (blue tint, less colour, darker edges, a light motion trail). The HUD stays sharp. Leaving bullet time fades back. Two more looks to try in c47gfx.ini [Post] FocusLook: 2 = Drained (closest to Absolution), 3 = Dream; 0 = off. Pictures of all three: tasks/notes/focus-look/.

LOOKING AND MOVING:
202. First person with a gun drawn: look down past about 30 deg, then turn left and right. The view stays put: no zoom, no stretching, no orbit round 47. (Known: turning on the spot while looking all the way down can push his shirt / tie into view.)
203. Detection arrows: turn the camera away from where 47 faces. Each arrow points at the watcher's place ON SCREEN. Once a watcher has fully spotted 47 his arrow goes away; a new watcher who hasn't spotted 47 yet gets one.
204. A watcher behind the camera gets an arrow pointing down, never up.
205. Turn 47 on the spot, then press Space (sneak) at once: he sneaks off normally. Before, he could jump half a metre and break the game.
206. Run while holding free-look, best with fps around 30 or lower: 47 runs straight, no zig-zag.
207. Crouch-walk (hold Ctrl) along and over kerb edges, also to the right: the feet stay planted, no toe sliding. Crouch-walking into a wall should look like the stock stand.
208. Strafe right (D) and the dual-pistol reloads still look like 041 (their clips now come from the mod's own level build, not the installer: nothing should change).

KEYS AND HUD:
209. Options > Mouse & Keyboard: the two presets are WASD (recommended) and IOI original. WASD (recommended) is your current 041 key set. Old stock rows are gone (binoculars on 5 must not appear).
210. A fresh install over an untouched stock Hitman.cfg starts on WASD (recommended). A key set you changed yourself is left alone.
211. An automatic gun shows its fire mode in its own name (for example UZI (auto)). There's no separate white label any more, and X still switches the mode.
212. Binoculars: no "m" after the distance any more (turned off by default, your call in 041).
213. F12 snapshots now include the mod's HUD (meter, arrows, SA circle). The CRT effect is still left out.

SOUND:
214. Get shot in any level: 47 grunts with pain every time (all 13 levels; volume left as is, your call).
215. C1_2 gang fight: no SWAT radio chatter (it came from the gang's own stock sound set).
216. C2_2 gates: walk up to each gate guard who tells 47 to leave. His line and its subtitle play every time.
217. Subtitles and hints: no line flashes up and disappears at once. Watch dialogue subtitles and the key hints / skip hint.
218. Load a save several times: the load-screen music fades out smoothly and is never cut off.
219. Music is not at 0 % the first time 042 starts.

LEVELS:
220. C2_2 (and the other harbour levels): drop or throw a gun into the water. It sinks; it must not float. A disarm won't fetch a gun from under the water.
221. C4_1 jungle: soldiers' meters fill only within about 20 m. Is 20 m right? A soldier who loses 47 within 4 m behind a big tree root comes closer instead of doing nothing.
222. Hi-res M60 (built from the shop's model): hold one and compare it with the shop picture. Also look at it on 47's back, on the ground and as a pick-up; those are not checked in the game yet.
223. Load screen: the turning Silverballer has no shimmer or flickering surfaces.

SAVES AND CRASHES:
224. C1_3: kill the Red Dragon member, F5 straight away, then F9. His objective stays done and the mission can be finished. Same idea in C1_4: complete an objective or kill, F5, F9, finish the level.
225. Use the quick keys and the item wheel a lot (pick, drop, switch), then play on and exit to the menu (C1_4) or finish a level (C2_2). No crash. The item bar's highlight sits on the right row.
226. C2_2: fight the dogs (get bitten, kill one), then finish or quit the level. No crash at the level end (crash 041 12:14). If the session log says "teardown: dropped a stale extension link of geom ...", that is the guard working: the log line names the culprit for us.
227. Start the game right after a crash or a quit: it starts the first time. It must not stop on the loading screen or vanish after the window shows.
228. In general, with no menu open: walking around C1_2 feels smooth. Before, a small hitch could come every 0.3 s.

---

Merges left out (nothing a player sees; tests, harness, tools or logging only): Q39 test order, Q40 ExitProcess in the
start-up record, Q41 / Q12 headless own_profile, Q13 keys_page test, Q21 / Q14 test fixes, Q22 wide-display SKIP,
Q6 stock switches (new ini switch EngineRespawnOff=1 = unchanged behaviour), q56 harness mute, a3-sigs, a3-wrap (tick
stamps, same as Q55's player effect, item 217), a3-nightly-lock, q27 cache follow-up (in item 226).
Not merged yet (so not in this list): Q26 / Q18 / Q20 / Q38 / Q46 saves, Q50 game over screen, Q51 / Q52 saves menu,
Q56 audio fairness, Q57 C5_1 SWAT, Q8 thumbnail.
