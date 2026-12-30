// Replays recorded native answers on the WebAssembly build, as one batch on standard input.
//   python3 tests/batch_cases.py build/exact build/cases.json
//   node tests/wasm_parity.mjs build/exact.wasm build/cases.json
// Recording and replaying may happen on different machines.
import { WASI } from "node:wasi";
import { openSync, closeSync, readFileSync, writeFileSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
const [program, file] = process.argv.slice(2);
const cases = JSON.parse(readFileSync(file, "utf8"));
const dir = mkdtempSync(join(tmpdir(), "exact-wasm-"));
writeFileSync(join(dir, "in"), cases.map((c) => c.args.join("\t") + "\n").join(""));
const stdin = openSync(join(dir, "in"), "r"), stdout = openSync(join(dir, "out"), "w");
const wasi = new WASI({ version: "preview1", stdin, stdout, returnOnExit: true });
const code = wasi.start(await WebAssembly.instantiate(await WebAssembly.compile(readFileSync(program)), wasi.getImportObject()));
closeSync(stdin); closeSync(stdout);
const got = readFileSync(join(dir, "out"), "utf8").split("\n");
rmSync(dir, { recursive: true });
let bad = code === 0 && got.length === cases.length + 1 ? 0 : 1;
if (bad) console.log(`exit code ${code}, ${got.length - 1} answers for ${cases.length} commands`);
cases.forEach((c, i) => {
    if (got[i] + "\n" === c.out) return;
    bad += 1;
    if (bad < 10) console.log("DIFFERS", c.args.join(" ").slice(0, 200), "\n native", c.out.slice(0, 300), "\n wasm  ", String(got[i]).slice(0, 300));
});
console.log(bad ? `FAIL: ${bad} differences` : `PASS: ${cases.length} commands give the same bytes on wasm32-wasi`);
process.exit(bad ? 1 : 0);
