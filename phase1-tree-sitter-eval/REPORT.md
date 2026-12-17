# Phase 1 失敗事例の tree-sitter 版再検証

調査日: 2026-07-02

## 1. 結論

Phase 1 と同じ最小再現コードを CCFinderSW の tree-sitter モードへ入力した。
判定基準は次のとおりである。

- `○`: Phase 1 で失敗した対象分類が、upstream query と現行 CCFinderSW 実行系で期待どおり得られた。
- `△`: parser は正しく認識し、標準 capture 名を付ければ得られるが、upstream query または現行設定だけでは完結しない。
- `×`: 同じ最小再現コードで期待する分類を得られない、または実行可能な grammar がない。

| 言語 | Phase 1 失敗類型 | tree-sitter | 解決/未解決の理由 |
| --- | --- | --- | --- |
| C# | ① mode/state + ③(ii) fragment/変換 | ○ | `interpolated_string_expression` 全体が `@string`。external scanner が interpolation stack、brace 数、quote 数を保持する。 |
| CSS3 | ③(i) 検出名ミスマッチ | ○ | `"@media" @keyword` が明示され、`media` が `r_media` になった。固定 token と query による解決であり、この事例では scanner は本質でない。 |
| Kotlin | ① string mode | ○ | `"a // not comment"` 全体が `@string` となり、内部の `//` は除去されない。external scanner が文字列 delimiter stack と interpolation を扱う。 |
| Lua | ② `=` 計数 + ③(ii) fragment 展開 | ○ | long comment 全体 `[4,15)` が `@comment`。external scanner が `level_count` を保持して `[=[` と `]=]` を対応させる。 |
| PHP | ① PHP/HTML/comment/heredoc mode | ○ | line comment のみ除去され、heredoc は全体が `@string`。external scanner が開始時の heredoc 識別子を保存し終端と比較する。 |
| Prolog | ③(i) 検出名ミスマッチ | △ | parser は `'abc'` を `quoted_atom` として認識するが、upstream に highlight query がない。1 行の custom query `(quoted_atom) @string` では解決した。 |
| Protocol Buffers 3 | ③(i) 検出名ミスマッチ | × | query には `(string) @string` があるが、`syntax = "proto3";` の `"proto3"` は grammar 上の匿名固定 token で `string` node にならない。`syntax` だけが `@keyword`。 |
| Rexx | ② nested comment + ③(ii) 再帰 fragment | × | この環境と確認した parser 一覧に実行可能な Rexx grammar/highlight query がなく、tree-sitter 版を実行できない。 |

結果は `○ 5 / △ 1 / × 2` である。重点対象の ③(i) は、CSS3 はそのまま解決、
Prolog は capture 名を付ける custom query が必要、Protocol Buffers 3 は既存 query の
分類漏れにより未解決だった。したがって、標準 capture 名は CCFinderSW 側の
ルール名 heuristic を不要にするが、upstream query が対象 node/token を capture
していることまでは保証しない。

## 2. 実行環境

| 項目 | 値 |
| --- | --- |
| OS | Ubuntu 22.04 |
| CCFinderSW | `770c4714b0f285fe2885077ade17b0b629125ebf`、dirty worktree |
| 実行 JAR SHA-256 | `461d751ff386a621c804808edb324a2b5a97020ba899ffce5524ed8e741a6a52` |
| Java | OpenJDK `17.0.19` |
| Gradle | `4.10` |
| tree-sitter CLI/core | `0.26.8` |
| grammars-v4 2017 | `6305cd8abbd1006f67e94af8f8f071ce4c888b18` |
| grammars-v4 latest 比較対象 | `994628b6d261f5313b72e76039818549352684ce`、2026-06-29 |
| Phase 1 ログ | `/tmp/ccfsw_grammars/logs/{2017-clean,latest-clean}/` |

Phase 1 対象 grammar は次の commit で固定した。scanner は同じ grammar repository の
同じ commit に含まれる。

| 言語 | grammar commit | 日付 | external scanner | query SHA-256 |
| --- | --- | --- | --- | --- |
| C# | `cac6d5fb595f5811a076336682d5d595ac1c9e85` | 2026-04-14 | `src/scanner.c` | `ab8a9930aeeee70fa2dbfde82e4763170b7e826bc642338ad0683772c20c060f` |
| CSS | `dda5cfc5722c429eaba1c910ca32c2c0c5bb1a3f` | 2025-09-28 | `src/scanner.c` | `23f7948a3817a0d06d7120158c3bee4ec5b58daa77e524985a4738b364db17b2` |
| Kotlin | `c8ac3d2627240160b999a2c100de3babbdb8f419` | 2026-06-02 | `src/scanner.c` | `34523c8d1508a3932095f1e591aa866c1abc0a046bcc569f9d92642327d9c152` |
| Lua | `10fe0054734eec83049514ea2e718b2a56acd0c9` | 2026-02-26 | `src/scanner.c` | `d2625fb712357f86386878602d18845f9f3e90fee81f02a5ecd87be6512918d1` |
| PHP | `3f2465c217d0a966d41e584b42d75522f2a3149e` | 2026-03-19 | `php/src/scanner.c` + `common/scanner.h` | `a2a7367659cff3b4be09961c8117d69a9b8703bfc266f8092e089b1760f197e9` |
| Prolog | `c246cf2bf36590a3cb4de380205376d3c46208e8` | 2023-12-23 | なし | custom: `2ffc9a658fede2a8f5e5c9bfec9fed3086dec358517a31914f4eee48e21330de` |
| Proto | `e9f6b43f6844bd2189b50a422d4e2094313f6aa3` | 2023-08-02 | なし | `6d5c47bdfeccf1f3c2c815151987674703c5b69a2fe6575650ac8c8939ea3b55` |

Kotlin、Prolog、Proto は `/tmp/ccfsw_ts_phase1_grammars/` に上記 commit を clone して実行した。

## 3. 実行方法

各 fixture は `samples/<language>/case.*` にある。CCFinderSW は次の形で実行した。

```bash
java \
  -Dccfindersw.repo.dir=/media/workspace/master/CCFinderSW/phase1-tree-sitter-eval \
  -jar build/libs/CCFinderSW-1.0.jar D \
  -d phase1-tree-sitter-eval/samples/<language> \
  -l <language-key> -ts <extension> \
  -ccfsw set -o phase1-tree-sitter-eval/results/<language>
```

コメント範囲とコメント除去後 source は `TreeSitterProbe.java`、識別子変換後は
`NormalizedPrepProbe.java` で検証した。後者は `.ccfxprep` の token type を
CCFinderSW 本体の `TokenName.getNewHash(true, token)` に渡し、既存定数
`$ALL-FICTION`、`&DEVIL-STYLE`、`=HUNDRED-GAUNTLET` を表示する。

以下の「token」は `.ccfxprep` の第 3 列を順に並べた実データである。

## 4. Phase 1 各事例の実データ

### 4.1 C#

入力:

```csharp
class C { void M(){ var s = $"a {1} b"; } }
```

query 結果:

```text
comments=0
strings:  [28,38) `$"a {1} b"`; [28,29) `$`（重複 capture）
reserved: [0,5) `class`; [20,23) `var`
```

コメント除去後は入力と同一。

```text
token:
r_class id|C (brace id|void id|M (paren )paren (brace r_var id|s s_= l_string|$"a {1} b" suffix:semicolon )brace )brace eof

識別子変換後:
r_class $ALL-FICTION (brace $ALL-FICTION $ALL-FICTION (paren )paren (brace r_var $ALL-FICTION s_= &DEVIL-STYLE suffix:semicolon )brace )brace eof
```

ANTLR 版は method body の一部まで `STRING` 化したが、tree-sitter 版は補間文字列の
10 byte だけを 1 個の `l_string` にした。parse tree には
`interpolated_string_expression [28,38)` と、その内部の `interpolation` がある。

注意: `void` は upstream query で `@type.builtin` であり、現行
`capture-categories.json` は reserved に含めないため `id|void` になった。
これは Phase 1 の文字列失敗とは別の、highlight 分類と CCFinderSW 予約語定義の差である。

### 4.2 CSS3

入力:

```css
@media screen { a { color: red; } }
```

query 結果:

```text
comments=0
strings=0
reserved: [0,6) `@media`
```

コメント除去後は入力と同一。

```text
token:
s_@ r_media id|screen (brace id|a (brace id|color s_: id|red suffix:semicolon )brace )brace eof

識別子変換後:
s_@ r_media $ALL-FICTION (brace $ALL-FICTION (brace $ALL-FICTION s_: $ALL-FICTION suffix:semicolon )brace )brace eof
```

ANTLR 版の空 reserved regex により `media` は `IDENT` だった。tree-sitter-css の
query は `"@media" @keyword` を明示するため `r_media` になった。
`@` と `media` が CCFinderSW lexer では別 token になる点は既存字句分割仕様であり、
予約語分類自体は成功している。

### 4.3 Kotlin

入力:

```kotlin
val s = "a // not comment"
val x = 1
```

query 結果:

```text
comments=0
strings:  [8,26) `"a // not comment"`
reserved: [0,3) `val`; [27,30) `val`
```

コメント除去後:

```kotlin
val s = "a // not comment"
val x = 1
```

```text
token:
r_val id|s s_= l_string|"a // not comment" r_val id|x s_= l_int|1 eof

識別子変換後:
r_val $ALL-FICTION s_= &DEVIL-STYLE r_val $ALL-FICTION s_= =HUNDRED-GAUNTLET eof
```

ANTLR 版は string regex が `"+` となり、文字列内の `//` 以降をコメントとして消した。
tree-sitter 版では string range が先に確定し、`// not comment` は保持された。

### 4.4 Lua

入力:

```lua
a=1
--[=[
x
]=]
b=2
```

query 結果:

```text
comments: [4,15) `--[=[\nx\n]=]`
strings=0
reserved=0
```

コメント除去後。`·` は実際の空白を可視化したもの。

```text
a=1
·····
·
···
b=2
```

```text
token:
id|a s_= l_int|1 id|b s_= l_int|2 eof

識別子変換後:
$ALL-FICTION s_= =HUNDRED-GAUNTLET $ALL-FICTION s_= =HUNDRED-GAUNTLET eof
```

ANTLR 版では long comment が一切除去されなかった。Lua scanner の
`scan_block_start` が `=` の個数を `level_count` に保存し、
`scan_block_end` が同じ個数の終了 delimiter を要求するため解決した。

### 4.5 PHP

入力:

```php
<?php
$x = 1; // comment
$y = <<<TXT
hi
TXT;
echo $y;
?>
```

query 結果:

```text
comments: [14,24) `// comment`
strings:  [30,43) `<<<TXT\nhi\nTXT`（ほかに body の重複 capture 2 件）
reserved: [45,49) `echo`
```

コメント除去後:

```php
<?php
$x = 1;           
$y = <<<TXT
hi
TXT;
echo $y;
?>
```

```text
token:
s_< s_? id|php s_$ id|x s_= l_int|1 suffix:semicolon s_$ id|y s_= l_string|<<<TXT&n;hi&n;TXT suffix:semicolon r_echo s_$ id|y suffix:semicolon s_? s_> eof

識別子変換後:
s_< s_? $ALL-FICTION s_$ $ALL-FICTION s_= =HUNDRED-GAUNTLET suffix:semicolon s_$ $ALL-FICTION s_= &DEVIL-STYLE suffix:semicolon r_echo s_$ $ALL-FICTION suffix:semicolon s_? s_> eof
```

ANTLR 版は source 全体を空白化して `[ZERO:eof]` になった。PHP scanner は
開始時に読んだ heredoc tag `TXT` を `Heredoc.word` に保存し、
serialize/deserialize を含む状態として終端行と比較する。

### 4.6 Prolog

入力:

```prolog
p('abc').
```

upstream grammar の parse tree:

```text
compound_term
  functional_notation
    atomic
      quoted_atom [2,7)
```

この commit には upstream `queries/highlights.scm` がないため、次の custom query を使った。

```scheme
(quoted_atom) @string
```

query 結果:

```text
comments=0
strings: [2,7) `'abc'`
reserved=0
```

```text
token:
id|p (paren l_string|'abc' )paren s_. eof

識別子変換後:
$ALL-FICTION (paren &DEVIL-STYLE )paren s_. eof
```

ANTLR 版の `strRegex` 空/NPE は回避できた。ただし upstream query だけでは実行不能であり、
追加した 1 行の言語別 query が必要なので `△` とした。

### 4.7 Protocol Buffers 3

入力:

```proto
syntax = "proto3";
```

query 結果:

```text
comments=0
strings=0
reserved: [0,6) `syntax`
```

コメント除去後は入力と同一。

```text
token:
r_syntax s_= s_" id|proto3 s_" suffix:semicolon eof

識別子変換後:
r_syntax s_= s_" $ALL-FICTION s_" suffix:semicolon eof
```

期待値は `"proto3"` 全体が `l_string` になることである。しかし grammar は

```javascript
syntax: $ => seq('syntax', '=', choice('"proto3"', '"proto2"'), ';')
```

と定義し、parse tree も `(syntax [0,0]-[0,18])` だけである。query の
`(string) @string` は通常の string node には効くが、この匿名固定 token には効かない。
ANTLR のルール名ミスマッチとは原因が変わったものの、同じ最小コードの期待値は満たさない。

### 4.8 Rexx

入力:

```rexx
say 1 /* outer /* inner */ end */ say 2
```

ANTLR 版は source 全体を除去し `[ZERO:eof]` になった。tree-sitter 側は、ローカル grammar
群、追加 clone 群、確認した parser 一覧のいずれにも Rexx grammar/highlight query がなく、
CCFinderSW tree-sitter モードを実行できなかった。

したがって comment 除去後、token、識別子変換後の tree-sitter 実データは生成されていない。
将来 grammar が得られた場合は、nested block comment が scanner または grammar で実装され、
`@comment` が外側全体を返すことを最初の合格条件とする。

## 5. なぜ解決したか

ANTLR 自体と tree-sitter の単純比較ではない。差は CCFinderSW が ANTLR grammar を
実行せず、`.g4` の rule を単一 Java regex へ変換していることにある。

| 仕組み | ANTLR regex 抽出版 | tree-sitter 版 |
| --- | --- | --- |
| 対象 source の解析 | grammar から regex を事前生成 | source を実 parser で解析 |
| mode/state | 平坦化時に失われる | parser state と external scanner state を利用 |
| delimiter 計数 | 単一 regex への近似が必要 | scanner の整数/stack として保持可能 |
| 動的終端 | 固定 regex では困難 | PHP heredoc tag のように source から読み保存可能 |
| 分類方法 | rule 名、channel、literal から heuristic 推定 | parse 後の node/token に query が `@comment/@string/@keyword` を明示 |
| 実範囲 | regex の優先順位と一致範囲 | query capture の byte range |

ただし external scanner は万能な必須条件ではない。CSS3 は固定 token と query だけで解決し、
Prolog は parser node と custom query で解決した。一方 Proto は parser が構文を認識していても
query 対象 node がないため失敗した。正確な説明は「parser/scanner が構文を認識し、その結果を
query が CCFinderSW の 3 分類へ写像する」である。

## 6. 追加実装なしに改善できる言語

中間集計の厳格な 18 言語では、現行 production 設定は完全 8、部分 1（C++）だった。
今回、Java 実装を変更せず評価用 `treesitter-config.json` に登録するだけで、次の 6 言語を
CCFinderSW の tree-sitter モードへ通した。QL は広義対象として別枠にした。

| 言語 | grammar commit | 実行 capture | `.ccfxprep` の確認 | 判定 |
| --- | --- | --- | --- | --- |
| Bash | `a06c2e4415e9bc0346c6b86d401879ffb44058f7` | `if/then/fi @keyword`, `"x" @string`, `# comment @comment` | `r_if ... l_string|"x" ... r_fi`、comment 消失 | 設定追加のみで ○ |
| Haskell | `0975ef72fc3c47b530309ca93937d7d143523628` | `module @keyword.import`, `where @keyword`, `"x" @string`, `-- comment @comment` | `r_module ... r_where ... l_string|"x"` | 設定追加のみで ○ |
| Julia | `e0f9dcd180fdcfcfa8d79a3531e11d99e79321d3` | `function/end @keyword.function`, `"x" @string`, `# comment @comment` | `r_function ... l_string|"x" ... r_end` | 設定追加のみで ○ |
| OCaml | `59e2b9f63526db8b95cf59dde6b2402ec2e48b52` | `let @keyword`, `"x" @string`, `(* comment *) @comment` | `r_let ... l_string|"x"` | 設定追加のみで ○ |
| Ruby | `ad907a69da0c8a4f7a943a7fe012712208da6dee` | `class/end @keyword`, `"x" @string`, `# comment @comment` | `r_class ... l_string|"x" r_end` | 設定追加のみで ○ |
| Rust | `77a3747266f4d621d0757825e6b11edcbf991ca5` | `fn/let @keyword`, `"x" @string`, `// comment @comment` | `r_fn ... r_let ... l_string|"x"` | 設定追加のみで ○ |
| QL（広義） | `1fd627a4e8bff8c24c11987474bd33112bead857` | `import/from/where/select @keyword`, `"x" @string`, `// comment @comment` | 4 keyword、1 string、comment 消失 | 設定追加のみで ○ |

この 6 言語を production 設定へ同様に追加した場合、厳格 18 言語の完全対応は
`8/18` から `14/18` へ増える。全件ではない。

### 6.1 query 継承・合成

| 言語 | upstream の再利用指定 | 実行結果 | 現行 CCFinderSW で自動利用可能か |
| --- | --- | --- | --- |
| C++ | `tree-sitter.json`: C query + C++ query | C++ query は raw string、C query は `const/return` と real comment を capture | ×。`TreeSitterExtractor` は query path 1 個だけを実行する。 |
| TypeScript | `tree-sitter.json`: TypeScript query + JavaScript query | TS query は型、JS query は `const`、`"x"`、comment を capture | ×。同じく複数 query 合成が必要。 |
| Objective-C | `queries/highlights.scm`: `; inherits: c` | own query の直接実行では継承されず、C query を別実行すると `@"x"` と comment を capture | ×。現行 extractor は `; inherits:` を解釈しない。 |

実測 fixture:

```text
C++ own:        R"(// not comment)" @string
C query on C++: const/return @keyword; // comment @comment

TypeScript own: string @type.builtin
JS query on TS: const @keyword; "x" @string; // comment @comment

Objective-C own: 対象 3 capture は 0
C query on ObjC: @"x" @string; // comment @comment
```

したがって「upstream の公式構成では追加 query の再利用により改善する」は実証できたが、
「現行 CCFinderSW が追加実装なしで inherits/配列を自動処理する」は否定された。
Java を変更しない代替策として query ファイルを事前結合して 1 path として登録する方法はあるが、
言語登録だけで済む 6 言語とは区別すべきである。

query 合成対応まで実装すれば C++ と TypeScript が加わり、公式 query 定義上は
`16/18` が完全になる。残る Agda は string capture 不足、Swift は upstream highlight
query 不在であり、全件改善には custom query または grammar/query 改修が必要である。

## 7. parse node 名と capture 名の比較

同じ「予約語・文字列・コメント」でも parse tree の node 名と粒度は言語ごとに異なる。
一方、query 出力は 3 言語すべてで同じ prefix に揃った。

| 分類 | C# parse tree | Kotlin parse tree | Lua parse tree | query capture |
| --- | --- | --- | --- | --- |
| 予約語 | `class_declaration` 内の匿名 token `class` | `binding_pattern_kind` の範囲 `val` | `variable_declaration` 内の匿名 token `local` | `@keyword` |
| 文字列 | `string_literal` + `string_literal_content` | `string_literal` + `string_content` | `string` + `string_content` | `@string` |
| コメント | `comment` | `line_comment` | `comment` + `comment_content` | `@comment` |

実行 capture:

```text
C#:     class @keyword; "x" @string; // comment @comment
Kotlin: val @keyword;   "x" @string; // comment @comment
Lua:    local @keyword; "x" @string; -- comment @comment
```

予約語は named node ですらない場合があり、node 名の共通化だけで多言語対応するのは難しい。
highlight query が言語別の CST 差を吸収し、CCFinderSW は capture prefix だけを共通処理できる。

## 8. tree-sitter 側の初期限界リスト

今回確定した Phase 3/将来調査入力は次のとおりである。

1. Prolog: upstream highlight query がなく、custom query が必要。
2. Proto: `syntax = "proto3";` の匿名固定 token が `@string` にならない。
3. Rexx: 実行可能な grammar/query がない。
4. C# 予約語: `void` など `@type.builtin` は現行 reserved prefix の対象外。
5. C++/TypeScript/Objective-C: upstream の query 合成・継承を現行 extractor が再現しない。
6. 重複 capture: C# interpolation start や PHP heredoc body のように親子範囲が重複する。
7. 現行実装は tree-sitter の byte column を Java `String` index として扱うため、
   capture より前に UTF-8 multibyte 文字がある fixture は別途必要。

## 9. 成果物

- Phase 1 fixture: `phase1-tree-sitter-eval/samples/`
- CCFinderSW 出力: `phase1-tree-sitter-eval/results/`
- `.ccfxprep`: 各 fixture directory の `.ccfxprepdir/`
- query/range probe: `phase1-tree-sitter-eval/TreeSitterProbe.java`
- 正規化 probe: `phase1-tree-sitter-eval/NormalizedPrepProbe.java`
- Prolog custom query: `phase1-tree-sitter-eval/queries/prolog-ccfsw.scm`
- 評価用 grammar registry: `phase1-tree-sitter-eval/treesitter-config.json`
- node/capture fixture: `phase1-tree-sitter-eval/node-capture/`
- query 継承/合成 fixture: `phase1-tree-sitter-eval/inheritance/`
- 設定追加だけで動く言語の fixture: `phase1-tree-sitter-eval/config-only/`
