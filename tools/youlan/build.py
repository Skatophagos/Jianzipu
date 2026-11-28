"""Build the Youlan test page data (bilingual) and the site files.
Usage: python3 build.py [OUTPUT_DIR]   (default: ./site)
Writes OUTPUT_DIR/youlan-data.js and OUTPUT_DIR/youlan.html; reads OFL.txt from OUTPUT_DIR if present.
"""
import json, re, sys, os, html as H
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from parse import run
from gloss import G, G_EN, SRC_EN, CAT_EN
import en

out, bad = run()
assert not bad, bad

SHORT = {'取聲', '取餘聲', '應', '住', '煞', '煞聲', '先緩', '後急', '初緩', '應前'}


def raw_tokens(line):
    out = []; buf = ''; depth = 0
    for ch in line:
        if ch == '《':
            if buf:
                out.append(buf)
            buf = '《'; depth += 1; continue
        if ch == '》':
            depth -= 1; buf += '》'; out.append(buf); buf = ''; continue
        buf += ch
        if depth == 0 and ch in '。，；':
            out.append(buf); buf = ''
    if buf:
        out.append(buf)
    return out


def clean_tok(t):
    s = t.replace('『', '').replace('』', '')
    s = re.sub(r'【[^】]*】', '', s).replace('閒', '間').replace('（左）', '左')
    if not s.startswith('《'):
        s = s.rstrip('。，；').strip()
        s = s.replace('（', '').replace('）', '').strip()
    return '' if s in ('', '。') else s


def compact(it):
    o = {}
    for k in ('k', 'code', 'left', 'label', 'str', 'read', 'flag', 'note', 'orig', 'src', 'seq', 'simul', 'tags', 'label_x'):
        v = it.get(k)
        if v in (None, '', [], False):
            continue
        o[k] = v
    if it.get('p'):
        o['p'] = [None if x is None else round(x) for x in it['p']]
    if it.get('left') is True:
        o['lh'] = 1
        o.pop('left', None)
    if o.get('read'):
        o['read_en'] = en.read_en(o['read'])
    if o.get('flag'):
        o['flag_en'] = en.flag_en(o['flag'])
    if o.get('note'):
        o['note_en'] = en.note_en(o['note'])
    return o


stats = {'phrases': 0, 'glyphs': 0, 'flags': 0}
sections = []
for si, sec in enumerate(out):
    S = {'name': sec['name'], 'phrases': []}
    for ph in sec['phrases']:
        items = []
        pend = None
        for it in ph['items']:
            k = it['k']
            if k == 'posnote':
                pend = it['read']
                continue
            if k == 'anno' and it['label'] in SHORT:
                for prev in reversed(items):
                    if prev['k'] in ('note', 'text', 'mark'):
                        prev.setdefault('tags2', []).append(it['label'])
                        break
                else:
                    items.append({'k': 'anno', 'label': it['label'], 'src': it['src']})
                continue
            if k == 'anno':
                items.append({'k': 'anno', 'label': it['label'], 'label_en': en.anno_en(it['label']), 'src': it['src']})
                continue
            c = compact(it)
            if pend and k in ('note', 'text'):
                c['pos'] = pend
                c['pos_en'] = en.read_en(pend)
                pend = None
            if k in ('note', 'text', 'mark'):
                stats['glyphs'] += 1
            if c.get('flag'):
                stats['flags'] += 1
            items.append(c)
        stats['phrases'] += 1
        lines = []
        ci = 0
        for ln in ph['lines']:
            segs = []
            for raw in raw_tokens(ln['text']):
                cl = clean_tok(raw)
                if cl:
                    assert ph['clauses'][ci] == cl, (ph['key'], ph['clauses'][ci], cl)
                    segs.append([raw, ci]); ci += 1
                else:
                    segs.append([raw, None])
            lines.append(segs)
        assert ci == len(ph['clauses']), ph['key']
        S['phrases'].append({'n': ph['n'], 'lines': lines, 'clauses': ph['clauses'], 'items': items})
    sections.append(S)

full = (HERE / 'ylorig.txt').read_text(encoding='utf-8').replace('閒', '間')
gl = []
for key, cat, name, pats, defn, src, ours, note in G:
    cnt = sum(full.count(p) for p in {q.replace('閒', '間') for q in pats})
    if key == '拘':
        cnt = full.count('拘') - full.count('間拘')
    if key == '打':
        cnt = full.count('打') - full.count('打璅')
    py, def_en, ours_en, note_en = G_EN[key]
    gl.append({'key': key, 'cat': cat, 'cat_en': CAT_EN[cat], 'name': name, 'py': py, 'n': cnt,
               'def': defn, 'def_en': def_en, 'src': src, 'src_en': SRC_EN[src],
               'ours': ours, 'ours_en': ours_en, 'note': note, 'note_en': note_en})

DATA = {'version': '2026-11-28', 'sections': sections, 'gloss': gl, 'stats': stats}
print(stats)
djson = json.dumps(DATA, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

SITE = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE / 'site'
SITE.mkdir(exist_ok=True)
(SITE / 'youlan-data.js').write_text('window.YL_DATA=' + djson + ';\n', encoding='utf-8')
tpl = (HERE / 'youlan_template.html').read_text(encoding='utf-8')
ofl_path = next(q for q in (SITE / 'OFL.txt', HERE / 'OFL.txt', HERE.parent.parent / 'OFL.txt') if q.exists())
ofl = ofl_path.read_text(encoding='utf-8')
tpl = tpl.replace('<!--OFL-->', H.escape(ofl))
(SITE / 'youlan.html').write_text(tpl, encoding='utf-8')
print('youlan-data.js', len(djson.encode()) // 1024, 'KB; youlan.html', len(tpl.encode()) // 1024, 'KB')
