#!/usr/bin/env bash
# 一次資料をダウンロードし、URL・取得日時・サイズ・sha256・サーバーの更新日時を記録する。
set -euo pipefail
mkdir -p work out/raw out/map
UA="Mozilla/5.0 (compatible; zukan-fetch; +https://github.com/${GITHUB_REPOSITORY:-local})"
PROV=out/PROVENANCE.tsv
printf 'file\turl\tfetched_utc\tbytes\tsha256\tlast_modified\tcontent_disposition\n' > "$PROV"

get () { # get <url> <path>
  local url="$1" path="$2" hdr
  hdr=$(mktemp)
  local env=()
  case "$url" in https://www.gsi.go.jp/*) env=(env OPENSSL_CONF="$PWD/tools/openssl-legacy.cnf");; esac
  "${env[@]}" curl -fSL --retry 4 --retry-delay 5 -A "$UA" -D "$hdr" -o "$path" "$url"
  local lm cd
  lm=$(grep -i '^last-modified:' "$hdr" | tail -1 | cut -d' ' -f2- | tr -d '\r' || true)
  cd=$(grep -i '^content-disposition:' "$hdr" | tail -1 | cut -d' ' -f2- | tr -d '\r' || true)
  printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$(basename "$path")" "$url" "$(date -u +%FT%TZ)" \
    "$(stat -c %s "$path")" "$(sha256sum "$path" | cut -d' ' -f1)" "$lm" "$cd" >> "$PROV"
  rm -f "$hdr"
}

# 国土数値情報（行政区域）2026年（令和8年）1月1日時点・全国（大きいので work/ に置き、コミットしない）
get "https://nlftp.mlit.go.jp/ksj/gml/data/N03/N03-2026/N03-20260101_GML.zip" work/N03-20260101_GML.zip
get "https://nlftp.mlit.go.jp/ksj/gml/datalist/N03_Boundary_undetermined.pdf" out/raw/N03_Boundary_undetermined.pdf

# 国土地理院 全国都道府県市区町村別面積調（令和8年10月1日時点）
get "https://www.gsi.go.jp/KOKUJYOHO/MENCHO/backnumber/R8_10_mencho.csv" out/raw/R8_10_mencho.csv
get "https://www.gsi.go.jp/KOKUJYOHO/MENCHO/backnumber/GSI-menseki20261001.pdf" out/raw/GSI-menseki20261001.pdf
get "https://www.gsi.go.jp/KOKUJYOHO/MENCHO/backnumber/R8_10_sanko.pdf" out/raw/R8_10_sanko.pdf

# 総務省統計局 令和7年国勢調査 人口等基本集計（e-Stat）
#   1-1 男女別人口…－全国、都道府県、市区町村
#   3-2 男女、年齢（各歳）、出生の月…－全国、都道府県、21大都市、21大都市の区、県庁所在市、人口20万以上の市
get "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040506423&fileKind=0" out/raw/kokusei2025_1-1.xlsx
get "https://www.e-stat.go.jp/stat-search/file-download?statInfId=000040506434&fileKind=0" out/raw/kokusei2025_3-2.xlsx

# 総務省統計局 小売物価統計調査 調査市町村（「都道府県庁所在市」の列がある）
get "https://www.stat.go.jp/data/kouri/doukou/pdf/shityou-k2025.pdf" out/raw/shityou-k2025.pdf

# 総務省 全国地方公共団体コード（都道府県名・市区町村名の読みがな）
get "https://www.soumu.go.jp/main_content/000925835.xlsx" out/raw/soumu_code_000925835.xlsx

cat "$PROV"
