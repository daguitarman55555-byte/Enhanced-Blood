#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/apply-patches.sh
mkdir -p build
blood check exact.main
blood test packages/exact
blood build exact.main -o "$PWD/build/exact"
(cd upstream; blood test pkg/blas/blas_tests.blood pkg/blas/fast_tests.blood pkg/blas/quantized_tests.blood pkg/blas/quantized_rows4_tests.blood pkg/blas/row_sums_u32_tests.blood std/sync std/bigint_tests.blood pkg/rational \
    std/bits_tests.blood std/num_checked_tests.blood compiler/own/loop_source_tests.blood compiler/check/untyped_lit_use_tests.blood \
    std/math_tests.blood std/slice_tests.blood std/sort_tests.blood std/sort_ordered_regression_tests.blood pkg/blas/row_sums_width4_tests.blood pkg/blas/row_sums_width8_tests.blood pkg/blas/quantized_gemm_tests.blood pkg/blas/quantized_gemm_parallel_tests.blood pkg/blas/row_sums_simd_tests.blood std/sort_simd_candidate_tests.blood)
# Programs only the patched compiler accepts, run for their values by both engines.
if blood --help 2>&1 | grep -q -e --counters; then
    for engine in vm native; do (cd upstream; blood test std/inferred_values_tests.blood --engine "$engine"); done
else
    echo "NOT RUN: std/inferred_values_tests.blood needs the compiler built from this tree, not the release"
fi
bash scripts/build-probe.sh upstream tests/bigint_probe.blood bigprobe "$PWD/build/bigint-probe"
bash scripts/build-probe.sh upstream tests/number_theory_probe.blood numprobe "$PWD/build/number-theory-probe"
bash scripts/build-probe.sh upstream tests/ln_sort_probe.blood lnsort "$PWD/build/ln-sort-probe"
python3 tests/range_guard_fuzz.py gen 1 40 60 build/range-guard.blood
bash scripts/build-probe.sh upstream build/range-guard.blood rgfuzz "$PWD/build/range-guard-probe"

# The suites only read the built programs, so they run side by side.
exe="$PWD/build/exact"; logs="$(mktemp -d)"; trap 'rm -rf "$logs"' EXIT
pids=(); names=()
start() { local name="$1"; shift; "$@" > "$logs/$name" 2>&1 & pids+=("$!"); names+=("$name"); }
for suite in differential algebra_differential json_contract audit_boundaries poly_certificates quadratic_certificates \
    real_root_certificates square_free_inequality expression_oracle algebra_v6 real_root_details symbolic_oracle hermite_oracle; do
    start "$suite" python3 "tests/$suite.py" "$exe"
done
start bigint python3 tests/bigint_large_differential.py "$PWD/build/bigint-probe"
start number_theory python3 tests/number_theory_differential.py "$PWD/build/number-theory-probe"
start ln_sort python3 tests/ln_sort_differential.py "$PWD/build/ln-sort-probe"
start range_guard python3 tests/range_guard_fuzz.py run 1 40 60 "$PWD/build/range-guard-probe"
start word_model python3 tests/word_arithmetic_model.py
start batch python3 tests/batch_cases.py "$exe" "$PWD/build/cases.json"
start code_map python3 tests/code_map_contract.py
start audit_resume python3 tests/audit_resume_contract.py
start source_inventory python3 tests/source_inventory_contract.py
start ai_tools python3 tests/ai_tools_contract.py
start index_batch python3 tests/code_index_batch_contract.py
start ordered_radix_model python3 tests/ordered_radix_model.py
start quality_gate python3 tests/quality_gate_contract.py
start gpu_gemm_model python3 tests/gpu_gemm_exact.py --model-only
start faddeev_trace python3 tests/faddeev_trace_model.py
start index_cache_model python3 tests/code_index_cache_model.py
start gemm_parallel_model python3 tests/gemm_parallel_model.py
start catalog_buffer_model python3 tests/catalog_buffer_model.py
start catalog_rebind_model python3 tests/catalog_rebind_model.py
start simd_split_model python3 tests/simd_split_model.py
start simd_sort_model python3 tests/simd_sort_model.py
start congruence_oracle python3 tests/congruence_oracle.py "$exe"
start diophantine_oracle python3 tests/diophantine_oracle.py "$exe"
start resultant_oracle python3 tests/resultant_oracle.py "$exe"
failed=0
for i in "${!pids[@]}"; do
    if wait "${pids[$i]}"; then tail -n 1 "$logs/${names[$i]}"; else failed=1; echo "FAILED: ${names[$i]}"; cat "$logs/${names[$i]}"; fi
done
exit "$failed"
