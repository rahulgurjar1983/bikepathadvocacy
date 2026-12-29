import csv
import difflib
import math
import re
from functools import cache
from pathlib import Path

LIST = Path(__file__).resolve().parents[2] / "references" / "nsw-schools.csv"
SAME_SITE_M = 1000.0
GENERIC = {
    "the",
    "school",
    "public",
    "primary",
    "secondary",
    "high",
    "junior",
    "senior",
    "infants",
    "campus",
    "catholic",
    "parish",
}
SIMILAR = 0.92
NOT_SCHOOLS = re.compile(
    r"\b(pre ?school|kindergarten|kindy|child ?care|day ?care|early learning|nursery|"
    r"long day|early childhood|playgroup|university|tafe|institute of technology)\b"
)


def full_name(name: str) -> str:
    text = name.lower().replace("&", " and ").replace("'", "").replace(chr(8217), "")
    text = text.replace("pre-school", "preschool")
    text = re.sub(r"\bk ?- ?(6|10|12)\b", " ", text)
    text = re.sub(r"\bsaint\b|\bst\.", "st", text)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


def core_name(name: str) -> str:
    return " ".join(word for word in full_name(name).split() if word not in GENERIC)


@cache
def listed() -> tuple[frozenset, tuple]:
    if not LIST.is_file():
        raise FileNotFoundError(f"School list missing: {LIST}")
    with LIST.open(newline="") as handle:
        names = [row["name"] for row in csv.DictReader(handle)]
    if not names:
        raise ValueError(f"School list is empty: {LIST}")
    cores = sorted({core_name(n) for n in names} - {""})
    return frozenset(full_name(n) for n in names), tuple(cores)


def same_core(short: str, other: str) -> bool:
    a, b = short.split(), other.split()
    if (a[: len(b)] == b and len(b) >= 2) or (
        b[: len(a)] == a and (len(a) >= 2 or len(short) >= 6)
    ):
        return True
    if (len(b) >= 2 and set(b) <= set(a)) or (len(a) >= 3 and set(a) <= set(b)):
        return True
    return difflib.SequenceMatcher(None, short, other).ratio() >= SIMILAR


def applies(region, snapshot) -> bool:
    return (
        region.subdivision == "AU-NSW"
        and region.boundary.osm_relation is not None
        and (Path(snapshot) / "manifest.json").is_file()
    )


def identity(name: str) -> str | None:
    full, core = listed()
    whole = full_name(name)
    if not whole:
        return None
    if whole in full:
        return whole
    if NOT_SCHOOLS.search(whole):
        return None
    short = core_name(name)
    if short and any(same_core(short, other) for other in core):
        return short
    return None


def point_of(element: dict) -> tuple[float, float] | None:
    source = element if "lon" in element else element.get("center")
    return (source["lon"], source["lat"]) if source else None


def metres_apart(first: tuple[float, float], second: tuple[float, float]) -> float:
    mean = math.radians((first[1] + second[1]) / 2)
    dx = (first[0] - second[0]) * 111_320 * math.cos(mean)
    dy = (first[1] - second[1]) * 110_540
    return math.hypot(dx, dy)


def order(element: dict) -> tuple[int, str]:
    return element["id"], element["type"]


def real_schools(elements: list[dict]) -> list[dict]:
    kept: dict[int, str | None] = {}
    sites: dict[str, list[tuple[float, float]]] = {}
    for index, element in sorted(
        ((i, e) for i, e in enumerate(elements) if e.get("tags", {}).get("amenity") == "school"),
        key=lambda pair: order(pair[1]),
    ):
        key = identity(element["tags"].get("name", ""))
        point = point_of(element)
        if key is None or point is None:
            kept[index] = None
            continue
        if any(metres_apart(point, other) <= SAME_SITE_M for other in sites.get(key, [])):
            kept[index] = None
            continue
        sites.setdefault(key, []).append(point)
        kept[index] = key
    return [
        element
        for index, element in enumerate(elements)
        if element.get("tags", {}).get("amenity") != "school" or kept.get(index)
    ]


def filter_elements(elements: list[dict], region, snapshot) -> list[dict]:
    return real_schools(elements) if applies(region, snapshot) else elements
