"""Compare snapshots on fixed unseen fields, with and without decoder rules."""
import json
from pathlib import Path
import sys
import torch
from turna_slots import Encoder,REV
from turna_slots.schema import Probe,prompt
from schema_data import check,normalize
from train_schema import rows
from field_holdout import CHECKS
from field_challenge import CHALLENGE

ROOT=Path(__file__).parent
# Expected null denotes an absent field. No action routing or unit aliases are used.
TEST = [
    ("Bahçeye fidan bak, tür elma ve çeşit Granny Smith", {"tür":"elma","çeşit":"Granny Smith","hasat":None}),
    ("Aşılı kiraz fidanı göster, çeşit Napolyon olsun", {"çeşit":"Napolyon","hasat":None}),
    ("Uygun stüdyo ara, il İzmir, kapasite 16", {"il":"İzmir","kapasite":"16","ekipman":None}),
    ("Yeni kayıtta kapasite 25 olsun, il ise Kayseri", {"kapasite":"25","il":"Kayseri"}),
    ("Oyun arıyorum, platform Linux, türü strateji olsun", {"platform":"Linux","dil":None}),
    ("Arayüz dili Türkçe, platform Windows olacak", {"arayüz dili":"Türkçe","platform":"Windows","lisans türü":None}),
    ("Görüşme planla, danışman olarak Beste Ak seç", {"danışman":"Beste Ak","müşteri":None}),
    ("Müşteri Ekin Yılmaz için danışman Deniz ile görüşme ayarla", {"müşteri":"Ekin Yılmaz","danışman":"Deniz"}),
    ("Katalogdan baskı 12, cilt 3 seç", {"baskı":"12","cilt":"3","seri":None}),
    ("Katalogda cilt 19 olsun, baskı 27", {"cilt":"19","baskı":"27"}),
    ("Fotoğrafları sırala, çözünürlük filtresi yok, diyafram 8", {"diyafram":"8","odak uzaklığı":None}),
    ("Lens ara, odak uzaklığı 50, diyafram 4", {"diyafram":"4","odak uzaklığı":"50"}),
    ("Aramayı daralt, tesis “Kardelen”, havuz “Açık”", {"tesis":"Kardelen","havuz":"Açık","otopark":None}),
    ("Sadece tesis olarak Mavi Koy kullan", {"tesis":"Mavi Koy","havuz":None}),
    ("Bir tiyatro oyunu bul, sahne Küçük Salon, oyun Martı", {"sahne":"Küçük Salon","oyun":"Martı","perde":None}),
    ("Oyun Kral Lear olsun ve sahne Ada olsun", {"oyun":"Kral Lear","sahne":"Ada"}),
    ("İş ilanlarına bak, pozisyon Tasarımcı, çalışma biçimi hibrit", {"pozisyon":"Tasarımcı","çalışma biçimi":"hibrit","kıdem":None}),
    ("Pozisyon belli değil, çalışma biçimi uzaktan", {"pozisyon":None,"çalışma biçimi":"uzaktan"}),
    ("Spor salonu ara, branş voleybol, antrenman günü cuma", {"branş":"voleybol","antrenman günü":"cuma","eğitim saati":None}),
    ("Antrenman günü cumartesi olsun. Branş olarak yüzme seç", {"branş":"yüzme","antrenman günü":"cumartesi"}),
    ("İl Bursa olsun, kapasite henüz bilinmiyor", {"il":"Bursa","kapasite":None}),
    ("Teslimat için mahal değil depo adı Kule, araç tipi kamyonet", {"depo adı":"Kule","araç tipi":"kamyonet","plaka":None}),
    ("Sadece araç tipi minibüs olacak", {"araç tipi":"minibüs","depo adı":None}),
    ("İlan aç, kıdem 6, pozisyon Analist", {"kıdem":"6","pozisyon":"Analist","çalışma biçimi":None}),
    ("Platform seçmedim, arayüz dili Fransızca olsun", {"platform":None,"arayüz dili":"Fransızca"}),
]


SPLITS={"development":TEST,"final":CHECKS,"challenge":CHALLENGE}


def records(split="development"):
    if split not in SPLITS:
        raise ValueError("Bilinmeyen değerlendirme kümesi")
    return [(label,q,value) for q,fields in SPLITS[split] for label,value in fields.items()]


def evaluation_queries():
    queries=[q for q,_ in TEST+CHECKS+CHALLENGE]
    for path in list((ROOT/"bench").glob("*.jsonl")) + [ROOT/name for name in ("cases.jsonl","unseen.jsonl","final.jsonl")]:
        for line in path.read_text().splitlines():
            obj=json.loads(line)
            queries.append(obj["query"] if isinstance(obj,dict) else obj[0])
    from schema_eval import CASES
    from demo_schema import cases
    from check_transfer import cases as transfer
    queries.extend(q for q,*_ in CASES+cases+transfer)
    return queries


def audit():
    data=list(rows())
    check(data,evaluation_queries())
    held_out={normalize(label) for split in SPLITS for label,_,_ in records(split)}
    overlap=held_out & {normalize(row[0]) for row in data}
    if overlap:
        raise ValueError(f"Overlapping fields {overlap}")
    queries=[normalize(q) for split in SPLITS.values() for q,_ in split]
    if len(queries)!=len(set(queries)):
        raise ValueError("Evaluation queries must not overlap")
    return data


def vectors(path,split):
    inputs=[prompt(k,q) for k,q,v in records(split)]
    if not path.exists():
        encoder=Encoder()
        states=[]
        for i in range(0,len(inputs),12):
            states.extend(encoder.encode(inputs[i:i+12]))
        torch.save((REV,inputs,states),path)
    revision,cached,states=torch.load(path,weights_only=True,map_location="cpu")
    if (revision,cached)!=(REV,inputs):
        raise ValueError("Vektörler seçilen kümeyle eşleşmiyor. Yeni bir dosya adı kullanın.")
    return states


def evaluate(path,weights,split="development"):
    from safetensors.torch import load_file
    torch.set_num_threads(2)
    audit()
    states=vectors(path,split)
    report=[]
    for (key,q,expected) in records(split):
        report.append(dict(field=key,query=q,expected=expected))
    probe=Probe()
    for version,file in weights.items():
        probe.layer=load_file(str(file))
        for raw in [True,False]:
            name=version+("_raw" if raw else "")
            for rec,encoded in zip(report,states,strict=True):
                rec[name]=probe.decode(rec["query"],rec["field"],encoded,raw=raw)
            print(name,"correct",sum(r[name]==r["expected"] for r in report),"/",len(report),
                  "false fills",sum(r["expected"] is None and r[name]!=None for r in report))
    return report


if __name__=="__main__":
    result=evaluate(Path(sys.argv[1]),{"old_weights":sys.argv[2],"new_weights":sys.argv[3]},sys.argv[5] if len(sys.argv)>5 else "development")
    Path(sys.argv[4]).write_text("".join(json.dumps(r,ensure_ascii=False)+"\n" for r in result))
