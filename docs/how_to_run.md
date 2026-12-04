# 動かし方とフォルダの構成

[README に戻る](../README.md)

## 動かし方

```
conda activate survey_on_party_systems      # Python 3.11
python scripts/manifesto/01_download.py
python scripts/manifesto/02_extract_text.py
python scripts/manifesto/03_ocr.py                     # Claude API を使う(料金がかかる)
python scripts/manifesto/04_segment_eval.py            # lines・rule だけ(無料)
python scripts/manifesto/04_segment_eval.py --methods lines rule claude   # Claude 版も(料金がかかる)
python scripts/manifesto/04_segment.py                 # 料金の見積もりだけ
python scripts/manifesto/04_segment.py --run           # 全ページを区切る(料金がかかる。答えは保存して使い回す)
python scripts/manifesto/05_stance.py --run --tag v2   # 調整用100行の判定と κ(料金がかかる)
python scripts/manifesto/05_stance.py --run --tag v2.1 --split test --final   # 試験用(最後に1回だけ)
python scripts/manifesto/06_stance_all.py              # 全行の料金の見積もりだけ
python scripts/manifesto/06_stance_all.py --run        # 全行を判定する(料金がかかる。答えは保存して使い回す)
python scripts/manifesto/07_party_position.py          # 党の位置の集計(無料)

python scripts/kokkai/01_fetch.py                      # 2025-01〜2026-07 の全部の発言を取る(無料)
python scripts/kokkai/02_preprocess.py                 # 分析用の発言データを作る
python scripts/kokkai/03_pilot_sample.py               # 1回目の試しの110件を選ぶ
python scripts/kokkai/04_pilot_label.py                # 1回目の試しの料金の見積もりだけ
python scripts/kokkai/04_pilot_label.py --run          # Claude で判定して κ を出す(料金がかかる。答えは保存して使い回す)
python scripts/kokkai/05_count_security.py             # 2009年からの件数と料金の見積もり(無料)
python scripts/kokkai/06_pilot2_sample.py              # 2回目の試しの267件を選ぶ(表があれば止まる)
python scripts/kokkai/07_fetch_security.py             # 2009〜2024年の安全保障の発言を取る(無料・時間がかかる)
python scripts/kokkai/08_pilot2_label.py               # 2回目の試しの料金の見積もりだけ
python scripts/kokkai/08_pilot2_label.py --run         # Claude で判定する(Batch API。料金がかかる。途中で止めても続きを待てる)
python scripts/kokkai/09_pilot2_score.py               # 2回目の試しの集計(無料)
python scripts/kokkai/10_bert_filter_check.py          # BERT で外せるかの確かめ(無料。初回にモデル約440MBをダウンロード)
```

Claude API を使う処理には、`.env` に `ANTHROPIC_API_KEY` が必要です(`.env` は Git に入れていません)。

## フォルダの構成

```
scripts/        処理の手順(データの種類ごとのフォルダ。フォルダの中は番号順に実行)
  kokkai/      国会会議録    01_fetch.py → 02_preprocess.py → 03_pilot_sample.py → 04_pilot_label.py
                             → 05_count_security.py → 06_pilot2_sample.py → 07_fetch_security.py
                             → 08_pilot2_label.py → 09_pilot2_score.py → 10_bert_filter_check.py
  manifesto/   公約          01_download.py → 02_extract_text.py → 03_ocr_eval.py → 03_ocr.py
                             → 04_segment_eval.py → 04_segment.py → 05_stance_sample.py → 05_stance.py
                             → 06_stance_all.py → 07_party_position.py → 08_party_axes.py
  utas/        政治家調査    01_positions.py → 02_axes.py(データは各自で入手。下の「データの出典」)
src/            scripts から使う部品(Claude の呼び方 llm/・公約のラベルの決まり manifesto/・調査の読み込み utas/・
                ブートストラップと補正 analysis/stats.py など)
notebooks/      調べたこと・診断の記録
data/external/  出典の一覧・人が作った正解・対応表(Git に入れる)
data/raw, data/interim, data/processed   取得したデータ・途中のデータ(Git に入れない)
reports/        評価の結果
```
