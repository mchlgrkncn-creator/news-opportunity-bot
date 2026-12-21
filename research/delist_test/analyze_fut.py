import json,sys,statistics as st,datetime as dt
ev=json.load(open(sys.argv[1])); kd=sys.argv[2]
H=3600_000; M=60_000
def load(i,tok):
    try: return json.load(open(f"{kd}/{i}_{tok}.json"))
    except: return None
def px_at(k15,ts):  # open of first 15m candle starting >= ts
    for c in k15:
        if c[0]>=ts: return c[1]
    return None
def px_before(k15,ts):
    for c in reversed(k15):
        if c[0]+15*M<=ts: return c[4]
    return None
rows=[]
for i,e in enumerate(ev):
    b=load(i,'BTC')
    if not b or not isinstance(b['k15'],list) or not b['k15']: continue
    for tok in e['tokens']:
        d=load(i,tok)
        if not d or not isinstance(d['k15'],list) or len(d['k15'])<50: continue
        k=d['k15']; t=e['t']
        p_pre24=px_before(k,t-24*H+15*M) or float(k[0][1])
        p0=px_before(k,t)               # last close before announcement
        k1=d['k1'] if isinstance(d['k1'],list) else []
        # 1m: price 1 and 5 min after
        def p1m(ts):
            for c in k1:
                if c[0]>=ts: return c[1]
            return None
        p1=p1m(t+M); p5=p1m(t+5*M)
        pe=px_at(k,t+5*M)  # realistic entry: first 15m open >=5min after
        if not (p0 and pe): continue
        bt0=px_before(b['k15'],t); bte=px_at(b['k15'],t+5*M)
        r={'tok':tok,'date':dt.datetime.fromtimestamp(t/1000,dt.timezone.utc).strftime('%Y-%m-%d %H:%M'),
           'pre24':p0/p_pre24-1,'jump5':(p5/p0-1) if p5 else None,'jump_entry':pe/p0-1}
        for h in (1,4,24,72):
            ph=px_at(k,t+5*M+h*H); bh=px_at(b['k15'],t+5*M+h*H)
            r[f'r{h}']=(ph/pe-1)-((bh/bte-1) if bh and bte else 0) if ph else None
        rows.append(r)
json.dump(rows,open(sys.argv[3],'w'))
def s(key):
    if not [r for r in rows if r.get(key) is not None]: return f"{key}: veri yok"
    v=[r[key] for r in rows if r.get(key) is not None]
    neg=sum(1 for x in v if x<0)
    return f"{key:10s} n={len(v):3d} ort={st.mean(v)*100:7.2f}% medyan={st.median(v)*100:7.2f}% düşen={neg}/{len(v)}"
for k in ('pre24','jump5','jump_entry','r1','r4','r24','r72'): print(s(k))
print()
for r in sorted(rows,key=lambda r:r['date'],reverse=True)[:60]:
    print(r['date'],r['tok'].ljust(7),' '.join(f"{k}={r[k]*100:6.1f}" if r[k] is not None else f"{k}=  NA " for k in ('pre24','jump5','r1','r24','r72')))
