"""Frozen final field test. Do not use these queries for training or tuning."""
CHECKS = [
    ("Kayıt ara, kullanıcı Selma, yetki seviyesi 5 olsun",{"kullanıcı":"Selma","yetki seviyesi":"5","etiket":None}),
    ("Tesisi listele, ada numarası 458 ve parsel 27",{"ada numarası":"458","parsel":"27","tapunun cinsi":None}),
    ("Kasada işlem aç, para türü avro, bakiye 670",{"para türü":"avro","bakiye":"670","işlem tarihi":None}),
    ("Araç bakıyorum, yakıt dizel, şanzıman otomatik",{"yakıt":"dizel","şanzıman":"otomatik","motor gücü":None}),
    ("Bana öncelikle istatistik getir, ölçüt medyan, değişken gelir",{"ölçüt":"medyan","değişken":"gelir","örneklem":None}),
    ("Bir çiçek arıyorum, çiçek adı Kasımpatı olsun",{"çiçek adı":"Kasımpatı","saksı":None}),
    ("Uçuşları filtrele, havayolu Mavi Kanatlar, kabin ekonomi",{"havayolu":"Mavi Kanatlar","kabin":"ekonomi","bagaj":None}),
    ("Tarif ara, malzeme patlıcan, mutfak Akdeniz",{"malzeme":"patlıcan","mutfak":"Akdeniz","öğün":None}),
    ("Mutfağı belirtmeden patlıcanlı yemek öner",{"malzeme":"patlıcan","mutfak":None}),
    ("İletişim listesinde soyadı Çelik olanı getir",{"soyadı":"Çelik","ön ad":None}),
    ("Paket sürümü 12 olanları listele, bileşen Çizim",{"paket sürümü":"12","bileşen":"Çizim","derleyici":None}),
    ("Çıkış saati 13:45 olacak, rezervasyon kodu DK32",{"çıkış saati":"13:45","rezervasyon kodu":"DK32","kapı numarası":None}),
    ("Üye ara, takım adı Mor Martılar, forma numarası 18",{"takım adı":"Mor Martılar","forma numarası":"18","lisans no":None}),
    ("Bulutlu fotoğraflardan birini aç",{"hava koşulu":"Bulutlu","enlem":None}),
    ("İstek oluştur, kategori elektronik, öncelik seviyesi 4",{"kategori":"elektronik","öncelik seviyesi":"4","takip kodu":None}),
]
