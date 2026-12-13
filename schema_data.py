"""Reproducible Turkish field spans. Each example is a (field, request, start, end)."""
from string import Formatter
from pathlib import Path
import json
import unicodedata

# Two distinct semantic roles, three paired values, and a related absent field.
FAMILIES = [
    ("kitap adı","yazar","yayınevi","kitap bul","Serenad|İnce Memed|Tutunamayanlar","Zülfü Livaneli|Yaşar Kemal|Oğuz Atay"),
    ("albüm","müzisyen","söz yazarı","müzik ara","Sahil|Göç Yolu|İlk Işık","Nehir|Can Demir|Ayça"),
    ("mahalle","sokak","bina adı","adres ara","Yıldız|Güneş|Güzel Bahçe","Meşe|Yeni Yol|Selvi"),
    ("takvim","etkinlik","yer","etkinlik oluştur","Okul|İş|Kişisel","Hafta Sonu|Ekip Dersi|Çay Molası"),
    ("ürün adı","tedarikçi","barkod","stokları göster","Kahve|Sarı Kalem|Tahta Masa","Akdeniz|Doğu Ticaret|Beyaz"),
    ("alıcı adı","gönderen","kurye","teslimatı listele","Eren|Cansu Yalın|Zeki","Seda|Murat Tan|Gül"),
    ("program","sunucu","kanal","yayın ara","Güne Bakış|Dünya|Sahne","Damla|Aydın Işık|Deniz"),
    ("başlangıç noktası","bitiş noktası","aktarma","yol tarifi ver","Üsküdar|Göztepe|Sirkeci","Kadıköy|Moda|Karaköy"),
    ("proje","sorumlu","ekip","işleri filtrele","Kutup|Yaz Okulu|Kuzey","İpek|Orçun|Melek Ekin"),
    ("kurum","birim","unvan","rehberde bul","Bulut|Ekin|Duru Yapı","Tasarım|İnsan Kaynakları|Satış"),
    ("ülke","başkent","kıta","haritada göster","İtalya|Norveç|İspanya","Roma|Oslo|Madrid"),
    ("dosya","dizin","uzantı","belgeyi getir","Fatura|İzin Dilekçesi|Taslak","İndirilenler|Belgeler|Kişisel"),
    ("en düşük fiyat","en yüksek fiyat","indirim","fiyat aralığı belirle","150|400|850","520|1250|2200"),
    ("ilk sayfa","son sayfa","kopya","belge yazdır","7|42|109","14|87|280"),
    ("puan","oy sayısı","sıra","sonuçları filtrele","71|84|93","250|626|1842"),
    ("bölüm","sezon","dakika","dizi aç","16|32|7","3|8|2"),
    ("başlangıç yılı","bitiş yılı","dönem","verileri getir","1994|2015|1980","2008|2024|2001"),
    ("koli","paket","sipariş","depo kaydı ara","16|80|93","560|190|746"),
    ("kare hızı","çözünürlük","kalite","video ayarla","25|60|30","720|1080|2160"),
    ("yatay piksel","dikey piksel","oran","görüntüyü ölçekle","640|1280|1920","480|720|1080"),
    ("salon","sıra","kapı","sinema bileti ara","3|11|8","17|39|56"),
    ("kat","daire","blok","apartmanı bul","2|8|12","16|74|93"),
    ("ürün kodu","miktar","birim fiyat","sipariş hazırla","475|632|819","5|33|27"),
    ("azami tutar","taksit","para birimi","ödeme seçeneklerini göster","1200|2450|650","4|9|2"),
]
TEMPLATES = [
    "{action}, {a} {x}, {b} {y}.",
    "{b} {y} olsun, {a} ise {x}. {action}.",
    "{action}: {a} olarak {x}, {b} olarak {y} seç.",
    "“{x}” için {action}, {b} {y} olsun.",
    "{x} adlı kaydı bul. {b} {y} olmalı.",
    "{action}, {b}: {y}.",
    "Sadece {a} {x} bilgisiyle {action}.",
    "{action}. {a} henüz belli değil, {b} {y}.",
]


def make_row(template, fields):
    pieces=[]
    spans={}
    for literal,key,_,_ in Formatter().parse(template):
        pieces.append(literal)
        if key is not None:
            value=fields[key]
            start=sum(map(len,pieces))
            pieces.append(value)
            if key in ("x","y"):
                spans[key]=(start,start+len(value))
    return "".join(pieces),spans


def expanded():
    for a,b,absent,action,first,second in FAMILIES:
        for i,(x,y) in enumerate(zip(first.split("|"),second.split("|"),strict=True)):
            for j,template in enumerate(TEMPLATES):
                if x.isdigit() and j in (3,4):
                    template=["{action}, {b} {y}, {a} {x} olacak.", "{a} için {x} ve {b} için {y} kullan."][j-3]
                if (i+j)%2:
                    fields=dict(a=b,b=a,x=y,y=x,action=action)
                else:
                    fields=dict(a=a,b=b,x=x,y=y,action=action)
                text,spans=make_row(template,fields)
                for field,slot in (("a","x"),("b","y")):
                    yield (fields[field],text,*spans.get(slot,(-1,-1)))
                if j in (1,4):
                    yield (absent,text,-1,-1)


def normalize(q):
    return " ".join(unicodedata.normalize("NFC",q).casefold().split())


def check(rows, held_out):
    keys=set()
    blocked={normalize(q) for q in held_out}
    for label,q,start,end in rows:
        key=(normalize(label),normalize(q))
        if key in keys or key[1] in blocked:
            raise ValueError(f"Repeated pair or evaluation overlap: {label}, {q}")
        if (start,end)!=(-1,-1) and not (0<=start<end<=len(q) and q[start:end].strip()):
            raise ValueError("Invalid span")
        keys.add(key)


def write(rows,path):
    with Path(path).open("w") as out:
        for label,q,a,b in rows:
            print(json.dumps(dict(field=label,query=q,start=a,end=b,
                                 value=q[a:b] if a>=0 else None),ensure_ascii=False),file=out)


if __name__=="__main__":
    import argparse
    from schema_compare import audit
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    data=audit()
    if args.output.exists():
        parser.error("Bir başka çıktı yolu seçin.")
    write(data,args.output)
    print(f"{len(data)} çift, {len({q for _,q,_,_ in data})} komut.")
