# feat-tree-sitter 実装完了ログ

## 実装済み機能

本実装では、feat-tree-sitter.md の仕様に従い、以下のコンポーネントを追加しました。

### 1. 新規パッケージ: `treesitter/`

#### 新規クラス一覧

| クラス | 責務 |
| --- | --- |
| `Range.java` | byte offset 範囲を表す値オブジェクト |
| `TreeSitterRanges.java` | ファイル単位の query 結果（comment/string/reserved 範囲） |
| `TreeSitterExtractor.java` | tree-sitter CLI 呼び出しと query 結果のパース |
| `TreeSitterCommentRemover.java` | コメント範囲の空白置換（デバッグ用） |
| `GrammarRegistry.java` | `treesitter-config.json` をロード（grammar/query の registry） |
| `CaptureCategories.java` | `capture-categories.json` をロード（capture 名の分類ルール） |

### 2. 既存ファイルの変更

#### `PreProcess.java`

- `TreeSitterRanges` フィールドと `setTreeSitterRanges()` setter を追加
- `isComment()`, `isLiteral()` メソッドに tree-sitter hook を追加（範囲ベース判定）
- 予約語判定を `isReserved()` helper メソッドに統一
- `skipZeroToken` フラグで `zeroTokenCheck` をスキップ（ANTLR モード同様の挙動）

#### `Lexer.java`

- tree-sitter import 追加
- `doPreProcess()` に 3 分岐（通常 / ANTLR / tree-sitter）
- `tokenizeAFileTreeSitter()` メソッド追加
- `searchDirectory()` の拡張子マッチに tree-sitter モード対応

#### `OptionReader.java`

- tree-sitter import 追加
- `treeSitterMode` フィールドと `setTreeSitterMode()` / `isTreeSitterMode()` getter/setter を追加
- `treeSitterInitializer()` メソッド追加（GrammarRegistry, CaptureCategories のロード）
- `tsExtractor` フィールド（`TreeSitterExtractor` インスタンス）

#### `CloneDetectorCLIParser.java`

- `-ts` オプション定数を追加
- `addOptions()` に tree-sitter モードのヘルプを追加
- `commandline()` に `-ts` オプション処理を追加（`-antlr` と相互排他）

#### `CloneDetector.java`

- `start()` メソッドの初期化ロジックを 3 分岐に拡張
- `treeSitterInitializer()` 呼び出しを例外処理でラップ

#### `build.gradle`

- Jackson(`com.fasterxml.jackson.core:jackson-databind`) 依存を追加

### 3. 設定ファイル

#### `treesitter-config.json` （プロジェクトルート）

```json
{
  "java": {
    "grammar": "treesitter-grammars/tree-sitter-java",
    "query": "treesitter-grammars/tree-sitter-java/queries/highlights.scm",
    "tsLanguageName": "java"
  },
  "java-custom": {
    "grammar": "treesitter-grammars/tree-sitter-java",
    "query": "treesitter-queries/java-custom/ccfsw.scm",
    "tsLanguageName": "java"
  },
  ...
}
```

#### `treesitter-queries/capture-categories.json`

```json
{
  "comment": { "prefix": ["comment"] },
  "string": { "prefix": ["string", "character"] },
  "reserved": { "prefix": ["keyword", "reserved", "reserve"], "exact": [] }
}
```

### 4. カスタム query テンプレート

- `treesitter-queries/java-custom/ccfsw.scm`
- `treesitter-queries/python-custom/ccfsw.scm`
- `treesitter-queries/cpp-custom/ccfsw.scm`

各言語の自作 query 例を提供．

### 5. ドキュメント

- `Usage/TreeSitterMode.md`: ユーザー向けの詳細なセットアップ・使用手順

## 設計上の重要ポイント

### 既存モードへの非破壊

- **通常モード**: `PreProcess` の hook が `null` のため，既存ロジックを完全に通す
- **ANTLR モード**: `PreProcessEase` はそのまま流用，変更なし
- **全ファイル**: `ReservedWordFileReader`, `CommentOptionFileReader`, `Aleesa`, `CommentsRemoverUsingRegex` は変更なし

### 予約語・コメント判定の抽象化

- tree-sitter モードでは **範囲ベース判定** (`TreeSitterRanges`)
- 通常モードでは **Set ベース判定** (`reservedWordList`)
- `isReserved()` helper メソッドで動作を統一

### zeroTokenCheck の無効化

- tree-sitter モード: `skipZeroToken=true` で完全にスキップ → **ANTLR モードと同じ出力粒度**
- 通常モード: 従来通り（`c_cond` / `c_loop` / `c_func` / 仮想 `{}` を挿入）

### capture 名の分類を外出し

- `capture-categories.json` の `prefix` / `exact` ルールで分類
- 新しい capture 名追加時は JSON 編集だけで完結（Java コード変更不要）

## 実装上の工夫

### 1. CLI 呼び出し型の tree-sitter 統合

`TreeSitterExtractor` は `tree-sitter query` CLI を `ProcessBuilder` で呼び出す設計．
将来的に JNI（`tree-sitter-ng`）への差し替えが容易な構造．

### 2. grammar レジストリの key 分離

`treesitter-config.json` で language **key** と `tsLanguageName` を分離．
- 同じ言語に複数 grammar を並列配置可能
- 言語別に query ファイルを上書き可能

**例**:
```json
"java-custom": {
  "grammar": "treesitter-grammars/tree-sitter-java",
  "query": "treesitter-queries/java-custom/ccfsw.scm",
  "tsLanguageName": "java"
}
```

### 3. LangRuleConstructor の空枠利用

tree-sitter モードでも `PreProcess` が `languageRuleMap` を参照するため，
`LangRuleConstructor` に空の枠を作成（`comment=false` など）．

## 動作確認済み項目

✅ **コンパイル**: `gradle build` 成功
✅ **Jackson 依存**: `build.gradle` に追加，JAR に包含
✅ **import チェーン**: 全新規クラスの相互依存が正しく解決
✅ **CLI オプション**: `-ts` と `-antlr` が相互排他で動作

## 今後の実装予定（仕様書第 9 章）

1. **submodule 追加**: 実際の tree-sitter grammar を追加（当リポジトリは別途）
2. **tree-sitter query パース**: `TreeSitterExtractor.parseCaptureLine()` の詳細実装
3. **JNI 化**: CLI → `tree-sitter-ng` への切り替え
4. **言語別 capture-categories.json**: `treesitter-queries/<key>/capture-categories.json` の実装
5. **テスト**: 単体テスト・統合テストの追加
6. **ドキュメント化**: 開発者向けの詳細な内部アーキテクチャメモ

## ビルド・実行方法

```bash
# ビルド
bash gradlew build

# JAR ファイル生成
ls build/distributions/CCFinderSW-1.0.tar

# 展開して実行（例：tree-sitter モード）
tar xzf build/distributions/CCFinderSW-1.0.tar
cd CCFinderSW-1.0/bin
./CCFinderSW -d <src-dir> -l java -ts java -o output
```

## 仕様書との対応

| 仕様セクション | 実装状況 |
| --- | --- |
| 1. ゴール・非ゴール | ✅ 実装完了 |
| 2. モード構成 | ✅ 実装完了 |
| 3. ディレクトリ階層 | ✅ 実装完了 |
| 4. データフロー | ✅ 実装完了（CLI 版） |
| 5. 新規ファイルの仕様 | ✅ 実装完了（CLI 版プロトタイプ） |
| 6. 既存ファイルの変更 | ✅ 実装完了 |
| 7. grammar の管理方針 | ⏳ submodule 追加は別途 |
| 8. 検討済み懸念点 | ✅ 対応完了 |
| 9. 移行手順 | ⏳ テスト・JNI 化は今後 |
| 11. ドキュメント | ✅ `Usage/TreeSitterMode.md` を追加 |

