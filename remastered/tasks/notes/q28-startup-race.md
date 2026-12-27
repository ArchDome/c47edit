# Q28: the game wouldn't start after a crash (playtest 041, 2026-12-22)

Evidence: Windows Application log, event 1000 at 12:14:29: hitman.exe (041 folder) faulted in c47gfx.asi at
offset 0x9cd2, 0xc0000005. Disassembly (capstone, the shipped c47gfx.asi): 0x9cd2 is `mov [eax+esi], bl` inside
_memcpy, a WRITE fault. The start-up record ended at "828 hitmandlc.dlc loader ready, patching": install_dlc's
patch() was writing HitmanDlc code. The next launch (12:14:36) worked. The 12:24:38 launch vanished at 9 s after
"game window in front" with NO event 1000 (not a fault: unexplained, see below).

Cause: every patch site did VirtualProtect(RWX) / write / VirtualProtect(old), 70 sites over c47gfx, c47menu,
c47turn, which patch HitmanDlc from their own threads right after it loads. Two plugins on one 4 KB page: A
unprotects, B unprotects (B's old = RWX), A writes and restores read-only, B writes -> access violation. The loader
re-protecting a page it just relocated is the same hazard (c47gfx loader_done note, playtests 016/017, 12-06).

Fix (plugins/common/vprot.rs, used by all three): safe_vp is every plugin's VirtualProtect; it makes pages
writable on request and never takes write access away (a request with no write bit, other than NOACCESS / guard,
is skipped and counted). The central helpers (c47gfx patch, c47menu write) unprotect with safe_vp, then write
with WriteProcessMemory (never faults; tail first, first byte last; retried up to ~50 ms if the page was taken
back meanwhile). env C47_RAW_VP=1 = the old behaviour (mutate sabotage).

Proof: tools/tests/test_vp_race.py, two threads x 200000 "unprotect, write, put back" loops on one page through
the plugin's VirtualProtect: PASS (400000 loops, alive, restores skipped 3 -> 400003, start-up states 0x13ffff /
0x2ff, no failed write). mutate.py vp_race: C47_RAW_VP=1 -> the game dies in the race (red): proven.

Open: the 12:24:38 launch that vanished at 9 s with no fault event. test_first_launch's old "flaky" failures were
a harness memory read (error 299) on a process that had already gone: watch whether they stop with this fix.
