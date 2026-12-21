import json,sys,statistics as st
ev=json.load(open(sys.argv[1])); kd=sys.argv[2]; M=60_000; H=3600_000
for d in (0,1,2,5):
  res=[]
  for i,e in enumerate(ev):
    for tok in e['tokens']:
      try: k=json.load(open(f"{kd}/{i}_{tok}.json"))
      except: continue
      k1=k['k1']; k15=k['k15']; t=e['t']
      if not k1 or not k15: continue
      c=[x for x in k1 if x[0]>=t+d*M]
      if not c: continue
      pe=c[0][1]
      x4=[x for x in k15 if x[0]>=t+4*H]
      if not x4: continue
      res.append(1-x4[0][1]/pe-0.001)
  print(f"giriş +{d}dk -> 4s short n={len(res)} ort={st.mean(res)*100:.2f}% medyan={st.median(res)*100:.2f}% kazanan={sum(r>0 for r in res)}/{len(res)}")
