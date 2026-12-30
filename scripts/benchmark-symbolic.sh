#!/usr/bin/env bash
# Compare the existing stepwise reducer with the optimized derivative dispatcher.
# Build isolated copies from the same workspace; never edit the working sources.
set -euo pipefail
cd "$(dirname "$0")/.."
root="$PWD"
bash scripts/apply-patches.sh
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
for kind in baseline candidate; do
    mkdir -p "$scratch/$kind/packages" "$scratch/$kind/upstream/pkg"
    cp workspace.blood "$scratch/$kind/"
    cp -a packages/exact "$scratch/$kind/packages/"
    cp -a upstream/pkg/rational "$scratch/$kind/upstream/pkg/"
done
python3 - "$scratch/baseline/packages/exact/symbolic.blood" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
start=s.index('pub fn symbolic_derivative(move f:')
end=s.index('/// Square-free numerator',start)
s=s[:start]+'''pub fn symbolic_derivative(move f: Symbolic,order: u64) -> Symbolic fails { EvalError,std.DivByZero } {
    symbolic_derivative_repeated(move f,order)?
}

'''+s[end:]
p.write_text(s)
PY
for kind in baseline candidate; do
    (cd "$scratch/$kind" && blood build exact.main -o "$scratch/$kind-exe")
done
mkdir -p build/benchmarks
python3 benchmarks/compare_symbolic.py "$scratch/baseline-exe" "$scratch/candidate-exe" "${@}" | tee build/benchmarks/symbolic.json
