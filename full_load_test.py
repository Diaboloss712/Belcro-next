import requests
import time
import sys

def trigger_load(source):
    url = "http://127.0.0.1:8000/api/ask"
    payload = {
        "query": "warmup", 
        "source": source
    }
    try:
        # 가벼운 요청을 보내서 서버가 해당 소스 데이터를 로딩하게 함
        # AI 모델 초기화 및 검색에 시간이 걸릴 수 있으므로 타임아웃을 넉넉히 설정
        requests.post(url, json=payload, timeout=30)
        print(f"✅ [{source}] 데이터 로딩 트리거 완료")
    except Exception as e:
        print(f"❌ [{source}] 로딩 실패: {e}")

def run_full_load():
    print("🔥 [Optimized Server] 모든 데이터소스 강제 로딩 시작")
    print("=" * 50)
    print("Pandas 서버와 동일한 조건을 맞추기 위해")
    print("Bootstrap, React, Tailwind 데이터를 모두 메모리에 올립니다.")
    print("=" * 50)
    
    sources = ["bootstrap", "react", "tailwind"]
    
    for s in sources:
        trigger_load(s)
        time.sleep(1) # 순차적 로딩
        
    print("\n🎉 모든 데이터가 메모리(캐시)에 로드되었습니다.")
    print("👉 이제 monitor_server.py에서 메모리를 확인해보세요.")

if __name__ == "__main__":
    run_full_load()
