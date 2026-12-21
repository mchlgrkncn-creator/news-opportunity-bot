import json,sys,urllib.request,time,os
ev=json.load(open(sys.argv[1])); outd=sys.argv[2]; os.makedirs(outd,exist_ok=True)
def kl(sym,iv,s,e):
    u=f"https://data-api.binance.vision/api/v3/klines?symbol={sym}&interval={iv}&startTime={s}&endTime={e}&limit=1000"
    try: return json.load(urllib.request.urlopen(u,timeout=20))
    except Exception as x: return {'err':str(x)}
H=3600_000
for i,e in enumerate(ev):
    t=e['t']
    for tok in e['tokens']+['BTC']:
        f=f"{outd}/{i}_{tok}.json"
        if os.path.exists(f): continue
        sym=tok+'USDT'
        d={'k15':kl(sym,'15m',t-24*H,t+96*H),'k1':kl(sym,'1m',t-60_000*5,t+60_000*20)}
        json.dump(d,open(f,'w')); time.sleep(0.1)
print('ok')
