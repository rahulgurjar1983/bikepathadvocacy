import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts/build_site.py"


def report(name):
    stage = {
        "km": 10.0,
        "score": 50.0,
        "park": 7,
        "cost_low": 1.0,
        "cost_high": 2.0,
        "cost_missing": 0,
        "places": {"school": 1, "station": 0, "town_centre": 0},
        "trips": 12,
    }
    data = {
        "joined": {"school": {"joined": 2, "unjoined": 1}},
        "stages": {"today": stage, "first": stage, "works": stage},
        "label": name,
    }
    return (
        "<p>I used OpenStreetMap data from 1 October 2026.</p>"
        f'<script id="data" type="application/json">{json.dumps(data)}</script>'
    )


def run(reports, out):
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(reports), str(out)], capture_output=True, text=True
    )


def councils(out):
    text = (out / "index.html").read_text()
    return json.loads(text.split("const C=", 1)[1].split(";\n", 1)[0])


def test_site_copies_reports_unchanged_and_lists_every_council(tmp_path):
    reports = tmp_path / "reports"
    reports.mkdir()
    ident = json.loads((ROOT / "site/councils.json").read_text())[0]["id"]
    source = reports / f"{ident}-report.html"
    source.write_text(report(ident))
    result = run(reports, tmp_path / "out")
    assert result.returncode == 0, result.stderr
    listed = councils(tmp_path / "out")
    assert len(listed) == 33
    ready = [item for item in listed if "plan" in item]
    assert [item["id"] for item in ready] == [ident]
    assert ready[0]["plan"]["totals"]["school"] == 3
    assert ready[0]["plan"]["date"] == "1 October 2026"
    assert ready[0]["map"] is False
    assert (tmp_path / "out" / ready[0]["slug"] / "index.html").read_bytes() == source.read_bytes()


@pytest.mark.parametrize(
    ("text", "why"),
    [(None, "no report in"), ("<p>no data</p>", "report has no plan data")],
)
def test_site_fails_without_a_readable_report(tmp_path, text, why):
    reports = tmp_path / "reports"
    reports.mkdir()
    if text:
        ident = json.loads((ROOT / "site/councils.json").read_text())[0]["id"]
        (reports / f"{ident}-report.html").write_text(text)
    result = run(reports, tmp_path / "out")
    assert result.returncode != 0
    assert why in result.stderr
