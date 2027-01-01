from selenium.webdriver.common.by import By

from bikeplan.cost import load_rates
from tests.test_council_plan import council_block, report_with_areas
from tests.test_report_page import data_for, open_page, page_for


def shown(tmp_path, data):
    path = tmp_path / "report.html"
    path.write_text(page_for(data))
    return open_page(path)


def test_fr20_7_the_council_card_second_line_keeps_only_the_bay_and_main_roads_note(tmp_path):
    routes, _ = report_with_areas()
    driver = shown(tmp_path, data_for(council=council_block() | {"routes": routes}))
    try:
        lines = driver.find_elements(By.CSS_SELECTOR, "#card-council p.line")
        assert lines[1].text == "Council\u2019s plan also follows the bay and main roads."
    finally:
        driver.quit()


def test_fr20_7_the_corridor_card_second_line_is_four_words(tmp_path):
    driver = shown(tmp_path, data_for())
    try:
        lines = driver.find_elements(By.CSS_SELECTOR, "#card-tfnsw p.line")
        assert lines[1].text == "Map switch draws them."
    finally:
        driver.quit()


def test_fr20_7_the_cost_note_gives_the_parking_total_in_one_short_sentence(tmp_path):
    driver = shown(tmp_path, data_for(parking_total=100, rates=load_rates()))
    try:
        note = driver.find_element(By.ID, "cost-note").text
        assert note.endswith("Shares are of 100 street parking spaces.")
        caption = driver.find_element(By.CSS_SELECTOR, "#compare caption").get_attribute(
            "textContent"
        )
        assert caption == "Spot parking counts 30 m of kerb a crossing."
    finally:
        driver.quit()


def test_fr20_7_how_i_know_is_three_short_sentences(tmp_path):
    driver = shown(tmp_path, data_for())
    try:
        text = driver.find_element(By.CSS_SELECTOR, "#how .prose").text
        assert text.endswith(
            "A model rates each street by traffic, speed and space. "
            "Ratings are modelled, not measured on site. "
            "Each number links to a recipe anyone can run."
        )
    finally:
        driver.quit()


def test_fr20_7_the_corridor_line_names_the_area_once(tmp_path):
    driver = shown(tmp_path, data_for())
    try:
        text = driver.find_element(By.ID, "tf-text").text
        assert text.startswith("Of Bayside\u2019s TfNSW corridor pieces, my routes cover ")
    finally:
        driver.quit()


def test_fr20_7_one_spot_reads_as_one_spot(tmp_path):
    for count, heading in (
        (1, "1 short spot holds the network back"),
        (2, "2 short spots hold the network back"),
    ):
        data = data_for()
        data["spots"] = data["spots"][:count]
        driver = shown(tmp_path, data)
        try:
            assert heading in driver.find_element(By.ID, "spot-h").text
        finally:
            driver.quit()


def test_fr20_15_the_card_lines_read_whole(tmp_path):
    routes, _ = report_with_areas()
    driver = shown(tmp_path, data_for(council=council_block() | {"routes": routes}))
    try:
        lines = driver.find_elements(By.CSS_SELECTOR, "#card-council p.line")
        assert lines[1].text.startswith("Council\u2019s plan ")
        assert "Council\u2019s also" not in driver.find_element(By.TAG_NAME, "body").text
    finally:
        driver.quit()
