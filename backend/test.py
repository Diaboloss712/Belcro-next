import langchain
import os

print("LangChain 위치:", os.path.dirname(langchain.__file__))
try:
    from langchain import retrievers
    print("Retrievers 모듈 찾음!")
except ImportError as e:
    print(f"에러 발생: {e}")
    # 폴더 내부 목록 확인
    lc_path = os.path.dirname(langchain.__file__)
    print(f"\n{lc_path} 내부 파일 목록:\n", os.listdir(lc_path))