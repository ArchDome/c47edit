import re
p="tools/build_mod.py"; b=open(p,"rb").read(); crlf=b"\r\n" in b; s=b.decode("utf-8").replace("\r\n","\n")
def f(m):
    c=m.group(2); t='__import__("detection_tuning").ini_text(on("detection_tuning"))))\n'
    assert c.endswith(t)
    return c[:-len(t)]+m.group(1).split("+ ",1)[1] if False else c[:-len(t)]+t[:-3]+"\n"+m.group(1).split("\n",1)[1]
s,n=re.subn(r"<<<<<<< HEAD\n(.*?)=======\n(.*?)>>>>>>> [^\n]*\n",f,s,flags=re.S); print(n)
open(p,"wb").write((s.replace("\n","\r\n") if crlf else s).encode())
