import json,sys,io,zipfile,csv,subprocess,datetime as dt,statistics as st,os
from concurrent.futures import ThreadPoolExecutor
ev=json.load(open(sys.argv[1])); cache=sys.argv[2]; os.makedirs(cache,exist_ok=True)
B="https://data.binance.vision/data/futures/um/monthly/klines"
def month(sym,ym):
    f=f"{cache}/{sym}-{ym}.json"
    if os.path.exists(f): return json.load(open(f))
    b=subprocess.run(['curl','-sf','-m','30',f"{B}/{sym}/1d/{sym}-1d-{ym}.zip"],capture_output=True).stdout
    rows=[]
    if b:
        z=zipfile.ZipFile(io.BytesIO(b))
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
            if r[0].isdigit(): rows.append([int(r[0]),float(r[1]),float(r[2]),float(r[3]),float(r[4])])
    json.dump(rows,open(f,'w')); return rows
def series(sym,t):
    d=dt.datetime.fromtimestamp(t/1000,dt.UTC).replace(day=1); out=[]
    for k in range(4):
        y,m=d.year+(d.month-1+k)//12,(d.month-1+k)%12+1
        out+=month(sym,f"{y}-{m:02d}")
    return sorted(out)
jobs=[(e['t'],tok) for e in ev for tok in e['tokens']]
with ThreadPoolExecutor(8) as ex: S=list(ex.map(lambda j:(j,series(j[1]+'USDT',j[0]),series('BTCUSDT',j[0])),jobs))
D=86400_000; FEE=0.001
for hold in (7,30,60):
  for stop in (None,0.25,0.5):
    res=[]
    for (t,tok),k,b in S:
        c=[x for x in k if x[0]>t]; bb=[x for x in b if x[0]>t]
        if len(c)<2 or not bb: continue
        pe=c[0][1]; be=bb[0][1]; r=None
        for x in c:
            if x[0]>=c[0][0]+hold*D:
                bx=[y for y in bb if y[0]>=x[0]]
                r=1-x[1]/pe-((1-bx[0][1]/be) if bx else 0); break
            if stop and x[2]>=pe*(1+stop): r=-stop; break
        if r is None and len(c)>1 and c[-1][0]<c[0][0]+hold*D:  # kontrat kapandı: son fiyattan kapat
            r=1-c[-1][4]/pe
        if r is not None: res.append(r-FEE)
    if res: print(f"tut={hold}g stop={stop} n={len(res)} ort={st.mean(res)*100:.1f}% medyan={st.median(res)*100:.1f}% kazanan={sum(r>0 for r in res)}/{len(res)}")
