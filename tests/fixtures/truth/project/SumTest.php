<?php
if (file_get_contents('result.txt') !== '5') {
    fwrite(STDERR, "fixture: incorrect PHP sum\n");
    exit(1);
}
echo "OK (1 test)\n";
