"""News Opportunity Bot - canlı duyuru izleyici ve KAĞIT (demo) short kaydı.

GERÇEK EMİR YOK. Sadece Python 3 standart kütüphanesi + curl kullanır.
C modelinden tamamen ayrı: kendi veritabanı (data/news_bot.db), kendi log'u.

Strateji (delist ve monitoring testlerinden):
  - Binance "Will Delist" veya "Extend the Monitoring Tag" duyurusu gelir
  - Coinin USDT-M vadeli kontratı varsa, duyurudan en erken 5 dk sonra kağıt short açılır
  - %25 stop-loss, en fazla 72 saat tutulur; 4s ve 24s getirileri de kaydedilir

Çalıştırma: python3 live/watcher.py            (her 30 sn kontrol)
            python3 live/watcher.py --once     (tek tur, test için)
            python3 live/watcher.py --report   (kağıt işlem özeti)
"""
import json, os, re, sqlite3, subprocess, sys, time, hashlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB = os.path.join(ROOT, "data", "news_bot.db")
CMS = "https://www.binance.com/bapi/composite/v1/public/cms/article/list/query?type=1&catalogId={c}&pageNo=1&pageSize=20"
CATALOGS = {161: "delisting", 49: "latest_news"}
FAPI = os.environ.get("FAPI", "https://fapi.binance.com")
POLL_S = 30
ENTRY_DELAY_MS = 5 * 60_000
STOP = 0.25
HOLD_MS = 72 * 3600_000
MARKS = {"r4": 4 * 3600_000, "r24": 24 * 3600_000}
NOTIONAL = 100.0          # kağıt işlem büyüklüğü (USDT)
MAX_OPEN = 10             # aynı anda en fazla açık kağıt işlem
MAX_LATE_S = 30 * 60      # duyuruyu bundan geç gördüysek işlem açma
FEE = 0.001               # gidiş-dönüş komisyon + kayma varsayımı


def now_ms():
    return int(time.time() * 1000)


def log(*a):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), *a, flush=True)


def get_json(url):
    r = subprocess.run(["curl", "-sf", "-m", "20", url], capture_output=True)
    if r.returncode != 0 or not r.stdout:
        raise RuntimeError(f"istek başarısız: {url}")
    return json.loads(r.stdout)


def db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    con = sqlite3.connect(DB)
    con.executescript(open(os.path.join(ROOT, "db", "schema.sql")).read().replace("CREATE TABLE ", "CREATE TABLE IF NOT EXISTS "))
    con.executescript("""
    CREATE TABLE IF NOT EXISTS paper_trade (
      trade_id INTEGER PRIMARY KEY, event_id INTEGER, symbol TEXT, side TEXT,
      planned_entry_at INTEGER, entry_at INTEGER, entry_px REAL,
      exit_at INTEGER, exit_px REAL, exit_reason TEXT, pnl REAL,
      r4 REAL, r24 REAL, status TEXT);
    CREATE TABLE IF NOT EXISTS seen_article (article_id INTEGER PRIMARY KEY, seen_at INTEGER);
    """)
    return con


def parse(title):
    m = re.match(r"Binance Will Delist (.+?) on \d{4}-\d{2}-\d{2}", title)
    if m:
        return "delist", m.group(1)
    m = re.search(r"Extend the Monitoring Tag to (?:Include )?(.+?)(?:,? (?:and )?Remove| on \d{4})", title)
    if m:
        return "monitoring", m.group(1)
    return None, None


def tokens(s):
    return [x.strip() for x in re.split(r",|&| and ", s) if x.strip()]


_fut = {"t": 0, "syms": set()}


def futures_symbols():
    if now_ms() - _fut["t"] > 3600_000:
        info = get_json(f"{FAPI}/fapi/v1/exchangeInfo")
        _fut["syms"] = {s["symbol"] for s in info["symbols"] if s.get("status") == "TRADING"}
        _fut["t"] = now_ms()
    return _fut["syms"]


def price(sym):
    return float(get_json(f"{FAPI}/fapi/v1/ticker/price?symbol={sym}")["price"])


def poll_announcements(con, seed):
    for cat in CATALOGS:
        arts = get_json(CMS.format(c=cat))["data"]["catalogs"][0]["articles"]
        for a in arts:
            if con.execute("SELECT 1 FROM seen_article WHERE article_id=?", (a["id"],)).fetchone():
                continue
            ing = now_ms()
            con.execute("INSERT INTO seen_article VALUES (?,?)", (a["id"], ing))
            if seed:
                continue
            etype, toks = parse(a["title"])
            url = f"https://www.binance.com/en/support/announcement/{a['code']}"
            h = hashlib.sha256(a["title"].strip().lower().encode()).hexdigest()
            cur = con.execute(
                "INSERT INTO news_event (event_type,symbols,direction,first_published_at,first_source,first_url,"
                "last_updated_at,first_tradable_at,timestamp_confidence,classified_at,classifier_version) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (etype, json.dumps(tokens(toks) if toks else []), "SHORT" if etype else "NONE",
                 a["releaseDate"], "binance_cms", url, a["releaseDate"],
                 max(a["releaseDate"], ing) + 60_000, "high", ing, "regex-v1"))
            eid = cur.lastrowid
            con.execute(
                "INSERT INTO news_sighting (source,original_url,source_published_at,ingested_at,content_hash,raw_payload,event_id) "
                "VALUES (?,?,?,?,?,?,?)", ("binance_cms", url, a["releaseDate"], ing, h, json.dumps(a), eid))
            if not etype:
                continue
            gecikme = (ing - a["releaseDate"]) / 1000
            log(f"YENİ DUYURU ({gecikme:.0f} sn gecikme): {a['title'][:120]}")
            if gecikme > MAX_LATE_S:
                log(f"  Duyuru {gecikme/60:.0f} dk geç görüldü, işlem yok (sadece kayıt)")
                continue
            fut = futures_symbols()
            for t in tokens(toks):
                sym = t + "USDT"
                if sym not in fut:
                    log(f"  {sym}: vadeli kontrat yok, işlem yok (sadece kayıt)")
                    continue
                con.execute(
                    "INSERT INTO paper_trade (event_id,symbol,side,planned_entry_at,status) VALUES (?,?,?,?,?)",
                    (eid, sym, "SHORT", max(a["releaseDate"] + ENTRY_DELAY_MS, ing), "pending"))
                log(f"  {sym}: kağıt SHORT planlandı ({etype})")
    con.commit()


def manage_trades(con):
    n_open = con.execute("SELECT COUNT(*) FROM paper_trade WHERE status='open'").fetchone()[0]
    for tid, sym, planned, entry_at, epx, r4, r24, status in con.execute(
            "SELECT trade_id,symbol,planned_entry_at,entry_at,entry_px,r4,r24,status FROM paper_trade "
            "WHERE status IN ('pending','open')").fetchall():
        t = now_ms()
        if status == "pending":
            if t < planned:
                continue
            if n_open >= MAX_OPEN:
                con.execute("UPDATE paper_trade SET status='skipped',exit_reason='max_open' WHERE trade_id=?", (tid,))
                continue
            px = price(sym)
            con.execute("UPDATE paper_trade SET entry_at=?,entry_px=?,status='open' WHERE trade_id=?", (t, px, tid))
            n_open += 1
            log(f"KAĞIT SHORT AÇ {sym} @ {px} (~{NOTIONAL:.0f} USDT, stop +%{STOP*100:.0f})")
            continue
        px = price(sym)
        ret = 1 - px / epx
        for k, ms in MARKS.items():
            if (r4 if k == "r4" else r24) is None and t - entry_at >= ms:
                con.execute(f"UPDATE paper_trade SET {k}=? WHERE trade_id=?", (ret, tid))
        reason = "stop" if px >= epx * (1 + STOP) else ("time" if t - entry_at >= HOLD_MS else None)
        if reason:
            pnl = (ret - FEE) * NOTIONAL
            con.execute("UPDATE paper_trade SET exit_at=?,exit_px=?,exit_reason=?,pnl=?,status='closed' WHERE trade_id=?",
                        (t, px, reason, pnl, tid))
            log(f"KAĞIT SHORT KAPAT {sym} @ {px} ({reason}) getiri %{(ret-FEE)*100:.2f}  PnL {pnl:.2f} USDT")
    con.commit()


def report(con):
    rows = con.execute("SELECT symbol,status,entry_px,exit_px,exit_reason,pnl,r4,r24 FROM paper_trade ORDER BY trade_id").fetchall()
    if not rows:
        print("Henüz kağıt işlem yok.")
        return
    for r in rows:
        print(r)
    closed = [r[5] for r in rows if r[1] == "closed"]
    if closed:
        print(f"Kapanan: {len(closed)}  kazanan: {sum(1 for p in closed if p > 0)}  toplam PnL: {sum(closed):.2f} USDT")


def main():
    con = db()
    if "--report" in sys.argv:
        return report(con)
    seed = con.execute("SELECT COUNT(*) FROM seen_article").fetchone()[0] == 0
    if seed:
        log("İlk çalıştırma: mevcut duyurular 'görüldü' sayılıyor, sadece bundan sonrakiler işlenecek.")
    while True:
        try:
            poll_announcements(con, seed)
            seed = False
            manage_trades(con)
        except Exception as e:
            log("hata:", e)
        if "--once" in sys.argv:
            break
        time.sleep(POLL_S)


if __name__ == "__main__":
    main()
