import sys,urllib.parse,json
from pieces import _p
C=json.load(open(sys.argv[1]))
u=[]
for fn in C:
    p=_p(fn); u.append("https://upload.wikimedia.org/wikipedia/commons/transcoded/%s/%s.mp3"%(p,p.split('/')[-1]))
base="https://ggruenthaler.github.io/klassik-hitster/check.html?bytes=3500000&"
for i in range(0,len(u),4): print(base+"&".join("u="+urllib.parse.quote(x,safe='') for x in u[i:i+4])); print()
