"""Fresh paraphrases for the three previously unseen demo tools."""
from demo_schema import agent

cases = [
    ('Restoran "Sahil", misafir sayısı 10, masa rezervasyonu yap', "reserve_table", {"x":"Sahil","y":10}),
    ('"Kervan" restoranında 6 kişilik masa ayırt', "reserve_table", {"x":"Kervan","y":6}),
    ('Kargo gönderisi oluştur, teslim noktası "Güney", gönderici "Ayhan"', "send_parcel", {"a":"Ayhan","b":"Güney"}),
    ("Dizüstü bilgisayarları filtrele, depolama 1024 ve bellek 64", "filter_laptops", {"p":64,"r":1024}),
    ("8 GB RAM ve 128 GB diskli dizüstü bilgisayar ara", "filter_laptops", {"p":8,"r":128}),
    ("Dizüstü bilgisayarları filtrele, bellek 24", "clarify", {}),
    ('Kargo gönderisi oluştur, teslim noktası "Batı"', "clarify", {}),
    ("Bir müzik öner", "no_call", {}),
]

if __name__=="__main__":
    correct=0
    for q,name,args in cases:
        result=agent.predict(q)
        ok=result.get("call")==dict(name=name,arguments=args) or result["status"]==name
        print(ok,q,result,flush=True)
        correct+=ok
    print(correct,len(cases))
