from unittest import TestCase
from unittest.mock import patch
from turna_sdk import Agent
from turna_plan import Result


class Plans(TestCase):
    def setUp(self):
        self.agent = Agent()

        @self.agent.tool(description="Şehrin sıcaklıklarını bul")
        def readings(city: str):
            raise AssertionError("must not run")

        @self.agent.tool(description="Ortalama al")
        def average(values: list[float]):
            raise AssertionError("must not run")

    def test_chain(self):
        first = dict(name="readings", arguments={"city": "İzmir"})
        with patch.object(self.agent, "predict", return_value=dict(status="call", call=first)):
            plan = self.agent.plan("İzmir için sıcaklıkları bul")
        plan.add("avg", "average", {"values": Result("first", ("days", 0))})
        self.assertEqual(plan.ready(), [dict(id="first", **first)])
        result = {"first": {"days": [[7, 12]]}}
        proposal = plan.ready(result)
        self.assertEqual(proposal, [dict(id="avg", name="average", arguments={"values": [7,12]})])
        proposal[0]["arguments"]["values"].clear()
        self.assertEqual(result["first"]["days"][0], [7,12])
        self.assertEqual(plan.ready(dict(result, avg=9.5)), [])
        for bad in ({"avg": 5}, {"unknown": 4}, {"first": {}},
                    {"first": {"days": []}}, {"first": {"days": [["oops"]]}}):
            with self.assertRaises(ValueError):
                plan.ready(bad)

    def test_invalid(self):
        with patch.object(self.agent, "predict", return_value=dict(status="clarify")):
            with self.assertRaises(ValueError):
                self.agent.plan("Hangi şehir?")
        plan = self.agent.plan()
        for args in ({}, {"city": 4}, {"city": "Van", "extra": 2}, {"city": Result("a")}):
            with self.assertRaises(ValueError):
                plan.add("a", "readings", args)
        for key in (-1, True, None):
            with self.assertRaises(ValueError):
                Result("a", (key,))
        plan.add("a", "readings", {"city": "Van"})
        with self.assertRaises(ValueError):
            plan.add("a", "readings", {"city": "Uşak"})
        plan.add("b", "readings", {"city": "Uşak"})
        self.assertEqual(len(plan.ready()), 2)
        plan.add("c", "average", {"values": Result("b")})
        self.assertEqual(plan.ready({"b": [1,2]})[1]["arguments"]["values"], [1,2])
