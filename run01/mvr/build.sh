#!/bin/bash
set -euo pipefail

TARGET="/tmp/zti_cpp"
echo "==> Kompiliere mvr/main.cpp (Goldene Form) nach $TARGET..."
g++ -O2 -std=c++17 mvr/main.cpp -lcrypto -o "$TARGET"
echo "==> Kompilierung erfolgreich."
echo "==> Starte Selbsttest..."
"$TARGET" test
