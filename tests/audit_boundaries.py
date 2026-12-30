#!/usr/bin/env python3
"""Exercise public command limits and exact maximum-sized algebra cases."""
import json
import math
import subprocess
import sys

def run(*args):
    r=subprocess.run([sys.argv[1],"--json",*map(str,args)],capture_output=True,text=True,check=True,timeout=15)
    return json.loads(r.stdout)

assert run("poly-diff",256,*([0]*256+[1]))["coefficients"]==[str(math.factorial(256))]
assert run("poly-integrate",256,1)["coefficients"]==["0"]*256+["1/"+str(math.factorial(256))]
assert run("poly-diff",257,1)["status"]=="RESOURCE_LIMIT"
assert run("poly-integrate",256,1,1)["status"]=="RESOURCE_LIMIT"
assert run("poly-at","1/2",*([1]*258))["status"]=="RESOURCE_LIMIT"
assert run("linear",17,1,1,1)["status"]=="RESOURCE_LIMIT"
assert run("linear",2,2,1,2)["status"]=="INVALID"
assert run("linear",0,0)["status"]=="RESOURCE_LIMIT"
n=16
identity=[v for i in range(n) for v in [*(int(i==j) for j in range(n)),i+1]]
r=run("linear",n,n,*identity)
assert r["solution"]=="UNIQUE" and r["particular"]==list(map(str,range(1,n+1)))
zero=[0]*(n*(n+1))
r=run("linear",n,n,*zero)
assert r["solution"]=="AFFINE" and r["particular"]==["0"]*n and len(r["basis"])==n*n
zero[-1]=3
r=run("linear",n,n,*zero)
assert r["status"]=="PROVEN_UNSAT" and r["witness"][-1]=="1/3"
assert run("1/0+1e2")["status"]=="INVALID"
assert run("2^(1/2)+)")["status"]=="INVALID"
assert run("2^(-1)")["value"]=="1/2"
assert run("poly-diff","1/2",1)["status"]==run("poly-diff",-1,1)["status"]=="INVALID"
assert run("(-1)^5001")["value"]=="-1" and run("1^(2^70)")["value"]=="1" and run("(-1)^(-4)")["value"]=="1"
assert run("0^5000")["value"]=="0" and run("0^(-1)")["status"]=="UNDEFINED" and run("0^0")["value"]=="1"
assert run("2^1025")["status"]=="RESOURCE_LIMIT"
print("PASS: 23 maximum-size and status boundary checks")
