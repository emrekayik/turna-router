"""Evaluate full Turkish plans without calling tools."""
import json
from pathlib import Path
from turna import Router

CASES = [
    ("İstanbul'daki hava durumunu öğren, yağmur yağacaksa saat 08.00'e şemsiye hatırlatıcısı kur", "İstanbul", True, "08:00", "şemsiye"),
    ("Ankara için hava durumu, yağmur yoksa 15:00 için yürüyüş hatırlatıcısı kur", "Ankara", False, "15:00", "yürüyüş"),
    ("İzmir hava durumu ardından yağmur varsa 09:30 için mont hatırlatıcısı oluştur", "İzmir", True, "09:30", "mont"),
    ("Van hava durumu, yağmur yağmazsa saat 18:45 için koşu hatırlatıcısı kur", "Van", False, "18:45", "koşu"),
    ("Bursa hava durumu, eğer yağmur yağarsa 07:00 için taksi hatırlatıcısı kur", "Bursa", True, "07:00", "taksi"),
    ("Trabzon'da hava durumunu öğren, yağmur yağmayacaksa 10:20 için piknik hatırlatıcısı kur", "Trabzon", False, "10:20", "piknik"),
]
STATS = [
    ("İzmir için sıcaklıkları getir, sonra ortalamasını hesapla", "İzmir", "mean"),
    ("Kars için sıcaklıkları getir ardından medyanını bul", "Kars", "median"),
    ("Ankara sıcaklıkları getir sonra bunların ortalamasını al", "Ankara", "mean"),
    ("Mersin için sıcaklıkları getir, daha sonra ortancasını hesapla", "Mersin", "median"),
]
PAIRS = [
    ("Van hava durumu; 09:20 alarm kur","Van","09:20",False),
    ("Ankara hava durumu ve ayrıca 18:15 alarm kur","Ankara","18:15",False),
    ("Kars hava durumu ardından 07:40 alarm kur","Kars","07:40",True),
    ("Bursa hava durumu, sonra 12:30 alarm kur","Bursa","12:30",True),
]
REJECT = [
    "Ankara hava durumu, yağmur varsa alarm kur",
    "Alarm kur sonra medyanını bul",
    "Van hava durumu sonra sıcaksa 09:20 alarm kur",
    "09:30 alarm kur, yağmur varsa 08:15 alarm kur",
    "İzmir hava durumu sonra 23:10 alarm kurma",
    "Trabzon hava durumu sonra 28:79 alarm kur",
]


def run(router):
    rows = []
    for q, city, cond, time, message in CASES:
        rows.append((q,city,"set_reminder",dict(time=time,message=message),True,cond))
    for q, city, op in STATS:
        rows.append((q,city,op,dict(values=[2,5,8]),True,None))
    for q, city, time, ordered in PAIRS:
        rows.append((q,city,"set_alarm",dict(time=time),ordered,None))
    rows.extend((q,None,None,None,None,None) for q in REJECT)
    for q,city,name,args,ordered,cond in rows:
        error = None
        try:
            plan = router.autoplan(q)
        except ValueError as exc:
            ok = name is None
            error = str(exc)
        else:
            try:
                calls = plan.ready()
                ok = bool(name and len(calls)==(1 if ordered else 2) and
                          calls[0]==dict(id="s1",name="get_weather",arguments=dict(city=city)) and
                          plan.ready({"s1":{"rain":cond,"temperatures":[2,5,8]}})==[dict(id="s2",name=name,arguments=args)])
                if cond is not None:
                    ok = ok and not plan.ready({"s1":{"rain":not cond}})
            except ValueError as exc:
                ok, error = False, str(exc)
        yield dict(query=q,ok=ok,reason=error)


if __name__ == "__main__":
    results = list(run(Router()))
    for row in results:
        print(json.dumps(row, ensure_ascii=False))
    print(sum(row["ok"] for row in results), "/", len(results))
