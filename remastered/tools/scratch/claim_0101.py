import time
p='tasks/AUTOPILOT.md'
s=open(p,encoding='utf-8',newline='').read(); n=len(s)
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a)); s=s.replace(a,b)
rep("- [ ] MQ15 (after 046; build 11)","- [>] (shift 01-01 00:26, helper, worktree skins-film on join8 e6fd81ca1) MQ15 (after 046; build 11)")
rep("- [ ] 12-29 02:33 OWNER: C2_2 full alarm","- [>] (shift 01-01 00:26, helper, worktree searchlight on join8: FIRST STEP ONLY, helicopter + beam over the quay, nothing hunts) 12-29 02:33 OWNER: C2_2 full alarm")
rep("- [ ] (morning 12-31: claim dropped, over 5 h old; rows exist; LEFT: C1_1 loses the warning","- [>] (shift 01-01 00:26, helper, worktree warn-load on join8: only C1_1's lost warning) (morning 12-31: claim dropped, over 5 h old; rows exist; LEFT: C1_1 loses the warning")
open(p,'w',encoding='utf-8',newline='').write(s); print(n,len(s))
