"""Deterministic TurnaBench-TR pilot. No generated samples enter the training set."""
from pathlib import Path
import json

ROOT = Path(__file__).parent
FAMILIES = [
    ("reserve_table","Restoranda masa rezervasyonu yap","restoran","misafir sayısı",
     ["Kumsal","Liman","Poyraz","Kırmızı Ev","Mercan"],[3,6,4,5,2],
     '"{s}" restoranında {n} kişilik masa ayırt'),
    ("filter_laptops","Dizüstü bilgisayarları bellek ve depolama kapasitesine göre filtrele","bellek","depolama",
     [8,24,64,16,32],[128,512,1024,256,2048],
     "{s} GB RAM ve {n} GB diskli dizüstü bilgisayar ara"),
    ("train_ticket","Tren bileti ara ve koltuk seç","istasyon","koltuk numarası",
     ["Söğütlüçeşme","Bostancı","Sincan","Polatlı","Pendik"],[42,18,32,7,9],
     '"{s}" istasyonundan tren bileti ara, koltuk numarası {n}'),
    ("concert_search","Konser bileti bul ve bilet fiyatını filtrele","grup","üst sınır",
     ["Sonbahar","Çatı","Aralık","Yol","Karavan"],[250,850,450,600,1230],
     '"{s}" grubunun konser biletlerini ara, üst sınır {n}'),
    ("archive_scan","Dergi arşivinde sayı ve yayın ara","dergi","sayı numarası",
     ["Tarih","Uzay","Bilişim","Mutfak","Doğa"],[23,81,10,49,150],
     '"{s}" dergisini arşivde bul, sayı numarası {n}'),
    ("course_search","Kurs kayıtlarını konuya ve kontenjana göre ara","konu","kontenjan",
     ["Müzik","Fizik","Tasarım","Tarih","Seramik"],[15,36,18,30,24],
     '"{s}" konulu kurs bul, kontenjan {n}'),
]


def build():
    tools,rows=[],[]
    for name,action,a,b,first,second,free in FAMILIES:
        props={"arg_a":{"type":"integer" if isinstance(first[0],int) else "string","description":a},
               "arg_b":{"type":"integer","description":b}}
        tools.append(dict(name=name,description=action,parameters=dict(type="object",properties=props,
                     required=list(props),additionalProperties=False)))
        for i,(s,n) in enumerate(zip(first,second)):
            value=json.dumps(s,ensure_ascii=False)
            prompts=[("explicit",f"{action}, {a}: {value}, {b}: {n}" if i%2 else
                      f"{b} {n}, {a} {value}, {action}"),("natural",free.format(s=s,n=n))]
            for group,q in prompts:
                rows.append(dict(group=group,query=q,status="call",name=name,arguments=dict(arg_a=s,arg_b=n)))
        for q in [f"{action}, {a}: {first[1]}", f"{action}, {b}: {second[2]}"]:
            rows.append(dict(group="missing",query=q,status="clarify",name=name))
    for q in ["İyi geceler","Şiir okur musun?","Ekran parlaklığını değiştir","Kediler neden mırlar?",
              "Bana kitap öner","Yarın yağmur var mı?", "Saat kaç?", "Ankara'yı anlat"]:
        rows.append(dict(group="outside",query=q,status="no_call"))
    return tools,rows


if __name__=="__main__":
    tools,rows=build()
    (ROOT/"tools.json").write_text(json.dumps(tools,ensure_ascii=False,indent=2)+"\n")
    (ROOT/"test.jsonl").write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in rows))
