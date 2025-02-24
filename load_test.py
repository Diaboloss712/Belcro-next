import requests
import time
import sys
import random
from concurrent.futures import ThreadPoolExecutor

def stress_server(name, url, method="GET", payload=None):
    try:
        start = time.time()
        if method == "GET":
            resp = requests.get(url)
        else:
            resp = requests.post(url, json=payload)
        
        elapsed = time.time() - start
        
        # 상태 코드 확인
        if resp.status_code == 200:
            print(f"✅ [{name}] 성공 ({elapsed:.2f}s)")
        else:
            print(f"⚠️ [{name}] 실패: {resp.status_code}")
            
    except Exception as e:
        print(f"❌ [{name}] 에러: {e}")

def run_load_test():
    print("\n🔥 서버 부하 테스트 시작 (100회 요청)")
    print("=" * 50)
    print("이 테스트는 두 서버에 연속적인 검색 요청을 보내")
    print("메모리 사용량의 변화를 유도합니다.")
    print("=" * 50)
    
    keywords = ["button", "input", "layout", "color", "flex", "grid", "card", "modal"]
    
    # 8000: Optimized (PyArrow)
    # 8001: Legacy (Pandas)
    
    with ThreadPoolExecutor(max_workers=4) as executor:
        for i in range(100):
            q = random.choice(keywords)
            time.sleep(0.1) # 너무 빠르면 로컬 PC 렉 걸릴 수 있음
            
            # 1. Legacy Server 요청 (비효율 검색)
            executor.submit(
                stress_server, 
                "Legacy ", 
                f"http://127.0.0.1:8001/search?q={q}"
            )
            
            # 2. Optimized Server 요청 (RAG 검색)
            executor.submit(
                stress_server, 
                "Optmzd ", 
                "http://127.0.0.1:8000/api/ask", 
                "POST", 
                {"query": f"How to use {q}?", "source": "bootstrap"}
            )
            
            if i % 10 == 0 and i > 0:
                print(f"\n--- 진행률: {i}% ---\n")

if __name__ == "__main__":
    try:
        run_load_test()
    except KeyboardInterrupt:
        print("\n🛑 테스트 중단")
