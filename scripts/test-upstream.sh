#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/apply-patches.sh
cd upstream
blood load --stage-only .
blood check std/bigint/arith.blood
blood test -k 'pow' std/bigint_tests.blood
blood test std/bigint_tests.blood
blood test pkg/rational
blood lint std/bigint/arith.blood
