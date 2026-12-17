from pathlib import Path
from statistics import median,quantiles
import csv,math,json,sys
root=Path(__file__).resolve().parents[1]
data=root/'results'
ext=data/'extensions'
archive=[data/'main',data/'repeat']+[data/'replication'/f'{i:02d}' for i in range(1,6)]
names=['main','repeat','rep01','rep02','rep03','rep04','rep05','premerge','public']
def load(path):
    with path.open(encoding="utf-8-sig",newline='') as src:return list(csv.DictReader(src))
def load_all(folders):
    return [{(r['matrix'],int(r['threads']),r['method']):r for r in load(d/'summary.csv')} for d in folders]
def stats(nums):
    q1,med,q3=quantiles(nums,n=4,method='inclusive')
    return [min(nums),q1,med,q3,max(nums),sum(x>1 for x in nums)]
def distributions(runs):
    if len(runs)!=len(names):raise ValueError('expected nine runs')
    for m,t,method in sorted(runs[0]):
        if method!='adaptive':continue
        for denominator in (['rows','hpcg'] if m=='stencil27' else ['rows']):
            speed=[float(run[m,t,denominator]['median_ms'])/float(run[m,t,method]['median_ms']) for run in runs]
            ns=['min','q1','median','q3','max','wins']
            row=dict(matrix=m,threads=t,baseline=denominator)
            row.update(zip(names,speed))
            row.update(zip(ns,stats(speed)))
            row['archive7_median']=median(speed[:7])
            yield row
def summarize(folders):
    runs=load_all(folders)
    return list(distributions(runs))
def render(rows):
    import io
    output=io.StringIO(newline='')
    writer=csv.DictWriter(output,fieldnames=rows[0].keys(),lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue().encode('utf-8')
if __name__=='__main__':
    rows=summarize(archive+[ext/'full',data/'release'])
    artifact=data/'nine-runs.csv'
    if '--write' in sys.argv:
        artifact.write_bytes(render(rows))
    elif artifact.read_bytes().replace(b'\r\n',b'\n')!=render(rows):
        raise ValueError('nine-runs.csv does not match the inputs')
    print('PASS: nine runs, 60 rows contrasts and 5 HPCG contrasts')
    for r in rows:
        if r['threads']==6:
            print(f"{r['matrix']:<16} {r['baseline']:<5} {r['median']:.3f}x [{r['q1']:.3f}, {r['q3']:.3f}]  {r['wins']}/9")
