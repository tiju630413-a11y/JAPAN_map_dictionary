"""data.json・geo.json・facts.json と template.html から index.html を作る。
使い方: python3 build_page.py <出力フォルダ> <PROVENANCE.tsv> [sourcesのフォルダ]
"""
import csv, html, json, os, re, subprocess, sys

OUTDIR, PROVF = sys.argv[1], sys.argv[2]
SRC = sys.argv[3] if len(sys.argv) > 3 else os.path.dirname(os.path.abspath(PROVF))
HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open('data.json'))
G = json.load(open('geo.json'))
FX = json.load(open('facts.json'))
RJ = json.load(open(os.path.join(HERE, 'regions.json')))
PREF = D['PREF']
PROV = {r['file']: r for r in csv.DictReader(open(PROVF), delimiter='\t')}
for _xp in filter(None, os.environ.get('XPROV', '').split(':')):   # ③ 世界の統計・特産果樹・Natural Earth など
    for _r in csv.DictReader(open(_xp), delimiter='\t'):
        PROV.setdefault(os.path.basename(_r['file']), _r)

# ---------- 地方（総務省統計局 家計調査の10地方）を PDF の文字で確かめる ----------
kt = subprocess.run(['pdftotext', '-layout', f'{SRC}/raw/facts/kakei2025_gaiyou.pdf', '-'], capture_output=True, text=True).stdout
seg = kt[kt.index('ア 地方'):kt.index('の10地方')]
PNAMES = [PREF[pc]['n'] for pc in sorted(PREF)]
tok = re.findall('(' + '|'.join([r['n'] + '･+' for r in RJ['R']] + sorted(PNAMES, key=len, reverse=True)) + ')', seg)
got, cur = {}, None
for t in tok:
    if '･' in t:
        cur = t.rstrip('･'); got[cur] = []
    else:
        got[cur].append(t)
for R in RJ['R']:
    assert got[R['n']] == [PREF[pc]['n'] for pc in R['pcs']], (R['n'], got.get(R['n']))
assert len(got) == 10

# ---------- 地方の地図の名前の位置（重ならないように作成者のプログラムで選ぶ） ----------
def short(p):
    return p['k'] if p['t'] == '道' else re.sub('(けん|ふ|と)$', '', p['k'])
def place_labels(R):
    x0, y0, w, h = G['RB'][R['k']]
    fs = w * 0.046
    placed, out = [], {}
    order = sorted(R['pcs'], key=lambda pc: G['LP'][pc][2])   # 小さい形から先に置く
    for pc in order:
        txt = short(PREF[pc])
        best = None
        for scale in (1.0, 0.84, 0.72):
            f = fs * scale
            bw, bh = len(txt) * f * 1.0 + f * 0.3, f * 1.25
            for x, y, d in G['LPC'][pc]:
                bx = (x - bw / 2, y - bh / 2, x + bw / 2, y + bh / 2)
                ov = sum(max(0, min(bx[2], q[2]) - max(bx[0], q[0])) * max(0, min(bx[3], q[3]) - max(bx[1], q[1])) for q in placed)
                outside = max(0, x0 - bx[0]) + max(0, bx[2] - (x0 + w)) + max(0, y0 - bx[1]) + max(0, bx[3] - (y0 + h))
                score = ov * 50 + outside * 200 - d * (2.0 if d > f * 0.6 else 0.5) - scale * f * 4
                if best is None or score < best[0]:
                    best = (score, x, y, f, bx, ov)
            if best[5] == 0:
                break
        placed.append(best[4])
        out[pc] = [round(best[1], 1), round(best[2], 1), round(best[3], 1)]
    return out
LAB = {R['k']: place_labels(R) for R in RJ['R']}
REG = {R['k']: R for R in RJ['R']}
RG_OF = {pc: R['k'] for R in RJ['R'] for pc in R['pcs']}
assert sorted(RG_OF) == sorted(PREF)

N03_URL = 'https://nlftp.mlit.go.jp/ksj/gml/datalist/KsjTmplt-N03-2026.html'
MEN_URL = 'https://www.gsi.go.jp/KOKUJYOHO/MENCHO-title.htm'
MEN_OLD = 'https://www.gsi.go.jp/KOKUJYOHO/OLD-MENCHO-title.htm'
MEN_PDF = 'https://www.gsi.go.jp/KOKUJYOHO/MENCHO/backnumber/GSI-menseki20261001.pdf'
MEN_RANK = 'https://www.gsi.go.jp/KOKUJYOHO/MENCHO/backnumber/R8_10_sanko.pdf'
MEN_CSV = 'https://www.gsi.go.jp/KOKUJYOHO/MENCHO/backnumber/R8_10_mencho.csv'
KOK_URL = 'https://www.e-stat.go.jp/stat-search/files?page=1&layout=datalist&toukei=00200521&tstat=000001230925&cycle=0&year=20250&month=24101210&tclass1=000001230926&tclass2=000001232187&stat_infid=000040506423'
KOK_GAIYO = 'https://www.stat.go.jp/data/kokusei/2025/gaiyou.html'
KOK_TOP = 'https://www.stat.go.jp/data/kokusei/2025/kekka.htm'
SHI_URL = 'https://www.stat.go.jp/data/kouri/doukou/pdf/shityou-k2025.pdf'
CODE_URL = 'https://www.soumu.go.jp/denshijiti/code.html'
TOKYO_URL = 'https://www.seisakukikaku.metro.tokyo.lg.jp/documents/d/seisakukikaku/-52'
BOUND_URL = 'https://nlftp.mlit.go.jp/ksj/gml/datalist/N03_Boundary_undetermined.pdf'
KSJ_TERMS = 'https://nlftp.mlit.go.jp/ksj/other/agreement_01.html'
GSI_TERMS = 'https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html'
STAT_TERMS = 'https://www.stat.go.jp/info/riyou.html'
STAT_CHUI = 'https://www.stat.go.jp/data/kokusei/2025/kekka/chuui-riyou.html'

def a(url, text=None):
    return f'<a href="{html.escape(url)}">{html.escape(text or url)}</a>'

ANOTE = {
    '01': '面積調 第Ⅲ章では、根室市の面積に歯舞群島 94.84 km² を含み、色丹村・泊村・留夜別村・留別村・紗那村・蘂取村を含む「北方地域（歯舞群島と☆の地域）の面積は5,003.05km²」とされている（北海道の面積にふくまれる）',
    '13': '面積調 第Ⅲ章では、小笠原村の面積に「西之島 2.89km²、火山列島及び沖ノ鳥島 39.16km²、南鳥島 1.47km²」を含む',
    '32': '面積調 第Ⅲ章では、隠岐の島町の面積に「竹島の面積 0.20km²」を含む',
    '47': '面積調 第Ⅲ章では、石垣市の面積に「尖閣諸島の面積 5.53km²」を含む',
}
PNOTE = {
    '01': f'国勢調査は「国勢調査施行規則第1条に規定する次の島」（歯舞群島、色丹島、国後島及び択捉島／島根県隠岐郡隠岐の島町にある竹島）を除く地域で行われた（{a(KOK_GAIYO, "総務省統計局「令和7年国勢調査の概要」")}）',
    '32': f'国勢調査は「国勢調査施行規則第1条に規定する次の島」（歯舞群島、色丹島、国後島及び択捉島／島根県隠岐郡隠岐の島町にある竹島）を除く地域で行われた（{a(KOK_GAIYO, "総務省統計局「令和7年国勢調査の概要」")}）',
}

YASAI_URL = 'https://www.e-stat.go.jp/stat-search/files?page=1&layout=datalist&lid=000001498449'
KAJU_URL = 'https://www.e-stat.go.jp/stat-search/files?page=1&layout=datalist&lid=000001498229'
FUTSU_URL = 'https://www.e-stat.go.jp/stat-search/files?page=1&layout=datalist&lid=000001468110'
SAKU_URL = 'https://www.maff.go.jp/j/tokei/kouhyou/sakumotu/index.html'
METI_URL = 'https://www.meti.go.jp/statistics/tyo/kkj/seizo_result.html'
KAKEI_URL = 'https://www.stat.go.jp/data/kakei/2025np/pdf/gaiyou.pdf'
HYAKU_URL = 'https://www.maff.go.jp/j/nousin/kouryu/kyodo_ryouri/index.html'
HYAKU_PDF = 'https://www.maff.go.jp/j/nousin/kouryu/kyodo_ryouri/attach/pdf/index-1.pdf'
UCHI_URL = 'https://www.maff.go.jp/j/keikaku/syokubunka/k_ryouri/index.html'
MAFF_TERMS = 'https://www.maff.go.jp/j/use/link.html'
ESTAT_TERMS = 'https://www.e-stat.go.jp/terms-of-use'
METI_TERMS = 'https://www.meti.go.jp/main/rules.html'
SRCNAME = {'yasai': '農林水産省「令和7年産 野菜生産出荷統計」表4', 'kaju': '農林水産省「令和7年産 果樹生産出荷統計」表3・表6', 'futsu': '農林水産省「令和7年産 作物統計（普通作物・飼料作物・工芸農作物）」'}

def capnote(p):
    pc = p['c']
    if pc == '13':
        return (f'新宿区（しんじゅくく）。東京都「東京都庁の位置を定める条例」（昭和60年10月1日 条例第71号）は、地方自治法第4条第1項にもとづき、都庁の位置を「東京都新宿区西新宿二丁目」と定めている（{a(TOKYO_URL, "東京都政策企画局の掲載ページ")}で確認。法的効力があるのは東京都例規集の日本語の条例）。'
                f'総務省統計局「小売物価統計調査 価格調査及び家賃調査の調査市町村（2025年1月現在）」の「都道府県庁所在市」の欄では、東京都は「区部」。読みは総務省「全国地方公共団体コード」の新宿区のカナ')
    return (f'{p["cap"]}（{p["capk"]}）。総務省統計局「小売物価統計調査 価格調査及び家賃調査の調査市町村（2025年1月現在）」の「都道府県庁所在市」の欄による。読みは総務省「全国地方公共団体コード」（令和6年1月1日更新）のカナをひらがなにしたもの')

KY = json.load(open('kyodo.json')) if os.path.exists('kyodo.json') else {}
KJ = json.load(open(os.environ.get('KAJU_JSON', 'kaju.json')))
TOKU_URL = 'https://www.e-stat.go.jp/stat-search/files?toukei=00500503&tstat=000001020907&cycle=7&tclass1=000001032892&tclass2=000001241456'
TOKU_MAFF = 'https://www.maff.go.jp/j/tokei/kouhyou/tokusan_kazyu/'
TOKU_TBL = {'000040426408': '2-2 種類別栽培状況（都道府県） 1）かんきつ類の果樹', '000040426410': '2-2 種類別栽培状況（都道府県） 2）かんきつ類以外の果樹【落葉果樹】', '000040426411': '2-2 種類別栽培状況（都道府県） 2）かんきつ類以外の果樹【常緑果樹】'}
def oku(v):  # 百万円 → 「○兆○億円」
    o = round(v / 100)
    c, r = divmod(o, 10000)
    return (f'{c}兆' if c else '') + (f'{r:,}億円' if r else '円')
def fnote(pc):
    out = []
    cr = FX['crops'].get(pc, [])
    if cr:
        def one(c):
            what = c['what'] if c['src'] == 'futsu' else '収穫量'
            how = {'zenkoku': '全国調査', 'shusan': '主産県調査（調べていない県をすべて合わせても1位の県より少ない）', 'kago_oki': '調査は鹿児島県と沖縄県だけ'}[c['scope']]
            if c['src'] == 'kaju':
                how += '。農林水産省の都道府県順位の表で1位'
            if c['item'] == '茶':
                how += '。生葉収穫量でも1位'
            return f'{c["item"]}（{what} {c["v"]:,.0f} t、{SRCNAME[c["src"]]}。{how}）'
        out.append(f'<dt>とれる もの</dt><dd>収穫量が全国で1位の品目：{"、".join(one(c) for c in cr)}。子ども向けの名前は作成者が言いかえたもの。カードには、作成者が決めた順で3つまで出す</dd>')
    ky = KY.get(pc)
    if ky:
        names = '、'.join(d['n'] for d in ky)
        hid = [d['n'] for d in ky if not d['ok']]
        out.append(f'<dt>りょうり</dt><dd>農林水産省「農山漁村の郷土料理百選」（平成19年12月選定）の{PREF[pc]["n"]}の料理：{names}（パンフレットの一覧表の順）。読みがなは同じ省の「うちの郷土料理」の料理のページなどで確かめた{("。読みを確かめられなかった " + "、".join(hid) + " は、カードの子ども向けの行には出していない") if hid else ""}</dd>')
    kj = KJ['by'].get(pc, [])
    if kj:
        def onek(x):
            return f'{x["item"]}（収穫量 {x["v"]:,.1f} t。2位は{x["p2"]} {x["v2"]:,.1f} t。表「{TOKU_TBL[x["fid"]]}」）'.replace('.0 t', ' t')
        out.append(f'<dt>とくさんの くだもの</dt><dd>農林水産省「令和5年産 特産果樹生産動態等調査」（e-Stat）のⅡ 特産果樹生産出荷実績調査で、収穫量が1位の品目：{"、".join(onek(x) for x in kj)}。子ども向けの名前は作成者が言いかえたもの。カードには、作成者が決めた順で3つまで出す</dd>')
    ind = FX['ind'][pc]
    out.append(f'<dt>こうじょう</dt><dd>製造品出荷額等がいちばん多い産業中分類は「{ind["name"]}」（{oku(ind["v"])}、この都道府県の製造業の {ind["share"]}%。2位は{ind["second"]}）。2024年の1年間の値。経済産業省・総務省「2025年経済構造実態調査（製造業事業所調査）」地域別統計表 第1表（全事業所、2026年7月29日公表）。子ども向けの言いかえは作成者による。秘匿された値があっても1位がかわらないことを確かめた</dd>')
    return ''.join(out)

P = []
for pc in sorted(PREF):
    p = PREF[pc]
    c = G['CARD'][pc]
    e = {'c': pc, 'n': p['n'], 'k': p['k'], 't': p['t'], 'cap': p['cap'], 'capk': p['capk'],
         'area': p['area'], 'aref': 1 if p['aref'] else 0, 'ar': p['arank'], 'pop': p['pop'], 'pr': p['prank'],
         'col': G['COL'][pc], 'ring': G['RING'][pc], 'm': c['main'], 'ti': c['tile'], 'map': G['MAP'][pc], 'md': G['MAPDOTS'].get(pc, []),
         'capnote': capnote(p), 'rg': RG_OF[pc], 'nb': sorted(G['NB'].get(pc, {})), 'lp': G['LP'][pc],
         'tk': c['tk'], 'akm': c['akm'], 'ac': p['_a']}
    if 'all' in c:
        e['a'] = c['all']
    cr = FX['crops'].get(pc, [])
    if cr:
        e['cr'] = [{'t': x['t'], 'e': x['e']} for x in cr]
    ky = [d for d in KY.get(pc, []) if d['ok']]
    if ky:
        e['fd'] = [{'h': d.get('h') or d['n']} for d in ky]
    e['ind'] = {'t': FX['ind'][pc]['t'], 'e': FX['ind'][pc]['e']}
    if KJ['by'].get(pc):
        e['kj'] = [{'t': x['t'], 'e': x['e']} for x in KJ['by'][pc]]
    e['fnote'] = fnote(pc)
    if pc in ANOTE:
        e['anote'] = ANOTE[pc]
    if pc in PNOTE:
        e['pnote'] = PNOTE[pc]
    P.append(e)

W, H = G['W'], G['H']
F = G['frames']
frames = [
    dict(F['SW'], label='おきなわ・あまみ などの しま', tx=F['SW']['x'] + 12, ty=F['SW']['y'] + 32, ta='start'),
    dict(F['OG'], label='おがさわら などの しま', tx=F['OG']['x'] + F['OG']['w'] - 12, ty=F['OG']['y'] + F['OG']['h'] - 14, ta='end'),
]
MAPD = {'W': W, 'H': H, 'vb': f'0 0 {W:g} {H}', 'frames': frames}

# 地図の記号（グレーの日本・枠つき）と、アイコン用（本図だけ）
r = W * 0.0045
sym = ''.join(f'<rect x="{f["x"]}" y="{f["y"]}" width="{f["w"]}" height="{f["h"]}" rx="8" style="fill:none;stroke:var(--sub);stroke-width:1px;vector-effect:non-scaling-stroke"/>' for f in frames)
sym += '<g style="fill:var(--land);stroke:var(--edge);stroke-width:.6px;stroke-linejoin:round">' + ''.join(
    f'<path d="{e["map"]}" style="vector-effect:non-scaling-stroke"/>' + ''.join(f'<circle cx="{x}" cy="{y}" r="{r:.1f}"/>' for x, y in e['md']) for e in P) + '</g>'
# 本図だけ（枠の中の島は入れない）: 北海道〜九州が入るように切りとる
mvb = (0, 0, round(W), H)
symm = ''.join(f'<rect x="{f["x"]}" y="{f["y"]}" width="{f["w"]}" height="{f["h"]}" rx="10" style="fill:none;stroke:currentColor;stroke-width:8px;opacity:.5"/>' for f in frames)
symm += '<g style="fill:currentColor;stroke:currentColor;stroke-width:4px;stroke-linejoin:round">' + ''.join(f'<path d="{e["map"]}"/>' + ''.join(f'<circle cx="{x}" cy="{y}" r="7"/>' for x, y in e['md']) for e in P) + '</g>'

def table_rows():
    rows = []
    for e in P:
        rows.append(f'<tr><td>{e["c"]}</td><td>{e["n"]}</td><td>{REG[e["rg"]]["n"]}</td><td>{e["area"]}{"＊" if e["aref"] else ""}</td><td>{e["ar"]}</td><td>{e["pop"]:,}</td><td>{e["pr"]}</td><td>{"新宿区" if e["c"]=="13" else e["cap"]}</td></tr>')
    return ''.join(rows)

def prov_rows():
    out = []
    for fn, r in PROV.items():
        out.append(f'<li>{html.escape(fn)}：{a(r["url"])}（取得 {r["fetched_utc"][:10]}、{int(r["bytes"]):,} バイト、sha256 {r["sha256"][:16]}…{("、サーバーの更新日時 " + html.escape(r["last_modified"])) if r["last_modified"] else ""}）</li>')
    return ''.join(out)

# ---------- ② 国・国旗（build_world.py が作った world.json） ----------
WJ = json.load(open(os.environ.get('WORLD_JSON', 'world.json')))
WC, WRG = WJ['C'], WJ['R']
W2_EXTRA = {}
for _l in open(os.path.join(HERE, 'wdata', 'kiso_extra.tsv'), encoding='utf-8'):
    if _l.strip():
        _s, _k, _v = _l.rstrip('\n').split('\t'); W2_EXTRA.setdefault(_s, {})[_k] = _v
WRN = {r['k']: r for r in WRG}
AREA_IDX = 'https://www.mofa.go.jp/mofaj/area/index.html'
KIDS_BASIC = 'https://www.mofa.go.jp/mofaj/kids/ichiran/basic.html'
KIDS_KOKKI = 'https://www.mofa.go.jp/mofaj/kids/kokki/list.html'
KIDS_SCHOOL_CN = 'https://www.mofa.go.jp/mofaj/kids/kuni/guangzhou_ch_2016.html'
MOFA_TERMS = 'https://www.mofa.go.jp/mofaj/annai/legalmatters/index.html'
JOYO_URL = 'https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/kanji/index.html'
TOUBEN_URL = 'https://www.shugiin.go.jp/internet/itdb_shitsumon.nsf/html/shitsumon/b171570.htm'
LAW_URL = 'https://laws.e-gov.go.jp/law/411AC0000000127'
EGOV_TERMS = 'https://laws.e-gov.go.jp/terms/'
COMMONS_API = 'https://commons.wikimedia.org/w/api.php'
REGION_URL = {k: f'https://www.mofa.go.jp/mofaj/area/{k}.html' for k in WRN}
WNOTE = {  # キッズ外務省「世界の国々」の注の要旨（作成者がまとめたもの）
    'afghanistan': '国名・国旗は外務省のページの表示による。キッズ外務省の注：2021年8月にタリバーンがカブールを制圧し、9月に「暫定政権」の樹立を発表した。日本はこれをアフガニスタンを正統に代表する政府として扱っていない（要旨）。基礎データのページの日付は令和3年5月14日',
    'yemen': 'キッズ外務省の注：2015年以降、反政府勢力のホーシー派がサヌアを制圧し、イエメン政府はアデンを暫定首都に指定した（要旨）',
    'israel': 'キッズ外務省の注：日本を含む国際社会の大多数は、エルサレムを首都として認めていない（要旨）。このため、子ども向けの行には首都を出していない',
    'singapore': '基礎データ・キッズ外務省の表とも首都の欄がないため、子ども向けの行には首都を出していない',
    'vatican': '基礎データ・キッズ外務省の表とも首都の欄がないため、子ども向けの行には首都を出していない',
    'monaco': '基礎データに首都の項目がないため、子ども向けの行には首都を出していない',
    'nz': '子ども向けの行は「市」をつけない（キッズ外務省の表の書き方）', 'portugal': '子ども向けの行は「市」をつけない（キッズ外務省の表の書き方）',
    'albania': '子ども向けの行は、キッズ外務省の表の書き方（ティラナ）',
    'honduras': '国旗は外務省「世界の国旗」の画像と同じ色合い（ターコイズの青）の Commons の画像を使った',
    'bolivia': '国旗は外務省「世界の国旗」の画像と同じ、国章の入った旗', 'costarica': '国旗は外務省「世界の国旗」の画像と同じ、国章の入った旗',
    'venezuela': '国旗は外務省「世界の国旗」の画像と同じ、国章の入った旗',
}
RS = {'kids': 'キッズ外務省', 'joyo': '常用漢字表', 'touben': '内閣の答弁書（衆議院 質問第570号、平成21年6月30日）：「にっぽん」「にほん」はいずれも広く通用', 'soumu': '総務省「全国地方公共団体コード」（東京都＝とうきょうと）'}
NAME_SRC = {'usa': 'kids', 'china': 'kids', 'korea': 'kids', 'uk': 'kids', 'macedonia': 'joyo', 'easttimor': 'joyo', 's_africa': 'joyo', 's_sudan': 'joyo', 'c_dominica': 'joyo',
            'dominican_r': 'kids', 'congokyo': 'kids', 'congomin': 'kids', 'eq_guinea': 'kids', 'car': 'kids', 'uae': 'kids', 'svg': 'kids', 'cook': 'kids', 'solomon': 'kids', 'japan': 'touben'}
CAP_SRC = {'guatemala': 'joyo', 'bahrain': 'joyo', 'china': 'kids', 'japan': 'soumu'}
ruby_pairs = lambda m: re.findall(r'\{([^|}]+)\|([^}]+)\}', m)
for c in WC:
    parts = []
    if ruby_pairs(c['n']):
        parts.append('国名の ' + '・'.join(f'{a}（{b}）' for a, b in ruby_pairs(c['n'])) + '：' + RS[NAME_SRC[c['s']]])
    if ruby_pairs(c['cap']):
        parts.append('首都の ' + '・'.join(f'{a}（{b}）' for a, b in ruby_pairs(c['cap'])) + '：' + RS[CAP_SRC[c['s']]] + ('（「世界の学校」広州編）' if c['s'] == 'china' else ''))
    c['rs'] = '。'.join(parts) if parts else '漢字なし'
    c['nt'] = WNOTE.get(c['s'], '')
    if c['f'].get('law'):
        c['f']['law'] = WJ['law']['num']
    else:
        ar = c['f']['a']
        ar = re.sub(r'(Unknown author)+', 'Unknown author', ar)
        if re.search(r'file history', ar, re.I) or not ar:
            ar = 'Commons のファイルの履歴のとおり'
        c['f']['a'] = ar if len(ar) <= 70 else ar[:68] + '…'
    core = lambda x: re.split(r'[（(　 ]', re.sub(r'^首都', '', x))[0].strip()
    c['kdiff'] = c['kcap'] if c['s'] != 'japan' and c['kcap'] and core(c['capfull']) != re.split(r'[（(]', c['kcap'])[0] else ''
    for k in ['kn', 'note', 'bytes', 'kcap']:
        c.pop(k, None)
assert sum(1 for c in WC if c['s'] != 'japan') == 195
W2 = json.load(open(os.environ.get('WORLD2_JSON', 'world2.json')))
WMJ = json.load(open(os.environ.get('WMAP_JSON', 'wmap.json')))
SEKAI_URL = 'https://www.stat.go.jp/data/sekai/0116.htm'
SEKAI_PDF = 'https://www.stat.go.jp/data/sekai/pdf/2026al.pdf'
KIDS_AISATSU = 'https://www.mofa.go.jp/mofaj/kids/aisatsu/index.html'
NE_URL = 'https://www.naturalearthdata.com/'
NE_TERMS = 'https://www.naturalearthdata.com/about/terms-of-use/'
NE_GH = 'https://github.com/nvkelso/natural-earth-vector'
KURIL_URL = 'https://www.shugiin.go.jp/internet/itdb_shitsumon.nsf/html/shitsumon/b164022.htm'
TSUKA_URL = 'https://laws.e-gov.go.jp/law/362AC0000000042'
AREA_NOTE = {'uae': 'a 陸地のみ', 'mauritius': 'f 一部地域を除く', 'kiribati': 'a 陸地のみ／f 一部地域を除く'}
SUPT = {'area': '面積が いちばん大きい', 'pop': '推計人口が いちばん多い', 'small': '面積が いちばん小さい', 'fewest': '推計人口が いちばん少ない'}
FTN = {'red': 'あか', 'blue': 'あお', 'white': 'しろ', 'green': 'みどり', 'yellow': 'きいろ', 'black': 'くろ', 'sun': 'たいよう', 'moon': 'つき', 'star': 'ほし', 'cross': 'じゅうじ', 'animal': 'どうぶつ・とり'}
FTJ = {'red': '赤', 'blue': '青', 'white': '白', 'green': '緑', 'yellow': '黄', 'black': '黒', 'sun': '太陽', 'moon': '月', 'star': '星', 'cross': '十字', 'animal': '動物・鳥'}
for c in WC:
    s2 = c['s']; x = W2['C'][s2]
    for k in ['wa', 'was', 'war', 'wp', 'wps', 'wpr', 'ft']:
        c[k] = x[k]
    if 'sup' in x: c['sup'] = x['sup']
    if 'top' in x: c['top'] = [{'t': t['t'], 'e': t['e'], 'an': 1 if t['an'] else 0} for t in x['top']]
    L = x.get('lang')
    if L:
        c['lang'] = {'k': L['k'], 'more': 1 if L['more'] else 0, 'first': L['first']}
        if L['hi']:
            c['lang']['hi'] = {'l': L['hi']['l'], 'h': L['hi']['h'][:2], 't': L['hi']['t'][:2]}
    if x.get('ind'):
        c['ind'] = [{'k': i['k']} for i in x['ind']]
    if x.get('cur') and x['cur'].get('k'):
        c['cur'] = {'k': x['cur']['k']}
    tops = x.get('top', [])
    # おとな向けの こんきょ：文は JS で組み立てる（ここでは 変わる部分だけ）
    if L and L['hi']:
        c['lang']['hi'] = {'l': L['hi']['l'], 'h': L['hi']['h'], 't': L['hi']['t'], 'note': L['hi']['note']}
    if tops:
        c['top'] = [{'t': t['t'], 'e': t['e'], 'an': 1 if t['an'] else 0, 'item': t['item'], 'v': t['v'], 'u': t['u'].strip('()'), 'v2': t['v2'], 'n2': t['n2']} for t in tops]
    if x.get('kiso'):
        c['kt'] = [x['kiso']['lang'], x['kiso']['ind'], x['kiso']['cur']]
    if s2 in W2_EXTRA:
        c['xt'] = W2_EXTRA[s2]
    if s2 in AREA_NOTE:
        c['an2'] = AREA_NOTE[s2]
    sh = WMJ['sh'].get(s2)
    if sh and sh['om']:
        c['om'] = sh['om']
WMOUT = {k: WMJ[k] for k in ['W', 'H', 'Q', 'm', 'box', 'gray', 'und', 'sh']}
WMOUT['sh'] = {k: {kk: v[kk] for kk in ['d', 'dots', 'vb', 'km', 'akm']} for k, v in WMJ['sh'].items()}
W2_N_TOP = sum(1 for c in WC if c.get('top'))
W2_N_HI = sum(1 for c in WC if c.get('lang', {}).get('hi'))
W2_N_IND = sum(1 for c in WC if c.get('ind'))
W2_N_CUR = sum(1 for c in WC if c.get('cur'))
W2_N_SH = len(WMJ['sh'])
W2_N_OM = sum(1 for v in WMJ['sh'].values() if v['om'])
KJ_N = sum(len(v) for v in KJ['by'].values())
lic = {}
for c in WC:
    if 'l' in c['f']:
        lic[c['f']['l']] = lic.get(c['f']['l'], 0) + 1


def wtable():
    out = []
    for c in WC:
        out.append(f'<tr><td>{html.escape(WRN[c["r"]]["n"])}</td><td>{html.escape(c["np"])}</td><td>{html.escape(c["kpn"])}</td><td>{html.escape(c["capfull"])}</td><td>{html.escape(c["capdt"])}</td></tr>')
    return ''.join(out)


def ftable():
    out = []
    for c in WC:
        f = c['f']
        if f.get('law'):
            out.append(f'<tr><td>{html.escape(c["np"])}</td><td>{a(LAW_URL, "法律の寸法で作成者が描いた")}</td><td>—</td><td>—</td></tr>')
        else:
            out.append(f'<tr><td>{html.escape(c["np"])}</td><td>{a(f["u"], f["t"])}</td><td>{html.escape(f["l"])}</td><td>{html.escape(f["a"][:80])}</td></tr>')
    return ''.join(out)


ADULT = f'''<h2 id="ah">おとなの かたへ</h2>
<p class="alead">この ずかんの きまり、たしかめた こと、まだ たしかめて いない こと、出典を まとめました。カードごとの根拠は、各カードの「おとなの かたへ（こんきょ）」にあります。</p>
<section class="aset" id="aset" aria-labelledby="aseth">
<h3 id="aseth">せってい（おとな だけ）</h3>
<p class="anote">子どもが触って変わらないように、開くときに簡単な足し算を聞きます（本当の鍵ではありません）。設定はこのブラウザの中だけに残ります。</p>
<button class="setopen" id="setopen">せっていを ひらく</button>
<div class="setbody" id="setbody" hidden>
<h4>おしまいタイマー</h4>
<p class="anote">時間を選んで「スタート」。時間になると「きょうは おしまい」の画面になり、大人が開けるまで戻れません。ページを閉じても時計は進みます。日付が変わると元に戻ります。終わる1分前に「もうすぐ おしまい」を出します。</p>
<div class="tmins" id="tmins" role="group" aria-label="じかん"><button data-min="5">5ふん</button><button data-min="10">10ぷん</button><button data-min="15">15ふん</button><button data-min="20">20ぷん</button><button data-min="30">30ぷん</button></div>
<div class="trow"><button class="tgo" id="tstart">スタート</button><button class="tno" id="tstop">とめる</button><button class="tno" id="setclose">せっていを とじる</button></div>
<p class="tstat" id="tstat" aria-live="polite"></p>
<h4>うちの けん</h4>
<p class="anote">えらぶと、日本地図と いちらんに 🏠 が出て、カードに「うちの けんより ひろくて、ひとが おおい よ」のような くらべる一言が出ます。クイズ「どっち？」にも よく出ます。このブラウザの中だけに残り、どこにも送りません。</p>
<select class="hsel" id="homesel" aria-label="うちの けん"><option value="">えらばない</option>{''.join(f'<option value="{e["c"]}">{e["c"]} {e["n"]}</option>' for e in P)}</select>
<p class="tstat" id="homestat" aria-live="polite"></p>
</div>
</section>
<nav class="atoc" aria-label="もくじ"><button data-a="a-zentai">ぜんたい</button><button data-a="a-chizu">ちず</button><button data-a="a-chiho">ちほう</button><button data-a="a-tonari">となり</button><button data-a="a-yumei">ゆうめいな もの</button><button data-a="a-quiz">クイズ</button><button data-a="a-menseki">めんせき</button><button data-a="a-jinko">じんこう</button><button data-a="a-kencho">けんちょう</button><button data-a="a-ichiran">いちらん表</button><button data-a="a-sekai">せかいの くに</button><button data-a="a-toku">くにの とくちょう</button><button data-a="a-wmap">せかいちず</button><button data-a="a-kokki">こっき</button><button data-a="a-kuni">くにの 表</button><button data-a="a-tsukai">つかいかた</button><button data-a="a-src">出典</button></nav>
<div class="in">
<section class="acat" id="a-zentai"><h3>ぜんたい</h3>
<h4>きまり</h4><ul>
<li>国（国土交通省・国土地理院・総務省・農林水産省・経済産業省・外務省）の公式資料と、法令・都の条例で確かめられたことだけを載せる。確かめられないことは載せない（外国の国旗の画像は Wikimedia Commons）</li>
<li>子ども向けの一言は、確かめた事実（都道府県庁のある市区、収穫量1位の農作物、郷土料理百選の料理、製造品出荷額がいちばん多い産業）だけを、作成者がひらがなで言い換えたもの。漢字には ふりがなを つける。ふりがなを公式の資料で確かめられない料理名は、子ども向けの行には出さない</li>
<li>このページは、国や都道府県・外国の政府が作ったものではありません。国旗は、それぞれの国の政府が関わっているという意味で使ってはいません</li>
</ul>
<h4 class="done">たしかめた こと（2026年12月23日）</h4><ul>
<li>47都道府県の名前・読み・都道府県コードを、総務省「全国地方公共団体コード」で照合</li>
<li>面積は国土地理院の面積調（令和8年10月1日時点、令和8年12月18日公表）のCSVの値と、同じ面積調の参考資料「都道府県別面積の順位」の値・順位・＊印が、47都道府県すべてで一致することを確かめた</li>
<li>人口は令和7年国勢調査 人口等基本集計 第1-1表の値。47都道府県の合計が全国の人口（{D["JAPAN_POP"]:,} 人）と一致することを確かめた</li>
<li>都道府県庁所在地は、総務省統計局の資料の「都道府県庁所在市」の欄で47都道府県すべてを確認。東京都は条例で新宿区と確認</li>
<li>地方の分け方（10地方）は、家計調査の概要（PDF）の文字から47都道府県すべての所属を読みとり、このページの分け方と一致することを確かめた</li>
<li>農作物の1位は、表の値から作成者が並べたもの。果樹は農林水産省の「都道府県順位」の表の1位と一致することを確かめた。主産県（調査の対象の県）だけの品目は、全国の値から見て、調べていない県が1位になることがないものだけを載せた</li>
<li>工業は、秘匿（X など）された値を全部ほかの1つの業種に足しても1位がかわらないことを、47都道府県すべてで確かめた</li>
</ul>
<h4 class="todo">まだ たしかめて いない こと</h4><ul>
<li>各道府県の「庁の位置を定める条例」は、東京都のもの以外は一つずつ見ていない（統計局の資料による）</li>
<li>地方の分け方は法令で一つに決まっていない。このページは統計局の家計調査の10地方を使っている（学校で習う8地方区分とはちがう）</li>
<li>郷土料理百選は平成19年（2007年）の選定。その後の変化は反映していない</li>
<li>農作物の1位がない都道府県は、使った品目（下の「ゆうめいな もの」）の中に1位がないだけで、作物そのものがないという意味ではない</li>
</ul>
</section>
<section class="acat" id="a-chizu"><h3>ちず（都道府県の形）</h3>
<h4>出典と加工</h4><ul>
<li>{a(N03_URL, "「国土数値情報（行政区域データ）」（国土交通省）")}を加工して作成。2026年（令和8年）版、データ基準年月日 2026年1月1日。使用許諾条件はオープンデータ（CC BY 4.0）。原典資料は国土地理院「数値地図（国土基本情報）」ほか。同データの原典表示：「測量法に基づく国土地理院長承認（複製）R 7JHf 351」</li>
<li>加工：全国の市区町村の区域を、全国地方公共団体コードの上2桁（都道府県コード）でまとめて47の形にし、線を簡略化した（カードは約200 m、いちらんの小さな絵は約600 m、日本地図は約1.5 km の間隔。mapshaper を使用）。日本地図では 2 km² 未満、カードでは 0.2 km² 未満の島は形を描かず、近くに大きな島がないものだけを丸い点で位置を示した（点の大きさは島の大きさではない）。陸に囲まれた小さなかけらと、簡略化でできた細いすき間は描いていない</li>
<li>日本の範囲は、原典の国土地理院の地図のとおり。北方領土（歯舞群島・色丹島・国後島・択捉島）、竹島、尖閣諸島、沖ノ鳥島、南鳥島を含む</li>
<li>図法：経緯度をそのまま縦横にのばした簡単な図法（正距円筒図法）。日本地図は北緯37.5度、カードはそれぞれの都道府県のまん中の緯度で東西の縮尺を合わせた。方位・距離・面積は正確ではない</li>
<li>日本地図の左上の枠は、沖縄県と、鹿児島県のうち北緯30度より南の島。右下の枠は、東京都のうち北緯28度より南の島（小笠原諸島。沖ノ鳥島・南鳥島を含む）。枠の中は本図と縮尺がちがう</li>
<li>色は、となりあう都道府県が同じ色にならないように作成者がつけたもので、意味はない</li>
<li>国土数値情報では、境界が決まっていない所は暫定の境界線で描かれている（{a(BOUND_URL, "暫定境界線一覧")}）。所属未定地は都道府県コードで各都道府県の形に入れた</li>
</ul>
</section>
<section class="acat" id="a-chiho"><h3>ちほう（地方の分け方）</h3><ul>
<li>{a(KAKEI_URL, "総務省統計局「家計調査年報（家計収支編）2025年 家計調査の概要」")}の「地方」の区分（10地方）を使った：{"／".join(R["n"] + "（" + "・".join(PREF[pc]["n"] for pc in R["pcs"]) + "）" for R in RJ["R"])}</li>
<li>この区分では、山梨県と長野県は「関東」、新潟県は「北陸」、静岡県は「東海」に入る。学校で習う8地方区分や、国のほかの統計の区分とはちがう</li>
<li>「いちらん」の上の「ちほう」のタブで、その地方の都道府県だけを地図とカードで見られる。地方の地図は、その地方のまわりを大きくしたもので、沖縄は左上の枠の中を大きくしている</li>
</ul></section>
<section class="acat" id="a-tonari"><h3>となり（となりの けん）</h3><ul>
<li>陸の境界線を接している都道府県。{a(N03_URL, "「国土数値情報（行政区域データ）」")}を都道府県ごとにまとめ、約200 m の間隔に簡略化した線（0.2 km² 未満の島を除く）で、2つの都道府県が共有する境界線を作成者が数えた。全部で {sum(len(v) for v in G["NB"].values()) // 2} 組</li>
<li>海をへだてたもの（たとえば 兵庫県と徳島県）は入れていない。岡山県と香川県は、瀬戸内海の井島（石島）の上に陸の境界線があるため「となり」に入る</li>
<li>北海道と沖縄県は、陸でとなりあう都道府県がない</li>
</ul></section>
<section class="acat" id="a-yumei"><h3>ゆうめいな もの</h3>
<h4>とれる もの（農作物の収穫量1位）</h4><ul>
<li>農林水産省「作物統計調査」の令和7年産の確報：{a(YASAI_URL, "野菜生産出荷統計（e-Stat、2026年12月22日公開）")}の表4（都道府県・品目別）、{a(KAJU_URL, "果樹生産出荷統計（e-Stat、2026年12月22日公開）")}の表3・表6（都道府県順位）、{a(FUTSU_URL, "作物統計（普通作物・飼料作物・工芸農作物）")}の都道府県別の表</li>
<li>使った品目（カードに出す順）：{"、".join(FX["order"])}。茶は荒茶生産量（生葉収穫量でも同じ県が1位）、水稲は主食用の収穫量</li>
<li>野菜は令和7年産が全国調査の年。果樹・かんしょ・茶・小豆・いんげん・らっかせい・こんにゃくいもは主産県（直近の全国調査で作付面積の上位、全国のおおむね8割までの県など）だけを調べている。さとうきびは鹿児島県と沖縄県だけを調べている</li>
<li>主産県だけの品目も、全国の値から表の県の値を引いた残り（調べていない県をすべて合わせた量）が1位の県より少ないことを確かめ、1位がかわらないものだけを載せた（全品目で確かめた）</li>
<li>1位の県だけの調査になっている品目（てんさい＝北海道、パインアップル＝沖縄県、い＝熊本県）は、くらべられないので入れていない</li>
<li>1位がない都道府県：{"、".join(PREF[pc]["n"] for pc in sorted(PREF) if pc not in FX["crops"])}（使った品目の中に1位がない）</li>
</ul>
<h4>とくさんの くだもの（特産果樹の収穫量1位）</h4><ul>
<li>{a(TOKU_URL, "農林水産省「令和5年産 特産果樹生産動態等調査」")}（e-Stat、2026年3月18日公開）のⅡ 特産果樹生産出荷実績調査、表番号2-2「種類別栽培状況（都道府県）」の表（かんきつ類の果樹、かんきつ類以外の果樹【落葉果樹】【常緑果樹】）。{a(TOKU_MAFF, "農林水産省の調査のページ")}</li>
<li>使った品目（カードに出す順）：{"、".join(KJ["order"])}（表の品目名を作成者がひらがな・カタカナで言いかえた）</li>
<li>収穫量が2位より多い県だけを1位とした。数字のない県（「・・・」）がある品目は、「計」から数字のある県を引いた残りを全部2位に足しても1位がかわらないときだけ。県が1つしかない品目（パインアップル・アケビ・ナツメ・アセローラ・スターフルーツ・グァバ）は、くらべられないので入れていない。あわせて{KJ_N}品目</li>
<li>上の「とれる もの」（作物統計調査）とは別の調査なので、同じ くだものが両方に出ることはない（作物統計で調べている品目は使っていない）</li>
</ul>
<h4>りょうり（郷土料理）</h4><ul>
<li>{a(HYAKU_URL, "農林水産省「農山漁村の郷土料理百選」")}（平成19年12月に農林水産省が選定、99品）。{a(HYAKU_PDF, "パンフレット（分割版1）")}の「農山漁村の郷土料理百選 一覧」の表から、作成者が書き写した</li>
<li>読みがなは、同じ省の{a(UCHI_URL, "「うちの郷土料理」")}の料理のページの見出し（例：「いちご煮（いちごに）」）と、百選の表にある読み（治部（じぶ）煮 など）で確かめた。確かめられなかった料理は、カードの子ども向けの行には出さず、「おとなの かたへ」にだけ書いた</li>
</ul>
<h4>こうじょう（工業）</h4><ul>
<li>{a(METI_URL, "経済産業省・総務省「2025年経済構造実態調査（製造業事業所調査）」")}地域別統計表 第1表（全事業所、2026年7月29日公表）。2024年1年間の製造品出荷額等が、その都道府県でいちばん多い産業中分類</li>
<li>子ども向けの言いかえ（作成者による）：{"、".join(f"{v[0]}＝{k}" for k, v in sorted({FX["ind"][pc]["name"]: (FX["ind"][pc]["t"],) for pc in FX["ind"]}.items(), key=lambda x: x[1]))}</li>
<li>金額で比べたもので、つくった数や重さではない</li>
</ul></section>
<section class="acat" id="a-quiz"><h3>クイズ</h3><ul>
<li>「どれ？」：名前を聞いて、2〜4まいの絵から えらぶ。「なあに？」：絵を見て名前をあてる</li>
<li>「どこ？」：名前を聞いて、地図の都道府県をタップする。「ちほうで」は その都道府県の地方（上の10地方）のあたりを大きく見せる（北海道と沖縄県は日本全体）。2回まちがえると、こたえの場所に赤い輪が出る</li>
<li>「どれ？」「なあに？」の「せかい」の「かたち」は国の形（下の「せかいちず」。形のない小さな国は出ない）、「ちず」は世界地図で その国に色と赤い輪をつけたもの</li>
<li>「どっち？」の「くにの ひろさ」：2つの国の形を同じ縮尺（1 km あたりの大きさをそろえた）で並べ、広いほうをえらぶ。こたえは この図鑑の面積（「世界の統計2026」表2-4、スーダン・コソボは基礎データ）で決め、面積が1.5倍以上40倍以下ちがい、かつ描いた部分の面積の順も同じ（1.3倍以上）組だけを出す。「くにの ひと」：2つの国旗を並べ、人口が多いほうをえらぶ。同じ表の推計人口（2024年）で、1.5倍以上40倍以下ちがう組だけ。どちらも日本がよく出る</li>
<li>「あいさつ」：キッズ外務省「世界のあいさつ」の「こんにちは」のカタカナを見せて、3つの国旗から えらぶ。こたえの国は、基礎データの はじめの言語が その言語の国（下の「くにの とくちょう」）。ほかの えらびしは、あいさつが分かっている国のうち、「言語」の欄に その言語の名前が書かれていない国で、「こんにちは」のカタカナも ちがう国だけ。同じカタカナの言語が ほかにもあるとき（「ハロー」＝英語・オランダ語 など）は、その どの言語も書かれていない国だけ。言語をえらんでから国をえらぶので、使う国の多い言語ばかりは出ない</li>
<li>「どっち？」の「けんの ひろさ」：2つの都道府県の形を、同じ縮尺（それぞれの形の縮尺から1 km あたりの大きさをそろえた）で並べ、大きいほうをえらぶ。こたえは国土地理院の面積で決め、面積が1.5倍以上ちがい、かつ描いた形の大きさの順も同じ組だけを出す。遠くの島は描いていない場合がある</li>
</ul></section>
<section class="acat" id="a-menseki"><h3>めんせき</h3><ul>
<li>{a(MEN_URL, "国土地理院「令和8年全国都道府県市区町村別面積調（10月1日時点）」")}（令和8年12月18日公表、国土地理院技術資料 E2-No.94）。値は{a(MEN_CSV, "CSV")}、順位は{a(MEN_RANK, "参考資料「都道府県別面積の順位」")}による</li>
<li>面積調の説明：電子国土基本図の海岸線と行政界で囲まれた地域の面積。海岸線は満潮時の水涯線で、河川・湖沼は陸にふくむ</li>
<li>「＊」は、境界未定地域を含む都道府県の「参考値（便宜上の概算数値）」（参考資料の注記）</li>
<li>全国の面積は {float(D["JAPAN_AREA"]):,.2f} km²。都道府県ごとに四捨五入しているため、47都道府県の合計（{sum(float(e["area"].replace(",","")) for e in P):,.2f} km²）とは一致しない（面積調の注記）</li>
</ul></section>
<section class="acat" id="a-jinko"><h3>じんこう</h3><ul>
<li>{a(KOK_URL, "総務省統計局「令和7年国勢調査 人口等基本集計」第1-1表")}（e-Stat、2026年9月29日公開。確定した集計）。2025年（令和7年）10月1日現在の人口</li>
<li>順位は、作成者が同じ表の47都道府県の人口を多い順に並べたもの</li>
<li>国勢調査は「国勢調査施行規則第1条に規定する次の島」（歯舞群島、色丹島、国後島及び択捉島／島根県隠岐郡隠岐の島町にある竹島）を除く地域で行われた（{a(KOK_GAIYO, "統計局「令和7年国勢調査の概要」")}）</li>
</ul></section>
<section class="acat" id="a-kencho"><h3>けんちょう（都道府県庁の所在地）</h3><ul>
<li>都道府県庁の位置は、地方自治法第4条第1項にもとづき各都道府県の条例で定められる（東京都の条例の前文で確認）</li>
<li>カードの市は、{a(SHI_URL, "総務省統計局「小売物価統計調査 価格調査及び家賃調査の調査市町村（2025年1月現在）」")}の「都道府県庁所在市」の欄による</li>
<li>東京都は、同じ欄では「区部」。都庁の位置は{a(TOKYO_URL, "東京都「東京都庁の位置を定める条例」")}（昭和60年条例第71号）で「東京都新宿区西新宿二丁目」</li>
<li>読みは{a(CODE_URL, "総務省「全国地方公共団体コード」")}（令和6年1月1日更新）のカナを、作成者がひらがなに直したもの</li>
</ul></section>
<section class="acat" id="a-ichiran"><h3>いちらん表</h3>
<div class="tscroll"><table><thead><tr><th>コード</th><th>都道府県</th><th>地方</th><th>面積 km²</th><th>順位</th><th>人口</th><th>順位</th><th>庁の所在地</th></tr></thead><tbody>{table_rows()}</tbody></table></div>
</section>
<section class="acat" id="a-sekai"><h3>せかいの くに</h3>
<h4>きまり</h4><ul>
<li>載せたのは、外務省「{a(AREA_IDX, "国・地域")}」で「国」とされている 195か国と日本の、あわせて 196か国。「その他の地域」（北朝鮮・台湾・香港・マカオ・パレスチナ・北極・南極）は載せていない</li>
<li>地域の分け方（アジア・大洋州・北米・中南米・欧州・中東・アフリカ）は、外務省の地域別のページ（{"、".join(a(REGION_URL[r["k"]], r["n"]) for r in WRG)}）のとおり。日本はキッズ外務省の「エリアをえらぼう」でアジアに入っている。くにの数：{"、".join(f'{r["n"]} {sum(1 for c in WC if c["r"]==r["k"])}' for r in WRG)}</li>
<li>カードの国名は、外務省「国・地域」の表記（例：イタリア）。ただし 米国・中国・韓国 は、キッズ外務省の表記（アメリカ合衆国・中華人民共和国・大韓民国）にした（漢字の読みを外務省のページで確かめられるため）</li>
<li>首都は、外務省の各国の「基礎データ」の「首都」の欄による（括弧の中の人口などは子ども向けの行には出さない）。キッズ外務省の表には、最新の情報を反映していないことがあるという注意書きがあるので、首都は基礎データを使った。基礎データとキッズ外務省の表で書き方がちがう国は、カードの「おとなの かたへ」に両方を書いた（ナウル＝ヤレン、ブルンジ＝ギテガ など）</li>
<li>国名・首都の漢字の ふりがなは、キッズ外務省のページの ふりがな、{a(JOYO_URL, "常用漢字表")}（平成22年内閣告示第2号）の音訓、{a(TOUBEN_URL, "内閣の答弁書")}（日本＝にほん）で確かめた。地域の読み（ほくべい・ちゅうなんべい・ちゅうとう）は常用漢字表の音読み、たいようしゅう・おうしゅうはキッズ外務省の ふりがな</li>
<li>世界地図と国の形は、下の「せかいちず」のとおり</li>
</ul>
<h4 class="done">たしかめた こと（2026年12月24日）</h4><ul>
<li>外務省の7つの地域別のページの国の数の合計が195で、どの国も1つの地域にだけ入ることを確かめた</li>
<li>キッズ外務省「{a(KIDS_BASIC, "世界の国々 基本情報")}」の表（196行）の国名と、「国・地域」の国名を1つずつ対応させ、もれ・重なりがないことを確かめた</li>
<li>195か国すべての「基礎データ」のページを開き、「首都」の欄とページの日付を書き写した（下の「くにの 表」）</li>
<li>国旗の画像は、外務省「{a(KIDS_KOKKI, "世界の国旗")}」の画像と見くらべ、旗の種類（国章の入った旗かどうか、色合い）がちがう国は、同じ種類の Commons の画像にかえた（ボリビア・コスタリカ・ベネズエラ・ホンジュラス。アフガニスタンは外務省の画像と同じイスラム共和国の旗）</li>
<li>日本の国旗の寸法は、e-Gov 法令API で取った「国旗及び国歌に関する法律」（{WJ["law"]["num"]}、現行）の別記第一の文字で確かめた</li>
</ul>
<h4 class="todo">まだ たしかめて いない こと</h4><ul>
<li>外務省のページは、GitHub Actions からは取れなかった（403）。このため、作成者がブラウザで表示して書き写した（取得のファイルは残していない）</li>
<li>国旗の画像は、それぞれの国の法令の寸法・色までは確かめていない（Commons の画像をそのまま使った）。外務省の国旗の画像は縦横の比がそろえてあり、このページの旗（それぞれの国の比のとおりの Commons の画像）と形がちがうことがある</li>
<li>基礎データのページの日付は国ごとにちがう（いちばん古いものは令和3年）</li>
<li>オマーンの国旗の画像のライセンス（Open Government Licence – Oman 1.0）の本文は、オマーン政府のページが表示できず読めていない。Commons に書かれた作者・出典・ライセンスをそのまま書いた</li>
</ul></section>
<section class="acat" id="a-toku"><h3>くにの とくちょう</h3>
<h4>きまり</h4><ul>
<li>ひろさ・ひとの かず：{a(SEKAI_URL, "総務省統計局「世界の統計2026」")}の表2-4「人口・面積」の面積（2024年）と推計人口（2024年。もとは国連の Demographic Yearbook と World Population Prospects 2024。日本は総務省統計局「人口推計」と国土地理院の面積調）。面積に注がつく国（アラブ首長国連邦・モーリシャス・キリバス）は、カードの「おとなの かたへ」に注を書いた。この表に面積がないスーダン、表にないコソボは、外務省の「基礎データ」の面積・人口を使った（カードに＊）。「196の くにで ○ばんめ」は作成者が並べたもの。「にっぽんと くらべると」は、作成者が日本の値で割り、1.5倍以上は「やく ○ばい」、1.25〜1.5倍は「すこし ひろい（おおい）」、0.8〜1.25倍は「だいたい おなじ」、0.67〜0.8倍は「すこし せまい（すくない）」、それより小さいときは「やく ○ぶんの1」と書いた</li>
<li>せかいで いちばん：同じ表2-4 の国・地域の中で面積・推計人口がいちばん大きい（小さい）国（ロシア・インド・バチカン）。たくさん とれる・かわれている：同じ「世界の統計2026」の表4-3「農業生産量（2023年）」（FAO の値、生産量の多い15か国の表）で、1位が2位より多い品目（{W2_N_TOP}か国）。まとめた品目（穀類・いも類）と葉たばこは出していない</li>
<li>ことば・おもな さんぎょう・おかね：外務省の各国の「基礎データ」の「言語」「主要産業」（はじめの1行）「通貨」の欄。ことばは はじめに書かれた言語、さんぎょうは その欄の言葉を作成者が3つまで選び（{W2_N_IND}か国）、おかねは通貨の名前（{W2_N_CUR}か国）。漢字の ふりがなは、作成者が書いた読みを{a(JOYO_URL, "常用漢字表")}の音訓（つまる音・にごる音・送りがなの前の形をふくむ）で1字ずつ確かめた。確かめられない言葉は子ども向けの行に出さない。日本の「おかね」は{a(TSUKA_URL, "「通貨の単位及び貨幣の発行等に関する法律」第2条")}</li>
<li>あいさつ：{a(KIDS_AISATSU, "キッズ外務省「世界のあいさつ」")}（45の言葉）の「こんにちは」「ありがとう」のカタカナ。基礎データのはじめの言語が、このページの見出しの言語と同じ国（{W2_N_HI}か国）。言語名がちがうもの（クメール語＝カンボジア語、ダリー語・タジク語＝ペルシャ語、韓国語＝朝鮮語）は、同じページの「言語紹介」に書かれていることで確かめた。オーストラリアは「英語（オーストラリア）」</li>
<li>こっきの いろ・もよう：{a(KIDS_KOKKI, "キッズ外務省「世界の国旗」の一覧")}の「色をえらぼう」（赤・青・白・緑・黄・黒）と「シンボルをえらぼう」（太陽・月・星・十字・動物・鳥）で しぼりこんで出た国を、作成者が書き写した。オレンジの色が「赤」や「黄」に入っているなど、分け方はこのページのとおり</li>
</ul>
<h4 class="done">たしかめた こと（2026年12月24日）</h4><ul>
<li>表2-4 の国名と、この図鑑の196か国を1つずつ対応させた（日本の面積 377,976 km²・推計人口 123,802 千人を確かめた）。表の「〔地域〕」（台湾・香港・パレスチナ など）は国としては使っていない</li>
<li>表4-3 の品目名と、カードに出す品目の一覧が合っていること、1位の国と2位の値を確かめた</li>
<li>195か国すべての「基礎データ」のページを開き、「言語」「主要産業」「通貨」の欄を書き写した。子ども向けの言葉が、書き写した文の中にあることを確かめた</li>
<li>国旗の色・シンボルの しぼりこみの結果で、196か国すべてに色が1つ以上つくことを確かめた</li>
</ul>
<h4 class="todo">まだ たしかめて いない こと</h4><ul>
<li>基礎データの「主要産業」「通貨」の欄は国ごとに書き方がちがい、欄がない国（メキシコ・トルコ・スイス・ドイツ・ロシア など）もある。そうした国の子ども向けの行は出していない</li>
<li>表4-3 の値には、国際機関から報告された推計値の場合もある（同表の解説）。1位と2位の差がとても小さい品目もある（米：インド 206,727 千t、中国 206,603 千t）</li>
<li>キッズ外務省「世界の国旗」は2024年1月現在の国旗を載せている（同ページの注記）。このページの旗の画像とは版がちがうことがある</li>
</ul></section>
<section class="acat" id="a-wmap"><h3>せかいちず・くにの かたち</h3><ul>
<li>{a(NE_URL, "Natural Earth")}（{a(NE_GH, "natural-earth-vector")} の ne_10m_admin_0_countries_jpn、日本の立場の版、VERSION 5.2.0-pre）を、GitHub Actions で mapshaper を使って軽くし、作成者が描いた。{a(NE_TERMS, "Natural Earth の利用条件")}：すべてパブリックドメイン。Made with Natural Earth</li>
<li>日本の形は、上の「国土数値情報（行政区域データ）」の都道府県の形を使った（北方四島をふくむ）</li>
<li>色をつけたのは この図鑑の196か国。香港・マカオは中国、オーランド諸島はフィンランドと同じ色にした。灰色は、この図鑑で国として載せていない地域（台湾・北朝鮮・パレスチナ・西サハラ、各国の海外の領土など）。南極は描いていない</li>
<li>千島列島（ウルップ島から北）と、樺太の北緯50度から南は、政府が「その帰属についての見解を述べる立場にない」としている（{a(KURIL_URL, "衆議院 質問第22号に対する答弁書（平成18年）")}）ので、どの国の色もつけず灰色にした。外務省のロシアのページの地図でも、樺太はロシアの色になっていない。竹島・尖閣諸島・北方四島は日本（Natural Earth の日本の立場の版と、国土数値情報のとおり）</li>
<li>世界地図はイコール・アース図法（面積が正しく見える図法）で、東経150度を中心にした（日本の学校の世界地図と同じく太平洋が真ん中）。北緯84度から南緯60度まで</li>
<li>国の形（{W2_N_SH}か国）は、いちばん大きい部分の近くにある部分だけを、正積方位図法で描いた。はなれた島や海外の地域（フランスの海外県、スペインのカナリア諸島、エクアドルのガラパゴス諸島 など。{W2_N_OM}か国）は描いていない。いちばん大きい部分の30％以上の大きさがある部分は、はなれていても描いた（マレーシアの マレー半島と ボルネオ島の部分 など）。小さくて形が見えない島は丸い点にしたが、海岸のすぐ近く（形の大きさの約2.4％以内）の小さな島は、点にすると海岸と見分けられないので描いていない。日本の形は、上の国土数値情報の都道府県の形をつなげたもの。とても小さい国（{196 - W2_N_SH}か国）は、Natural Earth の形があらいので「かたち」を出さず「ちず」だけにした</li>
<li>イスラエルとシリアの境のゴラン高原の一部は、Natural Earth の日本の立場の版で どの国にも入っておらず、地図では海の色になる（とても小さい）</li>
</ul></section>
<section class="acat" id="a-kokki"><h3>こっき（国旗の画像）</h3><ul>
<li>日本：{a(LAW_URL, "「国旗及び国歌に関する法律」")}（{WJ["law"]["num"]}）の別記第一の寸法どおりに作成者が描いた（縦は横の3分の2、日章の直径は縦の5分の3、日章の中心は旗の中心、地は白色、日章は紅色）。法律は色の数値を定めていないので、紅色は #BC002D で描いた</li>
<li>ほかの国：Wikimedia Commons の画像（{a(COMMONS_API, "Commons の API")} で {WJ["flags_fetched"][:10]} に取得）。ライセンス：{"、".join(f"{k} {v}か国" for k, v in sorted(lic.items(), key=lambda x: -x[1]))}。Open Government Licence – Oman 1.0 は出典の表示が必要（下の表のとおり）。SVG を作成者が WebP（いちばん長い辺 960 ピクセル）に変換した</li>
<li>外務省の{a(MOFA_TERMS, "法的事項")}にあるとおり、外国の国旗は、その国の政府が関わっていると誤解させる使い方をしてはいけない。Commons でも、ほとんどの国旗の画像に「記章（insignia）」の注意（国旗などの使い方は多くの国で制限されていて、著作権とは別の制限であること）がついている</li>
</ul>
<div class="tscroll"><table><thead><tr><th>国</th><th>Commons のファイル</th><th>ライセンス</th><th>作者など</th></tr></thead><tbody>{ftable()}</tbody></table></div>
</section>
<section class="acat" id="a-kuni"><h3>くにの 表</h3>
<div class="tscroll"><table><thead><tr><th>地域</th><th>国名</th><th>正式な国名（キッズ外務省）</th><th>首都（基礎データ）</th><th>基礎データの日付</th></tr></thead><tbody>{wtable()}</tbody></table></div>
</section>
<section class="acat" id="a-tsukai"><h3>つかいかた（3さい5かげつ むけに したこと）</h3><ul>
<li>子どもが見る一言は ひらがなだけ。漢字の名前には ふりがなを つけた。音は出ない</li>
<li>ひらくと「いちらん」。上の日本地図の都道府県をタップすると、その都道府県のカードが ひらく。地図が小さいときは、2本の指で ひろげるか、上の「ちほう」のタブ（とうほく・かんとう など）で その地方だけを大きく見る</li>
<li>カードの「となりの けん」の ボタンを おすと、となりの都道府県の カードに うつる</li>
<li>「カード」で 1まいずつ、横に スワイプで となりの カードへ。「おおきく」で 1まいを がめんいっぱいに出す（おとな向けの説明は かくれる。左上の ✕ で もどる）</li>
<li>島が遠くにある都道府県（青森県・東京都・石川県・島根県・長崎県・鹿児島県・沖縄県）は、絵を タップすると「しまも ぜんぶ」の絵に かわる</li>
<li>カードの ☆ を おすと「すき」に あつまる。この ブラウザの中だけに おぼえる</li>
<li>「クイズ」は5つ。「どれ？」は 名前を きいて 2〜4まいの絵から えらぶ（にほん：かたち・ちず、せかい：こっき・かたち・ちず）。「なあに？」は 絵を見て 名前を あてる。「どこ？」は 日本地図を タップ。「どっち？」は ひろいほう・ひとが多いほうを えらぶ（けんの ひろさ・くにの ひろさ・くにの ひと）。「あいさつ」は「こんにちは」を きいて どこの国か えらぶ</li>
<li>下の「せかい」で、せかいの くにを みる。上の 世界地図の国を タップすると その国の カードが ひらく。上の タブ（アジア・たいようしゅう など）で 地域ごとに大きく みられる。タブの数字は その地域の くにの数</li>
<li>国の カードの絵は、タップするか下の ボタンで「こっき」「かたち」「ちず」に かわる（とても小さい国は「こっき」「ちず」だけ）</li>
<li>「せかい」の いちらんの「こっきで さがす」で、国旗に その色や もようが ある国だけを出す（地図では ほかの国が灰色になる）。もういちど おすと もどる</li>
<li>いちらんの「なまえで さがす」は おとな向け。都道府県名・国名・首都名（ひらがな・カタカナ・英語の国名でも）で しぼりこむ。にほん・せかいを きりかえると 消える</li>
<li>「せってい」で「うちの けん」を えらぶと、地図に 🏠 が出て、カードで うちの けんと くらべられる</li>
<li>スマホの「もどる」で、まえに みていた がめんに もどる</li>
<li>GitHub Pages で ひらいた ページは、ホーム画面に追加すると アプリのように ひらける。いちど ひらいた あとは、でんぱが なくても みられる（この ブラウザの中だけに のこる）</li>
</ul></section>
<section class="acat" id="a-src"><h3>出典・ライセンス</h3><ul>
<li>都道府県の形：{a(N03_URL, "「国土数値情報（行政区域データ）」（国土交通省）")}を加工して作成（2026年12月23日取得）。{a(KSJ_TERMS, "国土数値情報ダウンロードサイトコンテンツ利用規約（政府標準利用規約準拠版）")}、CC BY 4.0 互換</li>
<li>面積：出典：国土地理院ウェブサイト（{a(MEN_URL)}、{a(MEN_OLD)}）。「令和8年全国都道府県市区町村別面積調（10月1日時点）」（令和8年12月18日公表）。{a(GSI_TERMS, "国土地理院コンテンツ利用規約")}。順位の表示のため値を並べ替えた</li>
<li>人口：「令和7年国勢調査結果」（総務省統計局）（{a(KOK_URL, "e-Stat 人口等基本集計 第1-1表")}、2026年12月23日に利用）を加工して作成（47都道府県の値を抜き出し、順位をつけた）。{a(STAT_TERMS, "統計局ホームページの利用規約")}、{a(STAT_CHUI, "結果を引用・転載する際の注意")}による</li>
<li>都道府県庁所在市：{a(SHI_URL, "総務省統計局「小売物価統計調査 価格調査及び家賃調査の調査市町村（2025年1月現在）」")}（2026年12月23日に利用）</li>
<li>東京都庁の位置：{a(TOKYO_URL, "東京都「東京都庁の位置を定める条例」（東京都政策企画局 主な東京都条例の英訳）")}（2026年12月23日に確認）</li>
<li>名前・読み・コード：{a(CODE_URL, "総務省「全国地方公共団体コード」")}（令和6年1月1日更新、2026年12月23日取得）</li>
<li>地方の区分：{a(KAKEI_URL, "総務省統計局「家計調査年報（家計収支編）2025年 家計調査の概要」")}（2026年12月23日取得）。{a(STAT_TERMS, "統計局ホームページの利用規約")}</li>
<li>農作物：「作物統計調査」（農林水産省）（{a(YASAI_URL, "令和7年産 野菜生産出荷統計")}、{a(KAJU_URL, "令和7年産 果樹生産出荷統計")}、{a(FUTSU_URL, "令和7年産 作物統計（普通作物・飼料作物・工芸農作物）")}、e-Stat、2026年12月23日取得）を加工して作成（都道府県ごとに1位の品目を抜き出した）。{a(ESTAT_TERMS, "e-Stat 利用規約")}、{a(MAFF_TERMS, "農林水産省「リンクについて・著作権」（公共データ利用規約 第1.0版 に準拠）")}</li>
<li>郷土料理：{a(HYAKU_URL, "農林水産省「農山漁村の郷土料理百選」")}、{a(UCHI_URL, "農林水産省「うちの郷土料理」")}（2026年12月23日に利用）。料理名と読みだけを使い、写真や文章は使っていない。{a(MAFF_TERMS, "農林水産省「リンクについて・著作権」（公共データ利用規約 第1.0版 に準拠）")}</li>
<li>工業：「2025年経済構造実態調査（製造業事業所調査）地域別統計表」（経済産業省・総務省）（{a(METI_URL)}、2026年12月23日取得）を加工して作成（都道府県ごとに1位の産業中分類を抜き出した）。{a(METI_TERMS, "経済産業省 利用規約（公共データ利用規約 第1.0版 に準拠）")}</li>
<li>え：このページの地図・形・アイコンは、すべて作成者が上の国土数値情報と Natural Earth から描いた図です（国旗の画像は上のとおり）。絵文字は端末の文字（フォント）で表示しています。写真・人物・車のナンバーなど、個人がわかるものは使っていません</li>
<li>国の一覧・地域・首都・国名：出典：外務省ウェブサイト（{a(AREA_IDX)}、各地域のページ、各国の「基礎データ」のページ）、キッズ外務省（{a(KIDS_BASIC)}、{a(KIDS_KOKKI)}、{a(KIDS_SCHOOL_CN)}）（2026年12月24日に利用）。国名・首都を抜き出し、子ども向けの国名と首都の行は作成者が作成。{a(MOFA_TERMS, "外務省「法的事項」")}（公共データ利用規約 第1.0版）</li>
<li>漢字の読み：{a(JOYO_URL, "文化庁「常用漢字表」（平成22年内閣告示第2号）")}（2026年12月23日取得）、{a(TOUBEN_URL, "衆議院「日本国号に関する質問主意書」に対する答弁書（内閣衆質171第570号）")}（2026年12月24日に確認）</li>
<li>日本の国旗：{a(LAW_URL, "「国旗及び国歌に関する法律」（e-Gov 法令検索）")}（e-Gov 法令API で2026年12月23日取得）。{a(EGOV_TERMS, "e-Gov 利用規約")}</li>
<li>外国の国旗：Wikimedia Commons（上の「こっき」の表のファイルとライセンス）</li>
<li>国の面積・人口・農業生産量：「世界の統計2026」（総務省統計局）（{a(SEKAI_URL)}、表2-4・表4-3 の Excel、{a(SEKAI_PDF, "PDF")}、2026年12月23日取得）を加工して作成（国ごとの値を抜き出し、順位と日本との比をつけた）。{a(STAT_TERMS, "統計局ホームページの利用規約")}</li>
<li>国のことば・主要産業・通貨：出典：外務省ウェブサイト（各国の「基礎データ」のページ、2026年12月24日に利用）。あいさつ：出典：外務省ウェブサイト（{a(KIDS_AISATSU)}）。国旗の色・シンボルの分類：出典：外務省ウェブサイト（{a(KIDS_KOKKI)}）。欄の文を抜き出し、子ども向けの行は作成者が作成。{a(MOFA_TERMS, "外務省「法的事項」")}</li>
<li>世界地図・国の形：Made with Natural Earth（{a(NE_TERMS, "パブリックドメイン")}）。千島列島・南樺太の扱い：{a(KURIL_URL, "衆議院 答弁書（内閣衆質164第22号）")}</li>
<li>特産果樹：「令和5年産 特産果樹生産動態等調査」（農林水産省）（{a(TOKU_URL, "e-Stat")}、2026年12月23日取得）を加工して作成（品目ごとに1位の県を抜き出した）。{a(ESTAT_TERMS, "e-Stat 利用規約")}、{a(MAFF_TERMS, "農林水産省「リンクについて・著作権」（公共データ利用規約 第1.0版 に準拠）")}</li>
<li>日本の通貨の単位：{a(TSUKA_URL, "「通貨の単位及び貨幣の発行等に関する法律」（e-Gov 法令検索）")}（2026年12月24日に確認）。{a(EGOV_TERMS, "e-Gov 利用規約")}</li>
<li>文字：Zen Maru Gothic（Google Fonts、SIL Open Font License 1.1）</li>
</ul>
<h4>取得した ファイル（GitHub Actions で国の サイトから取得）</h4><ul>{prov_rows()}</ul>
</section>
</div>'''

tpl = open('template.html').read()
out = (tpl.replace('__P__', json.dumps(P, ensure_ascii=False, separators=(',', ':')))
          .replace('__MAP__', json.dumps(MAPD, ensure_ascii=False, separators=(',', ':')))
          .replace('__REG__', json.dumps([{'k': R['k'], 'n': R['n'], 'r': R['r'], 'pcs': R['pcs'], 'vb': G['RB'][R['k']], 'lab': LAB[R['k']]} for R in RJ['R']], ensure_ascii=False, separators=(',', ':')))
          .replace('__JMSYM__', sym).replace('__JMMSYM__', symm)
          .replace('__JMVB__', f'0 0 {W:g} {H}').replace('__JMMVB__', ' '.join(map(str, mvb)))
          .replace('__C__', json.dumps(WC, ensure_ascii=False, separators=(',', ':')))
          .replace('__WR__', json.dumps(WRG, ensure_ascii=False, separators=(',', ':')))
          .replace('__WM__', json.dumps(WMOUT, ensure_ascii=False, separators=(',', ':')))
          .replace('__WJA__', str(W2['JA'])).replace('__WJP__', str(W2['JP']))
          .replace('__ADULT__', ADULT))
assert '__' not in out.replace('__proto__', ''), [l for l in out.split('\n') if '__' in l][:3]
open(f'{OUTDIR}/index.html', 'w').write(out)
import datetime
SWV = 'cz-' + datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).strftime('%Y%m%d%H%M')
sw = open(os.path.join(HERE, 'sw.template.js')).read().replace('__V__', SWV).replace('__FLAGS__', json.dumps([f'img/f/{c["s"]}.webp' for c in WC]))
open(f'{OUTDIR}/sw.js', 'w').write(sw)
print('sw.js', SWV)
print('index.html', len(out.encode()))
