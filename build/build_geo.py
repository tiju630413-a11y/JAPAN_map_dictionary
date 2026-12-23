"""国土数値情報（行政区域）を軽くした GeoJSON から、ページで使う SVG の形を作る。
使い方: python3 build_geo.py <sourcesのフォルダ> <出力geo.json>
"""
import json, math, sys
from collections import defaultdict
import numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]

def load(fn):
    g = json.load(open(f'{SRC}/map/{fn}'))
    res = {}
    for f in g['features']:
        pc = f['properties']['pc']
        geom = f['geometry']
        polys = geom['coordinates'] if geom['type'] == 'MultiPolygon' else [geom['coordinates']]
        res[pc] = polys
    assert len(res) == 47, (fn, len(res))
    return res

G200, G600, G1500 = load('pref_i200.json'), load('pref_i600.json'), load('pref_i1500.json')

KX = 111.32 * math.cos(math.radians(35))  # だいたいの km（遠い島を探すときだけに使う）
def km(lon, lat):
    return np.stack([np.asarray(lon) * KX, np.asarray(lat) * 110.57], -1)

# ---------- 遠くの小さな島（2 km² 未満）を点にする ----------
isl = json.load(open(f'{SRC}/map/islands_lt2km2.json'))['features']
isl = [f for f in isl if f['geometry']]
IP = np.array([f['geometry']['coordinates'] for f in isl], float)
IA = np.array([f['properties']['a_m2'] for f in isl], float)
IC = np.array([f['properties']['pc'] for f in isl])
IK = km(IP[:, 0], IP[:, 1]).astype(np.float32)

def verts(G):
    out = []
    for pc, polys in G.items():
        for poly in polys:
            for x, y in poly[0]:
                out.append((x, y))
    return np.array(out)

def nearest(PK, V):
    VK = km(V[:, 0], V[:, 1]).astype(np.float32)
    d = np.empty(len(PK), np.float32)
    for i in range(0, len(PK), 3000):
        b = PK[i:i + 3000]
        d[i:i + 3000] = np.sqrt(((b[:, None, :] - VK[None]) ** 2).sum(-1).min(1))
    return d

def dots_for(G, far_km=15, merge_km=12):
    """G の形から far_km 以上はなれた小さな島を、merge_km 以内でまとめて点にする"""
    d = nearest(IK, verts(G))
    idx = np.where(d > far_km)[0]
    used = np.zeros(len(IP), bool)
    out = []
    for i in sorted(idx, key=lambda i: -IA[i]):
        if used[i]:
            continue
        dd = np.sqrt(((IK[idx] - IK[i]) ** 2).sum(1))
        mem = idx[(dd < merge_km) & (IC[idx] == IC[i]) & ~used[idx]]
        used[mem] = True
        out.append({'pc': str(IC[i]), 'lon': float(IP[i, 0]), 'lat': float(IP[i, 1]), 'n': int(len(mem)), 'a': int(IA[mem].sum())})
    return out

# 陸の中にある小さな形（陸に囲まれたかけら）は点にしない
from matplotlib.path import Path as MPath
def outers(G):
    out = []
    for pc_, polys_ in G.items():
        for poly_ in polys_:
            a_ = np.array(poly_[0])
            out.append((MPath(a_), a_[:, 0].min(), a_[:, 1].min(), a_[:, 0].max(), a_[:, 1].max()))
    return out
def on_land(O, lon, lat):
    return any(x0 <= lon <= x1 and y0 <= lat <= y1 and p.contains_point((lon, lat)) for p, x0, y0, x1, y1 in O)
_dots_for = dots_for
def dots_for(G, far_km=15, merge_km=12):
    out = _dots_for(G, far_km, merge_km)
    O = outers(G)
    keep = [d for d in out if not on_land(O, d['lon'], d['lat'])]
    print('dots', len(out), '-> not on land', len(keep))
    return keep

DOTS_MAP = dots_for(G1500)          # 日本地図用（2 km² 以上の島は形で描く）
DOTS_CARD = dots_for(G200, 8, 8)    # カード用（0.2 km² 以上の島は形で描く）

def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]
def bunion(a, b):
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
def poly_area_deg(ring):
    s = 0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2

# ---------- 日本地図（本図＋2つの枠） ----------
# 本図: 東経128.0〜149.2度、北緯29.6〜45.7度。北緯37.5度の緯線で縮尺を合わせる正距円筒図法
MAIN = dict(lon0=128.0, lat1=45.7, cos=math.cos(math.radians(37.5)))
W = 1000.0
K = W / ((149.2 - 128.0) * MAIN['cos'])
H = (45.7 - 29.6) * K
def p_main(lon, lat):
    return ((lon - MAIN['lon0']) * MAIN['cos'] * K, (MAIN['lat1'] - lat) * K)

# 枠1（左上）: 沖縄県と、鹿児島県のうち北緯30度より南の島
SW = dict(lon0=122.75, lon1=131.55, lat0=23.9, lat1=30.05, cos=math.cos(math.radians(27)))
# 枠2（右下）: 東京都のうち北緯28度より南の島（小笠原諸島）
OG = dict(lon0=135.8, lon1=154.3, lat0=20.2, lat1=27.95, cos=math.cos(math.radians(24)))
def frame_box(F, x, y, wmax, hmax):
    w = (F['lon1'] - F['lon0']) * F['cos']
    h = F['lat1'] - F['lat0']
    k = min(wmax / w, hmax / h)
    F.update(k=k, x=x, y=y, w=w * k, h=h * k)
    return F
frame_box(SW, 6, 6, 480, 290)
frame_box(OG, 0, 0, 370, 230)
OG['x'] = W - OG['w'] - 6
OG['y'] = H - OG['h'] - 6
def p_frame(F, lon, lat):
    return (F['x'] + (lon - F['lon0']) * F['cos'] * F['k'], F['y'] + (F['lat1'] - lat) * F['k'])

def which(pc, lon, lat):
    if pc == '47' or (pc == '46' and lat < 30.0):
        return 'SW'
    if pc == '13' and lat < 28.0:
        return 'OG'
    return 'MAIN'
def proj_map(pc, lon, lat, fr=None):
    fr = fr or which(pc, lon, lat)
    if fr == 'SW':
        return p_frame(SW, lon, lat)
    if fr == 'OG':
        return p_frame(OG, lon, lat)
    return p_main(lon, lat)

def ring_centroid(ring):
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    return sum(xs) / len(xs), sum(ys) / len(ys)

# ---------- 経路（SVG path）を作る ----------
def path(rings, mind=0.9):
    """rings: [[(x,y),...],...] 画面の座標。近すぎる点を省いて、相対座標の整数で書く"""
    parts = []
    for ring in rings:
        pts = []
        for x, y in ring:
            if pts and math.hypot(x - pts[-1][0], y - pts[-1][1]) < mind:
                continue
            pts.append((x, y))
        if len(pts) > 2 and math.hypot(pts[0][0] - pts[-1][0], pts[0][1] - pts[-1][1]) < mind:
            pts.pop()
        if len(pts) < 3:
            continue
        q = [(round(x), round(y)) for x, y in pts]
        dedup = [q[0]]
        for p in q[1:]:
            if p != dedup[-1]:
                dedup.append(p)
        if len(dedup) < 3:
            continue
        s = f'M{dedup[0][0]} {dedup[0][1]}l' + ' '.join(f'{b[0]-a[0]} {b[1]-a[1]}' for a, b in zip(dedup, dedup[1:])) + 'z'
        s = s.replace(' -', '-')
        parts.append(s)
    return ''.join(parts)

def rings_of(polys):
    # 穴（内側の輪）は、簡略化でできた細いすき間だけなので描かない
    for poly in polys:
        yield poly[0]

# 日本地図の経路
def add_dot(lst, x, y, mind):
    if all(math.hypot(x - a, y - b) >= mind for a, b in lst):
        lst.append([round(x, 1), round(y, 1)])

MAP = {}
MAPMAIN = {}
MAPDOTS = defaultdict(list)
RING = {}
for d in DOTS_MAP:
    x, y = proj_map(d['pc'], d['lon'], d['lat'])
    add_dot(MAPDOTS[d['pc']], x, y, 8)
for pc, polys in G1500.items():
    rings = []
    mrings = []
    rb = {}
    for poly in polys:
        fr = which(pc, *ring_centroid(poly[0]))
        rr = [proj_map(pc, x, y, fr) for x, y in poly[0]]
        b = bbox(rr)
        if max(b[2] - b[0], b[3] - b[1]) < 6:   # 画面で小さすぎる島は点にする
            add_dot(MAPDOTS[pc], (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 8)
        else:
            rings.append(rr)
        rb[fr] = bunion(rb[fr], b) if fr in rb else b
        if fr == 'MAIN':
            mrings.append(rr)
    MAP[pc] = path(rings, 1.0)
    MAPMAIN[pc] = path(mrings, 3.0)
    # いちばん大きな島のまわりに輪をかく（小さな地図で場所がわかるように）
    big = max(polys, key=lambda p: poly_area_deg(p[0]))
    fr = which(pc, *ring_centroid(big[0]))
    b = bbox([proj_map(pc, x, y, fr) for x, y in big[0]])
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    RING[pc] = [round(cx, 1), round(cy, 1), round(max(26, max(b[2] - b[0], b[3] - b[1]) / 2 + 16), 1)]

# 隣どうしの県（色分けのため）: 同じ頂点を2つ以上もつ
vset = defaultdict(set)
for pc, polys in G1500.items():
    for ring in rings_of(polys):
        for x, y in ring:
            vset[(round(x, 5), round(y, 5))].add(pc)
adj = defaultdict(lambda: defaultdict(int))
for v, s in vset.items():
    if len(s) > 1:
        for a in s:
            for b in s:
                if a != b:
                    adj[a][b] += 1
ADJ = {a: sorted(b for b, n in m.items() if n >= 2) for a, m in adj.items()}
# 色: 隣と同じにならないように（次数の多い順に、使える色のうち いちばん少ない色）
order = sorted(G1500, key=lambda pc: (-len(ADJ.get(pc, [])), pc))
COL = {}
NC = 5
use = [0] * NC
for pc in order:
    bad = {COL[b] for b in ADJ.get(pc, []) if b in COL}
    ok = [c for c in range(NC) if c not in bad]
    c = min(ok, key=lambda c: (use[c], c))
    COL[pc] = c
    use[c] += 1

# ---------- カードの形（県ごとの図法） ----------
def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return [min(xs), min(ys), max(xs), max(ys)]
def bunion(a, b):
    return [min(a[0], b[0]), min(a[1], b[1]), max(a[2], b[2]), max(a[3], b[3])]
def bdist_km(a, b):
    dx = max(0, max(a[0], b[0]) - min(a[2], b[2])) * KX
    dy = max(0, max(a[1], b[1]) - min(a[3], b[3])) * 110.57
    return math.hypot(dx, dy)
def poly_area_deg(ring):
    s = 0
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        s += x1 * y2 - x2 * y1
    return abs(s) / 2

CARD = {}
for pc in sorted(G200):
    polys = G200[pc]
    parts = [{'bb': bbox(p[0]), 'a': poly_area_deg(p[0]), 'poly': p} for p in polys]
    big = max(parts, key=lambda p: p['a'])
    # 本体: いちばん大きな島から 40 km 以内でつながる島と、いちばん大きな島から 60 km 以内の島
    inc = [big]
    changed = True
    while changed:
        changed = False
        for p in parts:
            if p in inc:
                continue
            if bdist_km(p['bb'], big['bb']) <= 60 or any(bdist_km(p['bb'], q['bb']) <= 40 for q in inc):
                inc.append(p); changed = True
    bb_main = inc[0]['bb']
    for p in inc:
        bb_main = bunion(bb_main, p['bb'])
    dots = [d for d in DOTS_CARD if d['pc'] == pc]
    bb_all = big['bb']
    for p in parts:
        bb_all = bunion(bb_all, p['bb'])
    for d in dots:
        bb_all = bunion(bb_all, [d['lon'], d['lat'], d['lon'], d['lat']])
    def view(bb, G, size, mind):
        lat0 = (bb[1] + bb[3]) / 2
        c = math.cos(math.radians(lat0))
        w = (bb[2] - bb[0]) * c
        h = bb[3] - bb[1]
        k = size / max(w, h)
        pad = 0.07 * size
        def pr(lon, lat):
            return (pad + (lon - bb[0]) * c * k, pad + (bb[3] - lat) * k)
        vb = [0, 0, round(w * k + 2 * pad), round(h * k + 2 * pad)]
        ds = []
        for d in dots:
            if bb[0] - 0.01 <= d['lon'] <= bb[2] + 0.01 and bb[1] - 0.01 <= d['lat'] <= bb[3] + 0.01:
                add_dot(ds, *pr(d['lon'], d['lat']), 14)
        rings = []
        for ring in rings_of(G[pc]):
            rr = [pr(x, y) for x, y in ring]
            b = bbox(rr)
            if not (b[2] > -pad and b[0] < vb[2] + pad and b[3] > -pad and b[1] < vb[3] + pad):
                continue   # 枠の外
            if max(b[2] - b[0], b[3] - b[1]) < size * 0.008:   # 小さすぎる島は点にする
                add_dot(ds, (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, 14 * size / 1000)
            else:
                rings.append(rr)
        # 枠の外に大きくはみ出す部分は描かない（vb の外は SVG が切る）
        return {'vb': vb, 'd': path(rings, mind), 'dots': ds, 'k': k}
    ratio = ((bb_all[2] - bb_all[0]) * (bb_all[3] - bb_all[1])) / max(1e-9, (bb_main[2] - bb_main[0]) * (bb_main[3] - bb_main[1]))
    main = view(bb_main, G200, 1000, 1.2)
    tile = view(bb_main, G600, 300, 0.9)
    akm = sum(p_['a'] * 111.32 * math.cos(math.radians((p_['bb'][1] + p_['bb'][3]) / 2)) * 110.57 for p_ in inc)
    ent = {'main': {k: main[k] for k in ('vb', 'd', 'dots')}, 'tile': {k: tile[k] for k in ('vb', 'd', 'dots')},
           'tk': round(tile['k'], 4), 'akm': round(akm, 1),
           'ratio': round(ratio, 1), 'nparts': len(parts), 'nmain': len(inc), 'ndots': len(dots),
           'bb_main': [round(v, 3) for v in bb_main], 'bb_all': [round(v, 3) for v in bb_all]}
    outside = [p for p in parts if p not in inc] + [d for d in dots if not (bb_main[0] - 0.02 <= d['lon'] <= bb_main[2] + 0.02 and bb_main[1] - 0.02 <= d['lat'] <= bb_main[3] + 0.02)]
    ent['nout'] = len(outside)
    if outside and ratio > 1.15:
        allv = view(bb_all, G200, 1000, 1.2)
        ent['all'] = {k: allv[k] for k in ('vb', 'd', 'dots')}
    CARD[pc] = ent


# ---------- 陸でとなりあう都道府県（境界線を共有する長さ。約200 m に簡略化した線で数える） ----------
edges = defaultdict(set)
for pc, polys in G200.items():
    for poly in polys:
        for ring in poly:
            for a_, b_ in zip(ring, ring[1:]):
                kk = tuple(sorted([(round(a_[0], 6), round(a_[1], 6)), (round(b_[0], 6), round(b_[1], 6))]))
                edges[kk].add(pc)
NBL = defaultdict(float)
for (a_, b_), st in edges.items():
    assert len(st) <= 2, st
    if len(st) == 2:
        x_, y_ = sorted(st)
        c_ = math.cos(math.radians((a_[1] + b_[1]) / 2))
        NBL[(x_, y_)] += math.hypot((a_[0] - b_[0]) * 111.32 * c_, (a_[1] - b_[1]) * 110.57)
NB = defaultdict(dict)
for (x_, y_), l_ in NBL.items():
    NB[x_][y_] = round(l_, 1); NB[y_][x_] = round(l_, 1)

# ---------- 名前を置く点（日本地図の座標。いちばん大きな島の中で、ふちから いちばん遠い点） ----------
LP = {}
LPC = {}
for pc, polys in G1500.items():
    big = max(polys, key=lambda p_: poly_area_deg(p_[0]))
    fr = which(pc, *ring_centroid(big[0]))
    rr = np.array([proj_map(pc, x, y, fr) for x, y in big[0]])
    mp = MPath(rr)
    x0, y0 = rr.min(0); x1, y1 = rr.max(0)
    cand = []
    for gx in np.linspace(x0, x1, 44):
        for gy in np.linspace(y0, y1, 44):
            if not mp.contains_point((gx, gy)):
                continue
            # ふちまでの距離（辺までの距離をちゃんと計る）
            a_ = rr[:-1]; b_ = rr[1:]; ab = b_ - a_
            t_ = np.clip(((gx - a_[:, 0]) * ab[:, 0] + (gy - a_[:, 1]) * ab[:, 1]) / np.maximum((ab ** 2).sum(1), 1e-9), 0, 1)
            px = a_[:, 0] + t_ * ab[:, 0]; py = a_[:, 1] + t_ * ab[:, 1]
            d_ = float(np.sqrt((px - gx) ** 2 + (py - gy) ** 2).min())
            cand.append((d_, float(gx), float(gy)))
    cand.sort(reverse=True)
    best = cand[0]
    LP[pc] = [round(best[1], 1), round(best[2], 1), round(best[0], 1)]
    keep = [c for c in cand if c[0] >= best[0] * 0.2][:60]
    LPC[pc] = [[round(x, 1), round(y, 1), round(d, 1)] for d, x, y in keep]

# ---------- 地方ごとの日本地図の切りとり（総務省統計局 家計調査の10地方） ----------
import os
RJ = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'regions.json')))
RB = {}
for R in RJ['R']:
    if R['k'] == 'okinawa':
        b = [SW['x'], SW['y'], SW['x'] + SW['w'], SW['y'] + SW['h']]
    else:
        b = None
        for pc in R['pcs']:
            bb = CARD[pc]['bb_main']
            for lon, lat in ((bb[0], bb[1]), (bb[2], bb[3]), (bb[0], bb[3]), (bb[2], bb[1])):
                x, y = proj_map(pc, lon, lat, 'MAIN')
                b = [x, y, x, y] if b is None else [min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)]
        w_, h_ = b[2] - b[0], b[3] - b[1]
        pad = 0.07 * max(w_, h_)
        b = [b[0] - pad, b[1] - pad, b[2] + pad, b[3] + pad]
    w_, h_ = b[2] - b[0], b[3] - b[1]
    cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
    if h_ / w_ > 1.15:
        w_ = h_ / 1.15
    if h_ / w_ < 0.72:
        h_ = w_ * 0.72
    RB[R['k']] = [round(cx - w_ / 2, 1), round(cy - h_ / 2, 1), round(w_, 1), round(h_, 1)]

geo = {'W': W, 'H': round(H), 'frames': {k: {kk: round(F[kk], 1) for kk in ('x', 'y', 'w', 'h')} for k, F in (('SW', SW), ('OG', OG))},
       'MAP': MAP, 'MAPMAIN': MAPMAIN, 'RING': RING, 'MAPDOTS': MAPDOTS, 'ADJ': ADJ, 'COL': COL, 'CARD': CARD,
       'DOTS_MAP': DOTS_MAP, 'DOTS_CARD': DOTS_CARD, 'NB': NB, 'LP': LP, 'LPC': LPC, 'RB': RB}
json.dump(geo, open(OUT, 'w'), ensure_ascii=False)
print('W,H', W, round(H), geo['frames'])
print('colors', use)
for pc in sorted(CARD):
    c = CARD[pc]
    print(pc, 'col', COL[pc], 'adj', len(ADJ.get(pc, [])), 'parts', c['nparts'], 'main', c['nmain'], 'dots', c['ndots'], 'ratio', c['ratio'], 'all' in c,
          'len', len(c['main']['d']), len(c['tile']['d']), len(MAP[pc]))
print('neighbors', sum(len(v) for v in NB.values()) // 2, 'RB', RB)
print('map dots', len(DOTS_MAP), 'card dots', len(DOTS_CARD))
print('sizes: map', sum(len(v) for v in MAP.values()), 'card', sum(len(c['main']['d']) + len(c.get('all', {}).get('d', '')) for c in CARD.values()), 'tile', sum(len(c['tile']['d']) for c in CARD.values()))
