import re

import pytest
from selenium.webdriver.common.by import By

from bikeplan import main
from tests.test_c1_23_council_trust import shown
from tests.test_page_measures_more import SPEC_IDS, fails, measured, met
from tests.test_report_page import data_for, page_for
from tests.test_story_parts import many_spots

LABEL = "Tab key misses"


@pytest.fixture(scope="module")
def ten_spot_page():
    return page_for(data_for(options=[many_spots(10)]))


def planted(page, script):
    return page.replace("</body>", f"<script>{script}</script></body>", 1)


def test_fr20_21_ten_spots_with_five_in_a_closed_disclosure_are_all_reached_by_tab(
    ten_spot_page, tmp_path
):
    met(measured(tmp_path / "ok", ten_spot_page), "FR-20.21", LABEL)
    button = planted(ten_spot_page, "document.querySelector('#spotlater button').tabIndex = -1;")
    fails(measured(tmp_path / "button", button), "FR-20.21", LABEL)
    summary = planted(ten_spot_page, "document.getElementById('spotsum').tabIndex = -1;")
    fails(measured(tmp_path / "summary", summary), "FR-20.21", LABEL)


def test_fr20_3_the_hero_school_label_is_short_and_links_to_the_coverage(tmp_path):
    driver = shown(tmp_path, data_for(school_gates=2))
    try:
        tile = driver.find_element(By.ID, "t-sch-l")
        assert tile.text == "of 3 schools reached on the map. Gates not checked."
        link = tile.find_element(By.TAG_NAME, "a")
        assert link.text == "Gates not checked"
        assert link.get_attribute("href").endswith("#school-sites")
    finally:
        driver.quit()


def test_fr20_23_a_failing_release_check_prints_the_rule_file_value_and_limit(tmp_path, capsys):
    bad = page_for(data_for()).replace("</main>", "<p>It is 12345 here.</p></main>", 1)
    root = tmp_path / "tree"
    (root / "specs").mkdir(parents=True)
    rows = "".join(f"| {i} | Needs a measure. | MUST |\n" for i in SPEC_IDS)
    cover = "".join(f"| {i} | Measured |\n" for i in SPEC_IDS)
    (root / "specs/20-a.md").write_text(
        f"# Spec 20\n\n| ID | Requirement | Priority |\n|----|---|---|\n{rows}\n"
        f"| Spec ID | What the tests show |\n|---|---|\n{cover}"
    )
    (root / "SPECIFICATION.md").write_text("# Master\n")
    (root / "PROGRESS.md").write_text("")
    cases = "".join(
        f'<testcase classname="t" name="test_fr20_{i[6:].replace(".", "_")}_a"/>' for i in SPEC_IDS
    )
    junit = tmp_path / "junit.xml"
    junit.write_text(f"<testsuites><testsuite>{cases}</testsuite></testsuites>")
    release = measured(tmp_path / "rel", bad)
    out = tmp_path / "checks.html"
    code = main(
        ["checks", str(junit), "--root", str(root), "--out", str(out), "--release", str(release)]
    )
    err = capsys.readouterr().err
    assert code == 1
    assert re.search(
        r"FR-20\.19.*town-report\.html: plain words broken: 1 of at most 0, fails", err
    )
