# Enhanced Blood code map

Run from a Blood workspace with the Blood compiler on PATH and Python 3 installed:

~~~sh
./blood-map --html
# or from another Blood workspace:
python /path/to/Enhanced-Blood/tools/code_map.py --html
~~~

Default output: build/code-map.json. With --html, also open build/code-map.html locally in a browser. The offline viewer provides searchable symbols, source file locations, signatures, callers and outgoing interactions. It needs no server or external assets.

Focus an AI on a specific part of the existing graph without querying the compiler again:

~~~sh
./blood-map --focus exact.solve_linear --depth 1
~~~

This reads a saved snapshot, not live source. Rerun the map command after changes. --out allows choosing an output path inside the workspace. --root allows mapping another workspace; paths may restrict the selected definition set.

~~~sh
./blood-map packages/exact upstream/pkg/rational --html --strict
./blood-map --include-std --batch-size 2048
~~~

The default selects project definitions (including private definitions and tests, excluding std). The std option includes standard-library targets; large repositories can take substantially longer and create large files. Use path scopes or focus snapshots for AI context budgets.

## JSON schema v1

- nodes: stable IDs file::definition-name, source file, kind, compiler signature, optional documentation and line (if exposed by caller queries).
- edges: directed from caller/reference source to referenced target. kind is call_or_candidate or reference. Call edges can include conservative dynamic dot-call candidates; they are not runtime traces.
- file_edges: aggregate cross-file counts from symbol edges.
- module_edges: compiler-reported module dependency counts, including dependencies not selected as symbol targets when exposed by Blood.
- hotspots and smells: compiler-supplied rankings; indicators for investigation, not proof of defects.
- scope: selected/queried definitions, missing or ambiguous target names, duplicate identities, and coverage. --strict exits 2 if any target could not be queried. Other execution or input errors exit 1.

Each output is deterministic in its symbol/edge ordering. The implementation batches compiler queries and uses indexed sets and maps to avoid repeated per-symbol subprocesses. It never parses source with regular expressions to guess dependencies. It reuses the native compiler's incremental store, rather than keeping a stale private cache. Focus queries operate on a local snapshot and take no compiler processes.

Limitations: the released compiler's direct callers API omits self-edges and only enumerates edges whose target was requested. Outgoing edges to unselected definitions may be absent. External call targets, FFI, runtime behavior, unresolved dynamic dispatch and data-flow analysis are not guaranteed to be fully represented. This is an external map command built on native compiler functionality rather than a newly self-hosted compiler command.

## Whole-source audit inventory (separate from semantic code map)

```sh
python3 scripts/source-inventory.py --audit docs/audits/std-v4.json docs/audits/compiler-map-v4.json docs/audits/compiler-small-v6.json
```

Writes build/source-inventory.json with sorted paths, SHA-256, byte/line counts, approximate lexical loop, clone, allocation, growth and sort-token counts, historical completed lint flags and missing files. It enumerates tracked upstream Blood files (including fixtures and manifest data) and tracked/unignored outer additions. This does not parse ASTs, resolve calls, validate correctness, or prove hotspots. Ordinary comments and quoted strings are skipped; nested comments and interpolation are not parsed. Use compiler-authoritative map and native lint for semantic facts, and profiling for actual performance. Historical lint flags reflect explicitly supplied checkpoints, not a fresh lint run.
