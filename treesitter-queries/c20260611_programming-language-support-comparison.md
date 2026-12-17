# CCFinderSW向けプログラミング言語に限定したtree-sitter/ANTLR対応調査

調査日: 2026-06-11

## 1. 結論

2026-06-04の調査対象31言語から、マークアップ、スタイルシート、データ記述、
テンプレート、ドキュメント用サブ言語、正規表現、問い合わせ専用DSL、HDLを除くと、
本レポートで主対象とするプログラミング言語は次の18言語である。

`Agda`, `Bash`, `C`, `C#`, `C++`, `Go`, `Haskell`, `Java`,
`JavaScript`, `Julia`, `OCaml`, `PHP`, `Python`, `Ruby`, `Rust`,
`Scala`, `Swift`, `TypeScript`

CodeQLの`QL`を宣言型プログラミング言語として含める広い基準では19言語になる。
以下の集計は、用途が限定された問い合わせDSLを混ぜない厳格な18言語を主値とする。

| 評価対象 | 3情報が揃う | 一部のみ | 未対応 | 主対象18言語に対する割合 |
| --- | ---: | ---: | ---: | ---: |
| 各repository単体の`highlights*.scm` | 14 | 3 | 1 | 77.8% |
| 公式`tree-sitter.json`のquery合成を含む | 16 | 1 | 1 | 88.9% |
| 現行`treesitter-config.json`と単一query実装 | 8 | 1 | 9 | 44.4% |
| CCFinderSW通常モードの同梱設定 | 10 | 1 | 7 | 55.6% |
| CCFinderSW ANTLRモードの同梱文法と`Aleesa` | 10 | 0 | 8 | 55.6% |
| 通常モードまたはANTLRモードのいずれか | 12 | 0 | 6 | 66.7% |

カテゴリ別に数えると次のとおりである。

| 評価対象 | コメント | 文字列 | 予約語 |
| --- | ---: | ---: | ---: |
| 各repository単体の`highlights*.scm` | 15/18 | 15/18 | 17/18 |
| 公式`tree-sitter.json`のquery合成を含む | 17/18 | 16/18 | 17/18 |
| 現行`treesitter-config.json`と単一query実装 | 8/18 | 9/18 | 9/18 |
| CCFinderSW通常モードの同梱設定 | 10/18 | 10/18 | 11/18 |
| CCFinderSW ANTLRモードの同梱文法と`Aleesa` | 10/18 | 10/18 | 10/18 |

ここでいう「3情報」は、CCFinderSWが字句分割に使う次の情報である。

- コメント: 除去する範囲
- 文字列: コメント記号を解釈せず、`STRING`として扱う範囲
- 予約語: 識別子ではなく`RESERVE`として扱う範囲

最も重要な結論は、**ANTLRでは情報を取得できずtree-sitterなら取得できる、
という単純な関係ではない**ことである。ANTLR文法を実行する生成lexerなら、
本来は正確なtoken種別と範囲を取得できる。現在の差は主に、
CCFinderSWのANTLRモードがANTLR lexerを実行せず、`Aleesa`で`.g4`を
単一のJava正規表現へ静的変換しているのに対し、tree-sitterモードは
parserを実行したCSTに、分類名を明示したqueryを適用することから生じる。

## 2. 対象言語の選別

### 2.1 主対象とした18言語

次の基準をすべて満たすものを主対象とした。

1. ソースコードとして手続き、関数、式、型、制御、宣言などを記述する。
2. 文書装飾、設定値、データ交換、テンプレート境界の記述が主目的ではない。
3. CCFinderSWによるコードクローン検出の入力単位として自然である。

`Bash`はスクリプト言語、`Agda`は定理証明機能を持つ関数型言語だが、
いずれも計算可能なプログラムを記述するため主対象に含めた。

### 2.2 除外した13言語

| language | 分類 | 除外理由 |
| --- | --- | --- |
| CSS | スタイルシート言語 | プログラムの制御・計算ではなく表示規則の記述が主目的 |
| embedded-template | テンプレート境界言語 | host言語部分を不透明な`code`として扱う薄いgrammar |
| Fluent | ローカライゼーション記述 | メッセージと翻訳資源の記述が主目的 |
| HTML | マークアップ言語 | 文書構造の記述が主目的 |
| JSDoc | ドキュメント用サブ言語 | JavaScriptコメント内部の注釈記法 |
| JSON | データ交換形式 | 一般的な予約語・制御構造を持たない |
| QL | 問い合わせDSL | CodeQL専用の宣言型言語。広い基準では対象に追加可能 |
| QL DBScheme | スキーマ記述 | CodeQL database schemaの記述が主目的 |
| Razor | テンプレート言語 | HTMLとC#を合成するhost/embedded言語 |
| Regex | パターン記述サブ言語 | 通常は他言語の文字列やリテラル内部で利用 |
| TOML | 設定記述形式 | 設定データの記述が主目的 |
| TSQ | 問い合わせDSL | tree-sitter CSTを検索するquery記法 |
| Verilog | ハードウェア記述言語 | ソフトウェアではなく回路・並行ハードウェアの記述が主目的 |

QLを含める場合、公式query合成レベルで3情報が揃う言語は17/19
（89.5%）になる。Verilogも「ソースコード状の人工言語」として含める選択は
あり得るが、本レポートの「純粋なプログラミング言語」からは分離した。

## 3. 18言語の対応状況

記号の意味:

- `○`: コメント・文字列・予約語の3情報が存在する
- `△(C/S/R)`: 一部のみ。`C=comment`, `S=string/character`, `R=reserved`
- `機械抽出○`: `Aleesa`が3種類の非空かつJavaでcompile可能なregexを生成
- `-`: 未登録、文法なし、またはqueryなし

| language | repository単体query | 公式query合成 | 現行tree-sitter設定 | 通常モード | ANTLRモード | 主な注意点 |
| --- | --- | --- | --- | --- | --- | --- |
| Agda | △(C/R) | △(C/R) | - | - | - | grammarに文字列規則はあるが公式queryが`@string`を付けない |
| Bash | ○ | ○ | - | - | - | tree-sitterでは3情報が揃う |
| C | ○ | ○ | ○ | ○ | 機械抽出○ | 通常/ANTLRはpreprocessor行もskipする場合があり意味差がある |
| C# | ○ | ○ | ○ | ○ | 機械抽出○ | 補間文字列とlexer modeはANTLR regex近似の弱点 |
| C++ | △(S/R) | ○ | △(S/R) | ○ | 機械抽出○ | 公式はC queryを合成するが現行CCFinderSWはC++ query 1個のみ |
| Go | ○ | ○ | ○ | ○ | 機械抽出○ | 3方式で対応 |
| Haskell | ○ | ○ | - | ○ | - | 通常モードとtree-sitterにはあるがANTLR文法は未同梱 |
| Java | ○ | ○ | ○ | ○ | 機械抽出○ | 同梱ANTLR文法はJava 9系 |
| JavaScript | ○ | ○ | ○ | - | 機械抽出○ | tree-sitter/ANTLRにはあるが通常モード設定はない |
| Julia | ○ | ○ | - | - | - | tree-sitterのみ |
| OCaml | ○ | ○ | - | - | - | tree-sitterのみ |
| PHP | ○ | ○ | ○ | ○ | 機械抽出○ | HTML混在、mode、heredocに対するANTLR regexの検証が必要 |
| Python | ○ | ○ | ○ | ○ | 機械抽出○ | 通常設定は`"""..."""`をコメント、tree-sitterは文字列として扱う |
| Ruby | ○ | ○ | - | ○ | - | 通常モードとtree-sitterにはあるがANTLR文法は未同梱 |
| Rust | ○ | ○ | - | △(R) | - | 通常モードは予約語ファイルだけでコメント設定がない |
| Scala | ○ | ○ | ○ | ○ | 機械抽出○ | `@conditional`等をreservedに含めないためcapture再分類の検討が必要 |
| Swift | - | - | - | - | 機械抽出○ | tree-sitter grammarには3構文があるが公式highlight queryがない |
| TypeScript | △(R) | ○ | - | - | - | 公式はJavaScript queryを合成。現行設定には未登録 |

### 3.1 tree-sitter側の数字の読み方

各repository単体では、完全14、部分3（Agda/C++/TypeScript）、
queryなし1（Swift）である。

C++はCのqueryを、TypeScriptはJavaScriptのqueryを合成することが
公式`tree-sitter.json`に定義されている。この合成を含めると完全16、
部分1（Agda）、queryなし1（Swift）になる。

一方、現行CCFinderSWは`treesitter-config.json`に登録した9対象言語のうち、
C++を除く8言語で3情報が揃う。C++は単一queryしか実行しないためコメントが
欠ける。したがって現行実装で「18言語中16言語対応」とは主張できず、
そのまま利用可能なのは完全8、部分1である。

### 3.2 CCFinderSW既存方式の数字の読み方

通常モードで3情報の設定が揃うのは、C、C++、C#、Go、Haskell、Java、
PHP、Python、Ruby、Scalaの10言語である。Rustは予約語ファイルだけがあり、
実行に必要なコメントファイルがない。

ANTLRモードでは、18言語中10言語に`.g4`が同梱されている。2026-06-11に
`Aleesa.getGrammar()`を実行したところ、C、C++、C#、Go、Java、
JavaScript、PHP、Python、Scala、Swiftの全10言語で、コメント除去、
文字列、予約語のregexが非空になり、`Pattern.compile()`も成功した。

ただし、これはfixture上の範囲精度を検証した結果ではない。
「文法ファイルからregex文字列を生成できた」ことだけを示す。
通常モードまたはANTLRモードのどちらかで3情報を準備できる言語の和集合は
12/18である。

## 4. なぜtree-sitterから取得しやすいのか

### 4.1 queryが分類を明示する

tree-sitter grammarは構文木を作り、`highlights.scm`はそのnodeやtokenへ
`@comment`, `@string`, `@character`, `@keyword`などの名前を明示的に付ける。
CCFinderSWは`capture-categories.json`でこれを3カテゴリへ写像できる。

これは、規則名や`skip`指定から用途を推測するANTLR側の`Aleesa`より直接的である。
分類の責務がqueryに明記されているため、同じ引用符でも文字列、文字、
documentation stringなどをCST上の位置と文脈に応じて区別できる。

### 4.2 実際のsourceをparseした範囲を得る

tree-sitterモードは、対象sourceをparserで解析してからqueryを実行し、
captureごとの開始・終了位置を取得する。したがって、raw string、
複数行文字列、補間文字列、nested comment、contextual keywordなどを、
単一の正規表現へ平坦化せずに扱える。

CCFinderSWではこの範囲を`TreeSitterRanges`へ分類し、`PreProcess`の
コメント、文字列、予約語判定へ注入している。

### 4.3 parserの状態とexternal scannerを利用できる

tree-sitter parserはgrammarの状態、precedence、conflict、external scannerを
含めて解析する。開始記号だけでは終端が決まらない構文や、周辺文脈で意味が変わる
tokenでも、parse後のnodeに対してqueryを適用できる。

### 4.4 基底言語のqueryを再利用できる

C++とTypeScriptでは、派生言語固有のqueryだけでなく、それぞれCとJavaScriptの
queryを公式構成で合成する。共通のコメント・文字列・keyword定義を重複記述せず
再利用できる点も、対応数が増える理由である。

## 5. ANTLR文法から取りにくい本当の理由

### 5.1 ANTLR自体の制約ではなく`Aleesa`方式の制約

ANTLRで生成したlexerを実際に対象sourceへ実行すれば、token type、
channel、開始位置、終了位置を取得できる。したがって、
「ANTLR文法にはコメント・文字列・予約語情報がない」は正しくない。

現行CCFinderSWのANTLRモードは生成lexerを実行せず、次のheuristicで
`.g4`からregexを組み立てる。

- コメント: `-> skip`, `-> channel(HIDDEN)`、rule名に`comment`を含む、
  またはcomment名を含むchannel指定
- 文字列: lexer rule名に大文字小文字を無視して`string`を含む
- 予約語: parser/lexer rule中の単一引用符literalと、単純なlexer rule

このため、`.g4`に構文が書かれていても、その書き方がheuristicと一致しなければ
CCFinderSWの3カテゴリとして取り出せない。

### 5.2 lexer mode、action、predicateを正規表現へ落とせない

C#の補間文字列、PHPのHTML/PHP切替とheredoc、Pythonのindent処理などは、
lexer mode、`pushMode`/`popMode`、`type(...)`、semantic predicate、
埋め込みactionを利用する。これらは状態機械として実行すべき記述であり、
各lexer ruleを連結した単一のJava regexと等価ではない。

`Aleesa`はlexer commandを除去してrule本体を連結するため、regexがcompileできても、
mode遷移やactionが担っていた文脈条件は失われる。

### 5.3 カテゴリ名の標準がない

ANTLR grammarには、CCFinderSW向けの`comment/string/reserved`という
共通metadata schemaがない。コメントが`COMMENTS_CHANNEL`,
`PhpComments`, `OFF_CHANNEL`などへ送られる場合や、文字列が複数tokenへ
分割される場合、rule名だけでは最終用途を一意に判断できない。

予約語も、parser ruleのliteral、専用token、identifierからsemantic predicateで
再分類するcontextual keywordなど、grammarごとに表現が異なる。

### 5.4 static extractionはsource上の実範囲をまだ知らない

`.g4`から得られるのは「候補となる字句規則」であり、あるsourceのどこが
コメント・文字列・予約語になったかという実行結果ではない。
そのため、コメント記号を含む文字列、文字列を含むコメント、補間式などの
重なりを、後段の正規表現優先順位で再現する必要がある。

## 6. 逆にtree-sitterから取れない場合

### 6.1 highlight queryは必須成果物ではない

grammarが構文をparseできても、upstreamが`queries/highlights.scm`を
提供するとは限らない。Swiftはgrammar内に`comment`, `static_string_literal`,
多数の固定keywordがあるが、公式highlight queryがないため現行方式では0件になる。

一方、同梱ANTLR Swift 3 grammarからは`Aleesa`が3種類のregexを生成できた。
これは「構文規則から直接候補を推定する」ANTLR側が、追加queryを必要とする
tree-sitter側より有利な例である。ただしSwift 3という文法世代とregex精度には
別の注意が必要である。

### 6.2 highlight分類とCCFinderSWの予約語定義は一致しない

tree-sitterのhighlight queryはeditor表示のための分類である。
CCFinderSWの予約語は「変数名に使えないkeyword」だが、queryでは
`@keyword`以外に`@type.builtin`, `@constant.builtin`, `@conditional`,
`@include`, `@storageclass`などへ分散することがある。

反対に、`@keyword.operator`のように、CCFinderSWで予約語へ含めるべきか
設計判断が必要なcaptureもある。capture名が1個存在するだけでは、
予約語集合のrecallが完全とは限らない。

### 6.3 nodeが匿名化・統合される場合がある

Agdaではgrammarに文字列らしい規則があるが、公式queryは`@string`を付けていない。
実際のCSTで文字列だけを安定して区別できない設計の場合、queryだけでは
正確な範囲を作れず、text predicateやgrammar修正が必要になる。

### 6.4 query合成、injection、host言語が必要な場合がある

C++/TypeScriptの基底query合成、JSDocのJavaScript commentとの役割分担、
template内host言語のinjectionなどは、単一queryの静的走査では再現できない。
現行CCFinderSWもquery fileを1個しか受け取らないため、公式構成で取れる情報を
利用できない場合がある。

## 7. CCFinderSWでの意味上の差

### 7.1 「存在」と「CCFinderSWに適切」は別である

本レポートの対応数は、まずcaptureまたはregexが3カテゴリ分存在するかを数えた。
完全対応を論文上主張するには、各言語のfixtureで範囲のprecision/recallを
確認する必要がある。

特に次の差を固定しなければならない。

- Pythonのtriple-quoted stringを文字列とするか、docstring/comment相当として除去するか
- C/C++のpreprocessor directiveをコメント同様に除去するか、code tokenとして残すか
- character literalをCCFinderSWの`STRING`へ含めるか
- boolean/null、builtin type、contextual keywordを`RESERVE`へ含めるか
- interpolation内の式を文字列全体として隠すか、式部分だけcodeとして残すか

### 7.2 tree-sitter側にも現行実装上の未解決点がある

1. `TreeSitterExtractor`はquery fileを1個しか実行しない。
2. tree-sitterのbyte columnをJava `String` indexとして使うため、
   captureより前にUTF-8 multibyte文字があると位置がずれる可能性がある。
3. capture名parserは`[\w.]+`であり、hyphenを含むcapture名を読めない。
4. upstream highlight queryの変更により分類結果が変わり得る。
5. parse errorを含む不完全sourceでのcapture範囲をfixture検証していない。

## 8. 推奨する整理と対応順

1. 論文・レポート上の主対象を18言語とし、QL、Verilog、markup/data/config系を別表にする。
2. `treesitter-config.json`と`TreeSitterExtractor`を複数query対応にし、
   C++とTypeScriptの公式query合成を再現する。
3. 現行設定へ、公式queryで3情報が揃うBash、Haskell、Julia、OCaml、
   Ruby、Rust、TypeScriptを追加する。
4. Swift用custom queryを作成する。
5. Agdaの文字列nodeを実sourceのparse treeで確認し、text predicateを含む
   custom queryで安定して取得できるか検証する。
6. 言語別に`@type.builtin`, `@constant.builtin`, `@conditional`等を
   reservedへ含めるoverrideを用意する。
7. 18言語それぞれにcomment/string/reservedのpositive/negative fixtureを作り、
   query layerとCCFinderSW integration layerを分けてexact rangeを検証する。

複数query対応とSwift/Agdaのcustom queryが実装できれば、capture定義上は
18言語すべてを対象にできる見込みである。ただし、最終的な「対応」は
capture名の存在ではなく、multibyte文字、CRLF、nested comment、raw/multiline/
interpolated string、contextual keywordを含むfixtureの合格で判定すべきである。

## 9. 調査根拠

- `treesitter-queries/c20260604_capture-category-report-simple.md`
- `treesitter-queries/c20260604_capture-category-no-cause-investigation.md`
- `treesitter-queries/c20260604_capture-category-report.md`
- `treesitter-queries/capture-categories.json`
- `treesitter-config.json`
- `src/main/dist/comment/`
- `src/main/dist/reserved/`
- `src/main/dist/grammarsv4/`
- `src/main/java/aleesa/Aleesa.java`
- `src/main/java/aleesa/CommentsRemoverUsingRegex.java`
- `src/main/java/aleesa/PreProcessEase.java`
- `src/main/java/treesitter/TreeSitterExtractor.java`
- `src/main/java/clonedetector/PreProcess.java`
- `treesitter-grammars/tree-sitter-cpp/tree-sitter.json`
- `treesitter-grammars/tree-sitter-typescript/tree-sitter.json`
- `treesitter-grammars/tree-sitter-swift/grammar.js`
- `treesitter-grammars/tree-sitter-agda/grammar.js`

調査対象grammarは`ts-org-official-grammars.md`の2026-06-03 snapshotと、
ローカルに固定された各repository revisionを使用した。
