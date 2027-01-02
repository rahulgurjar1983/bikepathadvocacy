import re

from bikeplan.concepts import (
    Concept,
    concept_lines,
    concept_link_keys,
    concept_section,
    concept_trips,
    match_steps,
)
from tests.option_helpers import place, street_graph
from tests.test_concepts import FIELDS, NETWORK, STEPS


def station(node, x, name):
    return place(f"node/{node + 10}", "station", x, 0, name) | {"node": node}


def test_fr22_25_the_longest_named_streets_stay_in_ride_order_and_crossings_count_once():
    names = [
        "Shaw Street",
        None,
        "Kingsland Road North",
        "Short Lane",
        "Kingsland Road North",
        "Forest Road",
        "Dunmore Street",
        "Park Avenue",
        "Watkin Street",
        "Walz Street",
        "Railway Street",
    ]
    nodes = {i: (100 * i, 0) for i in range(len(names) + 1)}
    graph, ratings = street_graph(
        nodes,
        [
            (i, i + 1, 100 if name != "Short Lane" else 10, 1, False, False)
            for i, name in enumerate(names)
        ],
    )
    for (u, v, _), edge in graph.edges.items():
        edge["name"] = names[min(u, v)]
    graph.graph["points"] = [{"x": nodes[i][0], "y": 0, "signal": i % 3 == 0} for i in range(1, 10)]
    keys = {(i, i + 1, 0) for i in range(len(names))}
    comparison = concept_trips(
        graph,
        ratings,
        [station(0, 0, "North station"), station(11, 1100, "South station")],
        "node/10",
        [{"id": "node/21"}],
        keys,
        keys,
        NETWORK,
    )
    expected = [name for name in dict.fromkeys(names) if name and name != "Short Lane"]
    assert comparison["inside"][0]["pick"]["steps"] == expected
    section = concept_section(Concept(FIELDS, []), [], comparison)
    assert "9 crossings, 3 with lights" in section
    assert " · ".join(expected) in section
    assert "by a crossing" not in section
    assert "Unnamed road" not in section


def test_fr22_26_a_known_street_part_is_drawn_without_guessing_the_creek_join():
    graph, _ = street_graph(
        {0: (0, 0), 1: (100, 0), 2: (200, 0)},
        [(0, 1, 100, 1, False, False), (1, 2, 100, 1, False, False)],
    )
    graph.graph["crs"] = "EPSG:32756"
    for (u, v, _), edge in graph.edges.items():
        edge.update(name="Oliver Street", osmid=10 if min(u, v) == 0 else 20)
    step = STEPS[0] | {
        "name": "Oliver Street",
        "street": "Oliver Street",
        "osm_ways": [10],
        "unresolved": "Where it meets the creek path is unknown.",
    }
    concept = Concept(FIELDS, [step])
    rows = match_steps(graph, concept, {"links": [[0, 0, 100, 0]]}, NETWORK)
    row = rows[0]
    assert row["verdict"] == "partly"
    assert row["links"] == [[0, 0, 100, 0]]
    assert "My plan follows this stretch" in row["reason"]
    assert step["unresolved"] in row["reason"]
    assert concept_lines(rows, graph.graph["crs"])[0]["lines"]
    assert concept_link_keys(graph, [concept]) == {(0, 1, 0)}


def test_fr22_26_first_station_then_steps_then_other_stations_and_schools():
    names = ["North station", "Rockdale station", "Kogarah station", "Carlton station", "A school"]
    graph, ratings = street_graph(
        {i: (100 * i, 0) for i in range(len(names))},
        [(i, i + 1, 100, 1, False, False) for i in range(len(names) - 1)],
    )
    destinations = [station(i, 100 * i, name) for i, name in enumerate(names)]
    destinations[-1]["type"] = "school"
    keys = {(i, i + 1, 0) for i in range(len(names) - 1)}
    stops = [{"id": "node/11"}] + [
        {"id": f"node/{i}", "outside_council": "Other Council"} for i in (12, 13)
    ]
    comparison = concept_trips(graph, ratings, destinations, "node/10", stops, keys, keys, NETWORK)
    section = concept_section(Concept(FIELDS, []), [], comparison)
    assert [section.index(mark) for mark in ("Rockdale station", "<ol", *names[2:])] == sorted(
        section.index(mark) for mark in ("Rockdale station", "<ol", *names[2:])
    )
    assert section.count("North station") == 1
    assert section.count("in Other Council's area; its plan is separate") == 1
    lead = section[section.index("Rockdale station") : section.index("<ol")]
    routes = re.findall(r"<li><b>([^<]+)</b>", lead)
    assert routes == ["Council route", "My plan", "Shortest legal ride"]
    assert "I follow the council route" in lead


def test_fr22_26_selected_path_without_bike_tag_counts_only_as_a_plan_ride():
    graph, ratings = street_graph(
        {0: (0, 0), 1: (40, 0), 2: (100, 0)},
        [(0, 1, 40, 1, False, False), (1, 2, 60, 1, False, False), (0, 2, 150, 3, False, False)],
    )
    for u, v in [(0, 1), (1, 0)]:
        graph.edges[u, v, 0]["highway"] = "path"
    destinations = [station(0, 0, "North station"), station(2, 100, "South station")]
    keys = {(0, 1, 0), (1, 2, 0)}
    comparison = concept_trips(
        graph, ratings, destinations, "node/10", [{"id": "node/12"}], keys, keys, NETWORK
    )
    ride = comparison["inside"][0]
    assert ride["pick"]["metres"] == 100
    assert ride["pick"]["all_ages"] is True
    assert ride["shortest"]["metres"] == 150
    assert ride["concept"]["metres"] is None
    assert "Bike access needs checking on 40 m of path" in concept_section(
        Concept(FIELDS, []), [], comparison
    )


def test_fr22_27_the_ride_to_an_outside_station_shows_what_still_needs_work():
    graph, ratings = street_graph(
        {0: (0, 0), 1: (100, 0), 2: (180, 0), 3: (220, 0)},
        [(0, 1, 100, 3, False, False), (1, 2, 80, 4, False, True), (2, 3, 40, 1, False, False)],
    )
    for (u, v, _), edge in graph.edges.items():
        edge["name"] = ["Shaw Street", "Harrow Road", "Railway Parade"][min(u, v)]
    destinations = [station(0, 0, "North station"), station(3, 220, "South station")]
    comparison = concept_trips(
        graph,
        ratings,
        destinations,
        "node/10",
        [{"id": "node/13", "outside_council": "Other Council"}],
        {(0, 1, 0)},
        set(),
        NETWORK,
        pick_works={(0, 1, 0): {"fix": "cycleway_in_spare"}},
        extend_outside=True,
    )
    section = concept_section(Concept(FIELDS, []), [], comparison)
    plan = re.search(r"<li><b>My plan</b> (.*?)</li>", section)[1]
    assert comparison["outside"][0]["pick"]["all_ages"] is False
    assert "80 m on Harrow Road still needs work" in plan
    assert "0.12 km off my plan" in plan
    assert "100 m" not in plan
