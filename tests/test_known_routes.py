import importlib
import io
import json
import tarfile
from pathlib import Path

import pytest
import yaml

from bikeplan import checks, main
from tests.test_checks_map import built as built
from tests.test_checks_map import pack


class Lazy:
    def __getattr__(self, name):
        return getattr(importlib.import_module("bikeplan.known_routes"), name)


known_routes = Lazy()

ENTRY = {
    "id": "bayside-cook-park-trail",
    "council": "au-nsw-bayside",
    "ends": ["Kyeemagh", "Captain Cook Bridge"],
    "route": "Cook Park Trail along the bay",
    "path_name": "Cook Park Trail",
    "must_hold": ["shown"],
    "confirmed_by": "the owner",
    "confirmed_on": "2026-10-20",
    "source": "PR 231",
}
OPEN = dict(ENTRY, must_hold=["shown", "used_for_trip"], status="open", closes_in="W2.7")
ITEMS = [{"id": "path-cook-park-trail", "name": "Cook Park Trail", "km": 18.3}]


def root_with(tmp_path, entries, progress="- [ ] **W2.7** open\n"):
    (tmp_path / "references").mkdir(exist_ok=True)
    (tmp_path / "references" / "known-routes.yaml").write_text(yaml.safe_dump(entries))
    (tmp_path / "PROGRESS.md").write_text(progress)
    return tmp_path


def run(root, builds=None, capsys=None):
    code = known_routes.run(root, {"au-nsw-bayside": ITEMS} if builds is None else builds)
    return code, capsys.readouterr()


def test_fr22_19_a_missing_file_fails_hard(tmp_path, capsys):
    (tmp_path / "PROGRESS.md").write_text("")
    code, seen = run(tmp_path, capsys=capsys)
    assert code == 1
    assert "known-routes.yaml" in seen.err


@pytest.mark.parametrize("field", ["confirmed_by", "confirmed_on", "source", "council", "ends"])
def test_fr22_19_an_entry_missing_a_field_fails_by_name(tmp_path, capsys, field):
    entry = {key: value for key, value in ENTRY.items() if key != field}
    code, seen = run(root_with(tmp_path, [entry]), capsys=capsys)
    assert code == 1
    assert "bayside-cook-park-trail" in seen.err
    assert field in seen.err


def test_fr22_19_an_unreadable_entry_fails_hard(tmp_path, capsys):
    (tmp_path / "references").mkdir()
    (tmp_path / "references" / "known-routes.yaml").write_text("- id: [unclosed\n")
    (tmp_path / "PROGRESS.md").write_text("")
    code, seen = run(tmp_path, capsys=capsys)
    assert code == 1
    assert "known-routes.yaml" in seen.err
    root = root_with(tmp_path, ["just words"])
    code, seen = run(root, capsys=capsys)
    assert code == 1


def test_fr22_19_an_unknown_expectation_fails_by_name(tmp_path, capsys):
    entry = dict(ENTRY, must_hold=["shown", "is_pretty"])
    code, seen = run(root_with(tmp_path, [entry]), capsys=capsys)
    assert code == 1
    assert "bayside-cook-park-trail" in seen.err
    assert "is_pretty" in seen.err


def test_fr22_19_an_entry_for_a_council_with_no_region_fails_hard(tmp_path, capsys):
    entry = dict(ENTRY, council="au-nsw-nowhere")
    code, seen = run(root_with(tmp_path, [entry]), capsys=capsys)
    assert code == 1
    assert "au-nsw-nowhere" in seen.err


def test_fr22_19_a_held_entry_passes(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    code, seen = run(root_with(tmp_path, [dict(ENTRY, status="holds")]), capsys=capsys)
    assert code == 0, seen.err
    assert "bayside-cook-park-trail" in seen.out


def test_fr22_19_a_held_entry_whose_path_is_not_drawn_fails_naming_it(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    code, seen = run(
        root_with(tmp_path, [dict(ENTRY, status="holds")]),
        {"au-nsw-bayside": [{"id": "p", "name": "Other Path", "km": 1.0}]},
        capsys,
    )
    assert code == 1
    assert "bayside-cook-park-trail" in seen.err
    assert "shown" in seen.err


def test_fr22_19_a_held_entry_with_an_unmeasured_expectation_fails(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    entry = dict(ENTRY, must_hold=["shown", "used_for_trip"], status="holds")
    code, seen = run(root_with(tmp_path, [entry]), capsys=capsys)
    assert code == 1
    assert "used_for_trip" in seen.err


def test_fr22_19_an_open_entry_prints_open_and_is_counted(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    code, seen = run(root_with(tmp_path, [OPEN]), capsys=capsys)
    assert code == 0, seen.err
    assert "OPEN" in seen.out
    assert "bayside-cook-park-trail" in seen.out
    assert "W2.7" in seen.out
    assert "1 open" in seen.out


def test_fr22_19_an_open_entry_needs_its_closing_row(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    entry = {key: value for key, value in OPEN.items() if key != "closes_in"}
    code, seen = run(root_with(tmp_path, [entry]), capsys=capsys)
    assert code == 1
    assert "closes_in" in seen.err


def test_fr22_19_an_open_entry_fails_when_its_row_is_done(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    root = root_with(tmp_path, [OPEN], progress="- [x] **W2.7** done\n")
    code, seen = run(root, capsys=capsys)
    assert code == 1
    assert "bayside-cook-park-trail" in seen.err
    assert "W2.7" in seen.err


def test_fr22_19_an_open_entry_that_passes_must_be_set_to_holds(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    entry = dict(OPEN, must_hold=["shown"])
    code, seen = run(root_with(tmp_path, [entry]), capsys=capsys)
    assert code == 1
    assert "bayside-cook-park-trail" in seen.err
    assert "holds" in seen.err


def test_fr22_19_an_open_entry_from_usage_data_may_carry_found_by(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    entry = {
        key: value for key, value in OPEN.items() if key not in ("confirmed_by", "confirmed_on")
    } | {"found_by": "usage data", "found_on": "2027-01-01"}
    code, seen = run(root_with(tmp_path, [entry]), capsys=capsys)
    assert code == 0, seen.err
    held = dict(entry, status="holds", must_hold=["shown"])
    code, seen = run(root_with(tmp_path, [held]), capsys=capsys)
    assert code == 1
    assert "confirmed_by" in seen.err


def test_fr22_19_an_entry_with_no_build_in_this_run_is_counted_not_checked(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    code, seen = run(root_with(tmp_path, [dict(ENTRY, status="holds")]), {}, capsys)
    assert code == 0, seen.err
    assert "not in this run" in seen.out


def test_fr22_19_the_shipped_file_holds_entries_k1_to_k5():
    entries = known_routes.read_entries(Path("references/known-routes.yaml"))
    by_id = {entry["id"]: entry for entry in entries}
    assert {
        "bayside-cook-park-trail",
        "bayside-muddy-creek-path",
        "bayside-bexley-road-veron-road",
        "camden-gregory-hills-st-gregorys",
        "bayside-motion-13-3",
        "inner-west-cooks-river-cycleway",
        "inner-west-alexandra-canal-shared-path",
        "sydney-bourke-road-cycleway",
    } <= set(by_id)
    assert by_id["bayside-cook-park-trail"]["council"] == "au-nsw-bayside"
    assert by_id["camden-gregory-hills-st-gregorys"]["council"] == "au-nsw-camden"
    assert "no_crossing_spot" in by_id["bayside-bexley-road-veron-road"]["must_hold"]
    assert by_id["bayside-bexley-road-veron-road"]["closes_in"] == "W2.7"
    assert by_id["camden-gregory-hills-st-gregorys"]["closes_in"] == "W2.7"
    assert by_id["bayside-cook-park-trail"]["closes_in"] in ("W2.7", "W2.10")
    assert by_id["bayside-muddy-creek-path"]["closes_in"] in ("W2.7", "W2.10")
    for entry in entries:
        if entry.get("found_by"):
            assert entry["found_on"] and entry["source"]
            continue
        assert entry["confirmed_by"] and entry["confirmed_on"] and entry["source"]


def test_fr22_21_the_motion_entry_lists_the_19_steps_in_order():
    entries = known_routes.read_entries(Path("references/known-routes.yaml"))
    motion = next(entry for entry in entries if entry["id"] == "bayside-motion-13-3")
    steps = motion["steps"]
    assert len(steps) == 19
    assert steps[0].startswith("Shaw Street")
    assert steps[-1].startswith("Frys Reserve")
    order = ["Coldwell Lane", "Fortescue Street", "Oliver Street", "Bardwell Creek"]
    assert [step.split(" (")[0] for step in steps[1:5]] == order
    assert motion["status"] == "pending"
    assert motion["closes_in"] == "K2.2"
    assert motion["status_text"] == "concept in a council agenda, not an approved design"
    assert "26 August 2026" in motion["source"]
    assert "13.3" in motion["source"]


def test_fr22_21_a_pending_entry_is_listed_not_passed(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    entry = dict(
        ENTRY, status="pending", closes_in="K2.2", steps=["a", "b"], must_hold=["follows_route"]
    )
    code, seen = run(root_with(tmp_path, [entry], "- [ ] **K2.2** open\n"), capsys=capsys)
    assert code == 0, seen.err
    assert "PENDING" in seen.out
    code, seen = run(root_with(tmp_path, [entry], "- [x] **K2.2** done\n"), capsys=capsys)
    assert code == 1
    assert "K2.2" in seen.err


def test_fr22_19_the_shipped_file_passes_on_the_shipped_regions(capsys):
    code = known_routes.run(Path("."), {})
    seen = capsys.readouterr()
    assert code == 0, seen.err
    assert "OPEN" in seen.out


def test_fr22_19_pages_check_names_a_failing_entry(built, tmp_path, capsys):
    folder = tmp_path / "measured"
    folder.mkdir()
    (folder / "au-nsw-bayside-report.html").write_text((built / "report.html").read_text())
    (folder / "au-nsw-bayside-paths.json").write_text(json.dumps({"items": ITEMS}))
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    entry = dict(ENTRY, path_name="Nowhere Trail", status="holds")
    root = root_with(tmp_path, [entry])
    main(["checks", "--pages", str(folder), "--root", str(root)])
    seen = capsys.readouterr()
    assert "bayside-cook-park-trail" in seen.err
    assert "shown" in seen.err


def test_fr22_19_release_check_reads_paths_from_each_council_archive(built, tmp_path, capsys):
    release = pack(built, tmp_path / "rel")
    (release / "town-report.html").rename(release / "au-nsw-bayside-report.html")
    blob = json.dumps({"items": ITEMS}).encode()
    with tarfile.open(release / "au-nsw-bayside.tar.gz", "w:gz") as tar:
        info = tarfile.TarInfo("paths.json")
        info.size = len(blob)
        tar.addfile(info, io.BytesIO(blob))
    builds = known_routes.release_builds(release)
    assert builds == {"au-nsw-bayside": ITEMS}
    assert checks.report_files(release)


def test_fr22_19_a_found_by_usage_entry_that_passes_prints_open_and_does_not_fail(tmp_path, capsys):
    (tmp_path / "regions").mkdir()
    (tmp_path / "regions" / "au-nsw-bayside.yaml").write_text("id: x\n")
    entry = {
        key: value for key, value in OPEN.items() if key not in ("confirmed_by", "confirmed_on")
    } | {"found_by": "usage data", "found_on": "2027-01-01", "must_hold": ["shown"]}
    code, seen = run(root_with(tmp_path, [entry]), capsys=capsys)
    assert code == 0, seen.err
    assert "OPEN bayside-cook-park-trail" in seen.out
    assert "found by usage data, not confirmed" in seen.out
    confirmed = dict(OPEN, must_hold=["shown"])
    code, seen = run(root_with(tmp_path, [confirmed]), capsys=capsys)
    assert code == 1
    assert "holds" in seen.err


def test_fr22_19_the_shipped_file_holds_usage_entries_k10_to_k12():
    entries = known_routes.read_entries(Path("references/known-routes.yaml"))
    by_id = {entry["id"]: entry for entry in entries}
    wanted = {
        "inner-west-cooks-river-cycleway": ("au-nsw-inner-west", "Cooks River Cycleway"),
        "inner-west-alexandra-canal-shared-path": (
            "au-nsw-inner-west",
            "Alexandra Canal Shared Path",
        ),
        "sydney-bourke-road-cycleway": ("au-nsw-sydney", "Bourke Road Cycleway"),
    }
    assert set(wanted) <= set(by_id)
    for name, (council, path_name) in wanted.items():
        entry = by_id[name]
        assert entry["council"] == council
        assert entry["path_name"] == path_name
        assert entry["status"] == "open"
        assert entry["found_by"] == "usage data"
        assert str(entry["found_on"]) == "2027-01-01"
        assert entry["closes_in"] == "W2.7"
        assert entry["must_hold"] == ["shown", "used_for_trip"]
        assert "confirmed_by" not in entry
        assert "confirmed_on" not in entry
        assert known_routes.entry_problems(entry, 1) == []
