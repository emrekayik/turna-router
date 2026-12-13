from datetime import date
from turna import Agent

agent = Agent()

@agent.tool
def search_flights(origin: str, destination: str, date: str):
    """İki şehir arasında uçak bileti ve uçuş ara."""

@agent.tool
def weather(city: str, days: int = 1):
    """Bir şehrin hava durumunu ve yağmur tahminini getir."""

@agent.tool
def send_message(recipient: str, message: str):
    """Bir kişiye yazılı mesaj gönder."""

if __name__ == "__main__":
    cases = ["Yarın İstanbul'dan Ankara'ya uçak bileti bul",
                  "Bursa'da 3 günlük hava durumu", 'Ece’ye “Yoldayım” mesaj gönder',
                  "Yarın Ankara'ya uçak bileti bul", "Bir şiir oku"]
    expected = [
        ("call", "search_flights", {"origin":"İstanbul","destination":"Ankara","date":"2026-12-14"}),
        ("call", "weather", {"city":"Bursa","days":3}),
        ("call", "send_message", {"recipient":"Ece","message":"Yoldayım"}),
        ("clarify", None, None),
        ("no_call", None, None),
    ]
    for query, (status, name, args) in zip(cases, expected, strict=True):
        result = agent.predict(query, today=date(2026,12,13))
        print(query, result, flush=True)
        assert result["status"] == status
        if name:
            assert result["call"] == {"name":name, "arguments":args}
        if status == "clarify":
            assert result["missing"] == ["origin"]
