"""郷土料理百選（農林水産省）の料理名に、確かめた読みがなをつける。
使い方: python3 build_kyodo.py <sourcesのフォルダ> <出力kyodo.json>
"""
import html, json, os, re, sys, unicodedata
SRC, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__))
H = json.load(open(os.path.join(HERE, 'hyakusen.json')))
Y = {k: v for k, v in json.load(open(os.path.join(HERE, 'kyodo_yomi.json'))).items() if not k.startswith('_')}
KANJI = re.compile(r'[\u3400-\u9fff々]')
def hira(s):
    s = unicodedata.normalize('NFKC', s)
    return ''.join(chr(ord(c) - 0x60) if 'ァ' <= c <= 'ヶ' else c for c in s)
def page_text(slug):
    s = open(f'{SRC}/raw/kyodo/{slug}.html', encoding='utf-8').read()
    hs = [html.unescape(re.sub('<[^>]+>', '', x)).strip() for x in re.findall(r'<h2[^>]*>(.*?)</h2>', s, re.S)]
    t = re.search(r'<title>(.*?)</title>', s, re.S).group(1)
    return ' '.join(hs) + ' ' + html.unescape(t)
def ruby(name, yomi):
    """漢字のかたまりごとに {漢字|よみ} にする。かなの部分は読みと一致しなければならない"""
    parts = re.findall(r'[\u3400-\u9fff々]+|[^\u3400-\u9fff々]+', name)
    pat = ''.join('(.+?)' if KANJI.match(p) else re.escape(hira(p)) for p in parts)
    m = re.fullmatch(pat, yomi)
    assert m, (name, yomi)
    out, g = [], iter(m.groups())
    for p in parts:
        out.append(f'{{{p}|{next(g)}}}' if KANJI.match(p) else p)
    return ''.join(out)
res, miss = {}, []
for pc, dishes in H['D'].items():
    lst = []
    for n in dishes:
        if not KANJI.search(n):
            lst.append({'n': n, 'ok': True})
            continue
        y = Y.get(n)
        if not y:
            lst.append({'n': n, 'ok': False}); miss.append(n)
            continue
        if y['src'].startswith('menu/'):
            t = hira(page_text(y['src']))
            assert y['chk'] in t, (n, y, t[:200])
        if y['src'] == 'table+ryouri':
            assert n in H['_yomi_in_table'], n
        lst.append({'n': n, 'ok': True, 'y': y['y'], 'h': ruby(n, y['y']), 'src': y['src']})
    res[pc] = lst
assert all(any(d['ok'] for d in v) for v in res.values()), [pc for pc, v in res.items() if not any(d['ok'] for d in v)]
json.dump(res, open(OUT, 'w'), ensure_ascii=False, indent=1)
print('dishes', sum(len(v) for v in res.values()), 'ok', sum(d['ok'] for v in res.values() for d in v), 'no reading:', miss)
