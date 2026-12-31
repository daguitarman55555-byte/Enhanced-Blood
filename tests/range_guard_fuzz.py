#!/usr/bin/env python3
"""Random counted loops: compiled Blood against a Python model of the language.
  range_guard_fuzz.py gen SEED FUNCTIONS CASES OUT.blood
  range_guard_fuzz.py run SEED FUNCTIONS CASES BINARY [REFERENCE_BINARY]
The model gives every result, and for a trap its line. With a reference binary (a compiler without
loop guards) the whole trap text must be equal too."""
import random, re, subprocess, sys
M = 2**64 - 1
BITS = {'u8': 8, 'u16': 16, 'u32': 32, 'u64': 64}
class Trap(Exception): pass
class Brk(Exception): pass
class Cont(Exception): pass
class Long(Exception): pass

# Expressions are ('kind', type, text, function(env) -> int).
class Gen:
    def __init__(s, r, t): s.r, s.t, s.k = r, t, 0
    def lit(s, t, v): return (t, f'{v}{t}', lambda e: v)
    def var(s, t, n): return (t, n, lambda e: e[n])
    def arith(s, t, a, b, op):
        lim, f, g = 1 << BITS[t], a[2], b[2]
        def run(e):
            x, y = f(e), g(e)
            z = x + y if op == '+' else x - y if op == '-' else x * y
            if not 0 <= z < lim: raise Trap()
            return z
        return (t, f'({a[1]} {op} {b[1]})', run)
    def leaf(s, t, vs):
        r = s.r; own = [v for v in vs if v[0] == t]
        if own and r.random() < .8: return s.var(*r.choice(own))
        return s.lit(t, r.choice([0, 1, 2, 3, 7]))
    def expr(s, t, vs, d=0):
        r = s.r; x = r.random()
        if d > 2 or x < .35: return s.leaf(t, vs)
        if x < .47 and t != 'u64':
            return s.leaf(t, vs)
        if x < .55 and t == 'u64':
            n = r.choice(['u8', 'u16', 'u32']); a = s.expr(n, vs, d + 1); return (t, f'{a[1]}.to_u64()', a[2])
        if x < .72: return s.arith(t, s.expr(t, vs, d + 1), s.expr(t, vs, d + 1), '+')
        if x < .81: return s.arith(t, s.expr(t, vs, d + 1), r.choice([s.lit(t, 1), s.lit(t, 2), s.leaf(t, vs)]), '-')
        if x < .91: return s.arith(t, s.expr(t, vs, d + 1), r.choice([s.lit(t, 2), s.lit(t, 3), s.leaf(t, vs)]), '*')
        a = s.expr(t, vs, d + 1); c = r.choice([5, 7, 16]); f = a[2]
        return (t, f'({a[1]} % {c})', lambda e: f(e) % c) if r.random() < .5 else (t, f'({a[1]} & {c})', lambda e: f(e) & c)
    def index(s, vs):
        t = s.t if s.r.random() < .8 else s.r.choice(list(BITS)); a = s.expr(t, vs)
        return (a[1] if t == 'u64' else f'{a[1]}.to_u64()', a[2])
    def cell(s, vs):
        """An element: (text of the place, type, name of the list in env, index function)."""
        i, f = s.index(vs); n, t, k = s.r.choice([('a[@]', 'u64', 'a'), ('a[@]', 'u64', 'a'), ('b[@]', 'u64', 'b'), ('c[@]', 'u32', 'c'),
            ('g.d[@]', 'u64', 'd'), ('g.d[@]', 'u64', 'd'), ('g.in.fix[@]', 'u64', 'fix'), ('g.rows[@].x', 'u32', 'rx'), ('g.rows[@].y', 'u64', 'ry'), ('z[@]', 'u64', 'z')])
        return n.replace('@', i), t, k, f
    def read(s, vs):
        n, t, k, f = s.cell(vs)
        def run(e):
            i = f(e)
            if i >= len(e[k]): raise Trap()
            return e[k][i]
        return (n if t == 'u64' else f'{n}.to_u64()', run)
    def block(s, vs, out, ind, d):
        r = s.r; prog = []
        for _ in range(r.randint(1, 4)):
            x = r.random(); ln = [0]
            def add(text, fn): out.append(ind + text); n = len(out); prog.append((n, fn))
            if x < .34:
                n, t, k, f = s.cell(vs)
                while k == 'b': n, t, k, f = s.cell(vs)
                v, g = s.read(vs); w = s.leaf('u64', vs); h = w[2]
                def st(e, f=f, g=g, h=h, k=k, t=t):
                    val = (g(e) + h(e)) & M; i = f(e)
                    if i >= len(e[k]): raise Trap()
                    e[k][i] = val & 0xffff if t == 'u32' else val
                add(f'{n} = ' + (f'({v}.wrapping_add({w[1]}) & 65535).to_u32()' if t == 'u32' else f'{v}.wrapping_add({w[1]})'), st)
            elif x < .55:
                v, g = s.read(vs)
                def ac(e, g=g): e['acc'] = (e['acc'] * 31 + g(e)) & M
                add(f'acc = acc.wrapping_mul(31).wrapping_add({v})', ac)
            elif x < .68 and d < 2:
                s.k += 1; nm = f't{s.k}'; t = s.t if r.random() < .8 else r.choice(list(BITS)); a = s.expr(t, vs)
                def le(e, nm=nm, a=a): e[nm] = a[2](e)
                add(f'let {nm}: {t} = {a[1]}', le); vs = vs + [(t, nm)]
            elif x < .84 and d < 2:
                v, g = s.read(vs); m = r.choice([1, 3]); add(f'if {v} & {m} == 0 {{', None); at = len(out); prog.pop()
                sub = s.block(vs, out, ind + '    ', d + 1); out.append(ind + '}')
                def iff(e, g=g, m=m, sub=sub):
                    if g(e) & m == 0: execute(sub, e)
                prog.append((at, iff))
            elif x < .90:
                t, nm = r.choice([(s.t, 'v'), ('u64', 'g.w'), ('u32', 'g.in.n')]); a = s.expr(t, vs); v, g = s.read(vs)
                def up(e, g=g, nm=nm, a=a):
                    if g(e) & 7 == 3: e[nm] = a[2](e)
                add(f'if {v} & 7 == 3 {{ {nm} = {a[1]} }}', up)
            elif x < .95:
                v, g = s.read(vs); w, ex = r.choice([('break', Brk), ('continue', Cont)])
                if w == 'continue' and s.wh: w, ex = 'break', Brk
                def jm(e, g=g, ex=ex):
                    if g(e) & 7 == 5: raise ex()
                add(f'if {v} & 7 == 5 {{ {w} }}', jm)
            else:
                v, g = s.read(vs)
                def fl(e, g=g): e['f'] = e['f'] + float(g(e) & 1023) * 0.1
                add(f'f = f + ({v} & 1023).to_f64() * 0.1', fl)
        return prog
def tick(e):
    e['ticks'] = e.get('ticks', 0) + 1
    if e['ticks'] > 2000: raise Long()
def execute(prog, e):
    for n, fn in prog:
        try: fn(e)
        except Trap as t:
            if not t.args: t.args = (n,)
            raise

def function(q, seed):
    """Lines of function q and its model. Line numbers count from the function's first line."""
    r = random.Random(seed * 1000003 + q); T = r.choice(['u64', 'u64', 'u64', 'u32', 'u32', 'u16', 'u8']); s = Gen(r, T)
    out = ['@inline(never)', f'fn k{q}(mut a: [u64], b: [u64], mut c: [u32], mut g: Grid, lo: {T}, hi: {T}, w: {T}, s: {T}) -> u64 {{',
           '    let acc = 0u64', '    let f: f64 = 0.0', '    let z: [u64; 16] = [3u64; 16]', f'    let v: {T} = w & 15']
    vs = [(T, 'w'), (T, 's'), (T, 'v'), (T, 'lo'), ('u64', 'g.w'), ('u32', 'g.in.n'), ('u64', 'a.len()'), ('u64', 'g.d.len()')]
    two = r.random() < .4; ind = '    '
    if two: out.append(f'    for y in 0{T}..(s & 3) + 1 {{'); ind += '    '; vs += [(T, 'y')]
    s.wh = r.random() < .45; step = r.choice([1, 1, 2, 3])
    lo = r.choice([s.var(T, 'lo'), s.var(T, 'lo'), s.lit(T, 0), s.lit(T, 1)])
    hi = r.choice([s.var(T, 'hi'), s.var(T, 'hi'), s.arith(T, s.var(T, 'hi'), s.lit(T, 1), '-'), s.arith(T, s.var(T, 'hi'), s.var(T, 'v'), '+')])
    if s.wh: out.append(f'{ind}let i: {T} = {lo[1]}'); out.append(f'{ind}while i < {hi[1]} {{')
    else: out.append(f'{ind}for i in {lo[1]}..{hi[1]} {{')
    hl = len(out); prog = s.block(vs + [(T, 'i')] * 5, out, ind + '    ', 0)
    if s.wh: out.append(f'{ind}    i += {step}'); sl = len(out)
    out.append(ind + '}')
    if two: out.append('    }')
    out += ['    for x in z { acc = acc.wrapping_mul(31).wrapping_add(x) }', '    acc ^ f.to_bits() ^ v' + ('' if T == 'u64' else '.to_u64()'), '}']
    lim = 1 << BITS[T]
    def at(n, fn, e):
        try: return fn(e)
        except Trap as t:
            t.args = (n,); raise
    def loop(e):
        if s.wh:
            i = lo[2](e)
            while True:
                tick(e); e['i'] = i
                if i >= at(hl, hi[2], e): return
                try: execute(prog, e)
                except Brk: return
                i = e['i'] + step
                if i >= lim: raise Trap(sl)
        else:
            a = lo[2](e); b = at(hl, hi[2], e)
            for i in range(a, b):
                tick(e); e['i'] = i
                try: execute(prog, e)
                except Brk: return
                except Cont: pass
    def model(e):
        e.update(acc=0, f=0.0, z=[3] * 16, v=e['w'] & 15)
        if two:
            for y in range((e['s'] & 3) + 1): e['y'] = y; loop(e)
        else: loop(e)
        import struct
        for x in e['z']: e['acc'] = (e['acc'] * 31 + x) & M
        return e['acc'] ^ struct.unpack('<Q', struct.pack('<d', e['f']))[0] ^ e['v']
    return T, out, model

def rnd(st):
    st[0] = (st[0] + 0x9E3779B97F4A7C15) & M; z = st[0]; z = ((z ^ z >> 30) * 0xBF58476D1CE4E5B9) & M; z = ((z ^ z >> 27) * 0x94D049BB133111EB) & M
    return z ^ z >> 31
LENS = [0, 1, 5, 16, 33, 64, 200, 200, 200, 200, 200, 200]
def case(seed, q, k, T):
    st = [(seed * 1000003 + q * 4099 + k) & M]; n = [LENS[rnd(st) % 12] for _ in range(4)]; top = (1 << BITS[T]) - 1; x = rnd(st)
    lo = rnd(st) % 7; hi = lo + rnd(st) % 45
    if x % 16 == 0: lo = top - rnd(st) % 20; hi = lo + rnd(st) % (top - lo + 1)
    if x % 16 == 1: lo, hi = hi, lo
    def pick(): p = rnd(st); return top - p % 9 if p >> 32 & 31 == 0 else p % 9
    w, s = pick(), pick(); gw = rnd(st) % 23; gn = rnd(st) % 23
    if x % 32 == 5: gw = M - gw
    if x % 32 == 6: gn = 2**32 - 1 - gn
    fill = lambda m: [rnd(st) >> 20 for _ in range(m)]
    e = dict(a=fill(n[0]), b=fill(n[1]), d=fill(n[2])); e['c'] = [v & 255 for v in fill(n[1])]
    e['rx'] = [v & 65535 for v in fill(n[3])]; e['ry'] = fill(n[3]); e['fix'] = fill(8)
    e.update({'lo': lo, 'hi': hi, 'w': w, 's': s, 'g.w': gw, 'g.in.n': gn, 'a.len()': n[0], 'g.d.len()': n[2]}); return e
def digest(e, out):
    h = out
    for k in ('a', 'b', 'c', 'd', 'rx', 'ry', 'fix'):
        for v in e[k]: h = ((h ^ v) * 0x100000001b3) & M
    return ((h ^ e['g.w']) * 31 + e['g.in.n']) & M

HEAD = '''namespace rgfuzz;
@derive(Copy)
struct Cell { x: u32, y: u64 }
struct Inner { n: u32, fix: [u64; 8] }
struct Grid { w: u64, inn: Inner, d: Vec<u64>, rows: Vec<Cell> }
fn rnd(mut st: u64) -> u64 {
    st = st.wrapping_add(0x9E3779B97F4A7C15)
    let z = st
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB)
    z ^ (z >> 31)
}
fn fill(mut st: u64, n: u64) -> Vec<u64> {
    let v: Vec<u64> = []
    for _i in 0u64..n { v.push(rnd(mut st) >> 20) }
    v
}
fn pick(mut st: u64, top: u64) -> u64 {
    let p = rnd(mut st)
    if ((p >> 32) & 31) == 0 { top - p % 9 } else { p % 9 }
}
fn mix(h: u64, v: u64) -> u64 { (h ^ v).wrapping_mul(0x100000001b3) }
'''.split('\n')[:-1]
def wanted(seed, info, nc):
    """For every case: ('ok', result), ('trap', line), or None for a loop too long to run."""
    res = []
    for id in range(len(info) * nc):
        T, model, base = info[id // nc]; e = case(seed, id // nc, id % nc, T)
        try: res.append(('ok', digest(e, model(e))))
        except Trap as t: res.append(('trap', base + t.args[0]))
        except Long: res.append(None)
    return res
def source(seed, nfn, nc):
    out = list(HEAD); info = []
    for q in range(nfn):
        T, ls, model = function(q, seed); info.append((T, model, len(out))); out += [x.replace('g.in.', 'g.inn.') for x in ls]
    out += '''pub fn main() needs { std.sys.Stdio, std.sys.Env } fails { std.sys.IoError } {
    let from = std.num.parse_u64(std.os.args()[0]) ?? 0
    let skip: @SKIP@
    let lens: [u64; 12] = [0, 1, 5, 16, 33, 64, 200, 200, 200, 200, 200, 200]'''.split('\n')
    out.append(f'    let bits: [u64; {nfn}] = [' + ', '.join(str(BITS[i[0]]) for i in info) + ']')
    out += f'''    for id in from..{nfn * nc} {{
        if (skip[id / 64] >> (id % 64)) & 1 == 1 {{ continue }}
        let q: u64 = id / {nc}
        let st: u64 = {seed * 1000003}u64 + q * 4099 + id % {nc}
        let n0 = lens[rnd(mut st) % 12]
        let n1 = lens[rnd(mut st) % 12]
        let n2 = lens[rnd(mut st) % 12]
        let n3 = lens[rnd(mut st) % 12]
        let top: u64 = 0xffff_ffff_ffff_ffffu64 >> (64 - bits[q])
        let x = rnd(mut st)
        let lo: u64 = rnd(mut st) % 7
        let hi: u64 = lo + rnd(mut st) % 45
        if x % 16 == 0 {{
            lo = top - rnd(mut st) % 20
            hi = lo + rnd(mut st) % (top - lo + 1)
        }}
        if x % 16 == 1 {{
            let t = lo
            lo = hi
            hi = t
        }}
        let w = pick(mut st, top)
        let s = pick(mut st, top)
        let gw: u64 = rnd(mut st) % 23
        let gn: u64 = rnd(mut st) % 23
        if x % 32 == 5 {{ gw = 0xffff_ffff_ffff_ffffu64 - gw }}
        if x % 32 == 6 {{ gn = 0xffff_ffffu64 - gn }}
        let a = fill(mut st, n0)
        let b = fill(mut st, n1)
        let d = fill(mut st, n2)
        let c: Vec<u32> = []
        for v in fill(mut st, n1) {{ c.push((v & 255).to_u32()) }}
        let rx = fill(mut st, n3)
        let ry = fill(mut st, n3)
        let fx = fill(mut st, 8)
        let fix: [u64; 8] = [0u64; 8]
        for j in 0u64..8 {{ fix[j] = fx[j] }}
        let rows: Vec<Cell> = []
        for j in 0u64..n3 {{ rows.push(Cell {{ x: (rx[j] & 65535).to_u32(), y: ry[j] }}) }}
        let g = Grid {{ w: gw, inn: Inner {{ n: gn.to_u32(), fix }}, d, rows }}
        let h: u64 = match q {{'''.split('\n')
    want = wanted(seed, info, nc); words = [sum(1 << j for j, v in enumerate(want[i:i + 64]) if v is None) for i in range(0, len(want), 64)]
    out = [l.replace('@SKIP@', f'[u64; {len(words)}] = [' + ', '.join(map(str, words)) + ']') for l in out]
    for q, (T, _, _) in enumerate(info):
        cv = '' if T == 'u64' else f'.to_{T}()'
        out.append(f'            {q} => k{q}(mut a[0..n0], b[0..n1], mut c[0..n1], mut g, ' + ', '.join(v + cv for v in ('lo', 'hi', 'w', 's')) + ')')
    out += '''            _ => 0
        }
        for v in a { h = mix(h, v) }
        for v in b { h = mix(h, v) }
        for v in c { h = mix(h, v.to_u64()) }
        for v in g.d { h = mix(h, v) }
        for v in g.rows { h = mix(h, v.x.to_u64()) }
        for v in g.rows { h = mix(h, v.y) }
        for v in g.inn.fix { h = mix(h, v) }
        h = (h ^ g.w).wrapping_mul(31).wrapping_add(g.inn.n.to_u64())
        std.sys.Stdio.write_out("$id $h\\n")?
    }
}'''.split('\n')
    return out, want
def results(binary, want):
    """What the binary prints for every case: a number, or its trap text."""
    res = {}; at = 0; total = len(want)
    while at < total:
        p = subprocess.run([binary, str(at)], capture_output=True, text=True, timeout=60)
        for l in p.stdout.splitlines(): i, h = l.split(); res[int(i)] = int(h); at = int(i) + 1
        while at < total and want[at] is None: at += 1
        if p.returncode == 0:
            if at < total: raise SystemExit(f'stopped before case {at}')
        else:
            if at >= total: raise SystemExit(f'exit {p.returncode} after the last case')
            res[at] = re.sub(r'0x[0-9a-f]+|pid \d+', '#', p.stderr); at += 1
    return res
def main():
    mode, seed, nfn, nc, path = sys.argv[1], *map(int, sys.argv[2:5]), sys.argv[5]
    out, info = source(seed, nfn, nc)
    if mode == 'gen': open(path, 'w').write('\n'.join(out) + '\n'); return
    got = results(path, info); ref = results(sys.argv[6], info) if len(sys.argv) > 6 else None; bad = 0
    for id, w in enumerate(info):
        if w is None: continue
        g = got[id]; ok = g == w[1] if w[0] == 'ok' else isinstance(g, str) and re.findall(r'main\.blood:(\d+)', g)[:1] == [str(w[1])]
        if not ok or (ref and ref[id] != g):
            bad += 1
            if bad < 4: print('DIFF', seed, 'k%d' % (id // nc), id, 'want', w, 'got', g, 'ref', ref and ref[id])
    traps = sum(w is not None and w[0] == 'trap' for w in info); skipped = info.count(None)
    print(('PASS' if not bad else 'FAIL') + f': random checked loops, seed {seed}: {nfn * nc - skipped} cases, {traps} traps, {bad} differences'); sys.exit(bad != 0)
main()
