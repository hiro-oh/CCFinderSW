#!/usr/bin/env bash
# diff_ccfsw_results.sh
# results/antlr/ と results/tree-sitter/ に存在する対応ファイルの diff を取り、
# results/diff/*.diff に出力する。

set -u

ANTLR_DIR="results/antlr"
TS_DIR="results/tree-sitter"
OUT_DIR="results/diff"

mkdir -p "$OUT_DIR"

FILES=(
  "c_pair_ccfsw.txt"
  "c_set_ccfsw.txt"
  "cpp_pair_ccfsw.txt"
  "cpp_set_ccfsw.txt"
  "csharp_pair_ccfsw.txt"
  "csharp_set_ccfsw.txt"
  "css3_pair_ccfsw.txt"
  "css3_set_ccfsw.txt"
  "ecmascript_pair_ccfsw.txt"
  "ecmascript_set_ccfsw.txt"
  "golang_pair_ccfsw.txt"
  "golang_set_ccfsw.txt"
  "html_pair_ccfsw.txt"
  "html_set_ccfsw.txt"
  "java9_pair_ccfsw.txt"
  "java9_set_ccfsw.txt"
  "lua_pair_ccfsw.txt"
  "lua_set_ccfsw.txt"
  "objective-c_pair_ccfsw.txt"
  "objective-c_set_ccfsw.txt"
  "php_pair_ccfsw.txt"
  "php_set_ccfsw.txt"
  "python3_pair_ccfsw.txt"
  "python3_set_ccfsw.txt"
  "scala_pair_ccfsw.txt"
  "scala_set_ccfsw.txt"
  "verilog_pair_ccfsw.txt"
  "verilog_set_ccfsw.txt"
  "xml_pair_ccfsw.txt"
  "xml_set_ccfsw.txt"
)

total=0
same=0
diff_count=0
missing=0

for f in "${FILES[@]}"; do
  total=$((total + 1))
  a="$ANTLR_DIR/$f"
  t="$TS_DIR/$f"
  out="$OUT_DIR/${f%.txt}.diff"

  if [[ ! -f "$a" || ! -f "$t" ]]; then
    echo "[SKIP] missing: $f"
    [[ ! -f "$a" ]] && echo "        not found: $a"
    [[ ! -f "$t" ]] && echo "        not found: $t"
    missing=$((missing + 1))
    continue
  fi

  if diff -u "$a" "$t" > "$out"; then
    echo "[SAME] $f"
    same=$((same + 1))
    # 差分がなければ空ファイルなので削除したい場合は次行を有効化
    # rm -f "$out"
  else
    echo "[DIFF] $f -> $out"
    diff_count=$((diff_count + 1))
  fi
done

echo
echo "----- summary -----"
echo "total : $total"
echo "same  : $same"
echo "diff  : $diff_count"
echo "miss  : $missing"
echo "output: $OUT_DIR/"