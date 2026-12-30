#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
scratch="$(mktemp -d)"
cleanup() {
    for dir in baseline patched; do git -C "$root" worktree remove --force "$scratch/$dir" 2>/dev/null || true; done
    rm -rf "$scratch"
}
trap cleanup EXIT
git worktree add --detach "$scratch/baseline" 6e08be8dcbf3ba946c1d2016fe94fde196b9a85e
git worktree add --detach "$scratch/patched" HEAD
for kind in baseline patched; do
    (
        cd "$scratch/$kind"
        git submodule update --init upstream
        bash scripts/apply-patches.sh
        cp "$root/benchmarks/exact_perf.blood" packages/exact/perf_probe.blood
        blood build exactbench.main -o "$scratch/$kind-exe"
    )
done
python3 benchmarks/compare_exact.py "$scratch/baseline-exe" "$scratch/patched-exe" "$root/build/benchmarks"
