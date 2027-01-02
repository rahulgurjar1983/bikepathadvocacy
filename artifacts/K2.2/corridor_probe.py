import hashlib
import sys
from pathlib import Path

from pyproj import Transformer

from bikeplan.access import places
from bikeplan.backdrop import read_elements
from bikeplan.concept_routing import route_edges, route_network
from bikeplan.concepts import load_concepts, match_steps
from bikeplan.config import load_profile, load_region
from bikeplan.network import build
from bikeplan.options import join_places


def main(snapshot):
    region = load_region("regions/au-nsw-bayside.yaml")
    profile = load_profile(region.profile)
    concept = load_concepts(region.id)[0]
    graph = build(snapshot, region, profile)
    found = places(snapshot, region)
    project = Transformer.from_crs(4326, graph.graph["crs"], always_xy=True).transform
    for place in found:
        place["x"], place["y"] = project(place["lon"], place["lat"])
    print("OpenStreetMap snapshot inputs and SHA-256")
    for name in ("network.osm.gz", "backdrop.json", "places.json", "boundary.geojson"):
        print(name, hashlib.sha256((snapshot / name).read_bytes()).hexdigest())
    rows = match_steps(
        graph,
        concept,
        {"links": []},
        profile.network,
        backdrop=read_elements(snapshot / "backdrop.json"),
        places=found,
    )
    print("\nMatched extents and located points, without a plan for comparison")
    for row in rows:
        where = "line" if row["links"] else "point" if row.get("point") else "unplaced"
        bounds = row["reason"] if row["verdict"] == "unresolved" else ""
        if row["links"]:
            bounds = f"{row['km'] * 1000:.0f} m"
        print(f"{row['order']:2d} {row['name']} | {where}{f' | {bounds}' if bounds else ''}")
    stations = [concept.trips["origin"], concept.trips["stations"][0]]
    places_by_id = {place["osm_id"]: place for place in found}
    joined = join_places(
        graph, [places_by_id[station["id"]] for station in stations], [], profile.network
    )
    joined_nodes = {place["id"]: place["node"] for place in joined.joined}
    ends = [joined_nodes[station["id"]] for station in stations]
    shortest = route_edges(route_network(graph), *ends)
    print("\nShortest bike-legal station ride on this snapshot")
    for station, node in zip(stations, ends, strict=True):
        print(station["name"], "| joined at OSM node", node)
    print(f"{sum(edge['weight'] for _, _, edge in shortest):.0f} m")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
