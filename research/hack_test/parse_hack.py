import json,sys
h=json.load(open(sys.argv[1])); P=json.load(open(sys.argv[2]))
sym={}
for p in P:
    s=p.get('symbol')
    if s and s!='-':
        sym[str(p.get('id'))]=s.upper()
        if p.get('parentProtocol'): sym.setdefault(p['parentProtocol'],s.upper())
out=[];seen=set()
for x in h:
    s=sym.get(str(x.get('defillamaId'))) or sym.get(str(x.get('parentProtocolId')))
    if not s or x['date']<1577836800 or (x.get('amount') or 0)<1e6: continue
    k=(s,x['date'])
    if k in seen: continue
    seen.add(k)
    # tarih gün bazlı (00:00 UTC). Look-ahead olmasın diye giriş = ertesi gün 00:00 UTC (+5dk)
    out.append({'t':x['date']*1000+24*3600_000-5*60_000,'title':x['name'],'tokens':[s],'amount':x['amount']})
json.dump(out,open(sys.argv[3],'w')); print(len(out))
