"""碣石調幽蘭 文字譜 → 減字（JianZiPu 碼）試轉。
State machine over the punctuated Silkqin text (ylorig). Output: youlan.json
"""
import re, json, math, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from seg import load

STR = {'宮': 1, '商': 2, '角': 3, '徵': 4, '羽': 5, '文': 6, '武': 7, '徽': 4}
SNAME = '_宮商角徵羽文武'
CNUM = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10,
        '十一': 11, '十二': 12, '十三': 13}
NUMRE = r'(?:十三|十二|十一|十|[一二三四五六七八九])'
ZH = ['', '一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二', '十三']
FING = {'大指': 'v', '食指': 'f', '中指': 'd', '無名': 's'}
FZH = {'v': '大指', 'f': '食指', 'd': '中指', 's': '名指'}
HUI = [None, 1/8, 1/6, 1/5, 1/4, 1/3, 2/5, 1/2, 3/5, 2/3, 3/4, 4/5, 5/6, 7/8]
HUIFR = [None, (1, 8), (1, 6), (1, 5), (1, 4), (1, 3), (2, 5), (1, 2), (3, 5), (2, 3), (3, 4), (4, 5), (5, 6), (7, 8)]
OPEN = [None, 0, 200, 500, 700, 900, 1200, 1400]   # 正調, cents above string 1 (C)
JUST = [1, 16/15, 9/8, 6/5, 5/4, 4/3, 45/32, 3/2, 8/5, 5/3, 16/9, 15/8]
CUN = 0.027      # 一寸 ≈ 3.1 cm on an effective string of ≈ 115 cm
NOTE = ['C', 'C♯', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'A♭', 'A', 'B♭', 'B']


def hui_L(h):
    return HUI[h]


def L_hui(L):
    """vibrating-length fraction -> hui decimal (13+ beyond hui 13)"""
    if L > 7/8 + 1e-6:
        return 13.5
    for h in range(1, 13):
        if HUI[h] - 1e-9 <= L <= HUI[h+1] + 1e-9:
            d = (L - HUI[h]) / (HUI[h+1] - HUI[h])
            v = round(h + d, 1)
            return v
    return 1.0


def poscode(L):
    h = L_hui(L)
    if h > 13:
        return '13+'
    if abs(h - round(h)) < 1e-6:
        return str(int(round(h)))
    return f'{h:.1f}'


def posread(L):
    h = L_hui(L)
    if h > 13:
        return '徽外'
    i = int(h)
    d = int(round((h - i) * 10))
    if d == 0:
        return f'{ZH[i]}徽'
    if d == 5:
        return f'{ZH[i]}徽半'
    return f'{ZH[i]}徽{ZH[d]}分'


def snap(s, L_raw):
    """snap a physical estimate to the nearest semitone (just ratio) on string s"""
    c = 1200 * math.log2(1 / L_raw)
    n = max(1, round(c / 100))
    r = JUST[n % 12] * 2 ** (n // 12)
    return 1 / r


def semitone_from(s, L, k):
    """position k semitones higher (k>0) or lower than L, just-intonation"""
    c = 1200 * math.log2(1 / L)
    n = round(c / 100) + k
    r = JUST[n % 12] * 2 ** (n // 12)
    return 1 / r


def cents_of(s, L=None, harm=None):
    if harm:
        return OPEN[s] + 1200 * math.log2(harm)
    if L is None:
        return OPEN[s]
    return OPEN[s] + 1200 * math.log2(1 / L)


def pname(c):
    n = round(c / 100)
    return NOTE[n % 12] + str(2 + n // 12)


def harm_of(h):
    if h is None or h != int(h):
        return None
    return HUIFR[int(h)][1]


def strs(t):
    return [STR[c] for c in t if c in STR]


def strs_below(t, rest):
    """'羽以下三絃' etc."""
    base = strs(t)
    if re.match(r'^[以已]下', rest):
        m = re.match(r'^[以已]下(四|三)?絃?', rest)
        start = base[-1]
        if m.group(1) is None and base[0] in (1,) and len(base) >= 1 and '宮' in t and '四' not in rest:
            pass
        out = list(range(base[0], 8))
        if m.group(1):
            n = CNUM[m.group(1)]
            out = list(range(base[0], base[0] + n)) if base[0] + n <= 8 else out
            if t == '宮' and n == 4:   # 案宮已下四絃 = 宮商角徵
                out = [1, 2, 3, 4]
        return out
    return base


class Unparsed(Exception):
    pass


class Parser:
    def __init__(self):
        self.reset()
        self.items = []
        self.last_da = 's'
        self.gci = 0

    def end_phrase(self):
        for k, v in self.stops.items():
            self.lastpos[k] = v['L']
        self.stale_stops = self.stops; self.stale_harm = self.harm
        self.stops = {}; self.harm = {}; self.harm_seq = []

    def reset(self):
        self.stale_stops = {}; self.stale_harm = {}; self.lastpos = {}
        self.stops = {}      # finger -> {'L':..., 'strings': [..]}
        self.harm = {}       # finger -> hui
        self.harm_seq = []
        self.last_harm = None
        self.voice = None    # (finger, string)
        self.last_note = None

    # ---------- helpers ----------
    pending_flag = None

    def emit(self, it):
        it['src'] = self.ci
        it['gci'] = self.gci
        if self.pending_flag and it['k'] in ('note', 'text', 'mark'):
            it['flag'] = self.pending_flag
            self.pending_flag = None
        self.items.append(it)
        return it

    def anno(self, text):
        self.emit({'k': 'anno', 'label': text})

    def place(self, f, L, ss, approx=False, desc=''):
        for k in list(self.harm):
            del self.harm[k]
        self.harm_seq = []
        self.geom(f, L)
        self.stops[f] = {'L': L, 'strings': list(ss), 'approx': approx, 'at': self.gci}

    def geom(self, f, L):
        """左手幾何：大指恆在右（徽數小），名指、中指在左；位置矛盾者視為已離弦"""
        for k in list(self.stops):
            if k == f:
                continue
            Lk = self.stops[k]['L']
            if (f == 'v' and k != 'v' and Lk < L - 1e-9) or (f != 'v' and k == 'v' and Lk > L + 1e-9):
                self.lastpos[k] = Lk
                del self.stops[k]

    def set_harm(self, f, h, seq=None):
        # a harmonic releases stops placed earlier than the last two clauses
        for k in list(self.stops):
            if k == f or (self.stops[k].get('at', -99) < self.gci - 2 and not self.stops[k].get('pinned')):
                self.lastpos[k] = self.stops[k]['L']
                del self.stops[k]
        self.harm[f] = h
        self.last_harm = f
        self.harm_seq = list(seq) if seq else []

    def left_of(self, s, force_open=False):
        """(mode, finger, L or hui) for string s"""
        if force_open:
            return ('san', None, None)
        cand = [(v['L'], 0 if f == 'v' else 1, f) for f, v in self.stops.items() if s in v['strings']]
        if cand:
            L, _, f = min(cand)
            self.stops[f]['at'] = self.gci
            return ('an', f, L)
        if self.harm:
            if self.harm_seq:
                f = self.harm_seq.pop(0)
            else:
                f = self.last_harm
            if f not in self.harm:
                f = list(self.harm)[-1]
            if f in self.harm:
                return ('fan', f, self.harm[f])
        return ('san', None, None)

    def leftcode(self, lo):
        mode, f, x = lo
        if mode == 'san':
            return '0'
        if mode == 'an':
            return f + poscode(x)
        return 'fy' + f + str(x)

    def leftread(self, lo):
        mode, f, x = lo
        if mode == 'san':
            return '散音'
        if mode == 'an':
            return f'{FZH[f]}按{posread(x)}'
        return f'{FZH[f]}泛{ZH[x]}徽'

    def pitch(self, s, lo):
        mode, f, x = lo
        if mode == 'san':
            return cents_of(s)
        if mode == 'an':
            return cents_of(s, L=x)
        h = harm_of(x)
        return cents_of(s, harm=h) if h else None

    # ---------- right hand ----------
    RH = {
        ('打', 'f'): ('j', '抹'), ('打', 'd'): ('k', '勾'), ('打', 's'): ('l', '打'),
        ('拘', 'f'): ('j', '抹'), ('拘', 'd'): ('k', '勾'), ('拘', 's'): ('l', '打'),
        ('挑', 'f'): ('u', '挑'), ('挑', 'd'): ('i', '剔'), ('挑', None): ('u', '挑'),
        ('摘', 's'): ('o', '摘'), ('摘', None): ('o', '摘'),
        ('擘', None): ('h', '托'), ('擘', 'v'): ('h', '托'),
    }
    GLYPH2 = {'全扶': 'qf', '半扶': 'bf', '歷': 'U'}
    TEXTONLY = ['挑間拘', '逆間拘', '間拘', '蠲', '雙牽', '牽', '前後齪', '齊齪', '齪', '齊撮', '撮', '轉指', '卻轉',
                '發刺', '彈', '拘半扶']

    def rh(self, tech, ss, f=None, opn=False, tags=()):
        tags = list(tags)
        if tech in ('間拘', '挑間拘') and len(ss) == 2:
            ss = sorted(ss, reverse=True)      # 間拘：先拘較近身的一弦（弦序大者）
        if tech == '逆間拘' and len(ss) == 2:
            ss = sorted(ss)
        if tech in ('全扶', '半扶', '蠲', '拘半扶') and len(ss) == 2:
            ss = sorted(ss)                    # 扶、蠲：向內拂過兩弦
        if not ss:
            raise Unparsed('no strings')
        flag = None
        if tech in ('打', '拘') and f is None:
            f = self.last_da
            flag = f'原文未說明右手用哪一指，暫依上文作{FZH[f]}'
        if tech == '打' and f:
            self.last_da = f
        if tech in ('打', '拘', '挑', '摘', '擘') and len(ss) > 1:
            for s in ss:
                self.rh(tech, [s], f, opn, tags)
            return
        if tech in ('打', '拘', '挑', '摘', '擘'):
            s = ss[0]
            key = (tech, f) if (tech, f) in self.RH else (tech, None)
            if key not in self.RH:
                raise Unparsed(f'rh {tech} {f}')
            code, zh = self.RH[key]
            lo = self.left_of(s, opn)
            c = self.leftcode(lo) + ('>' if '急' in tags or '疾' in tags else '') + code + str(s)
            fn = {'f': '食指', 'd': '中指', 's': '名指', 'v': '大指', None: ''}[f]
            rd = f'{self.leftread(lo)}，{zh}{ZH[s]}弦'
            note = None
            if tech == '擘':
                note = '唐譜「擘」為大指向外彈出，即今之「托」，故寫作托'
            if tech == '拘':
                note = '唐譜右手「拘」：陳仲儒、烏絲欄皆釋作「右指拘一絃向上」，與挑同言「向上」，方向待考；此處暫依 Thompson 作向內，依所用手指寫作' + zh
            if tech == '打' and f == 'f':
                note = '唐譜「打」泛指向內彈入；食指向內今稱抹'
            if tech == '打' and f == 'd':
                note = '唐譜「打」泛指向內彈入；中指向內今稱勾'
            if tech == '挑' and f == 'd':
                note = '中指向外，今稱剔'
            p = self.pitch(s, lo)
            self.emit({'k': 'note', 'code': c, 'read': rd, 'p': [p], 'flag': flag, 'note': note,
                       'orig': tech, 'tags': tags})
            if lo[0] == 'an':
                self.voice = (lo[1], s)
            self.last_note = s
            return
        if tech in self.GLYPH2 and len(ss) <= 3:
            los = [self.left_of(s, opn) for s in ss]
            lead = next((lo for lo in los if lo[0] != 'san'), los[0])
            mixed = len({(lo[0], lo[1], lo[2]) for lo in los}) > 1
            c = self.leftcode(lead) + self.GLYPH2[tech] + ''.join(map(str, ss))
            ps = [self.pitch(s, lo) for s, lo in zip(ss, los)]
            zh = {'qf': '全扶', 'bf': '半扶', 'U': '歷'}[self.GLYPH2[tech]]
            rd = f'{self.leftread(lead)}，{zh}{"".join(ZH[s] for s in ss)}弦'
            if mixed:
                rd += '（' + '；'.join(f'{ZH[s]}弦{self.leftread(lo)}' for s, lo in zip(ss, los)) + '）'
            self.emit({'k': 'note', 'code': c, 'read': rd, 'p': ps, 'orig': tech, 'tags': tags,
                       'flag': None, 'note': None, 'seq': True})
            for s, lo in zip(ss, los):
                if lo[0] == 'an':
                    self.voice = (lo[1], s)
            self.last_note = ss[-1]
            return
        # text-only Tang compounds
        los = [self.left_of(s, opn) for s in ss]
        lead = next((lo for lo in los if lo[0] != 'san'), los[0])
        ps = [self.pitch(s, lo) for s, lo in zip(ss, los)]
        label = tech
        rd = f'{self.leftread(lead)}，{tech}{"".join(ZH[s] for s in ss)}弦'
        mixed = len({(lo[0], lo[1], lo[2]) for lo in los}) > 1
        if mixed:
            rd += '（' + '；'.join(f'{ZH[s]}弦{self.leftread(lo)}' for s, lo in zip(ss, los)) + '）'
        self.emit({'k': 'text', 'left': self.leftcode(lead), 'label': label,
                   'str': ''.join(ZH[s] for s in ss), 'read': rd, 'p': ps, 'orig': tech, 'tags': tags,
                   'simul': tech in ('齊撮', '撮', '齊齪')})
        for s, lo in zip(ss, los):
            if lo[0] == 'an':
                self.voice = (lo[1], s)
        self.last_note = ss[-1]

    # ---------- left-hand sounding ----------
    def left_strike(self, f, L, s, verb):
        self.place_add(f, L, s)
        lo = ('an', f, L)
        c = f + poscode(L) + 'V' + str(s)
        rd = f'{FZH[f]}{posread(L)}{"唈" if verb == "唈" else "掩" if verb == "掩" else "打"}{ZH[s]}弦（左手擊弦發聲，今稱罨）'
        self.emit({'k': 'note', 'code': c, 'read': rd, 'p': [self.pitch(s, lo)], 'orig': verb, 'left': True,
                   'flag': None, 'note': '唐譜左手「打／唈／掩」：左指擊弦取聲，今作罨', 'tags': []})
        self.voice = (f, s)

    def place_add(self, f, L, s):
        for k in list(self.harm):
            del self.harm[k]
        self.geom(f, L)
        cur = self.stops.get(f)
        if cur and abs(cur['L'] - L) < 1e-9:
            if s not in cur['strings']:
                cur['strings'].append(s)
        else:
            self.stops[f] = {'L': L, 'strings': [s], 'at': self.gci}

    def pluck_off(self, f, s, kind, count=1):
        """掐起 / 帶起 / 推出: finger f leaves string s, sounding the remainder"""
        if s is None:
            s = self.voice[1] if self.voice else self.last_note
        if f in self.stops:
            self.lastpos[f] = self.stops[f]['L']
        self.stops.pop(f, None)
        lo = self.left_of(s)
        p = self.pitch(s, lo)
        if kind == 'c':
            c = (self.leftcode(lo) if lo[0] != 'san' else '0') + 'c'
            rd = f'{FZH[f]}掐{ZH[s]}弦起，餘音{self.leftread(lo)}'
            orig = '掐起'
        elif kind == 'dai':
            c = ':daiqi'
            rd = f'{FZH[f]}按{ZH[s]}弦帶起（唐譜作「末」），餘音{self.leftread(lo)}'
            orig = '末'
        else:
            c = 'tc'
            rd = f'{FZH[f]}拘{ZH[s]}弦起（左手，近於推出／帶起），餘音{self.leftread(lo)}'
            orig = '拘起'
        it = self.emit({'k': 'note', 'code': c, 'read': rd, 'p': [p], 'orig': orig, 'left': True,
                        'flag': None, 'note': None, 'tags': []})
        if count > 1:
            it['label_x'] = f'×{count}'
        if lo[0] == 'an':
            self.voice = (lo[1], s)
        else:
            self.voice = None

    # ---------- slides ----------
    def slide(self, f, target, kind='上', how='抑', approx=False):
        if f is None:
            f = self.voice[0] if self.voice else 'v'
        st = self.stops.get(f)
        if not st:
            raise Unparsed(f'slide without stop {f}')
        s = self.voice[1] if (self.voice and self.voice[0] == f and self.voice[1] in st['strings']) else st['strings'][0]
        L0 = st['L']
        L1 = target(s, L0)
        if L1 is None:
            raise Unparsed('target')
        st['L'] = L1
        key = 'shang' if L1 < L0 else 'xia'
        c = key + poscode(L1)
        dirc = "上" if key == "shang" else "下"
        rd = f'{how}至{posread(L1)}' if how[-1] in '上下' else f'{how}{dirc}至{posread(L1)}'
        p = cents_of(s, L=L1)
        self.emit({'k': 'mark', 'code': c, 'read': rd, 'p': [p], 'orig': how, 'approx': approx,
                   'slide': True, 'tags': []})
        self.voice = (f, s)

    # ---------- position parsing ----------
    def pos(self, t, s, cur=None):
        """returns (L, approx) for position text t on string s"""
        t = t.replace('當', '').replace('於', '').replace('至', '').replace('竪', '').strip()
        m = re.fullmatch(r'@([\d.]+)', t)
        if m:
            h = float(m.group(1))
            if h == int(h):
                return HUI[int(h)], False
            i = int(h); d = h - i
            return HUI[i] + d * (HUI[i+1] - HUI[i]), False
        if t in CNUM:
            return HUI[CNUM[t]], False
        m = re.fullmatch(f'({NUMRE})({NUMRE})間(稍近({NUMRE}))?', t)
        if m:
            a, b = CNUM[m.group(1)], CNUM[m.group(2)]
            lo, hi = min(a, b), max(a, b)
            w = 0.5
            if m.group(3):
                w = 0.67 if CNUM[m.group(4)] == hi else 0.33
            Lr = HUI[lo] + w * (HUI[hi] - HUI[lo])
            return snap(s, Lr), True
        m = re.fullmatch(f'({NUMRE})(上|下|外)(一寸|半寸|二寸|兩豆|豆|少)?許?', t)
        if m:
            h = CNUM[m.group(1)]; d = m.group(2); amt = m.group(3) or '少'
            L = HUI[h]
            if amt in ('豆', '兩豆'):
                k = 1 if amt == '豆' else 2
                return semitone_from(s, L, k if d == '上' else -k), True
            dist = {'一寸': CUN, '半寸': CUN / 2, '二寸': 2 * CUN, '少': CUN / 2}[amt]
            Lr = L - dist if d == '上' else L + dist
            if Lr >= 0.999:
                Lr = 0.99
            Ls = snap(s, Lr)
            if abs(1200 * math.log2(L / Ls)) < 50:      # must move at least a semitone
                Ls = semitone_from(s, L, 1 if d == '上' else -1)
                if d != '上' and h == 13:
                    Ls = 8 / 9
            return Ls, True
        raise Unparsed(f'pos {t}')

    # ---------- clause dispatch ----------
    def clause(self, c):
        c0 = c
        if c.startswith('@'):
            return self.cmd(c[1:])
        m = re.fullmatch(r'《(.*)》', c)
        if m:
            self.anno('《' + m.group(1) + '》')
            return
        c = c.replace('（', '').replace('）', '')
        left = False
        if c.startswith('左'):
            left = True
            c = c[1:]
        if c in ('一句', ''):
            return
        if c in ('取聲', '取餘聲', '應', '住', '煞', '煞聲', '大息', '拍之'):
            if c == '大息':
                return self.emit({'k': 'text', 'left': '', 'label': '大息', 'str': '', 'read': '大息（長停）', 'p': [], 'struct': True})
            if c == '拍之':
                return self.emit({'k': 'text', 'left': '', 'label': '拍', 'str': '', 'read': '拍之（一段終了，拍弦止聲）', 'p': [], 'struct': True})
            return self.anno(c)
        if c == '小息':
            return self.emit({'k': 'mark', 'code': ':shaoxi', 'read': '小息（少停）', 'p': [], 'orig': '小息', 'tags': []})
        # no-ops
        if '不動' in c:
            fresh = not any(x['k'] in ('note', 'text') for x in self.items)
            for fw, fk in FING.items():
                if fw in c or (fw == '大指' and c.startswith('覆')) or (fw == '無名' and c.startswith('仰')):
                    if fk in self.stops:
                        self.stops[fk]['at'] = self.gci
                        self.stops[fk]['pinned'] = True
                    elif fresh and fk not in self.harm:
                        if fk in self.stale_stops:
                            self.stops[fk] = self.stale_stops[fk]
                            self.stops[fk]['at'] = self.gci; self.stops[fk]['pinned'] = True
                        elif fk in self.stale_harm:
                            self.harm[fk] = self.stale_harm[fk]; self.last_harm = fk
            if c.startswith('汎不動') and not self.harm and fresh:
                self.harm.update(self.stale_harm)
        if re.fullmatch(r'(大指|無名|中指|食指)?(仍|案|皆)?(不動|案不動)|汎不動|仰汎不動|覆汎不動|大指汎不動|大指、無名不動|無名、中指皆不動|無名仍不動|無名不動|無名案不動', c):
            return
        m = re.fullmatch(r'舉(大指|無名|中指)', c)
        if m:
            f = FING[m.group(1)]
            self.stops.pop(f, None); self.harm.pop(f, None)
            return
        # --- harmonics ---
        m = re.fullmatch(r'(?:即|仍|又|還|申中指|大指|無名|食指|中指)*(覆|仰)汎(' + NUMRE + r')(不動)?', c)
        if m:
            f = 'v' if m.group(1) == '覆' else 's'
            if c.startswith('無名') or '申中指' in c:
                f = 's' if c.startswith('無名') else 'd'
            self.set_harm(f, CNUM[m.group(2)])
            return
        m = re.fullmatch(r'(?:即|仍|又|還|申|移)*(大指|食指|中指|無名)(?:仍|還|移|即)?汎(' + NUMRE + r')', c)
        if m:
            f = FING[m.group(1)]
            self.set_harm(f, CNUM[m.group(2)])
            return
        m = re.fullmatch(r'(?:無名、大指)?互汎(' + NUMRE + r')、(' + NUMRE + r')', c)
        if m:
            a, b = CNUM[m.group(1)], CNUM[m.group(2)]
            self.set_harm('v', min(a, b))
            self.harm['s'] = max(a, b)          # 名指在左（徽數大），大指在右
            self.harm_seq = ['s', 'v']; self.last_harm = 'v'
            return
        m = re.fullmatch(r'食指、大指(?:具|移)?汎(' + NUMRE + r')|(?:又|亦)?移汎(' + NUMRE + r')', c)
        if m:
            h = CNUM[m.group(1) or m.group(2)]
            self.set_harm('f', h); self.harm['v'] = h; self.last_harm = 'v'
            return
        # --- left strike / placements ---
        m = re.fullmatch(r'(?P<pre>(?:附絃下|附絃上|下|上|移|申|屈|還|便|仍|即|又|亦|縮|獨|唯|并|稍|徐|急|疾|縱容下)*)'
                         r'(?P<f>大指|食指|中指|無名)(?P<pre2>(?:附絃下|附絃上|還|便|仍|即|又|亦|縮|獨|唯|并|稍|移)*)'
                         r'(?P<pos>.*?)(?P<mid>亦|同|唯|仍)?(?P<v>案|唈|掩|打)(?P<s>[宮商角徵羽文武徽]+)'
                         r'(?P<rest>[以已]下(?:四絃|三絃|絃)?|絃)?(?P<nd>不動)?', c)
        if m and m.group('v') == '打' and not (m.group('f') == '大指' or left) :
            m = None
        if m and m.group('v') == '打' and m.group('f') == '大指' and not m.group('pos').strip():
            m = None
        if m:
            f = FING[m.group('f')]
            v = m.group('v')
            ss = strs_below(m.group('s'), m.group('rest') or '')
            pt = m.group('pos')
            if v == '打' and f != 'v' and not left:
                raise Unparsed('rh-like placement')
            if pt.strip() in ('', ):
                if f in self.stops:
                    L = self.stops[f]['L']; ap = False
                elif f in self.lastpos:
                    L = self.lastpos[f]; ap = False
                else:
                    raise Unparsed('placement w/o pos')
            else:
                L, ap = self.pos(pt, ss[0])
            if v == '案':
                self.place(f, L, ss, ap)
                if ap:
                    self.emit({'k': 'posnote', 'read': f'{FZH[f]}按{posread(L)}（原文「{pt}」，為推算值）'})
                return
            for s in ss:
                self.left_strike(f, L, s, v)
            return
        # --- slides ---
        if self.slide_clause(c):
            return
        # --- pluck-offs ---
        m = re.fullmatch(r'(?:大指)?(三)?掐([宮商角徵羽文武])?起', c)
        if m:
            s = STR[m.group(2)] if m.group(2) else None
            self.pluck_off('v', s, 'c', count=3 if m.group(1) else 1)
            return
        m = re.fullmatch(r'(?:急)?末([宮商角徵羽文武])?(?:起)?', c)
        if m:
            s = STR[m.group(1)] if m.group(1) else None
            f = self.voice[0] if self.voice else 'v'
            self.pluck_off(f, s, 'dai')
            return
        m = re.fullmatch(r'(?:左)?無名拘([宮商角徵羽文武])起', c)
        if m:
            self.pluck_off('s', STR[m.group(1)], 'tc')
            return
        # --- yin / nao ---
        if re.fullmatch(r'(大指)?(微)?吟(之)?', c):
            self.emit({'k': 'mark', 'code': 'yin', 'read': ('微吟' if '微' in c else '吟'), 'p': [], 'orig': '吟', 'tags': []})
            return
        # --- right hand ---
        m = re.fullmatch(r'(?P<pre>(?:即|便|仍|又|亦|乃|先|還|緩々|緩|徐々|徐|急|疾|節|散|兩|再)*)'
                         r'(?P<f>食指|中指|無名|大指|中指、無名|食指、中指|大指、中指)?'
                         r'(?P<pre2>(?:即|便|仍|又|亦|乃|緩々|緩|徐|急|疾|節|散|兩|再|三|逆|前後|齊)*)'
                         r'(?P<t>挑間拘|逆間拘|間拘|全扶|半扶|蠲|歷|擘|打璅|三璅|璅|齊撮|撮|前後齪|齊齪|齪|雙牽|牽|轉指|卻轉|發刺|拘半扶|打|挑|摘|彈|拘)'
                         r'(?P<s>[宮商角徵羽文武]*)(?P<post>過[宮商角徵羽文武]+)?', c)
        if m:
            pre = m.group('pre') + m.group('pre2')
            fw = m.group('f')
            f = FING.get(fw) if fw and '、' not in fw else None
            t = m.group('t')
            ss = strs(m.group('s'))
            if m.group('post'):
                ss = ss + strs(m.group('post'))
            if '前後' in pre and t == '齪':
                t = '前後齪'
            if '齊' in pre and t == '齪':
                t = '齊齪'
            if '逆' in pre and t == '間拘':
                t = '逆間拘'
            opn = '散' in pre
            tags = [w for w in ('緩', '徐', '急', '疾', '節', '兩', '再', '三') if w in pre]
            if t in ('璅', '打璅', '三璅'):
                if '三' in pre:
                    t = '三璅'
                return self.suo(t, ss, opn, tags)
            if not ss:
                if t in ('齪',):
                    return self.emit({'k': 'text', 'left': '', 'label': '齪', 'str': '？', 'read': '齪（原文未記弦名）',
                                      'p': [], 'orig': '齪', 'flag': '原文未記弦', 'tags': tags})
                raise Unparsed('rh no strings')
            if t == '挑間拘':
                self.rh('挑', ss[:1], 'f', opn, tags)
                return self.rh('間拘', ss[1:], None, opn, tags)
            if t == '蠲' and '兩' in pre:
                self.rh('蠲', ss, f, opn, tags)
                return self.rh('蠲', ss, f, opn, tags)
            return self.rh(t, ss, f, opn, tags)
        raise Unparsed('?')

    def suo(self, t, ss, opn, tags):
        s = ss[0] if ss else self.last_note
        lo = self.left_of(s, opn)
        c = self.leftcode(lo) + 'suo' + str(s)
        rd = f'{self.leftread(lo)}，{t}{ZH[s]}弦'
        p = self.pitch(s, lo)
        self.emit({'k': 'note', 'code': c, 'read': rd, 'p': [p, p, p] if t != '打璅' else [p, p, p, p],
                   'orig': t, 'tags': tags, 'seq': True, 'flag': None,
                   'note': '唐譜「璅」即鎖：一弦連作三聲（三璅）；打璅先打一聲，停，再作三璅'})
        if lo[0] == 'an':
            self.voice = (lo[1], s)
        self.last_note = s

    def slide_clause(self, c):
        """returns True if handled"""
        fmap = None
        m = re.match(r'^(?:即|仍|又|還|急|疾|徐々|徐|緩|兩節|隨蠲|隨璅|漸々)*(大指|無名|中指)?', c)
        f = FING.get(m.group(1)) if m and m.group(1) else None
        body = c[m.end():] if m else c
        body2 = re.sub(r'^(?:即|仍|又|還|急|疾|徐々|徐|緩々|緩|兩節|隨蠲|隨璅|隨蠲抑|漸々|附絃)+', '', body)
        how = '抑'
        if '蹙' in c or '蹴' in c:
            how = '蹙'
        if '曳' in c:
            how = '曳'
        if '臑' in c:
            how = '臑'
        if '退' in c:
            how = '退'
        # 曳無名上至十二
        m2 = re.fullmatch(r'(?:緩々|徐)?曳無名上至(' + NUMRE + ')', c) or re.fullmatch(r'無名徐曳上至(' + NUMRE + ')', c)
        if m2:
            h = CNUM[m2.group(1)]
            self.slide('s', lambda s, L: HUI[h], '上', '曳')
            return True
        m2 = re.fullmatch(r'(?:抑|蹙|蹴|曳|附絃|再臑)?(?:[宮商角徵羽文武])?(?:上|下)?至(' + NUMRE + ')(?:蹙)?', body2) \
            or re.fullmatch(r'(?:抑|蹙|蹴)(?:[宮商角徵羽文武])上至(' + NUMRE + ')', body2) \
            or re.fullmatch(r'抑上(' + NUMRE + ')', body2) \
            or re.fullmatch(r'(?:抑|蹙)上(?:大指)?至(' + NUMRE + ')', body2) \
            or re.fullmatch(r'再臑[宮商角徵羽文武]至(' + NUMRE + ')', body2)
        if m2:
            h = CNUM[m2.group(1)]
            if '臑' in c:
                self.emit({'k': 'mark', 'code': ':zainao', 'read': '再臑（唐譜「臑」，或為猱之前身）', 'p': [], 'orig': '再臑', 'tags': []})
            self.slide(f, lambda s, L: HUI[h], how=how)
            return True
        m2 = re.fullmatch(r'(?:抑|蹙|蹴)?(?:[宮商角徵羽文武])?上?(' + NUMRE + r'(?:上|下|外)(?:一寸|半寸|二寸|兩豆|豆|少)許?|' + NUMRE + NUMRE + r'間)', body2) \
            or re.fullmatch(r'(?:抑|蹙|蹴)(?:[宮商角徵羽文武])?上(' + NUMRE + r'上半寸)', body2) \
            or re.fullmatch(r'(?:抑|蹙)?(?:上)?(?:大指)?至(' + NUMRE + r'(?:上|下)(?:豆|少)許?)', body2) \
            or re.fullmatch(r'再臑上?(' + NUMRE + NUMRE + r'間)', body2)
        if m2:
            t = m2.group(1)
            if '臑' in c:
                self.emit({'k': 'mark', 'code': ':zainao', 'read': '再臑', 'p': [], 'orig': '再臑', 'tags': []})
            self.slide(f, lambda s, L: self.pos(t, s)[0], how=how, approx=True)
            return True
        m2 = re.fullmatch(r'(?:抑|蹙|蹴)?上(一寸|半寸|兩豆|豆)許?', body2) or re.fullmatch(r'(?:隨蠲)?上又(半寸)許', body2)
        if m2:
            amt = m2.group(1)
            def tg(s, L, amt=amt):
                if '豆' in amt:
                    return semitone_from(s, L, 2 if '兩' in amt else 1)
                d = CUN if amt == '一寸' else CUN / 2
                Ls = snap(s, L - d)
                if abs(1200 * math.log2(L / Ls)) < 50:
                    Ls = semitone_from(s, L, 1)
                return Ls
            self.slide(f, tg, how=how, approx=True)
            return True
        m2 = re.fullmatch(r'(?:抑)?上過(' + NUMRE + ')', body2)
        if m2:
            h = CNUM[m2.group(1)]
            self.slide(f, lambda s, L: semitone_from(s, HUI[h], 1), how=how, approx=True)
            return True
        m2 = re.fullmatch(r'(?:卻)?退(?:下)?(?:至)?(' + NUMRE + ')', body2)
        if m2:
            h = CNUM[m2.group(1)]
            self.slide(f, lambda s, L: HUI[h], how='退')
            return True
        m2 = re.fullmatch(r'向(' + NUMRE + ')再臑', body2)
        if m2:
            h = CNUM[m2.group(1)]
            self.emit({'k': 'mark', 'code': ':zainao', 'read': f'向{m2.group(1)}徽再臑', 'p': [], 'orig': '再臑', 'tags': []})
            return True
        if body2 in ('再臑',):
            self.emit({'k': 'mark', 'code': ':zainao', 'read': '再臑', 'p': [], 'orig': '再臑', 'tags': []})
            return True
        if re.fullmatch(r'(?:還)?上蹴', body2) or body2 == '蹴' or c == '還上蹴':
            raise Unparsed('handled by override')
        return False

    def cmd(self, c):
        k, _, arg = c.partition(':')
        if k == 'anno':
            return self.anno(arg)
        if k == 'text':
            label, _, st = arg.partition(':')
            return self.emit({'k': 'text', 'left': '', 'label': label, 'str': st, 'read': label, 'p': [], 'orig': label,
                              'flag': '原文此處的具體做法不明', 'tags': []})
        if k == 'flag':
            for it in reversed(self.items):
                if it['k'] in ('note', 'text', 'mark', 'posnote'):
                    if it.get('src') == self.ci:
                        it['flag'] = arg
                        return
                    break
            self.pending_flag = arg
            return
        if k == 'place':     # finger,hui,strings
            f, h, ss = arg.split(',')
            L, ap = self.pos('@' + h, STR[ss[0]])
            self.place(f, L, strs(ss))
            return
        if k == 'addplace':
            f, h, ss = arg.split(',')
            L, ap = self.pos('@' + h, STR[ss[0]])
            for s in strs(ss):
                self.place_add(f, L, s)
            return
        if k == 'harm':
            f, h = arg.split(',')
            self.set_harm(f, int(h))
            return
        if k == 'drop':      # finger,strings
            f, ss = arg.split(',')
            st = self.stops.get(f)
            if st:
                for s in strs(ss):
                    if s in st['strings']:
                        st['strings'].remove(s)
                if not st['strings']:
                    del self.stops[f]
            return
        if k == 'slideto':   # finger,hui[,how]
            parts = arg.split(',')
            f = parts[0] or None
            h = float(parts[1]); how = parts[2] if len(parts) > 2 else '抑'
            def tg(s, L, h=h):
                i = int(h); d = h - i
                return HUI[i] + d * (HUI[i+1] - HUI[i]) if d else HUI[i]
            return self.slide(f, tg, how=how)
        if k == 'slidesemi':  # finger,k,how
            parts = arg.split(',')
            f = parts[0] or None; kk = int(parts[1]); how = parts[2] if len(parts) > 2 else '抑'
            return self.slide(f, lambda s, L: semitone_from(s, L, kk), how=how, approx=True)
        if k == 'slidepos':  # finger,postext,how
            f, t, how = arg.split(',')
            return self.slide(f or None, lambda s, L, t=t: self.pos(t, s)[0], how=how, approx=True)
        if k == 'lstrike':   # finger,hui,string
            f, h, ss = arg.split(',')
            L, ap = self.pos('@' + h, STR[ss])
            return self.left_strike(f, L, STR[ss], '打')
        if k == 'rh':        # label:strings
            label, _, st = arg.partition(':')
            return self.rh(label, strs(st))
        if k == 'mark':
            code, _, rd = arg.rpartition(':')
            return self.emit({'k': 'mark', 'code': code, 'read': rd, 'p': [], 'orig': rd, 'tags': []})
        if k == 'voice':
            f, s = arg.split(',')
            self.voice = (f, STR[s])
            return
        if k == 'harmtext':  # 暗徽
            label, s = arg.split(',')
            s = STR[s]
            return self.emit({'k': 'text', 'left': 'fys', 'label': label, 'str': ZH[s], 'read': f'名指泛暗徽（徽外泛音），打{ZH[s]}弦',
                              'p': [None], 'orig': label, 'flag': '「暗徽，逸徽是也」：泛音位置不在徽上，確切位置不明', 'tags': []})
        raise Unparsed('cmd ' + c)


# ---------------- clause splitting with overrides ----------------
from overrides import OVR, PHRASE_OVR


def split_clauses(line):
    s = line.replace('『', '').replace('』', '')
    s = re.sub(r'【[^】]*】', '', s)
    s = s.replace('閒', '間')
    s = s.replace('（左）', '左')
    out = []; buf = ''; depth = 0
    for ch in s:
        if ch == '《':
            if buf.strip():
                out.append(buf.strip())
            buf = '《'; depth += 1; continue
        if ch == '》':
            depth -= 1; buf += '》'; out.append(buf.strip()); buf = ''; continue
        if depth == 0 and ch in '。，；':
            if buf.strip():
                out.append(buf.strip())
            buf = ''
        else:
            buf += ch
    if buf.strip():
        out.append(buf.strip())
    res = []
    for c in out:
        c = c.strip()
        c2 = c.replace('（', '').replace('）', '').strip() if not c.startswith('《') else c
        if c2 in ('', '。'):
            continue
        res.append(c2)
    return res


def run():
    secs = load()
    P = Parser()
    out = []
    bad = []
    for si, sec in enumerate(secs):
        P.reset()
        osec = {'name': sec['name'], 'phrases': []}
        for ph in sec['phrases']:
            key = f'{si+1}.{ph["n"]}'
            oph = {'key': key, 'n': ph['n'], 'lines': [], 'items': [], 'clauses': []}
            P.items = oph['items']
            for li, line in enumerate(ph['lines']):
                cl = split_clauses(line)
                oph['lines'].append({'text': line, 'start': len(oph['clauses'])})
                for c in cl:
                    ci = len(oph['clauses'])
                    oph['clauses'].append(c)
                    P.ci = ci
                    P.gci = getattr(P, 'gci', 0) + 1
                    reps = OVR.get((key, c), OVR.get(c, [c]))
                    if li > 0 and ci == oph['lines'][-1]['start']:
                        P.emit({'k': 'brk'})
                    for r in reps:
                        try:
                            P.clause(r)
                        except Unparsed as e:
                            bad.append((key, c, r, str(e)))
                            P.emit({'k': 'text', 'left': '', 'label': '？', 'str': '', 'read': f'未能轉寫：{r}',
                                    'p': [], 'flag': '轉寫程式未能處理此句', 'tags': []})
            P.end_phrase()
            osec['phrases'].append(oph)
        out.append(osec)
    return out, bad


if __name__ == '__main__':
    out, bad = run()
    json.dump(out, open(Path(__file__).resolve().parent / 'youlan.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    for b in bad:
        print(*b, sep=' | ')
    print(len(bad), 'unparsed', file=sys.stderr)
