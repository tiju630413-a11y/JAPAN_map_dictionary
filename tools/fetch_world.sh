#!/usr/bin/env bash
# ② 国・国旗 の一次資料を取ってくる（GitHub Actions で動かす）
set -euo pipefail
mkdir -p outw/raw/mofa/data outw/raw/kids outw/raw/law
PROV=outw/PROVENANCE.tsv
printf 'file\turl\tfetched_utc\tbytes\tsha256\tlast_modified\tcontent_disposition\n' > "$PROV"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
get () {
  local url="$1" path="$2" hdr
  hdr=$(mktemp)
  curl -fSL --retry 4 --retry-delay 5 -A "$UA" -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" -H "Accept-Language: ja,en;q=0.8" -D "$hdr" -o "$path" "$url" || { rm -f "$hdr" "$path"; return 1; }
  local lm cd
  lm=$(grep -i '^last-modified:' "$hdr" | tail -1 | cut -d' ' -f2- | tr -d '\r' || true)
  cd=$(grep -i '^content-disposition:' "$hdr" | tail -1 | cut -d' ' -f2- | tr -d '\r' || true)
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$path" "$url" "$(date -u +%FT%TZ)" "$(stat -c%s "$path")" "$(sha256sum "$path" | cut -d' ' -f1)" "$lm" "$cd" >> "$PROV"
  rm -f "$hdr"
}
B=https://www.mofa.go.jp/mofaj
# 外務省「国・地域」と地域ごとのページ、世界の国の数
get "$B/area/index.html" outw/raw/mofa/area_index.html
for r in asia pacific n_america latinamerica europe middleeast africa; do
  get "$B/area/$r.html" "outw/raw/mofa/region_$r.html"; sleep 1
done
get "$B/area/world.html" outw/raw/mofa/world.html
# キッズ外務省「世界の国々 基本情報」「世界の国旗」（読みがな・首都の確認用）
get "$B/kids/ichiran/basic.html" outw/raw/kids/basic.html
get "$B/kids/kokki/list.html" outw/raw/kids/kokki_list.html
for js in $(grep -ho 'src="[^"]*\.js[^"]*"' outw/raw/kids/basic.html outw/raw/kids/kokki_list.html | sed 's/src="//;s/"$//' | sort -u); do
  case "$js" in
    http*) u="$js";;
    /*) u="https://www.mofa.go.jp$js";;
    *) u="$B/kids/ichiran/$js";;
  esac
  n=$(echo "$js" | sed 's/[^A-Za-z0-9._-]/_/g')
  get "$u" "outw/raw/kids/js_$n" || echo "MISS js $u" | tee -a outw/raw/MISSING.txt
  sleep 1
done
for j in $(grep -ho '["'"'"'][^"'"'"']*\.json["'"'"']' outw/raw/kids/js_* 2>/dev/null | tr -d "\"'" | sort -u); do
  case "$j" in
    http*) u="$j";; /*) u="https://www.mofa.go.jp$j";; *) u="$B/kids/ichiran/$j";;
  esac
  n=$(echo "$j" | sed 's/[^A-Za-z0-9._-]/_/g')
  get "$u" "outw/raw/kids/json_$n" || echo "MISS json $u" | tee -a outw/raw/MISSING.txt
  sleep 1
done
# 各国の「基礎データ」（首都の確認用）
for s in $(grep -o 'href="[a-z_/]*/index\.html"' outw/raw/mofa/area_index.html | sed 's/href="//;s/\/index\.html"//;s/^\/mofaj\/area\///' | sort -u); do
  case "$s" in n_korea|taiwan|plo|hongkong|macao) continue;; esac
  get "$B/area/$s/data.html" "outw/raw/mofa/data/$s.html" || echo "MISS data $s" | tee -a outw/raw/MISSING.txt
  sleep 1
done
# 国旗及び国歌に関する法律（e-Gov 法令API）
get "https://laws.e-gov.go.jp/api/2/law_data/411AC0000000127?law_full_text_format=xml" outw/raw/law/kokki_kokka.xml
get "https://laws.e-gov.go.jp/api/2/law_data/411AC0000000127?law_full_text_format=json" outw/raw/law/kokki_kokka.json
cat "$PROV" | cut -f1,2,4 | head -20
wc -l "$PROV"
