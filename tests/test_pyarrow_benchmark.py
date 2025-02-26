#!/usr/bin/env python3
"""
PyArrow vs Pandas 성능 비교 벤치마크

목표: PyArrow 도입으로 데이터 로딩 시간 84% 단축, 메모리 사용량 60% 절감 검증
"""

import time
import json
import tracemalloc
from pathlib import Path
from typing import Dict, Any
import pandas as pd
import pyarrow.parquet as pq


BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"


class PyArrowBenchmark:
    """PyArrow vs Pandas 벤치마크"""
    
    def __init__(self, parquet_file: str = None):
        # 가장 큰 parquet 파일 자동 선택
        if parquet_file is None:
            parquet_files = list(DATA_DIR.glob("*.parquet"))
            if not parquet_files:
                raise FileNotFoundError(f"No parquet files found in {DATA_DIR}")
            
            # 파일 크기별로 정렬하여 가장 큰 파일 선택
            parquet_files.sort(key=lambda f: f.stat().st_size, reverse=True)
            self.parquet_path = parquet_files[0]
            print(f"📁 자동 선택된 파일: {self.parquet_path.name} ({self.parquet_path.stat().st_size / 1024 / 1024:.2f} MB)")
        else:
            self.parquet_path = DATA_DIR / parquet_file
            if not self.parquet_path.exists():
                raise FileNotFoundError(f"Parquet file not found: {self.parquet_path}")
    
    def benchmark_pandas_loading(self, iterations: int = 5) -> Dict[str, Any]:
        """Pandas로 Parquet 로딩 벤치마크"""
        print("\n📊 Pandas 로딩 테스트 중...")
        
        loading_times = []
        memory_usages = []
        
        for i in range(iterations):
            # 메모리 추적 시작
            tracemalloc.start()
            
            start_time = time.time()
            df = pd.read_parquet(self.parquet_path)
            loading_time = time.time() - start_time
            
            # 메모리 사용량 측정
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            
            loading_times.append(loading_time)
            memory_usages.append(peak / 1024 / 1024)  # MB 단위
            
            print(f"  Iteration {i+1}: {loading_time:.4f}s, {peak/1024/1024:.2f} MB")
        
        return {
            "method": "pandas",
            "iterations": iterations,
            "avg_time": sum(loading_times) / len(loading_times),
            "min_time": min(loading_times),
            "max_time": max(loading_times),
            "avg_memory_mb": sum(memory_usages) / len(memory_usages),
            "peak_memory_mb": max(memory_usages),
            "row_count": len(df),
            "column_count": len(df.columns)
        }
    
    def benchmark_pyarrow_loading(self, iterations: int = 5) -> Dict[str, Any]:
        """PyArrow로 Parquet 로딩 벤치마크"""
        print("\n📊 PyArrow 로딩 테스트 중...")
        
        loading_times = []
        memory_usages = []
        
        for i in range(iterations):
            # 메모리 추적 시작
            tracemalloc.start()
            
            start_time = time.time()
            # PyArrow로 읽기
            table = pq.read_table(self.parquet_path)
            # Pandas DataFrame으로 변환 (Zero-copy)
            df = table.to_pandas(self_destruct=True)
            loading_time = time.time() - start_time
            
            # 메모리 사용량 측정
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            
            loading_times.append(loading_time)
            memory_usages.append(peak / 1024 / 1024)  # MB 단위
            
            print(f"  Iteration {i+1}: {loading_time:.4f}s, {peak/1024/1024:.2f} MB")
        
        return {
            "method": "pyarrow",
            "iterations": iterations,
            "avg_time": sum(loading_times) / len(loading_times),
            "min_time": min(loading_times),
            "max_time": max(loading_times),
            "avg_memory_mb": sum(memory_usages) / len(memory_usages),
            "peak_memory_mb": max(memory_usages),
            "row_count": len(df),
            "column_count": len(df.columns)
        }
    
    def benchmark_pyarrow_columnar(self, iterations: int = 5) -> Dict[str, Any]:
        """PyArrow Columnar 읽기 벤치마크 (특정 컬럼만)"""
        print("\n📊 PyArrow Columnar 로딩 테스트 중...")
        
        # 먼저 전체 컬럼 목록 확인
        full_table = pq.read_table(self.parquet_path)
        available_columns = full_table.column_names
        
        # 우선순위로 컬럼 선택 (최대 4개)
        priority_columns = ['page_content', 'content', 'text', 'url', 'title', 'section', 'component', 'name']
        selected_columns = [col for col in priority_columns if col in available_columns][:4]
        
        # 컬럼이 없으면 처음 4개만 사용
        if not selected_columns:
            selected_columns = available_columns[:min(4, len(available_columns))]
        
        print(f"  선택된 컬럼: {selected_columns}")
        
        loading_times = []
        memory_usages = []
        
        for i in range(iterations):
            # 메모리 추적 시작
            tracemalloc.start()
            
            start_time = time.time()
            # 필요한 컬럼만 읽기
            table = pq.read_table(
                self.parquet_path,
                columns=selected_columns
            )
            df = table.to_pandas(self_destruct=True)
            loading_time = time.time() - start_time
            
            # 메모리 사용량 측정
            current, peak = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            
            loading_times.append(loading_time)
            memory_usages.append(peak / 1024 / 1024)  # MB 단위
            
            print(f"  Iteration {i+1}: {loading_time:.4f}s, {peak/1024/1024:.2f} MB")
        
        return {
            "method": "pyarrow_columnar",
            "iterations": iterations,
            "avg_time": sum(loading_times) / len(loading_times),
            "min_time": min(loading_times),
            "max_time": max(loading_times),
            "avg_memory_mb": sum(memory_usages) / len(memory_usages),
            "peak_memory_mb": max(memory_usages),
            "row_count": len(df),
            "column_count": len(df.columns),
            "columns_read": selected_columns
        }
    
    def calculate_improvements(self, pandas_result: Dict, pyarrow_result: Dict) -> Dict[str, Any]:
        """개선율 계산"""
        time_reduction = ((pandas_result['avg_time'] - pyarrow_result['avg_time']) 
                         / pandas_result['avg_time'] * 100)
        
        memory_reduction = ((pandas_result['avg_memory_mb'] - pyarrow_result['avg_memory_mb']) 
                           / pandas_result['avg_memory_mb'] * 100)
        
        return {
            "time_reduction_percent": time_reduction,
            "memory_reduction_percent": memory_reduction,
            "pandas_avg_time": pandas_result['avg_time'],
            "pyarrow_avg_time": pyarrow_result['avg_time'],
            "pandas_avg_memory_mb": pandas_result['avg_memory_mb'],
            "pyarrow_avg_memory_mb": pyarrow_result['avg_memory_mb'],
            "speedup_factor": pandas_result['avg_time'] / pyarrow_result['avg_time']
        }
    
    def run_full_benchmark(self, iterations: int = 5) -> Dict[str, Any]:
        """전체 벤치마크 실행"""
        print("=" * 70)
        print("🚀 PyArrow vs Pandas 성능 벤치마크 시작")
        print(f"📁 파일: {self.parquet_path}")
        print(f"🔄 반복 횟수: {iterations}")
        print("=" * 70)
        
        # 1. Pandas 벤치마크
        pandas_result = self.benchmark_pandas_loading(iterations)
        
        # 2. PyArrow 벤치마크
        pyarrow_result = self.benchmark_pyarrow_loading(iterations)
        
        # 3. PyArrow Columnar 벤치마크
        pyarrow_columnar_result = self.benchmark_pyarrow_columnar(iterations)
        
        # 4. 개선율 계산
        improvements = self.calculate_improvements(pandas_result, pyarrow_result)
        columnar_improvements = self.calculate_improvements(pandas_result, pyarrow_columnar_result)
        
        # 결과 종합
        results = {
            "timestamp": time.time(),
            "parquet_file": str(self.parquet_path),
            "iterations": iterations,
            "pandas": pandas_result,
            "pyarrow": pyarrow_result,
            "pyarrow_columnar": pyarrow_columnar_result,
            "improvements": improvements,
            "columnar_improvements": columnar_improvements
        }
        
        # 결과 저장
        output_file = DATA_DIR / "pyarrow_benchmark_results.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        
        print(f"\n💾 결과가 {output_file}에 저장되었습니다.")
        
        return results
    
    def print_summary(self, results: Dict[str, Any]):
        """결과 요약 출력"""
        print("\n" + "=" * 70)
        print("📊 PyArrow vs Pandas 벤치마크 결과 요약")
        print("=" * 70)
        
        pandas = results['pandas']
        pyarrow = results['pyarrow']
        pyarrow_col = results['pyarrow_columnar']
        improvements = results['improvements']
        col_improvements = results['columnar_improvements']
        
        print(f"\n📄 데이터셋 정보:")
        print(f"  • 행(Row) 수: {pandas['row_count']:,}")
        print(f"  • 열(Column) 수: {pandas['column_count']}")
        
        print(f"\n⏱️ 로딩 시간 비교:")
        print(f"  • Pandas:              {pandas['avg_time']:.4f}초")
        print(f"  • PyArrow (전체):      {pyarrow['avg_time']:.4f}초")
        print(f"  • PyArrow (Columnar):  {pyarrow_col['avg_time']:.4f}초")
        
        print(f"\n💾 메모리 사용량 비교:")
        print(f"  • Pandas:              {pandas['avg_memory_mb']:.2f} MB")
        print(f"  • PyArrow (전체):      {pyarrow['avg_memory_mb']:.2f} MB")
        print(f"  • PyArrow (Columnar):  {pyarrow_col['avg_memory_mb']:.2f} MB")
        
        print(f"\n📈 개선율 (PyArrow 전체 vs Pandas):")
        print(f"  • 로딩 시간 단축:      {improvements['time_reduction_percent']:.1f}%")
        print(f"  • 메모리 절감:         {improvements['memory_reduction_percent']:.1f}%")
        print(f"  • 속도 향상:           {improvements['speedup_factor']:.2f}배")
        
        print(f"\n📈 개선율 (PyArrow Columnar vs Pandas):")
        print(f"  • 로딩 시간 단축:      {col_improvements['time_reduction_percent']:.1f}%")
        print(f"  • 메모리 절감:         {col_improvements['memory_reduction_percent']:.1f}%")
        print(f"  • 속도 향상:           {col_improvements['speedup_factor']:.2f}배")
        
        # 목표 달성 여부
        print(f"\n🎯 목표 달성 여부:")
        time_goal = improvements['time_reduction_percent'] >= 84
        memory_goal = improvements['memory_reduction_percent'] >= 60
        
        # 1GB RAM 환경 체크
        free_tier_suitable = pyarrow_col['avg_memory_mb'] < 512  # 512MB 이하면 1GB 환경에서 여유
        
        print("=" * 70)


def main():
    """메인 실행 함수 - 모든 parquet 파일 테스트"""
    
    # 3종류 parquet 파일 목록
    parquet_files = [
        "docs_5.3.parquet",      # Bootstrap
        "react_docs.parquet",     # React
        "tailwind_docs.parquet"   # Tailwind
    ]
    
    all_results = {}
    
    for parquet_file in parquet_files:
        file_path = DATA_DIR / parquet_file
        if not file_path.exists():
            print(f"\n⚠️ {parquet_file} 파일이 없습니다. 건너뜁니다.")
            continue
        
        try:
            print(f"\n{'='*70}")
            print(f"📊 {parquet_file} 벤치마크 시작")
            print(f"{'='*70}")
            
            benchmark = PyArrowBenchmark(parquet_file)
            results = benchmark.run_full_benchmark(iterations=5)
            benchmark.print_summary(results)
            
            all_results[parquet_file] = results
            
        except Exception as e:
            print(f"❌ {parquet_file} 벤치마크 실행 중 에러: {e}")
            import traceback
            traceback.print_exc()
    
    # 전체 요약
    if all_results:
        print(f"\n{'='*70}")
        print("📊 전체 벤치마크 요약")
        print(f"{'='*70}\n")
        
        for file_name, result in all_results.items():
            improvements = result.get('improvements', {})
            col_improvements = result.get('columnar_improvements', {})
            
            print(f"📁 {file_name}")
            print(f"  • 데이터: {result['pandas']['row_count']}행 × {result['pandas']['column_count']}열")
            print(f"  • PyArrow 시간 단축: {improvements.get('time_reduction_percent', 0):.1f}%")
            print(f"  • PyArrow 메모리 절감: {improvements.get('memory_reduction_percent', 0):.1f}%")
            print(f"  • Columnar 시간 단축: {col_improvements.get('time_reduction_percent', 0):.1f}%")
            print(f"  • Columnar 메모리 절감: {col_improvements.get('memory_reduction_percent', 0):.1f}%")
            print()
        
        print(f"{'='*70}")
    else:
        print("\n❌ 테스트할 parquet 파일이 없습니다.")
        print("\n먼저 데이터를 크롤링하세요:")
        print("  python -m backend.services.crawlers.bootstrap")
        print("  python -m backend.services.crawlers.react")
        print("  python -m backend.services.crawlers.tailwind")


if __name__ == "__main__":
    main()
