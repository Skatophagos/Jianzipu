import re, json, sys
from pathlib import Path
CN={'一':1,'二':2,'三':3,'四':4,'五':5,'六':6,'七':7,'八':8,'九':9}
def cn2i(t):
    if t=='十': return 10
    if t.startswith('十'): return 10+CN[t[1]]
    if t.endswith('十'): return CN[t[0]]*10
    if '十' in t: return CN[t[0]]*10+CN[t[2]]
    return CN[t]
def load(path=Path(__file__).resolve().parent / 'ylorig.txt'):
    secs=[]; cur=None
    for line in open(path,encoding='utf-8'):
        line=line.strip()
        if not line: continue
        if line.startswith('#'):
            cur={'name':line[1:],'phrases':[]}; secs.append(cur); continue
        m=re.match(r'（([一二三四五六七八九十]+|\s)）(.*)',line)
        if m:
            num=m.group(1).strip()
            if num: cur['phrases'].append({'n':cn2i(num),'lines':[m.group(2)]})
            else: cur['phrases'][-1]['lines'].append(m.group(2))
        else:
            cur['phrases'][-1]['lines'].append(line)   # 拍之。大息。 etc
    return secs
def clean(s):
    s=s.replace('『','').replace('』','')
    s=re.sub(r'【[^】]*】','',s)
    s=s.replace('閒','間').replace('々','々')
    return s
def clauses(s):
    s=clean(s)
    out=[]; buf=''; depth=0
    for ch in s:
        if ch=='《': depth+=1
        if ch=='》': depth-=1
        if depth==0 and ch in '。，；' :
            if buf.strip(): out.append(buf.strip())
            buf=''
        else: buf+=ch
    if buf.strip(): out.append(buf.strip())
    return out
if __name__=='__main__':
    secs=load()
    n=0
    for s in secs:
        for p in s['phrases']:
            for li,l in enumerate(p['lines']):
                cs=clauses(l); n+=len(cs)
                print(s['name'],p['n'],li,' | '.join(cs))
    print('clauses',n,file=sys.stderr)
