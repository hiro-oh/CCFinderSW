# CCFinderSW tree-sitterモード 設計仕様書

<aside>
📌

**目的**: CCFinderSW に tree-sitter ベースの解析モード（第3のモード）を追加し，言語拡張時に必要だった `comment/<lang>_comment.txt` と `reserved/<lang>_reserved.txt` の手作業準備を不要にする．

**前提**: 通常モード／ANTLRモードは温存し，tree-sitter モードを並列に追加する．論文 3.1.3 の字句分割ルールには手を入れない．

</aside>

# 1. ゴールと非ゴール

## 1.1 ゴール

- **新言語追加コストの最小化**：`reserved/*.txt` と `comment/*_comment.txt` を自作せずに済む．
- **既存モードへの非破壊**：通常モード／ANTLRモードのコードパスを変更しない．
- **論文の主張との整合**：「字句単位のクローン検出のために必要なのはコメント・文字列リテラル・予約語の境界情報」（論文 3.1.2 / 4.1）を tree-sitter query で再現する．
- **再現性**：tree-sitter grammar はバージョン固定して管理する．

## 1.2 非ゴール

- 通常モードや ANTLRモードの廃止（将来課題）．
- N-gram 検出ロジック・フォーマッタ群の改変．
- 完全な構文意味解析の取り込み（CST 全体を後段に渡すことはしない）．

---

# 2. モード構成（変更後）

| モード | 設定の入手元 | 字句分割クラス | 起動 CLI |
| --- | --- | --- | --- |
| **通常モード**（既存） | `comment/<lang>_comment.txt`  • `reserved/<lang>_reserved.txt` | `clonedetector.PreProcess` | デフォルト |
| **ANTLRモード**（既存） | `grammarsv4/<lang>/*.g4` から `Aleesa` が抽出 | `aleesa.PreProcessEase` | `-antlr <ext-regex>` |
| **tree-sitterモード**（新規） | `treesitter-config.json` で解決．既定は `<grammar>/queries/highlights.scm`，必要に応じて `treesitter-queries/<key>/ccfsw.scm` で上書き可 | `clonedetector.PreProcess` を流用（hook 経由で range 注入） | `-ts <ext-regex>`  • `-l <key>` |

<aside>
💡

字句分割クラスは **通常モードの `PreProcess` を流用**する．論文 3.1.3 の字句分割ルールを変えていないことを示すため．ただし `zeroTokenCheck`（`c_cond` / `c_loop` / `c_func` / 仮想 `{}` の挿入）は **tree-sitter モードでは無効化**し，ANTLR モードと挙動を揃える（§8.8 参照）．

</aside>

| 挙動 | 通常モード | ANTLR モード | tree-sitter モード |
| --- | --- | --- | --- |
| 字句分割ルール（論文 3.1.3） | `PreProcess.tokenize` | `PreProcessEase.tokenizeANTLRAvoidStr`（簡易版） | `PreProcess.tokenize`（流用） |
| `zeroTokenCheck` による ZERO 挿入 | あり（Java/C/C++ で `doZero=true`） | なし（メソッド自体未定義） | **なし**（`skipZeroToken=true` で無効化） |
| 末尾 `"eof"` ZERO トークン | あり | あり | あり |
| 予約語判定 | `reservedWordList.contains()` | `str.matches(reservedRegex)` | `tsRanges.isReserved(offset)` |
| コメント判定 | `commentRuleList` の rule loop | 正規表現で事前除去 | `tsRanges.isInComment(offset)` |

---

# 3. ディレクトリ階層（変更後）

```jsx
CCFinderSW/
├── grammarsv4/                          # 既存（ANTLR モード用）
│   └── <lang>/*.g4
│
├── treesitter-config.json               # 🔴 grammar/query レジストリ
│                                        #    language key → grammar dir + query file
│
├── treesitter-grammars/                 # 🔴 git submodule 群
│   ├── tree-sitter-java/                # 既定の Java grammar（同梱の highlights.scm を使う）
│   │   └── queries/highlights.scm
│   ├── tree-sitter-java-alt/            # 同じ言語でも別 grammar を並列に置ける
│   ├── tree-sitter-c/
│   ├── tree-sitter-python/
│   └── ...
│
├── treesitter-queries/                  # 🔴 自作 query（任意・上書き用）
│   ├── capture-categories.json          # capture 名 → comment/string/reserved 分類
│   ├── java-custom/
│   │   └── ccfsw.scm                    # 自作 query を使いたい言語 key の時だけ置く
│   └── ...
│
└── src/main/java/
    ├── ccfindersw/                      # 変更なし
    ├── clonedetector/
    │   ├── Lexer.java                   # 🟡 3つ目の分岐を追加
    │   ├── PreProcess.java              # 🟡 hook を追加（既存ロジックは温存）
    │   ├── OptionReader.java            # 🟡 treeSitterMode と Initializer 追加
    │   ├── CloneDetectorCLIParser.java  # 🟡 -ts オプション追加
    │   ├── ReservedWordFileReader.java  # ⚪ 変更なし（通常モード専用）
    │   ├── CommentOptionFileReader.java # ⚪ 変更なし（通常モード専用）
    │   └── ...
    ├── aleesa/                          # ⚪ 変更なし（ANTLR モード専用）
    │   ├── Aleesa.java
    │   ├── CommentsRemoverUsingRegex.java
    │   └── PreProcessEase.java
    ├── treesitter/                      # 🔴 新規パッケージ
    │   ├── TreeSitterExtractor.java
    │   ├── TreeSitterCommentRemover.java
    │   ├── TreeSitterRanges.java
    │   ├── GrammarRegistry.java         # treesitter-config.json をロード
    │   ├── CaptureCategories.java       # capture-categories.json をロード
    │   └── Range.java
    └── common/                          # ⚪ 変更なし
```

| 凡例 | 意味 |
| --- | --- |
| 🔴 | 新規作成 |
| 🟡 | 既存ファイルへの追加（既存ロジックは温存） |
| ⚪ | 変更なし（影響を受けないことを保証する対象） |

---

# 4. データフロー（tree-sitter モード）

```mermaid
flowchart TD
    A["CLI: -ts &lt;ext-regex&gt; -l java"] --> B["CloneDetectorCLIParser"]
    B --> C["OptionReader.treeSitterInitializer()"]
    C --> D["対象ファイル探索 (Lexer.searchDirectory)"]
    D --> E["Lexer.doPreProcess"]
    E --> F["tokenizeAFileTreeSitter(file)"]
    F --> G["TreeSitterExtractor.extract(file)"]
    G --> H["tree-sitter query CLI / JNI 呼び出し"]
    H --> I["highlights.scm または ccfsw.scm を query 実行"]
    I --> K["CaptureCategories.classify() で COMMENT/STRING/RESERVED に分類"]
    K --> J["TreeSitterRanges: comment / string / reserved の範囲リスト"]
    J --> L["PreProcess を range 注入モードで初期化"]
    L --> M["PreProcess.tokenize (既存ロジック流用)"]
    M --> N["isComment/isLiteral を range 判定にフック"]
    M --> O["reType は range 判定で RESERVE/IDENTIFIER"]
    M --> P["preList / tokenList 構築"]
    P --> Q["CCFXPrepOutput: prep ファイル出力"]
    Q --> R["後段: NGramFinder → CloneDetector (改変なし)"]
```

---

# 5. 新規ファイルの仕様

## 5.1 `treesitter/Range.java`

単純な値オブジェクト．

```java
package treesitter;

public class Range {
    public final int startByte;
    public final int endByte;

    public Range(int startByte, int endByte) {
        this.startByte = startByte;
        this.endByte = endByte;
    }

    public boolean contains(int offset) {
        return startByte <= offset && offset < endByte;
    }
}
```

## 5.2 `treesitter/TreeSitterRanges.java`

ファイル単位の query 結果を保持．**事前に `Set<String>` の予約語集合を持たない**ことが本設計のポイント．

```java
package treesitter;

import java.util.Collections;
import java.util.List;

public class TreeSitterRanges {
    public final List<Range> commentRanges;   // CaptureCategories.Category.COMMENT に分類された範囲
    public final List<Range> stringRanges;    // CaptureCategories.Category.STRING に分類された範囲
    public final List<Range> reservedRanges;  // CaptureCategories.Category.RESERVED に分類された範囲（Java 側は capture 名を一切知らない）

    public TreeSitterRanges(List<Range> c, List<Range> s, List<Range> r) {
        // すべて startByte 昇順でソート済みであることを前提とする（二分探索のため）
        this.commentRanges  = Collections.unmodifiableList(c);
        this.stringRanges   = Collections.unmodifiableList(s);
        this.reservedRanges = Collections.unmodifiableList(r);
    }

    public boolean isInComment(int offset) { return contains(commentRanges, offset); }
    public boolean isInString(int offset)  { return contains(stringRanges, offset); }
    public boolean isReserved(int offset)  { return contains(reservedRanges, offset); }

    /** offset を含む string Range の endByte を返す（含まれなければ -1）． */
    public int endOfStringAt(int offset) { return endAt(stringRanges, offset); }
    /** offset を含む comment Range の endByte を返す（含まれなければ -1）． */
    public int endOfCommentAt(int offset) { return endAt(commentRanges, offset); }

    private static boolean contains(List<Range> rs, int o) {
        int lo = 0, hi = rs.size() - 1;
        while (lo <= hi) {
            int mid = (lo + hi) >>> 1;
            Range r = rs.get(mid);
            if (o < r.startByte)      hi = mid - 1;
            else if (o >= r.endByte)  lo = mid + 1;
            else                      return true;
        }
        return false;
    }

    private static int endAt(List<Range> rs, int o) {
        int lo = 0, hi = rs.size() - 1;
        while (lo <= hi) {
            int mid = (lo + hi) >>> 1;
            Range r = rs.get(mid);
            if (o < r.startByte)      hi = mid - 1;
            else if (o >= r.endByte)  lo = mid + 1;
            else                      return r.endByte;
        }
        return -1;
    }
}
```

## 5.3 `treesitter/TreeSitterExtractor.java`

tree-sitter 呼び出しと query 結果のパース．プロトタイプは **CLI を ProcessBuilder で叩く**方式．後で `tree-sitter-ng` 等の JNI バインディングへ差し替え可能なように，呼び出し詳細は private に閉じる．

```java
package treesitter;

import java.io.*;
import java.nio.file.*;
import java.util.*;

public class TreeSitterExtractor {
    private final String tsLanguageName;         // tree-sitter 側の言語名（例: "java"）．CLI の --scope 等で使う
    private final Path queryFile;                // highlights.scm or ccfsw.scm
    private final Path grammarDir;               // treesitter-grammars/tree-sitter-<lang>/
    private final CaptureCategories categories;  // capture 名 → 分類は JSON に委譲

    public TreeSitterExtractor(String tsLanguageName, Path queryFile, Path grammarDir,
                               CaptureCategories categories) {
        this.tsLanguageName = tsLanguageName;
        this.queryFile = queryFile;
        this.grammarDir = grammarDir;
        this.categories = categories;
    }

    /**
     * 1ファイル分の query を実行し，範囲リストを返す．
     * - 実装1（プロトタイプ）: tree-sitter CLI を ProcessBuilder で呼ぶ．
     * - 実装2（本番）: tree-sitter-ng (JNI) を使う．
     * 戻り値は TreeSitterRanges に統一．
     */
    public TreeSitterRanges extract(String filePath, String charset)
            throws IOException, InterruptedException {
        List<CaptureRow> rows = runQueryCli(filePath);

        List<Range> comments = new ArrayList<>();
        List<Range> strings  = new ArrayList<>();
        List<Range> reserved = new ArrayList<>();

        // 分類ルールは CaptureCategories（capture-categories.json）に委譲
        // ここには if/else チェインを書かない → capture 名追加は JSON 編集だけで済む
        for (CaptureRow row : rows) {
            switch (categories.classify(row.captureName)) {
                case COMMENT:  comments.add(row.range);  break;
                case STRING:   strings.add(row.range);   break;
                case RESERVED: reserved.add(row.range);  break;
                case NONE:     /* 除外 */            break;
            }
        }

        sortByStart(comments);
        sortByStart(strings);
        sortByStart(reserved);
        return new TreeSitterRanges(comments, strings, reserved);
    }

    private List<CaptureRow> runQueryCli(String filePath)
            throws IOException, InterruptedException {
        // tree-sitter query を実行．
        // 起動形式: tree-sitter query -p <grammarDir> <queryFile> <filePath> --captures
        // -p で grammar ディレクトリを明示すれば init-config 未実行環境でも動く．
        ProcessBuilder pb = new ProcessBuilder(
            "tree-sitter", "query",
            "-p", grammarDir.toString(),
            queryFile.toString(),
            filePath,
            "--captures"
        );
        pb.redirectErrorStream(true);
        Process p = pb.start();

        // ----- 標準出力サンプル（実測、cf. 「tree-sitter query サンプル」ページ）-----
        // ./test.py                                                             ← ファイル名行（スキップ）
        //     pattern: 18, capture: 16 - keyword,  start: (0, 0),  end: (0, 3),  text: `def`
        //     pattern:  0, capture:  0 - variable, start: (0, 4),  end: (0, 13), text: `clone_sum`
        //     pattern: 13, capture: 10 - comment,  start: (10,16), end: (10,45), text: `# repeated block in same file`
        //     pattern: 14, capture: 11 - string,   start: (12,10), end: (12,20), text: `'Sample1:'`
        //     pattern: 16, capture: 14 - embedded, start: (2, 9),  end: (2, 16), text: `{value}`
        // ・1 行 1 capture．" - " の右が capture 名（ドット区切りを含む）．
        // ・"Warning: ..." 行とファイル名行はスキップ．
        // ----- byte offset への変換 -----
        // ・ファイル本体を一度読み、行頭 byte offset を配列化（lineStarts[]）．
        // ・tree-sitter の col はバイトではなく UTF-16 コードユニット数（要要件検証）．
        //   PreProcess 側の offset は Java String の charAt index と一致させる必要がある．
        //   コードポイント拡張文字がとても少ないソースなら単純に lineStarts[row]+col でよい．
        // ----- パース処理 -----
        List<CaptureRow> rows = new ArrayList<>();
        try (BufferedReader br = new BufferedReader(
                new InputStreamReader(p.getInputStream()))) {
            String line;
            int[] lineStarts = computeLineStarts(filePath);
            while ((line = br.readLine()) != null) {
                if (!line.startsWith("    pattern:")) continue;  // サマリー・ファイル名行・Warning を除外
                CaptureRow row = parseCaptureLine(line, lineStarts);
                if (row != null) rows.add(row);
            }
        }
        p.waitFor();
        return rows;
    }

    /** 単純実装: "pattern: N, capture: M - <name>, start: (r, c), end: (r, c), text: `...`" をパースする． */
    private CaptureRow parseCaptureLine(String line, int[] lineStarts) {
        // 正規表現で抽出して CaptureRow を作る．詳細は実装時に確定．
        // 必要フィールド: captureName, startRow, startCol, endRow, endCol
        // startByte = lineStarts[startRow] + startCol; endByte = lineStarts[endRow] + endCol;
        return null;  // プレースホルダ
    }

    private int[] computeLineStarts(String filePath) throws IOException {
        byte[] bytes = Files.readAllBytes(Paths.get(filePath));
        List<Integer> starts = new ArrayList<>();
        starts.add(0);
        for (int i = 0; i < bytes.length; i++) {
            if (bytes[i] == '\n') starts.add(i + 1);
        }
        return starts.stream().mapToInt(Integer::intValue).toArray();
    }

    private static void sortByStart(List<Range> list) {
        list.sort(Comparator.comparingInt(r -> r.startByte));
    }

    private static class CaptureRow {
        String captureName;
        Range range;
    }
}
```

## 5.4 `treesitter/TreeSitterCommentRemover.java`

コメント範囲を空白置換する．既存の `CommentsRemoverUsingRegex` と**同じインターフェース思想**（非空白文字を `' '` に置換して行・列を保つ）を踏襲．**PreProcess に range を渡す方式を採用する場合は不要**だが，比較・デバッグ用に提供しておく．

```java
package treesitter;

import common.JudgeCharset;
import java.io.IOException;
import java.util.List;

public class TreeSitterCommentRemover {
    public static String removeComments(String path, String charset, List<Range> commentRanges)
            throws IOException {
        String source = JudgeCharset.readAll(path, charset);
        char[] buf = source.toCharArray();
        for (Range r : commentRanges) {
            int end = Math.min(r.endByte, buf.length);
            for (int i = r.startByte; i < end; i++) {
                char c = buf[i];
                if (c != '\n' && c != '\r' && c != '\t' && !Character.isWhitespace(c)) {
                    buf[i] = ' ';
                }
            }
        }
        return new String(buf);
    }
}
```

## 5.5 query ファイルの方針（既定は highlights.scm／必要なら ccfsw.scm）

**既定**: `<grammar>/queries/highlights.scm` をそのまま使う．grammar 側でコミュニティがメンテしている query をそのまま借りる方針．言語追加コストを最小化できる．

**自作する場合**: `treesitter-queries/<key>/ccfsw.scm` を置く．**ノード名を見て自前で分類したい場合や，`highlights.scm` に欲しい capture が無い場合の上書き手段**として位置付ける．どちらを使うかは `treesitter-config.json` の当該 language key の `query` が指し示す方で決まる．

キャプチャ名の標準は `@comment` / `@string` / `@reserved` を想定するが，**実際の分類ルールは Java 側ではなく `capture-categories.json` に外出し**してあるので（§5.7），どんな capture 名でも JSON 修正だけで対応できる．

以下は `ccfsw.scm` を作る場合の Java 用テンプレ：

```scheme
; ccfsw.scm （Java 用の例）
; --- コメント ---
(line_comment)  @comment
(block_comment) @comment

; --- 文字列リテラル ---
[(string_literal) (character_literal)] @string

; --- 予約語 ---
; 表記揺れは Java 側で吸収するので，capture 名は @reserved に統一して書ける．
[
  "if" "else" "for" "while" "do" "switch" "case" "default"
  "return" "break" "continue" "throw" "throws" "try" "catch" "finally"
  "class" "interface" "enum" "extends" "implements" "package" "import"
  "public" "private" "protected" "static" "final" "abstract"
  "new" "this" "super" "void" "null" "true" "false"
  ; ... 残りの Java 予約語
] @reserved
```

<aside>
⚠️

**重要**: `@reserved` の文字列リストは「query 内に書く」のであって「Java 側でメンテする `Set<String>`」ではない．Java 側はキャプチャの**範囲だけ**を受け取る．grammar 側の表記揺れ（`@keyword.control` など）は **`capture-categories.json` を編集するだけで吸収**できる．Java コードの変更は不要．

</aside>

## 5.6 `treesitter-config.json`（grammar/query レジストリ）

**役割**: 「どの language key で何の grammar・何の query を使うか」を一元定義する．Java コードに焼かない．

**スキーマ例**:

```json
{
  "java": {
    "grammar": "treesitter-grammars/tree-sitter-java",
    "query":   "treesitter-grammars/tree-sitter-java/queries/highlights.scm",
    "tsLanguageName": "java"
  },
  "java-custom": {
    "grammar": "treesitter-grammars/tree-sitter-java",
    "query":   "treesitter-queries/java-custom/ccfsw.scm",
    "tsLanguageName": "java"
  },
  "java-alt": {
    "grammar": "treesitter-grammars/tree-sitter-java-alt",
    "query":   "treesitter-grammars/tree-sitter-java-alt/queries/highlights.scm",
    "tsLanguageName": "java"
  },
  "python": {
    "grammar": "treesitter-grammars/tree-sitter-python",
    "query":   "treesitter-grammars/tree-sitter-python/queries/highlights.scm",
    "tsLanguageName": "python"
  }
}
```

**ポイント**:

- **language key と tree-sitter 言語名を分離**．`-l java-custom` で起動しても tree-sitter へは `tsLanguageName=java` を渡す．これで「同じ言語に別 grammar」「同じ grammar に別 query」を組み合わせ自由．
- **query は path で直接指定**．`highlights.scm` でも `ccfsw.scm` でも `.scm` ファイルなら何でも指せる．
- **新 grammar の追加**: ① submodule を追加 → ② `treesitter-config.json` にエントリ追加 → ③ 起動時に `-l <新 key>` を渡す，で完結．Java 再ビルドは**不要**（呼び出しが CLI 経由なので）．

**Java 側 (`GrammarRegistry.java`)**:

```java
package treesitter;

import java.nio.file.*;
import java.util.*;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.core.type.TypeReference;

public class GrammarRegistry {
    public static class Entry {
        public String grammar;          // 例: "treesitter-grammars/tree-sitter-java"
        public String query;            // 例: "treesitter-grammars/tree-sitter-java/queries/highlights.scm"
        public String tsLanguageName;   // 例: "java"
    }

    private final Map<String, Entry> entries;
    private GrammarRegistry(Map<String, Entry> entries) { this.entries = entries; }

    public static GrammarRegistry load(Path configFile) throws Exception {
        Map<String, Entry> m = new ObjectMapper().readValue(
            configFile.toFile(), new TypeReference<Map<String, Entry>>() {});
        return new GrammarRegistry(m);
    }

    public Entry get(String languageKey) {
        Entry e = entries.get(languageKey);
        if (e == null) throw new IllegalArgumentException(
            "Unknown tree-sitter language key: " + languageKey
            + "  (define it in treesitter-config.json)");
        return e;
    }

    public Set<String> keys() { return entries.keySet(); }
}
```

## 5.7 `treesitter-queries/capture-categories.json`（capture 名の分類）

**役割**: tree-sitter の capture 名（`@comment`, `@string.special`, `@keyword.control` など）を CCFinderSW の 3 カテゴリ（COMMENT / STRING / RESERVED）に**分類するルール**．Java コードに埋めず JSON で外出し．

**スキーマ**: 各カテゴリに対して，接頭辞マッチ (`prefix`) と完全一致マッチ (`exact`) を列挙する．

```json
{
  "comment": {
    "prefix": ["comment"]
  },
  "string": {
    "prefix": ["string", "character"]
  },
  "reserved": {
    "prefix": ["keyword", "reserved", "reserve"],
    "exact":  ["operator.special_reserved"]
  }
}
```

**追加・変更の手順**: 新しい capture 名（例: `@type.builtin` も予約語扱いにしたい）を追加したくなったら，この JSON の `reserved.prefix` または `reserved.exact` に追記するだけ．**Java の再ビルド不要**（実行時に読み込まれる）．

**言語別オーバーライド**: `treesitter-queries/<key>/capture-categories.json` を置けば，その key の時だけグローバル設定を上書きできる（将来拡張）．

**Java 側 (`CaptureCategories.java`)**:

```java
package treesitter;

import java.nio.file.*;
import java.util.*;

public class CaptureCategories {
    public enum Category { COMMENT, STRING, RESERVED, NONE }

    private final Map<Category, List<String>> prefixes;
    private final Map<Category, Set<String>>  exacts;

    private CaptureCategories(Map<Category, List<String>> p, Map<Category, Set<String>> e) {
        this.prefixes = p; this.exacts = e;
    }

    public static CaptureCategories load(Path jsonFile) throws Exception {
        // capture-categories.json の構造:
        //   { "comment":  {"prefix":[...], "exact":[...]},
        //     "string":   {"prefix":[...], "exact":[...]},
        //     "reserved": {"prefix":[...], "exact":[...]} }
        // GrammarRegistry と同じ Jackson を流用する．
        Map<String, Map<String, List<String>>> raw =
            new ObjectMapper().readValue(jsonFile.toFile(),
                new TypeReference<Map<String, Map<String, List<String>>>>() {});

        Map<Category, List<String>> prefixes = new EnumMap<>(Category.class);
        Map<Category, Set<String>>  exacts   = new EnumMap<>(Category.class);

        for (Category cat : EnumSet.of(Category.COMMENT, Category.STRING, Category.RESERVED)) {
            Map<String, List<String>> entry =
                raw.getOrDefault(cat.name().toLowerCase(), Map.of());
            List<String> prefixList = entry.getOrDefault("prefix", List.of()).stream()
                .map(String::toLowerCase).toList();
            Set<String> exactSet = entry.getOrDefault("exact", List.of()).stream()
                .map(String::toLowerCase)
                .collect(java.util.stream.Collectors.toSet());
            prefixes.put(cat, prefixList);
            exacts.put(cat, exactSet);
        }
        return new CaptureCategories(prefixes, exacts);
    }

    /**
     * capture 名を分類する．
     * 判定の優先順位:
     *   1. 各カテゴリ内では exact が prefix より優先．
     *   2. カテゴリ間では COMMENT → STRING → RESERVED の順で評価し，先勝ち．
     *      - 例: capture 名 "string.comment" は STRING と COMMENT 両方の prefix にマッチし得るが，
     *        このルールにより COMMENT に分類される．曖昧さを避けたい場合は
     *        capture-categories.json の exact で上書きするか，.scm 側で capture 名を
     *        書き換えること．
     * いずれにもマッチしなければ NONE．
     */
    public Category classify(String captureName) {
        String c = captureName.toLowerCase();
        for (Category cat : EnumSet.of(Category.COMMENT, Category.STRING, Category.RESERVED)) {
            if (exacts.getOrDefault(cat, Set.of()).contains(c)) return cat;
            for (String pre : prefixes.getOrDefault(cat, List.of())) {
                if (c.startsWith(pre)) return cat;
            }
        }
        return Category.NONE;
    }
}
```

これにより：

- **「どの capture 名がどう分類されるか」**は `capture-categories.json` を見れば一目瞭然．
- **追加・変更が JSON 編集だけで完結**．Java の `if/else` チェインを直接いじる必要なし．
- **言語別の差**も外出し可能（`@string.escape` を予約語扱いにするか否か等）．

---

# 6. 既存ファイルの変更点

## 6.1 `OptionReader.java`（変更）

追加するフィールド・メソッドのみ示す．

```java
// === 追加フィールド ===
private boolean treeSitterMode = false;
public TreeSitterExtractor tsExtractor;   // tree-sitter モード時のみ使用

// === 追加 getter/setter ===
public boolean isTreeSitterMode()        { return treeSitterMode; }
public void setTreeSitterMode(boolean b) { this.treeSitterMode = b; }

// === 追加メソッド: ANTLRInitializer と並列 ===
public void treeSitterInitializer() throws Exception {
    extensionMapTrueEnd.put(getExtensionRegex(), getLanguage());

    // PreProcess が languageRuleMap を参照するので，空の枠を作っておく
    LangRuleConstructor lrc = new LangRuleConstructor();
    lrc.reserved = true;
    lrc.comment  = false;   // tsRanges が hook を奪うので形式上の値．null 防止の器．
    languageRuleMap.put(getLanguage(), lrc);

    // ★ ベースパス解決は ANTLRInitializer と同じ g4Read() を意図的に流用する．
    //   不用意な改良を避けるため新しい resolveProjectRoot() を設計しないこと．
    //   g4Read() の戻り値の親ディレクトリが grammarsv4/ や treesitter-grammars/
    //   を含むプロジェクトルートになっている前提．
    Path base = Paths.get(g4Read()).getParent();

    // レジストリと capture 分類設定をロード
    GrammarRegistry registry = GrammarRegistry.load(
            base.resolve("treesitter-config.json"));
    CaptureCategories categories = CaptureCategories.load(
            base.resolve("treesitter-queries").resolve("capture-categories.json"));

    // -l で渡された言語 key を解決．未登録なら例外で起動を止める
    GrammarRegistry.Entry e = registry.get(getLanguage());  // 例: "java" / "java-custom"
    Path grammarDir = base.resolve(e.grammar);
    Path queryFile  = base.resolve(e.query);

    // tsLanguageName は language key と分離して渡す（"java-custom" → "java" など）
    tsExtractor = new TreeSitterExtractor(e.tsLanguageName, queryFile, grammarDir, categories);
}
```

`readCommentReservedFiles()` は **tree-sitter モードでは呼ばない**（CLI パーサ／ランチャ側で分岐）．

## 6.2 `Lexer.java`（変更）

`doPreProcess` の分岐を 3 つに拡張し，`tokenizeAFileTreeSitter` を追加．

```java
IntStream.range(0, max).forEach(i -> {
    String path = fd.filePathList.get(i);
    String extension = path.substring(path.lastIndexOf('.') + 1);

    if (or.isTreeSitterMode()) {
        tokenizeAFileTreeSitter(path, i);
    } else if (or.isANTLRMode()) {
        tokenizeAFileANTLR(path, i);
    } else {
        tokenizeAFile(path, i, or.extensionMapTrueEnd.get(extension));
    }
    ps.plusProgress(max);
    tmpNGram[i] = Math.max(fd.tokenCountList[i] - or.getN() + 1, 0);
});
```

新規メソッド：

```java
private void tokenizeAFileTreeSitter(String filename, int i) {
    try {
        // 1. tree-sitter で範囲抽出
        TreeSitterRanges ranges = or.tsExtractor.extract(filename, or.getCharset());

        // 2. PreProcess を range 注入モードで動かす
        PreProcess pp = new PreProcess(or, or.getLanguage(), filename);
        pp.setTreeSitterRanges(ranges);  // ← 新規 setter
        pp.readFile();

        // 3. prep ファイル出力（既存と同じ）
        new CCFXPrepOutput(or.getDirectory(), pp.preList, or.getLanguage())
                .outputCCFXPrep(filename);
        plusLineCount(pp.nowLine, pp.tokenList.size());
        fd.lineCountList[i]  = pp.nowLine;
        fd.tokenCountList[i] = pp.tokenList.size();
    } catch (Exception e) {
        e.printStackTrace();
    }
}
```

`searchDirectory` の拡張子マッチ条件にも tree-sitter モードを追加：

```java
if (aFile.isFile() && last != -1 && (
        or.extensionList.contains(tmp)
     || (or.isANTLRMode()      && tmp.matches(or.getExtensionRegex()))
     || (or.isTreeSitterMode() && tmp.matches(or.getExtensionRegex()))
)) {
    fd.filePathList.add(aFile.getPath());
    fd.fileNameList.add(aFile.getAbsolutePath());
}
```

## 6.3 `PreProcess.java`（変更：hook 追加）

**字句分割本体は触らない**．`isComment` / `isLiteral` / `reType` の判定に hook を追加し，`TreeSitterRanges` が設定されていればそちらを優先する．

```java
// === 追加フィールド ===
private TreeSitterRanges tsRanges = null;
private boolean skipZeroToken = false;

public void setTreeSitterRanges(TreeSitterRanges r) {
    this.tsRanges = r;
    this.skipZeroToken = true;  // ANTLR モードと揃え，c_cond/c_loop/c_func/仮想{} を出さない
    this.doZero = false;        // 念のため二重ガード
}

// === 既存 isComment の冒頭に挿入 ===
private int isComment(String str, int i) {
    if (tsRanges != null) {
        if (tsRanges.isInComment(i)) {
            // コメント範囲ならその末尾までスキップ
            int end = tsRanges.endOfCommentAt(i);
            return Math.min(end, str.length());
        }
        return i; // 通常モードのコメントルールは tree-sitter モードでは使わない
    }
    // ↓ 既存ロジック（一切変更しない）
    for (int rule = 0; rule < commentRuleSize; rule++) { /* ... */ }
    return i;
}

// === 既存 isLiteral の冒頭に挿入 ===
private int isLiteral(int i, String str) {
    if (tsRanges != null) {
        if (tsRanges.isInString(i)) {
            int end = tsRanges.endOfStringAt(i);
            return Math.min(end, str.length());
        }
        return i;
    }
    // ↓ 既存ロジック（一切変更しない）
    // ...
    return i;
}

// === 予約語判定の hook 化 ===
private boolean isReserved(String str, int startIndex) {
    if (tsRanges != null) return tsRanges.isReserved(startIndex);
    return reservedWordList.contains(str);
}
```

そして `tokenize` 内の type 判定箇所：

```java
// 既存:
// Character.isDigit(strTmp.charAt(0)) ? NUMBER
//   : reservedWordList.contains(strTmp) ? RESERVE
//   : IDENTIFIER

// 変更後:
Character.isDigit(strTmp.charAt(0)) ? NUMBER
  : isReserved(strTmp, startIndex)  ? RESERVE
  : IDENTIFIER
```

さらに **`zeroTokenCheck` を tree-sitter モードでは丸ごとスキップ**する（§8.8 参照，ANTLR モードと挙動を揃えるため）．`tokenRegister` の冒頭を以下のように書き換える：

```java
private void tokenRegister(String str, int lineS, int clmS, int lineE, int clmE,
                           int sumStart, int sumEnd, int type) {
    if (!skipZeroToken) zeroTokenCheck(str, lineS, clmS, sumStart);  // ← 追加ガード
    tokenListAdd(new Token(str, lineS, clmS, lineE, clmE, type));
    preListAdd(new Pre(str, lineS, clmS, lineE, clmE, type, sumStart, sumEnd));
    beforeToken = str;
    beforeType = type;
}
```

これにより：

- **通常モード**：`reservedWordList` を参照し，`zeroTokenCheck` で `c_cond` / `c_loop` / `c_func` / 仮想 `{}` を従来通り挿入（挙動完全不変）．
- **ANTLR モード**：`PreProcessEase` を使い続けるため `zeroTokenCheck` 系の処理は元から走らない（挙動不変）．
- **tree-sitter モード**：`tsRanges.isReserved(offset)` で予約語判定し，`zeroTokenCheck` はスキップ → **ANTLR モードと同じ出力粒度**になる．

## 6.4 `CloneDetectorCLIParser.java`（変更）

`-ts` オプションを追加．

```java
private final String ts = "ts";

// addOptions() 内
opts.addOption(ts, "treesitter", true,
    "Use tree-sitter mode. Pass the extension regex.\n" +
    "The actual grammar/query is resolved from treesitter-config.json by the -l key.\n" +
    "Example: -ts java -l java                  (default grammar + highlights.scm)\n" +
    "Example: -ts java -l java-custom           (default grammar + custom ccfsw.scm)\n" +
    "Example: -ts java -l java-alt              (alternative grammar + its highlights.scm)\n" +
    "Example: -ts \"h|hh|hpp|c|cc|cpp\" -l cpp");

// commandline() 内（-antlr の処理の近く）
if (cl.hasOption(ts)) {
    if (cl.getOptionValue(ts) == null) {
        System.out.println("set extension regex as an argument.");
        throw new ParseException("");
    }
    if (cl.hasOption(antlr)) {
        System.out.println("-ts and -antlr are mutually exclusive");
        throw new ParseException("");
    }
    System.out.println("tree-sitter mode");
    or.setTreeSitterMode(true);
    or.setExtensionRegex(cl.getOptionValue(ts));
}
```

さらにランチャ側（`OptionReader` の初期化呼び出し箇所）で：

```java
if      (or.isTreeSitterMode()) or.treeSitterInitializer();
else if (or.isANTLRMode())      or.ANTLRInitializer();
else                            or.readCommentReservedFiles();
```

---

# 7. tree-sitter grammar の管理方針

## 7.1 submodule 採用

```bash
# 例：Java grammar を追加
git submodule add https://github.com/tree-sitter/tree-sitter-java \
  treesitter-grammars/tree-sitter-java
cd treesitter-grammars/tree-sitter-java && git checkout <fixed-commit-hash>
cd - && git add . && git commit -m "Pin tree-sitter-java to <hash>"
```

## 7.2 採用理由

- バージョンをコミットハッシュで完全固定 → **再現性**を保証．
- `.scm` の自作・上書きが容易（`treesitter-queries/<lang>/` に置くだけ）．
- C API / JNI へ移行する未来でも grammar の取得経路は不変．
- `tree-sitter` 単一の意思決定でバージョン管理できる．

## 7.3 受容するデメリット

- `tree-sitter` 実行環境が手元に必要（CLI または JNI）．
- submodule の `.gitmodules` が肥大化 → 言語別カテゴリで整理する．

---

# 8. 検討した懸念点と決定方針

## 8.1 parser は不要では？

- **結論**: tree-sitter query は CST に対して走るので parser は必須．
- **ただし** Java 側に parser バインディングを抱える必要はなく，**tree-sitter CLI を呼ぶ**ことで parser を CLI に閉じ込められる．
- 性能が問題になったら `tree-sitter-ng` 等の JNI バインディングに置換する．

## 8.2 字句分割クラスを使い回すか，別クラスにするか

- **結論**: **`PreProcess` を流用**（hook 追加方式）．
- 別クラスにすると「論文 3.1.3 の字句分割ルールを写経した別実装」に見えてしまい，研究上の主張が弱くなる．
- 同一クラスに `if (tsRanges != null)` 分岐を入れる方が，diff が明示的で「変更点は判定方式のみ」と主張できる．
- `PreProcessEase`（ANTLR 用）はそのまま温存し，tree-sitter モードでは使わない．

## 8.3 予約語を `Set<String>` で持つか，範囲で持つか

- **結論**: **範囲で持つ**．`Set<String>` は使わない．
- 理由：
    - grammar の記述揺れに影響されない．
    - サンプルコードからの事前抽出が不要．
    - `zeroTokenCheck` で `beforeToken.equals("if")` のような直接文字列比較も，`beforeType == RESERVE` か `isReserved(beforeOffset)` で代替できる．
- query キャプチャの分類ルールは `capture-categories.json` の `reserved.prefix` に書く（例: `["keyword", "reserved", "reserve"]`）．Java 側はキャプチャ範囲だけを受け取り，capture 名の分類は一切持たない（§5.7 参照）．

## 8.4 サンプルコードから予約語を事前抽出する案

- **採用しない**．サンプルの精度に依存する設計を避けるため．
- ファイル単位で query を毎回走らせる方式に統一する．

## 8.5 性能懸念

- query は comment / string / reserved を**同じ走査で取れる**ので追加コストは小さい．
- Java 側の判定は `List<Range>` の二分探索（O(log n)）で，`Set#contains` と同等以上．
- 最大のオーバーヘッドは **CLI プロセス起動コスト**．プロトタイプ段階では許容し，必要に応じて JNI 化．

## 8.6 `highlights.scm` をそのまま使うか，`ccfsw.scm` を自作するか

- **既定は `highlights.scm` をそのまま使う**．grammar 側でメンテされているコミュニティ標準を借りる方が，言語追加コストが最小になる．
- **`ccfsw.scm` は上書き手段**として用意．「ノード名で細かく分類したい」「`highlights.scm` に欲しい capture が無い」場合に書く．
- どちらを使うかは `treesitter-config.json` で各 language key ごとに切り替え可能．
- キャプチャ名の細分化（`@keyword.control` など）の吸収は `capture-categories.json` で行う（§5.7）ので，どちらの query を使っても Java コードは触らずに対応できる．
- 厳密性は当初から求めない方針．「動かしてみて妥当ならよい」段階での実装．

## 8.7 通常モードや ANTLR モードへの影響

- **完全に非破壊**．`ReservedWordFileReader` / `CommentOptionFileReader` / `Aleesa` / `CommentsRemoverUsingRegex` / `PreProcessEase` は一切変更しない．
- `PreProcess` は hook が `null` のときは既存ロジックを完全に通るため，通常モードの挙動は不変．

## 8.8 `zeroTokenCheck` の扱い（追加検証済み）

- **結論**: tree-sitter モードでは **`zeroTokenCheck` を完全にスキップ**する．ANTLR モードと挙動を揃える．
- **検証根拠**: 現行ソースを直接確認（2026-05-20）．
    - `aleesa/PreProcessEase.java`: `zeroTokenCheck` 自体が定義されていない．`zeroTokenAdd` は `tokenizeANTLRAvoidStr` の末尾で `"eof"` を 1 回吐くだけで，`c_cond` / `c_loop` / `c_func` / 仮想 `{` / 仮想 `}` のいずれも生成されない．
    - `clonedetector/PreProcess.java`: `zeroTokenCheck` は `private`．呼び出し元は `tokenRegister`（同じく private）の 1 箇所のみ．`tokenize` も private で `readFile` からのみ呼ばれる．外部から到達する経路は存在しない．
    - `clonedetector/Lexer.java`: ANTLR モード時は `tokenizeAFileANTLR` 経由で `new PreProcessEase(...)` のみを使用．`PreProcess` のインスタンスは生成しない．
- **したがって ANTLR モードでは `zeroTokenCheck` は実行されない**ことが確定．
- tree-sitter モードでも揃えるため，§6.3 の `skipZeroToken` フラグで丸ごとスキップする．`doZero = false` も併用して，`if/for/while/switch` 直後の `c_cond`/`c_loop` 分岐の漏れを防ぐ．
- **副次的な利点**: tree-sitter モードと ANTLR モードの prep 出力が直接比較できるようになり，「字句分割は同条件，予約語/コメント抽出方式だけが違う」状態を作れる．評価実験での比較公平性が確保しやすい．

## 8.9 capture 名分類のメンテナンス容易性

- **要件**: 「`@type.builtin` も予約語扱いにしたい」など，あとから capture 名のカテゴリ分けを変更したい．
- **解決**: 分類ルールは `capture-categories.json` に外出し（§5.7）．Java コード（`TreeSitterExtractor` の `switch` も含む）には**「カテゴリ enum と分類問い合わせ」しか書かない**．
- **どこを変えれば capture が変わるか**：
    - query 側で capture 名そのものを変える: `treesitter-queries/<key>/ccfsw.scm` または grammar の `highlights.scm`．
    - 分類ルールを変える: `treesitter-queries/capture-categories.json` を編集．
    - 上記いずれも **Java 再ビルド不要**．
- 言語別に分類を変えたい場合は `treesitter-queries/<key>/capture-categories.json` を置いて上書き．

## 8.10 grammar の柔軟な管理

- **要件**: ① 後から grammar を追加したい，② 同じ言語に複数の grammar を並列に持ちたい，③ 言語 key ごとに query ファイルを切り替えたい．
- **解決**: `treesitter-config.json` を language **key** 単位で持つ．`key` は `java`／`java-alt`／`java-custom` のように自由に命名できる．
    - 同じ `tsLanguageName` を共有しつつ，grammar や query を別々に持たせられる．
    - 新規 grammar の追加手順:
        1. `git submodule add <repo-url> treesitter-grammars/tree-sitter-<name>`
        2. `treesitter-config.json` に新しい key と `grammar` / `query` / `tsLanguageName` を追記．
        3. 起動時に `-l <新 key>` を渡す．
    - **Java 再ビルド不要**（実装は registry の key を引くだけなので）．
- 自作 query を使いたい時は `query` を `treesitter-queries/<key>/ccfsw.scm` に向ければよい．**`ccfsw.scm` の配置の目的はまさにこれ**（grammar 同梱の query では足りない・違う分類をしたい場合の置き場所）．
- registry が膨らんだら language カテゴリで分割した `treesitter-config.d/*.json` への分解も検討可能（将来課題）．

---

# 9. 移行手順（実装順）

1. **submodule 追加**: `tree-sitter-java` など 1 言語ぶんを追加してビルド可能にする．
2. **`Range` / `TreeSitterRanges` / `TreeSitterExtractor`（CLI 版）を実装**: CLI を呼んで出力をパースし，範囲リストを返せるところまで．
3. **`TreeSitterCommentRemover` を実装**: 動作確認は単体テスト．
4. **`PreProcess` に hook を追加**: `setTreeSitterRanges` と `isComment`/`isLiteral`/`isReserved` の分岐．既存テストが緑のまま通ることを確認．
5. **`OptionReader.treeSitterInitializer()` を追加**: パスの導出と `tsExtractor` の生成．
6. **`Lexer.tokenizeAFileTreeSitter` を追加**: 既存 `tokenizeAFile` を参考に，最小差分で書く．
7. **`CloneDetectorCLIParser` に `-ts` を追加**: 通常モード／ANTLRモードと相互排他にする．
8. **`ccfsw.scm`（Java 用）を作成**: 最小構成（comment / string / 主要予約語）でクローン検出が動くことを確認．
9. **他言語に展開**: C/C++, Python など．
10. **CLI → JNI 移行**（性能が問題になったら）: `tree-sitter-ng` を導入し，`TreeSitterExtractor` の内部実装だけを差し替え．
11. **使い方ドキュメントを整備**（§11 参照）: 実装が一通り動作した段階でユーザ向けドキュメントを書く．コード変更よりもこちらを忘れると言語追加コストが下がらない．

---

# 11. 実装後に整備するドキュメント

コードを書くのと同じくらい重要．以下の 4 点をリポジトリの `docs/` または `README` 配下に用意する．

## 11.1 ユーザー向け: 起動手順

- tree-sitter CLI のインストール手順（バージョンはピン留め）．
- submodule の初期化: `git submodule update --init --recursive`．
- 3 モードの起動例（通常 / `-antlr` / `-ts`）と出力差分の見れるサンプルコマンド．
- `-ts java -l java`／`-l java-custom`／`-l java-alt` のどれをいつ使うかのガイド．

## 11.2 ユーザー向け: 言語を追加する手順

- 新しい tree-sitter grammar を submodule として追加する手順（コミットハッシュ固定を含む）．
- `treesitter-config.json` へのエントリ追加例（`grammar` / `query` / `tsLanguageName`）．
- 同じ言語に別 grammar を並列させたいときの key 命名例（`java-alt` など）．
- highlights.scm をそのまま使うケースと自作 `ccfsw.scm` を置くケースの使い分け．

## 11.3 ユーザー向け: capture 名の分類をカスタマイズする手順

- `treesitter-queries/capture-categories.json` のスキーマと認識ルール（exact 優先 → prefix，カテゴリ順は COMMENT/STRING/RESERVED）．
- 「`@type.builtin` も予約語扱いにしたい」などの典型例を 1～2 個載せる．
- 言語別オーバーライド（`treesitter-queries/<key>/capture-categories.json`）の規約（将来拡張）．

## 11.4 開発者向け: 内部アーキテクチャメモ

- 3 モードのクラスダイアグラム（どのクラスがどのモードで使われるか）．
- `PreProcess` の hook 点（`isComment` / `isLiteral` / `isReserved` / `skipZeroToken`）の一覧と動作仕様．
- `tree-sitter query` CLI 出力のパース仕様（§5.3 のサンプルを転載）．
- 将来 JNI 化する際の差し替え点（`TreeSitterExtractor.runQueryCli` をわずかに差し替えるだけ）．

---

# 12. 残課題・今後の検討事項

- 行をまたぐ raw string（Python `"""..."""`，C# `@"..."`，C++ raw string）の **end byte が CCFX prep の `lineCountList` と整合するか**の確認．
- 大規模リポジトリでの CLI 呼び出しコストの実測．
- `ccfsw.scm` の言語ごとのテンプレ作成．`highlights.scm` 流用と自作のどちらに重心を置くか，言語ごとに方針を決める．
- ANTLR モードの将来的な廃止可否（tree-sitter モードで完全代替できることが確認できれば）．
- 評価実験（論文 4.2 以降相当）は今後の課題として別途．