"""作物統計（農林水産省）と経済構造実態調査（経済産業省・総務省）から、都道府県ごとの「ゆうめいな もの」を作る。
使い方: python3 build_facts.py <sourcesのフォルダ> <出力facts.json>
"""
import json, os, re, sys, unicodedata
from collections import defaultdict

SRC, OUT = sys.argv[1], sys.argv[2]
F = f'{SRC}/raw/facts'
HERE = os.path.dirname(os.path.abspath(__file__))

def rows(fn, sheet=0):
    with open(fn, 'rb') as f:
        head = f.read(4)
    if head == b'PK\x03\x04':
        import openpyxl
        wb = openpyxl.load_workbook(fn, read_only=True, data_only=True)
        return [list(r) for r in wb.worksheets[sheet].iter_rows(values_only=True)]
    import xlrd
    sh = xlrd.open_workbook(fn).sheet_by_index(sheet)
    return [sh.row_values(i) for i in range(sh.nrows)]

PN = "北海道 青森 岩手 宮城 秋田 山形 福島 茨城 栃木 群馬 埼玉 千葉 東京 神奈川 新潟 富山 石川 福井 山梨 長野 岐阜 静岡 愛知 三重 滋賀 京都 大阪 兵庫 奈良 和歌山 鳥取 島根 岡山 広島 山口 徳島 香川 愛媛 高知 福岡 佐賀 長崎 熊本 大分 宮崎 鹿児島 沖縄".split()
PC = {n: f'{i + 1:02d}' for i, n in enumerate(PN)}
def clean(s):
    return str(s).replace('\u3000', '').replace(' ', '').strip()
def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None

# ---------- 品目（子どもに見せる名前・絵文字・表示の順） ----------
# 順は作成者が決めた「子どもになじみのある順」。カードには全国1位の品目のうち、この順で3つまで出す
CROPS = [
    # key, 子ども向けの名前, 絵文字, 資料の品目名, 資料
    ('ringo', 'りんご', '🍎', 'りんご', 'kaju'), ('mikan', 'みかん', '🍊', 'みかん', 'kaju'),
    ('ichigo', 'いちご', '🍓', 'いちご', 'yasai'), ('budou', 'ぶどう', '🍇', 'ぶどう', 'kaju'),
    ('momo', 'もも', '🍑', 'もも', 'kaju'), ('melon', 'メロン', '🍈', 'メロン', 'yasai'),
    ('suika', 'すいか', '🍉', 'すいか', 'yasai'), ('outou', 'さくらんぼ', '🍒', 'おうとう', 'kaju'),
    ('nashi', 'なし', '🍐', '日本なし', 'kaju'), ('kaki', 'かき', '🌳', 'かき', 'kaju'),
    ('kuri', 'くり', '🌰', 'くり', 'kaju'), ('kiwi', 'キウイ', '🥝', 'キウイフルーツ', 'kaju'),
    ('ume', 'うめ', '🌳', 'うめ', 'kaju'), ('biwa', 'びわ', '🌳', 'びわ', 'kaju'),
    ('younashi', 'ようなし', '🍐', '西洋なし', 'kaju'), ('sumomo', 'すもも', '🌳', 'すもも', 'kaju'),
    ('tomato', 'トマト', '🍅', 'トマト', 'yasai'), ('corn', 'とうもろこし', '🌽', 'スイートコーン', 'yasai'),
    ('jaga', 'じゃがいも', '🥔', 'ばれいしょ', 'yasai'), ('satsuma', 'さつまいも', '🍠', 'かんしょ', 'futsu'),
    ('ninjin', 'にんじん', '🥕', 'にんじん', 'yasai'), ('tamanegi', 'たまねぎ', '🧅', 'たまねぎ', 'yasai'),
    ('cabbage', 'キャベツ', '🥬', 'キャベツ', 'yasai'), ('broccoli', 'ブロッコリー', '🥦', 'ブロッコリー', 'yasai'),
    ('kyuri', 'きゅうり', '🥒', 'きゅうり', 'yasai'), ('nasu', 'なす', '🍆', 'なす', 'yasai'),
    ('piman', 'ピーマン', '🫑', 'ピーマン', 'yasai'), ('kabocha', 'かぼちゃ', '🎃', 'かぼちゃ', 'yasai'),
    ('daikon', 'だいこん', '🌱', 'だいこん', 'yasai'), ('hakusai', 'はくさい', '🥬', 'はくさい', 'yasai'),
    ('lettuce', 'レタス', '🥬', 'レタス', 'yasai'), ('horenso', 'ほうれんそう', '🥬', 'ほうれんそう', 'yasai'),
    ('negi', 'ねぎ', '🌱', 'ねぎ', 'yasai'), ('edamame', 'えだまめ', '🫛', 'えだまめ', 'yasai'),
    ('kome', 'おこめ', '🌾', '水稲', 'futsu'), ('komugi', 'こむぎ', '🌾', '小麦', 'futsu'),
    ('daizu', 'だいず', '🫘', '大豆', 'futsu'), ('soba', 'そば', '🌾', 'そば', 'futsu'),
    ('azuki', 'あずき', '🫘', '小豆', 'futsu'), ('ingenmame', 'いんげんまめ', '🫘', 'いんげん', 'futsu'),
    ('nijo', 'にじょうおおむぎ', '🌾', '二条大麦', 'futsu'), ('rokujo', 'ろくじょうおおむぎ', '🌾', '六条大麦', 'futsu'),
    ('hadaka', 'はだかむぎ', '🌾', 'はだか麦', 'futsu'), ('natane', 'なたね', '🌼', 'なたね', 'futsu'),
    ('rakkasei', 'らっかせい', '🥜', 'らっかせい', 'futsu'), ('cha', 'おちゃ', '🍵', '茶', 'futsu'),
    ('satokibi', 'さとうきび', '🎋', 'さとうきび', 'futsu'), ('konnyaku', 'こんにゃくいも', '🌱', 'こんにゃくいも', 'futsu'),
    ('asupara', 'アスパラガス', '🌱', 'アスパラガス', 'yasai'), ('renkon', 'れんこん', '🌱', 'れんこん', 'yasai'),
    ('gobou', 'ごぼう', '🌱', 'ごぼう', 'yasai'), ('shouga', 'しょうが', '🌱', 'しょうが', 'yasai'),
    ('ninniku', 'にんにく', '🧄', 'にんにく', 'yasai'), ('satoimo', 'さといも', '🌱', 'さといも', 'yasai'),
    ('komatsuna', 'こまつな', '🥬', 'こまつな', 'yasai'), ('kabu', 'かぶ', '🌱', 'かぶ', 'yasai'),
    ('yamanoimo', 'やまのいも', '🌱', 'やまのいも', 'yasai'), ('chingensai', 'ちんげんさい', '🥬', 'ちんげんさい', 'yasai'),
    ('shungiku', 'しゅんぎく', '🥬', 'しゅんぎく', 'yasai'), ('mizuna', 'みずな', '🥬', 'みずな', 'yasai'),
    ('nira', 'にら', '🌱', 'にら', 'yasai'), ('cauliflower', 'カリフラワー', '🥦', 'カリフラワー', 'yasai'),
    ('celery', 'セロリ', '🌱', 'セルリー', 'yasai'), ('ingen', 'さやいんげん', '🫛', 'さやいんげん', 'yasai'),
    ('endou', 'さやえんどう', '🫛', 'さやえんどう', 'yasai'), ('greenpeas', 'グリーンピース', '🫛', 'グリーンピース', 'yasai'),
    ('soramame', 'そらまめ', '🫛', 'そらまめ', 'yasai'), ('fuki', 'ふき', '🌱', 'ふき', 'yasai'),
    ('mitsuba', 'みつば', '🌱', 'みつば', 'yasai'),
]

DATA = {}   # 資料の品目名 -> {pc: 値}
META = {}   # 資料の品目名 -> dict(src, unit, full, total, note)

# 野菜（令和7年産 野菜生産出荷統計 表4）
R = rows(f'{F}/yasai_r7_t4.xlsx')
hdr = R[8]
cols = [(i, clean(hdr[i])) for i in range(3, len(hdr), 3) if hdr[i]]
assert [n for _, n in cols] == PN, cols
assert clean(R[9][4]) == '収穫量', R[9][4]
for r in R[11:]:
    name = clean(r[1] or '') if r[1] else ''
    if not name:
        continue
    vals, odd = {}, set()
    for i, pn in cols:
        v = r[i + 1]
        if num(v) is not None:
            vals[PC[pn]] = v
        else:
            odd.add(clean(v))
    DATA[name] = vals
    META[name] = dict(src='yasai', full=len(vals) == 47 and not odd, odd=sorted(odd))

# 野菜の全国値（表1 全国の作付面積、10a当たり収量、収穫量及び出荷量）
R = rows(f'{F}/yasai_r7_t1.xlsx')
T1 = {}
hrow = next(i for i, r in enumerate(R) if any(isinstance(c, str) and clean(c) == '収穫量' for c in r))
j0 = next(j for j, c in enumerate(R[hrow]) if isinstance(c, str) and clean(c) == '収穫量')
j1 = next(j for j, c in enumerate(R[hrow]) if isinstance(c, str) and clean(c) == '出荷量')
yrow = next(i for i in range(hrow, hrow + 6) if any(isinstance(c, str) and '令和２年産' in c for c in R[i]))
hc = [j for j in range(j0, j1) if isinstance(R[yrow][j], str) and clean(R[yrow][j]) in ('７', '7')]
assert len(hc) == 1, (j0, j1, R[yrow])
hc = hc[0]
for r in R[yrow + 1:]:
    nm = clean(r[1]) if isinstance(r[1], str) else (clean(r[0]) if isinstance(r[0], str) else None)
    if nm in META and num(r[hc]) is not None and nm not in T1:
        T1[nm] = r[hc]
for item in [k for k, v in META.items() if v['src'] == 'yasai']:
    META[item]['total'] = T1.get(item)

# 果樹（令和7年産 果樹生産出荷統計 表3＝主産県の値／表6＝都道府県順位 上位5位）
T3 = {'000040550867': 'みかん', '000040550872': 'りんご', '000040550873': '日本なし', '000040550874': '西洋なし', '000040550875': 'かき', '000040550878': 'すもも', '000040550876': 'びわ',
      '000040550877': 'もも', '000040550879': 'おうとう', '000040550880': 'うめ', '000040550881': 'ぶどう', '000040550882': 'くり', '000040550884': 'キウイフルーツ'}
T6 = {'000040550888': 'みかん', '000040550889': 'りんご', '000040550890': '日本なし', '000040550891': '西洋なし', '000040550892': 'かき', '000040550895': 'すもも', '000040550893': 'びわ',
      '000040550894': 'もも', '000040550896': 'おうとう', '000040550897': 'うめ', '000040550898': 'ぶどう', '000040550899': 'くり', '000040550900': 'キウイフルーツ'}
RANK1 = {}
for sid, item in T3.items():
    R = rows(f'{F}/kaju_r7_t3_{sid}.xlsx')
    title = ''.join(clean(c) for c in R[4] if c)
    assert item.replace('日本', '') in title or item in title, (sid, title)
    hc = [j for j, c in enumerate(R[7]) if c and clean(c) == '収穫量']
    assert hc, R[7]
    hc = hc[0]
    vals, total = {}, None
    for r in R[11:]:
        nm = clean(r[2] or r[1] or '')
        if nm == '全国':
            total = r[hc]
        if nm in PC and num(r[hc]) is not None:
            vals[PC[nm]] = r[hc]
    total = R[11][hc]
    DATA[item] = vals
    META[item] = dict(src='kaju', full=False, total=total)
for sid, item in T6.items():
    R = rows(f'{F}/kaju_r7_t6_{sid}.xlsx')
    rr = [[c for c in r if c is not None] for r in R]
    t = [r for r in rr if r and isinstance(r[0], str) and r[0].strip().startswith('(')][0][0]
    assert item in t, (sid, t)
    r1 = [r for r in rr if r and r[0] == 1][0]
    r2 = [r for r in rr if r and r[0] == 2][0]
    assert r1[5] > r2[5], (item, r1, r2)
    RANK1[item] = (PC[clean(r1[4])], r1[5])

# 普通作物・工芸農作物（令和7年産 作物統計）
FUTSU = {  # statInfId: (品目, 収穫量の列（名前を0とした位置）, 単位の説明)
    '000040420282': ('水稲', 5, '収穫量（主食用）'), '000040440435': ('小麦', 3, '収穫量（子実用）'),
    '000040469076': ('大豆', 3, '収穫量（乾燥子実）'), '000040469079': ('らっかせい', 3, '収穫量（乾燥子実）'),
    '000040469080': ('そば', 3, '収穫量（乾燥子実）'), '000040469082': ('かんしょ', 3, '収穫量'),
    '000040469085': ('茶', 6, '荒茶生産量（年間計）'), '000040469087': ('こんにゃくいも', 4, '収穫量'),
    '000040495187': ('さとうきび', 10, '収穫量'),
    '000040440436': ('二条大麦', 3, '収穫量（子実用）'), '000040440437': ('六条大麦', 3, '収穫量（子実用）'),
    '000040440438': ('はだか麦', 3, '収穫量（子実用）'), '000040469077': ('小豆', 3, '収穫量（乾燥子実）'),
    '000040469078': ('いんげん', 3, '収穫量（乾燥子実）'), '000040440440': ('なたね', 3, '収穫量（子実用）'),
}
for sid, (item, col, what) in FUTSU.items():
    R = rows(f'{F}/futsu_r7_{sid}.xlsx')
    vals, odd, total = {}, set(), None
    for r in R:
        cells = [c for c in r if c not in (None, '')]
        if not cells:
            continue
        nm = clean(cells[0])
        if nm == '全国' and total is None:
            total = cells[col]
        if nm in PC and len(cells) > col:
            v = cells[col]
            if num(v) is not None:
                vals[PC[nm]] = v       # 地域の行（北海道・沖縄）のあとに都道府県の行がくるので上書きでよい
            else:
                odd.add(clean(v)); vals.pop(PC[nm], None)
    DATA[item] = vals
    META[item] = dict(src='futsu', what=what, full=(len(vals) + sum(1 for _ in [])) == 47 and not odd, odd=sorted(odd), total=total)
# 茶は生葉収穫量でも同じ県が1位になることを確かめる
R = rows(f'{F}/futsu_r7_000040469085.xlsx')
nama = {}
for r in R:
    cells = [c for c in r if c not in (None, '')]
    if cells and clean(cells[0]) in PC and len(cells) > 6 and num(cells[5]) is not None:
        nama[PC[clean(cells[0])]] = cells[5]
TEA_ARA = max(nama, key=nama.get)

def top(item):
    vals = DATA[item]
    if not vals:
        return None
    best = max(vals.values())
    w = [pc for pc, v in vals.items() if v == best]
    m = META[item]
    # 秘匿（x）の県がある品目は、全国計から確かめられる場合だけ 1位とする
    if 'x' in m.get('odd', []) and m.get('total') is not None:
        rest = m['total'] - sum(vals.values())
        if rest >= best:
            return None
    srt = sorted(vals.values(), reverse=True)
    second = srt[1] if len(srt) > 1 else 0
    tot = m.get('total')
    # 数字のない県（主産県でない県、「…」の県）の合計は 全国値－表の県の合計 をこえない。それより1位が多ければ確実に1位
    unknown = (tot - sum(vals.values())) if num(tot) is not None else None
    sure = len(w) == 1 and unknown is not None and best > max(second, unknown)
    return w, best, second, unknown, sure

OUTF = defaultdict(list)
CHECK = []
# 令和7年産の調査の範囲（作物統計 普通作物・飼料作物・工芸農作物 の「調査の概要」の表による）
SCOPE = {'水稲': 'zenkoku', '小麦': 'zenkoku', '二条大麦': 'zenkoku', '六条大麦': 'zenkoku', 'はだか麦': 'zenkoku', '大豆': 'zenkoku',
         'そば': 'zenkoku', 'なたね': 'zenkoku', '小豆': 'shusan', 'いんげん': 'shusan', 'らっかせい': 'shusan', 'かんしょ': 'shusan',
         '茶': 'shusan', 'こんにゃくいも': 'shusan', 'さとうきび': 'kago_oki'}
import subprocess
gtxt = subprocess.run(['pdftotext', '-layout', f'{F}/futsu_r7_gaiyou.pdf', '-'], capture_output=True, text=True).stdout
blk = gtxt[gtxt.index('主産県調査'):gtxt.index('てんさい')]
assert '全国の区域' in blk and '茶' in blk and 'かんしょ' in blk and '小豆、いんげん及びらっか' in blk, blk[:300]
assert 'さとうきび          鹿児島県及び沖縄県の区域' in gtxt or re.search(r'さとうきび\s+鹿児島県及び沖縄県の区域', gtxt)
DROP = []
for key, kid, emo, item, src in CROPS:
    t = top(item)
    assert t, item
    w, best, second, unknown, sure = t
    if not sure:
        DROP.append((item, [PN[int(p) - 1] for p in w], best, second, unknown))
        continue
    if src == 'kaju':
        assert RANK1[item][0] in w and RANK1[item][1] == best, (item, RANK1[item], w, best)
    if item == '茶':
        assert TEA_ARA in w, (TEA_ARA, w)
    for pc in w:
        scope = 'zenkoku' if src == 'yasai' else 'shusan' if src == 'kaju' else SCOPE[item]
    OUTF[pc].append({'k': key, 't': kid, 'e': emo, 'item': item, 'src': src, 'v': best, 'tie': len(w) > 1, 'scope': scope, 'unknown': unknown,
                         'full': META[item].get('full', False), 'what': META[item].get('what', '収穫量')})
    CHECK.append((item, w, best, second, unknown))

# ---------- 工業（2025年経済構造実態調査 製造業事業所調査 地域別統計表 第1表、2024年の製造品出荷額等） ----------
import openpyxl
wb = openpyxl.load_workbook(f'{F}/meti_2025-k4-data.xlsx', read_only=True, data_only=True)
R = [list(r) for r in wb['第１表'].iter_rows(values_only=True)]
t1 = ''.join(str(c) for c in R[4] if c)
assert '第１表' in t1 and '全事業所' in t1, t1
hdr = [c for c in R[7] if c]
assert '製造品出荷額等' in hdr, hdr
DI, INAME, ODD = defaultdict(dict), {}, defaultdict(list)
for r in R[9:]:
    if not r or str(r[2]) != '2024':
        continue
    pc = str(r[5]).zfill(2)
    if not (pc.isdigit() and int(pc) <= 47):
        continue
    ic = str(r[3]); INAME[ic] = r[4]
    v = r[11]
    if num(v) is not None:
        DI[pc][ic] = v
    else:
        ODD[pc].append((ic, v))
assert INAME['31'] == '輸送用機械器具製造業' and INAME['09'] == '食料品製造業', INAME
KIDIND = {  # 産業中分類 → 子ども向けの言いかえ（作成者による）・絵文字
    '09': ('たべもの', '🍙'), '10': ('のみもの など', '🥤'), '11': ('ぬのや いと', '🧵'), '12': ('きの ざいりょう', '🪵'),
    '13': ('かぐ', '🪑'), '14': ('かみ', '📄'), '15': ('いんさつ', '📰'), '16': ('かがくせいひん', '🧪'),
    '17': ('ガソリン などの せきゆせいひん', '⛽'), '18': ('プラスチックの せいひん', '🧴'), '19': ('ゴムの せいひん', '🛞'),
    '20': ('かわの せいひん', '👞'), '21': ('ガラスや セメント など', '🧱'), '22': ('てつ', '🔩'),
    '23': ('どうや アルミ などの きんぞく', '🪙'), '24': ('きんぞくの せいひん', '🔧'), '25': ('いろいろな きかい', '⚙️'),
    '26': ('ものを つくる きかい', '⚙️'), '27': ('しごとで つかう きかい', '🔬'), '28': ('でんしぶひん', '💡'),
    '29': ('でんきの きかい', '🔌'), '30': ('パソコンや でんわ などの きかい', '💻'), '31': ('くるまや ふね などの のりもの', '🚗'),
    '32': ('そのほかの もの', '🏭'),
}
IND = {}
for pc in [f'{i:02d}' for i in range(1, 48)]:
    d = DI[pc]
    tot = d['00']
    items = sorted(((v, ic) for ic, v in d.items() if ic != '00'), reverse=True)
    rest = tot - sum(v for v, _ in items)     # 秘匿（X など）の合計（四捨五入の誤差をふくむ）
    (v1, i1), (v2, i2) = items[0], items[1]
    assert v1 > v2 and rest < v1 - v2 + 10, (pc, items[:2], rest)   # 秘匿の分を全部ほかの1業種に足しても1位はかわらない
    IND[pc] = {'ic': i1, 'name': INAME[i1], 'v': v1, 'tot': tot, 'share': round(v1 / tot * 100, 1),
               't': KIDIND[i1][0], 'e': KIDIND[i1][1], 'second': INAME[i2], 'v2': v2}

ORDER = [kid if kid == item else f'{kid}（{item}）' for key, kid, emo, item, src in CROPS]
json.dump({'crops': OUTF, 'check': CHECK, 'drop': DROP, 'ind': IND, 'order': ORDER}, open(OUT, 'w'), ensure_ascii=False, indent=1)
for item, w, best, second, unknown in CHECK:
    print(f'{item:8s}', [PN[int(p) - 1] for p in w], best, second, 'unknown<=', unknown)
print('DROP', DROP)
print('no crop:', [PN[i] for i in range(47) if f'{i + 1:02d}' not in OUTF])
for pc, v in IND.items():
    print(pc, v['name'], v['share'], '%', '>', v['second'])
