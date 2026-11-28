"""English versions of the generated Chinese readings, notes, flags and annotations.
Every Chinese string the parser can produce must translate here; build.py fails otherwise."""
import re

ZN = {'一': 1, '二': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10,
      '十一': 11, '十二': 12, '十三': 13}
F_EN = {'大指': 'thumb', '食指': 'index finger', '中指': 'middle finger', '名指': 'ring finger'}
TECH_EN = {
    '抹': 'mǒ (index, inward)', '挑': 'tiāo (index, outward)', '勾': 'gōu (middle, inward)',
    '剔': 'tī (middle, outward)', '打': 'dǎ (ring, inward)', '摘': 'zhāi (ring, outward)',
    '托': 'tuō (thumb, outward)', '全扶': 'quán fú', '半扶': 'bàn fú', '歷': 'lì (sweep)',
    '蠲': 'juān', '間拘': 'jiàn jū', '逆間拘': 'nì jiàn jū', '牽': 'qiān', '雙牽': 'shuāng qiān',
    '緩全牽': 'huǎn quán qiān', '前後齪': 'qiánhòu chuò', '齊齪': 'qí chuò', '齪': 'chuò',
    '撮': 'cuō', '齊撮': 'qí cuō', '轉指': 'zhuǎn zhǐ', '卻轉': 'què zhuǎn', '發刺': 'fā cì',
    '彈': 'tán', '拘半扶': 'jū bàn fú', '三璅': 'sān suǒ', '打璅': 'dǎ suǒ',
}
TECH_RE = '|'.join(sorted(map(re.escape, TECH_EN), key=len, reverse=True))
NUMRE = r'(?:十三|十二|十一|十|[一二三四五六七八九])'
FRE = '(大指|食指|中指|名指)'
HOW_EN = {'抑': 'yì', '蹙': 'cù', '蹴': 'cù', '曳': 'yè', '臑': 'nào', '退': 'tuì', '兩節抑': 'yì, in two stages',
          '漸上': 'gradually', '附絃上': 'keeping contact with the string', '急下': 'quickly'}


def cap(s):
    return s[:1].upper() + s[1:]


def n(t):
    return ZN[t]


def pos_en(p):
    if p == '徽外':
        return 'beyond hui 13'
    m = re.fullmatch(f'({NUMRE})徽(?:({NUMRE})分|(半))?', p)
    if not m:
        raise KeyError('pos ' + p)
    h = n(m.group(1))
    if m.group(3):
        return f'hui {h}.5'
    if m.group(2):
        return f'hui {h}.{n(m.group(2))}'
    return f'hui {h}'


def strings_en(t):
    ns = [str(ZN[c]) for c in t]
    if len(ns) == 1:
        return 'string ' + ns[0]
    return 'strings ' + ', '.join(ns[:-1]) + ' and ' + ns[-1]


def left_en(t):
    if t == '散音':
        return 'open string'
    m = re.fullmatch(FRE + '按(.+)', t)
    if m:
        return f'{F_EN[m.group(1)]} stops {pos_en(m.group(2))}'
    m = re.fullmatch(FRE + f'泛({NUMRE})徽', t)
    if m:
        return f'{F_EN[m.group(1)]} harmonic at hui {n(m.group(2))}'
    raise KeyError('left ' + t)


def mix_en(t):
    parts = []
    for seg in t.split('；'):
        m = re.fullmatch(f'([一二三四五六七])弦(.+)', seg)
        if not m:
            raise KeyError('mix ' + seg)
        parts.append(f'string {ZN[m.group(1)]}: {left_en(m.group(2))}')
    return '; '.join(parts)


FIXED = {
    '吟': 'yín (vibrato)',
    '微吟': 'slight yín (vibrato)',
    '再臑': 'zài nào: nào twice',
    '再臑（唐譜「臑」，或為猱之前身）': 'zài nào: nào twice (the Tang nào may be the forerunner of náo)',
    '小息（少停）': 'xiǎo xī: a short pause',
    '大息（長停）': 'dà xī: a long pause',
    '拍之（一段終了，拍弦止聲）': 'pāi zhī: end of a section; the strings are damped',
    '名指泛暗徽（徽外泛音），打六弦': 'ring finger harmonic at an àn huī, a point off the studs; dǎ on string 6',
}


def read_en(t):
    if t in FIXED:
        return cap(FIXED[t])
    m = re.fullmatch(f'(.+?)，({TECH_RE})([一二三四五六七]+)弦(?:（(.+)）)?', t)
    if m:
        s = f'{left_en(m.group(1))}; {TECH_EN[m.group(2)]} on {strings_en(m.group(3))}'
        if m.group(4):
            s += f' ({mix_en(m.group(4))})'
        return cap(s)
    m = re.fullmatch(FRE + f'({NUMRE}徽(?:{NUMRE}分|半)?)(唈|掩|打)([一二三四五六七])弦（左手擊弦發聲，今稱罨）', t)
    if m:
        verb = {'唈': 'yì', '掩': 'yǎn', '打': 'dǎ'}[m.group(3)]
        return cap(f'{F_EN[m.group(1)]} strikes string {ZN[m.group(4)]} at {pos_en(m.group(2))} '
                   f'({verb}: a left-hand sound, today yǎn)')
    m = re.fullmatch(FRE + '掐([一二三四五六七])弦起，餘音(.+)', t)
    if m:
        return cap(f'{F_EN[m.group(1)]} plucks string {ZN[m.group(2)]} as it lifts off (qiā qǐ); '
                   f'what sounds: {left_en(m.group(3))}')
    m = re.fullmatch(FRE + '按([一二三四五六七])弦帶起（唐譜作「末」），餘音(.+)', t)
    if m:
        return cap(f'{F_EN[m.group(1)]} lifts off string {ZN[m.group(2)]}, plucking it (dài qǐ; the Tang text says mò); '
                   f'what sounds: {left_en(m.group(3))}')
    m = re.fullmatch(FRE + '拘([一二三四五六七])弦起（左手，近於推出／帶起），餘音(.+)', t)
    if m:
        return cap(f'{F_EN[m.group(1)]} hooks string {ZN[m.group(2)]} as it leaves (left hand; close to the later '
                   f'tuī chū or dài qǐ); what sounds: {left_en(m.group(3))}')
    m = re.fullmatch(f'(抑|蹙|蹴|曳|臑|退|兩節抑|漸上|附絃上|急下)(上|下)?至(.+)', t)
    if m:
        how = m.group(1)
        d = m.group(2) or ('上' if how[-1] == '上' else '下')
        return cap(f'slide {"up" if d == "上" else "down"} to {pos_en(m.group(3))} ({HOW_EN[how]})')
    m = re.fullmatch(f'向({NUMRE})徽再臑', t)
    if m:
        return cap(f'zài nào, moving toward hui {n(m.group(1))}')
    m = re.fullmatch(FRE + '按(.+?)（原文「(.+)」，為推算值）', t)
    if m:
        return cap(f'{F_EN[m.group(1)]} stops {pos_en(m.group(2))} (the source says {m.group(3)}; position estimated)')
    raise KeyError('read ' + t)


NOTES = {
    '唐譜「打」泛指向內彈入；食指向內今稱抹':
        'The Tang dǎ means any inward stroke; with the index finger it is today’s mǒ.',
    '唐譜「打」泛指向內彈入；中指向內今稱勾':
        'The Tang dǎ means any inward stroke; with the middle finger it is today’s gōu.',
    '唐譜「擘」為大指向外彈出，即今之「托」，故寫作托':
        'The Tang bò is the thumb plucking outward, which is today’s tuō; so it is written as tuō.',
    '唐譜左手「打／唈／掩」：左指擊弦取聲，今作罨':
        'Left-hand dǎ, yì or yǎn in the Tang text: a left finger strikes the string to sound it; today written yǎn.',
    '唐譜「璅」即鎖：一弦連作三聲（三璅）；打璅先打一聲，停，再作三璅':
        'The Tang suǒ is today’s suǒ: three sounds on one string (sān suǒ); dǎ suǒ strikes once, pauses, then plays sān suǒ.',
    '中指向外，今稱剔': 'Middle finger outward: today’s tī.',
}
for f, zh, en in (('勾', '勾', 'gōu'), ('抹', '抹', 'mǒ'), ('打', '打', 'dǎ')):
    NOTES['唐譜右手「拘」：陳仲儒、烏絲欄皆釋作「右指拘一絃向上」，與挑同言「向上」，方向待考；此處暫依 Thompson 作向內，依所用手指寫作' + zh] = (
        'The Tang right-hand jū: both Chen Zhongru and the Wusilan define it as “a right finger hooks one string upward”, '
        'the same “upward” as tiāo, so its direction is uncertain. Here it is taken as inward, following Thompson, '
        f'and written by finger as {en}.')

FLAGS = {
    '原文「⼎卞半寸許」字形難辨；依 Thompson 讀作「八上半寸許」，推算約七徽六分':
        'The source graphs 「⼎卞半寸許」 are hard to make out. Read with Thompson as 八上半寸許, “about half a cun above hui 8”, estimated at hui 7.6.',
    '「与拘俱下」：右手拘弦的同時左中指急下':
        '与拘俱下: the left middle finger slides down quickly at the same moment as the right hand hooks the string.',
    '「兩半扶、挾挑」依第一段第一句前文「半扶宮商、挑商、又半扶宮商」的樣式展開':
        '“Two bàn fú with a tiāo between” is expanded after the pattern earlier in section 1, phrase 1: bàn fú on strings 1–2, tiāo on 2, bàn fú on 1–2 again.',
    '「食指節過徵」：卻轉之末食指挑過徵弦（參烏絲欄「卻轉」條），暫寫作挑':
        '食指節過徵: at the end of què zhuǎn the index flicks past string 4 (see the Wusilan entry on què zhuǎn); provisionally written as tiāo.',
    '原文只作「齪」，未記弦名；依烏絲欄「打挑間句摘歷齪擘聲」條（摘角…歷武文，即前後齪角文）類推':
        'The source writes only chuò, without strings. They are inferred from the Wusilan formula entry 打挑間句摘歷齪擘聲, where zhāi on a string and lì over 7–6 are followed by chuò on that string and string 6.',
    '「歷、擘武文」：依烏絲欄「歷擗」條（頭指歷武文，大母仍相逐擗武）讀':
        '歷、擘武文 is read after the Wusilan entry lì bò: the index sweeps strings 7–6, and the thumb follows with bò on 7.',
    '「全牽」未見烏絲欄解說，具體做法不明':
        'Quán qiān is not explained in the Wusilan; how it was played is unknown.',
    '「對案」：中指對着無名指（十一徽）按宮弦':
        '對案: the middle finger stops string 1 opposite the ring finger, at hui 11.',
    '「即作前…聲」：依第八句後半的樣式展開；擘、齪的弦名為類推':
        '即作前…聲 (“play the earlier sounds”) is expanded after the second half of phrase 8; the strings for bò and chuò are inferred.',
    '原文「食指、中指挑、牽文武」，弦的分配為推測':
        'Source: 食指、中指挑、牽文武. Which string goes with which stroke is a guess.',
    '「於羽徵角作挑間拘、轉指聲」：弦的分配依烏絲欄「挑間挑應轉指…」條推測':
        '於羽徵角作挑間拘、轉指聲: the strings are assigned after the Wusilan formula entry beginning 挑間挑應轉指.',
    '「挑閒拘（羽徵）」：括號內弦名為整理者所補，挑弦依下文作文':
        '挑閒拘（羽徵）: the string names in brackets were supplied by the editor; the tiāo string follows the next clause (string 6).',
    '「於文武羽半扶，疾間拘聲」：弦的分配為推測':
        '於文武羽半扶，疾間拘聲: which strings go with which stroke is a guess.',
    '「於徵角羽作疾間拘、半扶聲」：弦的分配為推測':
        '於徵角羽作疾間拘、半扶聲: which strings go with which stroke is a guess.',
    '「於文武羽作半扶、疾間拘聲」：弦的分配為推測':
        '於文武羽作半扶、疾間拘聲: which strings go with which stroke is a guess.',
    '「暗徽，逸徽是也」：泛音位置不在徽上，確切位置不明':
        '暗徽，逸徽是也: the harmonic is not at a stud, and its exact position is unknown.',
    '原文「歷（武）至徽」，「徽」當作「徵」：自武弦歷至徵弦，共四弦':
        'Source: 歷（武）至徽, where 徽 should be 徵: a sweep from string 7 to string 4, four strings in all.',
    '依第三段第一句「於羽徵角作挑間拘、轉指聲」展開':
        'Expanded after section 3, phrase 1: 於羽徵角作挑間拘、轉指聲.',
    '「對汎」：食指對着大指（七徽）泛宮弦':
        '對汎: the index takes a harmonic on string 1 opposite the thumb, at hui 7.',
    '原文未記弦': 'The source names no string.',
    '轉寫程式未能處理此句': 'The converter could not handle this clause.',
    '原文此處的具體做法不明': 'What the source means here is unclear.',
}
for zh, en in (('名指', 'ring finger'), ('食指', 'index finger'), ('中指', 'middle finger')):
    FLAGS[f'原文未說明右手用哪一指，暫依上文作{zh}'] = (
        f'The source does not say which right-hand finger plays this; the {en} is assumed from the context.')

ANNOS = {
    '五度蠲之（共蠲五次，大指隨之漸上）': '五度蠲之: juān five times while the thumb moves gradually up',
    '大指與挑俱掩（原文作「案」，Thompson 校作「掩四五間」）':
        'The thumb strikes (yǎn) together with the tiāo (the source has 案; Thompson emends it to 掩四五間)',
    '無名從第七徽作勢': '無名從第七作勢: the ring finger takes its position from hui 7',
}


def flag_en(t):
    if t in FLAGS:
        return FLAGS[t]
    raise KeyError('flag ' + t)


def note_en(t):
    if t in NOTES:
        return NOTES[t]
    raise KeyError('note ' + t)


def anno_en(t):
    return ANNOS.get(t, t)
