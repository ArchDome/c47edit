# Player profiles: how the game does it, and how a profile picker at game start fits (game-free research, 2026-12-02)

Status: static research only (HitmanDlc read with capstone + the plugin sources). Nothing run. Written while
tasks/SPEC_PROFILES_LEADERBOARDS.md (asked from Antigravity, MAILBOX 2026-12-02 07:50) has not landed; it should take
these facts as its engine side. No design decision here is the owner's yet: "Proposal" marks mine.

## 1. C47 already has profiles

The stock game is profile-based. That is the screen between the main menu and the level list.
- **Strings / globals (HitmanDlc):**
  - `lProfileManager` (0xfee99c8; xrefs 0xfd3bf01, 0xfd3d758, 0xfd3e59e)
  - `lCurrentProfile` (0xfee99f8; xrefs 0xfd3c916, 0xfd3d6d9)
  - `strCurrentProfile` (0xfee4f60; read in 6 places: 0xfd0318c (C5_2), 0xfd30b5d, 0xfd326ed, 0xfd39de6, 0xfd3c8f9, 0xfd3da30)
  - the button names "New" / "Delete" next to `StateSelectLevel` and `StateNew…` (0xfee99b0)
- **Creating one (StateNewGame OK, 0xfd3c8d0..0xfd3c931):**
  - Name: the game-owned name box on the stock new-game screen (newgame.rs:5, FIXES.md:845).
  - String store: ZSysInterface+0x59 vfunc 0x2c gives a store; its vfunc 0x1c(`"strCurrentProfile"`, profile->name()) stores the name.
  - Global store: vfunc 0x30 gives it; its vfunc 0x54(`"lCurrentProfile"`, profile object) is the set-int call.
  - Then `switch state "StateSelectLevel"` via laptop vfunc 0x49c.
- **Storage: `Hitman.sav`** in the game folder (0xfee7370, loader 0xfd25380.., "Unable to load savegames from file %s",
  "Invalid checksum in file %s").
  - Format: XML-like `<HitmanSave Version=..>`, then per profile `<Profile Name="..">`, then CurrentSavegame,
    MouseCon, Difficulty, Current, LevelSave {Level, Clothes, Weapon {ID, Ammo}}. Writer 0xfd24d41 / 0xfd2505e,
    reader 0xfd254e9.
  - It holds credits, level, outfit, weapons and ammo between missions. It is rewritten when a laptop closes.
  - The plugin already reads it the game's way: respawn.rs:14-16,66-80 (ctor 0xfd246b0, vfunc 0x58 load, vfunc 0x40
    current record, difficulty at +0x14).
- **Choosing an existing one:** the stock profile list (StateLoadGame family; "Delete" button) sets the same two values.
- **Cheat:** the profile name "Kim Bo Kastekniv" unlocks all levels (tools/CONSOLE.md:40). A picker must keep that
  working, or deliberately not.

**Consequence.** "Pick or create a profile at game start" is mostly the stock flow: main menu → Enter → the profile
screen. What the owner asks for beyond stock:
- (a) show it first, before the main menu actions
- (b) tie the MOD's progression to it (the mod's saves, trophies, challenges, best times, Permanent Mercers), which
  today is either global or not stored at all

## 2. Where the mod's per-player data lives today (none of it per profile)

| data | where | code |
|---|---|---|
| discrete saves + thumbnails | `<exe folder>\C47Saves\m<fingerprint>_<NN>.sav/.bmp` (0 auto, 99 quick); header has no profile field | saves.rs:6,41-44,174-199 |
| old checkpoint | `<exe folder>\c47_checkpoint.bin` | checkpoint.rs:89-126 |
| permadeath choice | `scripts\c47campaign.ini [NewGame] Permadeath` | newgame.rs:37-50,85-93 |
| training tips seen | `c47menu.ini [TrainingTips] Seen` ("once per profile" in the spec, global in fact) | training_tips.rs:4-9,26 |
| options, pad map | `c47menu.ini` (+ c47gfx.ini / c47turn.ini) | options.rs:147,320 |
| rating stats | scene ints `RR_St*`, only inside saves; nothing kept after a mission | rating.md:41-43 |
| trophies, challenges, best times, Permanent Mercers, Free Play, campaign history | not stored yet (SPEC_DIFFICULTY_AND_PROGRESSION.md:110-114,173-186,341-349,512-514) | - |

## 3. Proposal: one profile = the stock profile name

**Key.** The plugin reads `strCurrentProfile` from the string store (the same store and get-string call the
objectives probe uses), whenever it needs the profile.
- Store everything under `C47Saves\<profile key>\`, where the key is a sanitised folder name: ASCII letters, digits,
  `-`, `_`; anything else becomes `_`; at most 32 characters. On a clash, add `~` plus 4 hex digits of the full name's
  FNV hash.
- The full name goes in `profile.ini` inside that folder, so a rename tool can find it again.
- Why this key: the profile already exists in the game's own flow and save file, and the stock difficulty and money
  carry-over already follow it. Inventing a second, parallel profile system would let the two drift apart, e.g.
  playing the mod's profile "A" on the game's profile "B".

**Layout** (next to the saves, as the progression spec asks):
```
C47Saves\
  profiles.ini                 [Last] Key=<name> (the picker preselects it)
  <key>\
    profile.ini                Name=..., Created=, Difficulty history, Permadeath (moves out of c47campaign.ini)
    m<fingerprint>_<NN>.sav    the discrete saves (+ .bmp), slot rules unchanged
    trophies.ini               trophies + Permanent Mercers + weapon unlocks + Free Play flag (spec :178-223, :512)
    challenges.ini             [C1_1] <challenge>=status,date,best
    times.ini                  [C1_1] best_ms=, best_rating=, date=; [Campaign] best_ms= (leaderboard input)
    campaigns\<n>\             per-campaign history (spec :182-186)
    tips.ini                   training tips seen (makes "once per profile" true)
```
- **Migration.** Saves found flat in `C47Saves\` on first start go to the first profile picked; that is a move, never
  a copy. `c47campaign.ini` Permadeath goes there too.
- **The save header** gets nothing new. The folder is the profile. A load always checks the profile folder, so a save
  copied into another profile simply loads.

**Picker at game start.**
- C47's main menu is the laptop class with scene count 1 (laptop.rs:6-13). The laptop start function 0xfd2dcb0
  already honours `sStateOverride` (a state name) and deletes it after use; lappage.rs uses this to reopen the last
  page.
- So: on the FIRST main-menu laptop start of a session, if no profile was chosen this session, write
  `sStateOverride = "StateLoadGame"` (or the stock profile-list state; which exact state name is the list is still to
  be confirmed live: StateLoadGame vs StateNewGame). The game itself then shows the profile list first: pick one or
  New.
- Stock text entry handles the name. The plugin has no text input of its own and needs none.
- Detecting "chosen": `strCurrentProfile` non-empty and changed since start, or StateSelectLevel reached.
- Leaving the profile list with Esc → the normal main menu; the picker does not loop.
- An ini switch, `[Profiles] PickAtStart=1`, controls it.
- **Pad.** The stock profile list already works with MenuKeys / pad navigation, as all laptop pages do. The name box
  needs a keyboard. A pad-only player gets a fallback: "New" fills `Player <n>`, which they can rename later. That is
  not built: it needs the box's edit object, a live RE item.
- **Overlay.** A small plugin line on the list: "Profile: <name>   best: C1_1 3:12  ★ 4/17 trophies", drawn with
  ov_draw_pos, like the F6 screen.

**Local leaderboard.** Read every `C47Saves\*\times.ini` and show the profiles side by side, in a plugin page
(F6-screen style: saves.rs:467-557 freeze + key eating) or on the debriefing.
- Times come from the rating work's mission timer (`RR_St*` time stat). Record a time only when the run is clean:
  no load mid-mission and no console. The saves session's load counter can tell.

## 4. Open, needs the game (RE items, no build yet)

1. **The profile list's state name and buttons.** Read `sStateOverride` handling with "StateLoadGame" on a TEST
   copy; check that New / Delete / OK reach `lCurrentProfile`.
2. **Read `strCurrentProfile` live.** In the menu after picking, and in a mission. Check that it survives a level
   load and is set after a quickload.
3. **Profile delete.** Hook "Delete" (xrefs near 0xfd3d758 / 0xfd3e59e) so the plugin folder can be renamed to
   `<key>.deleted` rather than orphaned. Never hard-delete.
4. **Changing profile mid-session.** The main menu's Enter goes to the list again; the plugin re-reads the key at
   every mission start (CUI change), as sedative.rs does.
5. **Cheat name.** Does "Kim Bo Kastekniv" bypass the rating / trophies? Proposal: mark the profile `Cheat=1`, and
   such profiles never post times.

## Tests to run (to write with the implementation)
- **Headless, a TEST copy with a scratch `rrXXXX.sav`:** start → the profile list shows first; pick one →
  `C47Saves\<key>\` exists and an F5 save lands there; restart and pick another → the saves list is empty; flat old
  saves are migrated once.
- **Static:** key sanitising (names with spaces, dots, non-ASCII, clashes).
