"""一次資料（sources ブランチの中身）から、ページに埋め込むデータ（data.json）を作る。
使い方: python3 build_data.py <sourcesのフォルダ> <出力data.json>
"""
import csv, io, json, math, re, subprocess, sys, unicodedata
from collections import defaultdict

SRC = sys.argv[1]
OUT = sys.argv[2]

# ---------- 名前・読み（総務省 全国地方公共団体コード） ----------
import openpyxl
def h2hira(s):
    s = unicodedata.normalize('NFKC', s)  # 半角カナ→全角カナ
    return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)

wb = openpyxl.load_workbook(f'{SRC}/raw/soumu_code_000925835.xlsx', read_only=True, data_only=True)
ws = wb.worksheets[0]
PREF = {}      # pc -> dict
CITY = {}      # 5桁コード -> (名前, よみ)
for row in ws.iter_rows(min_row=2, values_only=True):
    code6, pn, cn, pk, ck = row[:5]
    if not code6:
        continue
    c5 = str(code6)[:5]
    if cn is None:
        PREF[c5[:2]] = {'c': c5[:2], 'n': pn, 'k': h2hira(pk)}
    else:
        CITY[c5] = (cn, h2hira(ck))
assert len(PREF) == 47, len(PREF)

# 都道府県名の「都・道・府・県」は名前の最後の字（北海道は「道」）
for p in PREF.values():
    p['t'] = p['n'][-1]

# ---------- 面積（国土地理院 面積調 令和8年10月1日時点） ----------
rows = list(csv.reader(io.StringIO(open(f'{SRC}/raw/R8_10_mencho.csv', 'rb').read().decode('utf-8-sig'))))
hdr = rows[4]
assert hdr[4] == '令和8年10月1日(k㎡)', hdr[4]
for r in rows[5:]:
    if r[0].isdigit() and r[0].endswith('000') and not r[2] and not r[3]:
        pc = r[0].zfill(5)[:2]
        assert PREF[pc]['n'] == r[1], (PREF[pc]['n'], r[1])
        PREF[pc]['area'] = '{:,.2f}'.format(float(r[4]))
        PREF[pc]['aref'] = r[5] == '（参考値）'
        PREF[pc]['_a'] = float(r[4])
JAPAN_AREA = next(r[4] for r in rows[5:] if r[0] == '全国面積')
# 順位は参考資料（R8_10_sanko.pdf）の表から読む（自分で並べた順位と一致するか確かめる）
txt = subprocess.run(['pdftotext', '-layout', f'{SRC}/raw/R8_10_sanko.pdf', '-'], capture_output=True, text=True).stdout
rank = {}
for m in re.finditer(r'^\s*(\d+)\s+(\d\d)\s+(\S+)\s+(＊)?\s*([\d,]+\.\d\d)\s*$', txt, re.M):
    rank[m.group(2)] = (int(m.group(1)), m.group(5), bool(m.group(4)))
assert len(rank) == 47, len(rank)
mine = sorted(PREF, key=lambda pc: -PREF[pc]['_a'])
for i, pc in enumerate(mine):
    r, a, star = rank[pc]
    assert r == i + 1 and a == PREF[pc]['area'] and star == PREF[pc]['aref'], (pc, r, i + 1, a, PREF[pc]['area'])
    PREF[pc]['arank'] = r

# ---------- 人口（総務省統計局 令和7年国勢調査 人口等基本集計 第1-1表） ----------
wb = openpyxl.load_workbook(f'{SRC}/raw/kokusei2025_1-1.xlsx', read_only=True, data_only=True)
ws = wb.worksheets[0]
JAPAN_POP = None
for row in ws.iter_rows(min_row=16, max_col=8, values_only=True):
    code = str(row[5] or '')
    if row[0] != 'a':
        continue
    if code == '00000':
        JAPAN_POP = row[7]
    elif len(code) == 5 and code.endswith('000'):
        pc = code[:2]
        assert row[4] == f'{pc}_{PREF[pc]["n"]}', row[4]
        PREF[pc]['pop'] = int(row[7])
for i, pc in enumerate(sorted(PREF, key=lambda pc: -PREF[pc]['pop'])):
    PREF[pc]['prank'] = i + 1
assert sum(p['pop'] for p in PREF.values()) == JAPAN_POP, (sum(p['pop'] for p in PREF.values()), JAPAN_POP)

# ---------- 都道府県庁所在市（総務省統計局 小売物価統計調査 調査市町村 2025年1月現在） ----------
txt = subprocess.run(['pdftotext', '-layout', f'{SRC}/raw/shityou-k2025.pdf', '-'], capture_output=True, text=True).stdout
open(OUT.replace('.json', '_shityou.txt'), 'w').write(txt)
caps = {}
for pc, p in PREF.items():
    ms = [m.group(1) for m in re.finditer(r'(?:^|\s)' + re.escape(p['n']) + r'(?=\s+(\S+))', txt, re.M) if m.group(1) != p['n']]
    assert len(ms) == 1, (p['n'], ms)
    caps[pc] = ms[0]
CAPFIX = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
for pc, p in PREF.items():
    cap = CAPFIX.get(pc, {}).get('cap') or caps.get(pc)
    p['cap_src'] = caps.get(pc)
    p['cap'] = cap
    # 読みは総務省のコード表から（同じ都道府県の中で名前が一致する市）
    cands = [(c5, v) for c5, v in CITY.items() if c5[:2] == pc and v[0] == cap]
    if cands:
        p['capc'] = cands[0][0]
        p['capk'] = cands[0][1][1]
    else:
        p['capk'] = CAPFIX.get(pc, {}).get('capk')

json.dump({'PREF': PREF, 'JAPAN_AREA': JAPAN_AREA, 'JAPAN_POP': JAPAN_POP}, open(OUT, 'w'), ensure_ascii=False, indent=1)
for pc in sorted(PREF):
    p = PREF[pc]
    print(pc, p['n'], p['k'], p['t'], p['area'], '*' if p['aref'] else '', p['arank'], p['pop'], p['prank'], p.get('cap_src'), p['cap'], p.get('capk'))
print('全国', JAPAN_AREA, JAPAN_POP)
