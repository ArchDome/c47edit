# C4_1 Guard/1-7 banter (audit 2026-12-19)

FIXES asked for "C4_1 Guard/1-7 banter". Audit result: Guard/1-5 are already restored; only Guard/6-7 are not, and they are
not banter.

## Lines (C4_1/Dialog/Guard/*, text from Setup/locale.zip resources.xml)
| Set | Text | Status |
|---|---|---|
| 1 | 1GA "I'm glad I stopped using underwear." / 2GB "Yeah! Prevents fungus in a nice way." | restored, `guard_chat` |
| 2 | 1GA "I'm beginning to find the monkeys attractive - scary huh?" / 2GB "I'm more of a big cat man - I like the fight!" | restored |
| 3 | 1GA "When I'm trying to sleep I like to think of Marilyn Monroe, but it's amazing how the mind wanders..." / 2GB "Yeah, I always end up thinking of Marilyn Manson." | restored |
| 4 | 1GA "But in a capitalist society it's unavoidable that landowners will fight back." / 2GB "No no, they will take up golf and shut up if I tell them to!" | restored |
| 5 | 12 Spanish curses (Caramba!, Que Paso!, Donde esta Pablo? ...) | restored as attack barks, `guard_curses` |
| 6 | 1G "I found the idol. Let's head back to the bridge!" | NOT restored |
| 7 | 1G "I found it! I found it! Let's go back." | NOT restored |

6 and 7 are single lines for a soldier who finds the dropped idol (a cut idol-search behaviour), not conversation. They need
idol-search logic C4_1 does not have (re-cutcontent.md: high effort, low value). Left out on purpose.

## How 1-4 are triggered (tools/rr_guard_chat.py, switch `guard_chat = yes`, needs `guard_small_talk`)
Rides on guard_small_talk's RRBarkPoll hooks. Relaxed Colombian soldiers only (never alert/combat), 47 within 15 m, partner
within 5 m, 60-120 s gap level-wide, each exchange once in order 1..4, no other in-world line running. The advertiser
soldier starts: line A, then partner says line B. Default on (features.ini).

## Test
`python tools/tests/test_guard_chat.py` (sound=False, hidden desktop, C47_LOW_PRIO=1; distances opened in a test copy).
2026-12-19 in this worktree: PASS. Static check ok on all levels; live: RRSAY C4_1/Dialog/Guard/1/1GA at 254.04 s then
.../1/2GB at 257.08 s, no script errors, game alive.
Sound check pending (sound=True was not run, the owner was playing): `set C47_LOW_PRIO=1` then run the same test with
`sound=True` in the headless.Game call, or just play C4_1 and stand 10 m from two idle soldiers.

## Playtest: listen for
A line then a reply, Spanish-accented, with subtitles, from two idle soldiers standing close; never while alerted; about one
exchange per minute or two at most, each once.
