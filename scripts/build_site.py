import argparse
import json
import re
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = re.compile(r'<script id="data" type="application/json">(.*?)</script>', re.S)
SNAPSHOT = re.compile(r"OpenStreetMap data from (\d{1,2} \w+ \d{4})")
MARK = "/*COUNCILS*/[]"
STAGES = {"today": "today", "first": "first", "full": "works"}


def summary(html: str) -> dict:
    found = DATA.search(html)
    dated = SNAPSHOT.search(html)
    if not found or not dated:
        raise ValueError("report has no plan data or no snapshot date")
    data = json.loads(found[1])
    totals = {name: sum(data["joined"][name].values()) for name in data["joined"]}
    stages = {}
    for name, key in STAGES.items():
        stage = data["stages"][key]
        stages[name] = {
            "km": stage["km"],
            "score": stage["score"],
            "park": stage["park"],
            "low": stage["cost_low"],
            "high": stage["cost_high"],
            "missing": stage["cost_missing"],
            "safe": stage["places"],
        }
    return {
        "date": dated[1],
        "totals": totals,
        "trips": data["stages"]["today"]["trips"],
        "stages": stages,
    }


def build(reports: Path, out: Path) -> list[str]:
    councils = json.loads((ROOT / "site/councils.json").read_text())
    ready = []
    for council in councils:
        ident = council["id"]
        report = reports / f"{ident}-report.html"
        if not report.is_file():
            continue
        slug = ident.removeprefix("au-nsw-")
        council["slug"] = slug
        council["plan"] = summary(report.read_text())
        folder = out / slug
        folder.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(report, folder / "index.html")
        chart = reports / f"{ident}-map.html"
        council["map"] = chart.is_file()
        if chart.is_file():
            shutil.copyfile(chart, folder / "map.html")
        ready.append(council["name"])
    if not ready:
        raise ValueError(f"no report in {reports}")
    page = (ROOT / "site/home.html").read_text()
    if page.count(MARK) != 1:
        raise ValueError("site/home.html must hold the councils mark once")
    text = json.dumps(councils, separators=(",", ":")).replace("<", "\\u003c")
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page.replace(MARK, text))
    shutil.copyfile(ROOT / "site/share.png", out / "share.png")
    (out / ".nojekyll").write_text("")
    return ready


def main() -> int:
    parser = argparse.ArgumentParser(prog="build_site")
    parser.add_argument("reports", type=Path, help="Folder of <council id>-report.html files")
    parser.add_argument("out", type=Path, help="Folder for the site")
    args = parser.parse_args()
    ready = build(args.reports, args.out)
    print(f"site: {len(ready)} councils: {', '.join(ready)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
