#!/usr/bin/env bash
# 国の特徴・国の形・けんの くだもの の資料を取ってくる（GitHub Actions で動かす）
#  - 総務省統計局「世界の統計2026」（Excel・PDF）
#  - 農林水産省「特産果樹生産動態等調査」令和5年産（e-Stat）
#  - Natural Earth「Admin 0 – Countries」の日本の立場の版（ne_10m_admin_0_countries_jpn）と、ふつうの版
set -uo pipefail
mkdir -p outw/raw/sekai outw/raw/tokusan outw/raw/ne outw/map
PROV=outw/PROVENANCE_more.tsv
printf 'file\turl\tfetched_utc\tbytes\tsha256\tlast_modified\n' > "$PROV"
UA="JAPAN_map_dictionary/1.0 (+https://github.com/tiju630413-a11y/JAPAN_map_dictionary)"
get () { # url path
  local hdr; hdr=$(mktemp)
  if curl -fsSL --retry 3 --retry-delay 5 -m 300 -A "$UA" -D "$hdr" -o "$2" "$1" && [ -s "$2" ]; then
    local lm; lm=$(grep -i '^last-modified:' "$hdr" | tail -1 | cut -d' ' -f2- | tr -d '\r' || true)
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$2" "$1" "$(date -u +%FT%TZ)" "$(stat -c%s "$2")" "$(sha256sum "$2" | cut -d' ' -f1)" "$lm" >> "$PROV"
  else
    rm -f "$2"; echo "MISS $1" | tee -a outw/raw/MISSING_more.txt
  fi
  rm -f "$hdr"
}

# ---- 世界の統計2026 ----
S=https://www.stat.go.jp/data/sekai
get "$S/0116.htm" outw/raw/sekai/0116.htm
get "$S/index.html" outw/raw/sekai/index.html
get "$S/pdf/2026al.pdf" outw/raw/sekai/2026al.pdf
if [ -s outw/raw/sekai/0116.htm ]; then
  for p in $(grep -oi 'href="[^"]*\.\(xlsx\|xls\)"' outw/raw/sekai/0116.htm | sed 's/href="//I;s/"$//' | sort -u); do
    case "$p" in http*) u="$p";; /*) u="https://www.stat.go.jp$p";; *) u="$S/$p";; esac
    get "$u" "outw/raw/sekai/$(basename "$u")"
  done
fi

# ---- 特産果樹生産動態等調査 令和5年産（e-Stat のファイル一覧から全部） ----
L='https://www.e-stat.go.jp/stat-search/files?toukei=00500503&tstat=000001020907&cycle=7&tclass1=000001032892&tclass2=000001241456&layout=datalist&tclass3val=0'
for pg in 1 2 3 4 5 6 7 8 9 10; do
  get "${L}&page=${pg}" "outw/raw/tokusan/list_p${pg}.html"
  [ -s "outw/raw/tokusan/list_p${pg}.html" ] || break
  grep -q 'statInfId' "outw/raw/tokusan/list_p${pg}.html" || break
  sleep 1
done
for id in $(grep -oh 'statInfId=[0-9]*' outw/raw/tokusan/list_p*.html | sort -u | cut -d= -f2); do
  get "https://www.e-stat.go.jp/stat-search/file-download?statInfId=${id}&fileKind=0" "outw/raw/tokusan/${id}.xls"
  sleep 1
done
get "https://www.maff.go.jp/j/tokei/kouhyou/tokusan_kazyu/" outw/raw/tokusan/maff_index.html

# ---- Natural Earth（パブリックドメイン） ----
NE=https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master
get "$NE/VERSION" outw/raw/ne/VERSION
for v in ne_10m_admin_0_countries_jpn ne_10m_admin_0_countries; do
  for x in shp shx dbf prj cpg; do get "$NE/10m_cultural/$v.$x" "outw/raw/ne/$v.$x"; done
done
get "$NE/10m_cultural/ne_10m_admin_0_countries_jpn.README.html" outw/raw/ne/ne_10m_admin_0_countries_jpn.README.html
get "https://www.naturalearthdata.com/about/terms-of-use/" outw/raw/ne/terms-of-use.html

# 形を軽くする（mapshaper）
if [ -s outw/raw/ne/ne_10m_admin_0_countries_jpn.shp ]; then
  npm install -g mapshaper >/dev/null 2>&1
  J=outw/raw/ne/ne_10m_admin_0_countries_jpn.shp
  mapshaper -i "$J" -info 2> outw/map/ne_jpn_info.txt || true
  mapshaper -i "$J" -o format=csv outw/map/ne_jpn_attrs.csv || true
  mapshaper -i outw/raw/ne/ne_10m_admin_0_countries.shp -o format=csv outw/map/ne_default_attrs.csv || true
  KEEP='ADM0_A3,ISO_A3,ISO_A3_EH,SOV_A3,ADMIN,NAME,NAME_EN,NAME_JA,SOVEREIGNT,TYPE,FCLASS_JP,FCLASS_ISO,CONTINENT'
  for iv in 1500 4000 12000; do
    mapshaper -i "$J" -filter-fields "$KEEP" -simplify interval=$iv keep-shapes -o format=geojson precision=0.0001 "outw/map/ne_jpn_i${iv}.json" || true
  done
fi
cut -f1,2,4 "$PROV"
[ -f outw/raw/MISSING_more.txt ] && cat outw/raw/MISSING_more.txt
exit 0
