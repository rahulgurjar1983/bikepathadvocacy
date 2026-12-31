import argparse
import json
import os
import re
import shutil
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = re.compile(r'<script id="data" type="application/json">(.*?)</script>', re.S)
SNAPSHOT = re.compile(r"OpenStreetMap data from (\d{1,2} \w+ \d{4})")
MARK = "/*COUNCILS*/[]"
STATE_MARK = "/*STATE*/null"
BUILD_MARK = "/*BUILD*/null"
SITE_URL = "https://rahulgurjar1983.github.io/bikepathadvocacy/"
DAY = "%d %B %Y"
STAGES = {"today": "today", "first": "first", "full": "works"}

NOT_A_SCHOOL = re.compile(
    r"pre-?school|pre.?k\b|early learning|office -|dance|swim school|scout|bus shelter"
    r"|courtyard|quadrangle|faculty|department of|innovation centre|language centre|university",
    re.IGNORECASE,
)


def real_schools(places: list[dict]) -> dict[str, list[int]]:
    schools = {}
    for place in places:
        name = " ".join(place["name"].split()).casefold()
        if place["type"] != "school" or not name or NOT_A_SCHOOL.search(name):
            continue
        best = schools.get(name, [0] * len(place["t"]))
        schools[name] = [max(pair) for pair in zip(best, place["t"], strict=True)]
    return schools


def summary(html: str) -> dict:
    found = DATA.search(html)
    dated = SNAPSHOT.search(html)
    if not found or not dated:
        raise ValueError("report has no plan data or no snapshot date")
    data = json.loads(found[1])
    totals = {name: sum(data["joined"][name].values()) for name in data["joined"]}
    schools = real_schools(data["places"])
    totals["school"] = len(schools)
    stages = {}
    for at, (name, key) in enumerate(STAGES.items()):
        stage = data["stages"][key]
        stages[name] = {
            "km": stage["km"],
            "score": stage["score"],
            "park": stage["park"],
            "lane": stage["lane"],
            "slow": stage["slow"],
            "low": stage["cost_low"],
            "high": stage["cost_high"],
            "missing": stage["cost_missing"],
            "safe": stage["places"] | {"school": sum(trips[at] > 0 for trips in schools.values())},
        }
    return {
        "date": dated[1],
        "totals": totals,
        "trips": data["stages"]["today"]["trips"],
        "stages": stages,
        "parking": data.get("parking_total"),
    }


def matched_baseline(ident: str, reports: Path, parking: int | None) -> dict | None:
    for path in (reports / f"{ident}-baseline.json", ROOT / f"site/baselines/{ident}.json"):
        if path.is_file():
            found = json.loads(path.read_text())
            if found["park"] == parking:
                return found
            print(f"site: {path.name} does not match the report of {ident}")
    return None


def parse_day(text: str) -> datetime:
    return datetime.strptime(text, DAY)


def build(reports: Path, out: Path) -> list[str]:
    councils = json.loads((ROOT / "site/councils.json").read_text())
    finances = json.loads((ROOT / "site/finances.json").read_text())
    ready = []
    for council in councils:
        ident = council["id"]
        council["money"] = finances["councils"]["figures"][ident]
        report = reports / f"{ident}-report.html"
        if not report.is_file():
            continue
        slug = ident.removeprefix("au-nsw-")
        council["slug"] = slug
        council["plan"] = summary(report.read_text())
        council["plan"]["base"] = matched_baseline(ident, reports, council["plan"]["parking"])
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
    marks = (MARK, STATE_MARK, BUILD_MARK)
    if any(page.count(mark) != 1 for mark in marks):
        raise ValueError("site/home.html must hold the councils, state and build marks once")
    epoch = os.environ.get("SOURCE_DATE_EPOCH")
    stamp = datetime.fromtimestamp(int(epoch), UTC) if epoch else datetime.now(UTC)
    maps = sorted({c["plan"]["date"] for c in councils if "plan" in c}, key=parse_day)
    build = {"built": f"{stamp.day} {stamp:%B %Y}", "maps": maps}
    text = json.dumps(councils, separators=(",", ":")).replace("<", "\\u003c")
    out.mkdir(parents=True, exist_ok=True)
    page = page.replace(MARK, text).replace(STATE_MARK, json.dumps(finances["state"]))
    page = page.replace(BUILD_MARK, json.dumps(build))
    (out / "index.html").write_text(page)
    shutil.copyfile(ROOT / "site/share.png", out / "share.png")
    (out / ".nojekyll").write_text("")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n")
    pages = [SITE_URL] + [f"{SITE_URL}{c['slug']}/" for c in councils if "slug" in c]
    entries = "".join(f"<url><loc>{url}</loc></url>\n" for url in pages)
    (out / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{entries}</urlset>\n'
    )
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
