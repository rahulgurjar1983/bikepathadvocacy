import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest
from selenium import webdriver

from bikeplan.axe import violations

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/build_site.py"
EPOCH = "1798761600"


def report(date):
    stage = {
        "km": 10.0,
        "score": 50.0,
        "park": 7,
        "lane": 0.5,
        "slow": 1.5,
        "cost_low": 1.0,
        "cost_high": 2.0,
        "cost_missing": 0,
        "places": {"school": 1, "station": 0, "town_centre": 0},
        "trips": 12,
    }
    data = {
        "joined": {"school": {"joined": 1, "unjoined": 0}},
        "stages": {"today": stage, "first": stage, "works": stage},
        "places": [{"type": "school", "name": "Bay Primary School", "t": [1, 0, 0]}],
        "parking_total": 100,
    }
    return (
        f"<p>I used OpenStreetMap data from {date}.</p>"
        f'<script id="data" type="application/json">{json.dumps(data)}</script>'
    )


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    base = tmp_path_factory.mktemp("trust")
    reports = base / "reports"
    reports.mkdir()
    ids = [item["id"] for item in json.loads((ROOT / "site/councils.json").read_text())]
    (reports / f"{ids[0]}-report.html").write_text(report("1 October 2026"))
    (reports / f"{ids[1]}-report.html").write_text(report("22 October 2026"))
    out = base / "out"
    env = {**os.environ, "SOURCE_DATE_EPOCH": EPOCH}
    result = subprocess.run(
        [sys.executable, str(SCRIPT), str(reports), str(out)],
        capture_output=True,
        text=True,
        env=env,
    )
    assert result.returncode == 0, result.stderr
    return out, ids[:2]


def page(site):
    return (site[0] / "index.html").read_text()


def words(html):
    body = re.sub(r"<script.*?</script>|<style.*?</style>", "", html, flags=re.S)
    return " ".join(re.sub(r"<[^>]+>", " ", body).split())


def test_the_home_page_states_the_school_count_rule_it_really_uses(site):
    text = words(page(site))
    assert "can be lower than the one in the report" not in text
    assert "the reports still need the same fix" not in text
    assert "The report counts every mapped school site" in text
    assert "counts once" in text


def test_the_home_page_no_longer_calls_the_bexley_road_crossing_a_current_miss(site):
    text = words(page(site))
    assert "Veron Road is one: a path under the bridge is already there" not in text
    assert "Bexley Road and Veron Road" in text
    assert "I fixed that on 29 December 2026" in text


def test_who_made_the_plans_and_that_they_are_not_council_plans_come_before_the_picker(site):
    html = page(site)
    top = words(html.split('<label for="pick">')[0])
    assert "Rahul Gurjar" in top
    assert "Kogarah" in top
    assert "These are not council plans" in top
    assert "no council has approved or funded them" in top


def test_what_you_can_do_comes_before_the_picker_and_names_three_steps(site):
    html = page(site)
    head = html.split('<label for="pick">')[0]
    assert "What you can do" in head
    for target in ('href="#pick"', 'href="#fix"', 'href="#letter-h"'):
        assert target in head
    assert 'id="fix"' in html
    assert 'id="letter-h"' in html


def test_the_page_says_a_correction_needs_a_github_account_and_what_to_include(site):
    html = page(site)
    text = words(html)
    assert "you need a free GitHub account" in text
    assert "Issues on GitHub are public" in text
    for item in ("your council", "the street or place", "what is wrong", "how you know"):
        assert item in text
    assert "github.com/rahulgurjar1983/bikepathadvocacy/issues/new" in html


def test_no_email_phone_or_third_party_form_is_published_and_one_place_holds_a_later_address(site):
    html = page(site)
    assert html.count("const CONTACT=null;") == 1
    assert "CONTACT" in html.split("const CONTACT=null;", 1)[1]
    for banned in ("mailto:", "tel:", "forms.gle", "docs.google.com/forms", "typeform", "@"):
        assert banned not in html.replace("@media", "")


def test_the_share_tags_cover_twitter_and_the_image_has_a_description(site):
    html = page(site)
    for tag in (
        'name="twitter:image" content="https://rahulgurjar1983.github.io/bikepathadvocacy/share.png"',
        'name="twitter:title"',
        'name="twitter:description"',
        'property="og:image:alt"',
        'name="twitter:image:alt"',
    ):
        assert tag in html


def test_robots_allows_indexing_and_points_to_the_sitemap(site):
    robots = (site[0] / "robots.txt").read_text().split()
    assert "Allow:" in robots
    assert "Disallow:" not in robots
    assert "https://rahulgurjar1983.github.io/bikepathadvocacy/sitemap.xml" in robots


def test_the_sitemap_lists_the_home_page_and_every_council_page_that_was_built(site):
    out, ids = site
    xml = (out / "sitemap.xml").read_text()
    base = "https://rahulgurjar1983.github.io/bikepathadvocacy/"
    found = re.findall(r"<loc>([^<]+)</loc>", xml)
    slugs = [i.removeprefix("au-nsw-") for i in ids]
    assert found == [base, *[f"{base}{slug}/" for slug in slugs]]


def test_the_page_shows_when_the_site_was_built_and_the_range_of_map_data_dates(site):
    html = page(site)
    assert 'id="updated"' in html
    build = json.loads(html.split("const BUILD=", 1)[1].split(";\n", 1)[0])
    assert build == {"built": "1 January 2027", "maps": ["1 October 2026", "22 October 2026"]}


def open_home(site, width, dark):
    options = webdriver.ChromeOptions()
    for flag in ("--headless=new", "--no-sandbox", "--proxy-server=http://127.0.0.1:9"):
        options.add_argument(flag)
    driver = webdriver.Chrome(options=options)
    driver.execute_cdp_cmd(
        "Emulation.setDeviceMetricsOverride",
        {"width": width, "height": 800, "deviceScaleFactor": 1, "mobile": width < 500},
    )
    driver.execute_cdp_cmd(
        "Emulation.setEmulatedMedia",
        {"features": [{"name": "prefers-color-scheme", "value": "dark" if dark else "light"}]},
    )
    driver.get((site[0] / "index.html").resolve().as_uri())
    driver.implicitly_wait(5)
    return driver


@pytest.mark.parametrize(("width", "dark"), [(360, False), (360, True), (1440, False)])
def test_the_home_page_passes_axe_and_does_not_scroll_sideways(site, width, dark):
    driver = open_home(site, width, dark)
    try:
        assert violations(driver) == []
        assert driver.execute_script(
            "return document.documentElement.scrollWidth <= document.documentElement.clientWidth"
        )
        top = driver.execute_script(
            "return document.getElementById('fix-link').getBoundingClientRect().top"
        )
        assert top < 900
    finally:
        driver.quit()
