import html
from dataclasses import dataclass, field
from itertools import groupby, pairwise
from math import isclose
from pathlib import Path

import networkx as nx
import shapely
import yaml
from pyproj import Transformer
from shapely.geometry import LineString, Point
from shapely.ops import transform

from bikeplan.backdrop import AREA_TAGS, area_shape, points_of
from bikeplan.concept_routing import concept_trips as concept_trips
from bikeplan.concept_routing import mapped_bike_ok
from bikeplan.config import Network
from bikeplan.corridors import edge_shape, verdict_of
from bikeplan.network import first
from bikeplan.options import link_id

REFERENCES = Path(__file__).resolve().parents[2] / "references"
SOURCE_FIELDS = ("title", "document", "publisher", "read_on", "status", "licence")
KINDS = ("street", "path", "crossing", "park_path", "water", "stop")
TREATMENTS = ("quietway", "separated", "shared_path", "crossing", "liaise")
VERDICTS = {"covered": "follows", "partly": "partly", "missed": "differs"}


class ConceptError(Exception):
    pass


@dataclass(frozen=True)
class Concept:
    source: dict
    steps: list
    trips: dict = field(default_factory=dict)


def read_step(item, where: str) -> dict:
    name = item.get("name") if isinstance(item, dict) else None
    if not name:
        raise ConceptError(f"{where}: a step has no name")
    for key in ("order", "kind", "treatment", "note"):
        if not item.get(key):
            raise ConceptError(f"{where}: step {name}: missing {key}")
    if item["kind"] not in KINDS:
        raise ConceptError(f"{where}: step {name}: kind {item['kind']} is not one of {KINDS}")
    if item["treatment"] not in TREATMENTS:
        raise ConceptError(f"{where}: step {name}: bad treatment {item['treatment']}")
    point = item.get("point")
    named = (
        item.get("street") or item.get("osm_ways") or item["kind"] in ("water", "stop", "park_path")
    )
    if (
        not named
        and not item.get("unresolved")
        and not (
            isinstance(point, list)
            and len(point) == 2
            and all(isinstance(v, int | float) for v in point)
        )
    ):
        raise ConceptError(f"{where}: step {name}: needs a street or a point")
    return item


def load_concepts(region_id: str, folder: str | Path = REFERENCES) -> list[Concept] | None:
    path = Path(folder) / f"{region_id}-council-concepts.yaml"
    if not path.is_file():
        return None
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ConceptError(f"{path}: cannot read: {error}") from error
    if not isinstance(raw, list) or not raw:
        raise ConceptError(f"{path}: must be a list of concepts")
    found = []
    for item in raw:
        if not isinstance(item, dict):
            raise ConceptError(f"{path}: a concept is not a mapping")
        for name in SOURCE_FIELDS:
            if not item.get(name):
                raise ConceptError(f"{path}: missing {name}")
        steps = [read_step(step, str(path)) for step in item.get("steps") or []]
        if not steps:
            raise ConceptError(f"{path}: no steps")
        if [step["order"] for step in steps] != list(range(1, len(steps) + 1)):
            raise ConceptError(f"{path}: the step order must run 1 to {len(steps)}")
        source = {name: str(item[name]) for name in SOURCE_FIELDS}
        for name in ("url", "published", "item"):
            if item.get(name):
                source[name] = str(item[name])
        found.append(Concept(source, steps, item.get("trips") or {}))
    return found


def names_of(data: dict) -> set:
    value = data.get("name")
    values = value if isinstance(value, list) else [value]
    return {str(each).casefold() for each in values if each}


def way_ids(data: dict) -> set:
    value = data.get("osmid")
    return set(value if isinstance(value, list) else [value])


def street_extent(graph, step: dict) -> tuple[list, str | None]:
    street = step.get("map_name") or step.get("street")
    ways = set(step.get("osm_ways", ()))
    edges = [
        (u, v, k, data)
        for u, v, k, data in graph.edges(keys=True, data=True)
        if u != v
        and (bool(ways & way_ids(data)) if ways else street and street.casefold() in names_of(data))
    ]
    extent = step.get("extent", {})
    if "from" not in extent:
        return edges, None
    ends = set(node for u, v, _, _ in edges for node in (u, v))
    bounded = nx.Graph()
    for u, v, _, data in edges:
        length = edge_shape(graph, u, v, data).length
        if not bounded.has_edge(u, v) or length < bounded[u][v]["weight"]:
            bounded.add_edge(u, v, weight=length)
    joins = []
    for endpoint in (extent["from"], extent["to"]):
        if isinstance(endpoint, int):
            found = ends & {endpoint}
        else:
            found = {
                node
                for u, v, data in graph.edges(data=True)
                if endpoint.casefold() in names_of(data)
                for node in (u, v)
                if node in ends
            }
        if len(found) != 1:
            return [], f"I could not match a single join at {endpoint}."
        joins.append(found.pop())
    try:
        nodes = nx.shortest_path(bounded, *joins, weight="weight")
    except nx.NetworkXNoPath:
        return [], "The two mapped joins do not meet on this street or path."
    pairs = {frozenset(pair) for pair in pairwise(nodes)}
    return [edge for edge in edges if frozenset(edge[:2]) in pairs], None


def edge_lines(graph, edges):
    return shapely.union_all([edge_shape(graph, u, v, data) for u, v, _, data in edges])


def flat_lines(shape) -> list:
    merged = shapely.line_merge(shape) if shape.geom_type == "MultiLineString" else shape
    parts = sorted(
        (part for part in getattr(merged, "geoms", [merged]) if part.geom_type == "LineString"),
        key=lambda part: part.coords[0],
    )
    return [[round(value, 1) for xy in part.coords for value in xy[:2]] for part in parts]


def pick_shape(pick: dict):
    return shapely.union_all(
        [LineString(zip(flat[0::2], flat[1::2], strict=True)) for flat in pick["links"]]
    )


def verdict_row(shape, pick, network: Network) -> dict:
    inside = shape.length
    close = shape.intersection(pick.buffer(network.corridor_match_m)).length
    word = VERDICTS[verdict_of(close, inside, network)]
    reasons = {
        "follows": "My plan follows this stretch.",
        "partly": f"My plan follows {close / 1000:.2f} of its {inside / 1000:.2f} km.",
        "differs": "My plan does not use this stretch yet.",
    }
    return {
        "matched": True,
        "km": inside / 1000,
        "verdict": word,
        "reason": reasons[word],
        "links": flat_lines(shape),
    }


def point_row(graph, point, pick, reach: float) -> dict:
    project = Transformer.from_crs(4326, graph.graph["crs"], always_xy=True).transform
    near = Point(*project(*point)).distance(pick) <= reach
    return {
        "matched": True,
        "km": 0.0,
        "point": list(point),
        "verdict": "follows" if near else "differs",
        "reason": "My plan passes this point." if near else "My plan does not pass this point yet.",
        "links": [],
    }


def backdrop_shape(name, kind, backdrop):
    for feature in backdrop:
        tags = feature.get("tags", {})
        if name.casefold() not in names_of(tags):
            continue
        park = any(tags.get(key) in values for layer, key, values in AREA_TAGS if layer == "park")
        water = tags.get("waterway") or tags.get("natural") == "water"
        if (kind == "park_path" and not park) or (kind == "water" and not (water or park)):
            continue
        if "lon" in feature:
            return Point(feature["lon"], feature["lat"])
        area = area_shape(feature)
        if area is not None and not area.is_empty:
            return area
        points = points_of(feature.get("geometry", []))
        if len(points) > 1:
            return LineString(points)
    return None


def unresolved_row(reason: str) -> dict:
    return {"matched": False, "verdict": "unresolved", "reason": reason, "km": 0.0, "links": []}


def match_step(graph, step, pick, network, backdrop, places) -> dict:
    kind = step["kind"]
    name = step.get("map_name") or step["name"]
    point = step.get("point")
    area = None
    if kind in ("park_path", "water"):
        area = backdrop_shape(name, kind, backdrop)
        if point is None and area is not None:
            point = area.representative_point().coords[0]
    if kind == "stop" and point is None:
        place = next(
            (
                place
                for place in places
                if place["type"] == "school"
                and (
                    place.get("osm_id") == step["place_id"]
                    if step.get("place_id")
                    else place["name"].casefold() == name.casefold()
                )
            ),
            None,
        )
        if place is not None:
            point = [place["lon"], place["lat"]]
    unknown = step.get("unresolved")
    if unknown and not step.get("osm_ways"):
        return unresolved_row(unknown) | ({"point": list(point)} if point else {})
    if kind in ("park_path", "water", "stop") and not step.get("osm_ways"):
        edges, error = [], None
    else:
        edges, error = street_extent(graph, step)
    shape = edge_lines(graph, edges)
    if kind == "crossing" and point:
        extent = step.get("extent", {})
        radius = extent.get("radius_m", network.corridor_match_m)
        row = point_row(graph, point, pick, radius)
        project = Transformer.from_crs(4326, graph.graph["crs"], always_xy=True).transform
        nearby = shape.intersection(Point(*project(*point)).buffer(radius))
        if nearby.length:
            row["km"] = nearby.length / 1000
        return row
    if shape.length and not error:
        row = verdict_row(shape, pick, network)
        if unknown:
            row.update(verdict="partly", reason=f"{row['reason']} {unknown}")
        return row | ({"point": list(point)} if point else {})
    if error:
        return unresolved_row(error)
    if point is None:
        return unresolved_row(f"I could not find {step.get('street') or name} on the map.")
    row = point_row(graph, point, pick, network.corridor_match_m)
    if kind == "park_path":
        project = Transformer.from_crs(4326, graph.graph["crs"], always_xy=True).transform
        if area is not None and area.area:
            park = transform(project, area)
            has_path = any(
                mapped_bike_ok(data)
                and first(data.get("highway")) in ("path", "cycleway", "footway")
                and edge_shape(graph, u, v, data).intersection(park).length > 0
                for u, v, data in graph.edges(data=True)
            )
            if has_path:
                return row | {
                    "verdict": "unresolved",
                    "reason": "I found bike paths here. The council's route is unclear.",
                }
        return row | {
            "verdict": "unresolved",
            "candidate": "not mapped as bike-legal; council decision",
            "reason": "A path through the park is not mapped for bikes. Council needs to decide.",
        }
    if kind == "stop":
        return row | {"reason": "I have marked the school. Its gates still need checking."}
    if kind == "water":
        return row | {"reason": "I can place this feature on the map."}
    return row


def match_steps(
    graph, concept: Concept, pick: dict, network: Network, *, backdrop=(), places=()
) -> list[dict]:
    shape = pick_shape(pick)
    rows = []
    for step in concept.steps:
        base = {name: step[name] for name in ("order", "name", "kind", "treatment")}
        if step.get("map_name"):
            base["map_name"] = step["map_name"]
        row = match_step(graph, step, shape, network, backdrop, places)
        if row["reason"] == f"I could not find {step['name']} on the map.":
            base["name_in_reason"] = True
        rows.append(base | row)
    return rows


def concept_links(rows: list[dict]) -> list:
    return [line for row in rows for line in row["links"]]


def concept_link_keys(graph, concepts: list[Concept]) -> set:
    keys = set()
    for concept in concepts:
        for step in concept.steps:
            if step["kind"] in ("stop", "water") or (
                step.get("unresolved") and not step.get("osm_ways")
            ):
                continue
            if step["kind"] in ("crossing", "park_path") and not step.get("osm_ways"):
                continue
            edges, _ = street_extent(graph, step)
            keys.update(link_id(u, v, k) for u, v, k, data in edges if mapped_bike_ok(data))
    return keys


def all_ages_result(route: dict, planned: bool) -> str:
    if route["all_ages"]:
        return "Meets the all-ages test" + (" with works" if planned else "")
    gaps = route["gaps"]
    where = max(gaps, key=gaps.get)
    if len(gaps) == 1:
        return f"{gaps[where]:,.0f} m {where} still needs work for all ages"
    total = sum(gaps.values())
    work = (
        "The whole ride needs work for all ages"
        if isclose(total, route["metres"])
        else f"{total:,.0f} m still need work for all ages"
    )
    return f"{work}, including {gaps[where]:,.0f} m {where}"


def crossing_count(route: dict) -> str:
    count = route["crossings"]
    return f"{count} {'crossing' if count == 1 else 'crossings'}, {route['lights']} with lights"


def trip_section(trip: dict, *, lead=False) -> str:
    heading = f"{trip['origin']} to {trip['destination']}" if lead else trip["destination"]
    parts = [f"<h4>{html.escape(heading)}</h4><ul>"]
    for key, title in (
        ("concept", "Council route"),
        ("pick", "My plan"),
        ("shortest", "Shortest legal ride"),
    ):
        route = trip[key]
        if route["metres"] is None:
            parts.append(f"<li><b>{title}</b> I could not trace a full ride.</li>")
            continue
        distance = f"{route['metres'] / 1000:.2f} km"
        if trip.get("label") and route["outside_metres"]:
            distance += f", {route['outside_metres'] / 1000:.2f} km outside"
        if route["off_plan_metres"]:
            distance += f", {route['off_plan_metres'] / 1000:.2f} km off my plan"
        details = [distance, all_ages_result(route, key != "shortest")]
        if route["access_check_metres"]:
            details.append(
                f"Bike access needs checking on {route['access_check_metres']:.0f} m of path"
            )
        details.append(crossing_count(route))
        if route["steps"] and key != "shortest":
            details.append(" · ".join(route["steps"]))
        parts.append(f"<li><b>{title}</b> {html.escape('. '.join(details), quote=False)}.</li>")
    parts.append("</ul>")
    if lead or trip["concept"]["metres"] is not None:
        parts.append(f"<p>{html.escape(trip['reason'], quote=False)}</p>")
    return "".join(parts)


def grouped_trips(trips: list[dict]) -> str:
    parts = []
    for (label, report), group in groupby(
        trips, lambda trip: (trip.get("label"), trip.get("report"))
    ):
        if label:
            note = html.escape(label, quote=False)
            if report:
                note += f' <a href="{html.escape(report)}">Read its report</a>.'
            parts.append(f"<p>{note}</p>")
        parts.extend(trip_section(trip) for trip in group)
    return "".join(parts)


def concept_name(row: dict) -> str:
    map_name = row.get("map_name")
    if not map_name or map_name == row["name"]:
        return row["name"]
    return f"{row['name']} ({map_name} on the map)"


def concept_section(concept: Concept | None, rows: list[dict], comparison=None) -> str:
    if concept is None:
        return ""
    source = concept.source
    comparison = comparison or {"inside": [], "outside": []}
    inside = [trip for trip in comparison["inside"] if not trip.get("school")]
    outside = [trip for trip in comparison["outside"] if not trip.get("school")]
    schools = [
        trip for scope in ("inside", "outside") for trip in comparison[scope] if trip.get("school")
    ]
    lead = ""
    if inside:
        lead = trip_section(inside[0], lead=True)
    elif outside or schools:
        origin = (outside or schools)[0]["origin"]
        lead = f"<h3>Rides from {html.escape(origin)}</h3>"
    more = grouped_trips(inside[1:])
    if outside:
        count = len(outside)
        rides = "ride" if count == 1 else "rides"
        more += f"<h3>{count} {rides} outside the council area</h3>" + grouped_trips(outside)
    if schools:
        more += "<h3>Schools near the route</h3>" + grouped_trips(schools)
    control = (
        '<button type="button" id="ly-concept" aria-pressed="false">Show on the map</button>'
        if any(row["links"] or row.get("point") for row in rows)
        else ""
    )
    items = []
    for row in rows:
        name = "" if row.get("name_in_reason") else f"<b>{html.escape(concept_name(row))}</b> "
        items.append(
            f'<li data-verdict="{row["verdict"]}" data-step="{html.escape(row["name"])}">{name}'
            f"{html.escape(row['reason'], quote=False)}</li>"
        )
    return (
        '<section id="council-concept"><details><summary>The council concept, step by step'
        "</summary>"
        f"{lead}"
        f"<p>{html.escape(source['title'])} comes from a council agenda. "
        "It is not an approved design.</p>"
        f"{control}<ol>{''.join(items)}</ol>{more}</details></section>"
    )


def lonlat_lines(flat_lines: list, crs) -> list:
    project = Transformer.from_crs(crs, 4326, always_xy=True).transform
    return [
        [
            [round(value, 5) for value in project(x, y)]
            for x, y in zip(flat[0::2], flat[1::2], strict=True)
        ]
        for flat in flat_lines
    ]


def concept_lines(rows: list[dict], crs) -> list[dict]:
    return [
        {
            "id": f"C{row['order']}",
            "name": concept_name(row),
            "km": round(row["km"], 2),
            "verdict": row["verdict"],
            "reason": row["reason"],
            "lines": lonlat_lines(row["links"], crs),
            **({"point": row["point"]} if row.get("point") else {}),
        }
        for row in rows
        if row["links"] or row.get("point")
    ]


def trip_lines(comparison, crs) -> list[dict]:
    if comparison is None:
        return []
    lines = []
    for scope in ("inside", "outside"):
        for index, trip in enumerate(comparison[scope], 1):
            outside = scope == "outside"
            if not outside and not trip["follows_concept"]:
                continue
            selected = trip[trip["selected"]]
            geometry = shapely.union_all(selected["outside_lines" if outside else "lines"])
            if geometry.is_empty:
                continue
            lines.append(
                {
                    "id": f"{scope}-{index}",
                    "name": f"{trip['origin']} to {trip['destination']}",
                    "km": round(selected["outside_metres" if outside else "metres"] / 1000, 2),
                    "verdict": "follows" if trip["follows_concept"] else "differs",
                    "reason": trip["label"] if outside else trip["reason"],
                    "lines": lonlat_lines(flat_lines(geometry), crs),
                    "outside": outside,
                }
            )
    return lines
