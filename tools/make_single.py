"""Merge the workbench (src/workbench.html) and the Youlan test page into ONE self-contained
index.html with the font, data and licence inlined.
Usage (from the repository root):
    python3 tools/youlan/build.py src     # regenerate src/youlan-data.js
    python3 tools/make_single.py          # write index.html
"""
import re, sys, base64, html as H
from pathlib import Path

HERE = Path(__file__).resolve().parent          # tools/
ROOT = HERE.parent                              # repository root
WB = (ROOT / 'src' / 'workbench.html').read_text(encoding='utf-8')
YL = (HERE / 'youlan' / 'youlan_template.html').read_text(encoding='utf-8')
DATA = (ROOT / 'src' / 'youlan-data.js').read_text(encoding='utf-8')
OFL = (ROOT / 'OFL.txt').read_text(encoding='utf-8')
WOFF = base64.b64encode((ROOT / 'src' / 'JianZiPu.woff2').read_bytes()).decode()
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'index.html'


def must(s, old, new, count=1):
    c = s.count(old)
    assert c == count, (c, old[:90])
    return s.replace(old, new)


# ======================= Youlan part =======================
yl_style = re.search(r'<style>(.*?)</style>', YL, re.S).group(1)
yl_body = re.search(r'<body[^>]*>(.*)</body>', YL, re.S).group(1)
yl_mo = re.search(r'<script>(new MutationObserver.*?)</script>', YL, re.S).group(1)

# ids -> yl-*
IDS = ['toast', 'toWb', 'stop', 'stats', 'spec', 'spd', 'score', 'pOn', 'notes', 'mV', 'mH', 'lZh', 'lEn', 'imTxt',
       'imFile', 'imBtn', 'gtab', 'gloss', 'exDl', 'exCopy', 'exCodes', 'exClear', 'edits', 'edStat', 'edCnt']


def ren_ids(s):
    for i in IDS:
        n = 'yl-' + i
        s = s.replace(f'id="{i}"', f'id="{n}"').replace(f"$('{i}')", f"$('{n}')")
        s = s.replace(f"getElementById('{i}')", f"getElementById('{n}')").replace(f'href="#{i}"', f'href="#{n}"')
        s = s.replace(f"'#{i} ", f"'#{n} ").replace(f'for="{i}"', f'for="{n}"')
    return s


CLS = {'seg': 'yseg', 'scroll': 'yscroll', 'st': 'yst', 'btn': 'ybtn', 'toast': 'ytoast'}


def ren_cls_html(s):
    for a, b in CLS.items():
        s = re.sub(r'class="' + a + r'"', f'class="{b}"', s)
    return s


def ren_cls_css(s):
    for a, b in CLS.items():
        s = re.sub(r'\.' + a + r'\b(?!-)', '.' + b, s)
    return s


yl_body = ren_cls_html(ren_ids(yl_body))
yl_style = ren_cls_css(yl_style)

# scripts inside the body: drop the external data script, edit the app script
yl_body = must(yl_body, '<script src="youlan-data.js"></script>', '')
app = re.search(r'<script>\n\{\n(.*)\n\}\n</script>', yl_body, re.S)
js = app.group(1)
js = must(js, "document.body.classList.toggle('vert',vt)", "YLROOT.classList.toggle('vert',vt)")
js = must(js, "document.body.classList.toggle('vert',document.body.classList.contains('vert'))" if False else "setMode(document.body.classList.contains('vert'))", "setMode(YLROOT.classList.contains('vert'))")
js = must(js, "document.body.classList.toggle('nopitch',!on)", "YLROOT.classList.toggle('nopitch',!on)")
js = must(js, " document.title=t('title');\n", "")
js = must(js, " document.querySelectorAll('[data-t]').forEach(e=>{e.textContent=t(e.dataset.t);});\n document.querySelectorAll('[data-ta]').forEach(e=>{const [a,k]=e.dataset.ta.split(':');e.setAttribute(a,t(k));});",
          " YLROOT.querySelectorAll('[data-t]').forEach(e=>{e.textContent=t(e.dataset.t);});\n YLROOT.querySelectorAll('[data-ta]').forEach(e=>{const [a,k]=e.dataset.ta.split(':');e.setAttribute(a,t(k));});")
js = must(js, "$('yl-toWb').href=(document.body.dataset.wb||'index.html')+(EN()?'?lang=en':'');", "$('yl-toWb').href='#workbench';")
js = must(js, "function wbLink(code){return (document.body.dataset.wb||'index.html')+'?code='+encodeURIComponent(code)+'&lang='+LANG;}",
          "function wbLink(code){return '#workbench';}")
js = must(js, """<a class="pbtn" style="display:inline-flex;align-items:center;text-decoration:none" target="_blank" rel="noopener" href="${esc(wbLink(it.code))}">""",
          """<a class="pbtn" style="display:inline-flex;align-items:center;text-decoration:none" data-code="${esc(it.code)}" href="${esc(wbLink(it.code))}">""")
js = must(js, "function setLang(l){LANG=l;store.set('jzp-lang',l);stop();ED=null;renderAll();setMode(YLROOT.classList.contains('vert'));}",
          "function setLang(l,quiet){if(l===LANG&&quiet)return;LANG=l;store.set('jzp-lang',l);stop();ED=null;renderAll();setMode(YLROOT.classList.contains('vert'));if(!quiet)window.dispatchEvent(new CustomEvent('jzp-lang',{detail:{lang:l,from:'yl'}}));}")
js = must(js, " sc.addEventListener('click',e=>{\n  const art=e.target.closest('.ph');if(!art)return;",
          " sc.addEventListener('click',e=>{\n  const oa=e.target.closest('a[data-code]');if(oa){e.preventDefault();stop();window.dispatchEvent(new CustomEvent('jzp-open-code',{detail:oa.dataset.code}));location.hash='workbench';return;}\n  const art=e.target.closest('.ph');if(!art)return;")
js = must(js, " if(location.hash){const el=document.getElementById(location.hash.slice(1));if(el)el.scrollIntoView();}\n",
          " window.addEventListener('jzp-lang',e=>{if(e.detail.from!=='yl')setLang(e.detail.lang,true);});\n window.addEventListener('jzp-view',e=>{if(e.detail!=='yl')stop();});\n")
js = must(js, "const D=window.YL_DATA;", "const D=window.YL_DATA;const YLROOT=document.getElementById('yl');")
yl_body = yl_body[:app.start()] + '<script>\n{\n' + js + '\n}\n</script>' + yl_body[app.end():]
yl_body = must(yl_body, '<a class="wb" id="yl-toWb" href="index.html" data-t="toWb">', '<a class="wb" id="yl-toWb" href="#workbench" data-t="toWb">')
yl_body = must(yl_body, "kick:['減字拼字台 · 測試頁','Jianzi workbench · test page'],", "kick:['減字拼字台 · 特例','Jianzi workbench · a special case'],")
yl_body = must(yl_body, "toWb:['← 減字拼字台','← Jianzi workbench'],", "toWb:['← 回拼字台','← Back to the workbench'],")
yl_body = must(yl_body, "loadFail:['資料載入失敗：請確認 youlan-data.js 與本頁放在同一資料夾。','The data did not load: check that youlan-data.js is in the same folder as this page.'],",
               "loadFail:['資料載入失敗。','The data did not load.'],")
yl_body = must(yl_body, '<pre><!--OFL--></pre>', '<pre>' + H.escape(OFL) + '</pre>')
yl_body = yl_body.replace('<p class="kick" data-t="kick">減字拼字台 · 測試頁</p>', '<p class="kick" data-t="kick">減字拼字台 · 特例</p>')


# ---- prefix the Youlan CSS with #yl ----
def pre_sel(sel):
    sel = sel.strip()
    if sel.startswith('html'):
        return sel
    if sel == ':root':
        return '#yl'
    m = re.match(r':root\[data-theme=(light|dark)\]$', sel)
    if m:
        return f':root[data-theme={m.group(1)}] #yl'
    if sel == 'body':
        return '#yl'
    if sel == '*':
        return '#yl,#yl *'
    if sel.startswith('.vert') or sel.startswith('.nopitch'):
        return '#yl' + sel
    return '#yl ' + sel


def prefix_css(css):
    out = []
    i = 0
    while i < len(css):
        j = css.find('{', i)
        if j < 0:
            out.append(css[i:]); break
        head = css[i:j]
        # keep leading comments / whitespace
        cm = re.match(r'(\s*(?:/\*.*?\*/\s*)*)(.*)', head, re.S)
        lead, sel = cm.group(1), cm.group(2).strip()
        if sel.startswith('@media'):
            depth = 1; k = j + 1
            while depth:
                if css[k] == '{': depth += 1
                elif css[k] == '}': depth -= 1
                k += 1
            out.append(lead + sel + '{' + prefix_css(css[j + 1:k - 1]) + '}')
            i = k; continue
        k = css.find('}', j)
        body = css[j + 1:k]
        if sel.startswith('@font-face'):
            i = k + 1; continue
        sels = ','.join(pre_sel(s) for s in sel.split(','))
        out.append(lead + sels + '{' + body + '}')
        i = k + 1
    return ''.join(out)


yl_css = prefix_css(yl_style)
yl_css += """
#yl{display:none}
body.view-yl #yl{display:block}
body.view-yl{padding:0}
body.view-yl > header.top,body.view-yl > .qin-wrap,body.view-yl > main.desk,body.view-yl > footer{display:none}
"""

# ======================= workbench part =======================
s = WB
s = must(s, '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=LXGW+WenKai+TC:wght@400;700&family=Noto+Serif+TC:wght@400;600&display=swap" rel="stylesheet">',
         '<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=LXGW+WenKai+TC:wght@400;700&family=Noto+Sans+TC:wght@400;500;700&family=Noto+Serif+TC:wght@400;600&display=swap" rel="stylesheet">')
s = must(s, '@font-face { font-family: "JZP"; src: url("JianZiPu.ttf") format("truetype"); font-display: block; }',
         '@font-face { font-family: "JZP"; src: url("data:font/woff2;base64,' + WOFF + '") format("woff2"); font-display: block; }')
s = must(s, 'footer { margin-top: 28px;', 'body > footer { margin-top: 28px;')
s = must(s, 'footer p { margin: 4px 0; }\nfooter a { color: var(--accent); }', 'body > footer p { margin: 4px 0; }\nbody > footer a { color: var(--accent); }\nbody > footer pre { white-space: pre-wrap; font-size: 12px; max-height: 20em; overflow: auto; background: var(--panel); border: 1px solid var(--rule); padding: 8px; border-radius: 6px; }\n.special { display: inline-flex; gap: 6px; align-items: baseline; }')
s = must(s, '</style>', yl_css + '\n</style>\n<script>' + yl_mo + '</script>')
# language/static application must not touch the Youlan part
s = must(s, "  document.querySelectorAll('[data-t]').forEach(e => { e.textContent = t(e.dataset.t); });\n  document.querySelectorAll('[data-ta]').forEach(e => { const [a, k] = e.dataset.ta.split(':'); e.setAttribute(a, t(k)); });",
         "  document.querySelectorAll('[data-t]').forEach(e => { if (!e.closest('#yl')) e.textContent = t(e.dataset.t); });\n  document.querySelectorAll('[data-ta]').forEach(e => { if (e.closest('#yl')) return; const [a, k] = e.dataset.ta.split(':'); e.setAttribute(a, t(k)); });")
s = must(s, "  const yl = document.getElementById('toYl'); if (yl) yl.href = (document.body.dataset.yl || 'youlan.html') + (EN() ? '?lang=en' : '');", "")
s = must(s, '<div class="toplinks"><a href="youlan.html" id="toYl" data-t="toYl">幽蘭試轉 →</a></div>', '<div class="toplinks"><a href="#youlan" id="toYl" data-t="toYl">特例：幽蘭文字譜轉減字 →</a></div>')
s = must(s, "  toYl: ['幽蘭試轉 →', 'Youlan test →'],", "  toYl: ['特例：幽蘭文字譜轉減字 →', 'Special case: Youlan longhand into jianzi →'],")
s = must(s, """function setLang(l) {
  LANG = l; store.set('jzp-lang', l);""", """function setLang(l, quiet) {
  if (quiet && l === LANG) return;
  LANG = l; store.set('jzp-lang', l);
  if (!quiet) window.dispatchEvent(new CustomEvent('jzp-lang', { detail: { lang: l, from: 'wb' } }));""")
s = must(s, "  $('lZh').addEventListener('click', () => setLang('zh'));\n  $('lEn').addEventListener('click', () => setLang('en'));",
         """  $('lZh').addEventListener('click', () => setLang('zh'));
  $('lEn').addEventListener('click', () => setLang('en'));
  window.addEventListener('jzp-lang', (e) => { if (e.detail.from !== 'wb') setLang(e.detail.lang, true); });
  window.addEventListener('jzp-view', (e) => { if (e.detail !== 'wb') stopAll(); });
  window.addEventListener('jzp-open-code', (e) => {
    const code = String(e.detail || '').trim().slice(0, 80); if (!code) return;
    const p = parseCode(code);
    if (p) st = p;
    $('free').value = code; onFree(); render();
    toast(p ? L2('已載入：' + code, 'Loaded: ' + code) : L2('這個碼不是標準寫法，已放進「直接輸入」框', 'Not a standard code; it is in the “Type directly” box'));
  });""")
s = must(s, '<a href="OFL.txt">SIL Open Font License 1.1</a>', '<a href="#ofl" onclick="document.getElementById(\'ofl\').open=true">SIL Open Font License 1.1</a>', 2)
s = must(s, '</footer>\n<div class="toast" id="toast"', '<details id="ofl"><summary>JianZiPu font licence · 字型授權全文 (SIL OFL 1.1)</summary><pre>' + H.escape(OFL) + '</pre></details>\n</footer>\n<div class="toast" id="toast"')
# put the Youlan view, its data and the router after the workbench
router = """<script>
(() => {
  function route() {
    let h = ''; try { h = decodeURIComponent(location.hash.slice(1)); } catch (e) { h = ''; }
    let yl = false, target = null;
    if (h === 'youlan') yl = true;
    else if (h && h !== 'workbench') { target = document.getElementById(h); if (target && target.closest('#yl')) yl = true; }
    const was = document.body.classList.contains('view-yl');
    document.body.classList.toggle('view-yl', yl);
    window.dispatchEvent(new CustomEvent('jzp-view', { detail: yl ? 'yl' : 'wb' }));
    if (target && yl) target.scrollIntoView();
    else if (was !== yl) window.scrollTo(0, 0);
  }
  window.addEventListener('hashchange', route);
  route();
})();
</script>"""
# the data must load before the Youlan app script
yl_block = '<script>' + DATA.strip() + '</script>\n<div id="yl" data-view="youlan">' + yl_body + '</div>\n'
s = must(s, '</body>', yl_block + router + '\n</body>')
OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(s, encoding='utf-8')
print('wrote', OUT, len(s.encode()) // 1024, 'KB')
