import uvicorn
from fastapi import FastAPI
import pandas as pd
import psutil
import os
import sys
from pathlib import Path
import time

# 윈도우 인코딩 설정
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

app = FastAPI(title="Legacy Server (Pandas)")

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

# 전역 변수로 데이터 유지 (메모리 점유 시뮬레이션)
global_data = {}

@app.on_event("startup")
async def startup_event():
    print("\n" + "="*60)
    print("🐢 [Legacy Server] Pandas로 데이터 로딩 시작 (비효율적 방식)")
    print("="*60)
    
    total_rows = 0
    start_time = time.time()
    
    # data 폴더의 모든 parquet 파일을 Pandas로 로드
    parquet_files = list(DATA_DIR.glob("*.parquet"))
    
    if not parquet_files:
        print("⚠️ 경고: data 폴더에 .parquet 파일이 없습니다.")
        return

    for file_path in parquet_files:
        print(f"📂 로딩 중: {file_path.name} ...")
        
        # Pandas는 파일을 통째로 메모리에 올림 (비효율)
        df = pd.read_parquet(file_path)
        
        # 메모리 점유를 확실히 하기 위해 데이터 복제 (비효율 시뮬레이션)
        # 실제 레거시 코드에서 흔히 발생하는 불필요한 복사 상황 연출
        global_data[file_path.name] = df.copy()
        
        rows = len(df)
        total_rows += rows
        print(f"   ✅ 로드 완료 ({rows} 행) - 메모리 급증 중")

    elapsed = time.time() - start_time
    print("-" * 60)
    print(f"📊 총 로드된 데이터: {total_rows} 행")
    print(f"⏱️ 소요 시간: {elapsed:.4f}초")
    print(f"💾 현재 메모리 사용량: {get_memory_usage():.2f} MB")
    print("=" * 60 + "\n")
    print("🚀 서버가 8001 포트에서 대기 중입니다...")

def get_memory_usage():
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024

@app.get("/system/memory")
async def get_system_memory():
    """현재 프로세스의 메모리 사용량을 반환합니다."""
    process = psutil.Process(os.getpid())
    mem_info = process.memory_info()
    return {
        "status": "online (legacy)",
        "pid": os.getpid(),
        "rss_memory_mb": round(mem_info.rss / 1024 / 1024, 2),
        "cpu_percent": process.cpu_percent(),
        "framework": "pandas"
    }

@app.get("/search")
def search(q: str):
    """Pandas를 사용한 비효율적인 전체 텍스트 검색"""
    print(f"🐢 [Legacy] 검색 요청 수신: '{q}' (비효율 연산 시작)")
    results_count = 0
    
    # 메모리에 있는 모든 데이터프레임을 순회
    for name, df in global_data.items():
        # 전체 데이터프레임을 문자열로 변환하여 검색 (매우 비효율적)
        # 실제 레거시 시스템에서 흔히 보이는 '모든 컬럼 검색' 패턴
        try:
            # 1. 문자열 변환 및 검색 (메모리 복사 발생)
            mask = df.astype(str).apply(lambda x: x.str.contains(q, case=False, na=False)).any(axis=1)
            matched = df[mask]
            results_count += len(matched)
            
            # 2. 인위적인 부하: 검색 결과를 리스트로 변환했다가 버림
            _ = matched.to_dict('records')
            
        except Exception as e:
            print(f"Error searching {name}: {e}")
            
    return {"query": q, "found_rows": results_count}

if __name__ == "__main__":
    try:
        # Pandas 설치 확인
        import pandas
    except ImportError:
        print("\n❌ Pandas가 설치되어 있지 않습니다.")
        print("👉 pip install pandas 실행 후 다시 시도하세요.")
        sys.exit(1)

    uvicorn.run(app, host="0.0.0.0", port=8001)
