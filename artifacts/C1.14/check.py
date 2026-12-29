import importlib
import json
import math
import pickle
import sys
from pathlib import Path

from bikeplan import spots
from bikeplan.config import load_profile, load_region
from bikeplan.network import build, first
from bikeplan.stress import junction_legs, junction_points, raise_for_crossings

PLACES = [
    "Veron Road",
    "Bestic Street",
    "Cooks River Avenue",
    "Hercules Street",
    "New South Head Road",
]
NEAR_M = 50.0
snapshot, out = sys.argv[1], sys.argv[2]
region = load_region(sys.argv[4] if len(sys.argv) > 4 else "regions/au-nsw-bayside.yaml")
profile = load_profile(region.profile)
cache = Path(sys.argv[3]) if len(sys.argv) > 3 else None
if cache is not None and cache.is_file():
    graph = pickle.loads(cache.read_bytes())
else:
    graph = build(snapshot, region, profile)
    if cache is not None:
        cache.write_bytes(pickle.dumps(graph))
stress = importlib.import_module("bikeplan.stress")
flags = junction_points(graph)
own = {(u, v, k): 1 for u, v, k in graph.edges(keys=True)}
head_final, _ = raise_for_crossings(graph, own, profile)
real_turn = stress.is_turn
real_under = spots.passes_under_or_over
stress.is_turn = lambda *args: False
base_final, _ = raise_for_crossings(graph, own, profile)
stress.is_turn = real_turn


def names_of(node):
    return {str(first(leg["data"].get("name")) or "") for leg in junction_legs(graph, node)}


def candidates(final, under):
    spots.passes_under_or_over = real_under if under else (lambda *args: False)
    found = set()
    for key, level in final.items():
        if level > 1 and spots.crossed_at(graph, key, flags) is not None:
            data = graph.edges[key]
            if data["bike_ok"] and spots.crossing_spot(graph, key, "x", profile, flags):
                found.add(key)
    spots.passes_under_or_over = real_under
    return found


base = candidates(base_final, False)
head = candidates(head_final, True)
anchors = {place: [n for n in graph.nodes if place in names_of(n)] for place in PLACES}
result = {}
for place, nodes in anchors.items():
    near = set()
    for node in graph.nodes:
        x, y = graph.nodes[node]["x"], graph.nodes[node]["y"]
        if any(
            math.hypot(graph.nodes[a]["x"] - x, graph.nodes[a]["y"] - y) <= NEAR_M for a in nodes
        ):
            near.add(node)

    def here(keys, near=near):
        return sorted(
            [list(key)[:2], sorted(names_of(key[0]) | names_of(key[1]) - {""})]
            for key in keys
            if key[0] in near or key[1] in near
        )

    result[place] = {
        "crossing_spots_before": len(here(base)),
        "crossing_spots_after": len(here(head)),
        "dropped": here(base - head),
    }
result["whole_network"] = {"before": len(base), "after": len(head)}
Path(out).write_text(json.dumps(result, indent=1, default=str))
print(
    {
        place: (v["crossing_spots_before"], v["crossing_spots_after"])
        for place, v in result.items()
        if place in PLACES
    },
    result["whole_network"],
)
