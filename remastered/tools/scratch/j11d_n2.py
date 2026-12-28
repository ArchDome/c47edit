import re
p="tasks/notes/join-11d.md"; s=open(p,encoding="utf-8").read()
def r(a,c):
    global s
    assert s.count(a)==1,a; s=s.replace(a,c)
r("Base: join-11c 6bbc420a (with the prompt's row count, see below).","Base: join-11c 6bbc420a (with the prompt's row count, see below); join-11c merged again up to badbce2a (its parts 5 to 12: old prints, respawn-limit, bankrupt page, rating space, C1_1 pictures), all without a clash.")
r("1157 unit tests pass","1175 unit tests pass"); r("348 calls, 10 fields","349 calls, 10 fields")
i=s.index("- Statics: "); j=s.index("\n",i)
s=s[:i]+"- Statics: 190 of 196. Red, as on 11c before: chal_page_fix, clean_scene, economy_dbg, used_tags; draw_records and lift_gates want a built install. paper_fit and rule9_keep are green since 11c's parts 8 and 11."+s[j:]
open(p,"w",encoding="utf-8",newline="\n").write(s)
