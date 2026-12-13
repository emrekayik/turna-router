"""Train a binary field-membership probe on schema-conditioned Bilge vectors."""
import sys
from pathlib import Path

import torch
from safetensors.torch import save_file
from train import fit
from turna_slots import Encoder, ROOT, REV
from turna_slots.schema import prompt, conditioned_features


def initial_rows():
    families = [
        ("kitap adı", "yazar", "Kürk Mantolu Madonna", "Sabahattin Ali", "kitap ara"),
        ("ürün", "marka", "Kulaklık", "Atlas", "ürün bul"),
        ("şehir", "semt", "Ankara", "Çankaya", "konum bul"),
        ("dosya adı", "klasör", "Rapor", "Belgeler", "dosya ara"),
        ("şarkı", "sanatçı", "Deniz", "Bahar", "müzik aç"),
        ("ders", "öğretmen", "Matematik", "Orhan Kaya", "programı göster"),
        ("renk", "beden", "Mavi", "Büyük", "stok sorgula"),
        ("alıcı", "başlık", "Ayşe", "Haftalık Plan", "taslak oluştur"),
        ("sayfa", "satır", "27", "8", "tabloyu aç"),
        ("en az fiyat", "en çok fiyat", "500", "900", "fiyat filtrele"),
        ("yaş", "boy", "32", "180", "kayıt ara"),
        ("oda sayısı", "kat", "3", "12", "ev ara"),
        ("süre", "öncelik", "45", "2", "görev planla"),
        ("genişlik", "yükseklik", "520", "380", "boyutları ayarla"),
        ("kopya sayısı", "sayfa sayısı", "4", "17", "çıktı hazırla"),
        ("başlangıç", "bitiş", "1980", "2021", "dönem seç"),
    ]
    for a,b,x,y,action in families:
        variants = [
            f'{action}, {a}: {x}, {b}: {y}',
            f'{b} "{y}", {a} "{x}" olacak şekilde {action}',
            f'{a} {x} ve {b} {y}, {action}',
            f'{action}, {b} {y}, {a} {x}',
            f'{a} olarak "{x}" seç ve {action}',
            f'{action}, {b}: {y}',
        ]
        for i,q in enumerate(variants):
            for key,value in [(a,x),(b,y)]:
                start = q.rfind(value)
                yield (key,q,start,start+len(value) if start>=0 else -1)
            if i<2:
                yield ("referans kodu",q,-1,-1)


def rows():
    from schema_data import expanded
    yield from initial_rows()
    yield from expanded()


def train(path, target=None):
    data = list(rows())
    from schema_compare import audit
    audit()
    inputs = [prompt(key,q) for key,q,_,_ in data]
    if not path.exists():
        engine = Encoder()
        encoded = []
        for i in range(0,len(inputs),24):
            encoded.extend(engine.encode(inputs[i:i+24]))
            print(len(encoded),"/",len(inputs),flush=True)
        torch.save((REV,inputs,encoded),path)
    rev,texts,encoded = torch.load(path,weights_only=True,map_location="cpu")
    if (rev,texts)!=(REV,inputs):
        raise ValueError("Eğitim vektörleri bu veri sürümüyle eşleşmiyor. Yeni bir dosya adı kullanın.")
    xs, ys = [], []
    for (label,q,start,end),full,(states,offsets) in zip(data,inputs,encoded,strict=True):
        states = conditioned_features(q,label,states,offsets)
        prefix = len(full)-len(q)
        for j,(a,b) in enumerate(offsets):
            a,b = max(0,a-prefix),b-prefix
            if b>0 and q[a:b].strip():
                xs.append(states[j:j+1])
                ys.append(int(start>=0 and a<end and b>start and bool(q[max(a,start):min(b,end)].strip())))
    torch.manual_seed(19)
    torch.set_num_threads(4)
    params = fit(xs,ys,[0,1])
    save_file(params,str(target or ROOT/"schema.safetensors"),metadata={"revision":REV})
    print(len(data),len(ys),sum(ys),sum(t.numel() for t in params.values()))


if __name__=="__main__":
    train(Path(sys.argv[1]), sys.argv[2] if len(sys.argv)>2 else None)
