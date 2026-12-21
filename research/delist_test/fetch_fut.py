import json,sys,os,io,zipfile,csv,subprocess,datetime as dt
from concurrent.futures import ThreadPoolExecutor
ev=json.load(open(sys.argv[1])); outd=sys.argv[2]; os.makedirs(outd,exist_ok=True)
B="https://data.binance.vision/data/futures/um/daily/klines"
def day(sym,iv,d):
    u=f"{B}/{sym}/{iv}/{sym}-{iv}-{d}.zip"
    try:
        # curl kullanılıyor: macOS'taki python.org Python'unda SSL sertifika sorunu olmasın
        b=subprocess.run(['curl','-sf','-m','30',u],capture_output=True).stdout
        if not b: return []
        z=zipfile.ZipFile(io.BytesIO(b))
        rows=[]
        for r in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]))):
            if r[0].isdigit(): rows.append([int(r[0]),float(r[1]),float(r[2]),float(r[3]),float(r[4])])
        return rows
    except Exception as x:
        print('hata',u,x,file=sys.stderr); return []
def job(args):
    i,tok,t=args
    f=f"{outd}/{i}_{tok}.json"
    if os.path.exists(f) and json.load(open(f))['k15']: return
    sym=tok+'USDT'; d0=dt.datetime.fromtimestamp(t/1000,dt.UTC).date()
    k15=[]
    for k in range(-1,5): k15+=day(sym,'15m',(d0+dt.timedelta(days=k)).isoformat())
    k1=day(sym,'1m',d0.isoformat()) if k15 else []
    json.dump({'k15':sorted(k15),'k1':k1},open(f,'w'))
jobs=[(i,tok,e['t']) for i,e in enumerate(ev) for tok in e['tokens']+['BTC']]
with ThreadPoolExecutor(8) as ex: list(ex.map(job,jobs))
ok=sum(1 for i,t,_ in jobs if json.load(open(f'{outd}/{i}_{t}.json'))['k15'])
print(f'{ok}/{len(jobs)} sembol için vadeli veri indi')
if ok==0: sys.exit('Hiç veri inmedi: internet/curl erişimini kontrol et')
