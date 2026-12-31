from dataclasses import dataclass


@dataclass(frozen=True)
class Train:
    id: str
    number: str
    name: str
    origin: str
    destination: str
    departure: str
    arrival: str
    duration: str
    fares: dict[str, int]
    capacities: dict[str, int]


STATIONS = {
    "MUM": "Mumbai Central",
    "PUN": "Pune Junction",
    "GOA": "Panaji Central",
    "SUR": "Surat City",
    "NAS": "Nashik Road",
    "BLR": "Bengaluru South",
}

CLASSES = ("SL", "3A", "2A")
RAC_CAPACITY = 2

TRAINS = (
    Train(
        id="coastal-express",
        number="BG 1042",
        name="Coastal Express",
        origin="MUM",
        destination="PUN",
        departure="06:15",
        arrival="09:40",
        duration="3h 25m",
        fares={"SL": 320, "3A": 890, "2A": 1280},
        capacities={"SL": 36, "3A": 12, "2A": 6},
    ),
    Train(
        id="sahyadri-limited",
        number="BG 2176",
        name="Sahyadri Limited",
        origin="MUM",
        destination="PUN",
        departure="11:30",
        arrival="15:20",
        duration="3h 50m",
        fares={"SL": 285, "3A": 760, "2A": 1120},
        capacities={"SL": 30, "3A": 10, "2A": 6},
    ),
    Train(
        id="deccan-nightliner",
        number="BG 3091",
        name="Deccan Nightliner",
        origin="MUM",
        destination="GOA",
        departure="20:10",
        arrival="07:25",
        duration="11h 15m",
        fares={"SL": 510, "3A": 1420, "2A": 2060},
        capacities={"SL": 42, "3A": 14, "2A": 8},
    ),
    Train(
        id="riverline-express",
        number="BG 4418",
        name="Riverline Express",
        origin="PUN",
        destination="SUR",
        departure="08:00",
        arrival="14:10",
        duration="6h 10m",
        fares={"SL": 440, "3A": 1180, "2A": 1690},
        capacities={"SL": 30, "3A": 10, "2A": 6},
    ),
    Train(
        id="western-connector",
        number="BG 5220",
        name="Western Connector",
        origin="SUR",
        destination="NAS",
        departure="14:35",
        arrival="19:05",
        duration="4h 30m",
        fares={"SL": 360, "3A": 970, "2A": 1430},
        capacities={"SL": 30, "3A": 10, "2A": 6},
    ),
    Train(
        id="southern-crossing",
        number="BG 6372",
        name="Southern Crossing",
        origin="PUN",
        destination="BLR",
        departure="19:45",
        arrival="10:30",
        duration="14h 45m",
        fares={"SL": 640, "3A": 1760, "2A": 2540},
        capacities={"SL": 42, "3A": 14, "2A": 8},
    ),
)
