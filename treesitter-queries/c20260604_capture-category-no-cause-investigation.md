# capture-category-report.md の `no` 原因調査

調査日: 2026-06-04

## 調査対象と前提

本調査は `treesitter-queries/capture-category-report.md` の `comment`, `string`, `reserved` 欄で `no` になっている項目を対象にした。

前提として、現在の `capture-category-report.md` は各 repository 配下の `highlight*.scm` を静的に走査し、`treesitter-queries/capture-categories.json` の分類規則に合う capture 名が存在するかを見ている。分類規則は以下である。

- `comment`: `@comment` および `@comment.*`
- `string`: `@string`, `@string.*`, `@character`, `@character.*`
- `reserved`: `@keyword`, `@keyword.*`, `@reserved`, `@reserved.*`, `@reserve`, `@reserve.*`

この静的走査は「query ファイル内に capture 名が書かれているか」を調べるものであり、実際に tree-sitter を実行したときに対象ノードが capture されるか、また CCFinderSW の tree-sitter モードで範囲として使えるかまでは保証しない。

特に重要な点として、現在の CCFinderSW 実装は `treesitter-config.json` の `query` に書かれた 1 ファイルだけを `tree-sitter query` に渡す。`TreeSitterExtractor` は `tree-sitter query -p <grammarDir> <queryFile> <file> --captures` を実行しているため、grammar repository の `tree-sitter.json` に複数の highlight query が定義されていても自動では読み込まれない。

関連箇所:

- `src/main/java/treesitter/TreeSitterExtractor.java:57`
- `treesitter-config.json:7`
- `treesitter-config.json:57`

## 全体結論

`no` の原因は大きく 4 種類に分かれる。

1. 公式 tree-sitter の実行構成では基底言語の query を合成するが、静的レポートまたは現行 CCFinderSW がそれを見ていないもの: `tree-sitter-cpp`, `tree-sitter-typescript`
2. upstream に `queries/highlights.scm` が存在しないもの: `tree-sitter-fluent`, `tree-sitter-ql-dbscheme`, `tree-sitter-razor`, `tree-sitter-swift`, `tree-sitter-tsq`, `tree-sitter-verilog`
3. 言語または grammar の性質上、該当カテゴリを標準 highlight capture として持たないもの: `tree-sitter-html`, `tree-sitter-json`, `tree-sitter-regex`, `tree-sitter-toml`, `tree-sitter-jsdoc`, `tree-sitter-embedded-template`
4. grammar には近い構文があるが、公式 query が分類していない、または node 設計上そのままでは分類しにくいもの: `tree-sitter-agda`

また、`tree-sitter-graph` は名前が `tree-sitter-*` だが grammar repository ではなく、tree-sitter の parse 結果から graph を構築する Rust ライブラリである。`grammar.js`, `tree-sitter.json`, `queries/` が存在しないため、今回の「言語 grammar」一覧からは除外するのが妥当である。

## repository 別の原因

| repository | `no` の項目 | 原因 | 現行 CCFinderSW への影響 | 対応方針 |
| --- | --- | --- | --- | --- |
| `tree-sitter-agda` | `string` | `grammar.js` には `string` rule があるが、実際の `literal` は匿名の `/\".*\"/` 相当の regex も使っており、`node-types.json` には `string` node が出ていない。`queries/highlights.scm` も integer は `@constant` にするが string を `@string` にしていない。 | Agda の文字列範囲は取得できない。コメントと keyword は取得可能。 | 実際の parse 木を確認したうえで、`(literal) @string` に `#match?` で `^"` を付けるなど、文字列だけを捕捉する custom query が必要。 |
| `tree-sitter-cpp` | `comment` | `tree-sitter-cpp/queries/highlights.scm` 自体には `@comment` がない。一方で公式 `tree-sitter.json` は `node_modules/tree-sitter-c/queries/highlights.scm` と C++ の query を順に読み込む設定で、C 側 query には `(comment) @comment` がある。 | 公式構成どおりに query を合成すれば comment は取得できる。しかし現行 CCFinderSW は C++ query 1 ファイルだけを読むため、現在の設定では C++ comment は取得できない。 | `treesitter-config.json` の `query` を配列対応にする、または C + C++ の query を結合した custom query を使う。 |
| `tree-sitter-embedded-template` | `string` | grammar は ERB/EJS 風の directive 境界を扱う薄い grammar で、directive 内の host language code は `code` として不透明に扱われる。文字列 literal node はない。 | template comment `<%# ... %>` と directive 境界 keyword は取れるが、directive 内 Ruby/JS 文字列は取れない。 | 文字列取得には injection または host language parser との二段解析が必要。embedded-template 単体で `string` を期待しない。 |
| `tree-sitter-fluent` | `comment`, `string`, `reserved` | upstream に highlight query がない。grammar には `comment: /#.*/` がある。Fluent の message value は自然言語テキストであり、通常の programming language の string literal とは意味が異なる。予約語らしい固定語も少ない。 | 現行 CCFinderSW では 3 種類すべて取得できない。 | comment は custom query で取得可能。message text を string とみなすかは CCFinderSW の目的に合わせて慎重に決める。 |
| `tree-sitter-graph` | `comment`, `string`, `reserved` | grammar repo ではない。README では tree-sitter の parse 結果から graph を構築する DSL/ライブラリと説明され、VS Code 拡張は TextMate grammar を使っている。 | tree-sitter grammar として実行できない。 | 対象リストから除外する。 |
| `tree-sitter-html` | `reserved` | HTML query は tag を `@tag`, attribute を `@attribute`, attribute value を `@string`, comment を `@comment` にする。HTML には C/Java のような予約語概念がなく、`@keyword` は使われていない。 | comment/string は取得できる。reserved は取得されないが、これは自然な結果。 | CCFinderSW 上で tag 名を予約語的に扱いたい場合のみ、`@tag` を reserved に分類するか custom query を用意する。 |
| `tree-sitter-jsdoc` | `comment`, `string` | JSDoc grammar は JavaScript の comment 内部を parse するための grammar で、外側の comment token は host の JavaScript grammar が扱う。query は JSDoc tag を `@keyword`, type を `@type` にするだけである。 | standalone JSDoc としては comment/string は取れない。JavaScript の injection として使う場合、外側 comment は JavaScript 側 `@comment` で取れる。 | JSDoc 単体を CCFinderSW 対象言語にする必要性は低い。使うなら host JavaScript 側との役割分担を明記する。 |
| `tree-sitter-json` | `reserved` | JSON query は string, comment, number, boolean/null を扱うが、`true`, `false`, `null` は `@constant.builtin` であり `@keyword` ではない。JSON に予約語集合はほぼない。 | comment/string は取得できる。reserved は取得されない。 | boolean/null を予約語扱いしたいなら `constant.builtin` を reserved に含める。ただし他言語の定数まで巻き込むため、言語別 override が望ましい。 |
| `tree-sitter-ql-dbscheme` | `comment`, `string`, `reserved` | upstream に highlight query がない。grammar には `line_comment`, `block_comment`, `qldoc` があり、`case`, `of`, `key`, `ref`, `unique`, `int`, `float`, `boolean`, `date`, `varchar`, `string` など固定語もある。ただし `string` は文字列 literal ではなく型名 token である。 | 現行 CCFinderSW では 3 種類すべて取得できない。 | custom query で comment と reserved は取得可能。`string` は文字列 literal としては N/A と扱うのが妥当。 |
| `tree-sitter-razor` | `comment`, `string`, `reserved` | upstream に highlight query がない。grammar は WIP 的で、`string` rule と `@if`, `@while`, `var` 相当はあるが、comment rule はない。HTML comment や Razor comment も明示されていない。 | 現行 CCFinderSW では 3 種類すべて取得できない。grammar 自体の網羅性にも注意が必要。 | string/reserved は custom query で一部可能。comment は grammar 拡張または別 grammar が必要。 |
| `tree-sitter-regex` | `comment`, `reserved` | regex grammar には comment を extras として扱う規則がない。正規表現は通常の予約語を持たず、query も pattern character を `@string`、escape/operator などを別 capture にする。 | string 相当は取得できる。comment/reserved は取得されないが自然な結果。 | N/A として扱う。言語仕様上コメント付き regex モードなどを対象にするなら別途仕様を限定する必要がある。 |
| `tree-sitter-swift` | `comment`, `string`, `reserved` | upstream に highlight query がない。grammar には `comment`, `static_string_literal` の `string` alias、`true`/`false`, `nil`, `if`, `class` など多数の固定 token がある。 | 現行 CCFinderSW では 3 種類すべて取得できない。 | custom query 作成で 3 種類とも取得可能な見込み。 |
| `tree-sitter-toml` | `reserved` | TOML query は comment/string を持ち、boolean は `@constant.builtin` にしている。TOML には予約語らしい構文がほぼない。 | comment/string は取得できる。reserved は取得されないが自然な結果。 | boolean を reserved にしたい場合は JSON と同様、言語別分類で `constant.builtin` を扱う。 |
| `tree-sitter-tsq` | `comment`, `string`, `reserved` | upstream に highlight query がない。grammar には `comment: ;...`, `string`, `capture`, `predicate_name` がある。tree-sitter query language としては predicate/capture をどう分類するか設計判断が必要。 | 現行 CCFinderSW では 3 種類すべて取得できない。 | comment/string は custom query で取得可能。reserved は `predicate_name` や structural tokens を予約語扱いするかを定義する。 |
| `tree-sitter-typescript` | `comment`, `string` | `tree-sitter-typescript/queries/highlights.scm` は TypeScript 固有の型や keyword だけを扱う。公式 `tree-sitter.json` は JavaScript の `highlights.scm` も併用するため、公式構成では comment/string/keyword が揃う。 | 公式構成どおりに query を合成すれば comment/string は取得できる。しかし現行 CCFinderSW は TypeScript query 1 ファイルだけを読むため、現在の設定では comment/string は取得できない。 | C++ と同様、query 配列対応または JavaScript + TypeScript の結合 query が必要。 |
| `tree-sitter-verilog` | `comment`, `string`, `reserved` | upstream `tree-sitter.json` に highlights 設定がなく、`queries/highlights.scm` もない。grammar には C 系 comment、`string_literal`、SystemVerilog の多数の固定 keyword がある。現在の CCFinderSW 設定は `treesitter-queries/verilog/ccfsw.scm` を指すが、この file は smoke-run 用コメントだけで実 query がない。 | 現行 CCFinderSW では 3 種類すべて取得できない。 | custom `ccfsw.scm` を作れば 3 種類とも取得可能な見込み。予約語 query は grammar の固定 token が多いため、段階的に作るべき。 |

## C++ の特殊例の確認

調査結果として、C++ の特殊例は「公式 tree-sitter の構成としては正しい」が、「現行 CCFinderSW ではまだ利用できていない」と整理するのが正確である。

根拠:

- `tree-sitter-cpp/tree-sitter.json` の `highlights` は `node_modules/tree-sitter-c/queries/highlights.scm` と `queries/highlights.scm` の 2 ファイルを指定している。
- `tree-sitter-cpp/package.json` は `tree-sitter-c` に依存している。
- `tree-sitter-c/queries/highlights.scm` には `(comment) @comment` がある。
- 実際に C++ grammar に対して C query を実行すると `@comment` が得られる。例: `tree-sitter-cpp/examples/marker-index.h` に対し、C query で `// MARKER_INDEX_H_` が `@comment` として capture された。

一方で、現行 CCFinderSW は以下の制約を持つ。

- `treesitter-config.json` の `cpp` は `treesitter-grammars/tree-sitter-cpp/queries/highlights.scm` だけを指す。
- `TreeSitterExtractor` は単一の `queryFile` だけを `tree-sitter query` に渡す。
- したがって、公式 `tree-sitter.json` の `highlights` 配列は CCFinderSW 実行時には参照されない。

結論:

- 公式 tree-sitter highlight 構成: C++ comment は取得可能。
- 現行 CCFinderSW 構成: C++ comment は取得不可。
- 対応: `query` の配列対応、または C query と C++ query を結合した custom query の導入が必要。

TypeScript も同じ構造である。`tree-sitter-typescript/tree-sitter.json` は TypeScript query に加えて `tree-sitter-javascript` の highlight query を読む。JavaScript 側 query を TypeScript grammar に対して実行すると `@comment` や JavaScript keyword が capture される。しかし現行 CCFinderSW の単一 query 構成ではそれらは取得されない。

## 現行 CCFinderSW 実装で注意すべき点

静的な capture 名調査とは別に、実行時の正しさには以下の追加リスクがある。

1. 複数 query file の合成に未対応  
   C++ と TypeScript で既に問題が出ている。`tree-sitter.json` の `highlights` を解釈するか、`treesitter-config.json` の `query` を配列にする必要がある。

2. byte offset と Java `String` index のずれ  
   tree-sitter の point column と `TreeSitterExtractor` の `computeLineStarts()` は byte offset 前提である。一方で `PreProcess` は Java `String` の index で走査している。ASCII のみなら一致するが、UTF-8 の非 ASCII 文字が capture より前にある場合、コメント・文字列・予約語範囲がずれる可能性がある。検証 corpus には必ず日本語などの multibyte 文字を入れるべきである。

3. capture 名 parser の許容文字  
   `TreeSitterExtractor.parseCaptureLine()` の capture 名 regex は `[\w.]+` であり、report script の regex より狭い。現在の公式 highlight capture では大きな問題は見えていないが、hyphen を含む capture 名などが将来出た場合に無視される可能性がある。

4. `reserved` の意味の揺れ  
   `@keyword` は多くの grammar で予約語に近いが、JSON/TOML の `true`, `false`, `null` は `@constant.builtin` である。HTML の tag は `@tag` である。CCFinderSW の「予約語」と tree-sitter highlight の「keyword」は完全には一致しないため、言語別 override が必要になる可能性が高い。

## 論文掲載可能な検証方法の提案

「highlight.scm に capture 名が存在するか」ではなく、「CCFinderSW の tree-sitter モード実行時に、コメント・文字列・予約語の情報が正しく取得できるか」を検証するには、少なくとも query layer と integration layer を分けて評価するのがよい。

### 1. 検証対象を明確化する

各 grammar について、カテゴリごとに次の状態を区別する。

- `supported`: 言語仕様上その構文が存在し、tree-sitter query 実行で正しい範囲が取得できる。
- `missing-query`: grammar は構文を parse できるが、highlight/custom query がない。
- `not-a-language-concept`: 言語仕様上、そのカテゴリを定義しない方が自然である。例: HTML の reserved, regex の reserved。
- `grammar-limitation`: grammar が構文を十分に node 化しておらず、query だけでは正確な分類が難しい。
- `runtime-gap`: 公式 tree-sitter 構成では取れるが、現行 CCFinderSW の実行構成では取れない。例: C++, TypeScript。

論文上は、単に `yes/no` とせず、この状態を明示する方が再現性と妥当性が高い。

### 2. fixture corpus を作る

各言語に小さな検証用 source file を作成し、以下を必ず入れる。

- comment positive cases: line comment, block comment, documentation comment, nested comment など、その言語が持つ形式。
- string positive cases: normal string, escape sequence, raw string, multiline string, interpolation を持つ言語では interpolation。
- reserved positive cases: control-flow keyword, declaration keyword, type keyword など複数種類。
- negative cases: string 内の comment marker、comment 内の string delimiter、identifier に含まれる keyword、comment/string 内の keyword。
- offset robustness cases: capture より前に ASCII 以外の文字を置く。例: 日本語コメント、Unicode 文字列、UTF-8 multibyte identifier。
- newline robustness cases: LF と CRLF、複数行 comment/string。

各 fixture には期待範囲を byte offset で annotation した oracle file を付ける。形式例:

```json
{
  "language": "cpp",
  "source": "fixtures/cpp/basic.cpp",
  "expected": [
    {"category": "comment", "startByte": 0, "endByte": 12, "text": "// comment"},
    {"category": "string", "startByte": 40, "endByte": 47, "text": "\"abc\""},
    {"category": "reserved", "startByte": 49, "endByte": 55, "text": "return"}
  ],
  "notApplicable": []
}
```

oracle は grammar/query から自動生成せず、人手で作る。論文用途なら、少なくとも 2 名で独立 annotation し、不一致を記録して合議で確定するのが望ましい。

### 3. query layer 検証

目的は、tree-sitter query と `capture-categories.json` の組み合わせが正しい範囲を返すかを調べることである。

手順:

1. grammar commit hash, query file hash, tree-sitter CLI version を記録する。
2. 実行に使う query file set を決定する。公式構成を見る場合は `tree-sitter.json` の `highlights` 配列を解釈する。CCFinderSW 現行構成を見る場合は `treesitter-config.json` の単一 `query` を使う。
3. `tree-sitter query -p <grammarDir> <queryFile> <fixture> --captures` を実行する。複数 query の場合は順に実行して capture を merge するか、結合 query を生成する。
4. capture 名を `capture-categories.json` で `comment/string/reserved` に分類する。
5. oracle の byte range と完全一致で比較し、TP/FP/FN を集計する。

評価指標:

- category ごとの precision, recall, F1
- exact byte range match rate
- query compile error rate
- unsupported/N/A の件数

overlap した capture が出た場合の優先順位も固定する。現行実装に合わせるなら `COMMENT -> STRING -> RESERVED` の順で分類する。

### 4. CCFinderSW integration layer 検証

query layer で正しくても、CCFinderSW 側で byte offset と Java `String` index がずれる、または `PreProcess` の tokenization で期待と違う可能性がある。したがって、実際の CCFinderSW 経路も検証する。

推奨する実装:

- test-only の `TreeSitterRangeDump` コマンドを追加し、`GrammarRegistry`, `CaptureCategories`, `TreeSitterExtractor` をそのまま使って `TreeSitterRanges` を JSON 出力する。
- その JSON を oracle と比較する。
- さらに `java -jar CCFinderSW-1.0.jar -d <fixture-dir> -l <language-key> -ts <ext> -o <out>` を実行し、`.ccfxprep` に comment/string が残っていないこと、reserved token が期待どおり扱われることを確認する。

この二段階にすると、query 自体の問題と CCFinderSW 実装の問題を切り分けられる。

### 5. 再現性のために固定すべき情報

論文・実験レポートに載せる場合、以下を表として保存する。

- CCFinderSW commit hash
- 各 tree-sitter grammar repository の commit hash
- tree-sitter CLI version
- query file path と SHA-256
- `capture-categories.json` の SHA-256
- fixture corpus version
- OS, Java version, character encoding

現在の環境では `tree-sitter --version` は `tree-sitter 0.26.8` である。

### 6. 合格基準

ある grammar で「コメント・文字列・予約語を取得できる」と主張する条件は、次のすべてを満たす場合に限定する。

1. query が compile error なしで実行できる。
2. query layer で oracle の該当 category 範囲と完全一致する。
3. CCFinderSW integration layer で同じ範囲が `TreeSitterRanges` に入る。
4. `.ccfxprep` または equivalent な後段出力で、コメント・文字列・予約語処理が期待どおり反映される。
5. negative cases で誤 capture しない。
6. multibyte 文字と CRLF を含む fixture でもずれない。

この基準なら、単なる highlight query の存在確認ではなく、CCFinderSW の利用目的に即した検証結果として扱える。

## 優先対応案

1. `treesitter-config.json` と `TreeSitterExtractor` を複数 query file 対応にする。C++ と TypeScript の false negative を最初に解消できる。
2. `capture-category-report.md` も `tree-sitter.json` の `highlights` 配列を読める mode を追加し、raw query scan と official effective query scan を分けて出力する。
3. `tree-sitter-graph` を grammar 対象から除外する。
4. `tree-sitter-verilog`, `tree-sitter-swift`, `tree-sitter-tsq`, `tree-sitter-fluent`, `tree-sitter-ql-dbscheme` について custom `ccfsw.scm` を作るか、N/A を明示する。
5. byte offset と Java `String` index のずれを検証し、必要なら CCFinderSW 内部の range を byte offset ではなく char offset に変換してから `PreProcess` に渡す。
