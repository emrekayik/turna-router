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
