"""Natural Earth（日本の立場の版）から、世界地図と国の形を作る。
使い方: python3 build_wmap.py <sources-worldのフォルダ> <sources(日本)のフォルダ> <world.json> <出力wmap.json>
- 国の形は ne_10m_admin_0_countries_jpn を mapshaper で軽くしたもの（map/ne_jpn_i1500.json）
- 日本の形は 国土数値情報（行政区域）を軽くしたもの（pref_i1500.json）
- 千島列島（ウルップ島から北）と 樺太の北緯50度から南は、政府が「帰属についての見解を述べる立場にない」としているので、
  どの国の色も ぬらない（灰色）
"""
import json, math, sys
import numpy as np

SW, S5, WJ, OUT = sys.argv[1:5]
W = json.load(open(WJ))
CS = {c['s']: c for c in W['C']}
NE = json.load(open(f'{SW}/map/ne_jpn_i1500.json'))['features']

# ---------- Natural Earth の国 → この図鑑の国 ----------
plain = lambda s: __import__('re').sub(r'\{([^|}]+)\|[^}]+\}', r'\1', s)
SPEC = {  # 名前が合わないもの（NE の ADM0_A3 → slug）
    'USA': 'usa', 'GBR': 'uk', 'KOR': 'korea', 'CHN': 'china', 'ZAF': 's_africa', 'CAF': 'car', 'MNG': 'mongolia',
    'THA': 'thailand', 'MLI': 'mali', 'KOS': 'kosovo', 'VCT': 'svg', 'KNA': 'scn', 'FSM': 'micronesia', 'MHL': 'marshall',
    'WSM': 'samoa', 'DMA': 'c_dominica', 'COG': 'congokyo', 'COD': 'congomin', 'MKD': 'macedonia',
}
EXTRA = {'HKG': 'china', 'MAC': 'china', 'ALD': 'finland'}   # 国の一部として同じ色にする
byja = {}
for c in W['C']:
    for nm in {c['np'], c['short'], plain(c['kn'])}:
        byja[nm] = c['s']
N2S = {}
for f in NE:
    a3, ja = f['properties']['ADM0_A3'], f['properties']['NAME_JA']
    if a3 in SPEC:
        N2S[a3] = SPEC[a3]
    elif a3 in EXTRA:
        N2S[a3] = EXTRA[a3]
    elif ja in byja:
        N2S[a3] = byja[ja]
got = {}
for a3, s in N2S.items():
    if a3 not in EXTRA:
        assert s not in got, (s, a3, got.get(s))
        got[s] = a3
missing = sorted(set(CS) - set(got) - {'japan'})
assert not missing, missing
assert got.get('japan') == 'JPN'
GRAY_OK = {'PSX', 'SAH', 'TWN', 'PRK', 'ATA', 'BRT', 'BRI', 'PGA', 'SCR', 'USG', 'ESB', 'WSB', 'GIB', 'CSI', 'ATC', 'CLP', 'HMD',
           'UMI', 'IOT', 'IOA', 'NFK', 'SGS', 'FLK', 'ATF', 'PYF', 'NCL', 'WLF', 'PCN', 'GRL', 'FRO', 'SPM', 'BMU', 'TCA', 'CYM',
           'VGB', 'VIR', 'AIA', 'MSR', 'BLM', 'MAF', 'SXM', 'CUW', 'ABW', 'PRI', 'JEY', 'GGY', 'IMN', 'SHN', 'ASM', 'GUM', 'MNP'}
gray_codes = sorted(f['properties']['ADM0_A3'] for f in NE if f['properties']['ADM0_A3'] not in N2S)
assert set(gray_codes) <= GRAY_OK, set(gray_codes) - GRAY_OK

def polys_of(geom):
    return geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]

# ---------- 国ごとの多角形（経度・緯度） ----------
POLY = {s: [] for s in CS}
GRAY = []
for f in NE:
    a3 = f['properties']['ADM0_A3']
    if a3 == 'ATA':
        continue          # 南極は のせない
    if a3 == 'JPN':
        continue          # 日本は 国土数値情報で かく
    ps = [[np.array(r, float) for r in p] for p in polys_of(f['geometry'])]
    if a3 in N2S:
        POLY[N2S[a3]] += ps
    else:
        GRAY += ps

# 日本（国土数値情報。北方四島をふくむ）
for f in json.load(open(f'{S5}/map/pref_i1500.json'))['features']:
    POLY['japan'] += [[np.array(r, float) for r in p] for p in polys_of(f['geometry'])]

# ---------- 千島列島（ウルップ島から北）・南樺太 ----------
def clip_lat(ring, lat0, keep_south):
    """緯線 lat0 で多角形を切る（Sutherland-Hodgman）"""
    out = []
    n = len(ring)
    inside = (lambda p: p[1] <= lat0) if keep_south else (lambda p: p[1] >= lat0)
    for i in range(n):
        a, b = ring[i - 1], ring[i]
        ia, ib = inside(a), inside(b)
        if ib:
            if not ia:
                t = (lat0 - a[1]) / (b[1] - a[1]); out.append(a + t * (b - a))
            out.append(b)
        elif ia:
            t = (lat0 - a[1]) / (b[1] - a[1]); out.append(a + t * (b - a))
    return np.array(out) if len(out) >= 3 else None

rus, und, notes = [], [], []
for p in POLY['russia']:
    r = p[0]; x0, y0 = r.min(0); x1, y1 = r.max(0); cx, cy = r.mean(0)
    big = len(r) > 3000
    if not big and 141.0 <= x0 and x1 <= 145.5 and 45.5 <= y0 and y1 >= 50.5 and y1 <= 54.6:   # 樺太
        s_ = clip_lat(r, 50.0, True); n_ = clip_lat(r, 50.0, False)
        und.append([s_]); rus.append([n_]); notes.append('sakhalin'); continue
    if not big and 140.5 <= cx <= 145.5 and cy < 50.0 and x1 < 146.0:           # 樺太の南の島（海馬島など）
        und.append(p); notes.append(f'sakhalin-islet {cx:.2f},{cy:.2f}'); continue
    if not big and 145.5 <= cx <= 157.0 and 45.3 <= cy <= 50.95:                  # 千島列島（ウルップ島から北）
        und.append(p); notes.append(f'kuril {cx:.2f},{cy:.2f}'); continue
    rus.append(p)
assert notes.count('sakhalin') == 1, notes
assert sum(n.startswith('kuril') for n in notes) >= 10, notes
POLY['russia'] = rus

# ---------- 投影（Equal Earth、東経150度を まんなかに） ----------
A1, A2, A3, A4 = 1.340264, -0.081106, 0.000893, 0.003796
M = math.sqrt(3) / 2
L0 = 150.0
def ee(lon, lat):
    lam = np.radians(lon); phi = np.radians(lat)
    th = np.arcsin(M * np.sin(phi))
    t2 = th * th; t6 = t2 ** 3
    x = 2 * math.sqrt(3) * lam * np.cos(th) / (3 * (9 * A4 * t6 * t2 + 7 * A3 * t6 + 3 * A2 * t2 + A1))
    y = th * (A4 * t6 * t2 + A3 * t6 + A2 * t2 + A1)
    return x, y
XMAX = ee(np.array([180.0]), np.array([0.0]))[0][0]
SC = 500 / XMAX
YTOP = ee(np.array([0.0]), np.array([84.0]))[1][0]
YBOT = ee(np.array([0.0]), np.array([-60.0]))[1][0]
WMW, WMH = 1000.0, round((YTOP - YBOT) * SC, 1)

def shift(lon):
    return ((lon - L0 + 180.0) % 360.0) - 180.0

def split_ring(r):
    """東経150度の反対（西経30度）で 切れる輪を 2つに分ける"""
    lon = shift(r[:, 0]); lat = r[:, 1]
    jumps = np.abs(np.diff(np.r_[lon, lon[0]])) > 180
    if not jumps.any():
        return [np.c_[lon, lat]]
    un = lon.copy()                      # つないだ経度（連続にする）
    for i in range(1, len(un)):
        d = un[i] - un[i - 1]
        if d > 180: un[i:] -= 360
        elif d < -180: un[i:] += 360
    pts = np.c_[un, lat]
    res = []
    for side in (-1, 1):
        edge = 180.0 * side
        keep = (lambda p: p[0] <= edge) if side > 0 else (lambda p: p[0] >= edge)
        for off in (0, 360 * side, -360 * side):
            q = pts + [off, 0]
            out = []
            for i in range(len(q)):
                a, b = q[i - 1], q[i]
                ia, ib = keep(a), keep(b)
                if ib:
                    if not ia:
                        t = (edge - a[0]) / (b[0] - a[0]); out.append(a + t * (b - a))
                    out.append(b)
                elif ia:
                    t = (edge - a[0]) / (b[0] - a[0]); out.append(a + t * (b - a))
            if len(out) >= 3:
                o = np.array(out)
                if np.all(np.abs(o[:, 0]) <= 180.0001) and (o[:, 0].max() - o[:, 0].min()) > 1e-6:
                    res.append(o)
    return res

def proj_world(ring):
    out = []
    for q in split_ring(ring):
        x, y = ee(q[:, 0], q[:, 1])
        out.append(np.c_[500 + x * SC, (YTOP - y) * SC])
    return out

def area(r):
    x, y = r[:, 0], r[:, 1]
    return 0.5 * (np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))

def dp(r, tol):
    """Douglas-Peucker（閉じた輪）"""
    n = len(r)
    if n <= 4:
        return r
    i0 = 0; i1 = int(np.argmax(((r - r[0]) ** 2).sum(1)))
    keep = np.zeros(n, bool); keep[i0] = keep[i1] = True
    stack = [(i0, i1), (i1, n)]
    rr = np.vstack([r, r[:1]])
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        p, q = rr[a], rr[b]
        seg = rr[a + 1:b]
        d = q - p; L = math.hypot(*d)
        if L == 0:
            dist = np.hypot(*(seg - p).T)
        else:
            dist = np.abs(d[0] * (seg[:, 1] - p[1]) - d[1] * (seg[:, 0] - p[0])) / L
        k = int(np.argmax(dist))
        if dist[k] > tol:
            m = a + 1 + k; keep[m % n] = True
            stack += [(a, m), (m, b)]
    return r[keep]

def path(rings, q):
    """輪のリスト → SVG の path（q: 1単位の大きさ）"""
    out = []
    for r in rings:
        v = np.round(r / q).astype(int)
        v = v[np.r_[True, np.any(np.diff(v, axis=0) != 0, axis=1)]]
        if len(v) > 1 and (v[0] == v[-1]).all():
            v = v[:-1]
        if len(v) < 3:
            continue
        d = np.diff(v, axis=0).ravel().tolist()
        s = 'M' + nums([int(v[0][0]), int(v[0][1])]) + 'l' + nums(d) + 'z'
        out.append(s)
    return ''.join(out)

def nums(a):
    s = ''
    for i, n in enumerate(a):
        t = str(int(n))
        s += t if (i == 0 or t[0] == '-') else ' ' + t
    return s

# ---------- 世界地図 ----------
TOLW = 0.45
Q = 0.2           # path の 1 は 0.2 単位（viewBox は 5000 幅）
def world_rings(polys, keep_one):
    rings = []
    for p in polys:
        for k, r in enumerate(p):
            for pr in proj_world(r):
                s = dp(pr, TOLW)
                a = abs(area(s))
                rings.append((k == 0, a, s, abs(area(pr))))
    big = [x for x in rings if x[1] >= 0.35 or not x[0]]
    big = [x for x in big if x[0] or x[1] >= 0.35]
    if keep_one and not any(x[0] for x in big):
        o = max((x for x in rings if x[0]), key=lambda x: x[3])
        big = [o]
    return [x[2] for x in big if len(x[2]) >= 3], sum(x[3] for x in rings if x[0])

WM = {}
WMBOX = {}
for s, polys in POLY.items():
    rings, a = world_rings(polys, True)
    WM[s] = path(rings, Q)
    allp = np.vstack([pr for p in polys for pr in proj_world(p[0])])
    # 色のついた部分の大きさ（小さい国は わで しめす）
    main = max((pr for p in polys for pr in proj_world(p[0])), key=lambda r: abs(area(r)))
    mx0, my0 = main.min(0); mx1, my1 = main.max(0)
    WMBOX[s] = [round(float(v), 1) for v in (mx0, my0, mx1 - mx0, my1 - my0)]
gr, _ = world_rings(GRAY, False)
WGRAY = path(gr, Q)
ur, _ = world_rings(und, False)
WUND = path(ur, Q)

# ---------- 国の形（カード・クイズ） ----------
R_E = 6371.0
def laea(lon, lat, lon0, lat0):
    lam = np.radians(lon - lon0); phi = np.radians(lat); p0 = math.radians(lat0)
    k = np.sqrt(2 / (1 + math.sin(p0) * np.sin(phi) + math.cos(p0) * np.cos(phi) * np.cos(lam)))
    x = R_E * k * np.cos(phi) * np.sin(lam)
    y = R_E * k * (math.cos(p0) * np.sin(phi) - math.sin(p0) * np.cos(phi) * np.cos(lam))
    return np.c_[x, -y]

def unwrap(r, ref):
    lon = r[:, 0].copy()
    lon = ((lon - ref + 180) % 360) - 180 + ref
    return np.c_[lon, r[:, 1]]

SH = {}
NEAR = {}
for s, polys in POLY.items():
    # 1) いちばん大きい部分の まわりに まとまる部分（はなれた島や海外の州は入れない）
    outer = [p[0] for p in polys]
    ref = None
    big = max(range(len(outer)), key=lambda i: len(outer[i]) * 0 + abs(area(np.c_[outer[i][:, 0] * math.cos(math.radians(outer[i][:, 1].mean())), outer[i][:, 1]])))
    ref = outer[big][:, 0].mean()
    lon0, lat0 = unwrap(outer[big], ref).mean(0)
    P = [[laea(*unwrap(r, ref).T, lon0, lat0) for r in p] for p in polys]
    areas = [abs(area(p[0])) for p in P]
    inc = {big}
    def bbox(ix):
        a = np.vstack([P[i][0] for i in ix]); return a.min(0), a.max(0)
    changed = True
    while changed:
        changed = False
        (x0, y0), (x1, y1) = bbox(inc)
        diag = math.hypot(x1 - x0, y1 - y0)
        th = max(0.35 * diag, 120.0)
        for i in range(len(P)):
            if i in inc:
                continue
            (a0, b0), (a1, b1) = P[i][0].min(0), P[i][0].max(0)
            dx = max(0, a0 - x1, x0 - a1); dy = max(0, b0 - y1, y0 - b1)
            if math.hypot(dx, dy) <= th or areas[i] >= 0.3 * areas[big]:   # 大きな部分（マレーシアの半島など）は はなれていても入れる
                inc.add(i); changed = True
    omitted = len(P) - len(inc)
    om_area = sum(areas[i] for i in range(len(P)) if i not in inc)
    # 2) 大きさを そろえる（長いほうを 1000）
    (x0, y0), (x1, y1) = bbox(inc)
    span = max(x1 - x0, y1 - y0)
    tol = span * 0.0045
    inc_area = sum(areas[i] for i in inc)
    if inc_area < 2500:          # 小さい国は Natural Earth の形が あらいので のせない（ちずで しめす）
        continue
    scale = 1000.0 / span
    rings, dots = [], []
    for i in sorted(inc):
        p = P[i]
        for k, r in enumerate(p):
            rr = (r - [x0, y0]) * scale
            if s == 'japan':                   # 日本は県の形を つなげるので、となりの県と 同じ点を そのまま使う（線を ずらさない）
                q = np.round(rr)
                ss = q[np.r_[True, np.any(q[1:] != q[:-1], axis=1)]]
                if len(ss) > 1 and (ss[0] == ss[-1]).all():
                    ss = ss[:-1]
            else:
                ss = dp(rr, tol * scale)
            ext = rr.max(0) - rr.min(0)
            if k == 0 and max(ext) < 14:           # 小さすぎて形が見えない島は点にする
                dots.append([round(float(v)) for v in rr.mean(0)])
                continue
            if len(ss) >= 3 and abs(area(ss)) > 2:
                rings.append(ss)
    if rings and dots:                        # 海岸の すぐ近くの 小さな島は、点にしても 海岸と 見分けられないので 描かない
        segA = np.concatenate([r for r in rings]); segB = np.concatenate([np.roll(r, -1, 0) for r in rings])
        keep = []
        for x, y in dots:
            pt = np.array([x, y], float); d = segB - segA
            t = np.clip(((pt - segA) * d).sum(1) / np.maximum((d * d).sum(1), 1e-9), 0, 1)
            if np.sqrt((((segA + d * t[:, None]) - pt) ** 2).sum(1)).min() > 24:
                keep.append([x, y])
        NEAR[s] = len(dots) - len(keep)
        dots = keep
    md = []                                   # 近い点は 1つに まとめる
    for x, y in dots:
        if all((x - a) ** 2 + (y - b) ** 2 > 16 ** 2 for a, b in md):
            md.append([x, y])
    dots = md
    w, h = (x1 - x0) * scale, (y1 - y0) * scale
    pad = 30
    SH[s] = {'d': path([r + pad for r in rings], 1), 'dots': [[x + pad, y + pad] for x, y in dots],
             'vb': [0, 0, round(w + 2 * pad), round(h + 2 * pad)], 'km': round(span / 1000.0, 4),
             'om': omitted, 'oma': round(om_area), 'akm': round(inc_area), 'c': [round(float(lon0), 2), round(float(lat0), 2)]}

print('near-coast islets dropped', sorted(NEAR.items(), key=lambda kv: -kv[1])[:12])
json.dump({'W': WMW, 'H': WMH, 'Q': Q, 'm': WM, 'box': WMBOX, 'gray': WGRAY, 'und': WUND, 'sh': SH,
           'n2s': N2S, 'gray_codes': gray_codes, 'und_notes': notes},
          open(OUT, 'w'), ensure_ascii=False, separators=(',', ':'))
sz = lambda o: len(json.dumps(o, ensure_ascii=False, separators=(',', ':')))
print('world map', WMW, WMH, 'paths', sz(WM) + sz(WGRAY) + sz(WUND), 'shapes', sz(SH))
print('und', notes)
