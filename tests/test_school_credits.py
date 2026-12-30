import json
import shutil
from pathlib import Path

import pytest
import yaml

from bikeplan import main, school_list
from bikeplan.access import places
from bikeplan.config import load_region
from bikeplan.map_page import footer
from bikeplan.report_page import credits
from tests.test_access_places import node
from tests.test_school_list import BAYSIDE, MIXED, real_folder

SIDECAR = Path("references/nsw-schools.yaml")
LIST = Path("references/nsw-schools.csv")
SPATIAL_CREDIT = "© State of New South Wales (DCS Spatial Services)"
TERMS = "https://portal.spatial.nsw.gov.au/portal/apps/sites/#/homepage/pages/terms-of-service"
GOVERNMENT_QUOTE = (
    "NSW Department of Education data is licensed under a Creative Commons Attribution 4.0 "
    "International (CC BY 4.0) licence."
)
GOVERNMENT_URL = (
    "https://data.nsw.gov.au/data/dataset/nsw-education-nsw-public-schools-master-dataset"
)
GRID = "tests/fixtures/test-grid/snapshot"
GRID_REGION = Path("regions/test-grid.yaml")


def empty_references(tmp_path, monkeypatch):
    folder = tmp_path / "references"
    folder.mkdir()
    monkeypatch.setattr(school_list, "REFERENCES", folder)
    return folder


def test_fr7_1_a_real_nsw_run_without_the_sidecar_fails_and_names_it(tmp_path, monkeypatch):
    empty_references(tmp_path, monkeypatch)
    with pytest.raises(FileNotFoundError, match=r"references/nsw-schools\.yaml"):
        places(real_folder(tmp_path / "snap", MIXED), load_region(BAYSIDE))


def test_fr7_1_the_made_up_grid_and_a_snapshot_without_a_manifest_run_without_any_list(
    tmp_path, monkeypatch
):
    empty_references(tmp_path, monkeypatch)
    grid = real_folder(tmp_path / "grid", MIXED)
    assert places(grid, load_region("regions/test-grid.yaml"))
    bare = tmp_path / "bare"
    bare.mkdir()
    shutil.copytree(grid, bare / "snap")
    (bare / "snap" / "manifest.json").unlink()
    assert places(bare / "snap", load_region(BAYSIDE))
    with pytest.raises(FileNotFoundError, match=r"nsw-schools\.yaml"):
        places(grid, load_region(BAYSIDE))


def test_fr7_1_a_missing_list_file_stops_a_snapshot_with_no_school_in_it(tmp_path, monkeypatch):
    folder = empty_references(tmp_path, monkeypatch)
    shutil.copy(SIDECAR, folder / "nsw-schools.yaml")
    library = [node(1, 145.01, {"amenity": "library", "name": "Bexley Library"})]
    with pytest.raises(FileNotFoundError, match=r"nsw-schools\.csv"):
        places(real_folder(tmp_path / "snap", library), load_region(BAYSIDE))


def test_fr7_1_the_sidecar_states_each_licence_with_its_basis():
    data = yaml.safe_load(SIDECAR.read_text())
    spatial, government = data["spatial"], data["government"]
    assert spatial["licence"] == "CC BY 4.0"
    assert "clause 7.2" in spatial["licence_basis"].lower()
    assert spatial["licence_basis_url"] == TERMS
    assert "Creative Commons Attribution By 4.0 (CC BY 4.0) Licence" in spatial["licence_quote"]
    assert "states no licence version" in spatial["licence_note"]
    assert "License Not Specified" in spatial["licence_note"]
    assert spatial["credit"] == SPATIAL_CREDIT
    assert government["licence"] == "CC BY 4.0"
    assert government["licence_quote"] == GOVERNMENT_QUOTE
    assert government["licence_url"] == GOVERNMENT_URL
    assert "licence" not in data
    assert "credit" not in data


def test_fr7_1_the_school_credits_hold_both_lines_with_their_licences():
    rows = school_list.credit_rows(LIST)
    lines = [row["line"] for row in rows]
    assert lines == [
        "NSW Department of Education, Centre for Education Statistics and Evaluation, CC BY 4.0",
        f"{SPATIAL_CREDIT}, CC BY 4.0",
    ]
    for row in rows:
        assert set(row) == {"source", "licence", "attribution", "line"}


def test_fr7_1_a_run_that_applies_the_list_credits_both_sources(tmp_path):
    region = tmp_path / "region.yaml"
    text = GRID_REGION.read_text()
    assert "  geojson: " in text
    region.write_text(
        text.replace(
            "  geojson: tests/fixtures/test-grid/snapshot/boundary.geojson", "  osm_relation: 1"
        )
    )
    out = tmp_path / "out"
    assert main(["run", str(region), "--snapshot", GRID, "--out", str(out)]) == 0
    summary = json.loads((out / "summary.json").read_text())
    lines = {item["line"] for item in summary["credits"]}
    page = (out / "report.html").read_text()
    for row in school_list.credit_rows(LIST):
        assert row["line"] in lines
        assert row["line"] in page.split('id="credits"')[1]
    assert SPATIAL_CREDIT in page
    plain = tmp_path / "plain"
    assert main(["run", str(GRID_REGION), "--snapshot", GRID, "--out", str(plain)]) == 0
    kept = {item["line"] for item in json.loads((plain / "summary.json").read_text())["credits"]}
    assert not any("Spatial Services" in line for line in kept)


def test_fr7_1_the_report_credit_line_and_the_map_footer_name_both_sources():
    lines = [row["line"] for row in school_list.credit_rows(LIST)]
    data = {"tag": "t", "school_credits": lines}
    assert all(line in credits(data) for line in lines)
    assert all(line in footer(load_region(GRID_REGION), data) for line in lines)
    assert SPATIAL_CREDIT not in credits({})
