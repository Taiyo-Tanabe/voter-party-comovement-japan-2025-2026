"""会議録 ④: 会議録の小さな試し — 同じ110件に Claude で立場を付け、本人の答えと比べる(κ)。

03_pilot_sample.py で選んだ110件(speech_pilot_sheet.csv)に、本人が立場を付けた(speech_pilot_answers.csv)。
同じ110件を Claude に判定させ、どれだけ合うかを見る。結果を見る前に決めたこと(プロジェクトの「会議録の小さな試し」):
    - プロンプトの決まりは、本人に出した決まりと同じ(1 / -1 / 0 / x、0 と x の分け方など)。例の文に110件の文は使わない
    - 渡すのは id と文だけ(党・話した人・日付は渡さない)。10件ずつ。Sonnet 5・effort medium(公約と同じ)
    - 主な κ = 110件全部で、4つの値(1 / 0 / -1 / x)の一致。**0.44 未満なら蒸留に進まない**
      (公約の 0.44 は3つの値で出した数なので、厳密には同じ物差しではない。決まりを変えないためにこちらを使う)
    - 確かめの κ: 本人も Claude も x 以外を付けた発言だけで3つの値 / 本人が unsure を付けた発言を除いて4つの値

使い方:
    python scripts/kokkai/04_pilot_label.py         # 見積もりだけ
    python scripts/kokkai/04_pilot_label.py --run   # Claude を呼ぶ(答えは保存し、2回目からは読み直すだけ)

出力:
    data/interim/speech_pilot/llm/batch_XXX.txt, calls.csv   Claude の答えそのものと、呼んだ記録
    reports/speech_pilot_labels.csv                         id・本人の立場・unsure・Claude の立場(党は入れない)
    reports/speech_pilot_kappa.csv                          κ と一致率
"""
import argparse
import json
import re
import sys
from pathlib import Path

import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[2]      # scripts/kokkai/ の2つ上 = プロジェクトのルート
sys.path.insert(0, str(ROOT))
from src.llm.client import PRICES, call_claude, make_client  # noqa: E402

PILOT = ROOT / "data" / "external" / "speech_pilot"
SHEET = PILOT / "speech_pilot_sheet.csv"
ANSWERS = PILOT / "speech_pilot_answers.csv"
OUT_DIR = ROOT / "data" / "interim" / "speech_pilot" / "llm"
REPORTS = ROOT / "reports"

MODEL = "claude-sonnet-5"
EFFORT = "medium"            # 公約(14)と同じ
BATCH = 10
LABELS = ["1", "-1", "0", "x"]
MIN_KAPPA = 0.44             # 公約の試験用の立場 κ(先に決めた、やめる決まり)

SYSTEM = """あなたは、日本の国会の発言を読んで、話した人の安全保障についての立場を判定します。

立場の値
- 1: 防衛力を強める側(防衛費を増やす、反撃能力を持つ、日米同盟を強める、防衛装備の輸出を広げる、自衛隊の能力や体制を強める、など)
- -1: 防衛力を抑える側(軍縮、対話を優先する、防衛費の増額や防衛装備の輸出の拡大に反対する、自衛隊の増強に反対する、など)
- 0: 話した人が安全保障について立場を言っているが、強める・抑えるのどちらでもない(強める話と抑える話が同じ重さで並んでいる、または「今のままでよい」とはっきり言っている)
- x: 話した人の立場が文から読み取れない(質問しているだけ、手続きや制度の説明だけ、安全保障の言葉が出てくるだけで別の話をしている、ほかの人の意見を紹介しているだけ)

決まり
- 書かれていることだけで判断する。話した人や党の、ふだんの立場から推測しない
- 質問の形でも、前置きなどで話した人の立場が読み取れれば、その立場を付ける
- 反対や批判の話は、裏返して読む(例: 「〜の拡大に反対」は、その反対の向き)
- 程度の差は付けない。強く言っていても少しでも、向きが同じなら同じ値
- 文の中の話した人の名前と党名は、伏せてある(「政党」「議員」などに置き換えてある)

答え方: 次の形の JSON だけを返す。
[{"id": "K001", "stance": "1"}, ...](stance は "1" / "-1" / "0" / "x" のどれか)"""


def build_prompt(rows):
    """id と文だけを渡す"""
    parts = [f"次の {len(rows)} 件の発言について、それぞれの立場を判定してください。"]
    for r in rows.itertuples():
        parts.append(f"\n### {r.id}\n{r.text}")
    return "\n".join(parts)


def parse_answer(text, ids):
    """答えの JSON を読み、{id: 立場} を返す。[ ] の一覧でも、1行に1件ずつでも読む。決まりに合わない値・答え忘れがあれば止める"""
    m = re.search(r"\[.*\]", text, re.S)
    if m:
        items = json.loads(m.group(0))
    else:                                            # [ ] で囲まず、1行に1件ずつ並べて返したとき
        items = [json.loads(x) for x in re.findall(r"\{[^{}]*\}", text)]
        if not items:
            raise ValueError("答えに JSON が無い")
    out = {}
    for d in items:
        st = str(d.get("stance", "")).strip()
        if st == "+1":
            st = "1"
        if st not in LABELS:
            raise ValueError(f"決まりに無い立場: {d}")
        out[str(d.get("id", ""))] = st
    missing = [i for i in ids if i not in out]
    if missing:
        raise ValueError(f"答えに無い id: {missing}")
    return {i: out[i] for i in ids}


def kappa(a, b):
    """一致度。行が無い・両方とも同じ1つの値だけのときは計算できないので None"""
    if len(a) == 0 or (len(set(a)) == 1 and set(a) == set(b)):
        return None
    return round(cohen_kappa_score(a, b), 3)


def score(df):
    """主な κ と、確かめの κ 2つ"""
    rows = []
    for name, d in [("主な κ(全部・4つの値)", df),
                    ("確かめ: 両方 x 以外(3つの値)", df[(df.stance != "x") & (df.llm_stance != "x")]),
                    ("確かめ: unsure を除く(4つの値)", df[df.unsure != "1"])]:
        rows.append({"範囲": name, "件数": len(d), "一致率": round((d.stance == d.llm_stance).mean(), 3),
                     "κ": kappa(list(d.stance), list(d.llm_stance))})
    return pd.DataFrame(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="Claude を呼ぶ")
    args = ap.parse_args()

    sheet = pd.read_csv(SHEET, dtype=str, keep_default_na=False, encoding="utf-8-sig")[["id", "text"]]
    ans = pd.read_csv(ANSWERS, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    assert set(ans.id) == set(sheet.id) and ans.id.is_unique, "本人の答えが110件そろっていない"
    assert ans.stance.isin(LABELS).all(), "本人の答えに決まりに無い値がある"
    rows = sheet.sort_values("id").reset_index(drop=True)
    batches = [rows.iloc[i:i + BATCH] for i in range(0, len(rows), BATCH)]

    # 料金の見積もり(日本語は1字 ≒ 1トークンとして大まかに。考える分は1回 3,000 トークンと見る)
    p_in, p_out = PRICES[MODEL]
    est = sum((len(SYSTEM) + len(build_prompt(b))) * p_in + (3000 + 20 * BATCH) * p_out for b in batches) / 1e6
    print(f"{len(rows)}件・{len(batches)}回・見積もり 約 ${est:.2f}")
    if not args.run:
        print("Claude を呼ぶときは --run を付ける")
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    client = make_client()
    calls_path = OUT_DIR / "calls.csv"
    llm = {}
    for k, b in enumerate(batches):
        path = OUT_DIR / f"batch_{k:03d}.txt"
        if not (path.exists() and path.read_text(encoding="utf-8").strip()):
            text, rec = call_claude(client, MODEL, build_prompt(b), effort=EFFORT, system=SYSTEM, cache=True)
            path.write_text(text, encoding="utf-8")
            rec.update({"batch": k})
            pd.DataFrame([rec]).to_csv(calls_path, mode="a", index=False, header=not calls_path.exists(),
                                       encoding="utf-8-sig")
            print(f"  {k + 1}/{len(batches)} ${rec['cost_usd']} {rec['seconds']}秒 {rec['warning']}")
        llm.update(parse_answer(path.read_text(encoding="utf-8"), list(b.id)))

    df = ans[["id", "stance", "unsure"]].assign(llm_stance=ans.id.map(llm)).sort_values("id")
    REPORTS.mkdir(exist_ok=True)
    df.to_csv(REPORTS / "speech_pilot_labels.csv", index=False, encoding="utf-8-sig")
    s = score(df)
    s.to_csv(REPORTS / "speech_pilot_kappa.csv", index=False, encoding="utf-8-sig")

    print(s.to_string(index=False))
    print("\n本人(縦)× Claude(横)の件数:")
    print(pd.crosstab(df.stance, df.llm_stance).reindex(index=LABELS, columns=LABELS, fill_value=0).to_string())
    main_k = s.loc[0, "κ"]
    print(f"\nやめる決まり: 主な κ {main_k} は {MIN_KAPPA} " + ("以上 → 蒸留に進める" if main_k is not None
                                                     and main_k >= MIN_KAPPA else "未満 → 蒸留に進まない"))
    if calls_path.exists():
        print(f"料金の合計 ${pd.read_csv(calls_path, encoding='utf-8-sig').cost_usd.sum():.3f}")


if __name__ == "__main__":
    main()
