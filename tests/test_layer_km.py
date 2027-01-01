import math
import re
from itertools import pairwise

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from bikeplan import checks
from tests.test_checks_map import built, pack, plant
from tests.test_map_page import data, open_page, page
from tests.test_report_page import data_for, page_for

__all__ = ["built", "data", "page"]


def length_km(lines):
    total = 0.0
    for line in lines:
        for (lon_a, lat_a), (lon_b, lat_b) in pairwise(line):
            east = math.radians(lon_b - lon_a) * math.cos(math.radians((lat_a + lat_b) / 2))
            total += 6371.0088 * math.hypot(east, math.radians(lat_b - lat_a))
    return total


def test_fr22_1_today_km_is_the_drawn_length_of_the_all_ages_lines(data):
    assert data["today"]
    assert abs(data["today_km"] - length_km(data["today"])) <= 0.05
    assert data["today_km"] > 0


def test_fr22_1_the_council_figure_keeps_stages_km_and_names_what_it_counts(data, page):
    assert data["stages"]["works"]["km"] > 0
    expected = f"{data['stages']['works']['km']:,.1f} km of all-ages streets and paths in Bayside"
    driver = open_page(page)
    try:
        WebDriverWait(driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".layer"))
        assert driver.find_element(By.ID, "allages").text == expected
    finally:
        driver.quit()


def test_fr22_1_the_report_tile_says_all_ages_streets_and_paths_in_the_area():
    text = page_for(data_for())
    label = re.search(r'<span class="n" id="t-km"></span><span class="l">([^<]*)</span>', text)
    assert label[1].startswith("km of all-ages streets and paths in ")
    assert "km of routes for all ages" not in text


def test_fr22_1_a_figure_off_the_drawn_length_by_0_2_km_fails_checks(built, tmp_path):
    page_text_ = (built / "map.html").read_text()
    found = re.search(r'"today_km":\s*([\d.]+)', page_text_)
    assert found
    planted = f"{float(found[1]) + 0.2:.3f}"
    edit = plant("map.html", found[0], f'"today_km": {planted}')
    problems = checks.map_problems(pack(built, tmp_path / "rel", edit))
    assert any("today" in text and "drawn" in text for text in problems)
