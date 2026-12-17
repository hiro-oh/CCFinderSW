# ANTLR/tree-sitter 3情報取得差分レポート

調査日: 2026-06-18

## 0. 前提

本レポートの「3情報」は、CCFinderSW の前処理で使う次の分類を指す。

- コメント: ソースから除去する範囲
- 文字列: コメント記号を解釈せず `STRING` として扱う範囲
- 予約語: 識別子ではなく `RESERVE` として扱う範囲

調査対象は、既存の次の2レポートで扱ったプログラミング言語を基準にした。

- `treesitter-queries/c20260611_programming-language-antlr-summary.md`
- `treesitter-queries/c20260611_programming-language-support-comparison.md`

厳格な主対象は18言語である。既存ANTLR集計では、広い基準として `QL` と
`Verilog` も含めているため、本レポートでも差分が出る箇所では別枠で言及する。

このワークスペースでは、tree-sitter grammar は指定文面の
`.CCFinderSW/treesitter-grammars` ではなく、実体として
`CCFinderSW/treesitter-grammars` に配置されている。

## 1. 判定軸

ANTLR側は、ANTLR生成lexerを対象ソースへ実行する方式ではない。
CCFinderSW のANTLRモードは `src/main/java/aleesa/Aleesa.java` で `.g4` を読み、
コメント・文字列・予約語らしい規則を単一のJava正規表現へ変換して使う。

tree-sitter側は、`src/main/java/treesitter/TreeSitterExtractor.java` が
`tree-sitter query` を実行し、得られた capture を
`treesitter-queries/capture-categories.json` で3分類へ写像する。

このため、次の2種類の「取れていない」を分けて扱う。

1. 実装・設定が無い: ANTLR文法、tree-sitter query、またはCCFinderSW設定が無い。
2. 範囲または分類が不正確: 3分類は存在するが、実ソース上の範囲や予約語集合がずれる。

tree-sitterについては、必要に応じて次の2段階を区別する。

- 公式tree-sitter構成: `tree-sitter.json` の複数 highlight query 合成を含む。
- 現行CCFinderSW構成: `treesitter-config.json` の単一 `query` だけを使う。

## 2. 結論

### 2.1 ANTLRでは取れず、tree-sitterでは取れるもの

| 種別 | language | 該当情報 | ANTLR側の状況 | tree-sitter側の状況 |
| --- | --- | --- | --- | --- |
| 文法未同梱 | Bash | コメント、文字列、予約語 | `grammarsv4/bash` が無い | `tree-sitter-bash` の highlight query に3分類がある |
| 文法未同梱 | Haskell | コメント、文字列、予約語 | `grammarsv4/haskell` が無い | `tree-sitter-haskell` の highlight query に3分類がある |
| 文法未同梱 | Julia | コメント、文字列、予約語 | `grammarsv4/julia` が無い | `tree-sitter-julia` の highlight query に3分類がある |
| 文法未同梱 | OCaml | コメント、文字列、予約語 | `grammarsv4/ocaml` が無い | `tree-sitter-ocaml` の highlight query に3分類がある |
| 文法未同梱 | Ruby | コメント、文字列、予約語 | `grammarsv4/ruby` が無い | `tree-sitter-ruby` の highlight query に3分類がある |
| 文法未同梱 | Rust | コメント、文字列、予約語 | `grammarsv4/rust` が無い | `tree-sitter-rust` の highlight query に3分類がある |
| 文法未同梱 | TypeScript | コメント、文字列、予約語 | `grammarsv4/typescript` が無い | 公式構成では TypeScript query と JavaScript query を合成して3分類が揃う |
| 文法未同梱、広義対象 | QL | コメント、文字列、予約語 | `grammarsv4/ql` が無い | `tree-sitter-ql` の highlight query に3分類がある |
| 誤抽出 | C++ | 文字列、コメント | 複数行raw stringが文字列として保護されず、内部の `//` がコメント扱いされ得る | `raw_string_literal` を `@string` にできる。公式構成ならC queryも合成してコメントも取れる |
| 誤抽出 | C# | 文字列 | C# 11 raw string未対応、かつ補間文字列のmode/actionを正規表現化するため範囲が崩れ得る | `raw_string_literal`、`verbatim_string_literal`、補間文字列を `@string` にできる |
| 誤抽出 | Java | 文字列、コメント | 同梱ANTLRはJava 9文法で text block に未対応。内部の `//` がコメント扱いされ得る | `string_literal` が複数行文字列を含み、`@string` にできる |
| 誤抽出 | PHP | 文字列、コメント | heredoc/nowdocとPHP/HTML切替がlexer mode/action依存で、`Aleesa`の静的正規表現では再現しにくい | external scannerとCST nodeで heredoc/nowdoc body を `@string` にできる |
| 誤抽出 | Scala | コメント | `Comment : '/*' .*? '*/' | '//' .*?` をskip化すると、行コメントで `//` だけが最短一致し本文が残る | `comment` node全体を `@comment` にできる |

### 2.2 tree-sitterでは取れず、ANTLRでは取れるもの

| 種別 | language | 該当情報 | tree-sitter側の状況 | ANTLR側の状況 |
| --- | --- | --- | --- | --- |
| query未同梱 | Swift | コメント、文字列、予約語 | upstreamに `queries/highlights.scm` が無く、現行CCFinderSWにも未登録 | `swift3/Swift3.g4` から `Aleesa` が3分類を機械抽出できる |
| query未同梱、広義対象 | Verilog | コメント、文字列、予約語 | upstreamに highlight query が無い。現行 `treesitter-queries/verilog/ccfsw.scm` も実query無し | `verilog/Verilog2001.g4` から `Aleesa` が3分類を機械抽出できる |
| 現行CCFinderSW設定限定 | C++ | コメント | 公式構成では取れるが、現行 `treesitter-config.json` はC++ query 1個だけを読むため `@comment` が欠ける | `CPP14.g4` の `LineComment`/`BlockComment` からコメントregexを作れる |
| 予約語分類の不一致 | C、C#、Java、Python、Scala など | 予約語 | `@keyword` 以外の `@type.builtin`、`@constant.builtin`、`@conditional` 等が現行分類では `reserved` にならない | `.g4` の単引用符literalやlexer token、または既存 `reserved/*.txt` に相当する語を取れる |

ただし、最後の「予約語分類の不一致」は、tree-sitter grammarの構文解析能力の不足ではない。
editor highlight用capture名と、CCFinderSWの `RESERVE` 分類の意味が一致していないことが主因である。
また、C++、C#、Java、Scala はANTLR側にも別カテゴリの誤抽出があるため、
言語全体としてANTLRが常に正しいという意味ではない。

## 3. 共通実装の確認

### 3.1 ANTLR側

調査順に確認した内容は次のとおりである。

1. `Aleesa.getGrammar()` は対象ディレクトリ内の `.g4` を探索し、ANTLR v4 grammarとしてparseする。
2. `explore()` は parser rule 内の単引用符literalを `keywordList` に追加する。
3. lexer rule は `lexerExpList` に保持される。
4. `combineRegexToSkip()` は、末尾が `->skip`、`->channel(HIDDEN)`、またはrule名/channel名がcommentらしいものをコメント除去regexへ入れる。
5. 同じ関数で、rule名に `string` を含むものを文字列regex候補へ入れる。
6. `CommentsRemoverUsingRegex` は、コメントregexと文字列regexを合成して、文字列を避けながらコメントを空白化する。
7. `PreProcessEase` はコメント除去後のソースを単純走査し、`reservedRegex` と `strRegex` で `RESERVE`/`STRING` を判定する。

重要な制約は、ANTLR lexerを生成して対象ソースへ実行していないことである。
`.g4` に書かれた lexer mode、`pushMode`/`popMode`、semantic predicate、Java actionは、
最終的なJava正規表現にはほぼ反映されない。

また、`Aleesa` はコメントregex生成時だけ `.` を `[\s\S]` に置換する。
文字列regexではこの置換を行わないため、ANTLR grammar上は `.*?` で書かれた複数行文字列でも、
Java regex上は改行をまたげない場合がある。

### 3.2 tree-sitter側

調査順に確認した内容は次のとおりである。

1. `TreeSitterExtractor` は `tree-sitter query -p <grammarDir> <queryFile> <file> --captures` を実行する。
2. query結果のcapture名と開始・終了位置を取得する。
3. `CaptureCategories` は capture名を小文字化し、`comment`、`string`/`character`、`keyword`/`reserved`/`reserve` のprefixで3分類する。
4. `TreeSitterRanges` がコメント・文字列・予約語の範囲を保持する。
5. `PreProcess` は `tsRanges` がある場合、既存のコメント・文字列・予約語判定を使わず、範囲ベースで判定する。

この方式の強みは、対象ソースを実際にparseした後の範囲を使えることである。
raw string、text block、heredoc、nested commentなどは、queryが正しければ範囲として扱いやすい。

一方で、queryが無い場合は grammar にノードがあっても0件になる。
さらに、現行 `treesitter-config.json` は query pathを1つしか持たないため、
C++やTypeScriptのように基底言語queryを公式に合成する構成を再現できない。

## 4. ANTLR不足、tree-sitter取得可の詳細

### 4.1 文法未同梱の言語

`Bash`、`Haskell`、`Julia`、`OCaml`、`Ruby`、`Rust`、`TypeScript` は、
`build-test/original/CCFinderSW-1.0/grammarsv4/` および
`CCFinderSW/src/main/dist/grammarsv4/` に対応ディレクトリが無い。
したがって、ANTLR側はコメント、文字列、予約語の3情報を取得できない。

tree-sitter側は、それぞれの repository に `queries/highlights.scm` があり、
既存の `c20260604_capture-category-report-simple.md` では3分類が確認されている。
TypeScriptだけは単体queryではコメント・文字列が不足するが、
`tree-sitter-typescript/tree-sitter.json` の `highlights` が
TypeScript queryとJavaScript queryの合成を指定しているため、公式構成では3分類が揃う。

`QL` も同様にANTLR文法は無いが、`tree-sitter-ql` の highlight queryには3分類がある。
ただし、QLは既存比較では「広い基準のプログラミング言語」として別枠扱いである。

`Agda` はANTLR文法が無いが、tree-sitter側も文字列が `@string` になっていないため、
この「ANTLR不足、tree-sitter取得可」には入れない。

### 4.2 C++

該当情報は文字列とコメントである。

ANTLR文法 `CPP14.g4` には `Stringliteral` があり、raw stringも
`Encodingprefix? 'R' Rawstring` として定義されている。
しかし `Rawstring` は `'"' .*? '(' .*? ')' .*? '"'` のように `.` を使う。
`Aleesa` は文字列regexでは `.` を `[\s\S]` に置換しないため、複数行raw stringを
改行越しに保護できない場合がある。
その結果、raw string内部の `//` が `LineComment` のregexでコメントとして除去され得る。

tree-sitter側では、`tree-sitter-cpp/grammar.js` が `raw_string_literal` nodeを持ち、
`tree-sitter-cpp/queries/highlights.scm` が `(raw_string_literal) @string` を付ける。
コメントは `tree-sitter-c/queries/highlights.scm` の `(comment) @comment` で取得する。
公式 `tree-sitter-cpp/tree-sitter.json` はC queryとC++ queryの合成を指定している。

注意点として、現行CCFinderSW設定はC++ query 1個だけを読むため、公式構成と異なり
コメントcaptureが欠ける。この場合は tree-sitter側の現行設定問題としても現れる。

### 4.3 C#

該当情報は文字列である。

ANTLR一般ではなく、CCFinderSWのANTLRモード、つまり `Aleesa` 方式で無理になる。
C#の文字列は、単純な開始引用符と終了引用符の対応だけでは決まらない。
通常文字列とverbatim文字列だけなら近似可能だが、補間文字列では次の状態を扱う必要がある。

1. 文字列本文の中で `{` を見たら、そこからC#式として再び通常の字句解析へ戻る。
2. 補間式の中では、括弧や `{}` のネストを数える必要がある。
3. 補間式の中には、さらに別の文字列、コメント、ラムダ式、object initializerなどが入る。
4. `}` が出ても、それが補間式の終端なのか、内側の式のbraceなのかを状態で判断する。
5. `$"..."`、`$@"..."`、`@$"..."`、C# 11のraw string/interpolated raw stringで規則が変わる。

実際に `CSharpLexer.g4` は、`INTERPOLATED_REGULAR_STRING_START` と
`INTERPOLATED_VERBATIUM_STRING_START` で `INTERPOLATION_STRING` modeへ入り、
`interpolatedStringLevel`、`interpolatedVerbatiums`、`curlyLevels` などの
スタックとactionでこの状態を管理している。つまり、ANTLR lexerとして実行すれば
状態機械として処理できる設計である。

しかし `Aleesa` は生成lexerを実行しない。`.g4` を読んでrule本文を取り出し、
`-> pushMode(...)`、`-> popMode`、`skip()`、Java action、semantic predicateを
実行せずに、単一のJava正規表現へ近似する。この方式では「いま文字列本文なのか、
補間式の中なのか」「braceが何段ネストしているか」「verbatimかregularか」を
持てない。さらに同梱文法はC# 11 raw string literal (`"""..."""`) を持たないため、
raw stringを含むソースでは文字列範囲を過大・過小に誤認し得る。

その結果、例えばraw string内の `//` や `/* ... */` をコメント候補として扱ったり、
raw stringの終了位置を見失って後続コードまで文字列扱いしたりする可能性がある。

tree-sitter側では、`tree-sitter-c-sharp/grammar.js` に
`string_literal`、`verbatim_string_literal`、`raw_string_literal`、
`interpolated_string_expression` があり、highlight queryがこれらを `@string` にする。
tree-sitterは対象ソースをparseした後のCST nodeに対してqueryを実行するため、
「この範囲はraw string literalである」「ここは補間文字列式である」という結果を
node範囲として得られる。CCFinderSW側はそのcapture範囲を `TreeSitterRanges` に入れ、
範囲ベースで `STRING` として扱うだけでよい。

### 4.4 Java

該当情報は文字列とコメントである。

ANTLR側の同梱文法は `java9/Java9.g4` であり、`StringLiteral` は通常の
`"..."` のみを扱う。Java text block (`"""..."""`) はJava 13以降の仕様であり、
この文法には無い。
したがって text block内部の `//` や `/* ... */` は、文字列として保護されず、
コメントregexで除去され得る。

tree-sitter側では、`tree-sitter-java/grammar.js` の `string_literal` が
`_multiline_string_literal` を含み、queryが `(string_literal) @string` を付ける。
`line_comment` と `block_comment` も `@comment` として取得できる。

### 4.5 PHP

該当情報は文字列とコメントである。

PHPも、ANTLR一般ではなく `Aleesa` 方式で無理になる例である。
PHPの字句解析では、次のような状態依存処理が必要になる。

1. PHPコードは `<?php`、`<?=`、`<?` などで始まり、`?>` でHTML側へ戻る。
2. PHP外側のHTMLテキストでは、`//` や `#` をPHPコメントとして扱ってはいけない。
3. PHP内のsingle-line commentでは、改行だけでなく `?>` でコメントとPHP領域が終わる場合がある。
4. heredoc/nowdocは、開始時に書かれた任意の識別子を記憶し、行頭の同じ識別子で終了する。
5. heredocは補間を許し、nowdocは補間しないため、本文中の `$var` や `{...}` の扱いが違う。
6. heredoc/nowdoc本文中の `//`、`#`、`/*` はコメントではなく文字列内容である。

`PhpLexer.g4` はこれを `pushMode(PHP)`、`pushMode(HereDoc)`、
`SingleLineCommentMode`、`nextToken()` override、`_heredocIdentifier`、
`CheckHeredocEnd()` などで実装している。特に heredoc/nowdoc の終端は、
文法ファイル上の固定文字列ではなく、ソース中で選ばれた識別子との比較で決まる。

`Aleesa` はこの動的な識別子記憶とmode遷移を実行できない。
`.g4` のrule名に `string` を含むもの、`-> channel(...)` やcomment名を含むものを拾い、
Java正規表現へ平坦化するだけである。そのため、PHP領域とHTML領域の境界、
single-line comment中の `?>`、heredoc/nowdocの開始識別子と終了識別子の対応を
同じ精度では扱えない。結果として、heredocを含むsourceの広い範囲を文字列やコメントとして
誤分類したり、逆に本文中のコメント記号をコメントとして除去したりし得る。

tree-sitter側では、PHP grammarが external scannerで
`heredoc_start`、`heredoc_end`、`nowdoc_string` などを扱い、
queryが `heredoc`、`heredoc_body`、`nowdoc_body` を `@string` にする。
`comment` nodeも `@comment` として取得できる。
つまり、動的なheredoc終端判定やPHP/HTML境界の処理はparser/scanner側で済ませ、
CCFinderSWはqueryで得た `@string` と `@comment` の範囲を利用するだけでよい。
文字列本文に `//` が含まれても、その範囲はすでに `@string` として確定しているため、
後段でコメントとして誤って除去しにくい。

### 4.6 Scala

該当情報はコメントである。

Scalaで確認した具体的な問題はコメントである。
ここでは、C#やPHPのような複雑なmode/actionというより、同梱ANTLR文法のコメント規則と
`Aleesa` の正規表現化が噛み合わないことが主因である。

`Scala.g4` の `Comment` は次の形になっている。

```antlr
Comment
   : '/*' .*? '*/' | '//' .*?
   ;
```

`Aleesa` は rule名に `comment` を含むため、このruleをコメント除去対象にする。
しかし行コメント側は、改行やEOFなどの終端条件を持たない `//.*?` になる。
Java regexの最短一致では、`.*?` が0文字でも成立するため、`//` だけに一致できる。
この場合、コメント開始記号だけが空白化され、後続のコメント本文が通常codeとして残る。

ANTLR lexerを普通に生成して実行する設計なら、最長一致やlexer ruleの調整で直す余地はある。
しかしCCFinderSWの現行ANTLRモードでは、`.g4` から得たrule片を後段のJava regexとして
そのまま使うため、行末までをコメント範囲として復元する文脈が無い。

tree-sitter側では、`tree-sitter-scala/grammar.js` の `comment` は
`token("//")` とコメント本文nodeを含む構造で、highlight queryが
`(comment) @spell @comment` としてnode全体を取得する。
さらに Scala CLI の `//> using ...` のような using directive も、grammar上は
`comment` nodeの内側で扱われる。queryはnode全体を `@comment` にするため、
CCFinderSWは `//` だけではなくコメント本文を含む正しい範囲を除去できる。

なお、Scalaの文字列については、このレポートで確認した主なANTLR失敗例ではない。
tree-sitter-scala は `string`、`character_literal`、`interpolated_string_expression`
を `@string` にできるため、文字列分類も範囲ベースで扱えるが、ここでの決定的な差分は
行コメント全体を正しく `@comment` として取れる点である。

## 5. tree-sitter不足、ANTLR取得可の詳細

### 5.1 Swift

該当情報はコメント、文字列、予約語である。

tree-sitter側の `tree-sitter-swift` には `queries/highlights.scm` が無い。
grammar自体には `comment` rule、`static_string_literal` の `string` alias、
`true`/`false`、`nil`、`if`、`class` などの固定tokenがあるが、
現行方式ではqueryが無いため3分類の範囲を返せない。

ANTLR側の `swift3/Swift3.g4` には `Static_string_literal` と
`Interpolated_string_literal`、`Block_comment`、`Line_comment` があり、
制御構文や宣言構文の単引用符literalも多数存在する。
既存ANTLR集計では、`Aleesa` による3分類の機械抽出が確認されている。

注意点として、この文法はSwift 3世代である。最新Swift構文に対する正確性は別途検証が必要である。

### 5.2 Verilog

該当情報はコメント、文字列、予約語である。

tree-sitter側の `tree-sitter-verilog` は grammar に `comment` と
`string_literal`、多数のkeyword相当ruleを持つが、upstreamに highlight query が無い。
現行CCFinderSWの `treesitter-queries/verilog/ccfsw.scm` もコメントだけの
smoke-run用ファイルで、実際の query pattern は無い。

ANTLR側の `verilog/Verilog2001.g4` には `String`、`One_line_comment`、
`Block_comment` があり、`module_keyword` などの固定語も単引用符literalで書かれている。
既存ANTLR集計では、`Aleesa` による3分類の機械抽出が確認されている。

Verilogは既存の厳格18言語からは外しているが、広い基準では差分として重要である。

### 5.3 C++の現行CCFinderSW設定

該当情報はコメントである。

公式tree-sitter構成では、C++ queryに加えてC queryを読むためコメントは取得できる。
しかし現行 `treesitter-config.json` の `cpp` は
`treesitter-grammars/tree-sitter-cpp/queries/highlights.scm` だけを指す。
この単体queryには `@comment` が無い。

ANTLR側は `CPP14.g4` の `BlockComment` と `LineComment` からコメントregexを作れる。
ただしC++は文字列側にraw string問題があるため、言語全体でANTLRが常に正しいとは扱わない。

### 5.4 予約語分類の不一致

該当情報は予約語である。

現行 `capture-categories.json` は、予約語を `keyword`、`reserved`、`reserve`
prefixだけで判定する。これは単純で扱いやすいが、tree-sitter highlight queryは
editor表示用なので、予約語相当の語を別captureへ分散させることがある。

主な例は次のとおりである。

| language | tree-sitter側でreservedに入らない例 | ANTLR/既存CCFinderSW側 |
| --- | --- | --- |
| C | `primitive_type`、`sized_type_specifier` が `@type` | `C.g4` と `reserved/c_reserved.txt` では `int`、`char`、`void` 等を予約語扱い |
| C# | `predefined_type` が `@type.builtin`、`true`/`false`/`null` が `@constant.builtin` | `CSharpLexer.g4` と `reserved/csharp_reserved.txt` では型名・literalも予約語扱い |
| Java | primitive type が `@type.builtin`、`true`/`false`/`null` が `@constant.builtin` | `Java9.g4` と `reserved/java_reserved.txt` では型名・literalも予約語扱い |
| Python | `None`、`True`、`False` が `@constant.builtin` | `Python3.g4` と `reserved/python_reserved.txt` では予約語扱い |
| Scala | `if`/`match` が `@conditional`、`for`/`while` が `@repeat`、`import` が `@include`、`try`/`catch` が `@exception` | `Scala.g4` と `reserved/scala_reserved.txt` では予約語扱い |

したがって、tree-sitter側で `@keyword` が存在しても、CCFinderSWの予約語集合としては
完全ではない場合がある。これは `capture-categories.json` に言語別overrideを追加するか、
query側でCCFinderSW用の `@reserved` captureを付けることで改善できる。

## 6. 対象外または双方不足

`Agda` はANTLR文法が無く、tree-sitter側も `queries/highlights.scm` が
文字列を `@string` にしていない。`grammar.js` には `string` ruleと `literal` ruleがあるが、
実際には文字列が `literal` nodeへ混ざり、highlight queryも整数だけを `@constant` としている。
このため、現状ではどちらか一方が正しく3情報を取れているとは判定しない。

`HTML`、`JSON`、`TOML`、`Regex` などは、既存レポートでプログラミング言語主対象から外している。
また、これらは言語仕様上、C/Java型の予約語概念を持たない場合があるため、
本レポートの主な差分対象には含めない。

## 7. 改善方針

1. tree-sitter側は `treesitter-config.json` の `query` を配列対応にし、
   C++とTypeScriptで公式 `tree-sitter.json` の highlight合成を再現する。
2. SwiftとVerilogにはCCFinderSW用 `ccfsw.scm` を追加し、
   `@comment`、`@string`、`@reserved` を明示する。
3. 予約語は `@keyword` prefixだけに頼らず、言語別に
   `@type.builtin`、`@constant.builtin`、`@conditional`、`@repeat`、
   `@include`、`@exception` などを `reserved` へ入れるoverrideを用意する。
4. ANTLR側は、`.g4` から正規表現を作る方式ではなく、可能なら生成lexerを実行して
   token type/channel/rangeを取得する方式へ寄せる。
5. 少なくとも C++ raw string、C# raw string、Java text block、PHP heredoc/nowdoc、
   Scala line comment のfixtureを追加し、comment/string/reservedの範囲を検証する。

## 8. 参照した主な実装ファイル

- `src/main/java/aleesa/Aleesa.java`
- `src/main/java/aleesa/CommentsRemoverUsingRegex.java`
- `src/main/java/aleesa/PreProcessEase.java`
- `src/main/java/treesitter/TreeSitterExtractor.java`
- `src/main/java/treesitter/CaptureCategories.java`
- `src/main/java/clonedetector/PreProcess.java`
- `treesitter-config.json`
- `treesitter-queries/capture-categories.json`
- `treesitter-queries/c20260604_capture-category-no-cause-investigation.md`
- `treesitter-queries/c20260611_programming-language-antlr-summary.md`
- `treesitter-queries/c20260611_programming-language-support-comparison.md`
