"""Synthetic gate tests and compiler fixture invalidation contract."""
import copy
import pathlib
import sys
import tempfile
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"benchmarks/quality"))
from perf_gate import regressions
from incremental import write_fixture

def main():
    keys=[("row",n,0) for n in (4,8,16,64,256,4096)] + [("sort",n,m) for n in (256,16384) for m in range(4)]
    report={"all_outputs_exact":True,"samples":7,"cases":[
        {"workload":k[0],"size":k[1],"mode":k[2],"samples_ns":{"a":[100]*7,"b":[101]*7}} for k in keys]}
    assert not any(x["regression"] for x in regressions(report,"a","b"))
    changed=copy.deepcopy(report);changed["cases"][0]["samples_ns"]["b"]=[120]*7
    assert regressions(changed,"a","b")[0]["regression"]
    changed["cases"][0]["samples_ns"]["b"]=[120]*5+[101]*2
    assert not regressions(changed,"a","b")[0]["regression"]
    changed["cases"].pop()
    try:regressions(changed,"a","b")
    except ValueError:pass
    else:raise AssertionError("missing case accepted")
    with tempfile.TemporaryDirectory() as d:
        app=pathlib.Path(d);a=write_fixture(app,16,"initial");original=(app/"main.blood").read_bytes()
        stamps={p:p.stat().st_mtime_ns for p in app.iterdir()}
        assert write_fixture(app,16,"initial")==a
        assert stamps=={p:p.stat().st_mtime_ns for p in app.iterdir()}
        assert write_fixture(app,16,"body")==a+8
        assert write_fixture(app,16,"signature")==a+10
        assert write_fixture(app,16,"add")==a+28
        assert (app/"extra.blood").exists()
        assert write_fixture(app,16,"delete")==a+10
        assert not (app/"extra.blood").exists()
        assert write_fixture(app,16,"initial")==a
        assert (app/"main.blood").read_bytes()==original
    print("PASS: regression gate and incremental fixture contract")
if __name__=="__main__":main()
