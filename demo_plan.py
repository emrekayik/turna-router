"""Bilge selects the first tool. The application explicitly connects its output."""
from turna_sdk import Agent
from turna_plan import Result

agent = Agent()


@agent.tool(description="Şehir için günlük sıcaklıkları getir, hava durumu tahmini")
def readings(city: str):
    raise NotImplementedError


@agent.tool(description="Bir sayı listesinin aritmetik ortalamasını hesapla")
def average(values: list[float]):
    raise NotImplementedError


if __name__ == "__main__":
    plan = agent.plan("İzmir için günlük sıcaklıkları getir", step="forecast")
    plan.add("avg", "average", {"values": Result("forecast", ("temperatures",))})
    print(plan.ready())
    # A simulated result supplied by the application, not live weather data.
    print(plan.ready({"forecast": {"temperatures": [16, 19, 22]}}))
