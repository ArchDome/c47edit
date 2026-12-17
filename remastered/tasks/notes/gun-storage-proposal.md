# Gun storage spots: proposal (not applied)

Proposal for `rr_secure.STORAGE` (stage 4 of throwing: an idle guard who sees a loose gun carries it to a storage spot). **Nothing here is applied; no code changed.** Written 2026-12-07 from the clean GOG level zips (read-only) with `tools/c47pf.py` / `c47lvl.py`. Game data stays local: only coordinates and object names appear here.

## How the spots were chosen
- Coordinates are world cm `(x, y, z)`, y up, as `rr_secure.STORAGE` takes them. `y` = the floor (pathfinder leaf height minus 15; the leaves sit 15 cm above the floor in every level checked).
- **Walkable:** each spot is the centre of a pathfinder leaf (ZPathFinder2 data via `c47pf`), so guards can path to it.
- **Flat:** at least 3 leaves within 2 m on the same floor, all at the same height (spread <= 3 cm). This is the pathfinder's height, not collision geometry: it excludes the stairs and ramps the pathfinder knows about, but an in-game drop test (put a gun down, see if it stays) is still needed.
- **In-world:** anchored on named rooms (GuardRoom_*, GuardStorage01, Storage07, Kitchen, Lobby), the designers' safe / guard points (`PosSafe*`, `SafeGuardPoint*`, `DoorGuardPoint`) and furniture (`WeaponLocker_01`, `KeyRack`, `Lockers`). No level has an armoury object (`ZWeaponStorage` is only 47's own locker).
- Several spots per level where there is room, so the guard takes the one nearest the gun (`RRPickStorage`). Images: dots = pathfinder leaf centres coloured by height, red ring = proposed spot, x right, z up (multi-floor levels overlap).
- **Not covered:** C4_1 and C4_2 (jungle: terrain not flat, or the pathfinder data of the sub-packs is not read by c47pf), the C4_3 camp barracks, training. They keep the fallback (the guard's own post) until measured in the game. Candidates are listed under each level.

Total: 20 spots in 10 levels (none for C4_1 and C4_2).

## C1_1

![C1_1](img/gun-storage/C1_1.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | South gate house (park south entrance) | (-107, 18, 637) | Blue Lotus gate / park guards at the south gate | Paved gate approach inside the gate guards' own area; a gun picked up near the park goes to the nearest of the two gates. |
| 2 | North gate house (park north entrance) | (193, 18, 3449) | north-gate guards | Mirror of the south gate; keeps guards from crossing the park. |

## C1_2

![C1_2](img/gun-storage/C1_2.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | HQ front-door desk (lobby by the door guards' posts) | (-880, 100, 915) | HQ door guards (DoorGuardPoint#0/#1), car guards | Lobby floor beside DoorGuardPoint (-832/-677, 100, 847/854); a guard hands it in at the door. |
| 2 | Storage room (C1-2 Storage07) | (-185, 100, 2815) | inside guards, anyone in the lobby wing | Small store behind the lobby; a lock-up is the natural place. |

## C1_3

![C1_3](img/gun-storage/C1_3.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | Storage room (east side, by the back door) | (1578, 109, 290) | back-door guard (BackDoorGuardPos, Guard-P04) | Store beside the back door guard's post. |
| 2 | Restaurant kitchen | (838, 100, 280) | front-door / floor guards (Guard-P01..P03) | Kitchen is the staff area behind the bar; flat tiled floor. |

## C1_4

![C1_4](img/gun-storage/C1_4.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | Guard quarters storeroom (GuardStorage01, 'Safe_Guards' room) | (-5673, 700, 2215) | guards of the west guard wing / VIP wing | The designers' own guard-quarters safe point (PosSafeGuardQuarters -5712,700,2207) is in this room. |
| 2 | Pimp's storage hall (PosSafeStorage) | (4390, 0, 1988) | pimp's guards (PimpGuardPoint, SafeGuardPointStrg) and east-side guards | Designers' safe point of the storage area (4343,0,2001). |

## C2_1

![C2_1](img/gun-storage/C2_1.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | Strip-joint gang HQ room | (13544, 0, -8867) | strip-joint gang guards | The gang's base room. TIGHT: the leaf is 16 cm from the room box edge; check in game. |
| 2 | Warehouse 2 (west warehouse floor) | (-2291, 0, -7595) | warehouse guards (west harbour) | Concrete warehouse floor; the only flat leaf inside the room box. |

## C2_2

![C2_2](img/gun-storage/C2_2.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | Ship's bridge (wheelhouse) | (46, 1997, 1534) | crew guards on the upper decks | Officers' room on a flat deck; DeskBulkhead (555,1930,1341) is next to it. Cabins and lower decks had no flat spot in the pathfinder. |

## C3_1

![C3_1](img/gun-storage/C3_1.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | Guard room, ground floor (GuardRoom_100) | (1669, 50, 1308) | hotel security / terrorist guards of the lobby floors | A real guard room, by the reception wing. |
| 2 | Guard room, 2nd floor (GuardRoom_200) | (-2600, 550, 4052) | guards of the upper floors | Second guard room. TIGHT: 30 cm from the room box edge; check in game. |
| 3 | Reception clerks' room (key rack, lockers) | (1180, 0, 978) | lobby guards, receptionist's room | KeyRack (990,100,630) and Lockers (1122,0,705) are in the wing. |

## C4_1

![C4_1](img/gun-storage/C4_1.png)


**No verified spot.** Candidates to measure in game: Officer's post (OfficerGuardPoint 14285,64,2953; the pathfinder leaf there, 14260,-9,3013, is NOT flat) and the jungle outpost (GuardPoint_1..4 around 50744,0,22301; the pathfinder in C4_1.zip does not reach it, it is 36 km away).

## C4_2

![C4_2](img/gun-storage/C4_2.png)


**No verified spot.** Candidates to measure in game: Village square (SquareGuard2/3 around 47750,402,4700) and PatrolGuardMeetingPoint (46601,2,6064); the main-zip pathfinder only covers the river and temple parts, so nothing could be checked.

## C4_3

![C4_3](img/gun-storage/C4_3.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | Mansion guard room 201 | (49655, 400, -21569) | mansion officers / soldiers (Colombian) | The guard room where 47 starts the officer leg (re-objectives); flat floor. |
| 2 | Mansion guard room 204 | (48184, 400, -21729) | west-wing mansion guards | Second guard room of the same wing. |

**Not covered.** Candidates to measure in game: Camp barracks (CampBarackInside_01, centre 44425,~100,-19257); the pathfinder has no data there (the mansion spots below are fine).

## C5_1

![C5_1](img/gun-storage/C5_1.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | Lobby / reception area | (0, -10, -402) | asylum lobby guards, personnel | Open hall floor near the lobby posts. |
| 2 | Office 100 (ground-floor office) | (507, 0, -1230) | personnel / guards of the ground floor | Staff office, flat; Desk01#0 (514,3,-1374) is in it. |

## C5_2

![C5_2](img/gun-storage/C5_2.png)

| # | place | (x, y, z) cm | guards | why |
|---|---|---|---|---|
| 1 | Guard quarters, weapon locker | (422, -500, 4000) | personnel guards (Sanatarium_Personnel_02 style) | WeaponLocker_01 at (478,-500,4045) and OfficeDesk_01: the in-world armoury. |
| 2 | Storage 101 (lab storage) | (-573, -498, 2465) | lab guards | Lab store room; flat pathfinder floor. |

## Ready-to-paste `STORAGE` (not applied)

```python
STORAGE = {
    "C1_1": [
        (-107, 18, 637),   # South gate house (park south entrance)
        (193, 18, 3449),   # North gate house (park north entrance)
    ],
    "C1_2": [
        (-880, 100, 915),   # HQ front-door desk (lobby by the door guards' posts)
        (-185, 100, 2815),   # Storage room (C1-2 Storage07)
    ],
    "C1_3": [
        (1578, 109, 290),   # Storage room (east side, by the back door)
        (838, 100, 280),   # Restaurant kitchen
    ],
    "C1_4": [
        (-5673, 700, 2215),   # Guard quarters storeroom (GuardStorage01, 'Safe_Guards' room)
        (4390, 0, 1988),   # Pimp's storage hall (PosSafeStorage)
    ],
    "C2_1": [
        (13544, 0, -8867),   # Strip-joint gang HQ room
        (-2291, 0, -7595),   # Warehouse 2 (west warehouse floor)
    ],
    "C2_2": [
        (46, 1997, 1534),   # Ship's bridge (wheelhouse)
    ],
    "C3_1": [
        (1669, 50, 1308),   # Guard room, ground floor (GuardRoom_100)
        (-2600, 550, 4052),   # Guard room, 2nd floor (GuardRoom_200)
        (1180, 0, 978),   # Reception clerks' room (key rack, lockers)
    ],
    "C4_3": [
        (49655, 400, -21569),   # Mansion guard room 201
        (48184, 400, -21729),   # Mansion guard room 204
    ],
    "C5_1": [
        (0, -10, -402),   # Lobby / reception area
        (507, 0, -1230),   # Office 100 (ground-floor office)
    ],
    "C5_2": [
        (422, -500, 4000),   # Guard quarters, weapon locker
        (-573, -498, 2465),   # Storage 101 (lab storage)
    ],
}
```

## Before applying
- Two spots are tight (C2_1 gang HQ, C3_1 guard room 2F): leaf centres next to a wall; drop them if the drop test shows the gun clipping.
- Test per level in the game (headless, like `test_throw_secure`): throw a gun in an idle guard's view; check that he reaches the spot and the gun stays within about 0.5 m.
- Run `python -m py_compile tools/rr_secure.py` after pasting.
