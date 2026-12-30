#!/usr/bin/env bash
# Brings the upstream checkout from the pinned commit to the end of patches/. Safe to run again:
# it finds how many patches of the series the checkout already holds and applies the rest.
set -euo pipefail
cd "$(dirname "$0")/.."
pinned=5e39bf1df33b6f948a10ad29dc8060682bf0233d
# Only fill in a missing checkout. `git submodule update` on an existing one would move HEAD off any
# local commit without a word.
if [ ! -e upstream/.git ]; then git submodule update --init upstream; fi
if [ "$(git -C upstream rev-parse HEAD)" != "$pinned" ]; then
    echo "upstream is not at $pinned; check that commit out first (local commits stay on their branch)" >&2
    exit 1
fi
patches=("$PWD"/patches/*.patch)
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
up() { GIT_INDEX_FILE="$scratch/index" git -C upstream "$@"; }
# A scratch index walks the series; `applied` is the longest prefix that equals the files on disk.
up read-tree "$pinned"
applied=-1
for n in $(seq 0 "${#patches[@]}"); do
    if [ "$n" -gt 0 ]; then up apply --cached --whitespace=nowarn "${patches[$((n - 1))]}"; fi
    if up diff --quiet --ignore-submodules; then applied="$n"; fi
done
if [ "$applied" -lt 0 ]; then
    echo "upstream has edits that are not part of patches/; save or revert them first:" >&2
    git -C upstream status --short >&2
    exit 1
fi
for n in "${!patches[@]}"; do
    name="$(basename "${patches[$n]}")"
    if [ "$n" -lt "$applied" ]; then echo "Already applied: $name"; continue; fi
    git -C upstream apply --whitespace=nowarn "${patches[$n]}"
    echo "Applied: $name"
done
