import time
import sys
import os

# 윈도우 터미널 인코딩 설정
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

try:
    import psutil
except ImportError:
    print("\n❌ 'psutil' 라이브러리가 필요합니다.")
    print("👉 설치 방법: pip install psutil\n")
    sys.exit(1)

def find_target_process(port=8000):
    """지정된 포트를 사용하거나 app.py를 실행 중인 프로세스 탐색"""
    print(f"🔍 실행 중인 서버 프로세스를 찾는 중... (Port: {port})")
    
    # 1. 포트 확인
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            # connections() is deprecated, use net_connections()
            for conn in proc.net_connections(kind='inet'):
                if conn.laddr.port == port:
                    print(f"✅ 포트 {port} 사용 프로세스 발견: {proc.name()} (PID: {proc.pid})")
                    return proc.pid
        except (psutil.AccessDenied, psutil.ZombieProcess):
            pass

    # 2. 커맨드라인 확인 (app.py 또는 legacy_server.py)
    target_scripts = ["app.py", "legacy_server.py", "uvicorn"]
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info['cmdline']
            if cmdline:
                cmd_str = " ".join(cmdline)
                # uvicorn 실행 감지 추가
                if any(script in cmd_str for script in target_scripts):
                    # 포트 8000일때 uvicorn/app.py, 8001일때 legacy_server.py 우선순위 부여
                    if port == 8000 and ("app:app" in cmd_str or "uvicorn" in cmd_str):
                         print(f"✅ Uvicorn/FastAPI 서버 발견: {proc.name()} (PID: {proc.pid})")
                         return proc.pid
                    elif port == 8001 and "legacy_server.py" in cmd_str:
                         print(f"✅ Legacy Server 발견: {proc.name()} (PID: {proc.pid})")
                         return proc.pid
                    
        except (psutil.AccessDenied, psutil.ZombieProcess):
            pass
            
    return None

def monitor(pid, port_info="Unknown"):
    try:
        proc = psutil.Process(pid)
        print(f"🚀 실시간 서버 모니터링 시작 (PID: {pid}, Port: {port_info})")
        print("=" * 75)
        print(f"{'시간':<10} | {'메모리 (MB)':<15} | {'CPU (%)':<10} | {'프로세스 수':<10} | {'상태':<10}")
        print("=" * 75)
        
        while True:
            if not proc.is_running():
                print("\n⚠️ 서버 프로세스가 종료되었습니다.")
                break
                
            # 부모 프로세스 메모리/CPU
            try:
                mem_info = proc.memory_info()
                total_rss = mem_info.rss
                total_cpu = proc.cpu_percent(interval=None)
                
                # 자식 프로세스 합산 (Uvicorn 워커 등)
                children = proc.children(recursive=True)
                child_count = len(children)
                
                for child in children:
                    try:
                        child_mem = child.memory_info()
                        total_rss += child_mem.rss
                        total_cpu += child.cpu_percent(interval=None)
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass

                rss_mb = total_rss / 1024 / 1024
                
                # CPU 측정 interval을 0.1로 주면 blocking되므로, 
                # 위에서 interval=None으로 non-blocking 호출하고 여기서 sleep으로 주기 조절
                # 단, 첫 호출시 0.0일 수 있음.
                
                print(f"{time.strftime('%H:%M:%S'):<10} | {rss_mb:10.2f} MB    | {total_cpu:9.1f}% | {child_count + 1:<10} | {proc.status()}")
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                print("\n⚠️ 프로세스 접근 권한이 없거나 종료되었습니다.")
                break
                
            time.sleep(0.9)
            
    except KeyboardInterrupt:
        print(f"\n👋 모니터링 종료")
    except psutil.NoSuchProcess:
        print("\n❌ 프로세스를 찾을 수 없습니다.")

if __name__ == "__main__":
    target_port = 8000
    target_pid = None

    if len(sys.argv) > 1:
        arg = sys.argv[1]
        if arg.isdigit():
            val = int(arg)
            # 포트 범위인 경우 포트로 검색
            if 1024 <= val <= 65535:
                target_port = val
                target_pid = find_target_process(port=target_port)
            else:
                # PID로 간주
                target_pid = val
                target_port = "Unknown"
        else:
             print(f"❌ 잘못된 인자입니다: {arg}")
             sys.exit(1)
    else:
        target_pid = find_target_process(port=8000)
        
    if target_pid:
        monitor(target_pid, target_port)
    else:
        print(f"\n❌ 실행 중인 서버를 찾을 수 없습니다. (Port: {target_port})")
        print("💡 먼저 서버를 실행해주세요:")
        print("   1. PyArrow 서버 (8000): uvicorn backend.app:app --reload")
        print("   2. Pandas 서버  (8001): python legacy_server.py")
        print(f"👉 사용법: python monitor_server.py [PORT 번호]")
