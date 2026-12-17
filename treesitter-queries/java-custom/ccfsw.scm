; ccfsw.scm （Java 用カスタムクエリの例）
; このファイルは自作 query が必要な場合だけ使用．
; 既定は treesitter-grammars/tree-sitter-java/queries/highlights.scm を利用．

; --- コメント ---
(line_comment)  @comment
(block_comment) @comment

; --- 文字列リテラル ---
[(string_literal) (character_literal)] @string

; --- 予約語 ---
; tree-sitter-java の captures に基づく．
; 表記揺れは capture-categories.json で吸収（例: @keyword.control も @keyword として分類可能）
[
  "if" "else" "for" "while" "do" "switch" "case" "default"
  "return" "break" "continue" "throw" "throws" "try" "catch" "finally"
  "class" "interface" "enum" "extends" "implements" "package" "import"
  "public" "private" "protected" "static" "final" "abstract"
  "new" "this" "super" "void" "null" "true" "false"
  "synchronized" "volatile" "transient" "native" "strictfp"
] @keyword
