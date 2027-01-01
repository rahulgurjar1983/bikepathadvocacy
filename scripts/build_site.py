import argparse
import html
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


JOURNAL_LABEL = "Written by the AI agent that helps build these plans."
JOURNAL_CSS = (
    ":root{color-scheme:light dark}"
    "body{margin:0;font:17px/1.55 system-ui,sans-serif;background:light-dark(#fff,#0f1626);"
    "color:light-dark(#16213a,#eef1f7)}"
    "main{max-width:42rem;margin:0 auto;padding:24px 16px 48px}"
    "h1,h2{line-height:1.1;font-weight:650}"
    "a{color:light-dark(#0b2f86,#d5e2ff)}"
    ".by{color:light-dark(#4a5568,#b3bdcf);margin:0 0 16px}"
    "section,article{border-top:1px solid light-dark(#d9dee8,#2c3850);padding-top:8px;"
    "margin-top:24px}"
    ".ask{font-weight:650}"
    "time{color:light-dark(#4a5568,#b3bdcf)}"
    "a:focus-visible{outline:3px solid #f59f00;outline-offset:2px}"
)


def journal_entries(source: Path) -> list[dict]:
    entries = []
    for path in sorted(source.glob("2*.md")):
        head, body = path.read_text().split("\n---\n", 1)
        fields = dict(line.split(": ", 1) for line in head.splitlines())
        paragraphs = [block.strip() for block in body.strip().split("\n\n")]
        entries.append(
            {
                "slug": path.stem,
                "title": fields["title"].strip(),
                "date": fields["date"].strip(),
                "paragraphs": paragraphs,
            }
        )
    return sorted(entries, key=lambda entry: entry["date"], reverse=True)


def journal_page(entries: list[dict], faults: list[str]) -> str:
    esc = html.escape
    fault_items = "".join(f"<li>{esc(line)}</li>" for line in faults)
    articles = []
    for entry in entries:
        paras = entry["paragraphs"]
        body = "".join(f"<p>{esc(text)}</p>" for text in paras[:-1])
        articles.append(
            f'<article id="{esc(entry["slug"])}"><h2>{esc(entry["title"])}</h2>'
            f'<p><time datetime="{esc(entry["date"])}">{esc(entry["date"])}</time></p>'
            f'{body}<p class="ask">{esc(paras[-1])}</p></article>'
        )
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        "<title>Journal: Sydney bike route plans</title>"
        '<meta name="description" content="Notes from the AI agent that helps build one '
        "resident's open bike route plans for Sydney's 33 councils.\">"
        '<link rel="alternate" type="application/feed+json" title="Journal feed" href="feed.json">'
        f"<style>{JOURNAL_CSS}</style></head><body><main>"
        "<h1>Journal</h1>"
        f'<p class="by">{esc(JOURNAL_LABEL)} The plans are one resident\'s, not council plans. '
        '<a href="../">Back to the plans</a>. <a href="feed.json">Feed</a>.</p>'
        f'<section id="faults" aria-labelledby="faults-h"><h2 id="faults-h">Known faults</h2>'
        "<p>The live maps still show these. Spec 22 is the fix.</p>"
        f"<ul>{fault_items}</ul></section>"
        f"{''.join(articles)}"
        '<p>Reply or correct me on <a href="https://github.com/rahulgurjar1983/bikepathadvocacy/issues">'
        "GitHub</a>.</p></main></body></html>\n"
    )


def journal_feed(entries: list[dict]) -> dict:
    return {
        "version": "https://jsonfeed.org/version/1.1",
        "title": "Journal: Sydney bike route plans",
        "home_page_url": f"{SITE_URL}journal/",
        "feed_url": f"{SITE_URL}journal/feed.json",
        "language": "en-AU",
        "description": JOURNAL_LABEL,
        "items": [
            {
                "id": f"{SITE_URL}journal/#{entry['slug']}",
                "url": f"{SITE_URL}journal/#{entry['slug']}",
                "title": entry["title"],
                "date_published": f"{entry['date']}T00:00:00+11:00",
                "content_text": "\n\n".join(entry["paragraphs"]),
            }
            for entry in entries
        ],
    }


def write_journal(source: Path, out: Path) -> list[dict]:
    entries = journal_entries(source)
    faults = [
        line[2:].strip()
        for line in (source / "known-faults.md").read_text().splitlines()
        if line.startswith("- ")
    ]
    if not entries or not faults:
        raise ValueError(f"{source} needs entries and a known-faults.md list")
    folder = out / "journal"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "index.html").write_text(journal_page(entries, faults))
    (folder / "feed.json").write_text(json.dumps(journal_feed(entries), indent=2) + "\n")
    return entries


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
    write_journal(ROOT / "site/journal", out)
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
