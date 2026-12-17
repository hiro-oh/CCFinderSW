; ccfsw.scm （C/C++ 用カスタムクエリの例）

; --- コメント ---
(comment)  @comment

; --- 文字列リテラル ---
[(string_literal) (char_literal) (raw_string_literal)] @string

; --- 予約語 ---
[
  "if" "else" "switch" "case" "default"
  "for" "while" "do" "break" "continue"
  "return" "goto"
  "struct" "union" "enum" "class" "namespace"
  "public" "private" "protected"
  "virtual" "override" "final"
  "template" "typename"
  "try" "catch" "throw"
  "const" "constexpr" "volatile" "static" "extern" "inline"
  "void" "char" "short" "int" "long" "float" "double"
  "signed" "unsigned"
  "true" "false" "nullptr"
  "auto" "decltype" "sizeof"
  "new" "delete" "this"
] @keyword
