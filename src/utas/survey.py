"""東大谷口研・朝日調査(UTAS)の政治家調査を読む部品と、軸の決まり。

scripts/utas/01_positions.py(党 × 選挙 × 質問・争点の位置)・02_axes.py(軸)・
scripts/manifesto/08_party_axes.py(公約の軸)で共通に使う。

決まり:
    - 質問と8つの争点の対応、向き、年ごとの列の名前は data/external/utas_items.csv(手で作った)
    - 年ごとの党の番号は data/external/utas_party_codes.csv(手で作った)。諸派・無所属などは使わない
    - 答えは 1(賛成・A に近い)〜5(反対・B に近い)、99 は無回答。−1〜+1 にそろえる:
        (3 − 答え) ÷ 2 × 向き     → 公約の立場(+1 / 0 / −1)と同じ向きになる
    - 軸(AXES): 保革(+ = 保守)と経済(+ = 財政を広げる)。結果を見る前に決めた(プロジェクトの「UTAS の軸の設計」)

データ: 東大谷口研・朝日調査データを使用した。データは data/raw/utas/ にあり、再配布しない。
"""
from pathlib import Path

import pandas as pd

from src.analysis.stats import N_BOOT, ci

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "utas"
ITEMS = ROOT / "data" / "external" / "utas_items.csv"
PARTIES = ROOT / "data" / "external" / "utas_party_codes.csv"
OUT = ROOT / "data" / "processed" / "utas"          # 公開しないので git に入れない

FILES = {2025: "2025UTASP20250811.csv", 2026: "2026UTASP20260220.csv"}
BEFORE, AFTER = 2025, 2026
CRA_NAMES = {1: "中道(立憲出身の前職)", 2: "中道(公明出身の前職)", 3: "中道(その他)"}

AXES = {   # 軸: [(問, 向き)]。向きは utas_items.csv で合わせた値に、さらに掛ける
    "保革": [("防衛力強化", 1), ("日米安保強化", 1), ("北朝鮮圧力", 1), ("非核三原則", 1), ("中国脅威", 1),
             ("改憲", 1), ("選択的夫婦別姓", -1), ("旧姓通称使用", -1), ("同性婚", -1)],
    "経済": [("消費税引下げ", 1), ("消費税10%超", 1), ("財政出動", 1), ("財政赤字容認", 1), ("小さな政府", 1),
             ("給付抑制", 1), ("窓口負担3割", 1)],
}


def load_year(year, items, parties):
    """1年分を読み、候補者 × 質問の −1〜+1 の表にする"""
    raw = pd.read_csv(RAW / FILES[year], encoding="cp932")
    codes = parties[parties.year == year].set_index("code").party
    party = raw.PARTY.map(codes)
    raw = raw[party.notna()]
    cols = {"ID": raw.ID, "party": party[party.notna()]}
    if "CRA" in raw:
        cols["cra"] = raw.CRA.map(CRA_NAMES)
    for r in items.itertuples():
        x = pd.to_numeric(raw[getattr(r, f"col_{year}")], errors="coerce")
        x = x.where(x.between(1, 5))                                   # 99(無回答)などは空にする
        cols[r.item] = (3 - x) / 2 * r.direction                       # 1(賛成)→ +1、3 → 0、5(反対)→ −1。向きを合わせる
    out = pd.DataFrame(cols)
    out["year"] = year
    return out


def boot(values, rng):
    """候補者を選び直して平均を N_BOOT 回作る"""
    v = values.dropna().to_numpy()
    if len(v) == 0:
        return None
    return v[rng.integers(0, len(v), size=(N_BOOT, len(v)))].mean(axis=1)


def summarize(d, cols, group, rng, kind):
    """group ごと・列ごとに、平均・人数・幅。ブートストラップの結果も返す"""
    rows, boots = [], {}
    for key, g in d.groupby(group):
        key = key if isinstance(key, tuple) else (key,)
        for c in cols:
            b = boot(g[c], rng)
            if b is None:
                continue
            boots[key + (c,)] = b
            lo, hi = ci(b)
            rows.append(dict(zip(group, key)) | {kind: c, "n": int(g[c].notna().sum()),
                                                  "mean": round(g[c].mean(), 3), "ci_lo": lo, "ci_hi": hi})
    return pd.DataFrame(rows), boots


def axis_issues():
    """AXES(問と向き)を、争点と向きにする。同じ争点の問は同じ向きになっているかも確かめる"""
    issue_of = pd.read_csv(ITEMS).set_index("item").issue
    out = {}
    for axis, pairs in AXES.items():
        signs = {}
        for item, sign in pairs:
            signs.setdefault(issue_of[item], set()).add(sign)
        assert all(len(s) == 1 for s in signs.values()), f"{axis}: 同じ争点に違う向きの問がある"
        out[axis] = {iss: s.pop() for iss, s in signs.items()}
    return out
