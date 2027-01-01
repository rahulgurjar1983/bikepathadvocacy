import pytest

from bikeplan.axe import violations
from gates.tests import test_site_trust

site = test_site_trust.site
open_home = test_site_trust.open_home


def chosen(driver, ident):
    driver.execute_script(
        "const p=document.getElementById('pick');p.value=arguments[0];"
        "p.dispatchEvent(new Event('change'));",
        ident,
    )
    return (
        driver.execute_script("return document.getElementById('letter').value"),
        driver.execute_script("return document.getElementById('card').innerText"),
    )


@pytest.mark.parametrize("index", [0, 1])
def test_the_letter_says_a_route_reaches_the_schools_place_and_gates_need_checking(site, index):
    driver = open_home(site, 1440, False)
    try:
        letter, _ = chosen(driver, site[1][index])
        assert "of 1 schools with an all-ages route to the school's place on the map" in letter
        assert "School gates still need checking on site." in letter
    finally:
        driver.quit()


@pytest.mark.parametrize("index", [0, 1])
def test_the_council_card_gives_a_short_school_form_that_fits_at_360_px(site, index):
    driver = open_home(site, 360, False)
    try:
        _, card = chosen(driver, site[1][index])
        assert "with an all-ages route" not in card
        assert "reached on the map. Gates not checked." in card.replace("\n", " ")
        assert driver.execute_script(
            "return document.documentElement.scrollWidth <= document.documentElement.clientWidth"
        )
        assert violations(driver) == []
    finally:
        driver.quit()
