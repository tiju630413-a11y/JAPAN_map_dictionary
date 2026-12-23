#!/usr/bin/env bash
# 国土数値情報（行政区域）を都道府県ごとにまとめ、表示用に軽くする。
set -euo pipefail
pip install --quiet openpyxl
python3 tools/xlsx_dump.py out/raw

mkdir -p work/n03 out/map
unzip -l work/N03-20260101_GML.zip > out/map/n03_ziplist.txt
unzip -q -o work/N03-20260101_GML.zip -d work/n03
# 2026年版のzipには都道府県単位のファイル（*_prefecture.shp）が入っているので、それを使う
SHP=$(find work/n03 -name '*_prefecture.shp' | head -1)
[ -n "$SHP" ] || SHP=$(find work/n03 -name '*.shp' | head -1)
echo "SHP=$SHP"
find work/n03 -name 'KS-META*.xml' -exec cp {} out/map/ \;
find work/n03 -name '*.cpg' -exec cat {} \; > out/map/n03_cpg.txt || true

MS="mapshaper-xl 14gb"
$MS -i "$SHP" -info 2> out/map/n03_info.txt || true
# 全国地方公共団体コードがない区域（所属未定地など）の一覧
$MS -i "$SHP" -filter '!N03_007' -o format=csv out/map/n03_nocode.csv || true

# 都道府県コード（全国地方公共団体コードの上2桁）でまとめる（座標は元のまま）
$MS -i "$SHP" \
  -each 'pc = N03_007 ? String(N03_007).slice(0,2) : "??"' \
  -dissolve pc,N03_001 \
  -o work/pref_full.shp

# 島ごとの面積と位置（小さい島を点で残すため）
$MS -i work/pref_full.shp \
  -explode \
  -each 'a_m2 = Math.round(this.area)' \
  -filter 'a_m2 < 2000000' \
  -points inner \
  -filter-fields pc,a_m2 \
  -o precision=0.0001 format=geojson out/map/islands_lt2km2.json

# 表示用に軽くした形（境界は隣の県と共有したまま）
$MS -i work/pref_full.shp \
  -simplify interval=200 keep-shapes \
  -filter-islands min-area=0.2km2 remove-empty \
  -o precision=0.00001 format=geojson out/map/pref_i200.json

$MS -i work/pref_full.shp \
  -simplify interval=600 keep-shapes \
  -filter-islands min-area=1km2 remove-empty \
  -o precision=0.0001 format=geojson out/map/pref_i600.json

$MS -i work/pref_full.shp \
  -simplify interval=1500 keep-shapes \
  -filter-islands min-area=2km2 remove-empty \
  -o precision=0.0001 format=geojson out/map/pref_i1500.json

$MS -i work/pref_full.shp -info 2> out/map/pref_full_info.txt || true
ls -la out/map out/raw
