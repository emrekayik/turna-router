# TurnaBench-TR · Pilot ölçüm

13 Aralık 2026 tarihinde yerel Apple GPU, Bilge-embedding-1B ve Turna 0.4.0.dev2 ile ölçüldü. 140 sentetik istekte hangi aracın ve hangi parametrelerin seçildiği kontrol edildi. Dış servis çağrılmadı.

| Küme | Tam çağrı | Eksik bilgi | Konu dışı | Toplam |
|---|---:|---:|---:|---:|
| test · 6 araç, geliştirme | 60/60 | 12/12 | 8/8 | 80/80 |
| holdout · 5 farklı araç, regresyon | 10/10 | 5/5 | 5/5 | 20/20 |
| free · serbest anlatım, geliştirme | 12/12 | 4/4 | 4/4 | 20/20 |
| transfer · sonradan yazılmış yeni cümleler | 9/12 | 4/4 | 4/4 | 17/20 |
| Toplam | 91/94 | 25/25 | 21/21 | 137/140 |

**Yorum.** İlk 80 istekte başlangıç sonucu 40/80 idi. Serbest anlatım kümesinde ilk sonuç 13/20 idi. Bu iki küme Türkçe kuralları iyileştirmek için kullanıldı. holdout ayrı araçlardan oluşsa da gerilemeleri düzeltirken sonuçları görüldü. transfer kümesi aynı altı araçta farklı ifadeleri sınar. Sonuçları kural ayarına dahil edilmedi. Tekrarlanan kalıplar ve küçük örnek sayısı nedeniyle toplam oran gerçek kullanıcı başarısı veya evrensel zero-shot doğruluğu olarak yorumlanamaz. Değişiklikler ayrıştırıcı kurallarındadır. Bilge veya sınıflandırıcı ağırlıkları değiştirilmedi.

## Başarısız örnekler

- Pusula grubuna ayrılan azami bilet bütçesi
- Yankı konseri için belirtilen 750 TL bütçe
- Bilim dergisinin 22. sayısı

Üçünde de doğrulanmış çağrı yerine `clarify` döndü. Ayrıntılar için transfer.jsonl ile aynı sıradaki sonuçları inceleyin.

## Tekrarlama

Kaynak dizininde çalıştırın. İlk argüman çıktı dosyasıdır. Mevcut dosyayı değiştirir. Her kayıtta beklenen değer, üretilen yanıt, geçme durumu ve yaklaşık milisaniye bulunur. Donanım ve modelin ilk yüklenmesi süreleri etkiler.

```sh
python benchmark.py report-test.jsonl test
python benchmark.py report-holdout.jsonl holdout
python benchmark.py report-free.jsonl free
python benchmark.py report-transfer.jsonl transfer
```

Araç adı ve bütün parametreler eşleşirse çağrı doğru sayılır. Eksik istekte doğru araç ve clarify, konu dışı istekte no_call beklenir. test.jsonl ve holdout.jsonl şablonları generate.py ve holdout.py dosyalarındadır. Diğer iki küme elle yazılmıştır.
