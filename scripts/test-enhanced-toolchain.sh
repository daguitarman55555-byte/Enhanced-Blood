#!/usr/bin/env bash
# Build a fresh patched standard-library sysroot and test it with the pinned bootstrap.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
bash scripts/apply-patches.sh
mkdir -p "$root/build"
store="$(mktemp -d "$root/build/enhanced-std.XXXXXX")"
(
    cd upstream
    BLOOD_JOBS="${BLOOD_JOBS:-1}" blood build --std-store "$store"
)
export BLOOD_STD_STORE="$store"
bash scripts/test.sh
printf 'Validated patched standard-library store: %s\n' "$store"
printf 'Use it with: export BLOOD_STD_STORE=%q\n' "$store"
