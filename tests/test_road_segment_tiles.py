import json

from bikeplan.adapters import nsw_road_segment as module
from bikeplan.adapters.nsw_cadastre import cadastre_tiles
from bikeplan.adapters.nsw_road_segment import ROAD_SEGMENT_ENDPOINT, nsw_road_segment
from bikeplan.config import load_region

BOX = (-33.941, 151.1065, -33.919, 151.1335)


def widths(urls):
    from urllib.parse import parse_qs, urlsplit

    found = []
    for url in urls:
        west, _, east, _ = map(float, parse_qs(urlsplit(url).query)["geometry"][0].split(","))
        found.append(round(east - west, 6))
    return found


def empty_reply(urls):
    def read(url, *args, **kwargs):
        urls.append(url)
        return json.dumps({"type": "FeatureCollection", "features": []}).encode()

    return read


def test_fr10_3_tiles_take_a_start_size_and_keep_the_default_grid():
    box = (-34.0, 151.0, -33.9, 151.1)

    assert len(cadastre_tiles(box)) == 100
    assert len(cadastre_tiles(box, 0.04)) == 9
    assert len(cadastre_tiles(box, 0.1)) == 1
    assert cadastre_tiles(box, 0.04)[-1] == (-33.92, 151.08, -33.9, 151.1)


def test_fr10_3_the_real_endpoint_starts_from_tiles_of_004_degrees(monkeypatch, tmp_path):
    urls: list[str] = []
    monkeypatch.setattr(module, "read_url", empty_reply(urls))

    nsw_road_segment(load_region("regions/au-nsw-bayside.yaml"), BOX, tmp_path)

    assert urls[0].startswith(ROAD_SEGMENT_ENDPOINT)
    assert len(urls) == 1
    assert widths(urls) == [0.0268]


def test_fr10_3_a_given_tile_size_beats_the_endpoint_default(monkeypatch, tmp_path):
    urls: list[str] = []
    monkeypatch.setattr(module, "read_url", empty_reply(urls))

    nsw_road_segment(load_region("regions/au-nsw-bayside.yaml"), BOX, tmp_path, tile_degrees=0.01)

    assert len(urls) == 9
