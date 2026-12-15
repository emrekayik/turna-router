"""Offline travel example. No bookings are made."""
from turna import Agent

agent = Agent()


@agent.tool
def flights(origin: str, destination: str, date: str):
    """Uçak bileti bul, kalkış ve varış şehirlerine göre uçuş ara."""


if __name__ == "__main__":
    dialog = agent.session()
    for message in ["Uçak bileti bul", "İstanbul'dan İzmir'e", "Yarın"]:
        print(message, dialog.send(message))
