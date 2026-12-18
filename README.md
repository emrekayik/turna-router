# Turna 0.6.1 · Bilge ile Türkçe araç çağrıları

[Bilge ile geliştirilmiştir](https://bilge.gov.tr/license) · [Kaynak kodu](https://github.com/emrekayik/turna-router) · [Model kartı](https://huggingface.co/emrekayik/turna-router)

Turna, Türkçe komutlardan tekil çağrılar ve çok adımlı planlar üretir. Her yerleşik alt komut için [Bilge-embedding-1B](https://huggingface.co/BILGEM-AI/Bilge-embedding-1B) bir kez çalışır. İki küçük doğrusal sınıflandırıcı aynı gizli durumları paylaşır. Başka dil modeli veya uzak çıkarım servisi kullanılmaz.

## Kullanıcı bilgilendirmesi

Turna’da bir yapay zekâ modeliyle etkileşirsiniz. Yanıtları insan hazırlamaz. Öneriler yanlış, eksik, güncelliğini yitirmiş veya taraflı olabilir. Siyasi ve tarihî konulardaki çıktılar kesin olgu tespiti sayılmaz. Öneriler profesyonel veya uzman tavsiyesi yerine geçmez. Araçları ve parametreleri işlemden önce doğrulayın.

Yalnızca işlemeye yetkili olduğunuz verileri girin. Hukuka aykırı, aldatıcı, zararlı veya ayrımcı kullanım, hak ihlali ve model korumalarını aşma yasaktır. Bilge adını veya logosunu kendi markanız olarak kullanmayın. TÜBİTAK veya TÜBİTAK BİLGEM desteği ya da onayı izlenimi vermeyin.

[Bilge lisansı ve marka politikası](https://bilge.gov.tr/license) · [Türkçe kullanım şartları](https://www.bilge.gov.tr/kullanici-bilgilendirme-ve-sorumluluk-metni/) · [Turna kullanım kuralları](https://github.com/emrekayik/turna-router/blob/v0.6.1/turna_slots/ACCEPTABLE_USE.md) · [Gizlilik](https://github.com/emrekayik/turna-router/blob/v0.6.1/turna_slots/PRIVACY.md) · [Güvenlik](https://github.com/emrekayik/turna-router/blob/v0.6.1/SECURITY.md)

Bilge-embedding-1B, `bilge-community-1.0` kapsamında ayrıca edinilir. Paketteki [özgün model belgeleri](https://github.com/emrekayik/turna-router/tree/v0.6.1/turna_slots/third_party/bilge) bu modele aittir. [Turna bildirimi](https://github.com/emrekayik/turna-router/blob/v0.6.1/turna_slots/NOTICE) ayrı görev katmanlarını açıklar. Turna için bu sürümle ayrı bir açık kaynak lisansı verilmemiştir.

### Entegrasyonlar

İlk etkileşimden önce kullanıcıya bilgilendirmeyi, kullanım kısıtlarını ve bağlantıları gösterin. Kendi uygulamanızda yetkilendirme, insan denetimi ve ihlal önleme tedbirlerini uygulayın. Turna yalnızca çağrı önerir. Şema kontrolü, işlemin hukuka uygunluğunu veya yetkiyi doğrulamaz.

- `turna notice` model yüklemeden metinleri gösterir. CLI bildirimlerini stderr üzerinden iletir.
- Python'da `from turna import usage_notice` ile `usage_notice()` çağrısını kullanın.
- HTTP'de `GET /notice` JSON döndürür. Tahmin yanıtındaki Link başlığı bu adrese yönlendirir.
- MCP başlangıç talimatlarında ve `turna_catalog` yanıtının `notice` alanında aynı bilgi yer alır.

### 0.6.1 sürüm uyumluluğu

`TURNA_REVISION` yalnızca `fe3d333f21dca7dc28d62bffc9d9a8660f2efd16` olabilir veya tanımsız bırakılabilir. `TURNA_MODEL` için resmî model kimliği veya bu sürümün yerel dizinini kullanın. Yerel dizinin 11 dosyası yüklemeden önce SHA-256 ile karşılaştırılır. İlk açılışta bu işlem ek süre alır. Dizin içindeki diğer dosyaları denetlemez. Yalnızca güvendiğiniz kaynakları kullanın. Farklı sürümle oluşturduğunuz vektörleri yeniden üretin.

## Sürümler

[0.6.1](https://pypi.org/project/turna-router/0.6.1/) sürümünü kurmak için aşağıdaki komutu kullanın.

```sh
python -m pip install 'turna-router[server]==0.6.1'
```

Şema katmanı için 10.000 sentetik alan–komut çiftiyle yeni bir aday eğitildi. [Eğitim verileri ve karşılaştırma](TRAINING.md) ayrı testin sonuçlarını ve sınırlamalarını açıklar.

Varsayılan şema katmanı dev3 ile aynıdır. 10.000 çiftle eğitilen adayı kullanmak için uygulamayı başlatırken `TURNA_SCHEMA=10k` ayarlayın. Bu seçenek açıklamalı özel alanları etkiler. Örneğin kaynak dizininde `TURNA_SCHEMA=10k python demo_schema.py` çalıştırabilirsiniz. Model yüklenince seçim sabit kalır.

## Otomatik planlama

Playground içinde **İşlem planı** seçin. Koşul örneğini çalıştırın. **Yağmur var** veya **Yağmur yok** seçtikten sonra planı tekrar oluşturun. Sonuçlar simülasyondur. Turna hava servisine bağlanmaz, bildirim göndermez ve araçları çalıştırmaz.

```python
from turna import Router

router = Router()
plan = router.autoplan(
    "İstanbul'daki hava durumunu öğren, yağmur yağacaksa saat 08.00'e şemsiye hatırlatıcısı kur"
)
print(plan.describe())  # s1 hazır, s2 bekliyor
print(plan.ready({"s1": {"rain": True}}))   # set_reminder
print(plan.ready({"s1": {"rain": False}}))  # []

stats = router.autoplan("İzmir için sıcaklıkları getir, sonra ortalamasını hesapla")
print(stats.ready({"s1": {"temperatures": [12, 15, 18]}}))
```

- Her planda 2–8 adım desteklenir. “Sonra” ve “ardından” bir önceki adımın tamamlanmasını gerektirir. Noktalı virgül, satır sonu ve “ve ayrıca” bağımsız adımları ayırır. Metin içindeki ayraçları çift tırnak içine alın.
- Bilge her alt komutu sınıflandırır. Türkçe kalıplar saatli hatırlatıcıları alarm niyetine dönüştürür ve sonuçtan `set_reminder(time, message)` üretir. Bu öneri yalnızca planlama modunda vardır.
- Otomatik bağlantılar hemen önceki adıma bakar. Yerleşik `get_weather` sonucunda yağmur için mantıksal `rain`, ortalama ve medyan için sayısal `temperatures` listesi beklenir. Hatalı veya eksik yollar reddedilir. Koşul sağlanmadığında o adım ve ona bağlı adımlar atlanır.
- Özel araçlar için `demo_plan.py` içindeki agent ile `agent.autoplan("İzmir için sıcaklıkları getir sonra ortalamasını bul", outputs={"readings": {"values": ("temperatures",)}})` kullanılabilir. `outputs` kaynak aracın sonuç yollarını tanımlar. Özel koşullar için kaynak alanı `rain` olarak tanımlayın.
- HTTP üzerinden `POST /plan` yalnızca yerleşik planlama kataloğunu kullanır. JSON içinde `query` ve isteğe bağlı `results` gönderin. Örnek sonuç `{"s1":{"rain":false}}`. Her istekte plan yeniden oluşturulur. Gerçek uygulamalarda aynı plan nesnesini saklayın, her turda tamamlanmış tüm adımların sonuçlarını verin ve yalnızca `ready()` önerilerini kontrol ettikten sonra kullanın.
- Genel amaçlı koşul dili yoktur. Tanınmayan ifadeler yanlış sınıflandırılabilir. Belirsiz veya eksik adımlar `ValueError` veya HTTP 400 döndürebilir. Otomatik işlem öncesi insan onayı ve uygulama tarafında yetki denetimi kullanın.

### Planlama ölçümü

`python bench_flow.py` ile yerel Bilge üzerinde 20/20 sentetik geliştirme örneği geçti. Altı yağmur koşulunun iki sonucu, dört liste aktarımı, dört sıralı veya bağımsız çağrı ve altı ret örneği denendi. Bu küçük küme gerçek kullanıcı başarısını ölçmez. Ayrıca `python check.py` ile 64/64 yerleşik araç örneği ve `python -m unittest` ile 55/55 test geçti.

## Konuşma modu

`python demo_dialog.py` üç turda bir uçuş arama önerisi hazırlar. Kullanıcı başına ayrı bir oturum açın.

```python
from demo_dialog import agent

session = agent.session()
print(session.send("Uçak bileti bul")["question"])  # Nereden?
print(session.send("İstanbul'dan İzmir'e")["question"])  # Hangi tarih?
print(session.send("yarın")["call"])
session.reset()
```

Yerleşik araçlar için `from turna import Router` ve `session = Router().session()` kullanın. Bilge ilk aracı seçer. Sınırlı Türkçe kalıplar kısa yanıtları çözer. Tamamlanmış öneri JSON Schema ile doğrulanır. Tarihler varsayılan olarak İstanbul saat diliminde hesaplanır. Bir alanı doğrudan tamamlamak veya düzeltmek için bekleyen oturumda `session.fill(destination="Van")` kullanın. Birden fazla sözcük içeren serbest metinleri çift tırnak içine alın.

Oturum tek bir eksik öneriyi tutar. Yeni bağımsız komut önceki isteğin yerini alır. “İptal” ve “vazgeçtim” bağlamı siler. Tamamlanan çağrılar otomatik tekrarlanmaz. Yerleşik hava sorgusundan sonra “İstanbul için de bak” desteklenir. Yerleşik hava şemasında tarih alanı bulunmadığı için “Peki yarın?” bir açıklama döndürür. Tek sözcüklü yanıtlar şehir veya kişi adı olarak yorumlanabilir. Önerileri çalıştırmadan önce doğrulayın.

Playground içinde **Konuşma modu** seçeneğini açın. Her turda tek komut yazın. **Yeni konuşma** ile ekran geçmişini sıfırlayın. HTTP için `POST /dialog` çağrısına `{"turns":["Alarm kur","sabah yedi buçuk"]}` gönderin. Özel şema için aynı nesneye `tools` ekleyin. Sunucu istekler arasında kullanıcı geçmişi tutmaz. Her istekte 1–8 kullanıcı mesajını yeniden işler ve sırayla `results` dizisine yazar. Son öneri dizinin son elemanıdır. Önceki önerileri yeniden çalıştırmayın. `/predict` ve `/v1/chat/completions` önceki tek istek davranışını korur.

## Yerel deneme ekranı ve HTTP API

Kaynak dizininde Python 3.12 ile aşağıdaki komutları çalıştırın. Bilge erişimi için aşağıdaki model koşullarını gözden geçirin. Model zaten indirilmişse TURNA_MODEL değişkenini model klasörüne ayarlayın.

```sh
python -m pip install '.[server]'
hf auth login
turna playground
```

Tarayıcıda [Turna](http://127.0.0.1:8741/) adresini açın. Yerleşik altı araçtan birini deneyin veya **Özel şema** seçerek araçları JSON biçiminde değiştirin. `turna serve --port 8741` aynı arayüzü ve HTTP API’yi sunar. Yerelde doğrulama anahtarı yoktur. Bu sunucuyu internete açmayın. Çalışan süreçte ilk komut modeli yükler. Sonraki kataloglar aynı modeli kullanır.

```sh
curl http://127.0.0.1:8741/predict -H 'Content-Type: application/json' \
  -d '{"query":"İzmir için hava durumu; 25 * 4 hesapla"}'
```

OpenAI Python istemcisi için `python -m pip install openai` kullanın. Örnek yalnızca bu bilgisayara bağlanır.

```python
from openai import OpenAI

api = OpenAI(base_url="http://127.0.0.1:8741/v1", api_key="local")
response = api.chat.completions.create(
    model="turna-router",
    messages=[{"role": "user", "content": "Yarın İstanbul'dan Ankara'ya uçak bileti bul"}],
    tools=[{"type": "function", "function": {
        "name": "search_flights",
        "description": "İki şehir arasında uçak bileti ve uçuş ara.",
        "parameters": {
            "type": "object",
            "properties": {k: {"type": "string"} for k in ("origin", "destination", "date")},
            "required": ["origin", "destination", "date"]
        }
    }}]
)
print(response.choices[0].message)
```

Uyumluluk `GET /v1/models` ve `POST /v1/chat/completions` ile sınırlıdır. Son kullanıcı mesajının düz metni işlenir. Akış, sohbet üretimi, zorunlu araç seçimi ve araç sonuçlarını yürütme yoktur. En fazla 32 araç, araç başına 16 alan ve istekte 8 bağımsız komut desteklenir. Yalnızca basit nesne şemaları kullanın. Komutlardan biri eksikse Chat Completions kısmi çalıştırmayı önlemek için tool_calls alanı döndürmez. Ayrıntılı tanı için /predict kullanın.

## MCP sunucusu

MCP istemcinize aşağıdaki stdio ayarını ekleyin. Gerekirse `turna` yerine kurulu sanal ortamdaki tam komut yolunu verin. Çevrimdışı kullanımda istemciye TURNA_MODEL ve HF_HUB_OFFLINE ortam değişkenlerini de geçirin.

```json
{"mcpServers":{"turna":{"command":"turna","args":["mcp"]}}}
```

`turna_catalog` yerleşik şemaları döndürür. `turna_predict` için `query` ve isteğe bağlı `tools` gönderin. Her iki sunucu yalnızca öneri döndürür. HTTP sunucusu açıkken ikinci terminalde `python -m pip install '.[server,test]'` ve `python verify_clients.py` ile gerçek istemci bağlantılarını sınayabilirsiniz.

## Geliştirme sürümünü dene

Kaynak dizininde `python -m pip install .` ile kurun. Yerel ağırlıklar için TURNA_MODEL değişkenini ayarlayın. Temel model ayrı indirilir.

```python
from typing import Annotated
from turna import Agent

agent = Agent()

@agent.tool
def reserve_table(x: Annotated[str, "restoran"],
                  y: Annotated[int, "misafir sayısı", {"aliases":["kişilik"]}]):
    """Restoranda masa rezervasyonu yap."""

print(agent.predict('Masa rezervasyonu yap, restoran "Lale", misafir sayısı 5'))
```

Kısa alan açıklamaları kullanın. Önce bilinen Türkçe kalıplar uygulanır. Kalan açıklamalı string, integer ve number alanları için Bilge alan açıklamasıyla komutu birlikte işler. 4.126 parametreli ek katman her tokenın aranan alana ait olup olmadığını tahmin eder. Açık etiket, sayı ve tırnak kuralları tahmini destekler. Özel fonksiyonlar çalıştırılmaz. Model çıktısını otomatik çalıştırmadan önce kullanıcı niyetini doğrulayın.

- `agent.predict_many(["komut 1", "komut 2"])` sonuçları sırayla döndürür. Tek metinde noktalı virgül, satır sonu veya “ve ayrıca” ile ayrılmış komutlar kabul edilir. Bu işlem paralel yürütme veya çağrılar arası veri aktarımı sağlamaz.
- `Agent.from_mcp(listing)` bir MCP tools/list yanıtının araçlarını içe aktarır. Güvenilir şemalar kullanın. Bu bir ağ istemcisi değildir.
- `agent.tool_calls(queries)` tüm komutlar çözümlenirse Chat Completions tool_calls biçiminde liste üretir. Eksik veya belirsiz bir istek varsa ValueError verir. HTTP sunucusu başlatmaz.
- `demo_aliases.py` Türkçe sayı sözcükleri ve değer sonrasındaki birimleri tanımlamayı gösterir. `akşam sekiz buçuk` gibi sınırlı saat kalıpları desteklenir.

### Bir aracın sonucunu sonraki adıma bağlama

`python demo_plan.py` komutuyla örneği çalıştırın. Bilge ilk isteği yorumlar. Sonraki araç ve veri yolu uygulama tarafından açıkça belirtilir.

```python
from demo_plan import agent
from turna_plan import Result

plan = agent.plan("İzmir için günlük sıcaklıkları getir", step="forecast")
plan.add("avg", "average", {"values": Result("forecast", ("temperatures",))})
print(plan.ready())
# Uygulamanın döndürdüğü örnek veri
print(plan.ready({"forecast": {"temperatures": [16, 19, 22]}}))
```

Her `ready` çağrısında tamamlanmış tüm adımların sonuçlarını verin. Hazır öneriler otomatik çalıştırılmaz. Yol verilmezse sonucun tamamı aktarılır. Yol elemanları nesne anahtarı veya sıfırdan başlayan liste indisi olabilir. Her bağlantı bir parametrenin tamamını doldurur. Yalnız önceki adımlara bağlanılabilir. İlk komut belirsizse, bir yol geçersizse ya da değer şemaya uymazsa `ValueError` döner. İlk adımı elle kurmak için `agent.plan().add("forecast", "readings", {"city": "İzmir"})` kullanılabilir.

### Deneysel niyet güveni

`Router(calibrate=True).route("İzmir hava durumu")` yerleşik sınıflandırıcı çalıştığında `intent.name` ve `intent.confidence` alanlarını ekler. Bu değer yalnızca en olası niyet içindir. Parametre doğruluğunu ölçmez. Ham aday puanları, eşikler ve araç seçimi değişmez. Özel araçlar bu seçeneği desteklemez. Küçük testte ölçüler farklı yönlerde değiştiği için varsayılan olarak kapalıdır.

### İlk şema katmanının ölçümü (dev1)

```sh
python demo_schema.py
python check_transfer.py
python demo_aliases.py
python schema_eval.py schema-eval.pt
```

Güncel eğitim için `python train_schema.py schema-cache candidate.safetensors` çalıştırın. Veri üretimi ve ağırlık seçimi [eğitim kılavuzunda](TRAINING.md) açıklanır. Aşağıdaki tablo dev1 dönemine aittir.

| Deneme | Sonuç | Yorum |
|---|---:|---|
| Alan çıkarımı, geliştirme | 22/24 | 16/18 mevcut değer, 6/6 bulunmayan değer |
| Üç yeni araç, geliştirme | 9/9 | Sayı kuralı eklenmeden önce 8/9 |
| Ayrılmış ifadeler | 6/8 | 3/5 tam çağrı ve 3/3 eksik veya konu dışı istek |
| Elle tanımlanan eş anlamlılarla tekrar | 2/2 | Hatalı iki örneğe özel ek bilgi kullanıldı |

Ayrılmış kümede “6 kişilik” ile “RAM” ve “diskli” ifadeleri yalnızca kısa alan açıklamalarıyla çözülemedi. Bu küçük denemeler genel zero-shot başarımı göstermez.

Yeni kurallar ve 140 istek için [TurnaBench-TR ölçümlerini](bench/README.md) inceleyin.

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
- Tüm şemalar için `istek :: {"alan":"değer"}` biçimi de desteklenir. Bağımsız çoklu komutlar için predict_many kullanın.

## Hızlı başlangıç

Python 3.11–3.13 kullanın. [Bilge model sayfasında](https://huggingface.co/BILGEM-AI/Bilge-embedding-1B) erişim koşullarını kabul edin. İlk kullanımda Hugging Face üzerinden temel model indirilir. Turna yalnızca kendi sınıflandırma katmanlarını içerir. Bu bağımsız proje TÜBİTAK tarafından onaylanmış resmî bir ürün değildir.

```sh
python -m pip install .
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
