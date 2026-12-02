"""会議録 ⑥: 会議録の試し2 — 党 × 期間ごとに15件ずつ選び、本人が立場を付ける表を作る。

ねらい: 「党 × 期間の平均なら、Claude は本人と並びが合うか」を確かめる。
結果を見る前に決めたこと(プロジェクトの「会議録の試し2の設計」):
    - 6党(自民・立憲・維新・公明・国民・共産)× 3期間(2025年 1〜6月・2025年 7〜12月・2026年 1〜6月)× 15件
    - 1回目(03_pilot_sample.py)の110件は使わない
    - 合格: 18組の平均(x を除く)の、本人と Claude の相関が 0.8 以上

選び方:
    - 発言の決まりは1回目と同じ(安全保障の言葉が3回以上・300〜1,200字・党が分かる)
    - 組(党 × 期間)の中で乱数で15件。15件に足りない組は全部。並び順も乱数で混ぜる
    - 付ける人には党・話した人・日付・会議名を見せない。文は自分の名前・党名を伏せた text を使う

使い方: python scripts/kokkai/06_pilot2_sample.py
    表がもうあるときは止まる(本人の答えを消さないため)。作り直すときだけ --force を付ける

出力(data/external/speech_pilot2/):
    speech_pilot2_sheet.csv   付ける表(id・文・stance・unsure・memo)。stance: 1 / -1 / 0 / x(付けられない)
    speech_pilot2_key.csv     答え合わせ用(id と、党・話した人・日付・会議名・期間)。付け終わるまで開かない
"""
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]      # scripts/kokkai/ の2つ上 = プロジェクトのルート
SPEECHES = ROOT / "data" / "processed" / "speeches.parquet"
PILOT1_KEY = ROOT / "data" / "external" / "speech_pilot" / "speech_pilot_key.csv"
OUT = ROOT / "data" / "external" / "speech_pilot2"
SHEET = OUT / "speech_pilot2_sheet.csv"
KEY = OUT / "speech_pilot2_key.csv"

# 発言の決まり(03_pilot_sample.py・05_count_security.py と同じ値。変えるときは全部を変える)
KEYWORDS = r"防衛|安全保障|自衛隊|日米同盟|日米安保|反撃能力|防衛費|敵基地|抑止力|安保法制|集団的自衛権|武器輸出|防衛装備"
MIN_HITS, MIN_LEN, MAX_LEN = 3, 300, 1200

PARTIES = ["自民", "立憲", "維新", "公明", "国民", "共産"]
PERIODS = [("2025年1〜6月", "2025-01-01", "2025-07-01"), ("2025年7〜12月", "2025-07-01", "2026-01-01"),
           ("2026年1〜6月", "2026-01-01", "2026-07-01")]
PER_GROUP = 15
SEED = 0


def period(date):
    for name, start, end in PERIODS:
        if pd.Timestamp(start) <= date < pd.Timestamp(end):
            return name
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true", help="表がもうあっても作り直す(本人の答えが消える)")
    args = ap.parse_args()
    if SHEET.exists() and not args.force:
        raise SystemExit(f"{SHEET.relative_to(ROOT).as_posix()} がもうある。作り直すときだけ --force を付ける")

    d = pd.read_parquet(SPEECHES)
    n = d.text.str.len()
    pool = d[(d.text.str.count(KEYWORDS) >= MIN_HITS) & n.between(MIN_LEN, MAX_LEN) & (d.party != "その他")]
    used = set(pd.read_csv(PILOT1_KEY, dtype=str, encoding="utf-8-sig").speechID)
    pool = pool[~pool.speechID.isin(used)].copy()
    pool["period"] = pool.date.map(period)
    pool = pool[pool.party.isin(PARTIES) & (pool.period != "")]

    picks = []
    for (party, per), g in pool.groupby(["party", "period"]):
        picks.append(g.sample(min(PER_GROUP, len(g)), random_state=SEED))
    s = pd.concat(picks).sample(frac=1, random_state=SEED).reset_index(drop=True)   # 党・期間がかたまらないように混ぜる
    s.insert(0, "id", [f"L{i + 1:03d}" for i in range(len(s))])

    OUT.mkdir(parents=True, exist_ok=True)
    s[["id", "text"]].assign(stance="", unsure="", memo="").to_csv(SHEET, index=False, encoding="utf-8-sig")
    s[["id", "party", "speaker", "date", "nameOfMeeting", "speechID", "speechURL", "period"]].to_csv(
        KEY, index=False, encoding="utf-8-sig")

    print(f"候補 {len(pool)} 件(1回目の {len(used)} 件を除く)→ {len(s)} 件を選んだ"
          f"(文の長さの真ん中 {int(s.text.str.len().median())} 字)")
    print("組ごとの候補と選んだ数:")
    table = pd.DataFrame({"候補": pool.groupby(["party", "period"]).size(),
                          "選んだ": s.groupby(["party", "period"]).size()})
    print(table.to_string())


if __name__ == "__main__":
    main()
