import networkx as nx

from bikeplan.config import load_profile, load_region
from bikeplan.ladder import link_fixes
from bikeplan.stress import raise_for_crossings
from tests.test_option_ladder import row

PROFILE = load_profile("au-nsw")
WEIGHTS = load_region("regions/test-grid.yaml").proposals.disruption_weights
BUSY = {"highway": "secondary", "lanes_total": 4, "speed_kmh": 60, "length_m": 100.0}


def edge(graph, a, b, segment, **extra):
    data = {"segment_id": segment, "bike_ok": True, "name": segment, "lanes_total": 2}
    data |= {"speed_kmh": 50, "highway": "residential", "bike_facility": "none", **extra}
    for u, v in ((a, b), (b, a)):
        graph.add_edge(u, v, 0, **data)


def junction(legs):
    graph = nx.MultiDiGraph()
    spots = {"W": (-100, 0), "E": (100, 0), "S": (0, -60), "N": (0, 60), "C": (0, 0)}
    for name, xy in spots.items():
        graph.add_node(name, x=xy[0], y=xy[1])
    edge(graph, "W", "C", "main-w", bike_facility="none", **BUSY)
    edge(graph, "C", "E", "main-e", bike_facility="none", **BUSY)
    for name, extra in legs.items():
        edge(graph, "C", name, f"leg-{name}", **extra)
    graph.graph["points"] = []
    return graph


def raised(graph):
    lts = {(u, v, k): 1 for u, v, k in graph.edges(keys=True)}
    return raise_for_crossings(graph, lts, PROFILE)[0]


CYCLEWAY = {"highway": "cycleway", "bike_facility": "off_road", "lanes_total": 0}
SIDE = {"highway": "residential"}


def test_fr20_2_a_path_that_ends_at_a_road_is_a_turn_and_is_not_raised():
    final = raised(junction({"S": CYCLEWAY}))
    assert final["C", "S", 0] == 1
    assert final["S", "C", 0] == 1


def test_fr20_2_only_a_path_with_nothing_on_the_far_side_is_a_turn():
    assert raised(junction({"S": CYCLEWAY}))["C", "S", 0] == 1
    both = raised(junction({"S": CYCLEWAY, "N": CYCLEWAY}))
    assert both["C", "S", 0] > 1
    assert both["C", "N", 0] > 1
    street = raised(junction({"S": CYCLEWAY, "N": SIDE}))
    assert street["C", "S", 0] > 1
    assert raised(junction({"S": SIDE}))["C", "S", 0] > 1


def test_fr20_2_a_footway_that_ends_at_a_road_is_a_turn():
    final = raised(junction({"S": {"highway": "footway", "bicycle": "designated"}}))
    assert final["C", "S", 0] == 1


def under_world(**extra):
    graph = junction({"S": SIDE, "N": SIDE})
    for name, xy in {"US": (-30, -50), "UN": (-30, 50)}.items():
        graph.add_node(name, x=xy[0], y=xy[1])
    edge(graph, "US", "UN", "under", length_m=100.0, **CYCLEWAY | extra)
    table = {("C", "S", 0): row(length=60.0), ("C", "N", 0): row(length=60.0)}
    fits = {"leg-S": {"status": "aaa"}, "leg-N": {"status": "aaa"}, "under": None}
    return graph, table, fits


def fixes(world):
    graph, table, fits = world
    return link_fixes(graph, table, fits, PROFILE, WEIGHTS)


def test_fr20_2_a_path_under_the_road_joining_both_sides_means_no_crossing_spot():
    found = fixes(under_world(tunnel="yes", layer=-1))
    assert found == {}


def test_fr20_2_a_path_over_the_road_by_bridge_means_no_crossing_spot():
    assert fixes(under_world(bridge="yes", layer=1)) == {}


def test_fr20_2_a_layer_tag_alone_marks_a_path_over_or_under():
    assert fixes(under_world(layer=-1)) == {}


def test_fr20_2_an_underpass_is_used_only_when_bikes_may_use_it_and_it_joins_both_sides_near():
    assert len(fixes(under_world())) == 2
    assert fixes(under_world(tunnel="yes")) == {}
    assert len(fixes(under_world(tunnel="yes", bike_ok=False))) == 2
    graph, table, fits = under_world(tunnel="yes")
    graph.add_node("UN2", x=-30, y=-20)
    for u, v in (("US", "UN"), ("UN", "US")):
        graph.remove_edge(u, v, 0)
    edge(graph, "US", "UN2", "under", length_m=30.0, **CYCLEWAY, tunnel="yes")
    assert len(link_fixes(graph, table, fits, PROFILE, WEIGHTS)) == 2
    graph, table, fits = under_world(tunnel="yes")
    for node in ("US", "UN"):
        graph.nodes[node]["x"] = -400
    assert len(link_fixes(graph, table, fits, PROFILE, WEIGHTS)) == 2
