import argparse, csv, re, zipfile
from pathlib import Path
from collections import defaultdict
import statistics as st
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def logs(path):
    if path.is_dir():
        return [(p.name, p.read_text(encoding='utf-8')) for p in sorted(path.glob('*.log'))]
    with zipfile.ZipFile(path) as z:
        return [(Path(n).name, z.read(n).decode('utf-8')) for n in sorted(z.namelist()) if n.endswith('.log')]


def quantile(values, p):
    if not values:
        return None
    v = sorted(values); k = (len(v)-1)*p; i = int(k)
    return v[i] + (v[min(i+1, len(v)-1)]-v[i])*(k-i)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('heap_logs', type=Path)
    parser.add_argument('retention_logs', type=Path)
    parser.add_argument('--output', type=Path, default=Path('latency_analysis'))
    a = parser.parse_args(); out = a.output; out.mkdir(parents=True, exist_ok=True)
    events = defaultdict(list); phases = defaultdict(list); traces = {}; rows = []; phase_rows = []
    phase_re = re.compile(r'^\[([\d.]+)s\].*?\] GC\((\d+)\) ((?:Pause|Concurrent) .+?) ([\d.]+)ms\s*$', re.M)
    stall_re = re.compile(r'^\[([\d.]+)s\].*?\] Allocation Stall \((.*?)\) ([\d.]+)ms\s*$', re.M)
    heap_re = re.compile(r'^\[([\d.]+)s\].*?\] GC\((\d+)\) Garbage Collection \((.*?)\) (\d+)M\(\d+%\)->(\d+)M\(\d+%\)', re.M)
    for exp, path, groups, pattern in [('heap',a.heap_logs,[256,512,1024,2048],r'zgc_heap_(\d+)m_run(\d+)\.log'),('retention',a.retention_logs,[4096,16384,65536,262144],r'zgc_retention_(\d+)_run(\d+)\.log')]:
        seen = set()
        for name, text in logs(path):
            m = re.fullmatch(pattern,name)
            if not m: continue
            group, run = map(int,m.groups())
            if (group,run) in seen: raise ValueError('Duplicate: '+name)
            seen.add((group,run))
            if 'Using The Z Garbage Collector' not in text or 'gc,heap,exit' not in text: raise ValueError('Incomplete log: '+name)
            duration = float(re.findall(r'^\[([\d.]+)s\]',text,re.M)[-1])
            for t,gc,phase,ms in phase_re.findall(text):
                ms=float(ms); phases[exp,group,phase].append(ms)
                if phase.startswith('Pause '): events[exp,group,'STW pause'].append(ms)
                phase_rows.append([exp,group,run,t,gc,phase,ms])
            stalls = [(float(t),float(ms)) for t,thread,ms in stall_re.findall(text)]
            events[exp,group,'Allocation stall'].extend(ms for t,ms in stalls)
            for t,thread,ms in stall_re.findall(text): phase_rows.append([exp,group,run,t,'','Allocation Stall: '+thread,ms])
            traces[exp,group,run] = ([(float(t),int(before),int(after)) for t,gc,reason,before,after in heap_re.findall(text)],stalls)
            for kind, vals in [('STW pause',[float(ms) for t,gc,p,ms in phase_re.findall(text) if p.startswith('Pause ')]),('Allocation stall',[ms for t,ms in stalls])]:
                rows.append([exp,group,run,kind,duration,len(vals),len(vals)/duration,sum(vals),quantile(vals,.5),quantile(vals,.95),quantile(vals,.99),max(vals,default=None)])
        if seen != {(g,r) for g in groups for r in (1,2,3)}: raise ValueError(f'Unexpected runs in {path}: {seen}')
    def csvfile(name,header,data):
        with (out/name).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow(header);w.writerows(data)
    csvfile('latency_per_run.csv',['experiment','group','run','event','log_duration_s','count','events_per_s','total_ms','p50_ms','p95_ms','p99_ms','max_ms'],rows)
    csvfile('latency_events.csv',['experiment','group','run','uptime_s','gc_id','phase_or_event','duration_ms'],phase_rows)
    csvfile('latency_summary.csv',['experiment','group','event','count','p50_ms','p95_ms','p99_ms','max_ms'],[[e,g,k,len(v),quantile(v,.5),quantile(v,.95),quantile(v,.99),max(v,default=None)] for (e,g,k),v in sorted(events.items())])
    csvfile('gc_phase_summary.csv',['experiment','group','phase','count','mean_ms','p95_ms','p99_ms'],[[e,g,p,len(v),st.mean(v),quantile(v,.95),quantile(v,.99)] for (e,g,p),v in sorted(phases.items())])
    def save(fig,name):
        fig.tight_layout(); fig.savefig(out/(name+'.png'),dpi=220);fig.savefig(out/(name+'.svg'));plt.close(fig)
    for exp,groups,xlabel in [('heap',[256,512,1024,2048],'Heap (MiB)'),('retention',[4096,16384,65536,262144],'Retained objects')]:
        for kind,tag in [('STW pause','stw'),('Allocation stall','stall')]:
            fig,ax=plt.subplots(figsize=(7,4.5))
            for g in groups:
                v=sorted(events[exp,g,kind]); positive=[(x,(i+1)/len(v)) for i,x in enumerate(v) if x>0]
                if positive: ax.step(*zip(*positive),where='post',label=f'{g} (n={len(v)})')
                else: ax.plot([],[],label=f'{g} (no positive events; n={len(v)})')
            ax.set(xscale='log',xlabel='Duration (ms)',ylabel='Empirical cumulative probability',title=f'{kind} ECDF — {exp} (whole JVM log)',ylim=(0,1.02));ax.grid(alpha=.2);ax.legend(fontsize=8);save(fig,f'{exp}_{tag}_cdf')
        fig,ax=plt.subplots(figsize=(7,4.5))
        for i,g in enumerate(groups):
            for j,k in enumerate(['STW pause','Allocation stall']):
                v=events[exp,g,k]
                if v: ax.scatter([i+(j-.5)*.2],[quantile(v,.99)],marker=['o','s'][j],label=k if i==0 else None)
        ax.set(xticks=range(4),xticklabels=groups,xlabel=xlabel,ylabel='P99 duration (ms)',yscale='log',title='Event latency comparison (whole JVM log)');ax.legend();ax.grid(alpha=.2);save(fig,f'{exp}_p99_comparison')
        fig,ax=plt.subplots(figsize=(9,5))
        names=sorted({p for e,g,p in phases if e==exp}); width=.18
        for i,g in enumerate(groups):
            vals=[st.mean(phases[exp,g,p]) if phases[exp,g,p] else float('nan') for p in names]
            ax.bar([j+(i-1.5)*width for j in range(len(names))],vals,width,label=str(g))
        ax.set(xticks=range(len(names)),xticklabels=names,ylabel='Mean phase duration (ms)',yscale='log',title=f'GC phase duration — {exp}');ax.tick_params(axis='x',labelrotation=35,labelsize=8);ax.legend();save(fig,f'{exp}_phase_duration')
    for g in [256,2048]:
        cycles,stalls=traces['heap',g,1];fig,ax=plt.subplots(figsize=(9,4))
        cycles=[x for x in cycles if x[0]<=10]; stalls=[x for x in stalls if x[0]<=10]
        ax.plot([t for t,b,c in cycles],[b for t,b,c in cycles],'.-',label='GC start heap (reported at cycle end)',markersize=3)
        ax.plot([t for t,b,c in cycles],[c for t,b,c in cycles],'.-',label='GC end heap',markersize=3)
        if stalls: ax.scatter([t for t,ms in stalls],[g]*len(stalls),marker='|',label='Stall end marker (not heap sample)')
        ax.set(xlabel='JVM uptime (s)',ylabel='Heap used (MiB)',title=f'{g} MiB, run 1 — first 10 s',ylim=(0,g*1.08));ax.legend(fontsize=8);ax.grid(alpha=.2);save(fig,f'heap_{g}_timeline')
    print('Analyzed 24 JVM logs. Output:',out)

if __name__=='__main__': main()
