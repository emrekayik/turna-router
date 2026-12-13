"""Explicit aliases for wording the base descriptions did not recover."""
from typing import Annotated
from turna import Agent

agent = Agent()

@agent.tool
def reserve_table(x: Annotated[str, "restoran", {"aliases":["restoranında"]}],
                  y: Annotated[int, "misafir sayısı", {"aliases":["kişilik"]}]):
    """Restoranda masa rezervasyonu yap."""

@agent.tool
def filter_laptops(p: Annotated[int, "bellek", {"aliases":["GB RAM"]}],
                   r: Annotated[int, "depolama", {"aliases":["GB diskli"]}]):
    """Dizüstü bilgisayarları bellek ve depolama kapasitesine göre filtrele."""

if __name__ == "__main__":
    plan = agent.predict_many('"Kervan" restoranında 6 kişilik masa ayırt; 8 GB RAM ve 128 GB diskli dizüstü bilgisayar ara')
    print(plan)
    assert [r.get("call") for r in plan] == [
        dict(name="reserve_table",arguments={"x":"Kervan","y":6}),
        dict(name="filter_laptops",arguments={"p":8,"r":128})]
