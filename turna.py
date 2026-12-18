"""Turna: tek çağrılı Türkçe araç yönlendirici. Dış araçları çalıştırmaz."""
import argparse
import json
import os
import re
import sys
from pathlib import Path
from statistics import mean, median

from jsonschema import Draft202012Validator as Schema

from turna_sdk import Agent, infer

from turna_policy import MODEL, REV, model_source, notice_text, usage_notice


def tool(name, description, fields, required=None):
    return dict(name=name, description=description, parameters=dict(
        type="object", properties=fields, additionalProperties=False,
        required=list(fields) if required is None else required))


STRING = dict(type="string", minLength=1)
NUMBERS = dict(type="array", items=dict(type="number"), minItems=2)
EXPR = r"[0-9]+(?:[.,][0-9]+)?(?:\s*[-+*/]\s*[0-9]+(?:[.,][0-9]+)?)+"
TIME = r"(?:[01]\d|2[0-3]):[0-5]\d"
TOOLS = [
    tool("get_weather", "Şehir için hava durumu, sıcaklık, yağmur. Hava nasıl?", {"city": STRING}),
    tool("set_alarm", "Belirli bir saat için alarm kur, beni uyandır.", {
        "time": dict(type="string", pattern=f"^{TIME}$"), "label": STRING}, ["time"]),
    tool("send_message", "Bir kişiye mesaj gönder veya yaz.", {"recipient": STRING, "message": STRING}),
    tool("calculate", "Aritmetik işlem hesapla, kaç eder?", {
        "expression": dict(type="string", pattern=f"^{EXPR}$")}),
    tool("mean", "Sayıların aritmetik ortalamasını bul.", {"values": NUMBERS}),
    tool("median", "Sayıların medyanını, ortancasını bul.", {"values": NUMBERS}),
]


class Bilge:
    def __init__(self, documents, shared=None):
        from sentence_transformers import SentenceTransformer
        self.model = shared if shared is not None else SentenceTransformer(
            model_source(), revision=REV,
            trust_remote_code=True, model_kwargs={"dtype":"auto"})
        self.docs = self.model.encode_document(documents, normalize_embeddings=True, convert_to_tensor=True, show_progress_bar=False)

    def extract(self, query, properties):
        from turna_slots import Encoder
        from turna_slots.schema import Probe, read_fields
        if not hasattr(self,"probe"):
            variant = os.getenv("TURNA_SCHEMA", "default")
            if variant not in ("default", "10k"):
                raise ValueError("TURNA_SCHEMA default veya 10k olmalı")
            self.probe = Probe(variant)
            self.tokens = Encoder(shared=self.model)
        return read_fields(self.tokens,self.probe,query,properties)

    def scores(self, query):
        vector = self.model.encode_query([query], normalize_embeddings=True, convert_to_tensor=True, show_progress_bar=False)[0]
        return (self.docs.float() @ vector.float()).tolist()


class Router:
    def __init__(self, tools=None, k=3, threshold=None, *, shared=None, calibrate=False):
        self.builtin = tools is None
        if calibrate and not self.builtin:
            raise ValueError("Kalibrasyon yalnızca yerleşik araçlarla kullanılabilir")
        catalog = TOOLS if tools is None else tools
        self.tools = {}
        self.validators = {}
        if not catalog or k < 1:
            raise ValueError("Araç listesi veya k geçersiz")
        for item in catalog:
            t = item.get("function", item)
            name = t["name"]
            if name in self.tools or not re.fullmatch(r"[\w.-]+", name):
                raise ValueError(f"Geçersiz veya tekrarlanan araç: {name}")
            spec = t["parameters"]
            Schema.check_schema(spec)
            if spec.get("type") != "object" or "properties" not in spec:
                raise ValueError("Nesne şeması ve properties gerekli")
            self.tools[name] = t
            self.validators[name] = Schema(spec)
        self.k = k
        self.adaptive = threshold is None and not self.builtin
        self.threshold = threshold if threshold is not None else (0.35 if self.builtin else 0.46)
        if self.builtin:
            from turna_slots import Encoder, Heads
            self.heads = Heads()
            self.temperature = self.heads.calibration_temperature() if calibrate else None
            self.encoder = Encoder(shared=shared)
        else:
            docs = [f"{t['description']} {n} {' '.join(t['parameters']['properties'])}" for n,t in self.tools.items()]
            self.encoder = Bilge(docs, shared=shared)

    def autoplan(self, query, *, today=None, outputs=None):
        from turna_flow import build_plan
        return build_plan(self, query, today=today, outputs=outputs)

    def session(self):
        from turna_dialog import Conversation
        return Conversation(self)

    def route(self, query, *, today=None, include_partial=False):
        q = query.strip()
        out = dict(backend="bilge", status="no_call", candidates=[])
        if not q or re.search(r"\b(?:kurma|gönderme|yazma|hesaplama|vazgeçtim|istemiyorum)\b", q, re.I):
            return out
        if self.builtin:
            from turna_slots import arguments
            out["extractor"] = "bilge-token"
            try:
                encoded = self.encoder.encode([q])[0]
            except ValueError as e:
                return dict(out, status="clarify", reason=str(e))
            if not len(encoded[0]):
                return out
            probs, tags = self.heads.predict(encoded)
            if self.temperature is not None:
                scaled = {name: p ** (1 / self.temperature) for name, p in probs.items()}
                best = max(scaled, key=scaled.get)
                out["intent"] = dict(name=best, confidence=round(scaled[best] / sum(scaled.values()), 6))
            scores = [probs[n] for n in self.tools]
            if probs["no_call"] >= max(scores):
                return out
        else:
            scores = self.encoder.scores(q.split("::",1)[0].strip())
        ranked = sorted(zip(self.tools, scores), key=lambda x: -x[1])
        out["candidates"] = [dict(name=n, score=round(s, 4)) for n,s in ranked[:self.k]]
        name, score = ranked[0]
        parsed = None
        spec = self.tools[name]["parameters"]
        if not self.builtin and "::" not in q:
            parsed = infer(q,spec,today)
            unknown = {k:v for k,v in spec["properties"].items()
                       if k not in parsed and v.get("description")}
            if unknown and score >= (0.40 if self.adaptive else self.threshold):
                out["extractor"] = "bilge-schema"
                try:
                    parsed.update(self.encoder.extract(q, unknown))
                except ValueError as e:
                    return dict(out,status="clarify",reason=str(e))
        if score < self.threshold:
            # A well-separated match with two grounded fields can support a weaker score.
            if not self.adaptive or score < 0.40 or "::" in q or (len(ranked)>1 and score-ranked[1][1] < 0.10):
                return out
            if len(parsed) < 2 or not self.validators[name].is_valid(parsed):
                return out
        out["status"] = "clarify"
        if len(ranked)>1 and score-ranked[1][1] < 0.015:
            return dict(out, reason="Araç seçimi belirsiz")
        if self.builtin and name in ("mean","median") and re.search(r"\b(?:ortalama\w*|medyan\w*)\b.*\bve\b.*(?:medyan|ortalama)", q, re.I):
            return dict(out, reason="Tek işlem belirtin")
        if self.builtin:
            args = arguments(q,tags,self.tools[name]["parameters"]["properties"])
            if name == "set_alarm":
                from turna_tr import clock_time
                at = clock_time(q)
                if at:
                    args["time"] = at
        elif "::" in q:
            try:
                args = json.loads(q.split("::",1)[1])
            except ValueError:
                return dict(out, tool=name, reason="Geçersiz JSON")
        else:
            out.setdefault("extractor","turkish-patterns")
            args = parsed
        schema = self.tools[name]["parameters"]
        if not isinstance(args,dict) or set(args)-set(schema["properties"]) or not self.validators[name].is_valid(args):
            if (include_partial and isinstance(args,dict) and not set(args)-schema["properties"].keys()
                    and all(e.validator == "required" and not e.path for e in self.validators[name].iter_errors(args))):
                out["partial"] = args
            return dict(out, reason="Eksik veya geçersiz parametre", tool=name,
                        required=schema.get("required", []),
                        missing=[k for k in schema.get("required", []) if not isinstance(args,dict) or k not in args])
        return dict(out, status="call", call=dict(name=name, arguments=args))


def main():
    if sys.argv[1:2] == ["notice"]:
        print(notice_text(full=True))
        return
    if sys.argv[1:2] in (["serve"],["playground"],["mcp"]):
        from turna_server import launch
        return launch(sys.argv[1:])
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("query", nargs="?")
    p.add_argument("--tools", type=Path)
    p.add_argument("--threshold", type=float)
    p.add_argument("-k", type=int, default=3)
    p.add_argument("--stats", action="store_true", help="Yerleşik ortalama/medyanı hesapla")
    a = p.parse_args()
    print(notice_text(), "Ayrıntılar için turna notice çalıştırın.", sep="\n", file=sys.stderr)
    try:
        router = Router(json.loads(a.tools.read_text()) if a.tools else None,
                        a.k, a.threshold)
    except (ImportError, OSError, ValueError) as exc:
        p.exit(2, f"Model yüklenemedi. Kurulumu ve Hugging Face erişimini kontrol edin. {exc}\n")
    for line in [a.query] if a.query else sys.stdin:
        result = router.route(line)
        call = result.get("call", {})
        if a.stats and not a.tools and call.get("name") in ("mean","median"):
            fn = mean if call["name"]=="mean" else median
            result["result"] = fn(call["arguments"]["values"])
        print(json.dumps(result, ensure_ascii=False, allow_nan=False), flush=True)


if __name__ == "__main__":
    main()
