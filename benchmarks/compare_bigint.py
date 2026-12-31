#!/usr/bin/env python3
"""compare_bigint.py BASE NEW OPS SIZES [ROUNDS]: medians of alternating runs of two bigint_large builds.

Both builds must report the same checksum for every operation and size, so a faster wrong answer fails.
"""
import os,subprocess,sys,statistics as st,collections
# The last CPU this process may use: machines differ in how many they have.
cpu=str(max(os.sched_getaffinity(0)))
b,n,ops,sizes=sys.argv[1:5];rounds=int(sys.argv[5]) if len(sys.argv)>5 else 4
r=collections.defaultdict(lambda:{b:[],n:[]});ck={}
for i in range(rounds):
    for e in ((b,n) if i%2==0 else (n,b)):
        for l in subprocess.check_output(["taskset","-c",cpu,e,ops,sizes],text=True).split():
            o,s,t,c=l.split(",");r[o,int(s)][e].append(int(t));assert ck.setdefault((o,s),c)==c,"checksum differs"
for k,v in sorted(r.items()):
    x,y=st.median(v[b]),st.median(v[n]);print(f"{k[0]:7}{k[1]:8} {x/1e3:14.2f}us {y/1e3:14.2f}us {x/y:8.2f}x")
