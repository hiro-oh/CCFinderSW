<?php
function accumulate_values(array $values): int {
    $total = 0;
    foreach ($values as $value) {
        if ($value > 0) {
            $total += $value * 2;
        } else {
            $total -= $value;
        }
    }
    return $total;
}

function print_report(array $values): void {
    $result = accumulate_values($values);
    echo "value={$result}\n";
}

print_report([1, -2, 3, 4]);
print_report([5, 6, -7, 8]);
?>
