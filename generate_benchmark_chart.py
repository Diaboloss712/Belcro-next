import json
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import os
from pathlib import Path

# 한글 폰트 설정 (Windows)
plt.rcParams['font.family'] = 'Malgun Gothic'
plt.rcParams['axes.unicode_minus'] = False

def generate_chart():
    # 데이터 경로
    base_dir = Path(__file__).parent
    json_path = base_dir / 'data' / 'pyarrow_benchmark_results.json'
    output_path = base_dir / 'data' / 'benchmark_vis.png'

    if not json_path.exists():
        print(f"Error: {json_path} not found.")
        return

    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 데이터 추출
    pandas_time = data['pandas']['avg_time'] * 1000  # ms 변환
    pyarrow_time = data['pyarrow']['avg_time'] * 1000
    columnar_time = data['pyarrow_columnar']['avg_time'] * 1000

    pandas_mem = data['pandas']['avg_memory_mb']
    pyarrow_mem = data['pyarrow']['avg_memory_mb']
    columnar_mem = data['pyarrow_columnar']['avg_memory_mb']

    # 그래프 설정
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    
    # 색상 설정 (Pandas: Red, PyArrow: Blue, Columnar: Green)
    colors = ['#ff9999', '#66b3ff', '#99ff99']
    labels = ['Pandas (Legacy)', 'PyArrow (Basic)', 'PyArrow (Optimized)']
    
    # 1. 로딩 시간 비교 (ms)
    times = [pandas_time, pyarrow_time, columnar_time]
    bars1 = ax1.bar(labels, times, color=colors)
    ax1.set_title('데이터 로딩 시간 (낮을수록 좋음)', fontsize=14, pad=20)
    ax1.set_ylabel('시간 (ms)')
    ax1.grid(axis='y', linestyle='--', alpha=0.7)
    
    # 값 표시
    for bar in bars1:
        height = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.2f} ms',
                ha='center', va='bottom', fontsize=12, fontweight='bold')
        
    # 개선율 표시 (Pandas 대비)
    time_imp = (pandas_time - columnar_time) / pandas_time * 100
    ax1.text(0.5, 0.9, f'속도 {time_imp:.1f}% 개선', 
             transform=ax1.transAxes, ha='center', fontsize=12, 
             bbox=dict(facecolor='white', alpha=0.8, edgecolor='green'))

    # 2. 메모리 사용량 비교 (MB)
    mems = [pandas_mem, pyarrow_mem, columnar_mem]
    bars2 = ax2.bar(labels, mems, color=colors)
    ax2.set_title('메모리 사용량 (낮을수록 좋음)', fontsize=14, pad=20)
    ax2.set_ylabel('메모리 (MB)')
    ax2.grid(axis='y', linestyle='--', alpha=0.7)

    # 값 표시
    for bar in bars2:
        height = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.4f} MB',
                ha='center', va='bottom', fontsize=12, fontweight='bold')

    # 개선율 표시 (Pandas 대비)
    mem_imp = (pandas_mem - columnar_mem) / pandas_mem * 100
    ax2.text(0.5, 0.9, f'메모리 {mem_imp:.1f}% 절감', 
             transform=ax2.transAxes, ha='center', fontsize=12, 
             bbox=dict(facecolor='white', alpha=0.8, edgecolor='green'))

    plt.suptitle('Pandas vs PyArrow 성능 비교 벤치마크', fontsize=16, fontweight='bold')
    plt.tight_layout()
    
    # 저장
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"Chart saved to: {output_path}")

if __name__ == "__main__":
    generate_chart()
