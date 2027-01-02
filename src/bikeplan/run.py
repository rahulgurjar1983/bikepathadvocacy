import csv
import hashlib
import io
import json
import tempfile
import time
from importlib.metadata import version
from pathlib import Path

from bikeplan.access import write_access
from bikeplan.backdrop import backdrop_layers
from bikeplan.cache import cached_build, graph_key, write_log
from bikeplan.change import (
    change_figures,
    frontier_data,
)
from bikeplan.community_figures import community_figures, community_section, delivery_figures
from bikeplan.concepts import concept_lines, concept_section
from bikeplan.config import ConfigError, config_hash
from bikeplan.cost import load_rates
from bikeplan.council import compact_council, compact_wards
from bikeplan.edition import (
    build_options_report,
    concept_data,
    corridor_data,
    council_data,
    edition,
    edition_parts,
    street_overlay,
    ward_data,
)
from bikeplan.fit import segment_fit
from bikeplan.ladder import drop_unstepped
from bikeplan.map_data import map_data as page_data
from bikeplan.map_kml import kml_layers, kml_problems, map_kml
from bikeplan.map_page import map_page
from bikeplan.neighbourhood_view import neighbourhood_figures, neighbourhood_section
from bikeplan.network import bike_segments, build
from bikeplan.network_report import choose
from bikeplan.option_page import option_figures as compare_figures
from bikeplan.option_page import option_section
from bikeplan.page import (
    ASSETS,
    assumptions_section,
    credits_for,
    credits_section,
    method_section,
    rebuild_section,
)
from bikeplan.paths_today import read_paths
from bikeplan.proposal_inputs import (
    cost_figures,
    load_proposal_inputs,
)
from bikeplan.proposal_record import proposal_record
from bikeplan.proposal_views import option_view
from bikeplan.propose import KINDS, csv_fields, csv_row, write_propose
from bikeplan.report import (
    check_leaks,
    figure_list,
    map_data,
    model_data,
    model_segment_rows,
    segment_rows,
    segments_text,
    street_parking,
)
from bikeplan.report_page import (
    five_minute_page,
    page_figures,
    path_figures,
    price_works,
    report_data,
)
from bikeplan.school_list import credit_rows
from bikeplan.schools import confirmed_gates, school_figures, school_section
from bikeplan.snapshot import verify_snapshot
from bikeplan.stress import score_edges, stress_features, stress_summary
from bikeplan.trips import (
    resident_figure,
    trip_figure,
)
from bikeplan.width import fuse
from bikeplan.works import works_detail_figures, works_figures

FILES = [
    "access_homes.geojson",
    "frontier.json",
    "network.geojson",
    "places.geojson",
    "projects.csv",
    "projects.geojson",
    "projects.json",
    "proposal.json",
    "report.html",
    "summary.json",
]
SCORE_KEYS = {"gain", "score", "score_after", "before", "after"}
KM_PARENTS = {"km_by_fix", "km_by_lts"}
DISRUPTION = ("parking_spaces", "lane_km", "speed_km", "signals", "refuges")


class SnapshotError(OSError):
    pass


def places_for(key: str, parent: str) -> int | None:
    if key == "km" or key.endswith("_km") or key.startswith("km_") or parent in KM_PARENTS:
        return 3
    if key.endswith("_m"):
        return 1
    if key in SCORE_KEYS or key.startswith("score"):
        return 1
    return None


def canon(value, key: str = "", parent: str = ""):
    if isinstance(value, dict):
        return {name: canon(item, name, key) for name, item in value.items()}
    if isinstance(value, list | tuple):
        return [canon(item, key, parent) for item in value]
    if isinstance(value, float):
        places = places_for(key, parent)
        return value if places is None else round(value, places)
    return value


def rounded_coordinates(value, places: int = 7):
    if isinstance(value, list | tuple):
        return [rounded_coordinates(item, places) for item in value]
    return round(value, places)


def dump(data) -> bytes:
    saved = data if isinstance(data, dict) and "scenarios" in data else canon(data)
    return (json.dumps(saved, sort_keys=True, indent=2) + "\n").encode()


def collection(features: list[dict], places: int = 7) -> dict:
    for item in features:
        geometry = item["geometry"]
        geometry["coordinates"] = rounded_coordinates(geometry["coordinates"], places)
    return {
        "type": "FeatureCollection",
        "features": sorted(features, key=lambda item: str(item["id"])),
    }


def network_features(graph, profile, weights, scores=None) -> tuple[list[dict], dict]:
    scores = score_edges(graph, profile) if scores is None else scores
    fits = {
        name: segment_fit(segment, profile, weights, confirmed_only=True)
        for name, segment in bike_segments(graph).items()
    }
    features = stress_features(graph, scores)
    for item in features:
        properties = item["properties"]
        key = (properties["u"], properties["v"], properties["k"])
        data = graph.edges[key]
        found = fuse(data, profile)
        fit = fits.get(properties["segment_id"])
        item["id"] = "{}-{}-{}".format(*key)
        properties["name"] = data.get("name")
        properties["width_m"] = found["width_m"]
        properties["width_source"] = found["width_source"]
        properties["carriageway"] = found["carriageway"]
        properties["road_reserve"] = found["road_reserve"]
        properties["usable_verge"] = found["usable_verge"]
        properties["fit"] = (
            "needs_survey"
            if fit and fit["survey_options"] and not fit["confirmed"]
            else fit["status"]
            if fit
            else None
        )
        properties["fix"] = fit["fix"] if fit and fit["confirmed"] else None
    return features, stress_summary(graph, scores)


def read_json(path: Path):
    return json.loads(path.read_text())


def with_ids(features: list[dict], make) -> list[dict]:
    for item in features:
        item["id"] = make(item["properties"])
    return features


def project_summary(records: list[dict], kinds: list, made: int = 0) -> dict:
    km_by_fix: dict = {}
    for record in records:
        for fix, km in record["totals"]["km_by_fix"].items():
            km_by_fix[fix] = km_by_fix.get(fix, 0.0) + km
    picked = sum("new_path" in record["totals"]["km_by_fix"] for record in records)
    return {
        "km_by_fix": km_by_fix,
        "corridor_candidates": {"made": made, "picked": picked, "not_picked": made - picked},
        "disruption": {
            name: sum(record["totals"][name] for record in records) for name in DISRUPTION
        },
        "projects_by_kind": {
            kind: sum(record["kind"] == kind for record in records) for kind in KINDS
        },
        "access_gains": (
            records[-1]["totals"].get("package_access_gains")
            if records
            else {
                "unique_people": 0,
                "unique_people_by_type": dict.fromkeys(kinds, 0),
                "gains_by_type": 0,
            }
        ),
        "safe_people_gain": {
            kind: sum(record["people"][kind] for record in records) for kind in kinds
        },
    }


def csv_bytes(records: list[dict], kinds: list) -> bytes:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=csv_fields(kinds), lineterminator="\n")
    writer.writeheader()
    writer.writerows(canon(csv_row(record, kinds)) for record in records)
    return buffer.getvalue().encode()


LAYER_FOLDER = "map-layers"
MAP_FILES = ("map.html", "map.kml")
MAP_SUMS = "MAP-SHA256SUMS"


def build_all(
    region, profile, snapshot: str | Path, proposal_inputs=None, cache=None, used=None
) -> tuple[dict, dict, dict, list[dict]]:
    metadata = load_proposal_inputs(proposal_inputs)
    _, failed = verify_snapshot(snapshot)
    if failed:
        raise SnapshotError("; ".join(failed))
    manifest = read_json(Path(snapshot) / "manifest.json")
    if cache is None:
        graph = build(snapshot, region, profile)
    else:
        graph, state = cached_build(cache, snapshot, region, profile)
        if used is not None:
            used.update(cache=state, key="graph-" + graph_key(snapshot, region, profile))
    weights = {name: item.weight for name, item in region.destinations.items()}
    school_path = graph.graph.get("school_list")
    school_credits = credit_rows(school_path) if school_path else []
    scores = score_edges(graph, profile)
    features, stress = network_features(graph, profile, region.proposals.disruption_weights, scores)
    with tempfile.TemporaryDirectory() as scratch:
        base = Path(scratch)
        access = write_access(graph, region, profile, snapshot, base)
        sheets = []
        stats = {"candidates": 0, "corridor_candidates": 0}
        records = write_propose(graph, region, profile, snapshot, base, sheets, stats, metadata)
        places = read_json(base / "places.geojson")["features"]
        homes = read_json(base / "access_homes.geojson")["features"]
        shapes = read_json(base / "projects.geojson")["features"]
        shortlist_trips = read_json(base / "projects.geojson")["trip_proof"]
        raw = read_json(base / "frontier.json")
    kinds = list(weights)
    before = access["score"]
    after = records[-1]["score_after"] if records else before
    summary = {
        "region": region.id,
        "snapshot": manifest["snapshot_id"],
        "config_hash": config_hash(region, profile),
        "code_version": version("bikeplan"),
        "score": {"before": before, "after": after},
        "km_by_lts": stress["km_by_lts"],
        "km_aaa": stress["km_aaa"],
        "candidates": stats["candidates"],
        "projects": len(records),
        "shortlist_reason": ""
        if records
        else "No confirmed project gains enough at the set minimum gain.",
        "not_snapped": access["not_snapped"],
        "credits": credits_for(manifest, school_credits),
        **project_summary(records, kinds, stats["corridor_candidates"]),
    }
    network = collection(features)
    place_layer = collection(with_ids(places, lambda p: f"{p['osm_id']}:{p['type']}"))
    shape_layer = collection(with_ids(shapes, lambda properties: properties["id"]))
    shape_layer["trip_proof"] = shortlist_trips
    page_shapes = shape_layer | {
        "trip_proof": {
            key: value
            for key, value in shortlist_trips.items()
            if key not in ("works_catalog", "population_sources")
        }
    }
    payload = {
        "summary": canon(summary),
        "projects": canon(records),
        "network": canon(network),
        "places": canon(place_layer),
        "project_shapes": canon(page_shapes),
    }
    frontier_shapes = collection(
        with_ids(raw["shapes"]["features"], lambda p: f"{p['project']}:{p['id']}"), 5
    )
    frontier_bytes = dump(frontier_data(raw, before, kinds, frontier_shapes))
    frontier = json.loads(frontier_bytes)
    proposal = proposal_record(region, profile, snapshot, frontier, records)
    proposal_bytes = (json.dumps(proposal, sort_keys=True, indent=2) + "\n").encode()
    fixes = {item["properties"]["segment_id"]: item["properties"]["fix"] for item in features}
    rows = segment_rows(graph, profile, fixes)
    text = segments_text(rows)
    map_payload = map_data(graph, rows, Path(snapshot), payload["project_shapes"])
    map_text = json.dumps(map_payload, sort_keys=True) + "\n"
    priced_figures, _ = cost_figures(frontier, frontier_bytes.decode())
    figures = [
        resident_figure(proposal, proposal_bytes),
        trip_figure(proposal, proposal_bytes),
        *priced_figures,
        *figure_list(text, map_text),
        *change_figures(frontier, frontier_bytes.decode()),
        *works_figures(frontier, frontier_bytes.decode()),
        *works_detail_figures(proposal, proposal_bytes),
    ]
    figures = sorted(figures, key=lambda item: int(item["id"][1:]))
    options, marks, joined = build_options_report(graph, region, profile, snapshot, scores)
    drop_unstepped(options)
    corridor = corridor_data(graph, region, profile, snapshot, options)
    council = council_data(graph, region, profile, options)
    concept = concept_data(graph, region, profile, options)
    wards = ward_data(graph, region, profile, options, marks, snapshot)
    council_json = None if council is None else compact_council(council)
    wards_json = None if wards is None else compact_wards(wards)
    streets = street_overlay(
        map_payload["segments"], rows, model_data(graph, model_segment_rows(graph, profile))
    )
    price_works(options, load_rates())
    head, body, option_figures, options_json = edition(
        region,
        options,
        marks,
        joined,
        profile.network.recommend_share,
        figures,
        streets,
        corridor,
        council_json,
        wards_json,
    )
    choice = choose(options, profile.network.recommend_share)
    figures = sorted([*figures, *option_figures], key=lambda item: int(item["id"][1:]))
    figures += page_figures(
        options,
        choice,
        options_json,
        int(figures[-1]["id"][1:]) + 1,
        council_json,
        wards_json,
    )
    pick = next(item for item in options if item["id"] == choice["pick"])
    paths = read_paths(
        snapshot,
        [line["line"] for line in pick["lines"]],
        region.name.split(",")[0].removesuffix(" Council"),
    )
    paths_text = json.dumps({"items": paths}, sort_keys=True) + "\n"
    figures += path_figures(paths, paths_text, int(figures[-1]["id"][1:]) + 1)
    option_number = int(figures[-1]["id"][1:]) + 1
    figures += compare_figures(frontier, frontier_bytes.decode(), option_number)
    community = community_figures(
        frontier, proposal, frontier_bytes.decode(), int(figures[-1]["id"][1:]) + 1
    )
    community += delivery_figures(
        frontier, proposal, frontier_bytes.decode(), int(community[-1]["id"][1:]) + 1
    )
    figures += community
    school_number = int(figures[-1]["id"][1:]) + 1
    figures += school_figures(frontier, frontier_bytes.decode(), school_number)
    figures += neighbourhood_figures(proposal, proposal_bytes, school_number + 1)
    data = report_data(
        options,
        choice,
        marks,
        joined.counts,
        streets,
        corridor,
        map_payload["boundary"],
        paths,
        load_rates(),
        council,
        None if wards is None else wards["areas"],
        backdrop_layers(Path(snapshot), map_payload["boundary"], region.analysis_buffer_m),
        street_parking(graph, profile),
        confirmed_gates(frontier),
    )
    data["school_credits"] = [row["line"] for row in school_credits]
    if concept is not None:
        data["concept"] = concept_lines(concept[1], graph.graph["crs"])
        data["concept_source"] = {"status": concept[0].source["status"]}
    page_text = five_minute_page(
        region,
        data,
        head,
        edition_parts(
            region,
            body,
            figures,
            option_view(proposal)
            + school_section(frontier, f"F{school_number}")
            + neighbourhood_section(proposal, f"F{school_number + 1}", f"F{school_number + 2}")
            + option_section(frontier, option_number)
            + ("" if concept is None else concept_section(*concept))
            + community_section(community)
            + f"<script>{(ASSETS / 'option_view.js').read_text()}</script>"
            + method_section()
            + assumptions_section(profile)
            + credits_section(summary["credits"])
            + rebuild_section(summary),
        ),
        figures,
    )
    outputs = {
        "access_homes.geojson": dump(
            collection(with_ids(homes, lambda properties: str(properties["node"])))
        ),
        "frontier.json": frontier_bytes,
        "network.geojson": dump(network),
        "places.geojson": dump(place_layer),
        "projects.csv": csv_bytes(records, kinds),
        "projects.geojson": dump(shape_layer),
        "projects.json": dump(records),
        "proposal.json": proposal_bytes,
        "report.html": page_text.encode(),
        "summary.json": dump(summary),
    }
    files = {
        "figures.json": (json.dumps(figures, indent=2, sort_keys=True) + "\n").encode(),
        "frontier.json": frontier_bytes,
        "map.json": map_text.encode(),
        "options.json": options_json.encode(),
        "proposal.json": proposal_bytes,
        "segments.csv": text.encode(),
    }
    if paths:
        files["paths.json"] = paths_text.encode()
    mapped = page_data(data, pick, paths, region, manifest["snapshot_id"])
    layers = kml_layers(mapped)
    problems = [text for name, blob in layers.items() for text in kml_problems(name, blob)]
    if problems:
        raise ConfigError("; ".join(problems))
    files["map.html"] = map_page(region, mapped).encode()
    files["map.kml"] = map_kml(layers)
    files |= {f"{LAYER_FOLDER}/{name}.kml": blob for name, blob in layers.items()}
    return summary, outputs, files, figures


def record(used: dict) -> tuple:
    return used.get("cache", "none"), used.get("key", "")


def write_files(target: Path, contents: dict) -> list[str]:
    target.mkdir(parents=True, exist_ok=True)
    lines = []
    for name in sorted(contents):
        (target / name).write_bytes(contents[name])
        lines.append(f"{hashlib.sha256(contents[name]).hexdigest()}  {name}\n")
    return lines


def run_all(
    region,
    profile,
    snapshot: str | Path,
    out: str | Path,
    proposal_inputs=None,
    cache=None,
    log=None,
) -> dict:
    started, cpu, used = time.monotonic(), time.process_time(), {}
    summary, outputs, _, _ = build_all(region, profile, snapshot, proposal_inputs, cache, used)
    check_leaks(outputs["report.html"].decode(), out, snapshot)
    lines = write_files(Path(out), outputs)
    (Path(out) / "outputs.sha256").write_text("".join(lines))
    if log is not None:
        write_log(log, started, cpu, *record(used))
    return summary


def write_report(
    region,
    profile,
    snapshot: str | Path,
    out: str | Path,
    proposal_inputs=None,
    cache=None,
    log=None,
) -> list[dict]:
    if region.report.author is None:
        raise ConfigError("report.author is missing: the report needs the name and suburb")
    started, cpu, used = time.monotonic(), time.process_time(), {}
    _, outputs, files, figures = build_all(region, profile, snapshot, proposal_inputs, cache, used)
    check_leaks(outputs["report.html"].decode(), out, snapshot)
    check_leaks(files["map.html"].decode(), out, snapshot)
    layers = {name: blob for name, blob in files.items() if name.startswith(f"{LAYER_FOLDER}/")}
    mapped = {name: blob for name, blob in files.items() if name in MAP_FILES}
    top = {name: blob for name, blob in files.items() if name not in layers and name not in mapped}
    lines = write_files(Path(out), {**top, "report.html": outputs["report.html"]})
    (Path(out) / "SHA256SUMS").write_text("".join(lines))
    (Path(out) / MAP_SUMS).write_text("".join(write_files(Path(out), mapped)))
    folder = Path(out) / LAYER_FOLDER
    if layers:
        inner = write_files(folder, {name.split("/", 1)[1]: blob for name, blob in layers.items()})
        (folder / "SHA256SUMS").write_text("".join(inner))
    if log is not None:
        write_log(log, started, cpu, *record(used))
    return figures
