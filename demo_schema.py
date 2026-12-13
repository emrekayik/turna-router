"""End-to-end validation with names and descriptions absent from training."""
from typing import Annotated
from turna import Agent

agent = Agent()

@agent.tool
def reserve_table(x: Annotated[str, "restoran"], y: Annotated[int, "misafir sayısı"]):
    """Restoranda masa rezervasyonu yap."""

@agent.tool
def send_parcel(a: Annotated[str, "gönderici"], b: Annotated[str, "teslim noktası"]):
    """Kargo gönderisi oluştur, gönderici ve teslim noktası seç."""

@agent.tool
def filter_laptops(p: Annotated[int,"bellek"], r: Annotated[int,"depolama"]):
    """Dizüstü bilgisayarları bellek ve depolama kapasitesine göre filtrele."""

cases = [
    ('Masa rezervasyonu yap, restoran "Lale", misafir sayısı 5', "reserve_table", {"x":"Lale","y":5}),
    ('Restoranda masa ayırt, misafir sayısı 7, restoran "Ada"', "reserve_table", {"x":"Ada","y":7}),
    ('Kargo gönderisi oluştur, gönderici "Mert", teslim noktası "Merkez Şube"', "send_parcel", {"a":"Mert","b":"Merkez Şube"}),
    ('Kargo gönderisi oluştur, teslim noktası: Liman, gönderici: Beste', "send_parcel", {"a":"Beste","b":"Liman"}),
    ('Dizüstü bilgisayarları filtrele, bellek 16 ve depolama 512', "filter_laptops", {"p":16,"r":512}),
    ('Dizüstü bilgisayar ara, depolama 256, bellek 32', "filter_laptops", {"p":32,"r":256}),
    ('Kargo gönderisi oluştur, gönderici "İpek"', "clarify", {}),
    ('Masa rezervasyonu yap, restoran "Barış"', "clarify", {}),
    ('Bir masal anlat', "no_call", {}),
]

if __name__=="__main__":
    correct=0
    for q,name,args in cases:
        result=agent.predict(q)
        ok=result.get("call")==dict(name=name,arguments=args) or result["status"]==name
        print(ok,q,result,flush=True)
        correct+=ok
    print(correct,len(cases))
