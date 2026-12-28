import argparse
import json
from pathlib import Path

from bikeplan.config import load_profile, load_region
from bikeplan.fit import parked_flags, parking_spaces, road_class
from bikeplan.network import bike_segments, build


def baseline(graph, profile) -> dict:
    target = profile.quietway.target_speed_kmh.value
    found = {"street_km": 0.0, "lane_km": 0.0, "slow_km": 0.0, "park": 0}
    for segment in bike_segments(graph).values():
        data = segment["edges"][0][1]
        found["park"] += parking_spaces(
            segment["inside_m"], sum(parked_flags(data, profile)), profile
        )
        if road_class(data.get("highway"), profile) is None:
            continue
        km = segment["inside_m"] / 1000
        found["street_km"] += km
        found["lane_km"] += km * (data.get("lanes_total") or 0)
        if (data.get("speed_kmh") or target + 1) <= target:
            found["slow_km"] += km
    return {name: value if name == "park" else round(value, 3) for name, value in found.items()} | {
        "target_kmh": target
    }


def main() -> int:
    parser = argparse.ArgumentParser(prog="baseline")
    parser.add_argument("region")
    parser.add_argument("snapshot")
    parser.add_argument("out")
    args = parser.parse_args()
    region = load_region(args.region)
    profile = load_profile(region.profile)
    found = baseline(build(args.snapshot, region, profile), profile)
    Path(args.out).write_text(json.dumps(found, sort_keys=True) + "\n")
    print(f"baseline: {region.id}: {found}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
