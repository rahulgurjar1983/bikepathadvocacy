import json
import shutil
from pathlib import Path

import networkx as nx
import pytest
from shapely.geometry import box

from bikeplan import school_list
from bikeplan.access import places
from bikeplan.config import load_region
from bikeplan.report import map_places
from bikeplan.schools import snapshot_school_inputs
from tests.test_access_places import M_PER_DEGREE, node, snapshot_of

BAYSIDE = "regions/au-nsw-bayside.yaml"


def school(osm_id, lon, name=None, lat=-36.95, **extra):
    tags = {"amenity": "school", **extra}
    if name:
        tags["name"] = name
    return node(osm_id, lon, tags, lat=lat)


def real_folder(tmp_path, elements):
    tmp_path.mkdir(exist_ok=True)
    folder = snapshot_of(tmp_path, elements)
    (folder / "manifest.json").write_text("{}")
    return folder


def kept_names(found):
    return sorted(place["name"] for place in found if place["type"] == "school")


MIXED = [
    school(1, 145.01, "Bexley North Public School"),
    school(2, 145.02, "Little Gums Preschool"),
    school(3, 145.03, "University of Sydney Building K"),
    school(4, 145.04),
    school(5, 145.05, "Centenary Quadrangle"),
    school(6, 145.06, "Saint Gabriel's Catholic Primary School Bexley"),
    school(7, 145.07, "Moriah War Memorial College"),
    school(8, 145.08, "Sunny Days Child Care"),
    school(9, 145.09, "Waverley Bus Shelter"),
]


def test_fr7_1_a_run_for_an_nsw_council_keeps_only_schools_on_the_state_lists(tmp_path):
    found = places(real_folder(tmp_path, MIXED), load_region(BAYSIDE))
    assert kept_names(found) == [
        "Bexley North Public School",
        "Moriah War Memorial College",
        "Saint Gabriel's Catholic Primary School Bexley",
    ]


def test_fr7_1_a_preschool_with_a_school_name_is_still_left_out(tmp_path):
    elements = [
        school(1, 145.01, "Bexley North Public School Preschool"),
        school(2, 145.02, "North Brighton Pre-School"),
        school(3, 145.03, "Bexley North Public School"),
    ]
    found = places(real_folder(tmp_path, elements), load_region(BAYSIDE))
    assert kept_names(found) == ["Bexley North Public School"]


def test_fr7_1_two_sites_of_one_school_count_once(tmp_path):
    near = 145.01 + 400 / M_PER_DEGREE
    elements = [
        school(1, 145.01, "Bexley North Public School"),
        school(2, near, "Bexley North Public School"),
    ]
    found = places(real_folder(tmp_path, elements), load_region(BAYSIDE))
    assert [place["osm_id"] for place in found] == ["node/1"]


def test_fr7_1_the_same_name_far_apart_is_two_schools(tmp_path):
    far = 145.01 + 5000 / M_PER_DEGREE
    elements = [
        school(1, 145.01, "Bexley North Public School"),
        school(2, far, "Bexley North Public School"),
    ]
    found = places(real_folder(tmp_path, elements), load_region(BAYSIDE))
    assert [place["osm_id"] for place in found] == ["node/1", "node/2"]


def test_fr7_1_other_places_are_not_touched_by_the_school_list(tmp_path):
    elements = [
        school(1, 145.01, "Little Gums Preschool"),
        node(2, 145.02, {"amenity": "university", "name": "University of Sydney"}),
        node(3, 145.03, {"amenity": "library"}),
    ]
    found = places(real_folder(tmp_path, elements), load_region(BAYSIDE))
    assert sorted(place["type"] for place in found) == ["library", "university"]


@pytest.mark.parametrize("region_file", ["regions/test-grid.yaml", "regions/gb-cambridge.yaml"])
def test_fr7_1_a_region_outside_nsw_or_without_a_relation_keeps_every_school(tmp_path, region_file):
    found = places(real_folder(tmp_path, MIXED), load_region(region_file))
    assert len(kept_names(found)) == 9


def test_fr7_1_places_without_a_region_keep_every_school(tmp_path):
    assert len(kept_names(places(real_folder(tmp_path, MIXED)))) == 9


def test_fr7_1_a_missing_school_list_stops_the_run_and_names_the_file(tmp_path, monkeypatch):
    shutil.copy("references/nsw-schools.yaml", tmp_path / "nsw-schools.yaml")
    monkeypatch.setattr(school_list, "REFERENCES", tmp_path)
    with pytest.raises(FileNotFoundError, match=r"nsw-schools\.csv"):
        places(real_folder(tmp_path / "snap", MIXED), load_region(BAYSIDE))


def test_fr7_1_the_map_layer_drops_what_the_run_drops(tmp_path):
    folder = real_folder(tmp_path, MIXED)
    every = [p for p in map_places(folder) if p["kind"] == "school"]
    real = [
        p for p in map_places(folder, Path("references/nsw-schools.csv")) if p["kind"] == "school"
    ]
    assert (len(every), len(real)) == (9, 3)


def test_fr7_1_school_sites_for_the_trips_follow_the_run_filter(tmp_path):
    folder = real_folder(tmp_path, MIXED)
    graph = nx.MultiDiGraph(crs="EPSG:4326", boundary=box(144, -38, 146, -36))
    every, _ = snapshot_school_inputs(folder, graph, {})
    graph.graph["school_list"] = Path("references/nsw-schools.csv")
    real, _ = snapshot_school_inputs(folder, graph, {})
    assert (len(every), len(real)) == (9, 3)
    assert json.loads((folder / "places.json").read_text())["elements"] == MIXED


def test_fr7_1_a_made_up_snapshot_without_a_manifest_keeps_every_school(tmp_path):
    found = places(snapshot_of(tmp_path, MIXED), load_region(BAYSIDE))
    assert len(kept_names(found)) == 9
