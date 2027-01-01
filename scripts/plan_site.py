import argparse
import json
import os
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def stored_code(path: Path) -> str | None:
    try:
        with tarfile.open(path, "r:gz") as tar:
            member = tar.extractfile("./proposal.json")
            code = json.load(member)["code"]["sha256"] if member else None
    except (OSError, KeyError, ValueError, tarfile.TarError):
        return None
    return code if isinstance(code, str) else None


def read_store(folder: Path, dates: dict[str, str]) -> dict[str, str]:
    found = {}
    for council, date in dates.items():
        path = Path(folder) / f"{council}.{date}.tar.gz"
        code = stored_code(path) if path.exists() else None
        if code:
            found[council] = code
    return found


def pick(
    dates: dict[str, str],
    have: set[str],
    stored: dict[str, str | None],
    current: str,
    wanted: list[str],
) -> list[dict]:
    def needed(council: str, date: str) -> bool:
        if wanted:
            return council in wanted
        return f"{council}.{date}.tar.gz" not in have or stored.get(council) != current

    return [{"id": c, "date": d} for c, d in dates.items() if needed(c, d)]


def release_assets(tag: str) -> list[str]:
    seen = subprocess.run(
        ["gh", "release", "view", tag, "--json", "assets", "--jq", ".assets[].name"],
        capture_output=True,
        text=True,
    )
    return seen.stdout.split()


def resolve_dates(found: list[str], skip: set[str], wanted: list[str]) -> dict[str, str]:
    dates = {}
    for council in found:
        if council in skip or (wanted and council not in wanted):
            continue
        region = (ROOT / f"regions/{council}.yaml").read_text()
        date = re.search(r"osm_date:\s*[\"']?(\d{4}-\d{2}-\d{2})", region)[1]
        tag = f"snapshot-{council}-{date}"
        older = ROOT / f"site/older/{council}.json"
        if "manifest.json" not in release_assets(tag):
            if not older.exists():
                if wanted:
                    raise SystemExit(
                        f"site: {tag} has no manifest; run the snapshots workflow first"
                    )
                continue
            date = json.loads(older.read_text())["snapshot_id"]
        dates[council] = date
    return dates


def main() -> int:
    parser = argparse.ArgumentParser(prog="plan_site")
    parser.add_argument("--have", required=True)
    parser.add_argument("--store", required=True)
    args = parser.parse_args()
    from bikeplan.proposal_record import code_record

    wanted = os.environ.get("WANTED", "").split()
    skip = set(os.environ["IN_RELEASE"].split())
    have = set(Path(args.have).read_text().split())
    found = re.findall(
        r"^\s*-?\s*id:\s*(\S+)",
        (ROOT / "regions/sets/greater-sydney.yaml").read_text(),
        re.M,
    )
    missing = sorted(set(wanted) - set(found))
    if missing:
        raise SystemExit(f"site: not in the set: {' '.join(missing)}")
    dates = resolve_dates(found, skip, wanted)
    stored = read_store(Path(args.store), dates)
    current = code_record()["sha256"]
    picked = pick(dates, have, stored, current, wanted)
    print(f"site: main code {current[:12]}; stale or missing: {len(picked)}", flush=True)
    print(json.dumps(picked))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
