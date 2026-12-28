import argparse
import hashlib
import importlib
import json
import time
import urllib.error
from dataclasses import asdict
from pathlib import Path

from bikeplan import snapshot, snapshot_set
from bikeplan.config import load_region

WAITS = (5, 20, 60, 120, 240, 480)
ENDPOINTS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
)
TILE_SOURCES = ("nsw_cadastre", "nsw_road_segment", "tfnsw_speed_zones")


def patient(action, waits=WAITS, sleep=time.sleep):
    for wait in (*waits, None):
        try:
            return action()
        except (urllib.error.URLError, OSError, TimeoutError) as error:
            if isinstance(error, urllib.error.HTTPError):
                error.close()
            if wait is None:
                raise snapshot.OverpassError(str(error)) from error
            print(f"wait {wait} s: {error}", flush=True)
            sleep(wait)


def once(action):
    return action()


def kept_reader(read, folder: Path):
    def kept(url: str) -> bytes:
        stored = folder / f"{hashlib.sha256(url.encode()).hexdigest()}.json"
        if stored.is_file():
            return stored.read_bytes()
        content = read(url)
        if "error" not in json.loads(content):
            folder.mkdir(parents=True, exist_ok=True)
            part = stored.with_suffix(".part")
            part.write_bytes(content)
            part.replace(stored)
        return content

    return kept


class KeptOverpass(snapshot.OverpassClient):
    folder: Path

    def fetch(self, query, osm_date, output, *, licence, attribution):
        key = hashlib.sha256(self._pin_date(query, osm_date).encode()).hexdigest()
        stored, note = self.folder / f"{key}.osm", self.folder / f"{key}.entry"
        if stored.is_file() and note.is_file():
            Path(output).write_bytes(stored.read_bytes())
            return snapshot.ManifestEntry(**json.loads(note.read_text()))
        entry = patient(lambda: self.any_server(query, osm_date, output, licence, attribution))
        self.folder.mkdir(parents=True, exist_ok=True)
        stored.write_bytes(Path(output).read_bytes())
        note.write_text(json.dumps(asdict(entry)))
        return entry

    def any_server(self, query, osm_date, output, licence, attribution):
        for endpoint in ENDPOINTS:
            self.endpoint = endpoint
            snapshot.with_retries = once
            try:
                entry = super().fetch(
                    query, osm_date, output, licence=licence, attribution=attribution
                )
            except OSError as error:
                print(f"{endpoint}: {error}", flush=True)
                continue
            finally:
                snapshot.with_retries = patient
            content = Path(output).read_bytes()
            if b"runtime error" not in content[:2000] + content[-2000:]:
                return entry
            print(f"{endpoint}: stopped part way", flush=True)
        raise OSError("no map server gave a full reply")


def install(folder: Path) -> None:
    snapshot.with_retries = patient
    KeptOverpass.folder = folder
    snapshot.OverpassClient = KeptOverpass
    for name in TILE_SOURCES:
        module = importlib.import_module(f"bikeplan.adapters.{name}")
        module.read_url = kept_reader(snapshot.read_url, folder)


def main() -> int:
    parser = argparse.ArgumentParser(prog="fetch_snapshot")
    parser.add_argument("set_file")
    parser.add_argument("council")
    parser.add_argument("--seconds", type=float)
    args = parser.parse_args()
    region = load_region(f"regions/{args.council}.yaml")
    date = region.snapshot.osm_date[:10]
    install(Path("data/cache") / args.council / f"replies-{date}")
    failed = snapshot_set.publish_missing(
        args.set_file, ".", "data/cache", [args.council], args.seconds
    )
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
