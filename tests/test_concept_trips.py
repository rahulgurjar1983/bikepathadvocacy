import re

import pytest
from shapely.geometry import box

from bikeplan.concepts import (
    Concept,
    concept_link_keys,
    concept_section,
    load_concepts,
    match_steps,
)
from bikeplan.config import ConfigError, load_profile
from tests.option_helpers import place, street_graph
from tests.test_concepts import FIELDS, NETWORK, PICK, STEPS, concept_graph
from tests.test_profiles import GOOD, write_profile


@pytest.mark.parametrize(
    ("agenda", "map_name"), [("Coldwell Lane", "Caldwell Lane"), ("Waltz Street", "Walz Street")]
)
def test_fr22_23_agenda_and_map_names_are_both_shown(agenda, map_name):
    concept = load_concepts("au-nsw-bayside")[0]
    step = next(step for step in concept.steps if step["name"] == agenda)
    graph, _ = concept_graph()
    for u, v in [(1, 2), (2, 1)]:
        graph.edges[u, v, 0]["name"] = map_name
    rows = match_steps(graph, Concept(FIELDS, [step]), PICK, NETWORK)
    section = concept_section(concept, rows)
    assert step["map_name"] == map_name
    assert agenda in section and map_name in section


def test_fr22_23_a_street_extent_stops_at_its_named_joins():
    nodes = {0: (-100, 0), 1: (0, 0), 2: (200, 0), 3: (900, 0), 4: (0, 100), 5: (200, 100)}
    streets = [
        (0, 1, "Long Street"),
        (1, 2, "Long Street"),
        (2, 3, "Long Street"),
        (1, 4, "First Street"),
        (2, 5, "Next Street"),
    ]
    graph, _ = street_graph(nodes, [(a, b, 0, 1, False, False) for a, b, _ in streets])
    graph.graph["crs"] = "EPSG:32756"
    for a, b, name in streets:
        for u, v in [(a, b), (b, a)]:
            graph.edges[u, v, 0]["name"] = name
    step = STEPS[0] | {
        "name": "Long Street",
        "street": "Long Street",
        "extent": {"from": "First Street", "to": "Next Street"},
    }
    concept = Concept(FIELDS, [step])
    row = match_steps(graph, concept, {"links": [[0, 0, 200, 0]]}, NETWORK)[0]
    assert row["km"] == pytest.approx(0.2)
    assert row["verdict"] == "follows"
    assert concept_link_keys(graph, [concept]) == {(1, 2, 0)}


def test_fr22_23_an_extent_with_a_missing_join_is_unresolved():
    graph, _ = concept_graph()
    step = STEPS[0] | {"extent": {"from": "Coldwell Lane", "to": "Missing Street"}}
    concept = Concept(FIELDS, [step])
    row = match_steps(graph, concept, PICK, NETWORK)[0]
    assert row["verdict"] == "unresolved"
    assert row["links"] == []
    assert "Missing Street" in row["reason"]
    assert concept_link_keys(graph, [concept]) == set()


def test_fr22_23_a_crossing_uses_only_the_area_around_the_lights():
    from pyproj import Transformer

    graph, _ = concept_graph()
    project = Transformer.from_crs(graph.graph["crs"], 4326, always_xy=True)
    step = STEPS[2] | {
        "kind": "crossing",
        "treatment": "crossing",
        "point": list(project.transform(200, 0)),
        "extent": {"radius_m": NETWORK.corridor_match_m},
    }
    row = match_steps(graph, Concept(FIELDS, [step]), PICK, NETWORK)[0]
    assert row["point"] == step["point"]
    assert row["km"] == pytest.approx(NETWORK.corridor_match_m / 1000)


@pytest.mark.parametrize(
    ("kind", "tags"),
    [("park_path", {"leisure": "park"}), ("water", {"waterway": "stream"})],
)
def test_fr22_23_named_backdrop_features_are_placed(kind, tags):
    graph, _ = concept_graph()
    points = [(151.0, -33.9), (151.01, -33.9), (151.01, -33.89), (151.0, -33.89), (151.0, -33.9)]
    feature = {
        "type": "way",
        "tags": {"name": "The place", **tags},
        "geometry": [{"lon": lon, "lat": lat} for lon, lat in points],
    }
    step = {"order": 1, "name": "The place", "kind": kind, "treatment": "shared_path"}
    row = match_steps(graph, Concept(FIELDS, [step]), PICK, NETWORK, backdrop=[feature])[0]
    assert row["matched"]
    assert 151.0 <= row["point"][0] <= 151.01
    assert -33.9 <= row["point"][1] <= -33.89


def test_fr22_23_a_school_step_is_a_stop():
    graph, _ = concept_graph()
    school = place("node/11", "school", 100, 0, "The College") | {"lon": 151.0, "lat": -33.9}
    step = {"order": 1, "name": "The College", "kind": "stop", "treatment": "liaise"}
    row = match_steps(graph, Concept(FIELDS, [step]), PICK, NETWORK, places=[school])[0]
    assert row["matched"]
    assert row["point"] == [151.0, -33.9]
    assert row["links"] == []


def test_fr22_26_step_sentences_name_the_street_once():
    graph, _ = concept_graph()
    concept = Concept(FIELDS, STEPS)
    section = concept_section(concept, match_steps(graph, concept, PICK, NETWORK))
    visible = re.sub(r"<[^>]*>", "", section)
    assert visible.count("Forest Road") == 1
    assert "my plan" in visible.lower()
    assert "It is concept" not in visible
    assert "pick runs along" not in visible
    assert "not an approved design" in visible


@pytest.fixture
def grid():
    nodes = {0: (0, 0), 1: (900, 0), 2: (450, 300), 3: (450, -200), 4: (1000, 0)}
    graph, ratings = street_graph(
        nodes,
        [(0, 1, 900, 4, False, True), (1, 4, 100, 1, False, False)]
        + [(a, b, 550, 1, False, False) for a, b in [(0, 2), (2, 1)]]
        + [(a, b, 500, 1, False, False) for a, b in [(0, 3), (3, 1)]],
    )
    graph.graph["crs"] = "EPSG:32756"
    graph.graph["boundary"] = box(-100, -400, 950, 600)
    destinations = [
        place("node/10", "station", *nodes[0], "North Station") | {"node": 0},
        place("node/11", "station", *nodes[1], "South Station") | {"node": 1},
        place("node/12", "station", *nodes[4], "East Station") | {"node": 4},
        place("node/13", "school", 450, 500, "Near School") | {"node": 2},
        place("node/14", "school", 450, 501, "Far School") | {"node": 2},
    ]
    return graph, ratings, destinations


def compare_grid(grid, *, destination="node/11", council=None):
    from bikeplan.concepts import concept_trips

    graph, ratings, destinations = grid
    pick = {(0, 3, 0), (1, 3, 0), (1, 4, 0)}
    links = {(0, 2, 0), (1, 2, 0), (1, 4, 0)}
    stops = [{"id": destination, "outside_council": council}] if council else [{"id": destination}]
    return concept_trips(graph, ratings, destinations, "node/10", stops, pick, links, NETWORK)


def test_fr22_26_three_station_distances_use_the_same_ends(grid):
    comparison = compare_grid(grid)
    trip = comparison["inside"][0]
    assert trip["destination"] == "South Station"
    assert trip["concept"]["metres"] == 1100
    assert trip["pick"]["metres"] == 1000
    assert trip["shortest"]["metres"] == 900
    assert trip["concept"]["all_ages"] is True
    assert trip["pick"]["all_ages"] is True
    assert trip["shortest"]["all_ages"] is False
    section = concept_section(Concept(FIELDS, []), [], comparison)
    assert section.index("South Station") < section.index("<ol")


def test_fr22_26_trips_include_schools_up_to_200_metres_from_the_route(grid):
    comparison = compare_grid(grid)
    assert [trip["destination"] for trip in comparison["inside"]] == [
        "South Station",
        "Near School",
    ]


@pytest.mark.parametrize(("extra", "follows"), [(0, True), (10, False)])
def test_fr22_25_follows_at_10_percent_but_not_at_11_percent(grid, extra, follows):
    graph, _, _ = grid
    for u, v in [(0, 2), (2, 0)]:
        graph.edges[u, v, 0]["length_m"] += extra
    trip = compare_grid(grid)["inside"][0]
    assert trip["follows_concept"] is follows
    assert trip["reason"]


@pytest.mark.parametrize("profile", ["au-nsw", "generic"])
def test_fr22_25_both_profiles_have_the_follow_tolerance(profile):
    assert load_profile(profile).network.concept_follow_tolerance == 0.10


def test_fr22_25_a_negative_follow_tolerance_fails(tmp_path):
    profile = GOOD | {"network": GOOD["network"] | {"concept_follow_tolerance": -0.01}}
    with pytest.raises(ConfigError, match=r"network\.concept_follow_tolerance.*at least 0"):
        load_profile("tiny", write_profile(tmp_path, profile))


def test_fr22_27_outside_station_routes_are_counted_apart(grid):
    comparison = compare_grid(grid, destination="node/12", council="Outside Council")
    assert [trip["destination"] for trip in comparison["inside"]] == ["Near School"]
    assert [trip["destination"] for trip in comparison["outside"]] == ["East Station"]
    trip = comparison["outside"][0]
    assert trip["concept"]["metres"] == 1200
    assert trip["concept"]["outside_metres"] == pytest.approx(50)
    assert "in Outside Council's area; its plan is separate" in trip["label"]


def test_fr22_23_a_park_without_a_bike_path_is_a_candidate():
    graph, _ = concept_graph()
    step = STEPS[0] | {
        "name": "The park",
        "kind": "park_path",
        "treatment": "shared_path",
        "point": [151.0, -33.9],
        "street": None,
    }
    concept = Concept(FIELDS, [step])
    row = match_steps(graph, concept, PICK, NETWORK)[0]
    assert row["candidate"] == "not mapped as bike-legal; council decision"
    assert row["links"] == []
    assert "a path through the park is not mapped" in concept_section(concept, [row]).lower()


def test_fr22_21_the_known_route_checks_the_order_of_all_19_verdicts():
    from bikeplan.known_routes import FILE, judge, read_entries

    entry = next(item for item in read_entries(FILE) if item["id"] == "bayside-motion-13-3")
    steps = load_concepts(entry["council"])[0].steps
    rows = [step | {"verdict": "unresolved"} for step in steps]
    assert len(rows) == 19
    assert entry["status"] == "holds"
    ordered = {"paths": [], "concept": rows, "concept_layer": True}
    assert judge(entry, ordered) == ("held", [])
    assert judge(entry, ordered | {"concept": rows[::-1]})[0] == "failed"
    assert judge(entry, ordered | {"concept": rows[:-1]})[0] == "failed"
    assert judge(entry, ordered | {"concept_layer": False})[0] == "failed"


@pytest.mark.parametrize("region_id", ["au-nsw-camden", "au-nsw-inner-west"])
def test_fr22_24_only_a_council_with_a_concept_has_the_layer(region_id):
    from bikeplan.concepts import concept_lines
    from tests.test_map_page import kml_files, map_data_for

    assert load_concepts(region_id) is None
    assert "council-concept" not in kml_files(map_data_for())
    graph, _ = concept_graph()
    step = STEPS[0] | {
        "name": "The park",
        "kind": "park_path",
        "treatment": "shared_path",
        "point": [151.0, -33.9],
        "street": None,
    }
    rows = match_steps(graph, Concept(FIELDS, [step]), PICK, NETWORK)
    data = map_data_for(concept=concept_lines(rows, graph.graph["crs"]))
    assert "council-concept" in kml_files(data)
