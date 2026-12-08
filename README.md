# 有権者イデオロギーと政党システムの共変動 —— 2025〜2026年 日本の連立再編を事例として

> **研究は進行中です。** このリポジトリは途中経過を公開しています。結果や方法は今後変わることがあります。

有権者のイデオロギーと政党システムがどう連動して変わるかを、2025〜26年の連立再編を事例に調べる個人研究です。2009年からの流れと比べて、今回の変化を位置づけます。

## この研究について

政党システム論にはいくつかの考え方があります。そのうち、ダウンズの空間競争モデル(Downs 1957)に代表される、政党を票や政権を得るために行動するものとみる考え方では、党は有権者のイデオロギーの分布に合わせて位置を取り、政党システムはその分布に合わせて形づくられると考えます。一方で、Zaller(1992)に代表されるように、有権者の考えは党などの政治エリートが発するメッセージに合わせて動く、という逆の向きの考え方もあります。

この研究は、2025〜26年の連立再編を事例に、党の位置の動き(国会会議録・政治家調査)と有権者の位置の動き(有権者調査)を測り、どちらの向きの説明がデータに合うかを、2009年からの流れの中で確かめます。

### 何が起きたか

2025年から2026年にかけて、日本の連立の枠組みと、与野党の対立の構図が大きく変わりました。

| 時期 | 出来事 |
|---|---|
| 2025年7月 | 参院選(**再編の前**) |
| 2025年10月 | 公明党が、26年続いた自民党との連立を離脱。自民党と日本維新の会が連立で合意し(維新は閣外協力)、高市内閣が発足 |
| 2026年1月 | 立憲民主党と公明党が合流し、「中道改革連合」を結成 |
| 2026年2月 | 衆院選(**再編の後**) |

### 問い

| 問い | 中身 | 主な材料 |
|---|---|---|
| **問い1(党)** | 再編前後の期間で、党の位置と政党システムの形(分極化・党どうしの距離・中道の位置)はどう変わったか。2009年からの流れの中で、その変化は大きいのか(2012年の政権交代・2017年の民進党の分裂などと比べる) | 東大谷口研・朝日調査(政治家調査) |
| **問い2(選挙の間)** | 選挙と選挙の間に、党の立場は**いつ**、どう動いたか | 国会会議録 × LLM |
| **問い3(連動)** | 有権者イデオロギーと政党システムは、どう連動しているか。党が有権者に合わせるのか、有権者が党についていくのか。考えが変わったのか、支持する党を乗り換えたのか | 東大谷口研・朝日調査(有権者調査)と、問い1・2の結果 |

- 問い3は、上の2つの向きを区別できるように書いています。ありうる形は、党が有権者に合わせる / 有権者が党についていく / 両方が外の出来事で同じように動く / 考えは変わらず支持する党を乗り換える / 一緒に動かない、のどれもです。
- 有権者の分析(問い3)は、党の位置と動きを測れるようになってから始めます。

## 研究の流れ

| 問い | 何で測るか | どう確かめるか | 今の状態 |
|---|---|---|---|
| 問い1(党) | 政治家調査(東大谷口研・朝日調査) | ― | 2025・2026年は集計済み(結果は報告書にまとめる)。2009〜2024年の質問と党の対応表はこれから |
| 問い2(選挙の間) | 国会会議録の発言に、Claude で立場を付けて党 × 期間ごとに平均する | 私が同じ発言に付けた立場と比べる(政治家調査の党の位置とも並べて見るが、正解としては使わない) | 試しを重ねている(下の「主な結果」)。2009〜2024年の発言の取得は完了 |
| 問い3(連動) | 有権者調査(東大谷口研・朝日調査)と、問い1・2の結果 | ― | 党の位置と動きを測れるようになってから始める |

- **選挙公約**(2025年参院選・2026年衆院選)は、テキストから党の立場を測る方法の確かめと、「公約・候補者・議員の発言」の3つの測り方の比べに使います。
- テキストから党の立場を測る方法は、人が付けた立場と調査データで確かめてから使います。最終的には、データ × 方法(LLM・Wordscores〈Laver ほか 2003〉・BERT)の組み合わせを比べることを目指しています。
- 東大谷口研・朝日調査のデータを使った結果は、利用条件に沿って報告書(PDF)にまとめ、この README には載せません。

## 主な結果

**問い1(党の位置と政党システムの形): 政治家調査で集計中**
- 2025・2026年の政治家調査は集計済みで、結果は報告書(PDF)にまとめます(利用条件のため、この README には載せません)。
- 選挙公約から測った党の立場では、再編の前後で党の立場が動いたとは言えませんでした。ただし、判断できる組が少なく、大きな動きでなければ見分けられません。

**問い2(選挙の間の党の動きと時期): まだ答えは出ていない。測り方を確かめている段階**
- 国会会議録の発言に Claude で立場を付ける測り方を、私が付けた立場と比べて確かめています。
- 1回目の試し(発言1つずつ)は不合格(κ 0.32)、2回目の試し(党 × 期間の平均)は、立場が読み取れない発言が約半分あり、平均を出せる組が足りずに止めました。3回目を、2009〜2024年の発言で準備しています。

**問い3(連動): まだ始めていない**
- 党の位置と動きを測れるようになってから始めます。

**その他の判明事項**
- Claude の立場の判定は、1つずつでは強くないが、党ごとにまとめると人の判定とよく合います(公約の試験用で、党 × 争点の平均の相関 0.82)。
- 会議録では、Claude と私が強める・抑えるの向きを取り違えた発言は0件で、食い違いのほとんどは「立場が読み取れるか」や「真ん中か」の境目でした。
- 詳しい記録: [docs/kokkai.md](docs/kokkai.md)(会議録)・[docs/manifesto.md](docs/manifesto.md)(公約)・[docs/history.md](docs/history.md)(研究の経過)

## 方法で気をつけていること

- **LLM の出力をそのまま信じない**: OCR・区切り・立場の判定のどれも、人が作った正解と比べてから使っています。
- **決め方を結果の前に決める**: 合格の線・やめる決まり・集計の決め方は、結果を見る前に決め、決まりどおりに止めています。
- **試し直しを全部書く**: 少しずつ方法を変えて試し続けると、たまたま通るものが出ます。試しを何回行い、それぞれ何を変えたか(結果を見たあとに決めたことを含む)を、すべて書いています。
- **付ける人に党を見せない**: 人が立場を付けるときは、党・話した人・日付を見えないようにしています。
- **黙って失敗しない**: Claude の答えが空のときや上限で打ち切られたときは、警告を出し、その答えを使い回しません。

## 主な限界

- **正解は私1人が付けた**: 公約・会議録とも、立場の正解は私1人が付けたので、人どうしの一致度は分かりません。
- **与党か野党かの影響**: 同じ党でも、与党のときと野党のときで話し方が変わります(Matsuo & Fukumoto 2025 など)。並べて出しますが、取り除くことはできません。
- **古い時代の読み違え**: 2025〜26年で確かめても、2009年ごろの言葉や争点を同じように読めるとは限りません。
- **立場が読み取れない発言が多い**: 安全保障の言葉を含む発言でも、約半分は立場が読み取れません。発言の少ない小さな党は、分析に入りにくくなります。
- 会議録・公約ごとの細かい限界は、それぞれの記録([docs/kokkai.md](docs/kokkai.md)・[docs/manifesto.md](docs/manifesto.md))に書いています。

## 先行研究との関係

- 立場を1つずつ判定して平均する測り方は、人の判定を平均した Benoit ほか(2016)と、それを LLM で行った Le Mens & Gallego(2025)の流れの1つです。方法そのものは新しくありません。
- 日本の国会の発言では、KOKKAI DOC(Kato & Cochrane 2025)が一番近い研究です。この研究は、発言1つずつの立場を人と比べて確かめること、政治家調査の党の位置とも並べて見ること(正解としては使わない)、与党か野党かを並べて出すことを足します。
- 詳しくは [docs/kokkai.md](docs/kokkai.md) の「先行研究と、この研究の位置づけ(詳しく)」

## 参考文献

- Benoit, K., Conway, D., Lauderdale, B. E., Laver, M., & Mikhaylov, S. (2016). Crowd-sourced Text Analysis: Reproducible and Agile Production of Political Data. *American Political Science Review*, 110(2), 278–295. https://doi.org/10.1017/S0003055416000058 (本文: https://repository.essex.ac.uk/22938/1/Crowd-sourced_text_anlaysis.pdf)
- Burnham, M. (2024). Stance detection: a practical guide to classifying political beliefs in text. *Political Science Research and Methods*. https://doi.org/10.1017/psrm.2024.35
- Downs, A. (1957). *An Economic Theory of Democracy*. New York: Harper and Brothers.
- Engström, G., Axelsson, S., Gars, J., Källman, S., & Lindahl, T. (2026). Speech-Based Measurement of Polarization Using Text-as-Data. Beijer Discussion Paper Series No. 285. Beijer Institute of Ecological Economics, The Royal Swedish Academy of Sciences. https://beijer.kva.se/wp-content/uploads/2026/03/Disc285_Engstrom-et-al_2026.pdf
- Halterman, A., & Keith, K. A. (2025). Codebook LLMs: Evaluating LLMs as Measurement Tools for Political Science Concepts. *Political Analysis*. https://doi.org/10.1017/pan.2025.10017 (本文: https://arxiv.org/abs/2407.10747)
- Kato, K., & Cochrane, C. (2025). KOKKAI DOC: An LLM-driven framework for scaling parliamentary representatives. arXiv:2505.07118. https://arxiv.org/abs/2505.07118
- Kato, K., Purnomo, A., Cochrane, C., & Saqur, R. (2024). L(u)PIN: LLM-based Political Ideology Nowcasting. arXiv:2405.07320. https://arxiv.org/abs/2405.07320
- Laver, M., Benoit, K., & Garry, J. (2003). Extracting Policy Positions from Political Texts Using Words as Data. *American Political Science Review*, 97(2), 311–331. https://doi.org/10.1017/S0003055403000698 (本文: https://kenbenoit.net/pdfs/WORDSCORESAPSR.pdf)
- Le Mens, G., & Gallego, A. (2025). Positioning Political Texts with Large Language Models by Asking and Averaging. *Political Analysis*, 33(3), 274–282. https://doi.org/10.1017/pan.2024.29
- Matsuo, A., & Fukumoto, K. (2025). Legislators' sentiment analysis supervised by legislators. *Political Science Research and Methods*. https://doi.org/10.1017/psrm.2025.10048
- Zaller, J. R. (1992). *The Nature and Origins of Mass Opinion*. Cambridge: Cambridge University Press.
- 尾崎慎太郎・横山大作 (2024). 国会議事録を使用した政党ごとのスタンス変遷の分析. 言語処理学会 第30回年次大会 発表論文集, 2487–2491. https://www.anlp.jp/proceedings/annual_meeting/2024/pdf_dir/D9-3.pdf

**使ったモデル**
- 東北大学 BERT: [`tohoku-nlp/bert-base-japanese-v3`](https://huggingface.co/tohoku-nlp/bert-base-japanese-v3)(会議録の埋め込みの診断)
- [`kkatodus/jp-speech-classifier`](https://huggingface.co/kkatodus/jp-speech-classifier)(Apache-2.0。意見の文がない発言を先に外せるかの確かめに使い、使わないと決めた)

## フォルダの構成と動かし方

```
scripts/kokkai/      国会会議録     scripts/manifesto/   選挙公約     scripts/utas/   政治家調査
src/                 scripts から使う部品
notebooks/           調べたこと・診断の記録
data/external/       出典の一覧・人が作った正解・対応表(Git に入れる)
reports/             評価の結果
```

フォルダとファイルの全部の一覧と役割は [docs/folders.md](docs/folders.md)、番号順の手順とコマンドは [docs/how_to_run.md](docs/how_to_run.md) にあります。Claude API を使う処理には、`.env` に `ANTHROPIC_API_KEY` が必要です(`.env` は Git に入れていません)。

## データの出典

- **選挙公約**: 各政党の公式サイトで公開されている PDF・Web ページ。URL と取得日は `data/external/manifesto_sources.csv` にあります。このリポジトリに含まれる公約の文章(`data/external/ocr_gt/`・`data/external/segment_gold/`・`data/external/segment_heldout/`・`data/external/stance_gold/`)は、方法の検証のための一部の引用で、著作権は各政党にあります。
- **国会会議録**: [国会会議録検索システム](https://kokkai.ndl.go.jp/) の API(2025年1月〜2026年7月の全部の発言と、2009年1月〜2024年12月の安全保障の言葉を含む発言)。
- **政治家調査**: 東大谷口研・朝日調査データを使用した([東京大学谷口研究室・朝日新聞社共同調査](https://www.masaki.j.u-tokyo.ac.jp/utas/utasindex.html))。学術目的に限って使っています。データ・コードブックは再配布できないので、このリポジトリには含めていません。`scripts/utas/` を動かすには、研究室のサイトから各自で入手して `data/raw/utas/` に置いてください。

## ライセンス

コード(`scripts/`・`src/`・`notebooks/`)は [MIT ライセンス](LICENSE) です。
公約の文章(`data/external/ocr_gt/`・`data/external/segment_gold/`・`data/external/segment_heldout/`・`data/external/stance_gold/`)と国会会議録の発言は、このライセンスに含まれません。

## AI の利用について

- 文字の読み取り(OCR)・政策の区切り・立場の判定には、Claude(Anthropic)を使っています。
- 立場の正解(会議録の1回目110件・2回目267件、公約の200行)は、私が付けました。Claude の答えは、付け終えたあとに見ています。正解の作り方の詳しい記録は [docs/kokkai.md](docs/kokkai.md)(会議録)・[docs/manifesto.md](docs/manifesto.md)(公約)にあります。
- コードの作成には Claude を補助として使い、内容を確認したうえで採用しています。
