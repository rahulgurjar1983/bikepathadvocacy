import json
import re
import sys
import tarfile
from pathlib import Path

import yaml
from lxml import html

from bikeplan.map_checks import embedded

REPO = Path(__file__).resolve().parents[2]
FILE = Path("references") / "known-routes.yaml"
EXPECTATIONS = ("shown", "used_for_trip", "no_crossing_spot", "follows_route")
STATUSES = ("open", "holds", "pending")
DATE = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")
DONE = re.compile(r"^- \[x\] \*\*([A-Z]\d+(?:\.\d+)?)\*\*", re.MULTILINE)


def read_entries(path: Path) -> list[dict]:
    try:
        loaded = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as error:
        raise ValueError(f"{path}: {error}") from error
    if not isinstance(loaded, list) or not loaded:
        raise ValueError(f"{path}: must be a list of entries")
    return loaded


def name_of(entry, number: int) -> str:
    if isinstance(entry, dict) and entry.get("id"):
        return str(entry["id"])
    return f"entry {number}"


def entry_problems(entry, number: int) -> list[str]:
    name = name_of(entry, number)
    if not isinstance(entry, dict):
        return [f"{name}: unreadable, not a mapping"]
    found = []
    status = entry.get("status", "holds")
    if not entry.get("id"):
        found.append(f"{name}: no id")
    if status not in STATUSES:
        found.append(f"{name}: status {status!r} is not one of {', '.join(STATUSES)}")
    for field in ("council", "route", "source"):
        if not entry.get(field):
            found.append(f"{name}: no {field}")
    ends = entry.get("ends")
    if not (isinstance(ends, list) and len(ends) == 2 and all(ends)):
        found.append(f"{name}: ends must be two places")
    wanted = entry.get("must_hold")
    if not (isinstance(wanted, list) and wanted):
        found.append(f"{name}: no must_hold")
        wanted = []
    for item in wanted:
        if item not in EXPECTATIONS:
            found.append(f"{name}: must_hold {item} is not one of {', '.join(EXPECTATIONS)}")
    if "shown" in wanted and not entry.get("path_name"):
        found.append(f"{name}: shown needs path_name")
    by_usage = status == "open" and entry.get("found_by") and entry.get("found_on")
    for field, stamp in (("confirmed_by", "found_by"), ("confirmed_on", "found_on")):
        if not entry.get(field) and not (by_usage and entry.get(stamp)):
            found.append(f"{name}: no {field}")
    for field in ("confirmed_on", "found_on"):
        if entry.get(field) and not DATE.match(str(entry[field])):
            found.append(f"{name}: {field} {entry[field]} is not a date")
    if status in ("open", "pending") and not entry.get("closes_in"):
        found.append(f"{name}: {status} entry needs closes_in")
    if status == "pending" and not entry.get("steps"):
        found.append(f"{name}: pending entry needs steps")
    return found


def judge(entry: dict, items) -> tuple[str, list[str]]:
    failed, unmeasured = [], []
    paths = items.get("paths") if isinstance(items, dict) else items
    for item in entry["must_hold"]:
        if item == "shown" and paths is not None:
            wanted = str(entry["path_name"]).casefold()
            drawn = [
                way for way in paths if wanted in str(way.get("name", "")).casefold() and way["km"]
            ]
            if not drawn:
                failed.append(f"shown fails: no path named {entry['path_name']} is drawn")
        elif item == "follows_route" and isinstance(items, dict):
            if not items.get("concept_layer"):
                failed.append("follows_route fails: the council concept layer is missing")
            rows = items.get("concept", [])
            wanted = [name.casefold() for name in entry["steps"]]
            actual = [row["name"].casefold() for row in rows]
            verdicts = {"follows", "partly", "differs", "unresolved"}
            if actual != wanted or any(row.get("verdict") not in verdicts for row in rows):
                failed.append("follows_route fails: the ordered concept verdicts are missing")
        else:
            unmeasured.append(f"{item} is not measured by this build")
    if failed:
        return "failed", failed
    return ("unmeasured", unmeasured) if unmeasured else ("held", [])


def run(root: Path, builds: dict) -> int:
    root = Path(root)
    try:
        entries = read_entries(root / FILE)
        done = set(DONE.findall((root / "PROGRESS.md").read_text(encoding="utf-8")))
    except (OSError, ValueError) as error:
        print(f"checks: known routes: {error}", file=sys.stderr)
        return 1
    problems = []
    for number, entry in enumerate(entries, 1):
        problems += entry_problems(entry, number)
    counts = {"open": 0, "pending": 0, "holds": 0, "away": 0}
    for entry in entries:
        if not isinstance(entry, dict) or entry_problems(entry, 0):
            continue
        name, status = entry["id"], entry.get("status", "holds")
        if not (root / "regions" / f"{entry['council']}.yaml").is_file():
            problems.append(f"{name}: council {entry['council']} has no region file")
            continue
        closes = entry.get("closes_in")
        if status != "holds" and closes in done:
            problems.append(f"{name}: row {closes} is done and the entry is still {status}")
            continue
        away = entry["council"] not in builds
        state, notes = ("unmeasured", []) if away else judge(entry, builds[entry["council"]])
        suffix = " (not in this run)" if away else ""
        counts["away"] += away
        if status == "holds":
            if not away and state != "held":
                problems += [f"{name}: {note}" for note in notes]
                continue
            counts["holds"] += 1
            print(f"HOLDS {name}{suffix}")
        elif status == "open":
            usage = bool(entry.get("found_by") and not entry.get("confirmed_by"))
            if state == "held" and not usage:
                problems.append(f"{name}: open entry passes; set its status to holds")
                continue
            counts["open"] += 1
            note = "; found by usage data, not confirmed" if usage else ""
            print(f"OPEN {name}: closes in {closes}{note}{suffix}")
        else:
            counts["pending"] += 1
            print(f"PENDING {name}: closes in {closes}{suffix}")
    for problem in problems:
        print(f"checks: known routes: {problem}", file=sys.stderr)
    print(
        f"known routes: {len(entries)} entries, {counts['open']} open, "
        f"{counts['pending']} pending, {counts['holds']} hold, {counts['away']} not in this run"
    )
    return 1 if problems else 0


def council_of(report: Path) -> str:
    return report.name.removesuffix("-report.html")


def with_concept(report: Path, paths, concept_layer: bool | None):
    text = report.read_text(encoding="utf-8")
    if 'id="council-concept"' not in text:
        return paths
    if concept_layer is None:
        concept_layer = bool(embedded(text).get("concept"))
    page = html.fromstring(text)
    rows = [
        {"name": item.get("data-step"), "verdict": item.get("data-verdict")}
        for item in page.xpath('//*[@id="council-concept"]//li[@data-step]')
    ]
    return {"paths": paths, "concept": rows, "concept_layer": concept_layer}


def release_builds(release: Path) -> dict:
    builds = {}
    for report in sorted(Path(release).glob("*-report.html")):
        council = council_of(report)
        archive = Path(release) / f"{council}.tar.gz"
        items = None
        concept_layer = False
        if archive.is_file():
            with tarfile.open(archive) as tar:
                member = next((m for m in tar.getmembers() if m.name.endswith("paths.json")), None)
                if member:
                    items = json.load(tar.extractfile(member))["items"]
                concept_layer = any(
                    m.isfile() and m.name.removeprefix("./") == "map-layers/council-concept.kml"
                    for m in tar.getmembers()
                )
        builds[council] = with_concept(report, items, concept_layer)
    return builds


def pages_builds(folder: Path) -> dict:
    builds = {}
    for report in sorted(Path(folder).glob("*-report.html")):
        paths = Path(folder) / f"{council_of(report)}-paths.json"
        items = json.loads(paths.read_text(encoding="utf-8"))["items"] if paths.is_file() else None
        map_page = Path(folder) / f"{council_of(report)}-map.html"
        layer = bool(embedded(map_page.read_text()).get("concept")) if map_page.is_file() else None
        builds[council_of(report)] = with_concept(report, items, layer)
    return builds
