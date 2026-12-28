import re
p="plugins/c47menu/src/checkpoint.rs"; b=open(p,"rb").read(); crlf=b"\r\n" in b; s=b.decode("utf-8").replace("\r\n","\n")
i=0
def f(m):
    global i; i+=1
    a,c=m.group(1),m.group(2)
    if i==1: return c
    if i==2: return "/// A load / restart of ours is running.\npub(crate) fn ck_busy() -> bool { CK_PHASE.load(SeqCst) != 0 }\n"+a
    raise SystemExit("3rd")
s=re.sub(r"<<<<<<< HEAD\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n",f,s,flags=re.S); print(i)
open(p,"wb").write((s.replace("\n","\r\n") if crlf else s).encode())
p="plugins/c47menu/src/saves.rs"; b=open(p,"rb").read()
a=b"cstr_at(now[i].1, 48) { if crate::axe"; assert b.count(a)==1
open(p,"wb").write(b.replace(a,b"cstr_at(now[i].1.name, 48) { if crate::axe"))
