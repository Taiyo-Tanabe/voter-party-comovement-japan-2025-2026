"""会議録 ⑩: 試し3の準備 — BERT で「意見の文がない発言」をしぼれるかを、試し2の267件で確かめる。

試し2は、x が多く、1組 13〜15件では x 以外が10件に届かない組がほとんどで、やめる決まりに当たった。
3回目は古い期間(2009〜2024年)で行い、選ぶ前に BERT で x になりそうな発言をしぼれるなら、しぼる。
このスクリプトは、そのしぼり込みを使ってよいかを、本人の答えがある試し2の267件で確かめる。

結果を見る前に決めたこと(プロジェクトの「会議録の試し3の設計」、12-03):
    - モデル: Hugging Face の kkatodus/jp-speech-classifier(KOKKAI DOC の著者、Apache-2.0)。
      1文ずつ、事実文・質問文・説明文・意見文・その他 の5つに分ける
    - 発言を文に分け(src/embed/chunk.py の split_sentences。「。?!」の直後で区切る)、1文ずつ判定する。
      「意見文」の文が k 文以上ある発言を残す。k = 1・2・3 を試す
    - 使ってよいかの線(3つ全部を越えたら使う):
        ・落としすぎ: 本人が x 以外にした発言のうち、落とすのが 1割以下
        ・党のかたより: どの党でも、本人が x 以外にした発言を落とすのが 2割以下
        ・効き目: 残した発言のうち、本人の x の割合が 3割以下
    - k の選び方: 線を全部越えた k のうち、本人の x を一番多く外せるもの。越える k がなければ BERT は使わない
    - Claude の x の割合も並べて出す(決め手にしない)

使い方: python scripts/kokkai/10_bert_filter_check.py(料金はかからない)
    最初の実行で、モデル(約 440MB)を Hugging Face からダウンロードする

出力:
    reports/bert_filter_speeches.csv   発言ごとの文の数と、意見文の数(発言の文は入れない)
    reports/bert_filter_check.csv      k ごとの数字と、線を越えたか
"""
import sys
from pathlib import Path

import pandas as pd
import torch
from transformers import AutoModelForSequenceClassification, AutoTokenizer

ROOT = Path(__file__).resolve().parents[2]      # scripts/kokkai/ の2つ上 = プロジェクトのルート
sys.path.insert(0, str(ROOT))
from src.embed.chunk import split_sentences  # noqa: E402

PILOT = ROOT / "data" / "external" / "speech_pilot2"
SHEET = PILOT / "speech_pilot2_sheet.csv"       # 発言の文(id, text)
KEY = PILOT / "speech_pilot2_key.csv"           # id ごとの党
LABELS_CSV = ROOT / "reports" / "speech_pilot2_labels.csv"   # 本人と Claude の立場
REPORTS = ROOT / "reports"

MODEL = "kkatodus/jp-speech-classifier"
REVISION = "09a0fb5eb444fd4094681d7ce33c53328108a7bf"   # 12-03 に確かめた版(2023-07-30 更新)に固定する
OPINION = "意見文"
BATCH = 32
KS = [1, 2, 3]
MAX_DROP = 0.10         # 落としすぎ: 本人の x 以外を落とす割合の上限
MAX_DROP_PARTY = 0.20   # 党のかたより: どの党でもこれ以下
MAX_X_KEPT = 0.30       # 効き目: 残した発言の、本人の x の割合の上限


def count_opinions(texts, tok, model, device):
    """発言ごとに (文の数, 意見文の数) を返す"""
    opinion_id = model.config.label2id[OPINION]
    sents, owner = [], []
    for i, t in enumerate(texts):
        for s in split_sentences(t):
            sents.append(s)
            owner.append(i)
    n_sent = [0] * len(texts)
    n_op = [0] * len(texts)
    for start in range(0, len(sents), BATCH):
        part = sents[start:start + BATCH]
        enc = tok(part, padding=True, truncation=True, max_length=512, return_tensors="pt").to(device)
        with torch.no_grad():
            pred = model(**enc).logits.argmax(dim=-1).tolist()
        for j, p in enumerate(pred):
            i = owner[start + j]
            n_sent[i] += 1
            n_op[i] += int(p == opinion_id)
        print(f"  {min(start + BATCH, len(sents))}/{len(sents)} 文")
    return n_sent, n_op


def evaluate(df, k):
    """k 文以上の意見文がある発言を残したときの数字"""
    keep = df.n_opinion >= k
    nonx = df.stance != "x"
    by_party = (~keep[nonx]).groupby(df.party[nonx]).mean()
    kept = df[keep]
    row = {
        "k": k,
        "残した発言": int(keep.sum()),
        "本人の x 以外": int(nonx.sum()),
        "落とした x 以外": int((nonx & ~keep).sum()),
        "落とした割合": round((~keep[nonx]).mean(), 3),
        "党ごとの落とした割合の最大": round(by_party.max(), 3),
        "最大の党": by_party.idxmax(),
        "外した本人の x": int((~nonx & ~keep).sum()),
        "残した中の本人の x の割合": round((kept.stance == "x").mean(), 3) if len(kept) else float("nan"),
        "残した中の Claude の x の割合": round((kept.llm_stance == "x").mean(), 3) if len(kept) else float("nan"),
    }
    row["落としすぎ_OK"] = row["落とした割合"] <= MAX_DROP
    row["党のかたより_OK"] = row["党ごとの落とした割合の最大"] <= MAX_DROP_PARTY
    row["効き目_OK"] = row["残した中の本人の x の割合"] <= MAX_X_KEPT
    row["全部OK"] = row["落としすぎ_OK"] and row["党のかたより_OK"] and row["効き目_OK"]
    return row, by_party


def main():
    sheet = pd.read_csv(SHEET, encoding="utf-8-sig", keep_default_na=False)[["id", "text"]]
    key = pd.read_csv(KEY, encoding="utf-8-sig", keep_default_na=False)[["id", "party"]]
    lab = pd.read_csv(LABELS_CSV, encoding="utf-8-sig", keep_default_na=False, dtype=str)[["id", "stance", "llm_stance"]]
    assert len(sheet) == len(key) == len(lab) == 267
    df = sheet.merge(key, on="id").merge(lab, on="id")
    assert len(df) == 267

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"モデルを読み込む({MODEL}、{device})")
    tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL, revision=REVISION, use_safetensors=True).to(device).eval()
    assert OPINION in model.config.label2id, model.config.label2id

    df["n_sent"], df["n_opinion"] = count_opinions(df.text.tolist(), tok, model, device)
    df[["id", "n_sent", "n_opinion"]].to_csv(REPORTS / "bert_filter_speeches.csv", index=False, encoding="utf-8-sig")

    rows, parties = [], {}
    for k in KS:
        row, by_party = evaluate(df, k)
        rows.append(row)
        parties[k] = by_party
    res = pd.DataFrame(rows)
    res.to_csv(REPORTS / "bert_filter_check.csv", index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 200)
    print()
    print(f"しぼる前: 267件、本人の x の割合 {(df.stance == 'x').mean():.3f}、Claude の x の割合 {(df.llm_stance == 'x').mean():.3f}")
    print(f"意見文の数(発言ごと): 中央値 {df.n_opinion.median():.0f}、0文の発言 {(df.n_opinion == 0).sum()}件")
    print()
    print(res.T.to_string(header=False))
    print()
    print("党ごとの、本人の x 以外を落とした割合:")
    print(pd.DataFrame(parties).round(3).to_string())
    ok = res[res["全部OK"]]
    print()
    if len(ok):
        best = ok.sort_values(["外した本人の x", "k"], ascending=[False, True]).iloc[0]
        print(f"→ 使う: k = {int(best.k)}(線を全部越えた k のうち、本人の x を一番多く外せる)")
    else:
        print("→ 使わない: 線を全部越える k がない(試し3は古い期間だけで進める)")


if __name__ == "__main__":
    main()
