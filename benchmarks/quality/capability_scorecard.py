"""Evidence-based capability scores; no synthetic universal language ranking."""
import argparse,json,re,sys,time
from pathlib import Path
from native_scorecard import measured
ROOT=Path(__file__).resolve().parents[2]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--blood",type=Path,required=True)
    p.add_argument("--exact",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    a=p.parse_args();b=str(a.blood.resolve(strict=True));e=str(a.exact.resolve(strict=True))
    python=sys.executable
    suites=[
      ("safety","checked_arithmetic",[b,"test","std/num_checked_tests.blood","std/bits_tests.blood"],ROOT/"upstream"),
      ("safety","borrow_and_failure_diagnostics",[b,"test","compiler/check/return_owner_tests.blood","compiler/own/strict_tests.blood"],ROOT/"upstream"),
      ("concurrency","semaphore_channel_mutex",[b,"test","std/sync"],ROOT/"upstream"),
      ("accuracy","exact_congruences",[python,"tests/congruence_oracle.py",e],ROOT),
      ("accuracy","integer_affine_certificates",[python,"tests/diophantine_oracle.py",e],ROOT),
      ("accuracy","symbolic_oracle",[python,"tests/symbolic_oracle.py",e],ROOT),
      ("ai_code_map","graph_contract",[python,"tests/code_map_contract.py"],ROOT),
      ("ai_code_map","batch_index_contract",[python,"tests/code_index_batch_contract.py"],ROOT),
      ("ai_code_map","ai_tools_contract",[python,"tests/ai_tools_contract.py"],ROOT),
    ]
    records=[]
    for category,name,cmd,cwd in suites:
        t=time.perf_counter_ns()
        try:
            raw,metric=measured(cmd,timeout=600,cwd=cwd)
            output=raw.decode(errors="replace")
            counts=re.findall(r"(?:executed|passed|failed|skipped|refused)=\d+",output)
            record=dict(category=category,name=name,status="PASS",**metric,counts=counts,output_tail=output[-1500:])
            if re.search(r"(?:failed|skipped|refused)=[1-9]\d*",output):record["status"]="FAIL"
        except Exception as exc:record=dict(category=category,name=name,status="FAIL",wall_ns=time.perf_counter_ns()-t,error=str(exc)[-3000:])
        records.append(record);print(name,record["status"],flush=True)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(dict(schema="blood-capabilities/1",records=records,all_passed=all(r["status"]=="PASS" for r in records),note="Suite wall/RSS include harness overhead; debug cases test diagnostics, not comparative developer time. Other-language feature scores require equivalent test suites."),indent=2)+"\n")
    if any(r["status"]!="PASS" for r in records):raise SystemExit(1)
if __name__=="__main__":main()
