import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture
def tool():
    spec = importlib.util.spec_from_file_location("fetch", ROOT / "scripts/fetch_snapshot.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_a_slow_service_is_asked_again_after_longer_waits(tool):
    waits, tries = [], []

    def action():
        tries.append(1)
        if len(tries) < 3:
            raise TimeoutError("slow")
        return "done"

    assert tool.patient(action, (1, 2, 3), waits.append) == "done"
    assert waits == [1, 2]
    with pytest.raises(tool.snapshot.OverpassError):
        tool.patient(lambda: (_ for _ in ()).throw(TimeoutError("down")), (1,), waits.append)


def test_a_good_reply_is_kept_and_an_error_reply_is_not(tool, tmp_path):
    replies = [{"error": {"message": "busy"}}, {"features": []}, {"features": ["new"]}]
    read = tool.kept_reader(lambda url: json.dumps(replies.pop(0)).encode(), tmp_path)
    assert "error" in json.loads(read("a"))
    assert json.loads(read("a")) == {"features": []}
    assert json.loads(read("a")) == {"features": []}
    assert len(replies) == 1


def test_a_cut_short_map_reply_goes_to_the_next_server(tool, tmp_path, monkeypatch):
    asked = []

    def fetch(self, query, osm_date, output, *, licence, attribution):
        asked.append(self.endpoint)
        text = "<osm><remark>runtime error: out of time</remark></osm>"
        Path(output).write_text(text if len(asked) == 1 else "<osm/>")
        empty = dict.fromkeys(tool.snapshot.ManifestEntry.__dataclass_fields__, "")
        return tool.snapshot.ManifestEntry(**{**empty, "url": self.endpoint, "bytes": 1})

    monkeypatch.setattr(tool.KeptOverpass.__mro__[1], "fetch", fetch)
    tool.KeptOverpass.folder = tmp_path / "kept"
    client = tool.KeptOverpass()
    for _ in range(2):
        entry = client.fetch("[out:xml];x;", "d", tmp_path / "o", licence="l", attribution="a")
        assert entry.url == tool.ENDPOINTS[1]
        assert (tmp_path / "o").read_text() == "<osm/>"
    assert asked == list(tool.ENDPOINTS[:2])
