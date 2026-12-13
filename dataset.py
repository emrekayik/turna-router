"""Deterministic Turkish training examples, character offsets recovered by exact match."""
import random


def examples():
    rng = random.Random(473)
    rows = []
    def add(intent, text, **kwargs):
        rows.append((text.format(**kwargs), intent, kwargs))

    for i in range(36):
        city, suffix = rng.choice([("Ankara","da"),("Antalya","da"),("Trabzon","da"),("İstanbul","da"),
            ("Bursa","da"),("Eskişehir","de"),("Rize","de"),("Mersin","de"),("Van","da"),("Kars","ta")])
        add("get_weather", ["{city}'"+suffix+" hava nasıl olacak?", "{city} hava durumu",
            "Bugün {city} için hava tahmini nedir?", "{city}'"+suffix+" yağmur yağacak mı?",
            "Yarın {city} kaç derece?", "Sıcaklığı söyle, şehir {city}"][i%6], city=city)
        time = f"{rng.randrange(24):02}:{rng.randrange(60):02}"
        if i%3:
            add("set_alarm", ["Beni {time} saatinde uyandır","Alarmı {time} için ayarla",
                "Saat {time} için alarm kur","{time} alarm kur","{time}'te uyandır"][i%5],time=time)
        else:
            add("set_alarm", 'Saat {time} için "{label}" alarmı kur',time=time,
                label=rng.choice(["Ders","Yola çık","Kahvaltı","Toplantı","Spor"]))
        person, suffix = rng.choice([("Ali","ye"),("Can","a"),("Elif","e"),("Ece","ye"),
            ("Ahmet","e"),("Seda","ya"),("Mehmet","e"),("Emre","ye")])
        dest = "{recipient}'"+suffix
        add("send_message", [dest+' "{message}" mesaj gönder',dest+' "{message}" diye yaz',
            dest+" {message} diye mesaj at",'"{message}" mesajını '+dest+" ilet",
            dest+' “{message}” yaz',dest+' mesaj gönder: {message}'][i%6],
            recipient=person,message=rng.choice(["Geliyorum","İyi akşamlar","Beni ara","Eve geldim",
            "Geç kalacağım","Nasılsın?","Saat üçte görüşürüz","Hoş geldin","Tamam","Yarın buluşalım"]))
        expr = f"{rng.randint(1,500)} {rng.choice('+-*/')} {rng.randint(1,30)}"
        add("calculate",["{expression} kaç eder?","Hesapla {expression}","{expression} hesapla",
                         "{expression} işleminin sonucu nedir?"][i%4],expression=expr)
        for intent, noun in [("mean","ortalama"),("median","medyan")]:
            nums = " ".join(str(rng.randint(-20,99)) for _ in range(rng.randint(2,5)))
            add(intent,["{values} sayılarının "+noun+" değerini bul",noun+" hesapla: {values}",
                        "{values} "+("ortalamasını" if intent=="mean" else "medyanını")+" al",
                        "Bu sayıların "+noun+" değeri nedir? {values}"][i%4], values=nums)
    for name, texts in {
        "get_weather":["Bugün yağmur var mı","Hava durumunu öğrenmek istiyorum","Kaç derece","Yarın hava nasıl"],
        "set_alarm":["Alarmı kur","Beni uyandır","Alarm istiyorum","Sabah uyandır"],
        "send_message":["Mesaj at","Birine mesaj yaz","Mesaj gönderir misin"],
        "calculate":["Hesapla","Kaç eder","Bir işlem yap"],
        "median":["Medyanı bul","Medyan hesapla"],
        "mean":["Ortalama hesapla","Aritmetik ortalamayı al"],
        "no_call":["Merhaba","Selamlar","Nasılsın","Bir şarkı söyle","Bugünün tarihi ne","Yemek tarifi ver",
                   "Bir hikaye anlat","Bana şiir yaz","Kitap öner","Günaydın","Teşekkürler","Müzik çal",
                   "Kim olduğunu söyle","Başkent neresi","Yarın ne yapsam","Ekranı kapat","Saat kaç",
                   "Haberleri göster","Şaka yap","Ne yapıyorsun","Bir resim çiz","Dosyayı aç","Film öner"]
    }.items():
        for text in texts:
            add(name,text)
    for person in ["Ali'ye","Ece'ye","Can'a","Mert'e"]:
        add("send_message","{recipient}"+person[person.index("'"):]+" mesaj at",recipient=person.split("'")[0])
    return list({row[0]: row for row in rows}.values())
