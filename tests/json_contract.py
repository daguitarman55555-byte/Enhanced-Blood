#!/usr/bin/env python3
"""Check exact numbers remain strings in the AI-friendly JSON protocol."""
import json
import subprocess
import sys

def run(*args):
    p = subprocess.run([sys.argv[1], "--json", *args], text=True, capture_output=True, check=True, timeout=8)
    return json.loads(p.stdout)

assert run("1/3") == {"status":"EXACT","kind":"rational","value":"1/3"}
assert run("9007199254740993+1")["value"] == "9007199254740994"
assert run("poly-diff","2","1","2","3","4") == {"status":"EXACT","kind":"polynomial","coefficients":["6","24"]}
assert run("linear","2","2","1","2","5","2","4","10") == {
    "status":"EXACT","kind":"linear","solution":"AFFINE","particular":["5","0"],
    "basis":["-2","1"],"pivots":[0],"witness":["1","0"]}
assert run("linear","2","2","1","2","5","2","4","11") == {
    "status":"PROVEN_UNSAT","kind":"linear","witness":["-2","1"]}
assert run("1/0")["status"] == "UNDEFINED"
assert run("2^(1/2)")["status"] == "UNSUPPORTED"
assert run("2^1025")["status"] == "RESOURCE_LIMIT"
assert run("1 2") == {"status":"INVALID","message":"syntax","byte_offset":2}
assert run()["status"] == "INVALID"
print("PASS: 10 structured JSON contract cases")
