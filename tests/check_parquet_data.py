#!/usr/bin/env python3
"""Parquet 파일 데이터 확인"""

import pyarrow.parquet as pq
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"

files = [
    "docs_5.3.parquet",
    "react_docs.parquet",
    "tailwind_docs.parquet"
]

for file_name in files:
    file_path = DATA_DIR / file_name
    if not file_path.exists():
        print(f"❌ {file_name} 파일 없음")
        continue
    
    table = pq.read_table(file_path)
    print(f"\n📁 {file_name}")
    print(f"  행(Rows): {table.num_rows}")
    print(f"  열(Columns): {len(table.column_names)}")
    print(f"  컬럼 목록: {table.column_names[:5]}...")
    
    if table.num_rows == 0:
        print(f"  ⚠️ 경고: 데이터가 비어있습니다!")
        print(f"  → 크롤링 필요: python -m backend.services.crawlers.{file_name.split('_')[0]}")
