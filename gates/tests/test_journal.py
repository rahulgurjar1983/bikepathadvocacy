import importlib.util
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
JOURNAL = ROOT / "site/journal"
LABEL = "Written by the AI agent that helps build these plans."


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BUILD = load(ROOT / "scripts/build_site.py", "journal_build_site")
FAKE = load(ROOT / "gates/tests/test_build_site.py", "journal_fake_report")


def entry_files():
    return sorted(JOURNAL.glob("2*.md"))


def parse(path):
    head, body = path.read_text().split("\n---\n", 1)
    fields = dict(line.split(": ", 1) for line in head.splitlines())
    return fields, [p.strip() for p in body.strip().split("\n\n")]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    base = tmp_path_factory.mktemp("journal")
    reports = base / "reports"
    reports.mkdir()
    ident = json.loads((ROOT / "site/councils.json").read_text())[0]["id"]
    (reports / f"{ident}-report.html").write_text(FAKE.report(ident))
    out = base / "out"
    done = subprocess.run(
        [sys.executable, str(ROOT / "scripts/build_site.py"), str(reports), str(out)],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    return out


class Order(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags = []
        self.text = []
        self.times = []
        self.faults = 0
        self.at = []
        self.mark = {}
        self.external = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        self.tags.append(tag)
        self.at.append(tag)
        if tag == "time":
            self.times.append(attrs.get("datetime"))
        if tag == "section" and attrs.get("id") == "faults":
            self.mark["faults"] = len(self.text)
        if tag == "article":
            self.mark.setdefault("first_entry", len(self.text))
        if tag == "li" and "faults" in self.mark and "first_entry" not in self.mark:
            self.faults += 1
        for key in ("src", "href"):
            if attrs.get(key, "").startswith(("http://", "https://")) and tag != "a":
                self.external.append((tag, attrs[key]))

    def handle_data(self, data):
        self.text.append(data)


def page(site):
    parsed = Order()
    parsed.feed((site / "journal/index.html").read_text())
    return parsed


def test_fr23_1_each_entry_is_dated_titled_and_a_question_of_120_to_200_words():
    files = entry_files()
    assert len(files) >= 3
    for path in files:
        fields, paragraphs = parse(path)
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", fields["date"])
        assert path.name.startswith(fields["date"])
        assert fields["title"].strip()
        assert 120 <= len(" ".join(paragraphs).split()) <= 200, path.name
        assert paragraphs[-1].endswith("?"), path.name
        assert paragraphs[-1].count("?") == 1, path.name


def test_fr23_2_the_page_lists_every_entry_newest_first_with_a_dated_time_element(site):
    parsed = page(site)
    files = entry_files()
    dates = [parse(path)[0]["date"] for path in files]
    assert parsed.times == sorted(dates, reverse=True)
    text = (site / "journal/index.html").read_text()
    for path in files:
        assert parse(path)[0]["title"] in text


def test_fr23_3_the_page_says_an_agent_wrote_it_and_the_plans_are_not_council_plans(site):
    text = (site / "journal/index.html").read_text()
    assert LABEL in text
    assert "not council plans" in text


def test_fr23_4_known_faults_come_first_one_item_for_each_line(site):
    lines = [
        line
        for line in (JOURNAL / "known-faults.md").read_text().splitlines()
        if line.startswith("- ")
    ]
    assert len(lines) >= 5
    parsed = page(site)
    assert parsed.faults == len(lines)
    assert parsed.mark["faults"] < parsed.mark["first_entry"]
    joined = " ".join(parsed.text)
    for line in lines:
        assert line[2:].split(".")[0][:30] in joined


def test_fr23_5_the_feed_has_one_item_for_each_entry_and_the_page_links_to_it(site):
    feed = json.loads((site / "journal/feed.json").read_text())
    assert feed["version"] == "https://jsonfeed.org/version/1.1"
    assert len(feed["items"]) == len(entry_files())
    assert {item["title"] for item in feed["items"]} == {
        parse(p)[0]["title"] for p in entry_files()
    }
    for item in feed["items"]:
        assert item["url"].startswith(BUILD.SITE_URL + "journal/")
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T.*", item["date_published"])
    assert 'href="feed.json"' in (site / "journal/index.html").read_text()


def test_fr23_6_the_home_footer_points_to_the_journal(site):
    home = (site / "index.html").read_text()
    footer = home.split("<footer>", 1)[1].split("</footer>", 1)[0]
    assert 'href="journal/"' in footer


def test_fr23_7_entry_text_is_escaped_and_the_page_asks_no_other_site_for_anything(site, tmp_path):
    source = tmp_path / "journal"
    source.mkdir()
    (source / "known-faults.md").write_text("- A <b>fault</b> here.\n")
    (source / "2027-01-01-x.md").write_text(
        "title: <script>alert(1)</script>\ndate: 2027-01-01\n---\n"
        "Body <img src=x onerror=y> text?\n"
    )
    out = tmp_path / "out"
    out.mkdir()
    BUILD.write_journal(source, out)
    text = (out / "journal/index.html").read_text()
    assert "<script" not in text
    assert "<img" not in text
    assert "&lt;script&gt;" in text
    real = (site / "journal/index.html").read_text()
    assert "<script" not in real
    assert page(site).external == []


def test_fr23_8_entries_keep_to_the_voice_rules():
    voice = (ROOT / "VOICE.md").read_text().split("## Banned words", 1)[1].split("##", 1)[0]
    banned = [line[2:].strip() for line in voice.splitlines() if line.startswith("- ")]
    assert "robust" in banned
    models = r"\b(claude|sonnet|opus|haiku|gpt|gemini|astra|codex|anthropic)\b"
    for path in [*entry_files(), JOURNAL / "known-faults.md"]:
        text = path.read_text()
        assert "!" not in text, path.name
        assert not re.search(r"\b(is|are) safe\b", text, re.I), path.name
        assert not re.search(models, text, re.I), path.name
        for word in banned:
            if word.isalpha() or "-" in word:
                assert not re.search(rf"\b{re.escape(word)}\b", text, re.I), (path.name, word)


def test_fr23_9_no_serious_violation_and_no_sideways_scroll_at_360_px(site):
    from bikeplan import axe

    assert LABEL in (site / "journal/index.html").read_text()
    open_page = load(ROOT / "tests/test_report_page.py", "journal_open_page").open_page

    driver = open_page(site / "journal/index.html", 360)
    try:
        assert axe.violations(driver) == []
        assert driver.execute_script("return document.documentElement.scrollWidth") <= 360
    finally:
        driver.quit()
