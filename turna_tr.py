"""Bounded Turkish number, time and command normalization."""
import re

ONES = "sıfır bir iki üç dört beş altı yedi sekiz dokuz".split()
TENS = "sıfır on yirmi otuz kırk elli altmış yetmiş seksen doksan".split()
UNITS = set(ONES + TENS + ["yüz", "bin"])
NUMBER_WORD = "(?:" + "|".join(sorted(UNITS)) + ")"
NUMBER = rf"(?:\d+|{NUMBER_WORD}(?:\s+{NUMBER_WORD})*)"


def lower(s):
    return s.translate(str.maketrans("İI", "iı")).lower()


def number(text):
    """Turkish nonnegative integers below one million."""
    text = lower(text.strip())
    if text.isdecimal() and len(text)<=9:
        return int(text)
    if text=="sıfır":
        return 0

    def group(words):
        value = 0
        if "yüz" in words:
            i = words.index("yüz")
            if i>1 or (i==1 and words[0] not in ONES[1:]):
                return None
            value = 100*(ONES.index(words[0]) if i else 1)
            words = words[i+1:]
        if words and words[0] in TENS[1:]:
            value += TENS.index(words[0])*10
            words = words[1:]
        if words and words[0] in ONES[1:]:
            value += ONES.index(words[0])
            words = words[1:]
        return None if words else value

    words = text.split()
    if not words or words.count("bin")>1:
        return None
    if "bin" not in words:
        return group(words)
    i = words.index("bin")
    hi = group(words[:i]) if i else 1
    lo = group(words[i+1:])
    return None if hi is None or lo is None else hi*1000+lo


def clock_time(text):
    text = lower(text)
    digits = re.findall(r"\b(?:[01]?\d|2[0-3]):[0-5]\d\b",text)
    if digits:
        return digits[0].zfill(5) if len(digits)==1 else None
    matches = re.findall(rf"\b(sabah|akşam|öğleden sonra|gece|saat)\s+(?:saat\s+)?({NUMBER})(?:\s+(buçuk))?\b",text)
    if len(matches)!=1:
        return None
    part,word,half = matches[0]
    hour = number(word)
    if hour is None or hour>23:
        return None
    if part in ("akşam","öğleden sonra") and 0<hour<12:
        hour += 12
    if part=="gece" and hour==12:
        hour = 0
    return f"{hour:02d}:" + ("30" if half else "00")


def split_commands(text):
    """Split explicit independent commands. Preserve quoted strings and JSON."""
    if "::" in text:
        return [text]
    parts, start = [], 0
    for m in re.finditer(r'"[^"]*"|“[^”]*”|;|\n|\bve ayrıca\b',text,re.I):
        if m[0][0] in '"“':
            continue
        parts.append(text[start:m.start()].strip())
        start = m.end()
    parts.append(text[start:].strip())
    return [part for part in parts if part]


def alias_value(text, spec):
    """Read explicit, developer-supplied suffix aliases such as 'GB RAM'."""
    aliases = spec.get("x-turna-aliases", [])
    if not aliases:
        return None
    candidates = []
    for alias in aliases:
        label = re.escape(lower(alias))
        if spec.get("type") in ("integer", "number"):
            pattern = rf"(?<![\w.,-])({NUMBER})\s+{label}(?!\w)"
            for token in re.findall(pattern,lower(text)):
                n = number(token)
                if n is not None:
                    candidates.append(n)
        elif spec.get("type") == "string":
            pattern = rf'["“]([^"”]+)["”]\s+{label}(?!\w)'
            candidates.extend(re.findall(pattern,text,re.I))
    return candidates[0] if len(candidates)==1 else None


# General unit vocabulary for numeric fields. Only bind a number next to a unit.
UNIT_GROUPS = (
    ({"bellek","ram","sistem belleği"},r"(?:gb\s+)?ram"),
    ({"depolama","disk","disk kapasitesi"},r"(?:gb\s+)?(?:ssd|disk|depolama)"),
    ({"misafir sayısı","katılımcı sayısı","kişi sayısı","yolcu sayısı","kontenjan"},r"kişi"),
    ({"süre","dakika","süre dakika"},r"(?:dk|dakika)"),
    ({"ağırlık","kilogram","kilo"},r"(?:kilo|kg|kilogram)"),
    ({"mesafe","kilometre"},r"(?:km|kilometre)"),
    ({"ücret","fiyat","tutar","bütçe"},r"(?:tl|lira)"),
)


def unit_value(q,label):
    for labels,pattern in UNIT_GROUPS:
        if lower(label) in labels:
            hits=re.findall(rf"(?<![\w.,-])({NUMBER})\s*{pattern}(?:lik|lık|luk|lük|li|lı|lu|lü|ya|ye)?(?!\w)",lower(q))
            if hits:
                return number(hits[0]) if len(hits)==1 else None
    return None


def quoted_modifier(q,label):
    """Accept a quoted value immediately before a Turkish inflection of its label."""
    root=lower(label.strip())
    if len(root)<3:
        return None
    softened=root[:-1]+{"p":"b","ç":"c","t":"d","k":"ğ"}.get(root[-1],root[-1])
    roots="|".join(re.escape(r) for r in sorted({root,softened}))
    suffix=r"(?:lar|ler)?(?:[sy]?[ıiuü]|[ıiuü]n|l[ıiuü])?(?:n?[dt][ae]n?|n?[ıiuü]|n?[ıiuü]n|[ny]?[ae])?"
    tokens=re.findall(r'["“]([^"”]+)["”]\s+([^\W\d_]+)',q)
    hits=[v for v,word in tokens if re.fullmatch(rf"(?:{roots}){suffix}",lower(word))]
    return hits[0] if len(hits)==1 else None


def contextual_number(q,label):
    """Normalize bounded quantities and ordinal expressions with named units."""
    text=lower(q)
    key=lower(label)
    if key in {"üst sınır","en çok fiyat","maksimum fiyat","bütçe"}:
        matches=re.findall(rf"\b(?:en fazla|en çok|azami|maksimum)\s+({NUMBER})(?!\w)",text)
    elif key in {"alt sınır","en az fiyat","minimum fiyat"}:
        matches=re.findall(rf"\b(?:en az|asgari|minimum)\s+({NUMBER})(?!\w)",text)
    elif key.endswith(" numarası"):
        noun=key.removesuffix(" numarası")
        stem=noun[:-1]+"ğ" if noun.endswith("k") else noun
        matches=re.findall(rf"(?<![\w.,-])({NUMBER})(?:\.|\s+numaralı|\s+nolu)\s+(?:{re.escape(noun)}|{re.escape(stem)})\w*\b",text)
    else:
        return None
    return number(matches[0]) if len(matches)==1 else None


def named_modifier(q,label):
    """Look for a proper name adjacent to an inflected field or a source suffix."""
    key=lower(label)
    # Restrict bare nouns to roles with an unambiguous compound. A capital at
    # sentence start alone does not establish that a word is a proper name.
    if key not in {"restoran","istasyon","otel","dergi","grup","konu","kalkış noktası"}:
        return None
    if re.search(r'(?<!\w)'+re.escape(key)+r'\s*(?:[:=]|["“])',lower(q)):
        return None
    exclusions={"bir","bu","şu","her","için","ve","bugün","yarın","ara","bul","bana",
                "lütfen","birkaç","en","sadece","kişilik","yeni","hangi","güzel","son","kaç"}
    suffix=r"(?:lar|ler)?(?:[sy]?[ıiuü]|[ıiuü]n|l[ıiuü])?(?:n?[dt][ae]n?|n?[ıiuü]|n?[ıiuü]n|[ny]?[ae])?"
    heads=[] if key=="konu" else [key]
    if key=="grup":
        heads.append("konser")
    if key=="konu":
        heads.append("kurs")
    candidates=[]
    for m in re.finditer(r"(?=\b([^\W\d_]+)\s+([^\W\d_]+)\b)",q):
        word,head=m.groups()
        if lower(word) in exclusions or (not word[0].isupper() and key!="konu"):
            continue
        if any(re.fullmatch(re.escape(h)+suffix,lower(head)) for h in heads):
            candidates.append(word)
    if not candidates and key in {"istasyon","restoran","otel","kalkış noktası"}:
        candidates=[s for s in re.findall(r"\b([^\W\d_]+)['’](?:dan|den|tan|ten)\b",q,re.I)
                    if s[0].isupper() and lower(s) not in exclusions]
    return candidates[0] if len(candidates)==1 else None
