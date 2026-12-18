# Turna kullanım kuralları

[Bilge ile geliştirilmiştir](https://bilge.gov.tr/license). Bilge-embedding-1B için
[lisans ve marka politikası](https://www.bilge.gov.tr/license/) ile
[Türkçe kullanım şartları](https://www.bilge.gov.tr/kullanici-bilgilendirme-ve-sorumluluk-metni/)
geçerlidir. Bu özet tam metinlerin yerine geçmez.

- Suç, dolandırıcılık, kimliğe bürünme, aldatma, kötü amaçlı yazılım, izinsiz erişim, saldırı veya hukuka aykırı manipülasyon için kullanmayın.
- Nefret, şiddet, terör, taciz, tehdit, ayrımcılık, istismar, çocuklara zarar, iftira, müstehcenlik, ağır hakaret veya belgelenmiş insanlık suçlarını inkâr ve çarpıtma amacıyla kullanmayın.
- Fikrî hakları, mahremiyeti veya sır saklama yükümlülüklerini ihlal etmeyin. Sahte içeriği hukuka aykırı biçimde gerçek gibi sunmayın. Seçimleri veya kamuoyunu hukuka aykırı biçimde etkilemeyin.
- Model korumalarını aşmayın. İzinsiz tersine mühendislik yapmayın. Korunan bileşenleri çıkarmayın. Bilge'yi taklit eden rakip bir model eğitmek için sistematik çıktı toplamayın.
- Bilge adını ve logolarını ürün markası olarak kullanmayın. Resmî sürüm, ortaklık, sertifika veya onay izlenimi vermeyin. Bağlantılı atfı koruyun.
- Önerileri doğrulayın. Sağlık, finans, işe alım, eğitim ve temel hakları etkileyen kararlarda bağımsız değerlendirme ve yeterli insan gözetimi sağlayın.

## Uygulama geliştiricileri

İlk etkileşimden önce bilgilendirmeyi ve kısıtlamaları son kullanıcıya iletin.
SDK'da turna.usage_notice(), HTTP'de GET /notice ve MCP'de turna_catalog kullanın.
İstemci bu bilgileri kullanıcıya göstermelidir. Yalnızca API yanıtında bulunmaları yeterli değildir.
İzin verilen araçları sınırlayın, çağrı yetkisini uygulamanızda doğrulayın, ihlalleri önleyin
ve bildirimleri inceleyin. Turna tüm yasaklı kullanımları otomatik tespit etmez.
Kullanım koşullarını ve marka politikasını her dağıtımda yeniden kontrol edin.
