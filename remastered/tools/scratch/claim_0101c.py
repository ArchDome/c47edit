p='tasks/AUTOPILOT.md'
s=open(p,encoding='utf-8',newline='').read(); n=len(s)
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a)); s=s.replace(a,b)
w="[>] (shift 01-01 12:27, claimed 12:40, "
rep("- [ ] MS1 (account 2 or 3","- "+w+"helper, worktree ending-clip on b11-j10) MS1 (account 2 or 3")
rep("- [ ] MS5 (any; games)","- "+w+"helper, worktree lift-let-go, new branch lift-others; takes MQ34 with it) MS5 (any; games)")
rep("- [ ] (01-01 11:25: script written","- "+w+"helper, worktree bloody-outfit-2) (01-01 11:25: script written")
rep("- [ ] (new, notes/high-walk.md) MQ34","- "+w+"with MS5, branch lift-others) (new, notes/high-walk.md) MQ34")
rep("- [ ] (01-01 11:46: 1147 of 1526","- "+w+"the shift itself, worktree shared-audit, goes on from a3-shared-audit-2) (01-01 11:46: 1147 of 1526")
open(p,'w',encoding='utf-8',newline='').write(s); print(n,len(s))
