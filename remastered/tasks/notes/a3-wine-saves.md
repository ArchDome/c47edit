# a3-wine-saves: the game died around a save / load on the Linux lanes (2026-12-24)

**Cause: our plugin, not Wine.** `plugins/c47menu/src/hints.rs` `scan()` (rewrites "Take clothes", "Drag" and the
"Mission failed ... SHIFT+ESCAPE" text) walked all private read-write memory, including the stack of the worker thread
it runs on, and wrote into it.

1. `find_node` reads through a 4 KB buffer on the stack. That leaves a copy of a text (pooled header included) there.
2. A later scan finds that copy at its stack address and takes it for a text.
3. `find_node` then searches the same region, the stack, for {address, old length} and finds its own `want` variable.
4. `mf_write` writes the new length to `node + 4`, which by then is its own return address. It returns to 0x29.
   0x29 = 41 = the length of "Mission failed\nPress F11 twice to restart".

## Evidence (tests/test_saves_scene.py on lane 1, tests/test_saves_ammo.py on lane 2, plugin of main a6725e7b)
Both runs died alike, on the c47menu worker thread. From the memory dumps taken at the exception:
- eip 0x29, esp 0x228dc58, so the bad return address was at 0x228dc54.
- The last WriteProcessMemory call's arguments, still below esp (return address c47menu.asi+0x7560d, in `mf_write`),
  lead to node 0x228dc50 and a 4-byte write of 0x29 to node + 4 = 0x228dc54.
- The text address was 0x228d3e9, inside the same stack (region 0x2192000 + 0xfe000). {0x228d3e9, 0x2c} is still
  there in `find_node`'s buffer copy; 0x2c = 44 = the length of the SHIFT+ESCAPE text.
- The new text "Mission failed.Press F11 twice to restart" lies just below esp (`mf_write`'s local).

The IsBadReadPtr / VirtualQuery addresses gamedev-8d saw on the stack are old locals and arguments, not the caller.
Not traced: who passes 0x30312334 to IsBadReadPtr. It has no part in the chain above.

## Fix
`scan()` skips the region whose AllocationBase is its own stack's. The two door scans (saves.rs, keyhole.rs) walk
memory the same way but only read, into a static buffer, so they can't do this. Not changed.

## Results
| where | plugin | test_saves_scene | test_saves_ammo |
|---|---|---|---|
| Linux lanes 1 / 2, side by side | old (main a6725e7b) | died 1 of 1 | died 1 of 1 |
| Linux lanes 1 / 2, side by side | fixed | PASS 3 of 3 | PASS 3 of 3 |
| Windows, one at a time | fixed | PASS 1 of 1 | PASS 1 of 1 |

The two old-plugin runs were under the crash catcher; the fixed runs were plain. gamedev-8d's untraced runs of the old
plugin died 4 of 4 for each test. Also PASS on Windows with the fix (1 run each): test_mission_failed_text,
test_take_clothes, test_rebind_hints. No full suite (worktree rule).

## Open
- The laptop deaths in test-throughput.md (Windows, read error 299) look alike and this code runs there too, but no
  crash address was recorded, so not proven to be the same bug. Check: run test_saves_ammo there with this fix; if it
  passes repeatedly, `remote.local_only`'s save-test rule can go.
- Why it dies on Wine and not on this PC, and why WINEDEBUG=+seh hid it, was not measured. It needs the stale copy to
  survive on the stack until the next scan, so stack use and memory layout decide it.
- No new regression test: the two save tests on a Linux lane are what fail without the fix.
