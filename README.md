# News Opportunity Bot

Haber bazlı fırsatları araştıran bağımsız bot. **Araştırma aşaması: gerçek emir yok.**

## Kurallar
- Ana C modelinden tamamen ayrı: ayrı veritabanı, sinyal, backtest, rapor, risk limitleri ve model eğitimi.
- Look-ahead yasağı: sınıflandırıcıya fiyat verisi asla girmez. Fiyat tepkisi ayrı tabloda, sınıflandırmadan sonra hesaplanır.
- Her haber için: ilk yayın zamanı, orijinal URL, son güncelleme, kopya durumu, ilk işlem yapılabilir zaman saklanır.
- Fiyat verisi: Binance USDⓈ-M vadeli.

## Yapı
- `db/schema.sql` — news_sighting / news_event / price_reaction tabloları
- `collectors/` — kaynak başına toplayıcılar
- `research/delist_test/` — ilk Binance delist olay testi (spot, BTC'ye göre)

## Geliştirme sırası
1. Haber toplama 2. Sınıflandırma 3. Geçmiş DB 4. Olay bazlı backtest 5. Sinyal motoru 6. Demo 7. İstatistiksel doğrulama 8. (Başarılıysa) küçük sermaye canlı

## Canlı izleyici (kağıt işlem, gerçek emir yok)

```
python3 live/watcher.py            # sürekli çalışır, her 30 sn kontrol
python3 live/watcher.py --report   # kağıt işlem özeti
```

Veritabanı: `data/news_bot.db` (C modelinden ayrı).
