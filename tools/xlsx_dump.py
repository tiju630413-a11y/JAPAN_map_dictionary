"""大きすぎる Excel は、各シートの先頭の列だけを CSV にして、元の Excel はコミットしない。
（取得記録 PROVENANCE.tsv には元のファイルの sha256 が残る）"""
import csv
import os
import sys

import openpyxl

LIMIT = 45 * 1024 * 1024
raw = sys.argv[1] if len(sys.argv) > 1 else 'out/raw'
for fn in sorted(os.listdir(raw)):
    if not fn.endswith('.xlsx'):
        continue
    p = os.path.join(raw, fn)
    size = os.path.getsize(p)
    wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
    print(fn, size, wb.sheetnames)
    if size <= LIMIT:
        continue
    for ws in wb.worksheets:
        out = os.path.join(raw, f"{fn[:-5]}__{ws.title}__cols1-12.csv")
        with open(out, 'w', newline='', encoding='utf-8') as f:
            w = csv.writer(f)
            for row in ws.iter_rows(max_col=12, values_only=True):
                w.writerow(['' if v is None else v for v in row])
    wb.close()
    os.remove(p)
    print('  -> dumped first 12 columns, removed original')
