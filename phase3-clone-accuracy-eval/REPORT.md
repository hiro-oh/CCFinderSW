# Phase 3 CCFinderSW tree-sitter 版クローン検出精度評価

調査日: 2026-07-02

## 1. 結論

同一の変異コード片、同一パラメータで通常版、ANTLR 版、tree-sitter 版を合計
2,400 回実行した。対象は C と Python の block/function、Type-1/Type-2 である。
正解集合は 800 組で、C は Svajlenko/Roy の公開 MutationInjectionFramework corpus の
変異済み片、Python は同じ10変異分類を CPython 3.10.12 の片へ移植した補助 corpus である。

| 言語 | 粒度 | Type | 正解数 | 通常 P/R | ANTLR P/R | tree-sitter P/R |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| C | block | 1 | 120 | 100.0 / 100.0 | 100.0 / 95.0 | 100.0 / 90.0 |
| C | block | 2 | 80 | 100.0 / 100.0 | 100.0 / 95.0 | 100.0 / 90.0 |
| C | function | 1 | 120 | 100.0 / 100.0 | 100.0 / 100.0 | 100.0 / 100.0 |
| C | function | 2 | 80 | 100.0 / 100.0 | 100.0 / 100.0 | 100.0 / 100.0 |
| Python | block | 1 | 120 | 100.0 / 98.3 | 100.0 / 100.0 | 100.0 / 93.3 |
| Python | block | 2 | 80 | 100.0 / 100.0 | 100.0 / 100.0 | 100.0 / 95.0 |
| Python | function | 1 | 120 | 100.0 / 91.7 | 100.0 / 95.0 | 100.0 / 91.7 |
| Python | function | 2 | 80 | 100.0 / 92.5 | 100.0 / 92.5 | 100.0 / 95.0 |

`P/R` は百分率である。Precision は正解片と重なる全候補を手作業確認した最終値である。
tree-sitter の C block は200回中20回が実行エラーで、これを未検出として Recall に含めた。
成功した180回だけの Recall は100%であるが、実利用時の精度を過大評価しないよう
end-to-end 値90%を主値とする。

tree-sitter は一律に高精度とはならなかった。

- C function は両 Type とも Precision/Recall 100%。
- Python function Type-2 は95.0%で、通常/ANTLRの92.5%より高い。
- C block は正常capture中の `"Failed to ..."` をCLIエラーと誤認して90%へ低下した。
- Python block は `@constant.builtin` をreservedに含めないことが `-tks 12` と
  組み合わさり、Recallが低下した。
- UTF-8 multibyte位置ずれを狙ったType-1 fixtureは、通常/ANTLRが検出し、
  tree-sitterだけが未検出だった。

Phase 2 の parser/query 単体結果は、end-to-end Precision/Recall を保証しない。
query出力の解釈、byte/Java index変換、capture重複、後段filterまで評価する必要がある。

## 2. 評価対象と正解集合

### 2.1 C

公開 [MutationInjectionFramework](https://github.com/jeffsvajlenko/MutationInjectionFramework)
commit `3af283c4d24848dbb7a38a63c2e13e302ebc24da` の次の corpus を使用した。

| corpus | archive SHA-256 | 元片 |
| --- | --- | ---: |
| `CBlocks_250x10` | `68757c28e622bc3579acf4b88f8edeb1a7ccd5733a18e0975b0b62b0a9d6ea0f` | 250 |
| `CFunctions_250x10` | `4a097ef6a598d989f4782833df0094a4cc1400479f5e3e9da09f1853b237f24d` | 250 |

固定seed `20260702` で各250片から20片を選び、各片の既生成Type-1 6種、
Type-2 4種を使った。粒度ごとに `20 × 10 = 200` 正解、C全体で400正解である。
TXLはこの環境に無かったが、変異生成は行っておらず、公開archive内の
`fragments/`、`mutantfragments/` とH2 DBのoperator対応を直接使った。

### 2.2 Python

公開frameworkはPythonをサポートしない。このため
[CPython v3.10.12](https://github.com/python/cpython/tree/v3.10.12)
commit `b4e48a444ea02921ce4b701fe165e6cfd4cf5845` の `Lib/` からblock/functionを抽出し、
同じ10分類を実装した。

| Type | operator | 変異 |
| ---: | --- | --- |
| 1 | `mCC_BT` | token間へのcomment追加 |
| 1 | `mCC_EOL` | 行末comment追加 |
| 1 | `mCF_A` | 改行追加 |
| 1 | `mCF_R` | 論理行中の改行除去 |
| 1 | `mCW_A` | 空白追加 |
| 1 | `mCW_R` | 空白除去 |
| 2 | `mSRI` | identifierの系統的rename |
| 2 | `mARI` | identifier 1出現のrename |
| 2 | `mRL_N` | number literal変更 |
| 2 | `mRL_S` | string literal変更 |

各粒度20片、各片10変異、Python全体で400正解である。変異位置は元片の中央70%へ
制限した。全Type-1はcomment/空白/改行を除いたPython token列が元片と完全一致し、
全Type-2はidentifier/number/stringを正規化したtoken列が完全一致することを生成時に
検証した。これは上村データセットではなく、本評価で作成した補助corpusである。

### 2.3 distractorと手作業確認

各実行directoryには `original`、`mutant` に加え、同じ言語・粒度の4片を
`distractor` として置いた。全候補のうちdistractorとのpairになった120件を手作業確認した。

- 60件: CPython distutilsの異なるMSVC compiler実装に存在する同一linker sequence。
  実在するType-2 cloneと判定した。
- 60件: `tokenize.py` の選択blockと、その内部から別に抽出されたblock。
  source rangeが包含関係にあり真のcloneだが、distractorの独立性という点では
  corpus構築上の制約である。

最終FPは0である。自動初期判定と手作業後の判定は
`manual-review.csv`、`manual-review-final.csv` に残した。

## 3. 実行条件と判定方法

全方式で次を共通にした。

~~~text
-t 50 -w 2 -tks 12 -ccfsw pair
~~~

- 最低clone長50 token、file間cloneのみ、最低token種類数12。
- 通常版は言語別option file、ANTLR版は `-antlr`、tree-sitter版は `-ts`。

上村らのVerilog評価はmodule/alwaysを50、if/caseを25とするが、本評価はC/Pythonの
block/functionでVerilogの4分類を持たないため全粒度50とした。`-tks 12` は先行評価と同じである。

Recallは、検出片がoriginalとmutantの各全範囲を15%の行tolerance内で包含すれば検出とした。
これは公開C corpusのDB設定に合わせた。CCFinderSW formatterが最終改行を `n+1` 行として
出す場合は実ファイル行数へclampした。実行失敗は未検出として分子0とした。

Precisionは正逆2方向の同一pairをdeduplicateし、originalまたはmutantと重なる検出pairを
候補としてsourceを手作業確認した。distractor同士だけのpairは分母に含めない。

## 4. 詳細結果

全36集計行は `results/summary-final.csv` にある。

### 4.1 C

| 粒度 | Type | 方式 | 成功/全実行 | Recall | 成功時Recall | Precision |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| block | 1 | 通常 | 120/120 | 100.0 | 100.0 | 100.0 |
| block | 1 | ANTLR | 120/120 | 95.0 | 95.0 | 100.0 |
| block | 1 | tree-sitter | 108/120 | 90.0 | 100.0 | 100.0 |
| block | 2 | 通常 | 80/80 | 100.0 | 100.0 | 100.0 |
| block | 2 | ANTLR | 80/80 | 95.0 | 95.0 | 100.0 |
| block | 2 | tree-sitter | 72/80 | 90.0 | 100.0 | 100.0 |
| function | 1 | 通常 | 120/120 | 100.0 | 100.0 | 100.0 |
| function | 1 | ANTLR | 120/120 | 100.0 | 100.0 | 100.0 |
| function | 1 | tree-sitter | 120/120 | 100.0 | 100.0 | 100.0 |
| function | 2 | 通常 | 80/80 | 100.0 | 100.0 | 100.0 |
| function | 2 | ANTLR | 80/80 | 100.0 | 100.0 | 100.0 |
| function | 2 | tree-sitter | 80/80 | 100.0 | 100.0 | 100.0 |

### 4.2 Python

| 粒度 | Type | 方式 | 成功/全実行 | Recall | Precision |
| --- | ---: | --- | ---: | ---: | ---: |
| block | 1 | 通常 | 120/120 | 98.3 | 100.0 |
| block | 1 | ANTLR | 120/120 | 100.0 | 100.0 |
| block | 1 | tree-sitter | 120/120 | 93.3 | 100.0 |
| block | 2 | 通常 | 80/80 | 100.0 | 100.0 |
| block | 2 | ANTLR | 80/80 | 100.0 | 100.0 |
| block | 2 | tree-sitter | 80/80 | 95.0 | 100.0 |
| function | 1 | 通常 | 120/120 | 91.7 | 100.0 |
| function | 1 | ANTLR | 120/120 | 95.0 | 100.0 |
| function | 1 | tree-sitter | 120/120 | 91.7 | 100.0 |
| function | 2 | 通常 | 80/80 | 92.5 | 100.0 |
| function | 2 | ANTLR | 80/80 | 92.5 | 100.0 |
| function | 2 | tree-sitter | 80/80 | 95.0 | 100.0 |

## 5. 未検出・実行失敗の原因

### 5.1 C block tree-sitter: capture文字列をエラーと誤認

20件の失敗は元片79と202に各10 operatorを適用したものだった。CLI exit codeは0で、
capture結果中のC stringは次を含んだ。

~~~text
"Failed to allocate temporary fifo memory.\n"
"Failed to disable supplies: %d\n"
~~~

`TreeSitterExtractor.runQueryCli()` は標準出力の任意の行に `"Error:"` または
`"Failed to"` が含まれると `queryError=true` にする。captureの `text:` 部分も同じ
標準出力なので、source stringをエラー文と誤認した。grammar/query失敗ではない。

### 5.2 C block ANTLR: preprocessor以降を失う

元片49の全10 operatorで検出範囲は41行中2–16行に止まり、全片を包含しなかった。
17行目は `#define WBD 0x781` である。ANTLR regex抽出版ではこの境界以降が同じ
最大cloneへ連結されず、Type-1/Type-2ともRecall 95%になった。

### 5.3 Python: TKSとcapture category

`python_block_013` は正規化token列が同一で118 tokenだった。通常/ANTLRは `True`、
`False` を別々のreserved tokenにし、token種類数は14だった。tree-sitter-python queryは
両者を `@constant.builtin` とするが、現行reserved prefixに含まれない。その結果
tree-sitterでは両者がidentifierへ正規化され、token種類数は12になった。

`-tks 12` ではtree-sitterだけ全10 operatorがfilterされた。`-tks 0` で再実行すると検出した。
`python_function_009` は3方式とも多様性が低く、全10 operatorがTKS filterで落ちた。

### 5.4 Python `mCF_R`

明示的な行継続 `\` を含む論理行から改行を除去すると、Pythonとしてのtoken列は同一でも、
通常/tree-sitter tokenizerでは `\` symbolの有無が差になる。差の前後はcloneになるが、
報告範囲が全片を包含しない例があった。ANTLR抽出版はこの差を吸収した。

### 5.5 Python string literal

`mRL_S` では通常/ANTLRが各2 functionを未検出、tree-sitterは共通TKS事例以外を
すべて検出した。`python_function_003` のANTLR結果は100行の片を複数cloneへ分断し、
どれも全片を包含しなかった。tree-sitterのstring rangeはこの事例を検出した。

## 6. Phase 2 既知限界のtargeted確認

主corpusはASCIIだけなので、独立fixtureを同じ `-t 50 -w 2 -tks 12` で確認した。

| fixture | 通常 | ANTLR | tree-sitter | 観測 |
| --- | ---: | ---: | ---: | --- |
| Python UTF-8 comment Type-1 | 検出 | 検出 | 未検出 | byte offsetをJava indexに使いcodeを過剰除去。 |
| C# interpolation重複capture | 検出 | 未検出 | 検出 | 6式中1式を1 stringにできず分割。残りでRecall維持。 |
| PHP heredoc重複capture | 検出 | 未検出 | 検出 | 5 heredocは各1 string。このfixtureでは悪影響なし。 |
| C# `@type.builtin` | 未検出 | 未検出 | 未検出 | TKS=12では全方式filter。 |

### 6.1 UTF-8

日本語commentを先頭に置いたmutantのtree-sitter `.ccfxprep` は `def calculate` ではなく
途中の `in values:` から始まった。予約語rangeもずれ、`average` が `r_average` になるなど
token分類が破損した。Type-1の実測FNである。

### 6.2 重複capture

C# queryは親 `interpolated_string_expression` と子 `interpolation_start` /
`interpolation_quote` をすべて `@string` にする。6式fixtureでは、うち1式で `$` だけが
`l_string` となり、quote/content/interpolationが通常tokenへ分裂した。

`TreeSitterRanges` は開始位置だけでsortした重複rangeに通常の二分探索を適用するため、
同じoffsetを含む親子rangeのどちらを返すか保証されない。このfixtureではRecallは残ったが、
短いfragmentではFNになり得る。PHP heredoc 5個では各1個の `l_string` になった。

### 6.3 `@type.builtin`

C#の `int` はqueryで `@type.builtin` だが現行reserved分類に含まれず、
tree-sitter `.ccfxprep` は `id|int`、通常版は `r_int` だった。

診断用にTKSを0へ下げると、`int` とuser-defined `Number` を交互に置いたpairは
tree-sitterだけが5個の順序なしcloneを検出し、通常/ANTLRは0だった。正規化衝突が
候補集合を変える証拠である。ただしType-2が型変更を許す定義もあるため、この5件を
FPとは断定しない。主パラメータでは全方式0件で、主Precision/Recallへの寄与はない。

## 7. 先行値との対比

[CCFinderSW APSEC 2017論文](https://sel.ist.osaka-u.ac.jp/lab-db/betuzuri/archive/1104/1104.pdf)
はType-1/Type-2とtoken正規化を説明し、166言語のcomment除去を評価するが、本評価と
同じclone Precision/Recall表は掲載しない。

2018年の
[CCFinderS/CCFinderSW修士論文](https://sel.ist.osaka-u.ac.jp/lab-db/Mthesis/archive/146/146.pdf)
はC++でCCFinderX出力pairの98.3%がCCFinderSWと一致し、VerilogでCCFinderSW
Precision 100%/Recall 99%、上村らの手法は99%/93%と報告する。

本評価は言語、正解集合、実行版が異なるため直接比較できず、参考値としてのみ扱う。
本評価のPrecision 100%も、大規模system全体の一般Precision 100%を意味しない。

## 8. ridecore/上村データセット

[ridecore source](https://github.com/ridecore/ridecore) は取得可能である。しかし、
上村らが作った992変異片、選択block、挿入位置、正解oracleはrepositoryにも
workspace/添付にも無かった。先行修士論文の謝辞もデータセットは上村氏から直接提供されたとする。

元sourceだけから再構成すると同一データセット比較にならず、現行productionのVerilog
tree-sitter queryも実質空である。Verilogの3方式Precision/Recallは取得不可とし、
数値を補完していない。

## 9. 実行環境

| 項目 | 値 |
| --- | --- |
| OS | Ubuntu 22.04系、Linux `6.8.0-124-generic` |
| CCFinderSW | `770c4714b0f285fe2885077ade17b0b629125ebf`、dirty worktree |
| JAR SHA-256 | `461d751ff386a621c804808edb324a2b5a97020ba899ffce5524ed8e741a6a52` |
| Java | OpenJDK `17.0.19` |
| Python | `3.10.12` |
| tree-sitter CLI/core | `0.26.8` |
| tree-sitter-c | `b780e47fc780ddc8da13afa35a3f4ed5c157823d` |
| tree-sitter-python | `26855eabccb19c6abf499fbc5b8dc7cc9ab8bc64` |
| C query SHA-256 | `3378d854dda695b2b282b9468247524ed4271ef74af691033d2e36883379409c` |
| Python query SHA-256 | `a6708f209381618e2b398972c8f1ccd892f0c064eab35a2a3f911c3e22e79a7e` |
| capture categories SHA-256 | `b1560d0a43d450afbb421bf4173edfcd5142df3d9221dd5f3137ffa8afa0e8c9` |

tree-sitter 0.26.8のparser build cache lockは並列process間で競合するため、各caseに
独立した `XDG_CACHE_HOME` を与えた。grammar/query/JARは同一で、CCFinderSWは変更していない。

## 10. 再現方法

~~~bash
git clone https://github.com/jeffsvajlenko/MutationInjectionFramework.git \
  /tmp/MutationInjectionFramework
git clone --depth 1 --branch v3.10.12 https://github.com/python/cpython.git \
  /tmp/cpython-3.10.12

python3 phase3-clone-accuracy-eval/scripts/materialize_corpus.py \
  --mif /tmp/MutationInjectionFramework \
  --cpython /tmp/cpython-3.10.12 \
  --output phase3-clone-accuracy-eval/datasets

python3 phase3-clone-accuracy-eval/scripts/run_eval.py \
  --repo . --root phase3-clone-accuracy-eval --workers 4
python3 phase3-clone-accuracy-eval/scripts/finalize_results.py
python3 phase3-clone-accuracy-eval/scripts/run_targeted.py
~~~

## 11. 成果物

- `manifest.csv` / `corpus-metadata.json`: 正解集合と由来。
- `datasets/`: C/Python fixture。
- `results/runs-final.csv`: 全2,400実行。
- `results/summary-final.csv`: 最終Precision/Recall表。
- `results/manual-review-final.csv`: 手作業判定。
- `results/raw/**/tree-sitter.failure.log`: 20件の実行失敗log。
- `targeted/` / `targeted-results/`: Phase 2限界fixtureと結果。
- `scripts/`: corpus生成、3方式実行、最終集計、targeted実行。

主要成果物SHA-256:

| file | SHA-256 |
| --- | --- |
| `manifest.csv` | `d744b3dde87b1757c1506fb060eba56083cbf9f25b44d0d5a0edb17e7a4a1a0c` |
| `results/runs-final.csv` | `6d44b97d221d4af8acfad4110479caed419350e4f936f37248d5b8e943593913` |
| `results/summary-final.csv` | `dfee31efb810b2fc052eb1dbe68a4122962b927c5f574c15b79b7689a0bd39ba` |
| `targeted-results/summary.csv` | `7c8f8e802a9a823454bf9c0b2d20f541f2796c1132adb0578e0926beeba9b485` |

## 12. 妥当性への脅威

1. Cは公開250片の各粒度20片を固定sampleした。公開framework全件ではない。
2. 本来の大規模systemへの注入でなく、original/mutantと4 distractorのmicro-benchmarkである。
3. Python corpusは今回の移植で、Svajlenkoまたは上村の公開データではない。
4. Precisionは正解片と重なる候補だけで、大規模systemの一般Precisionではない。
5. `-tks 12` は低多様性の真のcloneも除外する。
6. C block片は単独translation unitとして不完全な場合があり、公開frameworkの注入後parseと異なる。
7. 15% toleranceは公開C corpus設定で、上村らのstrict exact/contain判定そのものではない。
8. 取得できないridecore oracleとVerilog queryを推測で補わなかった。
