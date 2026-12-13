from unittest import TestCase
from unittest.mock import patch
import torch
from calibrate import samples, metrics, fit
from turna import Router, TOOLS
from turna_slots import INTENTS, Heads


class Calibration(TestCase):
    def test_splits(self):
        rows = samples()
        self.assertEqual(len(rows), 91)
        self.assertEqual(sum(row[2] for row in rows), 56)
        self.assertGreater(Heads().calibration_temperature(), 0)

    @patch("turna_slots.Encoder")
    def test_optional(self, encoder):
        encoder.return_value.encode.return_value = [([1], [])]
        probs = dict.fromkeys(INTENTS, 0.)
        probs.update(no_call=.8, calculate=.2)
        with patch.object(Heads, "predict", return_value=(probs, [])):
            result = Router(calibrate=True).route("Selam")
            pred = result.pop("intent")
            self.assertEqual(result, Router().route("Selam"))
            self.assertEqual(pred["name"], "no_call")
            self.assertTrue(.5 < pred["confidence"] < .8)
        with self.assertRaises(ValueError):
            Router(TOOLS, calibrate=True)

    def test_fit(self):
        x = torch.zeros((2, len(INTENTS)))
        x[:, 0] = 10.
        y = torch.tensor([0, 1])
        temperature = fit(x, y)
        self.assertGreater(temperature, 1)
        self.assertLess(metrics(x, y, temperature)["nll"], metrics(x, y, 1)["nll"])
