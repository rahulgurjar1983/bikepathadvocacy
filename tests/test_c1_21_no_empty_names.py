import copy

from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

from bikeplan import main
from tests.test_map_page import map_data_for, page_text
from tests.test_map_page import open_page as open_map
from tests.test_report_page import MARKS, data_for, open_page, page_for

OAK = MARKS[0]
NO_NAME_STATION = {"lon": 151.13, "lat": -33.93, "type": "station", "name": ""}
NO_NAME_TOWN = {"lon": 151.14, "lat": -33.94, "type": "town_centre", "name": ""}
CHIP_TEXTS = "return [...document.querySelectorAll('#chips button')].map(b=>b.textContent);"
OPTIONS = "return [...document.querySelectorAll('#qlist li')].map(li=>li.textContent);"
JOINS = "return document.getElementById('pc-joins').innerText;"


def run_in(tmp_path, page, script):
    path = tmp_path / "report.html"
    path.write_text(page)
    driver = open_page(path)
    try:
        if script == JOINS:
            box = driver.find_element(By.ID, "q")
            box.send_keys("Oak")
            box.send_keys(Keys.ENTER)
        return driver.execute_script(script)
    finally:
        driver.quit()


def test_fr20_10_an_unnamed_place_gives_no_empty_example_chip(tmp_path):
    marks = [NO_NAME_STATION, NO_NAME_TOWN, OAK]
    chips = run_in(tmp_path, page_for(data_for(marks=marks)), CHIP_TEXTS)
    assert chips
    assert all(chip.strip() for chip in chips)
    assert chips[0] == "Oak School"


def test_fr20_10_a_chip_takes_the_first_named_place_of_its_kind(tmp_path):
    named = {"lon": 151.15, "lat": -33.95, "type": "station", "name": "Central Station"}
    marks = [NO_NAME_STATION, OAK, named]
    chips = run_in(tmp_path, page_for(data_for(marks=marks)), CHIP_TEXTS)
    assert "Central Station" in chips
    assert all(chip.strip() for chip in chips)


def test_fr20_21_a_joined_unnamed_place_takes_the_word_for_its_kind(tmp_path):
    data = copy.deepcopy(data_for(marks=[OAK, NO_NAME_STATION]))
    data["places"][0]["t"] = [0, 1, 1]
    data["places"][0]["j"] = [1]
    data["places"][1]["t"] = [0, 1, 1]
    data["places"][1]["j"] = [0]
    assert run_in(tmp_path, page_for(data), JOINS) == "Station"


def test_fr21_4_an_unnamed_place_on_the_map_takes_the_word_for_its_kind(tmp_path):
    data = map_data_for(marks=[OAK, NO_NAME_STATION])
    assert [p["name"] for p in data["places"]] == ["Oak School", ""]
    path = tmp_path / "map.html"
    path.write_text(page_text(data))
    driver = open_map(path)
    try:
        WebDriverWait(driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".pmark"))
        titles = driver.execute_script(
            "return [...document.querySelectorAll('.pmark')].map(e=>e.parentElement.title)"
        )
        assert sorted(titles) == ["Oak School", "Station"]
        driver.execute_script(
            "[...document.querySelectorAll('.pmark')]"
            ".find(e=>e.parentElement.title==='Station').parentElement.click()"
        )
        heading = WebDriverWait(driver, 10).until(
            lambda d: d.find_elements(By.CSS_SELECTOR, ".leaflet-popup h3")
        )
        assert [h.text for h in heading] == ["Station"]
    finally:
        driver.quit()


def test_fr20_23_a_blocked_page_names_each_axe_rule_impact_and_selector_on_stderr(tmp_path, capsys):
    page = page_for(data_for()).replace("</main>", "<button></button></main>", 1)
    folder = tmp_path / "pages"
    folder.mkdir()
    (folder / "town-report.html").write_text(page)
    code = main(["checks", "--pages", str(folder)])
    captured = capsys.readouterr()
    assert code == 1
    failing = captured.err.index("serious or critical axe-core violations at load")
    detail = [line for line in captured.err[failing:].splitlines() if "button-name" in line]
    assert detail
    assert "critical" in detail[0]
    assert "button" in detail[0].split("button-name", 1)[1]
    assert "button-name" not in captured.out
