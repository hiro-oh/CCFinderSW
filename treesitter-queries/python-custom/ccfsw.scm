; ccfsw.scm （Python 用カスタムクエリの例）

; --- コメント ---
(comment)  @comment

; --- 文字列リテラル ---
[(string) (f_string)] @string

; --- 予約語 ---
[
  "if" "elif" "else"
  "for" "while" "break" "continue"
  "def" "class" "return"
  "import" "from" "as"
  "try" "except" "finally" "raise"
  "with" "pass" "assert"
  "True" "False" "None"
  "and" "or" "not" "in" "is"
  "lambda" "yield" "global" "nonlocal"
] @keyword
