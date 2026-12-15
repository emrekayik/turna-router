"""Single-user, in-memory clarification for Turna proposals."""
from copy import deepcopy
import re

from turna_sdk import infer
from turna_tr import lower, number, split_commands, NUMBER

QUESTIONS = {
    "origin": "Nereden?", "destination": "Nereye?", "city": "Hangi şehir?",
    "date": "Hangi tarih?", "time": "Saat kaçta?", "recipient": "Kime?",
    "message": "Mesaj metnini tırnak içinde yazar mısın?",
    "values": "Hangi sayılar?", "expression": "Hangi işlem?",
}
WORD = r"[^\W\d_]+"
PLACE = rf"{WORD}(?: {WORD})?"
DATE = r"(?:bugün|yarın|öbür gün|\d{4}-\d{2}-\d{2})"
ROUTE = rf"(?:{PLACE}['’](?:dan|den|tan|ten)(?: {PLACE}['’]y?[ae])?|{PLACE}['’]y?[ae])"
TIME = rf"(?:(?:saat )?\d{{1,2}}:\d{{2}}|(?:sabah|akşam|öğleden sonra|gece|saat) (?:saat )?{NUMBER}(?: buçuk)?)"


class Conversation:
    """Create a separate instance per user. Only one pending proposal is retained."""
    def __init__(self, router):
        self.router = router
        self.reset()

    def reset(self):
        self._pending = None
        self._city = None

    def _accept(self, name, args):
        validator = self.router.validators[name]
        spec = validator.schema
        props = spec["properties"]
        if not isinstance(args, dict) or set(args) - props.keys():
            raise ValueError("Bilinmeyen parametre")
        for key, value in args.items():
            if not validator.evolve(schema=props[key]).is_valid(value):
                raise ValueError(f"Geçersiz değer {key}")
        missing = [key for key in spec.get("required", []) if key not in args]
        out = dict(backend="bilge", candidates=[], extractor="conversation")
        if missing:
            self._pending = (name, deepcopy(args))
            key = missing[0]
            label = props[key].get("description") or key
            return dict(out, status="clarify", tool=name, partial=deepcopy(args), missing=missing,
                        question=QUESTIONS.get(key, f"{label} için hangi değeri kullanayım?"))
        if not validator.is_valid(args):
            raise ValueError("Parametreler birlikte şemaya uymuyor")
        self.reset()
        if self.router.builtin and name == "get_weather":
            self._city = args["city"]
        return dict(out, status="call", call=dict(name=name, arguments=deepcopy(args)))

    def fill(self, **values):
        """Explicitly supply or correct named parameters, preserving state on error."""
        if not self._pending or not values:
            raise ValueError("Bekleyen bir çağrı ve parametre gerekli")
        name, args = self._pending
        return self._accept(name, {**args, **values})

    def _reply(self, q, today):
        name, args = self._pending
        spec = self.router.validators[name].schema
        missing = [key for key in spec["required"] if key not in args]
        key = missing[0]
        text = lower(q)
        if re.fullmatch(rf"(?:{DATE} )?{ROUTE}(?: {DATE})?|{DATE}|{TIME}", text):
            values = infer(q, spec, today)
            # Never silently replace previously supplied fields.
            if values and not (values.keys() & args.keys()):
                return values
            return {}
        if key == "values" and re.fullmatch(r"-?\d+(?: +-?\d+)+", q):
            return {key: list(map(int, q.split()))}
        if key == "expression" and re.fullmatch(r"[0-9 +*/.,-]+", q):
            return {key: q}
        if spec["properties"][key].get("type") == "integer" and number(text) is not None:
            return {key: number(text)}
        quoted = re.fullmatch(r'"([^"]+)"|“([^”]+)”', q)
        if quoted and key not in ("date", "time"):
            return {key: quoted[1] or quoted[2]}
        if key in ("origin", "destination", "recipient", "city") and re.fullmatch(WORD, q):
            if text not in {"evet","hayır","selam","merhaba","teşekkürler","tamam","bilmem","geç"}:
                return {key: q}
            return {}
        return None

    def send(self, query, *, today=None):
        if not isinstance(query, str) or not query.strip() or len(query)>1500 or len(split_commands(query)) != 1:
            raise ValueError("Tur başına tek bir komut gerekli")
        q = query.strip()
        text = lower(q).rstrip(" .!?")
        if re.search(r"\b(?:vazgeçtim|istemiyorum|kurma|gönderme|yazma|hesaplama|iptal|sıfırla)\b", text):
            self.reset()
            return dict(backend="bilge", status="no_call", candidates=[], reason="Bağlam temizlendi")
        if self._pending:
            reply = self._reply(q, today)
            if reply is not None:
                if reply:
                    try:
                        return self.fill(**reply)
                    except ValueError:
                        pass
                return dict(self._accept(*self._pending), reason="Yanıtı doğrulayamadım")
        if self._city:
            change = re.fullmatch(rf"({PLACE}) için (?:de |da )?bak[.!?]?", q, re.I)
            if change and not re.search(r"\b(?:yarın|bugün|gün|peki)\b", lower(change[1])):
                return self._accept("get_weather", {"city": change[1]})
            if re.fullmatch(rf"(?:peki )?{DATE}(?: için (?:de |da )?bak)?", text):
                return dict(backend="bilge", status="no_call", candidates=[],
                            reason="Yerleşik hava aracı tarih parametresini desteklemiyor")
        result = self.router.route(q, today=today, include_partial=True)
        self.reset()
        if result["status"] == "call":
            call = result["call"]
            if self.router.builtin and call["name"] == "get_weather":
                self._city = call["arguments"]["city"]
        elif result.get("missing") and "partial" in result:
            enriched = self._accept(result["tool"], result["partial"])
            result["question"] = enriched["question"]
        return result
