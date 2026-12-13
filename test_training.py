from unittest import TestCase
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import torch

from schema_data import check,make_row,write
from schema_compare import audit, records, vectors
from turna_slots.schema import Probe,prompt


class TrainingChecks(TestCase):
    def test_dataset(self):
        rows=audit()
        self.assertEqual(len(rows),1520)
        self.assertEqual(sum(a<0 for _,_,a,_ in rows),424)
        self.assertEqual(len({q for _,q,_,_ in rows}),672)
        with TemporaryDirectory() as folder:
            path=Path(folder)/"test.jsonl"
            write(rows,path)
            self.assertEqual(len(path.read_text().splitlines()),len(rows))

    def test_offsets(self):
        query,spans=make_row("kod {x}, sıra {y}",{"x":"154","y":"5"})
        self.assertEqual(query[slice(*spans["y"])],"5")
        self.assertEqual(spans["y"][0],query.rfind("5"))
        with self.assertRaises(ValueError):
            check([("kod",query,0,2)], [query])
        with self.assertRaises(ValueError):
            check([("kod",query,0,len(query)+1)], [])

    def test_split(self):
        with TemporaryDirectory() as folder,patch("schema_compare.Encoder") as encoder:
            encoder.return_value.encode.side_effect=lambda items:items
            path=Path(folder)/"final.pt"
            self.assertEqual(vectors(path,"final"),[prompt(k,q) for k,q,_ in records("final")])
            with self.assertRaises(ValueError):
                vectors(path,"development")

    def test_clause_and_whitespace(self):
        def decode(text,field,token):
            probe=Probe()
            begin=len(prompt(field,""))+text.index(token)
            with patch("turna_slots.schema.conditioned_features",return_value=torch.zeros(1,2062)), \
                 patch("torch.nn.functional.linear",return_value=torch.tensor([[0.,8.]])):
                return probe.decode(text,field,(None,[(begin,begin+len(token))]))
        self.assertEqual(decode("renk mor","renk"," mor"),"mor")
        self.assertIsNone(decode("renk mor","renk","or"))
        self.assertIsNone(decode("bellek ve depolama, depolama: 1024","bellek"," 1024"))
        self.assertIsNone(decode("platform Linux","dil"," Linux"))
