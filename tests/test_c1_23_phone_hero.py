from bikeplan import main
from bikeplan.page_measures import page_measures
from tests.test_report_page import GRID, SNAPSHOT

LEDE = '"I joined "+listAnd(lp)+" with calm streets'
BAYSIDE_LEDE = '"I joined 41 schools, 11 stations and 9 town centres with calm streets'
BAYSIDE_TILES = (
    "<script>for(const [id,v] of [['t-km','158'],['t-park','1,693'],['t-cost','$50\u201382m']])"
    "document.getElementById(id).textContent=v;"
    "document.querySelector('h1').textContent="
    "'All-ages bike routes for Bayside\u2019s schools, stations and shops'</script></body>"
)
CONF = """<?xml version="1.0"?><fontconfig>
<include ignore_missing="yes">/etc/fonts/fonts.conf</include>
<match target="pattern"><test qual="any" name="family"><string>system-ui</string></test>
<edit name="family" mode="assign" binding="strong"><string>{font}</string></edit></match>
<match target="pattern"><test qual="any" name="family"><string>sans-serif</string></test>
<edit name="family" mode="assign" binding="strong"><string>{font}</string></edit></match>
</fontconfig>"""


def hero_line(page, conf, font, monkeypatch):
    conf.write_text(CONF.format(font=font))
    monkeypatch.setenv("FONTCONFIG_FILE", str(conf))
    page_measures.cache_clear()
    rows = page_measures(str(page), page.stat().st_size)
    page_measures.cache_clear()
    line = [r for r in rows if "hero parts below the first screen at 390 by 844" in r["line"]]
    assert len(line) == 1
    return font, line[0]


def test_fr20_8_the_owner_line_and_tiles_leave_the_phone_hero_no_lower_than_before(
    tmp_path, monkeypatch
):
    out = tmp_path / "out"
    assert main(["run", GRID, "--snapshot", SNAPSHOT, "--out", str(out)]) == 0
    page = out / "report.html"
    text = page.read_text(encoding="utf-8")
    assert LEDE in text
    text = text.replace(LEDE, BAYSIDE_LEDE).replace("</body>", BAYSIDE_TILES)
    page.write_text(text, encoding="utf-8")
    conf = tmp_path / "fonts.conf"
    for font in ("DejaVu Sans", "Liberation Sans"):
        name, line = hero_line(page, conf, font, monkeypatch)
        assert line["met"], f"{name}: {line['line']}"
