"""data.json と geo.json と template.html から index.html を作る。
使い方: python3 build_page.py <出力フォルダ> <PROVENANCE.tsv>
"""
import csv, html, json, sys

OUTDIR, PROVF = sys.argv[1], sys.argv[2]
D = json.load(open('data.json'))
G = json.load(open('geo.json'))
PREF = D['PREF']
PROV = {r['file']: r for r in csv.DictReader(open(PROVF), delimiter='\t')}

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

def capnote(p):
    pc = p['c']
    if pc == '13':
        return (f'新宿区（しんじゅくく）。東京都「東京都庁の位置を定める条例」（昭和60年10月1日 条例第71号）は、地方自治法第4条第1項にもとづき、都庁の位置を「東京都新宿区西新宿二丁目」と定めている（{a(TOKYO_URL, "東京都政策企画局の掲載ページ")}で確認。法的効力があるのは東京都例規集の日本語の条例）。'
                f'総務省統計局「小売物価統計調査 価格調査及び家賃調査の調査市町村（2025年1月現在）」の「都道府県庁所在市」の欄では、東京都は「区部」。読みは総務省「全国地方公共団体コード」の新宿区のカナ')
    return (f'{p["cap"]}（{p["capk"]}）。総務省統計局「小売物価統計調査 価格調査及び家賃調査の調査市町村（2025年1月現在）」の「都道府県庁所在市」の欄による。読みは総務省「全国地方公共団体コード」（令和6年1月1日更新）のカナをひらがなにしたもの')

P = []
for pc in sorted(PREF):
    p = PREF[pc]
    c = G['CARD'][pc]
    e = {'c': pc, 'n': p['n'], 'k': p['k'], 't': p['t'], 'cap': p['cap'], 'capk': p['capk'],
         'area': p['area'], 'aref': 1 if p['aref'] else 0, 'ar': p['arank'], 'pop': p['pop'], 'pr': p['prank'],
         'col': G['COL'][pc], 'ring': G['RING'][pc], 'm': c['main'], 'ti': c['tile'], 'map': G['MAP'][pc], 'md': G['MAPDOTS'].get(pc, []),
         'capnote': capnote(p)}
    if 'all' in c:
        e['a'] = c['all']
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
        rows.append(f'<tr><td>{e["c"]}</td><td>{e["n"]}</td><td>{e["area"]}{"＊" if e["aref"] else ""}</td><td>{e["ar"]}</td><td>{e["pop"]:,}</td><td>{e["pr"]}</td><td>{"新宿区" if e["c"]=="13" else e["cap"]}</td></tr>')
    return ''.join(rows)

def prov_rows():
    out = []
    for fn, r in PROV.items():
        out.append(f'<li>{html.escape(fn)}：{a(r["url"])}（取得 {r["fetched_utc"][:10]}、{int(r["bytes"]):,} バイト、sha256 {r["sha256"][:16]}…{("、サーバーの更新日時 " + html.escape(r["last_modified"])) if r["last_modified"] else ""}）</li>')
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
</div>
</section>
<nav class="atoc" aria-label="もくじ"><button data-a="a-zentai">ぜんたい</button><button data-a="a-chizu">ちず</button><button data-a="a-menseki">めんせき</button><button data-a="a-jinko">じんこう</button><button data-a="a-kencho">けんちょう</button><button data-a="a-ichiran">いちらん表</button><button data-a="a-tsukai">つかいかた</button><button data-a="a-src">出典</button></nav>
<div class="in">
<section class="acat" id="a-zentai"><h3>ぜんたい</h3>
<h4>きまり</h4><ul>
<li>国（国土交通省・国土地理院・総務省）の公式資料と、都の条例で確かめられたことだけを載せる。確かめられないことは載せない</li>
<li>子ども向けの一言は、確かめた事実（都道府県庁のある市区）だけを、作成者がひらがなで言い換えたもの</li>
<li>このページは、国や都道府県が作ったものではありません</li>
</ul>
<h4 class="done">たしかめた こと（2026年12月23日）</h4><ul>
<li>47都道府県の名前・読み・都道府県コードを、総務省「全国地方公共団体コード」で照合</li>
<li>面積は国土地理院の面積調（令和8年10月1日時点、令和8年12月18日公表）のCSVの値と、同じ面積調の参考資料「都道府県別面積の順位」の値・順位・＊印が、47都道府県すべてで一致することを確かめた</li>
<li>人口は令和7年国勢調査 人口等基本集計 第1-1表の値。47都道府県の合計が全国の人口（{D["JAPAN_POP"]:,} 人）と一致することを確かめた</li>
<li>都道府県庁所在地は、総務省統計局の資料の「都道府県庁所在市」の欄で47都道府県すべてを確認。東京都は条例で新宿区と確認</li>
</ul>
<h4 class="todo">まだ たしかめて いない こと</h4><ul>
<li>各道府県の「庁の位置を定める条例」は、東京都のもの以外は一つずつ見ていない（統計局の資料による）</li>
<li>地方区分（「東北」「関東」など）は、法令で一つに決まっていないため載せていない</li>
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
<div class="tscroll"><table><thead><tr><th>コード</th><th>都道府県</th><th>面積 km²</th><th>順位</th><th>人口</th><th>順位</th><th>庁の所在地</th></tr></thead><tbody>{table_rows()}</tbody></table></div>
</section>
<section class="acat" id="a-tsukai"><h3>つかいかた（3さい5かげつ むけに したこと）</h3><ul>
<li>子どもが見る一言は ひらがなだけ。漢字の名前には ふりがなを つけた。音は出ない</li>
<li>ひらくと「いちらん」。上の日本地図の都道府県をタップすると、その都道府県のカードが ひらく。地図が小さいときは、2本の指で ひろげて タップできる</li>
<li>「カード」で 1まいずつ、横に スワイプで となりの カードへ。「おおきく」で 1まいを がめんいっぱいに出す（おとな向けの説明は かくれる。左上の ✕ で もどる）</li>
<li>島が遠くにある都道府県（青森県・東京都・石川県・島根県・長崎県・鹿児島県・沖縄県）は、絵を タップすると「しまも ぜんぶ」の絵に かわる</li>
<li>カードの ☆ を おすと「すき」に あつまる。この ブラウザの中だけに おぼえる</li>
<li>「クイズ」の「どれ？」は、名前を きいて 2〜4まいの絵から えらぶ（「かたち」か「ちず」を えらべる）。「なあに？」は 絵を見て 名前を あてる</li>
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
<li>え：このページの地図・形・アイコンは、すべて作成者が上の国土数値情報から描いた図です。写真・人物・車のナンバーなど、個人がわかるものは使っていません</li>
<li>文字：Zen Maru Gothic（Google Fonts、SIL Open Font License 1.1）</li>
</ul>
<h4>取得した ファイル（GitHub Actions で国の サイトから取得）</h4><ul>{prov_rows()}</ul>
</section>
</div>'''

tpl = open('template.html').read()
out = (tpl.replace('__P__', json.dumps(P, ensure_ascii=False, separators=(',', ':')))
          .replace('__MAP__', json.dumps(MAPD, ensure_ascii=False, separators=(',', ':')))
          .replace('__JMSYM__', sym).replace('__JMMSYM__', symm)
          .replace('__JMVB__', f'0 0 {W:g} {H}').replace('__JMMVB__', ' '.join(map(str, mvb)))
          .replace('__ADULT__', ADULT))
assert '__' not in out.replace('__proto__', ''), [l for l in out.split('\n') if '__' in l][:3]
open(f'{OUTDIR}/index.html', 'w').write(out)
print('index.html', len(out.encode()))
