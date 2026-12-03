"""会議録 ⑨: 会議録の試し2 — 党 × 期間の平均が、本人と Claude で合うかを確かめる((a) 本人の立場と比べる)。

08_pilot2_label.py で、本人が立場を付けた267件に Claude の立場も付けた(reports/speech_pilot2_labels.csv)。
答え合わせの表(speech_pilot2_key.csv)で党と期間を付け、党 × 期間ごとに平均して、本人と Claude の並びを比べる。

結果を見る前に決めたこと(プロジェクトの「会議録の試し2の設計」):
    - 組: 6党(自民・立憲・維新・公明・国民・共産)× 3期間(2025年1〜6月・2025年7〜12月・2026年1〜6月)= 18組
    - 平均 = 組の中で x を除いた立場(1 / 0 / -1)の平均。x 以外が10件以上あるときだけ出し、95% の幅を必ず付ける
    - **合格の線**: 18組の平均の、本人と Claude の相関(Pearson)が 0.8 以上。Spearman も出す
    - **やめる決まり**: x 以外が10件に届かず平均を出せない組が、18組のうち9組以上なら、やめる
    - 合格の決め手にしない確かめ(結果として出すだけ):
        ・x を外さずに 0 として数えた平均の、18組の相関(0 と x の境目の違いがどれだけ効いているか)
        ・同じ党の中で期間ごとの並びが合うか(党ごとの平均を引いてからの相関。党の違いだけで相関が上がるため)
        ・期間の間の動き(党ごとに、次の期間との差)の相関と、+ / - の向きが合う割合
        ・党 × 期間ごとの x の割合(本人・Claude)と、発言1つずつの一致(κ)
このスクリプトで決めたこと(結果を見る前、12-03):
    - 「平均を出せる組」は、本人と Claude の**両方**で x 以外が10件以上ある組とする(相関は両方の平均がある組でしか出せないため)
    - 95% の幅: 組の発言を選び直すブートストラップ(1万回)。本人と Claude で同じ選び直しを使い、それぞれ x を除いて平均する
まだしないこと: 与党か野党か(発言の日付で付ける)の表は、日付を一次資料で確かめてから足す。(b) UTAS との比べは別のスクリプトにする

使い方: python scripts/kokkai/09_pilot2_score.py(料金はかからない)

出力:
    reports/speech_pilot2_groups.csv    党 × 期間ごとの件数・x の割合・平均・95% の幅の下と上(本人・Claude、x を 0 にした平均も)
    reports/speech_pilot2_summary.csv   相関・合格かどうか・確かめ
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, spearmanr
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[2]      # scripts/kokkai/ の2つ上 = プロジェクトのルート
sys.path.insert(0, str(ROOT))
from src.analysis.stats import N_BOOT, SEED, ci  # noqa: E402

LABELS_CSV = ROOT / "reports" / "speech_pilot2_labels.csv"
KEY = ROOT / "data" / "external" / "speech_pilot2" / "speech_pilot2_key.csv"
REPORTS = ROOT / "reports"

PARTIES = ["自民", "立憲", "維新", "公明", "国民", "共産"]
PERIODS = ["2025年1〜6月", "2025年7〜12月", "2026年1〜6月"]
LABELS = ["1", "-1", "0", "x"]
MIN_N = 10                   # 平均を出す、x 以外の最小の件数
PASS_R = 0.8                 # 合格の線(Pearson)
STOP_GROUPS = 9              # 平均を出せない組がこの数以上ならやめる
VALUE = {"1": 1.0, "-1": -1.0, "0": 0.0}


def nonx_mean(s):
    """x を除いた立場の平均(x 以外が無ければ NaN)"""
    v = s[s != "x"].map(VALUE)
    return v.mean() if len(v) else np.nan


def x_as_zero_mean(s):
    """x を 0 として数えた平均"""
    return s.map(lambda t: VALUE.get(t, 0.0)).mean()


def boot_means(h, c, rng):
    """組の発言を選び直し、本人と Claude の(x を除いた)平均を N_BOOT 回出す。同じ選び直しを両方に使う"""
    h, c = np.asarray(h), np.asarray(c)
    idx = rng.integers(0, len(h), size=(N_BOOT, len(h)))
    out = []
    for arr in (h, c):
        vals = np.where(arr == "x", np.nan, np.vectorize(lambda t: VALUE.get(t, np.nan))(arr))
        with warnings.catch_warnings():                     # 選び直した中に x 以外が無い回は NaN(その警告は出さない)
            warnings.simplefilter("ignore", category=RuntimeWarning)
            out.append(np.nanmean(vals[idx], axis=1))
    return out


def corr(a, b):
    """Pearson と Spearman(組が3つ未満なら出さない)"""
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 3:
        return np.nan, np.nan
    return round(pearsonr(a, b)[0], 3), round(spearmanr(a, b)[0], 3)


def main():
    lab = pd.read_csv(LABELS_CSV, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    key = pd.read_csv(KEY, dtype=str, keep_default_na=False, encoding="utf-8-sig")[["id", "party", "period"]]
    assert set(lab.id) == set(key.id) and len(lab) == len(key) == 267, "立場の表と key の id が合わない"
    assert lab.stance.isin(LABELS).all() and lab.llm_stance.isin(LABELS).all(), "決まりに無い立場がある"
    df = lab.merge(key, on="id")
    assert set(df.party) == set(PARTIES) and set(df.period) == set(PERIODS), "党か期間が決めたものと違う"

    # 党 × 期間ごとの表
    rng = np.random.default_rng(SEED)
    rows = []
    for p in PARTIES:
        for t in PERIODS:
            g = df[(df.party == p) & (df.period == t)]
            hb, cb = boot_means(g.stance, g.llm_stance, rng)
            n_h, n_c = int((g.stance != "x").sum()), int((g.llm_stance != "x").sum())
            ok = n_h >= MIN_N and n_c >= MIN_N
            lo_h, hi_h = ci(hb[~np.isnan(hb)]) if ok else (np.nan, np.nan)
            lo_c, hi_c = ci(cb[~np.isnan(cb)]) if ok else (np.nan, np.nan)
            rows.append({
                "party": p, "period": t, "n": len(g),
                "x率_本人": round((g.stance == "x").mean(), 3), "x率_Claude": round((g.llm_stance == "x").mean(), 3),
                "x以外_本人": n_h, "x以外_Claude": n_c, "平均を出す": ok,
                "平均_本人": round(nonx_mean(g.stance), 3) if ok else np.nan,
                "幅下_本人": float(lo_h), "幅上_本人": float(hi_h),
                "平均_Claude": round(nonx_mean(g.llm_stance), 3) if ok else np.nan,
                "幅下_Claude": float(lo_c), "幅上_Claude": float(hi_c),
                "x=0の平均_本人": round(x_as_zero_mean(g.stance), 3),
                "x=0の平均_Claude": round(x_as_zero_mean(g.llm_stance), 3),
            })
    grp = pd.DataFrame(rows)
    use = grp[grp["平均を出す"]]
    n_out = len(grp) - len(use)
    stop = n_out >= STOP_GROUPS

    # 主な比べ: 18組(平均を出せる組)の相関
    r, rho = corr(use["平均_本人"], use["平均_Claude"])
    passed = (not stop) and not np.isnan(r) and r >= PASS_R

    # 確かめ1: x を 0 として数えた平均(18組全部)
    r0, rho0 = corr(grp["x=0の平均_本人"], grp["x=0の平均_Claude"])

    # 確かめ2: 同じ党の中の並び(平均を出せる期間が2つ以上ある党だけ、党ごとの平均を引く)
    w = use.groupby("party").filter(lambda d: len(d) >= 2)
    wh = w["平均_本人"] - w.groupby("party")["平均_本人"].transform("mean")
    wc = w["平均_Claude"] - w.groupby("party")["平均_Claude"].transform("mean")
    rw, rhow = corr(wh, wc)

    # 確かめ3: 期間の間の動き(党ごとに、続く2つの期間の両方で平均を出せるとき)
    mv = []
    for p in PARTIES:
        d = use[use.party == p].set_index("period")
        for a, b in zip(PERIODS[:-1], PERIODS[1:]):
            if a in d.index and b in d.index:
                mv.append({"party": p, "動き": f"{a}→{b}",
                           "本人": d.loc[b, "平均_本人"] - d.loc[a, "平均_本人"],
                           "Claude": d.loc[b, "平均_Claude"] - d.loc[a, "平均_Claude"]})
    mv = pd.DataFrame(mv)
    rm, rhom = corr(mv["本人"], mv["Claude"]) if len(mv) else (np.nan, np.nan)
    sign = round((np.sign(mv["本人"]) == np.sign(mv["Claude"])).mean(), 3) if len(mv) else np.nan

    # 確かめ4: 発言1つずつの一致(4つの値)
    kappa = round(cohen_kappa_score(df.stance, df.llm_stance), 3)
    agree = round((df.stance == df.llm_stance).mean(), 3)

    summary = pd.DataFrame([
        {"項目": "平均を出せない組の数", "値": n_out, "メモ": f"{STOP_GROUPS}組以上ならやめる → " + ("当たる(やめる)" if stop else "当たらない")},
        {"項目": "主: 平均の相関 Pearson", "値": r, "メモ": f"{len(use)}組。合格の線 {PASS_R}"},
        {"項目": "主: 平均の相関 Spearman", "値": rho, "メモ": f"{len(use)}組"},
        {"項目": "合格", "値": passed, "メモ": "Pearson が線以上で、やめる決まりに当たらない"},
        {"項目": "確かめ: x を 0 とした平均の相関 Pearson", "値": r0, "メモ": f"{len(grp)}組。決め手にしない"},
        {"項目": "確かめ: x を 0 とした平均の相関 Spearman", "値": rho0, "メモ": f"{len(grp)}組"},
        {"項目": "確かめ: 同じ党の中の並び Pearson", "値": rw, "メモ": f"{len(w)}組(党ごとの平均を引く)"},
        {"項目": "確かめ: 期間の間の動きの相関 Pearson", "値": rm, "メモ": f"{len(mv)}個"},
        {"項目": "確かめ: 動きの向きが合う割合", "値": sign, "メモ": f"{len(mv)}個"},
        {"項目": "確かめ: 発言1つずつの κ(4つの値)", "値": kappa, "メモ": f"一致率 {agree}。決め手にしない"},
    ])

    REPORTS.mkdir(exist_ok=True)
    grp.to_csv(REPORTS / "speech_pilot2_groups.csv", index=False, encoding="utf-8-sig")
    summary.to_csv(REPORTS / "speech_pilot2_summary.csv", index=False, encoding="utf-8-sig")

    pd.set_option("display.width", 200)
    print(grp[["party", "period", "n", "x以外_本人", "x以外_Claude", "平均_本人", "幅下_本人", "幅上_本人",
               "平均_Claude", "幅下_Claude", "幅上_Claude"]].to_string(index=False))
    print()
    print(summary.to_string(index=False))
    if len(mv):
        print("\n期間の間の動き:")
        print(mv.round(3).to_string(index=False))
    print("\n本人(縦)× Claude(横)の件数:")
    print(pd.crosstab(df.stance, df.llm_stance).reindex(index=LABELS, columns=LABELS, fill_value=0).to_string())


if __name__ == "__main__":
    main()
