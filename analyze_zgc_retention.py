import argparse, csv, json, re, statistics as st, zipfile
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

def quantile(x,p):
    if not x: return None
    x=sorted(x); k=(len(x)-1)*p; i=int(k); return x[i]+(x[min(i+1,len(x)-1)]-x[i])*(k-i)

def load(path):
    if path.is_dir(): return {p.name:p.read_bytes() for p in path.rglob('*') if p.is_file()}
    with zipfile.ZipFile(path) as z: return {Path(n).name:z.read(n) for n in z.namelist() if not n.endswith('/')}

def write_csv(path,rows):
    with path.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('results',type=Path);ap.add_argument('logs',type=Path);ap.add_argument('--output',type=Path,default=Path('retention_analysis'));a=ap.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    js,logs=load(a.results),load(a.logs);rows=[];events={}; reasons=[]
    for n,b in js.items():
        m=re.fullmatch(r'zgc_retention_(\d+)_run(\d+)\.json',n)
        if not m: continue
        h,r=map(int,m.groups()); d=json.loads(b)[0]; stem=n[:-5]; l=logs[stem+'.log'].decode(); c=logs[stem+'_console.txt'].decode(errors='replace')
        assert d['forks']==1 and d['threads']==1 and d['warmupIterations']==5 and d['measurementIterations']==5 and d['warmupTime']=='5 s' and d['measurementTime']=='5 s' and d['params']=={'objectSize':'1024','retainedObjects':str(h)} and '-XX:+UseZGC' in d['jvmArgs'] and '-Xmx1024m' in d['jvmArgs'] and '-Xms1024m' in d['jvmArgs']
        assert d['jmhVersion']=='1.37' and d['jdkVersion']=='17.0.4.1' and d['benchmark']=='org.example.HeapBenchmark.allocate' and len(d['primaryMetric']['rawData'])==1 and len(d['primaryMetric']['rawData'][0])==5
        assert 'OutOfMemoryError' not in c and '<failure>' not in c and 'Blackhole mode: compiler' in c and 'gc,heap,exit' in l
        pauses=[float(x) for x in re.findall(r'\] GC\(\d+\) Pause [^\n]*? ([\d.]+)ms\s*$',l,re.M)]
        stalls=[float(x) for x in re.findall(r'\] Allocation Stall \([^\n]*?\) ([\d.]+)ms\s*$',l,re.M)]
        cycles=re.findall(r'\] GC\((\d+)\) Garbage Collection \(([^\n]*?)\) \d+M\(',l)
        starts=re.findall(r'\[gc,start\s*\] GC\((\d+)\)',l)
        duration=float(re.findall(r'^\[([\d.]+)s\]',l,re.M)[-1]); used=[]
        for line in l.splitlines():
            if re.search(r'\] GC\(\d+\)\s+Used:',line):
                nums=re.findall(r'(\d+)M\s*\(',line)
                if len(nums)==6: used.append(int(nums[4]))
        marks=[float(x) for x in re.findall(r'\] GC\(\d+\) Concurrent Mark ([\d.]+)ms\s*$',l,re.M)]
        live=[int(x) for x in re.findall(r'\] GC\(\d+\)\s+Live:\s+-\s+(\d+)M',l)]
        assert marks and live and duration>0
        s=d['secondaryMetrics']; row=dict(retained_objects=h,run=r,throughput_ops_s=d['primaryMetric']['score'],allocation_mib_s=s['gc.alloc.rate']['score'],allocation_bytes_op=s['gc.alloc.rate.norm']['score'],profiler_gc_count=s['gc.count']['score'],profiler_gc_time_ms=s['gc.time']['score'],log_duration_s=duration,cycles_started=len(set(starts)),cycles_completed=len(set(i for i,_ in cycles)),cycles_per_s=len(set(i for i,_ in cycles))/duration,pause_events=len(pauses),pause_total_ms=sum(pauses),pause_p50_ms=quantile(pauses,.5),pause_p95_ms=quantile(pauses,.95),pause_p99_ms=quantile(pauses,.99),pause_max_ms=max(pauses,default=None),stall_events=len(stalls),stall_total_ms=sum(stalls),stall_events_per_s=len(stalls)/duration,stall_ms_per_s=sum(stalls)/duration,stall_p99_ms=quantile(stalls,.99),stall_max_ms=max(stalls,default=None),peak_logged_heap_mib=max(used,default=None),concurrent_mark_mean_ms=st.mean(marks),concurrent_mark_p99_ms=quantile(marks,.99),live_mark_end_mean_mib=st.mean(live),live_mark_end_max_mib=max(live))
        rows.append(row);events[h,r]=(pauses,stalls)
        from collections import Counter
        for reason,count in Counter(v for _,v in cycles).items(): reasons.append(dict(retained_objects=h,run=r,reason=reason,count=count))
    rows.sort(key=lambda x:(x['retained_objects'],x['run']));assert len(rows)==12 and {(x['retained_objects'],x['run']) for x in rows}=={(h,r) for h in (4096,16384,65536,262144) for r in (1,2,3)}
    summary=[]
    for h in sorted({x['retained_objects'] for x in rows}):
        group=[x for x in rows if x['retained_objects']==h]; out={'retained_objects':h,'runs':len(group)}
        for k in group[0]:
            if k in ('retained_objects','run'):continue
            vals=[x[k] for x in group if x[k] is not None];out[k+'_mean']=st.mean(vals) if vals else None;out[k+'_sd']=st.stdev(vals) if len(vals)>1 else None
        for idx,prefix in [(0,'pause'),(1,'stall')]:
            pool=[v for x in group for v in events[h,x['run']][idx]]
            for p in (.5,.95,.99):out[f'{prefix}_pooled_p{int(p*100)}_ms']=quantile(pool,p)
            out[f'{prefix}_pooled_max_ms']=max(pool,default=None)
        summary.append(out)
    write_csv(a.output/'zgc_retention_raw.csv',rows);write_csv(a.output/'zgc_retention_summary.csv',summary);write_csv(a.output/'gc_reasons.csv',reasons)
    hs=[x['retained_objects'] for x in summary]; labels=list(map(str,hs))
    def save(fig,name):
        fig.tight_layout();fig.savefig(a.output/(name+'.png'),dpi=220);fig.savefig(a.output/(name+'.svg'));plt.close(fig)
    for k,title,y,scale in [('throughput_ops_s','Throughput','Million ops/s',1e6),('allocation_mib_s','Allocation rate','MiB/s',1),('cycles_per_s','Completed GC cycles','Cycles/s (whole JVM log)',1),('profiler_gc_time_ms','GCProfiler reported time','ms / 25 s measurement',1),('concurrent_mark_mean_ms','Concurrent mark duration','ms / mark (whole JVM log)',1),('live_mark_end_mean_mib','Marked live bytes','MiB (whole JVM log)',1),('stall_events_per_s','Allocation stalls','Events/s (whole JVM log)',1),('stall_ms_per_s','Allocation stall duration','ms/s (whole JVM log)',1)]:
        fig,ax=plt.subplots(figsize=(6,4));ax.errorbar(range(4),[s[k+'_mean']/scale for s in summary],yerr=[s[k+'_sd']/scale for s in summary],marker='o',capsize=4,label='Mean ± SD (3 JVMs)');ax.scatter([hs.index(x['retained_objects']) for x in rows],[x[k]/scale for x in rows],alpha=.6,label='Individual JVM');ax.set(xticks=range(4),xticklabels=labels,xlabel='Retained objects',ylabel=y,title=title);ax.grid(alpha=.2);ax.legend(fontsize=8);save(fig,k)
    fig,ax=plt.subplots(figsize=(6,4));
    for k,label in [('pause_pooled_p50_ms','p50'),('pause_pooled_p95_ms','p95'),('pause_pooled_p99_ms','p99'),('pause_pooled_max_ms','Max')]:ax.plot(range(4),[s[k] for s in summary],marker='o',label=label)
    ax.set(xticks=range(4),xticklabels=labels,xlabel='Retained objects',ylabel='Pause (ms)',title='GC phase pauses (whole JVM log)',yscale='log');ax.legend();ax.grid(alpha=.2);save(fig,'stw_pause')
    for s in summary:print({k:round(v,4) if isinstance(v,float) else v for k,v in s.items() if k in ('retained_objects','throughput_ops_s_mean','throughput_ops_s_sd','allocation_mib_s_mean','cycles_per_s_mean','profiler_gc_time_ms_mean','stall_events_per_s_mean','stall_ms_per_s_mean','pause_pooled_p50_ms','pause_pooled_p95_ms','pause_pooled_p99_ms','pause_pooled_max_ms','peak_logged_retained_objects_mean','stall_pooled_p99_ms','concurrent_mark_mean_ms_mean','live_mark_end_mean_mib_mean')})
if __name__=='__main__':main()
