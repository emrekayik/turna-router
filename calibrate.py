"""Fit one temperature on a dedicated split. Evaluate without touching routing thresholds."""
import json
import torch
from turna_slots import Encoder, Heads, INTENTS, REV, ROOT
from hashlib import sha256

# Per class, eight calibration requests followed by five independent evaluation requests.
REQUESTS = {
    "no_call": [
        "Yağmur nasıl oluşuyor", "En iyi alarm sesleri neler", "Mesajlaşma nedir",
        "Ortalama yaşam süresi neden uzadı", "Kutup yıldızını anlat", "Çay demle",
        "Havaalanı nerede", "Listeyi sil",
        "Alarm saatinin tarihini anlat", "Medyanın tanımı nedir", "Bugün günlerden hangisi",
        "Bana bir ressam öner", "Arkadaşıma ne yazabilirim"
    ],
    "get_weather": [
        "Iğdır için bugünkü tahmin ne", "Yarın Bolu karlı mı", "Hava Gaziantep'te kaç derece",
        "Dışarısı ne kadar soğuk", "Yakında Adana'da yağış var mı", "Artvin'de güneş açacak mı",
        "Afyon hava raporunu oku", "Şile'de rüzgar olacak mı",
        "Akşam Çorum'da yağmur bekleniyor mu", "Diyarbakır hava tahmini lütfen",
        "Muğla'da mont gerekir mi", "Bana Uşak'ın sıcaklığını söyle", "Samsun bugün bulutlu mu"
    ],
    "set_alarm": [
        "Yedi buçukta kaldır", "Yarın 06:16 için alarm istiyorum", "Gece 03:21'de beni uyandır",
        "11:09'a alarm koyar mısın", "Ders için alarmı 09:42 yap", "Saat 14:28'de çalsın",
        "Beşe çeyrek kala uyandır", "Sabah için bir alarm ayarla",
        "Erken kalkmam lazım 05:46'da uyandır", "Öğleden sonra ikiye alarm koy",
        "07:11 uyanma alarmı", "15:19'da alarmım çalsın", "Beni dokuzda kaldırır mısın"
    ],
    "send_message": [
        "Ozan'a az kaldı yaz", "Jale'ye merhaba diye ilet", "Mesaj atacağım, alıcı Suat",
        "Duru'ya 'geciktim' gönder", "Musa'ya eve geçtim diye mesaj bırak", "Selin'e bir mesaj yollar mısın",
        "Annemlere iyiyim yaz", "Aybüke'ye mesajım şu, bekleyin",
        "Yağız'a yoldayım diye haber ver", "Deniz'e 'bitti' mesajı yolla", "Fatih'e adres değişti yaz",
        "Beste'ye tamamdır diye mesaj ilet", "Ege'ye yazabilir misin"
    ],
    "calculate": [
        "39 çarpı 42 kaçtır", "107 - 29 sonucunu göster", "Yetmişi beşe böl",
        "5*18+41 hesabını yap", "93 ile 15'i topla", "144 bölü 3", "6'nın karesi kaç",
        "Şunu hesaplayabilir misin 22+16",
        "83'ten 12 çıkar", "12 kere 17 eder kaç", "82 / 2 işleminin sonucu", "36 artı 56 kaç",
        "Bana 19*12 değerini bul"
    ],
    "mean": [
        "Sayılar 9 41 62, ortalamaları", "4 ile 14'ün aritmetik ortalaması", "10 17 39 için ortalama kaç",
        "Ortalama istiyorum, 7 20 11", "Bu notların ortalamasını bul 65 70 88", "21 31 12 ortalama al",
        "Ortalama değerini hesaplar mısın", "12 8 7 toplamını üçe bölerek ortalama al",
        "Puanlar 80 60 75 ortalamam ne", "Aritmetik ortalama lazım 10 34 55", "1 11 21 ortalama nedir",
        "4 16 19 için ortalamayı ver", "Şunların ortalamasına bak 5 60 93"
    ],
    "median": [
        "Ortanca değeri seç 5 14 1", "7 22 36 medyan kaç", "Sıralayıp ortancayı al 19 8 6",
        "Medyan hesabı yap 3 28 41", "Şunların medyanını söyle 6 26 36",
        "Ortanca sayıyı ver", "Bir medyan hesaplar mısın", "Dizinin medyanı nedir 3 45 5",
        "Medyanı istiyorum 13 23 8", "Bu serinin ortancası kaç 91 17 38", "2 44 7 için medyan bul",
        "Sayılar 49 15 16 ortanca hangisi", "Medyan değeri lazım 25 14 63"
    ]
}


def samples():
    from dataset import examples
    from schema_compare import evaluation_queries, rows
    from schema_data import normalize
    seen = {normalize(q) for q in evaluation_queries()}
    seen.update(normalize(q) for q, _, _ in examples())
    seen.update(normalize(q) for _, q, _, _ in rows())
    data = []
    for index, name in enumerate(INTENTS):
        if len(REQUESTS[name]) != 13:
            raise ValueError(name)
        for i, q in enumerate(REQUESTS[name]):
            if normalize(q) in seen:
                raise ValueError(q)
            seen.add(normalize(q))
            data.append((q, index, i < 8))
    return data


def metrics(logits, labels, temperature):
    scores = logits / temperature
    probs = scores.softmax(1)
    confidence, pred = probs.max(1)
    correct = (pred == labels).double()
    bins = (confidence * 10).long().clamp(max=9)
    ece = sum(abs((confidence - correct)[bins == i].sum().item()) for i in range(10)) / len(labels)
    brier = (probs - torch.nn.functional.one_hot(labels, len(INTENTS))).square().sum(1).mean()
    return dict(size=len(labels), hits=int(correct.sum()), ece=round(ece, 5),
                nll=round(torch.nn.functional.cross_entropy(scores, labels).item(), 5),
                brier=round(brier.item(), 5))


def fit(logits, labels):
    temperatures = [i / 20 for i in range(10, 201)]
    return min(temperatures, key=lambda t: torch.nn.functional.cross_entropy(logits / t, labels).item())


def run():
    torch.set_num_threads(2)
    data = samples()
    encoder, heads = Encoder(), Heads()
    logits = []
    for start in range(0, len(data), 14):
        batch = encoder.encode([q for q, _, _ in data[start:start+14]])
        logits.extend(heads.intent_logits(v) for v, _ in batch)
    x = torch.stack(logits).double()
    labels = torch.tensor([label for _, label, _ in data])
    train = torch.tensor([flag for _, _, flag in data])
    t = fit(x[train], labels[train])
    report = dict(temperature=t, revision=REV, heads_sha256=sha256((ROOT/"heads.safetensors").read_bytes()).hexdigest())
    for split, mask in (("fit", train), ("evaluation", ~train)):
        report[split] = {key: metrics(x[mask], labels[mask], temp)
                         for key, temp in (("before", 1.), ("after", t))}
    return report


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
