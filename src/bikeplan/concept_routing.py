from itertools import pairwise
from math import isclose

import networkx as nx
import shapely
from shapely.geometry import Point

from bikeplan.corridors import edge_shape
from bikeplan.network import BIKE_YES, FOOT_PATHS, first
from bikeplan.options import link_id, link_table

SCHOOL_REACH_M = 200


def mapped_bike_ok(data: dict, *, need_path_tag=True) -> bool:
    highway = first(data.get("highway"))
    if not data.get("bike_ok") or highway in ("motorway", "motorway_link"):
        return False
    return not need_path_tag or highway not in FOOT_PATHS or first(data.get("bicycle")) in BIKE_YES


def route_network(graph, keys=None, additions=None, *, mapped_only=True):
    found = nx.DiGraph()
    for u, v, k, data in graph.edges(keys=True, data=True):
        if u == v or not mapped_bike_ok(data, need_path_tag=mapped_only):
            continue
        key = link_id(u, v, k)
        if keys is not None and key not in keys:
            continue
        length = data["length_m"]
        old = found.get_edge_data(u, v)
        if old is None or (length, key) < (old["weight"], old["key"]):
            found.add_edge(u, v, weight=length, key=key, data=data)
    for key, edge in (additions or {}).items():
        a, b, _ = key
        for u, v in ((a, b), (b, a)):
            previous = found.get_edge_data(u, v)
            if previous is None or edge["length_m"] < previous["weight"]:
                found.add_edge(u, v, weight=edge["length_m"], key=key, data=edge)
    return found


def route_edges(routes, origin, destination):
    if origin is None or destination is None:
        return None
    if origin == destination:
        return []
    try:
        nodes = nx.shortest_path(routes, origin, destination, weight="weight")
    except (nx.NodeNotFound, nx.NetworkXNoPath):
        return None
    return [(u, v, routes[u][v]) for u, v in pairwise(nodes)]


def extended_route(routes, legal, origin, destination, joins=None):
    if origin not in routes or destination not in legal:
        return None
    distances = nx.single_source_dijkstra_path_length(legal.reverse(copy=False), destination)
    candidates = nx.descendants(routes, origin) | {origin}
    if joins is not None:
        candidates &= joins
    join = min(
        (node for node in candidates if node in distances),
        key=lambda node: (distances[node], node),
        default=None,
    )
    if join is None or join == origin:
        return None
    return route_edges(routes, origin, join) + route_edges(legal, join, destination)


def route_summary(graph, traced, table, works, crossings, plan_keys=None):
    if traced is None:
        return {
            "metres": None,
            "all_ages": None,
            "outside_metres": None,
            "steps": [],
            "lines": [],
            "outside_lines": [],
        }
    boundary = graph.graph.get("boundary")
    metres = outside = access_check = off_plan = 0.0
    names, lengths, passed = {}, {}, set()
    gaps = {}
    lines, outside_lines = [], []
    for u, v, edge in traced:
        length = edge["weight"]
        key, data = edge["key"], edge["data"]
        geometry = edge_shape(graph, u, v, data)
        metres += length
        if plan_keys is not None and key not in plan_keys:
            off_plan += length
        lines.append(geometry)
        if boundary is not None and geometry.length:
            far = geometry.difference(boundary)
            outside += length * far.length / geometry.length
            outside_lines.append(far)
        name = first(data.get("name"))
        if name:
            label = str(name).casefold()
            names.setdefault(label, str(name))
            lengths[label] = lengths.get(label, 0.0) + length
        if not table[key].get("new_path") and not mapped_bike_ok(data):
            access_check += length
        if not (table[key]["all_ages"] or key in works):
            where = f"on {name}" if name else "of path" if table[key].get("path") else "of street"
            gaps[where] = gaps.get(where, 0.0) + length
        passed.update(xy for xy in geometry.coords if xy in crossings)
    longest = set(sorted(lengths, key=lengths.get, reverse=True)[:8])
    return {
        "metres": metres,
        "all_ages": not gaps,
        "gaps": gaps,
        "access_check_metres": access_check,
        "off_plan_metres": off_plan,
        "outside_metres": outside,
        "steps": [name for label, name in names.items() if label in longest],
        "crossings": len(passed),
        "lights": sum(crossings[xy] for xy in passed),
        "lines": lines,
        "outside_lines": outside_lines,
    }


def follow_reason(concept, pick, network):
    if concept["metres"] is None:
        if pick["metres"] is not None:
            return False, "I keep my route because the council map leaves gaps."
        return False, "I still need to find a route that joins both places."
    if not concept["all_ages"]:
        return False, "I keep my route because the council route still needs work."
    if pick["metres"] is None:
        return False, "I cannot compare the council route with a joined route in my plan yet."
    limit = pick["metres"] * (1 + network.concept_follow_tolerance)
    if concept["metres"] > limit and not isclose(concept["metres"], limit):
        tolerance = f"{100 * network.concept_follow_tolerance:g}%"
        return False, f"I keep my route because the council ride is more than {tolerance} longer."
    return (
        True,
        "I follow the council route because it passes the all-ages test and adds little distance.",
    )


def concept_trips(
    graph,
    ratings,
    places,
    origin_id,
    stops,
    pick_keys,
    concept_keys,
    network,
    *,
    pick_works=None,
    concept_works=None,
    planned_paths=None,
    corridor=None,
    extend_outside=False,
):
    planned_paths = planned_paths or {}
    shortest_routes = route_network(graph)
    pick_routes = route_network(graph, pick_keys, planned_paths)
    plan_routes = route_network(graph, pick_keys, planned_paths, mapped_only=False)
    council_routes = route_network(graph, concept_keys)
    table = link_table(graph, ratings) | planned_paths
    if corridor is None:
        corridor = shapely.union_all(
            [
                edge_shape(graph, u, v, edge["data"])
                for u, v, edge in council_routes.edges(data=True)
            ]
        )
    place_by_id = {place["osm_id"]: place for place in places}
    start = place_by_id.get(origin_id, {})
    origin = start.get("node")
    boundary = graph.graph.get("boundary")
    wanted = [*stops]
    stations = {stop["id"] for stop in stops}
    for place in places:
        if place["type"] != "school" or place["osm_id"] in stations:
            continue
        point = Point(place["x"], place["y"])
        if point.distance(corridor) <= SCHOOL_REACH_M:
            stop = {"id": place["osm_id"]}
            if boundary is not None and not boundary.covers(point):
                stop["outside"] = True
            wanted.append(stop)
    crossings = {
        (point["x"], point["y"]): point["signal"] for point in graph.graph.get("points", ())
    }
    comparison = {"inside": [], "outside": []}
    for stop in wanted:
        place = place_by_id.get(stop["id"], {})
        destination = place.get("node")
        traced = route_edges(pick_routes, origin, destination)
        council = route_edges(council_routes, origin, destination)
        legal_route = route_edges(shortest_routes, origin, destination)
        outside = stop.get("outside_council") or stop.get("outside")
        if traced is None:
            traced = route_edges(plan_routes, origin, destination)
        if outside and extend_outside and traced is None:
            traced = extended_route(pick_routes, shortest_routes, origin, destination)
        if place.get("type") == "school" and council is None:
            school = Point(place["x"], place["y"])
            nearby = {
                node
                for node in council_routes
                if school.distance(Point(graph.nodes[node]["x"], graph.nodes[node]["y"]))
                <= SCHOOL_REACH_M
            }
            council = extended_route(council_routes, shortest_routes, origin, destination, nearby)
        pick = route_summary(graph, traced, table, pick_works or {}, crossings, pick_keys)
        concept = route_summary(graph, council, table, concept_works or {}, crossings)
        shortest = route_summary(graph, legal_route, table, {}, crossings)
        follows, reason = follow_reason(concept, pick, network)
        trip = {
            "origin": start.get("display_name", start.get("name", origin_id)),
            "destination": stop.get("name") or place.get("name") or stop["id"],
            "school": place.get("type") == "school",
            "concept": concept,
            "pick": pick,
            "shortest": shortest,
            "follows_concept": follows,
            "selected": "concept" if follows else "pick",
            "reason": reason,
        }
        if outside:
            council_name = stop.get("outside_council")
            trip["label"] = (
                f"in {council_name}'s area; its plan is separate"
                if council_name
                else "Outside this council's area"
            )
            trip["report"] = stop.get("report")
        comparison["outside" if outside else "inside"].append(trip)
    return comparison
