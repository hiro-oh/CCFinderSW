# Tree-sitter capture category simple report

計３１種

comment: @comment
string: @string, @character
reserved: @keyword, @reserved, @reserve

## 基盤言語のハイライト情報も利用する言語
- cpp
- typescript

## ハイライト記述が存在しない
- fluent
- ql-dbscheme
- razor
- swift
- tsq
- verilog

## 言語や文法上持ちにくい
- embedded-template
- html
- json
- regex
- toml

## JavaScriptのソースコードに注釈を記述するためのコメント記法
jsdoc

## 恐らく対応可能だが，公式ドキュメントに未定義
- agda

## 調査結果
| language | query_found | comment | string | reserved | captures |
| --- | --- | --- | --- | --- | --- |
| agda | yes | yes | <span style="color:red"><strong>no</strong></span> | yes | `@comment`, `@constant`, `@constant.macro`, `@constructor`, `@function`, `@include`, `@keyword`, `@namespace`, `@punctuation.bracket`, `@type`, `@type.builtin`, `@variable` |
| bash | yes | yes | yes | yes | `@comment`, `@constant`, `@embedded`, `@function`, `@keyword`, `@number`, `@operator`, `@property`, `@string` |
| c | yes | yes | yes | yes | `@comment`, `@constant`, `@delimiter`, `@function`, `@function.special`, `@keyword`, `@label`, `@number`, `@operator`, `@property`, `@string`, `@type`, `@variable` |
| c-sharp | yes | yes | yes | yes | `@attribute`, `@comment`, `@constant.builtin`, `@constructor`, `@function`, `@keyword`, `@module`, `@number`, `@operator`, `@property.definition`, `@punctuation.bracket`, `@punctuation.delimiter`, `@string`, `@string.escape`, `@type`, `@type.builtin`, `@variable`, `@variable.parameter` |
| cpp | yes | <span style="color:red"><strong>no</strong></span> | yes | yes | `@constant`, `@function`, `@keyword`, `@module`, `@string`, `@type`, `@variable.builtin` |
| css | yes | yes | yes | yes | `@attribute`, `@charset`, `@comment`, `@function`, `@import`, `@keyframes`, `@keyword`, `@media`, `@namespace`, `@number`, `@operator`, `@property`, `@punctuation.bracket`, `@punctuation.delimiter`, `@string`, `@string.special`, `@supports`, `@tag`, `@type`, `@variable` |
| embedded-template | yes | yes | <span style="color:red"><strong>no</strong></span> | yes | `@comment`, `@keyword` |
| fluent | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | - |
| go | yes | yes | yes | yes | `@comment`, `@constant.builtin`, `@escape`, `@function`, `@function.builtin`, `@function.method`, `@keyword`, `@number`, `@operator`, `@property`, `@string`, `@type`, `@variable` |
| haskell | yes | yes | yes | yes | `@_name`, `@_op`, `@_type`, `@boolean`, `@character`, `@comment`, `@comment.documentation`, `@constructor`, `@function`, `@function.call`, `@keyword`, `@keyword.conditional`, `@keyword.debug`, `@keyword.directive`, `@keyword.exception`, `@keyword.import`, `@keyword.repeat`, `@module`, `@number`, `@number.float`, `@operator`, `@punctuation.bracket`, `@punctuation.delimiter`, `@spell`, `@string`, `@string.special.symbol`, `@type`, `@variable`, `@variable.member`, `@variable.parameter` |
| html | yes | yes | yes | <span style="color:red"><strong>no</strong></span> | `@attribute`, `@comment`, `@constant`, `@punctuation.bracket`, `@string`, `@tag`, `@tag.error` |
| java | yes | yes | yes | yes | `@attribute`, `@comment`, `@constant`, `@constant.builtin`, `@function.builtin`, `@function.method`, `@keyword`, `@number`, `@operator`, `@string`, `@string.escape`, `@type`, `@type.builtin`, `@variable`, `@variable.builtin` |
| javascript | yes | yes | yes | yes | `@attribute`, `@comment`, `@constant`, `@constant.builtin`, `@constructor`, `@embedded`, `@function`, `@function.builtin`, `@function.method`, `@keyword`, `@number`, `@operator`, `@property`, `@punctuation.bracket`, `@punctuation.delimiter`, `@punctuation.special`, `@string`, `@string.special`, `@tag`, `@variable`, `@variable.builtin`, `@variable.parameter` |
| jsdoc | yes | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | yes | `@keyword`, `@type` |
| json | yes | yes | yes | <span style="color:red"><strong>no</strong></span> | `@comment`, `@constant.builtin`, `@escape`, `@number`, `@string`, `@string.special.key` |
| julia | yes | yes | yes | yes | `@_pipe`, `@boolean`, `@character`, `@comment`, `@constant.builtin`, `@function.builtin`, `@function.call`, `@function.macro`, `@keyword`, `@keyword.conditional`, `@keyword.conditional.ternary`, `@keyword.exception`, `@keyword.function`, `@keyword.import`, `@keyword.modifier`, `@keyword.operator`, `@keyword.repeat`, `@keyword.return`, `@keyword.type`, `@number`, `@number.float`, `@operator`, `@punctuation.bracket`, `@punctuation.delimiter`, `@punctuation.special`, `@string`, `@string.documentation`, `@string.escape`, `@string.special`, `@string.special.symbol`, `@type`, `@type.builtin`, `@type.definition`, `@variable`, `@variable.builtin`, `@variable.member` |
| ocaml | yes | yes | yes | yes | `@comment`, `@constant`, `@constructor`, `@escape`, `@function`, `@function.builtin`, `@function.method`, `@keyword`, `@module`, `@number`, `@operator`, `@property`, `@punctuation.bracket`, `@punctuation.delimiter`, `@punctuation.special`, `@string`, `@string.special`, `@tag`, `@type`, `@type.builtin`, `@variable`, `@variable.parameter` |
| php | yes | yes | yes | yes | `@comment`, `@constant`, `@constant.builtin`, `@constructor`, `@function`, `@function.builtin`, `@function.method`, `@keyword`, `@module`, `@module.builtin`, `@number`, `@operator`, `@property`, `@string`, `@tag`, `@type`, `@type.builtin`, `@variable`, `@variable.builtin` |
| python | yes | yes | yes | yes | `@comment`, `@constant`, `@constant.builtin`, `@constructor`, `@embedded`, `@escape`, `@function`, `@function.builtin`, `@function.method`, `@keyword`, `@number`, `@operator`, `@property`, `@punctuation.special`, `@string`, `@type`, `@variable` |
| ql | yes | yes | yes | yes | `@attribute`, `@comment`, `@function`, `@keyword`, `@number`, `@operator`, `@punctuation.bracket`, `@punctuation.delimiter`, `@string`, `@type`, `@type.builtin`, `@variable` |
| ql-dbscheme | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | - |
| razor | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | - |
| regex | yes | <span style="color:red"><strong>no</strong></span> | yes | <span style="color:red"><strong>no</strong></span> | `@character.special`, `@constant.character`, `@escape`, `@number`, `@operator`, `@property`, `@punctuation.bracket`, `@punctuation.delimiter`, `@string` |
| ruby | yes | yes | yes | yes | `@comment`, `@constant`, `@constant.builtin`, `@constructor`, `@embedded`, `@escape`, `@function.method`, `@function.method.builtin`, `@keyword`, `@number`, `@operator`, `@property`, `@punctuation.bracket`, `@punctuation.delimiter`, `@punctuation.special`, `@string`, `@string.special.regex`, `@string.special.symbol`, `@variable`, `@variable.builtin`, `@variable.parameter` |
| rust | yes | yes | yes | yes | `@attribute`, `@comment`, `@comment.documentation`, `@constant`, `@constant.builtin`, `@constructor`, `@escape`, `@function`, `@function.macro`, `@function.method`, `@keyword`, `@label`, `@operator`, `@property`, `@punctuation.bracket`, `@punctuation.delimiter`, `@string`, `@type`, `@type.builtin`, `@variable.builtin`, `@variable.parameter` |
| scala | yes | yes | yes | yes | `@attribute`, `@boolean`, `@comment`, `@conditional`, `@constant.builtin`, `@constructor`, `@exception`, `@float`, `@function`, `@function.builtin`, `@function.call`, `@include`, `@keyword`, `@keyword.function`, `@keyword.operator`, `@keyword.return`, `@method`, `@method.call`, `@namespace`, `@none`, `@number`, `@operator`, `@parameter`, `@property`, `@punctuation.bracket`, `@punctuation.delimiter`, `@punctuation.special`, `@repeat`, `@spell`, `@storageclass`, `@string`, `@type`, `@type.definition`, `@type.qualifier`, `@variable`, `@variable.builtin` |
| swift | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | - |
| toml | yes | yes | yes | <span style="color:red"><strong>no</strong></span> | `@comment`, `@constant.builtin`, `@number`, `@operator`, `@property`, `@punctuation.bracket`, `@punctuation.delimiter`, `@string`, `@string.special` |
| tsq | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | - |
| typescript | yes | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | yes | `@keyword`, `@punctuation.bracket`, `@type`, `@type.builtin`, `@variable.parameter` |
| verilog | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | <span style="color:red"><strong>no</strong></span> | - |

