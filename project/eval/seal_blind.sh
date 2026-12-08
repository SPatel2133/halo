#!/usr/bin/env bash
# Seal the Blind set with a passphrase only Satyam knows (plan v4 WP-E2). Run it yourself in a terminal; the
# passphrase is typed at the prompt and never stored, logged or passed on the command line.
#
#   bash project/eval/seal_blind.sh
#
# Output: project/sealed/blind_v1.sealed.tar.enc (AES-256-CBC, PBKDF2 600k iterations), and its SHA-256 appended to
# eval/BLIND_SEAL.md. Decrypt for the final run with:
#   openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in sealed/blind_v1.sealed.tar.enc | tar -x -C <dir>
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f sealed/blind_v1.zip ] || { echo "sealed/blind_v1.zip not found"; exit 1; }
want=25e13c461a10b864fb901e335db2f41073c3ac8b5bd061e171d773804d14992a
got=$(shasum -a 256 sealed/blind_v1.zip | cut -d' ' -f1)
[ "$got" = "$want" ] || { echo "zip hash mismatch: $got"; exit 1; }
tar -C sealed -c blind_v1.zip label_review | openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -salt \
    -out sealed/blind_v1.sealed.tar.enc
h=$(shasum -a 256 sealed/blind_v1.sealed.tar.enc | cut -d' ' -f1)
# round-trip check (asks for the passphrase again): the archive must decrypt to the same zip
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in sealed/blind_v1.sealed.tar.enc | tar -xO blind_v1.zip \
    | shasum -a 256 | grep -q "$want" && echo "round-trip OK"
printf '\n## Encrypted seal\n- `sealed/blind_v1.sealed.tar.enc` (zip + label_review), AES-256-CBC/PBKDF2-600k, key held by Satyam only.\n- SHA-256 of the encrypted archive: `%s` (%s)\n' "$h" "$(date '+%Y-%m-%d %H:%M %Z')" >> eval/BLIND_SEAL.md
echo "encrypted archive SHA-256: $h"
echo "Plaintext still present: sealed/blind_v1.zip and sealed/label_review/ (also ~/Downloads/halo/blind_v1*.zip)."
echo "Delete them yourself once you have stored the passphrase safely."
