"""Python function registration and schema-guided argument parsing."""
import inspect
import json
import re
from copy import deepcopy
from datetime import date, datetime, timedelta
from types import UnionType
from typing import Annotated, Literal, Union, get_args, get_origin, get_type_hints
from zoneinfo import ZoneInfo

from jsonschema import Draft202012Validator as Schema

_TYPES = {str: "string", bool: "boolean", int: "integer", float: "number", type(None): "null"}


def field_schema(hint):
    origin, args = get_origin(hint), get_args(hint)
    if origin is Annotated:
        spec = field_schema(args[0])
        for meta in args[1:]:
            if isinstance(meta, str):
                spec["description"] = meta
        return spec
    if origin is Literal and args and all(type(x) in _TYPES for x in args):
        return {"enum": list(args)}
    if origin is list and len(args) == 1:
        return {"type": "array", "items": field_schema(args[0])}
    if origin in (Union, UnionType):
        return {"anyOf": [field_schema(t) for t in args]}
    if hint in _TYPES:
        return {"type": _TYPES[hint]}
    raise TypeError(f"Desteklenmeyen parametre tipi: {hint}")


def describe(fn, name, description):
    if not callable(fn):
        raise TypeError("Araç bir fonksiyon olmalı")
    name = fn.__name__ if name is None else name
    if not re.fullmatch(r"[\w.-]+", name):
        raise ValueError(f"Geçersiz araç adı: {name}")
    text = (description or inspect.getdoc(fn) or "").strip()
    if not text:
        raise ValueError(f"{name} için docstring veya description gerekli")
    properties, required = {}, []
    hints = get_type_hints(fn, include_extras=True)
    for key, param in inspect.signature(fn).parameters.items():
        if param.kind not in (param.KEYWORD_ONLY, param.POSITIONAL_OR_KEYWORD) or key not in hints:
            raise TypeError(f"{key} için adla çağrılabilen, tip belirtilmiş parametre gerekli")
        spec = field_schema(hints[key])
        if param.default is param.empty:
            required.append(key)
        else:
            default = json.loads(json.dumps(param.default, allow_nan=False))
            if not Schema(spec).is_valid(default):
                raise ValueError(f"{key} için varsayılan değer tipe uymuyor")
            spec["default"] = default
        properties[key] = spec
    return dict(name=name, description=text, parameters=dict(
        type="object", properties=properties, required=required, additionalProperties=False))


class Agent:
    """Register trusted Python signatures. Predict calls without running functions."""
    def __init__(self, *, threshold=None, k=3):
        self._catalog = {}
        self._router = None
        self._options = dict(threshold=threshold, k=k)

    def tool(self, fn=None, *, name=None, description=None):
        def register(func):
            spec = describe(func, name, description)
            key = spec["name"]
            if key in self._catalog:
                raise ValueError(f"Tekrarlanan araç: {key}")
            self._catalog[key] = spec
            self._router = None
            return func
        return register if fn is None else register(fn)

    def schemas(self):
        return deepcopy(list(self._catalog.values()))

    def predict(self, query, *, today=None):
        from turna import Router
        if not self._catalog:
            raise ValueError("Önce @agent.tool ile bir araç ekleyin")
        if self._router is None:
            self._router = Router(self.schemas(), **self._options)
        return self._router.route(query, today=today)


def _date(text, today):
    dates = re.findall(r"\b(?:bugün|yarın|öbür gün|\d{4}-\d{2}-\d{2})\b", text.lower())
    if len(dates) != 1:
        return None
    value = dates[0]
    if value[0].isdigit():
        try:
            return date.fromisoformat(value).isoformat()
        except ValueError:
            return None
    base = today or datetime.now(ZoneInfo("Europe/Istanbul")).date()
    return (base + timedelta(days={"bugün": 0, "yarın": 1, "öbür gün": 2}[value])).isoformat()


def infer(q, schema, today=None):
    """Conservative Turkish patterns. Unresolved required slots lead to clarification."""
    props = schema["properties"]
    values = {}
    quoted = re.findall(r'["“]([^"”]+)["”]', q)
    text = re.sub(r'["“][^"”]+["”]', " ", q)
    roles = {
        "origin": ("origin", "departure", "from_city", "kalkış"),
        "destination": ("destination", "arrival", "to_city", "varış"),
        "city": ("city", "şehir", "sehir"),
        "recipient": ("recipient", "alıcı"),
        "message": ("message", "mesaj", "query", "text", "title"),
        "date": ("date", "tarih", "departure_date"),
        "time": ("time", "saat"),
        "days": ("days", "gün"),
        "count": ("count", "quantity", "passengers", "adet"),
    }
    places = {
        "origin": r"\b([^\W\d_]+)['’](?:dan|den|tan|ten)\b",
        "destination": r"\b([^\W\d_]+)['’]y?[ae]\b",
        "city": r"\b([^\W\d_]+)(?:['’](?:da|de|ta|te)|\s+için)\b",
    }
    for key, spec in props.items():
        role = next((r for r, names in roles.items() if key in names), None)
        if role in ("origin", "destination", "city", "recipient"):
            hits = re.findall(places["destination" if role=="recipient" else role], text, re.I)
            if len(hits)==1:
                values[key] = hits[0]
        elif role == "date":
            day = _date(text, today)
            if day:
                values[key] = day
        elif role == "time":
            hits = re.findall(r"\b(?:[01]\d|2[0-3]):[0-5]\d\b", text)
            if len(hits)==1:
                values[key] = hits[0]
        elif role in ("days", "count"):
            unit = "gün(?:lük)?" if role == "days" else "adet|kişi(?:lik)?|tane"
            hits = re.findall(rf"(?<![-.,\d])(\d+)\s*(?:{unit})\b", text, re.I)
            if len(hits)==1:
                values[key] = int(hits[0])
        elif role == "message" and len(quoted)==1:
            values[key] = quoted[0]
        elif "enum" in spec:
            hits = [v for v in spec["enum"] if re.search(rf"(?<!\w){re.escape(str(v))}(?!\w)",text,re.I)]
            if len(hits)==1:
                values[key] = hits[0]
    return values
