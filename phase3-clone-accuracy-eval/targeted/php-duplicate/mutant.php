<?php
function build_mutant($number) {
    $one = <<<TXT
changed text
TXT;
    $two = <<<TXT
changed text
TXT;
    $three = <<<TXT
changed text
TXT;
    $four = <<<TXT
changed text
TXT;
    $five = <<<TXT
changed text
TXT;
    return $one . $two . $three . $four . $five . $number;
}
?>
