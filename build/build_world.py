#!/usr/bin/env python3
"""② 国・国旗 のデータを作る。
使い方: build_world.py <sources-world を展開したフォルダ> <出力 world.json> <国旗の画像を書くフォルダ>
入力（このフォルダ）: world_regions.tsv, world_kids.tsv, world_capitals.tsv
入力（sources-world）: flags.json, flags/<名前>.svg, raw/law/kokki_kokka.json, raw/bunka/joyokanjihyo_20101130.pdf
"""
import io, json, os, re, subprocess, sys, unicodedata
from PIL import Image

SRC, OUT, IMGDIR = sys.argv[1:4]
os.makedirs(IMGDIR, exist_ok=True)


def tsv(name):
    return [l.rstrip('\n').split('\t') for l in open(name, encoding='utf-8') if l.strip() and not l.startswith('#')]


plain = lambda s: re.sub(r'\{([^|}]+)\|[^}]+\}', r'\1', re.sub(r'\[注\d\]', '', s))
reads = lambda s: re.sub(r'\{([^|}]+)\|([^}]+)\}', r'\2', s)
is_kanji = lambda c: unicodedata.name(c, '').startswith('CJK UNIFIED')

# ---- 地域と国（外務省「国・地域」） ----
REGIONS = [  # k, 外務省の表記, 子ども向けの読み（読みの確かめ先）
    ('asia', 'アジア', 'アジア', ''),
    ('pacific', '大洋州', 'たいようしゅう', 'kids'),
    ('n_america', '北米', 'ほくべい', 'joyo'),
    ('latinamerica', '中南米', 'ちゅうなんべい', 'joyo'),
    ('europe', '欧州', 'おうしゅう', 'kids'),
    ('middleeast', '中東', 'ちゅうとう', 'joyo'),
    ('africa', 'アフリカ', 'アフリカ', ''),
]
RK = {r[0]: r for r in REGIONS}
reg = tsv('world_regions.tsv')
assert len(reg) == 196 and len({r[2] for r in reg}) == 196
count = {}
for r, _, _ in reg:
    count[r] = count.get(r, 0) + 1
assert count == {'asia': 22, 'pacific': 16, 'n_america': 2, 'latinamerica': 33, 'europe': 54, 'middleeast': 15, 'africa': 54}, count
EXCLUDE = {'n_korea', 'taiwan', 'hongkong', 'macao', 'plo'}
assert not EXCLUDE & {r[2] for r in reg}

# ---- キッズ外務省の表（正式な国名・英語名）と国の対応 ----
kids = tsv('world_kids.tsv')
assert len(kids) == 196
SPEC = {'米国': 'アメリカ合衆国', '韓国': '大韓民国', '中国': '中華人民共和国',
        'セントビンセントおよびグレナディーン諸島': 'セントビンセント及びグレナディーン諸島'}
iskata = lambda c: '\u30a1' <= c <= '\u30fa' or c == 'ー'
K = {}
for r, short, slug in reg:
    cand = []
    for i, (n, e, c) in enumerate(kids):
        p = plain(n)
        if short in SPEC:
            if p == SPEC[short]:
                cand.append(i)
        elif p.startswith(short) and (len(p) == len(short) or not iskata(p[len(short)])):
            cand.append(i)
    assert len(cand) == 1, (short, cand)
    assert cand[0] not in K.values(), short
    K[slug] = cand[0]
assert sorted(K.values()) == list(range(196))

# ---- 子ども向けの国名（ふりがな）。ふりがなの確かめ先：kids=キッズ外務省、joyo=常用漢字表、touben=衆議院の答弁書 ----
NAME = {
    'usa': ('アメリカ{合衆国|がっしゅうこく}', 'kids'),
    'china': ('{中華|ちゅうか}{人民|じんみん}{共和国|きょうわこく}', 'kids'),
    'korea': ('{大韓民国|だいかんみんこく}', 'kids'),
    'uk': ('{英国|えいこく}', 'kids'),
    'macedonia': ('{北|きた}マケドニア', 'joyo'),
    'easttimor': ('{東|ひがし}ティモール', 'joyo'),
    's_africa': ('{南|みなみ}アフリカ', 'joyo'),
    's_sudan': ('{南|みなみ}スーダン', 'joyo'),
    'c_dominica': ('ドミニカ{国|こく}', 'joyo'),
    'dominican_r': ('ドミニカ{共和国|きょうわこく}', 'kids'),
    'congokyo': ('コンゴ{共和国|きょうわこく}', 'kids'),
    'congomin': ('コンゴ{民主|みんしゅ}{共和国|きょうわこく}', 'kids'),
    'eq_guinea': ('{赤道|せきどう}ギニア', 'kids'),
    'car': ('{中央|ちゅうおう}アフリカ', 'kids'),
    'uae': ('アラブ{首長国|しゅちょうこく}{連邦|れんぽう}', 'kids'),
    'svg': ('セントビンセントおよびグレナディーン{諸島|しょとう}', 'kids'),
    'cook': ('クック{諸島|しょとう}', 'kids'),
    'solomon': ('ソロモン{諸島|しょとう}', 'kids'),
    'japan': ('{日本|にほん}', 'touben'),
}
KIDS_RUBY = {}  # キッズ外務省のページにある {漢字|読み}
for n, _, _ in kids:
    for a, b in re.findall(r'\{([^|}]+)\|([^}]+)\}', n):
        KIDS_RUBY.setdefault(a, set()).add(b)
KIDS_RUBY.setdefault('北京', set()).add('ぺきん')  # キッズ外務省「世界の学校」広州編 の ふりがな
KIDS_RUBY.setdefault('大洋州', set()).add('たいようしゅう')  # キッズ外務省「世界の国々」の「エリアをえらぼう」の ふりがな
KIDS_RUBY.setdefault('欧州', set()).add('おうしゅう')  # 同上

# 常用漢字表（平成22年内閣告示第2号）で読みを確かめる
jt = subprocess.run(['pdftotext', '-layout', f'{SRC}/raw/bunka/joyokanjihyo_20101130.pdf', '-'], capture_output=True, text=True, check=True).stdout
JOYO = {}
cur = None
for line in jt.split('\n'):
    m = re.match(r'^\s{5,}(\S)(?:（\S）)?\s+([ァ-ヶー]+|[ぁ-ゖ]+)\s', line)
    if m:
        cur = m.group(1)
        JOYO.setdefault(cur, set()).add(m.group(2))
        continue
    m = re.match(r'^\s{20,}([ァ-ヶー]+|[ぁ-ゖ]+)\s+\S', line)
    if m and cur:
        JOYO[cur].add(m.group(1))
kata2hira = lambda s: ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)


def joyo_ok(kan, yomi):
    """漢字1字ずつの音・訓をつないで読みになるか（常用漢字表の読みだけで）"""
    def rec(i, rest):
        if i == len(kan):
            return rest == ''
        for y in JOYO.get(kan[i], ()):
            h = kata2hira(y)
            if rest.startswith(h) and rec(i + 1, rest[len(h):]):
                return True
        return False
    return rec(0, yomi)


def check_ruby(markup, src, what):
    for a, b in re.findall(r'\{([^|}]+)\|([^}]+)\}', markup):
        if src == 'kids':
            assert b in KIDS_RUBY.get(a, ()), (what, a, b)
        elif src == 'joyo':
            assert joyo_ok(a, b), (what, a, b)
        elif src == 'touben':
            assert (a, b) == ('日本', 'にほん')
        elif src == 'soumu':
            assert (a, b) == ('東京', 'とうきょう')
        else:
            raise ValueError(src)
    rest = re.sub(r'\{[^}]+\}', '', markup)
    assert not any(is_kanji(c) for c in rest), (what, markup)


for k, (_, _, y, s) in RK.items():
    if s == 'kids':
        assert y in KIDS_RUBY.get(RK[k][1], ()), k
    elif s == 'joyo':
        assert joyo_ok(RK[k][1], y), k

# ---- 首都（外務省「基礎データ」） ----
capd = {r[0]: r for r in tsv('world_capitals.tsv')}
assert set(capd) == {r[2] for r in reg} - {'japan'}
CAPX = {  # 子ども向けの行に出す首都。None は出さない
    'israel': None,       # 日本を含む国際社会の大多数は首都と認めていない（キッズ外務省 注3）
    'singapore': None, 'vatican': None, 'monaco': None,  # 基礎データに首都の項目がない
    'nz': 'ウェリントン', 'portugal': 'リスボン', 'albania': 'ティラナ',  # 基礎データは「市」「県」つき。キッズ外務省の表の書き方
    'guatemala': ('グアテマラ{市|し}', 'joyo'), 'bahrain': ('マナーマ{市|し}', 'joyo'),
    'china': ('{北京|ぺきん}', 'kids'),
    'laos': 'ビエンチャン',
}


def core(s):
    s = re.sub(r'^首都', '', s)
    return re.split(r'[（(　 ]', s)[0].strip()


# ---- 国旗（Wikimedia Commons と、日本は法律の寸法） ----
FJ = json.load(open(f'{SRC}/flags.json', encoding='utf-8'))
law = json.load(open(f'{SRC}/raw/law/kokki_kokka.json', encoding='utf-8'))


def walk(n, out):
    if isinstance(n, str):
        out.append(n)
    elif isinstance(n, dict):
        for c in n.get('children', []):
            walk(c, out)
    elif isinstance(n, list):
        for c in n:
            walk(c, out)


lt = []
walk(law['law_full_text'], lt)
lt = ''.join(lt)
for s in ['国旗は、日章旗とする', '別記第一', '縦横の三分の二', '日章直径縦の五分の三', '中心旗の中心', '地白色日章紅色']:
    assert s in lt, s
LAWINFO = {'num': law['law_info']['law_num'], 'title': law['revision_info']['law_title'], 'status': law['revision_info']['current_revision_status']}
assert LAWINFO['status'] == 'CurrentEnforced'
# 縦:横 = 2:3、日章の直径 = 縦の3/5、日章の中心 = 旗の中心
JW, JH = 900, 600
JAPAN_SVG = f'<svg xmlns="http://www.w3.org/2000/svg" width="{JW}" height="{JH}" viewBox="0 0 {JW} {JH}"><rect width="{JW}" height="{JH}" fill="#ffffff"/><circle cx="{JW/2:g}" cy="{JH/2:g}" r="{JH*3/5/2:g}" fill="#bc002d"/></svg>'
assert JH * 3 == JW * 2

strip = lambda h: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', h or '')).strip()


def to_webp(svg_bytes, path):
    png = subprocess.run(['rsvg-convert', '-a', '-w', '960', '-h', '960'], input=svg_bytes, capture_output=True, check=True).stdout
    im = Image.open(io.BytesIO(png)).convert('RGBA')
    if im.getchannel('A').getextrema()[0] == 255:
        im = im.convert('RGB')
    a = io.BytesIO(); im.save(a, 'WEBP', lossless=True, method=6)
    b = io.BytesIO(); im.save(b, 'WEBP', quality=90, method=6)
    data = a.getvalue() if a.tell() <= b.tell() else b.getvalue()
    open(path, 'wb').write(data)
    return im.size, len(data)


C = []
for r, short, slug in reg:
    n, en, kcap = kids[K[slug]]
    nm, ns = NAME.get(slug, (short, None))
    if ns:
        check_ruby(nm, ns, slug)
    else:
        assert not any(is_kanji(c) for c in nm), (slug, nm)
    # 首都
    if slug == 'japan':
        cap, cs = '{東京|とうきょう}', 'soumu'  # 都道府県のデータ（総務省 全国地方公共団体コード：東京都 とうきょうと）
        capfull, capdt = '東京（キッズ外務省の表）', ''
    else:
        _, capfull, capdt, _ = capd[slug]
        x = CAPX.get(slug, core(capfull))
        cs = None
        if isinstance(x, tuple):
            x, cs = x
        cap = x
        if cap and slug not in CAPX:
            assert not any(is_kanji(c) for c in cap) and capfull.startswith(cap), (slug, cap)
    if cap:
        if cs:
            check_ruby(cap, cs, slug + ' cap')
        else:
            assert not any(is_kanji(c) for c in cap), (slug, cap)
    # 国旗
    path = f'{IMGDIR}/{slug}.webp'
    if slug == 'japan':
        (w, h), nb = to_webp(JAPAN_SVG.encode(), path)
        fl = {'law': 1}
    else:
        m = FJ['flags'][slug]
        (w, h), nb = to_webp(open(f'{SRC}/flags/{slug}.svg', 'rb').read(), path)
        fl = {'t': m['title'].replace('File:', ''), 'u': m['page'], 'l': m['license'], 'lu': m['license_url'],
              'a': strip(m['artist'])[:200], 'ts': m['rev_timestamp'][:10]}
        if m['license'] != 'Public domain':  # 出典の表示が必要なライセンスは Commons の「出典」欄も書く
            fl['cr'] = '出典（Commons の記載）：' + strip(m['credit'])[:200]
    C.append({
        's': slug, 'r': r, 'n': nm, 'np': plain(nm), 'short': short, 'kn': n.replace('[注1]', ''), 'kpn': plain(n),
        'en': en, 'cap': cap or '', 'capfull': capfull, 'capdt': capdt, 'kcap': re.sub(r'\[注\d\]', '', kcap),
        'note': re.findall(r'\[注(\d)\]', n + kcap), 'w': w, 'h': h, 'bytes': nb, 'f': fl,
    })

# 並びはキッズ外務省の表の順（国名の五十音順）
C.sort(key=lambda c: K[c['s']])
out = {'C': C, 'R': [{'k': k, 'n': n, 'r': y} for k, n, y, _ in REGIONS], 'law': LAWINFO,
       'ruby_used': sorted({a for c in C for a in re.findall(r'\{([^|}]+)\|', c['n'] + c['cap'])}),
       'flags_fetched': FJ['fetched_utc']}
json.dump(out, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
diff = [(c['s'], c['kcap'], c['capfull']) for c in C if c['s'] != 'japan' and c['kcap'] and core(c['capfull']) != re.split(r'[（(]', c['kcap'])[0]]
print(len(C), 'countries;', sum(c['bytes'] for c in C) // 1024, 'KB flags')
print('kids vs 基礎データ:', diff)
print('no kid capital:', [c['s'] for c in C if not c['cap']])
