"""Plan tool proposals with explicit, typed dependencies. Never execute tools."""
from copy import deepcopy
from dataclasses import dataclass
import json
from jsonschema import Draft202012Validator


@dataclass(frozen=True)
class Result:
    """Reference an earlier result, optionally by object keys and array indices."""
    step: str
    path: tuple[str | int, ...] = ()

    def __post_init__(self):
        if not isinstance(self.step, str) or not self.step.strip():
            raise ValueError("Adım adı gerekli")
        if not isinstance(self.path, tuple) or any(
            type(k) is not str and (type(k) is not int or k < 0) for k in self.path
        ):
            raise ValueError("Yol, metin anahtarları ve negatif olmayan indislerden oluşmalı")

    def read(self, results):
        value = results[self.step]
        for key in self.path:
            if isinstance(value, dict) and isinstance(key, str) and key in value:
                value = value[key]
            elif isinstance(value, list) and type(key) is int and key < len(value):
                value = value[key]
            else:
                raise ValueError(f"{self.step} sonucunda geçersiz yol {self.path}")
        return value


class ToolPlan:
    """Ordered steps. Only earlier steps may supply arguments."""
    def __init__(self, catalog):
        self._schemas = {name: deepcopy(tool["parameters"]) for name, tool in catalog.items()}
        self._steps = {}

    def add(self, step, name, arguments):
        if not isinstance(step, str) or not step.strip() or step in self._steps:
            raise ValueError("Her adımın benzersiz bir adı olmalı")
        if name not in self._schemas or not isinstance(arguments, dict):
            raise ValueError("Kayıtlı araç ve parametre sözlüğü gerekli")
        schema = self._schemas[name]
        props = schema["properties"]
        if set(arguments) - props.keys() or set(schema.get("required", [])) - arguments.keys():
            raise ValueError(f"{step} adımında eksik veya bilinmeyen parametre")
        deps = set()
        validator = Draft202012Validator(schema)
        for key, value in arguments.items():
            if isinstance(value, Result):
                if value.step not in self._steps:
                    raise ValueError(f"Önceki adım bulunamadı {value.step}")
                deps.add(value.step)
            else:
                json.dumps(value, allow_nan=False)
                if not validator.evolve(schema=props[key]).is_valid(value):
                    raise ValueError(f"{step} adımında geçersiz parametre {key}")
        if not deps and not validator.is_valid(arguments):
            raise ValueError(f"{step} parametreleri şemaya uymuyor")
        self._steps[step] = (name, deepcopy(arguments), deps)
        return self

    def ready(self, results=None):
        """Pass all completed results on each call. Return every runnable proposal."""
        results = {} if results is None else results
        if not isinstance(results, dict) or set(results) - self._steps.keys():
            raise ValueError("Sonuçlar bilinen adımların sözlüğü olmalı")
        json.dumps(results, allow_nan=False)
        proposals = []
        for step, (name, params, deps) in self._steps.items():
            if not deps <= results.keys():
                if step in results:
                    raise ValueError(f"{step} için önceki sonuçlar eksik")
                continue
            args = {k: v.read(results) if isinstance(v, Result) else v for k, v in params.items()}
            if not Draft202012Validator(self._schemas[name]).is_valid(args):
                raise ValueError(f"{step} için çözülen parametreler şemaya uymuyor")
            if step not in results:
                proposals.append(dict(id=step, name=name, arguments=deepcopy(args)))
        return proposals
