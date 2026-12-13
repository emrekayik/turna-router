import sys
import torch
from dataset import examples
from turna_slots import Encoder, REV

def extract(rows, path):
    encoder = Encoder()
    vectors = []
    for start in range(0,len(rows),16):
        vectors.extend(encoder.encode([row[0] for row in rows[start:start+16]]))
        print(len(vectors),"/",len(rows),flush=True)
    torch.save((REV,rows,vectors),path)

if __name__ == "__main__":
    extract(examples(),sys.argv[1])
