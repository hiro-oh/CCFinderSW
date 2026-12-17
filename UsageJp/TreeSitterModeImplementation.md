# tree-sitter モード実装差分詳細

この文書は、現在の `git diff` と新規追加ファイルを確認し、tree-sitter モード追加に伴って各ファイルでどのような実装・改良・新規作成が行われたかをファイル単位で整理したものです。

## 全体像

今回の変更では、既存の通常モードと ANTLR モードを残したまま、第3の解析モードとして tree-sitter モードを追加しています。

従来の通常モードは、`comment/<lang>_comment.txt` と `reserved/<lang>_reserved.txt` を読み、`PreProcess` がコメント・文字列・予約語を判定していました。ANTLR モードは `.g4` から `Aleesa` がコメント・予約語・文字列リテラル用の正規表現を生成し、`PreProcessEase` で字句化していました。

tree-sitter モードでは、`tree-sitter query` の capture 結果から「コメント範囲」「文字列範囲」「予約語範囲」を取り出し、その範囲情報を既存の `PreProcess` に注入します。N-gram 検出や clone pair/set の後段処理は変更せず、字句化前のコメント・文字列・予約語判定だけを tree-sitter ベースへ差し替える構成です。

大まかな処理の流れは次の通りです。

1. CLI で `-ts <ext-regex>` を受け取る。
2. `CloneDetector` が tree-sitter モードの初期化へ分岐する。
3. `OptionReader` が `treesitter-config.json` と `capture-categories.json` を読み、`TreeSitterExtractor` を構築する。
4. `Lexer` が対象ファイルごとに `TreeSitterExtractor.extract()` を呼び、tree-sitter query の結果を `TreeSitterRanges` として得る。
5. `PreProcess` に `TreeSitterRanges` を注入し、既存のトークナイズ処理を範囲ベース判定付きで実行する。
6. 既存と同じ `CCFXPrepOutput`、N-gram、clone detection、formatter に流す。

## `build.gradle`

### 変更内容

Jackson Databind の依存関係が追加されています。

```gradle
compile 'com.fasterxml.jackson.core:jackson-databind:2.15.2'
```

### 実装上の意味

tree-sitter モードでは、プロジェクトルートの `treesitter-config.json` と `treesitter-queries/capture-categories.json` を JSON として読み込みます。これらの読み込みは新規クラス `GrammarRegistry` と `CaptureCategories` が担当しており、その実装で Jackson の `ObjectMapper` と `TypeReference` を使っています。

従来の CCFinderSW は、通常モードの設定を独自テキストファイルとして読み、ANTLR モードでは `.g4` を解析していました。今回の変更により、tree-sitter モードだけは JSON ベースの設定を持つため、JSON parser の依存が必要になっています。

## `src/main/java/clonedetector/CloneDetector.java`

### 変更内容

起動時の初期化分岐が、従来の2分岐から3分岐に拡張されています。

変更前は `or.isANTLRMode()` の真偽だけで、通常モードか ANTLR モードかを選んでいました。変更後は最初に `or.isTreeSitterMode()` を確認し、tree-sitter モードの場合は `or.treeSitterInitializer()` を呼びます。

### 実装された処理

- tree-sitter モード:
  - `OptionReader.treeSitterInitializer()` を呼ぶ。
  - `treesitter-config.json`、`capture-categories.json`、grammar/query の解決をここで済ませる。
- ANTLR モード:
  - 従来通り `OptionReader.ANTLRInitializer()` を呼ぶ。
- 通常モード:
  - 従来通り `OptionReader.readCommentReservedFiles()` を呼ぶ。

### 改良点

初期化処理全体が `try-catch` で囲まれています。tree-sitter モードでは JSON ファイルの欠落、language key 未登録、query ファイル欠落など、初期化時に発生し得る例外が増えるため、例外を表示して `System.exit(1)` で終了する入口が追加されています。

この変更により、後段の `Lexer` や `CloneDetector` が不完全な設定のまま動くことを避ける構成になっています。

## `src/main/java/clonedetector/CloneDetectorCLIParser.java`

### 変更内容

tree-sitter モード用の CLI オプション `-ts` / `--treesitter` が追加されています。

### 実装された処理

新規フィールドとして `private final String ts = "ts";` が追加されました。`addOptions()` では次のような説明付きで `-ts` オプションを登録しています。

- `-ts <ext-regex>` は対象ファイル拡張子の正規表現。
- 実際の grammar/query は `-l <language-key>` を使って `treesitter-config.json` から解決する。
- `java`、`java-custom`、`cpp` の例がヘルプに追加されている。

`commandline()` 側では、`-ts` が指定された場合に次の処理を行います。

1. 引数が空でないか確認する。
2. `-antlr` と同時指定されていないか確認する。
3. `tree-sitter mode` と表示する。
4. `OptionReader.setTreeSitterMode(true)` を呼ぶ。
5. `OptionReader.setExtensionRegex()` に `-ts` の引数を保存する。

### 改良点

`-antlr` と `-ts` の相互排他チェックが入っています。ANTLR モードと tree-sitter モードはいずれも「通常の comment/reserved ファイルを使わない特殊な字句化モード」なので、同時指定されると初期化経路と字句化経路が矛盾します。このため CLI parser の段階で止める実装になっています。

## `src/main/java/clonedetector/OptionReader.java`

### 変更内容

tree-sitter モードの状態と初期化処理が追加されています。

### 追加されたフィールド

```java
private boolean treeSitterMode = false;
public TreeSitterExtractor tsExtractor;
```

`treeSitterMode` は CLI で `-ts` が指定されたことを保持するフラグです。`tsExtractor` はファイルごとに tree-sitter query を実行するためのオブジェクトで、`Lexer` から参照されます。

### 追加された getter/setter

```java
public boolean isTreeSitterMode()
public void setTreeSitterMode(boolean b)
```

`CloneDetector`、`Lexer`、`searchDirectory()` がモード判定に使います。

### `treeSitterInitializer()` の実装

tree-sitter モード用の初期化メソッドが追加されています。このメソッドの責務は、通常モードの comment/reserved ファイル読み込みや ANTLR モードの `.g4` 解析の代わりに、tree-sitter 用の設定を構築することです。

処理内容は次の通りです。

1. `extensionMapTrueEnd` に `-ts` で渡された拡張子正規表現と `-l` の language key を登録する。
2. `PreProcess` が `languageRuleMap` を参照するため、空に近い `LangRuleConstructor` を作る。
3. `lrc.reserved = true` とし、予約語の概念がある言語として扱えるようにする。
4. `lrc.comment = false` とし、通常モードの comment rule ではなく tree-sitter の範囲判定が使われる前提にする。
5. `g4Read()` を流用して、配布ディレクトリを基準にプロジェクトルート相当の base path を求める。
6. `GrammarRegistry.load(base.resolve("treesitter-config.json"))` で grammar/query registry を読む。
7. `CaptureCategories.load(base.resolve("treesitter-queries").resolve("capture-categories.json"))` で capture 分類ルールを読む。
8. `registry.get(getLanguage())` で `-l` の language key に対応する entry を得る。
9. entry の `grammar` と `query` を base path から解決する。
10. `TreeSitterExtractor` を生成して `tsExtractor` に保存する。

### 改良点

language key と tree-sitter 側の言語名が分離されています。たとえば CCFinderSW 側では `java9` や `python3` のようなキーを使う一方、tree-sitter 側では `java` や `python` という名前で grammar を扱います。この差を `treesitter-config.json` の `tsLanguageName` に逃がす設計になっています。

また、`PreProcess` のコンストラクタが既存設計上 `languageRuleMap` を必ず参照するため、tree-sitter モードでも最小限の `LangRuleConstructor` を作ることで、既存の構造を大きく壊さずに hook できるようにしています。

## `src/main/java/clonedetector/Lexer.java`

### 変更内容

字句化の入口に tree-sitter モード用の処理が追加されています。

### `doPreProcess()` の分岐変更

変更前は、ANTLR モードかどうかだけで `tokenizeAFile()` と `tokenizeAFileANTLR()` を分けていました。

変更後は、対象ファイルごとに以下の3分岐になります。

1. `or.isTreeSitterMode()` が真なら `tokenizeAFileTreeSitter(path, i)`
2. `or.isANTLRMode()` が真なら `tokenizeAFileANTLR(path, i)`
3. それ以外は通常モードの `tokenizeAFile(path, i, language)`

これにより、後段の N-gram 計算や `fd.tokenCountList` / `fd.lineCountList` の更新は既存の流れを維持しつつ、字句化部分だけを差し替えられるようになっています。

### `searchDirectory()` の変更

対象ファイル探索条件に tree-sitter モード用の拡張子正規表現が追加されています。

```java
or.extensionList.contains(tmp)
|| (or.isANTLRMode() && tmp.matches(or.getExtensionRegex()))
|| (or.isTreeSitterMode() && tmp.matches(or.getExtensionRegex()))
```

通常モードでは `comment/*.txt` 由来の拡張子一覧を使い、ANTLR/tree-sitter モードでは CLI 引数の正規表現を使って対象ファイルを選びます。

### `tokenizeAFileTreeSitter()` の新規実装

tree-sitter モード専用のファイル単位トークナイズ処理が追加されています。

処理の流れは次の通りです。

1. `or.tsExtractor.extract(filename, or.getCharset())` を呼び、tree-sitter query から `TreeSitterRanges` を得る。
2. 既存の `PreProcess` を `new PreProcess(or, or.getLanguage(), filename)` で生成する。
3. `pp.setTreeSitterRanges(ranges)` で範囲情報を注入する。
4. `pp.readFile()` を呼び、既存の `PreProcess.tokenize()` を tree-sitter hook 付きで実行する。
5. `CCFXPrepOutput` で `.ccfxprep` を出力する。
6. 行数・トークン数を `FileData` に反映する。

### 改良点

tree-sitter モードでも、prep 出力と後段の clone detection は既存経路を使っています。つまり tree-sitter から CST 全体を後段へ渡すのではなく、コメント・文字列・予約語の「範囲情報」だけを既存トークナイザへ与える形です。このため、既存の clone pair/set 出力フォーマットや N-gram 検出には手を入れていません。

## `src/main/java/clonedetector/PreProcess.java`

### 変更内容

通常モードの字句分割実装に、tree-sitter range hook が追加されています。

### 追加された状態

```java
private TreeSitterRanges tsRanges = null;
private boolean skipZeroToken = false;
```

`tsRanges` が `null` の場合は従来の通常モード処理です。`tsRanges` が入っている場合だけ、コメント・文字列・予約語判定を tree-sitter の範囲判定に差し替えます。

`skipZeroToken` は tree-sitter モードで `zeroTokenCheck()` を無効化するためのフラグです。ANTLR モードには `zeroTokenCheck()` が無いため、tree-sitter モードもこれに合わせて ZERO token の挿入を抑えています。

### `setTreeSitterRanges()` の新規実装

`Lexer.tokenizeAFileTreeSitter()` から呼ばれる hook メソッドです。

このメソッドは以下を行います。

- `tsRanges` に query 結果を保存する。
- `skipZeroToken = true` にする。
- `doZero = false` にして、Java/C/C++ 向けの仮想 token 挿入を二重に止める。

### コメント判定の変更

`isComment()` の冒頭に tree-sitter モード用の処理が追加されています。

`tsRanges != null` の場合、通常モードの `commentRuleList` は使いません。代わりに、現在の offset が `tsRanges.commentRanges` に含まれるかを判定し、含まれる場合はそのコメント範囲の末尾まで一気に進めます。

これにより、言語ごとのコメント開始・終了記号を CCFinderSW 側で手書きしなくても、tree-sitter query が捕捉したコメント範囲を使ってコメント除去できます。

### 文字列リテラル判定の変更

`isLiteral()` の冒頭に tree-sitter モード用の処理が追加されています。

`tsRanges != null` の場合、通常モードの `literalRuleList` は使いません。現在 offset が `tsRanges.stringRanges` に含まれるなら、その文字列範囲の終端まで進めます。

これにより、Python の triple quote、C++ の raw string、言語ごとに複雑な文字列リテラル構文を CCFinderSW 側の設定ファイルで持たず、tree-sitter query に委譲できます。

### 予約語判定の変更

英数字 token 登録時の予約語判定が、直接 `reservedWordList.contains(strTmp)` を呼ぶ形から、`isReserved(strTmp, startIndex)` helper を通す形に変わっています。

通常モードでは従来どおり `reservedWordList.contains(str)` を使います。tree-sitter モードでは、token の開始 offset が `reservedRanges` に含まれるかで予約語かどうかを判断します。

この設計により、予約語一覧を CCFinderSW 側で持たず、tree-sitter query の `@keyword` などの capture に委譲できます。

### `advancePosition()` の新規実装

tree-sitter モードでは、コメントや文字列を範囲単位で一気にスキップします。そのままでは、スキップした範囲内の改行が `nowLine` / `lastNewLine` に反映されず、`.ccfxprep` 左端の行番号がずれる問題が起きます。

この問題を補正するため、`advancePosition(String str, int from, int to)` が追加されています。

このメソッドは、スキップ対象範囲内を走査し、`\n` と `\r\n` を検出して以下を更新します。

- `nowLine`
- `lastNewLine`

これにより、tree-sitter が docstring や複数行コメントを1つの範囲として返しても、後続 token の行・列位置が元ソースと一致します。

### `tokenRegister()` の変更

token 登録時に無条件で `zeroTokenCheck()` を呼んでいた処理が、tree-sitter モードではスキップされるようになりました。

```java
if (!skipZeroToken) zeroTokenCheck(...)
```

通常モードでは従来どおり仮想 token が入ります。tree-sitter モードでは ANTLR モードに合わせて仮想 token を挿入しません。

### 既存処理への影響

`tsRanges` が `null` の場合は、追加した tree-sitter hook は通りません。通常モードのコメント・文字列・予約語判定は従来処理を使います。

ANTLR モードは `PreProcessEase` を使うため、この `PreProcess` の hook 自体を通りません。

## `src/main/java/treesitter/Range.java`

### 新規作成内容

tree-sitter query から得た byte offset の範囲を表す値オブジェクトです。

保持する値は次の2つです。

- `startByte`
- `endByte`

### 実装された処理

`contains(int offset)` により、指定 offset が `[startByte, endByte)` に含まれるかを判定します。

この範囲はコメント、文字列、予約語のどれにも共通して使われます。`TreeSitterRanges` はこの `Range` のリストを分類別に保持します。

## `src/main/java/treesitter/TreeSitterRanges.java`

### 新規作成内容

1ファイル分の tree-sitter query 結果を、CCFinderSW が必要とする3種類の範囲に整理して保持するクラスです。

### 保持する範囲

- `commentRanges`
- `stringRanges`
- `reservedRanges`

各リストはコンストラクタで `Collections.unmodifiableList()` に包まれ、生成後に外部から変更されないようになっています。

### 実装された判定

`PreProcess` から使うため、以下のメソッドを提供しています。

- `isInComment(int offset)`
- `isInString(int offset)`
- `isReserved(int offset)`
- `endOfStringAt(int offset)`
- `endOfCommentAt(int offset)`

`contains()` と `endAt()` は二分探索で範囲を探します。`TreeSitterExtractor` 側で範囲を start offset 昇順に sort してから渡す前提です。

### 実装上の意味

通常モードでは「予約語の文字列集合」や「コメント開始・終了規則」を持っていました。tree-sitter モードでは、文字列そのものではなくソース中の byte offset 範囲として判定します。

このクラスがあることで、`PreProcess` は tree-sitter の capture 名や query の詳細を知らず、単に「この offset はコメントか」「この offset は予約語か」を問い合わせるだけで済みます。

## `src/main/java/treesitter/CaptureCategories.java`

### 新規作成内容

tree-sitter query の capture 名を、CCFinderSW 内部で必要な分類へ変換するクラスです。

### 読み込む設定

`treesitter-queries/capture-categories.json` を Jackson で読み込みます。

設定はカテゴリごとに `prefix` と `exact` を持てます。

例:

```json
{
  "comment": { "prefix": ["comment"] },
  "string": { "prefix": ["string", "character"] },
  "reserved": { "prefix": ["keyword", "reserved", "reserve"], "exact": [] }
}
```

### 実装された処理

`classify(String captureName)` が capture 名を小文字化し、次の順で分類します。

1. `COMMENT`
2. `STRING`
3. `RESERVED`
4. どれにも当たらなければ `NONE`

各カテゴリでは `exact` を先に見てから、`prefix` を見ます。たとえば `keyword.control` は `keyword` prefix により `RESERVED` に分類できます。

### 実装上の意味

tree-sitter grammar ごとに capture 名は完全には統一されていません。`@keyword`、`@keyword.control`、`@string.special` のような揺れがあります。

このクラスにより、Java 側に capture 名の if/else を増やすのではなく、JSON 設定で吸収できます。

## `src/main/java/treesitter/GrammarRegistry.java`

### 新規作成内容

`treesitter-config.json` を読み込み、language key から tree-sitter grammar と query の場所を解決する registry です。

### `Entry` の内容

各 language key は次の3つを持ちます。

- `grammar`: grammar ディレクトリへのパス
- `query`: highlights.scm または custom query へのパス
- `tsLanguageName`: tree-sitter 側の言語名

### 実装された処理

`load(Path configFile)` が JSON を `Map<String, Entry>` として読み込みます。

`get(String languageKey)` は指定 key の entry を返します。存在しない場合は `IllegalArgumentException` を投げ、`treesitter-config.json` に定義が必要であることを伝えます。

### 実装上の意味

CCFinderSW の言語名と tree-sitter の言語名は一致しないことがあります。

例:

- CCFinderSW: `python3`
- tree-sitter: `python`
- CCFinderSW: `java9`
- tree-sitter: `java`

この差を `tsLanguageName` として設定ファイルに逃がすことで、CLI の `-l` と tree-sitter grammar の命名差を吸収しています。

## `src/main/java/treesitter/TreeSitterExtractor.java`

### 新規作成内容

tree-sitter CLI を呼び出し、query 結果を `TreeSitterRanges` へ変換する中心クラスです。

### コンストラクタで受け取るもの

- `tsLanguageName`
- `queryFile`
- `grammarDir`
- `CaptureCategories`

現在の実装では `tsLanguageName` は保持されていますが、CLI 呼び出しは `-p grammarDir` と `queryFile` を使って実行しています。将来的に CLI 呼び出し方法や JNI 実装へ変える際に、tree-sitter 側の言語名を使える形です。

### `extract()` の処理

`extract(String filePath, String charset)` は1ファイル分の解析入口です。

処理は次の通りです。

1. `runQueryCli(filePath)` で `tree-sitter query` を実行し、capture 行を `CaptureRow` のリストにする。
2. `CaptureCategories.classify()` で capture 名を `COMMENT` / `STRING` / `RESERVED` / `NONE` に分類する。
3. 分類ごとに `Range` を `comments`、`strings`、`reserved` に振り分ける。
4. 各リストを start offset で sort する。
5. `TreeSitterRanges` を返す。

### `runQueryCli()` の処理

`ProcessBuilder` で以下の形式のコマンドを実行します。

```bash
tree-sitter query -p <grammarDir> <queryFile> <filePath> --captures
```

標準エラーは標準出力へ merge し、出力行のうち `pattern:` 行だけを parse 対象にします。

### `parseCaptureLine()` の処理

tree-sitter CLI の capture 出力から、正規表現で以下を取り出します。

- capture 名
- start row
- start column
- end row
- end column

その後、`computeLineStarts()` で作った行頭 byte offset 配列を使い、row/column をファイル全体の byte offset に変換します。

変換結果は `Range(startByte, endByte)` として保持されます。

### `computeLineStarts()` の処理

ファイルを byte 配列で読み、各行の開始 offset を計算します。

tree-sitter の row/column は byte column として扱われるため、ここでは文字列の char index ではなく byte offset を基準にしています。

### 注意点

現在の実装は tree-sitter CLI の終了コードを厳密には検査せず、`pattern:` 行だけを集めています。そのため、CLI が失敗した場合の扱いは今後改善余地があります。

## `src/main/java/treesitter/TreeSitterCommentRemover.java`

### 新規作成内容

tree-sitter のコメント範囲を使って、ソース中のコメント部分を空白へ置換する補助クラスです。

### 実装された処理

`removeComments(String path, String charset, List<Range> commentRanges)` は次を行います。

1. `JudgeCharset.readAll()` でソースを読む。
2. ソースを `char[]` に変換する。
3. 各コメント範囲の非空白文字を `' '` に置換する。
4. 改行、CR、TAB、既存空白はそのまま残す。

### 実装上の意味

行・列位置を壊さずにコメントを消すための補助実装です。現在の主要経路では `PreProcess` が `tsRanges.isInComment()` を使ってコメントをスキップしていますが、将来的に「コメント除去済みソース」を別処理へ渡したい場合に使える構成です。

## `treesitter-config.json`

### 新規作成・拡張内容

tree-sitter モードで使う language key と grammar/query の対応を定義しています。

### entry の意味

各 entry は次を持ちます。

- `grammar`: tree-sitter grammar のディレクトリ
- `query`: 実行する query ファイル
- `tsLanguageName`: tree-sitter 側の言語名

### 実装上の意味

この設定により、Java コード側は「`-l` で渡された key から grammar/query を解決する」だけになります。新しい言語を追加する場合も、原則として Java コードではなくこの JSON に entry を追加します。

### 追加されている代表例

- `java`
- `java-custom`
- `python`
- `python3`
- `c`
- `cpp`
- `csharp`
- `css3`
- `ecmascript`
- `golang`
- `html`
- `java9`
- `lua`
- `objective-c`
- `php`
- `scala`
- `verilog`
- `xml`

`python3` や `java9` のように CCFinderSW 側の言語キーと tree-sitter 側の言語名が異なるものは、`tsLanguageName` で差を吸収しています。

## `treesitter-queries/capture-categories.json`

### 新規作成内容

tree-sitter capture 名を CCFinderSW 内部カテゴリへ分類するための設定です。

### 実装された分類

- `comment`
  - `comment` prefix をコメント扱いにする。
- `string`
  - `string` と `character` prefix を文字列扱いにする。
- `reserved`
  - `keyword`、`reserved`、`reserve` prefix を予約語扱いにする。

### 実装上の意味

tree-sitter grammar 側の query は `@keyword`、`@keyword.control`、`@string`、`@string.special` のように capture 名にバリエーションがあります。

この JSON を経由することで、Java コードは「どの capture 名を予約語扱いにするか」を直接知らずに済みます。

## `treesitter-queries/java-custom/ccfsw.scm`

### 新規作成内容

Java 用のカスタム tree-sitter query です。

### 捕捉する要素

- `line_comment`
- `block_comment`
- `string_literal`
- `character_literal`
- Java の主要予約語

### 実装上の意味

標準 grammar の `highlights.scm` で必要な capture が不足する場合に、CCFinderSW の clone detection に必要な情報だけを明示的に捕捉するための query です。

## `treesitter-queries/python-custom/ccfsw.scm`

### 新規作成内容

Python 用のカスタム tree-sitter query です。

### 捕捉する要素

- `comment`
- `string`
- `f_string`
- Python の主要予約語

### 実装上の意味

Python の docstring や f-string を文字列範囲として扱い、`def`、`class`、`if`、`for` などを予約語範囲として扱うための query です。

## `treesitter-queries/cpp-custom/ccfsw.scm`

### 新規作成内容

C/C++ 用のカスタム tree-sitter query です。

### 捕捉する要素

- `comment`
- `string_literal`
- `char_literal`
- `raw_string_literal`
- C/C++ の主要予約語

### 実装上の意味

C++ の標準 `highlights.scm` だけでは、CCFinderSW が必要とする予約語・コメント・文字列の分類が不足する場合があります。そのため、clone detection 用に必要な capture を明示した custom query として追加されています。

## `treesitter-queries/verilog/ccfsw.scm`

### 新規作成内容

Verilog 用の最小 query ファイルです。

### 実装上の意味

検証時点の `tree-sitter-verilog` には `queries/highlights.scm` が無かったため、`treesitter-config.json` から参照できる query ファイルとして追加されています。

現状は最小構成で、コメント・文字列・予約語を詳細に捕捉する query ではありません。Verilog の精度を上げるには、この query に capture を追加する必要があります。

## `UsageJp/TreeSitterMode.md`

### 新規作成内容

tree-sitter モードの利用者向けガイドです。

### 記載内容

- tree-sitter CLI のインストール方法
- grammar サブモジュールの初期化方法
- 通常モード、ANTLR モード、tree-sitter モードの実行例
- default `highlights.scm` を使う場合の例
- custom `ccfsw.scm` を使う場合の例
- 複数言語の実行例
- 新言語追加手順
- `capture-categories.json` の説明
- 通常/ANTLR/tree-sitter モードの比較
- トラブルシューティング

### 実装上の意味

tree-sitter モードは、CLI、grammar、query、capture 分類 JSON の組み合わせで動くため、利用者が設定を再現できるように手順化したドキュメントです。

## `IMPLEMENTATION_LOG.md`

### 新規作成内容

tree-sitter モード実装完了ログです。

### 記載内容

- 新規パッケージ `treesitter/` のクラス一覧
- 既存ファイルの変更点
- 設定ファイルの概要
- custom query テンプレート
- 設計上の重要ポイント
- ビルド・実行方法
- 仕様書との対応表

### 実装上の意味

設計仕様 `feat-tree-sitter.md` に対して、どこまで実装されたかを実装者視点で記録した文書です。

## `feat-tree-sitter.md`

### 新規作成内容

tree-sitter モードの設計仕様書です。

### 記載内容

- ゴールと非ゴール
- モード構成
- ディレクトリ構成
- tree-sitter モードのデータフロー
- 新規クラス仕様
- 既存クラスの改修方針
- CLI 仕様
- grammar/query 管理方針
- 懸念点と検証観点

### 実装上の意味

今回の実装の設計根拠となる文書です。実装済みコードはこの仕様書の「tree-sitter を第3のモードとして追加する」「既存の N-gram 検出ロジックを変えない」「コメント・文字列・予約語境界を query で得る」という方針に沿っています。

## `run-test-sample/README.md`

### 新規作成内容

ANTLR モードと tree-sitter モードの比較実験を再実行するための記録です。

### 記載内容

- `grammer-list.md` から対象にした言語
- `tree-sitter` organization / `tree-sitter-grammars` organization の parser だけを対象にしたこと
- ANTLR 用ディレクトリと tree-sitter 用ディレクトリを分ける理由
- `-ccfsw pair` と `-ccfsw set` の実行コマンド
- 全コマンド再実行用 shell snippet
- 全60件が成功したこと

### 実装上の意味

実装コードそのものではありませんが、tree-sitter モードの動作確認手順を再現するための実験ドキュメントです。

## `.gitignore`

### 新規作成内容

生成物や検証用ファイルを Git 管理対象から外すために追加されています。

### 実装上の意味

tree-sitter モード実装に伴い、次のような再生成可能ファイルが大量に発生しました。

- Gradle build cache
- class / jar / distribution archive
- `.ccfxprep` と `.ccfxprepdir`
- 実験用サンプル
- clone detection 実行結果
- ローカル clone した tree-sitter grammar

これらは実装差分ではなく環境依存または検証出力なので、今後の差分確認をしやすくするために ignore しています。

## 既存処理との関係

### 通常モードへの影響

通常モードでは `tsRanges == null` のままなので、`PreProcess` に追加された tree-sitter hook は使われません。コメント・文字列・予約語は従来の comment/reserved 設定ファイルを使います。

### ANTLR モードへの影響

ANTLR モードは `PreProcessEase` を使うため、`PreProcess` の tree-sitter hook は通りません。ただし CLI parser と `CloneDetector` の分岐が3モード化されたため、ANTLR モードは `-ts` と同時指定できないようになっています。

### tree-sitter モードの特徴

tree-sitter モードは `PreProcess` の字句分割規則を流用しつつ、以下だけを tree-sitter query に委譲します。

- コメント範囲
- 文字列範囲
- 予約語範囲

clone detection の N-gram 生成、clone pair/set 生成、出力 formatter は既存処理をそのまま使います。
