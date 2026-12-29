import copy

from selenium.webdriver.common.by import By

from bikeplan.config import load_region
from bikeplan.cost import load_rates
from bikeplan.map_data import map_data
from bikeplan.map_page import map_page
from tests.test_map_page import BOUNDARY, PATHS, rich_pick
from tests.test_report_page import (
    CHOICE,
    CORRIDOR,
    JOINED,
    MARKS,
    STREETS,
    lines,
    open_page,
    spot,
    work,
)


def drop_unstepped(options):
    from bikeplan.ladder import drop_unstepped as drop

    return drop(options)


def planted():
    found = rich_pick()
    found["works"] += [
        work("Orphan Street", "quietway", 3.0, 9),
        spot("Orphan Lane", "raised_zebra_crossing", 0.04, 5, trips=0),
    ]
    found["lines"] += [lines(5, at=(151.4, -33.6)), lines(6, at=(151.5, -33.5))]
    return found


def full_report(option):
    from bikeplan.report_page import report_data

    option["steps"][-1]["disruption"]["parking_spaces"] = 13
    return report_data(
        [option],
        CHOICE,
        MARKS,
        JOINED,
        STREETS,
        CORRIDOR,
        BOUNDARY,
        paths=PATHS,
        rates=load_rates(),
    )


def test_fr21_10_a_work_and_a_spot_in_no_step_are_dropped_from_the_pick():
    option = planted()
    before = copy.deepcopy(option)
    drop_unstepped([option])
    assert [item["street"] for item in option["works"]] == [
        item["street"] for item in before["works"][:5]
    ]
    assert [step["works"] for step in option["steps"]] == [
        step["works"] for step in before["steps"]
    ]
    assert all(line["work"] in (None, 0, 1, 2, 3, 4) for line in option["lines"])
    assert len(option["lines"]) == len(before["lines"]) - 2


def test_fr21_10_dropping_renumbers_the_steps_and_lines_of_later_works():
    option = rich_pick()
    option["works"].insert(0, work("Orphan Street", "quietway", 3.0, 9))
    option["steps"] = [
        {**step, "works": [index + 1 for index in step["works"]]} for step in option["steps"]
    ]
    option["lines"] = [
        {**line, "work": None if line["work"] is None else line["work"] + 1}
        for line in option["lines"]
    ] + [lines(0, at=(151.4, -33.6))]
    reference = rich_pick()
    drop_unstepped([option])
    assert option["works"] == reference["works"]
    assert [step["works"] for step in option["steps"]] == [
        step["works"] for step in reference["steps"]
    ]
    assert option["lines"] == reference["lines"]


def test_fr21_10_the_report_and_the_map_data_hold_no_dropped_work_or_spot():
    option = planted()
    drop_unstepped([option])
    report = full_report(option)
    data = map_data(report, option, PATHS, load_region("regions/au-nsw-bayside.yaml"), "snap")
    assert "Orphan Street" not in str(report["works"]) + str(report["spots"])
    assert "Orphan Lane" not in str(data["spots"])
    assert "Orphan Street" not in str(data["changes"])
    assert sum(1 for line in report["lines"] if line["w"] in (5, 6)) == 0


def test_fr21_10_the_facts_line_parking_counts_street_changes_and_spots_together():
    option = rich_pick()
    report = full_report(option)
    data = map_data(report, option, PATHS, load_region("regions/au-nsw-bayside.yaml"), "snap")
    street = sum(change["park"] for change in data["changes"])
    spots = sum(item["park"] for item in data["spots"])
    assert (street, spots) == (7, 6)
    assert data["plan"]["park"] == 13 == report["stages"]["works"]["park"]
    assert data["plan"]["cost_text"] == report["stages"]["works"]["cost_text"]


def test_fr21_10_the_map_page_facts_line_shows_full_plan_parking_and_cost(tmp_path):
    option = rich_pick()
    report = full_report(option)
    region = load_region("regions/au-nsw-bayside.yaml")
    data = map_data(report, option, PATHS, region, "snap")
    path = tmp_path / "map.html"
    path.write_text(map_page(region, data))
    driver = open_page(path)
    try:
        facts = driver.find_element(By.ID, "facts").text
    finally:
        driver.quit()
    assert "13 parking spaces change" in facts
    assert report["stages"]["works"]["cost_text"] in facts
    assert "before the spots" not in facts


def test_fr21_10_dropping_keeps_links_lines_and_outside_matched():
    option = planted()
    count = len(option["lines"])
    option["links"] = [[float(n), 0.0, float(n), 1.0] for n in range(count)]
    far = {0, count - 1, count - 2}
    option["outside"] = sorted(far)
    option["lines"] = [
        line | ({"outside": "outside Bayside"} if n in far else {})
        for n, line in enumerate(option["lines"])
    ]
    expected = [
        option["links"][n] for n, line in enumerate(option["lines"]) if line["work"] not in (5, 6)
    ]
    drop_unstepped([option])
    assert option["links"] == expected
    assert len(option["links"]) == len(option["lines"])
    assert option["outside"] == [n for n, line in enumerate(option["lines"]) if line.get("outside")]
    assert option["outside"] == [0]
