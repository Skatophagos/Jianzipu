import json,sys
sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parent))
from parse import pname
d=json.load(open(__import__('pathlib').Path(__file__).resolve().parent/'youlan.json',encoding='utf-8'))
def same(a,b): return abs(((a-b)%1200+600)%1200-600) < 30
bad=0; tot=0; near=0
for sec in d:
    for ph in sec['phrases']:
        its=ph['items']
        for i,it in enumerate(its):
            if it['k']=='anno' and it['label']=='應':
                snd=[x for x in its[:i] if x['k'] in ('note','text','mark') and x.get('p') and x['p'][-1] is not None]
                if len(snd)<2: continue
                a=snd[-1]['p'][-1]; b=snd[-2]['p'][-1]
                tot+=1
                if same(a,b): continue
                if any(same(a,x['p'][0]) for x in snd[-4:-1]) or same(a, snd[-2]['p'][0]):
                    near+=1; tag='(matches an earlier note)'
                else:
                    bad+=1; tag=''
                print(ph['key'], ph['clauses'][snd[-2]['src']], pname(b),'→', ph['clauses'][snd[-1]['src']], pname(a), tag)
print(f'應: {tot-bad-near}/{tot} with preceding note, {near} with a note 2–4 back, {bad} none')
