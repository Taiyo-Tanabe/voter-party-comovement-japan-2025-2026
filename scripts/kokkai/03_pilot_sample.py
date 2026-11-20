"""会議録 ③: 会議録の小さな試し — 安全保障の発言を党ごとに10件選び、立場を付ける表を作る。

ねらい: 「選挙と選挙の間の動き」を会議録から測れるかを、本格的に作る前に小さく確かめる。
決めたこと(結果を見る前、プロジェクトの「会議録の小さな試し」):
    - 本人が立場を付け、LLM と比べる(κ)。半分以上が「付けられない」か、κ が 0.44 未満ならやめる

選び方:
    - 安全保障の言葉が3回以上出てくる発言のうち、300〜1,200字のもの。党の分からない発言(その他)は外す
    - 候補が10件以上ある党から、10件ずつ。10件に足りない党は入れない(どの党も同じ決まりで扱うため。
      党は実行したときに候補の数で決まる。党ごとの候補の数と、入れなかった党を表示する)
    - 党の中では乱数で選ぶ(期間はそろえない)。並び順も乱数で混ぜる
    - 付ける人には党・話した人・日付・会議名を見せない(公約の正解と同じ)。文は自分の名前・党名を伏せた text を使う

使い方: python scripts/kokkai/03_pilot_sample.py

出力(data/external/speech_pilot/):
    speech_pilot_sheet.csv   付ける表(id・文・stance・unsure・memo)。stance: 1 / -1 / 0 / x(付けられない)
    speech_pilot_key.csv     答え合わせ用(id と、党・話した人・日付・会議名・期間)。付け終わるまで開かない
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]      # scripts/kokkai/ の2つ上 = プロジェクトのルート
SPEECHES = ROOT / "data" / "processed" / "speeches.parquet"
OUT = ROOT / "data" / "external" / "speech_pilot"

KEYWORDS = r"防衛|安全保障|自衛隊|日米同盟|日米安保|反撃能力|防衛費|敵基地|抑止力|安保法制|集団的自衛権|武器輸出|防衛装備"
MIN_HITS, MIN_LEN, MAX_LEN = 3, 300, 1200
PER_PARTY = 10
SEED = 0
PERIODS = [("再編前", "2025-01-01", "2025-10-01"), ("連立交代〜衆院選", "2025-10-01", "2026-02-09"),
           ("衆院選後", "2026-02-09", "2027-01-01")]


def period(date):
    for name, start, end in PERIODS:
        if pd.Timestamp(start) <= date < pd.Timestamp(end):
            return name
    return ""


def main():
    d = pd.read_parquet(SPEECHES)
    n = d.text.str.len()
    pool = d[(d.text.str.count(KEYWORDS) >= MIN_HITS) & n.between(MIN_LEN, MAX_LEN) & (d.party != "その他")]
    counts = pool.party.value_counts()                                     # 党ごとの候補の数
    parties = sorted(counts[counts >= PER_PARTY].index)                    # 10件取れる党だけ
    picks = [pool[pool.party == p].sample(PER_PARTY, random_state=SEED) for p in parties]
    s = pd.concat(picks).sample(frac=1, random_state=SEED).reset_index(drop=True)   # 党がかたまらないように混ぜる
    s.insert(0, "id", [f"K{i + 1:03d}" for i in range(len(s))])

    OUT.mkdir(parents=True, exist_ok=True)
    sheet = s[["id", "text"]].assign(stance="", unsure="", memo="")
    sheet.to_csv(OUT / "speech_pilot_sheet.csv", index=False, encoding="utf-8-sig")
    key = s[["id", "party", "speaker", "date", "nameOfMeeting", "speechID", "speechURL"]].assign(
        period=s.date.map(period))
    key.to_csv(OUT / "speech_pilot_key.csv", index=False, encoding="utf-8-sig")

    print(f"候補 {len(pool)} 件 → {len(parties)} 党から {len(s)} 件を選んだ"
          f"(文の長さの真ん中 {int(s.text.str.len().median())} 字)")
    print("党ごとの候補の数: " + " / ".join(f"{p} {c}" for p, c in counts.items()))
    left = sorted(set(counts.index) - set(parties))
    print(f"入れなかった党(候補が {PER_PARTY} 件未満): {'・'.join(left) if left else 'なし'}")
    print(key.groupby(["party", "period"]).size().unstack(fill_value=0).to_string())


if __name__ == "__main__":
    main()
