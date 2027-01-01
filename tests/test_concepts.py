import pytest
import yaml

from bikeplan.config import load_profile
from tests.option_helpers import street_graph

NETWORK = load_profile("au-nsw").network
NODES = {0: (0, 0), 1: (100, 0), 2: (200, 0), 3: (200, 1000)}
ROADS = [
    (0, 1, 100.0, 1, False, False),
    (1, 2, 100.0, 1, False, False),
    (2, 3, 1000.0, 3, False, False),
]
NAMES = {(0, 1): "Shaw Street", (1, 2): "Coldwell Lane", (2, 3): "Forest Road"}
FIELDS = {
    "title": "Concept",
    "document": "Agenda map",
    "publisher": "Council",
    "url": "https://x.test",
    "published": "2026-08-26",
    "read_on": "2027-01-02",
    "status": "concept in a council agenda, not an approved design",
    "licence": "unknown",
}
STEPS = [
    {
        "order": 1,
        "name": "Shaw Street",
        "kind": "street",
        "treatment": "quietway",
        "note": "a",
        "street": "Shaw Street",
    },
    {
        "order": 2,
        "name": "Coldwell Lane",
        "kind": "street",
        "treatment": "quietway",
        "note": "b",
        "street": "coldwell lane",
    },
    {
        "order": 3,
        "name": "Forest Road",
        "kind": "street",
        "treatment": "separated",
        "note": "c",
        "street": "Forest Road",
    },
    {
        "order": 4,
        "name": "Nowhere Street",
        "kind": "street",
        "treatment": "quietway",
        "note": "d",
        "street": "Nowhere Street",
    },
]


def concept_graph():
    graph, ratings = street_graph(NODES, ROADS)
    for (a, b), name in NAMES.items():
        for u, v in ((a, b), (b, a)):
            graph.edges[u, v, 0]["name"] = name
    graph.graph["crs"] = "EPSG:32756"
    return graph, ratings


def write(folder, region="t", **drop):
    body = {**FIELDS, "steps": STEPS}
    for key in drop:
        body.pop(key)
    (folder / f"{region}-council-concepts.yaml").write_text(yaml.safe_dump([body]))


PICK = {"links": [[0, 0, 100, 0], [100, 0, 200, 0]]}


def test_fr22_23_no_concept_file_gives_none(tmp_path):
    from bikeplan.concepts import load_concepts

    assert load_concepts("t", tmp_path) is None


def test_fr22_23_the_file_is_read_in_order_with_its_source(tmp_path):
    from bikeplan.concepts import load_concepts

    write(tmp_path)
    found = load_concepts("t", tmp_path)
    assert len(found) == 1
    assert found[0].source["licence"] == "unknown"
    assert found[0].source["status"].endswith("not an approved design")
    assert [step["order"] for step in found[0].steps] == [1, 2, 3, 4]


@pytest.mark.parametrize(
    "missing", ["title", "document", "publisher", "read_on", "status", "licence"]
)
def test_fr22_23_a_missing_source_field_fails_by_name(tmp_path, missing):
    from bikeplan.concepts import ConceptError, load_concepts

    write(tmp_path, **{missing: 1})
    with pytest.raises(ConceptError, match=missing):
        load_concepts("t", tmp_path)


def test_fr22_23_a_step_with_neither_street_nor_point_fails(tmp_path):
    from bikeplan.concepts import ConceptError, load_concepts

    bad = [{**STEPS[0]}]
    del bad[0]["street"]
    (tmp_path / "t-council-concepts.yaml").write_text(yaml.safe_dump([{**FIELDS, "steps": bad}]))
    with pytest.raises(ConceptError, match="Shaw Street"):
        load_concepts("t", tmp_path)


def test_fr22_23_a_step_out_of_order_fails(tmp_path):
    from bikeplan.concepts import ConceptError, load_concepts

    (tmp_path / "t-council-concepts.yaml").write_text(
        yaml.safe_dump([{**FIELDS, "steps": [STEPS[1], STEPS[0]]}])
    )
    with pytest.raises(ConceptError, match="order"):
        load_concepts("t", tmp_path)


def test_fr22_23_steps_match_streets_by_name_and_the_rest_are_unresolved(tmp_path):
    from bikeplan.concepts import load_concepts, match_steps

    write(tmp_path)
    graph, _ = concept_graph()
    rows = match_steps(graph, load_concepts("t", tmp_path)[0], PICK, NETWORK)
    assert [row["matched"] for row in rows] == [True, True, True, False]
    assert rows[0]["km"] == pytest.approx(0.1)
    assert rows[3]["verdict"] == "unresolved"
    assert "Nowhere Street" in rows[3]["reason"]


def test_fr22_26_each_step_gets_a_verdict_and_a_reason_against_the_pick(tmp_path):
    from bikeplan.concepts import load_concepts, match_steps

    write(tmp_path)
    graph, _ = concept_graph()
    rows = match_steps(graph, load_concepts("t", tmp_path)[0], PICK, NETWORK)
    assert [row["verdict"] for row in rows] == ["follows", "follows", "differs", "unresolved"]
    assert all(row["reason"] for row in rows)


def test_fr22_23_a_point_step_is_matched_to_a_given_point(tmp_path):
    from bikeplan.concepts import load_concepts, match_steps

    step = {
        "order": 1,
        "name": "The park",
        "kind": "park_path",
        "treatment": "shared_path",
        "note": "x",
        "point": [151.0, -33.9],
    }
    (tmp_path / "t-council-concepts.yaml").write_text(yaml.safe_dump([{**FIELDS, "steps": [step]}]))
    graph, _ = concept_graph()
    rows = match_steps(graph, load_concepts("t", tmp_path)[0], PICK, NETWORK)
    assert rows[0]["matched"] is True
    assert rows[0]["point"] == [151.0, -33.9]


def test_fr22_24_the_concept_links_are_the_matched_streets(tmp_path):
    from bikeplan.concepts import concept_links, load_concepts, match_steps

    write(tmp_path)
    graph, _ = concept_graph()
    rows = match_steps(graph, load_concepts("t", tmp_path)[0], PICK, NETWORK)
    assert concept_links(rows) == [
        [0, 0, 100, 0],
        [100, 0, 200, 0],
        [200, 0, 200, 1000],
    ]


def test_fr22_21_the_bayside_file_holds_19_ordered_steps_and_names_no_approval():
    from bikeplan.concepts import load_concepts

    found = load_concepts("au-nsw-bayside")
    assert len(found) == 1
    steps = found[0].steps
    assert [step["order"] for step in steps] == list(range(1, 20))
    assert steps[0]["name"] == "Shaw Street"
    assert steps[-1]["name"] == "Frys Reserve"
    assert found[0].source["licence"] == "unknown"
    assert found[0].source["status"] == "concept in a council agenda, not an approved design"


@pytest.mark.parametrize("region", ["au-nsw-camden", "au-nsw-inner-west"])
def test_fr22_23_other_councils_have_no_concept_file_and_no_error(region):
    from bikeplan.concepts import load_concepts

    assert load_concepts(region) is None
