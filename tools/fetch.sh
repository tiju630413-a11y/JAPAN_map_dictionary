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
  "${env[@]}" curl -fSL --retry 4 --retry-delay 5 -A "$UA" -D "$hdr" -o "$path" "$url" || { rm -f "$hdr" "$path"; return 1; }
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

# ---------- ここから「ちほう」「ゆうめいな もの」の資料 ----------
mkdir -p out/raw/facts out/raw/kyodo
getx () { # e-Stat のファイル（statInfId）。Excel は fileKind=0、PDF は fileKind=2
  local id="$1" path="$2" kind="${3:-0}"
  sleep 1
  get "https://www.e-stat.go.jp/stat-search/file-download?statInfId=${id}&fileKind=${kind}" "$path" || return 1
}
getpdf () { # PDF は fileKind が 2 か 0 のどちらか
  getx "$1" "$2" 2 || getx "$1" "$2" 0 || echo "MISS pdf $1" | tee -a out/raw/facts/MISSING.txt
}

# 総務省統計局 家計調査年報（家計収支編）2025年 調査の概要（10地方の区分）
get "https://www.stat.go.jp/data/kakei/2025np/pdf/gaiyou.pdf" out/raw/facts/kakei2025_gaiyou.pdf

# 経済産業省・総務省 2025年経済構造実態調査（製造業事業所調査）地域別統計表・利用上の注意
get "https://www.meti.go.jp/statistics/tyo/kkj/xls/2025-k4-data.xlsx" out/raw/facts/meti_2025-k4-data.xlsx
get "https://www.meti.go.jp/statistics/tyo/kkj/pdf/seizo_riyou2025.pdf" out/raw/facts/meti_seizo_riyou2025.pdf
get "https://www.meti.go.jp/statistics/tyo/kkj/seizo_result.html" out/raw/facts/meti_seizo_result.html

# 農林水産省 作物統計調査（令和7年産の確報、e-Stat）
#  野菜生産出荷統計: 表4 都道府県・品目別の作付面積、収穫量及び出荷量／調査の概要
getx 000040554489 out/raw/facts/yasai_r7_t4.xlsx
getx 000040554408 out/raw/facts/yasai_r7_t1.xlsx
getpdf 000040554406 out/raw/facts/yasai_r7_gaiyou.pdf
#  果樹生産出荷統計: 表3 都道府県別（品目ごと）／表6 都道府県順位（上位5位）／調査の概要
for id in 000040550867 000040550872 000040550873 000040550874 000040550875 000040550876 000040550877 000040550878 000040550879 000040550880 000040550881 000040550882 000040550884; do
  getx "$id" "out/raw/facts/kaju_r7_t3_${id}.xlsx"
done
for id in 000040550888 000040550889 000040550890 000040550891 000040550892 000040550893 000040550894 000040550895 000040550896 000040550897 000040550898 000040550899 000040550900; do
  getx "$id" "out/raw/facts/kaju_r7_t6_${id}.xlsx"
done
getpdf 000040550860 out/raw/facts/kaju_r7_gaiyou.pdf
#  作物統計（普通作物・飼料作物・工芸農作物）: 水稲・小麦・大豆・らっかせい・そば・かんしょ・茶・さとうきび・こんにゃくいも／調査の概要
for id in 000040420282 000040440435 000040440436 000040440437 000040440438 000040469076 000040469077 000040469078 000040469079 000040469080 000040469082 000040469085 000040495187 000040469087 000040440440; do
  getx "$id" "out/raw/facts/futsu_r7_${id}.xlsx"
done
getpdf 000040420281 out/raw/facts/futsu_r7_gaiyou.pdf

# 農林水産省「農山漁村の郷土料理百選」（平成19年12月選定）のページとパンフレット
get "https://www.maff.go.jp/j/nousin/kouryu/kyodo_ryouri/index.html" out/raw/kyodo/hyakusen_index.html
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
  get "https://www.maff.go.jp/j/nousin/kouryu/kyodo_ryouri/attach/pdf/index-${i}.pdf" "out/raw/kyodo/hyakusen_part${i}.pdf"; sleep 1
done
# 農林水産省「うちの郷土料理」都道府県ごとのページ（料理名と読みの確認用）
get "https://www.maff.go.jp/j/keikaku/syokubunka/k_ryouri/search_menu/area/index.html" out/raw/kyodo/area_index.html
AREAS="hokkaido aomori iwate miyagi akita yamagata fukushima ibaraki tochigi gunma saitama chiba tokyo kanagawa niigata toyama ishikawa fukui yamanasi nagano gifu shizuoka aichi mie shiga kyoto osaka hyogo nara wakayama tottori shimane okayama hiroshima yamaguchi tokushima kagawa ehime kochi fukuoka saga nagasaki kumamoto oita miyazaki kagoshima okinawa"
for a in $AREAS; do
  get "https://www.maff.go.jp/j/keikaku/syokubunka/k_ryouri/search_menu/area/${a}.html" "out/raw/kyodo/area_${a}.html" || echo "MISS area ${a}" | tee -a out/raw/kyodo/MISSING.txt
  sleep 1
done

# 「うちの郷土料理」の料理のページ（郷土料理百選の料理の読みがなの確認用）
DISHES="jingisukan_hokkaido ishikarinabe_hokkaido sakenochanchanyaki_hokkaido ichigoni_aomori senbei_jiru_aomori 28_1_iwate zunda_mochi_miyagi harako_meshi_miyagi 29_6_akita imoni_yamagata dongarajiru_yamagata 30_2_fukushima 30_3_fukushima soboronatto_ibaraki 31_1_tochigi 32_1_gunma 33_4_saitama futomaki_zushi_chiba seguro_iwashi_no_gomazuke_chiba 34_1_tokyo 35_4_kanagawa 35_12_kanagawa noppe_niigata sasa_zushi_niigata 37_20_toyama 37_4_toyama kaburazushi_ishikawa jibuni_ishikawa oroshi_soba_fukui heshiko_fukui houtou_yama_nashi yoshida_no_udon_yama_nashi oyaki_nagano 38_17_gifu 38_10_gifu 36_28_shizuoka misonikomiudon_aichi iseudon_mie tekone_zushi_mie funa_zushi_shiga kamonasunodengaku_kyoto 39_14_osaka 39_7_osaka 40_3_hyogo 40_1_hyogo kakinoha_zushi_nara mehari_zushi_wakayama izumosoba_shimane shijimijiru_shimane 41_1_okayama 42_4_hiroshima 42_30_hiroshima 43_5_yamaguchi 43_16_yamaguchi 44_1_tokushima anmochi_zouni_kagawa taimeshi_ehime jakoten_ehime katuonotataki_kochi sawachiryori_kochi wakadori_no_mizutaki_fukuoka gameni_gukuoka 45_6_saga 46_1_nagasaki basashi_kumamoto gomadashi_oita dangojiru_oita hiyajiru_miyazaki keihan_kagoshima tsukeage_kagoshima kibinagonosashimi_kagoshima 47_20_okinawa 47_11_okinawa 47_12_okinawa"
mkdir -p out/raw/kyodo/menu
for m in $DISHES; do
  get "https://www.maff.go.jp/j/keikaku/syokubunka/k_ryouri/search_menu/menu/${m}.html" "out/raw/kyodo/menu/${m}.html" || echo "MISS menu ${m}" | tee -a out/raw/kyodo/MISSING.txt
  sleep 1
done

cat "$PROV"
