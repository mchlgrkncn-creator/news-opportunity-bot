import json,re,sys,glob
seen=set();out=[]
for f in glob.glob(sys.argv[1]+'/*.json'):
    try: arts=json.load(open(f))['data']['catalogs'][0]['articles']
    except Exception: continue
    for a in arts:
        t=a['title']
        m=re.search(r'Extend the Monitoring Tag to (?:Include )?(.+?)(?:,? (?:and )?Remove| on \d{4})',t)
        if not m or a['id'] in seen: continue
        seen.add(a['id'])
        toks=[x.strip() for x in re.split(r',|&| and ',m.group(1)) if x.strip()]
        out.append({'t':a['releaseDate'],'title':t,'tokens':toks})
json.dump(out,open(sys.argv[2],'w')); print(len(out),sum(len(o['tokens']) for o in out))
