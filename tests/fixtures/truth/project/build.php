<?php
require 'vendor/autoload.php';
if (file_put_contents('result.txt', (string) fixture_sum(2, 3)) !== 1) {
    exit(1);
}
echo "built result.txt\n";
