import sys,re
s=open('J:/Tools/ghidra_projects/decomp/HitmanDlc.dlc.c',errors='replace').read()
for a in sys.argv[1:]:
    i=s.find('// ==== '+a)
    j=s.find('// ==== ',i+10)
    print(s[i:j] if i>=0 else 'none '+a)
