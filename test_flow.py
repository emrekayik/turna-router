from unittest import TestCase
from unittest.mock import patch

from turna import Router
from turna_flow import split_steps
from turna_server import Engine, make_app
from test_server import TestClient
from demo_plan import agent


class FlowTests(TestCase):
    def setUp(self):
        enc = patch("turna_slots.Encoder")
        self.addCleanup(enc.stop)
        enc.start()
        self.router = Router()

    def test_split(self):
        self.assertEqual(split_steps('Ali’ye "önce; sonra" yaz, ardından 06:00 alarm kur'),
                         [('Ali’ye "önce; sonra" yaz', False), ('06:00 alarm kur', True)])
        for bad in ('tek', 'bir;;iki', '“bozuk;a', 'a;'+('a;'*8)+'b', 'a :: {}; b', None):
            with self.assertRaises(ValueError):
                split_steps(bad)

    @staticmethod
    def route(q, **kwargs):
        if 'hava' in q:
            return dict(status='call',call=dict(name='get_weather',arguments={'city':'Van'}))
        if 'Ortalama' in q:
            return dict(status='clarify',tool='mean',missing=['values'],partial={})
        return dict(status='call',call=dict(name='set_alarm',arguments={'time':'08:00'}))

    def test_condition(self):
        with patch.object(self.router,'route',side_effect=self.route):
            plan=self.router.autoplan("Van hava durumu, yağmur varsa saat 08.00'e şemsiye hatırlatıcısı kur sonra 08:00 alarm kur")
        self.assertEqual([s['status'] for s in plan.describe()], ['ready','waiting','waiting'])
        self.assertEqual([s['status'] for s in plan.describe({'s1':{'rain':False}})], ['done','skipped','skipped'])
        self.assertEqual(plan.ready({'s1':{'rain':True}}),[dict(id="s2",name="set_reminder",arguments={"time":"08:00","message":"şemsiye"})])
        for bad in ({'s1':{}},{'s1':{'rain':1}},{'s1':{'rain':False},'s2':{}},{'s3':1}):
            with self.assertRaises(ValueError):
                plan.ready(bad)

    def test_links(self):
        with patch.object(self.router,'route',side_effect=self.route):
            plan=self.router.autoplan("Van için sıcaklıkları getir sonra ortalamasını bul")
            self.assertEqual(plan.describe()[1]['arguments']['values']['path'],['temperatures'])
            self.assertEqual(plan.ready({'s1':{'temperatures':[0,2]}})[0]['arguments'],{'values':[0,2]})
            with self.assertRaises(ValueError):
                plan.ready({'s1':{'temperatures':['a']}})
            for bad in ('Van hava durumu sonra sıcaksa 08:00 alarm kur',
                        '08:00 alarm kur sonra ortalamasını bul','08:00 alarm kur, yağmur varsa 08:00 alarm kur'):
                with self.assertRaises(ValueError):
                    self.router.autoplan(bad)
            self.assertEqual(len(self.router.autoplan('Van hava durumu; 08:00 alarm kur').ready()),2)

    @patch("turna.Bilge")
    def test_custom(self, encoder):
        encoder.return_value.scores.side_effect=[[.9,.1],[.1,.9]]
        with patch.object(agent,'_router',None):
            plan=agent.autoplan('İzmir için sıcaklıkları getir sonra ortalamasını bul',
                                outputs={'readings':{'values':('daily','values')}})
            self.assertEqual(plan.ready({'s1':{'daily':{'values':[3,4]}}})[0]['name'],'average')

    def test_endpoint(self):
        if TestClient is None:
            self.skipTest("server extra required")
        engine=Engine()
        engine.cache['null']=self.router
        with TestClient(make_app(engine)) as client, patch.object(self.router,'route',side_effect=self.route):
            body={'query':'Van hava durumu, yağmur yoksa 08:00 alarm kur'}
            r=client.post('/plan',json=dict(body,results={'s1':{'rain':True}}))
            self.assertEqual(r.json()['results'][1]['status'],'skipped')
            self.assertEqual(client.post('/plan',json=dict(body,results={'s1':{}})).status_code,400)
            self.assertEqual(client.post('/plan',json=dict(body,tools=[])).status_code,400)
