"""Synthetic Turkish examples with explicit, implicit and missing arguments."""
from random import Random
from schema_data import FAMILIES, make_row, normalize

ADDITIONAL = [
    ("araştırmacı","disiplin","danışman adı","makaleleri listele","Sevgi Tan|Melis Bulut|Koray|Mehmet Kılıç","Fizik|Biyoloji|Matematik|Tarih"),
    ("hat","durak","yön","seferlere bak","M2|M4|T1|34A","Yenikapı|Kartal|Kadıköy|Söğütlüçeşme"),
    ("işletme","hizmet","şube","randevu ara","Akça|Bakır|Yeni Gün|Kaya","Bakım|Onarım|Kontrol|Kurulum"),
    ("çalışan","vardiya","mesai günü","çizelgeyi aç","Musa|Hasan|Ela Kır|Nil Kaya","Sabah|Akşam|Gece|Öğlen"),
    ("dosya türü","sıralama","kaynak dizin","dosyaları listele","PDF|CSV|XLSX|JSON","Tarih|Ad|Boyut|Uzantı"),
    ("harcama grubu","ödeme yöntemi","kayıt kodu","bütçeyi incele","Gıda|Ulaşım|Spor|Eğlence","Nakit|Kart|Havale|Kupon"),
    ("koleksiyon","eser adı","küratör","eserleri listele","Bahar|Çizgiler|Yaşam|Düşler","Yelken|Öğle Güneşi|Sokak|Köprü"),
    ("yolcu","varış noktası","bilet numarası","seyahat kaydını bul","Kaan|İnci|Sarp Uysal|Ege","Bilecik|Karaman|Sinop|Kırşehir"),
    ("kayıt yılı","mezuniyet yılı","öğrenci no","öğrenci kaydı ara","2012|2016|2019|2020","2021|2022|2024|2025"),
    ("enlem derecesi","boylam derecesi","rakım","haritada işaretle","38|39|40|41","27|30|34|42"),
    ("ev sahibi skoru","deplasman skoru","hafta","maçları filtrele","1|2|3|4","0|1|2|3"),
    ("tablo numarası","sütun","hücre","değeri getir","7|8|12|31","2|3|6|15"),
    ("koltuk adedi","tekerlek sayısı","motor hacmi","taşıt bul","2|5|8|12","4|6|8|10"),
    ("kredi","ders sayısı","yarıyıl","ders listesini süz","12|24|30|36","3|5|6|8"),
    ("örnek sayısı","tekrar sayısı","tohum","benzetim oluştur","100|500|2000|10000","5|10|20|40"),
    ("baskı adedi","yaprak sayısı","kağıt gramajı","matbaa kaydını bul","80|200|500|700","16|48|96|128"),
]

PATTERNS = [
    "{a} {x} olsun, {b} {y} olsun. {action}",
    "{action}, {b} {y} ve {a} {x} istiyorum",
    "{action}. {a} için {x}, {b} için {y} kullan",
    "{action}, {a} {x} olacak, {b} {y}",
    "{a} {x}, {b} ise {y}. {action}",
    "{b} bilgisini {y} olarak al, {a} {x} için {action}",
    "{action}, {b} olarak {y} seç. {a} olarak {x} gir",
    "{action}. {b} için “{y}”, {a} için “{x}” uygun",
    "{b}: {y} / {a}: {x} / {action}",
    "{a} {x} olanları bul. {b} de {y} olsun",
    "{action} — {a} {x}; {b} {y}",
    "{action}, {a} bilgisi {x}, {b} bilgisi {y}",
    "{a} kısmına {x} yaz, {b} kısmına {y} yaz",
    "{action}, önce {b} {y} seçilsin, sonra {a} {x}",
    "{b} {y} olarak kalsın. {a} {x} olsun",
    "{action}. {a} {x} ve {b} {y} olabilir mi?",
    "{action}, {a} {x}. {b} yok",
    "{a} belirtilmedi. {b} {y} için {action}",
    "{action}. {b} henüz belli değil. {a} {x}",
    "{action}, sadece {b} {y} verildi",
    "{action}. {a} bilinmiyor, {b} olarak {y} seç",
    "{b} {y} olsun, {a} alanını boş bırak",
    "{action}. {a} olarak {x} seç, gerisini sonra girerim",
    "{action}, {b} zorunlu değil, {a} {x} yeterli",
]
PREFIX = ["","Lütfen ", "Şimdilik ", "İlk olarak ", "Bana ", "Önce "]

def additions(existing):
    rng=Random(5371)
    seen={normalize(q) for _,q,_,_ in existing}
    for left,right,absent,action,xx,yy in FAMILIES+ADDITIONAL:
        templates=list(range(len(PATTERNS)))
        rng.shuffle(templates)
        for i in range(212):
            for attempt in range(200):
                x,y=rng.choice(xx.split("|")),rng.choice(yy.split("|"))
                if x==y:
                    continue
                a,b=left,right
                if rng.randrange(2):
                    a,b,x,y=b,a,y,x
                fields=dict(action=action,a=a,b=b,x=x,y=y)
                template=PATTERNS[templates[i%len(templates)]]
                if not x.isdigit() and i%11==0:
                    template='“{x}” için {action}, {b} olarak {y} seç'
                text,spans=make_row(rng.choice(PREFIX)+template,fields)
                if normalize(text) not in seen:
                    break
            else:
                raise RuntimeError(f"Cannot vary {action}")
            seen.add(normalize(text))
            if i%10==0:
                yield (absent,text,-1,-1)
            else:
                slot=rng.choice(["x","y"])
                key=fields["a" if slot=="x" else "b"]
                start,end=spans.get(slot,(-1,-1))
                if start>=0 and text[start:end]!=fields[slot]:
                    raise ValueError(text)
                yield key,text,start,end
