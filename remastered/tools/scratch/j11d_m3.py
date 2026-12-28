import re
def go(p,f):
    b=open(p,"rb").read(); crlf=b"\r\n" in b; s=b.decode("utf-8").replace("\r\n","\n")
    n=[0]
    def g(m): n[0]+=1; return f(n[0],m.group(1),m.group(2))
    s=re.sub(r"<<<<<<< [^\n]*\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n",g,s,flags=re.S); print(p,n[0])
    open(p,"wb").write((s.replace("\n","\r\n") if crlf else s).encode())
def one(s,a,c): assert s.count(a)==1,a; return s.replace(a,c)
go("plugins/c47menu/src/lib.rs",lambda i,a,b: one(a,"fg_init of branch fp-guns, which","fg_init, which"))
def w(i,a,b):
    if i==1: return one(a,"42  the right mouse button aims (rmb_aim.rs)","42  the right mouse button holds the gun up in first person (fp_gun.rs) / aims (rmb_aim.rs)")
    L=a.split("\n"); k=[j for j,l in enumerate(L) if "rmb_aim::ra_msg" in l]; assert len(k)==1
    t="\n".join(b.rstrip("\n").split("\n")[-2:]); t=one(one(t,"sp(41, s, r)","sp(42, s, r)"),"one number (41)","one number (42)")
    L[k[0]]=t; return "\n".join(L)
go("plugins/c47menu/src/window.rs",w)
