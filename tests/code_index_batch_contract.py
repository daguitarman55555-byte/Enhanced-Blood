"""Test batch transport and exact equivalence with the existing single-query API."""
import io,json,pathlib,subprocess,sys,tempfile
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from code_index import pack,query,View,serve,QUERIES
from code_map import canonical

def fixture(n):
    nodes,edges={},{}
    for i in range(n):
        f=f"src/p{i//100}.blood"; name=f"p{i//100}.f{i}"
        key=f+"::"+name
        nodes[key]={"id":key,"file":f,"name":name,"kind":"test" if i%37==0 else "fn",
                    "signature":"fn f(x: u64) -> u64","doc":"","line":i+1}
        if i%16:
            prev=f"src/p{(i-1)//100}.blood::p{(i-1)//100}.f{i-1}"
            edges[key,prev]=i%2
    # Ambiguous short name and full qualified-name disambiguation.
    for f in ("src/a.blood","src/b.blood"):
        k=f+"::pkg.same"
        nodes[k]={"id":k,"file":f,"name":"pkg.same","kind":"fn","line":1,"signature":"fn same()"}
    return pack(nodes,edges,{})

def requests(n,count):
    for i in range(count):
        j=(i*7919)%n
        q=QUERIES[i%len(QUERIES)]
        name=f"src/p{j//100}.blood" if q=="file" else (f"f{j}" if q=="find" else f"p{j//100}.f{j}")
        yield {"id":i,"query":q,"name":name,"limit":20}

def main():
    idx=fixture(1024)
    req=list(requests(1024,270))
    req.extend([{"id":"qualified","query":"brief","name":"src/a.blood::pkg.same"},
        {"id":"suffix","query":"brief","name":"f42"},
        {"id":"missing","query":"brief","name":"does.not.exist"},
        {"id":"ambiguous","query":"brief","name":"pkg.same"},
        {"id":"invalid","query":"invalid","name":"x"},
        {"id":"limit","query":"brief","name":"f42","limit":True}])
    inp="\n".join(map(json.dumps,req))+"\nnot json\n[]\n"+json.dumps(req[0])+"\n"
    out=io.StringIO();serve(idx,io.StringIO(inp),out)
    results=[json.loads(x) for x in out.getvalue().splitlines()]
    for r,a in zip(req,results):
        assert a["id"]==r["id"]
        if r["id"] in ("missing","ambiguous","invalid","limit"): assert not a["ok"],a
        else: assert a["ok"] and a["result"]==query(idx,r["query"],r["name"],r.get("limit",50)),a
    assert len(results)==len(req)+3 and not results[-3]["ok"] and not results[-2]["ok"]
    assert results[-1]==results[0]
    with tempfile.TemporaryDirectory() as d:
        p=pathlib.Path(d);(p/"index.json").write_text(canonical(idx))
        proc=subprocess.run([sys.executable,str(ROOT/"tools/code_index.py"),"--root",d,"--out","index.json","batch"],
             input=inp,text=True,capture_output=True,check=True,timeout=30)
        assert proc.stdout==out.getvalue(),proc.stderr
    print("PASS: batch CLI and single-query equivalence, 272 valid requests, error recovery, ambiguity and IDs")
if __name__=="__main__":main()
