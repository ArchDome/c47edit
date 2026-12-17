# crashes (branch crashes, worktree J:\GameDev\C47-wt\crashes)

## 1. Laptop stack overflow (playtest 017, crash_195544.txt, C1_4)
Cause (ReVa on HitmanDlc, base 0x0fcc0000):
- StateController (ZSTATECONTROLLER) pushstate 0x0fd2db10: if new == current -> error; else old->0x88 (exit),
  +0xc3 = new, new->0x84 (enter). The controller update 0x0fd2dcb0 applies sStateOverride every frame (0x494 lookup,
  0x4a0 = 0x0fd2dae0 switch).
- StateMain (ZWINGROUP_StateMain, vtable 0x0feb78a8; handler 0x0fd392a0) has props start state = StateICAGreeting
  (+0x36), exit state = StateExit (+0x3a). Enter 0x0fd39880 goes to +0x36 by name (slot 0x70 = 0x0fd26b70 ->
  controller 0x49c); exit 0x0fd399d0 goes to +0x3a. StateMain is the root (entered once via +199, never pushed).
- If StateMain is ever pushed: enter -> goto StateICAGreeting -> push calls the still-current StateMain's exit ->
  goto StateExit -> push calls StateMain's exit again -> endless. Stack in the report: +0x6db54 (after old->0x88),
  +0x799f0 (StateMain exit after 0x70), +0x66b80 (goto by name), +0x6db01 (switch).
- lappage.rs LaptopRemember took the FIRST shown object named "State*" as the page. Measured on C1_4's laptop: the
  shown State* objects are always StateMain (first in the object table), StateBackgroundBase and the bare page
  (StateMission, StateTarget, StateEquipment...); the "<page>Base" states are never shown. So the old scan kept
  StateMain (crash), or a bare page (opens without its title/controls: the blank page).
- The object-table entry named StateController is the scene object, not the C++ controller: its +0xc3 is not the
  current state (first fix attempt 56160bf read it and kept nothing).
Fix (lappage.rs lp_page_state): a shown State* object X (not StateMain/StateExit) for which "XBase" exists -> keep
"XBase". lp_safe() gates the sStateOverride write (State...Base only, not StateBackgroundBase).
map_redirect (map key) now writes StateLocationBase: the bare StateLocation opened the map with no title, hand/zoom
buttons, floor list or arrows (screenshots compared in game).
Test: tools/tests/test_laptop_remember.py (C1_4 laptop scene; pages, then two "reopens" through sStateOverride,
then the map key's page). PASS; --stock (old kept name StateMain) -> game dies. The in-mission laptop itself can't
be opened in the harness (posted ShowLaptop does nothing; pushing the scene by vfunc 0x88 stops the lockstep frames,
from a remote thread, the SwapBuffers hook or game_thread_call). Also pass: test_map_key, test_shop_buy.

## 2. First-launch crash - capture set up (2026-12-06, owner approved)
WER LocalDumps registry key written (remove it when done):
  HKCU\Software\Microsoft\Windows\Windows Error Reporting\LocalDumps\hitman.exe
    DumpFolder (REG_EXPAND_SZ) = J:\GameDev\C47\crashdumps   (git-ignored)
    DumpType   (REG_DWORD)     = 2  (full dump)
    DumpCount  (REG_DWORD)     = 5
Remove: Remove-Item 'HKCU:\Software\Microsoft\Windows\Windows Error Reporting\LocalDumps\hitman.exe'
Cause (Windows Application event log, event 1000; no WER dump existed yet then):
- 016 11:44, 016b 19:45: c47gfx.asi +0x7b5e; 017 20:02: c47gfx.asi +0x7b8e, then the 2nd attempt c47menu.asi
  +0x4b87a; the 3rd launch worked. Also several c47gfx/c47turn/c47menu start crashes in test installs (12-06).
- Symbolised with the asi's own COFF symbol table (scratch sym.py: pefile + capstone): c47gfx +0x7b8e = sysi+0x29,
  `mov edi,[eax]` with eax = HitmanDlc's g_pSysInterface IMPORT SLOT value (only the final pointer was checked);
  c47menu +0x4b87a = write+0x37, the byte copy right after VirtualProtect succeeded.
- module() in every plugin walks the PEB loader list, and a DLL is listed as soon as it is MAPPED: before the loader
  binds its imports and restores page protection. The plugins' worker threads poll for hitmandlc.dlc and start
  patching/reading at once. A cold first launch (new files, virus scan) makes that window wide.
Fix (dccb5e1): module() in c47menu/c47gfx/c47turn/c47hud returns a non-.asi module only once LDR entry Flags (+0x34)
bit 19 (ProcessAttachCalled) is set or it has no entry point (verified on a running game: every game DLL has bit 19;
hitman.exe itself doesn't, nothing looks it up). c47gfx sysi rejects slot values < 0x400000 / unreadable.
Tests: test_loader_ready.py (static, instant; --stock on main = FAIL). test_first_launch.py (fresh copy + first
launch; PASS 2/2) - but the harness does NOT reproduce the race: old plugins also 4/4 alive (plugins are injected
at a fixed point, not by the real ASI loader, which needs sound; copies on J: are instant block clones). Also pass:
test_hud_toggle, test_focus_grab, test_action_keys, test_laptop_remember, test_map_key.
Not done: a start-up stage log file. The WER LocalDumps key now catches any native crash before our logger, so the
next playtest's first launch will leave a dump in J:\GameDev\C47\crashdumps if anything is still wrong.

## 3. Start-up stage log (coordinator follow-up)
c47gfx startlog.rs: <game>\Feedback\startup_<hhmmss>.txt (only when Feedback exists = playtests), one line per stage
"<ms> <stage>", file opened/appended/closed per line. Stages: worker start (+ which game DLLs were already mapped),
system.dll patches, window in front, renderopengl / hitmandlc / enginedata "loader ready" + "patches done" (+ state
bits), first frame (only logged when the post-processing pass runs). Test: test_startlog.py (static; --game = fresh
copy with Feedback, launched once: PASS, 9 lines; --stock FAIL).
