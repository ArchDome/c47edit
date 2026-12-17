# How Hitman 2 brings a WALKING character back after a load, and what C47's saves.rs should do (h2-ragdoll lane, 2026-12-04)

Program: unpacked `hitman2.exe` (ReVa `/J/GameDev/C47/other ioi games/_dumps/h2/hitman2.exe`, base 0x400000) and C47
`/HitmanDlc.dlc` (base 0x0fcc0000). In game: the copy at J:\GameDev\H2-test, hidden desktop `H2Tests`, no input sent
(`tools/re/h2_repl.py` + `h2lib.py`; the probe snippets are in `tools/re/h2_walk_probe.py`). Screenshots are in
`tasks/notes/re-h2-ragdoll-shots/walk/` (git-ignored).

## 0. Short answer
- **H2 restores the walk itself; the script is never re-run.** It saves:
  - each actor's computed **path** (the whole polyline: point count, total length, every point as arc length + x y z,
    and per-point flags; actor Save 0x462420);
  - each script instance's VM state: the code position as an **offset from the class code start** (not an absolute
    pointer), the typed value stacks, pending-event lists, the raw member block, and object references as
    **table indices**.
  After a load the actor goes on along the same path from the same spot. When the path ends, the engine sends the
  script the path-finished event it has been waiting for.
- **Checked in the game:** three guards in C1-1 were walking at the save. 0.6 s after the load they were back at
  their saved spots (62 cm ahead, which is about 0.5 s of walking) and kept walking the same routes for the next
  10+ s (1121 cm, 1230 cm and 482 cm). A guard who was standing at the save was still standing.
- **C47 has the same path object** (same layout, its own field offsets), the same path-result handler, and a path
  request vfunc. So a C47 walker whose script waits for OBS_PATHFINISHED can be unblocked without touching the VM:
  - save the end point of his path at F5;
  - after F9, request a path to that point again (vfunc 0x85c);
  - or, if he is already there, fire the result handler (vfunc 0x884 with result 0), which posts OBS_PATHFINISHED.
  See section 4.

## 1. H2: the script DLL's save / load
`g_pScriptDll` = 0x6a6c74 (an export of the exe; the script system is linked into hitman2.exe, there is no script DLL
file). SaveGame 0x41aad0 calls `vt+0xd0` = **0x5d44e0**; LoadGame2 0x41b1c0 calls `vt+0xcc` = **0x5d46d0**
(read at run time: object 0x569df10, vtable 0x65f1c0).

- 0x5d44e0 opens chunk 0x12, writes a name string and two ints (`*(this+0xc)+0x98/+0x9c`). Then it calls
  **0x5db560** (the script instance list, version float 0.99):
  - Pass 1: collect each instance's class name (`inst+0x84`) into a string table, then write the table and the
    instance count.
  - Pass 2, per instance: the class name index, the parent instance index (found by comparing `+0x16`), the parent's
    `+0x5a`, then **0x5e57e0**.
- **0x5e57e0 = one script instance** (version float 1.9):
  - 0x5e8290: 16 raw bytes `+0x14..+0x23`, plus ints `+4`, `+8`.
  - `+0x5a` (int).
  - Twice **0x5e5b20** = a code position: the function or label id (`obj->vt+0x24()`) and two shorts (`+4`, `+6`).
    Nothing absolute.
  - `+4` (short), `+6` (float).
  - **`+0xe` = a pointer saved RELATIVE**: 0x5e6280 walks the class chain (`+0x98` = parent class) to the class whose
    `[+0x50, +0x54)` range holds the pointer, and writes `pointer - +0x50 + +0x44`. This is the running code pointer
    (the IP).
  - `+0x1a` (int).
  - Three typed lists at **`+0x1e`, `+0x2a`, `+0x36`** (count at `+8` of each), written by 0x5e5710, each entry by
    **0x5e99e0**. An entry is a type byte plus a value:
    - 1 = int;
    - 2 = float;
    - 3 = code pointer, saved relative through 0x5e6280;
    - 4 = object, saved as an index through 0x5dd960.

    These are the VM's value / call stacks.
  - `+0x42[+0x4a]`: child objects, each saved through its own `vt+0xc`.
  - If `+0x16 == 0`: the member block `[+0x8c, +0x90)` as raw bytes (`vt+0x48`). Then **0x5e7820** writes again every
    object-typed member (offsets listed by the class at `+0x80` and `+0x7c`) as an index through 0x5dd960.
    **References are remapped by index**: 0x5dd8d0 / 0x5dd960 build and look up a table of the saved objects.
- Load (0x5d46d0) reads the same data back. It then walks the instances again and, for each one that has a geom
  (`GeomRefToPtr(inst+0x1a)`), re-links the instance into that geom (`geom+0x10 -> +0x1c -> +4 -> +4 = inst`).
- Answer to "IP relative or absolute": **relative** (class code base + offset). Stacks: saved, every entry typed.
  Pending events and timers are in the three typed lists and the ints around them; which of `+0x5a / +4 / +6 / +0x1a`
  is the wait mode and which the wake time was not pinned down (not needed for the C47 plan below). Refs: indices into
  the save's own object table.

## 2. H2: the actor's walk state
- **The path lives in the actor** (ZTRACKLNKHM2 / actor base). The actor Save is ZTRACKLNKHM2 `vt+0x14` =
  0x5084d0, which first calls the actor base save **0x462420**. That writes, among ~60 fields:
  - `+0x513` geom ref;
  - **`+0x5ad` = the current path object**, as a bool "has path", then:
    - `path+8` count (4 bytes);
    - `path+4` total length;
    - `count*16` bytes from `path+0xc`: points as **(arc length, x, y, z)**;
    - `count*4` bytes from `path+0x10`: per-point flags (doors etc.);
  - `+0x5b1` bool, `+0x5b2` / `+0x5be` vectors, `+0x5ca` / `+0x5ce` / `+0x5d2` / `+0x5d6` / `+0x5a4`, and more.
- Run-time check (C1-1, a guard walking): path 4 points, total length 2589, points
  `[0,(-1288,380,1189)] [1481,(166,421,1466)] [2172,(691,421,1016)] [2581,(684,421,607)]`. A guard standing still
  has no path (`+0x5ad = 0`).
- The waypoint-follow routine (ZGEOM_WaypointFollow, vtable 0x656010, ctor 0x50bc90) also has its own Save
  (0x50bf80) and Load (0x50c0c0):
  - two vec3s;
  - the waypoint REFTAB;
  - the current waypoint index (re-resolved to `+0x156` on load);
  - the state enum `+0x19a` (0/1/2), its ints and floats, four flags.

  The C1-1 patrol guards don't use it (no object with that vtable at run time). They are driven by AI task objects
  (vtables 0x65bd98 > 0x65bd18 > 0x65bc08 > 0x65b978, Saves 0x585980 / 0x562b30 / 0x58e0d0) that save only their
  geom refs (owner and target). So for them, the walk state that comes back is the actor's path above.
- The walk is never re-requested on load. The restored path is followed from where the actor stands, and the
  waiting script gets its path event when the path ends.

## 3. H2 in game (2026-12-04, C1-1, slot 78)
| step | result |
|---|---|
| 26 actors. In 4 s, `0x57d5d40` and `0x57d6560` moved 448 cm, two more moved 140 / 154 cm | walkers found |
| `SaveGame(78)` with the 4 at (1183,521,421) (3039,-5,-7686) (1827,499,-880) (7643,30,-297) | `w00_before_save.png` |
| they walk on for 8 s after the save (to (664,450,928), (2187,3,-7667), ...) | the route they are on |
| `LoadGame(78)`: all 26 actors are new objects 0.6 s later | |
| matched by position: 62, 63, 7, 62 cm from the saved spots | 62 cm is about 0.5 s of walking at the guards' speed: back at the save point |
| tracked 0..10 s (`w300/305/310_after_load_*.png`) | 1121 cm (toward (477,434,1217), the same direction as after the save), 1230 cm (x decreasing along z = -7660, as after the save), 482 cm, and the standing guard 6 cm. **The walkers continue** |
| first try (`w100..110`) | a matching loop that waited 60 s, so the guards had walked away. Not a failure |

The guards are far from 47, so the screenshots show the scene running rather than the walkers themselves. The
evidence is the tracked positions.

## 4. C47: the same pieces, and what saves.rs should do
### The C47 pieces (HitmanDlc, track-link object = TLO, vtable 0x0feca998)
| what | C47 | H2 |
|---|---|---|
| current path | **TLO `+0x8c5`** (path object: `+4` total length, `+8` count, `+0xc` points (arc length, x, y, z); ctor 0xfe88f40, 0x14 bytes) | actor `+0x5ad`, same layout |
| distance along the path | TLO `+0x8de` (set to 0 when a path is installed) | in the actor block |
| pending path request id | TLO `+0x8e2` (request 0xfdf8570 sets it; the response 0xfdf8950 installs the path only if the ids match) | |
| path result code | TLO `+0x7db`: 0 finished, 1 canceled, 2 locked door, 3 error | |
| observer (the script that waits) | TLO `+0xa43` | |
| request a path (from, to) | **vfunc 0x85c** = 0xfdf8570, `thiscall(tlo, float from[3], float to[3])` | |
| path response (async) | 0xfdf8950: if the path is empty, OBS_PATHERROR to `+0xa43`; else any old path is removed with RemovePath(1), then `+0x8c5 = path`, `+0x8de = 0` | |
| RemovePath(code) | **vfunc 0x880** = 0xfdf91b0: `+0x7db = code`; deletes `+0x8c5`; if code 0, OBS_PATHREQUEST; then calls vfunc 0x89c and, if `+0x941 == 0`, **vfunc 0x884** | |
| result handler | **vfunc 0x884** = 0xfdf9230: switch on `+0x7db`: 0 = (no path left) **OBS_PATHFINISHED**, 1 = OBS_PATHCANCELED, 2 = OBS_PATHCANCELED_LOCKED_DOOR (with the door at `+0x910`), 3 = OBS_PATHERROR, each sent to `+0xa43` | |

So the saves lane's `remove_path` (vfunc 0x880(1)) **sends OBS_PATHCANCELED** to the character's observer right
away (when `+0x941 == 0`). A state that was re-entered after it is fine. But a script that was already blocked on
OBS_PATHFINISHED, and that is not re-entered, keeps waiting. Neither the VM nor the TLO saves a path that would
ever end.

### What saves.rs should do for an actor blocked on a path event (not tested in C47 yet: the owner's hitman.exe was running)
1. **At F5**, for every living character whose TLO `+0x8c5` is non-zero, save:
   - the path's **last point** (`pts[count-1]`, x y z = floats at `+4..+0xc` of the last 16-byte record);
   - the total length and `+0x8de` (to see how far along he was);
   - one flag: `+0xa43 != 0`.

   That is 24 bytes a character. Like H2, the path's goal is the part that matters.
2. **At F9**, after the placement and the state restore (where exact_state runs today), give it a second or two. Then,
   for each character that had a path at F5:
   - if the VM is in **mode 1** (`+0xff == 1`, blocked on an event; vm_image_probe offsets), and TLO `+0x8c5 == 0`
     (no path now), and he is not at the saved end point (more than ~50 cm away):
     **call vfunc 0x85c(tlo, &current_pos, &saved_end)**. The engine computes a fresh path (async; the response
     installs it) and walks him there. On arrival the normal handler sends OBS_PATHFINISHED to the waiting script,
     as in H2.
   - if he is already within ~50 cm of the saved end (the DoWork / IdleWorking case: the placement put him at the
     spot he was walking to): write `+0x7db = 0` and **call vfunc 0x884**. That sends OBS_PATHFINISHED to `+0xa43`
     at once, and the script goes on to its next step (work animation, next walk).
   - if `+0xa43 == 0`, nobody is waiting: skip.
3. Watch for one thing: speed and gait. The script's walk native sets them before it requests the path. vfunc 0x85c
   uses whatever is current, so a re-requested walk may run instead of walk, or be slow. Read them at F5 next to the
   path (TLO `+0x914`, a float: 0xfdf8950 branches on it; not identified further) and compare after F9 before relying
   on it.
4. Do not write IP or stacks back. H2 needs that only because it never re-runs a state. C47's exact_state re-enters
   states, and the only thing a mode-1 script lacks is the event. Saving the path's goal and re-requesting it gives
   that event, through the engine's own path code.

### How the engine starts a walk, and a safe recipe (2026-12-04 evening; ReVa + headless proof)
The script natives (registered in 0xfdf3fe0, name -> function): **WalkToAbsolute 0xfdfebd0**, RunToAbsolute 0xfdfee20,
WalkToRefLocation 0xfdfeb40, WalkToAnimLocation 0xfdfec40. Each is `thiscall(tlo, args...)`, **ret 4** for the
absolute ones. The chain:
- `WalkToAbsolute(tlo, float pos[3])`:
  - **vfunc 0x894(gait)**, 0xfdf81a0: gait **1 = walk, 0xc = run** (anything else is logged and becomes 1). It stores
    the gait at `+0x8ee`, clears `+0x9ae..+0x9ca`, then calls vfunc 0x830.
  - then **vfunc 0x8a8(&pos_copy, 0)**, 0xfdfeaa0, ret 8:
    - vfunc 0x8a4(&from): the current position, ret 4;
    - vfunc 0x868(0), ret 4;
    - **vfunc 0x85c(&from, &to, 1)**, 0xfdf8570, **ret 0xc: three arguments.** A two-argument call leaves the stack
      4 bytes off, which is why the harness's direct call made the game exit at once.
- `WalkToRefLocation(tlo, ref)` resolves the ref (0xfdf3380), reads its position (`obj->vt[400]`), and then runs the
  same vfunc 0x894 (walk) and vfunc 0x8a8.
- Inside vfunc 0x85c:
  - a direct straight path (a path object of 2 points, ctor 0xfe88f40) when the ground test allows it;
  - otherwise a request to the pathfinder (a new request id in `+0x8e2`).
  - The async response 0xfdf8950 installs the path only if the response's id matches `+0x8e2`: `+0x8c5 = path`,
    `+0x8de = 0`.
  - If a path is already there, it is removed first with **RemovePath(1), and that sends OBS_PATHCANCELED to the
    observer `+0xa43`**.
  - Nothing here sets the observer. The waiting script that is already in `+0xa43` stays.
  - On arrival the path is freed, `+0x7db = 0`, and vfunc 0x884 sends **OBS_PATHFINISHED** to `+0xa43`.

**Recipe: restart this character's walk to point P, from plugin code**
1. Run it on the **game thread** (the plugin's WM_CK handler, as checkpoint.rs does). The pathfinder response and the
   path list are game-thread state.
2. Guards: the TLO vtable is VT_TLO; alive (`+0x76e == 0`); skeleton (`+0x1f6 != 0`); P finite and on the walk mesh.
   Use a point the character really walked: a saved path end or a saved position, not a made-up one.
3. If `+0x8c5 != 0` (he has a path) and a script waits on it, leave him alone. Replacing the path sends
   OBS_PATHCANCELED to that script. For the saves case (mode 1, no path) this does not come up.
4. Call the native itself: `let f: unsafe extern "thiscall" fn(usize, *const f32) = transmute(rl(nv, 0x0fdfebd0));
   f(tlo, p.as_ptr());` (RunToAbsolute 0x0fdfee20 for gait 0xc; save `+0x8ee` at F5 to choose). Do not call
   vfunc 0x85c directly: it needs `(&from, &to, 1)` and the gait setup from vfunc 0x894.
5. The path arrives asynchronously, a frame or so later. If none appears (`+0x8c5` still 0 after ~1 s) and no request
   is pending, the point was unreachable: OBS_PATHERROR has gone to the observer. Fall back to firing vfunc 0x884
   with `+0x7db = 0` only if he already stands within ~50 cm of P.

**Proof (headless, `tools/re/c47_walk_probe.py`, C1_4 real route, game thread through `g.game_thread_call`):**
AsianWaiter_Yellow was walking his own 32-point path. WalkToAbsolute to the spot he was at 12 s earlier
(12.3 m away):
- 0.5 s: a new 17-point path ending exactly at P (request id 0x20 -> 0xc3), gait 1.
- He walked: 1258, 1109, 929, 776, 622, 468, 289, 136 cm to go, then **15 cm at 12.5 s** (the end height is 15 cm
  lower: the spot is a step down).
- On arrival: path 0, `+0x7db` 0 (OBS_PATHFINISHED sent to his observer 0x13ebc9ec).
- The game stayed alive.
- Note `+0x7db = 1` while walking: replacing his old path sent OBS_PATHCANCELED first (step 3).

### Mapping to the 5 C1_4 walkers
- Two waiters (DoWork), the herbalist (IdleWorking): `WalkToRefLocation` + wait for OBS_PATHFINISHED. Step 2 applies:
  re-request to the saved end, or fire 0x884(0) if he already stands there.
- Two restaurant patrol guards (RestaurantGuard.Patrol): these stood still even with no placement, so this may be a
  patrol pause rather than a lost path. Check `+0x8c5` / `+0xff` at F5 first: if they had no path at the save, step 2
  skips them and nothing changes.

## 5. Address index
H2:
- g_pScriptDll 0x6a6c74, script Save 0x5d44e0 / Load 0x5d46d0, instance list 0x5db560, instance 0x5e57e0.
- code position 0x5e5b20, relative pointer 0x5e6280, typed list 0x5e5710 / entry 0x5e99e0, object refs 0x5e7820,
  ref -> index 0x5dd960.
- actor Save 0x462420 (path `+0x5ad`), ZTRACKLNKHM2 Save `vt+0x14` 0x5084d0.
- WaypointFollow vtable 0x656010, ctor 0x50bc90, Save 0x50bf80, Load 0x50c0c0.
- AI task vtables 0x65bd98 / 0x65bd18 / 0x65bc08 / 0x65b978.

C47 (HitmanDlc, TLO vtable 0x0feca998):
- path `+0x8c5`, distance `+0x8de`, request id `+0x8e2`, result `+0x7db`, observer `+0xa43`.
- vfunc 0x85c request 0xfdf8570, response 0xfdf8950, vfunc 0x880 RemovePath 0xfdf91b0, vfunc 0x884 result handler
  0xfdf9230, path ctor 0xfe88f40.

## 6. The idle C1_4 waiters: the placement cancels their walk, and re-walking the old path end revives the script (2026-12-04, late)
Answer to "what delivers the animation-done / NIF event": for these waiters it is the path follower, not an animation
queue. `C1_4_Waiter.DoWork` is `waitForNifEvent(OBS_PATHFINISHED, TrackLinkObj.WalkToRefLocation(ref))`. The event comes
from vfunc 0x884 when the path ends with result `+0x7db == 0`.

**What the placement breaks** (vfunc 0x5a0 = 0xfdf5df0, the call saves.rs makes):
- If the character is walking (`+0x941 != 0`) and vfunc 0x5ac (= the byte `+0xc1`) is 0, it calls **RemovePath(1)
  and then vfunc 0x884**. That sends **OBS_PATHCANCELED** to the script, whose `waitForNifEvent` only wants
  OBS_PATHFINISHED.
- Then it sets the position (vfunc 0x89c, vfunc 0x910; `+0xa3e` guard; `+0x946..` = the new spot).
- From then on nothing else ever sends PATHFINISHED, so the VM sits in run mode 4 for good. Re-entering a state while
  that wait is pending does not break it.

**Proof, fresh C1_4, no F5/F9** (`tools/re/c47_place_probe.py`, game thread through `g.game_thread_call`):
- `place`: AsianWaiter_Yellow mid-walk (32-point path, `941=1`), placed at his own spot exactly as saves.rs does it
  (vfunc 0x190 -> vfunc 0x5a0). Afterwards: path 0, `7db=1`, `941=0`. **He moved 0 cm in 40 s.** This reproduces the
  freeze without any load.
- `rewalk`: the same placement, then **WalkToAbsolute (0xfdfebd0) to the end of the path he had just before the
  placement**:
  - a 19-point path;
  - he arrives at 15.5 s (`7db=0`: OBS_PATHFINISHED delivered);
  - **3 s later his own script starts its next walk** (35 points, to (647,115,5543)), and he walks on 21 m;
  - the game stayed alive.

**Fix for saves.rs (the placement step):**
1. Just before vfunc 0x5a0 on a living character, read `+0x941`, `+0xc1` and the path end (`+0x8c5` -> last point).
   Use the CURRENT path, i.e. the fresh level's walk the re-entered script is waiting on, not the F5 one.
2. Place him as today.
3. If the walk was cancelled (`941` was 1, `+0xc1` 0, and now `+0x8c5 == 0` with `+0x7db == 1`), call the WalkToAbsolute
   native (thiscall(tlo, &end), ret 4) to that end on the game thread. The script's wait then ends the normal way.
   Use RunToAbsolute 0xfdfee20 if the gait `+0x8ee` was 0xc.
4. Characters who were not walking at the placement are unaffected (no cancel).

This also explains the bisect: the state re-entry alone freezes them too, because exact_state's RemovePath(1) is the
same cancel. Apply the same re-walk after that RemovePath, or skip the RemovePath for a character whose script is in a
path wait. Not tried yet with F9 and the state restore. The two restaurant guards may be a different case (see above).

**H2's actor Save and animation state:** the link-object Save 0x47a7b0 writes the anim id (`+0x58`) and a raw byte
(`+0x70`) per character, plus all bone records (re-h2-ragdoll.md section 2 step 6). ZActor 0x462420 writes the path
(section 2 here). H2 never needs this fix, because its load does not teleport characters: it patches them in place,
and the path and script wait stay paired.
