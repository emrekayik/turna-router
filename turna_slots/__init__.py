"""Frozen Bilge token vectors and lightweight supervised classifiers."""
import os
import sys
from pathlib import Path

import torch
from transformers import AutoModel, AutoTokenizer

MODEL = "BILGEM-AI/Bilge-embedding-1B"
REV = "fe3d333f21dca7dc28d62bffc9d9a8660f2efd16"
SLOTS = ["O","city","time","recipient","message","expression","values","label"]
INTENTS = ["no_call","get_weather","set_alarm","send_message","calculate","mean","median"]
ROOT = Path(__file__).parent


class Encoder:
    def __init__(self, *, shared=None):
        if shared is not None:
            self.tokenizer = shared.tokenizer
            self.model = shared[0].auto_model
            return
        path = os.getenv("TURNA_MODEL", MODEL)
        device = "mps" if torch.backends.mps.is_available() else "cuda" if torch.cuda.is_available() else "cpu"
        self.tokenizer = AutoTokenizer.from_pretrained(path, revision=REV, use_fast=True)
        self.tokenizer.padding_side = "right"
        self.model = AutoModel.from_pretrained(path, revision=REV, trust_remote_code=True,
                                                dtype="auto").to(device).eval()
        print(f"{MODEL} / {device}", file=sys.stderr)

    @torch.inference_mode()
    def encode(self, queries):
        batch = self.tokenizer(queries, padding=True, return_offsets_mapping=True, return_tensors="pt")
        offsets = batch.pop("offset_mapping")
        if offsets.size(1) > 256:
            raise ValueError("İstek en fazla 256 token olabilir")
        states = self.model(**batch.to(self.model.device)).last_hidden_state.float().cpu()
        result = []
        for vector, spans in zip(states, offsets):
            keep = spans[:,1] > spans[:,0]
            result.append((vector[keep].clone(), spans[keep].tolist()))
        return result


def features(x):
    return torch.nn.functional.layer_norm(x, (x.size(-1),))


class Heads:
    def __init__(self, path=ROOT/"heads.safetensors"):
        from safetensors.torch import load_file
        self.params = load_file(str(path))
        self.path = Path(path)

    def calibration_temperature(self):
        import json
        from hashlib import sha256
        report = json.loads((ROOT/"calibration.json").read_text())
        if report["revision"] != REV or sha256(self.path.read_bytes()).hexdigest() != report["heads_sha256"]:
            raise ValueError("Kalibrasyon bu modelle uyumlu değil")
        return report["temperature"]

    def intent_logits(self, vectors):
        return torch.nn.functional.linear(features(vectors.mean(0)), self.params["intent.weight"],
                                          self.params["intent.bias"])

    def predict(self, encoded):
        vectors, offsets = encoded
        def logits(key,x):
            return torch.nn.functional.linear(features(x), self.params[key+".weight"],
                                               self.params[key+".bias"])
        intent = self.intent_logits(vectors).softmax(-1).tolist()
        tags = logits("slot", vectors).argmax(-1).tolist()
        return dict(zip(INTENTS,intent)), [(SLOTS[t],a,b) for t,(a,b) in zip(tags,offsets)]


def arguments(q, tags, properties):
    import re
    result = {}
    for field in properties:
        selected = [(a,b) for label,a,b in tags if label==field]
        if not selected:
            continue
        start,end = selected[0][0], selected[-1][1]
        raw = q[start:end].strip()
        if field in ("city","recipient"):
            raw = re.split("['’]",raw)[0].strip(" ,.")
            if not raw or not all(w.isalpha() for w in raw.split()):
                continue
        if field in ("message","label"):
            for m in re.finditer('["“]([^"”]+)["”]',q):
                if start < m.end(1) and end > m.start(1):
                    raw = m[1]
                    break
        if field == "values":
            if not re.fullmatch(r"-?\d+(?:[ ,;]+-?\d+)+",raw) or re.search(r"\d,\d",raw):
                continue
            raw = [int(v) for v in re.findall(r"-?\d+",raw)]
        result[field] = raw
    # Explicitly quoted alarm labels take priority over a missing token tag.
    if "label" in properties and "label" not in result:
        labels = re.findall('["“]([^"”]+)["”]',q)
        if len(labels)==1:
            result["label"] = labels[0]
    return result
