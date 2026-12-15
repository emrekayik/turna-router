"""Bounded Turkish multi-step proposals. Never invoke an external function."""
import re
from turna_plan import Result, ToolPlan
from turna_tr import lower

_SEPARATOR = re.compile(
    r'(?P<quote>"[^"]*"|“[^”]*”)|(?P<bad>["“”])|'
    r'(?P<next>\s*[,;]?\s*\b(?:ve sonra|ardından|daha sonra|sonra)\b[ ,]*)|'
    r'(?P<parallel>;|\n|\bve ayrıca\b)|,(?=\s*(?:eğer\s+)?yağmur\b)', re.I)
_RAIN = re.compile(r'^(?:eğer\s+)?yağmur\s+(yağacaksa|yağarsa|varsa|yağmayacaksa|yağmazsa|yoksa)[, ]+(.+)$', re.I)
_STAT = re.compile(r'(?:(?:bunların|onların|sonuçların|değerlerin|sıcaklıkların|listenin) )?'
                   r'(ortalamasını|medyanını|ortancasını) (?:hesapla|bul|al|ver)', re.I)
_REMINDER = re.compile(r'(?:saat )?([01]?\d:\d\d|2[0-3]:\d\d)(?:[’\x27]?[ae]| için)? '
                       r'(.+?) hatırlatıcısı (?:kur|oluştur|ayarla)', re.I)


def split_steps(query):
    if not isinstance(query, str) or not 1 <= len(query) <= 1500 or "::" in query:
        raise ValueError("1–1500 karakterlik doğal dil komutu gerekli")
    start, ordered, parts = 0, False, []
    for m in _SEPARATOR.finditer(query):
        if m["quote"]:
            continue
        if m["bad"]:
            raise ValueError("Tırnakları kontrol edin")
        parts.append((query[start:m.start()].strip(), ordered))
        ordered = m["parallel"] is None
        start = m.end()
    parts.append((query[start:].strip(), ordered))
    if not 2 <= len(parts) <= 8 or not all(q for q, _ in parts):
        raise ValueError("2–8 adımı ‘sonra’, ‘ardından’ veya noktalı virgülle ayırın")
    return parts


def build_plan(router, query, *, today=None, outputs=None):
    from turna import STRING, TIME, tool
    catalog = dict(router.tools)
    if router.builtin:
        catalog["set_reminder"] = tool("set_reminder", "Hatırlatıcı kur", {
            "time": dict(type="string", pattern=f"^{TIME}$"), "message": STRING})
        outputs = {"get_weather": {"rain": ("rain",), "values": ("temperatures",)}}
    plan = ToolPlan(catalog)
    previous = last = None
    for i, (clause, ordered) in enumerate(split_steps(query), 1):
        step = f"s{i}"
        clause = clause.rstrip(".!?").strip()
        bindings = (outputs or {}).get(last, {})
        condition = _RAIN.fullmatch(clause)
        when, equals = None, True
        if condition:
            if "rain" not in bindings:
                raise ValueError("Yağmur koşulu için önce hava verisi gerekli")
            when = Result(previous, tuple(bindings["rain"]))
            equals = lower(condition[1]) in ("yağacaksa", "yağarsa", "varsa")
            clause = condition[2].strip()
        plain = re.sub(r'"[^"]*"|“[^”]*”', '', clause)
        if re.search(r'\b(?:eğer|yoksa|ise|veya|aksi|değilse|iptal|vazgeçtim|istemiyorum|(?!bursa\b)\w{2,}(?:sa|se))\b', lower(plain)):
            raise ValueError(f"{i}. adımdaki koşul veya seçenek belirsiz")
        stat = _STAT.fullmatch(clause)
        clause = re.sub(r"^((?:[Ss]aat )?\d{1,2})\.(\d{2})\b", r"\1:\2", clause)
        reminder = _REMINDER.fullmatch(clause) if router.builtin else None
        text = clause
        if stat:
            if "values" not in bindings:
                raise ValueError("Önceki araç için sayı listesi yolu gerekli")
            text = "Ortalama hesapla" if lower(stat[1]) == "ortalamasını" else "Medyan hesapla"
        elif reminder:
            text = f"Saat {reminder[1].zfill(5)} için alarm kur"
        elif router.builtin:
            weather = re.fullmatch(r"([^\W\d_]+)(?:['’](?:daki|deki|taki|teki|da|de|ta|te|nın|nin|nun|nün|ın|in|un|ün)| için)? (?:hava durumunu|hava durumu|sıcaklıkları)(?: öğren| getir| sorgula)?",clause,re.I)
            if weather:
                text = weather[1] + " hava durumu"
        result = router.route(text, today=today, include_partial=True)
        if stat:
            if result["status"] != "clarify" or len(result.get("missing", [])) != 1 or "partial" not in result:
                raise ValueError("Sayısal işlem için tek bir eksik liste bekleniyor")
            name, key = result["tool"], result["missing"][0]
            if catalog[name]["parameters"]["properties"][key].get("type") != "array":
                raise ValueError("Seçilen araç bir liste beklemiyor")
            expected = "mean" if lower(stat[1]) == "ortalamasını" else "median"
            if router.builtin and name != expected:
                raise ValueError("Sayısal işlem belirsiz")
            args = {**result["partial"], key: Result(previous, tuple(bindings["values"]))}
        elif result["status"] == "call":
            name, args = result["call"]["name"], result["call"]["arguments"]
            if reminder:
                if name != "set_alarm" or args.get("time") != reminder[1].zfill(5):
                    raise ValueError("Hatırlatıcı saati doğrulanamadı")
                name, args = "set_reminder", dict(time=args["time"], message=reminder[2].strip(' "“”'))
            elif "hatırlatıcı" in lower(plain) and router.builtin:
                raise ValueError("Hatırlatıcı için saat ve metin gerekli")
        else:
            raise ValueError(f"{i}. adım için araç veya parametreler belirsiz")
        plan.add(step, name, args, after=previous if ordered else None, when=when, equals=equals)
        previous, last = step, name
    return plan
