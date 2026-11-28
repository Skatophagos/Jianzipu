import json,sys
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parent))
from parse import pname
d=json.load(open(__import__('pathlib').Path(__file__).resolve().parent/'youlan.json',encoding='utf-8'))
want=sys.argv[1:] 
for sec in d:
    for ph in sec['phrases']:
        if want and ph['key'] not in want: continue
        print('==',ph['key'])
        for it in ph['items']:
            k=it['k']
            if k=='brk': print('   ----'); continue
            if k=='anno': print('      ·',it['label']); continue
            if k=='posnote': print('      ≈',it['read']); continue
            ps=' '.join(pname(x) if x is not None else '?' for x in it.get('p',[]))
            code=it.get('code') or (it.get('left','')+'['+it['label']+']'+it.get('str',''))
            fl=(' ⚑'+it['flag']) if it.get('flag') else ''
            print(f"  {it['src']:>2} {code:<16} {ps:<14} {it['read']}{fl}")
