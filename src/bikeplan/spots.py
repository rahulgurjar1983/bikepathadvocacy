import math
from weakref import WeakKeyDictionary

from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

from bikeplan.fit import parked_flags, parking_spaces
from bikeplan.network import first
from bikeplan.stress import ROAD_RANK, is_path_leg, junction_legs, main_street

ZEBRA = "raised_zebra_crossing"
SIGNALS = "bike_walk_signals"
SHORT_PATH = "short_path_crossing"
SPOT_NAMES = {
    ZEBRA: "Raised zebra crossing",
    SIGNALS: "Bike and walk signals",
    SHORT_PATH: "Short path and crossing",
}
BEFORE_M = 20.0
AFTER_M = 10.0
ZEBRA_MAX_LANES = 2
ZEBRA_MAX_SPEED_KMH = 50
NAME_REACH_M = 50.0
PATH_REACH_M = 200.0
LOCAL_RANK = ROAD_RANK["unclassified"]
NO_STREET = "Path away from named streets"
INDEXES: WeakKeyDictionary = WeakKeyDictionary()
SEPARATED: WeakKeyDictionary = WeakKeyDictionary()
SPOT_FIELDS = ("spot", "owner", "assumed", "site_check")


def is_state(legs: list, profile) -> bool:
    return any(leg.get("road_function") in profile.network.state_functions for leg in legs)


def crossing_kind(legs: list, profile) -> str:
    lanes = max(leg["lanes_total"] for leg in legs)
    speed = max(leg["speed_kmh"] for leg in legs)
    if is_state(legs, profile) or lanes > ZEBRA_MAX_LANES or speed > ZEBRA_MAX_SPEED_KMH:
        return SIGNALS
    return ZEBRA


def kerb_parking(legs: list, profile) -> int:
    flags = [parked_flags(leg, profile) for leg in legs]
    kerbs = sum(any(flag[side] for flag in flags) for side in range(2))
    return parking_spaces(BEFORE_M + AFTER_M, kerbs, profile)


def spot_record(street: str, fix: str, legs: list, profile, path_m: float = 0.0) -> dict:
    return {
        "street": street,
        "fix": fix,
        "parking_spaces": kerb_parking(legs, profile),
        "lane_km": 0.0,
        "speed_km": 0.0,
        "path_km": path_m / 1000,
        "spot": True,
        "owner": profile.fit.speed_approval_body.value if is_state(legs, profile) else None,
        "assumed": crossing_kind(legs, profile) == SIGNALS,
        "site_check": False,
    }


def crossed_at(graph, edge: tuple, flags: dict) -> tuple | None:
    found = None
    for node in edge[:2]:
        if flags[node]["signal"]:
            continue
        legs = junction_legs(graph, node)
        main = main_street(legs)
        if main is None or any(edge in leg["keys"] for leg in main):
            continue
        found = (node, main)
    return found


def is_separated(data: dict) -> bool:
    layer = str(first(data.get("layer")) or "0")
    tunnel = str(first(data.get("tunnel")) or "no")
    bridge = str(first(data.get("bridge")) or "no")
    return layer not in ("0", "") or tunnel != "no" or bridge != "no"


def separated_paths(graph) -> list:
    if graph not in SEPARATED:
        SEPARATED[graph] = [
            edge_line(graph, (u, v, k), data)
            for u, v, k, data in graph.edges(keys=True, data=True)
            if data.get("bike_ok") and is_path_leg(data) and is_separated(data)
        ]
    return SEPARATED[graph]


def side_of_axis(bearing: float, node: dict, xy: tuple) -> float:
    radians = math.radians(bearing)
    return math.sin(radians) * (xy[1] - node["y"]) - math.cos(radians) * (xy[0] - node["x"])


def passes_under_or_over(graph, node, main: list, profile) -> bool:
    here = graph.nodes[node]
    point = Point(here["x"], here["y"])
    reach = profile.fit.spot_max_m.value
    for line in separated_paths(graph):
        if line.distance(point) > reach:
            continue
        start, end = line.coords[0], line.coords[-1]
        bearing = main[0]["bearing"]
        if side_of_axis(bearing, here, start) * side_of_axis(bearing, here, end) < 0:
            return True
    return False


def crossing_spot(graph, edge: tuple, street: str, profile, flags: dict) -> dict | None:
    found = crossed_at(graph, edge, flags)
    if found is None or passes_under_or_over(graph, found[0], found[1], profile):
        return None
    return spot_record(
        street,
        crossing_kind([leg["data"] for leg in found[1]], profile),
        [leg["data"] for leg in found[1]],
        profile,
    )


def short_path_spot(data: dict, street: str, length_m: float, profile) -> dict:
    record = spot_record(street, SHORT_PATH, [data], profile, length_m)
    record["site_check"] = data.get("footpath_width_m") is None
    return record


def edge_line(graph, edge: tuple, data: dict):
    geometry = data.get("geometry")
    if geometry is not None:
        return geometry
    return LineString([(graph.nodes[node]["x"], graph.nodes[node]["y"]) for node in edge[:2]])


def street_index(graph) -> tuple:
    if graph not in INDEXES:
        found = []
        for u, v, k, data in graph.edges(keys=True, data=True):
            name = first(data.get("name"))
            rank = ROAD_RANK.get(str(first(data.get("highway")) or "").removesuffix("_link"))
            if name and rank is not None:
                found.append((str(name), rank, edge_line(graph, (u, v, k), data)))
        INDEXES[graph] = (found, STRtree([line for _, _, line in found]))
    return INDEXES[graph]


def streets_near(graph, point, reach: float) -> list:
    found, tree = street_index(graph)
    near = []
    for i in tree.query(point.buffer(reach)):
        name, rank, line = found[i]
        distance = point.distance(line)
        if distance <= reach:
            near.append((distance, rank, name))
    return sorted(near)


def spot_street(graph, edge: tuple, data: dict) -> str:
    own = first(data.get("name"))
    if own:
        return str(own)
    point = edge_line(graph, edge, data).interpolate(0.5, normalized=True)
    near = streets_near(graph, point, NAME_REACH_M)
    if near:
        _, rank, main = min(near, key=lambda item: (-item[1], item[0], item[2]))
        local = [name for _, other, name in near if other <= LOCAL_RANK and name != main]
        return f"{main} at {local[0]}" if rank > LOCAL_RANK and local else main
    wider = streets_near(graph, point, PATH_REACH_M)
    return f"Path by {wider[0][2]}" if wider else NO_STREET
