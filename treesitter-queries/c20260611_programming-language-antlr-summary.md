# プログラミング言語とCCFinderSWのANTLR対応状況

調査日: 2026-06-11

## 対象

「記述した内容を実行・評価することで、何らかの処理を行う言語」を
プログラミング言語として扱った。

- `QL`は、問い合わせをCodeQLエンジンが評価する宣言型言語のため含める。
- `Verilog`は、記述した動作をシミュレーション・合成できるため含める。

対象は次の20言語である。

## ANTLR文法からの機械抽出

ここでの「抽出可」は、CCFinderSWにANTLR文法が同梱され、`Aleesa`が
コメント・文字列・予約語の3種類の正規表現を生成できることを表す。
実ソースに対する正確性までは意味しない。

| language | 3情報の機械抽出 | 同梱grammar |
| --- | :---: | --- |
| Agda | × | - |
| Bash | × | - |
| C | ○ | `c` |
| C# | ○ | `csharp` |
| C++ | ○ | `cpp` |
| Go | ○ | `golang` |
| Haskell | × | - |
| Java | ○ | `java9` |
| JavaScript | ○ | `ecmascript` |
| Julia | × | - |
| OCaml | × | - |
| PHP | ○ | `php` |
| Python | ○ | `python3` |
| QL | × | - |
| Ruby | × | - |
| Rust | × | - |
| Scala | ○ | `scala` |
| Swift | ○ | `swift3` |
| TypeScript | × | - |
| Verilog | ○ | `verilog` |

## ANTLRでは誤るがtree-sitterでは取得できる例

次の5言語は実ソースで差を確認した。

| language | ANTLR側の問題 | tree-sitter側 |
| --- | --- | --- |
| C++ | 複数行raw stringを文字列として認識せず、内部の`//`をコメントとして除去 | raw string全体を`@string`で取得 |
| C# | raw stringを含むsourceの広い範囲を文字列と誤認 | raw stringだけを`@string`で取得 |
| Java | Java 9文法のためtext blockに未対応し、内部の`//`をコメントとして除去 | text block全体を`@string`で取得 |
| PHP | heredocを含むsourceの広い範囲をコメント・文字列として誤分類 | heredocとbodyを`@string`で取得 |
| Scala | 行コメントの`//`だけを除去し、後続のコメント本文がcodeとして残る | 行コメント全体を`@comment`で取得 |

原因は、ANTLR自体ではなく、`Aleesa`がANTLR文法のlexer mode、action、
再帰構造などを単一のJava正規表現へ変換していることにある。

## 結論

| 対象言語数 | 3情報を機械抽出可 | 文法未同梱 | 形式上の抽出率 |
| ---: | ---: | ---: | ---: |
| 20 | 11 | 9 | 55% |

11言語のうち少なくとも上記5言語には既知の誤抽出がある。
したがって、55%をそのまま「正しく対応している割合」とは扱えない。
