-- News Opportunity Bot: C modelinden ayrı veritabanı
CREATE TABLE news_sighting (
  sighting_id        INTEGER PRIMARY KEY,
  source             TEXT NOT NULL,          -- binance_ws, defillama, whale_alert, ...
  original_url       TEXT,
  source_published_at INTEGER,               -- kaynağın beyan ettiği yayın zamanı (UTC ms)
  ingested_at        INTEGER NOT NULL,       -- sistemimizin ilk gördüğü an (UTC ms)
  source_updated_at  INTEGER,
  content_hash       TEXT NOT NULL,
  raw_payload        TEXT NOT NULL,
  event_id           INTEGER REFERENCES news_event(event_id)
);
CREATE TABLE news_event (
  event_id             INTEGER PRIMARY KEY,
  event_type           TEXT,                 -- delist, monitoring, unlock, hack, etf_flow, exchange_transfer
  symbols              TEXT,                 -- JSON listesi
  direction            TEXT,                 -- LONG / SHORT / NONE
  importance           REAL,
  confidence           REAL,
  first_published_at   INTEGER NOT NULL,
  first_source         TEXT,
  first_url            TEXT,
  last_updated_at      INTEGER,
  duplicate_count      INTEGER DEFAULT 1,
  is_duplicate_of      INTEGER REFERENCES news_event(event_id),
  first_tradable_at    INTEGER,
  timestamp_confidence TEXT,                 -- high / medium / low
  classified_at        INTEGER,
  classifier_version   TEXT
);
-- Fiyat tepkisi: sınıflandırmadan SONRA, ayrı tabloda
CREATE TABLE price_reaction (
  event_id   INTEGER REFERENCES news_event(event_id),
  symbol     TEXT,
  market     TEXT,                           -- usdm_futures
  window     TEXT,                           -- -24h, +5m, +1h, +4h, +24h, +72h
  ret        REAL,
  ret_vs_btc REAL,
  PRIMARY KEY (event_id, symbol, market, window)
);
