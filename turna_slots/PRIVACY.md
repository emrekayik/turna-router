# Turna veri işleme bilgisi

Turna komutları, araç açıklamalarını ve sağlanan sonuçları yerel süreçte işler.
Model edinimi için Hugging Face'e ağ bağlantısı ve hesap gerekebilir.
Turna varsayılan olarak kullanıcı komutlarını bir eğitim servisine göndermez.
Playground konuşma geçmişini sayfa belleğinde tutar ve her turda yerel sunucuya
yeniden yollar. Yeni konuşma ile temizleyin. Sunucu model ve araç kataloglarını
bellekte tutar. SDK oturumunu kişi başına ayırın ve bitince reset() çağırın.
Terminal geçmişi, erişim kayıtları ve istemci günlükleri ayrıca yönetilmelidir.

Kişisel veri içeren metinler ve vektörler için gerekli hukuki şartları sağlayın.
Vektörlerden kaynak metnin bir bölümü geri elde edilebilir. Vektörleri anonim kabul
etmeyin. Gereksiz verileri ayıklayın. Parola, erişim anahtarı ve gizli belge girmeyin.
Eğitim ve ölçüm araçları metin veya vektör önbelleklerini diske yazabilir.
Bu dosyaları yayımlamayın. Erişimi sınırlayın, saklama süresini belirleyin ve
süresi dolan kopyaları silin. Model değiştiğinde vektörleri yeniden oluşturun.
Dağıtıcı kendi günlükleri, saklama süresi, veri sorumlusu ve başvuru yolları
hakkında kullanıcılarını ayrıca bilgilendirmelidir.
