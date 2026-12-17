<?php
function build_original($value) {
    $first = <<<TXT
alpha value
TXT;
    $second = <<<TXT
beta value
TXT;
    $third = <<<TXT
gamma value
TXT;
    $fourth = <<<TXT
delta value
TXT;
    $fifth = <<<TXT
epsilon value
TXT;
    return $first . $second . $third . $fourth . $fifth . $value;
}
?>
