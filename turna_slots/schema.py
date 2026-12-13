"""Schema-conditioned extraction for user-defined tools."""

def prompt(description, query):
    return f"Aranan alan: {description}\nİstek: {query}"


class Probe:
    def __init__(self, variant="default"):
        from safetensors.torch import load_file
        from . import ROOT
        files = {"default": "schema.safetensors", "10k": "schema10k.safetensors"}
        if variant not in files:
            raise ValueError("Bilinmeyen şema katmanı")
        self.layer = load_file(str(ROOT/files[variant]))

    def decode(self, query, label, encoded, *, raw=False):
        from . import features
        import torch
        states, offsets = encoded
        states = conditioned_features(query,label,states,offsets)
        scores = torch.nn.functional.linear(features(states), **self.layer).softmax(-1)[:,1]
        shift = len(prompt(label,""))
        spans = []
        for (a,b),p in zip(offsets,scores.tolist(),strict=True):
            a,b = max(0,a-shift), b-shift
            if b<=0 or p<.5 or not query[a:b].strip():
                continue
            if spans and not query[spans[-1][1]:a].strip():
                spans[-1][1] = b
            else:
                spans.append([a,b])
        if raw:
            if len(spans)!=1:
                return None
            a,b=spans[0]
            return query[a:b].strip(' “”,.;:"') or None
        import re
        # Keep explicitly delimited values intact even when subword tags disagree.
        mentions = list(re.finditer(r"(?<!\w)"+re.escape(label)+r"(?!\w)",query,re.I))
        # A label can also occur in the action ("filter by price, price: 15").
        # Only bind occurrences with an explicit adjacent value.
        bound = []
        for mention in mentions:
            rest = query[mention.end():]
            numeric = re.match(r"\s*(?:[:=]\s*)?(-?\d+(?:[.,]\d+)?)(?=\s|[,;]|$)",rest)
            quoted = re.match(r'\s*(?:olarak\s+)?[:=]?\s*["“]([^"”]+)["”]',rest)
            value = re.match(r"\s*[:=]\s*([^,;]+?)(?=,|;|$)",rest)
            if numeric or quoted:
                bound.append((numeric or quoted)[1])
            elif value and not re.search(r"\bve\b|[:=]",value[1]):
                bound.append(value[1].strip())
        if bound:
            return bound[0] if len(bound)==1 else None
        # The classifier can copy a neighbouring field when its own field is
        # absent. Unit and Turkish modifier rules already run in read_fields.
        if len(mentions)!=1:
            return None
        if len(spans)!=1:
            return None
        start,end = spans[0]
        # A value following a different clause or label cannot fill this one.
        gap=query[mentions[0].end():start]
        if re.search(r"[,;:＝=]|\bve\b",gap):
            return None
        for match in re.finditer(r"(?<!\w)-?\d+(?:[.,]\d+)?(?!\w)",query):
            if match.start()<=start<end<=match.end():
                return match.group()
        # Token offsets may include the whitespace before the first subword.
        # Reject cuts inside words, not a separator following the field label.
        if (start and query[start].isalnum() and query[start-1].isalnum()) or (
                end<len(query) and query[end-1].isalnum() and query[end].isalnum()):
            return None
        return query[start:end].strip(' “”,.;:"') or None


def conditioned_features(query, label, states, offsets):
    """Combine contextual Bilge features with distances to the mentioned field."""
    import re
    import torch
    from . import features
    shift = len(prompt(label,""))
    first = len("Aranan alan: ")
    positions = [i for i,(a,b) in enumerate(offsets) if b>first and a<first+len(label)]
    vec = features(states)
    key = vec[positions].mean(0)
    affinity = torch.nn.functional.cosine_similarity(vec,key[None],dim=1)
    anchors = list(re.finditer(r"(?<!\w)"+re.escape(label)+r"(?!\w)", query, re.I))
    extra = []
    for i,(a,b) in enumerate(offsets):
        a,b = max(0,a-shift),max(0,b-shift)
        text = query[a:b].strip()
        prev = [m.end() for m in anchors if m.end()<=a]
        gap = query[prev[-1]:a].strip(' :="“') if prev else ''
        before = query[:a].rstrip()
        inside = bool(re.search(r'["“][^"”]*$',before) and len(re.findall(r'["“”]',before))%2)
        extra.append([bool(anchors),bool(prev),bool(prev) and not gap,
                      bool(prev) and not re.search(r'[,;]|\bve\b',gap),
                      inside, text.isnumeric(), text.isalpha(),text[:1].isupper(),
                      bool(text and text[0].isalnum()), bool(prev) and len(gap)<6,
                      bool(prev) and len(gap)<20, bool(prev) and gap.endswith("olarak"),
                      bool(a and query[a-1].isdigit() and text.isdigit())])
    x = torch.tensor(extra,dtype=vec.dtype)
    return torch.cat([vec*.12,x*8,affinity[:,None]*4],dim=1)


def read_fields(encoder, probe, q, properties):
    """Batch only the fields that have a description and a supported scalar type."""
    import re
    requests = [(k,s["description"].strip(),s["type"]) for k,s in properties.items()
                if s.get("description","").strip() and s.get("type") in ("integer","string","number")]
    result = {}
    for start in range(0,len(requests),8):
        batch = requests[start:start+8]
        encoded = encoder.encode([prompt(label,q) for _,label,_ in batch])
        for (key,label,kind),vectors in zip(batch,encoded,strict=True):
            from turna_tr import unit_value, quoted_modifier, contextual_number, named_modifier
            if kind=="string":
                modifier=quoted_modifier(q,label) or named_modifier(q,label)
                if modifier is not None:
                    result[key]=modifier
                    continue
            else:
                n=unit_value(q,label)
                if n is None:
                    n=contextual_number(q,label)
                if n is not None:
                    result[key]=n
                    continue
            value = probe.decode(q,label,vectors)
            if value is None:
                continue
            if kind == "integer":
                if not re.fullmatch(r"-?\d+", value):
                    continue
                value = int(value)
            elif kind == "number":
                if not re.fullmatch(r"-?\d+(?:[.,]\d+)?",value):
                    continue
                value = float(value.replace(",","."))
            result[key] = value
    return result
