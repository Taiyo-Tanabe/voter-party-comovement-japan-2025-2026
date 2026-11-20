"""公約の立場のラベルについての決まりと、集計の前の下ごしらえ。

コードブック(data/external/codebook.md)の争点・話題・種類の一覧と、「5. 集計の決まり」で使う印
(目次のページ・同じ文の2回目以降・ページ・立場の数)を作る関数を置く。
立場の判定(scripts/manifesto/05_stance.py)・正解の行の選び方(05_stance_sample.py)・
党の位置(07_party_position.py)・公約の軸(08_party_axes.py)で共通に使う。
"""
import re
import unicodedata
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
LABELS = ROOT / "data" / "processed" / "policies_stance.parquet"     # 06_stance_all.py の出力
TOC = ROOT / "data" / "external" / "segment_toc_pages.csv"          # 目次のページの一覧

ISSUES = ["安全保障", "憲法", "消費税", "財政", "社会保障", "外国人", "ジェンダー", "エネルギー"]   # A: 立場を付ける
TOPICS = ["子育て・教育", "労働・賃金", "経済・産業", "農林水産", "地方・行政", "政治改革", "外交", "環境",
          "防災", "デジタル", "医療・福祉の現場", "住まい", "治安・司法", "人権・暮らし", "その他"]       # B: 話題だけ
KINDS = ["約束", "説明", "政策でない"]

BEFORE, AFTER = "2025_upper", "2026_lower"     # 再編の前と後の選挙


def key_text(t):
    """同じ文かを比べる形: NFKC → 行頭の印・番号を消す → 空白を消す(04_segment_eval.py の norm と同じ考え方)"""
    t = unicodedata.normalize("NFKC", str(t))
    t = re.sub(r"^[\s●○◯〇・･─━ー–—\-■□◆◇▶►※*❶-❿①-⑳]+", "", t)
    t = re.sub(r"^(\(\d{1,2}\)|\d{1,2}(?!\d)\.?)\s*", "", t)
    return re.sub(r"\s", "", t)


def toc_keys():
    """目次のページ: (選挙, 文書, ページ) の集合"""
    toc = pd.read_csv(TOC)
    return set(zip(toc["election"], toc["doc"], toc["page"].astype(int)))


def load_labels():
    """Claude のラベルを読み、集計に使う印を付ける。
    返り値: (表, 立場が読めない争点の行の数)
        in_toc: 目次のページの行 / dup: 同じ党・同じ選挙で同じ文の2回目以降 / page_key: 文書とページ
        stance_num: 争点の行の立場(+1 / 0 / −1)。争点でない行と、立場が読めない答えは空"""
    df = pd.read_parquet(LABELS)
    keys = toc_keys()
    df["in_toc"] = [(e, d, p) in keys for e, d, p in zip(df.election, df.doc, df.page)]
    df["dup"] = df.assign(key=df.text.map(key_text)).duplicated(["election", "party", "key"], keep="first")
    df["page_key"] = df.doc + "_" + df.page.astype(str)
    is_issue = df.llm_topic.isin(ISSUES)
    bad = is_issue & ~df.llm_stance.isin(["1", "-1", "0"])           # 決まりに合わない答えは平均に入れられない
    df["stance_num"] = pd.to_numeric(df.llm_stance.where(is_issue & ~bad), errors="coerce")
    return df, int(bad.sum())


def filter_rows(df, variant):
    """集計の決まりに従って行を絞る。返り値: (立場に使う行, 話題の量に使う行)"""
    if variant == "主な集計":
        d = df[~df.in_toc & ~df.dup]
        return d[d.llm_kind.isin(["約束", "説明"])], d[d.llm_kind == "約束"]
    if variant == "確かめの集計":
        return df[df.llm_kind == "約束"], df[df.llm_kind.isin(["約束", "説明"])]
    raise ValueError(f"知らない集計: {variant}")
