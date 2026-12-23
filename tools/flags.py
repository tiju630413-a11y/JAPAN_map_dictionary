#!/usr/bin/env python3
"""国旗の画像を Wikimedia Commons から取り、ライセンスなどを記録する（GitHub Actions で動かす）。
使い方: flags.py flags.tsv outw
flags.tsv: slug<TAB>ファイル名候補（| で区切る。先に書いたものから使う）
出力: outw/flags/<slug>.svg と outw/flags.json
"""
import json, sys, time, hashlib, urllib.parse, urllib.request, datetime

UA = "JAPAN_map_dictionary/1.0 (https://github.com/tiju630413-a11y/JAPAN_map_dictionary; GitHub Actions)"
API = "https://commons.wikimedia.org/w/api.php"
tsv, out = sys.argv[1], sys.argv[2]
import os
os.makedirs(f"{out}/flags", exist_ok=True)


def http(url, tries=5):
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except Exception as e:
            if i == tries - 1:
                raise
            time.sleep(3 * (i + 1))


def info(titles):
    q = {"action": "query", "format": "json", "formatversion": "2", "redirects": "1",
         "prop": "imageinfo", "iiprop": "url|size|sha1|mime|timestamp|user|extmetadata",
         "titles": "|".join("File:" + t for t in titles)}
    d = json.loads(http(API + "?" + urllib.parse.urlencode(q)))
    norm = {n["from"]: n["to"] for n in d["query"].get("normalized", [])}
    redir = {n["from"]: n["to"] for n in d["query"].get("redirects", [])}
    pages = {p["title"]: p for p in d["query"]["pages"]}
    res = {}
    for t in titles:
        k = "File:" + t
        k = norm.get(k, k)
        k2 = redir.get(k, k)
        p = pages.get(k2)
        if p and not p.get("missing") and p.get("imageinfo"):
            res[t] = (k2, p["imageinfo"][0])
    return res


rows = []
for line in open(tsv, encoding="utf-8"):
    line = line.rstrip("\n")
    if not line or line.startswith("#"):
        continue
    slug, cands = line.split("\t")
    rows.append((slug, [c.strip() for c in cands.split("|") if c.strip()]))

allc = sorted({c for _, cs in rows for c in cs})
found = {}
for i in range(0, len(allc), 40):
    found.update(info(allc[i:i + 40]))
    time.sleep(1)

meta = {}
miss = []
for slug, cs in rows:
    hit = next((c for c in cs if c in found), None)
    if not hit:
        miss.append(slug)
        continue
    title, ii = found[hit]
    if ii.get("mime") != "image/svg+xml":
        miss.append(slug)
        continue
    data = http(ii["url"])
    sha1 = hashlib.sha1(data).hexdigest()
    assert sha1 == ii["sha1"], (slug, "sha1 mismatch")
    open(f"{out}/flags/{slug}.svg", "wb").write(data)
    em = ii.get("extmetadata", {})
    g = lambda k: (em.get(k) or {}).get("value", "")
    meta[slug] = {
        "asked": hit, "title": title, "url": ii["url"], "page": ii.get("descriptionurl", ""),
        "width": ii.get("width"), "height": ii.get("height"), "sha1": sha1, "bytes": len(data),
        "rev_timestamp": ii.get("timestamp"), "rev_user": ii.get("user"),
        "license": g("LicenseShortName"), "license_url": g("LicenseUrl"), "usage_terms": g("UsageTerms"),
        "attribution_required": g("AttributionRequired"), "copyrighted": g("Copyrighted"),
        "restrictions": g("Restrictions"), "artist": g("Artist"), "credit": g("Credit"),
        "attribution": g("Attribution"),
    }
    time.sleep(0.5)

json.dump({"fetched_utc": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
           "api": API, "flags": meta, "missing": miss},
          open(f"{out}/flags.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(len(meta), "flags;", "missing:", miss)
from collections import Counter
print(Counter(m["license"] for m in meta.values()))
