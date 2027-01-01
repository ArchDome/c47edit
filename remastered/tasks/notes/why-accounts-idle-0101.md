# Why accounts 2 and 3 used so little from 12-31 midday on (MS12, 2027-01-01)

Counted from the letters in laptop-comms (FROM_A2.md, TO_A2.md) and tasks/usage/periods.csv.
"Jobs at once" = mean number of jobs in the RUNNING line of account 2's letters; a rough count, commas and semicolons split by a script.

| Account 2's period (from) | Used | Jobs at once | Letters from it | Orders to it |
|---|---|---|---|---|
| 12-31 01:00 | 63 % | 6.0 | 74 | 42 |
| 12-31 06:00 | 60 % | 4.0 | 81 | 35 |
| 12-31 11:00 | 32 % | 2.5 | 34 | 28 |
| 12-31 16:00 | 14 % | 2.0 | 25 | 13 |
| 12-31 21:00 | 12 % | 1.6 | 20 | 14 |
| 01-01 02:00 | 8 % | 1.5 | 13 | 8 |
| 01-01 07:00 | 21 % | 4.2 | 20 | 20 |

## What it was (account 2)
1. **Fewer jobs at once.** Use falls with the number of jobs, period by period. Up to 12-31 midday it had 4 to 6 side by side, mostly writing
   and reading. After that nearly everything hung on ONE chain: join, laptop build, compile check, look games one after another.
   Such a chain runs for hours and costs hardly any tokens.
2. **Fewer orders.** 42 in the best period, 8 in the worst. At 23:26 its letter says "RUNNING: nothing", at 06:36 on 01-01 "WAITING: your next jobs".
3. **Not the cause:** the owner's open answers (boat film, tranquilizer look) stand under WAITING in the good periods too.
4. Since about 09:50 on 01-01 the laptop's processor is capped at 30 %. That explains slow builds and games after that hour, not the days before.

## Account 3
It writes no RUNNING line, so the same count is not possible and its cause is NOT proven. What the log shows: 65 % at 12-31 05:30, then 47, 30, 24, 20,
10, 19 %. In those hours it built and checked packages 10p to 15p one after another, with one build lock and games in turn. That is the same
pattern as account 2: one long chain instead of several jobs.

## One change to the rules, proposed (the coordinator decides; not written into AUTOPILOT.md)
**Every account always holds at least three jobs that need no game and no build, besides its chain.** When a letter shows fewer, the next answer
brings new ones. To make it countable: accounts 2 and 3 end every letter with "RUNNING: n jobs, m without a game", and the heartbeat looks at m.
The morning refill marks such jobs NO GAME already; today there were five of them for two accounts, which is one chain's wait, not a day's work.
