import re

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from bikeplan import main
from tests.test_edition_browser import open_page
from tests.test_map_page import kml_files, map_data_for, page_text
from tests.test_paths_today import REGION, with_paths

BANNED = re.compile(
    r"safe for all ages|\b(?:is|are) safe\b|\bsafe for (?:a|an|every) ",
    re.I,
)
DATA_SCRIPT = re.compile(r'<script[^>]*type="application/json"[^>]*>.*?</script>', re.S)


@pytest.fixture(scope="module")
def data():
    return map_data_for()


@pytest.fixture(scope="module")
def page(data, tmp_path_factory):
    path = tmp_path_factory.mktemp("wording-map") / "map.html"
    path.write_text(page_text(data))
    return path


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    folder = with_paths(tmp_path_factory.mktemp("wording-snapshot"))
    out = tmp_path_factory.mktemp("wording-out")
    assert main(["report", REGION, "--snapshot", str(folder), "--out", str(out)]) == 0
    return out


def visible(text):
    return DATA_SCRIPT.sub("", text)


def test_fr21_9_the_map_page_heads_its_stages_with_the_all_ages_test(data):
    text = page_text(data)
    assert '<h2 id="h-stages" class="eyebrow">Trips that pass the all-ages test</h2>' in text
    assert not BANNED.findall(visible(text))


def test_fr21_9_no_built_html_page_says_safe_for_all_ages_or_that_a_street_is_safe(built):
    pages = sorted(built.glob("*.html"))
    assert pages
    for path in pages:
        found = BANNED.findall(visible(path.read_text()))
        assert not found, (path.name, found)


def test_fr21_9_no_layer_file_says_a_link_is_safe_for_all_ages(data):
    for name, blob in kml_files(data).items():
        assert not BANNED.findall(blob.decode()), name


def test_fr21_9_the_glossary_says_how_many_trips_pass_the_all_ages_test(built):
    text = (built / "report.html").read_text()
    glossary = text[text.index('id="report-glossary"') :]
    assert "how many trips pass the all-ages test" in glossary


def test_fr21_9_the_search_example_is_a_street_change_and_lists_a_result(page):
    driver = open_page(page, 1200)
    try:
        box = driver.find_element(By.ID, "q")
        example = box.get_attribute("placeholder")
        assert example.startswith("Try ")
        street = example[len("Try ") :]
        box.send_keys(street)
        WebDriverWait(driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, "#list .item"))
        names = [
            e.text.split("\n")[0] for e in driver.find_elements(By.CSS_SELECTOR, "#list .item b")
        ]
        assert street in names
    finally:
        driver.quit()


TRIP_SAFE = re.compile(r"\bsafe trips?\b", re.I)


def test_fr21_9_no_ward_card_or_place_card_calls_a_trip_safe(tmp_path):
    from tests.test_find_place import PLACES, card, open_hash, street_pick
    from tests.test_report_page import data_for, page_for
    from tests.test_story_parts import ward_data

    data = ward_data()
    find = data_for(options=[street_pick()], marks=PLACES)
    data["places"] = find["places"]
    path = tmp_path / "report.html"
    path.write_text(page_for(data))
    driver = open_hash(path, "#find-oak-school")
    try:
        assert card(driver).find_element(By.ID, "pc-today")
        text = driver.find_element(By.TAG_NAME, "body").get_attribute("innerText")
        assert "All-ages trip to" in text
        assert "all-ages trips today" in text
        assert not TRIP_SAFE.findall(text)
    finally:
        driver.quit()
