import re
from pathlib import Path

import pytest

from gates.tests import test_site_letter, test_site_trust

ROOT = Path(__file__).resolve().parents[2]
site = test_site_trust.site
open_home = test_site_trust.open_home
chosen = test_site_letter.chosen
ASK = "Please adopt this network as a plan, and fund the design of its first stage."


@pytest.mark.parametrize("index", [0, 1])
def test_the_letter_asks_council_to_adopt_the_network_and_fund_its_design(site, index):
    driver = open_home(site, 1440, False)
    try:
        letter, _ = chosen(driver, site[1][index])
        assert ASK in letter
        assert "survey" not in letter.lower()
        assert "need checking on site" in letter
    finally:
        driver.quit()


def test_no_public_text_asks_council_for_a_survey():
    home = (ROOT / "site/home.html").read_text()
    assert "survey" not in re.sub(r"<script.*?</script>", "", home, flags=re.S).lower()
    assert "fund a survey" not in home
    voice = (ROOT / "VOICE.md").read_text()
    example = voice.split("## Example", 1)[1].split("This is a voice example", 1)[0]
    assert "survey" not in example.lower()
    assert "fund the design" in example
