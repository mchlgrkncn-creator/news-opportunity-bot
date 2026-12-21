import json,re,sys,glob
out={'futures':[],'spot':[]};seen=set()
for f in glob.glob(sys.argv[1]+'/p*.json'):
    for a in json.load(open(f))['data']['catalogs'][0]['articles']:
        t=a['title']
        if a['id'] in seen or 'TradFi' in t: continue
        seen.add(a['id'])
        m=re.match(r'Binance Futures Will Launch USDⓈ-Margined (.+?) Perpetual Contracts?',t)
        if m:
            toks=[re.sub(r'USDT$','',x.strip()) for x in re.split(r',| and ',m.group(1)) if x.strip().endswith('USDT')]
            toks=[x for x in toks if not x.startswith('1000')]
            if toks: out['futures'].append({'t':a['releaseDate'],'title':t,'tokens':toks})
        m=re.match(r'Binance Will List (.+?)(?: \(([A-Z0-9]+)\))',t)
        if m: out['spot'].append({'t':a['releaseDate'],'title':t,'tokens':[m.group(2)]})
for k,v in out.items(): json.dump(v,open(f"{sys.argv[2]}_{k}.json",'w')); print(k,len(v))
