"""F 段階 ①: 東大谷口研・朝日調査(UTAS)の政治家調査から、党ごと・選挙ごとの位置を出す。

公約(16_party_position.py)とは別の物差しとして使う。答えは候補者1人ずつの5段階。

決まり:
    - 質問と8つの争点の対応、向き、年ごとの列の名前は data/external/utas_items.csv(手で作った)
    - 年ごとの党の番号は data/external/utas_party_codes.csv(手で作った)。諸派・無所属などは使わない
    - 答えは 1(賛成・A に近い)〜5(反対・B に近い)、99 は無回答。−1〜+1 にそろえる:
        (3 − 答え) ÷ 2 × 向き     → 公約の立場(+1 / 0 / −1)と同じ向きになる
    - 党 × 選挙 × 質問ごとに、平均・人数・95% の幅(候補者を選び直すブートストラップ)
    - 争点ごとの値 = 候補者1人ずつ、その争点の質問の平均をとり、それを党ごとに平均する
    - 2025 → 2026 の動き: 差の幅と p 値を出し、Benjamini–Hochberg 法で補正(16 と同じ考え方)
    - 中道 2026 を、立憲 2025・公明 2025 と比べる。中道の中を出身政党(CRA)で分けた値も出す

使い方: python scripts/17_utas_positions.py

出力(研究室の返事が来るまで公開しないので、git に入らない data/processed/utas/ に書く):
    utas_item_position.csv     党 × 選挙 × 質問
    utas_issue_position.csv    党 × 選挙 × 争点
    utas_movement.csv          両方の選挙にある党の、争点ごとの動き
    utas_chudo.csv             中道 2026 と立憲・公明 2025、中道の出身ごとの平均
    utas_chudo_cra.csv         中道の出身ごと × 争点の、人数・平均・95% の幅(人数が少ない組があるので幅も見る)

データ: 東大谷口研・朝日調査データを使用した。データは data/raw/utas/ にあり、再配布しない。
"""
import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "utas"
ITEMS = ROOT / "data" / "external" / "utas_items.csv"
PARTIES = ROOT / "data" / "external" / "utas_party_codes.csv"
OUT = ROOT / "data" / "processed" / "utas"

FILES = {2025: "2025UTASP20250811.csv", 2026: "2026UTASP20260220.csv"}
BEFORE, AFTER = 2025, 2026
N_BOOT = 10_000
MIN_N = 5            # 判断に使う最小の人数(16 と同じ)
ALPHA = 0.05
SEED = 0
CRA_NAMES = {1: "中道(立憲出身の前職)", 2: "中道(公明出身の前職)", 3: "中道(その他)"}

# 16_party_position.py の ci・boot_p・bh をそのまま使う
_spec = importlib.util.spec_from_file_location("pos16", Path(__file__).resolve().parent / "16_party_position.py")
pos16 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pos16)
ci, boot_p, bh = pos16.ci, pos16.boot_p, pos16.bh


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


def main():
    items = pd.read_csv(ITEMS)
    parties = pd.read_csv(PARTIES)
    d = pd.concat([load_year(y, items, parties) for y in FILES], ignore_index=True)
    issues = list(dict.fromkeys(items.issue))
    d = pd.concat([d, pd.DataFrame({iss: d[items[items.issue == iss].item].mean(axis=1)  # 候補者1人ずつ、争点の平均
                                    for iss in issues})], axis=1)
    rng = np.random.default_rng(SEED)

    item_pos, _ = summarize(d, list(items.item), ["year", "party"], rng, "item")
    issue_pos, boots = summarize(d, issues, ["year", "party"], rng, "issue")

    # 2025 → 2026 の動き(両方の選挙にある党)
    both = sorted(set(d[d.year == BEFORE].party) & set(d[d.year == AFTER].party))
    rows = []
    for p in both:
        for iss in issues:
            a, b = boots.get((BEFORE, p, iss)), boots.get((AFTER, p, iss))
            if a is None or b is None:
                continue
            ra = issue_pos[(issue_pos.year == BEFORE) & (issue_pos.party == p) & (issue_pos.issue == iss)].iloc[0]
            rb = issue_pos[(issue_pos.year == AFTER) & (issue_pos.party == p) & (issue_pos.issue == iss)].iloc[0]
            lo, hi = ci(b - a)
            rows.append({"party": p, "issue": iss, "n_前": ra.n, "n_後": rb.n, "mean_前": ra["mean"],
                         "mean_後": rb["mean"], "動いた量": round(rb["mean"] - ra["mean"], 3),
                         "ci_lo": lo, "ci_hi": hi, "p": round(boot_p(b - a), 4),
                         "判断に使う": min(ra.n, rb.n) >= MIN_N})
    mov = pd.DataFrame(rows)
    use = mov["判断に使う"]
    mov["p_補正"] = np.nan
    if use.any():
        mov.loc[use, "p_補正"] = bh(mov.loc[use, "p"]).round(4)
    mov["動いた"] = use & (mov["p_補正"] < ALPHA)

    # 中道: 立憲・公明 2025 との差と、中道の中の出身ごとの値
    rows = []
    for iss in issues:
        c = boots.get((AFTER, "中道", iss))
        if c is None:
            continue
        row = {"issue": iss, "mean_中道": issue_pos[(issue_pos.year == AFTER) & (issue_pos.party == "中道")
                                                    & (issue_pos.issue == iss)]["mean"].iloc[0]}
        for name in ["立憲", "公明"]:
            b = boots.get((BEFORE, name, iss))
            if b is None:
                continue
            lo, hi = ci(c - b)
            row.update({f"中道−{name}2025": round(c.mean() - b.mean(), 3), f"中道−{name}2025_lo": lo,
                        f"中道−{name}2025_hi": hi})
        rows.append(row)
    chudo = pd.DataFrame(rows)
    cra_pos, _ = summarize(d[(d.party == "中道") & d.cra.notna()], issues, ["cra"], rng, "issue")

    OUT.mkdir(parents=True, exist_ok=True)
    item_pos.to_csv(OUT / "utas_item_position.csv", index=False, encoding="utf-8-sig")
    issue_pos.to_csv(OUT / "utas_issue_position.csv", index=False, encoding="utf-8-sig")
    mov.to_csv(OUT / "utas_movement.csv", index=False, encoding="utf-8-sig")
    cra_wide = cra_pos.pivot(index="issue", columns="cra", values="mean").reset_index().rename_axis(columns=None)
    chudo.merge(cra_wide, on="issue", how="left").to_csv(OUT / "utas_chudo.csv", index=False, encoding="utf-8-sig")
    cra_pos.to_csv(OUT / "utas_chudo_cra.csv", index=False, encoding="utf-8-sig")

    print(f"候補者: {BEFORE} {int((d.year == BEFORE).sum())}人 / {AFTER} {int((d.year == AFTER).sum())}人"
          f"(諸派・無所属などを除く)")
    print(f"党 × 選挙 × 争点 {len(issue_pos)} 組 / 前後を比べた組 {len(mov)}(判断に使う {int(use.sum())})"
          f"→ 動いた {int(mov['動いた'].sum())} 組(補正しないと {int((mov[use].p < ALPHA).sum())} 組)")
    moved = mov[mov["動いた"]].sort_values("p_補正")
    if len(moved):
        print(moved[["party", "issue", "n_前", "n_後", "mean_前", "mean_後", "動いた量", "ci_lo", "ci_hi", "p_補正"]]
              .to_string(index=False))
    print(f"\n保存: {OUT.relative_to(ROOT).as_posix()}/ の5つの CSV(公開しない)")


if __name__ == "__main__":
    main()
