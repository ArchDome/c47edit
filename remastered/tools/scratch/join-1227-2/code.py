"""The code of the join itself: why_pure.rs out of wind_pure.rs, the beat judged by the shot. One use. python code.py <worktree>"""
import os, re, sys
S = os.path.join(sys.argv[1], "plugins", "c47menu", "src")
def rd(f): return open(os.path.join(S, f), encoding="utf-8", newline="").read()
def wr(f, s): open(os.path.join(S, f), "w", encoding="utf-8", newline="").write(s)
def sub(f, subs):
    s = rd(f); nl = "\r\n" if "\r\n" in s else "\n"
    for a, b in subs:
        a, b = a.replace("\n", nl), b.replace("\n", nl)
        if s.count(a) != 1: sys.exit("%s: %d x %r" % (f, s.count(a), a[:100]))
        s = s.replace(a, b)
    wr(f, s); print("ok", f)

w = rd("wind_pure.rs").replace("\r\n", "\n")
why = w[w.index("/// Why second wind did not keep 47 alive"):w.index("#[cfg(test)]")]
test = w[w.index("    #[test]\n    fn the_reason()"):]
wr("why_pure.rs", "//! second_wind.rs: the line over the dead 47 that says why second wind did not save him, as pure code (no crate imports; unit-tested on the\n"
   "//! host by tools/tests/test_plugin_units.py).\n\n" + why + "#[cfg(test)]\nmod tests {\n    use super::*;\n" + test)

sub("sw_pure.rs", [
    ("pub struct HeadKills { who: [usize; N], at: [u32; N] }", "pub struct HeadKills { who: [usize; N], at: [u32; N], song: [i32; N], done: [i32; N] }"),
    ("HeadKills { who: [0; N], at: [0; N] }", "HeadKills { who: [0; N], at: [0; N], song: [-1; N], done: [-1; N] }"),
    ("    pub fn hit(&mut self, who: usize, head: bool, t: u32) {\n",
     "    pub fn hit(&mut self, who: usize, head: bool, t: u32) { self.hit_at(who, head, t, -1); }\n"
     "    /// The same, with the place in second wind's song (ms, -1 = none plays): the beat is judged by the shot, not by the death after it.\n"
     "    pub fn hit_at(&mut self, who: usize, head: bool, t: u32, song: i32) {\n"),
    ("        self.at[i] = t;\n    }\n",
     "        self.at[i] = t; self.song[i] = song;\n    }\n"
     "    /// Of the kills the last `kills` counted, the i-th by the song's place of its shot (-1 = none).\n"
     "    pub fn place(&self, i: usize) -> i32 { if i < N { self.done[i] } else { -1 } }\n"
     "    /// Men shot in the head at a place in the song up to `by`, whose death is still open.\n"
     "    pub fn waiting(&self, by: i32) -> usize { (0..N).filter(|&i| self.who[i] != 0 && self.song[i] >= 0 && self.song[i] <= by).count() }\n"),
    ("Some(true) => { n += 1; self.who[i] = 0; }", "Some(true) => { self.done[n] = self.song[i]; n += 1; self.who[i] = 0; }"),
    ("            }\n        }\n        n\n    }\n",
     "            }\n        }\n        for i in 1..n { let mut j = i; while j > 0 && self.done[j - 1] > self.done[j] { self.done.swap(j - 1, j); j -= 1; } }\n        n\n    }\n"),
    ("    #[test]\n    fn three_men_three_kills_also_in_one_frame() {\n",
     "    #[test]\n    fn a_kill_keeps_the_place_of_its_shot() {\n"
     "        let mut k = HeadKills::new();\n"
     "        k.hit_at(0x1000, true, 0, 51_800); k.hit_at(0x2000, true, 5, 51_000); k.hit_at(0x3000, true, 9, 52_100); k.hit_at(0x4000, false, 9, 51_000);\n"
     "        assert_eq!(k.waiting(51_965), 2); assert_eq!(k.waiting(52_200), 3);\n"
     "        assert_eq!(k.kills(100, |w| Some(w != 0x3000)), 2);              // both in one frame, in the order of the shots\n"
     "        assert_eq!((k.place(0), k.place(1), k.place(N)), (51_000, 51_800, -1));\n"
     "        assert_eq!(k.waiting(52_200), 1);\n"
     "        assert_eq!(k.kills(120, |_| Some(true)), 1); assert_eq!(k.place(0), 52_100);\n"
     "        k.hit(ZUN, true, 200); assert_eq!(k.waiting(i32::MAX), 0);        // no song: nothing to wait for\n"
     "        assert_eq!(k.kills(210, |_| Some(true)), 1); assert_eq!(k.place(0), -1);\n"
     "    }\n"
     "    #[test]\n    fn three_men_three_kills_also_in_one_frame() {\n"),
])

sub("swb_pure.rs", [
    ("/// What the window comes to.\n",
     "/// A shot in time whose man is not dead yet: his death comes with his script's next turn, and slow motion makes that four times as long on\n"
     "/// the wall clock. So a miss waits this long (ms of the song) while enough such shots are open. A guess, not measured.\n"
     "pub const DEATH_GRACE_MS: i32 = 1_000;\n"
     "/// `v` of the last round, `waiting` = head shots landed by the deadline with the death still open.\n"
     "pub fn hold_miss(d: Difficulty, v: Verdict, heads: u32, waiting: u32, need: u32, pos: i32) -> Verdict {\n"
     "    if v == Verdict::Missed && heads < need && heads + waiting >= need && pos <= deadline_ms(d) + DEATH_GRACE_MS { Verdict::Wait } else { v }\n"
     "}\n"
     "/// The needed kill is counted while the song is at `pos`; its shot was at `shot`. (its place in the round that runs now, is it from the\n"
     "/// round before?): shot after that round's deadline = early in this one.\n"
     "pub fn place_now(d: Difficulty, shot: i32, pos: i32) -> (i32, bool) {\n"
     "    if !looped(shot, pos) { return (shot, false); }\n"
     "    (if shot > deadline_ms(d) { start_ms(d) } else { shot }, true)\n"
     "}\n"
     "/// Revived: where the song jumps to the drop (None = it plays on). `written` = the player's write head, `back` = the song has gone back to\n"
     "/// the start of a round since the shot.\n"
     "pub fn jump_when(v: Verdict, third: i32, written: i32, back: bool) -> Option<i32> {\n"
     "    if back { return Some(next_beat_ms(written)); }\n"
     "    if v != Verdict::Early || written >= DROP_MS { return None; }       // on the beat, or the death came so late that the drop plays already\n"
     "    Some(jump_at(if third > LEAD_MS { LEAD_MS } else { third }, written))\n"
     "}\n\n"
     "/// What the window comes to.\n"),
    ("    #[test]\n    fn the_jump_lands_on_the_next_beat() {\n",
     "    #[test]\n    fn a_shot_in_time_waits_for_its_death() {\n"
     "        let p = Difficulty::Professional; let dl = deadline_ms(p);\n"
     "        assert_eq!(hold_miss(p, judge(p, 2, 3, None, dl + 300), 2, 1, 3, dl + 300), Verdict::Wait);\n"
     "        assert_eq!(hold_miss(p, judge(p, 3, 3, Some(LEAD_MS), dl + 350), 3, 0, 3, dl + 350), Verdict::OnBeat);\n"
     "        assert_eq!(hold_miss(p, judge(p, 2, 3, None, dl + 300), 2, 0, 3, dl + 300), Verdict::Missed);        // nobody open\n"
     "        assert_eq!(hold_miss(p, judge(p, 1, 3, None, dl + 300), 1, 1, 3, dl + 300), Verdict::Missed);        // not enough open\n"
     "        assert_eq!(hold_miss(p, judge(p, 2, 3, None, dl + 1_001), 2, 1, 3, dl + 1_001), Verdict::Missed);    // he lives after all\n"
     "        assert_eq!(hold_miss(p, judge(p, 3, 3, Some(dl + 1), dl + 1), 3, 1, 3, dl + 1), Verdict::Missed);    // shot too late stays too late\n"
     "    }\n"
     "    #[test]\n    fn a_death_counted_after_the_song_went_back() {\n"
     "        let e = Difficulty::Easy; let s = start_ms(e);\n"
     "        assert_eq!(place_now(e, LEAD_MS, LEAD_MS + 200), (LEAD_MS, false));\n"
     "        assert_eq!(place_now(e, LEAD_MS, s + 300), (LEAD_MS, true));                  // on the beat stays on the beat\n"
     "        assert_eq!(place_now(e, deadline_ms(e) + 20, s + 300), (s, true));            // between the rounds: early in this one\n"
     "        assert_eq!(jump_when(Verdict::OnBeat, LEAD_MS, LEAD_MS + 300, false), None);\n"
     "        assert_eq!(jump_when(Verdict::OnBeat, LEAD_MS, s + 400, true), Some(next_beat_ms(s + 400)));\n"
     "        assert_eq!(jump_when(Verdict::Early, 45_000, 45_400, false), Some(jump_at(45_000, 45_400)));\n"
     "        assert_eq!(jump_when(Verdict::Early, 51_000, DROP_MS + 100, false), None);    // the drop plays already\n"
     "    }\n"
     "    #[test]\n    fn the_jump_lands_on_the_next_beat() {\n"),
])

sub("sw_beat.rs", [
    ("//!     ReviveHealth as today, and the song jumps to the drop on the next beat. Not enough by the end = he dies as today.\n",
     "//!     ReviveHealth as today, and the song jumps to the drop on the next beat. Not enough by the end = he dies as today.\n"
     "//!   - A headshot counts when it kills (sw_pure.rs), but the beat is judged by where the song was at the SHOT; a shot in time whose man\n"
     "//!     is not dead yet at the deadline holds the miss for up to a second (swb_pure.rs hold_miss).\n"),
    ("static SWB_LAST: AtomicUsize", "static SWB_BACK: AtomicUsize = AtomicUsize::new(0);      // the song went back to a round's start after the needed shot\nstatic SWB_LAST: AtomicUsize"),
    ("SWB_LAST.store(0, SeqCst);\n", "SWB_LAST.store(0, SeqCst); SWB_BACK.store(0, SeqCst);\n"),
    ("/// second_wind.rs sw_zone, a headshot counted (game thread): `heads` now, `need` in all. The needed one notes where the song is.\n",
     "/// second_wind.rs sw_zone: the song's place now, for a shot in the head (-1 = no song decides).\n"
     "pub(crate) fn swb_place() -> i32 { if SWB_STATE.load(SeqCst) != 1 { -1 } else { pl_heard_ms().unwrap_or(-1) } }\n"
     "/// second_wind.rs sw_draw (game thread): the needed headshot kill is counted; `shot` = the song's place at its shot.\n"
     "pub(crate) fn swb_head_at(shot: i32) {\n"
     "    if shot < 0 || SWB_STATE.load(SeqCst) != 1 || SWB_THIRD.load(SeqCst) != 0 { return; }\n"
     "    let pos = match pl_heard_ms() { Some(p) => p, None => return };\n"
     "    let (at, back) = pure::place_now(diff_of(SWB_DIFF.load(SeqCst)), shot, pos);\n"
     "    SWB_THIRD.store(at.max(0) as usize + 1, SeqCst); SWB_BACK.store(back as usize, SeqCst);\n"
     "}\n"
     "/// The tests' headshot (c47menu_sw_test 2): `heads` now, `need` in all. The needed one notes where the song is.\n"),
    ("/// or the player stopped: the wall clock decides as before); else what swb_pure judge says.\n",
     "/// or the player stopped: the wall clock decides as before); else what swb_pure judge says. `waiting(by)` = men shot in the head by that\n"
     "/// place in the song who are not dead yet.\n"),
    ("pub(crate) fn swb_verdict(heads: u32, need: u32) -> Option<Verdict> {", "pub(crate) fn swb_verdict<F: Fn(i32) -> u32>(heads: u32, need: u32, waiting: F) -> Option<Verdict> {"),
    ("SWB_THIRD.store(pure::start_ms(d) as usize + 1, SeqCst); }", "SWB_THIRD.store(pure::start_ms(d) as usize + 1, SeqCst); SWB_BACK.store(1, SeqCst); }"),
    ("    Some(pure::judge_round(d, heads, need, if t == 0 { None } else { Some(t as i32 - 1) }, pos, SWB_LOOPS.load(SeqCst) as u32))\n",
     "    let v = pure::judge_round(d, heads, need, if t == 0 { None } else { Some(t as i32 - 1) }, pos, SWB_LOOPS.load(SeqCst) as u32);\n"
     "    Some(pure::hold_miss(d, v, heads, waiting(pure::deadline_ms(d)), need, pos))\n"),
])

# swb_decided: both good ends through pure::jump_when
s = rd("sw_beat.rs"); nl = "\r\n" if "\r\n" in s else "\n"; s = s.replace("\r\n", "\n")
a, b = s.index("        Verdict::OnBeat => {\n"), s.index("        _ => { SWB_RESULTS.fetch_add(1 << 16, SeqCst);")
s = s[:a] + """        Verdict::OnBeat | Verdict::Early => {
            let early = v == Verdict::Early;
            SWB_RESULTS.fetch_add(if early { 1 << 8 } else { 1 }, SeqCst);
            let third = SWB_THIRD.load(SeqCst);
            let third = if third == 0 { pl_heard_ms().unwrap_or(0) } else { third as i32 - 1 };
            // an extra round left: take its jump back away; too late for that = the player went back already (a shot late in the margin)
            let back = (SWB_LOOPS.load(SeqCst) > 0 && !pl_jump_cancel()) || SWB_BACK.load(SeqCst) != 0;
            if let Some(at) = pure::jump_when(v, third, pl_written_ms().unwrap_or(third), back) { pl_jump(at, pure::DROP_MS); }
            crate::playtest::pt_event(b"music", if early { b"second wind: early, revived, jump to the drop" as &[u8] } else { b"second wind: on the beat, full health" });
        }
""" + s[b:]
wr("sw_beat.rs", s.replace("\n", nl)); print("ok decided")
