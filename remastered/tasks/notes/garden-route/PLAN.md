# C1_4: jump route from the garden drain to Lee Hong's dock (owner idea, 2026-12-25)

## Owner's decisions, 2026-12-25 afternoon (these win over anything below)
- The left cliff stays open. No thin posts, no shoulder rule: only the mansion's own thick legs.
- Rocks all over under the mansion, with a second way in from the right side of the front door.
- The dock guard walks back and forth and stops in the centre to look toward the mansion.
Plan: 5-rocks-all-over.png (rocks_all_over.py has the numbers; not tried in game).


STATUS: write-up only, waiting for the owner's OK. Nothing built, nothing run in game. Not for 043.
Source: playtest 042 snapshots 006-014. Pictures 1-4 in this folder (mock-up on the stock level's geometry).

## Owner's idea
Jump off the drain sill -> thin new beach along the wall and cliff -> hop over small rocks under the mansion ->
jump onto the boat dock -> sneak in. Plus: stop the world vanishing halfway down the right cliff, and put back the
invisible wall on the far right of the entrance (right = +x, facing the front door, +z).

## Measured from the level (cm; x, z on the map, y height)
- Sea sheet OceanWater y -687. Drain sill (Box144) top y -650, x -3700..-3300, sea edge z 9175; gate towers reach z 9350.
- Wall z 9200 to x -2300, then Cliff_02 to about (-734, 10358). Beach length about 30 m.
- Dock Pier_01: deck y -580, near edge z 10900, x -1200..-1000. Cliff to dock: 6-7 m of open water.
- Jump (jump-key.md): 2.3 m up, 1.1-2 m forward when running. So every gap should be 1.5 m or less: about 3 rocks.
  The sill to the outer wall line is 1.75 m: let the beach start a little inside the gateway.
- On the dock: guard RedDragonMemberTriadHQbridge at (-1206, 11603); the outside lift LiftA01 at (-1100, 12200).

## Rocks behind thin pillars (owner idea, 2026-12-25)
Some of the rocks under the mansion sit behind its pillars. The pillars are thin, so 47 has to stand side-on ("at a knife's
edge") to stay hidden while a guard looks his way; facing or walking square to the guard, his shoulders show.
- Rocks: one jump apart (1.5 m or less), at least two behind a pillar with a guard whose patrol looks out over the water.
- Checked in the game's code (HitmanDlc 0xfe0e5c0, the one sight ray at 0xfe0ee1b): a guard casts ONE ray, at 47's HEAD
  (bone "Head"; "Pelvis" + 10 cm in one special state of his). His shoulders are never checked, so today any pillar as wide as
  his head hides him completely and turning changes nothing.
  Needed for the idea: when the head ray is blocked, two more rays to the shoulder bones (upper arms). Either one clear =
  seen. Side-on, both shoulders line up behind the pillar: hidden. Square-on: a shoulder shows. Best as a plugin rule only
  for this stretch first (else every pillar and door frame in the game gets harder); pillar width to choose: wider than his
  body side-on, narrower than his shoulders. Not built, not tried in game.
- He needs a way to turn on the spot without stepping off the rock.

## Vanishing world
Snapshot 013 (1363, -71, 8676) fine, 014 (1367, -365, 8888) gone. The outside room's InsideBound boxes: 01/02 cover
z < 9000 only from y 0 up; 04 covers down to y -1000 only from z 9000. Nothing covers x -1000..4400, z about 8000-9000, y < 0,
where the cliff slopes down. LIKELY cause (camera drops into the hole), not tested. Try: an extra InsideBound box there that
does not overlap the basement rooms (ElevatorRoom02 is at z 8100-8500, y -250).

## Right-hand wall
Ours: rr_water_walls.py (2026-12-01) moves NoWalk_01 (x 280..2369, z 8434..9120) and NoWalk_21 (x 2182..3599, z 8096..9512)
10 km down. Leave them out of targets() to restore. They stop bodies too. With NoWalk_01 gone, 47 can go down the right
cliff and walk along its foot to the mansion side (tonight's session log, 01:46:09-01:47:25), which skips the drain route.

## Not proven yet
- New solid ground for 47 (copy a solid mesh such as Cliff-inna-water; Background 1). Guards have no path data there.
- Drowning, body drag, saves and the boat ending near the new ground.

## Map drawing tool
tools/c47ed_server.py already opens a level in 3D in the browser (checked on C1_4). Missing: a pen / arrow / note mode that
saves world positions per level so a session can read the exact spots.
