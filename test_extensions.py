import json
from unittest import TestCase
from unittest.mock import patch
from typing import Annotated

from turna import Agent
from turna_tr import number, split_commands, clock_time
from turna_sdk import infer
from turna_slots.schema import Probe


class ExtensionTests(TestCase):
    def test_words(self):
        self.assertEqual(number("iki bin beş yüz"),2500)
        self.assertEqual(number("YİRMİ üç"),23)
        self.assertEqual(number("bin yüz iki"),1102)
        self.assertIsNone(number("üç üç"))
        self.assertIsNone(number("bin bin"))
        schema={"properties":{"days":{},"count":{}}}
        self.assertEqual(infer("iki kişi üç günlük",schema),{"days":3,"count":2})

    def test_time(self):
        self.assertEqual(clock_time("akşam sekiz buçuk"),"20:30")
        self.assertEqual(clock_time("sabah yedi"),"07:00")
        self.assertEqual(clock_time("gece on iki"),"00:00")
        self.assertIsNone(clock_time("07:00 ve 08:00"))
        self.assertIsNone(clock_time("25:70"))

    def test_split(self):
        self.assertEqual(split_commands('“a;b” yaz; hava ve ayrıca kitap'),['“a;b” yaz','hava','kitap'])
        self.assertEqual(split_commands('ara :: {"q":"a;b"}'),['ara :: {"q":"a;b"}'])

    def test_probe(self):
        self.assertEqual(tuple(Probe().layer["weight"].shape),(2,2062))

    @patch("turna.Bilge")
    def test_mcp(self, bilge):
        item = dict(name="alarm",description="Alarm kur",inputSchema={
            "type":"object","properties":{"time":{"type":"string"}},"required":["time"]})
        agent = Agent.from_mcp({"result":{"tools":[item]}})
        bilge.return_value.scores.return_value = [.8]
        calls = agent.tool_calls("sabah sekiz; akşam yedi buçuk")
        self.assertEqual([json.loads(c["function"]["arguments"])["time"] for c in calls],
                         ["08:00","19:30"])
        self.assertNotEqual(calls[0]["id"], calls[1]["id"])
        with self.assertRaises(ValueError):
            agent.tool_calls(["alarm","sabah dokuz"])
        with self.assertRaises(ValueError):
            Agent.from_mcp({"tools":[item,item]})

    @patch("turna.Bilge")
    def test_unknown(self, bilge):
        a=Agent()
        @a.tool
        def stock(sku: Annotated[str,"ürün kodu"]):
            """Stok kontrolü."""
        bilge.return_value.scores.return_value=[.9]
        bilge.return_value.extract.return_value={"sku":"ABC"}
        self.assertEqual(a.predict("ürün kodu ABC")["call"]["arguments"],{"sku":"ABC"})
        bilge.return_value.extract.return_value={"sku":123}
        self.assertEqual(a.predict("ürün kodu 123")["status"],"clarify")
        bilge.return_value.extract.return_value={}
        self.assertEqual(a.predict("ürün kodu")["missing"],["sku"])

    def test_suffix_aliases(self):
        a = Agent()
        @a.tool
        def find(p: Annotated[int, "bellek", {"aliases":["GB RAM"]}],
                 r: Annotated[int, "depolama", {"aliases":["GB diskli"]}]):
            """Bilgisayar ara."""
        spec = a.schemas()[0]["parameters"]
        self.assertEqual(infer("8 GB RAM ve 128 GB diskli bilgisayar",spec),
                         {"p":8,"r":128})
        self.assertEqual(infer("8 GB RAM ve 16 GB RAM",spec),{})
        reservation={"properties":{
            "x":{"type":"string","x-turna-aliases":["restoranında"]},
            "y":{"type":"integer","x-turna-aliases":["kişilik"]}}}
        self.assertEqual(infer('"Kervan" restoranında altı kişilik masa',reservation),
                         {"x":"Kervan","y":6})
