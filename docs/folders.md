# フォルダとファイルの一覧

[README に戻る](../README.md)

このリポジトリにあるファイルを、今の主題から外れたものも含めて全部並べます。スクリプトごとに、何をするか・何を読んで何を書くか・今どう扱っているかを書きます。

**今の扱い**
- **使っている**: 今の問い(①②③)のために使っている
- **補助**: 中心ではないが、結果や確かめに使っている(主に選挙公約)
- **記録**: 今は使っていない。これまでの経過として残している(経過は [`docs/history.md`](history.md))
- **これから**: 場所だけ作ってあり、中身はまだない

動かすときのコマンドは [`docs/how_to_run.md`](how_to_run.md) にあります。

## 全体

```
README.md        研究の説明
LICENSE          ライセンス
docs/            くわしい記録
scripts/         処理の手順。データの種類ごとのフォルダに分け、中は番号順に動かす
  kokkai/        国会会議録
  manifesto/     選挙公約
  utas/          東大谷口研・朝日調査(政治家調査)
src/             scripts から使う部品
notebooks/       下調べと診断の記録(BERT のころのもの)
data/
  external/      出典の一覧・自分で作った正解・対応表        ← Git に入れる
  raw/           取得したそのままのデータ                    ← Git に入れない
  interim/       途中のデータ(Claude の答えそのものなど)   ← Git に入れない
  processed/     分析に使う形にしたデータ                    ← Git に入れない
  embeddings/    BERT のベクトル                              ← Git に入れない
reports/         評価と集計の結果(表)
outputs/         図
.env             Claude API のキー                            ← Git に入れない
```

`data/raw` などを Git に入れないのは、量が多いことと、調査データの利用条件のためです。どれもスクリプトを動かせば作り直せます(調査データは各自で入手)。

## docs/ (くわしい記録)

| ファイル | 中身 | 今の扱い |
|---|---|---|
| `history.md` | 研究の経過。方法が変わった理由と、うまくいかなかったこと | 使っている |
| `kokkai.md` | 国会会議録の作業の記録。BERT の診断・試し1〜3・BERT で外せるかの確かめ・件数と料金・先行研究 | 使っている |
| `manifesto.md` | 選挙公約の作業の記録。OCR(A)・区切り(B)・立場の判定(C)・党の位置(D) | 補助 |
| `how_to_run.md` | 動かし方(コマンドの順番) | 使っている |
| `folders.md` | このファイル | 使っている |

## scripts/kokkai/ (国会会議録)

**流れ**

```
01_fetch → data/raw/kokkai/ → 02_preprocess → data/processed/speeches.parquet
    ├→ 03_pilot_sample → 04_pilot_label                       (1回目の試し)
    ├→ 05_count_security                                      (2009年からの件数と料金)
    └→ 06_pilot2_sample → 08_pilot2_label → 09_pilot2_score   (2回目の試し)
                                          └→ 10_bert_filter_check
07_fetch_security → data/raw/kokkai_security/                 (3回目の試しと本番で使う)
```

| ファイル | 何をするか | 読むもの → 書くもの | 今の扱い |
|---|---|---|---|
| `01_fetch.py` | 国会会議録 API から、2025年1月〜2026年7月の全部の発言(約8.8万件)を月ごとに取る。料金はかからない | API → `data/raw/kokkai/` | 使っている |
| `02_preprocess.py` | 分析に使う発言をしぼり(議員でない人を除くなど)、会派から党を付け、党名や人の名前を伏せる | `data/raw/kokkai/`・`data/external/` の対応表 → `data/processed/speeches.parquet` | 使っている |
| `03_pilot_sample.py` | 1回目の試し: 安全保障の言葉が3回以上出る300〜1,200字の発言を、党ごとに10件ずつ選ぶ(110件)。付ける人には党を見せない | `speeches.parquet` → `data/external/speech_pilot/` の表 | 記録(1回目の試し) |
| `04_pilot_label.py` | 1回目の試し: 同じ110件を Claude で判定し、自分の立場と比べて κ を出す。基準は 0.44 | 自分の立場の表 → `reports/speech_pilot_labels.csv`・`speech_pilot_kappa.csv` | 記録(1回目の試し) |
| `05_count_security.py` | 2009年からの安全保障の発言が何件あるかを、API の件数だけで見積もり、全部を Claude で判定したときの料金を出す | API・`speeches.parquet` → `reports/kokkai_security_counts.csv` | 使っている |
| `06_pilot2_sample.py` | 2回目の試し: 6党 × 3期間 × 15件を選ぶ(267件)。1回目の発言は使わない | `speeches.parquet` → `data/external/speech_pilot2/` の表 | 記録(2回目の試し) |
| `07_fetch_security.py` | 2009〜2024年の、安全保障の言葉を含む発言だけを月ごとに取る(約10万件。数時間かかる) | API → `data/raw/kokkai_security/` | 使っている |
| `08_pilot2_label.py` | 2回目の試し: 同じ267件を Claude で判定する。Batch API でまとめて送り、料金を半分にする | 自分の立場の表 → `reports/speech_pilot2_labels.csv` | 記録(2回目の試し) |
| `09_pilot2_score.py` | 2回目の試し: 党 × 期間ごとに平均し、自分と Claude の相関で合格かを決める。やめる決まりも確かめる | `speech_pilot2_labels.csv`・答え合わせの表 → `reports/speech_pilot2_groups.csv`・`speech_pilot2_summary.csv` | 記録(2回目の試し) |
| `10_bert_filter_check.py` | 立場が読み取れない発言を、BERT(KOKKAI DOC の分類器)で先に外せるかを、2回目の267件で確かめる | 2回目の表 → `reports/bert_filter_check.csv`・`bert_filter_speeches.csv` | 記録(使わないと決めた) |

## scripts/manifesto/ (選挙公約)

**流れ**

```
01_download → 02_extract_text → 03_ocr_eval(方法を比べる)→ 03_ocr
  → 04_segment_eval(方法を比べる)→ 04_segment
  → 05_stance_sample(正解を付ける行を選ぶ)→ 05_stance(正解と比べる)→ 06_stance_all
  → 07_party_position
```

| ファイル | 何をするか | 読むもの → 書くもの | 今の扱い |
|---|---|---|---|
| `01_download.py` | 2025年参院選・2026年衆院選の全党の公約を集める | `data/external/manifesto_sources.csv` → `data/raw/manifestos/` | 補助 |
| `02_extract_text.py` | PDF・HTML から本文を取り出し、ヘッダーやページ番号を除く。画像だけのページに印を付ける | `data/raw/manifestos/` → `data/interim/manifestos/pages.parquet`・`reports/manifesto_inventory.csv` | 補助 |
| `03_ocr_eval.py` | OCR の方法(Tesseract と Claude)を、自分で打ち込んだ正解と比べ、文字の間違い率を出す | `data/external/ocr_gt/` → `reports/ocr_eval.csv` | 補助 |
| `03_ocr.py` | 画像だけのページを、比べて一番よかった Claude で文字にする | `pages.parquet` → `pages_ocr.parquet`・`reports/ocr_tiles.csv` | 補助 |
| `diag_ocr_tile.py` | OCR の返事が空だった画像の原因を調べる(点検用。結果は変えない) | 画像1枚 → 画面 | 記録 |
| `04_segment_eval.py` | 本文を「1行 = 1政策」に区切る方法(何もしない・自作のルール・Claude)を、正解と比べる | `data/external/segment_gold/` → `reports/segment_eval.csv` | 補助 |
| `04_segment.py` | 全ページを、比べて一番よかった Claude で政策ごとに区切る | `pages_ocr.parquet` → `policies.parquet`・`reports/segment_check.csv` | 補助 |
| `05_stance_sample.py` | 立場の正解を付ける200行を乱数で選び、調整用と試験用に分ける(もう動かさない) | `policies.parquet` → `data/external/stance_gold/` | 記録(動かさない) |
| `05_stance.py` | Claude に立場を判定させ、自分の正解と比べて κ を出す。試験用は最後に1回だけ使う | `stance_gold/`・`codebook.md` → `reports/stance_gold_*.csv`・`stance_kappa.csv` | 補助 |
| `06_stance_all.py` | 全部の行(4,083行)の立場を Claude で判定する | `policies.parquet` → `data/processed/policies_stance.parquet` | 補助 |
| `07_party_position.py` | 党 × 選挙 × 争点の立場の平均と、再編の前後の変化を出す | `policies_stance.parquet` → `reports/party_position.csv` ほか | 補助 |

## scripts/utas/ (東大谷口研・朝日調査)

| ファイル | 何をするか | 読むもの → 書くもの | 今の扱い |
|---|---|---|---|
| `01_positions.py` | 政治家調査から、党 × 選挙 × 質問・争点の位置と、2025 → 2026 の動きを出す | `data/raw/utas/`(各自で入手)→ `data/processed/utas/`(利用条件のため Git に入れない) | 使っている |

## src/ (scripts から使う部品)

| フォルダ・ファイル | 中身 | 使うところ | 今の扱い |
|---|---|---|---|
| `collect/kokkai.py` | 国会会議録 API に問い合わせて発言を取る | kokkai/01・05・07 | 使っている |
| `preprocess/filters.py` | 使わない発言を除き、党名・会派名・人の名前を伏せる | kokkai/02 | 使っている |
| `preprocess/members.py` | 会議録の見出しから、議員の「氏名 → 名字」の表を作る(名前を伏せるため) | kokkai/02(filters.py を通して) | 使っている |
| `llm/client.py` | Claude を呼ぶ共通の関数(料金の記録、答えが空だったときの扱いなど) | manifesto/04〜06、kokkai/04・08 | 使っている |
| `analysis/stats.py` | ブートストラップの幅・p 値・多重比較の補正 | manifesto/07・utas/01・kokkai/09 | 使っている |
| `utas/survey.py` | 政治家調査を読み、答えの向きをそろえる | utas/01 | 使っている |
| `manifesto/labels.py` | 公約の立場のラベルの決まりと、集計の前の印(目次のページ・同じ文など) | manifesto/05〜07 | 補助 |
| `analysis/keywords.py` | 党ごとに特徴的な語を出す(Fightin' Words) | notebooks/02 | 記録 |
| `embed/chunk.py` | 発言を BERT に入れられる長さに分ける・文に分ける | notebooks/03・04、kokkai/10 | 記録 |
| `scaling/` | 文書全体から党の位置を測る方法(Wordscores など)を置く場所 | ― | これから |
| `voters/` | 有権者の分析(問い③)を置く場所 | ― | これから |

## notebooks/ (下調べと診断。BERT のころの記録)

| ファイル | 何を確かめたか | 分かったこと | 今の扱い |
|---|---|---|---|
| `01_check_api_response.ipynb` | 国会会議録 API がどんな項目を返すか | 会派の名前は同じ議員でも時期で変わるので、会派から党を決める対応表を作ることにした | 記録 |
| `02_explore_groups.ipynb` | 前処理のあと、党を見分ける手がかり(党名・名前など)が本文に残っていないか | 党名・会派名・名字はほぼ残っていなかった。文末の話し方のちがいは残る | 記録 |
| `03_check_tokens.ipynb` | 発言が BERT の上限(512トークン)に収まるか、どう分けるか | 約16%が上限を超えるので、文の切れ目で分けてから入れる | 記録 |
| `04_embed_bert_colab.ipynb` | 全発言を日本語 BERT でベクトルにする(Google Colab の GPU で実行) | ― | 記録 |
| `05_diagnose_embeddings.ipynb` | ベクトルから立場を取り出せるか | いちばん大きなちがいは「話し方のかたさ」と話題で、立場ではなかった | 記録 |
| `06_seed_axis_test.ipynb` | 立場を表す文を手がかりに、立場の軸を作れるか | 立場は安定して取れなかった | 記録 |

## data/external/ (出典の一覧・正解・対応表)

| ファイル・フォルダ | 中身 | 今の扱い |
|---|---|---|
| `group_party_map.csv` | 会派 → 党の対応(2025〜26年) | 使っている |
| `speaker_party_override.csv` | 合同会派にいた議員の、本当の党 | 使っている |
| `speaker_exclude.csv` | 議員でない話し手(公述人など)。分析から除く | 使っている |
| `member_names.csv` | 議員の名字の一覧(名前を伏せるため) | 使っている |
| `speech_pilot/` | 会議録の1回目の試しの表・答え合わせの表・自分で付けた立場 | 記録 |
| `speech_pilot2/` | 会議録の2回目の試しの表・答え合わせの表・自分で付けた立場 | 記録 |
| `utas_items.csv` | 政治家調査の質問と争点の対応 | 使っている |
| `utas_party_codes.csv` | 政治家調査の党の番号と党名の対応 | 使っている |
| `manifesto_sources.csv` | 公約の出典(URL・保存先)の一覧 | 補助 |
| `codebook.md` | 公約の立場の決まり(争点・立場の付け方・集計の決まり) | 補助 |
| `ocr_eval_pages.csv`・`ocr_gt/` | OCR を比べるページと、手で打ち込んだ正解 | 補助 |
| `segment_gold/`・`segment_heldout/` | 区切りの正解(比べる用と、採点に使っていない確かめ用) | 補助 |
| `segment_skip_pages.csv`・`segment_toc_pages.csv` | 政策がないページ・目次のページ | 補助 |
| `stance_gold/` | 公約の立場の正解(200行)と答え合わせの表 | 補助 |

## reports/ (結果の表)

| ファイル | 中身 | 作るスクリプト | 今の扱い |
|---|---|---|---|
| `kokkai_security_counts.csv` | 2009年からの年ごとの安全保障の発言の件数と見積もり | kokkai/05 | 使っている |
| `speech_pilot_labels.csv`・`speech_pilot_kappa.csv` | 会議録の1回目の試しの判定と κ | kokkai/04 | 記録 |
| `speech_pilot2_labels.csv` | 会議録の2回目の試しの判定(自分と Claude) | kokkai/08 | 記録 |
| `speech_pilot2_groups.csv`・`speech_pilot2_summary.csv` | 2回目の試しの党 × 期間の平均と、相関などのまとめ | kokkai/09 | 記録 |
| `bert_filter_check.csv`・`bert_filter_speeches.csv` | BERT で外せるかの確かめ | kokkai/10 | 記録 |
| `manifesto_inventory.csv` | 集めた公約の一覧(ページ数・文字数) | manifesto/02 | 補助 |
| `ocr_eval.csv`・`ocr_tiles.csv` | OCR の方法の比べと、本番の記録 | manifesto/03 | 補助 |
| `segment_eval.csv`・`segment_check.csv` | 区切りの方法の比べと、本番の点検表 | manifesto/04 | 補助 |
| `stance_gold_*.csv`・`stance_kappa.csv` | 公約の立場の判定と κ(プロンプトの版ごと) | manifesto/05 | 補助 |
| `party_position.csv`・`party_movement.csv`・`chudo_compare.csv` | 公約から出した党の位置・再編の前後の変化・中道改革連合との比べ | manifesto/07 | 補助 |
| `topic_share.csv`・`topic_share_change.csv` | 公約の話題の量と、その変化 | manifesto/07 | 補助 |

## outputs/ (図)

| ファイル | 中身 | 今の扱い |
|---|---|---|
| `pca_parties.png`・`pca_parties_min100.png` | 会議録の BERT ベクトルを主成分分析し、党ごとに並べた図 | 記録 |
| `pc1_monthly_relative_shu.png` | 第1主成分の月ごとの動き(衆議院) | 記録 |
