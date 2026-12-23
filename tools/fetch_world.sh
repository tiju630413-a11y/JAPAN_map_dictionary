#!/usr/bin/env bash
# ② 国・国旗 の一次資料を取ってくる（GitHub Actions で動かす）
#  外務省のサイトは Actions からは取れない（403）ので、ブラウザで読んだ内容を build/ に記録する。
#  ここでは 常用漢字表（文化庁）と 国旗及び国歌に関する法律（e-Gov）を取る。
set -uo pipefail
mkdir -p outw/raw/law outw/raw/bunka
PROV=outw/PROVENANCE.tsv
printf 'file\turl\tfetched_utc\tbytes\tsha256\tlast_modified\n' > "$PROV"
UA="JAPAN_map_dictionary/1.0 (+https://github.com/tiju630413-a11y/JAPAN_map_dictionary)"
get () { # url path
  local hdr; hdr=$(mktemp)
  if curl -fsSL --retry 3 --retry-delay 5 -m 120 -A "$UA" -D "$hdr" -o "$2" "$1" && [ -s "$2" ]; then
    local lm; lm=$(grep -i '^last-modified:' "$hdr" | tail -1 | cut -d' ' -f2- | tr -d '\r' || true)
    printf '%s\t%s\t%s\t%s\t%s\t%s\n' "$2" "$1" "$(date -u +%FT%TZ)" "$(stat -c%s "$2")" "$(sha256sum "$2" | cut -d' ' -f1)" "$lm" >> "$PROV"
  else
    rm -f "$2"; echo "MISS $1" | tee -a outw/raw/MISSING.txt
  fi
  rm -f "$hdr"
}
# 常用漢字表（平成22年内閣告示第2号、文化庁）: 漢字の読みの確認用
K=https://www.bunka.go.jp/kokugo_nihongo/sisaku/joho/joho/kijun/naikaku/kanji/index.html
get "$K" outw/raw/bunka/kanji_index.html
if [ -s outw/raw/bunka/kanji_index.html ]; then
  for p in $(grep -o 'href="[^"]*\.pdf"' outw/raw/bunka/kanji_index.html | sed 's/href="//;s/"$//' | grep -i 'joyo' | sort -u); do
    case "$p" in http*) u="$p";; /*) u="https://www.bunka.go.jp$p";; *) u="$(dirname "$K")/$p";; esac
    get "$u" "outw/raw/bunka/$(basename "$u")"
  done
fi
# 国旗及び国歌に関する法律（e-Gov 法令API）
for f in xml json; do
  get "https://laws.e-gov.go.jp/api/2/law_data/411AC0000000127?law_full_text_format=$f" "outw/raw/law/kokki_kokka.$f"
done
cut -f1,2,4 "$PROV"
[ -f outw/raw/MISSING.txt ] && cat outw/raw/MISSING.txt
exit 0
