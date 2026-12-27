# J4 — Quick-ship test step: design (`run_all.py` + `make_playtest.py`)

## 1. What I read
- `comms/data/ship1_041_tail.txt`, `comms/data/ship3_041.txt`, `comms/data/ship3_041_rows.txt`
- `comms/data/history.jsonl` (1,493 rows across 440 distinct tests, 2026-12-20 .. 2026-12-22)
- `tools/ship.py`, `tools/make_playtest.py:330-420`, `tools/tests/run_all.py:420-580`

## 2. Numbers from `comms/data/history.jsonl` & playtest 041 ships

| Outcome (`where`, `st`) | Rows | Share of retried failures on that host |
|---|---:|---|
| `('laptop', 'PASS')` | 463 | — |
| `('laptop>pc', 'FLAKY')` | **31** | **79.5%** (31 / 39 retried laptop fails passed solo on PC) |
| `('laptop>pc', 'FAIL')` | **8** | **20.5%** (8 / 39 were real failures) |
| `('laptop', 'FAIL')` (unretried!) | **4** | Blocked by `over_budget()` in 041 ships (`test_disarm`, `test_guard_patch_stack C4_1`, `test_subtitle_hold`, `test_pixfmt`) |
| `('pc', 'PASS')` | 891 | — |
| `('pc>pc', 'FLAKY')` | **19** | **26.0%** (19 / 73 retried PC fails were load flakes) |
| `('pc>pc', 'FAIL')` | **54** | **74.0%** (54 / 73 were real failures) |
| `('pc', 'FAIL')` (unretried!) | **1** | Blocked by `over_budget()` (`test_first_launch`, Q28 startup race) |

### Why 041's quick ships failed twice and cut 65–169 tests
1. **No retry reserve (`run_all.py:456, 509`)**: `DEADLINE = time.time() + BUDGET` (900 s) is shared between starting new tests and running solo retries. Once new tests burn 900 s, `over_budget()` skips **all** solo retries and turns every pending laptop failure into a hard `FAIL`. All 4 unretried laptop failures on 12-22 (`test_disarm`, `test_guard_patch_stack C4_1`, `test_subtitle_hold`, `test_pixfmt`) were laptop flakes that passed immediately on PC.
2. **Alphabetical starvation (`run_all.py:454`)**: outside `C47_TEST_MUST`, tests run alphabetically (`test_a*`..`test_z*`). Both `ship1_041` (169 CUT) and `ship3_041` (65 CUT) cut the exact same `test_t*`..`test_w*` tail (`test_throw_repeat`, `test_unlocked_move`, `test_walk_directions`, `test_weapon_sounds_live`, `test_weapon_wheel`, `test_wheel_items`).
3. **No duration-aware packing**: a few 200–475 s tests consume half the 900 s budget before dozens of 5–20 s tests can even start.

## 3. Proposed design (honest + flake-resistant)

1. **Split start deadline from retry deadline (`C47_TEST_RETRY_RESERVE`, default `180` s; `C47_TEST_RETRY_CAP`, default `300` s)**:
   - New tests stop starting at `START_DEADLINE = t0 + max(60, BUDGET - RETRY_RESERVE)` (720 s for a 900 s budget).
   - Solo retries run up to `RETRY_DEADLINE = t0 + BUDGET + RETRY_CAP` (1200 s hard ceiling, so a hung test still cannot double a 900 s budget).
2. **Always retry laptop failures on the PC first**:
   - Sort failed tests before the retry loop so `where == "laptop"` failures are retried **before** `where == "pc"` failures (since 79.5% of laptop failures are false positives vs 26.0% on PC).
   - Only skip a solo retry if `time.time() >= RETRY_DEADLINE`.
   - Honesty preserved: any test that fails solo on the PC (`laptop>pc FAIL` or `pc>pc FAIL`) is still a hard `FAIL` and stops `make_playtest quick`.
3. **Risk + LRU + duration ordering (`run_all.py:454`)**:
   - Tier 0: `must(j)` (`C47_TEST_MUST`).
   - Tier 1: never passed / previously failed (`key(j) not in passes`), fastest first.
   - Tier 2: changed inputs (`--skip-unchanged` kept them), sorted by **oldest last-pass timestamp** (`passes[k]["t"]` rounded to 1-hour buckets) so repeatedly `CUT` tests (`test_t*`..`test_w*`) rotate to the front on the next ship, and **shortest recorded runtime** (`passes[k]["secs"]`) within each bucket so 720 s covers the maximum number of distinct features.

## 4. Proposed diff (`tools/tests/run_all.py`)

```diff
--- a/tools/tests/run_all.py
+++ b/tools/tests/run_all.py
@@ -451,10 +451,23 @@ def main():
         print("%d jobs, %d alone, %d skipped, %d known%s" % (len(jobs), len(alone), len(skipped), len(known),
               ", budget %d s" % BUDGET if BUDGET else "")); return
     global PROGRESS, DEADLINE
-    jobs.sort(key=lambda j: not must(j)); alone.sort(key=lambda c: not must(c))     # must-run ones first
+    def order_key(cmd):
+        k = key(cmd)
+        p = passes.get(k) if testdeps else None
+        if must(cmd): return (0, 0, 0.0, k)
+        if not p: return (1, 0, 0.0, k)                                  # never passed / failed last time
+        age_bucket = int(p.get("t", 0) // 3600)                          # oldest pass first (prevents tail starvation)
+        return (2, age_bucket, float(p.get("secs", 30.0)), k)            # fast tests before slow soaks
+    jobs.sort(key=order_key); alone.sort(key=order_key)
+    retry_reserve = int(os.environ.get("C47_TEST_RETRY_RESERVE", "180"))
+    retry_cap = int(os.environ.get("C47_TEST_RETRY_CAP", "300"))
+    retry_deadline = 0.0
     if BUDGET:
-        DEADLINE = time.time() + BUDGET
-        print("test budget: no test starts after %d s (%d to run)" % (BUDGET, len(jobs) + len(alone)), flush=True)
+        start_budget = max(60, BUDGET - retry_reserve) if BUDGET > 120 else BUDGET
+        DEADLINE = time.time() + start_budget
+        retry_deadline = time.time() + BUDGET + retry_cap
+        print("test budget: no new test starts after %d s (%d s reserved for solo retries; %d to run)" %
+              (start_budget, BUDGET - start_budget, len(jobs) + len(alone)), flush=True)
     PROGRESS = Progress(len(jobs) + len(alone), len(skipped))
@@ -493,7 +506,9 @@ def main():
         logfail[key(cmd)] = bad
         return 3, out + ["FAIL(log): the test passed but its output says: " + bad[:160]]
-    for cmd, rc, dt, out, where in res:
+    # retry laptop failures before PC failures (79.5% of laptop failures pass solo on PC vs 26% on PC)
+    res.sort(key=lambda r: (0 if (r[1] not in (0, CUT) and r[4] == "laptop") else 1))
+    for cmd, rc, dt, out, where in res:
         if rc == CUT: final.append((cmd, "CUT", dt, out, where)); continue
         rc, out = guard(cmd, rc, out)
@@ -506,9 +521,9 @@ def main():
                 with open(os.path.join(TOOLS, "test-results", "failed", os.path.basename(key(cmd)).replace(".py", "").replace(" ", "_").replace("/", "_") + ".txt"),
                           "w", encoding="utf-8") as f: f.write("(ran on the %s)\n" % where + "\n".join(out) + "\n")
             except OSError: pass
-            if over_budget():
+            if retry_deadline and time.time() >= retry_deadline:
                 # past the test budget + retry cap: no re-run alone
-                final.append((cmd, "FAIL", dt, out + ["(not re-run alone: the test budget of %d s was used up)" % BUDGET], where))
+                final.append((cmd, "FAIL", dt, out + ["(not re-run alone: retry deadline exceeded)"], where))
                 continue
             cmd2, rc2, dt2, out2, _ = run_local(cmd, rerun=True)
```

## 5. Experiment to confirm
1. Run `C47_TEST_BUDGET=300 python tools/tests/run_all.py --dry` — confirm `test_t*`..`test_w*` (which were `CUT` in 041) sort ahead of recently-passed `test_a*` tests, and `C47_TEST_MUST` sorts first.
2. Run a budgeted quick ship with a deliberately flaky/slow laptop test (or `C47_TEST_BUDGET=180`): confirm new tests stop starting at `180 - reserve`, any laptop failure is retried solo on the PC (recorded as `FLAKY laptop>pc`), and a genuinely broken test (`C47_RAW_VP=1` or broken assertion) still fails solo on PC and aborts `make_playtest quick`.
