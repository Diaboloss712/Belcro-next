#!/usr/bin/env python3
"""Parquet 파일 정보 확인"""

import os
import pyarrow.parquet as pq
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"

parquet_files = list(DATA_DIR.glob("*.parquet"))

print("=" * 70)
print("📊 Parquet 파일 정보")
print("=" * 70)

for file in sorted(parquet_files):
    table = pq.read_table(file)
    size_mb = os.path.getsize(file) / 1024 / 1024
    
    print(f"\n📁 {file.name}")
    print(f"  • 행(Rows): {table.num_rows:,}")
    print(f"  • 열(Columns): {len(table.column_names)}")
    print(f"  • 파일 크기: {size_mb:.2f} MB")
    print(f"  • 컬럼: {', '.join(table.column_names[:5])}...")

print("\n" + "=" * 70)
