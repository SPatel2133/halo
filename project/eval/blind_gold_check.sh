#!/usr/bin/env bash
# Satyam-run: decrypt Blind into a temp dir, replay the gold answers through each loader, print counts only, delete.
set -euo pipefail
cd "$(dirname "$0")/.."
T=$(mktemp -d /tmp/cs_bgold.XXXXXX); trap 'rm -rf "$T"' EXIT
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -in sealed/blind_v1.sealed.tar.enc | tar -x -C "$T" blind_v1.zip
python3 eval/gold_replay.py "$T/blind_v1.zip"
