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
        assert (
            "of 1 schools with an all-ages route. The route reaches the school's place on the map."
            in letter
        )
        assert letter.count("checking on site") == 1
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


@pytest.mark.parametrize("index", [0, 1])
def test_the_letter_is_the_residents_own_voice_in_short_sentences(site, index):
    driver = open_home(site, 1440, False)
    try:
        letter, _ = chosen(driver, site[1][index])
        assert "the shops. That includes people of any age." in letter
        assert (
            "I modelled it from open data. The streets and the school gates need checking on site."
        ) in letter
        assert "It is modelled" not in letter
        assert ". Its rough cost is " in letter
        assert ", and its rough cost" not in letter
        body = letter.split("A resident's plan for", 1)[1].split("\n\n")[0]
        assert all(len(part.split()) <= 25 for part in body.split(". "))
    finally:
        driver.quit()
