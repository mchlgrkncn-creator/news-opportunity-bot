import json,sys,os,io,zipfile,csv,urllib.request,datetime as dt
from concurrent.futures import ThreadPoolExecutor
ev=json.load(open(sys.argv[1])); outd=sys.argv[2]; os.makedirs(outd,exist_ok=True)
B="https://data.binance.vision/data/futures/um/daily/klines"
def day(sym,iv,d):
    u=f"{B}/{sym}/{iv}/{sym}-{iv}-{d}.zip"
    try:
        z=zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(u,timeout=30).read()))
        rows=[]
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
            if r[0].isdigit(): rows.append([int(r[0]),float(r[1]),float(r[2]),float(r[3]),float(r[4])])
        return rows
    except Exception: return []
def job(args):
    i,tok,t=args
    f=f"{outd}/{i}_{tok}.json"
    if os.path.exists(f): return
    sym=tok+'USDT'; d0=dt.datetime.fromtimestamp(t/1000,dt.UTC).date()
    k15=[]
    for k in range(-1,5): k15+=day(sym,'15m',(d0+dt.timedelta(days=k)).isoformat())
    k1=day(sym,'1m',d0.isoformat()) if k15 else []
    json.dump({'k15':sorted(k15),'k1':k1},open(f,'w'))
jobs=[(i,tok,e['t']) for i,e in enumerate(ev) for tok in e['tokens']+['BTC']]
with ThreadPoolExecutor(8) as ex: list(ex.map(job,jobs))
print(len(jobs))
