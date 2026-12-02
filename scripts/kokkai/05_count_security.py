"""会議録 ⑤: 2009年からの安全保障の発言が何件あるかを見積もる(API の件数だけを使い、本文は取らない)。

ねらい: 会議録の本番を、Claude だけで判定するか蒸留するかを、件数と料金で決める。

やり方:
    1. 年ごとに、「防衛」を含む発言の件数を API で数える(maximumRecords=1 にして、件数だけを受け取る)
    2. 2025-01〜2026-07 は手元に本文がある。この期間で、
       試しの候補の決まり(03_pilot_sample.py)に合う発言の数 ÷ API の件数 = 比 を出す
    3. 年ごとの API の件数 × 比 = 年ごとの、候補の決まりに合う発言の見積もり
    4. 料金: 試しの実際の料金(calls.csv の合計 ÷ 110件)を1件あたりとし、Batch API で半分として計算

注意: 比は 2025〜26年のもの。時代によって言葉の使い方が違えば、見積もりはずれる(本文を取ったら数え直す)

使い方: python scripts/kokkai/05_count_security.py      (問い合わせは 19回、1分くらい)

出力: reports/kokkai_security_counts.csv   年・API の件数・見積もり
"""
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]      # scripts/kokkai/ の2つ上 = プロジェクトのルート
sys.path.insert(0, str(ROOT))
from src.collect.kokkai import INTERVAL, _get, make_session  # noqa: E402

SPEECHES = ROOT / "data" / "processed" / "speeches.parquet"
CALLS = ROOT / "data" / "interim" / "speech_pilot" / "llm" / "calls.csv"
OUT = ROOT / "reports" / "kokkai_security_counts.csv"

WORD = "防衛"                                   # API で数える言葉
YEARS = range(2009, 2027)
LAST_DAY = "2026-07-31"                         # 手元の本文の終わり(01_fetch.py の初めの範囲)
SAMPLE = ("2025-01-01", LAST_DAY)               # 比を出す期間 = 手元に本文がある期間
N_PILOT = 110

# 試しの候補の決まり(03_pilot_sample.py と同じ値。変えるときは両方を変える)
KEYWORDS = r"防衛|安全保障|自衛隊|日米同盟|日米安保|反撃能力|防衛費|敵基地|抑止力|安保法制|集団的自衛権|武器輸出|防衛装備"
MIN_HITS, MIN_LEN, MAX_LEN = 3, 300, 1200


def count(session, start, end):
    """start〜end の、WORD を含む発言の件数"""
    data = _get(session, {"any": WORD, "from": start, "until": end,
                          "maximumRecords": 1, "recordPacking": "json"})
    time.sleep(INTERVAL)
    return int(data.get("numberOfRecords", 0))


def main():
    d = pd.read_parquet(SPEECHES)
    n = d.text.str.len()
    pool = int(((d.text.str.count(KEYWORDS) >= MIN_HITS) & n.between(MIN_LEN, MAX_LEN) & (d.party != "その他")).sum())

    session = make_session()
    api_sample = count(session, *SAMPLE)
    ratio = pool / api_sample
    print(f"{SAMPLE[0]}〜{SAMPLE[1]}: 候補の決まりに合う {pool} 件 / API の「{WORD}」{api_sample} 件 → 比 {ratio:.3f}")

    rows = []
    for y in YEARS:
        end = LAST_DAY if y == 2026 else f"{y}-12-31"
        c = count(session, f"{y}-01-01", end)
        rows.append({"year": y, "api": c, "見積もり": round(c * ratio)})
        print(f"  {y}: API {c} 件 → 見積もり {round(c * ratio)} 件")
    out = pd.DataFrame(rows)
    OUT.parent.mkdir(exist_ok=True)
    out.to_csv(OUT, index=False, encoding="utf-8-sig")

    total = int(out["見積もり"].sum())
    per = pd.read_csv(CALLS, encoding="utf-8-sig").cost_usd.sum() / N_PILOT
    print(f"\n2009〜2026-07 の見積もり: 約 {total} 件")
    print(f"全部を Claude で判定: 1件 ${per:.4f} × {total} 件 ≒ ${per * total:.0f}"
          f"(Batch API で半分なら ${per * total / 2:.0f})")
    print(f"保存: {OUT.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
