"""Train a binary field-membership probe on schema-conditioned Bilge vectors."""
import sys
from pathlib import Path

import torch
from safetensors.torch import save_file
from hashlib import sha256
import json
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


def previous_rows():
    from schema_data import expanded
    yield from initial_rows()
    yield from expanded()


def rows():
    from corpus10k import additions
    previous=list(previous_rows())
    yield from previous
    yield from additions(previous)


def features_for(rows, encoded):
    xs,ys=[],[]
    for (label,q,start,end),(states,offsets) in zip(rows,encoded,strict=True):
        states=conditioned_features(q,label,states,offsets)
        prefix=len(prompt(label,""))
        for j,(a,b) in enumerate(offsets):
            a,b=max(0,a-prefix),b-prefix
            if b>0 and q[a:b].strip():
                xs.append(states[j])
                ys.append(int(start>=0 and a<end and b>start and bool(q[max(a,start):min(b,end)].strip())))
    return torch.stack(xs),torch.tensor(ys)


def shards(data,path,prior):
    """Cache small CPU feature shards. Interrupted runs reuse completed blocks."""
    path.mkdir(parents=True,exist_ok=True)
    engine=None
    previous=[]
    if prior:
        revision,texts,previous=torch.load(prior,weights_only=True,map_location="cpu")
        if revision!=REV or texts!=[prompt(k,q) for k,q,_,_ in data[:len(previous)]]:
            raise ValueError("Önceki vektörler bu veriyle uyumsuz")
    paths=[]
    signature=sha256((ROOT/"schema.py").read_bytes()+Path(__file__).read_bytes()+REV.encode()).hexdigest()
    for start in range(0,len(data),160):
        current=data[start:start+160]
        digest=sha256((signature+json.dumps(current)).encode()).hexdigest()[:16]
        dest=path/f"{start:05}-{digest}.pt"
        paths.append(dest)
        if dest.exists():
            continue
        encoded=previous[start:start+len(current)]
        remaining=[prompt(k,q) for k,q,_,_ in current[len(encoded):]]
        if remaining and engine is None:
            engine=Encoder()
        for i in range(0,len(remaining),40):
            encoded.extend(engine.encode(remaining[i:i+40]))
        temporary=dest.with_suffix(".tmp")
        torch.save(features_for(current,encoded),temporary)
        temporary.replace(dest)
        print(f"{start+len(current)}/{len(data)}",flush=True)
    return paths


def train(path,target,prior=None):
    from schema_compare import audit
    torch.manual_seed(19)
    torch.set_num_threads(4)
    data=audit()
    paths=shards(data,path,prior)
    from turna_slots import features
    batches=[torch.load(p,weights_only=True,map_location="cpu") for p in paths]
    x=torch.cat([chunk for chunk,_ in batches])
    y=torch.cat([labels for _,labels in batches])
    del batches
    x=features(x)
    layer=torch.nn.Linear(x.shape[1],2)
    optimizer=torch.optim.AdamW(layer.parameters(),lr=.003,weight_decay=.01)
    weights=torch.bincount(y,minlength=2).float().clamp_min(1).rsqrt()
    for epoch in range(80):
        optimizer.zero_grad()
        loss=torch.nn.functional.cross_entropy(layer(x),y,weight=weights)
        loss.backward()
        optimizer.step()
    save_file(layer.state_dict(),str(target),metadata={"revision":REV,"rows":str(len(data))})
    print(len(data),len(y),int(y.sum()),sum(t.numel() for t in layer.parameters()))


if __name__=="__main__":
    import argparse
    cli=argparse.ArgumentParser()
    cli.add_argument("cache_dir",type=Path)
    cli.add_argument("target",type=Path)
    cli.add_argument("--previous",type=Path)
    args=cli.parse_args()
    train(args.cache_dir,args.target,args.previous)
