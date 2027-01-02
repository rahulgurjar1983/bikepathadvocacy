import pytest
import yaml
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from bikeplan.config import load_profile
from bikeplan.options import build_options, join_places
from tests.option_helpers import place, street_graph
from tests.test_concepts import FIELDS, NETWORK, STEPS, concept_graph, write
from tests.test_council_plan import COUNCIL_NODES, COUNCIL_ROADS, DETOUR
from tests.test_map_page import kml_files, map_data_for, page_text, placemarks
from tests.test_report_page import open_page

PROFILE_NETWORK = load_profile("au-nsw").network
LINES = [[[151.1, -33.9], [151.2, -33.9]]]
CONCEPT = [
    {
        "id": "C1",
        "name": "Shaw Street",
        "km": 0.4,
        "verdict": "follows",
        "lines": LINES,
    }
]


def concept_options(concept):
    graph, ratings = street_graph(COUNCIL_NODES, COUNCIL_ROADS)
    found = [place("node/1", "school", 0, 0), place("node/2", "station", 300, 0)]
    joined = join_places(graph, found, [], PROFILE_NETWORK)
    built = build_options(graph, joined, ratings, PROFILE_NETWORK, None, None, concept)
    return {item["id"]: item for item in built}


def test_fr22_24_the_concept_link_keys_are_the_drawable_streets_it_names(tmp_path):
    from bikeplan.concepts import concept_link_keys, load_concepts

    write(tmp_path)
    graph, _ = concept_graph()
    found = concept_link_keys(graph, load_concepts("t", tmp_path))
    assert found == {(0, 1, 0), (1, 2, 0), (2, 3, 0)}


def test_fr22_24_a_concept_with_no_matched_street_gives_no_link_keys(tmp_path):
    from bikeplan.concepts import concept_link_keys, load_concepts

    body = {**FIELDS, "steps": [{**STEPS[3], "order": 1}]}
    (tmp_path / "t-council-concepts.yaml").write_text(yaml.safe_dump([body]))
    graph, _ = concept_graph()
    assert concept_link_keys(graph, load_concepts("t", tmp_path)) == set()


def test_fr22_24_council_concept_is_one_more_option_on_the_same_rules():
    found = concept_options(set(DETOUR))
    assert list(found) == ["calm", "shortest", "separated", "mesh", "concept"]
    assert found["concept"]["name"] == "Council concept"
    assert found["concept"]["links"] == sorted(DETOUR)
    assert set(found["concept"]["totals"]) == set(found["calm"]["totals"])
    assert found["concept"]["km"] > found["calm"]["km"] * 1.19


def test_fr22_24_without_a_concept_there_is_no_such_option():
    assert "concept" not in concept_options(None)


def test_fr22_24_the_concept_lines_make_a_layer_with_its_verdict(data_with_concept):
    layers = kml_files(data_with_concept)
    mark = placemarks(layers["council-concept"])[0]
    text = "".join(mark.find("{http://www.opengis.net/kml/2.2}description").itertext())
    assert "Verdict: follows" in text
    assert "not an approved design" in text


def test_fr22_24_no_concept_gives_no_layer_and_no_error():
    assert "council-concept" not in kml_files(map_data_for())
    assert map_data_for()["concept"] == []


def test_fr22_24_the_map_page_lists_the_concept_layer_off_at_load(tmp_path, data_with_concept):
    path = tmp_path / "map.html"
    path.write_text(page_text(data_with_concept))
    driver = open_page(path)
    try:
        WebDriverWait(driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".layer"))
        labels = [e.text for e in driver.find_elements(By.CSS_SELECTOR, ".layer .lab")]
        assert "Council concept" in labels
        box = driver.find_element(By.ID, "L-concept")
        assert not box.is_selected()
        driver.execute_script("arguments[0].click()", box)
        assert box.is_selected()
        assert [e for e in driver.get_log("browser") if e["level"] == "SEVERE"] == []
    finally:
        driver.quit()


@pytest.fixture(scope="module")
def data_with_concept():
    return map_data_for(
        concept=CONCEPT,
        concept_source={"status": "concept in a council agenda, not an approved design"},
    )


def test_fr22_26_the_report_lists_each_step_with_its_verdict_and_reason(tmp_path):
    from bikeplan.concepts import concept_section, load_concepts, match_steps

    write(tmp_path)
    graph, _ = concept_graph()
    concept = load_concepts("t", tmp_path)[0]
    rows = match_steps(graph, concept, {"links": [[0, 0, 100, 0], [100, 0, 200, 0]]}, NETWORK)
    text = concept_section(concept, rows)
    assert 'id="council-concept"' in text
    for row in rows:
        assert row["name"] in text
        assert row["reason"] in text
    for word in ("follows", "differs", "unresolved"):
        assert f'data-verdict="{word}"' in text
    assert "not an approved design" in text
    assert "<details" in text


def test_fr22_26_no_concept_gives_no_section():
    from bikeplan.concepts import concept_section

    assert concept_section(None, []) == ""


def test_fr22_24_the_layer_lines_are_longitude_latitude_pairs(tmp_path):
    from bikeplan.concepts import concept_lines, load_concepts, match_steps

    write(tmp_path)
    graph, _ = concept_graph()
    rows = match_steps(graph, load_concepts("t", tmp_path)[0], PICK_LINES, NETWORK)
    found = concept_lines(rows, graph.graph["crs"])
    assert [row["id"] for row in found] == ["C1", "C2", "C3"]
    from pyproj import Transformer

    lon, lat = Transformer.from_crs(graph.graph["crs"], 4326, always_xy=True).transform(0, 0)
    assert found[0]["lines"][0][0] == [round(lon, 5), round(lat, 5)]
    assert all(len(point) == 2 for row in found for line in row["lines"] for point in line)


PICK_LINES = {"links": [[0, 0, 100, 0]]}
