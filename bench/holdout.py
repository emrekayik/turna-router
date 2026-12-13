"""Additional tool families. Keep this split separate from development samples."""
import json
from pathlib import Path
ROOT=Path(__file__).parent
items=[
    ("hike","Yürüyüş parkurlarını mesafeye göre ara","parkur","mesafe",
     ['"Göl" parkurunda 12 km yürüyüş rotası ara','Yürüyüş parkuru ara, parkur "Koru", mesafe 7','Yürüyüş parkurlarını ara, mesafe 15'],["Göl",12,"Koru",7]),
    ("workshop","Atölye etkinliği bul, eğitmen ve süre bilgisiyle filtrele","eğitmen","süre",
     ['"Elif" eğitmenli 45 dakikalık atölye etkinliği bul','Atölye etkinliği bul, süre 80, eğitmen "Murat"','Atölye etkinliği bul, eğitmen "Ece"'],["Elif",45,"Murat",80]),
    ("hotel","Otel rezervasyonu ve oda araması yap","otel","kişi sayısı",
     ['"Mavi" otelinde iki kişilik oda ara','Otel rezervasyonu yap, kişi sayısı 3, otel "Emek"','Otel rezervasyonu yap, otel "Güneş"'],["Mavi",2,"Emek",3]),
    ("freight","Nakliye ve yük taşıma ücreti hesapla","yük","ağırlık",
     ['"Kâğıt" yükü için 50 kg nakliye ücreti hesapla','Nakliye ücreti hesapla, yük "Cam", ağırlık 40','Nakliye ücreti hesapla, ağırlık 90'],["Kâğıt",50,"Cam",40]),
    ("museum","Müze giriş bileti satın alma seçeneklerini göster","müze","ücret",
     ['"Bilim" müzesine 90 TL giriş bileti bul','Müze giriş bileti göster, müze "Sanat", ücret 180','Müze giriş bileti göster, müze "Deniz"'],["Bilim",90,"Sanat",180]),
]
tools,rows=[],[]
for name,action,a,b,qs,values in items:
    tools.append(dict(name=name,description=action,parameters=dict(type="object",properties={
        "x":{"type":"string","description":a},"y":{"type":"integer","description":b}},required=["x","y"])))
    for i,q in enumerate(qs):
        row=dict(group=["natural","explicit","missing"][i],query=q,status="clarify" if i==2 else "call",name=name)
        if i!=2:
            row["arguments"]=dict(x=values[2*i],y=values[2*i+1])
        rows.append(row)
for q in ["Deniz kaç derece?","Bugün maç var mı?","Bana bilmece sor","Ders çalışacağım","Ses düzeyini düşür"]:
    rows.append(dict(group="outside",query=q,status="no_call"))
if __name__=="__main__":
    (ROOT/"holdout-tools.json").write_text(json.dumps(tools,ensure_ascii=False,indent=2)+"\n")
    (ROOT/"holdout.jsonl").write_text("".join(json.dumps(row,ensure_ascii=False)+"\n" for row in rows))
