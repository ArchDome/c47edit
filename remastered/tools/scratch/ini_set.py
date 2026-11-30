"""ini_set.py <ini> <section> <key> <value>: set (or add) key=value in a section, keeping CRLF."""
import sys
p, sec, key, val = sys.argv[1:5]
lines = open(p, encoding='latin-1').read().replace('\r\n', '\n').split('\n')
out, cur, done = [], None, False
for ln in lines:
    s = ln.strip()
    if s.startswith('[') and s.endswith(']'):
        if cur == sec and not done: out.append('%s=%s' % (key, val)); done = True
        cur = s[1:-1]
    elif cur == sec and s.split('=')[0].strip().lower() == key.lower():
        if not done: out.append('%s=%s' % (key, val)); done = True
        continue
    out.append(ln)
if not done:
    if cur != sec: out.append('[%s]' % sec)
    out.append('%s=%s' % (key, val))
open(p, 'w', encoding='latin-1', newline='\r\n').write('\n'.join(out))
