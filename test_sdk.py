from __future__ import annotations
from datetime import date
from typing import Annotated, Literal
from unittest import TestCase
from unittest.mock import patch

from turna import Agent
from turna_sdk import infer


class AgentTest(TestCase):
    def test_signature(self):
        a = Agent()

        @a.tool(name="find", description="Arama yap")
        def search(text: Annotated[str, "Arama terimi"], *, ids: list[int],
                   mode: Literal["a", "b"]="a", page: int | None=None):
            return text

        self.assertEqual(search("örnek",ids=[]), "örnek")
        spec = a.schemas()[0]["parameters"]
        self.assertEqual(spec["required"],["text","ids"])
        self.assertEqual(spec["properties"]["text"]["description"],"Arama terimi")
        self.assertEqual(spec["properties"]["ids"]["items"],{"type":"integer"})
        self.assertEqual(spec["properties"]["mode"]["enum"],["a","b"])
        self.assertIsNone(spec["properties"]["page"]["default"])
        spec.clear()
        self.assertTrue(a.schemas()[0]["parameters"])

    def test_invalid(self):
        a = Agent()
        with self.assertRaises(ValueError):
            a.predict("istek")
        with self.assertRaises(TypeError):
            a.tool(lambda x: x,name="invalid",description="Eksik tip")
        with self.assertRaises(ValueError):
            @a.tool(description="Hatalı varsayılan")
            def bad(number: int="3"): pass

    @patch("turna.Bilge")
    def test_registration(self, model):
        a = Agent()
        @a.tool
        def status():
            """Durum göster."""
            raise AssertionError("Çalıştırılmamalı")
        with self.assertRaises(ValueError):
            a.tool(status)
        model.return_value.scores.return_value = [.9]
        self.assertEqual(a.predict("durum")["call"]["arguments"],{})
        a.predict("durum")
        self.assertEqual(model.call_count,1)
        @a.tool
        def go(city: str):
            """Şehri bul."""
        model.return_value.scores.return_value = [.1,.8]
        self.assertEqual(a.predict("şehir")["missing"],["city"])
        self.assertEqual(model.call_count,2)

    @patch("turna.Bilge")
    def test_threshold(self,model):
        model.return_value.scores.return_value = [.42]
        def weather(city: str, days: int=1):
            """Hava tahmini."""
        a,b = Agent(),Agent(threshold=.45)
        a.tool(weather)
        b.tool(weather)
        q="İzmir'de 2 günlük hava"
        self.assertEqual(a.predict(q)["call"]["arguments"],dict(city="İzmir",days=2))
        self.assertEqual(b.predict(q)["status"],"no_call")
        self.assertEqual(a.predict("İzmir'de hava")["status"],"no_call")

    def test_date_and_ambiguity(self):
        schema = {"properties":{"origin":{}, "destination":{}, "date":{}}}
        result = infer("Yarın İzmir’den Kars’a",schema,date(2026,12,31))
        self.assertEqual(result,dict(origin="İzmir",destination="Kars",date="2027-01-01"))
        self.assertEqual(infer("Bugün veya yarın Ankara'dan ya da Bursa'dan",schema),{})
        self.assertEqual(infer("2027-02-30",schema),{})

    @patch("turna.Bilge")
    def test_json(self,model):
        a = Agent()
        @a.tool
        def search(ids: list[int]):
            """Kimlik ara."""
        model.return_value.scores.return_value=[.8]
        self.assertEqual(a.predict('ara :: {"ids":[3]}')["status"],"call")
        self.assertEqual(a.predict('ara :: {"ids":["3"]}')["status"],"clarify")
