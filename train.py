"""Fit CPU-only classifiers on vectors cached by extract.py."""
import sys
import torch
from safetensors.torch import save_file
from turna_slots import ROOT, REV, SLOTS, INTENTS, features
from dataset import examples


def fit(x, y, classes):
    x = features(torch.cat(x))
    y = torch.tensor(y)
    head = torch.nn.Linear(x.size(-1),len(classes))
    opt = torch.optim.AdamW(head.parameters(),lr=.003,weight_decay=.01)
    weights = torch.bincount(y,minlength=len(classes)).float().clamp_min(1).rsqrt()
    for _ in range(80):
        opt.zero_grad()
        loss = torch.nn.functional.cross_entropy(head(x), y,weight=weights)
        loss.backward()
        opt.step()
    return head.state_dict()


def train(path):
    torch.manual_seed(11)
    torch.set_num_threads(4)
    revision, rows, vectors = torch.load(path, map_location="cpu", weights_only=True)
    if revision!=REV or rows!=examples() or len(rows)!=len(vectors):
        raise ValueError("Eğitim vektörlerini bu Bilge sürümüyle yeniden üretin")
    x, y, sx, sy = [], [], [], []
    for (q,name,fields),(v,offsets) in zip(rows,vectors):
        x.append(v.mean(0,keepdim=True))
        y.append(INTENTS.index(name))
        sx.append(v)
        spans = [(q.index(value),q.index(value)+len(value),key) for key,value in fields.items()]
        for a,b in offsets:
            tag = next((key for left,right,key in spans if a<right and b>left and q[max(a,left):min(b,right)].strip()),"O")
            sy.append(SLOTS.index(tag))
    state = {}
    for key,layer in [("intent",fit(x,y,INTENTS)),("slot",fit(sx,sy,SLOTS))]:
        state.update({key+"."+name:t for name,t in layer.items()})
    save_file(state, str(ROOT/"heads.safetensors"),metadata={"revision":REV})
    print(len(rows),"commands",len(sy),"tokens",sum(t.numel() for t in state.values()),"parameters")


if __name__ == "__main__":
    train(sys.argv[1])
