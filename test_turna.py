import unittest
from unittest.mock import patch

import torch

from turna import Router, TOOLS
from turna_slots import Heads, INTENTS, arguments


class RouterTest(unittest.TestCase):
    def test_weights(self):
        scores, tags = Heads().predict((torch.zeros(2,2048),[(0,1),(1,2)]))
        self.assertEqual(list(scores),INTENTS)
        self.assertEqual(len(tags),2)
        self.assertAlmostEqual(sum(scores.values()),1,places=5)

    @patch("turna_slots.Encoder",side_effect=OSError("missing weights"))
    def test_no_silent_fallback(self, encoder):
        with self.assertRaises(OSError):
            Router()

    @patch("turna_slots.Encoder")
    def test_schema(self, encoder):
        router = Router()
        encoder.return_value.encode.return_value=[([1],[])]
        probs = dict.fromkeys(INTENTS,0.)
        probs["set_alarm"] = 1.
        with patch.object(router.heads,"predict",return_value=(probs,[("time",0,5)])):
            self.assertEqual(router.route("99:99 alarm")["status"],"clarify")
            self.assertEqual(router.route("10:15 alarm")["call"]["arguments"],{"time":"10:15"})
            self.assertEqual(router.route("10:15 alarm kurma")["status"],"no_call")

    def test_offsets(self):
        args=arguments("Esra'ya “Çay hazır” yaz",[("recipient",0,4),("message",9,12)],["recipient","message"])
        self.assertEqual(args,{"recipient":"Esra","message":"Çay hazır"})

    def test_values(self):
        self.assertEqual(arguments("-3 5 8",[("values",0,6)],["values"]),{"values":[-3,5,8]})
        self.assertEqual(arguments("1,2 3",[("values",0,5)],["values"]),{})

    @patch("turna.Bilge")
    def test_custom(self, encoder):
        encoder.return_value.scores.return_value=[.9]
        router = Router([{"type":"function","function":TOOLS[0]}])
        self.assertEqual(router.route('hava :: {"city":"Van"}')["call"]["arguments"],{"city":"Van"})
        self.assertEqual(router.route('hava :: {"other":"Van"}')["status"],"clarify")
        with self.assertRaises(ValueError):
            Router([TOOLS[0]]*2)
