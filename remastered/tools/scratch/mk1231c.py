import re
s=open('tools/scratch/helper-common-1231b.md',encoding='utf-8').read()
s=s.replace('12-31 16:26 shift','12-31 20:26 shift').replace('End by 19:15 at the latest','End by 23:40 at the latest')
a=s.index('- Your worktree is ready'); b=s.index('- One game at a time')
s=s[:a]+"""- Your worktree is clean and on a new branch from b11 a50e9dd2c (join5, the base of build 11), but its install and plugins in build/ are OLDER. Before your first game: plugins + build_mod once
  (see tools/README.md), only with 4 GB free, no other build running, and a3pc.py --build-held saying no build waits. Account 3 is building 13p for playtest 046 tonight: it goes first, always.
- After any change to a level script: tests/test_script_parse_static.py (only under its memory rule in AUTOPILOT.md, top) and re/compile_check.py <level> --errors. A script the game drops in silence is the worst fault we have.
"""+s[b:]
open('tools/scratch/helper-common-1231c.md','w',encoding='utf-8',newline='\n').write(s)
p='tasks/AUTOPILOT.md'; t=open(p,encoding='utf-8',newline='').read(); nl='\r\n' if '\r\n' in t else '\n'
def sub(old,new):
    global t
    assert t.count(old)==1,(t.count(old),old); t=t.replace(old,new)
sub('- [ ] 12-29 01:13 OWNER: 80s','- [>] (shift 12-31 20:26, own job, worktree mouths-seen, branch die-hard) 12-29 01:13 OWNER: 80s')
sub('- [ ] 12-29 02:05 OWNER: animals','- [>] (shift 12-31 20:26, helper, worktree fp-wheel-cures, branch tranq-gun) 12-29 02:05 OWNER: animals')
sub('- [ ] 12-29 02:22 OWNER: C2_1 opening','- [>] (shift 12-31 20:26, helper, worktree limo-line, branch boat-film) 12-29 02:22 OWNER: C2_1 opening')
sub('- [ ] M19 Clips','- [>] (shift 12-31 20:26, helper, worktree crouch-hit-clip, branch one-life-clips) M19 Clips')
sub('- [ ] (new 12-31, shift 16:26; words only) MQ22','- [>] (shift 12-31 20:26, own job, branch die-hard) MQ22')
sub('- [ ] 12-29 07:48 Epilogue hideout probably','- [r] (shift 12-31 20:26: already cured by f7651be95 + 4a2ebd2b9, in b11: rating_key gives the night home its own name, units there; not seen in the game) 12-29 07:48 Epilogue hideout probably')
open(p,'w',encoding='utf-8',newline='').write(t)
