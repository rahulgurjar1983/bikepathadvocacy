from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait

from bikeplan.cost import load_rates
from tests.test_map_page import map_data_for, page_text
from tests.test_report_page import data_for, open_page, page_for
from tests.test_story_parts import FIVE_KINDS, many_spots, work

SITE = "https://rahulgurjar1983.github.io/bikepathadvocacy/"
IMAGE = SITE + "share.png"
ADDRESS = "rahulgurjar1983.github.io/bikepathadvocacy"
LINE = "One resident" + chr(8217) + "s plan, not a council plan"
EVIDENCE = '<section id="school-sites"><h2>Coverage of mapped sites</h2><p>Sites.</p></section>'
SHARE_KEYS = [
    "og:type",
    "og:title",
    "og:description",
    "og:url",
    "og:image",
    "og:image:alt",
    "twitter:card",
    "twitter:title",
    "twitter:description",
    "twitter:image",
    "twitter:image:alt",
]


def shown(tmp_path, data, width=1440, evidence=EVIDENCE):
    path = tmp_path / "report.html"
    path.write_text(page_for(data, evidence=evidence))
    return open_page(path, width)


def tags(driver):
    return driver.execute_script(
        "return Object.fromEntries([...document.querySelectorAll('head meta')]"
        ".filter(m => m.getAttribute('property') || /^twitter:/.test(m.name))"
        ".map(m => [m.getAttribute('property') || m.name, m.content]))"
    )


def check_owner_line(driver, name, width):
    line = driver.find_element(By.CSS_SELECTOR, ".owner")
    assert line.text.startswith(LINE)
    assert line.is_displayed()
    assert line.rect["y"] + line.rect["height"] <= (844 if width < 500 else 900)
    home = line.find_element(By.XPATH, ".//a[normalize-space()='Home']")
    fix = line.find_element(By.XPATH, ".//a[normalize-space()='Tell me what is wrong']")
    assert home.get_dom_attribute("href") == "../"
    assert fix.get_dom_attribute("href") == "../#fix"
    assert driver.find_element(By.TAG_NAME, "body").get_attribute("textContent").count(ADDRESS) == 1
    assert not driver.find_elements(
        By.CSS_SELECTOR, "form, a[href^='mailto:'], a[href^='tel:'], input[type=email]"
    )


def check_share(found, page_url):
    assert set(found) >= set(SHARE_KEYS)
    assert found["og:type"] == "website"
    assert found["og:url"] == page_url
    assert found["og:image"] == IMAGE
    assert found["twitter:image"] == IMAGE
    assert found["twitter:card"] == "summary_large_image"
    assert found["og:title"] == found["twitter:title"]
    assert found["og:description"] == found["twitter:description"]
    assert found["og:image:alt"] == found["twitter:image:alt"]
    assert all(found[key].strip() for key in SHARE_KEYS)


def test_fr20_7_the_report_says_whose_it_is_with_a_home_and_a_correction_link(tmp_path):
    for width in (1440, 390):
        driver = shown(tmp_path, data_for(), width)
        try:
            check_owner_line(driver, "Bayside", width)
            main = driver.find_element(By.TAG_NAME, "main")
            line = driver.find_element(By.CSS_SELECTOR, ".owner")
            assert line.rect["y"] < main.rect["y"] + 200
        finally:
            driver.quit()


def test_fr20_7_the_report_carries_og_and_twitter_tags_with_the_full_share_image(tmp_path):
    driver = shown(tmp_path, data_for())
    try:
        check_share(tags(driver), SITE + "bayside/")
        assert tags(driver)["og:title"] == "Bike paths in Bayside Council, New South Wales"
    finally:
        driver.quit()


def test_fr21_3_the_map_page_says_whose_it_is_and_carries_the_share_tags(tmp_path):
    path = tmp_path / "map.html"
    path.write_text(page_text(map_data_for()))
    driver = open_page(path)
    try:
        check_owner_line(driver, "Bayside", 1440)
        check_share(tags(driver), SITE + "bayside/map.html")
    finally:
        driver.quit()


def test_fr20_3_the_hero_school_tile_says_what_the_count_means_with_the_run_number(tmp_path):
    for confirmed in (0, 2):
        driver = shown(tmp_path, data_for(school_gates=confirmed))
        try:
            tile = driver.find_element(By.ID, "t-sch-l")
            assert "route" in tile.text and "place on the map" in tile.text
            assert (
                "gates are not checked" in tile.text.lower()
                or "gates not checked" in tile.text.lower()
            )
            assert f"{confirmed} of 3" in tile.text
            link = tile.find_element(By.TAG_NAME, "a")
            assert link.get_attribute("href").endswith("#school-sites")
        finally:
            driver.quit()


def test_fr20_3_the_stage_table_says_the_same_and_the_link_opens_the_coverage(tmp_path):
    driver = shown(tmp_path, data_for(school_gates=2, rates=load_rates()))
    try:
        note = driver.find_element(By.ID, "compare-schools")
        assert "place on the map" in note.text
        assert "2 of 3" in note.text
        assert driver.execute_script("return document.getElementById('evidence').open") is False
        link = note.find_element(By.TAG_NAME, "a")
        driver.execute_script(
            "arguments[0].scrollIntoView({block: 'center', behavior: 'instant'})", link
        )
        link.click()
        WebDriverWait(driver, 10).until(
            lambda d: d.execute_script("return document.getElementById('evidence').open")
        )
        assert driver.find_element(By.ID, "school-sites").is_displayed()
    finally:
        driver.quit()


def test_fr20_4_the_hero_cost_says_it_uses_2025_victorian_rates(tmp_path):
    driver = shown(tmp_path, data_for(rates=load_rates()))
    try:
        label = driver.find_element(By.CSS_SELECTOR, ".tile.cost .l").text
        assert label == "rough cost from 2025 Victorian rates"
        assert label in driver.find_element(By.ID, "cost-note").text
    finally:
        driver.quit()


def test_fr20_7_a_test_grid_page_with_every_new_sentence_stays_within_1000_words(tmp_path):
    found = many_spots(12)
    index = len(found["works"])
    for number, (name, fix) in enumerate(FIVE_KINDS):
        found["works"].append(work(name, fix, 3.0 - number * 0.1, number))
    found["steps"][1]["works"] = [0, *range(index, index + len(FIVE_KINDS))]
    data = data_for(options=[found], rates=load_rates(), parking_total=1000, school_gates=0)
    driver = shown(tmp_path, data)
    try:
        counted = int(driver.execute_script("return document.documentElement.dataset.words"))
        assert counted <= 1000
        assert "One resident" in driver.find_element(By.CSS_SELECTOR, ".owner").text
        folded = driver.execute_script(
            "return [...document.querySelectorAll('#spotrest li')].every(e => !e.checkVisibility())"
        )
        assert folded
    finally:
        driver.quit()


def test_fr20_13_ten_spots_show_five_and_fold_five_in_a_closed_disclosure(tmp_path):
    driver = shown(tmp_path, data_for(options=[many_spots(10)]))
    try:
        rest = driver.find_element(By.ID, "spotrest")
        assert rest.get_attribute("open") is None
        assert driver.find_element(By.ID, "spotsum").text == "Show 5 more spots"
        assert len(driver.find_elements(By.CSS_SELECTOR, "#spotfirst li")) == 5
        assert len(driver.find_elements(By.CSS_SELECTOR, "#spotlater li")) == 5
        assert not any(
            e.is_displayed() for e in driver.find_elements(By.CSS_SELECTOR, "#spotlater li")
        )
        summary = driver.find_element(By.ID, "spotsum")
        driver.execute_script("arguments[0].focus()", summary)
        summary.send_keys(Keys.ENTER)
        later = driver.find_elements(By.CSS_SELECTOR, "#spotlater li button")
        assert all(e.is_displayed() for e in later)
        numbers = [e.text.split("\n")[0] for e in later]
        assert numbers == ["6", "7", "8", "9", "10"]
    finally:
        driver.quit()


def test_fr20_3_the_confirmed_gate_count_is_the_school_sites_with_a_confirmed_entrance():
    from bikeplan.schools import confirmed_gates
    from tests.test_school_sites import school_case

    coverage = school_case()
    frontier = {
        "default": "shipped",
        "scenarios": [
            {
                "id": "shipped",
                "recommended_stop": 0,
                "trip_packages": [{"school_coverage": coverage}],
            }
        ],
    }
    expected = sum(1 for site in coverage["sites"] if site["entrances"])
    assert expected >= 1
    assert confirmed_gates(frontier) == expected
    bare = {
        "default": "x",
        "scenarios": [{"id": "x", "recommended_stop": 0, "trip_packages": [{}]}],
    }
    assert confirmed_gates(bare) == 0


def test_fr20_7_the_fix_texts_keep_the_30_kmh_limit_and_the_protected_lane(tmp_path):
    found = many_spots(12)
    index = len(found["works"])
    for number, (name, fix) in enumerate(FIVE_KINDS):
        found["works"].append(work(name, fix, 3.0 - number * 0.1, number))
    found["steps"][1]["works"] = [0, *range(index, index + len(FIVE_KINDS))]
    data = data_for(options=[found], rates=load_rates(), parking_total=1000, school_gates=0)
    driver = shown(tmp_path, data)
    try:
        text = driver.execute_script("return document.body.textContent")
        assert "A 30 km/h limit and planters stop cars cutting through." in text
        assert "make way for a protected lane each way." in text
    finally:
        driver.quit()
