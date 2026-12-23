#!/usr/bin/env python3
"""農林水産省「令和5年産 特産果樹生産動態等調査」（e-Stat）から、都道府県ごとの「とくさんの くだもので にほんいち」を作る。
使い方: build_kaju.py <sources-world のフォルダ> <出力 kaju.json>
表: Ⅱ 特産果樹生産出荷実績調査 ２ 種類別栽培状況（都道府県）
  1) かんきつ類の果樹（000040426408）、2) かんきつ類以外【落葉果樹】（000040426410）、【常緑果樹】（000040426411）
1位の きめかた: 収穫量（t）が 2位より 多いこと。数字のない県（・・・ など）が ある品目は、
  「計 − 数字のある県の合計」を 全部 2位に足しても 1位が かわらないときだけ 1位とする。
"""
import io, json, sys
import openpyxl

SRC, OUT = sys.argv[1:3]
F = f'{SRC}/raw/tokusan'
PN = "北海道 青森 岩手 宮城 秋田 山形 福島 茨城 栃木 群馬 埼玉 千葉 東京 神奈川 新潟 富山 石川 福井 山梨 長野 岐阜 静岡 愛知 三重 滋賀 京都 大阪 兵庫 奈良 和歌山 鳥取 島根 岡山 広島 山口 徳島 香川 愛媛 高知 福岡 佐賀 長崎 熊本 大分 宮崎 鹿児島 沖縄".split()
PC = {n: f'{i + 1:02d}' for i, n in enumerate(PN)}

# 子どもに なじみのある順（作成者が決めた）。表の品目名 → 子ども向けの名前・絵文字
KIDS = [
    ('ユズ（柚）', 'ゆず', '🍋'), ('スダチ', 'すだち', '🍋'), ('カボス', 'かぼす', '🍋'), ('レモン', 'レモン', '🍋'), ('キンカン（金柑）', 'きんかん', '🍊'),
    ('ポンカン', 'ポンカン', '🍊'), ('イヨカン（伊予柑）', 'いよかん', '🍊'), ('シラヌヒ（不知火）(デコポン)', 'しらぬひ（デコポン）', '🍊'),
    ('ハッサク（八朔）', 'はっさく', '🍊'), ('ナツミカン類', 'なつみかん', '🍊'), ('ネーブルオレンジ', 'ネーブルオレンジ', '🍊'),
    ('ブンタン（文旦）', 'ぶんたん', '🍊'), ('シイクワシャー（シークヮーサー）', 'シークヮーサー', '🍋'), ('タンカン', 'タンカン', '🍊'),
    ('ヒュウガナツ（日向夏）', 'ひゅうがなつ', '🍋'), ('セトカ（せとか）', 'せとか', '🍊'), ('キヨミ（清見）', 'きよみ', '🍊'),
    ('バンペイユ（晩白柚）', 'ばんぺいゆ', '🍊'), ('グレープフルーツ', 'グレープフルーツ', '🍊'), ('ライム', 'ライム', '🍋'),
    ('ブルーベリー', 'ブルーベリー', '🫐'), ('イチジク', 'いちじく', '🌳'), ('マンゴー', 'マンゴー', '🥭'), ('パインアップル', 'パインアップル', '🍍'),
    ('バナナ', 'バナナ', '🍌'), ('パッションフルーツ', 'パッションフルーツ', '🌳'), ('レイシ（ライチ）', 'ライチ', '🌳'),
    ('ピタヤ（ドラゴンフルーツ）', 'ドラゴンフルーツ', '🌵'), ('パパヤ（パパイア）', 'パパイア', '🌳'), ('アボカド', 'アボカド', '🥑'),
    ('オリーブ', 'オリーブ', '🫒'), ('アケビ', 'あけび', '🌳'), ('カリン', 'かりん', '🌳'), ('クルミ', 'くるみ', '🌰'), ('ギンナン(イチョウ)', 'ぎんなん', '🌳'),
    ('ラズベリー', 'ラズベリー', '🌳'), ('ブラックベリー', 'ブラックベリー', '🌳'), ('アンズ', 'あんず', '🌳'), ('プルーン', 'プルーン', '🌳'),
    ('ネクタリン', 'ネクタリン', '🍑'), ('ナツメ', 'なつめ', '🌳'), ('ヤマブドウ', 'やまぶどう', '🍇'), ('アセローラ', 'アセローラ', '🍒'),
    ('ゴレンシ（スターフルーツ）', 'スターフルーツ', '⭐'), ('バンジロウ（グァバ）', 'グァバ', '🌳'),
]

def table(fid, title):
    wb = openpyxl.load_workbook(io.BytesIO(open(f'{F}/{fid}.xls', 'rb').read()), read_only=True, data_only=True)
    rows = [list(r) for r in wb.worksheets[0].iter_rows(values_only=True)]
    assert '令和５年産特産果樹生産動態等調査' in str(rows[0][0]) and title in str(rows[3][0]), (fid, rows[0][0], rows[3][0])
    assert str(rows[4][0]) == '品目名' and str(rows[4][1]) == '都道府県名' and str(rows[4][3]) == '収穫量', rows[4]
    assert str(rows[6][3]).strip() == 'ｔ', rows[6]
    items = {}
    for r in rows[7:]:
        if not r[0] or not r[1]:
            continue
        items.setdefault(str(r[0]).strip(), []).append((str(r[1]).strip(), r[3]))
    return items

T = {}
for fid, title in [('000040426408', 'かんきつ類の果樹'), ('000040426410', '落葉果樹'), ('000040426411', '常緑果樹')]:
    for k, v in table(fid, title).items():
        assert k not in T, k
        T[k] = (fid, v)
num = lambda v: v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
OUTD = {}
NOTE = {}
for item, kid, emo in KIDS:
    assert item in T, item
    fid, rows = T[item]
    tot = [v for p, v in rows if p == '計']
    assert len(tot) == 1, (item, tot)
    pr = [(p, v) for p, v in rows if p != '計']
    for p, _ in pr:
        assert p in PC, (item, p)
    vals = sorted(((num(v), p) for p, v in pr if num(v) is not None), reverse=True)
    if len(vals) < 2:
        NOTE[item] = 'くらべる県が1つしかない'
        continue
    (v1, p1), (v2, p2) = vals[0], vals[1]
    unknown = [p for p, v in pr if num(v) is None]
    rest = num(tot[0]) - sum(v for v, _ in vals) if num(tot[0]) is not None else None
    if not v1 > v2:
        NOTE[item] = f'{p1}と{p2}が同じ'
        continue
    if unknown and (rest is None or rest >= v1 - v2):
        NOTE[item] = f'数字のない県 {unknown} があり 1位が きまらない'
        continue
    OUTD.setdefault(PC[p1], []).append({'item': item, 't': kid, 'e': emo, 'v': v1, 'p2': p2, 'v2': v2, 'n': len(pr), 'fid': fid,
                                        'unknown': unknown})
ORD = [kid for item, kid, emo in KIDS if item not in NOTE]
assert len(ORD) == sum(len(v) for v in OUTD.values()), 'every used item has a 1st prefecture'
json.dump({'by': OUTD, 'skip': NOTE, 'order': ORD}, open(OUT, 'w'), ensure_ascii=False, indent=0)
for pc in sorted(OUTD):
    print(PN[int(pc) - 1], [x['t'] for x in OUTD[pc]])
print('skip', NOTE)
