"""会議録 ⑧: 会議録の試し2 — 本人が立場を付けた267件に、Claude でも立場を付ける(Batch API)。

06_pilot2_sample.py で選んだ267件(speech_pilot2_sheet.csv)に、本人が立場を付けた(speech_pilot2_answers.csv)。
同じ267件を Claude に判定させる。党 × 期間の平均を比べる集計は、次のスクリプトで行う(ここでは答え合わせの表 key を開かない)。
結果を見る前に決めたこと(プロジェクトの「会議録の試し2の設計」):
    - プロンプトは1回目(04_pilot_label.py)と同じ形に、11-24 に書き直した立場の決まりと「0 か x か迷ったら x」を入れる
      (本人に出した決まりと同じ文)。例の文に267件の文は使わない
    - 渡すのは id と文だけ(党・話した人・日付は渡さない)。10件ずつ。Sonnet 5・effort medium・Batch API

Batch API: 27回分の問い合わせをまとめて送り、終わるのを待って答えを受け取る(料金は半分。ふつうは数分〜1時間)。
    - 送ったバッチの id は batch_id.txt に書く。待っている途中で止めても、もう一度動かせば同じバッチの続きを待つ
    - 受け取ったら batch_XXX.txt(答えそのもの)と calls.csv(記録)に書き、batch_id.txt は batch_id_done_<id>.txt に名前を変える
    - 答えのある回は送り直さない。失敗した回だけ、もう一度 --run で送り直せる

使い方:
    python scripts/kokkai/08_pilot2_label.py         # 見積もりだけ
    python scripts/kokkai/08_pilot2_label.py --run   # Batch API に送り、終わるまで待って受け取る

出力:
    data/interim/speech_pilot2/llm/batch_XXX.txt, calls.csv   Claude の答えそのものと、呼んだ記録
    reports/speech_pilot2_labels.csv                         id・本人の立場・unsure・Claude の立場(党は入れない)
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]      # scripts/kokkai/ の2つ上 = プロジェクトのルート
sys.path.insert(0, str(ROOT))
from src.llm.client import PRICES, make_client  # noqa: E402

PILOT = ROOT / "data" / "external" / "speech_pilot2"
SHEET = PILOT / "speech_pilot2_sheet.csv"
ANSWERS = PILOT / "speech_pilot2_answers.csv"
OUT_DIR = ROOT / "data" / "interim" / "speech_pilot2" / "llm"
REPORTS = ROOT / "reports"

MODEL = "claude-sonnet-5"
EFFORT = "medium"            # 1回目(04)・公約(05)と同じ
MAX_TOKENS = 16000           # src/llm/client.py の call_claude と同じ(考える分で上限に達しないように)
BATCH = 10
LABELS = ["1", "-1", "0", "x"]
DISCOUNT = 0.5               # Batch API の料金は半分
WAIT = 60                    # バッチが終わったかを見に行く間隔(秒)

SYSTEM = """あなたは、日本の国会の発言を読んで、話した人の安全保障についての立場を判定します。

立場の値
- 1: 防衛力を強める側(防衛費を増やす、反撃能力を持つ、日米同盟を強める、防衛装備の輸出を広げる、自衛隊の能力や体制を強める、など)
- -1: 防衛力を抑える側(軍縮、対話を優先する、防衛費の増額・防衛装備の輸出の拡大・自衛隊の増強に反対する、など)
- 0: 話した人が、強める・抑えるの向きについて立場を言っているが、どちらにも寄らない。次の2つのときだけ: (1) 強める話と抑える話が同じ重さで並ぶ (2) 「今のままでよい」とはっきり言う
- x: 強める・抑えるの向きについての立場が、文から読み取れない。例: 質問しているだけ / 手続き・制度の説明だけ / 安全保障の言葉が出てくるだけで別の話 / ほかの人の意見の紹介だけ / 防衛について意見を言っていても、強める・抑えるの向きに関わらない意見

決まり
- 0 か x か迷ったら x にする
- 書かれていることだけで判断する。話した人や党の、ふだんの立場から推測しない
- 質問の形でも、前置きなどで強める・抑えるの向きが読み取れれば、その立場を付ける
- 反対や批判の話は、裏返して読む(例: 「〜の拡大に反対」は、その反対の向き)
- 程度の差は付けない。強く言っていても少しでも、向きが同じなら同じ値
- 文の中の話した人の名前と党名は、伏せてある(「政党」「議員」などに置き換えてある)

答え方: 次の形の JSON だけを返す。
[{"id": "L001", "stance": "1"}, ...](stance は "1" / "-1" / "0" / "x" のどれか)"""


def build_prompt(rows):
    """id と文だけを渡す(04 と同じ)"""
    parts = [f"次の {len(rows)} 件の発言について、それぞれの立場を判定してください。"]
    for r in rows.itertuples():
        parts.append(f"\n### {r.id}\n{r.text}")
    return "\n".join(parts)


def parse_answer(text, ids):
    """答えの JSON を読み、{id: 立場} を返す(04 と同じ)。決まりに合わない値・答え忘れがあれば止める"""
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


def make_request(k, rows):
    """1回分の問い合わせ(call_claude と同じ中身を、Batch API の形にする)"""
    return {
        "custom_id": f"b{k:03d}",
        "params": {
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "system": [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": build_prompt(rows)}],
            "output_config": {"effort": EFFORT},
        },
    }


def read_message(msg):
    """返ってきた答えから (答えの文字列, 記録の辞書) を作る(call_claude と同じ項目。料金は Batch の半額)"""
    text = "".join(b.text for b in msg.content if b.type == "text")
    u = msg.usage
    details = getattr(u, "output_tokens_details", None)
    thinking = getattr(details, "thinking_tokens", None) if details is not None else None
    price_in, price_out = PRICES[MODEL]
    cache_write = getattr(u, "cache_creation_input_tokens", 0) or 0
    cache_read = getattr(u, "cache_read_input_tokens", 0) or 0
    warn = []
    if msg.stop_reason == "max_tokens":
        warn.append(f"上限 {MAX_TOKENS} トークンで打ち切り")
    if not text.strip():
        warn.append("答えが空")
    cost = (u.input_tokens * price_in + cache_write * price_in * 1.25
            + cache_read * price_in * 0.1 + u.output_tokens * price_out) / 1e6 * DISCOUNT
    return text, {
        "model": MODEL,
        "stop_reason": msg.stop_reason,
        "input_tokens": u.input_tokens,
        "cache_write_tokens": cache_write,
        "cache_read_tokens": cache_read,
        "output_tokens": u.output_tokens,
        "thinking_tokens": thinking,
        "cost_usd": round(cost, 5),
        "warning": "・".join(warn),
    }


def wait_and_collect(client, batch_id, calls_path):
    """バッチが終わるまで待ち、答えを batch_XXX.txt と calls.csv に書く。失敗した回は表示するだけ"""
    while True:
        b = client.messages.batches.retrieve(batch_id)
        c = b.request_counts
        print(f"  {b.processing_status}: 処理中 {c.processing}・成功 {c.succeeded}・失敗 {c.errored}"
              f"・取り消し {c.canceled}・期限切れ {c.expired}")
        if b.processing_status == "ended":
            break
        time.sleep(WAIT)
    failed = []
    for r in client.messages.batches.results(batch_id):
        k = int(r.custom_id[1:])
        if r.result.type != "succeeded":
            failed.append(f"{r.custom_id}: {r.result.type}")
            continue
        text, rec = read_message(r.result.message)
        (OUT_DIR / f"batch_{k:03d}.txt").write_text(text, encoding="utf-8")
        rec.update({"batch": k, "batch_id": batch_id})
        pd.DataFrame([rec]).to_csv(calls_path, mode="a", index=False, header=not calls_path.exists(),
                                   encoding="utf-8-sig")
        if rec["warning"]:
            print(f"  warning: {r.custom_id} {rec['warning']}")
    if failed:
        print("  失敗した回(もう一度 --run で送り直す):", failed)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true", help="Batch API に送り、終わるまで待って受け取る")
    args = ap.parse_args()

    sheet = pd.read_csv(SHEET, dtype=str, keep_default_na=False, encoding="utf-8-sig")[["id", "text"]]
    ans = pd.read_csv(ANSWERS, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    assert set(ans.id) == set(sheet.id) and ans.id.is_unique, "本人の答えが267件そろっていない"
    assert ans.stance.isin(LABELS).all(), "本人の答えに決まりに無い値がある"
    rows = sheet.sort_values("id").reset_index(drop=True)
    batches = [rows.iloc[i:i + BATCH] for i in range(0, len(rows), BATCH)]

    # 料金の見積もり(04 と同じ大まかな数え方に、Batch の半額をかける)
    p_in, p_out = PRICES[MODEL]
    est = sum((len(SYSTEM) + len(build_prompt(b))) * p_in + (3000 + 20 * BATCH) * p_out
              for b in batches) / 1e6 * DISCOUNT
    print(f"{len(rows)}件・{len(batches)}回・見積もり 約 ${est:.2f}(Batch API)")
    if not args.run:
        print("Claude を呼ぶときは --run を付ける")
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    client = make_client()
    calls_path = OUT_DIR / "calls.csv"
    id_path = OUT_DIR / "batch_id.txt"

    def has_answer(k):
        p = OUT_DIR / f"batch_{k:03d}.txt"
        return p.exists() and p.read_text(encoding="utf-8").strip() != ""

    if id_path.exists():                             # 前に送ったバッチの続きを待つ
        batch_id = id_path.read_text(encoding="utf-8").strip()
        print(f"前に送ったバッチ {batch_id} を待つ")
    else:
        todo = [k for k in range(len(batches)) if not has_answer(k)]
        if todo:
            b = client.messages.batches.create(requests=[make_request(k, batches[k]) for k in todo])
            batch_id = b.id
            id_path.write_text(batch_id, encoding="utf-8")
            print(f"{len(todo)}回分を送った: {batch_id}")
        else:
            batch_id = None
    if batch_id:
        wait_and_collect(client, batch_id, calls_path)
        id_path.replace(OUT_DIR / f"batch_id_done_{batch_id}.txt")

    missing = [k for k in range(len(batches)) if not has_answer(k)]
    if missing:
        print(f"答えが無い回がある: {missing}(もう一度 --run で送り直す)")
        return
    llm = {}
    for k, b in enumerate(batches):
        llm.update(parse_answer((OUT_DIR / f"batch_{k:03d}.txt").read_text(encoding="utf-8"), list(b.id)))

    df = ans[["id", "stance", "unsure"]].assign(llm_stance=ans.id.map(llm)).sort_values("id")
    REPORTS.mkdir(exist_ok=True)
    df.to_csv(REPORTS / "speech_pilot2_labels.csv", index=False, encoding="utf-8-sig")
    print(f"{len(df)}件の Claude の立場を書いた: reports/speech_pilot2_labels.csv")
    if calls_path.exists():
        print(f"料金の合計 ${pd.read_csv(calls_path, encoding='utf-8-sig').cost_usd.sum():.3f}")


if __name__ == "__main__":
    main()
