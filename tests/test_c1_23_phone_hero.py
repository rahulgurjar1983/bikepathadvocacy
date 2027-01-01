from bikeplan import main
from tests.test_report_page import GRID, SNAPSHOT, open_page

HERO = """
const tiles = [...document.querySelectorAll('.hero .tile')];
return {
  tiles: Math.max(...tiles.map(e => e.getBoundingClientRect().bottom)),
  owner: document.querySelector('.owner').getBoundingClientRect().height,
  side: document.documentElement.scrollWidth - innerWidth,
};
"""


def test_fr20_8_the_owner_line_and_tiles_leave_the_phone_hero_no_lower_than_before(tmp_path):
    out = tmp_path / "out"
    assert main(["run", GRID, "--snapshot", SNAPSHOT, "--out", str(out)]) == 0
    driver = open_page(out / "report.html", 390)
    try:
        driver.execute_cdp_cmd(
            "Emulation.setDeviceMetricsOverride",
            {"width": 390, "height": 844, "deviceScaleFactor": 1, "mobile": True},
        )
        driver.get((out / "report.html").resolve().as_uri())
        got = driver.execute_script(HERO)
    finally:
        driver.quit()
    assert got["tiles"] <= 600
    assert got["owner"] <= 32
    assert got["side"] <= 0
