# CCFinderSW の ANTLR 字句処理に関する技術レポート

## 概要

本調査の結論は、CCFinderSW は対象ソースコードに対して対象言語の ANTLR Lexer/Parser を実行していない、である。`-antlr` は `src/main/dist/grammarsv4/<language>` の g4 ファイルからコメント除去用 regex、予約語 regex、文字列 regex を抽出するモードであり、ソースコード側の Step 1 字句解析は `java.util.regex.Pattern/Matcher` と手書き走査で実行される。

CLI は `build.gradle:13-15` の `mainClassName = 'ccfindersw.CCFSWLauncher'` から始まり、`CCFSWLauncher.main()` が `D` モードを `CloneDetector` に委譲する（`src/main/java/ccfindersw/CCFSWLauncher.java:28-40`）。README/Usage でも `-antlr` は「grammar files から comment removal と identifier identification の情報を抽出」と説明される（`Usage/Run.md:38-40`, `UsageJp/Run.md:38-40`）。

## 結論（RQ1〜RQ3）

**RQ1: ANTLR lexer を実行しているか。** 断定: 実行していない。ANTLR runtime は `ANTLRv4Lexer/ANTLRv4Parser` で g4 ファイルを parse するために使われるだけで、対象ソースコードは `CommentsRemoverUsingRegex` と `PreProcessEase` で処理される。対象言語ごとの `FooLexer.java` を生成・ロード・実行する経路、`Class.forName`/`JavaCompiler`/`org.antlr.v4.Tool` などの動的生成経路は見当たらない。ビルドも `lib/antlr-4.7.1-complete.jar` を同梱するだけで、ANTLR grammar generation task はない（`build.gradle:21-32`, `lib/antlr-4.7.1-complete.jar`）。

**RQ2: 抽出→正規表現化→適用で何が無視/近似されるか。** 断定: mode/action/predicate/state/counter は実行されない。mode 内の lexer rule は通常 rule と同じ `lexerExpList` に収集されるが、現在 mode や mode stack は保持されない。`-> skip`/`-> channel(HIDDEN)`/COMMENT channel はコメント除去 regex の候補として部分対応されるが、`pushMode`/`popMode`/`mode`/`type`/`more` は command 文字列として取り込まれた後、regex 構築前に除去される。semantic predicate と action block は ANTLR 文法として parse されるが、`getRegexList()` では regex 要素を返さないため無視される。

**RQ3: grammars-v4 の危険特徴を検出・扱えているか。** 断定: 現実装が実行時に扱えるのは、コメント規則、単純な予約語リテラル、名前に `String` を含む一部文字列規則、単純な fragment 展開までである。危険特徴の検出自体は grep/AST 走査で可能だが、抽出器は mode/state/predicate/action/counter 依存の lexer 挙動を再現しない。簡易集計では AspectJ/Kotlin/PHP/C#/ANTLR4/XML/HTML/ECMAScript/Lua/Python3 が優先調査候補になる。

## 根拠（コード参照）

実行パイプラインは次の通り。

1. `build.gradle:13-15`, `src/main/java/ccfindersw/CCFSWLauncher.java:28-40`  
   `java -jar ... D ...` で `CloneDetector.start()` を呼ぶ。
2. `src/main/java/clonedetector/CloneDetectorCLIParser.java:78-82`, `262-270`  
   `-antlr <ext-regex>` は `or.setANTLRMode(true)` と `or.setExtensionRegex(...)` だけを設定する。
3. `src/main/java/clonedetector/CloneDetector.java:19-31`  
   `isANTLRMode()` なら `OptionReader.ANTLRInitializer()`、その後 `Lexer` と `NGramFinder` を作る。
4. `src/main/java/clonedetector/OptionReader.java:160-168`  
   `src/main/dist/.../grammarsv4/<language>` 相当を作り、`Aleesa.getGrammar(g4DirectoryPath)` を呼ぶ。
5. `src/main/java/aleesa/Aleesa.java:93-105`  
   `CharStreams.fromFileName(someString)`、`new ANTLRv4Lexer(stream)`、`new CommonTokenStream(lexer)`、`new ANTLRv4Parser(tokens)`、`parser.grammarSpec()` を実行する。ここで parse している `someString` は g4 ファイルである。
6. `src/main/java/aleesa/Aleesa.java:49-63`  
   `skipRegex`、`reservedRegex`、`strRegex` を文字列として確定する。
7. `src/main/java/clonedetector/CloneDetector.java:48-58`, `src/main/java/clonedetector/Lexer.java:40-63`  
   CCFinderSW の Step 1 は `Lexer.searchDirectory()` と `Lexer.doPreProcess()`。
8. `src/main/java/clonedetector/Lexer.java:190-200`  
   ANTLR mode の対象ソースは `CommentsRemoverUsingRegex.getCommentRemover(...)` でコメントを空白化し、`new PreProcessEase(or.als.reservedRegex, or.als.strRegex)` の `tokenizeANTLRAvoidStr()` へ渡す。
9. `src/main/java/aleesa/CommentsRemoverUsingRegex.java:44-67`, `82-118`  
   コメント除去は `Pattern.compile(COM).matcher(source)` または `Pattern.compile(COM + "|" + STR)` の置換。
10. `src/main/java/aleesa/PreProcessEase.java:22-26`, `29-80`, `116-125`  
    文字列 regex は `Pattern.compile(strRegex)`、トークン分割は `[0-9a-zA-Z_]+` と `Matcher.find()`、予約語判定は `str.matches(reservedRegex)`。
11. `src/main/java/clonedetector/CCFXPrepOutput.java:35-140`, `src/main/java/clonedetector/CCFXPrepReload.java:24-108`, `src/main/java/clonedetector/NGramFinder.java:126-159`  
    token/preList は `.ccfxprepdir/...ccfxprep` に出力され、読み戻され、hash/N-gram 化される。

重要な断片:

```java
// src/main/java/aleesa/Aleesa.java:101-105
ANTLRv4Lexer lexer = new ANTLRv4Lexer(stream);
CommonTokenStream tokens = new CommonTokenStream(lexer);
ANTLRv4Parser parser = new ANTLRv4Parser(tokens);
ANTLRv4Parser.GrammarSpecContext a = parser.grammarSpec();
explore(a, 0, false);
```

```java
// src/main/java/clonedetector/Lexer.java:190-200
String removedSource = or.als.isRecursive
        ? CommentsRemoverUsingRegex.getCommentRemoverRecursive(...)
        : CommentsRemoverUsingRegex.getCommentRemover(...);
PreProcessEase ppe = new PreProcessEase(or.als.reservedRegex, or.als.strRegex);
ppe.tokenizeANTLRAvoidStr(removedSource);
```

## 抽出器の仕様まとめ

| ANTLR 要素 | 扱い | 根拠 |
| --- | --- | --- |
| g4 parse | 対応。ANTLR runtime で ANTLR v4 grammar 自体を parse | `src/main/java/aleesa/Aleesa.java:93-105` |
| lexer rule 収集 | 対応。`LexerRuleSpecContext` から rule 名と `getRegexList()` を保存 | `src/main/java/aleesa/Aleesa.java:161-172` |
| fragment | 部分対応。fragment 名は記録し、予約語化から除外。参照先としては展開 | `src/main/java/aleesa/Aleesa.java:168-171`, `227-233`, `280-316` |
| lexer mode | 近似/無視。`modeSpec` は parse されるが、`explore()` は全 mode の rule を平坦に収集し、現在 mode を持たない | `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.g4:127-129`, `src/main/java/aleesa/Aleesa.java:147-180` |
| `pushMode`/`popMode`/`mode(...)` | 無視。command として `->...` 文字列化後、regex 構築時に削除 | `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.java:3077-3088`, `src/main/java/aleesa/Aleesa.java:252-257`, `323-324` |
| `-> skip`, `-> channel(HIDDEN)` | 部分対応。最後の command を見て skip/comment regex 候補にする | `src/main/java/aleesa/Aleesa.java:236-270` |
| `-> channel(COMMENT...)` | 部分対応。正規表現で COMMENT channel を検出 | `src/main/java/aleesa/Aleesa.java:238-247` |
| `-> type`, `-> more` | 無視。command として削除され、token type/more の意味は実行されない | `src/main/java/aleesa/Aleesa.java:252-257`, `323-324` |
| semantic predicate `{...}?` | 無視。`actionBlock QUESTION?` は文法上 parse されるが `LexerElementContext.getRegexList()` は action を返さない | `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.g4:233-238`, `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.java:2798-2815` |
| action `{...}` | 無視。上と同じ。`@lexer::members` などの状態変数も抽出されない | `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.g4:107-121`, `233-238` |
| rule reference | 部分対応。`TOKEN_REF` は rule 名としてリストに入り、`lexerExpList` 内なら再帰的に展開。ただし cycle は `keyList` で打ち切る | `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.java:4695-4715`, `src/main/java/aleesa/Aleesa.java:210-224`, `312-316` |
| recursive comment pattern | 特殊近似。特定形の自己再帰コメントだけ negative lookahead へ置換し、コメント除去を固定点まで反復 | `src/main/java/aleesa/Aleesa.java:280-302`, `src/main/java/aleesa/CommentsRemoverUsingRegex.java:82-118` |
| `.` | 近似。skip regex では `.` を `[\s\S]` に置換し、Java regex の改行非一致問題を回避。ただし文脈なし一括置換 | `src/main/java/aleesa/Aleesa.java:263-268` |
| `~` 否定 | 近似。`((?!X)[\s\S])` へ変換 | `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.java:4165-4183` |
| range `'a'..'z'` | 対応。`[a-z]` へ変換 | `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.java:4612-4623` |
| non-greedy `*?` など | 部分対応。`ebnfSuffix().getText()` をそのまま追加 | `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.g4:302-306`, `src/main/java/aleesa/ANTLRv4Parser/ANTLRv4Parser.java:2798-2812` |
| 予約語抽出 | 近似。非 fragment の単一引用リテラルを拾い、`specialRegex` に合う単純語だけ `reservedRegex` へ | `src/main/java/aleesa/Aleesa.java:35-40`, `115-118`, `156-159` |
| 文字列抽出 | 近似。rule 名が `string` 風で、単純語でないものを `strRegex` 候補にする | `src/main/java/aleesa/Aleesa.java:238-240`, `272-275`, `124-144` |

## grammars-v4 側の危険特徴量

簡易走査対象は実体パス `src/main/dist/grammarsv4`（55 g4 ファイル）。grep で十分なものと AST 化すべきものを分ける。

| 特徴量 | 検出方法 | grep で十分か | 代表候補 |
| --- | --- | --- | --- |
| `mode` 定義 | `^\s*mode\s+\w+\s*;` | 概数は grep で十分 | AspectJ `AspectJLexer.g4:107-136`, Kotlin `KotlinLexer.g4:330`, PHP `PhpLexer.g4:148-220`, XML `XMLLexer.g4:52,90` |
| `pushMode`/`popMode`/`mode(...)` | `\b(pushMode|popMode|mode)\s*\(` | grep で十分 | Kotlin `KotlinLexer.g4:44-46`, `332-384`, PHP `PhpLexer.g4:133-140`, XML `XMLLexer.g4:45-63` |
| `->` command | `->\s*(skip|channel|more|type|mode|pushMode|popMode)` | grep で十分。ただし `->` リテラルと区別するなら AST | Kotlin `KotlinLexer.g4:332-459`, C# `CSharpLexer.g4:21-28`, XML `XMLLexer.g4:47,93` |
| action `{...}` | lexer rule 内の action block | grep は誤検出多。ANTLR grammar parser/AST で lexer rule 内だけ抽出すべき | PHP `PhpLexer.g4:136-177`, C# `CSharpLexer.g4:241-253`, Python3 `Python3.g4:38-85` |
| predicate `{...}?` | lexer rule 内の `actionBlock QUESTION` | AST 推奨 | ECMAScript `ECMAScript.g4:780-782`, `861-912`; Java9 `Java9.g4:1830-1849`; PHP `PhpLexer.g4:141-143`, `222-223`, `425-429` |
| state/counter | `@lexer::members`, `nextToken`, `emit`, stack/counter 変数 | grep で候補、AST/手読みによる確認が必要 | Python3 `Python3.g4:38-85`, C# `CSharpLexer.g4:7-17`, PHP `PhpLexer.g4:158-177` |
| 自己/相互 rule reference | lexer rule graph を作り SCC/自己辺を検出 | AST 推奨。grep は文字列/char set に弱い | Kotlin `DelimitedComment` (`KotlinLexer.g4:22-24`), Lua `NESTED_STR` (`Lua.g4:239-246`) |
| 開始側情報を終了側で照合する型 | rule graph + 対称 literal (`= Rule =`, heredoc marker, bracket depth) を検出 | 方針は AST 必須に近い | Lua 長括弧 `Lua.g4:239-246`, PHP heredoc `PhpLexer.g4:425-450` |

当たりが多そうな上位候補（簡易スクリプトで mode/action/predicate/command/self-reference を加点）: AspectJ, Kotlin, PHP, ANTLR4, CSharp, ECMAScript, HTML, XML, Objective-C, Swift3, Lua, Python3。これは「危険特徴量が多い」候補であり、実際の CCFinderSW 誤トークン化率はサンプル実行で別途測る必要がある。

## 次にやるべき調査タスク

1. `src/main/dist/grammarsv4` を ANTLR v4 grammar parser で parse し、lexer rule 単位で `mode`, command, action, predicate, fragment reference graph を JSON/TSV に出す。
2. `Aleesa` の出力 `skipRegex/reservedRegex/strRegex` を言語ごとに保存し、g4 の危険特徴量と対応表を作る。
3. 危険候補（Kotlin/PHP/C#/ECMAScript/Lua/Python3/XML/HTML）に対し、ANTLR 本来の token stream と CCFinderSW の `.ccfxprep` token を比較する。
4. 特に Lua 長括弧、PHP heredoc/interpolation、Kotlin nested comment/string interpolation、Python indentation token、C# interpolated verbatim string をミニマム例で検証する。
5. 抽出器の限界を「仕様」として固定するなら、mode/action/predicate 依存 grammar を事前に unsupported と判定する lint を入れる。

## コマンド実行案

```bash
rg "org\\.antlr\\.v4\\.runtime|CharStreams|CommonTokenStream|new .*Lexer|new .*Parser" -n src/main/java build.gradle
rg "Pattern\\.compile|java\\.util\\.regex|Matcher|replaceAll|split\\(" -n src/main/java
rg "tokenizeAFileANTLR|CommentsRemoverUsingRegex|PreProcessEase|skipRegex|reservedRegex|strRegex" -n src/main/java
rg -n -- "-antlr|ANTLR mode|grammarsv4|ANTLRInitializer|getGrammar" src/main/java Usage UsageJp README.md READMEJP.md run-test-sample/README.md
rg --files src/main/dist/grammarsv4 -g '*.g4' | wc -l
rg "\\bmode\\b|pushMode|popMode" -n src/main/dist/grammarsv4
rg -n -- "->\\s*(skip|channel|more|type|mode|pushMode|popMode)" src/main/dist/grammarsv4
rg "\\{[^\\n;]*\\}\\?" -n src/main/dist/grammarsv4
rg "@lexer::members|nextToken\\(|emit\\(|Stack<|Deque|counter|level|indent|opened" -n src/main/dist/grammarsv4
rg "LongBracket|NESTED_STR|HereDoc|heredoc|<<<|\\[.*=\\*.*\\]" -n src/main/dist/grammarsv4
./gradlew clean build
java -jar build/libs/CCFinderSW-1.0.jar D -d run-test-sample/antlr/lua -l lua -antlr lua -ccfsw pair -o /tmp/lua_pair
```

簡易スクリプト方針: g4 から `fragment? TOKEN_REF ':' ... ';'` を切り出し、文字列リテラル/コメント/lexer char set をマスクした上で、(1) `modeSpec`、(2) `lexerCommands`、(3) `actionBlock`/`actionBlock?`、(4) rule reference graph の SCC、(5) `NESTED_STR`/`HereDoc`/`'= Rule ='` 型を TSV 出力する。grep は候補抽出には十分だが、action/predicate と再帰参照は AST または少なくともマスク付き parser が必要。
