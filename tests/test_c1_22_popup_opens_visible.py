from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from tests.test_c1_21_no_empty_names import NO_NAME_STATION, OAK
from tests.test_map_page import map_data_for, page_text
from tests.test_map_page import open_page as open_map

OPEN_AT_ONCE = """
const pin=[...document.querySelectorAll('.pmark')]
.find(e=>e.parentElement.title==='Station').parentElement;
pin.click();
const box=document.querySelector('.leaflet-popup');
const map=document.querySelector('#map');
return [getComputedStyle(box).opacity, map.classList.contains('leaflet-fade-anim')];
"""


def test_fr21_4_a_popup_is_at_full_opacity_in_the_first_frame_after_it_opens(tmp_path):
    path = tmp_path / "map.html"
    path.write_text(page_text(map_data_for(marks=[OAK, NO_NAME_STATION])))
    driver = open_map(path)
    try:
        WebDriverWait(driver, 10).until(lambda d: d.find_elements(By.CSS_SELECTOR, ".pmark"))
        opacity, fading = driver.execute_script(OPEN_AT_ONCE)
        assert fading is False
        assert opacity == "1"
        assert [h.text for h in driver.find_elements(By.CSS_SELECTOR, ".leaflet-popup h3")] == [
            "Station"
        ]
    finally:
        driver.quit()
