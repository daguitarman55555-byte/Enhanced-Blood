"""Summarize incremental traces; inclusive durations must not be added."""
import argparse
import json
from pathlib import Path
def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);a=p.parse_args()
    report=json.loads((a.directory/'incremental.json').read_text())
    rows=[]
    for profile,run in report['profiles'].items():
        for build in run['builds']:
            if 'trace_file' not in build:continue
            events=json.loads((a.directory/build['trace_file']).read_text())['traceEvents']
            spans=[x for x in events if x.get('ph')=='X' and 'dur' in x]
            top=sorted(spans,key=lambda x:x['dur'],reverse=True)[:12]
            rows.append({'profile':profile,'revision':build['revision'],'wall_ns':build['wall_ns'],
                         'peak_rss_kib':build['peak_rss_kib'],
                         'full_stage_fallback':any(x['name']=='fallback_full_stage' for x in spans),
                         'top_inclusive_phases_ms':[{'name':x['name'],'ms':x['dur']/1000} for x in top]})
    (a.directory/'trace-summary.json').write_text(json.dumps({'schema':'blood-trace-summary/1','notes':'Spans are inclusive and can be nested; do not sum them.','builds':rows},indent=2)+'\n')
    for x in rows:
        if x['revision'] in ('add','delete'):
            print(x['profile'],x['revision'],round(x['wall_ns']/1e6,2),'ms, full-stage fallback:',x['full_stage_fallback'])
if __name__=='__main__':main()
