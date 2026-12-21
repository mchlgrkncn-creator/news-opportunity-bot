import json,sys,statistics as st
ev=json.load(open(sys.argv[1])); kd=sys.argv[2]; H=3600_000; M=60_000
fee=0.001  # gidiş-dönüş komisyon+kayma varsayımı %0.1
for SL in (0.10,0.15,0.25,None):
  for hold in (4,24,72):
    res=[]
    for i,e in enumerate(ev):
        for tok in e['tokens']:
            try: k=json.load(open(f"{kd}/{i}_{tok}.json"))['k15']
            except: continue
            if not k: continue
            t=e['t']; c=[x for x in k if x[0]>=t+5*M]
            if not c: continue
            pe=c[0][1]; r=None
            for x in c:
                if x[0]>=t+5*M+hold*H: r=1-x[1]/pe; break
                if SL and x[2]>=pe*(1+SL): r=-SL; break
            if r is None: continue
            res.append(r-fee)
    if not res: print(f"stop={SL} tut={hold}s veri yok"); continue
    w=sum(1 for r in res if r>0)
    print(f"stop={SL} tut={hold}s n={len(res)} ort={st.mean(res)*100:.2f}% medyan={st.median(res)*100:.2f}% kazanan={w}/{len(res)} toplam={sum(res)*100:.0f}%")
