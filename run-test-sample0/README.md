# run-test-sample

このディレクトリは、`run-test-sample/grammer-list.md` のパーサ一覧のうち、tree-sitter パーサのリポジトリが `tree-sitter` または `tree-sitter-grammars` の GitHub Organization で管理されている言語について、ANTLR と tree-sitter のペア比較用スモークサンプルを格納します。

## 対象言語

| 言語キー | ソースリポジトリの管理元 | 拡張子 |
| --- | --- | --- |
| c | tree-sitter | c |
| cpp | tree-sitter | cpp |
| csharp | tree-sitter | cs |
| css3 | tree-sitter | css |
| ecmascript | tree-sitter | js |
| golang | tree-sitter | go |
| html | tree-sitter | html |
| java9 | tree-sitter | java |
| lua | tree-sitter-grammars | lua |
| objective-c | tree-sitter-grammars | m |
| php | tree-sitter | php |
| python3 | tree-sitter | py |
| scala | tree-sitter | scala |
| verilog | tree-sitter | v |
| xml | tree-sitter-grammars | xml |

元の一覧表の `cpp14`、`phplexer`、`verilog2001` は、このリポジトリで実行可能な言語キー `cpp`、`php`、`verilog` として実行しています。

## ディレクトリ構成

- `antlr/<lang>/`: ANTLR モードで使用するソースファイル。
- `tree-sitter/<lang>/`: tree-sitter モードで使用する、上記と同一のソースファイル。
- `results/antlr/`: ANTLR の `-ccfsw pair` および `-ccfsw set` の出力。
- `results/tree-sitter/`: tree-sitter の `-ccfsw pair` および `-ccfsw set` の出力。
- `logs/summary.tsv`: 各実行のステータスと実際に使用したコマンドライン。
- `logs/*.log`: 各実行の標準出力・標準エラー出力。

ANTLR と tree-sitter のソースディレクトリを意図的に分けているのは、それぞれの `.ccfxprepdir` の内容が互いに上書きされないようにするためです。

## コマンド

実行に用いたコマンドのパターンは以下の通りです。

```bash
java -jar CCFinderSW-1.0/lib/CCFinderSW-1.0.jar D -d run-test-sample/antlr/[lang] -l [lang] -antlr [ext] -ccfsw pair -o run-test-sample/results/antlr/[lang]_pair
java -jar CCFinderSW-1.0/lib/CCFinderSW-1.0.jar D -d run-test-sample/antlr/[lang] -l [lang] -antlr [ext] -ccfsw set -o run-test-sample/results/antlr/[lang]_set
java -jar CCFinderSW-1.0/lib/CCFinderSW-1.0.jar D -d run-test-sample/tree-sitter/[lang] -l [lang] -ts [ext] -ccfsw pair -o run-test-sample/results/tree-sitter/[lang]_pair
java -jar CCFinderSW-1.0/lib/CCFinderSW-1.0.jar D -d run-test-sample/tree-sitter/[lang] -l [lang] -ts [ext] -ccfsw set -o run-test-sample/results/tree-sitter/[lang]_set
```

実際に実行された具体的なコマンドは `logs/summary.tsv` に記録されています。

全コマンドを再実行するには:

```bash
JAR="CCFinderSW-1.0/lib/CCFinderSW-1.0.jar"
LANGS="c cpp csharp css3 ecmascript golang html java9 lua objective-c php python3 scala verilog xml"
ext_c=c
ext_cpp=cpp
ext_csharp=cs
ext_css3=css
ext_ecmascript=js
ext_golang=go
ext_html=html
ext_java9=java
ext_lua=lua
ext_objective_c=m
ext_php=php
ext_python3=py
ext_scala=scala
ext_verilog=v
ext_xml=xml

mkdir -p run-test-sample/logs run-test-sample/results/antlr run-test-sample/results/tree-sitter
: > run-test-sample/logs/summary.tsv

for lang in $LANGS; do
  var="ext_${lang//-/_}"
  ext="${!var}"
  for mode in antlr tree-sitter; do
    for format in pair set; do
      dir="run-test-sample/$mode/$lang"
      out="run-test-sample/results/$mode/${lang}_${format}"
      log="run-test-sample/logs/${mode}_${lang}_${format}.log"
      if [ "$mode" = antlr ]; then
        cmd=(java -jar "$JAR" D -d "$dir" -l "$lang" -antlr "$ext" -ccfsw "$format" -o "$out")
      else
        cmd=(java -jar "$JAR" D -d "$dir" -l "$lang" -ts "$ext" -ccfsw "$format" -o "$out")
      fi
      if "${cmd[@]}" > "$log" 2>&1; then
        status=OK
      else
        status=FAIL
      fi
      printf '%s\t%s\t%s\t%s\t%s\n' "$mode" "$lang" "$format" "$status" "${cmd[*]}" >> run-test-sample/logs/summary.tsv
    done
  done
done
```

## 結果

全 60 件の実行が `OK` で完了しました。

Verilog については、upstream の `tree-sitter-verilog` リポジトリが現状 `queries/highlights.scm` を同梱していないため、`treesitter-queries/verilog/ccfsw.scm` を使用しています。