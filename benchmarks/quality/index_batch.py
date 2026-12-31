"""Measure a reused graph versus the original per-query graph reconstruction."""
import json,pathlib,statistics,sys,time,tracemalloc
ROOT=pathlib.Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/"tests"),str(ROOT/"tools")]
from code_index_batch_contract import fixture,requests
from code_index import query,View

def main():
    results=[]
    for n,count in [(500,180),(5000,180),(20000,180)]:
        idx=fixture(n); req=list(requests(n,count))
        def old():return [query(idx,r["query"],r["name"],r["limit"]) for r in req]
        def new():
            v=View(idx,indexed=True)
            return [query(idx,r["query"],r["name"],r["limit"],v) for r in req]
        oracle=old(); assert new()==oracle
        samples=[[],[]]
        for i in range(5):
            for k in ([0,1] if i%2==0 else [1,0]):
                start=time.perf_counter_ns(); actual=(old,new)[k](); elapsed=time.perf_counter_ns()-start
                assert actual==oracle
                samples[k].append(elapsed)
        before,after=map(statistics.median,samples)
        # Measure graph construction separately: tracing is excluded from timings.
        memory=[]
        for indexed in (False,True):
            tracemalloc.start()
            v=View(idx,indexed=indexed)
            _,peak=tracemalloc.get_traced_memory()
            tracemalloc.stop();del v
            memory.append(peak)
        results.append({"symbols":n+2,"queries":count,"baseline_ns":before,"batch_ns":after,
                        "speedup":before/after,"equal":True,"samples_ns":samples,
                        "view_peak_python_alloc_bytes":{"single":memory[0],"indexed":memory[1]}})
    print(json.dumps({"schema":"blood-index-perf/1","fixture":"synthetic compiler-index-shaped DAG; not compiler indexing time","results":results},indent=2))
if __name__=="__main__":main()
