#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
[ -e upstream/.git ] || git submodule update --init upstream
pin=5e39bf1df33b6f948a10ad29dc8060682bf0233d
scratch="$(mktemp -d)"
cleanup() {
    git -C "$root/upstream" worktree remove --force "$scratch/source" 2>/dev/null || true
    rm -rf "$scratch"
}
trap cleanup EXIT
git -C upstream worktree add --detach "$scratch/source" "$pin"
app="$scratch/source/apps/enhanced-pow-probe"
mkdir -p "$app" "$root/build/benchmarks"
cp "$root/benchmarks/bigint_pow.blood" "$app/main.blood"
cat > "$app/package.blood" <<'MANIFEST'
Package {
    name: "enhanced-pow-probe"
    entry: "powbench.main"
    caps: [.Stdio]
    test_caps: []
}
MANIFEST
export BLOOD_JOBS="${BLOOD_JOBS:-1}"
cd "$scratch/source"
blood build powbench.main -o "$scratch/baseline"
git apply --include=std/bigint/arith.blood "$root/patches/0001-dyadic-bigint-power.patch"
blood build powbench.main -o "$scratch/patched"
python3 "$root/benchmarks/compare.py" "$scratch/baseline" "$scratch/patched" "$root/build/benchmarks"
