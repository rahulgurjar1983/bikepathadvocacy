import importlib.util
import io
import json
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/plan_site.py"


@pytest.fixture(scope="module")
def plan_site():
    spec = importlib.util.spec_from_file_location("plan_site", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def store(tmp_path, name, proposal):
    path = tmp_path / name
    with tarfile.open(path, "w:gz") as tar:
        if proposal is not None:
            data = json.dumps(proposal).encode()
            item = tarfile.TarInfo("./proposal.json")
            item.size = len(data)
            tar.addfile(item, io.BytesIO(data))
        other = tarfile.TarInfo("./report.html")
        other.size = 0
        tar.addfile(other, io.BytesIO(b""))
    return path


DATES = {"au-nsw-a": "2026-10-22", "au-nsw-b": "2026-10-22", "au-nsw-c": "2026-10-22"}
HAVE = {f"{name}.{date}.tar.gz" for name, date in DATES.items()}


def test_site_plan_reads_the_code_hash_a_stored_report_was_built_with(plan_site, tmp_path):
    path = store(tmp_path, "a.tar.gz", {"code": {"sha256": "abc", "version": "0.1.0"}})
    assert plan_site.stored_code(path) == "abc"


@pytest.mark.parametrize("proposal", [None, {"code": {}}, {"other": 1}])
def test_site_plan_treats_a_stored_report_without_a_code_hash_as_unknown(
    plan_site, tmp_path, proposal
):
    assert plan_site.stored_code(store(tmp_path, "a.tar.gz", proposal)) is None


def test_site_plan_treats_an_unreadable_stored_report_as_unknown(plan_site, tmp_path):
    path = tmp_path / "a.tar.gz"
    path.write_bytes(b"not a tar")
    assert plan_site.stored_code(path) is None


def test_site_plan_rebuilds_every_council_whose_report_came_from_other_code(plan_site):
    stored = {"au-nsw-a": "old", "au-nsw-b": "new", "au-nsw-c": None}
    picked = plan_site.pick(DATES, HAVE, stored, "new", [])
    assert [item["id"] for item in picked] == ["au-nsw-a", "au-nsw-c"]
    assert picked[0] == {"id": "au-nsw-a", "date": "2026-10-22"}


def test_site_plan_builds_nothing_when_every_report_came_from_the_current_code(plan_site):
    stored = dict.fromkeys(DATES, "new")
    assert plan_site.pick(DATES, HAVE, stored, "new", []) == []


def test_site_plan_still_builds_a_council_with_no_stored_report(plan_site):
    stored = {"au-nsw-a": "new", "au-nsw-b": "new"}
    have = {"au-nsw-a.2026-10-22.tar.gz", "au-nsw-b.2026-10-22.tar.gz"}
    picked = plan_site.pick(DATES, have, stored, "new", [])
    assert [item["id"] for item in picked] == ["au-nsw-c"]


def test_site_plan_builds_exactly_the_councils_a_person_names(plan_site):
    stored = dict.fromkeys(DATES, "new")
    picked = plan_site.pick(DATES, HAVE, stored, "new", ["au-nsw-b"])
    assert [item["id"] for item in picked] == ["au-nsw-b"]


def test_site_plan_ignores_a_stored_report_of_another_snapshot_date(plan_site):
    stored = dict.fromkeys(DATES, "new")
    have = {f"{name}.2026-10-01.tar.gz" for name in DATES}
    picked = plan_site.pick(DATES, have, stored, "new", [])
    assert [item["id"] for item in picked] == list(DATES)


def test_site_plan_reads_each_stored_code_hash_from_the_downloaded_reports(plan_site, tmp_path):
    store(tmp_path, "au-nsw-a.2026-10-22.tar.gz", {"code": {"sha256": "old"}})
    store(tmp_path, "au-nsw-b.2026-10-22.tar.gz", {"code": {"sha256": "new"}})
    found = plan_site.read_store(tmp_path, DATES)
    assert found == {"au-nsw-a": "old", "au-nsw-b": "new"}
