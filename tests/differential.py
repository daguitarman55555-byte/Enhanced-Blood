#!/usr/bin/env python3
"""Independent rational oracle; the actual evaluator is native Blood."""
from fractions import Fraction
import random
import subprocess
import sys

binary = sys.argv[1]
rng = random.Random(73513)

def run(s):
    result = subprocess.run([binary, s], capture_output=True, text=True, timeout=4)
    assert result.returncode == 0, (s, result)
    return result.stdout.strip()

def expr(depth):
    if not depth or rng.randrange(4) == 0:
        n = rng.randrange(-10**18, 10**18)
        d = rng.randrange(1, 10**6)
        return f"({n}/{d})", Fraction(n, d)
    a, x = expr(depth-1)
    b, y = expr(depth-1)
    op = rng.choice("+-*/^")
    if op == "^":
        e = rng.randrange(-3, 5)
        if not x and e < 0:
            e = 1
        return f"({a}^{e})", x**e
    if op == "/" and not y:
        b, y = "1", Fraction(1)
    val = {"+": lambda: x+y, "-": lambda: x-y,
           "*": lambda: x*y, "/": lambda: x/y}[op]()
    return f"({a}{op}{b})", val

for i in range(500):
    s, x = expr(4)
    got = run(s)
    assert got == f"EXACT {x}", (i, s, got, x)

fixed = {
    "2^3^2": "EXACT 512", "-2^2": "EXACT -4",
    "2^-3": "EXACT 1/8", "0.1+0.2": "EXACT 3/10",
    "1/0": "UNDEFINED division by zero",
    "0^-1": "UNDEFINED division by zero",
    "2^(1/2)": "UNSUPPORTED non-integer exponent",
    "2^1025": "RESOURCE_LIMIT",
    "2^1024^1024": "RESOURCE_LIMIT",
    "("*70 + "1" + ")"*70: "RESOURCE_LIMIT",
    "9"*1025: "RESOURCE_LIMIT",
    "1 2": "INVALID syntax at byte 2",
    "1/0+": "INVALID syntax at byte 4",
    "1/0+1..2": "INVALID syntax at byte 4",
    "2^(1/2)+": "INVALID syntax at byte 8",
}
for s, expected in fixed.items():
    assert run(s) == expected, (s, run(s), expected)
print(f"PASS: 500 seeded exact Fraction comparisons + {len(fixed)} status/precedence cases")
