"""Model conservative edit expansion and prove it never invents source."""
import random
def selected(rows,layout):
    # Rows: package, prior position exists, digest equal, captured, upsert.
    target={pkg for pkg,prior,equal,captured,upsert in rows
            if layout and not prior and captured and upsert}
    result=[]
    for i,(pkg,prior,equal,captured,upsert) in enumerate(rows):
        unchanged=prior and equal
        if unchanged and (pkg not in target or not captured or not upsert):continue
        if not captured:return None
        result.append(i)
    return result
rng=random.Random(309);checked=0
for _ in range(20000):
    layout=bool(rng.randrange(2))
    rows=[]
    for _ in range(rng.randrange(20)):
        prior=not layout or bool(rng.randrange(2))
        rows.append((rng.randrange(4),prior,bool(rng.randrange(2)),bool(rng.randrange(2)),bool(rng.randrange(2))))
    got=selected(rows,layout)
    changed={i for i,(_,prior,equal,_,_) in enumerate(rows) if not (prior and equal)}
    if got is None:
        assert any(not rows[i][3] for i in changed);continue
    assert changed.issubset(got)
    for i in got:
        pkg,prior,equal,captured,upsert=rows[i]
        assert captured
        if prior and equal:
            assert upsert and layout
            assert any(p==pkg and not old and text and up for p,old,_,text,up in rows)
    if not layout:assert set(got)==changed
    checked+=1
print(f"PASS: 20000 layout cases, {checked} accepted; all added rebinds use captured package source")
