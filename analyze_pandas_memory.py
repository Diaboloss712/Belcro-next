import os
import sys
import psutil
import time
from pathlib import Path

# 메모리 측정 함수
def get_memory_usage():
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024  # MB 단위

def print_status(step_name, start_mem):
    current_mem = get_memory_usage()
    diff = current_mem - start_mem
    print(f"[{step_name}]")
    print(f"  현재 메모리: {current_mem:.2f} MB")
    print(f"  증가량: +{diff:.2f} MB")
    print("-" * 40)
    return current_mem

def run_analysis():
    print("🧪 Pandas 메모리 단계별 분석 시작")
    print("=" * 40)
    
    # 1. 초기 상태 (Python 프로세스 기본)
    base_mem = get_memory_usage()
    last_mem = base_mem
    print(f"[1. Python 기본 실행] : {base_mem:.2f} MB")
    print("-" * 40)

    # 2. Pandas 라이브러리 임포트
    # 라이브러리 자체가 꽤 무거움 (Numpy 등 의존성 포함)
    import pandas as pd
    last_mem = print_status("2. import pandas 완료", last_mem)

    # 3. 데이터 파일 로드 (Full Load)
    # Pandas는 구조상 파일을 읽어 Python 객체(DataFrame)로 변환하여 힙 메모리에 올림
    data_dir = Path("data")
    files = ["docs_5.3.parquet", "react_docs.parquet", "tailwind_docs.parquet"]
    dfs = {}
    
    print("... 데이터 파일 로딩 중 ...")
    for f in files:
        path = data_dir / f
        if path.exists():
            dfs[f] = pd.read_parquet(path)
            
    last_mem = print_status("3. 데이터 로드 완료 (DataFrame 생성)", last_mem)

    # 4. 단순 검색 연산 수행
    # 검색을 위해 전체 데이터를 순회하며 임시 마스크(Boolean Mask) 배열 등을 생성함
    print("... 전체 검색 연산 수행 중 ('component' 키워드) ...")
    results = []
    for name, df in dfs.items():
        # 전체 텍스트 컬럼을 문자열로 변환하고 검색 (가장 일반적인 사용 패턴)
        # 이 과정에서 문자열 복사본과 검색 결과 마스크가 메모리에 생성됨
        mask = df.astype(str).apply(lambda x: x.str.contains("component", case=False, na=False)).any(axis=1)
        results.append(df[mask])
        
    last_mem = print_status("4. 검색 연산 직후 (임시 객체 생성)", last_mem)
    
    # 5. 레퍼런스 정리 후 (Garbage Collection)
    results = None
    mask = None
    import gc
    gc.collect()
    last_mem = print_status("5. 연산 종료 및 GC 후 (데이터는 여전히 메모리에)", last_mem)

if __name__ == "__main__":
    run_analysis()
