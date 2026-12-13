"""Choose a linear probe using the development split only."""
import argparse
from pathlib import Path
import shutil

from safetensors.torch import load_file, save_file
import torch

from schema_compare import audit, vectors, records, Probe


def choose(previous, candidate, cache, target):
    if target.exists():
        raise FileExistsError(target)
    torch.set_num_threads(2)
    audit()
    states = vectors(cache, "development")
    old, new = [load_file(str(p)) for p in [previous, candidate]]
    probe = Probe()
    options = {}
    for share in (0., .25, .5, .75, 1.):
        probe.layer = {k: torch.lerp(old[k], new[k], share) for k in old}
        correct = raw = wrong_fill = 0
        for (label, q, gold), encoded in zip(records(), states, strict=True):
            answer = probe.decode(q, label, encoded)
            correct += answer == gold
            wrong_fill += gold is None and answer is not None
            raw += probe.decode(q, label, encoded, raw=True) == gold
        print(f"10K={share:.2f} false_fills={wrong_fill} correct={correct} raw={raw}")
        options[-wrong_fill, correct, raw, share] = probe.layer
    best = max(options)
    weight = best[-1]
    print("selected", weight)
    if weight in (0., 1.):
        shutil.copyfile(candidate if weight else previous, target)
    else:
        save_file(options[best], str(target), metadata={"candidate_share": str(weight)})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("previous", "candidate", "cache", "target"):
        cli.add_argument(arg, type=Path)
    choose(**vars(cli.parse_args()))
