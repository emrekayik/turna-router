# Turna 0.3 · Bilge ile Türkçe araç çağrıları

[Bilge ile geliştirilmiştir](https://bilge.gov.tr/license) · [Kaynak kodu](https://github.com/emrekayik/turna-router) · [Model kartı](https://huggingface.co/emrekayik/turna-router)

Turna, Türkçe bir komuttan tek bir JSON çağrısı önerir. Yerleşik araçlar için [Bilge-embedding-1B](https://huggingface.co/BILGEM-AI/Bilge-embedding-1B) bir kez çalışır. İki küçük doğrusal sınıflandırıcı aynı gizli durumları paylaşır. Başka dil modeli veya uzak çıkarım servisi kullanılmaz.

## Kendi aracını kaydet

Agent için [turna-router 0.3.0](https://pypi.org/project/turna-router/0.3.0/) veya üzerini kurun.

```python
from turna import Agent

agent = Agent()

@agent.tool
def search_flights(origin: str, destination: str, date: str):
    """İki şehir arasında uçak bileti ve uçuş ara."""

result = agent.predict("Yarın İstanbul'dan Ankara'ya uçak bileti bul")
print(result)
```

`agent.predict()` fonksiyonu çalıştırmaz. `result["status"]` değeri `call` olduğunda ad ve parametreler `result["call"]` içinde bulunur. `clarify` yanıtındaki `missing` eksik zorunlu alanları gösterir. `agent.schemas()` kayıtlı JSON şemalarını döndürür. Örnekleri çalıştırmak için `python demo.py` kullanın.

- Açıklama için docstring veya `@agent.tool(description="...")` kullanın. Parametre tipleri str, int, float, bool, list[T], Literal ve birleşim tiplerini destekler. Varsayılanı bulunan parametreleri atlayabilirsiniz. Tip bilgileri Python tarafından çözümlendiği için yalnızca güvendiğiniz fonksiyonları kaydedin.
- Araç seçimi Bilge ile yapılır. Özel araçların parametre çıkarımı Türkçe kalıplara ve alan adlarına dayanır. Örnek alanlar origin, destination, date, city, days, recipient, message, time ve count. Bugün, yarın ve öbür gün Türkiye saatine göre çözümlenir. Testlerde `today=` ile bir datetime.date nesnesi verilebilir.
- Özel araçlar için varsayılan eşik 0,46. En az iki alan çıkarılıp şema doğrulanırsa ve rakiple fark en az 0,10 ise eşik 0,40 olur. `Agent(threshold=0.5)` bu esnekliği kapatır. Bu değerler küçük geliştirme örnekleri üzerinde ayarlandı.
- Tüm şemalar için `istek :: {"alan":"değer"}` biçimi de desteklenir. Serbest metinden yeni alanları öğrenme ve çoklu çağrı henüz desteklenmiyor.

## Hızlı başlangıç

Python 3.11–3.13 kullanın. [Bilge model sayfasında](https://huggingface.co/BILGEM-AI/Bilge-embedding-1B) erişim koşullarını kabul edin. İlk kullanımda Hugging Face üzerinden temel model indirilir. Turna yalnızca kendi sınıflandırma katmanlarını içerir. Bu bağımsız proje TÜBİTAK tarafından onaylanmış resmî bir ürün değildir.

```sh
python -m pip install turna-router==0.3.0
hf auth login
turna "Konya'da yarın hava nasıl?"
turna --stats "10 20 30 ortalamasını bul"
turna "Alarm kur"
```

Birden çok istek için yalnızca `turna` yazıp her satıra bir komut girin. Model bellekte kalır. Python içinde de aynı yönlendiriciyi tekrar kullanabilirsiniz.

```python
from turna import Router

router = Router()
print(router.route("Konya'da yarın hava nasıl?"))
```

Konya örneğinin çağrı alanı aşağıdaki biçimdedir.

```json
{"name":"get_weather","arguments":{"city":"Konya"}}
```

`call` doğrulanmış bir öneri, `clarify` eksik veya belirsiz bilgi, `no_call` çağrı yapılmaması anlamına gelir. Uygulama mesaj göndermez, alarm kurmaz veya hava hizmetine bağlanmaz. Yalnızca `--stats` ile ortalama ve medyanı yerelde hesaplar.

## Kurulum ve eğitim

Başka bir makinede Python 3.12 ve uv kullanın. Hugging Face hesabınızda model lisansını kabul edin. Resmî modelin özel Python kodu sabitlenen fe3d333f21dca7dc28d62bffc9d9a8660f2efd16 sürümünden yüklenir. Yerel kopya için TURNA_MODEL değişkenine klasör yolunu verin.

```sh
uv sync --python 3.12
uv run hf auth login
uv run python turna.py "Ankara'da hava nasıl?"
uv run python -m unittest
uv run python check.py
```

Eğitilmiş katmanlar `turna_slots/heads.safetensors` içinde gelir. Yeniden eğitim isteğe bağlıdır. Kaynak kodun bulunduğu dizinde `uv run python extract.py train.pt` ardından `uv run python train.py train.pt` kullanın. Eğitim mevcut katman dosyasının üzerine yazar.

## Mimari

- Bilge ağırlıkları sabit tutulur. 2.048 boyutlu token vektörlerinin ortalaması altı araç ve çağrı yapmama sınıfı arasında seçim yapmak için kullanılır.
- İkinci katman her token için şehir, saat, etiket, alıcı, mesaj, aritmetik ifade, sayı listesi veya alan dışı sınıfını tahmin eder. Parametreler orijinal metindeki karakter konumlarından çıkarılır. Tırnaklar, Türkçe ekler, olumsuzluk ve sayı biçimleri için yardımcı kurallar uygulanır. JSON Schema son kontrolü yapar.
- 252 sentetik eğitim komutu ve 1.841 token ile toplam 30.735 parametre eğitildi. Eğitim verisi dataset.py içinde yeniden üretilebilir.
- Yerleşik araçlar get_weather, set_alarm, send_message, calculate, mean ve median. Tek istek en fazla 256 token olabilir. İstatistik araçlarında boşlukla ayrılmış tam sayılar kullanın.
- Özel araçlar için `--tools katalog.json` ile function şemaları dizisi verilebilir. Bilge açıklamaları ve komutu karşılaştırır. Kalıpların kapsamadığı alanlarda parametreler `hava :: {"city":"Van"}` biçiminde sağlanır. Yerleşik araç puanları softmax, özel araç puanları kosinüs benzerliğidir. Puanlar kalibre edilmemiştir.

## Ölçüm · 13 Aralık 2026

| Küme | Araç ve tüm alanlar doğru | Eksik bilgi veya çağrı yok | Toplam |
|---|---:|---:|---:|
| cases.jsonl · geliştirme | 9/9 | 7/7 | 16/16 |
| unseen.jsonl · doğrulama | 24/24 | 8/8 | 32/32 |
| final.jsonl · son test | 12/12 | 4/4 | 16/16 |

Doğrulamada ilk sonuç 31/32 idi. Tırnak içindeki alarm etiketi kaçırıldığı için ayrıştırıcıya bir kural eklendi. Son test bu değişiklikten sonra hazırlandı. Doğrulama ve son test komutlarının eğitimle birebir çakışmadığı kontrol edilir. Örnekler küçük ve benzer kalıplar içeriyor. Sonuçlar gerçek kullanıcı trafiğinde beklenen doğruluğu göstermez. Çoklu istekler, örtük tarihler, yazım hataları ve karmaşık olumsuzluklar ayrıca değerlendirilmelidir.
