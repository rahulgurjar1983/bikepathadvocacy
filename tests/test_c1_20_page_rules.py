import copy
import dataclasses
import re

import pytest

from bikeplan import main
from bikeplan.config import load_region
from bikeplan.report_page import five_minute_page
from tests.test_map_page import PATHS
from tests.test_report_page import data_for, open_page, page_for

NAME = "town"
NOTE = "return document.getElementById('pathnote').innerText;"
TITLE = "return document.querySelector('h1').innerText;"


def paths_with(total, pick):
    paths = copy.deepcopy(PATHS)
    paths[0]["km"] = total
    paths[0]["on_pick"] = pick
    for other in paths[1:]:
        other["km"] = 0.0
        other["on_pick"] = 0.0
    return paths


def script_of(tmp_path, page, script):
    path = tmp_path / "report.html"
    path.write_text(page)
    driver = open_page(path)
    try:
        return driver.execute_script(script)
    finally:
        driver.quit()


def folder_with(tmp_path, page):
    folder = tmp_path / "pages"
    folder.mkdir()
    (folder / f"{NAME}-report.html").write_text(page)
    return folder


@pytest.fixture(scope="module")
def good_page():
    return page_for(data_for())


def test_fr20_19_a_path_length_of_100_km_or_more_prints_with_no_decimal(tmp_path):
    page = page_for(data_for(paths=paths_with(259.4, 125.2)))
    note = script_of(tmp_path, page, NOTE)
    assert note.startswith("259 km of bike paths")
    assert "125 km of them" in note
    assert "259.4" not in note and "125.2" not in note


def test_fr20_19_a_path_length_under_100_km_keeps_its_decimal(tmp_path):
    page = page_for(data_for(paths=paths_with(99.96, 12.3)))
    note = script_of(tmp_path, page, NOTE)
    assert note.startswith("100 km of bike paths")
    assert "12.3 km of them" in note


def test_fr20_8_a_long_council_name_keeps_the_title_within_10_words(tmp_path):
    region = dataclasses.replace(load_region("regions/au-nsw-bayside.yaml"), name="City of Sydney")
    page = five_minute_page(region, data_for(), "", '<section id="options"></section>', ())
    title = script_of(tmp_path, page, TITLE)
    assert len(title.split()) <= 10
    assert "Sydney" in title
    assert "All-ages bike routes" in title


def test_fr20_8_the_bayside_title_keeps_its_words(tmp_path, good_page):
    title = script_of(tmp_path, good_page, TITLE)
    quote = "\N{RIGHT SINGLE QUOTATION MARK}"
    assert title == f"All-ages bike routes for Bayside{quote}s schools, stations and shops"


def test_fr20_23_pages_prints_every_measured_line_and_exits_0_when_all_are_met(
    good_page, tmp_path, capsys
):
    code = main(["checks", "--pages", str(folder_with(tmp_path, good_page))])
    out = capsys.readouterr().out
    assert code == 0
    for spec_id in ("FR-20.7", "FR-20.8", "FR-20.19", "FR-20.20", "FR-20.21", "FR-20.22"):
        assert spec_id in out
    assert f"{NAME}-report.html: words at load:" in out
    assert "of at most 1,000, met" in out


def test_fr20_23_pages_exits_1_naming_the_rule_and_the_number_when_one_fails(
    good_page, tmp_path, capsys
):
    bad = good_page.replace("</main>", "<p>It is 12345 here.</p></main>", 1)
    code = main(["checks", "--pages", str(folder_with(tmp_path, bad))])
    captured = capsys.readouterr()
    assert code == 1
    assert re.search(r"FR-20\.19.*plain words broken: 1 of at most 0, fails", captured.err)


def test_fr20_23_pages_exits_1_when_the_folder_holds_no_report(tmp_path, capsys):
    folder = tmp_path / "empty"
    folder.mkdir()
    (folder / "notes.html").write_text("<p>x</p>")
    code = main(["checks", "--pages", str(folder)])
    assert code == 1
    assert "no report" in capsys.readouterr().err
