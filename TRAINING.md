# Şema eğitimi • 0.4.0.dev3

Bu deneyde Bilge-embedding-1B, yerleşik araçların iki sınıflandırıcısı ve araç sıralaması sabit kaldı. Şemadaki bir alanı komut içinden seçen 4.126 parametreli katman yeniden eğitildi. Eski ağırlıklar Hugging Face üzerinde v0.4.0.dev2 etiketiyle korunur.

## Veri kapsamı

Eski 224 alan–komut çiftine 1.296 sentetik çift eklendi. 672 farklı komutta 101 farklı alan açıklaması var. Toplam 1.520 çiftin 1.096 tanesinde istenen değer metinde bulunuyor. Diğer 424 örnekte değer yok. Çiftler birden fazla sorgu kalıbını, değişen parametre sırasını, tırnaksız adları ve sayıları içeriyor. Gerçek kullanıcı kaydı yok.

JSONL sütunları field, query, start, end ve value. Konumlar Python karakter dizinidir. Başlangıç dahil, bitiş hariçtir. Eksik alanlar için iki konum da -1 ve değer null olur. Üretim sırasında eğitim ve test metinlerinin normalleştirilmiş birebir çakışmaları, yinelenen çiftler ve sınırlar denetlenir. Bunlar yakın anlamlı cümlelerin tümünü ayıklamaz.

## Karşılaştırma

Her iki ağırlık aynı Bilge vektörleri ve aynı dev3 ayrıştırıcısıyla ölçülür. Eski ağırlık sütunu yalnızca katman değişiminin etkisini gösterir. Test sırasında eşik seçilmez. Ham sütunlarda modelin seçtiği tek kesintisiz metin parçası kullanılır. İşlenmiş sütunlarda açık değer ve sözcük sınırı kontrolleri de uygulanır.

| Küme | Eski ham | Yeni ham | Eski işlenmiş | Yeni işlenmiş |
|---|---:|---:|---:|---:|
| Geliştirme, 25 komut | 45/60 | 53/60 | 48/60 | 57/60 |
| Ayrı test, 15 komut | 36/41 | 37/41 | 36/41 | 37/41 |

Ayrı testte metinde bulunan 26 değerin 22'si doğru çıkarıldı. Eski ağırlıklar 21'ini buldu. Olmayan 15 alan iki çalışmada da boş kaldı. Çok sözcüklü havayolu ve takım adı ile dolaylı malzeme ve hava koşulu ifadeleri kaçırıldı. Test küçüktür ve sentetiktir. Bir ek doğru cevap geniş ölçekte genelleme kanıtı değildir.

**Uçtan uca değerlendirme.** 140 örnekte 137 eşleşme, 94 çağrı isteğinde 91 tam çağrı, 25 eksik bilgi ve 21 konu dışı örnekte tam eşleşme görüldü. Yayınlanmış dev2 ile aynı sonuçtur. Ayrıntılar bench/README.md içinde. Eğitim dışı kurallar bir alanın diğerinden sayı kopyalamasını önler. Ayrıca önünde boşluk bulunan tam sözcüklerin yanlışlıkla elenmesi düzeltildi.

## Tekrarlama

Python 3.12 kullanın. Aşağıdaki komutlar yeni dosya adlarıyla kaynak klasöründe çalıştırılır. GitHub sürümünden bağımsız olarak yerel dev3 kodu gereklidir. Hugging Face hesabında temel modele erişim gerekir.

```sh
python -m pip install '.[server,test]'
python schema_data.py train-fields.jsonl
python train_schema.py train-fields.pt candidate.safetensors
hf download emrekayik/turna-router schema.safetensors --revision v0.4.0.dev2 --local-dir previous
python schema_compare.py development.pt previous/schema.safetensors candidate.safetensors development-report.jsonl development
python schema_compare.py final-fields.pt previous/schema.safetensors candidate.safetensors final-report.jsonl final
python -m unittest
```

Vektör önbelleklerini kümeler arasında paylaşmayın. Aynı sistem üzerinde aynı vektörlerle tekrar eğitim aynı ağırlık dosyasını üretti. Farklı cihaz ve bağımlılık sürümlerinde sayısal sonuçlar değişebilir.
