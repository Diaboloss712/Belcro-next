import pandas as pd

df = pd.read_parquet("data/docs_5.3.parquet")

# metadata 일부 컬럼만 분리
for key in ["slug", "description", "hierarchy", "keywords"]:
    df[key] = df["metadata"].apply(lambda m: m.get(key, None))

# 길이가 긴 column은 생략해서 출력
with pd.option_context("display.max_colwidth", 100):
    print(df[["id", "slug", "description", "keywords"]].head(10))

# hierarchy와 keywords는 JSON으로 변환 (list, dict 포함)
import json
def safe_json(x):
    try:
        return json.dumps(x, ensure_ascii=False)
    except:
        return str(x)

df["hierarchy"] = df["hierarchy"].apply(safe_json)
df["keywords"] = df["keywords"].apply(safe_json)

df[["id", "slug", "description", "hierarchy", "keywords"]].to_csv("docs_short.csv", index=False)
