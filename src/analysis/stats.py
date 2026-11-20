"""ブートストラップの幅・p 値・多重比較の補正(公約の集計と UTAS の集計の両方で使う)。

集計の決まり(プロジェクトの「D 段階の設計」と「UTAS の軸の設計」):
    - 95% の幅はブートストラップの 2.5% と 97.5% の点
    - p 値は、ブートストラップの差が 0 の向こう側に出た割合の2倍(1 を超えないように)
    - 比べる組が多いので、Benjamini–Hochberg 法で補正する
"""
import numpy as np

N_BOOT = 10_000      # ブートストラップの回数
MIN_N = 5            # 判断に使う最小の数(公約は行、UTAS は人。目安。README で 3・10 にした場合も見る)
ALPHA = 0.05
SEED = 0


def ci(x):
    """95% の幅(2.5% と 97.5% の点)"""
    lo, hi = np.percentile(x, [2.5, 97.5])
    return round(lo, 3), round(hi, 3)


def boot_p(diffs):
    """差の両側 p 値(ブートストラップの差が 0 の向こう側に出た割合 × 2)"""
    return min(1.0, 2 * min((diffs <= 0).mean(), (diffs >= 0).mean()))


def bh(p):
    """Benjamini–Hochberg 法で補正した p 値"""
    p = np.asarray(p, dtype=float)
    order = np.argsort(p)
    ranked = p[order] * len(p) / (np.arange(len(p)) + 1)
    adj = np.minimum.accumulate(ranked[::-1])[::-1]                   # 大きい順に、それより後ろの最小値をとる
    out = np.empty_like(adj)
    out[order] = np.minimum(adj, 1.0)
    return out
