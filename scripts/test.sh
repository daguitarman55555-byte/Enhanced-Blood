#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
bash scripts/apply-patches.sh
mkdir -p build
blood check exact.main
blood test packages/exact
blood build exact.main -o "$PWD/build/exact"
python3 tests/differential.py "$PWD/build/exact"
python3 tests/algebra_differential.py "$PWD/build/exact"
python3 tests/json_contract.py "$PWD/build/exact"
python3 tests/audit_boundaries.py "$PWD/build/exact"
python3 tests/poly_certificates.py "$PWD/build/exact"
python3 tests/quadratic_certificates.py "$PWD/build/exact"
python3 tests/real_root_certificates.py "$PWD/build/exact"
python3 tests/real_root_details.py "$PWD/build/exact"
python3 tests/symbolic_oracle.py "$PWD/build/exact"
python3 tests/hermite_oracle.py "$PWD/build/exact"
python3 tests/code_map_contract.py
python3 tests/audit_resume_contract.py
python3 tests/source_inventory_contract.py
