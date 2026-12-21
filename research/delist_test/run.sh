#!/usr/bin/env bash
# Delist testini yerelde çalıştırır (Python 3, ek paket gerekmez). Kullanım: bash research/delist_test/run.sh
set -e
D=$(cd "$(dirname "$0")" && pwd); W=${W:-$D/../../data/delist}; mkdir -p "$W/pages"
for p in $(seq 1 10); do curl -s "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId=161&pageNo=$p&pageSize=50" -o "$W/pages/p$p.json"; done
python3 "$D/parse.py" "$W/pages" "$W/events.json"
python3 "$D/fetch_fut.py" "$W/events.json" "$W/klf"
python3 "$D/analyze_fut.py" "$W/events.json" "$W/klf" "$W/rows_fut.json" | head -8
python3 "$D/sl.py" "$W/events.json" "$W/klf"
