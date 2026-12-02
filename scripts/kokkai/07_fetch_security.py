"""会議録 ⑦: 2009〜2024年の、安全保障の言葉を含む発言だけを月ごとに取る(会議録の試し2と並行して取っておく)。

ねらい: 試し2で合格したら、古い期間でも答え合わせをし、そのあと本番に使う(プロジェクトの「会議録の試し2の設計」)。
全部の発言を取ると約200万件・15〜20時間かかるので、言葉で API を検索して、その発言だけを取る。

やり方:
    - 月ごとに、WORDS の言葉を1つずつ API で検索して全部取り、speechID で重なりを除く
    - WORDS は 03_pilot_sample.py の KEYWORDS から、ほかの言葉を含むもの(防衛費・防衛装備 → 「防衛」で取れる)を除いた11語
      → 発言の決まり(KEYWORDS が3回以上)に合う発言は、必ずどれかの言葉で取れる
    - 1つの月の言葉を全部取り終えてから保存する(途中で止まっても、その月は次に取り直す)

使い方(プロジェクトのルートで):
    python scripts/kokkai/07_fetch_security.py                                  # 2009-01〜2024-12(数時間)
    python scripts/kokkai/07_fetch_security.py --start 2025-03 --end 2025-03    # 確かめ: 全部を取った月と比べる

出力: data/raw/kokkai_security/speech_YYYY-MM.json(01_fetch.py と同じ形。words_count に言葉ごとの件数)
"""
import argparse
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]      # scripts/kokkai/ の2つ上 = プロジェクトのルート
sys.path.insert(0, str(ROOT))
from src.collect.kokkai import fetch_month, make_session, save_month  # noqa: E402

OUT = ROOT / "data" / "raw" / "kokkai_security"
WORDS = ["防衛", "安全保障", "自衛隊", "日米同盟", "日米安保", "反撃能力", "敵基地", "抑止力", "安保法制",
         "集団的自衛権", "武器輸出"]


def months(start, end):
    """'2009-01'〜'2024-12' のような範囲の (年, 月) を順に返す(01_fetch.py と同じ)"""
    y, m = map(int, start.split("-"))
    ey, em = map(int, end.split("-"))
    while (y, m) <= (ey, em):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--start", default="2009-01")
    p.add_argument("--end", default="2024-12")
    p.add_argument("--force", action="store_true", help="取得済みの月も取り直す")
    args = p.parse_args()

    session = make_session()
    for y, m in months(args.start, args.end):
        path = OUT / f"speech_{y}-{m:02d}.json"
        if path.exists() and not args.force:
            print(f"skip  {path.name}(取得済み)")
            continue
        records, counts = {}, {}
        for w in WORDS:
            result = fetch_month(y, m, session, word=w)
            got, total = len(result["speechRecord"]), result["numberOfRecords"]
            if got != total:
                print(f"  warning: {w} の件数が一致しない {got}/{total}")
            counts[w] = total
            for r in result["speechRecord"]:
                records[r["speechID"]] = r                      # 同じ発言は1つにまとめる
        out = {"year": y, "month": m, "numberOfRecords": len(records), "words_count": counts,
               "fetched_at": datetime.now().isoformat(timespec="seconds"), "speechRecord": list(records.values())}
        print(f"{y}-{m:02d}: {len(records)} 件(言葉ごとの合計 {sum(counts.values())})→ {save_month(out, OUT).name}")


if __name__ == "__main__":
    main()
