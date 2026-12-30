#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
pinned=5e39bf1df33b6f948a10ad29dc8060682bf0233d
git submodule update --init upstream
test "$(git -C upstream rev-parse HEAD)" = "$pinned"
for patch in "$PWD"/patches/*.patch; do
    if git -C upstream apply --reverse --check "$patch" 2>/dev/null; then
        echo "Already applied: $(basename "$patch")"
    else
        git -C upstream apply --check "$patch"
        git -C upstream apply "$patch"
    fi
done
