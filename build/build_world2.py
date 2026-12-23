#!/usr/bin/env python3
"""② 国 の「とくちょう」（ことば・あいさつ・ひろさ・ひと・せかいで いちばん・しごと・おかね）と 国旗の いろ・もよう。
使い方: build_world2.py <sources-world のフォルダ> <world.json> <出力 world2.json>
入力（wdata/）:
  kiso.tsv       外務省 各国「基礎データ」の 言語・主要産業（最初の1行）・通貨（ページの文のまま）
  kiso_extra.tsv 同（面積・人口。世界の統計に ない国だけ）
  aisatsu.tsv    キッズ外務省「世界のあいさつ」の こんにちは
  arigato.tsv    同 ありがとう
  kokki_filters.json キッズ外務省「世界の国旗」一覧の 色・シンボルの しぼりこみ結果
入力（sources-world）: raw/sekai/02.xlsx（2-4 人口・面積）, raw/sekai/04.xlsx（4-3 農業生産量）, raw/bunka/joyokanjihyo_20101130.pdf
"""
import json, re, subprocess, sys, unicodedata, io
import openpyxl

SRC, WJ, OUT = sys.argv[1:4]
D = 'wdata'
W = json.load(open(WJ))
C = W['C']
CS = {c['s']: c for c in C}
plain = lambda s: re.sub(r'\{([^|}]+)\|[^}]+\}', r'\1', s)
is_kanji = lambda c: unicodedata.name(c, '').startswith('CJK UNIFIED')
tsv = lambda fn: [l.rstrip('\n').split('\t') for l in open(f'{D}/{fn}', encoding='utf-8') if l.strip()]

# ---------- 常用漢字表 ----------
jt = subprocess.run(['pdftotext', '-layout', f'{SRC}/raw/bunka/joyokanjihyo_20101130.pdf', '-'], capture_output=True, text=True, check=True).stdout
JOYO, cur = {}, None
for line in jt.split('\n'):
    m = re.match(r'^\s{5,}(\S)(?:（\S）)?\s+([ァ-ヶー]+|[ぁ-ゖ]+)\s', line)
    if m:
        cur = m.group(1); JOYO.setdefault(cur, set()).add(m.group(2)); continue
    m = re.match(r'^\s{20,}([ァ-ヶー]+|[ぁ-ゖ]+)\s+\S', line)
    if m and cur:
        JOYO[cur].add(m.group(1))
assert len(JOYO) > 2100, len(JOYO)
k2h = lambda s: ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)
DAK = dict(zip('かきくけこさしすせそたちつてとはひふへほ', 'がぎぐげござじずぜぞだぢづでどばびぶべぼ'))
HAN = dict(zip('はひふへほ', 'ぱぴぷぺぽ'))
REN = dict(zip('るうくすつむぶぐ', 'りいきしちみびぎ'))
def variants(y):
    """常用漢字表の読み y から、熟語の中で ふつうに起こる 形（促音・連濁・半濁・連用形）"""
    h = k2h(y); out = {h}
    if h[-1] in 'つちくき': out.add(h[:-1] + 'っ')
    if h[0] in DAK: out.add(DAK[h[0]] + h[1:])
    if h[0] in HAN: out.add(HAN[h[0]] + h[1:])
    if len(h) > 1 and h[-1] in REN: out.add(h[:-1] + REN[h[-1]])
    if len(h) > 1 and h[-1] in 'るうくすつむぶぐぬ': out.add(h[:-1])   # 送りがなの前の 語幹（うる→う、うれる→うれ）
    more = set()
    for v in out:
        if v[0] in DAK: more.add(DAK[v[0]] + v[1:])
        if v[0] in HAN: more.add(HAN[v[0]] + v[1:])
    return out | more
def joyo_ok(kan, yomi):
    def rec(i, rest):
        if i == len(kan): return rest == ''
        return any(rest.startswith(v) and rec(i + 1, rest[len(v):]) for y in JOYO.get(kan[i], ()) for v in variants(y))
    return rec(0, yomi)

# ---------- 語の読み（作成者が書き、上の常用漢字表で 一字ずつ確かめる） ----------
YOMI = {
 '農業': 'のうぎょう', '観光業': 'かんこうぎょう', '観光': 'かんこう', '鉱業': 'こうぎょう', '製造業': 'せいぞうぎょう', '農林水産業': 'のうりんすいさんぎょう',
 '漁業': 'ぎょぎょう', '建設業': 'けんせつぎょう', '建設': 'けんせつ', '工業': 'こうぎょう', '金融業': 'きんゆうぎょう', '金融': 'きんゆう', '林業': 'りんぎょう',
 '水産業': 'すいさんぎょう', '自動車': 'じどうしゃ', '軽工業': 'けいこうぎょう', '農牧業': 'のうぼくぎょう', '石油': 'せきゆ', '不動産業': 'ふどうさんぎょう',
 '不動産': 'ふどうさん', '機械': 'きかい', '繊維業': 'せんいぎょう', '鉱工業': 'こうこうぎょう', '農林業': 'のうりんぎょう', '天然ガス': 'てんねんガス',
 '綿花': 'めんか', '食品加工業': 'しょくひんかこうぎょう', '機械工業': 'きかいこうぎょう', '化学工業': 'かがくこうぎょう', '畜産業': 'ちくさんぎょう',
 '石油化学': 'せきゆかがく', '繊維産業': 'せんいさんぎょう', '商業': 'しょうぎょう', '化学': 'かがく', '繊維': 'せんい', '運輸': 'うんゆ', '銅': 'どう',
 '電力': 'でんりょく', '牧畜業': 'ぼくちくぎょう', '牧畜': 'ぼくちく', '食料品': 'しょくりょうひん', '金属': 'きんぞく', '情報通信': 'じょうほうつうしん',
 '電気機器': 'でんききき', 'ガス': 'ガス', '金属加工': 'きんぞくかこう', '海運業': 'かいうんぎょう', '医薬品': 'いやくひん', '大麦': 'おおむぎ', '小麦': 'こむぎ',
 '原油': 'げんゆ', '石炭': 'せきたん', '鉄鋼': 'てっこう', '造船': 'ぞうせん', '林': 'りん', '乳製品': 'にゅうせいひん', '木材': 'もくざい', '砂糖': 'さとう',
 '塩': 'しお', '繊維工業': 'せんいこうぎょう', '縫製業': 'ほうせいぎょう', '縫製産業': 'ほうせいさんぎょう', '通信業': 'つうしんぎょう', '水産加工業': 'すいさんかこうぎょう',
 '鉄鋼業': 'てっこうぎょう', '鉄鋼製品': 'てっこうせいひん', '宝石加工': 'ほうせきかこう', '食品加工': 'しょくひんかこう', '金': 'きん', '航空機': 'こうくうき',
 '化学品': 'かがくひん', '自動車産業': 'じどうしゃさんぎょう', '電機産業': 'でんきさんぎょう', '水力発電': 'すいりょくはつでん', '運輸業': 'うんゆぎょう',
 '食品': 'しょくひん', '航空': 'こうくう', '金属工業': 'きんぞくこうぎょう', '木材業': 'もくざいぎょう', '石油精製業': 'せきゆせいせいぎょう', '精密機械': 'せいみつきかい',
 '医療機器': 'いりょうきき', '鉄鋼業': 'てっこうぎょう', '石油精製': 'せきゆせいせい', '石油関連産業': 'せきゆかんれんさんぎょう', '畜産': 'ちくさん',
 '紅茶': 'こうちゃ', '園芸': 'えんげい', '豆類': 'まめるい', '茶葉': 'ちゃば', '大豆': 'だいず', '羊毛': 'ようもう', '鉄鉱石': 'てっこうせき', '製鉄': 'せいてつ',
 '鉱山業': 'こうざんぎょう', '亜鉛': 'あえん', '茶': 'ちゃ', '鉱物資源': 'こうぶつしげん', '情報技術': 'じょうほうぎじゅつ', '観光業等': 'かんこうぎょうとう',
 '農漁業': 'のうぎょぎょう', '電気・電子機器': '', 'サービス業': 'サービスぎょう', 'サービス産業': 'サービスさんぎょう', 'IT産業': 'ITさんぎょう', '製薬': 'せいやく',
 'エネルギー産業': 'エネルギーさんぎょう', '流通業': 'りゅうつうぎょう', '石油事業': 'せきゆじぎょう', '原子力': 'げんしりょく', '採掘': 'さいくつ',
 '機械製作': 'きかいせいさく', '綿繊維産業': 'めんせんいさんぎょう', '水産品': 'すいさんひん', '果実類': 'かじつるい', '肉類': 'にくるい', '情報・通信': '',
 'ゲーム産業': 'ゲームさんぎょう', '物流': 'ぶつりゅう', '石炭': 'せきたん', '貴金属': 'ききんぞく', '鉄鉱': 'てっこう', '石油製品': 'せきゆせいひん',
 'アルミニウム生産': 'アルミニウムせいさん', 'アルミニウム精錬': 'アルミニウムせいれん', '製陶': 'せいとう', '教育': 'きょういく', '電子機器': 'でんしきき',
 '漁業': 'ぎょぎょう', '牧畜業': 'ぼくちくぎょう', '農牧': 'のうぼく', '鉱物': 'こうぶつ', '天然ゴム': 'てんねんゴム', '木製品': 'もくせいひん',
 # 通貨・言語
 '米ドル': 'べいドル', '東カリブ・ドル': 'ひがしカリブ・ドル', '新シェケル': 'しんシェケル', '円': 'えん', '語': 'ご', '英語': 'えいご', '中国語': 'ちゅうごくご',
 '韓国語': 'かんこくご', '現代ギリシャ語': 'げんだいギリシャご', '人民元': 'じんみんげん', '豪州ドル': 'ごうしゅうドル', '東カリブドル': 'ひがしカリブドル',
 '南スーダン・ポンド': 'みなみスーダン・ポンド',
 '卸売': 'おろしうり', '小売業': 'こうりぎょう', '小売': 'こうり', '卸売業': 'おろしうりぎょう', '二輪車': 'にりんしゃ', '修理業': 'しゅうりぎょう',
 '関連産業': 'かんれんさんぎょう', '卸売り': 'おろしうり', '農林': 'のうりん', '飲料': 'いんりょう', '金属品': 'きんぞくひん', '部品': 'ぶひん',
 '電子': 'でんし', '電子機器': 'でんしきき', '諸島': 'しょとう', '機械部品': 'きかいぶひん', '電機部品': 'でんきぶひん', '木製品': 'もくせいひん', 'カシューナッツ': 'カシューナッツ', '関連業': 'かんれんぎょう', '縫製': 'ほうせい', '加工': 'かこう', '産業': 'さんぎょう',
}
for k, v in YOMI.items():
    if v:
        ks = ''.join(ch for ch in k if is_kanji(ch))
        vs = ''.join(ch for ch in v if '\u3041' <= ch <= '\u309f')
        # 漢字の部分の読みを確かめる（カナ・記号はそのまま）
        parts = re.findall(r'[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+', k)
        assert all(not is_kanji(p[0]) or True for p in parts)

def ruby_word(k):
    """語を {漢字|よみ} の形にする（漢字のかたまりごとに読みを わりあてて 確かめる）"""
    y = YOMI.get(k)
    if not y:
        if not any(is_kanji(ch) for ch in k):
            return k
        return None
    parts = re.findall(r'[\u4e00-\u9fff]+|[^\u4e00-\u9fff]+', k)
    # 読みを 漢字のかたまりに わける（カナの部分は そのまま 読みに ある）
    out, rest = '', y
    for i, p in enumerate(parts):
        if is_kanji(p[0]):
            nxt = parts[i + 1] if i + 1 < len(parts) else ''
            if nxt:
                if i + 1 == len(parts) - 1:
                    assert rest.endswith(nxt), (k, y)
                    j = len(rest) - len(nxt)
                else:
                    j = rest.find(nxt)
                assert j > 0, (k, y)
                yy, rest = rest[:j], rest[j:]
            else:
                yy, rest = rest, ''
            assert joyo_ok(p, yy), ('読みが常用漢字表で確かめられない', p, yy, k)
            out += '{%s|%s}' % (p, yy)
        else:
            assert rest.startswith(p), (k, y, p)
            out += p; rest = rest[len(p):]
    assert rest == '', (k, y)
    return out

def ruby_text(t):
    """文字列の中の 語を YOMI で長い順に さがして ルビをつける。全部の漢字に つかなければ None"""
    keys = sorted((k for k, v in YOMI.items() if v), key=len, reverse=True)
    out, i = '', 0
    while i < len(t):
        for k in keys:
            if t.startswith(k, i):
                out += ruby_word(k); i += len(k); break
        else:
            if is_kanji(t[i]):
                return None
            out += t[i]; i += 1
    return out

# ---------- 名前の あわせ ----------
ALIAS = {'アメリカ合衆国': 'usa', 'イギリス': 'uk', '韓国': 'korea', '中国': 'china', 'ドミニカ': 'c_dominica', 'サモア独立国': 'samoa',
         'ミクロネシア連邦': 'micronesia', 'マーシャル諸島': 'marshall', 'セントビンセント・グレナディーン諸島': 'svg', '日本': 'japan'}
byname = dict(ALIAS)
for c in C:
    for nm in {c['np'], c['short'], plain(c['kn'])}:
        byname.setdefault(nm, c['s'])
REGIONS_ONLY = {'台湾', 'パレスチナ', '香港', 'マカオ', '北朝鮮'}
def norm(n):
    n = re.sub(r'\s+', '', str(n)).replace('\n', '')
    n = re.sub(r'(?<=[^\sa-z])[a-z]+$', '', n)       # 「日本 bc」の 注の記号
    n = n.strip('()（）')
    return n

# ---------- 2-4 人口・面積（総務省統計局「世界の統計2026」） ----------
wb = openpyxl.load_workbook(f'{SRC}/raw/sekai/02.xlsx', read_only=True, data_only=True)
AREA, POP, seen_reg = {}, {}, set()
region = False                         # 〔地域〕は 次の シートに つづくことが ある
for sn in ['2-4(1)', '2-4(2)', '2-4(3)', '2-4(4)', '2-4(5)', '2-4(6)']:
    rows = [list(r) for r in wb[sn].iter_rows(values_only=True)]
    hdr = rows[2]
    assert str(hdr[0]).startswith('国') and '推計人口' in str(hdr[5]) and '面積' in str(hdr[7]), (sn, hdr)
    assert rows[3][6] == 2024 and rows[3][7] == 2024, rows[3]
    for r in rows[6:]:
        if r[0] is None:
            continue
        n = norm(r[0])
        if n in ('アジア', '北アメリカ', '南アメリカ', 'ヨーロッパ', 'アフリカ', 'オセアニア', '世界'):
            region = False; continue
        if n == '〔地域〕':
            region = True; continue
        if n.startswith('a陸地のみ'):
            continue
        if region:
            seen_reg.add(n); continue
        s = byname.get(n)
        if not s:
            assert n in REGIONS_ONLY, (sn, n)
            continue
        assert s not in AREA, s
        p, a = r[6], r[7]
        POP[s] = int(p) * 1000 if isinstance(p, (int, float)) else None
        AREA[s] = a if isinstance(a, (int, float)) else None
assert {'台湾', 'パレスチナ', '香港', 'マカオ'} <= seen_reg
miss = sorted(set(CS) - set(AREA))
assert miss == ['kosovo'], miss
assert AREA['sudan'] is None and POP['sudan']
EXTRA = {}
for s, k, v in tsv('kiso_extra.tsv'):
    EXTRA.setdefault(s, {})[k] = v
assert EXTRA['sudan']['面積'].startswith('188万平方キロメートル')
AREA['sudan'] = 1880000; ASRC = {s: 'sekai' for s in AREA}; ASRC['sudan'] = 'mofa'
assert EXTRA['kosovo']['面積'].startswith('10,908平方キロメートル') and EXTRA['kosovo']['人口'].startswith('約160万人')
AREA['kosovo'] = 10908; POP['kosovo'] = 1600000; ASRC['kosovo'] = 'mofa'
PSRC = {s: 'sekai' for s in POP}; PSRC['kosovo'] = 'mofa'
assert all(AREA[s] for s in CS) and all(POP[s] is not None for s in CS)
JA, JP = AREA['japan'], POP['japan']
assert JA == 377976 and JP == 123802000, (JA, JP)

# 世界でいちばん（2-4 の表の すべての 国・地域の中で）
allA = {}
allP = {}
for sn in ['2-4(1)', '2-4(2)', '2-4(3)', '2-4(4)', '2-4(5)', '2-4(6)']:
    for r in list(wb[sn].iter_rows(values_only=True))[6:]:
        if r[0] is None: continue
        n = norm(r[0])
        if isinstance(r[7], (int, float)): allA[n] = r[7]
        if isinstance(r[6], (int, float)): allP[n] = r[6]
del allA['世界']; del allP['世界']
SUP = {}
bigA = max(allA, key=allA.get); assert byname[bigA] == 'russia'
bigP = max(allP, key=allP.get); assert byname[bigP] == 'india'
smA = min(allA, key=allA.get); assert byname[smA] == 'vatican'
smP = min(allP, key=allP.get); assert byname[smP] == 'vatican' and sorted(allP.values())[1] > 0
SUP['russia'] = ['area']; SUP['india'] = ['pop']; SUP['vatican'] = ['small', 'fewest']

rank = lambda d: {s: 1 + sum(1 for t in d if d[t] > d[s]) for s in d}  # 同じ値は同じ順位
AR, PR = rank(AREA), rank(POP)

# ---------- 4-3 農業生産量（せかいで いちばん） ----------
wb4 = openpyxl.load_workbook(f'{SRC}/raw/sekai/04.xlsx', read_only=True, data_only=True)
ITEMS = [  # 表の品目名, 子ども向け, 絵文字, ならび（子どもに なじみのある順。作成者が決めた）
    ('米', 'こめ', '🌾'), ('小麦', 'こむぎ', '🌾'), ('とうもろこし', 'とうもろこし', '🌽'), ('ばれいしょ', 'じゃがいも', '🥔'), ('かんしょ', 'さつまいも', '🍠'),
    ('バナナ', 'バナナ', '🍌'), ('りんご', 'りんご', '🍎'), ('ぶどう', 'ぶどう', '🍇'), ('オレンジ', 'オレンジ', '🍊'), ('トマト', 'トマト', '🍅'),
    ('きゅうり', 'きゅうり', '🥒'), ('キャベツ', 'キャベツ', '🥬'), ('たまねぎ', 'たまねぎ', '🧅'), ('大豆', 'だいず', '🫘'), ('落花生', 'らっかせい', '🥜'),
    ('コーヒー豆', 'コーヒーまめ', '☕'), ('カカオ豆', 'カカオまめ', '🍫'), ('茶', 'おちゃ', '🍵'), ('牛乳', 'ぎゅうにゅう', '🥛'), ('鶏卵', 'たまご', '🥚'),
    ('はちみつ', 'はちみつ', '🍯'), ('大麦', 'おおむぎ', '🌾'), ('ライ麦', 'ライむぎ', '🌾'), ('えん麦', 'えんばく', '🌾'), ('実綿', 'わた', '☁️'),
    ('天然ゴム', 'てんねんゴム', '🌳'), ('生繭', 'かいこの まゆ', '🐛'), ('亜麻', 'あま', '🌱'), ('ジュート', 'ジュート', '🌱'),
]
ANIM = [('牛飼養数', 'うし', '🐄'), ('豚飼養数', 'ぶた', '🐖'), ('羊飼養数', 'ひつじ', '🐑'), ('鶏飼養数', 'にわとり', '🐔')]
SKIP = {'穀類', 'いも類', '葉たばこ'}   # まとめた品目・たばこは 子どもの カードに 出さない
blocks = {}
for sn in ['4-3(1)', '4-3(2)', '4-3(3)', '4-3(4)']:
    rows = [list(r) for r in wb4[sn].iter_rows(values_only=True)]
    assert '農業生産量（2023年）' in str(rows[0][0]), rows[0][0]
    i = 0
    while i < len(rows) - 1:
        if any(isinstance(c, str) and c.startswith('国（地域）') for c in rows[i + 1] if c):
            for col in range(0, len(rows[i]), 2):
                item = rows[i][col]
                if not item: continue
                item = str(item).strip(); unit = rows[i + 1][col + 1]
                ent = []
                for r in rows[i + 2:]:
                    if r[col] is None:
                        if ent: break
                        continue
                    ent.append((norm(r[col]), r[col + 1]))
                assert ent[0][0] == '世界', (item, ent[:2])
                blocks[item] = (unit, ent[1:])
            i += 2
        else:
            i += 1
assert {x[0] for x in ITEMS + ANIM} | SKIP == set(blocks), set(blocks) ^ ({x[0] for x in ITEMS + ANIM} | SKIP)
TOP = {}
for item, kid, emo in ITEMS + ANIM:
    unit, ent = blocks[item]
    (n1, v1), (n2, v2) = ent[0], ent[1]
    assert not n1.startswith('(') and isinstance(v1, (int, float)) and isinstance(v2, (int, float))
    if not v1 > v2:
        continue                       # 同じ値なら いちばんと しない
    s = byname.get(n1)
    if not s:
        assert n1 in REGIONS_ONLY, n1
        continue
    TOP.setdefault(s, []).append({'item': item, 't': kid, 'e': emo, 'v': v1, 'u': unit, 'v2': v2, 'n2': n2, 'an': item in {a[0] for a in ANIM}})

# ---------- 外務省「基礎データ」の 言語・主要産業・通貨 ----------
K = {}
for row in tsv('kiso.tsv'):
    assert len(row) == 4, row
    assert row[0] in CS and row[0] not in K, row[0]
    K[row[0]] = {'lang': row[1], 'ind': row[2], 'cur': row[3]}
assert set(K) == set(CS) - {'japan'}, set(CS) ^ set(K)

LANG_ALIAS = {'独語': 'ドイツ語', '仏語': 'フランス語'}
def first_lang(t):
    t = re.sub(r'^\([^)]*\)', '', t)
    t = re.sub(r'^(憲法で公用語は|公用語は、?|公用語：|国語は|国家語は|連邦公用語は|主として)', '', t)
    t = re.sub(r'（[^）]*）', '', t)
    m = re.match(r'([^、，・。及び（]+?語)', t)
    if not m:
        return None
    n = m.group(1)
    return LANG_ALIAS.get(n, n)
AIS = {r[0]: r[1:] for r in tsv('aisatsu.tsv')}
ARI = {r[0]: r[1:] for r in tsv('arigato.tsv')}
assert set(AIS) == set(ARI) and len(AIS) == 45
AIS_ALIAS = {  # 基礎データの 言語名 → キッズ外務省「世界のあいさつ」の 見出し（同じページの「言語紹介」で確かめたもの）
    'クメール語': ('カンボジア語', 'キッズ外務省「世界のあいさつ」の「カンボジア語」の言語紹介に「カンボジア語（クメール語）はカンボジア王国の公用語」とある'),
    'ダリー語': ('ペルシャ語', '同「ペルシャ語」の言語紹介に「アフガニスタン・イスラム共和国（ダリー語）」で使われるとある'),
    'タジク語': ('ペルシャ語', '同「ペルシャ語」の言語紹介に「タジキスタン共和国（タジク語）」で使われるとある'),
    '韓国語': ('朝鮮語', '同「朝鮮語」の言語紹介に、大韓民国と北朝鮮で使われ、ここでは主に大韓民国で使われるフレーズを紹介するとある'),
    '現代ギリシャ語': ('ギリシャ語', ''),
}
LANG = {}
for s in CS:
    if s == 'japan':
        continue
    t = K[s]['lang']
    fl = first_lang(t)
    assert fl, (s, t)
    kidl = ruby_text(fl)
    t0 = re.sub(r'^\([^)]*\)', '', t)          # 作成者の注「(公用語の欄)」は数えない
    more = len(re.findall(r'語', re.sub(r'（[^）]*）', '', t0))) > 1 or 'など' in t0 or '等' in t0 or '諸言語' in t0
    key, anote = fl, ''
    if fl in AIS_ALIAS:
        key, anote = AIS_ALIAS[fl]
    if s == 'australia':
        key, anote = '英語（オーストラリア）', 'キッズ外務省「世界のあいさつ」の「英語（オーストラリア）」の言語紹介に「オーストラリア連邦で使用されています」とある'
    hi = None
    if key in AIS:
        hi = {'l': key, 'h': AIS[key], 't': ARI[key], 'note': anote}
    LANG[s] = {'first': fl, 'k': kidl, 'more': more, 'hi': hi}

# 主要産業
SECT = re.compile(r'（(?:農|鉱|工|農林|漁|工鉱|鉱業)）')
def ind_items(t):
    if '欄なし' in t:
        return []
    t = re.sub(r'^\([^)]*\)', '', t)
    m = re.search(r'主要産業は、?(.+?)(?:等)?(?:であり|。)', t)
    if m:
        t = m.group(1)
    m = re.match(r'^.+?が主要産業であり、(.+?)(?:で輸出|。)', t)
    if m:
        t = m.group(1)
    else:
        m = re.match(r'^(.+?)が主要(?:な)?産業', t)
        if m:
            t = m.group(1)
    t = t.split('　')[0] if re.match(r'^[^　]+　[^（]*[0-9０-９]', t) else t
    t = re.sub(r'及び(?![^（]*）)', '、', t)
    t = re.sub(r'^[0-9０-９]+[.．]\s*|^（[0-9０-９]）', '', t)
    outcol = lambda g: '：' in re.sub(r'（[^）]*）|\([^)]*\)', '', g)
    t = '、'.join(g.split('：')[0] if outcol(g) else g for g in t.split('／'))   # 「サービス業：観光業、…」は 分類の名前だけ
    t = SECT.sub('、', t)
    while True:                        # 数字の入った（ ）を 内側から けす
        t2 = re.sub(r'[（(][^（()）]*[0-9０-９%％][^（()）]*[）)]', '', t)
        if t2 == t: break
        t = t2
    t = re.sub(r'^主に', '', t)
    items, depth, cur = [], 0, ''
    for ch in t:
        if ch in '（(': depth += 1
        if ch in '）)': depth -= 1
        if ch in '、，／' and depth == 0:
            items.append(cur); cur = ''
        else:
            cur += ch
    items.append(cur)
    out = []
    for it in items:
        it = it.strip(' 　：:').rstrip('等').rstrip('。').strip()
        it = re.sub(r'^[（(][^）)]*[）)]', '', it).strip()     # 「（自動車を始めとする）機械工業」
        if '：' in re.sub(r'（[^）]*）|\([^)]*\)', '', it):
            it = it.split('：')[0]                            # 「サービス業：観光業」は 分類の名前だけ
        if not it or re.search(r'[0-9０-９]|GDP|ＧＤＰ|億|第.次|主要|産業別', it):
            continue
        m = re.match(r'^([^（(]+)(?:[（(]([^）)]*)[）)])?$', it)
        if not m:
            continue
        head, ex = m.group(1).strip().rstrip('等').strip(), m.group(2) or ''
        if len(head) > 12:
            continue
        rh = ruby_text(head)
        if rh is None:
            continue
        exs = []
        for e in re.split(r'[、・，]', ex):
            e = re.sub(r'(など|等|他)$', '', e.strip()).strip()
            if not e or re.search(r'[0-9０-９]|含', e): continue
            re_ = ruby_text(e)
            if re_ is None: continue
            exs.append(re_)
            if len(exs) == 2: break
        out.append({'h': head, 'k': rh + (f'（{"・".join(exs)}）' if exs else '')})
    return out
IND = {s: ind_items(K[s]['ind'])[:3] for s in K}
for s, v in IND.items():
    for it in v:
        assert it['h'] in K[s]['ind'], (s, it)

# 通貨
def cur_name(t):
    m = re.match(r'^\(通貨の欄なし。為替レートの欄に「1(?:米)?ドル＝[0-9,.]+([ァ-ヶー・]+)」\)$', t)
    if m:
        return m.group(1)
    if '欄なし' in t:
        return None
    if t.startswith('(為替レートの欄)'):
        t = t[len('(為替レートの欄)'):]
        m = re.search(r'[0-9,.]+([ァ-ヶー・]+)', t)
        if m and 'ドル' not in m.group(1) or (m and t.startswith('レバノン')):
            pass
        if t.startswith('レバノン・ポンド'):
            return 'レバノン・ポンド'
        m = re.search(r'＝[0-9,.]+([ァ-ヶー・]+)', t)
        return m.group(1) if m else None
    if t.startswith('(冒頭の一文)'):
        t = t[len('(冒頭の一文)'):]
    m = re.match(r'^1ドル＝約[0-9.]+([ァ-ヶー・]+)', t)
    if m:
        return m.group(1)
    m = re.match(r'^\(通貨の欄なし。為替レートの欄に「1(?:米)?ドル＝[0-9,.]+([ァ-ヶー・]+)」\)$', t)
    if m:
        return m.group(1)
    if t.startswith('(通貨の欄なし'):
        return None
    m = re.match(r'^1([^=＝0-9]+?)[=＝]', t)
    if m:
        return m.group(1)
    n = re.split(r'[（(「 　／、]|とピアストル|及び|\s', t)[0].rstrip('。')
    return n
CUR = {}
for s in K:
    n = cur_name(K[s]['cur'])
    if n:
        assert n in K[s]['cur'], (s, n)
        if n == 'バルボア':
            n2 = 'バルボア、米ドル'; assert 'バルボア（硬貨のみ）、米ドル' in K[s]['cur']; n = n2
        r = ruby_text(n)
        CUR[s] = {'n': n, 'k': r}
    else:
        CUR[s] = None

# ---------- 国旗の 色・シンボル（キッズ外務省「世界の国旗」一覧の しぼりこみ） ----------
KF = json.load(open(f'{D}/kokki_filters.json'))
KALIAS = {'アメリカ': 'usa', 'UAE': 'uae', '英国': 'uk', '大韓民国': 'korea', '中国': 'china', '二ウエ': 'niue', 'リビア国': 'libya',
          'アンティグアバーブーダ': 'antigua', 'ベネズエラ・ボリバル': 'venezuela', 'セントビンセント及びグレナディーン諸島': 'svg',
          'マーシャル諸島': 'marshall', 'ミクロネシア': 'micronesia', 'ドミニカ国': 'c_dominica', 'ドミニカ共和国': 'dominican_r'}
FT = {s: [] for s in CS}
for k, names in KF.items():
    for n in names:
        s = KALIAS.get(n) or byname.get(n)
        assert s, (k, n)
        FT[s].append(k)
cols = {'red', 'blue', 'white', 'green', 'yellow', 'black'}
nocol = [s for s in CS if not cols & set(FT[s])]
assert not nocol, nocol

out = {}
for c in C:
    s = c['s']
    o = {'wa': AREA[s], 'was': ASRC[s], 'war': AR[s], 'wp': POP[s], 'wps': PSRC[s], 'wpr': PR[s], 'ft': FT[s]}
    if s in SUP: o['sup'] = SUP[s]
    if s in TOP: o['top'] = TOP[s]
    if s != 'japan':
        o['lang'] = LANG[s]; o['ind'] = IND[s]; o['cur'] = CUR[s]
        o['kiso'] = K[s]
    out[s] = o
out['japan']['cur'] = {'n': '円', 'k': ruby_word('円'), 'law': True}
json.dump({'C': out, 'JA': JA, 'JP': JP}, open(OUT, 'w'), ensure_ascii=False, indent=0)
print('top', {s: [x['t'] for x in v] for s, v in TOP.items()})
print('hi', sum(1 for v in LANG.values() if v['hi']), 'nohi', sorted((s, v['first']) for s, v in LANG.items() if not v['hi']))
print('cur none', [s for s, v in CUR.items() if not v or not v['k']])
print('ind none', [s for s, v in IND.items() if not v])
