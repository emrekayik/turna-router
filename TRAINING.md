# Turna 0.4.0.dev4 eğitimi

Bilge-embedding-1B sabit tutuldu. Bir açıklamaya karşılık gelen metin parçasını seçen 4.126 parametreli doğrusal katman 80 tur eğitildi. Yerleşik niyet ve sözcük sınıflandırıcılarının ağırlıkları değişmedi.

## Eğitim verisi

| Özellik | dev3 | dev4 |
|---|---:|---:|
| Alan–komut çifti | 1.520 | 10.000 |
| Farklı komut | 672 | 9.152 |
| Farklı alan açıklaması | 101 | 149 |
| Metinde değer var | 1.096 | 7.499 |
| Metinde değer yok | 424 | 2.511 |

149 açıklamanın 109'u hem değerli hem boş örneklerde yer alır. Diğer 40 açıklama sadece eksik alanları temsil eder. Bu 40 alanın değerlerini bulma becerisi bu veri ile doğrudan öğretilmez.

İlk 1.520 kayıt korundu. Sabit tohumla 40 konu grubunun her birinden 212 yeni örnek üretildi. Şablonlar alan sırası, tırnaklar, çok sözcüklü değerler ve eksik bilgiler açısından çeşitlendirildi. Veri sentetiktir. Aynı cümlede birden çok alan sorulabilir. Bazı değerler bağımsız eşleştirildiğinden gerçek dünyadaki ilişkiler veya mantıksal aralıklar garanti edilmez. Veri yalnızca metin parçası seçmek için tasarlandı.

JSONL alanları `field`, `query`, `start`, `end` ve `value`. Başlangıç dahil, bitiş hariç Python karakter dizinleri kullanılır. Değer yoksa iki dizin de -1 ve değer null olur. Denetim, yinelenen alan–komut çiftlerini, hatalı konumları ve değerlendirmeyle aynı komutları reddeder. Karşılaştırma Unicode NFC, casefold ve boşluk normalleştirmesi kullanır. Anlamca benzer kalıplar bulunabilir. Üç alan ölçümündeki açıklamalar eğitimden ayrıdır.

UTF-8 ve LF ile üretilen dosyanın SHA-256 özeti `34241b220cb07524a0d2a67e4a71faf914cae0c11ee5fba29b513091969ae895`.

## Şema ölçümü

Aynı Bilge vektörlerinde dev3 ve 10K katmanları karşılaştırıldı. Geliştirme kümesinde yeni ağırlığın payı %0, %25, %50, %75 ve %100 olacak şekilde beş seçenek değerlendirildi. Önce boş alanları en az yanlış dolduran, ardından en çok işlenmiş ve sonra en çok ham eşleşme sağlayan seçenek tercih edilir. Tam eşitlik durumunda yeni ağırlığa daha çok pay verilir. Nihai test ve ek test seçimde kullanılmaz.

Ham sonuç modelin bulduğu kesintisiz parçadır. İşlenmiş sonuçta sözcük sınırları ve açık değer kuralları da uygulanır. Başarı tam eşleşmeyle ölçülür. Tablodaki sayılar alan sayısıdır. Geliştirme kümesinde 25, nihai testte 15 ve ek testte 16 komut vardır.

| Küme | dev3 ham | 10K ham | dev3 işlenmiş | 10K işlenmiş |
|---|---:|---:|---:|---:|
| Geliştirme | 53/60 | 49/60 | 57/60 | 53/60 |
| Nihai test | 37/41 | 37/41 | 37/41 | 37/41 |
| Ek test | 37/48 | 37/48 | 41/48 | 42/48 |

Beş seçenek de geliştirme kümesinde işleme sonrası eksik alanları boş bıraktı. Yeni ağırlık payı sırasıyla %0, %25, %50, %75 ve %100 iken 57, 57, 56, 54 ve 53 doğru cevap alındı. İlk iki seçenek arasında ham başarı 53 ve 52 olduğu için dev3 varsayılan kaldı. Ek testteki tek fark küçük bir örneklemde görüldü. Genelleme kazancı gösterilmiş sayılmaz. Yeni katman pakette `turna_slots/schema10k.safetensors` dosyasındadır. `TURNA_SCHEMA=10k` ile kullanılabilir.

## Uçtan uca denemeler

10K etkinleştirildiğinde TurnaBench-TR sonuçları sırasıyla 80/80, 20/20, 20/20 ve 17/20 oldu. Toplam 137/140, dev3 ile aynı. Bu kümenin bir kısmı önceki geliştirmelerde kullanılmıştır. Yerleşik araçlarda deneysel güven bilgisi açıkken 64/64 regresyon örneği geçti. Bu ölçüm ayrı 35 niyet örneğindeki sınıflandırma başarısından farklı bir görevi ve veri kümesini kapsar.

## Deneysel niyet kalibrasyonu

Yedi niyetin her biri için sekiz komutla sıcaklık seçildi. 0,50 ile 10 arasında 0,05 adımlı aramada ortalama negatif log olabilirliği (NLL) en aza indiren sıcaklık 2,50 oldu. Sınıf başına beş ayrı komutla değerlendirildi. Bu 91 komutun eğitim ve mevcut testlerde birebir karşılığı yoktur.

| Ayrı 35 komutta ölçü | Önce | Sonra |
|---|---:|---:|
| Doğru niyet | 32/35 | 32/35 |
| NLL | 0,52095 | 0,32864 |
| Brier | 0,17333 | 0,17112 |
| ECE, 10 eşit aralık | 0,07901 | 0,12457 |

Üç hata ölçüsünde düşük değer tercih edilir. ECE kötüleşti. Küme küçük ve dengeli olduğu için gerçek kullanımda güvenilirlik çıkarımı sınırlıdır. Kalibrasyon isteğe bağlıdır. Yalnızca yerleşik niyet tahminini kapsar.

## Tekrarlama

Python 3.12 ve Bilge erişimi gerekir. Kaynak klasöründe çalıştırın. dev3 karşılaştırması için Git geçmişindeki yerel c90881f sürümü gerekir. Eğitim için bu eski dosya gerekli değildir.

```sh
python -m pip install '.[server,test]'
python schema_data.py train-fields.jsonl
python train_schema.py schema-cache candidate.safetensors
git show c90881f:turna_slots/schema.safetensors > previous.safetensors
python select_schema.py previous.safetensors candidate.safetensors development.pt selected.safetensors
python schema_compare.py development.pt previous.safetensors selected.safetensors development-report.jsonl development
python schema_compare.py final.pt previous.safetensors selected.safetensors final-report.jsonl final
python schema_compare.py challenge.pt previous.safetensors selected.safetensors challenge-report.jsonl challenge
python calibrate.py
python -m unittest
```

Eğitim 160 satırlık blokları önbelleğe alır ve kesintiden sonra aynı komutla kaldığı yerden devam eder. Bu çalışmada ilk 1.520 örneğin önceden çıkarılan Bilge vektörleri `--previous` ile yeniden kullanıldı. Önbellekleri farklı temel modeller veya değerlendirme kümeleri arasında paylaşmayın. Cihaz, paket sürümü ve toplu işleme göre küçük sayısal farklar oluşabilir.
