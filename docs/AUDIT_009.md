# v0.0.9 — Hermite residue recurrence and resumed compiler audit

Tested source: 0bf790bfbce6daf3ed6613498ab7f4d0a1fb58cb. [CI 52673442707](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52673442707), job 163009981808. Pinned Blood bootstrap and upstream unchanged.

Both bundled and rebuilt patched std stores passed 25/25 native tests and 3,222 independent external cases per gate. Exact lint: zero findings. Code map: 319 unique definitions, 1,459 valid edges; focus, HTML, compiler relationships, inventory and audit checkpoint gates passed.

The Hermite matrix recurrence reuses monic modular shifts instead of repeatedly dividing polynomials. The direct implementation remains a resource-limit fallback. Cofactor verification checks the proposed GCD split via exact division and coprimality. Tests compare recurrence and direct matrices and reject an invalid split.

## Measured performance

15 interleaved paired CLI wall-clock samples per build and expression, exact JSON certificate equality required. Includes process startup. Baseline v0.0.8 and candidate built against the same patched store. Seven workload geometric mean: 1.0175×; range 0.9969–1.0368×. These small differences are not evidence of a broad runtime improvement or of statistical significance; the control regressed 0.31%. The algorithmic reduction in repeated division and regression coverage justify retaining the candidate. No separate memory benchmark.

| Expression | Baseline ms | Candidate ms | Speedup |
|---|---:|---:|---:|
| `1/(x-1)^17` | 0.813 | 0.793 | 1.0248× |
| `1/(x^2+1)^9` | 0.814 | 0.792 | 1.0273× |
| `(x^3+x+1)/((x^2+x+1)*(x-2))^6` | 1.202 | 1.171 | 1.0268× |
| `1/(x^3-2*x+5)^6` | 1.244 | 1.240 | 1.0034× |
| `1/((x^2+1)*(x^2+2))^5` | 0.869 | 0.839 | 1.0368× |
| `(x+1)/(x^2+1)^5` | 0.705 | 0.700 | 1.0072× |
| `1/(1+x^2)` | 0.631 | 0.633 | 0.9969× |

[Raw timings](../benchmarks/hermite-v009.json).

## Compiler audit

[CI 52670904163](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52670904163), job 163001706335. 660-second budget expired with an atomic partial checkpoint: 61/2,384 compiler files completed, 39 newly completed, 21 failed batch attempts, zero errors/warnings/advice on completed files. Excluding overlap, two earlier targeted map/query files give 63 historically checked compiler files. [Checkpoint](audits/compiler-small-v9.json). Incomplete analysis is not a clean audit of the whole compiler.

Stage one build and separate-store validation are successful in [CI 52671925443](https://github.com/daguitarman55555-byte/Enhanced-Blood/actions/runs/52671925443); stage two remains pending at the time of publication. This is still a development release, not a finished language or universal mathematical solver.
