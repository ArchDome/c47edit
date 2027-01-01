p='tasks/AUTOPILOT.md'; t=open(p,encoding='utf-8',newline='').read()
def sub(o,n):
    global t
    assert t.count(o)==1,(t.count(o),o); t=t.replace(o,n)
sub('- [>] (shift 12-31 20:26, helper, worktree fp-wheel-cures, branch tranq-gun) ','- [>] (shift 12-31 20:26, helper, branch tranq-gun: only rounded off, switch off; its look WAITS FOR THE OWNER, the rifle comes after the hideout week (coordinator 12-31)) ')
sub('- [>] (shift 12-31 20:26, helper, worktree limo-line, branch boat-film) ','- [!] (WAITS FOR THE OWNER: choice of storyboard (coordinator 12-31); claim of the shift 20:26 dropped, measurements on branch boat-film) ')
open(p,'w',encoding='utf-8',newline='').write(t)
