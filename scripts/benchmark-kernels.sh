#!/usr/bin/env bash
# Large-integer arithmetic (pinned upstream against the patched tree) and matrix products
# (`blas.Ref` against `blas.Fast` and `blas.FastPar`). Run it on an idle machine.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"; out="$root/build/benchmarks"; mkdir -p "$out"
scratch="$(mktemp -d)"
trap 'git -C "$root/upstream" worktree remove --force "$scratch/base" 2>/dev/null || true; rm -rf "$scratch"' EXIT
git -C upstream worktree add -q --detach "$scratch/base" 5e39bf1df33b6f948a10ad29dc8060682bf0233d
bash scripts/build-probe.sh "$scratch/base" benchmarks/bigint_large.blood bigbench "$out/bigint-base"
bash scripts/build-probe.sh upstream benchmarks/bigint_large.blood bigbench "$out/bigint-new"
bash scripts/build-probe.sh upstream benchmarks/blas.blood blasbench "$out/blas" blas
python3 benchmarks/compare_bigint.py "$out/bigint-base" "$out/bigint-new" mul,sqr,div,str,parse 8,60,400,1600,6400 5 | tee "$out/bigint.txt"
{ "$out/blas" ref 16,64,256,512,1024; "$out/blas" fast 16,64,256,512,1024,2048; "$out/blas" par 256,512,1024,2048; } | tee "$out/blas.csv"
