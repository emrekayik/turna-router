from datetime import date
from unittest import TestCase
from unittest.mock import patch

from turna import Agent, Router
from turna_server import Engine, make_app
from demo_dialog import flights

try:
    from starlette.testclient import TestClient
except ImportError:
    TestClient = None


class DialogTests(TestCase):
    def setUp(self):
        model = patch("turna.Bilge")
        self.encoder = model.start().return_value
        self.addCleanup(model.stop)
        self.encoder.scores.return_value = [.88]
        self.agent = Agent()
        self.agent.tool(flights)
        self.dialog = self.agent.session()

    def test_flight(self):
        first = self.dialog.send("Uçak bileti bul")
        self.assertEqual(first["question"], "Nereden?")
        second = self.dialog.send("İstanbul’dan İzmir’e")
        self.assertEqual(second["missing"], ["date"])
        second["partial"].clear()
        self.assertEqual(self.dialog.send("2026-02-30")["missing"], ["date"])
        ready = self.dialog.send("yarın", today=date(2026,12,31))
        self.assertEqual(ready["call"]["arguments"], dict(origin="İstanbul",destination="İzmir",date="2027-01-01"))
        self.assertEqual(self.encoder.scores.call_count, 1)
        with self.assertRaises(ValueError):
            self.dialog.fill(origin="Van")

    def test_isolation(self):
        other = self.agent.session()
        self.dialog.send("Ankara'dan uçak bileti bul")
        other.send("Van'dan uçak bileti bul")
        self.assertEqual(other.send("Kars")["partial"]["origin"],"Van")
        self.assertEqual(self.dialog.send("İzmir")["partial"]["origin"],"Ankara")
        self.assertNotIn("partial", self.agent.predict("Uçak bileti bul"))
        self.dialog.reset()
        with self.assertRaises(ValueError):
            self.dialog.fill(date="2027-01-01")

    def test_cancel_or_change(self):
        self.dialog.send("Uçak bileti bul")
        self.assertEqual(self.dialog.send("Vazgeçtim!")["status"], "no_call")
        with self.assertRaises(ValueError):
            self.dialog.fill(date="2027-01-01")
        self.dialog.send("Ankara'dan uçak bileti bul")
        self.encoder.scores.return_value = [.1]
        self.assertEqual(self.dialog.send("Bana müzik çal")["status"], "no_call")
        with self.assertRaises(ValueError):
            self.dialog.fill(destination="Kars")

    def test_explicit(self):
        self.dialog.send("Uçak bileti bul")
        for values in ({"city":"Malatya"},{"origin":2},{}):
            with self.assertRaises(ValueError):
                self.dialog.fill(**values)
        self.dialog.fill(origin="Van",destination="Bolu")
        result=self.dialog.fill(origin="Uşak",date="2027-01-01")
        self.assertEqual(result["call"]["arguments"]["origin"],"Uşak")

    @patch("turna_slots.Encoder")
    def test_alarm(self, enc):
        router = Router()
        with patch.object(router,"route",return_value=dict(status="clarify", tool="set_alarm", missing=["time"], partial={})):
            session=router.session()
            session.send("Alarm kur")
            self.assertEqual(session.send("29:99")["status"],"clarify")
            self.assertEqual(session.send("akşam sekiz buçuk")["call"]["arguments"],{"time":"20:30"})

    def test_bad_turns(self):
        for turns in ([],None,{},[5],[" "],["x"]*9,["a;b"],["a"*1501]):
            with self.assertRaises(ValueError):
                Engine().dialog(turns)

    def test_http(self):
        if TestClient is None:
            self.skipTest("server extra required")
        with TestClient(make_app()) as client:
            def send(turns):
                return client.post("/dialog", json=dict(tools=self.agent.schemas(),turns=turns))
            self.assertEqual(send(["Uçak bileti bul","Van'dan Kars'a","2027-01-23"]).json()["results"][-1]["status"],"call")
            self.assertEqual(send(["Uçak bileti bul"]).json()["results"][0]["partial"],{})
            self.assertEqual(send([]).status_code,400)

    @patch("turna_slots.Encoder")
    def test_weather_followup(self, enc):
        router=Router()
        first=dict(status="call",call=dict(name="get_weather",arguments={"city":"Ankara"}))
        with patch.object(router, "route", return_value=first):
            session=router.session()
            session.send("Ankara'da hava nasıl?")
            self.assertEqual(session.send("Peki yarın?")["status"],"no_call")
            self.assertEqual(session.send("İstanbul için de bak")["call"]["arguments"],{"city":"İstanbul"})
