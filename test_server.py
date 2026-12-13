import json
import unittest
from unittest.mock import Mock
from turna_server import chat, clean_catalog, Engine, make_app
from turna_tr import quoted_modifier, unit_value

try:
    from starlette.testclient import TestClient
except ImportError:
    TestClient = None


class ServerChecks(unittest.TestCase):
    def test_suffixes(self):
        self.assertEqual(quoted_modifier('“Atlas” grubunun', 'grup'),'Atlas')
        self.assertEqual(quoted_modifier('"Atlas" dergisini','dergi'),'Atlas')
        self.assertIsNone(quoted_modifier('"Atlas" dergi "Ada" dergi','dergi'))
        self.assertEqual(unit_value('iki kişilik','misafir sayısı'),2)
        self.assertIsNone(unit_value('12 GB RAM veya 8 GB RAM','bellek'))

    def test_reject_external_schema(self):
        with self.assertRaises(ValueError):
            clean_catalog([{"name":"test","parameters":{"type":"object","properties":{"a":{"$ref":"other"}}}}])
        with self.assertRaises(ValueError):
            Engine().predict("test",[])

    def test_openai_partial(self):
        engine=Mock()
        engine.predict.return_value=[{"status":"call","call":{"name":"a","arguments":{}}},{"status":"clarify"}]
        payload=dict(model="turna-router",messages=[dict(role="user",content="dene")],tools=[{}])
        choice=chat(engine,payload)["choices"][0]
        self.assertEqual(choice["finish_reason"],"stop")
        self.assertNotIn("tool_calls",choice["message"])

    @unittest.skipUnless(TestClient,"server extra required")
    def test_routes(self):
        engine=Mock()
        engine.predict.return_value=[dict(status="call",call=dict(name="a",arguments={"city":"İzmir"}))]
        with TestClient(make_app(engine)) as c:
            self.assertIn("Komuttan araç",c.get("/").text)
            self.assertEqual(c.get("/v1/models").json()["data"][0]["id"],"turna-router")
            self.assertEqual(c.post("/predict",json={"query":"hava"}).json()["results"],engine.predict.return_value)
            r=c.post("/v1/chat/completions",json=dict(model="turna-router",tools=[{"name":"a"}],
                    messages=[{"role":"user","content":"hava"}])).json()
            self.assertEqual(json.loads(r["choices"][0]["message"]["tool_calls"][0]["function"]["arguments"]),{"city":"İzmir"})
            self.assertEqual(c.post("/predict",content="bad").status_code,400)
            self.assertEqual(c.post("/predict",json={"x":"x"*65537}).status_code,400)
            self.assertEqual(c.post("/v1/chat/completions",json={"stream":True}).status_code,400)

    def test_reusable_catalog_and_normalization(self):
        from turna import TOOLS
        from turna_tr import named_modifier, contextual_number
        self.assertEqual(clean_catalog(TOOLS),TOOLS)
        self.assertEqual(named_modifier("Güneş istasyonundan tren bul", "istasyon"),"Güneş")
        self.assertEqual(contextual_number("en fazla iki yüz lira","üst sınır"),200)
        self.assertEqual(contextual_number("14. sayısını getir","sayı numarası"),14)
        self.assertIsNone(contextual_number("2. veya 4. seçenek","sayı numarası"))
        self.assertIsNone(named_modifier("Bugün istasyon ara","istasyon"))
        self.assertIsNone(named_modifier("Kaya istasyonu ve Pınar istasyonu","istasyon"))
        tool={"name":"lookup","parameters":{"type":"object","properties":{"description":{"type":"string"}}}}
        self.assertEqual(clean_catalog([tool])[0]["name"],"lookup")

    def test_do_not_fill_generic_nouns(self):
        from turna_tr import named_modifier
        self.assertIsNone(named_modifier("Yürüyüş parkurlarını ara, mesafe 15","parkur"))
        self.assertIsNone(named_modifier("Kurs kayıtlarını konuya göre ara","konu"))
        self.assertIsNone(named_modifier('Saklı restoranı yerine restoran "Ege" seç',"restoran"))
