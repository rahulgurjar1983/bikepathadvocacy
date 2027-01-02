import html
from dataclasses import dataclass
from pathlib import Path

import shapely
import yaml
from pyproj import Transformer
from shapely.geometry import LineString, Point

from bikeplan.config import Network
from bikeplan.corridors import edge_shape, verdict_of
from bikeplan.options import link_id

REFERENCES = Path(__file__).resolve().parents[2] / "references"
SOURCE_FIELDS = ("title", "document", "publisher", "read_on", "status", "licence")
KINDS = ("street", "path", "crossing", "park_path")
TREATMENTS = ("quietway", "separated", "shared_path", "crossing", "liaise")
VERDICTS = {"covered": "follows", "partly": "partly", "missed": "differs"}


class ConceptError(Exception):
    pass


@dataclass(frozen=True)
class Concept:
    source: dict
    steps: list


def read_step(item, where: str) -> dict:
    name = item.get("name") if isinstance(item, dict) else None
    if not name:
        raise ConceptError(f"{where}: a step has no name")
    for field in ("order", "kind", "treatment", "note"):
        if not item.get(field):
            raise ConceptError(f"{where}: step {name}: missing {field}")
    if item["kind"] not in KINDS:
        raise ConceptError(f"{where}: step {name}: kind {item['kind']} is not one of {KINDS}")
    if item["treatment"] not in TREATMENTS:
        raise ConceptError(f"{where}: step {name}: bad treatment {item['treatment']}")
    point = item.get("point")
    if not item.get("street") and not (
        isinstance(point, list)
        and len(point) == 2
        and all(isinstance(v, int | float) for v in point)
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
        found.append(Concept(source, steps))
    return found


def names_of(data: dict) -> set:
    value = data.get("name")
    values = value if isinstance(value, list) else [value]
    return {str(each).casefold() for each in values if each}


def street_shape(graph, street: str):
    wanted = street.casefold()
    shapes = [
        edge_shape(graph, u, v, data)
        for u, v, data in graph.edges(data=True)
        if u != v and wanted in names_of(data)
    ]
    return shapely.union_all(shapes) if shapes else None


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


def verdict_row(step: dict, shape, pick, network: Network) -> dict:
    inside = shape.length
    close = shape.intersection(pick.buffer(network.corridor_match_m)).length
    word = VERDICTS[verdict_of(close, inside, network)]
    reasons = {
        "follows": "the pick runs along it for {c:.2f} of {i:.2f} km",
        "partly": "the pick runs along only {c:.2f} of {i:.2f} km",
        "differs": "the pick does not use it; {c:.2f} of {i:.2f} km is shared",
    }
    return {
        "matched": True,
        "km": inside / 1000,
        "verdict": word,
        "reason": f"{step['name']}: " + reasons[word].format(c=close / 1000, i=inside / 1000),
        "links": flat_lines(shape),
    }


def point_row(graph, step: dict, pick, network: Network) -> dict:
    lon, lat = step["point"]
    x, y = Transformer.from_crs(4326, graph.graph["crs"], always_xy=True).transform(lon, lat)
    near = Point(x, y).distance(pick) <= network.corridor_match_m
    word = "follows" if near else "differs"
    return {
        "matched": True,
        "km": 0.0,
        "point": [lon, lat],
        "verdict": word,
        "reason": f"{step['name']}: the given point is "
        + ("on the pick's route" if near else "not on the pick's route"),
        "links": [],
    }


def match_steps(graph, concept: Concept, pick: dict, network: Network) -> list[dict]:
    shape = pick_shape(pick)
    rows = []
    for step in concept.steps:
        base = {name: step[name] for name in ("order", "name", "kind", "treatment")}
        found = None
        if step.get("street"):
            found = street_shape(graph, step["street"])
        if found is not None and found.length:
            row = verdict_row(step, found, shape, network)
        elif step.get("point"):
            row = point_row(graph, step, shape, network)
        else:
            row = {
                "matched": False,
                "km": 0.0,
                "verdict": "unresolved",
                "reason": f"{step['name']}: no street or path named {step.get('street')} "
                "is in the OpenStreetMap data, so it is not guessed",
                "links": [],
            }
        rows.append(base | row)
    return rows


def concept_links(rows: list[dict]) -> list:
    return [line for row in rows for line in row["links"]]


def concept_link_keys(graph, concepts: list[Concept]) -> set:
    wanted = {
        step["street"].casefold()
        for concept in concepts
        for step in concept.steps
        if step.get("street")
    }
    return {
        link_id(u, v, k)
        for u, v, k, data in graph.edges(keys=True, data=True)
        if u != v and data.get("bike_ok") and wanted & names_of(data)
    }


def concept_section(concept: Concept | None, rows: list[dict]) -> str:
    if concept is None:
        return ""
    source = concept.source
    items = "".join(
        f'<li data-verdict="{row["verdict"]}"><b>{html.escape(row["name"])}</b>: '
        f"{row['verdict']}. {html.escape(row['reason'])}</li>"
        for row in rows
    )
    return (
        '<section id="council-concept"><details><summary>The council concept, step by step'
        "</summary>"
        f"<p>{html.escape(source['title'])} ({html.escape(source['publisher'])}, "
        f"{html.escape(source['document'])}). It is {html.escape(source['status'])}.</p>"
        f"<ol>{items}</ol></details></section>"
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
            "name": row["name"],
            "km": round(row["km"], 2),
            "verdict": row["verdict"],
            "lines": lonlat_lines(row["links"], crs),
        }
        for row in rows
        if row["links"]
    ]
