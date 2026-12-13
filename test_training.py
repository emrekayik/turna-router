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
        self.assertEqual(len(rows),10000)
        self.assertEqual(sum(a<0 for _,_,a,_ in rows),2511)
        self.assertEqual(len({q for _,q,_,_ in rows}),9152)
        self.assertEqual(len({k for k,_,_,_ in rows}),149)
        self.assertEqual(len({(k,q) for k,q,_,_ in rows}),10000)
        self.assertEqual(rows,audit())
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

    def test_resume_and_previous(self):
        from train_schema import shards
        from turna_slots import REV
        data=[("renk","renk mor",5,8)]
        with TemporaryDirectory() as folder, patch("train_schema.Encoder") as encoder, \
                patch("train_schema.features_for") as prepare:
            prior=Path(folder)/"vectors.pt"
            torch.save((REV,["wrong"],[1]),prior)
            with self.assertRaises(ValueError):
                shards(data,Path(folder),prior)
            torch.save((REV,[prompt("renk","renk mor")],[1]),prior)
            prepare.return_value=(torch.zeros(1,2062),torch.ones(1))
            first=shards(data,Path(folder),prior)
            self.assertEqual(first,shards(data,Path(folder),None))
            prepare.assert_called_once_with(data,[1])
            encoder.assert_not_called()
            self.assertNotEqual(first,shards([("renk","renk mor",-1,-1)],Path(folder),prior))

    def test_challenge(self):
        items=records("challenge")
        self.assertEqual(len(items),48)
        self.assertEqual(sum(v is None for _,_,v in items),16)
        for _,q,v in items:
            if v is not None:
                self.assertIn(v,q)
        with self.assertRaises(ValueError):
            records("unknown")

    def test_packaged_variants(self):
        from safetensors import safe_open
        from turna_slots import ROOT, REV
        with safe_open(str(ROOT/"schema10k.safetensors"),framework="pt") as f:
            self.assertEqual(f.metadata()["rows"],"10000")
            self.assertEqual(f.metadata()["revision"],REV)
        old=Probe()
        new=Probe("10k")
        self.assertFalse(torch.equal(old.layer["weight"],new.layer["weight"]))
        with self.assertRaises(ValueError):
            Probe("unknown")
