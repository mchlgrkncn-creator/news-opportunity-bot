import json,re,sys,glob
out=[]
for f in sorted(glob.glob(sys.argv[1]+'/p*.json')):
    for a in json.load(open(f))['data']['catalogs'][0]['articles']:
        t=a['title']
        m=re.match(r'Binance Will Delist (.+?) on (\d{4}-\d{2}-\d{2})',t)
        if m:
            toks=[x.strip() for x in re.split(r',| and ',m.group(1)) if x.strip()]
            out.append({'t':a['releaseDate'],'title':t,'tokens':toks})
json.dump(out,open(sys.argv[2],'w'))
print(len(out))
for o in out[:5]+out[-3:]: print(o)
