"""Held-out field descriptions. Score extraction independently of tool retrieval."""
from pathlib import Path
import sys
import torch
from turna_slots import Encoder, REV
from turna_slots.schema import prompt

CASES = [
    ("Film ara, yönetmen: Nuri Bilge Ceylan, yapım yılı: 2014",
     {"yönetmen":"Nuri Bilge Ceylan","yapım yılı":2014}),
    ('Galeriye ekle, sergi "Kıyı", ressam "Deniz Yıldız"',
     {"ressam":"Deniz Yıldız","sergi":"Kıyı"}),
    ("Sevkiyat oluştur, ağırlık 18 ve hacim 42",
     {"ağırlık":18,"hacim":42}),
    ("Bilet bul, peron 9, vagon 16",{"vagon":16,"peron":9}),
    ('Etkinlik ara, mekan "Kültür Sarayı", konuşmacı "Oya"',
     {"mekan":"Kültür Sarayı","konuşmacı":"Oya"}),
    ("Rota çiz, mesafe: 170, hız: 85",{"hız":85,"mesafe":170}),
    ('Takım olarak "Anadolu" seç',{"takım":"Anadolu","antrenör":None}),
    ("Sadece bölge: Karadeniz",{"bölge":"Karadeniz","ilçe":None}),
    ("Depoda raf 19 ara",{"raf":19,"kutu":None}),
    ("Araba ara, model yılı 2023",{"model yılı":2023,"kilometre":None}),
    ('"Çınar" adlı oteli bul',{"otel adı":"Çınar","yıldız sayısı":None}),
    ("Ebru tarafından çekilen fotoğrafları ara",{"fotoğrafçı":"Ebru","lens":None}),
]


def test_data():
    return [(q,key,value) for q,fields in CASES for key,value in fields.items()]


def cache(path):
    records = test_data()
    queries = [prompt(k,q) for q,k,_ in records]
    if not path.exists():
        encoder = Encoder()
        states = []
        for i in range(0,len(queries),8):
            states.extend(encoder.encode(queries[i:i+8]))
        torch.save((REV,queries,states),path)
    rev, texts, states = torch.load(path,weights_only=True,map_location="cpu")
    if rev!=REV or texts!=queries:
        raise ValueError("Değerlendirme vektörlerini bu Bilge sürümüyle yeniden üretin")
    return states


if __name__ == "__main__":
    states = cache(Path(sys.argv[1]))
    from turna_slots.schema import Probe
    probe = Probe()
    matches = correct = absent = 0
    for (q,k,v),encoded in zip(test_data(),states,strict=True):
        got = probe.decode(q,k,encoded)
        ok = got == (str(v) if v is not None else None)
        matches += ok
        correct += ok and v is not None
        absent += ok and v is None
        if not ok:
            print(k,repr(got),repr(v))
    print(f"fields={matches}/24 present={correct}/18 absent={absent}/6")
