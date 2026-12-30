# Independent combined release candidate

Inputs:
- Claude audit head: cadd68d70e11e4c9289bf80f3b16d1795fbe8aff
- Prior main: bf7bb162412127f968432471c6154cdda1386b95
- Independently tested symbolic details: 5f18b3a25b02f4f294119f4884ee20e842f41da4 (CI 52675124452)

Four files merged using three-way merge over the shared main source; CLI usage conflict resolved by preserving both command sets. Independent symbolic oracle accepts positive scalar multiples of signed remainders, with exact coefficient and sign checks, because the Claude primitive Sturm chain is intentionally scaled. Do not count prior separate test runs as validation of this merge.

All eight patch files fetched and parsed by git apply --stat; native application, self-host stages and regression gate are pending. Local clone unavailable due certificate validation. GitHub CI verifies the pinned bootstrap, applies the complete patch series twice, demands identical stage-two and stage-three binaries, runs the combined math and targeted upstream suites, additional independent number-theory seeds, and benchmarks against pristine source with separate cache. LLVM 19 may not reproduce Claude's Clang 23 environment. No promotion to main until evidence is checked. Source review, whole upstream test/diagnostic attribution, and cross-platform validation remain separate gates.
